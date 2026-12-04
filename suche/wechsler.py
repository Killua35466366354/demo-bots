"""Komitee "Bots je nach Marktlage abwechseln" (04.12.2026): vier Prüfungen aus suche/VORAB_wechsler.yaml.

Kostenbremse für Pine-Gold K5, US-Trendschalter für die fünf Kauf-Bots auf US-Indizes, Gold/Silber-Paar auf Tag und
auf 4 Stunden. Dazu Auskunft ohne Holm (Vormonats-Sieger, Wechsel-Karte, Jahre ab 2015). Kein Bot, keine Order.

Aufruf:
    python -m suche.wechsler --festlegen "Grund"         Prüfsumme der Regeldatei ins Protokoll
    python -m suche.wechsler probelauf                    nur erfundene Daten, keine echten Kurse
    python -m suche.wechsler daten <Arbeit>               npz für XAUUSD/XAGUSD und Pine-K5 robust (nur mit Siegel)
    python -m suche.wechsler rechnen <Arbeit> <out.json>  die Rechnung (nur mit Siegel)
"""
from __future__ import annotations

import itertools
import json
import math
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_wechsler.yaml"
PROJEKT = pathlib.Path("/mnt/project-files")
EXPORT = PROJEKT / "bot-rat" / "2026-12-04" / "zehn-jahre" / "trades"
PM = pathlib.Path("/home/user/portfolio-manager")
SAAT = 20261204
HAUPT = ("2024-01-01", "2026-10-30 23:59")
HAELFTEN = (("2024-01-01", "2025-05-31 23:59"), ("2025-06-01", "2026-10-30 23:59"))
AUSKUNFT = ("2015-04-01", "2023-12-31 23:59")
EUR_JE_R = 10.0
SCHWELLE_KOSTEN = 0.10
NACHT = {"long": 0.065, "short": 0.02}
PAAR = {"gold_silber_tag": {"snap": (955,), "n": 60, "h": 20},
        "gold_silber_4std": {"snap": (235, 475, 715, 955, 1195, 1435), "n": 360, "h": 120}}
Z_EIN, Z_STOP, R_FAKTOR = 2.0, 3.5, 1.5


# ---------------------------------------------------------------- Siegel

def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), "VORAB_wechsler sha256 ") != sha256_text(text):
        raise SystemExit("suche/VORAB_wechsler.yaml steht so nicht im Protokoll. Erst --festlegen und committen.")
    return yaml.safe_load(text)


def festlegen(grund: str) -> None:
    text = VORAB.read_text(encoding="utf-8")
    yaml.safe_load(text)
    journal_add(f"{grund} VORAB_wechsler sha256 {sha256_text(text)}")
    print("VORAB_wechsler sha256", sha256_text(text))


# ---------------------------------------------------------------- Kennzahlen

def pf(r) -> float | None:
    r = np.asarray(r, float)
    g, v = r[r > 0].sum(), -r[r < 0].sum()
    return round(float(g / v), 3) if v > 0 else None


def kurz(r) -> dict:
    r = np.asarray(r, float)
    return {"trades": int(len(r)), "pf": pf(r), "summe_r": round(float(r.sum()), 2),
            "euro": round(float(r.sum() * EUR_JE_R)), "treffer": round(float((r > 0).mean()), 3) if len(r) else None}


def im(df: pd.DataFrame, von: str, bis: str, spalte: str = "ein") -> pd.DataFrame:
    return df[(df[spalte] >= pd.Timestamp(von)) & (df[spalte] <= pd.Timestamp(bis))]


def bewertung(df: pd.DataFrame, robust: pd.Series | None = None) -> dict:
    """Hürden aus suche/VORAB_bewertung_2024_26.yaml im Hauptfenster. df hat Spalten ein (Zeit) und r."""
    h = im(df, *HAUPT)
    out = {"haupt": kurz(h.r), "haelfte_1": kurz(im(h, *HAELFTEN[0]).r), "haelfte_2": kurz(im(h, *HAELFTEN[1]).r),
           "jahr_2026": kurz(h[h.ein.dt.year == 2026].r), "robust": kurz(robust) if robust is not None else None}
    ok = {"trades": out["haupt"]["trades"] >= 100, "gewinnfaktor": (out["haupt"]["pf"] or 0) >= 1.2,
          "haelften": all((out[k]["pf"] or 0) > 1.0 for k in ("haelfte_1", "haelfte_2")),
          "jahr_2026": out["jahr_2026"]["trades"] < 20 or (out["jahr_2026"]["pf"] or 0) > 1.0}
    if robust is not None:
        ok["robust"] = (out["robust"]["pf"] or 0) >= 1.0
    out["huerden"] = ok
    out["alle_huerden"] = all(ok.values())
    return out


