"""Nachrichten anders lesen (Kirons Wunsch vom 25.12.2026, 15:28 und 15:31 UTC): nicht den Text bewerten, sondern fragen, was
für ein Kurssprung das ist. Sprung und Absturz bei Aktien und Coins, der einsame Sprung im Index, gute Zahlen mit fallendem
Kurs und stille Firmen-Meldungen, die kaum jemand liest.

Regeln: suche/VORAB_nachrichten_anders.yaml, versiegelt im Protokoll, bevor ein Gewinn gerechnet wurde. Die Listen der
Ereignisse entstehen ohne Blick auf spätere Kurse, liegen im Projektordner und hängen mit ihrer Prüfsumme an der Regeldatei.

Aufruf (Ordner = Projektordner strategie-suche/nachrichten-anders/daten):
    python -m suche.nachrichten_anders ereignisse <Ordner>          baut die Listen der Ereignisse, ohne Gewinne
    python -m suche.nachrichten_anders --festlegen                  schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.nachrichten_anders probelauf <Ordner> <Saat>    alles mit zufällig verschobenen Tagen, kein Ergebnis
    python -m suche.nachrichten_anders rechnen <Ordner>             die Rechnung (nur mit passenden Prüfsummen)
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche.beweiskraft import holm, kosten_zahl
from suche.cyber_8k import t_sf
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_nachrichten_anders.yaml"
KEY = "VORAB_nachrichten_anders sha256 "
NEW_YORK = "America/New_York"
URTEIL = pd.Timestamp("2024-01-01")
UEBERNAHME = {"425", "SC TO-T", "SC TO-C", "SC 14D9", "SC 14D9-C", "DEFM14A", "PREM14A", "SC 13E3", "SC TO-T/A", "S-4"}
BERICHT = {"8-K", "6-K", "10-Q", "10-K", "8-K/A", "20-F", "40-F"}


# ---------------------------------------------------------------------------------------------------------------------
# Aktien: Kurse und Meldungen

class Aktien:
    """Tageskerzen je Kürzel als Felder. a ist der bereinigte Schluss, p der Kurs, wie er damals wirklich stand."""

    def __init__(self, ordner: pathlib.Path):
        z = np.load(ordner / "aktien_tage.npz")
        roh, von, self.reihe = {k: z[k] for k in ("tag", "o", "h", "l", "c", "a", "p", "v", "um")}, z["von"], {}
        for n, s in enumerate(z["namen"]):
            g = {k: x[von[n]:von[n + 1]] for k, x in roh.items()}
            c, a = g["c"].astype(float), g["a"].astype(float)
            f = a / c
            self.reihe[str(s)] = {
                "tag": g["tag"].astype("datetime64[D]"), "a": a, "o": g["o"].astype(float) * f, "h": g["h"].astype(float) * f,
                "l": g["l"].astype(float) * f, "p": g["p"].astype(float), "um": g["um"].astype(float),
                "v": c * g["v"].astype(float)}
        self.cik = json.loads((ordner / "aktien_cik.json").read_text())

    def index(self, s: str, tag) -> int:
        return int(np.searchsorted(self.reihe[s]["tag"], np.datetime64(tag, "D")))


def meldungen(ordner: pathlib.Path) -> pd.DataFrame:
    """Alle Meldungen bei der SEC mit Uhrzeit der Annahme (New York, ohne Zeitzone)."""
    m = pd.read_csv(ordner / "sec_meldungen.csv.gz", keep_default_na=False, dtype={"punkte": str, "form": str, "acc": str})
    m["ny"] = pd.to_datetime(m.zeit, utc=True).dt.tz_convert(NEW_YORK).dt.tz_localize(None)
    return m.sort_values(["cik", "ny"], ignore_index=True)


def liquide(r: dict, i: int, regel: dict) -> bool:
    """Preis und Umsatz am Tag i, wie sie damals zu sehen waren."""
    return i >= regel["tage_vorher"] and r["p"][i] >= regel["preis_min_usd"] and r["um"][i] >= regel["umsatz_median_min_usd"]


def spruenge(akt: Aktien, schwelle: float, regel: dict, abstand: int) -> pd.DataFrame:
    """Alle Tage, an denen eine gut handelbare Aktie um mindestens schwelle springt. Danach abstand Handelstage Pause."""
    z = []
    for s, r in akt.reihe.items():
        if s in akt.cik and len(r["a"]) > 61:
            q = r["a"][1:] / r["a"][:-1] - 1
            letzter = -10**6
            for j in np.flatnonzero(np.abs(q) >= schwelle):
                i = j + 1
                if i - letzter <= abstand or not liquide(r, i - 1, regel) or i + 1 >= len(r["a"]):
                    continue
                letzter = i
                z.append((s, akt.cik[s], r["tag"][i], i, q[j], r["v"][i] / max(r["um"][i - 1], 1.0)))
    return pd.DataFrame(z, columns=["s", "cik", "tag", "i", "sprung", "volumen_mal"])


def meldungen_im_fenster(ev: pd.DataFrame, akt: Aktien, mel: pd.DataFrame) -> pd.DataFrame:
    """Was die Firma zwischen Börsenschluss am Vortag und 9 Uhr am Tag nach dem Sprung eingereicht hat."""
    nach = {c: g for c, g in mel.groupby("cik", sort=False)}
    spalten = {k: [] for k in ("zahlen", "vertrag", "chef", "text", "bericht", "ausgabe", "uebernahme", "aktionaer", "keine")}
    for e in ev.itertuples():
        r = akt.reihe[e.s]
        von = pd.Timestamp(r["tag"][e.i - 1]) + pd.Timedelta(hours=16)
        bis = pd.Timestamp(r["tag"][e.i + 1]) + pd.Timedelta(hours=9)
        g = nach.get(e.cik)
        if g is None:
            f, it = set(), set()
        else:
            a, b = np.searchsorted(g.ny.to_numpy(), [von.to_datetime64(), bis.to_datetime64()])
            t = g.iloc[a:b]
            f, it = set(t.form), {x for y in t.punkte for x in y.split(",") if x}
        spalten["zahlen"].append("2.02" in it)
        spalten["vertrag"].append("1.01" in it)
        spalten["chef"].append("5.02" in it)
        spalten["text"].append(bool(it & {"7.01", "8.01"}))
        spalten["bericht"].append(bool(f & BERICHT))
        spalten["ausgabe"].append(any(x.startswith("424B") for x in f) or "3.02" in it)
        spalten["uebernahme"].append(bool(f & UEBERNAHME))
        spalten["aktionaer"].append(any(x.startswith(("SC 13D", "SCHEDULE 13D")) for x in f))
        spalten["keine"].append(not (f & (BERICHT | UEBERNAHME)) and not any(x.startswith(("424B", "SC 13D", "SCHEDULE 13D", "S-3", "S-1", "FWP")) for x in f))
    return ev.assign(**spalten)


def aktien_trade(r: dict, markt: dict, i: int, tage: int, richtung: int, kosten: float, leihe5: float,
                 stop: float | None = None) -> float | None:
    """Einstieg zur Eröffnung von Tag i, Ausstieg am Schluss des tage-ten Handelstags, gegen den Markt im selben Dollarwert.
    Ertrag nach Kosten als Anteil des Einsatzes. stop gilt nur für die Aktie, bei einer Lücke zählt die Eröffnung."""
    j = i + tage - 1
    if i < 1 or j >= len(r["a"]):
        return None
    ein, ende, kurs = r["o"][i], j, None
    if stop is not None:
        schwelle = ein * (1 - richtung * stop)
        for k in range(i, j + 1):
            extrem, auf = (r["l"][k], r["o"][k]) if richtung > 0 else (r["h"][k], r["o"][k])
            if (auf - schwelle) * richtung <= 0 and k > i:
                ende, kurs = k, auf
                break
            if (extrem - schwelle) * richtung <= 0:
                ende, kurs = k, schwelle
                break
    kurs = r["a"][ende] if kurs is None else kurs
    a = int(np.searchsorted(markt["tag"], r["tag"][i]))
    b = int(np.searchsorted(markt["tag"], r["tag"][ende]))
    if a >= len(markt["tag"]) or b >= len(markt["tag"]) or markt["tag"][a] != r["tag"][i] or markt["tag"][b] != r["tag"][ende]:
        return None
    netto = richtung * ((kurs / ein - 1) - (markt["a"][b] / markt["o"][a] - 1))
    return float(netto - kosten - (leihe5 * (ende - i + 1) / 5 if richtung < 0 else 0.0))


# ---------------------------------------------------------------------------------------------------------------------
# Listen der Ereignisse (ohne Blick auf spätere Kurse)

def handelstag_nach(r: dict, ny: pd.Timestamp) -> int:
    """Index der ersten Eröffnung, die frühestens 30 Minuten nach der Meldung liegt."""
    tag = ny.normalize()
    if ny > tag + pd.Timedelta(hours=9):
        tag += pd.Timedelta(days=1)
    return int(np.searchsorted(r["tag"], tag.to_datetime64().astype("datetime64[D]")))


def liste_mit(z: list, akt: Aktien, regel: dict) -> pd.DataFrame:
    """Nur Fälle, die am Tag vor dem Einstieg gut handelbar waren."""
    d = pd.DataFrame(z, columns=["s", "i", "info"])
    if not len(d):
        return d.assign(tag=[])
    ok = [liquide(akt.reihe[s], i - 1, regel) and i < len(akt.reihe[s]["a"]) for s, i in zip(d.s, d.i)]
    d = d[ok].drop_duplicates(["s", "i"])
    return d.assign(tag=[akt.reihe[s]["tag"][i] for s, i in zip(d.s, d.i)]).sort_values(["tag", "s"], ignore_index=True)


def baue_ereignisse(ordner: pathlib.Path, regel: dict) -> dict[str, pd.DataFrame]:
    akt, mel = Aktien(ordner), meldungen(ordner)
    a, g = regel["aktien"], regel["aktien"]["handelbar"]
    nach = {c: x for c, x in mel.groupby("cik", sort=False)}
    aus = {}
    # Sprünge ab 10 Prozent mit allem, was die Firma dazu eingereicht hat
    ev = spruenge(akt, a["leser"]["sprung_min"], g, a["leser"]["pause_tage"])
    aus["spruenge"] = meldungen_im_fenster(ev, akt, mel).sort_values(["tag", "s"], ignore_index=True)
    # Neue Aktien kurz nach einem großen Sprung
    b, z = a["ausgabe"], []
    for e in spruenge(akt, b["sprung_min"], g, 20).itertuples():
        x, r = nach.get(e.cik), akt.reihe[e.s]
        if x is None or e.sprung < 0:
            continue
        for ny in x.ny[x.form.str.startswith("424B5")]:
            i = handelstag_nach(r, ny)
            if e.i < i <= e.i + b["tage"] and r["a"][i - 1] >= r["a"][e.i - 1] * (1 + b["noch_ueber"]):
                z.append((e.s, i, round(e.sprung, 4)))
                break
    aus["ausgabe"] = liste_mit(z, akt, g)
    # Gute Zahlen und der Kurs fällt, schlechte Zahlen und der Kurs steigt
    kal = pd.read_csv(ordner / "quartalszahlen.csv.gz", dtype={"s": str}, keep_default_na=False)
    kal["tag"] = pd.to_datetime(kal.tag)
    zahlen_mel = {c: x[x.punkte.str.contains("2.02", regex=False)] for c, x in nach.items()}
    spy, w, z = akt.reihe["SPY"], a["widerspruch"], []
    for s, x in kal.groupby("s"):
        if s not in akt.reihe or s not in akt.cik or akt.cik[s] not in zahlen_mel:
            continue
        r, m = akt.reihe[s], zahlen_mel[akt.cik[s]]
        for t, ueber in zip(x.tag, x.ueberraschung):
            if abs(ueber) < w["ueberraschung_min"]:
                continue
            n = m.ny[(m.ny >= t - pd.Timedelta(days=1)) & (m.ny < t + pd.Timedelta(days=2))]
            if not len(n) or pd.Timedelta(hours=9, minutes=30) < n.iloc[0] - n.iloc[0].normalize() < pd.Timedelta(hours=16):
                continue
            i = handelstag_nach(r, n.iloc[0])
            k = int(np.searchsorted(spy["tag"], r["tag"][i])) if i < len(r["a"]) else 0
            if i < 1 or i + 1 >= len(r["a"]) or k < 1:
                continue
            q = r["a"][i] / r["a"][i - 1] - spy["a"][k] / spy["a"][k - 1]
            if abs(q) >= w["bewegung_min"] and q * ueber < 0:
                z.append((s, i + 1, round(float(q), 4)))
    aus["widerspruch"] = liste_mit(z, akt, g)
    # Interne Kontrolle zum ersten Mal seit einem Jahr nicht wirksam
    kon, z = pd.read_csv(ordner / "kontrolle_nicht_wirksam.csv", dtype={"acc": str}), []
    zeit = dict(zip(mel.acc, mel.ny))
    kuerzel = {c: s for s, c in akt.cik.items()}
    for c, x in kon.groupby("cik"):
        letzte = pd.Timestamp("1990-01-01")
        for t, acc in sorted(zip(pd.to_datetime(x.tag), x.acc)):
            if (t - letzte).days > a["kontrolle"]["neu_nach_tagen"] and c in kuerzel and kuerzel[c] in akt.reihe and t >= pd.Timestamp("2023-01-01"):
                z.append((kuerzel[c], handelstag_nach(akt.reihe[kuerzel[c]], zeit.get(acc, t + pd.Timedelta(hours=18))), str(t.date())))
            letzte = t
    aus["kontrolle"] = liste_mit(z, akt, g)
    # Quartalszahlen bleiben aus
    b, z = a["ausbleiben"], []
    for c, m in zahlen_mel.items():
        s = kuerzel.get(c)
        if s not in akt.reihe or len(m) < 5:
            continue
        r, tage = akt.reihe[s], m.ny.to_numpy()
        alle = nach[c]
        berichte = np.sort(np.concatenate([tage, alle.ny[alle.form.isin(["10-Q", "10-K", "20-F", "6-K"])].to_numpy()]))
        for t in tage:
            soll = pd.Timestamp(t).normalize() + pd.Timedelta(days=364)
            grenze = soll + pd.Timedelta(days=b["tage_zu_spaet"], hours=20)
            if grenze > pd.Timestamp("2026-12-20"):
                continue
            k = np.searchsorted(berichte, (soll - pd.Timedelta(days=45)).to_datetime64())
            if k < len(berichte) and berichte[k] <= grenze.to_datetime64():
                continue
            i = handelstag_nach(r, grenze)
            naechste = pd.Timestamp(berichte[k]) if k < len(berichte) else pd.Timestamp("2099-01-01")
            if i >= len(r["a"]) or naechste <= pd.Timestamp(r["tag"][i]) + pd.Timedelta(hours=9, minutes=30):
                continue
            z.append((s, i, str(naechste)))
    d = liste_mit(z, akt, g)
    aus["ausbleiben"] = d[~d.groupby("s").tag.transform(lambda x: x.diff() < np.timedelta64(60, "D"))].reset_index(drop=True)
    # Zusammenlegung von Aktien
    sp = pd.read_csv(ordner / "aktien_splits.csv", dtype={"s": str}, keep_default_na=False)
    z = [(e.s, akt.index(e.s, e.tag) + 1, f"{e.neu}:{e.alt}") for e in sp[sp.neu < sp.alt].itertuples() if e.s in akt.cik]
    aus["zusammenlegung"] = liste_mit(z, akt, g)
    # Aus einem S&P-Index geworfen, ohne Übernahme und ohne Aufstieg
    ind = pd.read_csv(ordner / "index_rauswurf.csv", dtype={"s": str}, keep_default_na=False)
    z = [(e.s, akt.index(e.s, e.tag), int(e.index_zahl)) for e in ind.itertuples() if e.s in akt.reihe]
    aus["index_rauswurf"] = liste_mit(z, akt, g)
    # Coins
    co, k = Coins(ordner), regel["coins"]
    meme = set(json.loads((ordner / "meme_coins.json").read_text()))
    basis = {n: basis_von(n) for n in co.reihe}
    aus["coin_tagessprung"] = tagessprung_coins(co, k["tagessprung"], {n for n, b in basis.items() if b in meme}).sort_values(["tag", "coin"], ignore_index=True)
    roh = pd.read_csv(ordner / "coin_meldungen.csv", dtype={"coin": str}, keep_default_na=False)
    roh = roh[~roh.coin.isin(meme)]
    aus["coin_meldungen"] = roh[roh.art.isin(["rauswurf", "warnschild"])].sort_values(["zeit", "coin"], ignore_index=True)
    erst = {}
    for n, r in co.reihe.items():
        if n not in erst.values():
            erst.setdefault(basis[n], n)
    auf = roh[roh.art.isin(["aufnahme", "upbit"])].sort_values("zeit")
    auf = auf.assign(kontrakt=auf.coin.map(erst)).dropna(subset=["kontrakt"])
    alt = [co.reihe[n]["t"][0] <= t - 86400 and t + 86400 < co.reihe[n]["t"][-1] for n, t in zip(auf.kontrakt, auf.zeit)]
    auf = auf[alt]
    nah = auf.groupby("coin").zeit.diff() < 7 * 86400
    aus["coin_aufnahme"] = auf[~nah].reset_index(drop=True)
    return aus


def basis_von(kontrakt: str) -> str:
    import re
    return re.sub(r"^(1000000|1000|1M)(?=[A-Z])", "", kontrakt[:-4])


# ---------------------------------------------------------------------------------------------------------------------
# Auswertung, für alle Fassungen gleich

def t_gruppen(werte: np.ndarray, gruppen: np.ndarray) -> float:
    """Einseitiges p, ob das Mittel über 0 liegt. Trades derselben Gruppe (Ankündigung, Monat, Tag) zählen als abhängig."""
    n, m = len(werte), werte.mean()
    s = pd.Series(werte - m).groupby(gruppen).sum().to_numpy()
    g = len(s)
    if g < 10 or n < 20:
        return 1.0
    fehler = math.sqrt((s**2).sum() * g / (g - 1)) / n
    return t_sf(m / fehler, g - 1) if fehler > 0 else 1.0


def pf(x) -> float:
    x = np.asarray(x, float)
    minus = -x[x < 0].sum()
    return float(x[x > 0].sum() / minus) if minus > 0 else float("inf")


def zahlen(t: pd.DataFrame) -> dict:
    """Kennzahlen einer Liste mit den Spalten ein (Zeit), gruppe, r (nach Kosten) und r15 (mit 1,5-fachen Kosten)."""
    u = t[t.ein >= URTEIL].sort_values("ein")
    if len(u) < 2:
        return {"trades": len(u)}
    mitte = len(u) // 2
    j26 = u[u.ein >= "2026-01-01"]
    alt = t[t.ein < URTEIL]
    return {"trades": len(u), "gruppen": int(u.gruppe.nunique()), "pf": pf(u.r), "pf15": pf(u.r15), "summe_r": float(u.r.sum()),
            "mittel_r": float(u.r.mean()), "median_r": float(u.r.median()), "treffer": float((u.r > 0).mean()),
            "pf_h1": pf(u.r.iloc[:mitte]), "pf_h2": pf(u.r.iloc[mitte:]), "pf_2026": pf(j26.r) if len(j26) else None,
            "schlimmster_r": float(u.r.min()), "p": t_gruppen(u.r.to_numpy(), u.gruppe.to_numpy()),
            "jahre": {int(k): [int(len(g)), float(g.r.sum())] for k, g in u.groupby(u.ein.dt.year)},
            "alt_trades": len(alt), "alt_pf": pf(alt.r) if len(alt) else None, "alt_summe_r": float(alt.r.sum())}


def urteil(z: dict, zufall95: float | None, p_holm: float, regel: dict) -> list[str]:
    """Woran eine Fassung scheitert. Leere Liste heißt bestanden."""
    if z.get("trades", 0) < 2:
        return ["keine Trades"]
    f = []
    if z["trades"] < regel["min_trades"]:
        f.append("zu wenige Trades")
    if not z["pf"] >= regel["min_gewinnfaktor"]:
        f.append("Gewinnfaktor")
    if not z["pf15"] >= regel["min_gewinnfaktor_kosten15"]:
        f.append("1,5-fache Kosten")
    if not (z["pf_h1"] > 1 and z["pf_h2"] > 1):
        f.append("Hälften")
    if z["pf_2026"] is None or not z["pf_2026"] > 1:
        f.append("2026")
    if zufall95 is None or not z["mittel_r"] > zufall95:
        f.append("Zufall")
    if not p_holm < regel["holm_p_unter"]:
        f.append("Holm")
    return f


def pruefsumme(pfad: pathlib.Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------------------------------------------------
# Coins: Ankündigungen der Börsen und große Tagessprünge

def coin_trade(t: np.ndarray, o: np.ndarray, h: np.ndarray, l: np.ndarray, c: np.ndarray, ein: int, aus: int,
               richtung: int, stop: float, kosten: float, faktor: float = 1.0) -> tuple[float, int] | None:
    """Einstieg zur ersten Kerze ab ein, Ausstieg zur ersten Kerze ab aus, bei einem Stop zum schlechteren aus Stopkurs und
    Eröffnung. Endet die Reihe früher (Coin ist weg), zählt der letzte Kurs. Ertrag nach Kosten in R (R = Stop)."""
    a, b = int(np.searchsorted(t, ein)), int(np.searchsorted(t, aus))
    if a >= len(t) - 1 or t[a] - ein > 3 * 3600:
        return None
    kurs = o[a]
    if not kurs > 0:
        return None
    b = min(b, len(t) - 1)
    grenze = kurs * (1 - richtung * stop)
    schlecht = l[a:b] if richtung > 0 else h[a:b]
    treffer = np.flatnonzero((schlecht - grenze) * richtung <= 0)
    if len(treffer):
        k = a + int(treffer[0])
        raus = grenze if k == a else (min(grenze, o[k]) if richtung > 0 else max(grenze, o[k]))
        ende = int(t[k])
    else:
        raus, ende = o[b], int(t[b])
    return float((richtung * (raus / kurs - 1) - kosten * faktor) / stop), ende


class Coins:
    """Stundenkerzen der Dauerkontrakte (Binance USDT), auch von Coins, die es nicht mehr gibt."""

    def __init__(self, ordner: pathlib.Path):
        z = np.load(ordner / "coins_1h.npz")
        roh, von = {k: z[k] for k in ("t", "o", "h", "l", "c", "u")}, z["von"]
        self.reihe = {str(n): {k: x[von[i]:von[i + 1]] for k, x in roh.items()} for i, n in enumerate(z["namen"])}


def tagessprung_coins(co: Coins, regel: dict, ohne: set[str]) -> pd.DataFrame:
    """Tage (UTC), an denen ein Coin um mindestens die Schwelle steigt, mit viel mehr Umsatz als sonst."""
    z = []
    for n, r in co.reihe.items():
        if n in ohne:
            continue
        d = pd.DataFrame({"c": r["c"], "u": r["u"], "tag": r["t"] // 86400}).groupby("tag").agg(c=("c", "last"), u=("u", "sum"), n=("c", "size"))
        d = d[d.n >= 20]
        q = (d.c / d.c.shift(1) - 1).to_numpy()
        lueckenlos = (d.index.to_series().diff() == 1).to_numpy()
        med = d.u.rolling(20).median().shift(1).to_numpy()
        letzter = -10**6
        for i in np.flatnonzero((q >= regel["sprung_min"]) & lueckenlos & (d.u.to_numpy() >= regel["umsatz_mal"] * med)):
            if i < regel["tage_vorher"] or med[i] < regel["umsatz_median_min_usd"] or d.index[i] - letzter <= regel["pause_tage"]:
                continue
            letzter = d.index[i]
            z.append((n, int(d.index[i]), float(q[i])))
    return pd.DataFrame(z, columns=["coin", "tag", "sprung"])


# ---------------------------------------------------------------------------------------------------------------------
# Indizes in 5-Minuten-Kerzen

def fenster_z(kurs: pd.DataFrame, tage: pd.DatetimeIndex, von: str, bis: str, zurueck: int = 60) -> pd.DataFrame:
    """Bewegung von Uhrzeit von bis bis (New York) an jedem Tag, geteilt durch die übliche Bewegung derselben Uhrzeit an den
    zurueck Handelstagen davor."""
    ny = kurs["ny"]
    a = kurs.open[(ny.dt.strftime("%H:%M") == von).to_numpy()]
    b = kurs.open[(ny.dt.strftime("%H:%M") == bis).to_numpy()]
    x = pd.Series(a.to_numpy(), index=ny[a.index].dt.normalize().to_numpy())
    y = pd.Series(b.to_numpy(), index=ny[b.index].dt.normalize().to_numpy())
    d = pd.DataFrame({"von": x[~x.index.duplicated()], "bis": y[~y.index.duplicated()]}).dropna()
    d["zug"] = d.bis / d.von - 1
    d["z"] = d.zug / d.zug.rolling(zurueck, min_periods=40).std().shift(1)
    return d.reindex(tage) if tage is not None else d


def einsame_spruenge(k: dict[str, pd.DataFrame], haupt: str, andere: list[str], fed: set, regel: dict) -> pd.DataFrame:
    """Der erste 15-Minuten-Sprung des Tages im Index, den Gold und Dollar nicht mitmachen."""
    tafel = {n: d.assign(tag=d.ny.dt.normalize(), uhr=d.ny.dt.strftime("%H:%M")).pivot_table(index="tag", columns="uhr", values="open", aggfunc="first")
             for n, d in k.items()}
    zeiten = [f"{m // 60:02d}:{m % 60:02d}" for m in range(9 * 60 + 45, 15 * 60 + 1, 5)]
    gemeinsam = sorted(set.intersection(*(set(t.index) for t in tafel.values())))
    z = {}
    for n, t in tafel.items():
        t = t.reindex(gemeinsam)
        for u in zeiten:
            v = f"{(int(u[:2]) * 60 + int(u[3:]) - 15) // 60:02d}:{(int(u[3:]) - 15) % 60:02d}"
            if u in t and v in t:
                zug = t[u] / t[v] - 1
                z[(n, u)] = zug / zug.rolling(60, min_periods=40).std().shift(1)
    out = []
    for i, tag in enumerate(gemeinsam):
        for u in zeiten:
            if (haupt, u) not in z or (tag in fed and "13:00" <= u <= "15:00"):
                continue
            s = z[(haupt, u)].iloc[i]
            if abs(s) >= regel["z_min"] and all((a, u) in z and abs(z[(a, u)].iloc[i]) < regel["z_andere_max"] for a in andere):
                out.append((tag, u, float(s)))
                break
    return pd.DataFrame(out, columns=["tag", "uhr", "z"])


def index_trade(d: pd.DataFrame, a: int, b: int, richtung: int, stop: float, ziel: float | None, kosten: float) -> tuple[float, float]:
    """Einstieg zur Eröffnung von Kerze a, Ausstieg zur Eröffnung von Kerze b. In einer Kerze zählt zuerst der Stop.
    Ergebnis in R mit einfachen und mit 1,5-fachen Kosten."""
    o, h, l = d.open.to_numpy(), d.high.to_numpy(), d.low.to_numpy()
    ein = o[a]
    r = abs(ein - stop)
    raus = o[b]
    for k in range(a, b):
        if (l[k] <= stop) if richtung > 0 else (h[k] >= stop):
            raus = (min(stop, o[k]) if richtung > 0 else max(stop, o[k])) if k > a else stop
            break
        if ziel is not None and ((h[k] >= ziel) if richtung > 0 else (l[k] <= ziel)):
            raus = ziel
            break
    brutto = richtung * (raus - ein)
    return float((brutto - kosten) / r), float((brutto - 1.5 * kosten) / r)


# ---------------------------------------------------------------------------------------------------------------------
# Der Sprung-Leser: viele Merkmale nebeneinander statt gut oder schlecht

MERKMALE = ["groesse", "luecke_anteil", "schluss_lage", "volumen", "umsatz", "preis", "vor5", "vor20", "vor60", "vor250",
            "schwankung", "abstand_hoch", "markt", "fruehere", "zahlen", "vertrag", "chef", "text", "ausgabe", "uebernahme",
            "aktionaer", "keine", "gleichzeitig"]


def merkmale(ev: pd.DataFrame, akt: Aktien, markt: dict) -> pd.DataFrame:
    z = []
    for e in ev.itertuples():
        r, i = akt.reihe[e.s], e.i
        a = r["a"]
        m = int(np.searchsorted(markt["tag"], r["tag"][i]))
        spanne = r["h"][i] - r["l"][i]
        zug = lambda n: a[i - 1] / a[max(0, i - 1 - n)] - 1                                              # noqa: E731
        q = np.diff(np.log(a[max(0, i - 61):i]))
        alte = np.abs(a[max(1, i - 250):i] / a[max(0, i - 251):i - 1] - 1)
        z.append((math.log(abs(e.sprung)), (r["o"][i] / a[i - 1] - 1) / e.sprung,
                  (a[i] - r["l"][i]) / spanne if spanne > 0 else 0.5, math.log(max(e.volumen_mal, 0.01)),
                  math.log(max(r["um"][i - 1], 1.0)), math.log(r["p"][i - 1]), zug(5), zug(20), zug(60), zug(250),
                  float(q.std()) if len(q) > 5 else 0.02, a[i - 1] / a[max(0, i - 250):i].max() - 1,
                  markt["a"][m] / markt["a"][m - 1] - 1, int((alte >= 0.10).sum())))
    x = pd.DataFrame(z, columns=MERKMALE[:14], index=ev.index)
    for k in MERKMALE[14:22]:
        x[k] = ev[k].astype(float)
    x["gleichzeitig"] = np.log(ev.groupby("tag").s.transform("size"))
    return x.clip(-10, 30)


def raenge(x_alt: pd.DataFrame, x: pd.DataFrame) -> np.ndarray:
    """Jedes Merkmal als Rang zwischen 0 und 1, gemessen an den alten Sprüngen. Ausreißer zählen dann nicht mehr übermäßig."""
    aus = []
    for k in x_alt:
        s = np.sort(x_alt[k].to_numpy(float))
        v = x[k].to_numpy(float)
        aus.append((np.searchsorted(s, v, "left") + np.searchsorted(s, v, "right")) / (2 * len(s)))
    return np.column_stack(aus)


def gerade(xa: np.ndarray, ya: np.ndarray, xn: np.ndarray, zaehmung: float) -> np.ndarray:
    """Ridge-Regression mit Achsenabschnitt."""
    m, my = xa.mean(0), ya.mean()
    b = np.linalg.solve((xa - m).T @ (xa - m) + zaehmung * np.eye(xa.shape[1]), (xa - m).T @ (ya - my))
    return my + (xn - m) @ b


def nachbarn(xa: np.ndarray, ya: np.ndarray, xn: np.ndarray, zahl: int) -> np.ndarray:
    """Mittel der zahl ähnlichsten früheren Sprünge."""
    aus = np.empty(len(xn))
    q = (xa**2).sum(1)
    for a in range(0, len(xn), 500):
        t = xn[a:a + 500]
        d = q - 2 * t @ xa.T + (t**2).sum(1)[:, None]
        n = min(zahl, len(ya))
        aus[a:a + 500] = ya[np.argpartition(d, n - 1, axis=1)[:, :n]].mean(1)
    return aus


def leser(x_alt: pd.DataFrame, y_alt: np.ndarray, x_neu: pd.DataFrame, regel: dict) -> np.ndarray:
    """Erwarteter Ertrag eines Sprungs: Mittel aus einer Geraden über alle Merkmale und den ähnlichsten früheren Sprüngen."""
    xa, xn = raenge(x_alt, x_alt), raenge(x_alt, x_neu)
    return (gerade(xa, y_alt, xn, regel["zaehmung"]) + nachbarn(xa, y_alt, xn, regel["nachbarn"])) / 2


# ---------------------------------------------------------------------------------------------------------------------
# Die 18 Fassungen. Jede liefert ihre Trades und eine Funktion für den Zufallsvergleich

class Lauf:
    def __init__(self, ordner: pathlib.Path, regel: dict, schieben: int | None = None):
        """schieben: Saat für den Probelauf. Dann sind alle Einstiege zufällig verschoben und kein Ergebnis ist echt."""
        self.ordner, self.regel, self.saat = ordner, regel, schieben
        self.akt = Aktien(ordner)
        self.ev = {n: pd.read_csv(ordner / "ereignisse" / f"{n}.csv", keep_default_na=False, dtype={"s": str, "coin": str, "kontrakt": str})
                   for n in regel["listen"]}

    # Aktien -----------------------------------------------------------------------------------------------------------

    def aktien_liste(self, faelle: list[tuple], tage: int, richtung, kosten: str, stop: float | None = None, markt: str = "SPY",
                     frueher: tuple[int, int] = (60, 250)):
        """faelle: (Kürzel, Index des Einstiegs, Richtung, Tage, Markt). Ergebnis in R, 1 R ist der Stop oder 10 Prozent."""
        k = self.regel["aktien"]["kosten"][kosten]
        r_wert = stop or self.regel["aktien"]["r_ohne_stop"]
        rng0 = np.random.default_rng(self.saat) if self.saat is not None else None

        def einer(s, i, ri, n, m, f):
            x = aktien_trade(self.akt.reihe[s], self.akt.reihe[m], i, n, ri, 0.0, 0.0, stop)
            if x is None:
                return None
            return (x - f * (k["hin_zurueck"] + (k["je_5_tage_short"] if ri < 0 else k["je_5_tage_long"]) * n / 5)) / r_wert

        faelle = [(s, int(i), richtung if ri is None else ri, tage if n is None else int(n), m or markt) for s, i, ri, n, m in faelle]
        if rng0 is not None:
            faelle = [(s, i - int(rng0.integers(30, 200)), ri, n, m) for s, i, ri, n, m in faelle]
        z = []
        for s, i, ri, n, m in faelle:
            a = einer(s, i, ri, n, m, 1.0) if i > 0 else None
            if a is not None:
                tag = pd.Timestamp(self.akt.reihe[s]["tag"][i])
                z.append((tag, f"{tag:%Y-%m}", s, ri, a, einer(s, i, ri, n, m, 1.5), i, n, m))
        t = pd.DataFrame(z, columns=["ein", "gruppe", "was", "richtung", "r", "r15", "i", "n", "markt"])

        def zufall(rng) -> float:
            u, w = t[t.ein >= URTEIL], []
            for s, i, ri, n, m in zip(u.was, u.i, u.richtung, u.n, u.markt):
                x = einer(s, i - int(rng.integers(*frueher)), ri, n, m, 1.0) if i > frueher[1] else None
                if x is not None:
                    w.append(x)
            return float(np.mean(w)) if w else float("nan")
        return t, zufall

    def spruenge_faelle(self, wahl: pd.DataFrame) -> list[tuple]:
        return [(s, i + 1, None, None, None) for s, i in zip(wahl.s, wahl.i)]

    def leser_tage(self, tage: int):
        """Lernt an allen Sprüngen bis Ende 2023 und handelt ab 2024 die Sprünge, die es für die besten und schlechtesten hält."""
        a = self.regel["aktien"]
        ev = self.ev["spruenge"].copy()
        for k in MERKMALE[14:22]:
            ev[k] = ev[k].map(lambda x: str(x) == "True")
        ev["tag"] = pd.to_datetime(ev.tag)
        spy = self.akt.reihe["SPY"]
        x = merkmale(ev, self.akt, spy)
        y = np.array([aktien_trade(self.akt.reihe[s], spy, i + 1, tage, 1, 0.0, 0.0) for s, i in zip(ev.s, ev.i)], dtype=object)
        da = np.array([v is not None for v in y])
        corona = ev.tag.between(*a["leser"]["ohne"]).to_numpy()
        alt = da & ~corona & (ev.tag < URTEIL - pd.Timedelta(days=int(tage * 1.6) + 3)).to_numpy()
        neu = (ev.tag >= URTEIL).to_numpy()
        faelle = []
        for vorzeichen in (1, -1):
            w = (np.sign(ev.sprung) == vorzeichen).to_numpy()
            ya = np.clip(y[alt & w].astype(float), -a["leser"]["kappen"], a["leser"]["kappen"])
            if self.saat is not None:
                ya = np.random.default_rng(self.saat).permutation(ya)
            grund = leser(x[alt & w], ya, x[alt & w], a["leser"])
            unten, oben = np.quantile(grund, [a["leser"]["anteil"], 1 - a["leser"]["anteil"]])
            v = leser(x[alt & w], ya, x[neu & w], a["leser"])
            for s, i, g in zip(ev.s[neu & w], ev.i[neu & w], v):
                if g >= oben or g <= unten:
                    faelle.append((s, i + 1, 1 if g >= oben else -1, None, None))
        t, _ = self.aktien_liste(faelle, tage, 1, "sprung")
        topf = [(s, i + 1) for s, i in zip(ev.s[neu], ev.i[neu])]
        kost = a["kosten"]["sprung"]

        def zufall(rng) -> float:
            w = []
            for q in rng.choice(len(topf), len(t), replace=False):
                ri = int(t.richtung.iloc[len(w)]) if len(w) < len(t) else 1
                e = aktien_trade(self.akt.reihe[topf[q][0]], spy, topf[q][1], tage, ri, 0.0, 0.0)
                w.append(0.0 if e is None else (e - kost["hin_zurueck"] - kost["je_5_tage_short" if ri < 0 else "je_5_tage_long"] * tage / 5) / a["r_ohne_stop"])
            return float(np.mean(w))
        return t, zufall

    # Coins ------------------------------------------------------------------------------------------------------------

    def coins_liste(self, faelle: list[tuple], reihe_von, tage: float, stop: float, zufall_tage: tuple[int, int]):
        """faelle: (Coin, Einstieg in Sekunden, Gruppe, Spread). Immer short. Ohne Gruppe zählt die Kalenderwoche."""
        rng0 = np.random.default_rng(self.saat) if self.saat is not None else None
        z = []
        for c, ein, g, sp in faelle:
            r = reihe_von(c, ein)
            if rng0 is not None:
                ein = ein - int(rng0.integers(1, 5)) * 3600 * 7
            if r is None:
                continue
            e = coin_trade(r["t"], r["o"], r["h"], r["l"], r["c"], ein, ein + int(tage * 86400), -1, stop, sp)
            if e is not None:
                z.append((pd.Timestamp(ein, unit="s"), str(g) if g is not None else f"{pd.Timestamp(ein, unit='s'):%G-%V}", c, -1, e[0], e[0] - 0.5 * sp / stop, ein, sp))
        t = pd.DataFrame(z, columns=["ein", "gruppe", "was", "richtung", "r", "r15", "sek", "spread"])

        def zufall(rng) -> float:
            w = []
            for c, ein, sp, zeit in zip(t.was, t.sek, t.spread, t.ein):
                if zeit < URTEIL:
                    continue
                r = self.kontrakt_von(c)
                if r is None:
                    continue
                tage_weg = int(rng.integers(7, zufall_tage[1])) * int(rng.choice([-1, 1])) if zufall_tage[0] < 0 < zufall_tage[1] else int(rng.integers(*zufall_tage))
                n = ein + tage_weg * 86400
                e = coin_trade(r["t"], r["o"], r["h"], r["l"], r["c"], n, n + int(tage * 86400), -1, stop, sp) if n > r["t"][0] else None
                if e is not None:
                    w.append(e[0])
            return float(np.mean(w)) if w else float("nan")
        return t, zufall

    def lade_coins(self):
        if not hasattr(self, "co"):
            self.co = Coins(self.ordner)
            self.nach_basis = {}
            for n in self.co.reihe:
                self.nach_basis.setdefault(basis_von(n), n)
            m = np.load(self.ordner / "coins_minuten.npz")
            roh, von = {f: m[f] for f in ("t", "o", "h", "l", "c")}, m["von"]
            self.minuten = {str(k): {f: x[von[n]:von[n + 1]] for f, x in roh.items()} for n, k in enumerate(m["namen"])}
            s = json.loads((self.ordner / "capital_spreads.json").read_text())
            self.spreads = {k: v / 100 for k, v in s.items()}

    def kontrakt_von(self, coin: str):
        n = coin if coin in self.co.reihe else self.nach_basis.get(coin)
        return self.co.reihe.get(n)

    def spread(self, coin: str, sonst: float) -> float:
        k = self.regel["coins"]["kosten"]
        return min(max(self.spreads.get(basis_von(coin) if coin.endswith("USDT") else coin, sonst), k["mindestens"]), k["hoechstens"])

    # Index ------------------------------------------------------------------------------------------------------------

    def index_kurse(self) -> dict[str, pd.DataFrame]:
        if not hasattr(self, "ix"):
            from suche import kurse
            self.ix = {}
            for n in ("SPXUSD", "NSXUSD", "XAUUSD", "USDJPY", "EURUSD"):
                d = kurse.lade(n, "2015-01-01")
                d["ny"] = pd.Series(d.index.tz_localize("UTC").tz_convert(NEW_YORK).tz_localize(None), index=d.index)
                self.ix[n] = d
            t = pd.read_csv(self.ordner / "termine.csv")
            self.termine = t.assign(tag=pd.to_datetime(t.tag))
        return self.ix

    def einsam(self, haupt: str):
        k, regel = self.index_kurse(), self.regel["index"]["einsam"]
        fed = set(self.termine.tag[self.termine.art == "fomc"])
        sig = einsame_spruenge({n: k[n] for n in (haupt, "XAUUSD", "USDJPY", "EURUSD")}, haupt, ["XAUUSD", "USDJPY", "EURUSD"], fed, regel)
        d, kosten = k[haupt], self.regel["index"]["kosten_punkte"][haupt]
        ort = pd.Series(np.arange(len(d)), index=d.ny.to_numpy())
        ort = ort[~ort.index.duplicated()]
        o, h, l = d.open.to_numpy(), d.high.to_numpy(), d.low.to_numpy()
        rng0 = np.random.default_rng(self.saat) if self.saat is not None else None
        alle_tage = sorted(set(d.ny.dt.normalize()))

        def einer(tag, uhr, form=None):
            """form: (Richtung, Stop und Ziel als Anteil des Einstiegs) für den Zufallsvergleich."""
            t = tag + pd.Timedelta(hours=int(uhr[:2]), minutes=int(uhr[3:]))
            a, vor, b = (ort.get(t + pd.Timedelta(minutes=m)) for m in (5, -15, 65))
            um = ort.get(t)
            if any(v is None for v in (a, vor, b, um)):
                return None
            if form is None:
                hoehe = abs(o[um] - o[vor])
                ri = -1 if o[um] > o[vor] else 1
                extrem = h[vor:a].max() if ri < 0 else l[vor:a].min()
                stop, ziel = extrem - ri * hoehe, o[um] + ri * 0.5 * hoehe
                if (ziel - o[a]) * ri <= 0 or (o[a] - stop) * ri <= 0:
                    return None
            else:
                ri = form[0]
                stop, ziel = o[a] * (1 - ri * form[1]), o[a] * (1 + ri * form[2])
            return (*index_trade(d, a, b, ri, stop, ziel, kosten), ri, abs(o[a] - stop) / o[a], abs(ziel - o[a]) / o[a])
        z = []
        for tag, uhr in zip(sig.tag, sig.uhr):
            if rng0 is not None:
                tag = alle_tage[int(rng0.integers(60, len(alle_tage)))]
            e = einer(tag, uhr)
            if e is not None:
                z.append((tag + pd.Timedelta(hours=int(uhr[:2])), f"{tag:%Y-%m-%d}", haupt, e[2], e[0], e[1], uhr, e[3], e[4]))
        t = pd.DataFrame(z, columns=["ein", "gruppe", "was", "richtung", "r", "r15", "uhr", "stop", "ziel"])
        neu = [x for x in alle_tage if x >= URTEIL]

        def zufall(rng) -> float:
            u, w = t[t.ein >= URTEIL], []
            for uhr, ri, s, zi in zip(u.uhr, u.richtung, u.stop, u.ziel):
                e = einer(neu[int(rng.integers(len(neu)))], uhr, (ri, s, zi))
                if e is not None:
                    w.append(e[0])
            return float(np.mean(w)) if w else float("nan")
        return t, zufall

    def ignoriert(self):
        """US-Zahl: Der US500 läuft in den ersten 15 Minuten klar in eine Richtung und steht um 15:55 auf der anderen Seite."""
        d, regel = self.index_kurse()["SPXUSD"], self.regel["index"]["ignoriert"]
        kosten = self.regel["index"]["kosten_punkte"]["SPXUSD"]
        ort = pd.Series(np.arange(len(d)), index=d.ny.to_numpy())
        ort = ort[~ort.index.duplicated()]
        o, h, l = d.open.to_numpy(), d.high.to_numpy(), d.low.to_numpy()
        tage = pd.DatetimeIndex(sorted(set(d.ny.dt.normalize()[d.ny.dt.strftime("%H:%M") == "15:55"])))
        z_von = {}
        for uhr in self.termine.uhr_new_york.unique():
            bis = f"{int(uhr[:2]) + (int(uhr[3:]) + 15) // 60:02d}:{(int(uhr[3:]) + 15) % 60:02d}"
            z_von[uhr] = fenster_z(d, tage, uhr, bis)
        rng0 = np.random.default_rng(self.saat) if self.saat is not None else None

        def einer(tag, ri, stop_anteil=None, beginn=None):
            k = int(tage.searchsorted(tag))
            if k + regel["tage"] >= len(tage):
                return None
            a = ort.get(tag + pd.Timedelta(hours=15, minutes=55))
            b = ort.get(tage[k + regel["tage"]] + pd.Timedelta(hours=15, minutes=55))
            if a is None or b is None:
                return None
            if stop_anteil is None:
                von = ort.get(beginn)
                stop = l[von:a].min() if ri > 0 else h[von:a].max()
                stop = min(stop, o[a] * (1 - regel["stop_min"])) if ri > 0 else max(stop, o[a] * (1 + regel["stop_min"]))
            else:
                stop = o[a] * (1 - ri * stop_anteil)
            naechte = regel["nacht_prozent"] / 100 * regel["tage"] * o[a]
            return (*index_trade(d, a, b, ri, stop, None, kosten + naechte), abs(o[a] - stop) / o[a])
        z = []
        for tag, uhr, art in zip(self.termine.tag, self.termine.uhr_new_york, self.termine.art):
            if rng0 is not None:
                tag = tage[int(rng0.integers(70, len(tage)))]
            f = z_von[uhr]
            if tag not in f.index or not abs(f.z[tag]) >= regel["z_min"]:
                continue
            beginn, a = tag + pd.Timedelta(hours=int(uhr[:2]), minutes=int(uhr[3:])), ort.get(tag + pd.Timedelta(hours=15, minutes=55))
            if a is None or ort.get(beginn) is None or (o[a] - f["von"][tag]) * f.zug[tag] >= 0:
                continue
            ri = -int(np.sign(f.zug[tag]))
            e = einer(tag, ri, beginn=beginn)
            if e is not None:
                z.append((tag, f"{tag:%Y-%m-%d}", art, ri, e[0], e[1], e[2]))
        t = pd.DataFrame(z, columns=["ein", "gruppe", "was", "richtung", "r", "r15", "stop"])
        neu = tage[tage >= URTEIL]

        def zufall(rng) -> float:
            u = t[t.ein >= URTEIL]
            w = [e[0] for ri, s in zip(u.richtung, u.stop) if (e := einer(neu[int(rng.integers(len(neu)))], ri, s)) is not None]
            return float(np.mean(w)) if w else float("nan")
        return t, zufall

    # Alle Fassungen ---------------------------------------------------------------------------------------------------

    def fassung(self, name: str):
        a, c, e = self.regel["aktien"], self.regel["coins"], self.ev
        sp = e["spruenge"]
        wahr = lambda x: x.map(lambda v: str(v) == "True")                                                # noqa: E731
        einfach = lambda d, n=None: [(s, i, None, n, None) for s, i in zip(d.s, d.i)]                     # noqa: E731
        if name == "sprung_ohne_meldung":
            w = sp[(sp.sprung >= a["sprung_ohne"]["sprung_min"]) & (sp.volumen_mal >= a["sprung_ohne"]["volumen_mal"]) & wahr(sp.keine)]
            return self.aktien_liste(self.spruenge_faelle(w), a["sprung_ohne"]["tage"], -1, "sprung", a["sprung_ohne"]["stop"])
        if name == "sprung_mit_meldung":
            w = sp[(sp.sprung >= a["sprung_mit"]["sprung_min"]) & wahr(sp.bericht) & ~wahr(sp.uebernahme)]
            return self.aktien_liste(self.spruenge_faelle(w), a["sprung_mit"]["tage"], 1, "sprung")
        if name == "neue_aktien_nach_sprung":
            return self.aktien_liste(einfach(e["ausgabe"]), a["ausgabe"]["halten"], -1, "sprung", a["ausgabe"]["stop"])
        if name in ("leser_5_tage", "leser_20_tage"):
            return self.leser_tage(int(name.split("_")[1]))
        if name in ("gute_zahlen_kurs_faellt", "schlechte_zahlen_kurs_steigt"):
            d = e["widerspruch"]
            d = d[d["info"] < 0] if name.startswith("gute") else d[d["info"] > 0]
            return self.aktien_liste(einfach(d), a["widerspruch"]["tage"], -1 if name.startswith("gute") else 1, "normal")
        if name == "kontrolle_nicht_wirksam":
            return self.aktien_liste(einfach(e["kontrolle"]), a["kontrolle"]["tage"], -1, "normal")
        if name == "zahlen_bleiben_aus":
            f = []
            for s, i, n in zip(e["ausbleiben"].s, e["ausbleiben"].i, pd.to_datetime(e["ausbleiben"]["info"])):
                r = self.akt.reihe[s]
                j = min(handelstag_nach(r, n), i + a["ausbleiben"]["tage_max"] - 1) if n < pd.Timestamp("2099-01-01") else i + a["ausbleiben"]["tage_max"] - 1
                f.append((s, i, None, max(1, j - i + 1), None))
            return self.aktien_liste(f, 1, -1, "normal")
        if name == "zusammenlegung":
            return self.aktien_liste(einfach(e["zusammenlegung"]), a["zusammenlegung"]["tage"], -1, "sprung")
        if name == "index_rauswurf":
            d = e["index_rauswurf"]
            m = {500: "SPY", 400: "MDY", 600: "IWM"}
            return self.aktien_liste([(s, i, None, None, m[int(x)]) for s, i, x in zip(d.s, d.i, d["info"])], a["index_rauswurf"]["tage"], 1, "echt")
        if name.startswith("einsamer_sprung"):
            return self.einsam({"us500": "SPXUSD", "us100": "NSXUSD"}[name.split("_")[-1]])
        if name == "ignorierte_nachricht_us500":
            return self.ignoriert()
        self.lade_coins()
        if name in ("coin_rauswurf", "coin_warnschild"):
            d = e["coin_meldungen"]
            d = d[d.art == name[5:]]
            self.jetzt = {(x.coin, int(x.zeit) + c["meldung"]["minuten_danach"] * 60): f"{x.art}|{x.id}|{x.coin}" for x in d.itertuples()}
            f = [(k[0], k[1], v.split("|")[1], self.spread(k[0], c["kosten"]["klein"])) for k, v in self.jetzt.items()]
            return self.coins_liste(f, lambda coin, ein: self.minuten.get(self.jetzt[(coin, ein)]), c["meldung"]["tage"], c["meldung"]["stop"], (-120, -10))
        if name == "coin_aufnahme":
            f = [(x.kontrakt, int(x.zeit) + c["aufnahme"]["stunden_danach"] * 3600, None, self.spread(x.kontrakt, c["kosten"]["mittel"])) for x in e["coin_aufnahme"].itertuples()]
            return self.coins_liste(f, lambda coin, ein: self.kontrakt_von(coin), c["aufnahme"]["tage"], c["aufnahme"]["stop"], (10, 120))
        if name == "coin_tagessprung":
            f = [(x.coin, (int(x.tag) + 1) * 86400 + 3600, None, self.spread(x.coin, c["kosten"]["mittel"])) for x in e["coin_tagessprung"].itertuples()]
            return self.coins_liste(f, lambda coin, ein: self.kontrakt_von(coin), c["tagessprung"]["tage"], c["tagessprung"]["stop"], (-60, 60))
        raise ValueError(name)


# ---------------------------------------------------------------------------------------------------------------------
# Auskünfte: wie viel vom Sprung nach Minuten übrig ist, und welche Sprünge halten

def tempo(lauf: Lauf) -> dict:
    """Ohne Trades: Wo steht der Kurs 1, 2, 5, 15 Minuten nach der Meldung, gemessen am letzten Kurs davor?"""
    lauf.lade_coins()
    minuten = lauf.regel["auskunft"]["tempo_minuten"]
    aus = {}
    for art in ("rauswurf", "warnschild", "aufnahme"):
        z = []
        for k, r in lauf.minuten.items():
            a, zeit = k.split("|")[0], None
            if a != art:
                continue
            zeit = lauf.zeit_von.get(k)
            if zeit is None or zeit < URTEIL.timestamp():
                continue
            i = int(np.searchsorted(r["t"], zeit))
            if i < 1 or i >= len(r["t"]):
                continue
            vor = r["c"][i - 1]
            z.append([r["o"][min(int(np.searchsorted(r["t"], zeit + m * 60)), len(r["t"]) - 1)] / vor - 1 for m in minuten])
        x = np.array(z)
        aus[art] = {"faelle": len(x), "median_prozent": {str(m): round(float(np.median(x[:, j])) * 100, 2) for j, m in enumerate(minuten)}} if len(x) else {}
    # Gold in Minutenkerzen und US500 in 5-Minuten-Kerzen an US-Terminen: Anteil der Bewegung, der nach m Minuten schon da ist
    g = pd.read_csv(lauf.regel["auskunft"]["gold_1min"], parse_dates=["utc"])
    g = g[g.utc >= URTEIL]
    lauf.index_kurse()
    for name, zeiten, offen in (("gold", g.utc, g.open), ("us500", None, None)):
        if name == "us500":
            d = lauf.ix["SPXUSD"]
            zeiten, offen = pd.Series(d.index), d.open
        t, o = zeiten.to_numpy("datetime64[s]").astype("int64"), offen.to_numpy()
        for art in ("cpi", "nfp", "fomc"):
            z = []
            for e in lauf.termine[(lauf.termine.art == art) & (lauf.termine.tag >= URTEIL)].itertuples():
                s = int(pd.Timestamp(f"{e.tag:%Y-%m-%d} {e.uhr_new_york}", tz=NEW_YORK).timestamp())
                i = int(np.searchsorted(t, s))
                if i >= len(t) or t[i] - s > 300:
                    continue
                stand = [o[min(int(np.searchsorted(t, s + 60 * m)), len(t) - 1)] / o[i] - 1 for m in (1, 2, 5, 15, 30, 60, 240)]
                z.append(stand)
            x = np.array(z)
            if len(x):
                ende = np.sign(x[:, 2])
                aus[f"{name}_{art}"] = {"faelle": len(x), "weg_in_richtung_der_ersten_5_minuten_prozent": {
                    str(m): round(float((x[:, j] * ende).mean()) * 100, 3) for j, m in enumerate((1, 2, 5, 15, 30, 60, 240)) if name == "gold" or m >= 5}}
    return aus


def haltetafel(lauf: Lauf) -> dict:
    """Welche Sprünge ab 10 Prozent halten? Gehalten heißt: nach n Tagen steht mindestens die Hälfte des Sprungs noch,
    gemessen gegen den US500. Dazu der Leser, der dieselbe Frage mit allen Merkmalen zugleich beantwortet."""
    ev = lauf.ev["spruenge"].copy()
    ev["tag"] = pd.to_datetime(ev.tag)
    for k in MERKMALE[14:22] + ["bericht"]:
        ev[k] = ev[k].map(lambda x: str(x) == "True")
    spy, aus = lauf.akt.reihe["SPY"], {}
    x = merkmale(ev, lauf.akt, spy)
    for n in lauf.regel["auskunft"]["halten_tage"]:
        y = np.full(len(ev), np.nan)
        for j, (s, i, q) in enumerate(zip(ev.s, ev.i, ev.sprung)):
            r = lauf.akt.reihe[s]
            if i + n < len(r["a"]):
                a, b = (int(np.searchsorted(spy["tag"], r["tag"][k])) for k in (i, i + n))
                rest = (r["a"][i + n] / r["a"][i]) / (spy["a"][min(b, len(spy["a"]) - 1)] / spy["a"][a]) * (1 + q) - 1
                y[j] = float(rest / q >= 0.5)
        arten = {"alle": np.ones(len(ev), bool), "Quartalszahlen": ev.zahlen, "Übernahme": ev.uebernahme,
                 "neue Aktien": ev.ausgabe & ~ev.uebernahme, "andere Meldung": ev.bericht & ~ev.zahlen & ~ev.uebernahme & ~ev.ausgabe,
                 "keine Meldung": ev.keine}
        tafel = {}
        for richtung, w in (("hoch", ev.sprung > 0), ("runter", ev.sprung < 0)):
            for art, m in arten.items():
                for zeit, z in (("2015-2023", ev.tag < URTEIL), ("2024-2026", ev.tag >= URTEIL)):
                    v = y[(w & m & z).to_numpy() & ~np.isnan(y)]
                    tafel[f"{richtung} | {art} | {zeit}"] = [int(len(v)), round(float(v.mean()), 3) if len(v) else None]
        guete = {}
        for richtung, vz in (("hoch", 1), ("runter", -1)):
            w = (np.sign(ev.sprung) == vz).to_numpy() & ~np.isnan(y)
            alt = w & (ev.tag < URTEIL - pd.Timedelta(days=int(n * 1.6) + 3)).to_numpy() & ~ev.tag.between(*lauf.regel["aktien"]["leser"]["ohne"]).to_numpy()
            neu = w & (ev.tag >= URTEIL).to_numpy()
            p, w01 = leser(x[alt], y[alt], x[neu], lauf.regel["aktien"]["leser"]), y[neu]
            rang = pd.Series(p).rank().to_numpy()
            n1 = w01.sum()
            auc = (rang[w01 == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(w01) - n1))
            q = pd.qcut(pd.Series(p).rank(method="first"), 5, labels=False).to_numpy()
            guete[richtung] = {"faelle": int(len(p)), "auc": round(float(auc), 3), "fuenftel": [
                [round(float(p[q == k].mean()), 3), round(float(w01[q == k].mean()), 3), int((q == k).sum())] for k in range(5)]}
        aus[str(n)] = {"tafel": tafel, "leser": guete}
    return aus


# ---------------------------------------------------------------------------------------------------------------------

def lade_regel(pruefen: bool = True) -> tuple[dict, str]:
    text = VORAB.read_text(encoding="utf-8")
    summe = sha256_text(text)
    if pruefen and last_value(journal_lines(), KEY) != summe:
        raise SystemExit("Die Regeldatei passt nicht zur letzten Prüfsumme im Protokoll. Es wird nichts gerechnet.")
    return yaml.safe_load(text)["nachrichten_anders"], summe


def rechne(ordner: pathlib.Path, regel: dict, saat: int | None = None) -> tuple[dict, pd.DataFrame]:
    lauf = Lauf(ordner, regel, saat)
    lauf.zeit_von = {f"{x.art}|{x.id}|{x.coin}": int(x.zeit) for x in
                     pd.read_csv(ordner / "coin_meldungen.csv", dtype={"coin": str}, keep_default_na=False).itertuples()}
    aus, listen = {}, []
    for name in regel["fassungen"]:
        t, zufall = lauf.fassung(name)
        z = zahlen(t)
        if z["trades"] >= 2:
            rng = np.random.default_rng(regel["zufall"]["saat"])
            w = np.array([zufall(rng) for _ in range(regel["zufall"]["laeufe"])])
            u = t[t.ein >= URTEIL]
            z["kosten_r"] = float(2 * (u.r - u.r15).mean())
            jahre = (u.ein.max() - URTEIL).days / 365.25
            z["kosten_zahl"] = kosten_zahl(z["kosten_r"], len(u) / jahre, streuung=float(u.r.std())) if jahre > 0 and u.r.std() > 0 else None
            z["zufall_mittel"], z["zufall95"] = float(np.nanmean(w)), float(np.nanquantile(w, 0.95))
        aus[name] = z
        listen.append(t.assign(fassung=name)[["fassung", "ein", "gruppe", "was", "richtung", "r", "r15"]])
        print(f"{name:32} {z.get('trades', 0):5} Trades  PF {z.get('pf', float('nan')):.2f}  R {z.get('summe_r', 0):+.1f}  p {z.get('p', 1):.4f}", flush=True)
    h = holm({n: z.get("p", 1.0) for n, z in aus.items()}, anzahl=len(regel["fassungen"]))
    for n, z in aus.items():
        z["p_holm"] = h[n]["p_holm"]
        z["scheitert_an"] = urteil(z, z.get("zufall95"), z["p_holm"], regel["bestanden_wenn"])
        z["bestanden"] = not z["scheitert_an"]
    erg = {"fassungen": aus}
    if saat is None:
        erg["tempo"], erg["halten"] = tempo(lauf), haltetafel(lauf)
    return erg, pd.concat(listen, ignore_index=True)


def main(argv: list[str]) -> int:
    if argv[:1] == ["ereignisse"]:
        ordner = pathlib.Path(argv[1])
        regel, _ = lade_regel(pruefen=False)
        (ordner / "ereignisse").mkdir(exist_ok=True)
        for n, d in baue_ereignisse(ordner, regel).items():
            d.to_csv(ordner / "ereignisse" / f"{n}.csv", index=False)
            z = d.tag if "tag" in d else pd.to_datetime(d.zeit, unit="s")
            jahr = pd.to_datetime(z, unit="D").dt.year if z.dtype.kind == "i" else pd.to_datetime(z).dt.year
            print(n, len(d), "seit 2024", int((jahr >= 2024).sum()), pruefsumme(ordner / "ereignisse" / f"{n}.csv"))
        return 0
    if argv == ["--festlegen"]:
        regel, summe = lade_regel(pruefen=False)
        journal_add(" ".join(regel["protokoll_text"].split()))
        journal_add(KEY + summe)
        print(KEY + summe)
        return 0
    if argv[:1] in (["rechnen"], ["probelauf"]):
        ordner, echt = pathlib.Path(argv[1]), argv[0] == "rechnen"
        regel, summe = lade_regel(pruefen=echt)
        for n, soll in regel["pruefsummen"].items():
            if echt and pruefsumme(ordner / n) != soll:
                raise SystemExit(f"{n} passt nicht zur Prüfsumme in der Regeldatei.")
        erg, listen = rechne(ordner, regel, None if echt else int(argv[2]))
        if echt:
            ziel = ROOT / "suche" / "ergebnis_nachrichten_anders.json"
            ziel.write_text(json.dumps({"vorab_sha256": summe, **erg}, ensure_ascii=False, indent=1), encoding="utf-8")
            listen.to_csv(ordner.parent / "trades.csv.gz", index=False)
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
