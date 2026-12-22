"""Ruhe vor dem Ausbruch (Helfer "ruhe" der Schwarm-Suche vom 22.12.2026).

Regel (Verkauf spiegelbildlich): Ruhige Zone sind Hoch und Tief der letzten 12 vollen 4-Std.-Kerzen vor der aktuellen, höchstens 0,75-mal so breit wie
der Median der letzten 720. Auch die letzten 3 Kerzen davor waren im Schnitt schmaler als der Median derselben Uhrzeit der letzten 60 Tage. Das
alte Hoch der 120 Kerzen davor liegt 0,5 bis 3 Tages-ATR über dem Rand der Zone. Schließt die aktuelle Kerze über dem Rand (die davor noch nicht),
Kauf zur nächsten Fünf-Minuten-Kerze (zwischen 16:55 und 19:00 New York erst danach, höchstens 180 Minuten später, sonst kein Trade). Stop am
unteren Rand der Zone, kein Trade, wenn der näher als 0,3 Zonenbreiten liegt. Kein Ziel, Schluss nach 3 Handelstagen zur selben Uhrzeit.
Grund: Wer auf Seitwärts gesetzt hat, muss eindecken, und bis zum alten Hoch liegt kaum Angebot im Weg.
Bekannt vor 2024: Gewinnfaktor 1,23 (2016 bis 2020) und 0,77 (2021 bis 2023)."""
import numpy as np, pandas as pd
from suche import zeitebenen as ze
MAERKTE = ["AUDNZD", "AUDUSD", "EURCHF", "EURGBP", "EURJPY", "EURUSD", "GBPJPY", "GBPNZD", "GBPUSD", "NZDUSD", "USDCAD", "USDCHF",
           "USDJPY", "JPXJPY", "NSXUSD", "SPXUSD", "UKXGBP", "XAGUSD", "XAUUSD"]
ZONE, UEBLICH, ENG = 12, 720, 0.75        # Kerzen der Zone, Kerzen fuer die uebliche Breite, hoechstens so breit
KLEIN_N, KLEIN = 3, 1.0                   # letzte Kerzen vor dem Ausbruch, im Schnitt schmaler als ueblich zur Uhrzeit
ALT, LUFT = 120, (0.5, 3.0)               # Kerzen fuer das alte Hoch, Abstand Zonenrand zum alten Hoch in Tages-ATR
TAGE = 3                                  # Handelstage halten


def _erste_kerze(m, i):
    while i < m.n - 1 and 1015 <= m.nymin[i] < 1140:
        i += 1
    return i


def signale(sym, lade):
    m = lade(sym)
    k = ze.cm.nur_volle(ze._kerzen_4h(m, 0), 24)
    H, L, C, a, b = k["H"], k["L"], k["C"], k["a"], k["b"]; n = len(C)
    g = m.gpos[m.tix[b]]; atr = np.where(g > 0, m.atr_vor[np.maximum(g, 0)], np.nan)
    uhr, normal = m.nymin[a] // 240, np.full(n, np.nan)
    for q in np.unique(uhr):
        z = uhr == q
        normal[z] = pd.Series((H - L)[z]).rolling(60, min_periods=30).median().shift(1).to_numpy()
    klein = pd.Series((H - L) / normal).rolling(KLEIN_N).mean().shift(1).to_numpy()
    oben = pd.Series(H).rolling(ZONE).max().shift(1).to_numpy(); unten = pd.Series(L).rolling(ZONE).min().shift(1).to_numpy()
    breite = oben - unten; eng = breite / pd.Series(breite).rolling(UEBLICH).median().to_numpy()
    aus = []
    for d in (1, -1):
        alt = (pd.Series(H).rolling(ALT).max() if d > 0 else pd.Series(L).rolling(ALT).min()).shift(ZONE + 1).to_numpy()
        rand, stop = (oben, unten) if d > 0 else (unten, oben)
        luft, bruch = d * (alt - rand) / atr, d * (C - rand) > 0
        ok = bruch & ~np.r_[False, bruch[:-1]] & (eng < ENG) & (klein < KLEIN) & (luft >= LUFT[0]) & (luft <= LUFT[1])
        for j in np.flatnonzero(ok):
            i0 = _erste_kerze(m, int(b[j]) + 1)
            if i0 >= m.n - 1 or m.t[i0] - m.t[b[j]] > np.timedelta64(180, "m") or m.gpos[m.tix[i0]] < 1:
                continue
            sd = d * (m.o[i0] - stop[j])
            if sd <= 0.3 * breite[j]:                     # Kurs ist schon in die Zone zurueckgesprungen
                continue
            gx = m.gpos[m.tix[i0]] + TAGE
            t_max = m.t0[m.gi[gx]] + (m.t[i0] - m.t0[m.tix[i0]]) if gx < len(m.gi) else m.t[-1] + np.timedelta64(10, "D")
            aus.append({"i0": i0, "d": d, "sd": float(sd), "zd": 0.0, "t_max": t_max})
    return aus
