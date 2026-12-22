"""Weg zur Marke: Oft getestete Marken brechen eher (Helfer "weg" der Schwarm-Suche vom 22.12.2026).

Regel: Eine Marke ist ein festes Hoch oder Tief des 4-Std.-Zickzacks (2 ATR). Ein neuer Wendepunkt näher als 0,25 ATR an einer lebenden Marke
gleicher Art ist dieselbe Marke. Sie stirbt, wenn eine Fünf-Minuten-Kerze 0,5 ATR dahinter schließt, oder nach 16.500 Kerzen (rund 60
Handelstage). Wurde sie schon mindestens zweimal berührt (auf 0,1 ATR heran, dazwischen mindestens 1 ATR weg), wird bei der nächsten
Berührung in Richtung des Durchbruchs gehandelt. Stop 1 Tages-ATR, kein Ziel, raus nach 288 Kerzen (24 Marktstunden). Keine Berührung von
16:55 bis 18:05 New York, kein Einstieg von 20:55 bis 23:05 UTC und von 17 bis 18 Uhr New York.
Grund (Osler, New York Fed): Hinter oft getesteten Marken sammeln sich Stops. Bricht die Marke, zahlen deren Besitzer den Schub.
Bekannt vor 2024: Gewinnfaktor 1,24 (2016 bis 2020) und 1,14 (2021 bis 2023). Der Unterschied kam nur von alten Tiefs, nicht von Hochs."""
import numpy as np
from suche import rueckblick as rb, zeitebenen as ze, chart_muster as cm
from suche.rueckblick import njit
MAERKTE = ["SPXUSD", "XAUUSD", "EURUSD", "USDJPY", "NSXUSD", "UKXGBP", "JPXJPY", "XAGUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDCAD", "USDCHF", "EURJPY", "GBPJPY"]
BERUEHRT = 2                    # frühere Berührungen mindestens
STOP_ATR, HALTE = 1.0, 288      # Tages-ATR, Fünf-Minuten-Kerzen

@njit(cache=True)
def _lauf(H, L, C, atr, ab, preis, typ, nymin, tol, weg, bruch, merge, leben):
    out = []
    M = len(preis); scharf = np.zeros(M, np.bool_); zahl = np.zeros(M, np.int64); q = 0; lebend = [0 for _ in range(0)]
    for i in range(len(C)):
        a = atr[i]
        if a > 0:
            neu = [0 for _ in range(0)]
            for k in lebend:
                s = typ[k]; h = H[i] if s > 0 else -L[i]; c = s * C[i]; p = s * preis[k]
                if i - ab[k] > leben: continue
                if scharf[k] and h >= p - tol * a:
                    if c <= p + bruch * a and not (1015 <= nymin[i] <= 1085): out.append((i, k, zahl[k]))
                    zahl[k] += 1; scharf[k] = False
                elif not scharf[k] and c <= p - weg * a: scharf[k] = True
                if c > p + bruch * a: continue
                neu.append(k)
            lebend = neu
        while q < M and ab[q] <= i:
            dopp = False
            for k in lebend:
                if typ[k] == typ[q] and abs(preis[k] - preis[q]) < merge * a: dopp = True
            if not dopp: scharf[q] = True; lebend.append(q)
            q += 1
    return out

def signale(sym, lade):
    m = lade(sym); k = cm.nur_volle(ze._kerzen_4h(m, 0), 24); atr4 = rb._wilder(k["tr"], 14)
    j = np.searchsorted(k["b"], np.arange(m.n), side="right") - 1
    a5 = np.nan_to_num(np.where(j >= 0, atr4[np.maximum(j, 0)], np.nan)); z = ze.zickzack(k["H"], k["L"], atr4, 2.0)
    sig = []
    for i, q, n in _lauf(m.h, m.l, m.c, a5, k["b"][z["jf"]], z["preis"], z["typ"], m.nymin, 0.1, 1.0, 0.5, 0.25, 16500):
        i0 = i + 1
        if n < BERUEHRT or i0 >= m.n - 1: continue
        g = m.gpos[m.tix[i0]]; u = int((m.t[i0] - m.t[i0].astype("datetime64[D]")) / rb.MIN)
        if g < 20 or not m.atr_vor[g] > 0 or 1255 <= u <= 1385 or 1020 <= m.nymin[i0] < 1080: continue
        sig.append({"i0": i0, "d": int(z["typ"][q]), "sd": float(STOP_ATR * m.atr_vor[g]), "zd": 0.0, "t_max": m.t[min(i0 + HALTE, m.n - 1)]})
    return sig