def jahre(df: pd.DataFrame, von="2015-01-01", bis="2026-12-31") -> dict:
    d = im(df, von, bis + " 23:59")
    return {int(j): kurz(g.r) for j, g in d.groupby(d.ein.dt.year)}


def holm(ps: dict[str, float], alpha: float = 0.05) -> dict[str, bool]:
    ordnung = sorted(ps, key=lambda k: ps[k])
    out, weiter = {}, True
    for i, k in enumerate(ordnung):
        grenze = alpha / (len(ps) - i)
        weiter = weiter and ps[k] <= grenze
        out[k] = bool(weiter)
    return out


# ---------------------------------------------------------------- Kostenbremse

def streich_p(r: np.ndarray, weg: np.ndarray, laeufe: int = 2000, saat: int = SAAT) -> dict:
    m = int(weg.sum())
    echt = float(r[~weg].sum())
    if m == 0:
        return {"m": 0, "p": 1.0, "summe_variante": echt}
    rng = np.random.default_rng(saat)
    total = float(r.sum())
    zufall = np.array([total - r[rng.choice(len(r), m, replace=False)].sum() for _ in range(laeufe)])
    p = (1 + int((zufall >= echt - 1e-12).sum())) / (laeufe + 1)
    return {"m": m, "p": round(p, 4), "summe_variante": round(echt, 2), "summe_weg": round(float(r[weg].sum()), 2),
            "zufall_mittel": round(float(zufall.mean()), 2), "zufall_sd": round(float(zufall.std()), 2)}


def kostenbremse(pine: pd.DataFrame, robust: pd.DataFrame | None) -> dict:
    """pine: ein, r, anteil (Spread / Stop-Abstand). robust: dieselben Spalten aus dem Lauf mit Faktor 1,5."""
    weg_alle = pine.anteil > SCHWELLE_KOSTEN
    h = im(pine, *HAUPT)
    weg = (h.anteil > SCHWELLE_KOSTEN).to_numpy()
    sv = streich_p(h.r.to_numpy(), weg)
    gebremst = pine[~weg_alle]
    rob = rob_g = None
    if robust is not None:
        rh = im(robust, *HAUPT)
        rob, rob_g = rh.r, rh[rh.anteil <= SCHWELLE_KOSTEN].r
    return {"ohne_bremse": bewertung(pine, rob), "mit_bremse": bewertung(gebremst, rob_g), "streich_vergleich": sv,
            "anteil_weg_je_jahr": {int(j): round(float((g.anteil > SCHWELLE_KOSTEN).mean()), 3)
                                   for j, g in pine.groupby(pine.ein.dt.year)},
            "anteil_untergrenze_je_jahr": {int(j): round(float((g.anteil >= 0.2499).mean()), 3)
                                           for j, g in pine.groupby(pine.ein.dt.year)},
            "weg_je_jahr": jahre(pine[weg_alle]), "jahre_ohne": jahre(pine), "jahre_mit": jahre(gebremst)}


# ---------------------------------------------------------------- Trendschalter

def monate(von: str, bis: str) -> list[str]:
    return [str(p) for p in pd.period_range(von[:7], bis[:7], freq="M")]


def schalter_monate(w1: dict[str, int], liste: list[str]) -> list[str]:
    """Monat M ist geschaltet, wenn W1 am Ende von M-1 warnt."""
    return [m for m in liste if w1.get(str(pd.Period(m, "M") - 1)) == 1]


def monats_p(je_monat: pd.Series, aus: list[str], saat: int = SAAT) -> dict:
    """je_monat: Summe R je Monat (alle Monate des Hauptfensters). aus: geschaltete Monate."""
    k = len(aus)
    werte = je_monat.to_numpy(float)
    echt_weg = float(je_monat[aus].sum()) if k else 0.0
    if k == 0:
        return {"k": 0, "p": 1.0, "moeglichkeiten": 0}
    n = len(werte)
    anzahl = math.comb(n, k)
    if anzahl <= 100_000:
        weg = np.array([werte[list(c)].sum() for c in itertools.combinations(range(n), k)])
    else:
        rng = np.random.default_rng(saat)
        weg = np.array([werte[rng.choice(n, k, replace=False)].sum() for _ in range(20_000)])
    # Summe ohne die gestrichenen Monate mindestens so hoch wie beim Schalter = gestrichene Summe höchstens so hoch
    p = float((weg <= echt_weg + 1e-12).mean())
    return {"k": k, "p": round(p, 4), "moeglichkeiten": int(len(weg)), "summe_weg": round(echt_weg, 2)}


