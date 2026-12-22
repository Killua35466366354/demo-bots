"""Zwilling des Gold 4-Std.-Ausbruchs mit vier Startzeiten, live auf einem Capital.com-DEMOKONTO. Nie echtes Geld.

    python -m gold.ausbruch4h_vier              # ein Lauf: offene Stücke führen, nach einem 4-Std.-Schluss neues Signal?
    python -m gold.ausbruch4h_vier --dry-run    # nur rechnen und zeigen, keine Order

Kirons Wahl vom 22.12.2026 02:38 UTC auf der Karte "Den Gold-Bot (4-Stunden-Ausbruch) unverändert lassen?": "Zweiten Bot
daneben testen", und vom selben Tag 02:43 UTC auf der Karte "Darf der zweite Gold-Bot auf einem geteilten Demokonto
handeln?": "Ja, Account 7 teilen". Das Original gold-ausbruch4h (gold/ausbruch4h_bot.py) bleibt unverändert.

Regel: genau die des Originals, viermal nebeneinander. Die 4-Std.-Kerzen beginnen um 18, 19, 20 und 21 Uhr New York, jede
Startzeit handelt für sich ein Stück mit einem Viertel des Einsatzes. Das ist die Fassung raster_gold aus
suche/VORAB_angehensweisen.yaml. Sie hat ihren Test bestanden, brachte im Rückblick aber nicht mehr Geld als das Original
(suche/ergebnis_angehensweisen.md). Regeln, Konto, Zählung und Urteil stehen in suche/VORAB_gold_ausbruch4h_vier.yaml,
Prüfsumme im Protokoll vor dem Start. Ohne passende Prüfsumme öffnet der Bot nichts.

Zählung: Eine Runde ist ein Trade. Sie beginnt mit dem ersten Stück und nimmt jedes weitere auf, solange eines offen ist,
aber jede Startzeit höchstens einmal. Sonst beginnt eine neue Runde. Bei weitem Stop ist die kleinste Größe des Brokers
mehr als ein Viertel. Würde die Runde damit über 5 € riskieren, gibt es kein weiteres Stück. Ihr Ergebnis in R ist die Summe ihrer Stücke geteilt durch vier. journal/gold-ausbruch4h-vier/trades.jsonl hat
eine Zeile je Runde, stuecke.jsonl eine je Stück. Das Urteil fällt nach suche/VORAB_zwilling.yaml (suche/zwilling.py),
je Runde und je Stück.

Live-Ausführung:
- Kerzen, Signal, Tagestrend, Sperre und Stop-Abstand rechnen die Funktionen des Tests (suche/gold_matrix.py) wie beim
  Original, nur mit verschobenen 4-Std.-Kerzen. Der Handelstag für den Trend ist für alle vier derselbe.
- Nur Account 7, geteilt mit dem 4-Std.-Ausbruch DAX, FTSE, Nikkei und Williams %R (andere Märkte). Seine Kontonummer
  findet er nach dem Namen (suche/mitnutzer.konto_nach_name). Er kennt seine Positionen an der Deal-ID. Liegt eine fremde
  Gold-Position auf dem Konto, öffnet er nichts Neues.
- Er läuft mit der Anmeldung des Originals (dort --zwilling-danach), damit keine weitere Anmeldung bei Capital.com
  dazukommt. Ein Fehler hier hält das Original nie auf.
- Er schreibt nur journal/gold-ausbruch4h-vier/ und journal/gold-ausbruch4h-vier.json.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import dataclasses
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from gold import ausbruch4h_bot as ab
from gold import short_bot as sb
from suche import gold_matrix as gm
from suche import schluss as belegt_pruefung

ROOT = ab.ROOT
BOT_ID = "gold-ausbruch4h-vier"
ORIGINAL = ab.BOT_ID
NAME = "Gold 4-Std.-Ausbruch, vier Startzeiten (Zwilling)"
EPIC = ab.EPIC
KONTO_NAME = "Account 7"              # geteilt mit welt-ausbruch4h und williams-us, die beide kein Gold handeln
VERSATZ = (0, 60, 120, 180)           # Minuten nach 18 Uhr New York, zu denen die 4-Std.-Kerzen beginnen
STUECKE = len(VERSATZ)
RISIKO_RUNDE = ab.RISIKO_EUR          # so viel riskiert eine Runde höchstens, und nie mehr liegt gleichzeitig offen
RISIKO_EUR = RISIKO_RUNDE / STUECKE   # je Stück ein Viertel des Einsatzes des Originals
MAX_OZ = ab.MAX_OZ / STUECKE
MAX_RISIKO_FAKTOR = ab.MAX_RISIKO_FAKTOR
MARGE_ANTEIL = ab.MARGE_ANTEIL
PAUSE_R = ab.PAUSE_R
MIN_STUNDEN = 2                       # so viele Stundenkerzen braucht die Signalkerze (im Test 24 Kerzen zu 5 Minuten)
STUNDE = ab.STUNDE
SEITE = ab.SEITE
VORAB = ROOT / "suche" / "VORAB_gold_ausbruch4h_vier.yaml"
KEY = "VORAB_gold_ausbruch4h_vier sha256 "
JDIR = ROOT / "journal" / BOT_ID
COCKPIT = ROOT / "journal" / f"{BOT_ID}.json"
ORIGINAL_TRADES = ab.JDIR / "trades.jsonl"
FREMDE_DATEIEN = ab.GOLD_BOT_DATEIEN + (ab.JDIR.name, ab.COCKPIT.name, "konten.json", "r6-bots.json")
REGEL = ("Die Regel des Gold 4-Std.-Ausbruchs viermal nebeneinander, mit 4-Std.-Kerzen ab 18, 19, 20 und 21 Uhr New "
         "York. Jede Startzeit handelt ein Stück mit 1,25 € Risiko, zusammen höchstens 5 €. Stop hinter dem Tief der "
         "letzten 10 Kerzen, Ausstieg nach 4 fertigen 4-Std.-Kerzen. Eine Runde aus bis zu vier Stücken zählt als ein "
         "Trade.")
TEST = ("Test bestanden (suche/ergebnis_angehensweisen.md): 2024 bis Oktober 2026 631 Stücke, Gewinnfaktor 2,15, 2026 "
        "allein 2,49. In Euro aber nicht mehr als das Original (211 € statt 232 € bei 10 € Risiko), größter Rückgang 12 "
        "statt 16 €. Vor 2024 verlor die Regel.")


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von Account 7 aus journal/konten.json, gesucht nach dem Namen. Leer, wenn es das Konto dort
    nicht genau einmal gibt. Die Nummer wird nie abgetippt und nie ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


def vorab_ok() -> bool:
    """Ist die Regeldatei des Zwillings versiegelt, und passen die Dateien der Gold-Matrix, aus denen die Rechnung ihre
    Werte liest, zu ihren Siegeln?"""
    from suche.runde1 import journal_lines, last_value, sha256_text
    if not VORAB.exists():
        return False
    return (last_value(journal_lines(), KEY) == sha256_text(VORAB.read_text(encoding="utf-8"))
            and gm.vorab_ok() and gm.finalisten_ok())


# --------------------------------------------------------------------------------------------------------------------
# Verschobene 4-Std.-Kerzen (ohne Netz). Mit Versatz 0 ist jede Funktion genau die des Originals (Test).

def _block(zeiten, versatz: int) -> np.ndarray:
    """Die 4-Std.-Kerze, in die jede Zeit fällt, wenn die Kerzen `versatz` Minuten nach 18 Uhr New York beginnen."""
    idx = pd.DatetimeIndex(zeiten)
    return gm.schluessel(idx, ab._ny(idx) - pd.Timedelta(minutes=versatz), ab.V["ebene"])


def grenze(now: pd.Timestamp, versatz: int) -> pd.Timestamp:
    """Beginn der laufenden 4-Std.-Kerze als UTC, die erste Minute nach der letzten fertigen."""
    h = pd.Timestamp(now).floor("h")
    kand = pd.DatetimeIndex([h - k * STUNDE for k in range(6)])        # eine Kerze dauert höchstens 5 Stunden (Uhr-Umstellung)
    b = _block(kand, versatz)
    return kand[b == b[0]].min()


def naechste_grenze(now: pd.Timestamp, versatz: int) -> pd.Timestamp:
    h = pd.Timestamp(now).floor("h")
    kand = pd.DatetimeIndex([h + k * STUNDE for k in range(7)])
    b = _block(kand, versatz)
    return kand[b != b[0]].min()


def verschoben(m: gm.Markt, versatz: int) -> gm.Markt:
    """Derselbe Markt mit verschobenen 4-Std.-Kerzen. Handelstage, Sperren und alle anderen Ebenen bleiben gleich."""
    if not versatz:
        return m
    ebene = ab.V["ebene"]
    i0, i1 = gm._gruppen(_block(m.t, versatz))
    lc = np.searchsorted(i1, np.arange(len(m)), side="left") - 1
    neu = gm.Ebene(ebene, m.o[i0], np.maximum.reduceat(m.h, i0), np.minimum.reduceat(m.l, i0), m.c[i1],
                   i1.astype(np.int64), lc.astype(np.int64))
    return dataclasses.replace(m, eb={**m.eb, ebene: neu}, cache={})


def signal(stunden: pd.DataFrame, t_grenze: pd.Timestamp, now: pd.Timestamp, bid: float, versatz: int) -> dict:
    """Wie ab.signal, nur mit den 4-Std.-Kerzen dieser Startzeit. Dazu die Bedingung des Tests, dass die Signalkerze
    mindestens zwei Stunden Kurse hat (sonst gäbe es am Sonntag nach einer Stunde Handel schon ein Signal)."""
    out = {"versatz": versatz, "grenze": str(t_grenze), "richtung": 0, "trend": None, "dist": None, "gesperrt": None,
           "ok": False, "warten": False, "ergebnis": ""}
    alt = stunden[stunden.index < t_grenze]
    if not len(alt) or alt.index[-1] != t_grenze - STUNDE:
        return {**out, "warten": True, "ergebnis": "die letzte Stundenkerze vor dem Schluss fehlt (Markt war zu oder die "
                                                   "Kerze ist noch nicht da)"}
    m, e = ab.markt_live(stunden, t_grenze, now, bid)
    m = verschoben(m, versatz)
    k4, tage = m.eb[ab.V["ebene"]], m.eb[gm.P["filter"][ab.V["filter"]]["ebene"][ab.V["ebene"]]]
    j, fertige_tage = int(k4.lc[e]), int(tage.lc[e]) + 1
    out.update(kerzen_4h=j + 1, tageskerzen=fertige_tage)
    if fertige_tage < ab.MIN_TAGESKERZEN:
        return {**out, "warten": True, "ergebnis": f"zu wenig Kerzen vom Broker ({fertige_tage} fertige Handelstage, "
                                                   f"nötig {ab.MIN_TAGESKERZEN})"}
    lang, kurz = gm.roh_signale(m, ab.V["einstieg"], ab.V["ebene"])
    d = 1 if lang[j] else -1 if kurz[j] else 0
    n = int(gm.P["einstiege"][ab.V["einstieg"]]["kerzen"])
    std = int(k4.ende1[j] - (k4.ende1[j - 1] if j else -1))
    out.update(richtung=d, schluss=round(float(k4.c[j]), 2), hoch_davor=round(float(k4.h[j - n:j].max()), 2),
               tief_davor=round(float(k4.l[j - n:j].min()), 2), stunden=std, gesperrt=bool(m.gesperrt[e]))
    if d == 0:
        return {**out, "ergebnis": "kein Ausbruch"}
    ea, da = np.array([e], dtype=np.int64), np.array([d], dtype=np.int64)
    trend = bool(gm.filter_maske(m, ab.V["filter"], ab.V["ebene"], ea, da)[0])
    dist = float(gm.stop_abstand(m, ab.V["stop_art"], ab.V["stop_ebene"], ea, da)[0])
    out.update(trend=trend, dist=None if math.isnan(dist) else round(dist, 4))
    if std < MIN_STUNDEN:
        return {**out, "ergebnis": f"{SEITE[d]}-Ausbruch, aber die Kerze hat nur {std} Stunde Kurse"}
    if not trend:
        return {**out, "ergebnis": f"{SEITE[d]}-Ausbruch gegen den Tagestrend"}
    if not dist >= gm.MIN_ABSTAND:
        return {**out, "ergebnis": f"{SEITE[d]}-Ausbruch, aber kein gültiger Stop-Abstand"}
    if out["gesperrt"]:
        return {**out, "ergebnis": f"{SEITE[d]}-Ausbruch in der Sperre (Handelspause oder Termin)"}
    return {**out, "ok": True, "ergebnis": f"{SEITE[d]}-Ausbruch mit dem Tagestrend"}


def kerzen_seit(stunden: pd.DataFrame, t_grenze: pd.Timestamp, now: pd.Timestamp, versatz: int) -> int | None:
    """Wie ab.kerzen_seit: So viele 4-Std.-Kerzen dieser Startzeit sind seit dem Einstieg fertig geworden. None, wenn die
    Signalkerze in den Kerzen fehlt."""
    jetzt = pd.Timestamp(now).floor("min")
    alt = stunden[stunden.index < jetzt][ab.SPALTEN]
    if not len(alt) or jetzt < t_grenze:
        return None
    zeiten = pd.DatetimeIndex([*alt.index, jetzt])
    _, i1 = gm._gruppen(_block(zeiten, versatz))
    lc = np.searchsorted(i1, np.arange(len(zeiten)), side="left") - 1
    i0 = int(np.searchsorted(zeiten.values, np.datetime64(pd.Timestamp(t_grenze)), side="left"))
    return None if lc[i0] < 0 else int(lc[-1] - lc[i0])


def groesse(dist: float, q) -> tuple[float | None, str]:
    """Wie ab.groesse mit einem Viertel des Einsatzes. Bei weitem Stop ist die kleinste Größe des Brokers schon mehr als
    das Viertel, höchstens doppelt so viel Risiko ist erlaubt. Gezählt wird darum in R."""
    if not q.eur_rate or not dist > 0:
        return None, "kein Kurs EUR/USD oder kein Stopabstand"
    lot = q.lot or 1.0
    roh = min(RISIKO_EUR * q.eur_rate / (dist * lot), MAX_OZ / lot)
    step = q.size_step or q.min_size
    size = round(max(math.floor(round(roh / step, 9)) * step, q.min_size), 8)
    risiko = size * lot * dist / q.eur_rate
    if risiko > MAX_RISIKO_FAKTOR * RISIKO_EUR:
        return None, f"kleinste Größe zu grob ({risiko:.2f} € Risiko statt {RISIKO_EUR:.2f} €)"
    return size, ""


# --------------------------------------------------------------------------------------------------------------------
# Runden und Urteil

def laufende_runde(runden: list[dict], versatz: int) -> dict | None:
    """Die Runde, in die ein neues Stück dieser Startzeit käme. None, wenn eine neue beginnt, weil in der letzten nichts
    mehr offen ist oder diese Startzeit schon dabei war."""
    letzte = runden[-1] if runden else None
    if letzte is None or not any(s["r"] is None for s in letzte["stuecke"]) or any(
            s["versatz"] == versatz for s in letzte["stuecke"]):
        return None
    return letzte


def runde_zuordnen(runden: list[dict], versatz: int, stueck: str, risiko_eur: float | None = None) -> None:
    """Legt ein neues Stück in die laufende Runde oder beginnt eine neue."""
    runde = laufende_runde(runden, versatz)
    if runde is None:
        runde = {"id": stueck, "stuecke": []}
        runden.append(runde)
    runde["stuecke"].append({"id": stueck, "versatz": versatz, "risiko_eur": risiko_eur, "r": None})


def risiko_mit(runden: list[dict], versatz: int, neu_eur: float) -> float:
    """Was mit einem neuen Stück auf dem Spiel stünde: das Größere aus dem Risiko seiner ganzen Runde und dem Risiko aller
    offenen Stücke. Ein Stück ohne bekanntes Risiko zählt mit dem vollen Viertel."""
    def summe(stuecke) -> float:
        return sum(RISIKO_EUR if s.get("risiko_eur") is None else float(s["risiko_eur"]) for s in stuecke)

    runde = laufende_runde(runden, versatz)
    offen = summe(s for r in runden for s in r["stuecke"] if s["r"] is None)
    return neu_eur + max(offen, summe(runde["stuecke"]) if runde else 0.0)


def runde_fertig(r: dict) -> dict:
    """Die Zeile einer Runde für trades.jsonl. R in Einheiten des vollen Einsatzes, also Summe der Stücke durch vier."""
    s = r["stuecke"]
    eur = [x.get("pnl_eur") for x in s]
    return {"bot": BOT_ID, "id": r["id"], "epic": EPIC, "richtung": s[0]["richtung"], "seite": SEITE[s[0]["richtung"]],
            "opened_utc": min(x["opened_utc"] for x in s), "closed_utc": max(x["closed_utc"] for x in s),
            "r": round(sum(x["r"] for x in s) / STUECKE, 4),
            "pnl_eur": None if None in eur else round(sum(eur), 2), "anzahl": len(s), "stuecke": s}


def eintrag() -> dict:
    """Der Eintrag des Zwillings in suche/zwillinge.yaml (leer, wenn er fehlt)."""
    from suche import zwilling as zw
    return zw.eintraege().get(BOT_ID) or {}


def zwilling_stand(runden: list[dict], e: dict, now, original: list[dict] | None = None) -> dict:
    """Stand nach suche/VORAB_zwilling.yaml gegen das Original im selben Zeitraum, je Runde und je Stück."""
    from suche import zwilling as zw
    rg = zw.regel()
    if rg is None or not e.get("start_utc"):
        return {"status": "keine_regel", "text": "VORAB_zwilling.yaml oder der Eintrag in suche/zwillinge.yaml fehlt"}
    start = str(e["start_utc"])
    org = [t for t in (original if original is not None else sb._lies_jsonl(ORIGINAL_TRADES))
           if t.get("r") is not None and str(t.get("closed_utc") or "") >= start]
    return zw.stand(runden, org, rg, start, now, e)


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Stueck(ab.Lauf):
    """Eine Startzeit. Abgleich mit dem Broker, Übernahme einer Order ohne Bestätigung und das Lesen des Schlusskurses
    sind die des Originals (ab.Lauf). Eigen sind Konto, verschobene Kerzen, Größe, Beleg beim Schließen und die Buchung
    in Runden."""

    def __init__(self, vier: "Vier", versatz: int):
        super().__init__(vier.client, vier.st["stuecke"].get(str(versatz)) or {}, vier.now, vier.send)
        self.vier, self.versatz = vier, versatz
        self.log, self.q = vier.log, vier.q

    def ev(self, event: str, **kw) -> None:
        super().ev(event, versatz=self.versatz, **kw)

    def nur_mein_konto(self) -> None:
        if not KONTO or str(self.client.account_id) != KONTO:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    def schliesse(self, tr: dict, warum: str) -> bool:
        """Wie ab.Lauf.schliesse, gebucht wird aber nur ein belegter Schluss (suche/schluss.py)."""
        if not self.send:
            self.ev("würde schließen", dealId=tr["dealId"], warum=warum, kurs=self.kurs_raus(tr["richtung"]))
            return False
        try:
            self.nur_mein_konto()
            conf = self.client.close_position(tr["dealId"])
        except Exception as err:            # noqa: BLE001 - nächster Lauf versucht es wieder, Stop liegt beim Broker
            tr["schliessen_versucht"] = warum
            self.ev("schließen fehlgeschlagen", dealId=tr["dealId"], warum=warum, fehler=str(err)[:200])
            return False
        if str((conf or {}).get("dealStatus") or "").upper() == "REJECTED":
            # nichts merken: Das Stück liegt sicher noch offen, ein Schluss danach kann auch von Hand sein
            self.ev("schließen abgelehnt", dealId=tr["dealId"], warum=warum, grund=(conf or {}).get("reason"))
            return False
        level, offen = belegt_pruefung.belegt(self.client, conf, tr["dealId"], self.kurs_raus(tr["richtung"]),
                                              float(tr["dist"]))
        if level is None:                   # nichts buchen: der nächste Lauf schließt wieder oder liest den Schlusskurs
            tr["schliessen_versucht"] = warum
            self.ev("Schluss nicht belegt", dealId=tr["dealId"], warum=warum, **offen)
            return False
        if offen:
            self.ev(belegt_pruefung.ANDERER_KURS, dealId=tr["dealId"], warum=warum, **offen)
        self.abschluss(tr, level, warum, self.now)
        return True

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        """Rechnet das Stück wie das Original ab und gibt es an seine Runde. Summe und Pause führt der ganze Bot in
        Runden, nicht das einzelne Stück."""
        self.st["summe_r"], self.st["trades"] = 0.0, 0
        super().abschluss(tr, level, grund, wann, **mehr)
        self.st["summe_r"], self.st["trades"] = 0.0, 0
        self.vier.stueck_fertig(self.versatz, self.fertige[-1])

    def uebernehmen(self, p: dict, plan: dict, opened_utc: str) -> None:
        super().uebernehmen(p, plan, opened_utc)
        runde_zuordnen(self.vier.st["runden"], self.versatz, self.st["trade"]["id"], plan.get("risiko_eur"))

    def fuehren(self) -> None:
        """Ausstieg zum Markt nach vier fertigen 4-Std.-Kerzen dieser Startzeit, spätestens nach der Haltezeit."""
        tr = self.st.get("trade")
        if not tr or tr.get("weg_seit"):
            return
        zu_alt = self.now - pd.Timestamp(tr["opened_utc"]) >= pd.Timedelta(minutes=gm.HALTE_MIN)
        t_g = pd.Timestamp(tr["grenze"])
        st = self.kerzen(t_g - ab.VORLAUF_TRADE)
        n = kerzen_seit(st, t_g, self.now, self.versatz) if st is not None else None
        if n is not None and n != tr.get("kerzen"):
            tr["kerzen"] = n
        if not zu_alt and (n is None or n < ab.ZEIT_KERZEN):
            return
        if not self.q.tradeable:
            self.blick["wartet"] = "Ausstieg fällig, Markt zu"
            return
        self.schliesse(tr, "haltezeit" if zu_alt and (n is None or n < ab.ZEIT_KERZEN) else "zeit")

    def pruefen(self, gold: list[dict], fremde: list[dict], available_eur: float | None) -> None:
        """Einmal je 4-Std.-Kerze dieser Startzeit, in den ersten Minuten nach ihrem Schluss (wie das Original)."""
        t_g = grenze(self.now, self.versatz)
        key = str(t_g)
        if self.st.get("letzte_grenze") == key:
            return

        def fertig(ergebnis: str, **kw) -> None:
            self.st["letzte_grenze"] = key
            self.st["letzte_pruefung"] = {"grenze": key, "ergebnis": ergebnis, **kw}

        if self.now - t_g > ab.FRIST:
            if not self.send:
                return
            return fertig("Start des Bots mitten in der Kerze" if self.st.get("letzte_grenze") is None else
                          "verfallen: In der Frist kam kein Lauf zum Zug (Markt zu, Stundenkerze fehlte oder Lauf fiel aus)")
        if self.st.get("trade") is not None:
            return fertig("ein Stück dieser Startzeit ist offen, höchstens eines gleichzeitig")
        zuletzt = self.st.get("letzter_schluss")
        if zuletzt and pd.Timestamp(zuletzt) >= t_g:
            return fertig("das letzte Stück endete erst nach dem Schluss dieser Kerze")
        sperre = ab.gesperrt([t_g, self.now])
        if sperre[0]:
            return fertig("Sperre zur ersten Minute nach der Kerze (Handelspause oder Termin)")
        if not self.q.tradeable:
            self.blick["wartet"] = "Markt zu"
            return
        if sperre[-1]:
            self.blick["wartet"] = "Termin-Sperre"
            return
        kurz = self.kerzen(t_g - 3 * STUNDE)               # ein kleiner Abruf: Ist die letzte Stundenkerze schon da?
        if kurz is None:
            return
        if not len(kurz) or kurz.index[-1] != t_g - STUNDE:
            self.blick["wartet"] = "die letzte Stundenkerze vor dem Schluss fehlt"
            return
        stunden = self.kerzen(self.now - pd.Timedelta(days=ab.TAGE_KERZEN))
        if stunden is None:
            return
        sig = signal(stunden, t_g, self.now, self.q.bid, self.versatz)
        self.blick["signal"] = sig
        if sig["warten"]:
            self.blick["wartet"] = sig["ergebnis"]
            return
        kurz_info = {k: sig.get(k) for k in ("richtung", "schluss", "hoch_davor", "tief_davor", "trend", "dist")}
        if not sig["ok"]:
            if sig["richtung"]:
                self.ev("Ausbruch ohne Einstieg", grenze=key, grund=sig["ergebnis"], **kurz_info)
            return fertig(sig["ergebnis"], **kurz_info)
        self.einstieg(sig, t_g, gold, fremde, available_eur, fertig, kurz_info)

    def einstieg(self, sig: dict, t_g: pd.Timestamp, gold: list[dict], fremde: list[dict],
                 available_eur: float | None, fertig, kurz_info: dict) -> None:
        from suche.demo_bots import open_market
        q, d, dist = self.q, int(sig["richtung"]), round(float(sig["dist"]), 2)
        gruende = self.vier.gruende_gegen_neues(d)
        if fremde:
            gruende.append("fremde Gold-Position auf dem Konto")
        size, warum = groesse(dist, q)
        risiko = None
        if size is None:
            gruende.append(warum)
        else:
            risiko = round(size * (q.lot or 1.0) * dist / q.eur_rate, 4)
            zusammen = risiko_mit(self.vier.st["runden"], self.versatz, risiko)
            if zusammen > RISIKO_RUNDE + 1e-6:
                gruende.append(f"zusammen {zusammen:.2f} € Risiko, erlaubt sind {RISIKO_RUNDE:.2f} € je Runde")
            marge = size * (q.lot or 1) * q.bid * q.margin_pct / 100 / (q.eur_rate or 1)
            if available_eur is not None and marge > MARGE_ANTEIL * available_eur:
                gruende.append(f"Margin {marge:.0f} € wäre mehr als {MARGE_ANTEIL:.0%} des freien Gelds ({available_eur:.0f} €)")
        if q.min_dist and dist < q.min_dist:
            gruende.append("Stop näher als der Mindestabstand des Brokers")
        spaet = round((self.now - t_g).total_seconds() / 60, 1)
        info = {"seite": SEITE[d], "grenze": str(t_g), "dist": dist, "spaet_min": spaet, "bid": round(q.bid, 2)}
        if gruende:
            self.ev("Einstieg ausgelassen", **info, gruende=gruende)
            return fertig("Signal, aber kein Einstieg: " + "; ".join(gruende), **kurz_info)
        if not self.send:
            self.ev("würde " + ("kaufen" if d > 0 else "verkaufen"), **info, size=size)
            return
        fertig(f"{SEITE[d]} gesendet", **kurz_info)        # vor der Order: nie eine zweite Order für dieselbe Kerze
        vorher = {str(p["position"].get("dealId")) for p in gold} | self.vier.eigene_deals()
        plan = {"grenze": str(t_g), "richtung": d, "size": size, "dist": dist, "spaet_min": spaet, "risiko_eur": risiko}
        conf = None
        try:
            self.nur_mein_konto()
            conf = open_market(self.client, EPIC, d, {"size": size, "stop_dist": dist, "tp_dist": None}) or {}
        except Exception as err:            # noqa: BLE001 - kein zweiter Versuch, damit nichts doppelt entsteht
            self.ev("Order ohne Bestätigung", **info, fehler=str(err)[:200])
            fertig(f"{SEITE[d]} gesendet, Bestätigung fehlt", **kurz_info)
        if conf is not None and str(conf.get("dealStatus") or "").upper() == "REJECTED":
            self.ev("Order abgelehnt", **info, grund=conf.get("reason"))
            return fertig(f"Signal, aber die Order wurde abgelehnt ({conf.get('reason')})", **kurz_info)
        try:
            jetzt = [p["position"] for p in self.client.positions() if p.get("market", {}).get("epic") == EPIC]
        except Exception as err:            # noqa: BLE001
            print(f"Positionen nach der Order nicht lesbar: {err}")
            jetzt = None
        neu = [p for p in jetzt or [] if str(p.get("dealId")) not in vorher
               and p.get("direction", "BUY" if d > 0 else "SELL") == ("BUY" if d > 0 else "SELL")]
        deal = ((conf or {}).get("affectedDeals") or [{}])[0].get("dealId") or (conf or {}).get("dealId")
        if len(neu) == 1 or (conf and deal):                # sonst bestätigt, aber noch nicht in der Liste der Positionen
            fertig(f"{SEITE[d]} eröffnet", **kurz_info)
            return self.uebernehmen(neu[0] if len(neu) == 1 else {"dealId": deal, "level": conf.get("level")}, plan,
                                    self.stamp)
        # keine Bestätigung und keine Position gefunden: Der nächste Lauf sucht sie an Richtung und Größe
        self.st["ungeklaert"] = {**plan, "seit": self.stamp, "vorher": sorted(vorher)}


class Vier:
    """Ein Lauf über alle vier Startzeiten auf Account 7."""

    def __init__(self, client, state: dict, now: datetime, send_orders: bool = True, e: dict | None = None,
                 bisher: list[dict] | None = None, original: list[dict] | None = None):
        self.client = client
        self.st = copy.deepcopy(state or {})
        self.now = ab._jetzt(now)
        self.stamp = self.now.isoformat(timespec="seconds")
        self.send = send_orders
        self.e = e if e is not None else eintrag()
        self.bisher, self.original = list(bisher or []), original
        self.log: list[dict] = []
        self.stuecke_fertig: list[dict] = []
        self.runden_fertig: list[dict] = []
        self.q = None
        self.andere_gold: list[str] = []
        self.teile: list[Stueck] = []
        self.fehler: list[str] = []
        for k, v in (("format", 1), ("bot", BOT_ID), ("start", self.stamp), ("summe_r", 0.0), ("trades", 0),
                     ("runden", []), ("stuecke", {})):
            self.st.setdefault(k, v)

    def ev(self, event: str, **kw) -> None:
        self.log.append({"time": self.stamp, "event": event, **kw})

    def eigene_deals(self) -> set[str]:
        """Deal-IDs aller Stücke, der offenen und der in diesem Lauf geschlossenen."""
        out: set[str] = set()
        for s in self.teile:
            out |= s.eigene_zu | ({str(s.st["trade"]["dealId"])} if s.st.get("trade") else set())
        return out

    def stand(self) -> dict:
        return zwilling_stand(self.bisher + self.runden_fertig, self.e, self.now, self.original)

    def gruende_gegen_neues(self, d: int) -> list[str]:
        """Was gegen ein neues Stück in Richtung d spricht, unabhängig von Kurs und Größe."""
        from suche import zwilling as zw
        out = []
        if self.st.get("pausiert"):
            out.append(f"Pause ab {PAUSE_R:.0f} R")
        if not vorab_ok():
            out.append("Regeln nicht festgelegt (Prüfsumme im Protokoll fehlt oder passt nicht)")
        stand = self.stand()
        if not zw.offen(stand):
            out.append(f"Zwilling-Regel: {stand.get('text')}")
        elif self.now < ab._jetzt(pd.Timestamp(self.e["start_utc"])):
            out.append(f"Start erst am {self.e['start_utc']} UTC")
        if self.andere_gold:
            out.append(f"{KONTO_NAME} ist laut journal/konten.json auch für {', '.join(self.andere_gold)} vergeben")
        if any(s.st.get("trade") and int(s.st["trade"]["richtung"]) != d for s in self.teile):
            out.append("ein Stück der Gegenrichtung ist offen (das Konto läuft ohne Hedging)")
        return out

    def stueck_fertig(self, versatz: int, rec: dict) -> None:
        """Bucht ein Stück in seine Runde. Sind alle Stücke der Runde zu, zählt sie als ein Trade."""
        rec = {"bot": BOT_ID, "versatz": versatz, **rec}
        self.stuecke_fertig.append(rec)
        for r in self.st["runden"]:
            for s in r["stuecke"]:
                if s["id"] == rec["id"] and s["versatz"] == versatz and s["r"] is None:
                    rec["risiko_eur"] = s.get("risiko_eur")
                    s.update({k: rec[k] for k in ("r", "pnl_eur", "richtung", "opened_utc", "closed_utc", "grund")})

    def runden_buchen(self) -> None:
        offen = []
        for r in self.st["runden"]:
            if any(s["r"] is None for s in r["stuecke"]):
                offen.append(r)
                continue
            z = runde_fertig(r)
            self.runden_fertig.append(z)
            self.st["summe_r"] = round(float(self.st["summe_r"]) + z["r"], 4)
            self.st["trades"] = int(self.st["trades"]) + 1
            self.ev("Runde fertig", runde=z["id"], seite=z["seite"], stuecke=z["anzahl"], r=z["r"], pnl_eur=z["pnl_eur"])
        self.st["runden"] = offen
        if self.st.get("pausiert") is None and self.st["summe_r"] <= PAUSE_R:
            self.st["pausiert"] = {"seit": self.stamp, "grund": f"Summe R seit Start {self.st['summe_r']} (Grenze "
                                                                f"{PAUSE_R}), zurück nur mit Kirons Entscheidung"}
            self.ev("Pause", grund=self.st["pausiert"]["grund"])

    def sicher(self, s: Stueck, schritt, *args) -> None:
        """Ein Fehler bei einer Startzeit hält die anderen nicht auf und verwirft nie den Zustand. Sonst fände der Bot eine
        eben eröffnete Position im nächsten Lauf nicht mehr als seine eigene. Der Lauf meldet ihn am Ende als rot."""
        try:
            schritt(*args)
        except Exception as err:            # noqa: BLE001
            self.fehler.append(f"{uhr(s.versatz)}: {type(err).__name__}: {str(err)[:200]}")
            s.ev("Fehler im Lauf", fehler=self.fehler[-1])

    def lauf(self, available: float | None) -> None:
        """Erst alle Stücke abgleichen und führen, dann fertige Runden buchen, dann neue Signale."""
        self.teile = [Stueck(self, v) for v in VERSATZ]
        gold = [p for p in self.client.positions() if p.get("market", {}).get("epic") == EPIC]
        for s in self.teile:
            self.sicher(s, s.abgleich, gold)
            self.sicher(s, s.fuehren)
        self.runden_buchen()
        eigene = self.eigene_deals()
        fremde = [p for p in gold if str(p["position"].get("dealId")) not in eigene]
        fremd = sorted(str(p["position"].get("dealId")) for p in fremde)
        if fremd != (self.st.get("fremd") or []):          # nur melden, wenn sich etwas ändert
            self.st["fremd"] = fremd
            if fremd:
                self.ev("fremde Gold-Position auf dem Konto", deals=fremd)
        for s in self.teile:
            self.sicher(s, s.pruefen, gold, fremde, available)
        self.st["stuecke"] = {str(s.versatz): s.st for s in self.teile}
        self.st["zwilling"] = self.stand()
        self.st["stand"] = self.stamp


def run(client, state: dict, now: datetime, send_orders: bool = True, e: dict | None = None,
        bisher: list[dict] | None = None, original: list[dict] | None = None) -> tuple[dict, dict, dict]:
    """Ein Lauf. `bisher` sind die fertigen Runden aus trades.jsonl. Rückgabe: neuer Stand, neue Zeilen je Datei
    (log, stuecke, trades), Blick."""
    from gold.bot import konten
    from suche.demo_bots import eur_rate, quote_from_market

    v = Vier(client, state, now, send_orders, e, bisher, original)
    zeilen = {"log": v.log, "stuecke": v.stuecke_fertig, "trades": v.runden_fertig}
    konto = next((a for a in client.accounts() if KONTO and str(a.get("accountId")) == KONTO), None)
    if konto is None or KONTO.endswith(ab.HAUPT_ENDUNG):
        v.ev("kein Konto", konto=KONTO_NAME)
        text = f"{KONTO_NAME} nicht gefunden, nichts gehandelt"      # auch kein Ausstieg, darum meldet der Lauf rot
        return v.st, zeilen, {"status": text, "fehler": [text]}
    v.andere_gold = sorted(bid for bid, aid in (konten.load().get("zuordnung") or {}).items()
                           if str(aid) == KONTO and "gold" in str(bid).lower() and bid != BOT_ID)
    vorher = client.account_id
    client.switch_account(KONTO)
    try:
        v.q = quote_from_market(client.market(EPIC), None)
        v.q.eur_rate = eur_rate(client, v.q.currency, {})
        v.lauf(ab._num((konto.get("balance") or {}).get("available")))
        return v.st, zeilen, blick_auf(v)
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != KONTO:
                client.switch_account(vorher)


def blick_auf(v: Vier) -> dict:
    """Was der Bot gerade sieht."""
    return {"kurs": round(float(v.q.bid), 2) if v.q else None, "fehler": v.fehler,
            "startzeiten": {str(s.versatz): {"naechste_4h_kerze_endet_utc": str(naechste_grenze(v.now, s.versatz)),
                                             "letzte_pruefung": s.st.get("letzte_pruefung"), **s.blick}
                            for s in v.teile}}


# --------------------------------------------------------------------------------------------------------------------
# Journal und Karte

def uhr(versatz) -> str:
    return f"Start {18 + int(versatz) // 60} Uhr"


def status(st: dict) -> str:
    if st.get("pausiert"):
        return "Pause: " + st["pausiert"]["grund"]
    teile = []
    for v, s in (st.get("stuecke") or {}).items():
        tr = s.get("trade")
        if tr and tr.get("weg_seit"):
            teile.append(f"{uhr(v)}: Position beim Broker zu, der Bot liest den Schlusskurs")
        elif tr:
            teile.append(f"{uhr(v)}: {SEITE[tr['richtung']]} offen ab {tr['entry']:.2f}, Stop {tr['stop']:.2f}, "
                         f"{tr.get('kerzen') or 0} von {ab.ZEIT_KERZEN} Kerzen fertig")
        elif s.get("ungeklaert"):
            teile.append(f"{uhr(v)}: Order gesendet, Bestätigung fehlt, der nächste Lauf sieht nach")
    if teile:
        return ". ".join(teile)
    zuletzt = [s["letzte_pruefung"] for s in (st.get("stuecke") or {}).values() if s.get("letzte_pruefung")]
    if not zuletzt:
        return "kein Stück offen, wartet auf den Schluss der nächsten 4-Std.-Kerze"
    p = max(zuletzt, key=lambda x: x["grenze"])
    return f"kein Stück offen. Letzte Kerze (bis {p['grenze'][:16]} UTC): {p['ergebnis']}"


def zusammenfassung(runden: list[dict], stand: dict) -> dict:
    r = np.array([float(t["r"]) for t in runden], dtype=float)
    pf = gm.gf(r) if len(r) else None
    eur = [t.get("pnl_eur") for t in runden if t.get("pnl_eur") is not None]
    return {"trades": len(r), "pf_r": None if pf is None else round(float(pf), 3), "summe_r": round(float(r.sum()), 2),
            "trefferquote": round(float((r > 0).mean()), 3) if len(r) else None, "summe_eur": round(float(sum(eur)), 2),
            "stuecke": int(sum(int(t.get("anzahl") or 0) for t in runden)), "urteil": stand.get("text")}


def cockpit(st: dict, runden: list[dict], blick: dict) -> dict:
    offen = [{"start": uhr(v), **{k: s["trade"].get(k) for k in ("id", "richtung", "entry", "stop", "size", "dist",
                                                                  "opened_utc", "kerzen")}}
             for v, s in (st.get("stuecke") or {}).items() if s.get("trade")]
    return {"bot": BOT_ID, "name": NAME, "original": ORIGINAL, "konto": KONTO_NAME, "stand": st.get("stand"),
            "start": st.get("start"), "pausiert": st.get("pausiert"), "status": status(st), "regel": REGEL,
            "backtest": TEST, "vorab": str(VORAB.relative_to(ROOT)), "vorab_ok": vorab_ok(), "offen": offen,
            "zusammenfassung": zusammenfassung(runden, st.get("zwilling") or {}), "zwilling": st.get("zwilling"),
            "letzte_trades": runden[-10:], "blick": blick}


def _ohne_zeit(st: dict) -> dict:
    return {k: v for k, v in (st or {}).items() if k not in ("stand", "zwilling")}


def schreiben(st: dict, zeilen: dict, blick: dict, jdir: Path = JDIR, cockpit_pfad: Path = COCKPIT) -> bool:
    """Schreibt Zustand, Log, Stücke, Runden und Karte. Hat sich außer der Uhrzeit nichts geändert, schreibt der Lauf
    nichts."""
    for p in (jdir, cockpit_pfad):
        if p.name in FREMDE_DATEIEN:
            raise RuntimeError(f"{p} gehört einem anderen Bot")
    pfad = jdir / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    if alt is not None and not any(zeilen.values()) and _ohne_zeit(alt) == _ohne_zeit(st) and cockpit_pfad.exists():
        return False
    jdir.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name, rows in zeilen.items():
        if rows:
            with open(jdir / f"{name}.jsonl", "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    runden = sb._lies_jsonl(jdir / "trades.jsonl")
    cockpit_pfad.write_text(json.dumps(cockpit(st, runden, blick), ensure_ascii=False, indent=1, default=str) + "\n",
                            encoding="utf-8")
    return True


def lauf(client, dry_run: bool = False) -> int:
    """Ein Lauf mit schon angemeldetem `client`: Zustand lesen, rechnen, Journal schreiben. Der Bot wechselt in `run`
    selbst auf Account 7 und prüft vor jeder Order, dass Account 7 aktiv ist. Darum kann das Original seine Anmeldung mit
    ihm teilen (gold/ausbruch4h_bot.py, --zwilling-danach)."""
    path = JDIR / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    st, zeilen, blick = run(client, state, datetime.now(timezone.utc), send_orders=not dry_run,
                            bisher=sb._lies_jsonl(JDIR / "trades.jsonl"))
    print(json.dumps({"ereignisse": zeilen["log"], "runden": zeilen["trades"], "status": status(st), "blick": blick},
                     ensure_ascii=False, default=str))
    if not dry_run:
        schreiben(st, zeilen, blick)
    return 1 if blick.get("fehler") else 0


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten, Gold 4-Std.-Ausbruch mit vier Startzeiten übersprungen")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    try:
        return lauf(client, args.dry_run)
    finally:
        with contextlib.suppress(Exception):
            client.logout()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
