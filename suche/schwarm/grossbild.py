"""Großes Bild: Falle am Halbjahres-Extrem (Helfer "grossbild" der Schwarm-Suche vom 22.12.2026).

Regel (spiegelbildlich, 13 Währungspaare): Merke höchstes Hoch und tiefstes Tief der letzten 120 Handelstage, mindestens 5 Handelstage alt. Geht der Kurs
darüber (darunter, je Marke höchstens ein Bruch in 5 Handelstagen) und schließt binnen 5 Handelstagen eine 30-Minuten-Kerze wieder in der alten
Spanne, dann Handel zurück in die Spanne (höchstens 120 Minuten nach dieser Kerze, sonst kein Trade). Stop 0,1 Tages-ATR hinter dem äußersten
Kurs seit dem Bruch, mindestens 0,5 Tages-ATR. Kein Ziel, Ausstieg nach 20 Handelstagen.
Grund: Bleibt eine Währung nicht über dem Halbjahres-Hoch, müssen die späten Käufer wieder verkaufen. Sie zahlen den Gewinn.
Bekannt vor 2024: Gewinnfaktor 1,11 (2016 bis 2020) und 0,90 (2021 bis 2023)."""
import numpy as np, pandas as pd
from suche import rueckblick as rb

MAERKTE = ["AUDNZD", "AUDUSD", "EURCHF", "EURGBP", "EURJPY", "EURUSD", "GBPJPY", "GBPNZD", "GBPUSD", "NZDUSD", "USDCAD", "USDCHF", "USDJPY"]
SPANNE, ALT, FRIST, STOP_MIN, PUFFER, HALTE = 120, 5, 5, 0.5, 0.1, 20


def signale(sym, lade):
    m = lade(sym)
    k = rb._kerzen(m, m.t.astype("datetime64[m]").astype(np.int64) // 30)
    voll = k["n"] >= 3
    H, L, C, b = (k[x][voll] for x in ("H", "L", "C", "b"))
    tag = m.gpos[m.tix[b]]                                              # gültiger Handelstag der Kerze, -1 heißt keiner
    sig = []
    for d in (1, -1):                                                   # Sicht des Trades: für d=1 das alte Tief, für d=-1 das alte Hoch
        X, S = (L, C) if d > 0 else (-H, -C)
        E = pd.Series(m.gl if d > 0 else -m.gh)
        marken = E.rolling(SPANNE).min().shift(1).to_numpy()            # bis zum Vortag
        frisch = E.rolling(ALT).min().shift(1).to_numpy()
        aktiv, letzter = False, -10**9
        for j in range(len(C)):
            g = tag[j]
            if g < SPANNE:
                continue
            if not aktiv:
                if not (X[j] < marken[g] and frisch[g] > marken[g] and g - letzter > 5):
                    continue
                aktiv, marke, ext, start, letzter = True, marken[g], X[j], g, g
            ext = min(ext, X[j])
            if S[j] <= marke:
                if g - start >= FRIST:
                    aktiv = False
                continue
            aktiv = False
            atr, i0 = m.atr_vor[g], b[j] + 1
            if i0 >= m.n - 1 or m.t[i0] - m.t[b[j]] > np.timedelta64(120, "m") or m.gpos[m.tix[i0]] < 1:
                continue
            g0 = m.gpos[m.tix[i0]]
            aus = m.t0[m.gi[min(g0 + HALTE, len(m.gi) - 1)]] + (m.t[i0] - m.t0[m.tix[i0]])
            sd = max(d * m.o[i0] - ext + PUFFER * atr, STOP_MIN * atr)
            sig.append({"i0": int(i0), "d": d, "sd": float(sd), "zd": 0.0, "t_max": aus})
    return sig