def trendschalter(gruppe: pd.DataFrame, w1: dict[str, int]) -> dict:
    gruppe = gruppe.copy()
    gruppe["monat"] = gruppe.ein.dt.to_period("M").astype(str)
    liste = monate(*HAUPT)
    aus = schalter_monate(w1, liste)
    h = im(gruppe, *HAUPT)
    je = h.groupby("monat").r.sum().reindex(liste, fill_value=0.0)
    alle_aus = schalter_monate(w1, monate("2015-04-01", HAUPT[1]))
    mit = gruppe[~gruppe.monat.isin(alle_aus)]
    return {"geschaltet_haupt": aus, "geschaltet_alle": alle_aus, "monats_vergleich": monats_p(je, aus),
            "ohne_schalter": bewertung(gruppe), "mit_schalter": bewertung(mit),
            "je_bot_weg_haupt": {b: kurz(g.r) for b, g in h[h.monat.isin(aus)].groupby("bot")},
            "jahre_ohne": jahre(gruppe), "jahre_mit": jahre(mit),
            "je_monat_haupt": {m: round(float(v), 2) for m, v in je.items()}}


# ---------------------------------------------------------------- Gold/Silber-Paar

class Paar:
    """Zwei Märkte auf gemeinsamen 5-Minuten-Kerzen. Arrays: t (UTC), o, c, sp (Spread in Kurs), nymin, tag."""

    def __init__(self, g: dict, s: dict):
        tg, ts = pd.Index(g["t"]), pd.Index(s["t"])
        gem = tg.intersection(ts)
        ig, is_ = tg.get_indexer(gem), ts.get_indexer(gem)
        self.t = gem.values
        self.go, self.gc, self.gs = g["o"][ig], g["c"][ig], g["sp"][ig]
        self.so, self.sc, self.ss = s["o"][is_], s["c"][is_], s["sp"][is_]
        self.nymin, self.tag = g["nymin"][ig], g["tag"][ig]
        self.n = len(self.t)

    def snapshots(self, uhr: tuple[int, ...]) -> np.ndarray:
        idx = np.flatnonzero(np.isin(self.nymin, uhr))
        return idx[idx + 1 < self.n]

    def ergebnis(self, d: int, e: int, x: int, sigma: float, f: float, am_ende: bool = False) -> tuple[float, int]:
        """R eines Trades. d = +1: Gold kaufen, Silber verkaufen. d = -1: umgekehrt. Ein zum Open von e, aus zum Open
        von x (am Datenende zum Schluss von x)."""
        gx = self.gc[x] if am_ende else self.go[x]
        sx = self.sc[x] if am_ende else self.so[x]
        if d == 1:
            rg = gx / (self.go[e] + self.gs[e] * f) - 1
            rs = 1 - (sx + self.ss[x] * f) / self.so[e]
        else:
            rg = 1 - (gx + self.gs[x] * f) / self.go[e]
            rs = sx / (self.so[e] + self.ss[e] * f) - 1
        naechte = int((self.tag[x] - self.tag[e]).astype("timedelta64[D]").astype(int))
        kosten = naechte / 365 * (NACHT["long"] + NACHT["short"])
        return float((rg + rs - kosten) / (R_FAKTOR * sigma)), naechte

    def kennlinie(self, uhr, n):
        S = self.snapshots(uhr)
        L = np.log(self.gc[S]) - np.log(self.sc[S])
        ser = pd.Series(L)
        mu, sd = ser.rolling(n).mean().to_numpy(), ser.rolling(n).std(ddof=1).to_numpy()
        z = (L - mu) / sd
        return S, z, sd

    def handel(self, uhr, n, h, von="2015-04-01", f=1.0) -> pd.DataFrame:
        S, z, sd = self.kennlinie(uhr, n)
        start = np.datetime64(pd.Timestamp(von))
        rows, pos = [], None
        for k in range(len(S)):
            if not np.isfinite(z[k]):
                continue
            if pos is not None:
                d, k0, e, sig = pos
                ziel = z[k] <= 0 if d == -1 else z[k] >= 0
                stop = z[k] >= Z_STOP if d == -1 else z[k] <= -Z_STOP
                zeit = k - k0 >= h
                if ziel or stop or zeit:
                    x = S[k] + 1
                    r, nae = self.ergebnis(d, e, x, sig, f)
                    rows.append({"ein": self.t[e], "aus": self.t[x], "d": d, "r": r, "halten": k - k0, "naechte": nae,
                                 "grund": "ziel" if ziel else ("stop" if stop else "zeit"), "sigma": sig})
                    pos = None
                continue
            if self.t[S[k] + 1] < start or sd[k] <= 0:
                continue
            if z[k] >= Z_EIN:
                pos = (-1, k, S[k] + 1, sd[k])
            elif z[k] <= -Z_EIN:
                pos = (1, k, S[k] + 1, sd[k])
        if pos is not None:
            d, k0, e, sig = pos
            x = self.n - 1
            r, nae = self.ergebnis(d, e, x, sig, f, am_ende=True)
            rows.append({"ein": self.t[e], "aus": self.t[x], "d": d, "r": r, "halten": len(S) - 1 - k0, "naechte": nae,
                         "grund": "datenende", "sigma": sig})
        df = pd.DataFrame(rows, columns=["ein", "aus", "d", "r", "halten", "naechte", "grund", "sigma"])
        df["ein"] = pd.to_datetime(df["ein"])
        return df

    def zufall(self, uhr, n, trades: pd.DataFrame, laeufe=1000, saat=SAAT, von=HAUPT[0], bis=HAUPT[1]) -> dict:
        h = im(trades, von, bis)
        if len(h) == 0:
            return {"p": 1.0, "laeufe": 0}
        S, z, sd = self.kennlinie(uhr, n)
        ts = self.t[S + 1]
        ok = np.flatnonzero((ts >= np.datetime64(pd.Timestamp(von))) & (ts <= np.datetime64(pd.Timestamp(bis)))
                            & np.isfinite(sd) & (sd > 0))
        halten = h.halten.to_numpy(int)
        rng = np.random.default_rng(saat)
        echt = float(h.r.sum())
        summen = []
        for _ in range(laeufe):
            hl = rng.permutation(halten)
            s = 0.0
            for hh in hl:
                kk = ok[ok + max(hh, 1) < len(S)]
                k = int(rng.choice(kk))
                x = S[k + max(hh, 1)] + 1
                d = 1 if rng.random() < 0.5 else -1
                s += self.ergebnis(d, S[k] + 1, x, sd[k], 1.0)[0]
            summen.append(s)
        summen = np.array(summen)
        p = (1 + int((summen >= echt - 1e-12).sum())) / (laeufe + 1)
        return {"p": round(p, 4), "laeufe": laeufe, "echt": round(echt, 2), "zufall_mittel": round(float(summen.mean()), 2),
                "zufall_sd": round(float(summen.std()), 2),
                "z": round(float((echt - summen.mean()) / summen.std()), 2) if summen.std() > 0 else None}


