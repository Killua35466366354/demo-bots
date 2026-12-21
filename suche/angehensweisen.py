"""Runde "Angehensweisen" vom 22.12.2026: neun verschiedene Wege, die laufenden Bots besser zu machen oder zu ergänzen.

Regeln: suche/VORAB_angehensweisen.yaml, versiegelt im Protokoll, bevor eine Zahl dieser neun Wege mit echten Ergebnissen
gerechnet wurde. Nur Auswertung. Kein Bot, kein Konto, keine Order, kein Geld.

- Einsatz (Teil A, auf Rückblick-Trades der laufenden Bots): einsatz_schwankung, einsatz_budget
- Auswahl (Teil B, dieselben Trades): zweitmeinung
- 4-Std.-Kerzen auf vier Rastern (Teil C, Rechnung von suche/rueckblick.py): raster_welt, raster_krypto, raster_gold
- Neue Quellen (Teil D und E): waehrung_schwung, waehrung_profis, auktion_us

Aufruf:
    python -m suche.angehensweisen --festlegen                      schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.angehensweisen probelauf <Arbeit> <Teil> [Saat] Welten ohne Vorteil und mit eingebautem Vorteil
    python -m suche.angehensweisen rechnen <Arbeit>                 die Rechnung (nur mit passender Prüfsumme, nur einmal)

Die Kursdateien bauen python -m suche.rueckblick_daten <Arbeit> und suche.youtube_runde.baue_krypto.
"""
from __future__ import annotations

import contextlib
import copy
import functools
import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche import verlust_sperre as vs
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_angehensweisen.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_angehensweisen"
KEY = "VORAB_angehensweisen sha256 "
PROJEKT = pathlib.Path("/mnt/project-files")
KURSE = PROJEKT / "strategie-suche" / "daten"
MIN = rb.MIN
WOCHE, MONAT = np.timedelta64(1, "W"), np.timedelta64(1, "M")


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["angehensweisen"]


def _datei(cfg: dict, name: str) -> pathlib.Path:
    """Fremde Datei aus dem Projektordner, nur mit der Prüfsumme aus der Regeldatei."""
    d = cfg["dateien"][name]
    pfad = PROJEKT / d["pfad"]
    if hashlib.sha256(pfad.read_bytes()).hexdigest() != d["sha256"]:
        raise SystemExit(f"{pfad.name} hat eine andere Prüfsumme als die Regeldatei")
    return pfad


# ---------------------------------------------------------------------------------------------------------------------
# Trades der Bots (Teil A und B)

def bot_trades(cfg: dict) -> pd.DataFrame:
    """Rückblick-Trades aller Bots der Liste: bis 10/2024 aus den Zehn-Jahres-Dateien, danach aus VORAB_verlust_sperre.
    aus = Zeitpunkt, ab dem das Ergebnis bekannt ist. Fehlt der Ausstieg (nur vor 11/2024), gilt Einstiegstag + 2."""
    neu = vs.laden(yaml.safe_load(vs.VORAB.read_text(encoding="utf-8"))["verlust_sperre"])
    alt = vs.zehn_jahre_laden()
    t = pd.concat([alt[["bot", "ein", "aus", "r"]], neu[["bot", "ein", "aus", "r"]]], ignore_index=True)
    t["ein"], t["aus"] = t["ein"].astype("datetime64[ns]"), t["aus"].astype("datetime64[ns]")
    familie = {b: f for f, bots in cfg["familien"].items() for b in bots}
    fremd = set(t["bot"]) - set(familie) - set(cfg["ohne_bots"])
    if fremd:
        raise SystemExit(f"Bots ohne Familie: {sorted(fremd)}")
    t = t[t["bot"].isin(familie)].copy()
    t["familie"] = t["bot"].map(familie)
    return t.sort_values(["ein", "bot", "aus"], kind="mergesort").reset_index(drop=True)


def _woche(zeit: pd.Series) -> np.ndarray:
    return zeit.to_numpy("datetime64[D]").astype("datetime64[W]")


def gewichte(t: pd.DataFrame, p: dict, monate: np.ndarray, budget: bool) -> pd.DataFrame:
    """Einsatz-Faktor je Monat und Bot. Benutzt nur Trades, deren Ergebnis vor Monatsbeginn bekannt war."""
    bots = sorted(t["bot"].unique())
    fam = t.groupby("bot")["familie"].first()
    lo, hi = p["grenzen"]
    aus = {}
    tage = t["aus"].to_numpy("datetime64[ns]")
    for mo in monate:
        ende = np.datetime64(mo, "ns")
        ab = np.datetime64(mo - np.timedelta64(int(p["rueckblick_monate"]), "M"), "ns")
        h = t[(tage < ende) & (tage >= ab)]
        g = h.groupby("bot")["r"].agg(["size", "std"]).reindex(bots)
        sig = g["std"].where((g["size"] >= p["min_trades"]) & (g["std"] > 0))
        w = (sig.median() / sig).clip(lo, hi).fillna(1.0)
        if budget:
            wochen = np.arange(np.datetime64(ab, "W") + WOCHE, np.datetime64(ende, "W"))
            x = pd.DataFrame({"w": _woche(h["aus"]), "f": h["familie"].to_numpy(),
                              "r": h["r"].to_numpy() * w.reindex(h["bot"]).to_numpy()})
            s = x.pivot_table(index="w", columns="f", values="r", aggfunc="sum").reindex(wochen).fillna(0.0).std()
            s = s.where(s > 0)
            w = w * fam.map((s.median() / s).clip(lo, hi)).reindex(bots).fillna(1.0)
        aus[mo] = w
    return pd.DataFrame(aus).T


def _monat(zeit: pd.Series) -> np.ndarray:
    return zeit.to_numpy("datetime64[M]")


