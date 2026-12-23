"""Zukunfts-Probe für den Rückblick-Rechner: Ändern spätere Kurse alte Trades? (VK-42, 23.12.2026)

Ein Rückblick ist wertlos, wenn eine Regel heimlich etwas nutzt, das zum Zeitpunkt des Trades noch nicht bekannt war. Diese
Probe sucht das, ohne den Code der Regel zu lesen. Sie zieht Einstiege aus 2024 bis 2026. Zum Zeitpunkt T eines Einstiegs
ersetzt sie alles, was danach kommt, durch andere Kurse (gespiegelt und 1,7-mal so stark). Dasselbe macht sie mit VIX,
Zinsen, DIX und Funding, soweit ihr Wert bei T noch nicht feststand. Dann rechnet dieselbe Fassung noch einmal. Ein ehrlicher
Rechner zeigt bis T genau dieselben Trades.

Urteil je Fassung:
    in Ordnung            nichts weicht ab
    sieht in die Zukunft  ein Trade vor T ist anders. Die Rechnung gilt nicht.
    nachsehen             nur der Einstieg bei T selbst ist anders. Bei einer Stop-Order ist das richtig, denn erst die
                          laufende Kerze zeigt, ob der Kurs die Marke berührt. Bei einem Kauf zur Eröffnung ist es ein Fehler.

Die Probe ändert keine Regel, rechnet kein Ergebnis und sendet nichts. Sie fängt Fehler im Rechner, keine falschen Kursdaten
und keine Regel, die nach dem Ergebnis ausgesucht wurde.

Aufruf:
    python -m suche.schatten daten /mnt/project-files/strategie-suche/daten <Arbeit>      Arbeitsordner bauen
    python -m suche.zukunft_probe <Arbeit> <Ziel.csv> [--je 40] [--nur <Teil des Namens>]
"""
from __future__ import annotations

import argparse
import contextlib
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from suche import grosse_runde as gr
from suche import schatten as sch

RUNDEN = ("rueckblick", "youtube_runde", "youtube_runde2", "notizen_runde", "grosse_runde", "grosse_runde2", "trade_notizen")
FENSTER, MITTE = ("2024-01-01", "2026-10-30"), "2025-06-01"
EIN = ["markt", "ein_utc", "richtung", "einstieg", "stop_abstand", "ziel_abstand"]
AUS = [*EIN, "aus_utc", "R"]
STAERKE = 1.7                                            # gespiegelt allein ließe jede Schwankung, wie sie ist


def andere_kurse(d: dict, T: np.datetime64) -> dict:
    """Die Kerzen eines Markts, ab T durch andere ersetzt. Die Eröffnung der Kerze bei T bleibt, sie ist bei T bekannt."""
    i = int(np.searchsorted(d["t"], T))
    if i == 0 or i >= len(d["t"]):
        return dict(d)
    p0 = d["o"][i] if d["t"][i] == T else d["c"][i - 1]
    neu = {k: d[k].copy() for k in "ohlc"}
    for ziel, quelle in (("o", "o"), ("c", "c"), ("h", "l"), ("l", "h")):         # gespiegelt wird aus dem Tief das Hoch
        neu[ziel][i:] = p0 * np.exp(-STAERKE * np.log(d[quelle][i:] / p0))
    return {**d, **neu}


def andere_reihe(d: np.ndarray, w: np.ndarray, T: np.datetime64) -> np.ndarray:
    """Tageswerte (VIX, Zinsen, DIX), ab T durch andere ersetzt. Der Wert eines Tages steht um 17 Uhr New York fest."""
    ny = pd.Timestamp(T).tz_localize("UTC").tz_convert("America/New_York")
    heute = np.datetime64(ny.date())
    return np.where(d >= heute if ny.hour < 17 else d > heute, w * 1.5 + 0.7, w)


@contextlib.contextmanager
def zukunft_ab(T: np.datetime64 | None, speicher: dict):
    """In diesem Block sehen die Runden ab T andere Kurse. speicher hält die Kerzen, damit nicht jeder Schnitt neu liest."""
    lade, fred, funding = np.load, gr.fred, gr.funding

    def kerzen(pfad, *a, **k):
        pfad = pathlib.Path(pfad)
        if pfad not in speicher:
            z = lade(pfad, *a, **k)
            speicher[pfad] = {n: z[n] for n in z.files}
        return dict(speicher[pfad]) if T is None else andere_kurse(speicher[pfad], T)

    def reihe(name):
        d, w = fred(name)
        return (d, w) if T is None else (d, andere_reihe(d, w, T))

    def satz(name):
        d, w = funding(name)
        return (d, w) if T is None else (d, np.where(d > T, 0.0004 - w, w))

    np.load, gr.fred, gr.funding = kerzen, reihe, satz
    try:
        yield
    finally:
        np.load, gr.fred, gr.funding = lade, fred, funding


