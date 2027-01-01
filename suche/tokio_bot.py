"""Dollar/Yen, erster Ausbruch aus der Tokio-Spanne, live auf einem Capital.com-DEMOKONTO. Nie echtes Geld.

    python -m suche.tokio_bot              # ein Lauf: Orders legen, Trades führen, zum Schluss schließen
    python -m suche.tokio_bot --dry-run    # nur rechnen und zeigen, keine Order

Kirons Auftrag vom 22.12.2026 17:58 UTC: "Die mit 1,17 und 1,19 sehen auch gut. Da kannst du versuchen, weiter zu
researchen und gucken, wie du die eventuell auch verbessern könntest." Regeln, Test und Urteil stehen in
suche/VORAB_tokio_usdjpy_bot.yaml. Ohne passende Prüfsumme im Protokoll öffnet der Bot nichts.

Regel (Uhrzeiten sind Broker-Zeit, das ist die Zeit in Athen, eine Stunde vor Berlin):
- Spanne = höchstes Hoch und tiefstes Tief von 2 bis 6 Uhr, Montag bis Freitag. Ist sie breiter als 0,85 % oder fehlen zu
  viele Kerzen, gibt es an diesem Tag keinen Trade.
- Ab 6 Uhr liegen zwei Stop-Orders beim Broker, Kauf am Hoch (plus Spread) und Verkauf am Tief, gültig bis 19 Uhr. Der
  Stop liegt am anderen Ende der Spanne. Kein Ziel.
- Löst eine aus, wird die andere gelöscht. Es zählt nur der erste Ausbruch des Tages.
- Um 20 Uhr ist jeder Trade zu.

Live-Ausführung im 15-Minuten-Takt:
- Der Lauf um 6:01 legt die Orders, spätestens ein Lauf bis 6:45 Uhr. Steht der Kurs dann schon außerhalb der Spanne,
  kauft oder verkauft der Bot sofort zum Markt, mit demselben Stop.
- Die zweite Order verschwindet erst im nächsten Lauf. Lösen beide in denselben 15 Minuten aus, sind es zwei Trades, und
  beide stehen im Journal. suche/tokio_gegenprobe.py spielt den Bot gegen die Kurse des Tests nach. Er macht dieselben 703
  Trades und vier solche dazu, Gewinnfaktor 1,23 statt 1,25.
- Account 7, geteilt mit welt-ausbruch4h, williams-us und gold-ausbruch4h-vier (andere Märkte). Der Bot kennt seine
  Positionen an der Deal-ID. Liegt eine fremde Position auf USD/JPY, öffnet er nichts.
- Schließen, Schlusskurs lesen und Buchen übernimmt er vom Krypto-Bot (suche/krypto4h_bot.Lauf).
- Er schreibt nur journal/tokio-usdjpy/ und journal/tokio-usdjpy.json.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from gold import short_bot as sb
from suche import krypto4h_bot as kb
from suche import r6_bots as r6

ROOT = Path(__file__).resolve().parents[1]
BOT_ID = "tokio-usdjpy"
NAME = "Tokio-Ausbruch USD/JPY"
KONTO_NAME = "Account 7"               # geteilt mit welt-ausbruch4h, williams-us und gold-ausbruch4h-vier
HAUPT_ENDUNG = sb.HAUPT_ENDUNG
SYM = EPIC = "USDJPY"
MAERKTE = {SYM: EPIC}
ORT = "Europe/Athens"
SPANNE_VON, SPANNE_BIS = 2, 6          # Stunden Broker-Zeit
ORDERS_BIS, SCHLUSS = 19, 20
FRIST_MIN = 45                         # so lange nach 6 Uhr darf ein Lauf die Orders noch legen
MAX_SPANNE = 0.0085
MIN_KERZEN = 12                        # von 16 Viertelstunden (70 % wie im Test)
RISIKO_EUR = 5.0
MAX_RISIKO_FAKTOR = 2.0
MARGE_ANTEIL = 0.4
VORAB = ROOT / "suche" / "VORAB_tokio_usdjpy_bot.yaml"
KEY = "VORAB_tokio_usdjpy_bot sha256 "
JDIR = ROOT / "journal" / BOT_ID
COCKPIT = ROOT / "journal" / f"{BOT_ID}.json"
SEITE = kb.SEITE
SEITEN = {"long": 1, "short": -1}
REGEL = ("Erster Ausbruch aus der Spanne von 2 bis 6 Uhr Broker-Zeit (1 bis 5 Uhr in Berlin). Stop am anderen Ende der "
         "Spanne, kein Ziel, um 20 Uhr Broker-Zeit zu. Höchstens ein Ausbruch am Tag, 5 € Risiko.")
TEST = ("Test bestanden: Januar 2024 bis Oktober 2026 703 Trades, Gewinnfaktor 1,25, mit 1,5-fachen Kosten 1,18, Hälften "
        "1,29 und 1,21, 2026 allein 1,03. 2015 bis 2023 2.243 Trades, 1,11. Auf zehn anderen Währungspaaren verliert "
        "dieselbe Regel.")


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von Account 7 aus journal/konten.json, gesucht nach dem Namen. Leer, wenn es das Konto dort
    nicht genau einmal gibt. Die Nummer wird nie abgetippt und nie ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


def vorab_ok() -> bool:
    """Passt die Regeldatei zu ihrer Prüfsumme im Protokoll? Nur dann öffnet der Bot etwas."""
    from suche.runde1 import journal_lines, last_value, sha256_text
    return VORAB.exists() and last_value(journal_lines(), KEY) == sha256_text(VORAB.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------------------------------------------------
# Zeit, Spanne, Größe (ohne Netz)

def ort(t) -> pd.Timestamp:
    """UTC (ohne Zone) in Broker-Zeit."""
    return pd.Timestamp(t).tz_localize("UTC").tz_convert(ORT).tz_localize(None)


def utc_um(tag: str, stunde: int) -> pd.Timestamp:
    """Eine volle Stunde Broker-Zeit an diesem Tag als UTC (ohne Zone)."""
    return (pd.Timestamp(tag) + pd.Timedelta(hours=stunde)).tz_localize(ORT).tz_convert("UTC").tz_localize(None)


def spanne(bars: pd.DataFrame, tag: str) -> tuple[float, float] | None:
    """Hoch und Tief der Viertelstunden von 2 bis 6 Uhr Broker-Zeit. None, wenn zu viele Kerzen fehlen."""
    f = bars[(bars.index >= utc_um(tag, SPANNE_VON)) & (bars.index < utc_um(tag, SPANNE_BIS))]
    if len(f) < MIN_KERZEN:
        return None
    return float(f["high"].max()), float(f["low"].min())


def groesse(dist: float, q) -> tuple[float | None, str]:
    """Größe für RISIKO_EUR bis zum Stop, abgerundet auf die Schrittweite, mindestens die kleinste Größe."""
    if not q.eur_rate or not dist > 0:
        return None, "kein Kurs EUR zum Yen oder kein Stop-Abstand"
    lot, step = q.lot or 1.0, q.size_step or q.min_size
    size = round(max(math.floor(round(RISIKO_EUR * q.eur_rate / (dist * lot) / step, 9)) * step, q.min_size), 8)
    risiko = size * lot * dist / q.eur_rate
    if risiko > MAX_RISIKO_FAKTOR * RISIKO_EUR:
        return None, f"kleinste Größe zu grob ({risiko:.2f} € Risiko statt {RISIKO_EUR:.0f} €)"
    return size, ""


def faellig(st: dict, now: datetime) -> bool:
    """Muss dieser Lauf zu Capital.com? Nur, wenn etwas offen ist oder der Tag ab 6 Uhr Broker-Zeit noch keinen Eintrag hat.
    Sonst spart er sich die Anmeldung, Capital.com begrenzt ihre Zahl."""
    m = (st.get("maerkte") or {}).get(SYM) or {}
    if any(m.get(k) for k in ("trade", "orders", "rest", "versuch", "ungeklaert", "nachsehen")):
        return True
    t = ort(kb._jetzt(now))
    return t.weekday() < 5 and t.hour >= SPANNE_BIS and m.get("letzter_tag") != str(t.date())


def _gehoert(pos: dict, o: dict, seite: str) -> bool:
    """Ist diese Position aus unserer Stop-Order entstanden? Capital.com gibt ihr eine neue Deal-ID, darum zählen Richtung,
    Größe und Stop."""
    gleich = pos.get("direction") == ("BUY" if SEITEN[seite] > 0 else "SELL")
    return gleich and abs((kb._num(pos.get("size")) or 0) - o["size"]) < 1e-9 and (
        abs((kb._num(pos.get("stopLevel")) or o["stop"]) - o["stop"]) < 0.005)


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Lauf(kb.Lauf):
    """Ein Lauf auf Account 7. Schließen, Schlusskurs, Buchen und Abgleich sind die geprüften Teile des Krypto-Bots."""
    unlesbar = False                       # war die Kontoaktivität beim letzten Blick nicht lesbar?

    def __init__(self, client, state: dict, now: datetime, send_orders: bool = True):
        self.client, self.st, self.now, self.send = client, copy.deepcopy(state or {}), kb._jetzt(now), send_orders
        self.stamp = self.now.isoformat(timespec="seconds")
        self.log, self.fertige, self.eigene_zu, self.blick = [], [], set(), {}
        self.aktivitaet_roh: list[dict] = []
        self.q, self.sym, self.epic, self.gebunden = None, SYM, EPIC, 0.0
        for k, v in (("format", 1), ("start", self.stamp), ("summe_r", 0.0), ("trades", 0), ("maerkte", {})):
            self.st.setdefault(k, v)
        self.st["maerkte"].setdefault(SYM, {"trade": None})
        self.ort = ort(self.now)
        self.tag = str(self.ort.date())

    def nur_mein_konto(self) -> None:
        if not KONTO or str(self.client.account_id) != KONTO:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    def ereignis(self, bot, event: str, **kw) -> None:                     # so ruft suche/r6_bots das Log
        self.ev(event, **kw)

    def tag_fertig(self, ergebnis: str, **kw) -> None:
        self.mst["letzter_tag"] = self.tag
        self.mst["letzte_pruefung"] = {"tag": self.tag, "ergebnis": ergebnis, **kw}

    # ---- Stop-Orders ----

    def loesche(self, o: dict, warum: str) -> bool:
        if not self.send:
            return False
        try:
            self.nur_mein_konto()
            r6.loesche_order(self.client, o["dealId"])
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            self.ev("Stop-Order nicht gelöscht", dealId=o["dealId"], warum=warum, fehler=str(err)[:200])
            return False
        return True

    def trade_aus(self, o: dict, seite: str, deal: str, entry: float, stop: float, opened: str, **mehr) -> dict:
        d = SEITEN[seite]
        return {"id": f"{EPIC} {o['tag']} {seite}", "markt": SYM, "epic": EPIC, "richtung": d,
                "grenze": str(utc_um(o["tag"], SPANNE_BIS)), "dealId": deal, "size": o["size"], "entry": float(entry),
                "stop": stop, "dist": o["dist"], "tag": o["tag"], "opened_utc": opened, "satz_nacht": 0.0,
                "lot": o["lot"], "eur_rate": o["eur_rate"], "order_level": o.get("level"),
                "rutschen_pips": round(d * (float(entry) - o["level"]) * 100, 1) if o.get("level") else None, **mehr}

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        super().abschluss(tr, level, grund, wann, **mehr)
        self.mst["gebucht"] = [*(self.mst.get("gebucht") or []), str(tr["dealId"])][-10:]

    def zwischen_zwei_laeufen(self, orders: dict, weg: list[str], ohne: str | None = None) -> int:
        """Orders sind weg und haben keine Position: ausgelöst und schon am Stop? Dann bucht der Bot jeden Schluss aus der
        Kontoaktivität, der noch nicht im Journal steht. Lösen beide Orders in einem Takt aus, sind das zwei Trades."""
        from gold.bot.runner import close_activity
        von = pd.Timestamp(orders["gelegt_utc"]) - pd.Timedelta(minutes=5)
        bekannt = {str(ohne), *(self.mst.get("gebucht") or [])}
        je_deal: dict[str, list[dict]] = {}
        bis = min(self.now, von + pd.Timedelta(hours=23))    # mehr als einen Tag am Stück gibt Capital.com nicht her
        zeilen = r6._aktivitaet(self, _BOT, von, bis)
        self.unlesbar = zeilen is None
        for zeile in zeilen or []:
            if str(zeile.get("dealId")) not in bekannt:
                je_deal.setdefault(str(zeile.get("dealId")), []).append(zeile)
        schluesse = []
        for rows in je_deal.values():
            zu = close_activity(rows, None)
            klar = zu and (zu.get("source") in ("SL", "CLOSE_OUT") or "POSITION_CLOSED" in (zu.get("actions") or []))
            if klar or (zu and zu.get("dealId")):         # zwei Zeilen USER zu einer Deal-ID: Eröffnung und Schluss
                schluesse.append((zu, r6._eroeffnungen(rows, zu)))
        offen, n = list(weg), 0
        for zu, auf in sorted(schluesse, key=lambda x: str(x[0].get("dateUTC"))):
            if not offen:
                break
            seite = r6._seite(orders, offen, auf, zu)
            if seite not in offen:
                continue
            offen.remove(seite)
            o = orders[seite]
            self.mst["trade"] = tr = self.trade_aus(
                o, seite, str(zu.get("dealId")), float(auf[0]["level"]) if auf else o["level"], o["stop"],
                str(r6.utc(auf[0]["dateUTC"])) if auf else orders["gelegt_utc"])
            self.abschluss(tr, float(zu["level"]),
                           "stop" if zu.get("source") == "SL" else f"beim Broker ({zu.get('source')})",
                           kb._zeit(zu.get("dateUTC"), self.now), **({} if auf else {"einstieg_geschaetzt": True}))
            n += 1
        return n

    def position_uebernehmen(self, o: dict, seite: str, pos: dict) -> None:
        self.mst["trade"] = tr = self.trade_aus(
            o, seite, str(pos.get("dealId")), kb._num(pos.get("level")) or o["level"],
            kb._num(pos.get("stopLevel")) or o["stop"], str(r6.utc(pos.get("createdDateUTC") or self.now)))
        self.ev(SEITE[tr["richtung"]] + " ausgelöst", **{k: tr[k] for k in ("id", "dealId", "size", "entry", "stop",
                                                                         "dist", "rutschen_pips")})

    def spaeter_nachsehen(self, orders: dict, seiten: list[str], ohne: str | None = None) -> None:
        """Eine Order ist weg, aber der Bot sieht weder ihre Position noch ihren Schluss. Die nächsten Läufe sehen noch einmal nach."""
        if self.send:
            self.mst["nachsehen"] = {"orders": orders, "seiten": list(seiten), "ohne": ohne, "seit": self.stamp, "tag": self.tag}

    def nachsehen(self, hier: list[dict]) -> None:
        """Liegt die Position jetzt da, führt der Bot sie. Steht der Schluss jetzt in der Kontoaktivität, bucht er ihn. Nach einer Stunde mit
        lesbarer Kontoaktivität oder am nächsten Tag hört er auf zu suchen."""
        n = self.mst.get("nachsehen")
        if not n:
            return
        offen, self.mst["trade"] = self.mst.get("trade"), None
        kennt = {str(n["ohne"]), str((offen or {}).get("dealId")), *(self.mst.get("gebucht") or [])}
        pos = [(s, p["position"]) for s in n["seiten"] for p in hier
               if str(p["position"].get("dealId")) not in kennt and _gehoert(p["position"], n["orders"][s], s)]
        if pos and not offen:
            seite, p = pos[0]
            o, deal, andere = n["orders"][seite], str(p.get("dealId")), [s for s in n["seiten"] if s != seite]
            # Fehlt auch die andere Order, löste sie vorher aus und ist schon zu: erst buchen, und diese Position ist die zweite (wie orders_pruefen)
            gefunden = not andere or bool(self.zwischen_zwei_laeufen(n["orders"], andere, ohne=deal))
            self.position_uebernehmen({**o, "zweite": True} if andere and (gefunden or n["orders"][andere[0]]["dealId"]) else o, seite, p)
            n.update(seiten=andere or n["seiten"], ohne=deal)
        else:
            gefunden = self.zwischen_zwei_laeufen(n["orders"], n["seiten"], ohne=n["ohne"])
            self.mst["trade"] = offen
        if self.send and (gefunden or self.tag != n["tag"]
                          or not self.unlesbar and self.now - pd.Timestamp(n["seit"]) >= kb.SCHLUSS_WARTEN):
            self.mst["nachsehen"] = None

    def merke_rest(self, orders: dict, seite: str) -> None:
        self.mst["rest"] = {**orders[seite], "seite": seite, "gelegt_utc": orders["gelegt_utc"]}

    def orders_pruefen(self, hier: list[dict], liegen: dict[str, dict]) -> None:
        """Hat eine unserer Stop-Orders ausgelöst? Dann die Position übernehmen und die andere Order löschen."""
        orders = self.mst.get("orders")
        if not orders:
            return
        da = [s for s in SEITEN if str(orders[s]["dealId"]) in liegen]
        weg = [s for s in SEITEN if s not in da]
        treffer = [(s, p["position"]) for s in SEITEN for p in hier if _gehoert(p["position"], orders[s], s)]
        if treffer:
            seite, pos = treffer[-1]
            andere = "short" if seite == "long" else "long"
            ohne = str(pos.get("dealId"))   # beide in einem Takt: die erste Position ist schon zu, zuerst buchen
            if andere in weg and not self.zwischen_zwei_laeufen(orders, [andere], ohne=ohne):
                self.spaeter_nachsehen(orders, [andere], ohne)
            self.position_uebernehmen(orders[seite], seite, pos)
            if andere in da and not self.loesche(orders[andere], "der erste Ausbruch zählt"):
                self.merke_rest(orders, andere)
        elif weg:
            if not self.zwischen_zwei_laeufen(orders, weg):
                vorbei = self.now >= utc_um(orders["tag"], ORDERS_BIS)
                if self.unlesbar or not vorbei:
                    self.spaeter_nachsehen(orders, weg)
                if vorbei:
                    self.tag_fertig("kein Ausbruch bis 19 Uhr Broker-Zeit")
                else:
                    self.ev("Stop-Orders nicht mehr da", weg=weg, grund="beim Broker gelöscht")
            for s in da:
                if not self.loesche(orders[s], "der erste Ausbruch zählt"):
                    self.merke_rest(orders, s)
        elif self.now >= utc_um(orders["tag"], ORDERS_BIS):
            offen = [s for s in da if not self.loesche(orders[s], "19 Uhr Broker-Zeit")]
            if offen:
                return                      # der nächste Lauf versucht es wieder
            self.tag_fertig("kein Ausbruch bis 19 Uhr Broker-Zeit")
        else:
            return
        if self.send:
            self.mst["orders"] = None

    def rest_loeschen(self, hier: list[dict], liegen: dict[str, dict]) -> None:
        """Eine Order, die sich im letzten Lauf nicht löschen ließ, und Orders ohne Bestätigung aus einem alten Versuch.
        Hat der Rest inzwischen doch ausgelöst, führt der Bot auch diesen Trade zu Ende."""
        rest = self.mst.get("rest")
        if rest and str(rest["dealId"]) in liegen:
            if self.loesche(rest, "Rest vom letzten Lauf"):
                self.mst["rest"] = None
        elif rest and self.mst.get("trade") is None:         # vorher steht noch der andere Trade im Buch
            seite, gebucht = rest["seite"], set(self.mst.get("gebucht") or [])
            pos = [p["position"] for p in hier if str(p["position"].get("dealId")) not in gebucht
                   and _gehoert(p["position"], rest, seite)]
            if pos:
                self.position_uebernehmen(rest, seite, pos[0])
            else:
                einzeln = {seite: rest, "gelegt_utc": rest["gelegt_utc"]}
                if not self.zwischen_zwei_laeufen(einzeln, [seite]) and self.unlesbar:
                    self.spaeter_nachsehen(einzeln, [seite])
            if self.send:
                self.mst["rest"] = None
        v = self.mst.get("versuch")
        if v and not self.mst.get("orders"):
            orders = {"gelegt_utc": v["gelegt_utc"]}
            for seite, andere in (("long", "short"), ("short", "long")):
                orders[seite] = {**v, "dealId": "", "level": v[seite], "stop": v[andere]}
            for deal, w in liegen.items():
                seite = "long" if w.get("direction") == "BUY" else "short"
                if (abs((kb._num(w.get("orderLevel")) or 0) - v[seite]) < 0.005
                        and abs((kb._num(w.get("orderSize")) or 0) - v["size"]) < 1e-9
                        and not self.loesche({"dealId": deal}, "Order ohne Bestätigung")):
                    return                       # der nächste Lauf versucht es wieder, bis dahin legt der Bot nichts
            treffer = [(x, p["position"]) for x in SEITEN for p in hier if self.mst.get("trade") is None
                       and str(p["position"].get("dealId")) not in set(self.mst.get("gebucht") or [])
                       and _gehoert(p["position"], orders[x], x)]
            if treffer:
                self.position_uebernehmen(orders[treffer[0][0]], *treffer[0])
            if treffer or self.zwischen_zwei_laeufen(orders, list(SEITEN)):
                self.tag_fertig("Order ohne Bestätigung hat ausgelöst")
            elif self.unlesbar:
                self.spaeter_nachsehen(orders, list(SEITEN))
            if self.send:
                self.mst["versuch"] = None

    # ---- Führen und Legen ----

    def fuehren(self) -> None:
        tr = self.mst.get("trade")
        if not tr or tr.get("weg_seit") or self.now < utc_um(tr["tag"], SCHLUSS):
            return
        if not self.q.tradeable:
            return self.warte("Ausstieg fällig, Markt zu")
        self.schliesse(tr, "zeit")

    def legen(self, fremde: list[dict], available_eur: float | None) -> None:
        """Einmal am Tag ab 6 Uhr Broker-Zeit: Spanne rechnen, zwei Stop-Orders legen oder den Ausbruch nachholen."""
        minute = self.ort.hour * 60 + self.ort.minute - SPANNE_BIS * 60
        if (self.ort.weekday() >= 5 or minute < 0 or self.mst.get("letzter_tag") == self.tag
                or self.mst.get("trade") or self.mst.get("orders") or self.mst.get("rest")
                or self.mst.get("versuch")):
            return
        if minute >= FRIST_MIN:
            if self.send:
                self.tag_fertig("verpasst, kein Lauf konnte bis 6:45 Uhr Broker-Zeit Orders legen")
            return
        q = self.q
        if not q.tradeable:
            return self.warte("Markt zu")
        try:
            bars, _ = r6.kerzen(self.client, EPIC, "MINUTE_15", 60, self.now)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            print(f"Kerzen nicht lesbar: {err}")
            return self.warte("Kerzen nicht lesbar")
        letzte = utc_um(self.tag, SPANNE_BIS) - pd.Timedelta(minutes=15)
        s = spanne(bars, self.tag)
        if s is None or not len(bars) or bars.index[-1] < letzte:
            return self.warte("Kerzen der Spanne fehlen noch")
        hoch, tief = s
        dec, spread = q.decimals, max(q.offer - q.bid, 0.0)
        info = {"hoch": hoch, "tief": tief, "spanne_pct": round((hoch - tief) / tief * 100, 3), "spread": round(spread, dec)}
        if hoch <= tief or (hoch - tief) / tief > MAX_SPANNE:
            self.ev("kein Trade heute", grund="Spanne breiter als 0,85 %", **info)
            return self.tag_fertig("Spanne breiter als 0,85 %", **info)
        gruende = []
        if self.st.get("pausiert"):
            gruende.append(self.st["pausiert"]["grund"])
        if not vorab_ok():
            gruende.append("Regeln nicht festgelegt (Prüfsumme im Protokoll fehlt oder passt nicht)")
        if fremde:
            gruende.append("fremde Position auf USD/JPY im Konto")
        long, short = round(hoch + spread, dec), round(tief, dec)
        raus = "long" if q.bid >= hoch else "short" if q.bid <= tief else None
        # Abstand vom geplanten Einstieg bis zum Stop am anderen Ende
        dist = {None: long - short, "long": q.offer - short, "short": long - q.bid}[raus]
        size, warum = groesse(dist, q)
        if size is None:
            gruende.append(warum)
        else:
            marge = size * (q.lot or 1) * q.bid * q.margin_pct / 100 / (q.eur_rate or 1)
            info["margin_eur"] = round(marge, 2)
            if available_eur is not None and marge > MARGE_ANTEIL * available_eur:
                gruende.append(f"Margin {marge:.0f} € wäre mehr als {MARGE_ANTEIL:.0%} des freien Gelds")
        if dist < q.min_dist:
            gruende.append("Stop näher als der Mindestabstand des Brokers")
        if gruende:
            self.ev("Einstieg ausgelassen", gruende=gruende, **info)
            return self.tag_fertig("kein Einstieg: " + "; ".join(gruende), **info)
        plan = {"tag": self.tag, "size": size, "dist": round(dist, 6), "lot": q.lot or 1.0, "eur_rate": q.eur_rate}
        if not self.send:
            self.ev("würde " + (f"den Ausbruch nachholen ({raus})" if raus else "zwei Stop-Orders legen"), size=size, **info)
            return
        if raus:
            return self.nachholen(raus, short if raus == "long" else long, plan, info)
        self.stop_orders(long, short, plan, info)

    def stop_orders(self, long: float, short: float, plan: dict, info: dict) -> None:
        bis = utc_um(self.tag, ORDERS_BIS)
        self.mst["versuch"] = {**plan, "long": long, "short": short, "gelegt_utc": self.stamp}
        orders: dict = {"tag": self.tag, "gelegt_utc": self.stamp}
        for seite, level, stop in (("long", long, short), ("short", short, long)):
            try:
                self.nur_mein_konto()
                body = {"epic": EPIC, "direction": "BUY" if seite == "long" else "SELL", "size": plan["size"],
                        "level": level, "type": "STOP", "goodTillDate": bis.strftime(r6.FMT), "guaranteedStop": False,
                        "stopLevel": stop}
                ref = self.client._request("POST", "/workingorders", json=body).json()["dealReference"]
                res = self.client.confirm(ref) or {}
            except Exception as err:        # noqa: BLE001 - der nächste Lauf räumt auf und versucht es wieder
                res = {"dealStatus": "FEHLER", "reason": str(err)[:200]}
            if res.get("dealStatus") != "ACCEPTED":
                self.ev("Stop-Order nicht angenommen", seite=seite, grund=res.get("reason"), **info)
                if "long" in orders and not self.loesche(orders["long"], "die zweite Order fehlt"):
                    self.merke_rest(orders, "long")
                return self.warte("Stop-Orders nicht angenommen")
            orders[seite] = {**plan, "dealId": str(r6.deal_id(res)), "level": level, "stop": stop, "ziel": None}
        # Neue Orders mit denselben Kursen: Löst eine aus, gehört ihre Position zu ihnen und nicht zu einem alten Versuch (nachsehen)
        self.mst["orders"], self.mst["versuch"], self.mst["nachsehen"] = orders, None, None
        self.tag_fertig("Stop-Orders liegen", **info)
        self.ev("Stop-Orders gelegt", long=long, short=short, size=plan["size"], **info)

    def nachholen(self, seite: str, stop: float, plan: dict, info: dict) -> None:
        """Der Kurs steht schon außerhalb der Spanne: sofort zum Markt, höchstens eine Order am Tag."""
        self.tag_fertig("Ausbruch nachgeholt", **info)
        self.mst["nachsehen"] = None        # wie in stop_orders
        d = SEITEN[seite]
        vorher = {str(x["position"].get("dealId")) for x in self.client.positions()}
        offen = {**plan, "richtung": d, "stop": stop, "seite": seite, "seit": self.stamp, "vorher": sorted(vorher),
                 "grenze": str(utc_um(self.tag, SPANNE_BIS))}
        try:
            self.nur_mein_konto()
            res = r6.markt_order(self.client, EPIC, d, plan["size"], stop_level=stop)
        except Exception as err:            # noqa: BLE001 - kein zweiter Versuch, der nächste Lauf sucht die Position
            self.mst["ungeklaert"] = offen
            return self.ev("Order ohne Bestätigung", seite=seite, fehler=str(err)[:200], **info)
        if res.get("dealStatus") != "ACCEPTED":
            self.ev("Order abgelehnt", seite=seite, grund=res.get("reason"), **info)
            return self.tag_fertig(f"Order abgelehnt ({res.get('reason')})", **info)
        neu = [x["position"] for x in self.client.positions() if (x.get("market") or {}).get("epic") == EPIC
               and str(x["position"].get("dealId")) not in vorher]
        # Oben in der Bestätigung steht die Nummer der Order, unter affectedDeals die der Position (Fehler des Bündels am
        # 26.11.2026). Zeigt die Liste die Position noch nicht, gilt darum zuerst affectedDeals.
        deal = (res.get("affectedDeals") or [{}])[0].get("dealId") or res.get("dealId")
        self.uebernehmen(neu[0] if len(neu) == 1 else {"dealId": deal, "level": res.get("level")}, offen, self.stamp)

    def uebernehmen(self, p: dict, plan: dict, opened_utc: str) -> None:
        """Marktorder vom Nachholen (auch ohne Bestätigung, gerufen aus kb.Lauf.abgleich)."""
        level = kb._num(p.get("level")) or (self.q.offer if plan["richtung"] > 0 else self.q.bid)
        self.mst["trade"] = tr = self.trade_aus(plan, plan["seite"], str(p.get("dealId")), level,
                                                kb._num(p.get("stopLevel")) or plan["stop"], opened_utc, nachgeholt=True)
        self.ev(SEITE[tr["richtung"]] + " nachgeholt", **{k: tr[k] for k in ("id", "dealId", "size", "entry", "stop", "dist")})


class _BOT:                                 # was suche/r6_bots._aktivitaet vom Bot braucht
    bot_id, epic = BOT_ID, EPIC


def run(client, state: dict, now: datetime, send_orders: bool = True) -> tuple[dict, list[dict], list[dict], dict]:
    """Ein Lauf. Rückgabe: neuer Stand, Ereignisse, fertige Trades, Blick."""
    from suche.demo_bots import eur_rate, quote_from_market

    lauf = Lauf(client, state, now, send_orders)
    if not KONTO or KONTO.endswith(HAUPT_ENDUNG):
        lauf.ev("kein Konto", konto=KONTO_NAME)
        return lauf.st, lauf.log, [], {"status": f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt"}
    konto = next((a for a in client.accounts() if str(a.get("accountId")) == KONTO), None)
    if konto is None:
        lauf.ev("kein Konto", konto=KONTO_NAME)
        return lauf.st, lauf.log, [], {"status": f"{KONTO_NAME} nicht gefunden, nichts gehandelt"}
    vorher = client.account_id
    client.switch_account(KONTO)
    try:
        lauf.q = q = quote_from_market(client.market(EPIC), None)
        q.eur_rate = eur_rate(client, q.currency, {})
        # Erst die Orders, dann die Positionen: Löst eine dazwischen aus, steht sie in beiden Listen, nie in keiner
        liegen = {str(w.get("dealId")): w for w in r6.arbeitsorders(client, EPIC)}
        hier = [x for x in client.positions() if (x.get("market") or {}).get("epic") == EPIC]
        tr = lauf.mst.get("trade")
        eigene = [x for x in hier if tr and str(x["position"].get("dealId")) == tr["dealId"]]
        unklar = lauf.mst.get("ungeklaert")
        if unklar:
            eigene = [x for x in hier if str(x["position"].get("dealId")) not in set(unklar["vorher"])]
        lauf.abgleich(eigene)
        lauf.nachsehen(hier)
        lauf.rest_loeschen(hier, liegen)
        if lauf.mst.get("trade") is None:
            lauf.orders_pruefen(hier, liegen)
        lauf.fuehren()
        tr = lauf.mst.get("trade")
        meine = ({tr["dealId"]} if tr else set()) | lauf.eigene_zu
        fremde = [x for x in hier if str(x["position"].get("dealId")) not in meine]
        lauf.legen(fremde, kb._num((konto.get("balance") or {}).get("available")))
        lauf.blick.setdefault(SYM, {})["kurs"] = q.bid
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
        return (f"{SEITE[tr['richtung']]} offen ab {tr['entry']}, Stop {tr['stop']}, Schluss um 20 Uhr Broker-Zeit"
                if not tr.get("weg_seit") else "Position beim Broker zu, der Bot liest den Schlusskurs")
    if st.get("pausiert"):
        return "Pause: " + st["pausiert"]["grund"]
    if m.get("orders"):
        return f"Stop-Orders liegen, Kauf ab {m['orders']['long']['level']}, Verkauf ab {m['orders']['short']['level']}"
    p = m.get("letzte_pruefung")
    return f"kein Trade offen. {p['tag']}: {p['ergebnis']}" if p else "wartet auf 6 Uhr Broker-Zeit"


def cockpit(st: dict, alle_trades: list[dict], blick: dict) -> dict:
    m = (st.get("maerkte") or {}).get(SYM) or {}
    tr = m.get("trade")
    felder = ("id", "markt", "epic", "richtung", "entry", "stop", "size", "dist", "opened_utc")
    return {"bot": BOT_ID, "name": NAME, "konto": KONTO_NAME, "stand": st.get("stand"), "start": st.get("start"),
            "pausiert": st.get("pausiert"), "status": status(st), "regel": REGEL, "backtest": TEST,
            "vorab": f"suche/{VORAB.name}", "vorab_ok": vorab_ok(), "offen": [{k: tr.get(k) for k in felder}] if tr else [],
            "zusammenfassung": kb.bewertung(alle_trades), "letzte_trades": alle_trades[-10:], "blick": blick}


def schreiben(st: dict, log: list[dict], fertige: list[dict], blick: dict, jdir: Path = JDIR,
              cockpit_pfad: Path = COCKPIT) -> bool:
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
    alle = sb._lies_jsonl(jdir / "trades.jsonl")
    cockpit_pfad.write_text(json.dumps(cockpit(st, alle, blick), ensure_ascii=False, indent=1, default=str) + "\n",
                            encoding="utf-8")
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
    print(json.dumps({"ereignisse": log, "fertig": fertige, "status": status(st), "blick": blick},
                     ensure_ascii=False, default=str))
    if not args.dry_run:
        schreiben(st, log, fertige, blick)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
