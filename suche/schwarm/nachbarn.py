"""Andere Märkte fragen: gemeinsamer Fehlausbruch (Helfer "nachbarn" der Schwarm-Suche vom 22.12.2026).

Regel (Kauf spiegelbildlich): Eine volle 4-Std.-Kerze läuft über das alte Hoch (letzter fester Zickzack-Wendepunkt, 2 ATR) und schließt wieder
darunter. In denselben oder den zwei Kerzen davor hat auch mindestens die Hälfte der Nachbarn (Hochs minus Tiefs gezählt) ihr altes Hoch
berührt. Dann Verkauf zur nächsten erlaubten Fünf-Minuten-Kerze. Stop 3 ATR der 4-Std.-Kerzen, kein Ziel, Ausstieg nach 5 Handelstagen.
Nachbarn: Dollar-Paare untereinander (USD/JPY, USD/CAD, USD/CHF umgedreht), vier Indizes untereinander, Gold und Silber einander, dazu
EUR/USD und umgedreht USD/JPY. Vom Nachbarn zählen nur 4-Std.-Kerzen, die spätestens mit der eigenen fertig waren, höchstens 24 Std. alt.
Grund: Laufen alle Märkte einer Gruppe zugleich an ihre alten Marken, holt ein gemeinsamer Schub Stops ab und läuft oft zurück.
Bekannt vor 2024: Gewinnfaktor 1,07 (2016 bis 2020) und 1,02 (2021 bis 2023)."""
import numpy as np
from suche import chart_muster as cm, rueckblick as rb, zeitebenen as ze

G = ze.lade_vorab(False)["gemeinsam"]
STOP_ATR, HALTE_TAGE, ANTEIL, KERZEN = 3.0, 5, 0.5, 3
MIN5 = np.timedelta64(5, "m")
DOLLAR = {"EURUSD": 1, "GBPUSD": 1, "AUDUSD": 1, "NZDUSD": 1, "USDJPY": -1, "USDCAD": -1, "USDCHF": -1}
INDEX = {"SPXUSD": 1, "NSXUSD": 1, "UKXGBP": 1, "JPXJPY": 1}
METALL = {"XAUUSD": 1, "XAGUSD": 1}
NACHBARN = {s: {t: v * w for t, w in g.items() if t != s} for g in (DOLLAR, INDEX, METALL) for s, v in g.items()}
for _s in METALL:
    NACHBARN[_s].update({"EURUSD": 1, "USDJPY": -1})
MAERKTE = [*DOLLAR, *INDEX, *METALL]


def kerzen(m):
    """Volle 4-Std.-Kerzen mit ATR und den letzten festen Wendepunkten, je Kerze mit dem Stand ihres Schlusses."""
    if not hasattr(m, "_nb"):
        k = cm.nur_volle(ze._kerzen_4h(m, 0), 24)
        k["atr"] = rb._wilder(k["tr"], 14)
        z = ze.zickzack(k["H"], k["L"], k["atr"], 2.0)
        for name, typ in (("hoch", 1), ("tief", -1)):
            q = np.flatnonzero(z["typ"] == typ)
            nr = np.searchsorted(z["jf"][q], np.arange(len(k["C"])), side="right") - 1
            k[name] = np.where(nr >= 0, z["preis"][q][np.maximum(nr, 0)], np.nan)
        m._nb = k
    return m._nb


def beruehrt(n, zeit):
    """+1: lief in den letzten drei fertigen 4-Std.-Kerzen über sein altes Hoch, -1: unter sein altes Tief, 0: keins oder beides."""
    k = kerzen(n)
    b = (k["H"] > k["hoch"]).astype(int) - (k["L"] < k["tief"]).astype(int)
    b = np.clip(np.convolve(b, np.ones(KERZEN, int))[:len(b)], -1, 1)
    ende = n.t[k["b"]] + MIN5
    j = np.searchsorted(ende, zeit, side="right") - 1
    jj = np.maximum(j, 0)
    return np.where((j >= 0) & (zeit - ende[jj] <= np.timedelta64(24, "h")), b[jj], 0)


def signale(sym, lade):
    m = lade(sym); k = kerzen(m)
    zeit = m.t[k["b"]] + MIN5
    nb = np.mean(np.vstack([v * beruehrt(lade(s), zeit) for s, v in NACHBARN[sym].items()]), axis=0)
    seite = ((k["H"] > k["hoch"]) & (k["C"] < k["hoch"])).astype(int) - ((k["L"] < k["tief"]) & (k["C"] > k["tief"])).astype(int)
    sig = []
    for j in np.flatnonzero((seite != 0) & (seite * nb >= ANTEIL) & (k["atr"] > 0)):
        i0 = cm.einstieg(m, int(k["b"][j]) + 1, G, np.array([], dtype="datetime64[ns]"))
        if i0 < 0 or m.gpos[m.tix[i0]] < 1:
            continue
        gx = min(m.gpos[m.tix[i0]] + HALTE_TAGE, len(m.gi) - 1)
        sig.append({"i0": int(i0), "d": int(-seite[j]), "sd": float(STOP_ATR * k["atr"][j]), "zd": 0.0,
                    "t_max": m.t0[m.gi[gx]] + (m.t[i0] - m.t0[m.tix[i0]])})
    return sig
