"""Fünf Übungs-Bots auf dem Demokonto "US500" (nur Demo, nie echtes Geld).

Kirons Auftrag vom 23.12.2026 22:39 UTC: "kannst du den von 1 bis 5 mit den einzelnen Regeln so einrichten, eventuell, dass
wenn diese Sachen nochmal so vorkommen, mit diesen Regeln getradet werden können", und 22:42 UTC: beim nächsten Vorkommen
direkt nehmen. Regel 14 in CLAUDE.md ("Üben auf Demo"). Keine der fünf hat einen versiegelten Test bestanden.

| Bot | Lage | Wann er nachsieht |
|---|---|---|
| uebung-gold-hoch15 | Gold über dem Hoch oder unter dem Tief von 15 Tagen, nur mit dem Tagestrend | alle 15 Min., 2 bis 19 Uhr Athen |
| uebung-gold-schub | Gold lief in einem Handelstag so weit wie sonst an einem ganzen Tag, mit der Bewegung | jede volle Stunde |
| uebung-krypto-us100 | Bitcoin, Ether gegen die 24-Stunden-Bewegung des US100, nur mit dem Tagestrend | einmal am Tag, 13:30 UTC |
| uebung-krypto-band4h | Bitcoin, Ether brechen auf 4-Stunden-Kerzen aus dem Bollinger-Band aus | jede volle Stunde |
| uebung-coinbase | Bitcoin, Ether sind auf Coinbase ungewöhnlich viel teurer als auf Binance, nur Kauf | jede volle Stunde |

Jeder Bot hat eine eigene versiegelte Regeldatei (suche/VORAB_uebung_*.yaml), ein eigenes Journal (journal/<bot>/) und
zählt für sich. Die Regeln rechnet suche/uebung_regeln.py, dieselben Funktionen nimmt suche/uebung_rueckblick.py. Schließen,
Schlusskurs, Buchen und Abgleich sind die geprüften Teile aus suche/krypto4h_bot.py.

Auf dem Konto handeln noch us500-ruecksetzer, r5-ruecksetzer-us100 und r7-nasdaq-noise-long, alle nur US-Indizes. Gold und
Krypto handelt dort sonst niemand. Zwei Übungs-Bots können auf demselben Markt in verschiedene Richtungen wollen. Dafür
braucht das Konto den Hedging-Modus, der Bot schaltet ihn ein, solange keine Position offen ist. Ohne ihn lässt er einen
Trade aus, der eine andere Position auf dem Markt schließen würde.

    python -m suche.uebung_bots [--dry-run]
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import sys
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from gold import short_bot as sb
from suche import krypto4h_bot as kb
from suche import uebung_regeln as ur

ROOT = Path(__file__).resolve().parents[1]
KONTO_NAME = "US500"                   # geteilt mit den beiden Rücksetzern US500, US100 und dem Noise-Bot Nasdaq
RESERVE_EUR = 200.0                    # so viel freies Geld bleibt für diese drei Bots
MARGE_ANTEIL = 0.4                     # eine Order bindet höchstens 40 % des freien Gelds
FRIST = pd.Timedelta(minutes=25)       # so lange nach dem Signal darf der Bot noch einsteigen
TAGE = {"GOLD": 300, "BTCUSD": 200, "ETHUSD": 200}         # Kalendertage Stundenkerzen für ATR und Tagestrend
GEMERKTE_TAGE = 12
VERFALLEN = "verfallen: In der Frist kam kein Lauf zum Zug"       # Wortlaut, den suche/wache.py kennt
STUNDE = pd.Timedelta(hours=1)
NAMEN = {"GOLD": "Gold", "OIL_CRUDE": "Öl", "US100": "US100", "US500": "US500", "USDJPY": "Dollar/Yen", **kb.NAMEN}
SEITE = kb.SEITE
COINBASE = "https://api.exchange.coinbase.com/products/{}/candles?granularity=3600&start={}&end={}"
BINANCE = "https://data-api.binance.vision/api/v3/klines?symbol={}&interval=1h&limit=1000"      # api.binance.com sperrt US-Rechner
PAARE = {"BTCUSD": ("BTC-USD", "BTCUSDT"), "ETHUSD": ("ETH-USD", "ETHUSDT")}


@dataclass(frozen=True)
class Bot:
    bot_id: str
    name: str
    regel: str                         # hoch15, schub, vorbild, band, aufschlag
    maerkte: tuple[str, ...]
    konto_name: str = KONTO_NAME
    fassung: str = ""                  # Zusatz im Namen der Regeldatei, wenn eine neue Fassung die erste ablöst

    @property
    def vorab(self) -> Path:
        return ROOT / "suche" / f"VORAB_{self.bot_id.replace('-', '_')}{self.fassung and '_' + self.fassung}.yaml"

    @property
    def key(self) -> str:
        return f"{self.vorab.stem} sha256 "


BOTS = (Bot("uebung-gold-hoch15", "Übung: Gold über dem 15-Tage-Hoch", "hoch15", ("GOLD",)),
        Bot("uebung-krypto-us100", "Übung: Krypto gegen den US100", "vorbild", ("BTCUSD", "ETHUSD")),
        Bot("uebung-krypto-band4h", "Übung: Krypto-Ausbruch aus dem 4-Std.-Band", "band", ("BTCUSD", "ETHUSD")),
        Bot("uebung-gold-schub", "Übung: Gold läuft auf einmal weit", "schub", ("GOLD",)),
        Bot("uebung-coinbase", "Übung: Coinbase-Aufschlag", "aufschlag", ("BTCUSD", "ETHUSD")))


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer aus journal/konten.json, gesucht nach dem Namen. Sie wird nie abgetippt und nie ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


class Warte(Exception):
    """Etwas fehlt noch. Der nächste Lauf versucht es wieder, solange die Frist läuft."""


def regeln(bot: Bot) -> dict | None:
    """Der Abschnitt `bot` der Regeldatei, wenn sie zu ihrer Prüfsumme im Protokoll passt. Sonst None, dann öffnet der Bot nichts."""
    from suche.runde1 import journal_lines, last_value, sha256_text
    if not bot.vorab.exists():
        return None
    text = bot.vorab.read_text(encoding="utf-8")
    return yaml.safe_load(text)["bot"] if last_value(journal_lines(), bot.key) == sha256_text(text) else None


# --------------------------------------------------------------------------------------------------------------------
# Zeit

def gold_zu(now: pd.Timestamp) -> bool:
    """Wochenende bei Gold: Freitag 17 Uhr bis Sonntag 18 Uhr New York."""
    ny = ur._ort([now], ur.NY)[0]
    return ny.weekday() == 5 or (ny.weekday() == 4 and ny.hour >= 17) or (ny.weekday() == 6 and ny.hour < 18)


def signalzeit(regel: str, now: pd.Timestamp, werte: dict) -> pd.Timestamp | None:
    """Der Zeitpunkt, über den dieser Lauf entscheidet. None, wenn heute noch keiner kam."""
    if regel != "vorbild":
        return now.floor("15min" if regel == "hoch15" else "1h")
    t = now.normalize() + pd.Timedelta(minutes=werte["uhr_utc_min"])
    return t if now >= t else None


def faellig(bot: Bot, st: dict, now: pd.Timestamp, r: dict | None) -> bool:
    """Muss dieser Bot in diesem Lauf zu Capital.com? Capital.com begrenzt die Anmeldungen und Abfragen."""
    if bot.maerkte == ("GOLD",) and gold_zu(now):
        return False
    m = st.get("maerkte") or {}
    if any(x.get("trade") or x.get("ungeklaert") for x in m.values()):
        return True
    if r is None:
        return False
    if bot.regel == "hoch15":
        return bool(ur.im_fenster([now], r["werte"])[0])
    t = signalzeit(bot.regel, now, r["werte"])
    return t is not None and any((m.get(s) or {}).get("letzte_grenze") != str(t) for s in bot.maerkte)


# --------------------------------------------------------------------------------------------------------------------
# Kurse

def _json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as f:
        return json.loads(f.read())


def boersen(sym: str, t_g: pd.Timestamp, stunden: int) -> tuple[pd.Series, pd.Series]:
    """Schlusskurse je Stunde von Coinbase und Binance bis t_g (öffentlich, ohne Schlüssel)."""
    produkt, paar = PAARE[sym]
    try:
        cb = {}
        ende = t_g - STUNDE
        while ende > t_g - stunden * STUNDE:
            ab = ende - 290 * STUNDE
            cb.update({int(z[0]): float(z[4]) for z in _json(COINBASE.format(produkt, f"{ab:%Y-%m-%dT%H:%M:%SZ}",
                                                                           f"{ende:%Y-%m-%dT%H:%M:%SZ}"))})
            ende = ab - STUNDE
        bn = {int(z[0]) // 1000: float(z[4]) for z in _json(BINANCE.format(paar))}
    except Exception as err:                # noqa: BLE001 - der nächste Lauf versucht es wieder
        raise Warte(f"Kurse von Coinbase oder Binance nicht lesbar ({type(err).__name__})") from err
    a, b = (pd.Series(x, dtype=float) for x in (cb, bn))
    for s in (a, b):
        s.index = pd.to_datetime(s.index, unit="s")
    a, b = (s.sort_index()[: t_g - STUNDE] for s in (a, b))
    if not len(a) or not len(b) or a.index[-1] != t_g - STUNDE or b.index[-1] != t_g - STUNDE:
        raise Warte("die letzte Stunde fehlt noch bei Coinbase oder Binance")
    return a, b


class Tageswerte:
    """ATR 14, Tagestrend und 15-Tage-Marken. Sie ändern sich einmal am Tag, darum holt der Bot die vielen Kerzen nur einmal und
    merkt sich das Ergebnis in journal/uebung/tageswerte.json, für alle fünf Bots zusammen."""

    def __init__(self, daten: dict | None = None):
        self.daten = copy.deepcopy(daten or {})

    def hole(self, client, sym: str, now: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
        tag, ort = str(ur.handelstag([now])[0].date()), ur._ort([now], ur.ATHEN)[0].normalize()
        d = self.daten.get(sym) or {}
        if d.get("tag") != tag or d.get("ort") != str(ort.date()):
            try:
                st = kb.stundenkerzen(client, sym, now - pd.Timedelta(days=TAGE[sym]), now)
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder
                raise Warte("Stundenkerzen nicht lesbar") from err
            tg = ur.tage(st, sym != "GOLD") if len(st) else pd.DataFrame()
            if len(st) and st.index[-1] < now.floor("1h") - STUNDE:
                raise Warte("die letzte Stundenkerze fehlt noch")
            if len(tg) < ur.VORLAUF_TAGE + 15:
                raise Warte("Stundenkerzen nicht lesbar (zu wenig Tage)")
            d = {"tag": tag, "ort": str(ort.date()),
                 "tage": {str(i.date()): [round(float(z["atr"]), 6), int(z["trend"])]
                          for i, z in tg.iloc[-GEMERKTE_TAGE:].iterrows()}}
            if sym == "GOLD":
                d["spannen"] = {str(i.date()): [float(z["h"]), float(z["l"])] for i, z in ur.broker_tage(st, ort).iterrows()}
            self.daten[sym] = d
        tg = pd.DataFrame.from_dict(d["tage"], orient="index", columns=["atr", "trend"])
        tg.index = pd.DatetimeIndex(tg.index)
        return tg, d.get("spannen") or {}


class Konto:
    """Was alle Bots eines Laufs teilen: Anmeldung, Kurse, Positionen, freies Geld, Tageswerte."""

    def __init__(self, client, now: datetime, send: bool, frei: float | None, tageswerte: Tageswerte):
        self.client, self.now, self.send, self.frei, self.tageswerte = client, kb._jetzt(now), send, frei, tageswerte
        self._kurse, self._quotes, self._pos, self._hedging = {}, {}, None, None
        self.vorbild: dict[pd.Timestamp, pd.Series] = {}
        self.deals: dict[str, str] = {}      # Nummer -> Bot, für alle offenen Trades der fünf

    def quote(self, epic: str):
        from suche.demo_bots import eur_rate, quote_from_market
        if epic not in self._quotes:
            q = self._quotes[epic] = quote_from_market(self.client.market(epic), None)
            q.eur_rate = eur_rate(self.client, q.currency, self._kurse)
        return self._quotes[epic]

    def vergiss(self) -> None:
        self._pos = None                     # nach einer Order oder einem Schluss neu lesen

    def positionen(self, epic: str | None = None) -> list[dict]:
        if self._pos is None:
            self._pos = self.client.positions()
        return [x for x in self._pos if epic is None or (x.get("market") or {}).get("epic") == epic]

    def hedging(self) -> bool:
        """Ist der Hedging-Modus an? Capital.com lässt ihn nur ohne offene Position umschalten, dann schaltet der Bot ihn ein."""
        if self._hedging is None:
            def lesen():
                return bool((self.client._get("/accounts/preferences") or {}).get("hedgingMode"))
            self._hedging = False
            with contextlib.suppress(Exception):
                self._hedging = lesen()
                if not self._hedging and self.send and not self.positionen():
                    self.client._request("PUT", "/accounts/preferences", json={"hedgingMode": True})
                    self._hedging = lesen()
        return self._hedging


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf eines Bots

class Lauf(kb.Lauf):
    risiko: float | None = None              # Euro je Trade, None heißt wie bei allen Übungs-Bots kb.RISIKO_EUR

    def __init__(self, bot: Bot, konto: Konto, state: dict, r: dict | None):
        self.bot, self.konto, self.r = bot, konto, r
        self.client, self.now, self.send = konto.client, konto.now, konto.send
        self.st = copy.deepcopy(state or {})
        self.stamp = self.now.isoformat(timespec="seconds")
        self.log, self.fertige, self.eigene_zu, self.blick = [], [], set(), {}
        self.q, self.sym, self.epic = None, "", ""
        for k, v in (("format", 1), ("start", self.stamp), ("summe_r", 0.0), ("trades", 0), ("maerkte", {})):
            self.st.setdefault(k, v)
        for sym in bot.maerkte:
            self.st["maerkte"].setdefault(sym, {"trade": None})

    def nur_mein_konto(self) -> None:
        if not KONTO or str(self.client.account_id) != KONTO:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    def laufen(self) -> None:
        for sym in self.bot.maerkte:
            self.sym = self.epic = sym
            self.q = self.konto.quote(sym)
            tr, offen = self.mst.get("trade"), self.mst.get("ungeklaert")
            if tr or offen:
                fremd = {d for d, b in self.konto.deals.items() if b != self.bot.bot_id}
                fremd |= set((offen or {}).get("vorher") or [])
                self.abgleich([x for x in self.konto.positionen(sym) if str(x["position"].get("dealId")) not in fremd
                               or (tr and str(x["position"].get("dealId")) == tr["dealId"])])
            self.fuehren()
            if self.r is not None:
                self.pruefen()
            self.blick.setdefault(sym, {})["kurs"] = self.q.bid
        self.sym = ""
        self.st["stand"] = self.stamp

    # ---- offener Trade ----

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        super().abschluss(tr, level, "ziel" if grund == "beim Broker (TP)" else grund, wann, **mehr)
        self.konto.deals.pop(str(tr["dealId"]), None)
        self.konto.vergiss()

    def fuehren(self) -> None:
        tr = self.mst.get("trade")
        if not tr or tr.get("weg_seit") or self.now < pd.Timestamp(tr["bis_utc"]):
            return
        if not self.q.tradeable:
            return self.warte("Ausstieg fällig, Markt zu")
        self.schliesse(tr, "zeit")

    def uebernehmen(self, p: dict, plan: dict, opened_utc: str) -> None:
        d = int(plan["richtung"])
        level = kb._num(p.get("level")) or (self.q.offer if d > 0 else self.q.bid)
        self.mst["trade"] = tr = {
            "id": f"{self.epic} {pd.Timestamp(plan['grenze']):%Y-%m-%dT%H:%M}", "markt": self.sym, "epic": self.epic,
            "richtung": d, "grenze": plan["grenze"], "dealId": str(p.get("dealId")), "size": plan["size"],
            "entry": float(level), "stop": kb._num(p.get("stopLevel")) or plan["stop"], "ziel": plan["ziel"],
            "dist": plan["dist"], "opened_utc": opened_utc, "spaet_min": plan["spaet_min"], "bis_utc": plan["bis_utc"],
            "satz_nacht": plan["satz_nacht"], "lot": plan["lot"], "eur_rate": plan["eur_rate"],
            "margin_eur": plan["margin_eur"]}
        self.konto.deals[tr["dealId"]] = self.bot.bot_id
        self.ev(SEITE[d] + " eröffnet", **{k: tr[k] for k in ("id", "dealId", "size", "entry", "stop", "ziel", "dist",
                                                             "spaet_min")})

    # ---- neues Signal ----

    def fertig(self, ergebnis: str, **kw) -> None:
        self.mst["letzte_grenze"] = str(self.t_g)
        self.mst["letzte_pruefung"] = {"grenze": str(self.t_g), "ergebnis": ergebnis, **kw}
        self.mst.pop("wartet", None)

    def zeitpunkt(self) -> pd.Timestamp | None:
        return signalzeit(self.bot.regel, self.now, self.r["werte"])

    def pruefen(self) -> None:
        """Einmal je Signalzeit und Markt: Ist die Lage da, und darf der Bot sie nehmen?"""
        self.t_g = self.zeitpunkt()
        viertel = self.bot.regel == "hoch15"
        if self.t_g is None or self.mst.get("letzte_grenze") == str(self.t_g):
            return
        if viertel and not ur.im_fenster([self.now], self.r["werte"])[0]:
            return
        if self.now - self.t_g > FRIST:
            wartet = self.mst.get("wartet")
            text = ("Start des Bots nach der Signalzeit" if self.mst.get("letzte_grenze") is None and not wartet else
                    VERFALLEN + (f" ({wartet})" if wartet else ""))
            return self.fertig(text) if self.send else None
        if self.mst.get("trade") or self.mst.get("ungeklaert"):
            return None if viertel else self.fertig("ein Trade ist offen, höchstens einer je Markt")
        if not self.q.tradeable:
            return None if viertel else self.fertig("Markt zu")
        try:
            sig, info = getattr(self, "lage_" + self.bot.regel)(self.r["werte"])
        except Warte as err:
            self.mst["wartet"] = str(err)
            if viertel:                     # er hat keine Frist, darum steht der Grund sofort da, die Wache liest ihn mit
                self.mst["letzte_pruefung"] = {"grenze": str(self.now.date()), "ergebnis": f"{VERFALLEN} ({err})"}
            return self.warte(str(err))
        if sig is None:
            return self.tagesnotiz(info) if viertel else self.fertig("keine Lage", **info)
        self.einstieg(*sig, info)

    def tagesnotiz(self, info: dict) -> None:
        """Der Bot, der alle 15 Minuten nachsieht, schreibt nur neu, wenn sich Marken oder Trend ändern."""
        self.mst["letzte_pruefung"] = {"grenze": info["tag"], "ergebnis": "keine Lage", **info}
        self.mst.pop("wartet", None)

    def stunden(self, tage: int) -> pd.DataFrame:
        try:
            st = kb.stundenkerzen(self.client, self.epic, self.now - pd.Timedelta(days=tage), self.now)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            raise Warte("Stundenkerzen nicht lesbar") from err
        if not len(st) or st.index[-1] != self.t_g - STUNDE:
            raise Warte("die letzte Stundenkerze fehlt noch")
        return st

    def tageswerte(self) -> tuple[pd.DataFrame, dict]:
        return self.konto.tageswerte.hole(self.client, self.sym, self.now)

    def _zeile(self, s: pd.DataFrame) -> tuple[int, float, float] | None:
        """Das Signal genau zur Signalzeit als (Richtung, Stop-Abstand, Ziel-Abstand)."""
        return (int(s.loc[self.t_g, "d"]), float(s.loc[self.t_g, "sd"]), 0.0) if self.t_g in s.index else None

    def lage_schub(self, p: dict):
        st = self.stunden(7)
        tg, _ = self.tageswerte()
        atr, trend = ur.vom_vortag(tg, [self.t_g])
        weg = float(st["close"].iloc[-1] - st["close"].iloc[-1 - p["stunden"]]) / float(atr[0])
        return self._zeile(ur.schub(st, tg, p)), {"weg_atr": round(weg, 2), "trend": int(trend[0])}

    def lage_band(self, p: dict):
        st = self.stunden(39)
        tg, _ = self.tageswerte()
        return self._zeile(ur.band(st, tg, p, (self.t_g.hour % 4,))), {"trend": int(ur.vom_vortag(tg, [self.t_g])[1][0])}

    def lage_aufschlag(self, p: dict):
        z = ur.aufschlag_z(*boersen(self.sym, self.t_g, p["fenster_std"] + p["mittel_std"] + 6), p)
        if not np.isfinite(z.iloc[-1]):
            raise Warte("Kurse von Coinbase oder Binance nicht lesbar (zu wenig Stunden)")
        tg, _ = self.tageswerte()
        return self._zeile(ur.aufschlag(z.iloc[-1:], tg, p)), {"z": round(float(z.iloc[-1]), 2)}

    def lage_vorbild(self, p: dict):
        t = pd.date_range(end=self.t_g, periods=p["streuung_tage"] + 1, freq="D")
        kurse = self.vorbild_kurse(t[0] - pd.Timedelta(days=5))
        tg, _ = self.tageswerte()
        lauf = float(ur.lauf_24h(kurse, t[-1:], p)[0])
        if not np.isfinite(lauf):
            return None, {"grund": "US100 hat Pause"}
        return self._zeile(ur.gegen_vorbild(kurse, tg, t, p)), {"us100_24h_pct": round(lauf * 100, 2),
                                                                "trend": int(ur.vom_vortag(tg, [self.t_g])[1][0])}

    def vorbild_kurse(self, von: pd.Timestamp) -> pd.Series:
        """Schlusskurse der fertigen halben Stunden des US100, der Index ist ihr Ende. Einmal je Lauf für beide Coins."""
        from suche.demo_bots import frame
        alt = self.konto.vorbild.get(self.t_g)
        if alt is None:
            teile, ende = [], self.now
            try:
                while ende > von:
                    ab = max(von, ende - pd.Timedelta(days=20))
                    teile += self.client._get("/prices/US100", resolution="MINUTE_30", max=1000,
                                              **{"from": ab.strftime(kb.FMT), "to": ende.strftime(kb.FMT)}).get("prices", [])
                    ende = ab
                alt = frame(teile)[0]["close"]
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder
                raise Warte("Kerzen des US100 nicht lesbar") from err
            alt = alt[~alt.index.duplicated(keep="last")].sort_index()
            alt.index = alt.index + pd.Timedelta(minutes=30)
            alt = alt[alt.index <= self.t_g]
            if not len(alt) or pd.Timedelta(0) < self.t_g - alt.index[-1] <= pd.Timedelta(minutes=self.r["werte"]["frisch_min"]):
                raise Warte("die letzte Kerze des US100 fehlt noch")
            self.konto.vorbild[self.t_g] = alt
        return alt

    def lage_hoch15(self, p: dict):
        from suche.demo_bots import frame
        tg, spannen = self.tageswerte()
        ort = ur._ort([self.now], ur.ATHEN)[0]
        kauf, verkauf = ur.marken_heute(spannen, p)
        if not np.isfinite(kauf):
            raise Warte("Stundenkerzen nicht lesbar (zu wenig Tage für die Marken)")
        trend = int(ur.vom_vortag(tg, [self.now])[1][0])
        info = {"tag": str(ort.date()), "kauf_ab": kb._rund(kauf, self.q), "verkauf_ab": kb._rund(verkauf, self.q), "trend": trend}
        bid = self.q.bid
        if not (bid >= kauf or bid <= verkauf) or (p["trend"] and trend != (1 if bid >= kauf else -1)):
            return None, info
        try:
            bars = frame(self.client.prices(self.epic, "MINUTE_5", 14))[0]
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            raise Warte("Kerzen der letzten Stunde nicht lesbar") from err
        bars = bars[bars.index >= self.now.floor("5min") - STUNDE]
        if not len(bars):
            raise Warte("Kerzen der letzten Stunde fehlen")
        d = ur.ausbruch(bid, float(bars["low"].min()), float(bars["high"].max()), kauf, verkauf)
        return ((d, p["stop_anteil"] * bid, p["ziel_anteil"] * bid) if d else None), info

    # ---- Order ----

    def bis(self) -> pd.Timestamp:
        """Spätester Ausstieg des Trades, der jetzt aufgeht."""
        return ur.ausstieg(self.t_g, self.r["werte"])

    def einstieg(self, d: int, dist: float, zd: float, info: dict, mass: float | None = None, **mehr) -> None:
        """dist und zd sind Stop und Ziel am Bid gemessen. mass ist der Abstand für Größe und R, wenn er nicht dist ist, mehr kommt
        in den Plan (suche/gold_praezise_bot.py misst ab dem eigenen Einstieg und merkt sich die Quelle)."""
        q, mass = self.q, dist if mass is None else mass
        stop, ziel = kb._rund(q.bid - d * dist, q), kb._rund(q.bid + d * zd, q) if zd else None    # am Bid gemessen wie im Rückblick
        gruende = [f"Pause ab {kb.PAUSE_R:.0f} R"] if self.st.get("pausiert") else []
        size, warum = kb.groesse(mass, q, self.risiko)
        marge = None
        if size is None:
            gruende.append(warum)
        else:
            marge = round(size * (q.lot or 1) * q.bid * q.margin_pct / 100 / (q.eur_rate or 1), 2)
            frei = self.konto.frei
            if frei is not None and (marge > MARGE_ANTEIL * frei or frei - marge < RESERVE_EUR):
                gruende.append(f"Margin {marge:.0f} € bei {frei:.0f} € frei, {RESERVE_EUR:.0f} € bleiben für die anderen Bots")
        if q.min_dist and dist - (q.offer - q.bid) < q.min_dist:
            gruende.append("Stop näher als der Mindestabstand des Brokers")
        gegen = [x for x in self.konto.positionen(self.epic) if x["position"].get("direction") == ("SELL" if d > 0 else "BUY")]
        if gegen and not self.konto.hedging():
            gruende.append("ohne Hedging würde die Order eine andere Position schließen")
        plan = {"grenze": str(self.t_g), "richtung": d, "size": size, "dist": round(mass, 6), "stop": stop, "ziel": ziel,
                "bid": q.bid, "spaet_min": round((self.now - self.t_g).total_seconds() / 60, 1), "margin_eur": marge,
                "lot": q.lot or 1.0, "eur_rate": q.eur_rate, "satz_nacht": float(self.r["nacht_pro_jahr"][str(SEITE[d]).lower()]),
                "bis_utc": str(self.bis()), **mehr}
        zeigen = {**{k: plan[k] for k in ("grenze", "size", "dist", "stop", "ziel", "bid", "spaet_min", "margin_eur")}, **info}
        if gruende:
            self.ev("Einstieg ausgelassen", seite=SEITE[d], **zeigen, gruende=gruende)
            return self.fertig("Lage da, aber kein Einstieg: " + "; ".join(gruende), **info)
        if not self.send:
            return self.ev("würde " + ("kaufen" if d > 0 else "verkaufen"), **zeigen)
        self.fertig(f"{SEITE[d]} gesendet", **info)        # vor der Order: nie eine zweite Order für dieselbe Signalzeit
        vorher = {str(x["position"].get("dealId")) for x in self.konto.positionen(self.epic)}
        self.sende(plan, vorher, zeigen, info)

    def sende(self, plan: dict, vorher: set[str], zeigen: dict, info: dict) -> None:
        d = plan["richtung"]
        body = {"epic": self.epic, "direction": "BUY" if d > 0 else "SELL", "size": plan["size"], "guaranteedStop": False,
                "stopLevel": plan["stop"], **({"profitLevel": plan["ziel"]} if plan["ziel"] else {})}
        conf = None
        try:
            self.nur_mein_konto()
            ref = self.client._request("POST", "/positions", json=body).json()["dealReference"]
            conf = self.client.confirm(ref) or {}
        except Exception as err:            # noqa: BLE001 - kein zweiter Versuch, damit nichts doppelt entsteht
            self.ev("Order ohne Bestätigung", seite=SEITE[d], **zeigen, fehler=str(err)[:200])
            self.fertig(f"{SEITE[d]} gesendet, Bestätigung fehlt", **info)
        if conf is not None and str(conf.get("dealStatus") or "").upper() == "REJECTED":
            self.ev("Order abgelehnt", seite=SEITE[d], **zeigen, grund=conf.get("reason"))
            return self.fertig(f"Lage da, aber die Order wurde abgelehnt ({conf.get('reason')})", **info)
        neu = []
        self.konto.vergiss()
        with contextlib.suppress(Exception):
            neu = [x["position"] for x in self.konto.positionen(self.epic)
                   if str(x["position"].get("dealId")) not in vorher and x["position"].get("direction") == body["direction"]]
        deal = ((conf or {}).get("affectedDeals") or [{}])[0].get("dealId") or (conf or {}).get("dealId")
        if self.konto.frei is not None:
            self.konto.frei -= plan["margin_eur"] or 0.0
        if len(neu) == 1 or (conf and deal):
            self.fertig(f"{SEITE[d]} eröffnet", **info)
            return self.uebernehmen(neu[0] if len(neu) == 1 else {"dealId": deal, "level": conf.get("level")}, plan, self.stamp)
        self.mst["ungeklaert"] = {**plan, "seit": self.stamp, "vorher": sorted(vorher)}      # der nächste Lauf sucht sie


def run(client, staende: dict[str, dict], now: datetime, send_orders: bool = True, tageswerte: dict | None = None,
        nur: list[str] | None = None) -> tuple[dict[str, Lauf], dict, list[str]]:
    """Ein Lauf aller fälligen Bots. Rückgabe: je Bot sein Lauf (Stand, Log, fertige Trades), die Tageswerte, die Fehler. Ein Fehler
    in einem Bot hält die anderen nicht auf, und was er bis dahin tat, steht in seinem Stand."""
    if not KONTO or KONTO.endswith(sb.HAUPT_ENDUNG):
        raise RuntimeError(f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt")
    da = next((a for a in client.accounts() if str(a.get("accountId")) == KONTO), None)
    if da is None:
        raise RuntimeError(f"{KONTO_NAME} nicht gefunden, nichts gehandelt")
    vorher = client.account_id
    client.switch_account(KONTO)
    laeufe, fehler, tw = {}, [], Tageswerte(tageswerte)
    try:
        konto = Konto(client, now, send_orders, kb._num((da.get("balance") or {}).get("available")), tw)
        konto.deals = {str(m["trade"]["dealId"]): b for b, st in staende.items() for m in (st.get("maerkte") or {}).values()
                       if m.get("trade")}
        if send_orders and not tw.daten.get("hedging"):      # einmal einschalten, sobald auf dem Konto nichts offen ist
            tw.daten["hedging"] = konto.hedging()
        for bot in BOTS:
            if nur is not None and bot.bot_id not in nur:
                continue
            lauf = laeufe[bot.bot_id] = Lauf(bot, konto, staende.get(bot.bot_id) or {}, regeln(bot))
            try:
                lauf.laufen()
            except Exception as err:        # noqa: BLE001 - die anderen Bots laufen weiter, der Schritt gilt als gescheitert
                fehler.append(f"{bot.bot_id}: {type(err).__name__}: {str(err)[:200]}")
                lauf.ev("Fehler", fehler=fehler[-1])
        return laeufe, tw.daten, fehler
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != KONTO:
                client.switch_account(vorher)


# --------------------------------------------------------------------------------------------------------------------
# Journal

def status(bot: Bot, st: dict, r: dict | None) -> str:
    if st.get("pausiert"):
        return "Pause: " + st["pausiert"]["grund"]
    teile = []
    for sym, m in (st.get("maerkte") or {}).items():
        tr, name = m.get("trade"), NAMEN[sym]
        if tr and tr.get("weg_seit"):
            teile.append(f"{name}: Position beim Broker zu, der Bot liest den Schlusskurs")
        elif tr:
            teile.append(f"{name}: {SEITE[tr['richtung']]} offen ab {tr['entry']}, Stop {tr['stop']}, "
                         + (f"Ziel {tr['ziel']}, " if tr.get("ziel") else "") + f"Ausstieg spätestens {str(tr['bis_utc'])[:16]} UTC")
        elif m.get("ungeklaert"):
            teile.append(f"{name}: Order gesendet, Bestätigung fehlt, der nächste Lauf sieht nach")
    if teile:
        return ". ".join(teile)
    if r is None:
        return "keine Order: Regeln nicht festgelegt (Prüfsumme im Protokoll fehlt oder passt nicht)"
    p = [(NAMEN[s], m["letzte_pruefung"]) for s, m in (st.get("maerkte") or {}).items() if m.get("letzte_pruefung")]
    return ("kein Trade offen. " + ". ".join(f"{n} ({str(x['grenze'])[:16]}): {x['ergebnis']}" for n, x in p) if p else
            "kein Trade offen, wartet auf die erste Prüfung")


def bewertung(bot: Bot, trades: list[dict]) -> dict:
    """Zählung und Urteil. Steht in der Regeldatei ein Urteil nach 40 und nach 100 Trades, gilt dieses und nicht das übliche (1,2 nach 40)."""
    b = kb.bewertung(trades)
    u = (yaml.safe_load(bot.vorab.read_text(encoding="utf-8")) or {}).get("urteil") or {}
    if "nach_100_gewinnfaktor" not in u:
        return b
    r, stoppen = [float(t["r"]) for t in trades], "Vorschlag an Kiron: stoppen"
    n, pf40, pf100 = len(r), float(u["nach_40_gewinnfaktor"]), float(u["nach_100_gewinnfaktor"])
    if n >= 100 and ((kb.pf(r[:100]) or 0) < pf100 or sum(r[:100]) <= 0):
        text = f"nach 100 Trades nicht im Plus, {stoppen}"
    elif 40 <= n < 100 and (kb.pf(r[:40]) or 0) < pf40:
        text = f"nach 40 Trades Gewinnfaktor unter {pf40}, {stoppen}"
    else:
        text = f"übt ({n} von 100 Trades)" if n < 100 else f"übt weiter ({n} Trades), Aufstieg nur nach den Prüftagen"
    return {**b, "urteil": text}


def cockpit(bot: Bot, st: dict, trades: list[dict], blick: dict) -> dict:
    r = regeln(bot)
    ab = ((r or {}).get("werte") or {}).get("ab_utc")
    if ab and st.get("start"):
        st = {**st, "start": max(st["start"], ab)}      # die 61 Tage beginnen nie vor dem Start der Regeldatei
    felder = ("id", "markt", "epic", "richtung", "entry", "stop", "ziel", "size", "dist", "opened_utc", "bis_utc")
    return {"bot": bot.bot_id, "name": bot.name, "konto": bot.konto_name, "stand": st.get("stand"), "start": st.get("start"),
            "uebung": True, **({"fassung_ab": r["fassung_ab"]} if (r or {}).get("fassung_ab") else {}),
            "pausiert": st.get("pausiert"), "status": status(bot, st, r), "regel": (r or {}).get("text"),
            "backtest": (r or {}).get("rueckblick"), "vorab": f"suche/{bot.vorab.name}", "vorab_ok": r is not None,
            "offen": [{k: m["trade"].get(k) for k in felder} for m in (st.get("maerkte") or {}).values() if m.get("trade")],
            "zusammenfassung": bewertung(bot, trades), "letzte_trades": trades[-10:], "blick": blick}


def schreiben(bot: Bot, st: dict, log: list[dict], fertige: list[dict], blick: dict, journal: Path = ROOT / "journal") -> bool:
    """Schreibt nur, wenn sich außer der Uhrzeit etwas geändert hat."""
    ordner, karte = journal / bot.bot_id, journal / f"{bot.bot_id}.json"
    pfad = ordner / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    if alt is not None and not log and not fertige and kb._ohne_zeit(alt) == kb._ohne_zeit(st) and karte.exists():
        return False
    ordner.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(st, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    for name, rows in (("log.jsonl", log), ("trades.jsonl", fertige)):
        if rows:
            with open(ordner / name, "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows)
    alle = sb._lies_jsonl(ordner / "trades.jsonl")
    karte.write_text(json.dumps(cockpit(bot, st, alle, blick), ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return True


def _lies(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten, Übungs-Bots übersprungen")
        return 0
    journal = ROOT / "journal"
    merk = journal / "uebung" / "tageswerte.json"
    staende = {b.bot_id: _lies(journal / b.bot_id / "state.json") for b in BOTS}
    now = datetime.now(timezone.utc)
    nur = [b.bot_id for b in BOTS if args.dry_run or faellig(b, staende[b.bot_id], kb._jetzt(now), regeln(b))]
    if not nur:
        print("Übungs-Bots: nichts zu tun")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    alt = _lies(merk)
    try:
        laeufe, tw, fehler = run(client, staende, now, send_orders=not args.dry_run, tageswerte=alt, nur=nur)
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    for bot in BOTS:
        lauf = laeufe.get(bot.bot_id)
        if lauf is None:
            continue
        print(json.dumps({"bot": bot.bot_id, "ereignisse": lauf.log, "fertig": lauf.fertige,
                          "status": status(bot, lauf.st, lauf.r), "blick": lauf.blick}, ensure_ascii=False, default=str))
        if not args.dry_run:
            schreiben(bot, lauf.st, lauf.log, lauf.fertige, lauf.blick, journal)
    if not args.dry_run and tw != alt:
        merk.parent.mkdir(parents=True, exist_ok=True)
        merk.write_text(json.dumps(tw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
