"""Gold-Aufpasser: prüft bei jedem neuen Trade der vier Gold-Bots, ob sich Gold gerade bewegt und Gold-Trades sich gerade lohnen. NUR PAPIER.

Kirons Auftrag vom 25.12.2026 19:14 UTC: "versuche dann einfach 'n Aufpasser einzurichten, 'nen richtig guten, der verschiedene Strategien
auch überprüft [...] um halt den Goldmarkt zu checken, ob der jetzt grade er sich bewegt in eine Richtung oder halt nicht, sodass du dann das
mehr oder weniger so gut wie möglich ausgrenzen kannst."

Er sendet keine Order, hat kein Konto, und kein Bot liest, was er schreibt. Er bewertet jeden neuen Trade von Groß-Box, Gold-Bot C/B,
Gold-Zonen und Gold 4-Std.-Ausbruch kurz nach dem Einstieg, also bevor das Ergebnis feststeht, und zählt danach in Euro mit, was der Gold-Teil
mit halbem Einsatz bei Warnung gebracht hätte. Regeln: suche/VORAB_gold_aufpasser.yaml (versiegelt).

Woraus er sein Urteil bildet:
- Die 22 Lagen der Gold-Karte. Sie stehen schon in journal/gold-karte/log.jsonl und werden hier nicht noch einmal gerechnet.
- Dazu fünf Zustände von Gold in diesem Moment: Richtung über 5 Tage und über 24 Stunden (Weg geteilt durch die Summe aller Stundenschritte),
  Mitlauf (lohnte es sich zuletzt, alle vier Stunden in Richtung der letzten vier Stunden zu gehen), Gold-VIX gegen die echte Schwankung und
  das Ergebnis der Gold-Bots in den letzten sieben Tagen.
- Jeden Sonntag um 22 Uhr UTC lernt er neu aus allen Trades, die davor geschlossen waren. Erwartet er weniger als 0 R, warnt er.

Rückblick und laufendes Programm benutzen dieselben Funktionen. Netz nur in main (Stundenkerzen von Capital.com, Gold-VIX von Cboe)."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from suche import gold_karte as gk

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / "journal"
VORAB = ROOT / "suche" / "VORAB_gold_aufpasser.yaml"
BOT_ID = "gold-aufpasser"
ZUSTAND = ("Richtung 5 Tage", "Richtung 24 Std.", "Mitlauf", "Gold-VIX", "Papier")
LAGEN = (*gk.MERKMALE, *ZUSTAND)
CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/GVZ_History.csv"
STUNDEN_5_TAGE, STUNDEN_24, SCHRITTE_MITLAUF = 115, 23, 60           # ein Goldtag hat 23 Stunden
REIHE, REIHE_MIN = 250, 100                                         # Tageswerte, mit denen verglichen wird
VIX_REIHE, VIX_MIN = 500, 150


# --------------------------------------------------------------------------------------------------------------------
# Messen (ohne Netz)

def goldtag(t):
    return (t + gk.VERSATZ["GOLD"]).floor("D")


def messen(stunden: pd.DataFrame) -> pd.DataFrame:
    """Nach jeder fertigen Stundenkerze (Index: ihr Anfang): e5 und e1 (Weg geteilt durch die Summe aller Stundenschritte über 5 Tage und 24
    Stunden, 1 heißt geradeaus, 0 heißt hin und her) und lauf (Mitlaufen über 60 Vier-Stunden-Schritte in mittleren Tagesspannen)."""
    c = stunden.close
    schritt = c.diff().abs()
    out = pd.DataFrame(index=stunden.index)
    for name, n in (("e5", STUNDEN_5_TAGE), ("e1", STUNDEN_24)):
        out[name] = (c - c.shift(n)).abs() / schritt.rolling(n).sum()
    g = gk.tage(stunden, mindestens=9)
    spanne = (g.h - g.l).rolling(20, min_periods=10).mean().shift(1)                       # nur fertige Tage
    vier = c.groupby((c.index + gk.VERSATZ["GOLD"]).floor("4h")).last().diff()
    lauf = (np.sign(vier.shift(1)) * vier / spanne.reindex(vier.index.floor("D"), method="ffill").to_numpy()).rolling(SCHRITTE_MITLAUF).sum()
    block = (stunden.index + gk.VERSATZ["GOLD"]).floor("4h")
    fertig = lauf.shift(1).reindex(block).to_numpy()                                       # der laufende Block zählt noch nicht
    letzte = (stunden.index + gk.VERSATZ["GOLD"] + gk.STUNDE).floor("4h") > block          # letzte Stunde des Blocks: er ist fertig
    out["lauf"] = np.where(letzte, lauf.reindex(block).to_numpy(), fertig)
    out["weg5"] = c - c.shift(STUNDEN_5_TAGE)
    spanne24 = stunden.high.rolling(STUNDEN_24).max() - stunden.low.rolling(STUNDEN_24).min()
    out["bewegung"] = spanne24 / spanne.reindex(goldtag(stunden.index), method="ffill").to_numpy()
    return out


def je_tag(stunden: pd.DataFrame, mess: pd.DataFrame) -> pd.DataFrame:
    """Der letzte Stand jedes Goldtags (e5, e1, lauf) und seine Rendite. Damit wird später verglichen. Kein voller Tag, kein Eintrag."""
    g = gk.tage(stunden, mindestens=9)
    return mess[["e5", "e1", "lauf"]].groupby(goldtag(mess.index)).last().reindex(g.index).assign(rendite=np.log(g.c).diff())


def drittel(x: float, reihe) -> str:
    r = np.asarray(reihe, float)
    r = r[np.isfinite(r)][-REIHE:]
    if len(r) < REIHE_MIN or not np.isfinite(x):
        return "-"
    return "tief" if x <= np.quantile(r, 1 / 3) else "hoch" if x >= np.quantile(r, 2 / 3) else "mittel"


def vix_abstand(vix: pd.Series, tage: pd.DataFrame) -> pd.Series:
    """Rang des Abstands zwischen Gold-VIX und der echten Schwankung der letzten 20 Tage, je Tag, über 500 Tage. Der Gold-VIX ist der vom Tag
    davor, denn Cboe veröffentlicht ihn erst nach Börsenschluss."""
    echt = tage.rendite.rolling(20).std() * np.sqrt(252) * 100
    v = vix.reindex(vix.index.union(echt.index)).ffill(limit=5).reindex(echt.index).shift(1)
    return (np.log(v) - np.log(echt)).dropna().rolling(VIX_REIHE, min_periods=VIX_MIN).rank(pct=True)


def zustand(ein: pd.Timestamp, mess: pd.DataFrame, tage: pd.DataFrame, vix: pd.Series, buch: list[dict]) -> dict:
    """Die fünf Zustände beim Einstieg `ein`. mess: messen(), tage: je_tag() aller Goldtage, vix: vix_abstand(). Nur, was davor feststand:
    die letzte fertige Stundenkerze, Tageswerte bis zum Vortag, der Gold-VIX vom Tag davor und Trades mit Schluss davor."""
    i = int(mess.index.searchsorted(ein - gk.STUNDE, side="right")) - 1                    # Kerze, deren Ende nicht nach dem Einstieg liegt
    heute = goldtag(ein)
    if i < 0 or ein - mess.index[i] > pd.Timedelta(days=5):
        raise ValueError("keine Stundenkerze vor dem Einstieg")
    m, vor = mess.iloc[i], tage[tage.index < heute]
    v = vix[vix.index < heute]
    rang = float(v.iloc[-1]) if len(v) and heute - v.index[-1] <= pd.Timedelta(days=6) else np.nan
    p = [x["r"] for x in buch if x["aus"] is not None and x["r"] is not None and ein - pd.Timedelta(days=7) < x["aus"] <= ein]
    return {"Richtung 5 Tage": drittel(m.e5, vor.e5), "Richtung 24 Std.": drittel(m.e1, vor.e1), "Mitlauf": drittel(m.lauf, vor.lauf),
            "Gold-VIX": "-" if not np.isfinite(rang) else "tief" if rang <= 1 / 3 else "hoch" if rang > 2 / 3 else "mittel",
            "Papier": "-" if not p else "minus" if sum(p) < 0 else "plus"}


def jetzt_text(mess: pd.DataFrame, tage: pd.DataFrame, bewegung_still: float) -> str:
    """Der Zustand in einem Satz, nur zur Anzeige."""
    m = mess.iloc[-1]
    hin = drittel(m.e5, tage[tage.index < goldtag(mess.index[-1])].e5)
    if hin == "-" or not np.isfinite(m.bewegung):
        return "zu wenig Kerzen"
    wohin = "läuft seit fünf Tagen aufwärts" if m.weg5 > 0 else "läuft seit fünf Tagen abwärts"
    wohin = {"tief": "geht seit fünf Tagen nur hin und her", "mittel": f"{wohin}, aber nicht klar"}.get(hin, wohin)
    return f"Gold {wohin}, die letzten 24 Stunden waren {'still' if m.bewegung < bewegung_still else 'bewegt'}"


# --------------------------------------------------------------------------------------------------------------------
# Lernen (ohne Netz). Dieselbe Rechnung wie gold_karte.lernen, hier mit 27 Lagen. Eine eigene Fassung, damit das Siegel auch dann noch
# passt, wenn die Gold-Karte später einmal anders lernt.

def lernwoche(t: pd.Timestamp) -> pd.Timestamp:
    """Der letzte Sonntag 22 Uhr UTC, der nicht nach `t` liegt."""
    x = t + pd.Timedelta(hours=2)
    return x.floor("D") - pd.Timedelta(days=x.weekday()) - pd.Timedelta(hours=2)


def lernen(t: pd.DataFrame, stichtag: pd.Timestamp, z: dict) -> dict:
    t = t[(t.aus < stichtag) & t.r.notna()].reset_index(drop=True)
    y = t.r.clip(*(float(x) for x in z["r_grenzen"]))
    streuung = y.groupby(t.bot).std()
    bots = sorted(streuung.index)
    X = pd.get_dummies(t[list(LAGEN)].astype(str), prefix_sep="=").astype(float)
    B = np.column_stack([(t.bot == b).to_numpy(float) for b in bots])
    A = np.hstack([X.to_numpy()] + [X.to_numpy() * B[:, [i]] for i in range(len(bots))] + [B])
    n = X.shape[1]
    zug = np.r_[np.full(n, float(z["zug_alle"])), np.full(n * len(bots), float(z["zug_bot"])), np.full(len(bots), float(z["zug_grund"]))]
    w = 0.5 ** ((stichtag - t.ein).dt.days.to_numpy() / float(z["halbwert_tage"]))
    k = np.linalg.solve((A * w[:, None]).T @ A + np.diag(zug), (A * w[:, None]).T @ (y / t.bot.map(streuung)).to_numpy())
    namen = list(X.columns)
    return {"stichtag": str(stichtag), "trades": len(t), "streuung": {b: float(streuung[b]) for b in bots}, "alle": dict(zip(namen, k[:n])),
            "grund": dict(zip(bots, k[-len(bots):])), "bot": {b: dict(zip(namen, k[n * (i + 1):n * (i + 2)])) for i, b in enumerate(bots)}}


def beitraege(karte: dict, bot: str, lage: dict) -> dict[str, float]:
    s = karte["streuung"][bot]
    return {m: float(s * (karte["alle"].get(f"{m}={lage[m]}", 0.0) + karte["bot"][bot].get(f"{m}={lage[m]}", 0.0))) for m in LAGEN}


def erwartung(karte: dict, bot: str, lage: dict) -> float:
    return float(sum(beitraege(karte, bot, lage).values()) + karte["streuung"][bot] * karte["grund"][bot])


# --------------------------------------------------------------------------------------------------------------------
# Mitzählen (ohne Netz)

def _tief(x) -> float:
    k = np.cumsum(np.r_[0.0, np.asarray(x, float)])
    return float((np.maximum.accumulate(k) - k).max())


def bilanz(urteile: list[dict], buch: list[dict], eur_je_r: float) -> dict:
    """Was die vier Gold-Bots seit dem Start gebracht haben, mit vollem Einsatz, mit halbem bei Warnung, ganz ohne die gewarnten Trades und mit
    einem festen Einsatz mit gleichem Durchschnitt wie "halb". Der letzte Vergleich ist der faire, denn weniger Gold senkt immer den Rückgang."""
    zu = {x["deal"]: x for x in buch if x["r"] is not None and x["aus"] is not None}
    w = sorted(((zu[u["deal"]]["aus"], u["deal"], bool(u["warnung"]), eur_je_r * float(zu[u["deal"]]["r"])) for u in urteile if u["deal"] in zu))
    warn, eur = np.array([x[2] for x in w], bool), np.array([x[3] for x in w], float)
    halb = np.where(warn, 0.5, 1.0)
    fest = float(halb.mean()) if len(w) else 1.0
    reihe = {"voll": eur, "halb_bei_warnung": eur * halb, "aus_bei_warnung": eur * ~warn, "fest_gleicher_durchschnitt": eur * fest}
    je = lambda x: {"trades": len(x), "summe_eur": round(float(x.sum()), 2), "je_trade_eur": round(float(x.mean()), 2) if len(x) else None}  # noqa: E731
    return {"trades": len(w), "erlaubt": je(eur[~warn]), "gewarnt": je(eur[warn]), "fester_einsatz": round(fest, 3),
            "summe_eur": {n: round(float(x.sum()), 2) for n, x in reihe.items()}, "tiefster_rueckgang_eur": {n: round(_tief(x), 2) for n, x in reihe.items()},
            "vorteil_halb_eur": round(float((eur * halb).sum() - eur.sum()), 2)}


def blick_faellig(b: dict, jetzt: pd.Timestamp, blicke: list[dict], schon: int) -> dict | None:
    """Der nächste Prüfblick, sobald sein Datum und die Zahl gewarnter Trades erreicht sind."""
    if schon >= len(blicke):
        return None
    x = blicke[schon]
    return x if jetzt >= pd.Timestamp(x["ab"]) and b["gewarnt"]["trades"] >= int(x["gewarnt"]) and b["erlaubt"]["trades"] >= int(x["gewarnt"]) else None


def urteil(urteile: list[dict], buch: list[dict], eur_je_r: float, p_grenze: float, zuege: int = 10000) -> dict:
    """Ein Prüfblick: Bringen erlaubte Trades mehr als gewarnte? Zufall sind je Bot im Kreis verschobene Warnungen."""
    zu = {x["deal"]: x for x in buch if x["r"] is not None and x["aus"] is not None}
    t = pd.DataFrame([{"bot": u["bot"], "ein": u["ein"], "w": bool(u["warnung"]), "r": float(zu[u["deal"]]["r"])} for u in urteile if u["deal"] in zu])
    t = t.sort_values(["bot", "ein"], ignore_index=True)
    r, w, rng = t.r.to_numpy(), t.w.to_numpy(), np.random.default_rng(20261225)
    abstand = lambda m: r[~m].mean() - r[m].mean()                                          # noqa: E731
    echt, gruppen, n = abstand(w), [g.index.to_numpy() for _, g in t.groupby("bot")], 0
    for _ in range(zuege):
        m = w.copy()
        for g in gruppen:
            m[g] = np.roll(w[g], rng.integers(len(g)))
        n += abstand(m) >= echt - 1e-12
    p, b = (n + 1) / (zuege + 1), bilanz(urteile, buch, eur_je_r)
    s, d = b["summe_eur"], b["tiefster_rueckgang_eur"]
    besser = s["halb_bei_warnung"] > s["fest_gleicher_durchschnitt"] and d["halb_bei_warnung"] <= d["fest_gleicher_durchschnitt"]
    return {"erlaubt_minus_gewarnt_r": round(float(echt), 3), "p": round(p, 4), "besser_als_fest": bool(besser), "bestanden": bool(p <= p_grenze and besser),
            **b}


# --------------------------------------------------------------------------------------------------------------------
# Der laufende Teil

def lade_regel(pfad: Path = VORAB) -> dict:
    import yaml
    return yaml.safe_load(pfad.read_text(encoding="utf-8"))["gold_aufpasser"]


def versiegelt(pfad: Path = VORAB) -> bool:
    from suche.runde1 import journal_lines, last_value, sha256_text
    return pfad.exists() and last_value(journal_lines(), f"{pfad.stem} sha256 ") == sha256_text(pfad.read_text(encoding="utf-8"))


def vix_holen(get=None) -> pd.Series:
    if get is None:
        import requests
        get = requests.get
    r = get(CBOE, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    s = pd.Series(pd.to_numeric(df["GVZ"], errors="coerce").to_numpy(float), index=pd.to_datetime(df["DATE"], format="%m/%d/%Y")).dropna()
    return s[~s.index.duplicated(keep="last")].sort_index()


def stundenkerzen(client, jetzt: datetime) -> pd.DataFrame:
    from gold.bot.rules import bars_from_prices
    k, _ = bars_from_prices(client.prices("GOLD", "HOUR", 1000), jetzt, "60min")
    if len(k) < STUNDEN_5_TAGE + 1:
        raise ValueError(f"nur {len(k)} Stundenkerzen")
    return k


class Aufpasser:
    """Ein Lauf. `st` ist der Stand vom letzten Lauf, `kerzen` und `vix` holen erst dann etwas aus dem Netz, wenn ein Trade da ist oder ein neuer
    Vier-Stunden-Block begonnen hat."""

    def __init__(self, st: dict, jetzt: datetime, regel: dict, siegel: bool, kerzen, vix, jdir: Path = J):
        self.st, self.regel, self.siegel, self.kerzen, self.vix, self.jdir = st, regel, siegel, kerzen, vix, jdir
        self.jetzt = pd.Timestamp(jetzt).tz_convert("UTC").tz_localize(None) if pd.Timestamp(jetzt).tzinfo else pd.Timestamp(jetzt)
        self.stamp = self.jetzt.floor("s").isoformat()
        self.log: list[dict] = []
        self.urteile = [z for z in gk._zeilen(jdir / BOT_ID / "log.jsonl") if z.get("event") == "Urteil"]

    def ev(self, event: str, **kw) -> dict:
        z = {"time": self.stamp, "event": event, **kw}
        self.log.append(z)
        return z

    def saat(self, name: str) -> pd.DataFrame:
        d = self.regel["dateien"][name]
        return gk.saat(d["pfad"], d["sha256"])

    def tage(self, stunden: pd.DataFrame, mess: pd.DataFrame) -> pd.DataFrame:
        """Die Tageswerte: feste Tabelle, dann die gemerkten, dann die aus den Kerzen von heute. Fertige Tage merkt sich der Aufpasser, denn die
        Stundenkerzen reichen nur rund 40 Tage zurück."""
        alt = self.saat("tage").set_index("tag").astype(float)
        merk = self.st.setdefault("tageswerte", {})
        g = pd.DataFrame.from_dict(merk, orient="index", columns=list(alt.columns), dtype=float)
        g.index = pd.to_datetime(g.index)
        neu = je_tag(stunden, mess)
        neu = neu[(neu.index > goldtag(stunden.index[0])) & (neu.index < goldtag(self.jetzt))]
        for t, x in neu[list(alt.columns)].iterrows():
            if t > alt.index[-1] and np.isfinite(x.to_numpy(float)).all():
                merk[t.strftime("%Y-%m-%d")] = [round(float(y), 6) for y in x]
        for t in sorted(merk)[:-(VIX_REIHE + 100)]:
            del merk[t]
        alles = pd.concat([alt, g, neu[list(alt.columns)].dropna()])
        return alles[~alles.index.duplicated(keep="first")].sort_index()

    def tabelle(self, buch: list[dict], lagen: dict[str, dict]) -> pd.DataFrame:
        """Woraus gelernt wird: die feste Tabelle und jeder seither bewertete Trade, der zu ist."""
        zu = {x["deal"]: x for x in buch if x["r"] is not None and x["aus"] is not None}
        neu = [{**{m: lagen[u["deal"]][m] for m in gk.MERKMALE}, **{m: u[m] for m in ZUSTAND}, "bot": u["bot"], "ein": pd.Timestamp(u["ein"]),
                "aus": zu[u["deal"]]["aus"], "r": zu[u["deal"]]["r"]} for u in self.urteile if u["deal"] in zu and u["deal"] in lagen]
        s = self.saat("trades")
        return pd.concat([s, pd.DataFrame(neu)[list(s.columns)]], ignore_index=True) if neu else s

    def lauf(self) -> "Aufpasser":
        if not self.siegel:
            self.st["status"] = "Regeln nicht versiegelt, keine Bewertung"
            return self
        self.st.setdefault("start", self.stamp)
        ab = pd.Timestamp(self.st["start"])
        try:
            buch = gk.buch_lesen(self.jdir)
            lagen = {z["deal"]: z for z in gk._zeilen(self.jdir / gk.BOT_ID / "log.jsonl") if z.get("event") == "Karte" and "Uhr" in z}
        except Exception as err:                # noqa: BLE001 - ein halbes Journal, der nächste Lauf liest es wieder
            self.st["status"] = f"Journal nicht lesbar: {type(err).__name__}"
            return self
        fertig = {u["deal"] for u in self.urteile}
        frist = pd.Timedelta(hours=float(self.regel["frist_stunden"]))
        neu = [x for x in buch if x["deal"] in lagen and x["deal"] not in fertig and x["ein"] >= ab.floor("5min") and self.jetzt - x["ein"] <= frist]
        block = str((self.jetzt + gk.VERSATZ["GOLD"]).floor("4h") - gk.VERSATZ["GOLD"])
        stunde = str(self.jetzt.floor("h"))
        if neu or (self.st.get("block") != block and self.st.get("versuch") != stunde):
            self.st["versuch"] = stunde
            try:
                self.bewerten(neu, buch, lagen)
                self.st["block"] = block
                self.st.pop("fehler", None)
            except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder, nach der Frist zählt der Trade nicht mit
                self.st["fehler"] = f"{type(err).__name__}: {str(err)[:160]}"
        b = bilanz(self.urteile, buch, float(self.regel["eur_je_r"]))
        self.st["bilanz"] = b
        faellig = blick_faellig(b, self.jetzt, self.regel["urteil"]["blicke"], len(self.st.setdefault("blicke", [])))
        if faellig:
            u = urteil(self.urteile, buch, float(self.regel["eur_je_r"]), float(faellig["p"]))
            self.st["blicke"].append({"zeit": self.stamp, "blick": faellig, **u})
            self.ev("Prüfblick", **self.st["blicke"][-1])
        self.st["status"] = status(self.st)
        return self

    def bewerten(self, neu: list[dict], buch: list[dict], lagen: dict[str, dict]) -> None:
        stunden = self.kerzen()
        mess = messen(stunden)
        tage = self.tage(stunden, mess)
        self.st["jetzt"] = {"text": jetzt_text(mess, tage, float(self.regel["bewegung_still_unter"])), "stand": str(mess.index[-1] + gk.STUNDE)}
        if not neu:
            return
        try:
            vix = vix_abstand(self.vix(), tage)
        except Exception as err:                # noqa: BLE001 - ohne Gold-VIX fehlt nur einer von 27 Punkten
            self.ev("Gold-VIX fehlt", fehler=f"{type(err).__name__}: {str(err)[:160]}")
            vix = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
        alles, karten = self.tabelle(buch, lagen), {}
        for x in neu:
            try:
                f = {**{m: lagen[x["deal"]][m] for m in gk.MERKMALE}, **zustand(x["ein"], mess, tage, vix, buch)}
            except ValueError as err:
                self.st["fehler"] = str(err)
                continue
            w = lernwoche(x["ein"])
            if w not in karten:
                karten[w] = lernen(alles, w, self.regel["lernen"])
            e, b = erwartung(karten[w], x["bot"], f), beitraege(karten[w], x["bot"], f)
            u = self.ev("Urteil", deal=x["deal"], bot=x["bot"], ein=str(x["ein"]), d=x["d"], **{m: f[m] for m in ZUSTAND}, erwartet=round(e, 4),
                        warnung=bool(e < float(self.regel["warnung_unter_r"])), gelernt=karten[w]["stichtag"], aus_trades=karten[w]["trades"],
                        gruende={f"{m}: {f[m]}": round(b[m], 3) for m in sorted(b, key=lambda m: -abs(b[m]))[:3]})
            self.urteile.append(u)


def status(st: dict) -> str:
    b, j = st["bilanz"], (st.get("jetzt") or {}).get("text", "noch kein Kurs gelesen")
    v = b["vorteil_halb_eur"]
    zahl = f"{b['trades']} fertige Trades, {b['gewarnt']['trades']} davon gewarnt, halber Einsatz bei Warnung hätte {v:+.2f} € gebracht" if b["trades"] else \
        "noch kein bewerteter Trade fertig"
    return f"{j}. {zahl}. Nur Papier" + (f". Zuletzt nicht lesbar: {st['fehler']}" if st.get("fehler") else "")


def schreiben(a: Aufpasser) -> bool:
    """Schreibt nur journal/gold-aufpasser/. Hat sich nichts geändert, schreibt der Lauf nichts."""
    ordner = a.jdir / BOT_ID
    pfad = ordner / "stand.json"
    alt = gk._json(pfad)
    egal = ("stand", "versuch")
    if not a.log and {k: v for k, v in alt.items() if k not in egal} == {k: v for k, v in json.loads(json.dumps(a.st, default=str)).items() if k not in egal}:
        return False
    a.st["stand"] = a.stamp
    ordner.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(a.st, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    if a.log:
        with open(ordner / "log.jsonl", "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(z, ensure_ascii=False, default=str) + "\n" for z in a.log)
    return True


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, nichts schreiben")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten, Gold-Aufpasser übersprungen")
        return 0
    jetzt, client = datetime.now(timezone.utc), None

    def kerzen():
        nonlocal client
        client = CapitalClient(*creds, environment="demo")
        client.login()
        return stundenkerzen(client, jetzt)

    try:
        a = Aufpasser(gk._json(J / BOT_ID / "stand.json"), jetzt, lade_regel(), versiegelt(), kerzen, vix_holen).lauf()
    finally:
        if client is not None:
            with contextlib.suppress(Exception):
                client.logout()
    print(json.dumps({"aufpasser": a.st.get("status"), "ereignisse": a.log}, ensure_ascii=False, default=str))
    if not args.dry_run:
        schreiben(a)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
