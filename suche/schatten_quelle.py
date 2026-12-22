"""Schatten-Labor, zweite Kursquelle: Kerzen von Capital.com, wenn HistData einen Monat nicht ganz liefert.

HistData steht seit dem 13.11.2026 still, der Zählbeginn des Schatten-Labors ist der 23.11.2026. Ohne zweite Quelle wird
nie etwas gezählt. Regeln: suche/VORAB_schatten_quelle.yaml. Die Kerzen holt schatten-kerzen.yml im privaten Repo, nur
lesend. Dieses Programm prüft sie gegen HistData, wirft Uhrzeiten weg, die HistData nie liefert, und legt sie als
Monatsdateien in genau dem Format ab, das suche/schatten.py schon liest. An der Zählung selbst ändert sich nichts.

    python -m suche.schatten_quelle --festlegen                          Prüfsumme der Regeldatei ins Protokoll
    python -m suche.schatten_quelle <Kursordner> <Kerzenordner> <JJJJ-MM>   Monat prüfen und übernehmen

Erst `python -m suche.schatten nachladen` laufen lassen. Ein Monat, den HistData ganz hat, wird hier nie angefasst.
Fällt ein Markt durch, wird für keinen Markt etwas geschrieben.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys

import numpy as np
import pandas as pd
import yaml

from suche import rueckblick_daten as rd
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text
from suche.schatten import _letzte_kerze, monat_vollstaendig

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_schatten_quelle.yaml"
KEY = "VORAB_schatten_quelle sha256 "
OHLC = ["open", "high", "low", "close"]


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["schatten_quelle"]


# ---------------------------------------------------------------------------------------------------------------------
# Uhr

def datei_zeit(utc: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Echtes UTC -> Uhr der HistData-Dateien, die Umkehrung von rueckblick_daten.echtes_utc."""
    return utc.tz_localize("UTC").tz_convert("Europe/Athens").tz_localize(None) - pd.Timedelta(hours=2)


def platz(utc: pd.DatetimeIndex) -> np.ndarray:
    """Platz in der Woche: Wochentag und Minute der New Yorker Uhr als eine Zahl."""
    ny = utc.tz_localize("UTC").tz_convert(rd.NY)
    return np.asarray(ny.dayofweek * 1440 + ny.hour * 60 + ny.minute)


def in_utc(df: pd.DataFrame) -> pd.DataFrame:
    """HistData-Kerzen aus der Datei mit echtem UTC als Index."""
    utc = rd.echtes_utc(df.index)
    df = df[~utc.isna()].copy()
    df.index = utc[~utc.isna()]
    return df[~df.index.duplicated(keep="last")].sort_index()


def erlaubte_plaetze(hist: pd.DataFrame, anteil: float) -> np.ndarray:
    """Plätze, an denen HistData in mindestens diesem Anteil der Wochen eine Kerze hat."""
    wochen = max(1, round((hist.index[-1] - hist.index[0]).days / 7))
    zahl = pd.Series(platz(hist.index)).value_counts()
    return np.sort(zahl[zahl >= anteil * wochen].index.to_numpy())


# ---------------------------------------------------------------------------------------------------------------------
# Kerzen

def lies_capital(datei: pathlib.Path) -> pd.DataFrame:
    df = pd.read_csv(datei, index_col="utc", parse_dates=True)[[f"{x}_bid" for x in OHLC]].astype(float).dropna()
    df.columns = OHLC
    return df[~df.index.duplicated(keep="last")].sort_index()


def monat_aus(cap: pd.DataFrame, plaetze: np.ndarray, monat: str) -> pd.DataFrame:
    """Nur erlaubte Plätze, Uhr der HistData-Dateien, genau der eine Monat."""
    df = cap[np.isin(platz(cap.index), plaetze)].copy()
    df.index = pd.DatetimeIndex(datei_zeit(df.index), name="utc")
    ab = pd.Timestamp(monat + "-01")
    return df[(df.index >= ab) & (df.index < ab + pd.offsets.MonthBegin(1))]


def gefuellt(df: pd.DataFrame, plaetze: np.ndarray, monat: str) -> float:
    """Anteil der erlaubten Plätze des Monats, an denen eine Kerze steht."""
    ab = pd.Timestamp(monat + "-01")
    alle = pd.date_range(ab, ab + pd.offsets.MonthBegin(1), freq="5min", inclusive="left")
    utc = rd.echtes_utc(alle)
    soll = int(np.isin(platz(utc[~utc.isna()]), plaetze).sum())
    return len(df) / soll if soll else 0.0