def wochen_summen(t: pd.DataFrame, faktor: np.ndarray, von: str, bis: str) -> pd.Series:
    """Summe R je Kalenderwoche (Woche des Ausstiegs), Wochen ohne Trade zählen 0."""
    alle = np.arange(np.datetime64(von, "W"), np.datetime64(bis, "W") + WOCHE)
    s = pd.Series(t["r"].to_numpy() * faktor).groupby(_woche(t["aus"])).sum()
    return s.reindex(alle).fillna(0.0)


def sharpe(x: np.ndarray, achse: int = -1) -> np.ndarray:
    s = np.std(x, axis=achse, ddof=1)
    return np.mean(x, axis=achse) / np.where(s > 0, s, np.nan) * np.sqrt(52.0)


def block_p(x: np.ndarray, y: np.ndarray, block: int, laeufe: int, rng: np.random.Generator) -> dict:
    """Ledoit und Wolf (2008), vereinfacht: Unterschied der Sharpe-Zahlen zweier Wochenreihen, beide mit denselben
    zufälligen Wochen-Blöcken neu gezogen. p = Anteil der Ziehungen, deren Unterschied um mindestens den echten
    Unterschied über dem echten liegt (einseitig, zentriert)."""
    n = len(x)
    d = float(sharpe(x) - sharpe(y))
    start = rng.integers(0, n, size=(laeufe, int(np.ceil(n / block))))
    idx = ((start[:, :, None] + np.arange(block)[None, None, :]) % n).reshape(laeufe, -1)[:, :n]
    ds = sharpe(x[idx]) - sharpe(y[idx])
    ds = ds[np.isfinite(ds)]
    return {"unterschied": d, "p": float((1 + int((ds - d >= d).sum())) / (len(ds) + 1)),
            "streuung": float(ds.std(ddof=1))}


def tal(r: np.ndarray) -> float:
    k = np.cumsum(r)
    return float((np.maximum.accumulate(np.r_[0.0, k])[1:] - k).max())


def einsatz(t: pd.DataFrame, cfg: dict, budget: bool, rng: np.random.Generator, laeufe: int | None = None,
            zuordnungen: int | None = None) -> dict:
    p, f = cfg["einsatz"], cfg["fenster"]
    im = (t["aus"] >= f["von"]).to_numpy() & (t["aus"] < pd.Timestamp(f["bis"]) + pd.Timedelta(days=1)).to_numpy()
    w = t[im].sort_values("aus", kind="mergesort").reset_index(drop=True)
    monate = np.arange(np.datetime64(f["von"], "M") - MONAT, np.datetime64(f["bis"], "M") + MONAT)
    g = gewichte(t, p, monate, budget)
    zeile = g.index.get_indexer(_monat(w["ein"]).clip(monate[0], monate[-1]))
    spalte = g.columns.get_indexer(w["bot"])
    werte = g.to_numpy(float)
    faktor = werte[zeile, spalte]
    eins = np.ones(len(w))
    x, y = wochen_summen(w, faktor, f["von"], f["bis"]), wochen_summen(w, eins, f["von"], f["bis"])
    b = block_p(x.to_numpy(), y.to_numpy(), int(p["block_wochen"]), laeufe or int(p["laeufe"]), rng)
    out = {"trades": int(len(w)), "wochen": int(len(x)), "sharpe_neu": round(float(sharpe(x.to_numpy())), 3),
           "sharpe_heute": round(float(sharpe(y.to_numpy())), 3), "unterschied": round(b["unterschied"], 3),
           "streuung": round(b["streuung"], 3), "p": b["p"]}
    # Zufallsvergleich: dieselben Faktoren, aber zufällig auf die Bots verteilt (für alle Monate dieselbe Verteilung)
    zu = zuordnungen or int(p["zuordnungen"])
    alle = np.arange(np.datetime64(f["von"], "W"), np.datetime64(f["bis"], "W") + WOCHE)
    wi = np.clip(np.searchsorted(alle, _woche(w["aus"])), 0, len(alle) - 1)
    r = w["r"].to_numpy()
    zufall = np.empty(zu)
    for i in range(zu):
        perm = rng.permutation(werte.shape[1])
        zufall[i] = sharpe(np.bincount(wi, weights=r * werte[zeile, perm[spalte]], minlength=len(alle)))
    out["zufall_geschlagen_pct"] = round(100.0 * float((zufall < sharpe(x.to_numpy())).mean()), 1)
    mitte = np.datetime64(f["mitte"], "W")
    teile = {"haelfte_1": x.index < mitte, "haelfte_2": x.index >= mitte, "jahr_2026": x.index >= np.datetime64("2026-01-01", "W")}
    for k, sel in teile.items():
        out[k] = {"neu": round(float(sharpe(x[sel].to_numpy())), 3), "heute": round(float(sharpe(y[sel].to_numpy())), 3)}
    # Gleiches tiefstes Tal: wie viel Euro hätte jede Fassung auf 1.000 € gebracht, wenn beide gleich tief fallen dürfen
    ziel = float(p["tal_euro"])
    out["euro_bei_gleichem_tal"] = {}
    for k, fa in (("neu", faktor), ("heute", eins)):
        rr = r * fa
        e = ziel / tal(rr)
        out["euro_bei_gleichem_tal"][k] = {"euro_je_R": round(e, 2), "summe_euro": round(float(rr.sum()) * e)}
    out["gewichte_letzter_monat"] = {b_: round(float(v), 2) for b_, v in g.iloc[-1].items()}
    e = out["euro_bei_gleichem_tal"]
    out["huerden"] = {"Sharpe höher": out["unterschied"] > 0,
                      "Hälften": all(out[k]["neu"] > out[k]["heute"] for k in ("haelfte_1", "haelfte_2")),
                      "2026": out["jahr_2026"]["neu"] > out["jahr_2026"]["heute"],
                      "Zufall 95 %": out["zufall_geschlagen_pct"] >= cfg["huerden"]["min_rang_pct"],
                      "mehr Euro bei gleichem Tal": e["neu"]["summe_euro"] > e["heute"]["summe_euro"]}
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Zweitmeinung (Teil B): ein Modell sagt nur, ob der Zeitpunkt gut ist, nicht ob der Bot gut ist