def paar_rechnen(paar: Paar, name: str, laeufe=1000) -> dict:
    c = PAAR[name]
    tr = paar.handel(c["snap"], c["n"], c["h"])
    rob = paar.handel(c["snap"], c["n"], c["h"], f=1.5)
    out = {"bewertung": bewertung(tr, im(rob, *HAUPT).r), "zufall": paar.zufall(c["snap"], c["n"], tr, laeufe),
           "jahre": jahre(tr), "gruende_haupt": im(tr, *HAUPT).grund.value_counts().to_dict(),
           "halten_median": float(im(tr, *HAUPT).halten.median()) if len(im(tr, *HAUPT)) else None,
           "long_gold_haupt": kurz(im(tr, *HAUPT).query("d == 1").r), "short_gold_haupt": kurz(im(tr, *HAUPT).query("d == -1").r)}
    return out, tr


def lade_npz(pfad: pathlib.Path) -> dict:
    z = np.load(pfad)
    return {k: z[k] for k in ("t", "o", "c", "sp", "nymin", "tag")}


# ---------------------------------------------------------------- Probelauf (nur erfundene Daten)

def erfundenes_paar(saat: int, rueckkehr: bool, jahre_n: float = 3.0) -> Paar:
    """Erfundene 5-Minuten-Kerzen Montag bis Freitag ohne 17-18 Uhr New York, ab 2024-01-01. Gold 1 % Tagesschwankung.
    rueckkehr=False: Silber unabhängig mit 2 %. rueckkehr=True: ln Silber = ln Gold minus L, L kehrt zum Mittel zurück
    (Halbwertszeit etwa 8 Handelstage, Tagesschwankung von L etwa 1,2 %)."""
    rng = np.random.default_rng(saat)
    tage = pd.bdate_range("2023-07-03", periods=int(260 * (jahre_n + 0.5)))
    t, nymin, tag = [], [], []
    for d in tage:
        for m in list(range(18 * 60, 24 * 60, 5)) + list(range(0, 17 * 60, 5)):
            ny = (d - pd.Timedelta(days=1) if m >= 18 * 60 else d) + pd.Timedelta(minutes=m)
            t.append(ny); nymin.append(m); tag.append(d)
    t = pd.DatetimeIndex(t).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    ok = ~t.isna()
    t = t[ok].tz_convert("UTC").tz_localize(None)
    nymin, tag = np.array(nymin)[ok], np.array(tag, dtype="datetime64[D]")[ok]
    n = len(t)
    je = 1 / 276
    lg = np.log(2000) + np.cumsum(rng.normal(0, 0.01 * math.sqrt(je), n))
    if rueckkehr:
        theta = math.log(2) / (8 * 276)
        L = np.empty(n); L[0] = math.log(80)
        eps = rng.normal(0, 0.012 * math.sqrt(je), n)
        for i in range(1, n):
            L[i] = L[i - 1] + theta * (math.log(80) - L[i - 1]) + eps[i]
        ls = lg - L
    else:
        ls = np.log(25) + np.cumsum(rng.normal(0, 0.02 * math.sqrt(je), n))
    def markt(lp, spread):
        c = np.exp(lp)
        o = np.r_[c[0], c[:-1]]
        return {"t": t.values, "o": o, "c": c, "sp": np.full(n, spread), "nymin": nymin, "tag": tag}
    return Paar(markt(lg, 0.35), markt(ls, 0.025))


