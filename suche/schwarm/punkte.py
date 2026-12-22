"""Lernende Punkte auf Einstiege an alten Hochs und Tiefs (Helfer "punkte" der Schwarm-Suche vom 22.12.2026).

Regel: Kandidaten sind Ausbruch, Rücklauf, Mitte und Fehlausbruch aus suche/zeitebenen.py in beide Richtungen, ohne den Filter der 4-Std.-Richtung und
der kleinen Ebenen (beides steckt als Merkmal drin). Stop und Ziel wie dort. Je Kandidat 21 Merkmale, bekannt bis zur Kerze vor dem Einstieg.
Eine Ridge-Regression schätzt daraus das Ergebnis in R. Für jedes Jahr lernt sie neu, nur aus Trades auf 19 Märkten, die vor dem 1. Januar
beendet waren. Genommen wird, was über der Grenze des besten Fünftels der alten Trades liegt.
Grund: Stops liegen gehäuft hinter alten Marken, nur manche Lagen lösen eine Welle aus, und die erkennt man vielleicht an der Lage.
Bekannt vor 2024: Gewinnfaktor 0,96 (2016 bis 2020) und 1,00 (2021 bis 2023)."""
import numpy as np, pandas as pd
from suche import rueckblick as rb, zeitebenen as ze, chart_muster as cm

CFG = ze.lade_vorab(False)
G = CFG["gemeinsam"]
_LAGER = {}
KEINE = np.array([], dtype="datetime64[ns]")
MAERKTE = ["SPXUSD", "NSXUSD", "UKXGBP", "JPXJPY", "XAUUSD", "EURUSD", "GBPUSD", "USDJPY"]
ARTEN = ("ausbruch", "ruecklauf", "mitte", "fehlausbruch")
LERN = ["AUDNZD", "AUDUSD", "EURCHF", "EURGBP", "EURJPY", "EURUSD", "GBPJPY", "GBPNZD", "GBPUSD", "JPXJPY", "NSXUSD", "NZDUSD",
        "SPXUSD", "UKXGBP", "USDCAD", "USDCHF", "USDJPY", "XAGUSD", "XAUUSD"]
LAM, ANTEIL, MIN_LERN = 20000.0, 0.2, 500                 # Schrumpfung, genommener Anteil, Trades mindestens zum Lernen
NAMEN = ("kosten", "trend4h", "steig4h", "trend30", "trend15", "trendtag", "tempo1h", "tempo24h", "tempo20t", "schwankung",
         "unruhe1h", "stopweite", "spanne", "zum_hoch", "alter", "vortag", "uhr_sin", "uhr_cos", "a_ruecklauf", "a_mitte",
         "a_fehlausbruch")


def _zuletzt(m, k, werte):
    """Je Fünf-Minuten-Kerze der Wert der letzten fertigen Kerze der Reihe k (Schluss in Kerze k['b'])."""
    j = np.searchsorted(k["b"], np.arange(m.n), side="right") - 1
    return [np.where(j >= 0, w[np.maximum(j, 0)], np.nan) for w in werte], j