MERKMALE = ["unruhe", "trend", "lage20", "tag1", "tage5", "heute", "vix", "vix5", "stunde", "wochentag", "offen",
            "offen_familie", "letzter", "letzte5", "familie_nr"]


def merkmale(t: pd.DataFrame, cfg: dict, markt_von, vix: tuple[np.ndarray, np.ndarray]) -> pd.DataFrame:
    """Alles, was beim Einstieg bekannt war. markt_von(name) gibt einen rueckblick.Markt."""
    x = pd.DataFrame(np.nan, index=t.index, columns=MERKMALE)
    ein, aus = t["ein"].to_numpy("datetime64[ns]"), t["aus"].to_numpy("datetime64[ns]")
    for sym in sorted(set(cfg["zweitmeinung"]["markt"].values())):
        m = markt_von(sym)
        sel = np.flatnonzero(t["bot"].map(cfg["zweitmeinung"]["markt"]).to_numpy() == sym)
        i = np.searchsorted(m.t, ein[sel]) - 1                       # letzte Kerze, die vor dem Einstieg begann ...
        i = np.where((i >= 0) & (m.t[np.maximum(i, 0)] + 5 * MIN > ein[sel]), i - 1, i)   # ... und auch fertig war
        ok = i >= 0
        sel, i = sel[ok], i[ok]
        g = np.searchsorted(m.gi, m.tix[i], side="right") - 1        # gültiger Handelstag dieser Kerze
        ok = g >= 110
        sel, i, g = sel[ok], i[ok], g[ok]
        kurs, atr = m.c[i], m.atr_vor[g]
        lang = pd.Series(m.atr_vor).rolling(100).mean().to_numpy()[g]
        ema = pd.Series(m.gc).ewm(span=50, adjust=False).mean().to_numpy()[g - 1]
        h20 = pd.Series(m.gh).rolling(20).max().to_numpy()[g - 1]
        l20 = pd.Series(m.gl).rolling(20).min().to_numpy()[g - 1]
        spalten = {"unruhe": atr / lang, "trend": (kurs - ema) / atr, "lage20": (kurs - l20) / np.where(h20 > l20, h20 - l20, np.nan),
                   "tag1": (m.gc[g - 1] - m.gc[g - 2]) / atr, "tage5": (m.gc[g - 1] - m.gc[g - 6]) / atr,
                   "heute": (kurs - m.gc[g - 1]) / atr}
        for k, v in spalten.items():
            x.iloc[sel, MERKMALE.index(k)] = v
    vt, vw = vix
    j = np.searchsorted(vt, ein.astype("datetime64[D]")) - 1         # VIX-Schluss strikt vor dem Einstiegstag
    x["vix"] = np.where(j >= 5, vw[np.maximum(j, 0)], np.nan)
    x["vix5"] = np.where(j >= 5, vw[np.maximum(j, 0)] - vw[np.maximum(j - 5, 0)], np.nan)
    e = pd.DatetimeIndex(ein)
    x["stunde"], x["wochentag"] = e.hour + e.minute / 60.0, e.weekday
    fam = t["familie"].to_numpy()
    fnr = {f: i for i, f in enumerate(cfg["familien"])}
    x["familie_nr"] = [fnr[f] for f in fam]
    x["offen"] = _offene(ein, aus)
    for f in fnr:
        s = np.flatnonzero(fam == f)
        x.iloc[s, MERKMALE.index("offen_familie")] = _offene(ein[s], aus[s])
    return x


def _offene(ein: np.ndarray, aus: np.ndarray) -> np.ndarray:
    """Zahl der Trades, die beim Einstieg schon offen waren (früher begonnen, noch nicht geschlossen)."""
    return np.searchsorted(np.sort(ein), ein) - np.searchsorted(np.sort(aus), ein, side="right")


def _verlauf(t: pd.DataFrame, x: pd.DataFrame, sigma: pd.Series) -> None:
    """Letztes Ergebnis und Mittel der letzten fünf bekannten Ergebnisse des Bots, geteilt durch seine Schwankung."""
    for bot, g in t.groupby("bot", sort=True):
        s = float(sigma.get(bot, np.nan))
        o = np.argsort(g["aus"].to_numpy(), kind="stable")
        aus, r = g["aus"].to_numpy()[o], g["r"].to_numpy()[o] / s
        k = np.searchsorted(aus, g["ein"].to_numpy(), side="right")
        cs = np.r_[0.0, np.cumsum(r)]
        x.loc[g.index, "letzter"] = np.where(k >= 1, r[np.maximum(k - 1, 0)], np.nan)
        x.loc[g.index, "letzte5"] = np.where(k >= 5, (cs[k] - cs[np.maximum(k - 5, 0)]) / 5.0, np.nan)