def probelauf(welten: int = 200, paar_welten: int = 12) -> dict:
    rng = np.random.default_rng(SAAT)
    # Kostenbremse ohne Zusammenhang: R unabhängig vom Kostenanteil
    treffer = 0
    for w in range(welten):
        n = 3000
        ein = pd.Timestamp("2024-01-01") + pd.to_timedelta(rng.uniform(0, 1030, n), unit="D")
        r = np.where(rng.random(n) < 0.6, -rng.uniform(0.5, 1.2, n), rng.exponential(1.4, n))
        df = pd.DataFrame({"ein": ein, "r": r, "anteil": rng.uniform(0.03, 0.25, n)}).sort_values("ein")
        treffer += streich_p(df.r.to_numpy(), (df.anteil > SCHWELLE_KOSTEN).to_numpy(), laeufe=400, saat=w)["p"] <= 0.05
    kb = treffer / welten
    # Trendschalter ohne Zusammenhang: Monatssummen zufällig, drei zufällige Monate geschaltet
    treffer = 0
    liste = monate(*HAUPT)
    for w in range(welten):
        je = pd.Series(rng.normal(2, 6, len(liste)), index=liste)
        aus = list(rng.choice(liste, 3, replace=False))
        treffer += monats_p(je, aus)["p"] <= 0.05
    ts = treffer / welten
    # Paar: ohne Rückkehr soll es fast nie bestehen, mit eingebauter Rückkehr soll der Zufallsvergleich sie finden
    paar = {}
    for rueck in (False, True):
        for name, c in PAAR.items():
            ergebnisse = []
            for w in range(paar_welten):
                p = erfundenes_paar(1000 * w + 7, rueck)
                von, bis = "2024-01-01", "2026-10-30 23:59"
                tr = p.handel(c["snap"], c["n"], c["h"], von="2024-01-01")
                zf = p.zufall(c["snap"], c["n"], tr, laeufe=200, von=von, bis=bis)
                ergebnisse.append({"trades": len(tr), "pf": pf(tr.r), "p": zf["p"]})
            paar[f"{name}_{'mit' if rueck else 'ohne'}_rueckkehr"] = {
                "welten": paar_welten, "anteil_p_005": round(np.mean([e["p"] <= 0.05 for e in ergebnisse]), 3),
                "trades_median": float(np.median([e["trades"] for e in ergebnisse])),
                "pf_median": float(np.median([e["pf"] or 0 for e in ergebnisse]))}
    return {"kostenbremse_anteil_p_005": kb, "trendschalter_anteil_p_005": ts, "paar": paar}


# ---------------------------------------------------------------- echte Daten

def lade_pine() -> pd.DataFrame:
    x = pd.read_csv(EXPORT / "pine_k5_trades.csv.gz", parse_dates=["ein_utc"])
    return pd.DataFrame({"ein": x.ein_utc, "r": x.r, "anteil": x.spread_anteil_r}).sort_values("ein").reset_index(drop=True)


def lade_us() -> pd.DataFrame:
    teile = []
    for f, bot in (("williams_us_trades.csv.gz", "williams-us"), ("vix_sprung_us_trades.csv.gz", "vix-sprung-us")):
        x = pd.read_csv(EXPORT / f, parse_dates=["ein_utc"])
        teile.append(pd.DataFrame({"bot": bot, "ein": x.ein_utc, "r": x.R, "richtung": x.richtung}))
    k = pd.read_csv(EXPORT / "us_kauf_kern_trades.csv.gz", parse_dates=["einstieg"])
    # Die Ausfuhr der Rücksetzer- und Noise-Trades hat kein Richtungsfeld (pct ist die Rendite, nicht die Richtung).
    # Richtung 0 heißt unbekannt (Fehler im ersten Lauf 04.12.2026: das Vorzeichen von pct zählte Verlust-Trades).
    teile.append(pd.DataFrame({"bot": k.bot, "ein": k.einstieg, "r": k.r, "richtung": 0}))
    return pd.concat(teile).sort_values("ein").reset_index(drop=True)


