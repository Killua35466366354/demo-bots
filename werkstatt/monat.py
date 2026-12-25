"""Der Monatslauf der Werkstatt. Er rechnet nur, sendet nie eine Order und ändert nichts im Repo.

    python -m werkstatt.monat <bis JJJJ-MM-TT> [--ohne-jahrgang]

Zählt jede eingefrorene Idee und den Jahrgang vorwärts, wendet an den Prüfpunkten werkstatt/vertrauen.py an und schreibt den Bericht nach
strategie-ki/berichte/ im Projektordner. Was die KI davor und danach tut, steht in werkstatt/ABLAUF.md.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import pathlib

import numpy as np

from werkstatt import baukasten as bk
from werkstatt import bots, buch, ideen, jahrgang, pruefstand, speicher, vertrauen
from werkstatt.rechnen import lade_markt

BERICHTE = buch.BUCH.parent / "berichte"


def eingefroren(zeilen: list[dict]) -> dict[str, dict]:
    """Je Idee die letzte eingefrorene Fassung, die noch gezählt wird."""
    aus: dict[str, dict] = {}
    for z in zeilen:
        if z["art"] == "eingefroren":
            aus[z["name"]] = z
        elif z["art"] == "aus":
            aus.pop(z["name"], None)
    return aus


def zaehle_idee(z: dict, maerkte: dict, anpassungen: int = 0) -> dict:
    """Trades, deren Einstieg nach dem Einfrieren liegt. Neue Trades zählen zum Vorwissen dazu."""
    x = pruefstand.sammle(z["idee"], maerkte, z["idee"]["maerkte"], ideen.lade_termine())
    ab = int(np.datetime64(z["utc"].rstrip("Z"), "m").astype(np.int64))
    r = x["r"][x["ein"] > ab]
    n, s = len(r), float(r.std()) if len(r) > 5 else 1.0
    # Zwischen zwei Prüfpunkten gilt der Stand am letzten, sonst sucht man sich den guten Tag aus
    punkt = max([p for p in vertrauen.PRUEFPUNKTE if p <= n], default=0)
    q = r[np.argsort(x["ein"][x["ein"] > ab], kind="stable")][:punkt]
    am_punkt = vertrauen.urteil(z["vorwissen"], punkt, float(q.mean() / q.std()) if punkt else 0.0, anpassungen)
    v = vertrauen.vertrauen(z["vorwissen"], n, float(r.mean() / s) if n else 0.0)
    return {"trades": n, "summe_r": round(float(r.sum()), 2), "gewinnfaktor": round(pruefstand.pf(r), 2), "sicher": round(v["sicher"], 3),
            "gewicht_neu": round(v["gewicht_neu"], 3), "letzter_pruefpunkt": punkt, "urteil": am_punkt}


def bericht(bis: str, gezaehlt: dict, jg: dict | None, laufende: str = "") -> str:
    z = [f"# Werkstatt, Stand {bis}", "", "| Idee | neue Trades | R | Gewinnfaktor | sicher über null | Urteil |", "|---|---|---|---|---|---|"]
    z += [f"| {n} | {e['trades']} | {e['summe_r']:+.1f} | {e['gewinnfaktor']} | {e['sicher']:.0%} | {e['urteil']} |" for n, e in gezaehlt.items()]
    if jg:
        z += ["", "## Jahrgang, ohne Geld gezählt", "", "| Art auszusuchen | Trades | R je Trade | besser als Zufallswahlen |", "|---|---|---|---|"]
        z += [f"| {a} | {e['trades']} | {e['r_je_trade']:+.3f} | {e['besser_als_zufall']:.0%} |" for a, e in jg["arten"].items()]
    if laufende:
        z += ["", "## Laufende Bots, nur Auskunft", "", "Vorwissen aus allen Jahren und die Demo-Trades zusammen. Das Urteil steht in der Regeldatei jedes Bots.", "",
              laufende.strip()]
    return "\n".join(z) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("bis")
    p.add_argument("--ohne-jahrgang", action="store_true")
    a = p.parse_args()
    zeilen = buch.lies()
    aktiv = eingefroren(zeilen)
    with cf.ThreadPoolExecutor(3) as ex:
        maerkte = dict(zip(bk.MAERKTE, ex.map(lambda s: lade_markt(s, a.bis), bk.MAERKTE)))
    gezaehlt = {n: zaehle_idee(z, maerkte, buch.anpassungen(n, zeilen)) for n, z in aktiv.items()}
    for n, e in gezaehlt.items():
        buch.schreibe("gezaehlt", n, bis=a.bis, **e)
    datei = pathlib.Path(__file__).parent / f"jahrgang_{a.bis[:4]}.json"
    jg = jahrgang.zaehlen(json.loads(datei.read_text(encoding="utf-8")), a.bis) if datei.exists() and not a.ohne_jahrgang else None
    BERICHTE.mkdir(parents=True, exist_ok=True)
    ziel = BERICHTE / f"{a.bis}.md"
    laufende = bots.als_text(bots.tabelle(speicher.lies_trades(speicher.ROOT / "journal")))
    ziel.write_text(bericht(a.bis, gezaehlt, jg, laufende), encoding="utf-8")
    print(ziel.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