def zweitmeinung_maske(t: pd.DataFrame, x: pd.DataFrame, cfg: dict) -> np.ndarray:
    """True = Trade auslassen. Für jedes Testjahr lernt das Modell nur aus Trades, die vorher zu Ende waren."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    p = cfg["zweitmeinung"]
    maske = np.zeros(len(t), bool)
    ein, aus = t["ein"].to_numpy("datetime64[ns]"), t["aus"].to_numpy("datetime64[ns]")

    def lerne(bis: np.datetime64):
        lern = aus < bis
        st = t[lern].groupby("bot")["r"].agg(["size", "mean", "std"])
        st = st[(st["size"] >= p["min_trades"]) & (st["std"] > 0)]
        xx = x.copy()
        _verlauf(t, xx, st["std"])
        lern &= t["bot"].isin(st.index).to_numpy()
        y = ((t["r"] - t["bot"].map(st["mean"])) / t["bot"].map(st["std"])).clip(*p["ziel_grenzen"])
        mod = HistGradientBoostingRegressor(random_state=int(p["saat"]), categorical_features=[MERKMALE.index("familie_nr")],
                                            early_stopping=False, **p["modell"])
        mod.fit(xx[lern].to_numpy(float), y[lern].to_numpy(float))
        return mod.predict(xx.to_numpy(float))

    for jahr in p["testjahre"]:
        a, b, c = (np.datetime64(f"{j}-01-01", "ns") for j in (jahr - 1, jahr, jahr + 1))
        vorjahr = (ein >= a) & (ein < b)
        schwelle = np.quantile(lerne(a)[vorjahr], p["anteil_auslassen"])
        test = (ein >= b) & (ein < c)
        maske |= test & (lerne(b) <= schwelle)
    return maske


def wochen_p(t: pd.DataFrame, maske: np.ndarray, block: int, laeufe: int, rng: np.random.Generator) -> float:
    """Zweiter Zufallsvergleich, weil ausgelassene Trades verschiedener Bots oft in dieselbe Woche fallen und dann
    gemeinsam verlieren. Je Woche die Summe (Ergebnis minus Mittel des Bots) der ausgelassenen Trades, Wochen-Blöcke neu
    gezogen, zentriert. p = Anteil der Ziehungen, deren Mittel um mindestens so viel unter dem echten liegt."""
    ab = (t["r"] - t.groupby("bot")["r"].transform("mean")).to_numpy() * maske
    w = _woche(t["aus"])
    s = pd.Series(ab).groupby(w).sum().reindex(np.arange(w.min(), w.max() + WOCHE)).fillna(0.0).to_numpy()
    n, m = len(s), float(s.mean())
    start = rng.integers(0, n, size=(laeufe, int(np.ceil(n / block))))
    idx = ((start[:, :, None] + np.arange(block)[None, None, :]) % n).reshape(laeufe, -1)[:, :n]
    return float((1 + int((s[idx].mean(axis=1) - m <= m).sum())) / (laeufe + 1))


def zweitmeinung(t: pd.DataFrame, x: pd.DataFrame, cfg: dict, rng, laeufe: int | None = None) -> dict:
    p, f = cfg["zweitmeinung"], cfg["fenster"]
    maske = zweitmeinung_maske(t, x, cfg)
    e = vs.auswerten(t.assign(markt=t["bot"]), maske, (f["von"], f["bis"]),
                     [(f["von"], str(np.datetime64(f["mitte"]) - np.timedelta64(1, "D"))), (f["mitte"], f["bis"]), ("2026-01-01", f["bis"])],
                     rng, laeufe or int(p["laeufe"]))
    im = vs.im_zeitraum(t, (f["von"], f["bis"]))
    e["p_streich"], e["p_wochen"] = e["p"], wochen_p(t[im].reset_index(drop=True), maske[im], int(p["block_wochen"]),
                                                     laeufe or int(p["laeufe"]), rng)
    e["p"] = max(e["p_streich"], e["p_wochen"])
    h1, h2, j26 = (h["summe_r"] for h in e["haelften"])
    e["huerden"] = {"mindestens 30 ausgelassen": e["gesperrt"] >= 30, "ausgelassene Trades im Minus": e["S"] < 0,
                    "Hälften": h1 < 0 and h2 < 0, "2026": j26 < 0, "Gewinnfaktor höher": e["gf_nachher"] > e["gf_vorher"]}
    return e


# ---------------------------------------------------------------------------------------------------------------------
# Raster (Teil C) und Auktionen (Teil E) auf der Rechnung von suche/rueckblick.py

_GRUND: dict = {}


def markt(sym: str, arbeit: pathlib.Path, cfg: dict, bis=None, saat=None):
    """Wie grosse_runde.Markt. "XAUUSD@60" ist derselbe Markt, dessen 4-Std.-Kerzen 60 Minuten später beginnen."""
    name, _, versatz = sym.partition("@")
    key = (name, str(arbeit), bis, saat)
    if key not in _GRUND:
        _GRUND[key] = _GrundMarkt(name, arbeit, cfg, bis, saat)
    m = copy.copy(_GRUND[key])
    m.sym, m.versatz = sym, int(versatz or 0)
    return m


_GrundMarkt = gr.Markt


@functools.lru_cache(maxsize=None)
def auktions_signale(pfad: str, mittel: int, jahre: tuple) -> pd.DataFrame:
    """Je Auktion Zeitpunkt (UTC) und Güte: +1 stark, -1 schwach, 0 weder noch. Verglichen mit den letzten Auktionen
    derselben Laufzeit."""
    a = pd.read_csv(pfad)
    a = a[(a["inflationProtected"] == "No") & (a["floatingRate"] == "No") & a["originalSecurityTerm"].isin(jahre)].copy()
    haendler = a["primaryDealersCompetitiveParAwarded"]
    a["haendler"] = haendler / (haendler + a["directBiddersCompetitiveParAwarded"] + a["indirectBiddersCompetitiveParAwarded"])
    ny = pd.to_datetime(a["competitiveAuctionCloseDate"].str[:10] + " " + a["competitiveAuctionCloseTime"], format="%Y-%m-%d %I:%M %p")
    a["utc"] = ny.dt.tz_localize(rb.NY).dt.tz_convert("UTC").dt.tz_localize(None).astype("datetime64[ns]")
    a = a.sort_values(["utc", "cusip"])
    g = a.groupby("originalSecurityTerm")
    vor_b = g["bidToCoverRatio"].transform(lambda s: s.shift(1).rolling(mittel).mean())
    vor_h = g["haendler"].transform(lambda s: s.shift(1).rolling(mittel).mean())
    stark = (a["bidToCoverRatio"] > vor_b) & (a["haendler"] < vor_h)
    schwach = (a["bidToCoverRatio"] < vor_b) & (a["haendler"] > vor_h)
    a["guete"] = stark.astype(int) - schwach.astype(int)
    return a.groupby("utc")["guete"].sum().map(np.sign).astype(int).reset_index()


def regel_auktion(m, cfg: dict, p: dict) -> list[dict]:
    s = auktions_signale(str(_datei(cfg, "auktionen")), int(p["mittel_auktionen"]), tuple(p["laufzeiten"]))
    sig = []
    for utc, d in zip(s["utc"].to_numpy("datetime64[ns]"), s["guete"]):
        if d == 0:
            continue
        i0 = int(np.searchsorted(m.t, utc + np.timedelta64(int(p["warte_min"]), "m")))
        if i0 >= m.n - 1 or m.t[i0] - utc > np.timedelta64(int(p["warte_min"]) + int(p["frist_min"]), "m"):
            continue
        g = m.gpos[m.tix[i0]]
        if g < 1 or not np.isfinite(m.atr_vor[g]):
            continue
        ny_tag = pd.Timestamp(utc).tz_localize("UTC").tz_convert(rb.NY).tz_localize(None).normalize()
        t_max = (ny_tag + pd.Timedelta(minutes=int(p["aus_min"]))).tz_localize(rb.NY).tz_convert("UTC").tz_localize(None)
        if m.t[i0] >= t_max.to_datetime64():
            continue
        sig.append({"i0": i0, "d": int(d), "sd": float(p["stop_atr"]) * float(m.atr_vor[g]), "zd": 0.0,
                    "t_max": t_max.to_datetime64()})
    return sig


def signale(regel: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    p = cfg["regeln"][regel]
    if p["art"] == "auktion":
        return regel_auktion(m, cfg, p)
    if p["art"] == "ausbruch4h":
        m2 = copy.copy(m)
        m2.nymin = (m.nymin - m.versatz) % 1440
        sig = rb.regel_ausbruch4h(m2, {**cfg, "regeln": {"ausbruch4h": p}}, termine)
        for s in sig:
            s["zd"] = float(p["ziel_r"]) * s["sd"]
        return sig
    raise SystemExit(f"unbekannte Art {p['art']}")


@contextlib.contextmanager
def _diese_runde():
    alt = rb.Markt, rb.signale, rb.urteile
    rb.Markt, rb.signale, rb.urteile = markt, signale, lambda erg, cfg: None
    try:
        yield
    finally:
        rb.Markt, rb.signale, rb.urteile = alt


def kurs_wege(arbeit: pathlib.Path, cfg: dict, saat=None) -> tuple[dict, pd.DataFrame]:
    f = cfg["fenster"]
    with _diese_runde():
        erg, tr = rb.rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat)
    for name, e in erg.items():
        if cfg["regeln"][cfg["varianten"][name]["regel"]]["art"] == "ausbruch4h" and e.get("trades"):
            e["raster"] = raster_vergleich(tr[tr["variante"] == name], f)
        huerden_kurs(e, cfg)
    return erg, tr


def raster_vergleich(w: pd.DataFrame, f: dict) -> dict:
    """Je Raster allein und alle vier mit je einem Viertel des Einsatzes, als Wochenreihen."""
    v = w["markt"].str.partition("@")[2].astype(int).to_numpy()
    t = pd.DataFrame({"aus": pd.to_datetime(w["aus_utc"]).to_numpy("datetime64[ns]"), "r": w["R"].to_numpy(float)})
    alle = wochen_summen(t, np.full(len(t), 0.25), f["von"], f["bis"]).to_numpy()
    out = {"sharpe_vier": round(float(sharpe(alle)), 3), "tal_vier_R": round(tal(t.sort_values("aus")["r"].to_numpy() / 4), 2),
           "je_raster": {}}
    for x in sorted(set(v)):
        s = v == x
        eins = wochen_summen(t[s], np.ones(int(s.sum())), f["von"], f["bis"]).to_numpy()
        out["je_raster"][int(x)] = {"trades": int(s.sum()), "gewinnfaktor": rb._rund(rb.pf(t["r"].to_numpy()[s])),
                                    "summe_R": round(float(t["r"].to_numpy()[s].sum()), 2), "sharpe": round(float(sharpe(eins)), 3),
                                    "tal_R": round(tal(t[s].sort_values("aus")["r"].to_numpy()), 2)}
    return out


def huerden_kurs(e: dict, cfg: dict) -> None:
    """Hürden aus suche/VORAB_bewertung_2024_26.yaml. Bei den Rastern zählen die Trades je Raster, nicht vierfach."""
    h = cfg["huerden"]
    if not e.get("trades"):
        e["huerden"] = {"Trades": False}
        return
    teiler = len(e["raster"]["je_raster"]) if "raster" in e else 1
    hu = {"Trades": e["trades"] / teiler >= h["min_trades"], "Gewinnfaktor": (e["gewinnfaktor"] or 0) >= h["min_gewinnfaktor"],
          "1,5-fache Kosten": (e["gewinnfaktor_robust"] or 0) >= h["min_robust"],
          "Hälften": all((e[k]["gewinnfaktor"] or 0) > 1.0 for k in ("haelfte_1", "haelfte_2")),
          "2026": e["jahr_2026"]["trades"] / teiler < h["jahr_2026_ab_trades"] or (e["jahr_2026"]["gewinnfaktor"] or 0) > 1.0}
    if "zufall" in e:
        e["p"] = e["zufall"]["p"]
        hu["Zufall 95 %"] = e["zufall"]["geschlagen_pct"] >= h["min_rang_pct"]
        hu["z ab 3"] = e["zufall"]["z"] >= h["min_z"]
    if "raster" in e:
        je = e["raster"]["je_raster"]
        hu["drei von vier Rastern"] = sum((x["gewinnfaktor"] or 0) >= h["raster_min_gewinnfaktor"] for x in je.values()) >= h["raster_min_anzahl"]
        hu["besser als das heutige Raster"] = e["raster"]["sharpe_vier"] > je[0]["sharpe"]
    e["huerden"] = hu


# ---------------------------------------------------------------------------------------------------------------------
# Währungen im Vergleich (Teil D). Kosten und Kurse wie bot-rat/2026-12-10-carry (Zins-Carry), Rechnung hier neu

def waehrung_kurse(cfg: dict) -> pd.DataFrame:
    """Wert jeder Währung in Dollar am Monatsende (Schluss der letzten 5-Minuten-Kerze)."""
    out = {}
    for w, (paar, um) in cfg["waehrungen"]["paare"].items():
        df = pd.read_csv(KURSE / f"{paar}_5min.csv.gz", usecols=["utc", "close"], parse_dates=["utc"])
        s = df.set_index("utc")["close"].resample("ME").last().dropna()
        s.index = s.index.to_period("M")
        out[w] = 1.0 / s if um else s
    k = pd.DataFrame(out).dropna()
    k["USD"] = 1.0
    return k[cfg["waehrungen"]["liste"]]


def waehrung_zinsen(cfg: dict) -> pd.DataFrame:
    out = {}
    for w, reihe in cfg["waehrungen"]["zinsen"].items():
        df = pd.read_csv(PROJEKT / cfg["waehrungen"]["zinsen_ordner"] / f"{reihe}.csv", parse_dates=["observation_date"])
        s = pd.to_numeric(df.set_index("observation_date")[reihe], errors="coerce").dropna().resample("MS").mean()
        s.index = s.index.to_period("M")
        out[w] = s
    return pd.DataFrame(out)[cfg["waehrungen"]["liste"]]


def schwung_signal(kurs: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Je Haltemonat m der mittlere Rang der Währung über die Veränderungen der letzten 1, 3, 6 und 12 Monate bis m-1."""
    raenge = [(kurs / kurs.shift(k)).rank(axis=1).where(kurs.shift(k).notna().all(axis=1)) for k in cfg["regeln"]["schwung"]["monate"]]
    return (sum(raenge) / len(raenge)).shift(1).dropna()