def anders(a: pd.DataFrame, b: pd.DataFrame, spalten: list[str]) -> int:
    """Zahl der Trades, die nur auf einer Seite stehen (Zahlen auf 9 Stellen)."""
    def menge(t):
        return {tuple(round(x, 9) if isinstance(x, float) else x for x in z) for z in t[spalten].itertuples(index=False)}
    return len(menge(a) ^ menge(b))


def probe(arbeit: pathlib.Path, rechne, cfg: dict, je: int, saat: int = 42, fenster=FENSTER, mitte: str = MITTE) -> pd.DataFrame:
    """Eine Zeile je Schnitt. rechne ist die Rechnung der Runde (suche.schatten.runde), cfg hat nur eine Fassung."""
    speicher: dict = {}

    def trades(T):
        with zukunft_ab(T, speicher):
            return rechne(arbeit, cfg, None, fenster, mitte, mit_zwillingen=False)[1]

    voll = trades(None)
    if voll.empty:
        return pd.DataFrame()
    zeiten = np.unique(voll["ein_utc"].to_numpy())
    zeiten = np.sort(np.random.default_rng(saat).choice(zeiten, min(je, len(zeiten)), replace=False))
    out = []
    for T in zeiten:
        neu = trades(T)
        if neu.empty:
            neu = voll.iloc[:0]
        teil = {n: [x[maske(x)] for x in (voll, neu)] for n, maske in {
            "zu": lambda x: x["aus_utc"].to_numpy() < T, "vor": lambda x: x["ein_utc"].to_numpy() < T,
            "jetzt": lambda x: x["ein_utc"].to_numpy() == T, "nach": lambda x: x["ein_utc"].to_numpy() > T}.items()}
        out.append({"T": pd.Timestamp(T), "trades_vor": len(teil["vor"][0]), "anders_zu": anders(*teil["zu"], AUS),
                    "anders_vor": anders(*teil["vor"], EIN), "anders_jetzt": anders(*teil["jetzt"], EIN),
                    "anders_nach": anders(*teil["nach"], EIN)})
    return pd.DataFrame(out)


def urteil(p: pd.DataFrame) -> str:
    if p.empty:
        return "keine Trades"
    if p["anders_zu"].sum() + p["anders_vor"].sum():
        return "sieht in die Zukunft"
    return "nachsehen" if p["anders_jetzt"].sum() else "in Ordnung"


def fassungen() -> list[tuple[str, str, dict]]:
    """(Runde, Fassung, cfg mit nur dieser Fassung) aller Runden, dazu der 4-Std.-Ausbruch auf Gold (Bot gold-ausbruch4h)."""
    out = []
    for r in RUNDEN:
        cfg = sch.zusatz_cfg(sch.lade_zusatz(False), False) if r == "trade_notizen" else sch.runde(r)[0](False)
        alle = dict(cfg["varianten"])
        if r == "rueckblick":
            alle["ausbruch4h_gold"] = {"regel": "ausbruch4h", "maerkte": ["XAUUSD"]}
        out += [(r, n, {**cfg, "varianten": {n: v}}) for n, v in alle.items()]
    return out


def _eine(auftrag) -> pd.DataFrame:
    arbeit, r, n, cfg, je = auftrag
    with sch.fremde_reihen(arbeit):
        p = probe(arbeit, sch.runde(r)[1], cfg, je)
    return p.assign(runde=r, fassung=n)


def main(argv: list[str]) -> int:
    a = argparse.ArgumentParser(prog="python -m suche.zukunft_probe")
    a.add_argument("arbeit", type=pathlib.Path)
    a.add_argument("ziel", type=pathlib.Path)
    a.add_argument("--je", type=int, default=40, help="Einstiege je Fassung")
    a.add_argument("--nur", default="", help="nur Fassungen, deren Name das enthält")
    x = a.parse_args(argv)
    auftraege = [(x.arbeit, r, n, c, x.je) for r, n, c in fassungen() if x.nur in f"{r}:{n}"]
    teile, schlecht = [], 0
    with ProcessPoolExecutor() as pool:
        for (_, r, n, _, _), p in zip(auftraege, pool.map(_eine, auftraege)):
            u = urteil(p)
            schlecht += u == "sieht in die Zukunft"
            teile.append(p)
            print(f"{r}:{n}: {len(p)} Schnitte, {u}", flush=True)
    pd.concat(teile).to_csv(x.ziel, index=False)
    return 1 if schlecht else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