def abgleich(hist: pd.DataFrame, cap: pd.DataFrame, g: dict) -> dict:
    """Beide Quellen auf denselben Kerzen (echtes UTC). Gibt die Zahlen und die nicht erfüllten Bedingungen zurück."""
    von, bis = max(hist.index[0], cap.index[0]), min(hist.index[-1], cap.index[-1])
    h, c = hist[von:bis], cap[von:bis]
    ix = h.index.intersection(c.index)
    if len(ix) < g["kerzen_mindestens"]:
        return {"gemeinsam": len(ix), "fehler": ["zu wenige gemeinsame Kerzen"]}
    x, y = h.loc[ix], c.loc[ix]
    ab = x["close"] - y["close"]
    spanne = lambda d: (d["high"].groupby(d.index.date).max() - d["low"].groupby(d.index.date).min())   # noqa: E731
    rx, ry = np.log(x["close"]).diff(), np.log(y["close"]).diff()
    korr = {k: float(rx.corr(ry.shift(k))) for k in (-12, -1, 0, 1, 12)}
    z = {"gemeinsam": len(ix), "fehlt_bei_capital": round(1 - len(ix) / len(h), 4),
         "abweichung": round(float((ab - ab.median()).abs().median() / (x["high"] - x["low"]).median()), 3),
         "tagesspanne": round(float((spanne(y) / spanne(x)).median()), 3), "korrelation": round(korr[0], 3)}
    fehler = []
    if z["fehlt_bei_capital"] > g["fehlt_hoechstens"]:
        fehler.append("zu viele Kerzen fehlen")
    if not z["abweichung"] <= g["abweichung_hoechstens"]:
        fehler.append("Kurse weichen zu stark ab")
    if not g["tagesspanne_von"] <= z["tagesspanne"] <= g["tagesspanne_bis"]:
        fehler.append("Tagesspanne passt nicht")
    if max(korr, key=lambda k: korr[k]) != 0:
        fehler.append("Uhr verschoben")
    return z | {"fehler": fehler}


# ---------------------------------------------------------------------------------------------------------------------

def uebernehmen(kurs: pathlib.Path, kerzen: pathlib.Path, monat: str, v: dict) -> dict:
    """Prüft alle Märkte, die HistData für den Monat nicht ganz hat, und schreibt erst, wenn alle bestehen."""
    monate, teil, akte = kurs / "monate", kurs / "monate" / "teil", kurs / "monate" / "quelle.json"
    alt = json.loads(akte.read_text(encoding="utf-8")) if akte.exists() else {}
    fertig, zahlen, probleme = {}, {}, []
    for sym, (epic, _klasse) in rd.MAERKTE.items():
        ziel = monate / f"{sym}_5min_{monat}.csv.gz"
        if not (kurs / f"{sym}_5min.csv.gz").exists() or (ziel.exists() and monat_vollstaendig(_letzte_kerze(ziel), monat)):
            continue
        basis = pd.read_csv(kurs / f"{sym}_5min.csv.gz", index_col=0, parse_dates=True)
        plaetze = erlaubte_plaetze(in_utc(basis[basis.index >= v["plaetze"]["ab"]]), v["plaetze"]["anteil_wochen"])
        quelle = kerzen / f"{epic}_MINUTE_5.csv.gz"
        if not quelle.exists():
            probleme.append(f"{sym}: keine Kerzen von Capital.com")
            continue
        cap = lies_capital(quelle)
        neu = monat_aus(cap, plaetze, monat)
        z = {"kerzen": len(neu), "gefuellt": round(gefuellt(neu, plaetze, monat), 3)}
        if z["gefuellt"] < v["monat"]["gefuellt_mindestens"] or not monat_vollstaendig(neu.index.max() if len(neu) else None, monat):
            probleme.append(f"{sym}: Monat bei Capital.com nicht vollständig ({z['gefuellt']:.0%})")
        rest = next((x for x in (teil / ziel.name, ziel) if x.exists()), None)
        if rest is not None:                               # HistData hat einen Teil des Monats, daran wird geprüft
            z["abgleich"] = abgleich(in_utc(pd.read_csv(rest, index_col=0, parse_dates=True)),
                                     cap[np.isin(platz(cap.index), plaetze)], v["abgleich"])
            probleme += [f"{sym}: {f}" for f in z["abgleich"]["fehler"]]
        elif sym not in alt.get("geprueft", []):
            probleme.append(f"{sym}: noch nie gegen HistData geprüft")
        fertig[sym], zahlen[sym] = neu, z
    if probleme:
        raise SystemExit("Nichts übernommen. " + ", ".join(probleme))
    for sym, neu in fertig.items():
        ziel = monate / f"{sym}_5min_{monat}.csv.gz"
        if ziel.exists():                                  # der Teilmonat von HistData bleibt aufgehoben
            teil.mkdir(exist_ok=True)
            if not (teil / ziel.name).exists():
                shutil.copyfile(ziel, teil / ziel.name)
        neu.to_csv(ziel, index_label="utc", compression="gzip")
    if fertig:
        geprueft = sorted({*alt.get("geprueft", []), *(s for s, z in zahlen.items() if "abgleich" in z)})
        akte.write_text(json.dumps({"geprueft": geprueft, "monate": {**alt.get("monate", {}), monat: zahlen}},
                                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return zahlen


def main(argv: list[str]) -> int:
    if argv == ["--festlegen"]:
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) != 3:
        raise SystemExit(__doc__)
    v = lade_vorab()
    zahlen = uebernehmen(pathlib.Path(argv[0]), pathlib.Path(argv[1]), argv[2], v)
    for sym, z in zahlen.items():
        print(sym, z)
    if zahlen:
        journal_add(f"schatten quelle {argv[2]}: {len(zahlen)} Märkte von Capital.com übernommen (suche/VORAB_schatten_quelle.yaml)")
    else:
        print("Nichts zu tun, HistData hat den Monat ganz.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