def cot_bekannt(stichtag: pd.Series, cfg: dict) -> pd.Series:
    """Ab wann ein Bericht bekannt war. Sonst sechs Tage nach dem Stichtag, beim Stillstand 2025 das Datum der CFTC."""
    nach = {pd.Timestamp(k): pd.Timestamp(v) for k, v in cfg["regeln"]["profis"]["verspaetet"].items()}
    normal = stichtag + pd.Timedelta(days=int(cfg["regeln"]["profis"]["bekannt_nach_tagen"]))
    return stichtag.map(nach).fillna(normal)


def profi_signal(cfg: dict, monate: pd.PeriodIndex) -> pd.DataFrame:
    """Fan, Fernandez-Perez, Fuertes und Miffre (2020): Mittel über 52 Wochen von (Long - Short) / (Long + Short) der
    Nicht-Kommerziellen, aus den Berichten, die vor Monatsbeginn veröffentlicht waren."""
    d = pd.read_csv(_datei(cfg, "cot"), parse_dates=["stichtag"])
    d["druck"] = (d["long"] - d["short"]) / (d["long"] + d["short"])
    x = d.pivot(index="stichtag", columns="waehrung", values="druck")
    bekannt = cot_bekannt(x.index.to_series(), cfg)
    n = int(cfg["regeln"]["profis"]["wochen"])
    out = {}
    for m in monate:
        h = x[(bekannt < m.start_time).to_numpy()].tail(n)
        if len(h) == n and not h.isna().any().any():
            out[m] = h.mean()
    return pd.DataFrame(out).T


