"""Chart-Muster-Runde vom 21.12.2026: "logisches visuelles Chart-Trading" (Kirons Nachricht vom 21.12.2026 20:32 UTC).

Regeln: suche/VORAB_chart_muster.yaml, versiegelt im Protokoll, bevor mit Kursen ab 2024 gerechnet wurde. Die Rechnung
(Kosten, höchstens ein Trade je Markt, Zwillinge, Hürden, Holm) ist die von suche/rueckblick.py über
suche/grosse_runde.py, wie in suche/swing_runde.py. Neu ist hier nur, woher die Einstiege kommen. Zwei Teile:

1. Logisch: klassische Chart-Muster, so wie ein Mensch sie im Chart sieht, als feste Regel. Das Gerüst des Charts sind
   die Wendepunkte eines Zickzacks (ein Hoch steht fest, sobald der Kurs danach um k ATR gefallen ist, ein Tief
   spiegelbildlich). Aus den letzten Wendepunkten werden Doppeltop und Doppelboden, Kopf-Schulter und umgekehrte
   Kopf-Schulter, Dreiecke und Fahnen erkannt. Dazu Umkehrkerzen (Hammer, Sternschnuppe, Engulfing) an einer alten
   Marke. Gehandelt wird der Bruch der Nackenlinie, der Dreieckslinie oder des Fahnenmasts mit dem Stop hinter dem
   Muster und dem Lehrbuch-Ziel (Höhe des Musters vom Bruch abgetragen).
2. Visuell: ein Modell, das wirklich auf Bilder schaut. Jeder Handelstag wird als Schwarz-Weiß-Bild der letzten 20
   Tageskerzen gezeichnet (Eröffnung, Hoch-Tief-Balken, Schluss, 20-Tage-Linie, 64 x 60 Punkte, wie Jiang, Kelly und
   Xiu 2023). Drei Modelle lernen nur mit Bildern von 2015 bis 2022, ob der Kurs 5 Handelstage später höher steht:
   ein lineares Bild-Modell (logistische Regression auf den Bildpunkten), ein Ähnlichkeits-Modell (die 100 ähnlichsten
   alten Bilder stimmen ab) und ein kleines faltendes Netz (CNN). 2023 setzt nur die Schwellen, 2024 bis 2026 ist der
   Test.

Aufruf:
    python -m suche.chart_muster --festlegen                 schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.chart_muster entwicklung <Arbeit>        nur Kurse bis Ende 2023, prüft das Programm, kein Ergebnis
    python -m suche.chart_muster probelauf <Arbeit> <Saat>   ganze Rechnung auf erfundenen Märkten ohne Vorteil
    python -m suche.chart_muster rechnen <Arbeit>            die Rechnung (nur mit passender Prüfsumme)

Die Kursdateien baut python -m suche.rueckblick_daten <Arbeit> (alle 20 Märkte). Das CNN braucht torch (nur für die
Rechnung, nicht für die Tests und nicht für einen Bot).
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
VORAB = ROOT / "suche" / "VORAB_chart_muster.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_chart_muster"
KEY = "VORAB_chart_muster sha256 "
MIN = rb.MIN
NY = rb.NY


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["chart_muster"]


# ---------------------------------------------------------------------------------------------------------------------
# Kerzen und Zickzack

def kerzen(m, minuten: int) -> dict:
    """4-Std.-Kerzen ab 18, 22, 2, 6, 10 und 14 Uhr New York (die Stunde 17 bis 18 Uhr zählt zur Kerze ab 14 Uhr, wie
    ausbruch4h) oder Tageskerzen (Handelstag ab 17:00 New York). Dazu Eröffnung und Schlusszeit."""
    if minuten == 240:
        ms18 = (m.nymin - 18 * 60) % 1440
        tag18 = (m.t - ms18.astype("timedelta64[m]")).astype("datetime64[D]").astype(np.int64)
        schluessel = tag18 * 6 + ms18 // 240
    elif minuten == 1440:
        schluessel = m.tix.astype(np.int64)
    else:
        raise SystemExit(f"Zeitebene {minuten} Minuten gibt es in dieser Runde nicht")
    k = rb._kerzen(m, schluessel)
    k["O"] = m.o[k["a"]]
    k["schluss"] = m.t[k["b"]] + 5 * MIN
    return k


def nur_volle(k: dict, min_kerzen: int) -> dict:
    """Nur volle Kerzen (mindestens min_kerzen Fünf-Minuten-Kerzen). TR und alles Weitere auf dieser Reihe."""
    v = np.flatnonzero(k["n"] >= min_kerzen)
    out = {x: k[x][v] for x in ("a", "b", "H", "L", "C", "O", "schluss")}
    vc = np.r_[np.nan, out["C"][:-1]]
    out["tr"] = np.fmax(out["H"] - out["L"], np.fmax(np.abs(out["H"] - vc), np.abs(out["L"] - vc)))
    return out


def zickzack(H: np.ndarray, L: np.ndarray, atr: np.ndarray, k: float) -> dict:
    """Wendepunkte, nur mit dem, was bis zum Schluss jeder Kerze bekannt war.

    Im Aufwärts-Bein wird das höchste Hoch verfolgt. Fällt ein Tief danach um mindestens k mal ATR (ATR der Kerze, in
    der das passiert) unter dieses Hoch, steht das Hoch als Wendepunkt fest, mit dem Schluss dieser Kerze. Macht eine
    Kerze ein neues Hoch, zählt sie nicht zugleich als Umkehr (die Reihenfolge in der Kerze ist unbekannt). Das neue
    Bein beginnt am tiefsten Tief seit dem Hoch (nicht erst an der Kerze der Umkehr). Abwärts spiegelbildlich.
    Rückgabe: typ (+1 Hoch, -1 Tief), je (Kerze des Extrems), preis, jf (Kerze, mit deren Schluss er feststeht)."""
    n = len(H)
    typ, je, pr, jf = [], [], [], []
    ok = np.flatnonzero(np.isfinite(atr))
    if len(ok) == 0:
        return {"typ": np.zeros(0, np.int64), "je": np.zeros(0, np.int64), "preis": np.zeros(0), "jf": np.zeros(0, np.int64)}
    s = int(ok[0])
    d = 0
    hi, hj, lo, lj = H[s], s, L[s], s
    ext, ej = 0.0, s
    gg, gj = 0.0, s                               # Gegen-Extrem seit dem laufenden Extrem (Start des nächsten Beins)
    for j in range(s + 1, n):
        a = atr[j]
        if not np.isfinite(a):
            continue
        if d == 0:
            if H[j] > hi:
                hi, hj = H[j], j
            if L[j] < lo:
                lo, lj = L[j], j
            if hi - lo >= k * a and hj != lj:
                if hj < lj:
                    typ.append(1); je.append(hj); pr.append(hi); jf.append(j)
                    d, ext, ej = -1, lo, lj
                    gj = ej + int(np.argmax(H[ej:j + 1]))
                    gg = H[gj]
                else:
                    typ.append(-1); je.append(lj); pr.append(lo); jf.append(j)
                    d, ext, ej = 1, hi, hj
                    gj = ej + int(np.argmin(L[ej:j + 1]))
                    gg = L[gj]
        elif d == 1:
            if H[j] > ext:
                ext, ej = H[j], j
                gg, gj = L[j], j
                continue
            if L[j] < gg:
                gg, gj = L[j], j
            if ext - L[j] >= k * a:
                typ.append(1); je.append(ej); pr.append(ext); jf.append(j)
                d, ext, ej = -1, gg, gj
                gj = ej + int(np.argmax(H[ej:j + 1]))
                gg = H[gj]
        else:
            if L[j] < ext:
                ext, ej = L[j], j
                gg, gj = H[j], j
                continue
            if H[j] > gg:
                gg, gj = H[j], j
            if H[j] - ext >= k * a:
                typ.append(-1); je.append(ej); pr.append(ext); jf.append(j)
                d, ext, ej = 1, gg, gj
                gj = ej + int(np.argmin(L[ej:j + 1]))
                gg = L[gj]
    return {"typ": np.array(typ, np.int64), "je": np.array(je, np.int64), "preis": np.array(pr, float),
            "jf": np.array(jf, np.int64)}


def _linie(j1: int, y1: float, j2: int, y2: float):
    s = (y2 - y1) / max(j2 - j1, 1)
    return lambda j: y1 + s * (j - j1)


def _bein_ende(z: dict, q: int, n: int) -> int:
    """Erste Kerze, in der der nächste Wendepunkt feststeht (dort endet das Bein nach Wendepunkt q)."""
    return int(z["jf"][q + 1]) if q + 1 < len(z["jf"]) else n


# ---------------------------------------------------------------------------------------------------------------------
# Muster. Jede Funktion gibt Treffer zurück: (j, d, stop, ziel), j ist die Kerze, mit deren Schluss das Signal steht,
# ziel = None heißt Ziel in R (Regel ziel_R).

def muster_doppel(k: dict, atr: np.ndarray, z: dict, p: dict) -> list[tuple]:
    """Doppeltop (Short) und Doppelboden (Long). Wendepunkte L0, H1, T, H2 (beim Top): H2 höchstens tol ATR von H1,
    Vorlauf L0 bis H1 mindestens vorlauf mal Höhe, Abstand der Spitzen 3 bis max_breite Kerzen. Signal: erster Schluss
    unter der Nackenlinie T im Bein nach H2, spätestens so viele Kerzen nach H2, wie das Muster breit ist. Stop über der
    höheren Spitze plus Puffer, Ziel Nackenlinie minus Höhe."""
    H, L, C = k["H"], k["L"], k["C"]
    typ, je, pr, jf = z["typ"], z["je"], z["preis"], z["jf"]
    out = []
    for q in range(3, len(typ)):
        t = int(typ[q])
        x0, x1, x2, x3 = pr[q - 3], pr[q - 2], pr[q - 1], pr[q]
        a = atr[jf[q]]
        if not np.isfinite(a) or abs(x3 - x1) > p["tol_atr"] * a:
            continue
        breite = int(je[q] - je[q - 2])
        if breite < 3 or breite > p["max_breite"]:
            continue
        hals = x2
        h = abs((x1 + x3) / 2.0 - hals)
        if abs(x1 - x0) < p["vorlauf"] * h:
            continue
        spitze = max(x1, x3) if t > 0 else min(x1, x3)
        stop = spitze + t * p["puffer_atr"] * a
        for j in range(int(jf[q]), min(_bein_ende(z, q, len(C)), int(jf[q]) + breite + 1)):
            if (t > 0 and H[j] >= stop) or (t < 0 and L[j] <= stop):
                break
            if (t > 0 and C[j] < hals) or (t < 0 and C[j] > hals):
                out.append((j, -t, stop, hals - t * h))
                break
    return out


def muster_kopf_schulter(k: dict, atr: np.ndarray, z: dict, p: dict) -> list[tuple]:
    """Kopf-Schulter (Short) und umgekehrte Kopf-Schulter (Long). Wendepunkte L0, LS, N1, K, N2, RS: Kopf mindestens
    kopf_atr über beiden Schultern, Schultern höchstens schulter_tol ATR auseinander, Nackenpunkte höchstens hals_tol ATR,
    Vorlauf L0 bis LS mindestens vorlauf mal Höhe. Nackenlinie durch N1 und N2 (auch schräg). Signal: erster Schluss
    unter der Nackenlinie im Bein nach RS, spätestens so viele Kerzen nach RS, wie das Muster breit ist. Stop über der
    rechten Schulter plus Puffer, Ziel Nackenlinie minus Höhe (Kopf bis Nackenlinie)."""
    H, L, C = k["H"], k["L"], k["C"]
    typ, je, pr, jf = z["typ"], z["je"], z["preis"], z["jf"]
    out = []
    for q in range(5, len(typ)):
        t = int(typ[q])
        l0, ls, n1, kopf, n2, rs = (pr[q - 5 + i] for i in range(6))
        a = atr[jf[q]]
        if not np.isfinite(a):
            continue
        if t > 0 and kopf < max(ls, rs) + p["kopf_atr"] * a:
            continue
        if t < 0 and kopf > min(ls, rs) - p["kopf_atr"] * a:
            continue
        if abs(ls - rs) > p["schulter_tol_atr"] * a or abs(n1 - n2) > p["hals_tol_atr"] * a:
            continue
        breite = int(je[q] - je[q - 4])
        if breite > p["max_breite"]:
            continue
        hals = _linie(int(je[q - 3]), n1, int(je[q - 1]), n2)
        h = abs(kopf - hals(int(je[q - 2])))
        if abs(ls - l0) < p["vorlauf"] * h:
            continue
        stop = rs + t * p["puffer_atr"] * a
        for j in range(int(jf[q]), min(_bein_ende(z, q, len(C)), int(jf[q]) + breite + 1)):
            if (t > 0 and H[j] >= stop) or (t < 0 and L[j] <= stop):
                break
            nk = hals(j)
            if (t > 0 and C[j] < nk) or (t < 0 and C[j] > nk):
                out.append((j, -t, stop, nk - t * h))
                break
    return out


def muster_dreieck(k: dict, atr: np.ndarray, z: dict, p: dict) -> list[tuple]:
    """Dreiecke (steigend, fallend, symmetrisch). Die letzten vier Wendepunkte, zwei Hochs H1, H2 und zwei Tiefs T1, T2:
    obere Linie steigt nicht (H2 höchstens flach_atr über H1), untere fällt nicht (T2 höchstens flach_atr unter T1),
    die Spanne am Ende höchstens enger mal die am Anfang. Signal: erster Schluss über der oberen Linie (Long) oder unter
    der unteren (Short) im Bein nach dem letzten Wendepunkt, solange sich die Linien nicht treffen, spätestens so viele
    Kerzen danach, wie das Muster breit ist. Stop hinter dem letzten Gegen-Wendepunkt plus Puffer, Ziel die Anfangs-
    spanne vom Bruch an der Linie abgetragen."""
    H, L, C = k["H"], k["L"], k["C"]
    typ, je, pr, jf = z["typ"], z["je"], z["preis"], z["jf"]
    out = []
    for q in range(3, len(typ)):
        idx = list(range(q - 3, q + 1))
        hochs = [i for i in idx if typ[i] > 0]
        tiefs = [i for i in idx if typ[i] < 0]
        if len(hochs) != 2 or len(tiefs) != 2:
            continue
        a = atr[jf[q]]
        if not np.isfinite(a):
            continue
        (ih1, ih2), (it1, it2) = hochs, tiefs
        h1, h2, t1, t2 = pr[ih1], pr[ih2], pr[it1], pr[it2]
        if h2 > h1 + p["flach_atr"] * a or t2 < t1 - p["flach_atr"] * a:
            continue
        anfang, ende_sp = h1 - t1, h2 - t2
        if anfang <= 0 or ende_sp > p["enger"] * anfang:
            continue
        oben = _linie(int(je[ih1]), h1, int(je[ih2]), h2)
        unten = _linie(int(je[it1]), t1, int(je[it2]), t2)
        breite = int(je[q] - je[q - 3])
        for j in range(int(jf[q]), min(_bein_ende(z, q, len(C)), int(jf[q]) + breite + 1)):
            o, u = oben(j), unten(j)
            if o <= u:
                break
            if C[j] > o:
                out.append((j, 1, t2 - p["puffer_atr"] * a, o + anfang))
                break
            if C[j] < u:
                out.append((j, -1, h2 + p["puffer_atr"] * a, u - anfang))
                break
    return out


def muster_fahne(k: dict, atr: np.ndarray, z: dict, p: dict) -> list[tuple]:
    """Fahnen (Fortsetzung). Wendepunkte A, B, C: Mast A bis B mindestens mast_atr ATR lang und mindestens tempo_atr ATR
    je Kerze steil, Rücklauf B bis C höchstens ruecklauf mal der Mast, Fahne B bis C höchstens fahne_max mal so lang wie
    der Mast. Signal: erster Schluss über B (Long nach einem Mast nach oben) im Bein nach C, spätestens so viele Kerzen
    nach C, wie das Muster breit ist. Stop hinter C plus Puffer, Ziel B plus Mastlänge."""
    H, L, C = k["H"], k["L"], k["C"]
    typ, je, pr, jf = z["typ"], z["je"], z["preis"], z["jf"]
    out = []
    for q in range(2, len(typ)):
        t = int(typ[q])
        d = -t                                    # C ist ein Tief: Mast nach oben, Long
        pa, pb, pc = pr[q - 2], pr[q - 1], pr[q]
        ja, jb, jc = int(je[q - 2]), int(je[q - 1]), int(je[q])
        a = atr[jf[q]]
        if not np.isfinite(a):
            continue
        mast = abs(pb - pa)
        if mast < p["mast_atr"] * a or mast / max(jb - ja, 1) < p["tempo_atr"] * a:
            continue
        if abs(pb - pc) > p["ruecklauf"] * mast or (jc - jb) > p["fahne_max"] * max(jb - ja, 1):
            continue
        stop = pc - d * p["puffer_atr"] * a
        breite = jc - ja
        for j in range(int(jf[q]), min(_bein_ende(z, q, len(C)), int(jf[q]) + breite + 1)):
            if (d > 0 and L[j] <= stop) or (d < 0 and H[j] >= stop):
                break
            if (d > 0 and C[j] > pb) or (d < 0 and C[j] < pb):
                out.append((j, d, stop, pb + d * mast))
                break
    return out


def muster_kerze(k: dict, atr: np.ndarray, z: dict, p: dict) -> list[tuple]:
    """Umkehrkerze an einer alten Marke. Long: Hammer (unterer Docht mindestens docht mal die Spanne, Schluss im oberen
    Drittel) oder steigendes Engulfing (grüner Körper umfasst den roten Körper davor), Spanne mindestens kerze_atr ATR,
    und das Tief berührt ein altes Tief: einer der letzten marken festen Tief-Wendepunkte (fest vor dieser Kerze, Extrem
    mindestens alter_min Kerzen zurück), und der Schluss liegt über der Marke. Short spiegelbildlich (Sternschnuppe, fallendes
    Engulfing an einem alten Hoch). Stop hinter der Kerze plus Puffer, Ziel ziel_R mal das Risiko.
    Berühren heißt: Das Tief der Kerze liegt höchstens beruehr_atr ATR über der Marke und höchstens durch_atr ATR
    darunter."""
    H, L, C, O = k["H"], k["L"], k["C"], k["O"]
    typ, je, pr, jf = z["typ"], z["je"], z["preis"], z["jf"]
    out = []
    for j in range(1, len(C)):
        a = atr[j]
        if not np.isfinite(a):
            continue
        sp = H[j] - L[j]
        if sp < p["kerze_atr"] * a or sp <= 0:
            continue
        k_lo, k_hi = min(O[j], C[j]), max(O[j], C[j])
        hammer = (k_lo - L[j]) >= p["docht"] * sp and C[j] >= H[j] - sp / 3.0
        stern = (H[j] - k_hi) >= p["docht"] * sp and C[j] <= L[j] + sp / 3.0
        eng_auf = C[j] > O[j] and C[j - 1] < O[j - 1] and O[j] <= C[j - 1] and C[j] >= O[j - 1]
        eng_ab = C[j] < O[j] and C[j - 1] > O[j - 1] and O[j] >= C[j - 1] and C[j] <= O[j - 1]
        auf, ab = hammer or eng_auf, stern or eng_ab
        if auf == ab:
            continue
        d = 1 if auf else -1
        fest = np.flatnonzero((jf < j) & (typ == -d) & (je <= j - p["alter_min"]))[-p["marken"]:]
        if not len(fest):
            continue
        s = pr[fest]
        if d > 0:
            treffer = (s >= L[j] - p["beruehr_atr"] * a) & (s <= L[j] + p["durch_atr"] * a) & (C[j] > s)
            stop = L[j] - p["puffer_atr"] * a
        else:
            treffer = (s <= H[j] + p["beruehr_atr"] * a) & (s >= H[j] - p["durch_atr"] * a) & (C[j] < s)
            stop = H[j] + p["puffer_atr"] * a
        if treffer.any():
            out.append((j, d, stop, None))
    return out


MUSTER = {"doppel": muster_doppel, "kopf_schulter": muster_kopf_schulter, "dreieck": muster_dreieck,
          "fahne": muster_fahne, "kerze": muster_kerze}


def einstieg(m, i_ab: int, p: dict, termine: np.ndarray) -> int:
    """Erste Fünf-Minuten-Kerze ab i_ab außerhalb der Stunde 17 bis 18 Uhr New York, außerhalb der Sperre um den
    Tageswechsel (sperre_utc) und nicht 15 Minuten um Fed, CPI und NFP, höchstens frist_min nach der Kerze i_ab (der
    ersten Kerze nach dem Signal, nach einem Freitag also erst am Sonntagabend). -1, wenn keine passt."""
    a_, b_ = p["sperre_utc"]
    i = int(i_ab)
    if i >= m.n - 1:
        return -1
    frist = m.t[i] + np.timedelta64(int(p["frist_min"]), "m")
    while i < m.n - 1 and m.t[i] <= frist:
        utc_min = int((m.t[i] - m.t[i].astype("datetime64[D]")) / MIN)
        frei = m.ms17[i] >= 60 and not (a_ <= utc_min <= b_)
        if frei and len(termine) and np.min(np.abs((termine - m.t[i]) / MIN)) <= p["termin_sperre_min"]:
            frei = False
        if frei:
            return i
        i += 1
    return -1


def regel_muster(m, cfg: dict, p: dict, termine: np.ndarray) -> list[dict]:
    k = nur_volle(kerzen(m, int(p["kerze_min"])), int(p["min_kerzen"]))
    if len(k["C"]) < 50:
        return []
    atr = rb._wilder(k["tr"], int(p["atr_n"]))
    z = zickzack(k["H"], k["L"], atr, float(p["zickzack_atr"]))
    treffer = MUSTER[p["muster"]](k, atr, z, p)
    sig = []
    for j, d, stop, ziel in treffer:
        i0 = einstieg(m, int(k["b"][j]) + 1, p, termine)
        if i0 < 0:
            continue
        g = m.gpos[m.tix[i0]]
        if g < 1:
            continue
        e = float(m.o[i0])
        sd = (e - stop) * d
        if not np.isfinite(atr[j]) or sd < p["stop_min_atr"] * atr[j]:
            continue
        zd = float(p["ziel_R"]) * sd if ziel is None else (ziel - e) * d
        if zd <= 0:
            continue
        j_aus = min(j + int(p["halte_kerzen"]), len(k["C"]) - 1)
        sig.append({"i0": int(i0), "d": int(d), "sd": float(sd), "zd": float(zd), "t_max": k["schluss"][j_aus]})
    return sig


# ---------------------------------------------------------------------------------------------------------------------
# Bilder der Tageskerzen und die drei Bild-Modelle

def tageskerzen(m) -> dict:
    """Je gültigem Handelstag Eröffnung, Hoch, Tief, Schluss ohne die Stunde 17 bis 18 Uhr New York (wie die
    Tageskerze in rueckblick.Markt). Eröffnung ist die erste Fünf-Minuten-Kerze ab 18:00 New York."""
    erst = np.full(len(m.tage), -1, np.int64)
    ab18 = np.flatnonzero(m.ms17 >= 60)
    tix18 = m.tix[ab18]
    u, pos = np.unique(tix18, return_index=True)
    erst[u] = ab18[pos]
    o = np.where(erst[m.gi] >= 0, m.o[np.maximum(erst[m.gi], 0)], np.nan)
    return {"O": o, "H": m.gh, "L": m.gl, "C": m.gc, "tag": m.gtag}


def bilder(O: np.ndarray, H: np.ndarray, L: np.ndarray, C: np.ndarray, enden: np.ndarray, p: dict) -> np.ndarray:
    """Schwarz-Weiß-Bilder (uint8, 0 oder 255), je Ende g die Tage g-19 bis g. Je Tag drei Spalten: links ein Punkt
    für die Eröffnung, in der Mitte der Balken vom Tief zum Hoch, rechts ein Punkt für den Schluss. Dazu die
    20-Tage-Linie der Schlüsse (Mitte jedes Tages, dazwischen gerade verbunden). Höchstes Hoch und tiefstes Tief des
    Bildes (mit der Linie) füllen die ganze Höhe, oben ist Zeile 0."""
    n_tage, hoehe = int(p["bild_tage"]), int(p["bild_hoehe"])
    breite = 3 * n_tage
    ma = pd.Series(C).rolling(int(p["linie_tage"])).mean().to_numpy()
    fenster = enden[:, None] - n_tage + 1 + np.arange(n_tage)[None, :]
    o, h, l, c, mm = (x[fenster] for x in (O, H, L, C, ma))
    lo = np.minimum(np.nanmin(l, axis=1), np.nanmin(mm, axis=1))
    hi = np.maximum(np.nanmax(h, axis=1), np.nanmax(mm, axis=1))
    sp = np.where(hi > lo, hi - lo, 1.0)

    def zeile(x):
        return np.clip(np.rint((hi[:, None] - x) / sp[:, None] * (hoehe - 1)), 0, hoehe - 1).astype(np.int64)

    zo, zh, zl, zc, zm = zeile(o), zeile(h), zeile(l), zeile(c), zeile(mm)
    img = np.zeros((len(enden), hoehe, breite), np.uint8)
    r = np.arange(hoehe)[None, :]
    nr = np.arange(len(enden))
    for t in range(n_tage):
        img[nr, zo[:, t], 3 * t] = 255
        img[nr, zc[:, t], 3 * t + 2] = 255
        balken = (r >= zh[:, t:t + 1]) & (r <= zl[:, t:t + 1])
        img[:, :, 3 * t + 1] = np.where(balken, 255, img[:, :, 3 * t + 1])
    # Linie: Mitte der Tage (Spalte 3t+1), dazwischen linear
    xs = 3 * np.arange(n_tage) + 1
    for x in range(1, breite - 1):
        t = min(max((x - 1) // 3, 0), n_tage - 2)
        w = (x - xs[t]) / 3.0
        y = np.rint(zm[:, t] * (1 - w) + zm[:, t + 1] * w).astype(np.int64)
        img[nr, np.clip(y, 0, hoehe - 1), x] = 255
    return img


def bild_daten(maerkte: list, p: dict) -> dict:
    """Alle Bilder aller Märkte mit Ziel ("steigt der Schluss in 5 Handelstagen") und Datum."""
    teile = []
    for m in maerkte:
        tk = tageskerzen(m)
        n = len(tk["C"])
        vor = int(p["bild_tage"]) + int(p["linie_tage"]) - 1
        g = np.arange(vor, n)
        h = int(p["horizont_tage"])
        fenster = g[:, None] - int(p["bild_tage"]) + 1 + np.arange(int(p["bild_tage"]))[None, :]
        ok = np.isfinite(tk["O"][fenster]).all(axis=1) & np.isfinite(m.atr_vor[np.minimum(g + 1, n - 1)])
        g = g[ok]
        y = np.full(len(g), np.nan)
        hat = g + h < n
        y[hat] = (tk["C"][g[hat] + h] > tk["C"][g[hat]]).astype(float)
        ziel_tag = np.where(hat, tk["tag"][np.minimum(g + h, n - 1)], np.datetime64("NaT", "D"))
        img = bilder(tk["O"], tk["H"], tk["L"], tk["C"], g, p)
        teile.append({"sym": np.full(len(g), m.sym), "g": g, "tag": tk["tag"][g], "ziel_tag": ziel_tag, "y": y, "img": img})
    return {x: np.concatenate([t[x] for t in teile]) for x in teile[0]}


def _flach(img: np.ndarray, pool: int) -> np.ndarray:
    """Bilder zu Vektoren, je pool x pool Punkte gemittelt (Werte 0 bis 1)."""
    n, hh, bb = img.shape
    x = img.reshape(n, hh // pool, pool, bb // pool, pool).mean(axis=(2, 4)) / 255.0
    return x.reshape(n, -1).astype(np.float32)


def _logloss(q: np.ndarray, y: np.ndarray) -> float:
    q = np.clip(q, 1e-6, 1 - 1e-6)
    return float(-(y * np.log(q) + (1 - y) * np.log(1 - q)).mean())


def modell_logistisch(lern: np.ndarray, prue: np.ndarray, d: dict, p: dict) -> np.ndarray:
    X = _flach(d["img"], int(p["pool"]))
    mittel, streu = X[lern].mean(axis=0), X[lern].std(axis=0)
    streu = np.where(streu > 0, streu, 1.0)
    Z = np.column_stack([np.ones(len(X)), (X - mittel) / streu]).astype(np.float64)
    beste, w_beste = np.inf, None
    for strafe in p["strafen"]:
        w = gr.logistisch(Z[lern], d["y"][lern], float(strafe))
        ll = _logloss(1.0 / (1.0 + np.exp(-np.clip(Z[prue] @ w, -30, 30))), d["y"][prue])
        if ll < beste:
            beste, w_beste = ll, w
    return 1.0 / (1.0 + np.exp(-np.clip(Z @ w_beste, -30, 30)))


def modell_aehnlich(lern: np.ndarray, prue: np.ndarray, d: dict, p: dict) -> np.ndarray:
    """Die nachbarn ähnlichsten Lern-Bilder (Kosinus der zentrierten Vektoren) stimmen ab: Anteil "gestiegen"."""
    X = _flach(d["img"], int(p["pool"]))
    alle_lern = lern | prue
    X = X - X[alle_lern].mean(axis=0)
    X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
    B, yb = X[alle_lern], d["y"][alle_lern].astype(np.float32)
    k = int(p["nachbarn"])
    out = np.full(len(X), np.nan)
    for s in range(0, len(X), 2000):
        S = X[s:s + 2000] @ B.T
        nn = np.argpartition(-S, k, axis=1)[:, :k]
        out[s:s + 2000] = yb[nn].mean(axis=1)
    # Lern-Bilder würden sich selbst finden: dort keine Vorhersage (sie werden nie gehandelt)
    out[alle_lern] = np.nan
    return out


def modell_cnn(lern: np.ndarray, prue: np.ndarray, d: dict, p: dict, saat: int) -> np.ndarray:
    """Kleines faltendes Netz wie Jiang, Kelly und Xiu (2023) für 20-Tage-Bilder, mit weniger Filtern: drei Blöcke
    (5x3-Faltung, Batch-Norm, LeakyReLU, 2x1-Pooling), erster Block mit Schritt 3 und Dehnung 2 in der Höhe, dann
    Dropout 0,5 und eine Ausgabe für "steigt". Adam, Stopp, wenn der Prüfanteil zwei Runden nicht besser wird."""
    import torch
    from torch import nn

    torch.manual_seed(saat)
    np.random.seed(saat)
    torch.set_num_threads(int(p.get("threads", 4)))
    f1, f2, f3 = p["filter"]
    netz = nn.Sequential(
        nn.Conv2d(1, f1, (5, 3), stride=(3, 1), dilation=(2, 1), padding=(12, 1)), nn.BatchNorm2d(f1), nn.LeakyReLU(0.01),
        nn.MaxPool2d((2, 1)),
        nn.Conv2d(f1, f2, (5, 3), padding=(2, 1)), nn.BatchNorm2d(f2), nn.LeakyReLU(0.01), nn.MaxPool2d((2, 1)),
        nn.Conv2d(f2, f3, (5, 3), padding=(2, 1)), nn.BatchNorm2d(f3), nn.LeakyReLU(0.01), nn.MaxPool2d((2, 1)),
        nn.Flatten(), nn.Dropout(0.5))
    with torch.no_grad():
        n_aus = netz(torch.zeros(1, 1, int(p["bild_hoehe"]), 3 * int(p["bild_tage"]))).shape[1]
    netz.append(nn.Linear(n_aus, 1))
    for mod in netz:
        if isinstance(mod, (nn.Conv2d, nn.Linear)):
            nn.init.xavier_uniform_(mod.weight)
            nn.init.zeros_(mod.bias)
    X = torch.from_numpy((d["img"] > 0).astype(np.float32)).unsqueeze(1)
    y = torch.from_numpy(np.nan_to_num(d["y"]).astype(np.float32))
    il, ip = np.flatnonzero(lern), np.flatnonzero(prue)
    opt = torch.optim.Adam(netz.parameters(), lr=float(p["lernrate"]))
    verlust = nn.BCEWithLogitsLoss()
    rng = np.random.default_rng(saat)
    beste, stand, ohne = np.inf, None, 0

    def vorher(idx):
        netz.eval()
        with torch.no_grad():
            return torch.cat([torch.sigmoid(netz(X[idx[s:s + 4096]])).squeeze(1) for s in range(0, len(idx), 4096)])

    for runde in range(int(p["runden_max"])):
        netz.train()
        reihe = rng.permutation(il)
        for s in range(0, len(reihe), int(p["stapel"])):
            b = reihe[s:s + int(p["stapel"])]
            opt.zero_grad()
            v = verlust(netz(X[b]).squeeze(1), y[b])
            v.backward()
            opt.step()
        q = vorher(ip).numpy()
        ll = _logloss(q, d["y"][ip])
        print(f"  CNN Runde {runde + 1}: Prüfanteil Logloss {ll:.5f}", flush=True)
        if ll < beste - 1e-6:
            beste, stand, ohne = ll, {kk: vv.clone() for kk, vv in netz.state_dict().items()}, 0
        else:
            ohne += 1
            if ohne >= int(p["geduld"]):
                break
    netz.load_state_dict(stand)
    return vorher(np.arange(len(X))).numpy().astype(float)


_BILD_CACHE: dict = {}


def bild_vorhersagen(m, cfg: dict, p: dict, regel: str) -> dict:
    """Vorhersage je (Markt, Handelstag) für alle Märkte der Variante, einmal je Regel gerechnet und gemerkt."""
    schluessel = (regel, str(m.arbeit), m.bis, m.saat)
    if schluessel in _BILD_CACHE:
        return _BILD_CACHE[schluessel]
    maerkte = [gr.partner(m, s) for s in p["bild_maerkte"]]
    d = bild_daten(maerkte, p)
    lern_bis = np.datetime64(p["lernen_bis"])
    lern_alle = (d["tag"] >= np.datetime64(p["lernen_ab"])) & np.isfinite(d["y"]) & (d["ziel_tag"] <= lern_bis)
    monat = d["tag"].astype("datetime64[M]")
    alle_monate = np.arange(np.datetime64(p["lernen_ab"], "M"), np.datetime64(p["lernen_bis"], "M") + np.timedelta64(1, "M"))
    rng = np.random.default_rng(int(p["saat"]))
    pruef_monate = np.sort(rng.permutation(alle_monate)[:int(round(float(p["pruefanteil"]) * len(alle_monate)))])
    prue = lern_alle & np.isin(monat, pruef_monate)
    lern = lern_alle & ~prue
    art = p["modell"]
    if art == "logistisch":
        q = modell_logistisch(lern, prue, d, p)
    elif art == "aehnlich":
        q = modell_aehnlich(lern, prue, d, p)
    elif art == "cnn":
        qs = [modell_cnn(lern, prue, d, p, int(p["saat"]) + i) for i in range(int(p["netze"]))]
        q = np.mean(qs, axis=0)
    else:
        raise SystemExit(f"unbekanntes Bild-Modell {art}")
    schwelle = (d["tag"] >= np.datetime64(p["schwellen_ab"])) & (d["tag"] <= np.datetime64(p["schwellen_bis"])) & np.isfinite(q)
    if schwelle.sum() < 100:
        raise SystemExit("zu wenige Bilder im Schwellen-Jahr")
    unten, oben = np.quantile(q[schwelle], [p["quantil_unten"], p["quantil_oben"]])
    handeln = (d["tag"] >= np.datetime64(p["schwellen_ab"])) & np.isfinite(q)
    richtung = np.where(handeln & (q >= oben), 1, np.where(handeln & (q <= unten), -1, 0))
    out = {"sym": d["sym"], "g": d["g"], "q": q, "richtung": richtung, "unten": float(unten), "oben": float(oben),
           "lern": int(lern.sum()), "prue": int(prue.sum()),
           "trefferquote_lern": _treffer(q, d["y"], lern), "trefferquote_pruef": _treffer(q, d["y"], prue),
           "anteil_long": float((richtung[schwelle] > 0).mean()), "anteil_short": float((richtung[schwelle] < 0).mean())}
    print(f"  Bild-Modell {regel}: {out['lern']} Lern-, {out['prue']} Prüf-Bilder, Treffer Lernen "
          f"{out['trefferquote_lern']}, Prüfanteil {out['trefferquote_pruef']}, Schwellen {unten:.4f} / {oben:.4f}",
          flush=True)
    _BILD_CACHE[schluessel] = out
    return out


def _treffer(q: np.ndarray, y: np.ndarray, sel: np.ndarray) -> float | None:
    """Anteil richtiger Richtungen (Vorhersage ab 0,5 heißt steigt). None, wo das Modell keine Vorhersage hat (das
    Ähnlichkeits-Modell sagt für Lern-Bilder nichts, es fände sich selbst)."""
    ok = sel & np.isfinite(q)
    return round(float(((q[ok] >= 0.5) == (y[ok] > 0.5)).mean()), 4) if ok.any() else None


def regel_bild(m, cfg: dict, p: dict, termine: np.ndarray, regel: str) -> list[dict]:
    v = bild_vorhersagen(m, cfg, p, regel)
    meine = (v["sym"] == m.sym) & (v["richtung"] != 0)
    tk_n = len(m.gtag)
    h = int(p["horizont_tage"])
    sig = []
    for g, d in zip(v["g"][meine], v["richtung"][meine]):
        g = int(g)
        if g + h >= tk_n or not np.isfinite(m.atr_vor[g + 1]):
            continue
        start = m.t0[m.gi[g + 1]] + np.timedelta64(int(cfg["daten"]["pause_min"]), "m")
        i_ab = int(np.searchsorted(m.t, start))
        if i_ab >= m.n - 1 or m.tix[i_ab] != m.gi[g + 1]:
            continue
        i0 = einstieg(m, i_ab, p, termine)
        if i0 < 0 or m.tix[i0] != m.gi[g + 1]:
            continue
        t_max = rb_ny(m.gtag[g + h], int(p["aus_min"]))
        sig.append({"i0": int(i0), "d": int(d), "sd": float(p["stop_atr"]) * float(m.atr_vor[g + 1]), "zd": 0.0,
                    "t_max": t_max})
    return sig


def rb_ny(tag, minute: int):
    """Kalendertag (New York) plus Minute des Tages als UTC (datetime64[ns])."""
    return (pd.Timestamp(tag) + pd.Timedelta(minutes=minute)).tz_localize(NY).tz_convert("UTC").tz_localize(None) \
        .to_datetime64()


def signale(regel: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    p = {**cfg.get("gemeinsam", {}).get(cfg["regeln"][regel]["art"], {}), **cfg["regeln"][regel]}
    if p["art"] == "muster":
        return regel_muster(m, cfg, p, termine)
    if p["art"] == "bild":
        return regel_bild(m, cfg, p, termine, regel)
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
        gb = cfg["gemeinsam"]["bild"]
        gb["bild_maerkte"] = [s for s in gb["bild_maerkte"] if s != "GRXEUR"]
        erg, tr = rechne(arbeit, cfg, "2023-12-31T23:59", ("2021-03-01", "2023-12-29"), "2022-08-01")
        ziel, kopf = arbeit / "entwicklung_chart_muster", {"modus": "entwicklung, nur Kurse bis Ende 2023, kein Ergebnis"}
    elif modus == "probelauf":
        cfg = lade_vorab(pruefen=False)
        saat = int(argv[2])
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat)
        ziel, kopf = arbeit / f"probelauf_chart_muster_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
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
    for n, v in _BILD_CACHE.items():
        e = erg.get(n[0])
        if e is not None:
            e["bild_modell"] = {x: v[x] for x in ("lern", "prue", "trefferquote_lern", "trefferquote_pruef", "unten", "oben",
                                                  "anteil_long", "anteil_short")}
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    if modus == "rechnen":
        rb.schreibe(erg, tr, cfg, arbeit / "ergebnis_chart_muster", kopf)
    zeilen = []
    for n, e in erg.items():
        z, x = e.get("zufall", {}), e.get("zusatz", {})
        zeile = (f"{n:22s} {e.get('trades', 0):5d} T  {e.get('trades_je_woche')}/Wo  GF {e.get('gewinnfaktor')}  "
                 f"rob {e.get('gewinnfaktor_robust')}  Summe {e.get('summe_R')}  Treffer {e.get('trefferquote')}  "
                 f"H {e.get('haelfte_1', {}).get('gewinnfaktor')}/{e.get('haelfte_2', {}).get('gewinnfaktor')}  "
                 f"2026 {e.get('jahr_2026', {}).get('gewinnfaktor')}  Zufall {z.get('geschlagen_pct')} %  z {z.get('z')}  "
                 f"größter Verlust {x.get('groesster_verlust_R')}  -> {e.get('urteil')} {e.get('durchgefallen_bei', '')}")
        if modus == "entwicklung" and "--nur-zahl" in argv:
            zeile = f"{n:22s} {e.get('trades', 0):5d} Trades  {e.get('trades_je_woche')} je Woche"
        zeilen.append(zeile)
    print("\n".join(zeilen))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
