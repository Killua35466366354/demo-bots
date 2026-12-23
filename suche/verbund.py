"""Verbund-Bot: wie viel Einsatz bekommt eine Kopie? (Regeln in suche/VORAB_verbund_bot.yaml, nur Demo, nie echtes Geld.)

Kiron am 23.12.2026, 22:44 UTC: "wie so einen riesen Strategien und Trading-Monster [...] was da alle möglichen Strategien dann
applied und auch schon irgendwie logisch verbunden hat". Der Bot erfindet kein Signal. Er ist der vierte Kopierer in
suche/buendel_bot.py. Dieses Modul rechnet nur seinen Einsatz je Trade. Es sendet nie eine Order.

Einsatz = Grundeinsatz (1 % vom gedachten Kontostand, halb nach einem tiefen Rückgang) mal Faktor. Der Faktor hat fünf Teile:

- zeit: der Zeitplan. Aus alten Trades gelernt, wann ein Bot gut läuft (Uhrzeit, Wochentag, Trend oder seitwärts, ruhig oder
  unruhig, Tag vor Fed, Inflation und Arbeitsmarkt). 0 heißt Pause, sonst 0,5 bis 1,5. Die Zahlen stehen fest in der Regeldatei.
- einspringen: Pausieren andere Bots, geht ihr Einsatz auf die übrigen über.
- verstaerken: Sind andere Strategien derselben Gruppe in derselben Richtung offen, bekommt der Trade mehr. Dieselbe Wette zählt einmal.
- gegen: Ein Trade gegen das offene Risiko seiner Gruppe wird nie verkleinert und zählt nicht gegen die Grenze der Gruppe.
- welt: Der Weltcheck verschiebt um höchstens ein Viertel, nur in der Probezeit und nur mit einer gerade gültigen Zeile.

Danach kommen die Grenzen (Faktor, Risiko je Gruppe, Risiko zusammen, Margin). Fehlt eine Angabe (Tageskerzen, Weltcheck), rechnet
der Bot ohne sie weiter. Jede Kopie merkt sich alle Teile, damit man danach das Ergebnis mit und ohne jeden Teil sieht (`ohne_teil`).
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
BOT_ID = "verbund"
TERMINE = ROOT / "gold" / "v2" / "termine.yaml"
WELT_DATEI = ROOT / ".welt" / "verbund.json"       # legt der Workflow aus einem eigenen Zweig hierher, nie im Journal
WELT_MAX_BYTES = 50_000
WELT_MAX_DAUER = pd.Timedelta(hours=72)            # länger gilt keine Zeile. Freitagnacht reicht bis Montag 9 Uhr, 60 Stunden
TAG = pd.Timedelta(days=1)
KERZEN = 400                                       # Tageskerzen je Markt, Sonntage zählen dabei mit
TEILE = ("zeit", "einspringen", "verstaerken", "gegen", "welt")
AUFSTIEG = {"status": "messung", "text": "Übungs-Bot, der andere Bots kopiert. Er steigt nie von selbst zu echtem Geld auf"}
STUFEN = {"tageszeit": ("nacht", "vormittag", "nachmittag", "abend"), "wochentag": ("mo", "di", "mi", "do", "fr", "wochenende"),
          "marktlage": ("trend", "seitwaerts"), "unruhe": ("normal", "unruhig"), "termin": ("tag_davor", "sonst")}


# --------------------------------------------------------------------------------------------------------------------
# Merkmale eines Einstiegs (wie im Zeitplan der Rechnung vom 23.12.2026, gezielt.py)

@lru_cache(maxsize=1)
def termine() -> tuple[pd.Timestamp, ...]:
    """Fed, Inflation und Arbeitsmarkt in UTC aus gold/v2/termine.yaml."""
    k = yaml.safe_load(TERMINE.read_text(encoding="utf-8"))
    return tuple(sorted(pd.Timestamp(f"{t} {k[a]['uhrzeit']}", tz=k["zeitzone"]).tz_convert("UTC").tz_localize(None)
                        for a in ("fomc", "cpi", "nfp") for t in k[a]["tage"]))


def merkmale_zeit(t: pd.Timestamp, stunden: float = 24) -> dict:
    """Tageszeit und Wochentag nach Berliner Uhr und ob in den nächsten 24 Stunden ein großer US-Termin kommt. t in UTC."""
    b = t.tz_localize("UTC").tz_convert("Europe/Berlin")
    tz = "nacht" if b.hour < 8 else "vormittag" if b.hour < 14 else "nachmittag" if b.hour < 18 else "abend"
    wt = "wochenende" if b.weekday() >= 5 else ("mo", "di", "mi", "do", "fr")[b.weekday()]
    bald = any(pd.Timedelta(0) <= z - t <= pd.Timedelta(hours=stunden) for z in termine())
    return {"tageszeit": tz, "wochentag": wt, "termin": "tag_davor" if bald else "sonst"}


def lage(prices: list[dict], t: pd.Timestamp, z: dict) -> dict:
    """Marktlage und Unruhe aus den Tageskerzen des Brokers, die zur Zeit t schon fertig sind.

    marktlage: Weg der letzten 20 Tage geteilt durch die Summe der Tagesbewegungen, ab 0,30 "trend". unruhe: mittlere Tagesspanne der
    letzten 10 Tage geteilt durch die Mitte der 250 Tage davor, über 1,25 "unruhig". Die kurze Kerze am Sonntag gehört zum Montag. Ist
    die letzte Kerze älter als 6 Tage oder fehlen Tage, bleibt der Wert leer."""
    zeilen = []
    for p in prices or []:
        h, tief, c = ((p.get(k) or {}).get("bid") for k in ("highPrice", "lowPrice", "closePrice"))
        if None in (h, tief, c) or not p.get("snapshotTimeUTC"):
            continue
        s = pd.Timestamp(p["snapshotTimeUTC"])
        s = s.tz_convert("UTC").tz_localize(None) if s.tzinfo else s
        if s + TAG > t:
            continue                                        # der laufende Tag zählt nicht
        tag = (s + pd.Timedelta(hours=3)).normalize()       # beginnt eine Kerze um 22 Uhr UTC, gehört sie zum nächsten Tag
        zeilen.append((tag, s + TAG, float(h), float(tief), float(c)))
    leer = {"marktlage": None, "unruhe": None, "bis": None}
    if not zeilen:
        return leer
    d = pd.DataFrame(zeilen, columns=["tag", "ende", "h", "l", "c"]).sort_values("ende").drop_duplicates("ende", keep="last")
    wt = d.tag.dt.weekday
    d["voll"] = wt < 5
    d["tag"] = d.tag + pd.to_timedelta(np.where(wt == 5, 2, np.where(wt == 6, 1, 0)), unit="D")
    g = d.groupby("tag").agg(ende=("ende", "last"), h=("h", "max"), l=("l", "min"), c=("c", "last"), voll=("voll", "any"))
    g = g[g.voll]                                           # nur die Sonntagskerze reicht nicht für einen Montag
    if g.empty or t - g.ende.iloc[-1] > pd.Timedelta(days=float(z["stand_hoechstens_tage"])):
        return leer
    n, c = int(z["effizienz_tage"]), g.c.to_numpy(float)
    aus = {**leer, "bis": g.ende.iloc[-1].strftime("%Y-%m-%dT%H:%M")}
    if len(c) > n:
        weg = np.abs(np.diff(c[-n - 1:])).sum()
        if weg > 0:
            aus["marktlage"] = "trend" if abs(c[-1] - c[-n - 1]) / weg >= float(z["trend_ab"]) else "seitwaerts"
    k, vor = int(z["unruhe_tage"]), int(z["unruhe_vergleich"])
    spanne = ((g.h - g.l) / g.c).to_numpy(float)
    davor = spanne[:-k][-vor:]
    if len(spanne) > k and len(davor) >= int(z["unruhe_mindestens"]):
        mitte = float(np.median(davor))
        if mitte > 0:
            aus["unruhe"] = "unruhig" if spanne[-k:].mean() / mitte > float(z["unruhig_ab"]) else "normal"
    return aus


# --------------------------------------------------------------------------------------------------------------------
# Der Faktor

def vorhersage(z: dict, bot: str, gruppe: str, merkmale: dict) -> float:
    """Erwarteter Vorteil des Bots in dieser Lage: sein eigener Wert plus die Abweichungen seiner Gruppe. Fehlt ein Merkmal, zählt
    es 0. Ein Bot, den die Tabelle nicht kennt, bekommt die Mitte aller Bots."""
    e = float((z.get("vorteil") or {}).get(bot, z["mitte"]))
    ab = (z.get("abweichung") or {}).get(gruppe) or {}
    return e + sum(float((ab.get(k) or {}).get(merkmale.get(k), 0.0)) for k in STUFEN)


def zeitfaktor(e: float, z: dict) -> float:
    unten, oben = (float(x) for x in z["faktor"])
    return 0.0 if e <= 0 else min(max(e / float(z["bezug"]), unten), oben)


def gesamt(zeit: float, einspringen: float, verstaerken: float, gegen: bool, welt: float, regel: dict) -> float:
    """Alle Teile zu einem Faktor, höchstens 2. Ein Trade gegen das offene Risiko seiner Gruppe hat mindestens den Faktor 1."""
    if zeit <= 0:
        return 0.0
    f = zeit * einspringen * verstaerken
    if gegen:
        f = max(f, float(regel["gegen"]["mindestens"]))
    return min(f * welt, float(regel["grenzen"]["faktor"]))


def ohne_teil(v: dict, teil: str, regel: dict) -> float:
    """Der Faktor derselben Kopie, wenn es diesen Teil nicht gäbe (für den Vergleich mit und ohne)."""
    w = {"zeit": v["zeit"], "einspringen": v["einspringen"], "verstaerken": v["verstaerken"], "gegen": v["gegen"], "welt": v["welt"]}
    w[teil] = False if teil == "gegen" else 1.0
    return gesamt(**w, regel=regel)


# --------------------------------------------------------------------------------------------------------------------
# Der Weltcheck (Datei von einem eigenen Zweig, wird geprüft wie jede fremde Datei)

def welt_lesen(pfad: Path | None = None) -> list[dict]:
    """Die Zeilen des Weltchecks: markt, richtung (1, -1, 0), von, bis, geschrieben. Ist die Datei nicht da, zu groß oder kaputt, gibt
    es keine Zeile. Eine Zeile mit einem unbekannten Wert fällt weg."""
    pfad = Path(pfad or os.environ.get("VERBUND_WELT") or WELT_DATEI)
    try:
        if pfad.stat().st_size > WELT_MAX_BYTES:
            return []
        roh = json.loads(pfad.read_text(encoding="utf-8"))["zeilen"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    out = []
    for x in roh if isinstance(roh, list) else []:
        try:
            zeit = {k: pd.Timestamp(str(x[k])) for k in ("von", "bis", "geschrieben")}
            zeit = {k: v.tz_convert("UTC").tz_localize(None) if v.tzinfo else v for k, v in zeit.items()}
            if any(v is pd.NaT for v in zeit.values()) or not pd.Timedelta(0) < zeit["bis"] - zeit["von"] <= WELT_MAX_DAUER:
                continue
            out.append({"markt": str(x["markt"]), "richtung": {"LONG": 1, "SHORT": -1, "NICHTS": 0}[x["richtung"]], **zeit})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def welt_tipp(zeilen: list[dict], markt: str | None, t: pd.Timestamp) -> int | None:
    """Die Richtung, die zur Zeit t für diesen Markt gilt. None ohne gültige Zeile. Nie einfach die letzte Zeile."""
    g = [x for x in zeilen if x["markt"] == markt and x["von"] <= t < x["bis"] and x["geschrieben"] <= t]
    return max(g, key=lambda x: x["geschrieben"])["richtung"] if g else None


def welt_faktor(tipp: int | None, seite: int, t: pd.Timestamp, w: dict) -> float:
    """1,25 bestätigt, 0,75 widerspricht, sonst 1. Vor und nach der Probezeit immer 1."""
    tag = t.tz_localize("UTC").tz_convert("Europe/Berlin").strftime("%Y-%m-%d")
    if not tipp or not str(w["von"]) <= tag <= str(w["bis"]):
        return 1.0
    return 1.0 + float(w["anteil"]) * (1 if tipp == seite else -1)


# --------------------------------------------------------------------------------------------------------------------
# Der Einsatz einer Kopie

class Einsatz:
    """Rechnet für einen Lauf des Kopierers den Einsatz neuer Kopien. `lauf` ist suche.buendel_bot.Lauf."""

    def __init__(self, lauf):
        self.lauf = lauf
        self.regel = lauf.regel["verbund"]
        self.mitglieder = lauf.regel["mitglieder"]
        self.welt = welt_lesen()
        self.je_trade: dict[str, dict] = {}         # die Teile eines Trades mit mehreren Stücken gelten für jedes Stück
        self.fehler: set[str] = set()

    # ---- Merkmale ----

    def lage(self, epic: str, t: pd.Timestamp) -> dict:
        """Marktlage und Unruhe, einmal am Tag je Markt gelesen (neuer Tag ab 22 Uhr UTC). Klappt das Lesen nicht, rechnet der Bot
        ohne sie und versucht es bei der nächsten Kopie wieder."""
        merk = self.lauf.st.setdefault("lage", {})
        tag = (self.lauf.now + pd.Timedelta(hours=2)).strftime("%Y-%m-%d")
        if (merk.get(epic) or {}).get("tag") != tag and epic not in self.fehler:
            try:
                merk[epic] = {"tag": tag, **lage(self.lauf.client.prices(epic, "DAY", KERZEN), t, self.regel["zeitplan"])}
            except Exception as err:            # noqa: BLE001 - ohne Marktlage weiter
                self.fehler.add(epic)
                self.lauf.ev("Marktlage nicht lesbar, Einsatz ohne sie", epic=epic, fehler=str(err)[:200])
        x = merk.get(epic) or {}
        frisch = x.get("bis") and t - pd.Timestamp(x["bis"]) <= pd.Timedelta(days=float(self.regel["zeitplan"]["stand_hoechstens_tage"]))
        return {k: x.get(k) if frisch else None for k in ("marktlage", "unruhe")}

    def zeit(self, bot: str, epic: str, t: pd.Timestamp) -> tuple[float, dict]:
        z = self.regel["zeitplan"]
        m = {**merkmale_zeit(t, float(z["termin_stunden"])), **self.lage(epic, t)}
        return vorhersage(z, bot, self.mitglieder[bot]["gruppe"], m), m

    def pausen(self, t: pd.Timestamp, raus: dict) -> tuple[int, int]:
        """(Zahl der Bots, davon in Pause). Ein Bot pausiert, wenn der Zeitplan ihn in allen seinen Märkten auf 0 setzt."""
        an = [b for b in self.mitglieder if b not in raus]
        n = sum(all(self.zeit(b, e, t)[0] <= 0 for e in self.mitglieder[b]["maerkte"]) for b in an)
        return len(an), n

    # ---- Teile und Grenzen ----

    def teile(self, bot: str, epic: str, seite: int, t: pd.Timestamp, raus: dict) -> dict:
        """Alle Teile des Faktors für einen neuen Trade, mit der Vorhersage und dem Grund, wenn er pausiert."""
        r, m = self.regel, self.mitglieder[bot]
        e, merk = self.zeit(bot, epic, t)
        v = {"zeit": round(zeitfaktor(e, r["zeitplan"]), 4), "vorhersage": round(e, 5), "merkmale": merk}
        if v["zeit"] <= 0:
            return {**v, "grund": "Zeitplan: Pause"}
        n, pause = self.pausen(t, raus)
        v["pausen"] = pause
        v["einspringen"] = round(min(n / max(n - pause, 1), float(r["einspringen"]["hoechstens"])), 4)
        gruppe = self.offene(m["gruppe"])
        wetten = {self.wette(k["quelle"]) for k in gruppe if int(k["richtung"]) == seite} - {self.wette(bot)}
        v["verstaerken"] = 1 + float(r["verstaerken"]["je"]) * min(len(wetten), int(r["verstaerken"]["hoechstens"]))
        v["mit"] = sorted(wetten)
        v["gegen"] = self.netto(m["gruppe"]) * seite < 0
        tipp = welt_tipp(self.welt, (r["welt"]["maerkte"] or {}).get(epic), self.lauf.now)
        v["welt_tipp"], v["welt"] = tipp, welt_faktor(tipp, seite, self.lauf.now, r["welt"])
        v["gesamt"] = round(gesamt(v["zeit"], v["einspringen"], v["verstaerken"], v["gegen"], v["welt"], r), 4)
        return v

    def offene(self, gruppe: str) -> list[dict]:
        return [k for k in self.lauf.st["kopien"].values() if (self.mitglieder.get(k["quelle"]) or {}).get("gruppe") == gruppe]

    def wette(self, bot: str) -> str:
        return str((self.mitglieder.get(bot) or {}).get("wette") or bot)

    def netto(self, gruppe: str) -> float:
        """Offenes Risiko der Gruppe in Euro, Kauf minus Verkauf."""
        return sum(int(k["richtung"]) * float(k.get("risiko_eur") or 0) for k in self.offene(gruppe))

    def halb(self) -> bool:
        """Halber Einsatz ab 15 % unter dem Höchststand, bis der Rückgang unter 7,5 % liegt."""
        g, st = self.regel["grenzen"], self.lauf.st
        fall = 1 - self.lauf.stand() / float(st["hoechst"])
        neu = fall >= float(g["halb_ab"]) or (bool(st.get("halb")) and fall >= float(g["voll_unter"]))
        if neu != bool(st.get("halb")):
            self.lauf.ev("halber Einsatz" if neu else "wieder voller Einsatz", stand=self.lauf.stand(), hoechst=st["hoechst"])
        st["halb"] = neu
        return neu

    def einsatz(self, d: dict, epic: str, seite: int, t: pd.Timestamp, margin_je_euro: float, frei: float | None, raus: dict) -> dict:
        """Der Einsatz einer neuen Kopie. `d` ist der Trade der Quelle (Bot, Deal-ID, bei mehreren Stücken Anteil und Trade),
        `margin_je_euro` die Margin je Euro Risiko, `frei` das Geld, das beim Broker noch benutzt werden darf. Rückgabe mit "grund", wenn
        es keine Kopie gibt, sonst mit ziel_eur und platz_eur (mehr Risiko passt nicht unter die Grenzen)."""
        trade, anteil = str(d.get("trade") or d["dealId"]), float(d.get("anteil") or 1.0)
        if trade not in self.je_trade:
            self.je_trade[trade] = self.teile(d["bot"], epic, seite, t, raus)
        v = dict(self.je_trade[trade])
        if v.get("grund"):
            return v
        lauf, g = self.lauf, self.regel["grenzen"]
        stand = lauf.stand()
        basis = float(lauf.risiko_anteil) * stand * (0.5 if self.halb() else 1.0)
        netto = self.netto(self.mitglieder[d["bot"]]["gruppe"])
        offen = sum(float(k.get("risiko_eur") or 0) for k in lauf.st["kopien"].values())
        margin = float(lauf.margin_anteil) * stand - lauf.offene_margin()
        if frei is not None:
            margin = min(margin, frei)
        platz = {"Gruppe": float(g["gruppe"]) * stand - seite * netto, "alles zusammen": float(g["zusammen"]) * stand - offen,
                 "Margin": margin / margin_je_euro if margin_je_euro > 0 else float("inf")}
        eng = min(platz, key=platz.get)
        ziel = v["gesamt"] * basis * anteil
        v |= {"konto_eur": stand, "basis_eur": round(basis * anteil, 4), "platz_eur": round(platz[eng], 4),
              "ziel_eur": round(min(ziel, platz[eng]), 4), "begrenzt": eng if platz[eng] < ziel else None}
        if platz[eng] < min(ziel, float(g["kleinster"]) * basis * anteil) - 1e-9:        # ohne Runden, sonst fiele der Faktor 0,5 weg
            v["grund"] = f"Grenze {eng}: nur noch {max(platz[eng], 0):.2f} € Risiko frei"
        return v


# --------------------------------------------------------------------------------------------------------------------
# Auswertung

def in_prozent(trades: list[dict]) -> list[dict]:
    """Die fertigen Kopien mit ihrem Ergebnis in Prozent des gedachten Kontos (`pct`). So zählt jeder Trade mit seinem wirklichen Einsatz.
    In R zählte ein kleiner Trade so viel wie ein großer, und der Bot sähe aus wie das Mittel seiner Mitglieder."""
    return [{**t, "pct": round(100 * float(t["eur"]) / float(t["verbund"]["konto_eur"]), 4)} for t in trades
            if t.get("eur") is not None and (t.get("verbund") or {}).get("konto_eur")]


def mit_und_ohne(trades: list[dict], regel: dict) -> dict:
    """Ergebnis der fertigen Kopien in Euro, wie es war und ohne jeden Teil (gleiche Trades, nur anderer Einsatz). Trades, die der
    Zeitplan pausiert hat, fehlen hier. Sie stehen mit der Deal-ID der Quelle in log.jsonl."""
    ts = [t for t in trades if (t.get("verbund") or {}).get("gesamt") and t.get("eur") is not None]
    aus = {"trades": len(ts), "wie_gehandelt": round(sum(float(t["eur"]) for t in ts), 2)}
    for teil in TEILE:
        aus[f"ohne_{teil}"] = round(sum(float(t["eur"]) * _anteil(t["verbund"], ohne_teil(t["verbund"], teil, regel)) for t in ts), 2)
    return aus


def _anteil(v: dict, faktor: float) -> float:
    """So viel mal so groß wäre der Einsatz mit diesem Faktor gewesen, unter denselben Grenzen."""
    war, waere = (min(f * float(v["basis_eur"]), float(v["platz_eur"])) for f in (float(v["gesamt"]), faktor))
    return waere / war if war > 0 else 0.0
