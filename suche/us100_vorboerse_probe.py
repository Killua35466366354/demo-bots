"""Gegenprobe zu suche/us100_vorboerse_bot.py: Der ganze Bot läuft im 15-Minuten-Takt gegen einen nachgestellten Broker. Kein Netz, keine Order.

    python -m suche.us100_vorboerse_probe 2024-01-01 2026-11-01

Kurse: 5-Minuten-Kerzen (Bid) aus suche/kurse.py. In einer Kerze läuft der Kurs von der Eröffnung zuerst zum näheren Ende, dann zum anderen, dann
zum Schluss. Eine Kerze, die beide Enden der Spanne berührt, ist damit immer ein voller Verlust und löst auch die zweite Order aus (streng).
Spread und Rutschen gelten für den Kurs von Ende 2025 und wachsen mit dem Kurs mit, wie im Rückblick."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from suche import us100_vorboerse_bot as ub

FMT = "%Y-%m-%dT%H:%M:%S"
EPIC = ub.EPIC
EURUSD = 1.15
SPREAD = 1.8                                # Punkte


class Antwort:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


class Broker:
    """Capital.com zum Testen: ein Konto mit Stop-Orders, Positionen und Kontoaktivität auf 5-Minuten-Kerzen (Bid, UTC)."""

    def __init__(self, bars: pd.DataFrame, konto: str, haupt: str = "111222333000111222", spread: float = SPREAD, rutschen: float = 0.0):
        self.bars, self.konto, self.haupt, self.spread, self.rutschen = bars, konto, haupt, spread, rutschen
        self.account_id, self.t, self.bid = haupt, bars.index[0], float(bars["open"].iloc[0])
        self.kerze_jetzt: tuple | None = None    # die laufende Kerze (Zeit, Eröffnung, Hoch, Tief, Kurs jetzt)
        self.offen, self.frei, self.min_dist, self.nr = True, 1000.0, 0.0, 0
        self.orders: dict[str, dict] = {}
        self.pos: dict[str, dict] = {}
        self.fremd: list[dict] = []
        self.acts: list[dict] = []
        self.calls: list = []
        self.refs: dict = {}
        self.ablehnen: set[int] = set()          # die wievielte Order der Broker ablehnt
        self.fehler: set[int] = set()            # die wievielte Order ankommt, aber keine Antwort gibt
        self.loeschen_scheitert = False
        self.gegenorder_schliesst = False        # Konto ohne Hedging, und die Gegenorder kommt vor dem Stop dran: Sie schließt nur die Position

    @property
    def offer(self) -> float:
        return round(self.bid + self.spread, 1)

    # ---- was der Bot aufruft ----

    def accounts(self):
        return [{"accountId": self.haupt, "balance": {"available": 900.0}}, {"accountId": self.konto, "balance": {"available": self.frei}}]

    def switch_account(self, aid):
        self.account_id = aid

    def market(self, epic):
        if epic == "EURUSD":
            return {"snapshot": {"bid": EURUSD, "offer": EURUSD}}
        assert epic == EPIC
        return {"snapshot": {"bid": self.bid, "offer": self.offer, "decimalPlacesFactor": 1,
                             "marketStatus": "TRADEABLE" if self.offen else "CLOSED"},
                "instrument": {"currency": "USD", "lotSize": 1, "marginFactor": 5, "marginFactorUnit": "PERCENTAGE"},
                "dealingRules": {"minDealSize": {"value": 0.001}, "minSizeIncrement": {"value": 0.001},
                                 "minStopOrProfitDistance": {"unit": "POINTS", "value": self.min_dist}}}

    def positions(self):
        assert self.account_id == self.konto, "der Bot darf nur auf seinem Konto lesen"
        return [{"market": {"epic": EPIC}, "position": dict(p)} for p in self.pos.values()] + self.fremd

    def _get(self, path, **p):
        assert self.account_id == self.konto
        if path == "/workingorders":
            return {"workingOrders": [{"workingOrderData": {**o, "epic": EPIC}} for o in self.orders.values()]}
        assert path == "/history/activity"
        return {"activities": [a for a in self.acts if p["from"] <= a["dateUTC"] <= p["to"]]}

    def prices(self, epic, res, n):
        assert (epic, res) == (EPIC, "MINUTE_5")
        f = self.bars[(self.bars.index + pd.Timedelta(minutes=5) <= self.t) & (self.bars.index > self.t - pd.Timedelta(minutes=5 * n))]
        reihen = [(t, *r) for t, r in zip(f.index, f[["open", "high", "low", "close"]].to_numpy(float))]
        if self.kerze_jetzt:
            reihen.append(self.kerze_jetzt)
        return [{"snapshotTimeUTC": t.strftime(FMT), **{f"{k}Price": {"bid": float(x), "ask": float(x) + self.spread}
                                                       for k, x in zip(("open", "high", "low", "close"), r)}} for t, *r in reihen]

    def _request(self, method, path, json=None):
        assert self.account_id == self.konto
        self.calls.append((method, path, json))
        if method == "DELETE":
            if self.loeschen_scheitert:
                raise RuntimeError("Zeitüberschreitung")
            del self.orders[path.rsplit("/", 1)[1]]
            return Antwort({})
        assert path == "/workingorders", "dieser Bot schickt nie eine Order zum Markt"
        self.nr += 1
        ref, order = f"R{self.nr}", f"O{self.nr}"
        kauf = json["direction"] == "BUY"
        falsch = json["level"] <= self.offer if kauf else json["level"] >= self.bid
        if self.nr in self.ablehnen or falsch:
            self.refs[ref] = {"dealStatus": "REJECTED", "reason": "error.invalid.level"}
            return Antwort({"dealReference": ref})
        self.orders[order] = {"dealId": order, "direction": json["direction"], "orderLevel": json["level"], "orderSize": json["size"],
                              "stop": json["stopLevel"], "bis": json["goodTillDate"]}
        self.refs[ref] = {"dealStatus": "ACCEPTED", "dealId": order, "affectedDeals": [{"dealId": order}]}
        if self.nr in self.fehler:
            raise RuntimeError("Zeitüberschreitung")
        return Antwort({"dealReference": ref})

    def confirm(self, ref):
        return self.refs[ref]

    def close_position(self, deal):
        assert self.account_id == self.konto
        p = self.pos.pop(deal)
        level = self.bid if p["direction"] == "BUY" else self.offer
        self._akt(deal, "USER", level, "SELL" if p["direction"] == "BUY" else "BUY")
        return {"dealStatus": "ACCEPTED", "level": level}

    def activity(self, deal, since, until):
        return [a for a in self.acts if a["dealId"] == deal]

    # ---- der Kurs läuft ----

    def _akt(self, deal, quelle, level, richtung, was=()):
        self.acts.append({"dateUTC": self.t.strftime(FMT), "epic": EPIC, "source": quelle, "type": "POSITION", "status": "ACCEPTED",
                          "dealId": deal, "details": {"level": level, "direction": richtung, "actions": [{"actionType": x} for x in was]}})

    def laufe(self, ziel: float) -> None:
        """Der Bid läuft geradeaus bis `ziel` und löst unterwegs Orders und Stops aus. Ein Sprung darüber hinweg kostet den schlechteren Kurs."""
        d = 1 if ziel >= self.bid else -1
        s = self.spread
        treffer = []                            # Bid, bei dem es auslöst, dann Stops vor Orders
        for deal, p in self.pos.items():
            if (p["direction"] == "BUY") == (d < 0):
                treffer.append((p["stopLevel"] - (s if d > 0 else 0), 0, deal, p["stopLevel"]))
        for deal, o in self.orders.items():
            if (o["direction"] == "BUY") == (d > 0):
                treffer.append((o["orderLevel"] - (s if d > 0 else 0), 1, deal, o["orderLevel"]))
        start = self.bid + (s if d > 0 else 0)
        for bid, art, deal, level in sorted(treffer, key=lambda x: (d * x[0], -x[1] if self.gegenorder_schliesst else x[1])):
            if d * (ziel - bid) < -1e-9:
                break
            kurs = round((max if d > 0 else min)(level, start) + d * self.rutschen, 2)
            if art == 0 and deal not in self.pos:
                continue                         # die Gegenorder hat die Position schon geschlossen
            if art == 0:
                self._akt(deal, "SL", kurs, "BUY" if d > 0 else "SELL")
                del self.pos[deal]
                continue
            o = self.orders.pop(deal)
            alt = next((k for k, p in self.pos.items() if p["direction"] != o["direction"]), None)
            if self.gegenorder_schliesst and alt:
                del self.pos[alt]
                self._akt(alt, "USER", kurs, o["direction"], ["POSITION_CLOSED"])
                continue
            neu = "P" + deal[1:]                 # Capital.com gibt der Position eine neue Nummer
            self.pos[neu] = {"dealId": neu, "direction": o["direction"], "level": kurs, "size": o["orderSize"], "stopLevel": o["stop"],
                             "createdDateUTC": self.t.strftime(FMT)}
            self._akt(neu, "USER", kurs, o["direction"])
        self.bid = float(ziel)

    def springe(self, kurs: float) -> None:
        """Eine Lücke: Was dabei auslöst, wird zum neuen Kurs ausgeführt."""
        d = 1 if kurs >= self.bid else -1
        for p in [*self.pos.values()]:
            if (p["direction"] == "BUY") == (d < 0):
                p["_alt"] = p["stopLevel"]
        ziel, self.bid = kurs, kurs - d * 1e-9
        self.laufe(ziel)

    def kerze(self, o, h, lo, c):
        for deal, w in list(self.orders.items()):
            if self.t.strftime(FMT) >= w["bis"]:
                del self.orders[deal]
        self.springe(o)
        for x in ((h, lo, c) if h - o < o - lo else (lo, h, c)):
            self.laufe(x)


def spiele(bars: pd.DataFrame, broker: Broker, von: str, bis: str, erster: int = 9 * 60 + 15, nach_der_kerze: bool = False,
           je_punkt=None) -> tuple[dict, list, list]:
    """Alle ganzen Börsentage von `von` bis vor `bis`: ein Lauf je Viertelstunde ab `erster` (Minuten New York), eine Minute nach der Viertelstunde.
    nach_der_kerze: Der erste Lauf sieht schon die ganze Kerze (dann reicht die Spanne bis 9:20 Uhr). Rückgabe: letzter Stand, Trades, Ereignisse."""
    st: dict = {}
    trades, log = [], []
    lokal = bars.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    tage, minute = lokal.normalize(), np.asarray(lokal.hour * 60 + lokal.minute)
    werte = bars[["open", "high", "low", "close"]].to_numpy(float)
    grenzen = np.r_[np.flatnonzero(np.r_[True, tage[1:] != tage[:-1]]), len(bars)]
    for a, b in zip(grenzen[:-1], grenzen[1:]):
        tag = str(tage[a].date())
        if not (von <= tag < bis) or not ub.ganzer_boersentag(tag):
            continue
        if je_punkt:
            broker.spread, broker.rutschen = je_punkt(werte[a][0])

        def lauf(t, o, h, lo, c, minuten):
            nonlocal st
            broker.t, broker.kerze_jetzt = t + pd.Timedelta(minutes=minuten), (t, o, h, lo, c)
            st, ev, neu, _ = ub.run(broker, st, broker.t.tz_localize("UTC").to_pydatetime())
            trades.extend(neu)
            log.extend(ev)

        broker.bid = werte[a][0]
        for i in a + np.flatnonzero((minute[a:b] >= 555) & (minute[a:b] <= 975)):
            t, (o, h, lo, c) = bars.index[i], werte[i]
            faellig = minute[i] % 15 == 0 and minute[i] >= erster
            broker.t = t
            if faellig and not (nach_der_kerze and minute[i] == erster):
                broker.springe(o)
                lauf(t, o, o, o, o, 1)
            broker.t = t + pd.Timedelta(minutes=2)
            broker.kerze(o, h, lo, c)
            if faellig and nach_der_kerze and minute[i] == erster:
                lauf(t, o, h, lo, c, 4)
        if broker.pos or broker.orders:             # an manchen Tagen fehlt in den Kursen die Kerze um 16 Uhr, der Broker handelt da trotzdem
            t, o = ub.utc_um(tag, ub.SCHLUSS), broker.bid
            lauf(t, o, o, o, o, 1)
    return st, trades, log


def pf(r) -> float:
    r = np.asarray(r, float)
    return float(r[r > 0].sum() / -r[r < 0].sum())


def main(argv: list[str]) -> int:
    from suche import kurse
    von, bis = argv[:2]
    ub.vorab_ok, ub.KONTO, ub.AB = (lambda: True), "111222333000999888", "2000-01-01"          # läuft vor dem Siegel, erfundene Nummer
    ub.RUTSCHEN_NACH = ub.kb.PAUSE_R = -1e9
    ub.RUTSCHEN_MAX = 1e9
    bars = kurse.lade("NSXUSD", str((pd.Timestamp(von) - pd.Timedelta(days=5)).date()), bis)
    heute = kurse.lade("NSXUSD", "2025-12-01", "2026-01-01")["close"].median()
    for nach in (False, True):
        for punkte, mal in ((1, 1), (3, 1), (1.5, 1.5)):
            broker = Broker(bars, ub.KONTO)
            broker.frei = 1e6
            _, tr, log = spiele(bars, broker, von, bis, nach_der_kerze=nach, je_punkt=lambda k: (mal * SPREAD * k / heute, punkte * k / heute))
            d = pd.DataFrame(tr)
            r, jahr = d["r"].to_numpy(float), d["tag"].str[:4]
            print(f"Spanne bis {'9:20' if nach else '9:15'}, Rutschen {punkte}, Spread {mal}-fach: {d['tag'].nunique()} Tage, {len(d)} Trades, "
                  f"Gewinnfaktor {pf(r):.2f}, {r.sum() * 5:+.0f} €, zweite Orders {int(d['zweite'].sum())} mit {r[d['zweite'].to_numpy()].sum() * 5:+.0f} €, "
                  f"je Jahr {(d.groupby(jahr)['r'].sum() * 5).round(0).to_dict()}, Ereignisse { {k: sum(e['event'] == k for e in log) for k in sorted({e['event'] for e in log})} }")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
