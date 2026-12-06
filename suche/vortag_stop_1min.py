"""Vortag-Stop auf 1-Minuten-Kerzen (suche/VORAB_vortag_stop_1min.yaml, versiegelt 06.12.2026 15:58 UTC).

Spielt die Vortags-Regel (Stop-Orders am Hoch und Tief des Vortags, Ziel 25 % der Spanne, Ausstieg 16:45 New York) auf
1-Minuten-Bid-Kerzen von HistData ab. Die Viertelstunden, der Vortag und die ATR kommen aus denselben Funktionen wie
live (suche/r6_regeln.py: vt_tage, vt_vortag, VORTAG; ATR runde4b.atr_rma). Neu ist nur das Abspielen auf Minuten in
drei Lesarten der Einstiegsminute (freundlich, streng, ab der nächsten Minute), vier Stop-Weiten, drei Rutsch-Stufen und
zwei Spreads. Kein Bot, kein Konto, keine Order, kein Geld. Der Standby der Vortag-Bots ändert sich dadurch nicht.

Aufruf:
  python -m suche.vortag_stop_1min vorpruefen   Uhr der Minuten gegen Capital.com, druckt kein R
  python -m suche.vortag_stop_1min rechnen      Vorprüfung, dann alle Zeilen, Zufallsvergleich, Holm, Bericht
"""
from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from suche.gold_matrix import holm
from suche.r6_regeln import NY, VERSCH, VORTAG, ortszeit, vt_tage, vt_vortag
from suche.runde1 import journal_lines, last_value, sha256_text
from suche.runde4 import null_pf
from suche.runde4b import atr_rma

ROOT = Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_vortag_stop_1min.yaml"
KEY = "VORAB_vortag_stop_1min sha256 "
PROJEKT = Path("/mnt/project-files")
DATEN = PROJEKT / "strategie-suche"
M1 = DATEN / "scalper" / "m1"
KERZEN15 = DATEN / "runde3" / "kerzen"
AUSGABE = DATEN / "vortag-stop-1min"
ERGEBNIS_MD = ROOT / "suche" / "ergebnis_vortag_stop_1min.md"
ERGEBNIS_JSON = ROOT / "suche" / "ergebnis_vortag_stop_1min.json"
LIVE = ROOT / "journal" / "r6-bots" / "trades.jsonl"

PAARE = ("EURUSD", "GBPUSD", "GBPJPY")
FAMILIE_PAARE = ("EURUSD", "GBPUSD")
WEITEN = ("S10", "A05", "A10", "A20")
AUSKUNFT_WEITEN = ("A05_ausbruch",)
LESARTEN = ("streng", "freundlich", "ab_naechster_minute")
# Schwellen der Vorprüfung (VORAB daten.vorpruefung): Median der absoluten Abweichung je Monat in Pips.
SCHWELLE = {"EURUSD": 0.4, "GBPUSD": 0.4, "GBPJPY": 1.0}
VERGLEICH_VON, VERGLEICH_BIS = pd.Timestamp("2025-12-01"), pd.Timestamp("2026-10-31")
VERSCHOBEN = (-1, 1, -60, 60)
SAAT, LAEUFE = 20261206, 2000
SAAT_BOOT, BOOT = 20261207, 20000
MIN_ENDE = VORTAG["tag_ende"] - 15          # 16:45 New York
MIN_ORDER_BIS = VORTAG["tag_ende"] - 30     # 16:30 New York


def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("suche/VORAB_vortag_stop_1min.yaml steht so nicht im Protokoll. Nichts wird gerechnet.")
    return yaml.safe_load(text)["vortag_stop_1min"]


# --- Daten ------------------------------------------------------------------------------------------------------------

def uhr_umrechnen(idx) -> tuple[pd.DatetimeIndex, np.ndarray]:
    """HistData-Zeitstempel -> echtes UTC: (Zeitstempel + 2 h) als Ortszeit Europe/Athens, dann UTC (ohne Zone).
    Rückgabe (neuer Index, Maske der behaltenen Zeilen). Zeitstempel, die es in Athen nicht oder doppelt gibt, fallen
    weg."""
    loc = (pd.DatetimeIndex(idx) + pd.Timedelta(hours=2)).tz_localize("Europe/Athens", ambiguous="NaT",
                                                                       nonexistent="NaT")
    ok = ~np.asarray(loc.isna())
    return loc[ok].tz_convert("UTC").tz_localize(None), ok