def kreuz_trades(kurs: pd.DataFrame, zins: pd.DataFrame, signal: pd.DataFrame, monate, cfg: dict, faktor: float = 1.0,
                 rng: np.random.Generator | None = None) -> pd.DataFrame:
    """Je Monat drei Kreuze: beste gegen schlechteste Währung, zweitbeste gegen zweitschlechteste, dritte gegen dritte.
    rng = zufällige Reihenfolge der Währungen je Monat."""
    c = cfg["waehrungen"]
    w = list(signal.columns)
    lage = [c["liste"].index(x) for x in w]
    spread = np.array([c["spread_anteil"][x] for x in w])
    s = signal.loc[monate].to_numpy(float)
    rang = np.argsort(-s, axis=1, kind="stable") if rng is None else np.argsort(rng.random(s.shape), axis=1)
    n = int(c["kreuze"])
    a, b = rang[:, :n], rang[:, ::-1][:, :n]
    ver = (kurs / kurs.shift(1)).loc[monate].to_numpy()[:, lage]
    zi = zins.loc[monate].to_numpy()[:, lage]
    z = np.arange(len(monate))[:, None]
    r = ver[z, a] / ver[z, b] - 1.0 + (zi[z, a] - zi[z, b] - c["aufschlag_prozent_jahr"] * faktor) / 1200.0 - (spread[a] + spread[b]) * faktor
    if rng is not None:
        return r
    return pd.DataFrame({"monat": np.repeat([str(m) for m in monate], n), "kauf": np.array(w)[a].ravel(),
                         "verkauf": np.array(w)[b].ravel(), "r": r.ravel()})


