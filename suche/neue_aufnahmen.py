"""Gegenprobe: Fällt ein Coin auch dann, wenn ihn Bithumb oder Coinbase neu aufnimmt?

Dieselbe Regel wie die bestandene Fassung coin_aufnahme aus suche/nachrichten_anders.py, an Aufnahmen, die dort fehlten.
Regeln: suche/VORAB_neue_aufnahmen.yaml, versiegelt im Protokoll, bevor ein Kurs danach angesehen wurde.

Aufruf (Ordner = Projektordner strategie-suche/nachrichten-anders/daten):
    python -m suche.neue_aufnahmen ereignisse <Ordner>    baut die Liste aus boersen2.csv, ohne Kurse danach
    python -m suche.neue_aufnahmen --festlegen
    python -m suche.neue_aufnahmen rechnen <Ordner>
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import nachrichten_anders as na
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

VORAB = na.ROOT / "suche" / "VORAB_neue_aufnahmen.yaml"
KEY = "VORAB_neue_aufnahmen sha256 "
TAG = 86400


def ereignisse(roh: pd.DataFrame, erste: pd.DataFrame, beginn: dict, regel: dict) -> pd.DataFrame:
    """Aufnahmen von Coins mit Kontrakt, die nicht schon in der ersten Rechnung stecken.
    beginn: je Kontrakt (erste Stunde, letzte Stunde) in Sekunden."""
    e, z, letzte = regel["ereignis"], [], {}
    alte = {c: g.to_numpy() for c, g in erste.groupby("coin").zeit}
    for x in roh.sort_values(["zeit", "boerse"]).itertuples():
        von, bis = beginn[x.kontrakt]
        if x.zeit - von < e["kontrakt_mindestens_tage"] * TAG or x.zeit + TAG >= bis:
            continue
        if np.any(np.abs(alte.get(x.coin, np.array([])) - x.zeit) <= e["nicht_in_erster_liste_tage"] * TAG):
            continue
        if x.zeit - letzte.get(x.coin, -10**12) < e["abstand_tage"] * TAG:
            continue
        letzte[x.coin] = x.zeit
        z.append((x.boerse, x.coin, x.kontrakt, int(x.zeit)))
    return pd.DataFrame(z, columns=["boerse", "coin", "kontrakt", "zeit"])


def short(r: dict, ein: int, t: dict, spread: float, faktor: float = 1.0):
    return na.coin_trade(r["t"], r["o"], r["h"], r["l"], r["c"], ein, ein + t["tage"] * TAG, -1, t["stop"], spread, faktor)


def andere(co: na.Coins, namen: list[str], ohne: str, ein: int, t: dict, spread: float, regel: dict, rng) -> float:
    """Mittel desselben Leerverkaufs an zufällig gezogenen anderen Coins zur selben Stunde."""
    w = []
    for n in rng.choice(namen, regel["zahl"], replace=False):
        r = co.reihe[n]
        if n != ohne and r["t"][0] <= ein - regel["kontrakt_mindestens_tage"] * TAG:
            x = short(r, ein, t, spread)
            if x is not None:
                w.append(x[0])
    return float(np.mean(w)) if w else float("nan")


def lade_regel(pruefen: bool = True) -> tuple[dict, str]:
    text = VORAB.read_text(encoding="utf-8")
    summe = sha256_text(text)
    if pruefen and last_value(journal_lines(), KEY) != summe:
        raise SystemExit("Die Regeldatei passt nicht zur letzten Prüfsumme im Protokoll. Es wird nichts gerechnet.")
    return yaml.safe_load(text)["neue_aufnahmen"], summe


def rechne(ordner: pathlib.Path, regel: dict) -> tuple[dict, pd.DataFrame]:
    grund, _ = na.lade_regel()
    lauf = na.Lauf(ordner, grund)
    lauf.lade_coins()
    co, t, sonst = lauf.co, regel["trade"], grund["coins"]["kosten"]["mittel"]
    namen, rng = sorted(co.reihe), np.random.default_rng(regel["andere_coins"]["saat"])
    z = []
    for x in pd.read_csv(ordner / "ereignisse" / "neue_aufnahmen.csv", dtype={"coin": str}, keep_default_na=False).itertuples():
        ein, sp = x.zeit + t["stunden_danach"] * 3600, lauf.spread(x.kontrakt, sonst)
        a = short(co.reihe[x.kontrakt], ein, t, sp)
        if a is not None:
            zeit = pd.Timestamp(ein, unit="s")
            z.append((zeit, f"{zeit:%G-%V}", x.kontrakt, x.boerse, a[0], short(co.reihe[x.kontrakt], ein, t, sp, 1.5)[0],
                      andere(co, namen, x.kontrakt, ein, t, sp, regel["andere_coins"], rng), ein, sp))
    d = pd.DataFrame(z, columns=["ein", "gruppe", "was", "boerse", "r", "r15", "andere", "sek", "spread"])
    u = d[d.ein >= na.URTEIL]
    rng = np.random.default_rng(regel["zufall"]["saat"])
    laeufe = []
    for _ in range(regel["zufall"]["laeufe"]):
        w = [short(co.reihe[k], n, t, sp) for k, s, sp in zip(u.was, u.sek, u.spread)
             if (n := s + int(rng.integers(10, 120)) * TAG) < co.reihe[k]["t"][-1]]
        laeufe.append(np.mean([x[0] for x in w if x is not None]))
    e = na.zahlen(d)
    e["zufall_mittel"], e["zufall95"] = float(np.mean(laeufe)), float(np.quantile(laeufe, 0.95))
    vor = (u.r - u.andere).to_numpy()
    e["andere_mittel_r"], e["vorsprung_r"] = float(u.andere.mean()), float(vor.mean())
    e["p_vorsprung"] = na.t_gruppen(vor, u.gruppe.to_numpy())
    b = regel["bestanden_wenn"]
    e["scheitert_an"] = na.urteil(e, e["zufall95"], e["p"], b) + ([] if e["p_vorsprung"] < b["p_vorsprung_unter"] else ["andere Coins"])
    e["bestanden"] = not e["scheitert_an"]
    return {"beide": e, "je_boerse": {b: na.zahlen(g) for b, g in d.groupby("boerse")}}, d


def main(argv: list[str]) -> int:
    if argv[:1] == ["ereignisse"]:
        ordner = pathlib.Path(argv[1])
        regel, _ = lade_regel(pruefen=False)
        co = na.Coins(ordner)
        erste = pd.read_csv(ordner / "coin_meldungen.csv", dtype={"coin": str}, keep_default_na=False)
        erste = erste[erste.art.isin(["aufnahme", "upbit"])]
        roh = pd.read_csv(ordner / "boersen2.csv", dtype={"coin": str}, keep_default_na=False)
        d = ereignisse(roh, erste, {n: (int(r["t"][0]), int(r["t"][-1])) for n, r in co.reihe.items()}, regel)
        d.to_csv(ordner / "ereignisse" / "neue_aufnahmen.csv", index=False)
        print(d.groupby(["boerse", pd.to_datetime(d.zeit, unit="s").dt.year]).size().to_string())
        return 0
    if argv == ["--festlegen"]:
        regel, summe = lade_regel(pruefen=False)
        journal_add(" ".join(regel["protokoll_text"].split()))
        journal_add(KEY + summe)
        print(KEY + summe)
        return 0
    if argv[:1] == ["rechnen"]:
        ordner = pathlib.Path(argv[1])
        regel, summe = lade_regel()
        for n, soll in regel["pruefsummen"].items():
            if na.pruefsumme(ordner / n) != soll:
                raise SystemExit(f"{n} passt nicht zur Prüfsumme in der Regeldatei.")
        erg, d = rechne(ordner, regel)
        (na.ROOT / "suche" / "ergebnis_neue_aufnahmen.json").write_text(
            json.dumps({"vorab_sha256": summe, **erg}, ensure_ascii=False, indent=1), encoding="utf-8")
        d.to_csv(ordner.parent / "trades_neue_aufnahmen.csv", index=False)
        print(json.dumps(erg, ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
