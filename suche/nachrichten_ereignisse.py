"""Nachrichten-Ereignisse vom 25.12.2026: Kirons Frage, ob Bots Geld verdienen, die erst bei seltenen, großen Nachrichten
starten (Krieg, Zölle, Notenbank, Erntefrost, Firmenbericht), auch auf kleinen Märkten, und wie viel je Art von Nachricht.

Regeln: suche/VORAB_nachrichten_ereignisse.yaml, versiegelt im Protokoll, bevor ein Gewinn gerechnet wurde. Die Kennzeichen
der Ereignisse (Art, Markt, Richtung, Stärke) stammen von Lesern, die nur den Text sahen, gemischt und ohne Datum. Sie
liegen im Projektordner und hängen mit ihrer Prüfsumme an der Regeldatei.

Aufruf:
    python -m suche.nachrichten_ereignisse --festlegen               schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.nachrichten_ereignisse probelauf <Ordner> <Saat> alles mit zufällig verschobenen Tagen, kein Ergebnis
    python -m suche.nachrichten_ereignisse rechnen <Ordner>          die Rechnung (nur mit passenden Prüfsummen)
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche.beweiskraft import holm
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_nachrichten_ereignisse.yaml"
KEY = "VORAB_nachrichten_ereignisse sha256 "
NEW_YORK = "America/New_York"

# Der Leser nennt Währungen gegen den Dollar, gehandelt wird der Fonds des Landes oder der Währung mit umgekehrtem Vorzeichen.
ERSATZ = {"USDTRY": ("TUR", -1), "USDMXN": ("EWW", -1), "USDZAR": ("EZA", -1), "USDBRL": ("EWZ", -1),
          "USDCAD": ("EWC", -1), "USDJPY": ("FXY", -1), "USDILS": ("EIS", -1), "EURUSD": ("FXE", 1),
          "GBPUSD": ("FXB", 1), "BTC": ("BTC-USD", 1), "ETH": ("ETH-USD", 1), "XRP": ("XRP-USD", 1),
          "SOL": ("SOL-USD", 1), "DOGE": ("DOGE-USD", 1)}
OHNE = {"USDRUB", "COFFEE", "COTTON", "OJ"}  # Rubel nicht handelbar, die drei Terminkontrakte springen beim Rollen
GROSS = {"USO", "GLD", "SPY", "QQQ", "BTC-USD", "FXY", "FXE", "FXB"}
KEINE_BOERSE = {"USO", "UNG", "GLD", "SLV", "PPLT", "PALL", "CPER", "WEAT", "CORN", "SOYB", "CANE", "TLT", "HYG", "UUP",
                "FXY", "FXE", "FXB", "FXF", "BNO", "UGA", "DBA", "KRBN"}


def reihe_von(markt: str) -> tuple[str, int] | None:
    markt = markt.strip()
    if markt in OHNE or not markt:
        return None
    if markt in ERSATZ:
        return ERSATZ[markt]
    return markt.lstrip("$").replace(".", "-"), 1


def kosten(reihe: str, naechte: int, art: str, regel: dict) -> float:
    """Spread hin und zurück plus Gebühr über Nacht, als Anteil des Kurses."""
    k = regel["kosten"]
    spread = k["spread_prozent"].get(reihe)
    if spread is None:
        spread = k["spread_coin"] if reihe.endswith("-USD") else k["spread_firma"] if art == "firma" else k["spread_fonds"]
    nacht = k["nacht_coin"] if reihe.endswith("-USD") else k["nacht_rohstoff"] if reihe in k["rohstoffe"] else k["nacht_fonds"]
    return (spread + nacht * naechte) / 100


# ---------------------------------------------------------------- Kurse

class Kurse:
    """Tageskerzen und Stundenkerzen aus dem Zwischenspeicher (Yahoo). Tageskerzen um Dividenden und Teilungen bereinigt."""

    def __init__(self, ordner: pathlib.Path):
        self.ordner, self._tag, self._stunde, self._feld = ordner, {}, {}, {}

    def feld(self, art: str, reihe: str) -> dict | None:
        """Dieselben Kerzen als numpy-Felder, damit der Zufallsvergleich mit Hunderten Verschiebungen schnell läuft."""
        if (art, reihe) not in self._feld:
            d = self.tag(reihe) if art == "tag" else self.stunde(reihe)
            f = None
            if d is not None and len(d):
                f = {k: d[k].to_numpy(float) for k in ("open", "high", "low", "close")}
                if art == "tag":
                    f |= dict(atr=d["atr"].to_numpy(float), zeit=d.index.to_numpy("datetime64[ns]"))
                else:
                    zone = "UTC" if reihe.endswith("-USD") else NEW_YORK
                    f |= dict(zeit=d.index.tz_localize(None).to_numpy("datetime64[ns]"),
                              tag=d.index.tz_convert(zone).normalize().tz_localize(None).to_numpy("datetime64[ns]"))
                    f["alle"] = np.unique(f["tag"])
            self._feld[(art, reihe)] = f
        return self._feld[(art, reihe)]

    def _roh(self, unter: str, reihe: str) -> dict | None:
        pfad = self.ordner / unter / (reihe.replace("^", "I_") + ".json")
        if not pfad.exists():
            return None
        antwort = json.loads(pfad.read_text())["chart"]["result"]
        return antwort[0] if antwort and antwort[0].get("timestamp") else None

    def tag(self, reihe: str) -> pd.DataFrame | None:
        if reihe not in self._tag:
            r = self._roh("y", reihe)
            self._tag[reihe] = None if r is None else self._tageskerzen(r)
        return self._tag[reihe]

    @staticmethod
    def _tageskerzen(r: dict) -> pd.DataFrame:
        q = r["indicators"]["quote"][0]
        index = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(r["meta"]["exchangeTimezoneName"])
        d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=index.normalize().tz_localize(None))
        d["roh"] = d["close"]
        for t in (r.get("events", {}).get("splits") or {}).values():  # Kurs, wie er damals an der Tafel stand
            tag = pd.Timestamp(t["date"], unit="s").normalize()
            d.loc[d.index < tag, "roh"] *= t["numerator"] / t["denominator"]
        bereinigt = r["indicators"].get("adjclose", [{}])[0].get("adjclose")
        if bereinigt:
            faktor = pd.Series(bereinigt, index=d.index) / d["close"]
            for k in ("open", "high", "low", "close"):
                d[k] = d[k] * faktor
        d = d.dropna(subset=["open", "high", "low", "close"])
        d = d[(d[["open", "high", "low", "close"]] > 0).all(axis=1)]
        d = d[~d.index.duplicated(keep="last")].sort_index()
        d["high"] = d[["open", "high", "close"]].max(axis=1)
        d["low"] = d[["open", "low", "close"]].min(axis=1)
        vor = d["close"].shift()
        spanne = pd.concat([d["high"] - d["low"], (d["high"] - vor).abs(), (d["low"] - vor).abs()], axis=1).max(axis=1)
        d["atr"] = spanne.rolling(14).mean() / d["close"]  # Anteil des Kurses, bekannt nach diesem Schluss
        d["umsatz"] = (d["close"] * d["volume"]).rolling(20, min_periods=10).median()
        return d

    def stunde(self, reihe: str) -> pd.DataFrame | None:
        if reihe not in self._stunde:
            r = self._roh("h", reihe)
            if r is None:
                self._stunde[reihe] = None
            else:
                q = r["indicators"]["quote"][0]
                s = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")},
                                 index=pd.to_datetime(r["timestamp"], unit="s", utc=True)).dropna()
                if not reihe.endswith("-USD"):  # nur die Hauptzeit der New Yorker Börse
                    ny = s.index.tz_convert(NEW_YORK)
                    minute = ny.hour * 60 + ny.minute
                    s = s[(minute >= 570) & (minute < 960) & (ny.weekday < 5)]
                self._stunde[reihe] = s[~s.index.duplicated()]
        return self._stunde[reihe]


# ---------------------------------------------------------------- ein Trade

TAG = np.timedelta64(1, "D")


def fuehre(f: dict, i: int, ende: int, richtung: int, einstieg: float, r_anteil: float) -> tuple[float, int]:
    """Stop bei 1 R, geprüft je Kerze, eine Lücke über den Stop zählt zum Eröffnungskurs. Sonst Schluss der Kerze `ende`."""
    stop = einstieg * (1 - richtung * r_anteil)
    schlecht = f["low"] if richtung > 0 else f["high"]
    for j in range(i, ende + 1):
        if j > i and (f["open"][j] - stop) * richtung <= 0:
            return f["open"][j], j
        if schlecht[j] * richtung <= stop * richtung:
            return stop, j
    return f["close"][ende], ende


def tagestrade(kurse: Kurse, reihe: str, tag: pd.Timestamp, richtung: int, halten: int, art: str, regel: dict,
               versatz: int = 0) -> dict | None:
    """Einstieg zur Eröffnung des ersten Handelstags nach dem Nachrichtentag (Coins einen Tag später, dort beginnt der Tag um
    0 Uhr UTC). `versatz` verschiebt den Einstieg um Handelstage, nur für den Zufallsvergleich."""
    f = kurse.feld("tag", reihe)
    if f is None:
        return None
    t = np.datetime64(tag, "ns")
    i = int(np.searchsorted(f["zeit"], t + (TAG if reihe.endswith("-USD") else 0 * TAG), side="right"))
    if i >= len(f["zeit"]) or f["zeit"][i] - t > 6 * TAG:
        return None
    v = int(np.searchsorted(f["zeit"], t, side="left")) + versatz  # erster Handelstag ab dem Nachrichtentag
    i += versatz
    if v < 1 or i < 21 or i + halten - 1 >= len(f["zeit"]):
        return None
    atr = f["atr"][i - 1]
    if not atr > 0:
        return None
    r_anteil = regel["stop_atr"] * atr
    einstieg = f["open"][i]
    aus, j = fuehre(f, i, i + halten - 1, richtung, einstieg, r_anteil)
    anteil = richtung * (aus / einstieg - 1)
    k = kosten(reihe, int((f["zeit"][j] - f["zeit"][i]) / TAG), art, regel)
    vor, bis = f["close"][v - 1], f["close"][i + halten - 1]
    return dict(reihe=reihe, richtung=richtung, ein=f["zeit"][i], aus=f["zeit"][j], brutto_r=anteil / r_anteil,
                kosten_r=k / r_anteil, r=(anteil - k) / r_anteil, prozent=100 * anteil,
                weg_vor_atr=richtung * (einstieg / vor - 1) / atr, weg_vor=100 * richtung * (einstieg / vor - 1),
                ganz_atr=richtung * (bis / vor - 1) / atr)


def stundentrade(kurse: Kurse, reihe: str, zeit: pd.Timestamp, richtung: int, halten: int, art: str, regel: dict,
                 versatz: int = 0) -> dict | None:
    """Einstieg zur Eröffnung der ersten Stundenkerze, die mindestens 5 Minuten nach dem Post beginnt."""
    s, d = kurse.feld("stunde", reihe), kurse.feld("tag", reihe)
    if s is None or d is None:
        return None
    t = zeit.tz_convert("UTC").tz_localize(None).to_datetime64().astype("datetime64[ns]")
    i = int(np.searchsorted(s["zeit"], t + np.timedelta64(regel["post_minuten"], "m"), side="left"))
    if i == 0 or i >= len(s["zeit"]) or s["zeit"][i] - t > 5 * TAG:
        return None
    n = int(np.searchsorted(s["alle"], s["tag"][i])) + versatz
    if n < 0 or n + halten - 1 >= len(s["alle"]):
        return None
    if versatz:  # gleiche Stunde an einem anderen Handelstag
        stelle = i - int(np.searchsorted(s["tag"], s["tag"][i]))
        i = min(int(np.searchsorted(s["tag"], s["alle"][n])) + stelle, int(np.searchsorted(s["tag"], s["alle"][n], side="right")) - 1)
    ende = int(np.searchsorted(s["tag"], s["alle"][n + halten - 1], side="right")) - 1
    v = int(np.searchsorted(d["zeit"], s["alle"][n], side="left")) - 1
    if v < 20 or not d["atr"][v] > 0:
        return None
    r_anteil = regel["stop_atr"] * d["atr"][v]
    einstieg = s["open"][i]
    aus, j = fuehre(s, i, ende, richtung, einstieg, r_anteil)
    anteil = richtung * (aus / einstieg - 1)
    k = kosten(reihe, int((s["tag"][j] - s["tag"][i]) / TAG), art, regel)
    return dict(reihe=reihe, richtung=richtung, ein=s["zeit"][i], aus=s["zeit"][j], brutto_r=anteil / r_anteil,
                kosten_r=k / r_anteil, r=(anteil - k) / r_anteil, prozent=100 * anteil)


def leertrade(kurse: Kurse, reihe: str, tag: pd.Timestamp, halten: int, regel: dict) -> dict | None:
    """Aktie leerverkaufen, US500 im gleichen Wert kaufen, kein Stop. 1 R sind 10 % des Werts, wie beim Bot spaetmelder-short."""
    d, s = kurse.tag(reihe), kurse.tag("SPY")
    if d is None:
        return None
    i = int(d.index.searchsorted(tag, side="right"))
    if i < 21 or i >= len(d) or (d.index[i] - tag).days > 6:
        return None
    if not (d["roh"].iloc[i - 1] >= regel["leer"]["preis_ab"] and d["umsatz"].iloc[i - 1] >= regel["leer"]["umsatz_ab"]):
        return None
    j = min(i + halten - 1, len(d) - 1)
    if j - i < halten - 1 and d.index[-1] >= s.index[-3]:
        return None  # noch nicht fertig. Endet die Kursreihe früher, zählt der letzte Kurs (Übernahme oder Streichung)
    a = d["close"].iloc[j] / d["open"].iloc[i] - 1
    m = s["close"].asof(d.index[j]) / s["open"].asof(d.index[i]) - 1
    k = (regel["leer"]["spread"] + regel["leer"]["leihe_je_5_tage"] * (j - i + 1) / 5) / 100
    return dict(reihe=reihe, richtung=-1, ein=d.index[i].to_datetime64(), aus=d.index[j].to_datetime64(), brutto_r=(m - a) * 10,
                kosten_r=k * 10, r=(m - a - k) * 10, prozent=100 * (m - a))


def sprung_signal(kurse: Kurse, reihe: str, tag: pd.Timestamp, regel: dict) -> tuple[pd.Timestamp, int] | None:
    """Der erste Schluss, an dem die große Bewegung schon zu sehen war. Die Liste nennt den größeren der beiden Tage, das kann
    der erste sein, obwohl die Bewegung erst am zweiten groß genug war. Ein Einstieg nach dem ersten kennt dann die Zukunft."""
    d = kurse.tag(reihe)
    if d is None or tag not in d.index:
        return None
    r = np.log(d["close"]).diff()
    ueblich = r.rolling(60, min_periods=40).std().shift(2)
    zwei = np.log(d["close"]).diff(2)
    gross = (zwei.abs() >= regel["sprung"]["spannen"] * ueblich * 2**0.5) & (zwei.abs() >= np.log(1 + regel["sprung"]["prozent"] / 100))
    n = d.index.get_loc(tag)
    for j in (n, n + 1):
        if j < len(d) and gross.iloc[j]:
            return d.index[j], int(np.sign(zwei.iloc[j]))
    return None


# ---------------------------------------------------------------- Ereignisse laden

def lade_kennzeichen(ordner: pathlib.Path, name: str) -> pd.DataFrame:
    d = pd.read_csv(ordner / name)
    paar = d["markt"].map(reihe_von)
    d["art"] = np.where(d["markt"].str.startswith("$"), "firma", "markt")
    d = d[paar.notna()].copy()
    d["reihe"] = [p[0] for p in paar.dropna()]
    d["dreh"] = [p[1] for p in paar.dropna()]
    d["richtung"] = (np.sign(d["richtung"]) * d["dreh"]).astype(int)
    d = d[d["richtung"] != 0]
    einig = d.groupby(["pid", "reihe"])["richtung"].transform("nunique") == 1  # widersprüchliche Zeilen fallen weg
    d = d[einig].sort_values(["pid", "reihe", "staerke"], ascending=[True, True, False])
    return d.drop_duplicates(["pid", "reihe"])


def nacheinander(liste: list[dict]) -> list[dict]:
    """Je Markt nur eine Position zur Zeit, der frühere Einstieg zählt. Gleicher Einstieg mit Gegenrichtung fällt weg."""
    liste = sorted(liste, key=lambda t: (t["ein"], t["reihe"], -t.get("staerke", 0)))
    gegen = {}
    for t in liste:
        gegen.setdefault((t["reihe"], t["ein"]), set()).add(t["richtung"])
    frei, gut = {}, []
    for t in liste:
        if len(gegen[(t["reihe"], t["ein"])]) > 1 or (t["reihe"] in frei and t["ein"] <= frei[t["reihe"]]):
            continue
        frei[t["reihe"]] = t["aus"]
        gut.append(t)
    return gut


def boerse(reihe: str, art: str) -> bool:
    return art == "markt" and reihe not in KEINE_BOERSE and not reihe.endswith("-USD")


def passt(e: dict, t: dict) -> bool:
    """Filter, die nur am Kennzeichen hängen, nicht am Kurs."""
    if e["staerke"] < t["staerke_ab"] or (t["nur_sichere"] and e["sicher"] not in ("hoch", "mittel")):
        return False
    if t.get("klassen") and e["klasse"] not in t["klassen"]:
        return False
    if t.get("nur_kleine") and e["reihe"] in GROSS or t.get("nur_firmen") and e["art"] != "firma":
        return False
    return not t.get("nur_boerse_runter") or boerse(e["reihe"], e["art"]) and e["richtung"] < 0


def auswahl(ordner: pathlib.Path, kurse: Kurse, regel: dict) -> dict[str, list[tuple]]:
    """Welche Trades jeder Test macht: (Rechner, Argumente, Beschreibung). Kurse nach dem Einstieg spielen keine Rolle."""
    nachrichten = lade_kennzeichen(ordner, "kennzeichen_nachrichten.csv").to_dict("records")
    posts = lade_kennzeichen(ordner, "kennzeichen_posts.csv").to_dict("records")
    berichte = pd.read_csv(ordner / "berichte_leerverkaeufer.csv", keep_default_na=False).sort_values(["datum", "ticker"])
    bewegungen = pd.read_csv(ordner / "zuordnung.csv").merge(pd.read_csv(ordner / "bewegungen.csv"), on="id").to_dict("records")
    aus: dict[str, list[tuple]] = {}
    for name, t in regel["tests"].items():
        liste = aus[name] = []
        gegen = -1 if t["gegen"] else 1
        if t["quelle"] in ("nachrichten", "posts"):
            for e in nachrichten if t["quelle"] == "nachrichten" else posts:
                if not passt(e, t):
                    continue
                info = dict(klasse=e["klasse"], staerke=e["staerke"], news=e["news"], art=e["art"])
                if t["quelle"] == "posts":
                    liste.append((stundentrade, (e["reihe"], pd.Timestamp(e["zeit"]), gegen * e["richtung"], t["halten"], e["art"]), info))
                    continue
                tag = pd.Timestamp(e["tag"])
                if "weg_vor_ab_atr" in t:  # Bestätigung: Weg vom letzten Schluss vor der Nachricht bis zum Einstieg
                    probe = tagestrade(kurse, e["reihe"], tag, e["richtung"], t["halten"], e["art"], regel)
                    if probe is None or probe["weg_vor_atr"] < t["weg_vor_ab_atr"]:
                        continue
                liste.append((tagestrade, (e["reihe"], tag, gegen * e["richtung"], t["halten"], e["art"]), info))
        elif t["quelle"] == "leerverkaeufer":
            letzter: dict[str, pd.Timestamp] = {}
            for e in berichte.to_dict("records"):
                reihe, tag = e["ticker"].split("/")[-1].strip().replace(".", "-"), pd.Timestamp(e["datum"])
                if not reihe or e["herausgeber"].strip() in regel["leer"]["ohne"] or t.get("vorwurf") not in (None, e["vorwurf"]):
                    continue
                if reihe in letzter and (tag - letzter[reihe]).days < regel["leer"]["abstand_tage"]:
                    continue
                letzter[reihe] = tag
                liste.append((leertrade, (reihe, tag, t["halten"]), dict(klasse=e["vorwurf"], staerke=2, news=e["herausgeber"], art="firma")))
        else:
            for e in bewegungen:
                if e["klasse"] not in t["klassen"] or t["nur_sichere"] and e["sicherheit"] not in ("hoch", "mittel"):
                    continue
                if "=" in e["markt"] or e["markt"].startswith("^"):  # Terminkontrakte und Devisen mit Rollsprüngen und Datenfehlern
                    continue
                signal = sprung_signal(kurse, e["markt"], pd.Timestamp(e["tag"]), regel)
                if signal is None:
                    continue
                tag, richtung = signal[0], gegen * signal[1]
                liste.append((tagestrade, (e["markt"], tag, richtung, t["halten"], "markt"),
                              dict(klasse=e["klasse"], staerke=2, news=str(e["news"]), art="markt")))
    return aus


def einstiege(plan: dict[str, list[tuple]], kurse: Kurse, regel: dict, versatz: int = 0) -> dict[str, list[dict]]:
    """Alle Trades je Test. Bei versatz ungleich 0 bleiben Auswahl, Markt und Richtung, nur der Handelstag wandert."""
    aus = {}
    for name, liste in plan.items():
        trades = []
        for rechner, args, info in liste:
            if rechner is leertrade and versatz:
                break
            x = rechner(kurse, *args, regel) if rechner is leertrade else rechner(kurse, *args, regel, versatz)
            if x:
                trades.append(x | info)
        aus[name] = nacheinander(trades)
    return aus


# ---------------------------------------------------------------- Auswertung

def pf(r: np.ndarray) -> float:
    minus = -r[r < 0].sum()
    return float(r[r > 0].sum() / minus) if minus > 0 else float("inf")


def kennzahlen(trades: list[dict], euro: float) -> dict:
    if not trades:
        return dict(n=0)
    r = np.array([t["r"] for t in trades])
    k = np.array([t["kosten_r"] for t in trades])
    b = np.array([t["brutto_r"] for t in trades])
    ein = np.array([np.datetime64(t["ein"]) for t in trades])
    halb = np.argsort(ein, kind="stable")
    a, z = r[halb[: len(r) // 2]], r[halb[len(r) // 2:]]
    j26 = r[ein >= np.datetime64("2026-01-01")]
    summe = np.cumsum(r[halb])
    je_tag = pd.Series(r).groupby(ein.astype("datetime64[D]")).sum()
    return dict(n=len(r), tage=len(je_tag), pf=pf(r), pf_15=pf(b - 1.5 * k), euro=euro * r.sum(), euro_je=euro * r.mean(),
                treffer=100 * float((r > 0).mean()), kosten_euro_je=euro * k.mean(), bester=euro * r.max(),
                schlimmster=euro * r.min(), schlimmster_tag=euro * je_tag.min(), pf_h1=pf(a) if len(a) else None,
                pf_h2=pf(z), pf_2026=pf(j26) if len(j26) else None,
                tal=euro * float((np.maximum.accumulate(np.r_[0, summe])[1:] - summe).max()))


def gerundet(x):
    """Nur für die Anzeige. Verglichen wird immer der genaue Wert."""
    if isinstance(x, dict):
        return {k: gerundet(v) for k, v in x.items()}
    return round(float(x), 4 if abs(x) < 1 else 2) if isinstance(x, (float, np.floating)) else x


def p_zeichen(trades: list[dict], block: str, laeufe: int, saat: int) -> float:
    """Vorzeichen je Kalenderwoche (oder Monat bei langen Trades) des Einstiegs würfeln, einseitig."""
    w = pd.Series([t["r"] for t in trades]).groupby([pd.Timestamp(t["ein"]).to_period(block) for t in trades]).sum().to_numpy()
    rng = np.random.default_rng(saat)
    zufall = (rng.choice([-1.0, 1.0], size=(laeufe, len(w))) * w).sum(axis=1)
    return float((1 + (zufall >= w.sum() - 1e-12).sum()) / (laeufe + 1))


def fenster(trades: list[dict], von: str, bis: str) -> list[dict]:
    return [t for t in trades if pd.Timestamp(von) <= pd.Timestamp(t["ein"]) < pd.Timestamp(bis)]


def werte_aus(ordner: pathlib.Path, regel: dict, grund: int = 0) -> dict:
    kurse = Kurse(ordner)
    plan = auswahl(ordner, kurse, regel)
    alle = einstiege(plan, kurse, regel, grund)
    f = regel["fenster"]
    haupt = {n: fenster(t, f["von"], f["bis"]) for n, t in alle.items()}
    schuebe = [v for v in range(-regel["zufall"]["tage"], regel["zufall"]["tage"] + 1) if abs(v) >= regel["zufall"]["abstand"]]
    zufall: dict[str, list[float]] = {n: [] for n in alle}
    for v in schuebe:
        for n, t in einstiege(plan, kurse, regel, grund + v).items():
            x = fenster(t, f["von"], f["bis"])
            if len(x) >= 5:
                zufall[n].append(float(np.mean([e["r"] for e in x])))
    ergebnis, ps = {}, {}
    for n, t in haupt.items():
        k = kennzahlen(t, regel["euro_je_r"])
        if k["n"] >= 5:
            mittel = float(np.mean([e["r"] for e in t]))
            k["p_zeichen"] = p_zeichen(t, "W" if regel["tests"][n]["halten"] <= 5 else "M", regel["zufall"]["laeufe"], regel["zufall"]["saat"])
            k["p_schub"] = (1 + sum(z >= mittel for z in zufall[n])) / (1 + len(zufall[n])) if zufall[n] else None
            k["zufall_euro_je"] = regel["euro_je_r"] * float(np.mean(zufall[n])) if zufall[n] else None
            ps[n] = max(k["p_zeichen"], k["p_schub"] or 0)
        k["frueher"] = kennzahlen(fenster(alle[n], "2018-01-01", f["von"]), regel["euro_je_r"])
        k["nach_wissensstand"] = kennzahlen(fenster(alle[n], f["wissen_bis"], f["bis"]), regel["euro_je_r"])
        ergebnis[n] = k
    b = regel["bestanden"]
    urteil = holm(ps, b["alpha"], anzahl=len(regel["tests"]))
    for n, k in ergebnis.items():
        k["p_holm"] = urteil[n]["p_holm"] if n in urteil else None
        k["bestanden"] = bool(n in ps and k["n"] >= b["trades"] and k["pf"] >= b["pf"] and k["pf_15"] >= b["pf_15"]
                              and min(k["pf_h1"], k["pf_h2"], k["pf_2026"] or 0) > 1 and urteil[n]["bestanden"])
    return dict(tests=ergebnis, trades=alle)


def je_klasse(trades: list[dict], regel: dict) -> dict:
    """Auskunft für Kiron: je Art von Nachricht Zahl, Euro, Treffer und wie viel des Wegs vor dem Einstieg schon weg war."""
    aus = {}
    for klasse in sorted({t["klasse"] for t in trades}):
        t = [x for x in trades if x["klasse"] == klasse]
        k = kennzahlen(t, regel["euro_je_r"])
        if "weg_vor" in t[0]:
            ganz = np.array([x["ganz_atr"] for x in t])
            k |= dict(weg_vor=float(np.mean([x["weg_vor"] for x in t])), danach=float(np.mean([x["prozent"] for x in t])),
                      stark_richtig=100 * float((ganz >= 1).mean()), stark_falsch=100 * float((ganz <= -1).mean()),
                      nichts=100 * float((np.abs(ganz) < 1).mean()))
        aus[klasse] = k
    return aus


# ---------------------------------------------------------------- Siegel und Aufruf

def sha_datei(pfad: pathlib.Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def lade_regel(ordner: pathlib.Path | None, versiegelt: bool) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    regel = yaml.safe_load(text)
    if versiegelt and last_value(journal_lines(), KEY) != sha256_text(text):
        sys.exit("Die Regeldatei passt nicht zum Protokoll. Erst --festlegen und committen.")
    if ordner is not None:
        for name, soll in regel["dateien"].items():
            ist = sha_datei(ordner / name)
            if ist != soll:
                sys.exit(f"{name} passt nicht zur Regeldatei ({ist[:12]} statt {soll[:12]}).")
        for zeile in (ordner / "kurse_stand.txt").read_text().splitlines():  # jede Kursdatei mit ihrer Prüfsumme
            soll, name = zeile.split("  ")
            if sha_datei(ordner / name) != soll:
                sys.exit(f"Kursdatei {name} hat sich geändert.")
    return regel


def main(argv: list[str]) -> None:
    if argv == ["--festlegen"]:
        journal_add(f"{KEY}{sha256_text(VORAB.read_text(encoding='utf-8'))}")
        return
    befehl, ordner = argv[0], pathlib.Path(argv[1])
    if befehl == "probelauf":
        regel = lade_regel(None, False)
        x = werte_aus(ordner, regel, grund=int(argv[2]))
        for n, k in x["tests"].items():
            print(n, k["n"], k.get("p_zeichen"), k.get("p_schub"), k.get("p_holm"), k["bestanden"], k.get("kosten_euro_je"))
        return
    if befehl != "rechnen":
        sys.exit(__doc__)
    regel = lade_regel(ordner, True)
    x = werte_aus(ordner, regel)
    f = regel["fenster"]
    x["klassen"] = {n: je_klasse(fenster(x["trades"][n], f["von"], f["bis"]), regel) for n in regel["auskunft_je_klasse"]}
    spaet = regel | {"post_minuten": regel["post_minuten"] + 60}
    kurse = Kurse(ordner)
    x["posts_eine_stunde_spaeter"] = {n: kennzahlen(fenster(t, f["von"], f["bis"]), regel["euro_je_r"])
                                      for n, t in einstiege({n: p for n, p in auswahl(ordner, kurse, spaet).items()
                                                             if regel["tests"][n]["quelle"] == "posts"}, kurse, spaet).items()}
    x["klassen_frueher"] = {n: je_klasse(fenster(x["trades"][n], "2018-01-01", f["von"]), regel) for n in regel["auskunft_je_klasse"]}
    trades = pd.concat([pd.DataFrame(t).assign(test=n) for n, t in x["trades"].items() if t])
    trades.to_csv(ordner / "ergebnis_trades.csv", index=False)
    aus = {k: gerundet(x[k]) for k in ("tests", "klassen", "klassen_frueher", "posts_eine_stunde_spaeter")}
    (ordner / "ergebnis.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1, default=str))
    print(json.dumps(aus["tests"], ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
