"""US100, Ausbruch aus der letzten Stunde vor dem New Yorker Börsenstart, live auf einem Capital.com-DEMOKONTO. Nie echtes Geld.

    python -m suche.us100_vorboerse_bot              # ein Lauf: Orders legen, Trade führen, zum Schluss schließen
    python -m suche.us100_vorboerse_bot --dry-run    # nur rechnen und zeigen, keine Order

Übungs-Bot nach Regel 14 in CLAUDE.md, Kirons Wort vom 25.12.2026 16:38 UTC: "arbeite dann mit den anderen Sachen dann weiter", das sind die
Märkte mit kleinen Handelskosten. Regeln, Rückblick und Urteil stehen in suche/VORAB_us100_vorboerse.yaml. Ohne passende Prüfsumme im
Protokoll öffnet der Bot nichts. KEIN versiegelter Test bestanden.

Regel (Uhrzeiten New York, in Berlin meist sechs Stunden später):
- Spanne = höchstes Hoch und tiefstes Tief von 8:30 Uhr bis zu dem Augenblick, in dem der Bot die Orders legt, rund 9:17 Uhr.
- Vor dem Börsenstart um 9:30 Uhr liegen zwei Stop-Orders beim Broker, Kauf am Hoch (plus Spread) und Verkauf am Tief, gültig bis 15 Uhr.
  Der Stop liegt am anderen Ende der Spanne. Kein Ziel. Nur an ganzen Börsentagen.
- Löst eine aus, löscht der nächste Lauf die andere. Lösen beide zwischen zwei Läufen aus, schließt er die zweite Position sofort.
- Um 16 Uhr ist jeder Trade zu.

Der Bot misst, wie viele Punkte schlechter als geplant der Broker die Stop-Orders ausführt. Der Vorteil lebt von den ersten fünf Minuten
nach dem Börsenstart, und bei rund sechs Punkten wäre er weg. Sind es nach 30 Trades im Mittel mehr als vier, öffnet der Bot nichts mehr.

Account 2, geteilt mit gold-zonen (anderer Markt). Der Bot kennt seine Orders und Positionen an der Deal-ID, an Richtung, Größe und Stop.
Stop-Orders, Schließen, Schlusskurs lesen und Buchen sind die geprüften Teile von suche/tokio_bot.py und suche/krypto4h_bot.py.

Dateien (nur diese schreibt der Bot): journal/us100-vorboerse/{state.json,trades.jsonl,log.jsonl} und journal/us100-vorboerse.json.
Tests: tests/test_us100_vorboerse_bot.py.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import sys
from datetime import datetime, time, timezone
from pathlib import Path

import pandas as pd

from suche import krypto4h_bot as kb
from suche import r6_bots as r6
from suche import spaetmelder_bot as boerse
from suche import tokio_bot as tb

ROOT = Path(__file__).resolve().parents[1]
BOT_ID = "us100-vorboerse"
NAME = "US100 vor dem Börsenstart"
KONTO_NAME = "Account 2"               # geteilt mit gold-zonen
SYM = EPIC = "US100"
AB = "2026-12-28"                      # erster Handelstag, Kirons Wort vom 25.12.2026, 18:03 UTC (früher und gleich ganz)
SPANNE_AB = 8 * 60 + 30                # Minuten New York
LEGEN_AB, LEGEN_BIS = 9 * 60 + 15, 9 * 60 + 29
ORDERS_BIS, SCHLUSS = 15 * 60, 16 * 60
MIN_KERZEN = 7                         # von 9 bis 11 Kerzen zu 5 Minuten, wie im Rückblick
LUFT_PUNKTE = 1.0                      # so weit liegt eine Order mindestens vom Kurs weg, sonst der Mindestabstand des Brokers
RISIKO_EUR = 5.0
MARGE_ANTEIL = 0.4
RUTSCHEN_NACH, RUTSCHEN_MAX = 30, 4.0  # nach so vielen Trades, mehr Punkte im Mittel je Ausführung: Pause
NACH_40, NACH_100 = (40, 0.6), (100, 1.0)      # Trades und Gewinnfaktor, darunter Vorschlag an Kiron, den Bot zu stoppen
VORAB = ROOT / "suche" / "VORAB_us100_vorboerse.yaml"
KEY = "VORAB_us100_vorboerse sha256 "
JDIR = ROOT / "journal" / BOT_ID
COCKPIT = ROOT / "journal" / f"{BOT_ID}.json"
SEITEN = tb.SEITEN
ZWEITE, GEGENORDER = "zweite Order", "Gegenorder"
NAHE_AM_STOP = 0.1                     # Anteil des Stop-Abstands: so nah am Stop gilt ein Schluss durch den Broker als Gegenorder
REGEL = ("Spanne von 8:30 New York bis kurz vor dem Börsenstart. Dann liegen zwei Stop-Orders an beiden Enden, der Stop liegt am anderen Ende, "
         "kein Ziel, um 16 Uhr New York zu. Höchstens ein Ausbruch am Tag, 5 € Risiko.")
TEST = ("Übungs-Bot, kein versiegelter Test bestanden. Rückblick Januar 2024 bis Oktober 2026 760 Trades, Gewinnfaktor 1,18 bei einem Punkt Rutschen "
        "und 1,10 bei drei Punkten. Jeder sechste Lauf mit verschobenen Wochen war so gut, es kann Glück sein.")


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von Account 2 aus journal/konten.json, gesucht nach dem Namen. Nie abgetippt, nie ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


def vorab_ok() -> bool:
    """Passt die Regeldatei zu ihrer Prüfsumme im Protokoll? Nur dann öffnet der Bot etwas."""
    from suche.runde1 import journal_lines, last_value, sha256_text
    return VORAB.exists() and last_value(journal_lines(), KEY) == sha256_text(VORAB.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------------------------------------------------
# Zeit und Spanne (ohne Netz)

def ort(t) -> pd.Timestamp:
    """UTC (ohne Zone) in New Yorker Zeit."""
    return pd.Timestamp(boerse.ny_von(pd.Timestamp(t)).replace(tzinfo=None))


def utc_um(tag: str, minute: int) -> pd.Timestamp:
    """Eine Minute des New Yorker Tages als UTC (ohne Zone)."""
    return boerse.utc_von(tag, time(minute // 60, minute % 60))


def ganzer_boersentag(tag: str) -> bool:
    """Nur Tage, an denen New York bis 16 Uhr handelt, wie im Rückblick. Hinter dem Ende des Kalenders nie."""
    return (pd.Timestamp(tag).year <= boerse.KALENDER_BIS and boerse.handelstag(tag)
            and boerse.schluss_uhr(tag) == time(SCHLUSS // 60, SCHLUSS % 60))


def spanne(bars: pd.DataFrame, tag: str, jetzt: pd.Timestamp, bid: float) -> tuple[float, float] | None:
    """Hoch und Tief seit 8:30 Uhr mit der laufenden Kerze und dem Kurs jetzt. None, wenn Kerzen fehlen oder die letzte zu alt ist."""
    f = bars[(bars.index >= utc_um(tag, SPANNE_AB)) & (bars.index <= jetzt)]
    if len(f) < MIN_KERZEN or f.index[-1] < jetzt - pd.Timedelta(minutes=10):
        return None
    return max(float(f["high"].max()), bid), min(float(f["low"].min()), bid)


def _arbeit(m: dict) -> bool:
    return any(m.get(k) for k in ("trade", "orders", "rest", "versuch", "nachsehen"))


def faellig(st: dict, now: datetime) -> bool:
    """Muss dieser Lauf zu Capital.com? Nur, wenn etwas offen ist oder die Orders des Tages noch fehlen. Das spart Anmeldungen."""
    m = (st.get("maerkte") or {}).get(SYM) or {}
    if _arbeit(m):
        return True
    t = ort(kb._jetzt(now))
    tag = str(t.date())
    return tag >= AB and ganzer_boersentag(tag) and t.hour * 60 + t.minute >= LEGEN_AB and m.get("letzter_tag") != tag


class _BOT:                                 # was suche/r6_bots._aktivitaet vom Bot braucht
    bot_id, epic = BOT_ID, EPIC


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Lauf(tb.Lauf):
    """Ein Lauf auf Account 2. Eigen sind Uhrzeiten, Spanne, die Regel für die zweite Order und das Messen des Rutschens."""

    def __init__(self, client, state: dict, now: datetime, send_orders: bool = True):
        self.client, self.st, self.now, self.send = client, copy.deepcopy(state or {}), kb._jetzt(now), send_orders
        self.stamp = self.now.isoformat(timespec="seconds")
        self.log, self.fertige, self.eigene_zu, self.blick = [], [], set(), {}
        self.aktivitaet_roh: list[dict] = []
        self.q, self.sym, self.epic, self.gebunden = None, SYM, EPIC, 0.0
        for k, v in (("format", 1), ("start", self.stamp), ("summe_r", 0.0), ("trades", 0), ("maerkte", {}),
                     ("rutschen", {"ausfuehrungen": 0, "punkte": 0.0})):
            self.st.setdefault(k, v)
        self.st["maerkte"].setdefault(SYM, {"trade": None})
        self.ort = ort(self.now)
        self.tag = str(self.ort.date())

    def nur_mein_konto(self) -> None:
        if not KONTO or str(self.client.account_id) != KONTO:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    # ---- Buchen ----

    def trade_aus(self, o: dict, seite: str, deal: str, entry: float, stop: float, opened: str, **mehr) -> dict:
        d = SEITEN[seite]
        return {"id": f"{EPIC} {o['tag']} {seite}", "markt": SYM, "epic": EPIC, "richtung": d, "grenze": str(utc_um(o["tag"], LEGEN_AB)),
                "dealId": deal, "size": o["size"], "entry": float(entry), "stop": stop, "stop_plan": o["stop"], "dist": o["dist"],
                "tag": o["tag"], "opened_utc": opened, "satz_nacht": 0.0, "lot": o["lot"], "eur_rate": o["eur_rate"],
                "order_level": o["level"], "rutschen_ein": round(d * (float(entry) - o["level"]), 1), "zweite": bool(o.get("zweite")), **mehr}

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        """Bucht den Trade und misst, wie viele Punkte schlechter als geplant Einstieg und Stop ausgeführt wurden. Account 2 hat kein Hedging.
        Löst die zweite Order aus, kann der Broker damit die erste Position schließen, am selben Kurs wie der Stop. Das ist kein Schluss von Hand."""
        if grund.startswith("beim Broker") and int(tr["richtung"]) * (level - tr["stop_plan"]) <= NAHE_AM_STOP * float(tr["dist"]):
            grund = GEGENORDER
        ein = None if mehr.get("einstieg_geschaetzt") else tr.get("rutschen_ein")
        aus = round(int(tr["richtung"]) * (tr["stop_plan"] - level), 1) if grund in ("stop", GEGENORDER) and not mehr.get("exit_geschaetzt") else None
        super().abschluss(tr, level, grund, wann, tag=tr["tag"], order_level=tr["order_level"], zweite=tr["zweite"], rutschen_ein=ein,
                          rutschen_stop=aus, **mehr)
        x = self.st["rutschen"]
        for punkte in (ein, aus):
            if punkte is not None:
                x["ausfuehrungen"], x["punkte"] = x["ausfuehrungen"] + 1, round(x["punkte"] + punkte, 1)
        mittel = rutschen_mittel(self.st)
        if self.st.get("pausiert") is None and self.st["trades"] >= RUTSCHEN_NACH and mittel is not None and mittel > RUTSCHEN_MAX:
            self.st["pausiert"] = {"seit": self.stamp, "grund": f"Der Broker führt im Mittel {mittel:.1f} Punkte schlechter aus (Grenze "
                                                                f"{RUTSCHEN_MAX:.0f}), zurück nur mit Kirons Entscheidung"}
            self.ev("Pause", grund=self.st["pausiert"]["grund"])

    def zwischen_zwei_laeufen(self, orders: dict, weg: list[str], ohne: str | None = None) -> int:
        """Orders sind weg und haben keine Position: ausgelöst und schon am Stop? Dann bucht der Bot jeden Schluss aus der Kontoaktivität, der
        noch nicht im Journal steht. Wie in suche/tokio_bot.py, hier mit dem Markt dieses Bots."""
        from gold.bot.runner import close_activity
        von = pd.Timestamp(orders["gelegt_utc"]) - pd.Timedelta(minutes=5)
        bekannt = {str(ohne), *(self.mst.get("gebucht") or [])}
        je_deal: dict[str, list[dict]] = {}
        zeilen = r6._aktivitaet(self, _BOT, von, min(self.now, von + pd.Timedelta(hours=23)))
        self.unlesbar = zeilen is None
        for zeile in zeilen or []:
            if str(zeile.get("dealId")) not in bekannt:
                je_deal.setdefault(str(zeile.get("dealId")), []).append(zeile)
        schluesse = []
        for rows in je_deal.values():
            zu = close_activity(rows, None)
            if zu and (zu.get("source") in ("SL", "CLOSE_OUT") or "POSITION_CLOSED" in (zu.get("actions") or []) or zu.get("dealId")):
                schluesse.append((zu, r6._eroeffnungen(rows, zu)))
        offen, n = list(weg), 0
        for zu, auf in sorted(schluesse, key=lambda x: str(x[0].get("dateUTC"))):
            seite = r6._seite(orders, offen, auf, zu) if offen else None
            if seite not in offen:
                continue
            offen.remove(seite)
            o = {**orders[seite], **({"zweite": True} if n else {})}
            self.mst["trade"] = tr = self.trade_aus(o, seite, str(zu.get("dealId")), float(auf[0]["level"]) if auf else o["level"], o["stop"],
                                                    str(r6.utc(auf[0]["dateUTC"])) if auf else orders["gelegt_utc"])
            self.abschluss(tr, float(zu["level"]), "stop" if zu.get("source") == "SL" else f"beim Broker ({zu.get('source')})",
                           kb._zeit(zu.get("dateUTC"), self.now), **({} if auf else {"einstieg_geschaetzt": True}))
            n += 1
        return n

    # ---- Stop-Orders ----

    def position_uebernehmen(self, o: dict, seite: str, pos: dict) -> None:
        self.mst["trade"] = tr = self.trade_aus(o, seite, str(pos.get("dealId")), kb._num(pos.get("level")) or o["level"],
                                                kb._num(pos.get("stopLevel")) or o["stop"], str(r6.utc(pos.get("createdDateUTC") or self.now)))
        self.ev(kb.SEITE[tr["richtung"]] + " ausgelöst", **{k: tr[k] for k in ("id", "dealId", "size", "entry", "stop", "dist", "rutschen_ein",
                                                                            "zweite")})

    def merke_rest(self, orders: dict, seite: str) -> None:
        """Eine Order, die sich nicht löschen ließ. Löst sie noch aus, ist es die zweite, und der Bot schließt sie."""
        self.mst["rest"] = {**orders[seite], "seite": seite, "gelegt_utc": orders["gelegt_utc"], "zweite": True}

    def orders_pruefen(self, hier: list[dict], liegen: dict[str, dict]) -> None:
        """Hat eine unserer Stop-Orders ausgelöst? Dann die Position übernehmen und die andere Order löschen."""
        orders = self.mst.get("orders")
        if not orders:
            return
        da = [s for s in SEITEN if str(orders[s]["dealId"]) in liegen]
        weg = [s for s in SEITEN if s not in da]
        treffer = [(s, p["position"]) for s in SEITEN for p in hier if tb._gehoert(p["position"], orders[s], s)]
        vorbei = self.now >= utc_um(orders["tag"], ORDERS_BIS)
        if treffer:
            seite, pos = treffer[-1]
            andere = "short" if seite == "long" else "long"
            o = orders[seite]
            if andere in weg:               # beide in einem Takt: die erste Position ist schon zu, zuerst buchen
                if not self.zwischen_zwei_laeufen(orders, [andere], ohne=str(pos.get("dealId"))):
                    self.ev("erster Trade nicht in der Kontoaktivität", seite=andere, zeilen=r6._roh_kurz(self.aktivitaet_roh))
                    self.spaeter_nachsehen(orders, [andere], str(pos.get("dealId")))
                o = {**o, "zweite": True}
            self.position_uebernehmen(o, seite, pos)
            if andere in da and not self.loesche(orders[andere], "der erste Ausbruch zählt"):
                self.merke_rest(orders, andere)
        elif weg:
            if not self.zwischen_zwei_laeufen(orders, weg):
                if self.unlesbar or not vorbei:
                    self.spaeter_nachsehen(orders, weg)
                if vorbei:
                    self.tag_fertig("kein Ausbruch bis 15 Uhr New York")
                else:
                    self.ev("Stop-Orders nicht mehr da", weg=weg, zeilen=r6._roh_kurz(self.aktivitaet_roh))
                    self.tag_fertig("Stop-Orders weg, in der Kontoaktivität steht kein Trade dazu")
            for s in da:
                if not self.loesche(orders[s], "der erste Ausbruch zählt"):
                    self.merke_rest(orders, s)
        elif vorbei:
            if [s for s in da if not self.loesche(orders[s], "15 Uhr New York")]:
                return                      # der nächste Lauf versucht es wieder
            self.tag_fertig("kein Ausbruch bis 15 Uhr New York")
        else:
            return
        if self.send:
            self.mst["orders"] = None

    # ---- Führen und Legen ----

    def fuehren(self) -> None:
        """Die zweite Position eines Tages schließt der Bot sofort, jede andere um 16 Uhr New York."""
        tr = self.mst.get("trade")
        if not tr or tr.get("weg_seit"):
            return
        grund = ZWEITE if tr["zweite"] else "zeit" if self.now >= utc_um(tr["tag"], SCHLUSS) else ""
        if grund and not self.q.tradeable:
            return self.warte("Ausstieg fällig, Markt zu")
        if grund:
            self.schliesse(tr, grund)

    def legen(self, fremde: list[dict], available_eur: float | None, nochmal: bool = False) -> None:
        """Einmal am Tag kurz vor dem Börsenstart: Spanne rechnen und zwei Stop-Orders legen. In dieses Fenster fällt nur ein Lauf. Lehnt der
        Broker eine Order ab, versucht derselbe Lauf es darum noch einmal, mit frischem Kurs und dreimal so viel Abstand dazu."""
        minute = self.ort.hour * 60 + self.ort.minute
        if (self.tag < AB or not ganzer_boersentag(self.tag) or minute < LEGEN_AB or self.mst.get("letzter_tag") == self.tag
                or _arbeit(self.mst)):
            return
        if minute >= LEGEN_BIS:
            if self.send:
                self.tag_fertig("verpasst, kein Lauf konnte von 9:15 bis 9:29 Uhr New York Orders legen")
            return
        if not self.q.tradeable:
            return self.warte("Markt zu")
        from suche.demo_bots import frame, quote_from_market
        try:
            bars, _ = frame(self.client.prices(EPIC, "MINUTE_5", 24))
            q = quote_from_market(self.client.market(EPIC), self.q.eur_rate)      # der Kurs nach den Kerzen, damit keine Order schon überholt ist
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            print(f"Kerzen nicht lesbar: {err}")
            return self.warte("Kerzen nicht lesbar")
        self.q = q
        s = spanne(bars, self.tag, self.now, q.bid)
        if s is None:
            return self.warte("Kerzen der Spanne fehlen noch")
        hoch, tief = s
        dec, spread, luft = q.decimals, max(q.offer - q.bid, 0.0), max(LUFT_PUNKTE, q.min_dist) * (3 if nochmal else 1)
        long, short = round(max(hoch, q.bid + luft) + spread, dec), round(min(tief, q.bid - luft), dec)
        dist = long - short
        info = {"hoch": hoch, "tief": tief, "bid": q.bid, "spread": round(spread, dec), "dist": round(dist, dec), "kerzen": len(bars)}
        gruende = []
        if self.st.get("pausiert"):
            gruende.append(self.st["pausiert"]["grund"])
        if not vorab_ok():
            gruende.append("Regeln nicht festgelegt (Prüfsumme im Protokoll fehlt oder passt nicht)")
        if fremde:
            gruende.append("fremde Position auf dem US100 im Konto")
        size, warum = kb.groesse(dist, q, RISIKO_EUR)
        if size is None:
            gruende.append(warum)
        else:
            marge = size * (q.lot or 1) * q.bid * q.margin_pct / 100 / (q.eur_rate or 1)
            info["margin_eur"] = round(marge, 2)
            if available_eur is not None and marge > MARGE_ANTEIL * available_eur:
                gruende.append(f"Margin {marge:.0f} € wäre mehr als {MARGE_ANTEIL:.0%} des freien Gelds")
        if gruende:
            self.ev("Einstieg ausgelassen", gruende=gruende, **info)
            return self.tag_fertig("kein Einstieg: " + "; ".join(gruende), **info)
        plan = {"tag": self.tag, "size": size, "dist": round(dist, 6), "lot": q.lot or 1.0, "eur_rate": q.eur_rate}
        if not self.send:
            self.ev("würde zwei Stop-Orders legen", size=size, long=long, short=short, **info)
            return
        if self.stop_orders(long, short, plan, info) and not nochmal:
            self.legen(fremde, available_eur, nochmal=True)

    def stop_orders(self, long: float, short: float, plan: dict, info: dict) -> bool:
        """Legt beide Orders. True heißt: Der Broker hat eine abgelehnt, und es liegt sicher keine mehr da."""
        self.mst["versuch"] = {**plan, "long": long, "short": short, "gelegt_utc": self.stamp}
        orders: dict = {"tag": self.tag, "gelegt_utc": self.stamp}
        for seite, level, stop in (("long", long, short), ("short", short, long)):
            try:
                self.nur_mein_konto()
                body = {"epic": EPIC, "direction": "BUY" if seite == "long" else "SELL", "size": plan["size"], "level": level, "type": "STOP",
                        "goodTillDate": utc_um(self.tag, ORDERS_BIS).strftime(r6.FMT), "guaranteedStop": False, "stopLevel": stop}
                res = {"dealStatus": None, **(self.client.confirm(self.client._request("POST", "/workingorders", json=body).json()["dealReference"]) or {})}
            except Exception as err:        # noqa: BLE001 - der nächste Lauf räumt auf
                res = {"dealStatus": "FEHLER", "reason": str(err)[:200]}
            if res.get("dealStatus") != "ACCEPTED":
                self.ev("Stop-Order nicht angenommen", seite=seite, grund=res.get("reason"), **info)
                self.warte("Stop-Orders nicht angenommen")
                if "long" in orders and not self.loesche(orders["long"], "die zweite Order fehlt"):
                    self.merke_rest(orders, "long")
                    return False
                if res["dealStatus"] != "REJECTED":
                    return False            # keine Antwort: Der nächste Lauf sieht nach, ob die Order doch liegt
                self.mst["versuch"] = None
                return True
            orders[seite] = {**plan, "dealId": str(r6.deal_id(res)), "level": level, "stop": stop, "ziel": None}
        self.mst["orders"], self.mst["versuch"] = orders, None
        self.tag_fertig("Stop-Orders liegen", **info)
        self.ev("Stop-Orders gelegt", long=long, short=short, size=plan["size"], **info)
        return False


def rutschen_mittel(st: dict) -> float | None:
    """Punkte, die der Broker im Mittel je Ausführung (Einstieg oder Stop) schlechter war als geplant."""
    x = st.get("rutschen") or {}
    return round(x["punkte"] / x["ausfuehrungen"], 2) if x.get("ausfuehrungen") else None


def run(client, state: dict, now: datetime, send_orders: bool = True) -> tuple[dict, list[dict], list[dict], dict]:
    """Ein Lauf. Rückgabe: neuer Stand, Ereignisse, fertige Trades, Blick."""
    from suche.demo_bots import eur_rate, quote_from_market

    lauf = Lauf(client, state, now, send_orders)
    if not KONTO or KONTO.endswith(tb.HAUPT_ENDUNG):
        lauf.ev("kein Konto", konto=KONTO_NAME)
        return lauf.st, lauf.log, [], {"status": f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt"}
    konto = next((a for a in client.accounts() if str(a.get("accountId")) == KONTO), None)
    if konto is None:
        lauf.ev("kein Konto", konto=KONTO_NAME)
        return lauf.st, lauf.log, [], {"status": f"{KONTO_NAME} nicht gefunden, nichts gehandelt"}
    vorher = client.account_id
    client.switch_account(KONTO)
    try:
        lauf.q = quote_from_market(client.market(EPIC), None)
        lauf.q.eur_rate = eur_rate(client, lauf.q.currency, {})
        # Erst die Orders, dann die Positionen: Löst eine dazwischen aus, steht sie in beiden Listen, nie in keiner
        liegen = {str(w.get("dealId")): w for w in r6.arbeitsorders(client, EPIC)}
        hier = [x for x in client.positions() if (x.get("market") or {}).get("epic") == EPIC]
        tr = lauf.mst.get("trade")
        lauf.abgleich([x for x in hier if tr and str(x["position"].get("dealId")) == tr["dealId"]])
        lauf.nachsehen(hier)
        lauf.rest_loeschen(hier, liegen)
        if lauf.mst.get("trade") is None:
            lauf.orders_pruefen(hier, liegen)
        lauf.fuehren()
        tr = lauf.mst.get("trade")
        meine = ({tr["dealId"]} if tr else set()) | lauf.eigene_zu
        lauf.legen([x for x in hier if str(x["position"].get("dealId")) not in meine],
                   kb._num((konto.get("balance") or {}).get("available")))
        lauf.blick.setdefault(SYM, {})["kurs"] = lauf.q.bid
        lauf.st["stand"] = lauf.stamp
        return lauf.st, lauf.log, lauf.fertige, {"markt": EPIC, **lauf.blick[SYM]}
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != KONTO:
                client.switch_account(vorher)


# --------------------------------------------------------------------------------------------------------------------
# Journal

def status(st: dict) -> str:
    m = (st.get("maerkte") or {}).get(SYM) or {}
    tr = m.get("trade")
    if tr:
        return ("Position beim Broker zu, der Bot liest den Schlusskurs" if tr.get("weg_seit") else
                f"{kb.SEITE[tr['richtung']]} offen ab {tr['entry']}, Stop {tr['stop']}, Schluss um 16 Uhr New York")
    if st.get("pausiert"):
        return "Pause: " + st["pausiert"]["grund"]
    if m.get("orders"):
        return f"Stop-Orders liegen, Kauf ab {m['orders']['long']['level']}, Verkauf ab {m['orders']['short']['level']}"
    p = m.get("letzte_pruefung")
    return f"kein Trade offen. {p['tag']}: {p['ergebnis']}" if p else f"startet am {AB}, wartet auf den Börsenstart"


def urteil(alle_trades: list[dict]) -> str:
    """Das Urteil aus VORAB_us100_vorboerse.yaml: nach 40 Trades nur der grobe Check, nach 100 zählt der Gewinnfaktor."""
    r = [float(t["r"]) for t in alle_trades]
    n, stoppen = len(r), "Vorschlag an Kiron: stoppen"
    if n >= NACH_100[0] and ((kb.pf(r[:NACH_100[0]]) or 0) < NACH_100[1] or sum(r[:NACH_100[0]]) <= 0):
        return f"nach {NACH_100[0]} Trades nicht im Plus, {stoppen}"
    if n >= NACH_40[0] and (kb.pf(r[:NACH_40[0]]) or 0) < NACH_40[1]:
        return f"nach {NACH_40[0]} Trades Gewinnfaktor unter {NACH_40[1]}, {stoppen}"
    return f"übt ({n} von {NACH_100[0]} Trades)" if n < NACH_100[0] else f"übt weiter ({n} Trades), Aufstieg nur nach den Prüftagen"


def cockpit(st: dict, alle_trades: list[dict], blick: dict) -> dict:
    tr = ((st.get("maerkte") or {}).get(SYM) or {}).get("trade")
    felder = ("id", "markt", "epic", "richtung", "entry", "stop", "size", "dist", "opened_utc")
    return {"bot": BOT_ID, "name": NAME, "konto": KONTO_NAME, "stand": st.get("stand"), "start": st.get("start"),
            "pausiert": st.get("pausiert"), "status": blick.get("status") or status(st), "regel": REGEL, "backtest": TEST,
            "vorab": f"suche/{VORAB.name}", "vorab_ok": vorab_ok(), "offen": [{k: tr.get(k) for k in felder}] if tr else [],
            "zusammenfassung": {**kb.bewertung(alle_trades), "urteil": urteil(alle_trades)}, "rutschen_punkte": rutschen_mittel(st), "letzte_trades": alle_trades[-10:],
            "blick": blick}


def schreiben(st: dict, log: list[dict], fertige: list[dict], blick: dict, jdir: Path = JDIR, cockpit_pfad: Path = COCKPIT) -> bool:
    """Schreibt Zustand, Log, Trades und Stand. Hat sich außer der Uhrzeit nichts geändert, schreibt der Lauf nichts."""
    pfad = jdir / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    if alt is not None and not log and not fertige and kb._ohne_zeit(alt) == kb._ohne_zeit(st) and cockpit_pfad.exists():
        return False
    jdir.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(st, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    for name, rows in (("log.jsonl", log), ("trades.jsonl", fertige)):
        if rows:
            with open(jdir / name, "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows)
    cockpit_pfad.write_text(json.dumps(cockpit(st, tb.sb._lies_jsonl(jdir / "trades.jsonl"), blick), ensure_ascii=False, indent=1,
                                       default=str) + "\n", encoding="utf-8")
    return True


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print(f"Keine Capital.com-Zugangsdaten, {NAME} übersprungen")
        return 0
    path = JDIR / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    now = datetime.now(timezone.utc)
    if not faellig(state, now) and not args.dry_run:
        print(f"{NAME}: nichts zu tun, {status(state)}")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    try:
        st, log, fertige, blick = run(client, state, now, send_orders=not args.dry_run)
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    print(json.dumps({"ereignisse": log, "fertig": fertige, "status": status(st), "blick": blick}, ensure_ascii=False, default=str))
    if not args.dry_run:
        schreiben(st, log, fertige, blick)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
