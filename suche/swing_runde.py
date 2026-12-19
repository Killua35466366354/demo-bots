"""Swing-Runde vom 19.12.2026: Kirons Idee "am letzten Tief kaufen, am letzten Hoch verkaufen, nach 2 bis 3 Kerzen
wieder raus" auf Stunden- und 4-Stunden-Kerzen.

Regeln: suche/VORAB_swing_runde.yaml, versiegelt im Protokoll, bevor mit Kursen ab 2024 gerechnet wurde. Die Rechnung
(Kosten, höchstens ein Trade je Markt, Zwillinge, Hürden, Holm) ist die von suche/rueckblick.py über
suche/grosse_runde.py. Neu ist hier nur, woher die Einstiege kommen:

- Stunden- oder 4-Std.-Kerzen aus den 5-Minuten-Kerzen (4 Std. wie die Regel ausbruch4h in suche/rueckblick.py).
- Ein Swing-Tief ist eine Kerze, deren Tief tiefer liegt als die Tiefs der zwei Kerzen davor und nicht höher als die
  Tiefs der zwei Kerzen danach. Es steht fest, wenn die zweite Kerze danach fertig ist. Swing-Hoch spiegelbildlich.
- Das letzte feste Swing-Tief gilt, bis ein neueres feststeht. Berührt eine 5-Minuten-Kerze es von oben, wird zur
  Eröffnung der nächsten 5-Minuten-Kerze gekauft (Marktorder). Jedes Swing-Tief gibt höchstens einen Trade.
  Verkauf am letzten Swing-Hoch spiegelbildlich.
- Ziel ist das letzte feste Swing-Hoch (beim Kauf), wenn es über dem Einstieg liegt. Stop ein ATR (14, Wilder) der
  Kerzen. Spätester Ausstieg nach 2 oder 3 Kerzen der eigenen Zeitebene.

Aufruf:
    python -m suche.swing_runde --festlegen                 schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.swing_runde entwicklung <Arbeit>        nur Kurse bis Ende 2023, prüft das Programm, kein Ergebnis
    python -m suche.swing_runde probelauf <Arbeit> <Saat>   ganze Rechnung auf erfundenen Märkten ohne Vorteil
    python -m suche.swing_runde rechnen <Arbeit>            die Rechnung (nur mit passender Prüfsumme)

Die Kursdateien baut python -m suche.rueckblick_daten <Arbeit> SPXUSD NSXUSD GRXEUR UKXGBP JPXJPY XAUUSD EURUSD GBPUSD
USDJPY.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_swing_runde.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_swing_runde"
KEY = "VORAB_swing_runde sha256 "
MIN = rb.MIN


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["swing_runde"]


def kerzen(m, minuten: int) -> dict:
    """Stunden-Kerzen ab 17:00 New York oder 4-Std.-Kerzen ab 18:00 New York (die Stunde 17 bis 18 Uhr zählt dort zur
    Kerze ab 14 Uhr, wie ausbruch4h). Dazu Schlusszeit (Ende der letzten 5-Minuten-Kerze) und ATR 14 nach Wilder."""
    if minuten == 240:
        ms18 = (m.nymin - 18 * 60) % 1440
        tag18 = (m.t - ms18.astype("timedelta64[m]")).astype("datetime64[D]").astype(np.int64)
        schluessel = tag18 * 6 + ms18 // 240
    elif minuten == 60:
        schluessel = m.tix.astype(np.int64) * 24 + m.ms17 // 60
    else:
        raise SystemExit(f"Zeitebene {minuten} Minuten gibt es in dieser Runde nicht")
    k = rb._kerzen(m, schluessel)
    k["schluss"] = m.t[k["b"]] + 5 * MIN
    return k


def swings(H: np.ndarray, L: np.ndarray, voll: np.ndarray, flanke: int) -> tuple[np.ndarray, np.ndarray]:
    """Indizes der Swing-Tiefs und Swing-Hochs. Tief j: L[j] kleiner als die flanke Tiefs davor und nicht größer als die
    flanke Tiefs danach, alle 2*flanke+1 Kerzen voll. Hoch spiegelbildlich."""
    n = len(L)
    tief, hoch = [], []
    for j in range(flanke, n - flanke):
        if not voll[j - flanke:j + flanke + 1].all():
            continue
        links_l, rechts_l = L[j - flanke:j], L[j + 1:j + flanke + 1]
        if L[j] < links_l.min() and L[j] <= rechts_l.min():
            tief.append(j)
        links_h, rechts_h = H[j - flanke:j], H[j + 1:j + flanke + 1]
        if H[j] > links_h.max() and H[j] >= rechts_h.max():
            hoch.append(j)
    return np.array(tief, np.int64), np.array(hoch, np.int64)


def _letzter_fester(fest_ab: np.ndarray, werte: np.ndarray, i: int) -> float:
    """Wert des letzten Swings, der vor der 5-Minuten-Kerze i feststand (fest_ab ist die erste Kerze danach)."""
    k = int(np.searchsorted(fest_ab, i, side="right")) - 1
    return float(werte[k]) if k >= 0 else np.nan


def regel_swing(m, cfg: dict, p: dict, termine: np.ndarray) -> list[dict]:
    minuten, flanke = int(p["kerze_min"]), int(p["flanke"])
    k = kerzen(m, minuten)
    voll = k["n"] >= int(p["min_kerzen"])
    atr = rb._wilder(k["tr"], int(p["atr_n"]))
    H, L = k["H"], k["L"]
    j_tief, j_hoch = swings(H, L, voll, flanke)
    # fest ab: erste 5-Minuten-Kerze nach dem Schluss der Kerze j + flanke
    fest_tief = k["b"][j_tief + flanke] + 1
    fest_hoch = k["b"][j_hoch + flanke] + 1
    w_tief, w_hoch = L[j_tief], H[j_hoch]
    kerze_von = np.searchsorted(k["a"], np.arange(m.n), side="right") - 1      # Kerze jeder 5-Minuten-Kerze
    halte = np.timedelta64(int(p["halte_kerzen"]) * minuten, "m")
    sperre_a, sperre_b = p["sperre_utc"]
    sig = []
    for d, fest, wert, fest_ziel, wert_ziel, kurs in ((1, fest_tief, w_tief, fest_hoch, w_hoch, m.l),
                                                      (-1, fest_hoch, w_hoch, fest_tief, w_tief, m.h)):
        bis = np.r_[fest[1:], m.n]                                              # gilt, bis der nächste feststeht
        for s in range(len(fest)):
            a, b = int(fest[s]), int(min(bis[s], m.n - 1))
            if a >= b:
                continue
            seg = kurs[a:b]
            treffer = np.flatnonzero(seg <= wert[s]) if d > 0 else np.flatnonzero(seg >= wert[s])
            if not len(treffer):
                continue
            i = a + int(treffer[0])
            i0 = i + 1
            if i0 >= m.n - 1 or m.tix[i0] != m.tix[i] or m.ms17[i0] < 60:
                continue
            utc_min = int((m.t[i0] - m.t[i0].astype("datetime64[D]")) / MIN)
            if sperre_a <= utc_min <= sperre_b:
                continue
            if len(termine) and np.min(np.abs((termine - m.t[i0]) / MIN)) <= p["termin_sperre_min"]:
                continue
            g = m.gpos[m.tix[i0]]
            if g < 1:
                continue
            if p["nur_mit_tagestrend"] and m.trend_vor[g] != d:
                continue
            jk = int(kerze_von[i0]) - 1                                         # letzte fertige Kerze vor dem Einstieg
            if jk < 0 or not np.isfinite(atr[jk]) or k["b"][jk] >= i0:
                continue
            sd = float(p["stop_atr"] * atr[jk])
            ziel = _letzter_fester(fest_ziel, wert_ziel, i0 - 1)
            zd = float((ziel - m.o[i0]) * d) if np.isfinite(ziel) else 0.0       # vom Bid beim Einstieg wie in _trade
            sig.append({"i0": int(i0), "d": d, "sd": sd, "zd": zd if zd > 0 else 0.0, "t_max": m.t[i0] + halte})
    return sig


def signale(regel: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    p = cfg["regeln"][regel]
    if p["art"] == "swing":
        return regel_swing(m, cfg, p, termine)
    raise SystemExit(f"unbekannte Art {p['art']} in Regel {regel}")


def rechne(arbeit: pathlib.Path, cfg: dict, bis, fenster, mitte, saat=None):
    alt = gr.signale
    gr.signale = signale
    try:
        return gr.rechne(arbeit, cfg, bis, fenster, mitte, saat=saat)
    finally:
        gr.signale = alt


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    if modus == "entwicklung":
        cfg = lade_vorab(pruefen=False)
        cfg["varianten"] = {n: {**v, "maerkte": [s for s in v["maerkte"] if s != "GRXEUR"]} for n, v in cfg["varianten"].items()}
        erg, tr = rechne(arbeit, cfg, "2023-12-31T23:59", ("2021-03-01", "2023-12-29"), "2022-08-01")
        ziel, kopf = arbeit / "entwicklung_swing", {"modus": "entwicklung, nur Kurse bis Ende 2023, kein Ergebnis"}
    elif modus == "probelauf":
        cfg = lade_vorab(pruefen=False)
        saat = int(argv[2])
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat)
        ziel, kopf = arbeit / f"probelauf_swing_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
    elif modus == "rechnen":
        cfg = lade_vorab(pruefen=True)
        if pathlib.Path(str(ERGEBNIS) + ".json").exists():
            raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"])
        ziel = ERGEBNIS
        kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": f}
    else:
        raise SystemExit(__doc__)
    gr.zusatz(tr, erg)
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    if modus == "rechnen":
        rb.schreibe(erg, tr, cfg, arbeit / "ergebnis_swing_runde", kopf)
    for n, e in erg.items():
        z, x = e.get("zufall", {}), e.get("zusatz", {})
        print(f"{n:16s} {e.get('trades', 0):5d} T  {e.get('trades_je_woche')}/Wo  GF {e.get('gewinnfaktor')}  "
              f"rob {e.get('gewinnfaktor_robust')}  Summe {e.get('summe_R')}  Treffer {e.get('trefferquote')}  "
              f"H {e.get('haelfte_1', {}).get('gewinnfaktor')}/{e.get('haelfte_2', {}).get('gewinnfaktor')}  "
              f"2026 {e.get('jahr_2026', {}).get('gewinnfaktor')}  Zufall {z.get('geschlagen_pct')} %  z {z.get('z')}  "
              f"größter Verlust {x.get('groesster_verlust_R')}  -> {e.get('urteil')} {e.get('durchgefallen_bei', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
