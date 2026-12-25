"""Der Live-Speicher: was auf den Demokonten und an echten Spannen wirklich geschah, Monat für Monat.

    python -m werkstatt.speicher [--kerzen <Ordner mit EPIC_MINUTE_5.csv.gz>] [--heute JJJJ-MM-TT]

Kirons Wunsch vom 25.12.2026 (19:28 und 19:29 UTC): Live-Daten über mehrere Monate sammeln, die letzten fünf genau ansehen und Älteres kurz
zusammenfassen, damit nicht alles auf einmal gelesen werden muss. Gelöscht wird nichts. Unter strategie-ki/live/ im Projektordner liegen:

    trades/<Monat>.csv.gz    jeder geschlossene Demo-Trade aller Bots
    stimmung/<Monat>.csv     Anteil der Käufer bei Capital.com, Mittel je Tag und Markt
    spannen/<Monat>.csv      echte Spanne je Markt und Stunde, neben der im Rückblick angenommenen
    nachrichten/<Monat>.md   die großen Ereignisse des Monats in höchstens zehn Zeilen, schreibt die KI beim Monatslauf
    lage.md                  das Einzige, was jeder Lauf liest: fünf Monate genau, ältere je eine Zeile
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
ZIEL = pathlib.Path("/mnt/project-files/strategie-ki/live")
GENAU = 5                                   # so viele Monate stehen genau in lage.md
KOPIERER = {"buendel9", "gold-buendel", "v1-wachsend", "v1-regelmaessig", "verbund", "gold-karte", "wochenplan", "nachlegen", "mit-nachricht",
            "gold-grossbox-weiter125"}      # ihre Trades gibt es schon bei der Quelle, in Summen zählen sie nicht doppelt
MAERKTE = ("US100", "US500", "US30", "DE40", "UK100", "J225", "GOLD", "USDJPY", "BTCUSD", "ETHUSD", "OIL_BRENT")
SPALTEN = ["bot", "markt", "richtung", "ein", "aus", "r", "euro", "spaet_min", "gebuehr_r", "grund"]


def _richtung(t: dict) -> int:
    x = t.get("richtung", t.get("side", t.get("seite")))
    if isinstance(x, (int, float)):
        return int(np.sign(x))
    return {"BUY": 1, "KAUF": 1, "LONG": 1, "SELL": -1, "VERKAUF": -1, "SHORT": -1}.get(str(x).upper(), 0)


def lies_trades(journal: pathlib.Path) -> pd.DataFrame:
    """Alle geschlossenen Demo-Trades in einer Form. Ohne Kontonummern und ohne Deal-Nummern."""
    z = []
    for datei in [*sorted(journal.glob("*/trades.jsonl")), journal / "gold-trades.jsonl"]:
        if not datei.exists():
            continue
        name = "gold-cb" if datei.parent == journal else datei.parent.name
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            if not zeile.strip():
                continue
            t = json.loads(zeile)
            auf, zu = t.get("opened_utc") or t.get("einstieg_zeit"), t.get("closed_utc")
            if not zu:
                continue
            bot = t.get("bot") if name in ("r6-bots", "demo-bots") and t.get("bot") else name
            markt = t.get("epic") or t.get("markt") or ("GOLD" if "gold" in name or "pine" in name else "")
            z.append({"bot": bot, "markt": markt, "richtung": _richtung(t), "ein": auf, "aus": zu, "r": t.get("r"),
                      "euro": next((t[k] for k in ("pnl_eur", "eur", "pnl_currency") if isinstance(t.get(k), (int, float))), None),
                      "spaet_min": t.get("spaet_min"), "gebuehr_r": t.get("gebuehr_r"), "grund": t.get("grund") or t.get("reason") or t.get("quelle")})
    d = pd.DataFrame(z, columns=SPALTEN)
    for s in ("ein", "aus"):
        d[s] = pd.to_datetime(d[s], format="mixed", utc=True).dt.tz_localize(None)
    for s in ("r", "euro", "spaet_min", "gebuehr_r"):
        d[s] = pd.to_numeric(d[s], errors="coerce")
    return d.sort_values("aus", kind="stable").reset_index(drop=True)


def lies_stimmung(datei: pathlib.Path) -> pd.DataFrame:
    z = [json.loads(x) for x in datei.read_text(encoding="utf-8").splitlines() if x.strip()] if datei.exists() else []
    d = pd.DataFrame([{"tag": x["zeit"][:10], **(x.get("long") or {})} for x in z])
    return d.groupby("tag").mean().round(1) if len(d) else d


def lies_spannen(ordner: pathlib.Path) -> pd.DataFrame:
    """Mittlere Spanne je Markt, Monat und New Yorker Stunde in Prozent vom Kurs, aus Kerzen mit Geld- und Briefkurs."""
    aus = []
    for datei in sorted(ordner.glob("*_MINUTE_*.csv.gz")):
        k = pd.read_csv(datei, parse_dates=["utc"], index_col="utc")
        k = k[(k["open_ask"] > k["open_bid"])]
        ny = k.index.tz_localize("UTC").tz_convert("America/New_York")
        s = ((k["open_ask"] - k["open_bid"]) / k["open_bid"] * 100).groupby([k.index.strftime("%Y-%m"), ny.hour]).median()
        s.index.names = ["monat", "stunde"]
        aus.append(s.rename("spanne_prozent").reset_index().assign(markt=datei.name.split("_MINUTE")[0]))
    return pd.concat(aus, ignore_index=True) if aus else pd.DataFrame(columns=["monat", "stunde", "spanne_prozent", "markt"])


def kosten_faktor(epic: str, angenommen_prozent: float, ziel: pathlib.Path = ZIEL) -> float:
    """Sind die echten Spannen der letzten fünf Monate größer als im Rückblick angenommen, werden sie dort größer gerechnet, nie kleiner."""
    dateien = sorted((ziel / "spannen").glob("*.csv"))[-GENAU:]
    s = pd.concat([pd.read_csv(x) for x in dateien]) if dateien else pd.DataFrame({"markt": []})
    s = s[s.markt == epic]
    return 1.0 if not len(s) or angenommen_prozent <= 0 else float(np.clip(s.spanne_prozent.median() / angenommen_prozent, 1.0, 3.0))


def lege_ab(d: pd.DataFrame, art: str, monat: pd.Series, ziel: pathlib.Path) -> None:
    """Je Monat eine Datei. Ein Monat mit weniger Zeilen als bisher überschreibt nie den alten."""
    (ziel / art).mkdir(parents=True, exist_ok=True)
    for m, teil in d.groupby(monat):
        datei = ziel / art / (f"{m}.csv.gz" if art == "trades" else f"{m}.csv")
        if datei.exists() and len(pd.read_csv(datei)) > len(teil):
            continue
        teil.to_csv(datei, index=art == "stimmung")


def _zeile(t: pd.DataFrame) -> str:
    plus, minus = t.r[t.r > 0].sum(), -t.r[t.r < 0].sum()
    return f"{len(t)} | {t.r.sum():+.1f} | {plus / minus if minus else float('nan'):.2f} | {t.euro.sum():+.0f} €"


def lage(ziel: pathlib.Path, heute: dt.date) -> str:
    """Kurz genug für jeden Lauf. Fünf Monate je Bot, davor eine Zeile je Monat."""
    dateien = sorted((ziel / "trades").glob("*.csv.gz"))
    t = pd.concat([pd.read_csv(x, parse_dates=["ein", "aus"]) for x in dateien]) if dateien else pd.DataFrame(columns=SPALTEN)
    monate = [f"{(heute.year * 12 + heute.month - 1 - k) // 12}-{(heute.year * 12 + heute.month - 1 - k) % 12 + 1:02d}" for k in range(GENAU)]
    t["monat"] = pd.to_datetime(t["aus"]).dt.strftime("%Y-%m")
    echt = t[~t.bot.isin(KOPIERER) & t.r.notna()]
    neu = echt[echt.monat.isin(monate)]
    z = [f"# Live-Speicher, Stand {heute.isoformat()}", "", "Nur Demokonten, Spielgeld. Kopierer stehen nicht dabei, ihre Trades zählen bei der Quelle.", "",
         f"## Die letzten {GENAU} Monate ({monate[-1]} bis {monate[0]})", "", "| Monat | Trades | R | Gewinnfaktor | Euro |", "|---|---|---|---|---|"]
    z += [f"| {m} | {_zeile(x)} |" for m, x in neu.groupby("monat")]
    z += ["", "| Bot | Trades | R | Gewinnfaktor | Euro |", "|---|---|---|---|---|"]
    z += [f"| {b} | {_zeile(x)} |" for b, x in sorted(neu.groupby("bot"), key=lambda k: -k[1].r.sum())]
    alt = echt[~echt.monat.isin(monate)]
    if len(alt):
        z += ["", "## Ältere Monate, zusammengefasst", "", "| Monat | Trades | R | Gewinnfaktor | Euro | bester Bot | schwächster Bot |", "|---|---|---|---|---|---|---|"]
        for m, x in alt.groupby("monat"):
            je = x.groupby("bot").r.sum()
            z.append(f"| {m} | {_zeile(x)} | {je.idxmax()} {je.max():+.1f} R | {je.idxmin()} {je.min():+.1f} R |")
    spannen = sorted((ziel / "spannen").glob("*.csv"))[-GENAU:]
    if spannen:
        s = pd.concat([pd.read_csv(x) for x in spannen])
        s = s[s.markt.isin(MAERKTE)].groupby(["markt", "monat"]).spanne_prozent.median().unstack()
        z += ["", "## Echte Spanne in Prozent vom Kurs, Mitte aller Stunden", "", "| Markt | " + " | ".join(s.columns) + " |", "|---|" + "---|" * len(s.columns)]
        z += [f"| {m} | " + " | ".join("" if np.isnan(v) else f"{v:.4f}" for v in x) + " |" for m, x in zip(s.index, s.to_numpy())]
    for x in sorted((ziel / "nachrichten").glob("*.md"))[-GENAU:]:
        z += ["", f"## Nachrichten {x.stem}", "", *x.read_text(encoding="utf-8").strip().splitlines()[:10]]
    return "\n".join(z) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--kerzen")
    p.add_argument("--heute")
    p.add_argument("--ziel", default=str(ZIEL))
    a = p.parse_args()
    ziel, heute = pathlib.Path(a.ziel), dt.date.fromisoformat(a.heute) if a.heute else dt.datetime.now(dt.timezone.utc).date()
    t = lies_trades(ROOT / "journal")
    lege_ab(t, "trades", t.aus.dt.strftime("%Y-%m"), ziel)
    s = lies_stimmung(ROOT / "journal" / "stimmung.jsonl")
    if len(s):
        lege_ab(s, "stimmung", pd.Series(s.index.str[:7], index=s.index), ziel)
    if a.kerzen:
        k = lies_spannen(pathlib.Path(a.kerzen))
        lege_ab(k, "spannen", k.monat, ziel)
    (ziel / "lage.md").write_text(lage(ziel, heute), encoding="utf-8")
    print((ziel / "lage.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
