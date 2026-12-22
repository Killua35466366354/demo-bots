"""Landkarte sicherer Lagen, das beste von 54 Fächern (Helfer "karte" der Schwarm-Suche vom 22.12.2026).

Regel (Verkauf spiegelbildlich): Zu jeder vollen Stunde Kauf, wenn der 4-Std.-Trend aufwärts zeigt (Schluss über der EMA 50, und die steigt), der Kurs im
oberen Drittel der Spanne vom alten Tief zum alten Hoch (oder darüber) steht, die 4-Std.-ATR über ihrem Mittel aus 120 Kerzen liegt und der Kurs
auf 30 Minuten mehr als 1,5 ATR unter der EMA 20 geschlossen hat. Ziel und Stop je 1 ATR der 4-Std.-Kerzen, spätestens nach 5 Handelstagen raus.
Kein Einstieg von 17 bis 18 Uhr New York und von 20:55 bis 23:05 UTC. Märkte: Spread höchstens 5 % der Strecke.
Grund: Im unruhigen Trend verkaufen viele einen schnellen Rücksetzer aus Angst. Wer dann kauft, stellt die Gegenseite.
Bekannt vor 2024: Gewinnfaktor 1,13 (2016 bis 2020) und 0,82 (2021 bis 2023)."""
import numpy as np, pandas as pd
from suche import rueckblick as rb, zeitebenen as ze, chart_muster as cm
CFG = ze.lade_vorab(False)
P = {**CFG["gemeinsam"], **CFG["regeln"]["ausbruch_fest"]}
MAERKTE = ["AUDNZD", "AUDUSD", "EURJPY", "EURUSD", "GBPJPY", "GBPNZD", "GBPUSD", "JPXJPY", "NSXUSD", "SPXUSD", "UKXGBP", "USDJPY", "XAUUSD"]
UEBER, STRECKE, TAGE = 1.5, 1.0, 5
def signale(sym, lade):
    m = lade(sym)
    g = ze.grosse_ebene(m, P)
    k = cm.nur_volle(ze._kerzen_4h(m, 0), int(P["min_kerzen"]))
    a4 = rb._wilder(k["tr"], 14); mit = pd.Series(a4).rolling(120).mean().to_numpy()
    j = np.maximum(np.searchsorted(k["b"], np.arange(m.n), side="right") - 1, 0)
    q = rb._kerzen(m, m.t.astype("datetime64[m]").astype(np.int64) // 30)
    x30 = (q["C"] - pd.Series(q["C"]).ewm(span=20, adjust=False).mean().to_numpy()) / rb._wilder(q["tr"], 14)
    ende = (m.t[q["b"]].astype("datetime64[m]").astype(np.int64) + 5) % 30
    j3 = np.searchsorted(np.where(ende == 0, q["b"], q["b"] + 1), np.arange(m.n), side="right") - 1
    x = np.where(j3 >= 0, x30[np.maximum(j3, 0)], np.nan)
    mi = m.t.astype("datetime64[m]").astype(np.int64) % 1440
    zeit = (mi % 60 == 0) & (m.ms17 >= 60) & ~((mi >= 1255) & (mi <= 1385)) & (m.gpos[m.tix] >= 1)
    aus = []
    with np.errstate(invalid="ignore", divide="ignore"):
        ort = (m.c - g["tief"]) / (g["hoch"] - g["tief"]); unruhig = (a4[j] > mit[j]) & (g["hoch"] > g["tief"]) & (g["atr"] > 0)
        for d in (1, -1):
            o = ort if d > 0 else 1 - ort
            da = (g["richtung"] == d) & (o > 2 / 3) & unruhig & (d * x < -UEBER)
            for i in np.flatnonzero(zeit & np.r_[False, da[:-1]]):
                if i >= m.n - 1: continue
                gx = min(m.gpos[m.tix[i]] + TAGE, len(m.gi) - 1); s = STRECKE * float(g["atr"][i - 1])
                aus.append({"i0": int(i), "d": d, "sd": s, "zd": s, "t_max": m.t0[m.gi[gx]] + (m.t[i] - m.t0[m.tix[i]])})
    return aus