def waehrungen(kurs: pd.DataFrame, zins: pd.DataFrame, signal: pd.DataFrame, cfg: dict, rng, laeufe: int | None = None) -> dict:
    c, f, h = cfg["waehrungen"], cfg["fenster"], cfg["huerden"]
    alle = pd.period_range("2015-01", pd.Period(f["bis"], "M"), freq="M")
    da = [m for m in alle if m in signal.index and m in kurs.index and m - 1 in kurs.index and m in zins.index
          and not zins.loc[m].isna().any()]
    haupt = [m for m in da if m >= pd.Period(f["von"], "M")]
    mitte = pd.Period(f["mitte"], "M")

    def kenn(monate, faktor=1.0):
        t = kreuz_trades(kurs, zins, signal, monate, cfg, faktor)
        return {"trades": int(len(t)), "gewinnfaktor": rb._rund(rb.pf(t["r"].to_numpy())), "summe_pct": round(100 * float(t["r"].sum()), 2)}

    tr = kreuz_trades(kurs, zins, signal, haupt, cfg)
    e = {**kenn(haupt), "monate": len(haupt), "robust": kenn(haupt, h["robust_faktor"]),
         "haelfte_1": kenn([m for m in haupt if m < mitte]), "haelfte_2": kenn([m for m in haupt if m >= mitte]),
         "jahr_2026": kenn([m for m in haupt if m.year == 2026]),
         "auskunft_vor_fenster": kenn([m for m in da if m < haupt[0]]) if da[0] < haupt[0] else None,
         "schlimmster_monat_pct": round(100 * float(tr.groupby("monat")["r"].sum().min()), 2),
         "kreuze_haeufig": (tr["kauf"] + "/" + tr["verkauf"]).value_counts().head(6).to_dict()}
    echt = float(tr["r"].sum())
    summen = np.array([kreuz_trades(kurs, zins, signal, haupt, cfg, rng=rng).sum() for _ in range(laeufe or int(c["laeufe"]))])
    e["p"] = float((1 + int((summen >= echt - 1e-12).sum())) / (len(summen) + 1))
    e["zufall"] = {"geschlagen_pct": round(100 * float((summen < echt).mean()), 1), "mittel_pct": round(100 * float(summen.mean()), 2),
                   "z": round((echt - float(summen.mean())) / float(summen.std(ddof=1)), 2)}
    e["huerden"] = {"Trades": e["trades"] >= h["min_trades"], "Gewinnfaktor": (e["gewinnfaktor"] or 0) >= h["min_gewinnfaktor"],
                    "1,5-fache Kosten": (e["robust"]["gewinnfaktor"] or 0) >= h["min_robust"],
                    "Hälften": all((e[k]["gewinnfaktor"] or 0) > 1.0 for k in ("haelfte_1", "haelfte_2")),
                    "2026": (e["jahr_2026"]["gewinnfaktor"] or 0) > 1.0, "Zufall 95 %": e["zufall"]["geschlagen_pct"] >= h["min_rang_pct"],
                    "z ab 3": e["zufall"]["z"] >= h["min_z"]}
    return e


# ---------------------------------------------------------------------------------------------------------------------
# Urteil über alle neun

STRENG = {"z ab 3", "Holm"}        # fehlt nur davon etwas, heißt es Kandidat (wie suche/rueckblick.py)


def urteile(erg: dict, cfg: dict) -> None:
    namen = cfg["alle_neun"]
    if sorted(erg) != sorted(namen):
        raise SystemExit("Es müssen genau die neun Wege der Regeldatei gerechnet sein")
    ok = vs.holm({n: erg[n].get("p", 1.0) for n in namen}, cfg["huerden"]["holm_alpha"])
    for n in namen:
        hu = {**erg[n]["huerden"], "Holm": bool(ok[n])}
        erg[n]["huerden"] = hu = {k: bool(v) for k, v in hu.items()}
        fehlt = [k for k, v in hu.items() if not v]
        erg[n]["durchgefallen_bei"] = fehlt
        erg[n]["urteil"] = "bestanden" if not fehlt else ("Kandidat" if set(fehlt) <= STRENG else "durchgefallen")


def _vix() -> tuple[np.ndarray, np.ndarray]:
    return gr.fred("VIXCLS")


def rechnen(arbeit: pathlib.Path) -> dict:
    cfg = lade_vorab()
    if pathlib.Path(str(ERGEBNIS) + ".json").exists():
        raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
    rng = np.random.default_rng(int(cfg["saat"]))
    t = bot_trades(cfg)
    erg = {"einsatz_schwankung": einsatz(t, cfg, False, rng), "einsatz_budget": einsatz(t, cfg, True, rng)}
    x = merkmale(t, cfg, lambda s: markt(s, arbeit, cfg), _vix())
    erg["zweitmeinung"] = zweitmeinung(t, x, cfg, rng)
    kurs_erg, tr = kurs_wege(arbeit, cfg)
    erg.update(kurs_erg)
    k, z = waehrung_kurse(cfg), waehrung_zinsen(cfg)
    erg["waehrung_schwung"] = waehrungen(k, z, schwung_signal(k, cfg), cfg, rng)
    erg["waehrung_profis"] = waehrungen(k, z, profi_signal(cfg, k.index), cfg, rng)
    urteile(erg, cfg)
    kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": cfg["fenster"]}
    rb.schreibe(erg, tr, cfg, ERGEBNIS, kopf)
    return erg


# ---------------------------------------------------------------------------------------------------------------------
# Probelauf vor dem Siegel. Keine Zahl davon ist ein Ergebnis.