def minuten(df: pd.DataFrame) -> pd.DataFrame:
    """Rohspalten utc, open, high, low, close -> Minuten mit echtem UTC-Index, doppelte Zeitstempel: der letzte gilt."""
    idx, ok = uhr_umrechnen(pd.to_datetime(df["utc"]))
    m = df.loc[ok, ["open", "high", "low", "close"]].astype(float)
    m.index = idx
    m = m[~m.index.duplicated(keep="last")].sort_index()
    return m


def minuten_laden(eintrag: dict) -> pd.DataFrame:
    pfad = M1 / eintrag["datei"]
    roh = pfad.read_bytes()
    if hashlib.sha256(roh).hexdigest() != eintrag["sha256"]:
        raise SystemExit(f"{pfad.name}: Prüfsumme passt nicht zur VORAB-Datei. Nichts wird gerechnet.")
    df = pd.read_csv(pfad)
    if len(df) + 1 != int(eintrag["zeilen"]):
        raise SystemExit(f"{pfad.name}: {len(df) + 1} Zeilen statt {eintrag['zeilen']}. Nichts wird gerechnet.")
    return minuten(df)


def viertelstunden(m: pd.DataFrame) -> pd.DataFrame:
    """Viertelstunden aus Minuten: Beginn volle Viertelstunde UTC, open erste, high max, low min, close letzte."""
    return m.resample("15min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


# --- Vorprüfung der Uhr -------------------------------------------------------------------------------------------------

def vorpruefung(m: pd.DataFrame, capital: pd.DataFrame, pip: float, schwelle: float) -> dict:
    """Schluss der Viertelstunden aus Minuten gegen close_bid von Capital.com, je Monat Median der absoluten Abweichung
    in Pips, mit richtiger Uhr und mit um -1, +1, -60, +60 Minuten verschobener Uhr. ok, wenn in jedem Monat die richtige
    Uhr höchstens `schwelle` und kleiner als jede verschobene ist."""
    cap = capital["close_bid"]
    out: dict = {"schwelle_pips": schwelle, "monate": {}, "ok": True}
    werte = {}
    for sh in (0,) + VERSCHOBEN:
        b = m[["close"]].copy()
        b.index = b.index + pd.Timedelta(minutes=sh)
        q = b.resample("15min", label="left", closed="left").agg({"close": "last"}).dropna()
        j = q.join(cap, how="inner")
        j = j[(j.index >= VERGLEICH_VON) & (j.index < VERGLEICH_BIS)]
        d = (j["close"] - j["close_bid"]).abs() / pip
        werte[sh] = d.groupby(j.index.to_period("M")).median()
        if sh == 0:
            out["kerzen"] = int(len(j))
    if not len(werte[0]):
        out["ok"] = False
        return out
    for mon, w in werte[0].items():
        andere = {sh: float(werte[sh].get(mon, np.inf)) for sh in VERSCHOBEN}
        gut = bool(w <= schwelle and all(w < a for a in andere.values()))
        out["monate"][str(mon)] = {"median": round(float(w), 3),
                                   "verschoben": {str(k): round(v, 3) for k, v in andere.items()}, "ok": gut}
        out["ok"] = out["ok"] and gut
    return out


# --- Tage und Einstiege ---------------------------------------------------------------------------------------------

@dataclass
class Setup:
    tag: str            # Handelstag (18:00 bis 17:00 New York)
    d: int              # echte Richtung
    marke: float        # ph (Long) oder pl (Short), Bid
    ref: float          # Füllkurs am Bid vor Spread und Rutschen (Marke, bei Lücke die Eröffnung der Minute)
    spanne: float
    atr: float          # ATR(14) der Viertelstunde 4:15 bis 4:30 New York
    atr_ausbruch: float  # ATR(14) der Viertelstunde vor der Ausbruchs-Viertelstunde (Auskunft)
    i_ein: int          # Position der Einstiegsminute in den Minuten-Arrays
    i_q_ende: int       # erste Position nach der Einstiegsviertelstunde
    i_ende: int         # erste Minute ab 16:45 New York (Ausstieg zur Eröffnung) oder, wenn schluss, letzte davor
    schluss: bool       # True: keine Minute 16:45 bis 17:00, Ausstieg zum Schluss von i_ende
    luecke: bool        # Einstiegsminute eröffnet schon hinter der Marke
    einstieg_utc: str


def _grenze_utc(tag: pd.Timestamp, minute: int) -> pd.Timestamp:
    """Minute `minute` des Handelstags `tag` (0 = 18:00 New York am Vortag) als UTC ohne Zone."""
    ny = pd.Timestamp(tag) + pd.Timedelta(minutes=minute) - VERSCH
    return ny.tz_localize(NY).tz_convert("UTC").tz_localize(None)


def setups(m: pd.DataFrame, von: str, bis: str) -> list[Setup]:
    """Ein Setup je Handelstag in [von, bis] (Datum des Handelstags), wenn die Regel wie live einen Trade gibt."""
    q = viertelstunden(m)
    atr = pd.Series(atr_rma(q["high"].to_numpy(float), q["low"].to_numpy(float), q["close"].to_numpy(float),
                            VORTAG["atr_n"]), index=q.index)
    qpos = pd.Series(np.arange(len(q)), index=q.index)
    tage = vt_tage(q)
    t_min = m.index.to_numpy()
    o, h, lo = (m[k].to_numpy(float) for k in ("open", "high", "low"))
    out: list[Setup] = []
    alle = sorted(tage)
    letzte_vortag: tuple[float, float] | None = None
    for tag in alle:
        if not (pd.Timestamp(von) <= tag <= pd.Timestamp(bis)):
            continue
        vt = vt_vortag(tage, tag)
        if vt is None:
            continue
        ph, pl = vt
        spanne = ph - pl
        if not spanne > 0:
            continue
        heute = tage[tag]
        v_h = ortszeit(heute.index, NY) + VERSCH
        mod = np.asarray(v_h.hour * 60 + v_h.minute)
        hoch_q = heute["high"].to_numpy(float) > ph
        tief_q = heute["low"].to_numpy(float) < pl
        treffer = np.flatnonzero(hoch_q | tief_q)
        if not len(treffer):
            continue
        k = int(treffer[0])
        beginn = int(mod[k])
        if hoch_q[k] and tief_q[k]:
            continue
        if beginn <= VORTAG["uhrzeit_ueber"] or beginn >= MIN_ORDER_BIS:
            continue
        vor = np.flatnonzero(mod <= VORTAG["uhrzeit_ueber"])
        if not len(vor):
            continue
        t_atr = heute.index[int(vor[-1])]
        p_atr = int(qpos[t_atr])
        a = float(atr.iloc[p_atr])
        if p_atr + 1 < 5 * VORTAG["atr_n"] or not (np.isfinite(a) and a > 0):
            continue
        t_q = heute.index[k]
        p_q = int(qpos[t_q])
        a_aus = float(atr.iloc[p_q - 1]) if p_q >= 1 else np.nan
        d = 1 if hoch_q[k] else -1
        i0 = int(np.searchsorted(t_min, np.datetime64(t_q)))
        i1 = int(np.searchsorted(t_min, np.datetime64(t_q + pd.Timedelta(minutes=15))))
        seg = h[i0:i1] > ph if d > 0 else lo[i0:i1] < pl
        if not seg.any():
            continue
        i_ein = i0 + int(np.argmax(seg))
        marke = ph if d > 0 else pl
        luecke = bool(o[i_ein] > marke) if d > 0 else bool(o[i_ein] < marke)
        ref = float(o[i_ein]) if luecke else float(marke)
        t1645, t1700 = _grenze_utc(tag, MIN_ENDE), _grenze_utc(tag, VORTAG["tag_ende"])
        i_e = int(np.searchsorted(t_min, np.datetime64(t1645)))
        if i_e < len(t_min) and t_min[i_e] < np.datetime64(t1700):
            i_ende, schluss = i_e, False
        else:
            i_ende, schluss = i_e - 1, True
        if i_ende <= i_ein:
            continue
        out.append(Setup(str(tag.date()), d, float(marke), ref, float(spanne), a, a_aus, i_ein, i1, i_ende, schluss,
                         luecke, str(pd.Timestamp(t_min[i_ein]))))
    return out


# --- Abspielen ------------------------------------------------------------------------------------------------------

@dataclass
class Arrays:
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray


def abstand(s: Setup, weite: str) -> float:
    if weite == "S10":
        return VORTAG["stop_anteil"] * s.spanne
    if weite == "A05_ausbruch":
        return 0.5 * s.atr_ausbruch
    return {"A05": 0.5, "A10": 1.0, "A20": 2.0}[weite] * s.atr


def spiele(a: Arrays, s: Setup, d: int, stop_abst: float, sp: float, rutsch: float, lesart: str) -> dict:
    """Ein Trade in Richtung d (d = s.d echt, d = -s.d gespiegelt: gleiche Minute, gleiche Marke, gleicher Füllkurs,
    Stop und Ziel an der Marke gespiegelt). sp und rutsch in Preis. Rückgabe r, grund, minuten bis zum Ausstieg."""
    marke, ref, i = s.marke, s.ref, s.i_ein
    stop = marke - d * stop_abst
    ziel = marke + d * VORTAG["ziel_anteil"] * s.spanne
    ein = ref + sp + rutsch if d > 0 else ref - rutsch
    risiko = (marke + sp) - stop if d > 0 else stop - marke
    aus, grund, k_aus = None, "zeit", s.i_ende

    o, hh, ll, cc = float(a.o[i]), float(a.h[i]), float(a.l[i]), float(a.c[i])
    if lesart == "streng":
        if (ll <= stop) if d > 0 else (hh + sp >= stop):
            aus, grund = ((min(stop, ref) - rutsch) if d > 0 else (max(stop, ref + sp) + rutsch)), "stop"
        elif (hh >= ziel) if d > 0 else (ll + sp <= ziel):
            aus, grund = (max(ziel, ref) if d > 0 else min(ziel, ref + sp)), "ziel"
        k_aus = i
    elif lesart == "freundlich":
        pfad = [o, hh, ll, cc] if (hh - o) < (o - ll) else [o, ll, hh, cc]
        if (s.d > 0 and o >= s.marke) or (s.d < 0 and o <= s.marke):
            start = 0
        else:
            start = next((j for j in range(1, 4) if (pfad[j] >= s.marke if s.d > 0 else pfad[j] <= s.marke)), 0)
        for v in pfad[start:]:
            kurs = v if d > 0 else v + sp
            if (kurs <= stop) if d > 0 else (kurs >= stop):
                aus, grund = (stop - rutsch if d > 0 else stop + rutsch), "stop"
                break
            if (kurs >= ziel) if d > 0 else (kurs <= ziel):
                aus, grund = ziel, "ziel"
                break
        k_aus = i
    if aus is None:
        letzte = s.i_ende if s.schluss else s.i_ende - 1
        if letzte > i:
            lo_, hi_, op_ = a.l[i + 1:letzte + 1], a.h[i + 1:letzte + 1], a.o[i + 1:letzte + 1]
            if d > 0:
                st, zi = lo_ <= stop, hi_ >= ziel
            else:
                st, zi = hi_ + sp >= stop, lo_ + sp <= ziel
            j_st = int(np.argmax(st)) if st.any() else None
            j_zi = int(np.argmax(zi)) if zi.any() else None
            if j_st is not None and (j_zi is None or j_st <= j_zi):
                op = float(op_[j_st])
                aus = (min(stop, op) - rutsch) if d > 0 else (max(stop, op + sp) + rutsch)
                grund, k_aus = "stop", i + 1 + j_st
            elif j_zi is not None:
                op = float(op_[j_zi])
                aus = max(ziel, op) if d > 0 else min(ziel, op + sp)
                grund, k_aus = "ziel", i + 1 + j_zi
        if aus is None:
            k_aus = s.i_ende
            aus = float(a.c[s.i_ende] if s.schluss else a.o[s.i_ende]) + (sp if d < 0 else 0.0)
            grund = "zeit"
    r = (aus - ein) * d / risiko
    return {"r": float(r), "grund": grund, "min": int(k_aus - i), "in_viertelstunde": bool(k_aus < s.i_q_ende)}


# --- Kennzahlen -----------------------------------------------------------------------------------------------------

def pf(r: np.ndarray) -> float | None:
    if not len(r):
        return None
    g, v = float(r[r > 0].sum()), float(-r[r < 0].sum())
    return round(g / v, 3) if v > 0 else (99.0 if g > 0 else None)


def kennzahlen(tr: list[dict], abst_pips: np.ndarray | None = None) -> dict:
    r = np.array([t["r"] for t in tr], float)
    n = len(r)
    if not n:
        return {"trades": 0}
    kum = np.cumsum(r)
    rueck = float(np.max(np.maximum.accumulate(np.r_[0.0, kum])[1:] - kum)) if n else 0.0
    stops = [t for t in tr if t["grund"] == "stop"]
    out = {"trades": n, "treffer": round(float(np.mean(r > 0)), 3), "pf": pf(r), "erwartung": round(float(r.mean()), 4),
           "summe_r": round(float(r.sum()), 2), "rueckgang_r": round(rueck, 2),
           "stop_quote": round(len(stops) / n, 3),
           "stop_einstiegsminute": round(sum(t["min"] == 0 for t in stops) / n, 3),
           "stop_bis_1_minute": round(sum(t["min"] <= 1 for t in stops) / n, 3),
           "stop_in_viertelstunde": round(sum(t["in_viertelstunde"] for t in stops) / n, 3)}
    if abst_pips is not None and len(abst_pips) == n:
        out["stop_unter_2_pips"] = round(float(np.mean(abst_pips < 2.0)), 3)
    return out


FENSTER_REIHE = ("haupt", "auskunft_2023", "j2024", "auswahl_2025_26", "j2026", "erste", "zweite")


def fenster_grenzen(cfg: dict) -> dict:
    f = cfg["fenster"]
    out = {"haupt": f["haupt"], "auskunft_2023": f["auskunft_2023"]}
    out.update(f["getrennt_berichtet"])
    out.update(f["haelften"])
    return {k: (str(v["von"]), str(v["bis"])) for k, v in out.items()}


def bootstrap_p(r: np.ndarray, rng: np.random.Generator, n: int = BOOT) -> float | None:
    if not len(r):
        return None
    mittel = np.empty(n)
    for k in range(0, n, 2000):
        z = rng.integers(0, len(r), size=(min(2000, n - k), len(r)))
        mittel[k:k + len(z)] = r[z].mean(1)
    return round(float(np.mean(mittel <= 0)), 4)


# --- Lauf -----------------------------------------------------------------------------------------------------------

def _daten(cfg: dict) -> dict:
    return {e["datei"].split("_")[0]: e for e in cfg["daten"]["dateien"]}


def lauf_vorpruefung(cfg: dict, cache: dict | None = None) -> dict:
    out = {}
    for paar, e in _daten(cfg).items():
        m = minuten_laden(e)
        if cache is not None:
            cache[paar] = m
        cap = pd.read_csv(KERZEN15 / f"{paar}_MINUTE_15.csv.gz", parse_dates=["utc"]).set_index("utc")
        out[paar] = vorpruefung(m, cap, float(e["pip"]), SCHWELLE[paar])
    return out


def rechnen(cfg: dict) -> dict:
    cache: dict = {}
    vp = lauf_vorpruefung(cfg, cache)
    if not all(v["ok"] for v in vp.values()):
        print(json.dumps(vp, indent=1))
        raise SystemExit("Vorprüfung der Uhr nicht bestanden. Nichts wird gerechnet.")
    daten = _daten(cfg)
    fenster = fenster_grenzen(cfg)
    spreads = cfg["daten"]["spread_pips"]
    AUSGABE.mkdir(parents=True, exist_ok=True)
    zeilen, familie, trades_csv = [], {}, []
    for paar in PAARE:
        e = daten[paar]
        pip = float(e["pip"])
        m = cache[paar]
        a = Arrays(*(m[k].to_numpy(float) for k in ("open", "high", "low", "close")))
        alle = setups(m, "2023-01-01", fenster["haupt"][1])
        rutsch_liste = cfg["rutschen"]["gbpjpy_pips" if paar == "GBPJPY" else "pips"]
        haupt_rutsch = float(cfg["rutschen"]["gbpjpy_haupt" if paar == "GBPJPY" else "haupt"])
        for weite in WEITEN + AUSKUNFT_WEITEN:
            abst = np.array([abstand(s, weite) for s in alle])
            gueltig = np.isfinite(abst) & (abst > 0)
            st = [s for s, g in zip(alle, gueltig) if g]
            ab = abst[gueltig]
            for lesart in LESARTEN:
                for faktor in (1.0, 1.5):
                    sp = float(spreads[paar]) * pip * faktor
                    for rp in rutsch_liste:
                        rr = float(rp) * pip
                        tr = [dict(spiele(a, s, s.d, x, sp, rr, lesart), tag=s.tag) for s, x in zip(st, ab)]
                        haupt = (lesart == "streng" and faktor == 1.0 and float(rp) == haupt_rutsch)
                        for fname in FENSTER_REIHE:
                            von, bis = fenster[fname]
                            sel = [k for k, t in enumerate(tr) if von <= t["tag"] <= bis]
                            k = kennzahlen([tr[j] for j in sel], ab[sel] / pip)
                            zeilen.append({"paar": paar, "weite": weite, "lesart": lesart, "spread": faktor,
                                           "rutschen_pips": float(rp), "fenster": fname, **k})
                        if haupt and weite in WEITEN:
                            von, bis = fenster["haupt"]
                            sel = [j for j, s in enumerate(st) if von <= s.tag <= bis]
                            r_echt = np.array([tr[j]["r"] for j in sel])
                            r_spiegel = np.array([spiele(a, st[j], -st[j].d, ab[j], sp, rr, lesart)["r"] for j in sel])
                            null = null_pf(r_echt, r_spiegel, LAEUFE, np.random.default_rng(SAAT))
                            pf_v = pf(r_echt)
                            g, v = float(r_echt[r_echt > 0].sum()), float(-r_echt[r_echt < 0].sum())
                            pf_roh = g / v if v > 0 else (99.0 if g > 0 else 0.0)
                            p = (1 + int(np.sum(null >= np.float32(pf_roh)))) / (1 + LAEUFE)
                            familie[f"{paar}_{weite}"] = {
                                "paar": paar, "weite": weite, "trades": int(len(sel)), "pf": pf_v, "p_zufall": round(p, 4),
                                "null_pf_median": round(float(np.median(null)), 3) if len(null) else None,
                                "bootstrap_p": bootstrap_p(r_echt, np.random.default_rng(SAAT_BOOT)),
                                "in_familie": paar in FAMILIE_PAARE}
                            for j in sel:
                                s = st[j]
                                trades_csv.append({"paar": paar, "weite": weite, "tag": s.tag, "d": s.d,
                                                   "einstieg_utc": s.einstieg_utc, "marke": s.marke, "ref": s.ref,
                                                   "luecke": s.luecke, "stop_pips": round(ab[j] / pip, 2),
                                                   "r_streng": round(tr[j]["r"], 4), "grund": tr[j]["grund"],
                                                   "minuten": tr[j]["min"]})
    pd.DataFrame(trades_csv).to_csv(AUSGABE / "trades_haupt_streng.csv", index=False)
    pd.DataFrame(zeilen).to_csv(AUSGABE / "alle_zeilen.csv", index=False)
    urteil = urteilen(cfg, zeilen, familie)
    return {"vorpruefung": vp, "familie": familie, "urteil": urteil, "zeilen": zeilen}


def _zeile(zeilen: list[dict], **k) -> dict:
    for z in zeilen:
        if all(z.get(a) == b for a, b in k.items()):
            return z
    return {"trades": 0}


def urteilen(cfg: dict, zeilen: list[dict], familie: dict) -> dict:
    ps = {k: v["p_zufall"] for k, v in familie.items() if v["in_familie"]}
    h = holm(ps)
    out = {}
    for key, f in familie.items():
        paar, weite = f["paar"], f["weite"]
        haupt_r = float(cfg["rutschen"]["gbpjpy_haupt" if paar == "GBPJPY" else "haupt"])
        stress_r = 2.0 if paar == "GBPJPY" else 1.0
        basis = dict(paar=paar, weite=weite, lesart="streng")
        hz = _zeile(zeilen, **basis, spread=1.0, rutschen_pips=haupt_r, fenster="haupt")
        rob = _zeile(zeilen, **basis, spread=1.5, rutschen_pips=haupt_r, fenster="haupt")
        e1 = _zeile(zeilen, **basis, spread=1.0, rutschen_pips=haupt_r, fenster="erste")
        e2 = _zeile(zeilen, **basis, spread=1.0, rutschen_pips=haupt_r, fenster="zweite")
        j26 = _zeile(zeilen, **basis, spread=1.0, rutschen_pips=haupt_r, fenster="j2026")
        stress = _zeile(zeilen, **basis, spread=1.0, rutschen_pips=stress_r, fenster="haupt")
        fr = _zeile(zeilen, paar=paar, weite=weite, lesart="freundlich", spread=1.0, rutschen_pips=haupt_r,
                    fenster="haupt")
        bed = {
            "trades_100": hz.get("trades", 0) >= 100,
            "pf_1_2": (hz.get("pf") or 0) >= 1.2,
            "spread_1_5_pf_1_0": (rob.get("pf") or 0) >= 1.0,
            "haelften_ueber_1": (e1.get("pf") or 0) > 1.0 and (e2.get("pf") or 0) > 1.0,
            "j2026_ueber_1": (j26.get("trades", 0) < 20) or (j26.get("pf") or 0) > 1.0,
            "holm": bool(h.get(key, False)),
            "stress_erwartung_ueber_0": (stress.get("erwartung") or -1) > 0,
        }
        out[key] = {"in_familie": f["in_familie"], "bestanden": f["in_familie"] and all(bed.values()),
                    "bedingungen": bed, "pf": hz.get("pf"), "trades": hz.get("trades"),
                    "erwartung": hz.get("erwartung"), "pf_freundlich": fr.get("pf"),
                    "pf_robust": rob.get("pf"), "pf_haelften": [e1.get("pf"), e2.get("pf")], "pf_2026": j26.get("pf"),
                    "erwartung_stress": stress.get("erwartung"), "p_zufall": f["p_zufall"]}
    return out


def live_trades() -> dict:
    if not LIVE.exists():
        return {}
    r = [json.loads(z) for z in LIVE.read_text(encoding="utf-8").splitlines() if z.strip()]
    r = [x for x in r if str(x.get("bot", "")).startswith("r6-vortag")]
    out: dict = {}
    for x in r:
        b = out.setdefault(x["bot"], {"trades": 0, "summe_r": 0.0, "stop": 0})
        b["trades"] += 1
        b["summe_r"] = round(b["summe_r"] + float(x.get("r") or 0), 2)
        b["stop"] += "Stop" in str(x.get("reason", ""))
    return out


def main(argv: list[str]) -> None:
    cfg = check_vorab()
    if not argv or argv[0] not in ("vorpruefen", "rechnen"):
        raise SystemExit(__doc__)
    if argv[0] == "vorpruefen":
        print(json.dumps(lauf_vorpruefung(cfg), indent=1))
        return
    erg = rechnen(cfg)
    erg["made"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    erg["vorab_sha256"] = sha256_text(VORAB.read_text(encoding="utf-8"))
    erg["live"] = live_trades()
    kurz = {k: v for k, v in erg.items() if k != "zeilen"}
    kurz["zeilen_haupt"] = [z for z in erg["zeilen"] if z["fenster"] in ("haupt", "j2024", "auskunft_2023")
                            and z["spread"] == 1.0]
    ERGEBNIS_JSON.write_text(json.dumps(kurz, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: kurz[k] for k in ("urteil", "familie", "live")}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
