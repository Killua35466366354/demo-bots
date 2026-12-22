"""Zeitebenen-Runde: 4 Stunden, 30, 15 und 5 Minuten zusammen lesen, an alten Hochs und Tiefs handeln.

Regeln stehen in suche/VORAB_zeitebenen.yaml und werden hier nur ausgeführt. Kirons Nachricht vom 22.12.2026 16:58 UTC.
Vier Einstiege (Ausbruch, Rücklauf, Mitte, Fehlausbruch) mal drei Ausstiege (fest, sichern, abwarten), dazu dieselben
Einstiege ohne den Blick auf 30 und 15 Minuten als Kontrolle.

    python -m suche.zeitebenen kosten <Arbeit>                Signale je Jahr und Kosten je Trade, ohne Ergebnis
    python -m suche.zeitebenen probelauf <Arbeit> <Saat>      Lauf auf erfundenen Märkten ohne Vorteil
    python -m suche.zeitebenen --festlegen                    schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.zeitebenen rechnen <Arbeit>               die Rechnung (nur mit passender Prüfsumme, nur einmal)
    python -m suche.zeitebenen startzeiten <Arbeit>           danach die Auskunft mit verschobenen 4-Std.-Kerzen

<Arbeit> ist der Ordner mit den Kursen aus suche/rueckblick_daten.py.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft
from suche import chart_muster as cm
from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche.rueckblick import njit             # ohne numba dieselbe Rechnung in reinem Python (so laufen die Tests)
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_zeitebenen.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_zeitebenen"
KEY = "VORAB_zeitebenen sha256 "
MIN = rb.MIN
AUSSTIEG = {"fest": 0, "sichern": 1, "abwarten": 2}


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["zeitebenen"]


# ---------------------------------------------------------------------------------------------------------------------
# Ein Trade mit einem der drei Ausstiege

@njit(cache=True)
def _trade_art(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch):
    """Einstieg zum Markt in Kerze i0. Alle Marken sind Abstände v vom Bid beim Einstieg in Richtung des Trades (Long am
    Bid, Short am Ask gemessen, wie rueckblick._trade). Art 0 (fest) rechnet genau wie rueckblick._trade.
    Art 1 (sichern): Auf halbem Weg zum Ziel wird die Hälfte verkauft, für den Rest liegt der Stop dann auf dem
    Einstiegskurs. Fällt schon der Schluss dieser Kerze darunter, ist auch der Rest auf Einstand raus.
    Art 2 (abwarten): Am Stop wird nicht verkauft. Ab der nächsten Kerze ist das Ziel der Einstiegskurs, der Notstop liegt
    beim not_r-fachen Stop-Abstand.
    Gibt (Ausstiegskerze, Ergebnis in Kurspunkten, Einstiegskurs, Zustand) zurück. Zustand 1 heißt: bei Art 1 wurde die
    Hälfte gesichert, bei Art 2 wurde am Stop gewartet."""
    n = o.shape[0]
    s0 = sp[i0] * kf
    if imax <= i0:
        imax = i0 + 1
    ref = o[i0]
    lang = d > 0
    e = ref + s0 if lang else ref
    null = s0 if lang else 0.0                            # v, bei dem der Trade vor der Übernachtgebühr auf null steht
    halb = 0.5 * zd
    zustand = 0
    fertig = 0.0                                          # schon gesicherter Teil in Kurspunkten
    anteil = 1.0
    j = i0
    while True:
        if j >= n:
            v = c[n - 1] - ref if lang else ref - (c[n - 1] + sp[n - 1] * kf)
            return n - 1, fertig + anteil * (v - null), e, zustand
        sj = sp[j] * kf
        if lang:
            vo, gut, schlecht, vc = o[j] - ref, h[j] - ref, l[j] - ref, c[j] - ref
        else:
            vo, gut, schlecht, vc = ref - (o[j] + sj), ref - (l[j] + sj), ref - (h[j] + sj), ref - (c[j] + sj)
        if art == 1 and zustand == 1:
            stop = null
        elif art == 2:
            stop = -not_r * sd
        else:
            stop = -sd
        ziel = null if (art == 2 and zustand == 1) else zd
        # Rutschen am Stop: Long nimmt den Spread der Kerze, in der Einstiegskerze den des Einstiegs (wie rueckblick._trade)
        rs = rutsch * sj
        if j > i0:
            if j >= imax:
                return j, fertig + anteil * (vo - null), e, zustand
            if vo <= stop:
                return j, fertig + anteil * (vo - rs - null), e, zustand
        if schlecht <= stop:
            return j, fertig + anteil * (stop - rs - null), e, zustand
        if art == 2 and zustand == 0 and schlecht <= -sd:
            zustand = 1                                   # ab der nächsten Kerze warten, bis der Einstieg wieder da ist
            j += 1
            continue
        if gut >= ziel:
            if art == 1 and zustand == 0:
                fertig, anteil, zustand = 0.5 * (halb - null), 0.5, 1
            return j, fertig + anteil * (ziel - null), e, zustand
        if art == 1 and zustand == 0 and gut >= halb:
            fertig, anteil, zustand = 0.5 * (halb - null), 0.5, 1
            if vc <= null:
                return j, fertig + anteil * (0.0 - rs), e, zustand
        j += 1


@njit(cache=True)
def _viele_art(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch):
    m = i0.shape[0]
    ex, pnl, ein = np.empty(m, np.int64), np.empty(m), np.empty(m)
    for q in range(m):
        ex[q], pnl[q], ein[q], _ = _trade_art(o, h, l, c, sp, i0[q], d[q], sd[q], zd[q], art[q], not_r[q], imax[q],
                                              kf[q], rutsch)
    return ex, pnl, ein


def echte_trades(m, sig: list[dict], cfg: dict) -> pd.DataFrame:
    """Wie rueckblick.echte_trades (der Reihe nach, höchstens ein Trade gleichzeitig je Markt), mit dem Ausstieg der
    Variante. t_max ist der späteste Ausstieg."""
    rutsch, rob = cfg["kosten"]["rutschen_spread"], cfg["kosten"]["robust_faktor"]
    rows, frei_ab = [], -1
    for s in sorted(sig, key=lambda x: x["i0"]):
        i0 = s["i0"]
        if i0 <= frei_ab or i0 >= m.n - 1:
            continue
        g = m.gpos[m.tix[i0]]
        if g < 1 or not np.isfinite(m.atr_vor[g]) or not (s["sd"] > 0) or not (s["zd"] > 0):
            continue
        imax = int(m.kerze_ab(np.array([s["t_max"]]))[0])
        a = (m.o, m.h, m.l, m.c, m.sp, i0, s["d"], s["sd"], s["zd"], s["art"], s["not_r"], imax)
        ex, pnl, e, zustand = _trade_art(*a, 1.0, rutsch)
        ex2, pnl2, e2, _ = _trade_art(*a, rob, rutsch)
        fin = rb.gebuehr(m, cfg, [s["d"]], [e], np.array([i0]), np.array([ex]))[0]
        fin2 = rb.gebuehr(m, cfg, [s["d"]], [e2], np.array([i0]), np.array([ex2]))[0]
        frei_ab = ex
        tm = np.datetime64(s["t_max"], "ns")
        gx = m.gpos[m.tix[min(imax, m.n - 1)]]
        rows.append({"markt": m.sym, "ein_utc": m.t[i0], "aus_utc": m.t[ex], "richtung": int(s["d"]),
                     "einstieg": e, "ausstieg": e + s["d"] * pnl, "stop_abstand": s["sd"], "ziel_abstand": s["zd"],
                     "R": (pnl - fin) / s["sd"], "R_robust": (pnl2 - fin2) / s["sd"], "gebuehr_R": fin / s["sd"],
                     "i0": i0, "g": int(g), "ab_ein": (m.t[i0] - m.t0[m.tix[i0]]) / MIN,
                     "tage_bis_aus": int(max(gx, g) - g),
                     "ab_aus": (tm - m.t0[m.gi[max(gx, g)]]) / MIN, "tag": m.tage[m.tix[i0]],
                     "art": s["art"], "not_r": float(s["not_r"]), "zustand": int(zustand)})
    return pd.DataFrame(rows)


def zwillings_summen(m, tr: pd.DataFrame, g_a: int, g_b: int, schritte: np.ndarray, cfg: dict) -> np.ndarray:
    """Wie rueckblick.zwillings_summen, nur mit dem Ausstieg der Variante."""
    out = np.zeros(len(schritte))
    if tr.empty:
        return out
    n_fenster = g_b - g_a + 1
    g = tr["g"].to_numpy(np.int64)
    d, art = tr["richtung"].to_numpy(np.int64), tr["art"].to_numpy(np.int64)
    sd, zd, not_r = (tr[x].to_numpy(float) for x in ("stop_abstand", "ziel_abstand", "not_r"))
    ab_ein = (tr["ab_ein"].to_numpy(float) * 60e9).astype("timedelta64[ns]")
    ab_aus = (tr["ab_aus"].to_numpy(float) * 60e9).astype("timedelta64[ns]")
    weiter = tr["tage_bis_aus"].to_numpy(np.int64)
    rutsch = cfg["kosten"]["rutschen_spread"]
    spaet = np.timedelta64(cfg["zwilling"]["spaet_min"], "m")
    for q, k in enumerate(schritte):
        g2 = g_a + (g - g_a + int(k)) % n_fenster
        tag2 = m.gi[g2]
        t_ein = m.t0[tag2] + ab_ein
        i0 = np.searchsorted(m.t, t_ein)
        i0c = np.minimum(i0, m.n - 2)
        f = m.atr_vor[g2] / m.atr_vor[g]
        ok = (i0 < m.n - 1) & (m.tix[i0c] == tag2) & (m.t[i0c] - t_ein <= spaet) & np.isfinite(f) & (f > 0)
        if not ok.any():
            continue
        g_aus = np.minimum(g2 + weiter, len(m.gi) - 1)
        imax = np.searchsorted(m.t, m.t0[m.gi[g_aus]] + ab_aus)
        i0k, dk, fk = i0c[ok], d[ok], f[ok]
        ex, pnl, ein = _viele_art(m.o, m.h, m.l, m.c, m.sp, i0k, dk, sd[ok] * fk, zd[ok] * fk, art[ok], not_r[ok],
                                  imax[ok], fk, rutsch)
        fin = rb.gebuehr(m, cfg, dk, ein, i0k, ex)
        out[q] = float(((pnl - fin) / (sd[ok] * fk)).sum())
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Was die vier Zeitebenen am Schluss jeder Fünf-Minuten-Kerze zeigen

def _linie_steigt(C: np.ndarray, linie: int, zurueck: int) -> np.ndarray:
    """+1: Schluss über der Linie (EMA) und die Linie höher als vor "zurueck" Kerzen, -1 umgekehrt, sonst 0."""
    ema = pd.Series(C).ewm(span=linie, adjust=False).mean().to_numpy()
    alt = np.r_[np.full(zurueck, np.nan), ema[:-zurueck]] if len(ema) > zurueck else np.full(len(ema), np.nan)
    warm = np.arange(len(C)) >= 3 * linie
    with np.errstate(invalid="ignore"):
        return (((C > ema) & (ema > alt) & warm).astype(np.int64) - ((C < ema) & (ema < alt) & warm).astype(np.int64))


def kleine_ebene(m, minuten: int, linie: int, zurueck: int) -> tuple[np.ndarray, np.ndarray]:
    """Je Fünf-Minuten-Kerze Richtung und Schluss der letzten fertigen Kerze dieser Ebene (fertig mit dem Schluss der
    Fünf-Minuten-Kerze). Kerzen beginnen zur vollen Uhrzeit (:00, :15, :30, :45 oder :00, :30)."""
    zelle = m.t.astype("datetime64[m]").astype(np.int64) // minuten
    k = rb._kerzen(m, zelle)
    richtung = _linie_steigt(k["C"], linie, zurueck)
    ende_min = (m.t[k["b"]].astype("datetime64[m]").astype(np.int64) + 5) % minuten
    # Endet die Ebene mit einer fehlenden Fünf-Minuten-Kerze, gilt sie erst mit der ersten Kerze danach als fertig
    fertig_ab = np.where(ende_min == 0, k["b"], k["b"] + 1)
    j = np.searchsorted(fertig_ab, np.arange(m.n), side="right") - 1
    r = np.where(j >= 0, richtung[np.maximum(j, 0)], 0)
    c = np.where(j >= 0, k["C"][np.maximum(j, 0)], np.nan)
    return r, c


def zickzack(H: np.ndarray, L: np.ndarray, atr: np.ndarray, k: float) -> dict:
    """Wendepunkte wie chart_muster.zickzack, mit einer Berichtigung: Das neue Bein beginnt erst in einer Kerze NACH dem
    Extrem. Dort zählte die Kerze des Extrems mit, und eine einzige breite Kerze lieferte dann Tief und Hoch zugleich,
    obwohl niemand weiß, was in ihr zuerst kam (12 bis 23 % der Wendepunkte auf 4-Std.-Kerzen, gezählt bis Ende 2023).
    Rückgabe: typ (+1 Hoch, -1 Tief), je (Kerze des Extrems), preis, jf (Kerze, mit deren Schluss er feststeht)."""
    typ, je, pr, jf = [], [], [], []
    ok = np.flatnonzero(np.isfinite(atr))
    d, ext, ej, gg, gj = 0, 0.0, -1, np.nan, -1           # laufendes Extrem und Gegen-Extrem danach (Beginn des nächsten Beins)
    hi, hj, lo, lj = -np.inf, -1, np.inf, -1

    def gegen(richtung: int, von: int, bis: int) -> tuple[float, int]:
        """Tiefstes Tief (nach einem Hoch) oder höchstes Hoch (nach einem Tief) der Kerzen von bis bis."""
        if von > bis:
            return np.nan, -1
        q = von + int(np.argmin(L[von:bis + 1]) if richtung > 0 else np.argmax(H[von:bis + 1]))
        return (L[q] if richtung > 0 else H[q]), q

    for j in ok:
        a = atr[j]
        if d == 0:                                        # Start: die erste Spanne von k ATR über zwei verschiedene Kerzen
            if H[j] > hi:
                hi, hj = H[j], j
            if L[j] < lo:
                lo, lj = L[j], j
            if hi - lo < k * a or hj == lj:
                continue
            d, ext, ej = (1, hi, hj) if hj > lj else (-1, lo, lj)
            typ.append(-d); je.append(min(hj, lj)); pr.append(lo if d > 0 else hi); jf.append(j)
            gg, gj = gegen(d, ej + 1, j)
            continue
        neu, zurueck = (H[j] > ext, L[j]) if d > 0 else (L[j] < ext, H[j])
        if neu:
            ext, ej, gg, gj = (H[j] if d > 0 else L[j]), j, np.nan, -1
            continue
        if gj < 0 or d * (gg - zurueck) > 0:
            gg, gj = zurueck, j
        if d * (ext - zurueck) >= k * a:
            typ.append(d); je.append(ej); pr.append(ext); jf.append(j)
            d, ext, ej = -d, gg, gj
            gg, gj = gegen(d, ej + 1, j)
    return {"typ": np.array(typ, np.int64), "je": np.array(je, np.int64), "preis": np.array(pr, float),
            "jf": np.array(jf, np.int64)}


def _kerzen_4h(m, versatz_min: int) -> dict:
    """4-Std.-Kerzen ab 18, 22, 2, 6, 10 und 14 Uhr New York, versatz_min Minuten später (0 ist genau chart_muster.kerzen).
    Andere Startzeiten sind nur Auskunft."""
    beginn = 18 * 60 + versatz_min
    ms = (m.nymin - beginn) % 1440
    tag = (m.t - ms.astype("timedelta64[m]")).astype("datetime64[D]").astype(np.int64)
    k = rb._kerzen(m, tag * 6 + ms // 240)
    k["O"] = m.o[k["a"]]
    k["schluss"] = m.t[k["b"]] + 5 * MIN
    return k


def grosse_ebene(m, g: dict) -> dict:
    """4-Std.-Ebene: Richtung (EMA), ATR und die letzten festen Wendepunkte, je Fünf-Minuten-Kerze mit dem Stand der
    letzten fertigen vollen Kerze."""
    k = cm.nur_volle(_kerzen_4h(m, int(g.get("versatz_min", 0))), int(g["min_kerzen"]))
    atr = rb._wilder(k["tr"], int(g["atr_n"]))
    richtung = _linie_steigt(k["C"], int(g["linie_4h"]), int(g["zurueck"]))
    z = zickzack(k["H"], k["L"], atr, float(g["zickzack_atr"]))
    j = np.searchsorted(k["b"], np.arange(m.n), side="right") - 1
    da = j >= 0
    jj = np.maximum(j, 0)
    aus = {"richtung": np.where(da, richtung[jj], 0), "atr": np.where(da, atr[jj], np.nan)}
    for name, typ in (("hoch", 1), ("tief", -1)):
        q = np.flatnonzero(z["typ"] == typ)
        nr = np.searchsorted(z["jf"][q], j, side="right") - 1       # letzter Wendepunkt, der mit Kerze j feststeht
        gut = da & (nr >= 0)
        nn = np.maximum(nr, 0)
        if len(q) == 0:
            aus[name], aus[name + "_nr"], aus[name + "_ext"] = np.full(m.n, np.nan), np.full(m.n, -1), np.full(m.n, -1)
            continue
        aus[name] = np.where(gut, z["preis"][q][nn], np.nan)
        aus[name + "_nr"] = np.where(gut, nr, -1)
        aus[name + "_ext"] = np.where(gut, z["je"][q][nn], -1)      # 4-Std.-Kerze des Extrems
    return aus


def lage(m, d: int, g: dict) -> dict:
    """Alles aus Sicht der Richtung d. Für Verkäufe wird der Kurs an der Null gespiegelt, dann heißt das alte Tief Hoch."""
    if not hasattr(m, "_ze"):
        gross = grosse_ebene(m, g)
        r30, c30 = kleine_ebene(m, 30, int(g["linie_klein"]), int(g["zurueck"]))
        r15, c15 = kleine_ebene(m, 15, int(g["linie_klein"]), int(g["zurueck"]))
        m._ze = (gross, r30, c30, r15, c15)
    gross, r30, c30, r15, c15 = m._ze
    if d > 0:
        x = {"O": m.o, "H": m.h, "L": m.l, "C": m.c, "alt_hoch": gross["hoch"], "alt_tief": gross["tief"],
             "hoch_nr": gross["hoch_nr"], "tief_nr": gross["tief_nr"], "hoch_ext": gross["hoch_ext"], "tief_ext": gross["tief_ext"]}
    else:
        x = {"O": -m.o, "H": -m.l, "L": -m.h, "C": -m.c, "alt_hoch": -gross["tief"], "alt_tief": -gross["hoch"],
             "hoch_nr": gross["tief_nr"], "tief_nr": gross["hoch_nr"], "hoch_ext": gross["tief_ext"], "tief_ext": gross["hoch_ext"]}
    x["atr"] = gross["atr"]
    x["gross"] = gross["richtung"] == d
    x["klein"] = (r30 == d) & (r15 == d)
    x["c30"], x["c15"] = d * c30, d * c15
    n = int(g["ausloeser_kerzen"])
    vor = pd.Series(x["H"]).rolling(n).max().to_numpy()
    x["ausloeser"] = (x["C"] > x["O"]) & (x["C"] > np.r_[np.nan, vor[:-1]])
    return x


# ---------------------------------------------------------------------------------------------------------------------
# Einstiege. Jede Funktion gibt (Kerze, Stop, Ziel) zurück, Ziel nan heißt ziel_R mal das Risiko. Sicht der Richtung.

@njit(cache=True)
def _ausbruch(C, O, hoch, nr, atr, gross, klein, nah, stop_atr):
    """Erster Schluss über dem alten Hoch, nah an der Linie. Je Hoch ein Signal."""
    out = []
    erledigt = -1
    for i in range(len(C)):
        q = nr[i]
        if q < 0 or q <= erledigt or not (atr[i] > 0) or not gross[i]:
            continue
        if C[i] > hoch[i]:
            if C[i] > hoch[i] + nah * atr[i]:
                erledigt = q                              # schon weggelaufen, diesem Hoch wird nicht nachgerannt
            elif klein[i] and C[i] > O[i]:
                out.append((i, hoch[i] - stop_atr * atr[i], np.nan))
                erledigt = q
    return out


@njit(cache=True)
def _ruecklauf(C, L, hoch, nr, atr, gross, klein, ausloeser, t_min, weg, tol, unter, nah, frist, stop_atr):
    """Nach dem Bruch eines alten Hochs (Schluss mindestens weg ATR darüber) läuft der Kurs an die Linie zurück und dreht
    dort wieder. Je Hoch ein Signal."""
    out = []
    aktiv, marke, a0, seit, beruehrt = False, 0.0, 0.0, 0, False
    benutzt = -1
    for i in range(len(C)):
        q = nr[i]
        if q > benutzt and q >= 0 and atr[i] > 0 and gross[i] and C[i] > hoch[i] + weg * atr[i]:
            aktiv, marke, a0, seit, beruehrt, benutzt = True, hoch[i], atr[i], t_min[i], False, q
            continue
        if not aktiv:
            continue
        if t_min[i] - seit > frist or C[i] < marke - unter * a0:
            aktiv = False
            continue
        if L[i] <= marke + tol * a0:
            beruehrt = True
        if beruehrt and gross[i] and klein[i] and ausloeser[i] and C[i] >= marke and C[i] <= marke + nah * a0:
            out.append((i, marke - stop_atr * a0, np.nan))
            aktiv = False
    return out


@njit(cache=True)
def _mitte(C, hoch, tief, hoch_nr, tief_nr, hoch_ext, tief_ext, atr, gross, klein, ausloeser, von, bis, puffer):
    """Im Aufwärtstrend zwischen altem Tief und altem Hoch, in der Mitte der Spanne, dreht der Kurs wieder nach oben.
    Ziel ist das alte Hoch, der Stop liegt unter dem alten Tief. Je Paar aus Tief und Hoch ein Signal."""
    out = []
    letztes = (-1, -1)
    for i in range(len(C)):
        a, b = hoch_nr[i], tief_nr[i]
        if a < 0 or b < 0 or not (atr[i] > 0) or not gross[i] or (a, b) == letztes:
            continue
        if hoch_ext[i] <= tief_ext[i] or hoch[i] <= tief[i]:
            continue                                      # nur Rückläufe nach einem Anstieg vom Tief zum Hoch
        teil = (C[i] - tief[i]) / (hoch[i] - tief[i])
        if klein[i] and ausloeser[i] and von <= teil <= bis:
            out.append((i, tief[i] - puffer * atr[i], hoch[i]))
            letztes = (a, b)
    return out


@njit(cache=True)
def _fehlausbruch(C, L, tief, nr, atr, gross, c30, c15, fertig30, fertig15, t_min, mit_klein, puffer, tiefer, frist):
    """Der Kurs fällt unter das alte Tief, holt dort die Stops ab und schließt wieder darüber. Mit den kleinen Ebenen
    müssen auch eine 15- und eine 30-Minuten-Kerze nach dem Bruch wieder darüber geschlossen haben. Je Tief ein Signal."""
    out = []
    aktiv, marke, a0, seit, tiefst, start = False, 0.0, 0.0, 0, 0.0, 0
    benutzt = -1
    for i in range(len(C)):
        q = nr[i]
        if not aktiv and q > benutzt and q >= 0 and atr[i] > 0 and L[i] < tief[i]:
            benutzt = q
            if gross[i]:
                aktiv, marke, a0, seit, tiefst, start = True, tief[i], atr[i], t_min[i], L[i], i
        if not aktiv:
            continue
        tiefst = min(tiefst, L[i])
        if t_min[i] - seit > frist or tiefst < marke - tiefer * a0 or not gross[i]:
            aktiv = False
            continue
        if C[i] <= marke:
            continue
        if mit_klein and not (c30[i] > marke and c15[i] > marke and fertig30[i] > start and fertig15[i] > start):
            continue
        out.append((i, tiefst - puffer * a0, np.nan))
        aktiv = False
    return out


def _fertig_seit(m, minuten: int) -> np.ndarray:
    """Je Fünf-Minuten-Kerze die erste Fünf-Minuten-Kerze der letzten fertigen Kerze dieser Ebene."""
    zelle = m.t.astype("datetime64[m]").astype(np.int64) // minuten
    k = rb._kerzen(m, zelle)
    ende_min = (m.t[k["b"]].astype("datetime64[m]").astype(np.int64) + 5) % minuten
    fertig_ab = np.where(ende_min == 0, k["b"], k["b"] + 1)
    j = np.searchsorted(fertig_ab, np.arange(m.n), side="right") - 1
    return np.where(j >= 0, k["b"][np.maximum(j, 0)], -1)


def treffer(m, d: int, einstieg: str, mit_klein: bool, p: dict) -> list[tuple]:
    x = lage(m, d, p)
    klein = x["klein"] if mit_klein else np.ones(m.n, bool)
    t_min = m.t.astype("datetime64[m]").astype(np.int64)
    if einstieg == "ausbruch":
        return _ausbruch(x["C"], x["O"], x["alt_hoch"], x["hoch_nr"], x["atr"], x["gross"], klein, float(p["nah_atr"]),
                         float(p["stop_atr"]))
    if einstieg == "ruecklauf":
        return _ruecklauf(x["C"], x["L"], x["alt_hoch"], x["hoch_nr"], x["atr"], x["gross"], klein, x["ausloeser"], t_min,
                          float(p["weg_atr"]), float(p["beruehr_atr"]), float(p["unter_atr"]), float(p["nah_atr"]),
                          int(p["ruecklauf_frist_min"]), float(p["stop_atr"]))
    if einstieg == "mitte":
        return _mitte(x["C"], x["alt_hoch"], x["alt_tief"], x["hoch_nr"], x["tief_nr"], x["hoch_ext"], x["tief_ext"], x["atr"],
                      x["gross"], klein, x["ausloeser"], float(p["mitte_von"]), float(p["mitte_bis"]), float(p["puffer_atr"]))
    if einstieg == "fehlausbruch":
        return _fehlausbruch(x["C"], x["L"], x["alt_tief"], x["tief_nr"], x["atr"], x["gross"], x["c30"], x["c15"],
                             _fertig_seit(m, 30), _fertig_seit(m, 15), t_min, mit_klein, float(p["puffer_atr"]),
                             float(p["tiefer_atr"]), int(p["fehl_frist_min"]))
    raise SystemExit(f"unbekannter Einstieg {einstieg}")


def regel(m, cfg: dict, p: dict, termine: np.ndarray) -> list[dict]:
    art = AUSSTIEG[p["ausstieg"]]
    halte = int(p["halte_tage_abwarten"] if art == 2 else p["halte_tage"])
    atr4 = lage(m, 1, p)["atr"]
    sig = []
    for d in (1, -1):
        for i, stop, ziel in treffer(m, d, p["einstieg"], bool(p["mit_klein"]), p):
            i0 = cm.einstieg(m, int(i) + 1, p, termine)
            if i0 < 0:
                continue
            g = m.gpos[m.tix[i0]]
            if g < 1:
                continue
            e = d * float(m.o[i0])
            sd = max(e - stop, float(p["stop_min_atr"]) * atr4[i])
            zd = float(p["ziel_R"]) * sd if not np.isfinite(ziel) else ziel - e
            if e <= stop or zd < float(p["ziel_min_R"]) * sd or sd > float(p["stop_max_atr"]) * atr4[i]:
                continue
            gx = min(g + halte, len(m.gi) - 1)
            sig.append({"i0": int(i0), "d": d, "sd": float(sd), "zd": float(zd), "art": art, "not_r": float(p["notstop_R"]),
                        "t_max": m.t0[m.gi[gx]] + (m.t[i0] - m.t0[m.tix[i0]])})
    return sig


# ---------------------------------------------------------------------------------------------------------------------
# Rechnen

def signale(name: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    return regel(m, cfg, {**cfg["gemeinsam"], **cfg["regeln"][name]}, termine)


def rechne(arbeit: pathlib.Path, cfg: dict, bis, fenster, mitte, saat=None, mit_zwillingen=True):
    """Rechnet mit dem Rahmen der großen Runde. Die Kontrollen laufen mit, können aber nie bestehen."""
    alt = (rb.signale, rb.echte_trades, rb.zwillings_summen, rb.urteile)
    rb.signale, rb.echte_trades, rb.zwillings_summen, rb.urteile = signale, echte_trades, zwillings_summen, urteile
    try:
        return rb.rechne(arbeit, cfg, bis, fenster, mitte, saat=saat, mit_zwillingen=mit_zwillingen)
    finally:
        rb.signale, rb.echte_trades, rb.zwillings_summen, rb.urteile = alt


def urteile(erg: dict, cfg: dict) -> None:
    echte = {n: e for n, e in erg.items() if not cfg["regeln"][cfg["varianten"][n]["regel"]].get("kontrolle")}
    gr.urteile(echte, {**cfg, "varianten": {n: cfg["varianten"][n] for n in echte}})
    for n, e in erg.items():
        if n not in echte:
            e["urteil"], e["durchgefallen_bei"] = "Kontrolle", []


def vergleiche(tr: pd.DataFrame, cfg: dict) -> dict:
    """Die festgelegten Vergleiche: mit gegen ohne die kleinen Zeitebenen, sichern und abwarten gegen festes Ziel. Je
    Vergleich das mittlere Ergebnis je Trade in R und z des Unterschieds (beide Gruppen als unabhängig gerechnet). tr sind
    die Trades im Hauptfenster."""
    aus = {}
    for name, (a, b) in cfg["vergleiche"]["paare"].items():
        x, y = (tr.loc[tr["variante"] == q, "R"].to_numpy(float) for q in (a, b))
        if min(len(x), len(y)) < 2:
            continue
        streu = np.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
        z = float((x.mean() - y.mean()) / streu) if streu > 0 else 0.0
        aus[name] = {"mit": a, "gegen": b, "R_je_trade_mit": round(float(x.mean()), 4), "R_je_trade_gegen": round(float(y.mean()), 4),
                     "summe_mit": round(float(x.sum()), 2), "summe_gegen": round(float(y.sum()), 2), "z": round(z, 2),
                     "belegt": bool(abs(z) >= float(cfg["vergleiche"]["min_z"]))}
    return aus


def startzeiten(arbeit: pathlib.Path, cfg: dict) -> dict:
    """Auskunft: dieselben Fassungen mit 4-Std.-Kerzen, die später beginnen. Ohne Zufallsvergleich, ohne Urteil."""
    f, aus = cfg["fenster"], {}
    for versatz in cfg["startzeiten"]["versatz_min"]:
        c = {**cfg, "gemeinsam": {**cfg["gemeinsam"], "versatz_min": int(versatz)}}
        erg, _ = rechne(arbeit, c, None, (f["von"], f["bis"]), f["mitte"], mit_zwillingen=False)
        aus[str(versatz)] = {n: {x: e.get(x) for x in ("trades", "gewinnfaktor", "summe_R")} for n, e in erg.items()}
    return aus


def schreibe_zeile(n: str, e: dict) -> str:
    z, x = e.get("zufall", {}), e.get("zusatz", {})
    return (f"{n:24s} {e.get('trades', 0):5d} T  GF {e.get('gewinnfaktor')}  rob {e.get('gewinnfaktor_robust')}  "
            f"Summe {e.get('summe_R')}  Treffer {e.get('trefferquote')}  H {e.get('haelfte_1', {}).get('gewinnfaktor')}/"
            f"{e.get('haelfte_2', {}).get('gewinnfaktor')}  2026 {e.get('jahr_2026', {}).get('gewinnfaktor')}  "
            f"Zufall {z.get('geschlagen_pct')} %  z {z.get('z')}  größter Verlust {x.get('groesster_verlust_R')}  "
            f"-> {e.get('urteil')} {e.get('durchgefallen_bei', '')}")


def kosten(arbeit: pathlib.Path, cfg: dict) -> list[dict]:
    """Signale je Jahr und Kosten je Trade in R für jeden Markt im Hauptfenster, ohne jedes Ergebnis (kein Ausstieg wird
    gerechnet). Kosten sind der Spread beim Einstieg und die Übernachtgebühr für zwei Nächte, geteilt durch den
    Stop-Abstand."""
    term = rb.termine_utc()
    zeilen = []
    von, bis = (np.datetime64(cfg["fenster"][x]) for x in ("von", "bis"))
    jahre = (bis - von) / np.timedelta64(365, "D")
    for sym in sorted({s for v in cfg["varianten"].values() for s in v["maerkte"]}):
        m = rb.Markt(sym, arbeit, cfg)
        satz = cfg["kosten"]["nacht_pro_jahr"][m.klasse]
        for name, r in cfg["regeln"].items():
            if r["ausstieg"] != "fest":
                continue
            sig = [s for s in signale(name, m, cfg, term) if m.t[s["i0"]] >= von]
            if not sig:
                continue
            i0, sd = np.array([s["i0"] for s in sig]), np.array([s["sd"] for s in sig])
            nacht = 0.5 * (satz["long"] + satz["short"]) * m.o[i0] * 2 / 365.0
            zeilen.append({"markt": sym, "regel": name, "je_jahr": len(sig) / jahre, "spread_R": float(np.median(m.sp[i0] / sd)),
                           "kosten_R": float(np.median((m.sp[i0] + nacht) / sd)),
                           "ziel_R": float(np.median([s["zd"] / s["sd"] for s in sig]))})
    return zeilen


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    if modus == "kosten":
        cfg = lade_vorab(pruefen=False)
        t = pd.DataFrame(kosten(arbeit, cfg))
        print(t.pivot(index="markt", columns="regel", values="kosten_R").round(3).to_string())
        print(t.pivot(index="markt", columns="regel", values="je_jahr").round(0).to_string())
        s = t.groupby("regel").agg(kosten_R=("kosten_R", "median"), je_jahr=("je_jahr", "sum"), ziel_R=("ziel_R", "median"))
        streu = pd.Series({n: float(cfg["streuung_R"][cfg["regeln"][n]["einstieg"]]) for n in s.index})
        s["kosten_zahl"] = [beweiskraft.kosten_zahl(k, n, streuung=x) for k, n, x in zip(s["kosten_R"], s["je_jahr"], streu)]
        print(s.round(3).to_string())
        return 0
    if modus == "probelauf":
        cfg, saat = lade_vorab(pruefen=False), int(argv[2])
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat)
        ziel, kopf = arbeit / f"probelauf_zeitebenen_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
    elif modus == "rechnen":
        cfg = lade_vorab(pruefen=True)
        if pathlib.Path(str(ERGEBNIS) + ".json").exists():
            raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"])
        ziel = ERGEBNIS
        kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": f}
    elif modus == "startzeiten":
        cfg = lade_vorab(pruefen=True)
        if not pathlib.Path(str(ERGEBNIS) + ".json").exists():
            raise SystemExit("Erst die Rechnung, dann die Auskunft.")
        aus = startzeiten(arbeit, cfg)
        pathlib.Path(str(ERGEBNIS) + "_startzeiten.json").write_text(json.dumps(aus, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        for v, e in aus.items():
            print(v, {n: (x["trades"], x["gewinnfaktor"]) for n, x in e.items()})
        return 0
    else:
        raise SystemExit(__doc__)
    gr.zusatz(tr, erg)
    kopf["vergleiche"] = vergleiche(tr, cfg)
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    print("\n".join(schreibe_zeile(n, e) for n, e in erg.items()))
    print("\n".join(f"{n}: {v}" for n, v in kopf["vergleiche"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