def gegenprobe_us(us: pd.DataFrame) -> dict:
    """Hauptfenster gegen die gespeicherten Trades der Tests."""
    out = {}
    for f, v, bot in (("ergebnis_youtube_runde_trades.csv.gz", "williams_us", "williams-us"),
                      ("ergebnis_grosse_runde_trades.csv.gz", "vix_sprung_us", "vix-sprung-us")):
        x = pd.read_csv(ROOT / "suche" / f, parse_dates=["ein_utc"])
        x = im(x[x.variante == v].rename(columns={"ein_utc": "ein"}), *HAUPT)
        out[bot] = {"gespeichert": kurz(x.R), "export": kurz(im(us[us.bot == bot], *HAUPT).r)}
    n = pd.read_csv(PROJEKT / "strategie-suche" / "n1-n2" / "n1_n2_trades.csv", parse_dates=["einstieg"])
    for bot in ("r5-ruecksetzer-us500", "r5-ruecksetzer-us100", "r7-nasdaq-noise-long"):
        g = im(n[n.bot == bot].rename(columns={"einstieg": "ein"}), *HAUPT)
        out[bot] = {"gespeichert": kurz(g.r), "export": kurz(im(us[us.bot == bot], *HAUPT).r)}
    return out


def lade_w1() -> dict[str, int]:
    v = json.loads((PM / "journal" / "marktwetter.json").read_text(encoding="utf-8"))["verlauf"]
    return {r["monat"]: int(r["W1"]) for r in v}


def pine_robust(arbeit: pathlib.Path) -> None:
    """Pine-K5 abfang4h im Hauptfenster mit Faktor 1 und 1,5, dazu die Bremse wie ein Zwilling (vor dem Öffnen)."""
    from suche import pine5m as p5, pine5m_konto5 as k5, pine5m_abfang4h as ab
    ab.check_vorab()
    df = pd.read_csv(p5.DATEN / f"{k5.SYMBOL}_5min.csv.gz", parse_dates=["utc"], index_col="utc")
    df = df[df.index >= pd.Timestamp("2023-09-01")]
    df = df[~df.index.duplicated()].sort_index()
    spec = next(s for s in p5.maerkte() if s["symbol"] == k5.SYMBOL)

    class Zwilling(ab.Markt):
        def simuliere(self, von, bis, variante, faktor=1.0):
            offen, out = [], []
            for i, d in self.kandidaten(von, bis):
                i0 = i + 1
                offen = [o for o in offen if o["ie"] > i0 or (o["ie"] == i0 and o["grund"] not in ("pine",))]
                if d == 0:
                    seiten = {o["d"] for o in offen}
                    if len(seiten) != 1:
                        continue
                    d = seiten.pop()
                if len(offen) >= p5.MAX_OFFEN or self.sperre[i] or self.hg[i] == -d:
                    continue
                if self.spec["spread"] / self.r_dist(i) > SCHWELLE_KOSTEN:
                    continue
                tr = self.trade(i, d, variante, faktor)
                offen.append(tr)
                out.append(tr)
            return out

    m = ab.Markt(spec, df)
    zw = Zwilling(spec, df)
    for name, markt, f in (("faktor1", m, 1.0), ("robust", m, 1.5), ("zwilling", zw, 1.0)):
        tr = markt.simuliere(HAUPT[0], HAUPT[1], "abfang4h", f)
        rows = [{"ein": markt.t[t["i0"]], "r": t["r"], "anteil": spec["spread"] / t["r_dist"]} for t in tr]
        pd.DataFrame(rows).to_csv(arbeit / f"pine_{name}.csv.gz", index=False)
        print(name, len(rows), flush=True)


def daten(arbeit: pathlib.Path) -> None:
    check_vorab()
    arbeit.mkdir(parents=True, exist_ok=True)
    from suche import rueckblick_daten as rd
    for sym in ("XAUUSD", "XAGUSD"):
        if not (arbeit / f"{sym}.npz").exists():
            print(rd.baue(sym, arbeit), flush=True)
    pine_robust(arbeit)


# ---------------------------------------------------------------- Auskunft