def welt_einsatz(t: pd.DataFrame, cfg: dict, rng, art: str) -> pd.DataFrame:
    """Ergebnisse jedes Bots zufällig neu gezogen, nur das Mittel ist gesetzt.
    mit_vorteil: Mittel wächst mit der Schwankung (jeder Bot gleich gut je Schwankung), die neue Regel muss gewinnen.
    ohne_vorteil: Mittel wächst mit dem Quadrat, dann ist der heutige gleiche Einsatz je R der beste.
    gleich_gut: Mischung aus beiden, bei der neu und heute gleich gut sind. Hier darf p höchstens in 5 % unter 0,05 liegen."""
    sig = t.groupby("bot")["r"].std()
    ref = float(sig.median())
    im = t[(t["aus"] >= cfg["fenster"]["von"]) & (t["aus"] <= cfg["fenster"]["bis"])]
    n = im.groupby("bot").size().reindex(sig.index).fillna(0)
    w = (ref / sig).clip(*cfg["einsatz"]["grenzen"])

    def mittel(a):
        return 0.10 * (a * sig + (1 - a) * sig ** 2 / ref)

    def abstand(a):
        m = mittel(a)
        return float((n * w * m).sum() / np.sqrt((n * w ** 2 * sig ** 2).sum()) - (n * m).sum() / np.sqrt((n * sig ** 2).sum()))

    a = {"mit_vorteil": 1.0, "ohne_vorteil": 0.0}.get(art)
    if a is None:
        lo, hi = 0.0, 1.0
        for _ in range(60):
            a = (lo + hi) / 2
            lo, hi = (a, hi) if abstand(a) < 0 else (lo, a)
    m = mittel(a)
    out = t.copy()
    for b, g in t.groupby("bot", sort=True):
        out.loc[g.index, "r"] = rng.choice(g["r"].to_numpy(), len(g)) - g["r"].mean() + float(m[b])
    return out


def probelauf(arbeit: pathlib.Path, teil: str, zusatz: int = 0) -> dict:
    cfg = lade_vorab(pruefen=False)
    rng = np.random.default_rng([int(cfg["saat"]) + 1, zusatz])
    pr = cfg["probelauf"]
    if teil == "einsatz":
        t = bot_trades(cfg)
        out = {}
        for name in ("gleich_gut", "ohne_vorteil", "mit_vorteil"):
            for budget in (False, True):
                ps = [einsatz(welt_einsatz(t, cfg, rng, name), cfg, budget, rng, laeufe=pr["laeufe"], zuordnungen=20)["p"]
                      for _ in range(pr["einsatz_welten"])]
                out[f"{name}_{'budget' if budget else 'schwankung'}"] = _p_bild(ps)
        return out
    if teil == "zweitmeinung":
        t = bot_trades(cfg)
        x = merkmale(t, cfg, lambda s: markt(s, arbeit, cfg), _vix())
        out = {}
        for name, effekt in (("ohne_vorteil", 0.0), ("mit_vorteil", 0.4)):
            ps = []
            for _ in range(pr["zweitmeinung_welten"]):
                w = t.copy()
                sig = t["bot"].map(t.groupby("bot")["r"].std())
                w["r"] = w.groupby("bot")["r"].transform(lambda s: rng.permutation(s.to_numpy()))
                w["r"] -= effekt * sig * (x["unruhe"] > x["unruhe"].median())       # eingebaut: bei Unruhe schlechter
                ps.append(zweitmeinung(w, x, cfg, rng, laeufe=pr["laeufe"])["p"])
            out[name] = _p_bild(ps)
        return out
    if teil == "kurse":
        out = {}
        for saat in pr["kurs_saaten"]:
            erg, _ = kurs_wege(arbeit, cfg, saat=saat)
            for n, e in erg.items():
                out.setdefault(n, []).append({"trades": e.get("trades"), "gf": e.get("gewinnfaktor"), "p": round(e.get("p", 1.0), 4),
                                              "z": e.get("zufall", {}).get("z"), "fehlt": [k for k, v in e["huerden"].items() if not v]})
            _GRUND.clear()
        return out
    if teil == "waehrungen":
        zins = waehrung_zinsen(cfg)
        idx = pd.period_range("2014-01", "2026-10", freq="M")
        w = cfg["waehrungen"]["liste"]
        out = {}
        for name, schub in (("ohne_vorteil", 0.0), ("mit_vorteil", 0.5)):
            ps = []
            for _ in range(pr["waehrung_welten"]):
                e = rng.normal(0, 0.025, (len(idx), len(w)))
                for i in range(1, len(idx)):
                    e[i] += schub * e[i - 1]                                         # eingebaut: Bewegung setzt sich fort
                k = pd.DataFrame(np.exp(np.cumsum(e, axis=0)), index=idx, columns=w)
                ps.append(waehrungen(k, zins, schwung_signal(k, cfg), cfg, rng, laeufe=200)["p"])
            out[name] = _p_bild(ps)
        return out
    raise SystemExit(f"unbekannter Teil {teil}")


def _p_bild(ps: list[float]) -> dict:
    a = np.array(ps)
    return {"welten": len(a), "anteil_p_bis_005": round(float((a <= 0.05).mean()), 3),
            "anteil_p_bis_holm": round(float((a <= 0.05 / 9).mean()), 3), "median_p": round(float(np.median(a)), 3)}


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    arbeit = pathlib.Path(argv[1])
    if argv[0] == "probelauf":
        print(json.dumps(probelauf(arbeit, argv[2], int(argv[3]) if len(argv) > 3 else 0), indent=1, ensure_ascii=False, default=str))
        return 0
    if argv[0] == "rechnen":
        print(json.dumps(rechnen(arbeit), indent=1, ensure_ascii=False, default=str))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