def _klein_abstand(m, minuten, n=20):
    """Schluss der letzten fertigen kleinen Kerze minus ihre EMA, je Fünf-Minuten-Kerze (wie ze.kleine_ebene)."""
    k = rb._kerzen(m, m.t.astype("datetime64[m]").astype(np.int64) // minuten)
    ab = k["C"] - pd.Series(k["C"]).ewm(span=n, adjust=False).mean().to_numpy()
    ende = (m.t[k["b"]].astype("datetime64[m]").astype(np.int64) + 5) % minuten
    fertig = np.where(ende == 0, k["b"], k["b"] + 1)
    j = np.searchsorted(fertig, np.arange(m.n), side="right") - 1
    return np.where(j >= 0, ab[np.maximum(j, 0)], np.nan)


def tafel(m):
    """Alle Kandidaten eines Markts mit Merkmalen (bekannt bis Kerze i0-1) und Ergebnis R, nach Einstieg sortiert."""
    name = (m.sym, m.n, float(m.o.sum()), float(m.h.sum()), float(m.l.sum()), float(m.c.sum()), float(m.sp.sum()))
    if name in _LAGER:                                      # gleiche Kurse, gleiche Tafel
        return _LAGER[name]
    k = cm.nur_volle(ze._kerzen_4h(m, 0), int(G["min_kerzen"]))
    atr = rb._wilder(k["tr"], int(G["atr_n"]))
    ema = pd.Series(k["C"]).ewm(span=int(G["linie_4h"]), adjust=False).mean().to_numpy()
    vor5 = np.r_[np.full(5, np.nan), ema[:-5]]
    mittel = pd.Series(atr).rolling(120).mean().to_numpy()
    (e4, e4v, a4, am), j4 = _zuletzt(m, k, [ema, vor5, atr, mittel])
    ab30, ab15 = _klein_abstand(m, 30), _klein_abstand(m, 15)
    hh = pd.Series(m.h).rolling(12).max().to_numpy(); ll = pd.Series(m.l).rolling(12).min().to_numpy()
    etag = pd.Series(m.gc).ewm(span=50, adjust=False).mean().to_numpy()
    t_min = m.t.astype("datetime64[m]").astype(np.int64)
    ja = np.ones(m.n, bool)
    f30, f15 = ze._fertig_seit(m, 30), ze._fertig_seit(m, 15)
    zeilen, X = [], []
    for d in (1, -1):
        x = ze.lage(m, d, G)
        tr = {"ausbruch": ze._ausbruch(x["C"], x["O"], x["alt_hoch"], x["hoch_nr"], x["atr"], ja, ja, G["nah_atr"], G["stop_atr"]),
              "ruecklauf": ze._ruecklauf(x["C"], x["L"], x["alt_hoch"], x["hoch_nr"], x["atr"], ja, ja, x["ausloeser"], t_min,
                                         G["weg_atr"], G["beruehr_atr"], G["unter_atr"], G["nah_atr"], int(G["ruecklauf_frist_min"]), G["stop_atr"]),
              "mitte": ze._mitte(x["C"], x["alt_hoch"], x["alt_tief"], x["hoch_nr"], x["tief_nr"], x["hoch_ext"], x["tief_ext"], x["atr"],
                                 ja, ja, x["ausloeser"], G["mitte_von"], G["mitte_bis"], G["puffer_atr"]),
              "fehlausbruch": ze._fehlausbruch(x["C"], x["L"], x["alt_tief"], x["tief_nr"], x["atr"], ja, x["c30"], x["c15"], f30, f15,
                                               t_min, False, G["puffer_atr"], G["tiefer_atr"], int(G["fehl_frist_min"]))}
        for a, art in enumerate(ARTEN):
            for i, stop, ziel in tr[art]:
                i0 = cm.einstieg(m, int(i) + 1, G, KEINE)
                if i0 < 300:
                    continue
                g = m.gpos[m.tix[i0]]
                if g < 25 or not np.isfinite(m.atr_vor[g]):
                    continue
                q = i0 - 1                                  # letzte Kerze, die beim Einstieg bekannt ist
                A = a4[i]
                e = x["C"][q]
                sd = max(e - stop, G["stop_min_atr"] * A)
                zd = G["ziel_R"] * sd if not np.isfinite(ziel) else ziel - e
                if e <= stop or zd < G["ziel_min_R"] * sd or sd > G["stop_max_atr"] * A:
                    continue
                gx = min(g + int(G["halte_tage"]), len(m.gi) - 1)
                t_max = m.t0[m.gi[gx]] + (m.t[i0] - m.t0[m.tix[i0]])
                AT = m.atr_vor[g]
                w = 2 * np.pi * m.nymin[q] / 1440.0
                marke = x["hoch_ext"][q] if art in ("ausbruch", "ruecklauf", "mitte") else x["tief_ext"][q]
                X.append((m.sp[q] / sd, (e - d * e4[q]) / A, d * (e4[q] - e4v[q]) / A, d * ab30[q] / A, d * ab15[q] / A,
                          d * (m.gc[g - 1] - etag[g - 1]) / AT, (e - x["C"][q - 12]) / A, (e - x["C"][q - 288]) / A,
                          d * (m.gc[g - 1] - m.gc[g - 21]) / AT, np.log(A / am[q]), np.log((hh[q] - ll[q]) / A + 1e-3), sd / A,
                          min((x["alt_hoch"][q] - x["alt_tief"][q]) / A, 15.0), (x["alt_hoch"][q] - e) / A, np.log1p(max(j4[q] - marke, 0)),
                          (e - 0.5 * d * (m.gh[g - 1] + m.gl[g - 1])) / AT, np.sin(w), np.cos(w), float(a == 1), float(a == 2), float(a == 3)))
                zeilen.append((i0, d, sd, zd, t_max, a))
    X = np.array(X, float).reshape(-1, len(NAMEN))
    i0 = np.array([z[0] for z in zeilen], np.int64)
    s = np.lexsort((np.array([z[5] for z in zeilen]), i0)) if len(i0) else np.array([], int)
    X, i0 = X[s], i0[s]
    d = np.array([zeilen[q][1] for q in s], np.int64)
    sd, zd = (np.array([zeilen[q][w] for q in s], float) for w in (2, 3))
    t_max = np.array([zeilen[q][4] for q in s], "datetime64[ns]")
    gut = np.isfinite(X).all(1)
    X, i0, d, sd, zd, t_max = X[gut], i0[gut], d[gut], sd[gut], zd[gut], t_max[gut]
    i0r = np.minimum(i0, m.n - 2)
    ex, pnl, ein = rb._viele(m.o, m.h, m.l, m.c, m.sp, i0r, d, sd, zd, m.kerze_ab(t_max), np.ones(len(d)), CFG["kosten"]["rutschen_spread"])
    R = (pnl - rb.gebuehr(m, CFG, d, ein, i0r, ex)) / sd
    T = {"X": X, "i0": i0, "d": d, "sd": sd, "zd": zd, "t_max": t_max, "R": R, "ein": m.t[i0r], "aus": m.t[ex], "fertig": ex < m.n - 1}
    _LAGER[name] = T
    return T


def _lern(X, y):
    mi, st = X.mean(0), X.std(0) + 1e-9
    Z = np.clip((X - mi) / st, -3, 3)
    zm = Z.mean(0)
    b = np.linalg.solve((Z - zm).T @ (Z - zm) + LAM * np.eye(X.shape[1]), (Z - zm).T @ (y - y.mean()))
    return lambda N: y.mean() + (np.clip((N - mi) / st, -3, 3) - zm) @ b


def punkte(sym, lade):
    """Je Kandidat Punkte und ja/nein. Für jedes Jahr lernt das Modell nur aus Trades, die vor dem 1. Januar beendet waren."""
    alle = {s: tafel(lade(s)) for s in LERN}
    T = alle[sym]
    pkt, ja = np.full(len(T["i0"]), np.nan), np.zeros(len(T["i0"]), bool)
    jahr = T["ein"].astype("datetime64[Y]").astype(int) + 1970
    for j in np.unique(jahr):
        grenze = np.datetime64(f"{j}-01-01")
        wahl = {s: (t["aus"] < grenze) & t["fertig"] for s, t in alle.items()}
        X = np.concatenate([t["X"][wahl[s]] for s, t in alle.items()])
        y = np.clip(np.concatenate([t["R"][wahl[s]] for s, t in alle.items()]), -1.5, 2.5)
        if len(y) < MIN_LERN:
            continue
        f = _lern(X, y)
        w = np.flatnonzero(jahr == j)
        pkt[w] = f(T["X"][w])
        ja[w] = pkt[w] > np.quantile(f(X), 1 - ANTEIL)
    return T, pkt, ja


def signale(sym, lade):
    T, pkt, ja = punkte(sym, lade)
    sig, schon = [], set()
    for i0, _, q in sorted((T["i0"][q], -pkt[q], q) for q in np.flatnonzero(ja)):          # gleiche Kerze: die Fassung mit mehr Punkten
        if i0 in schon:
            continue
        schon.add(i0)
        sig.append({"i0": int(i0), "d": int(T["d"][q]), "sd": float(T["sd"][q]), "zd": float(T["zd"][q]), "t_max": T["t_max"][q]})
    return sig