def zwei_jahre_trades() -> pd.DataFrame:
    t = pd.read_csv(PROJEKT / "schatten-labor" / "alle_margin.csv", parse_dates=["ein"])[["id", "ein", "r"]]
    extra = {"modell-indizes": [("ergebnis_grosse_runde_trades.csv.gz", "modell_indizes")],
             "vix-sprung": [("ergebnis_grosse_runde_trades.csv.gz", "vix_sprung_us"),
                            ("ergebnis_grosse_runde2_trades.csv.gz", "vix_sprung_welt")],
             "williams-us": [("ergebnis_youtube_runde_trades.csv.gz", "williams_us")],
             "krypto-ausbruch4h": [("ergebnis_youtube_runde_trades.csv.gz", "ausbruch4h_krypto")],
             "krypto-bollinger": [("ergebnis_notizen_runde_trades.csv.gz", "bollinger_umkehr_krypto_weit")]}
    teile = [t]
    for bid, quellen in extra.items():
        for f, v in quellen:
            x = pd.read_csv(ROOT / "suche" / f, parse_dates=["ein_utc"])
            x = x[x.variante == v]
            teile.append(pd.DataFrame({"id": bid, "ein": x.ein_utc, "r": x.R}))
    a = pd.concat(teile)
    a = a[(a.ein >= "2024-11-01") & (a.ein <= "2026-10-31 23:59")].copy()
    a["monat"] = a.ein.dt.to_period("M").astype(str)
    return a


GRUPPE = {"gold-grossbox": "Gold", "pine-k5": "Gold", "pine-tp3": "Gold", "gold-ausbruch4h": "Gold", "gold-cb": "Gold",
          "gold-staffel": "Gold", "gold-zonen": "Gold", "williams-us": "US-Kauf", "vix-sprung": "US-Kauf",
          "r5-ruecksetzer-us500": "US-Kauf", "r5-ruecksetzer-us100": "US-Kauf", "r7-nasdaq-noise-long": "US-Kauf",
          "modell-indizes": "Indizes und Scalper", "welt-ausbruch4h": "Indizes und Scalper",
          "scalp-de40": "Indizes und Scalper", "scalp-us100": "Indizes und Scalper", "scalp-j225": "Indizes und Scalper",
          "r6-vortag-eurusd": "Devisen", "r6-vortag-gbpusd": "Devisen", "r6-vortag-gbpjpy": "Devisen",
          "r6-london-gbpusd": "Devisen", "r6-noise-usdjpy": "Devisen",
          "krypto-ausbruch4h": "Krypto", "krypto-bollinger": "Krypto"}


def vormonats_sieger(a: pd.DataFrame, k: int = 3) -> dict:
    tab = a.groupby(["monat", "id"]).r.agg(["sum", "size"]).reset_index()
    liste = sorted(a.monat.unique())
    zeilen = []
    for vor, m in zip(liste[:-1], liste[1:]):
        v = tab[tab.monat == vor].sort_values(["sum", "size"], ascending=False)
        wahl = list(v.id[:k])
        jetzt = tab[tab.monat == m].set_index("id")["sum"]
        beste = list(jetzt.sort_values(ascending=False).index[:k])
        zeilen.append({"monat": m, "wahl": wahl, "wahl_r": round(float(jetzt.reindex(wahl).fillna(0).sum()), 2),
                       "alle_r": round(float(jetzt.sum()), 2), "nachhinein": beste,
                       "nachhinein_r": round(float(jetzt.reindex(beste).fillna(0).sum()), 2)})
    s = lambda key: round(sum(z[key] for z in zeilen), 2)
    return {"monate": zeilen, "summe_wahl_r": s("wahl_r"), "summe_alle_r": s("alle_r"),
            "summe_nachhinein_r": s("nachhinein_r"),
            "monate_wahl_besser_als_alle": int(sum(z["wahl_r"] > z["alle_r"] for z in zeilen)), "monate_n": len(zeilen)}


def gold_spanne(paar: Paar) -> dict[str, float]:
    d = pd.DataFrame({"tag": paar.tag, "c": paar.gc})
    tag = d.groupby("tag").c.agg(["max", "min"])
    sp = (tag["max"] - tag["min"])
    sp.index = pd.to_datetime(sp.index)
    return {str(k): round(float(v), 1) for k, v in sp.groupby(sp.index.to_period("M")).mean().items()}


def wechsel_karte(a: pd.DataFrame, w1: dict, spanne: dict) -> dict:
    a = a.assign(gruppe=a.id.map(GRUPPE).fillna("andere"))
    tab = a.groupby(["monat", "gruppe"]).r.sum().unstack(fill_value=0.0).round(2)
    return {"monate": list(tab.index), "gruppen": {g: [float(x) for x in tab[g]] for g in tab.columns},
            "gold_spanne_dollar": [spanne.get(m) for m in tab.index],
            "w1_vormonat": [w1.get(str(pd.Period(m, "M") - 1)) for m in tab.index]}


# ---------------------------------------------------------------- Rechnen

def rechnen(arbeit: pathlib.Path, out: pathlib.Path) -> dict:
    check_vorab()
    res = {"regeldatei": "suche/VORAB_wechsler.yaml", "sha256": sha256_text(VORAB.read_text(encoding="utf-8"))}
    pine = lade_pine()
    rob = pd.read_csv(arbeit / "pine_robust.csv.gz", parse_dates=["ein"])
    f1 = pd.read_csv(arbeit / "pine_faktor1.csv.gz", parse_dates=["ein"])
    zw = pd.read_csv(arbeit / "pine_zwilling.csv.gz", parse_dates=["ein"])
    kb = kostenbremse(pine, rob)
    kb["gegenprobe_eigener_lauf_haupt"] = {"export": kurz(im(pine, *HAUPT).r), "eigener_lauf": kurz(f1.r)}
    kb["zwilling_auskunft"] = kurz(zw.r)
    res["kostenbremse_pine_k5"] = kb
    us = lade_us()
    w1 = lade_w1()
    ts = trendschalter(us, w1)
    ts["gegenprobe"] = gegenprobe_us(us)
    ts["verkaeufe"] = int((us.richtung < 0).sum())
    ts["richtung_unbekannt"] = int((us.richtung == 0).sum())
    res["us_trendschalter"] = ts
    paar = Paar(lade_npz(arbeit / "XAUUSD.npz"), lade_npz(arbeit / "XAGUSD.npz"))
    for name in PAAR:
        erg, tr = paar_rechnen(paar, name)
        tr.to_csv(out.parent / f"{name}_trades.csv.gz", index=False)
        res[name] = erg
    ps = {"kostenbremse_pine_k5": kb["streich_vergleich"]["p"], "us_trendschalter": ts["monats_vergleich"]["p"],
          "gold_silber_tag": res["gold_silber_tag"]["zufall"]["p"], "gold_silber_4std": res["gold_silber_4std"]["zufall"]["p"]}
    hb = holm(ps)
    res["holm"] = {"p": ps, "bestanden": hb}
    for name, schalter in (("kostenbremse_pine_k5", kb), ("us_trendschalter", ts)):
        mit, ohne = schalter["mit_schalter" if name == "us_trendschalter" else "mit_bremse"], \
            schalter["ohne_schalter" if name == "us_trendschalter" else "ohne_bremse"]
        besser = (mit["haupt"]["summe_r"] > ohne["haupt"]["summe_r"]) and ((mit["haupt"]["pf"] or 0) > (ohne["haupt"]["pf"] or 0))
        huerden = dict(mit["huerden"])
        if name == "us_trendschalter":
            huerden.pop("robust", None)
        k = (schalter["streich_vergleich"]["m"] if name != "us_trendschalter" else schalter["monats_vergleich"]["k"])
        if k == 0:
            u = "nicht prüfbar, durchgefallen"
        elif hb[name] and besser and all(huerden.values()):
            u = "bestanden"
        elif hb[name] and besser:
            u = "verbessert, aber unter der Hürde"
        else:
            u = "durchgefallen"
        res[name]["urteil"] = u
        res[name]["besser_als_ohne"] = besser
    for name in PAAR:
        b = res[name]["bewertung"]
        if b["alle_huerden"] and hb[name]:
            u = "bestanden"
        elif b["alle_huerden"] and ps[name] <= 0.05:
            u = "Kandidat, zählt als nicht bestanden"
        else:
            u = "durchgefallen"
        res[name]["urteil"] = u
    a = zwei_jahre_trades()
    res["auskunft"] = {"vormonats_sieger": vormonats_sieger(a), "wechsel_karte": wechsel_karte(a, w1, gold_spanne(paar)),
                       "gold_spanne_alle": gold_spanne(paar)}
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    return res


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        festlegen(argv[1] if len(argv) > 1 else "Wechsler festgelegt.")
    elif argv and argv[0] == "probelauf":
        print(json.dumps(probelauf(), indent=1, ensure_ascii=False))
    elif argv and argv[0] == "daten":
        daten(pathlib.Path(argv[1]))
    elif argv and argv[0] == "rechnen":
        r = rechnen(pathlib.Path(argv[1]), pathlib.Path(argv[2]))
        print(json.dumps({k: r[k].get("urteil") for k in ("kostenbremse_pine_k5", "us_trendschalter", *PAAR)}, ensure_ascii=False))
        print(json.dumps(r["holm"], ensure_ascii=False))
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
