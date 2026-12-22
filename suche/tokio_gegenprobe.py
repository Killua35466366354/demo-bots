"""Gegenprobe zu suche/tokio_bot.py: Der Bot läuft im 15-Minuten-Takt gegen einen nachgestellten Broker und muss
dieselben Trades machen wie die Regel des Tests (VORAB_tokio_usdjpy_bot.yaml). Kein Netz, keine Order.

    python -m suche.tokio_gegenprobe <USDJPY_5min.csv.gz> 2024-01-01 2026-10-30 [<Trades des Tests.csv.gz>]

Kurse: 5-Minuten-Kerzen (Bid), Spalte utc plus zwei Stunden ist Broker-Zeit (Athen), so wie im Test. Die Rechnung prüft
nur die Umsetzung, sie sucht nichts aus."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from suche import tokio_bot as tb

SPREAD = 0.012
FMT = "%Y-%m-%dT%H:%M:%S"
EURJPY = 160.0


class Antwort:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


class Broker:
    """Capital.com zum Testen: Account 7 mit Stop-Orders, Positionen und Kontoaktivität auf 5-Minuten-Kerzen (Bid, UTC).
    Jede Stop-Order rutscht um einen halben Spread, wie im Test."""

    def __init__(self, bars: pd.DataFrame, konto: str, haupt: str = "111111113150", rutschen: float = SPREAD / 2):
        self.bars, self.konto, self.haupt, self.rutschen = bars, konto, haupt, rutschen
        self.account_id = haupt
        self.t = bars.index[0]
        self.bid = float(bars["open"].iloc[0])
        self.offen = True
        self.frei = 1000.0
        self.orders: dict[str, dict] = {}
        self.pos: dict[str, dict] = {}
        self.fremd: list[dict] = []
        self.acts: list[dict] = []
        self.calls: list = []
        self.refs: dict = {}
        self.nr = 0
        self.ablehnen: set[int] = set()          # die wievielte Order der Broker ablehnt
        self.fehler: set[int] = set()            # die wievielte Order ankommt, aber keine Antwort gibt
        self.loeschen_scheitert = False
        self.liste_spaeter = False               # die Position steht direkt nach der Order noch nicht in der Liste

    @property
    def offer(self) -> float:
        return round(self.bid + SPREAD, 3)

    def accounts(self):
        return [{"accountId": self.haupt, "balance": {"available": 900.0}},
                {"accountId": self.konto, "balance": {"available": self.frei}}]

    def switch_account(self, aid):
        self.account_id = aid

    def market(self, epic):
        if epic == "EURJPY":
            return {"snapshot": {"bid": EURJPY, "offer": EURJPY}}
        assert epic == "USDJPY"
        return {"snapshot": {"bid": self.bid, "offer": self.offer, "decimalPlacesFactor": 3,
                             "marketStatus": "TRADEABLE" if self.offen else "CLOSED"},
                "instrument": {"currency": "JPY", "lotSize": 1, "marginFactor": 3.33, "marginFactorUnit": "PERCENTAGE"},
                "dealingRules": {"minDealSize": {"value": 100}, "minSizeIncrement": {"value": 100},
                                 "minStopOrProfitDistance": {"unit": "PERCENTAGE", "value": 0.01}}}

    def positions(self):
        assert self.account_id == self.konto, "der Bot darf nur auf seinem Konto lesen"
        da = [p for p in self.pos.values() if not (self.liste_spaeter and p["createdDateUTC"] == self.t.strftime(FMT))]
        return [{"market": {"epic": "USDJPY"}, "position": dict(p)} for p in da] + self.fremd

    def _akt(self, deal, quelle, level, richtung):
        self.acts.append({"dateUTC": self.t.strftime(FMT), "epic": "USDJPY", "source": quelle, "type": "POSITION",
                          "status": "ACCEPTED", "dealId": deal, "details": {"level": level, "direction": richtung}})

    def _get(self, path, **p):
        assert self.account_id == self.konto
        if path == "/workingorders":
            return {"workingOrders": [{"workingOrderData": {**o, "epic": "USDJPY"}} for o in self.orders.values()]}
        if path == "/history/activity":
            return {"activities": [a for a in self.acts if p["from"] <= a["dateUTC"] <= p["to"]]}
        raise AssertionError(path)

    def prices(self, epic, res, n):
        assert (epic, res) == ("USDJPY", "MINUTE_15")
        f = self.bars[(self.bars.index < self.t) & (self.bars.index >= self.t - pd.Timedelta(minutes=15 * n))]
        g = f.groupby(f.index.floor("15min")).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
        return [{"snapshotTimeUTC": t.strftime(FMT), **{f"{k}Price": {"bid": float(x), "ask": float(x) + SPREAD}
                                                       for k, x in zip(("open", "high", "low", "close"), r)}}
                for t, r in zip(g.index, g.to_numpy())]

    def _neu(self, deal, seite, level, size, stop):
        self.pos[deal] = {"dealId": deal, "direction": seite, "level": round(level, 3), "size": size, "stopLevel": stop,
                          "createdDateUTC": self.t.strftime(FMT)}
        self._akt(deal, "USER", round(level, 3), seite)

    def _request(self, method, path, json=None):
        assert self.account_id == self.konto
        self.calls.append((method, path, json))
        if method == "DELETE":
            if self.loeschen_scheitert:
                raise RuntimeError("Zeitüberschreitung")
            del self.orders[path.rsplit("/", 1)[1]]
            return Antwort({})
        self.nr += 1
        ref, order, deal = f"R{self.nr}", f"O{self.nr}", f"P{self.nr}"        # Order und Position haben eigene Nummern
        if self.nr in self.ablehnen:
            self.refs[ref] = {"dealStatus": "REJECTED", "reason": "error.invalid.level"}
            return Antwort({"dealReference": ref})
        if path == "/workingorders":
            kauf = json["direction"] == "BUY"
            assert (json["level"] > self.offer) if kauf else (json["level"] < self.bid), "Stop-Order auf falscher Seite"
            self.orders[order] = {"dealId": order, "direction": json["direction"], "orderLevel": json["level"],
                                 "orderSize": json["size"], "stop": json["stopLevel"], "bis": json["goodTillDate"]}
        else:
            assert path == "/positions"
            self._neu(deal, json["direction"], self.offer if json["direction"] == "BUY" else self.bid, json["size"],
                      json["stopLevel"])
        self.refs[ref] = {"dealStatus": "ACCEPTED", "dealId": order,
                          "affectedDeals": [{"dealId": deal if path == "/positions" else order}],
                          "level": self.pos.get(deal, {}).get("level")}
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

    # ---- eine 5-Minuten-Kerze vergeht ----

    def _stop(self, deal, o, h, lo):
        p = self.pos[deal]
        if p["direction"] == "BUY" and lo <= p["stopLevel"]:
            level = min(p["stopLevel"], o) - self.rutschen
        elif p["direction"] == "SELL" and h + SPREAD >= p["stopLevel"]:
            level = max(p["stopLevel"], o + SPREAD) + self.rutschen
        else:
            return
        del self.pos[deal]
        self._akt(deal, "SL", round(level, 4), "SELL" if p["direction"] == "BUY" else "BUY")

    def kerze(self, t, o, h, lo, c):
        self.t = t + pd.Timedelta(minutes=2)
        for deal in list(self.pos):
            self._stop(deal, o, h, lo)
        for deal, w in sorted(self.orders.items(), key=lambda x: x[1]["direction"]):       # bei beiden: Kauf zuerst
            if t.strftime(FMT) >= w["bis"]:
                del self.orders[deal]
                continue
            if w["direction"] == "BUY" and h + SPREAD >= w["orderLevel"] - 1e-9:
                level = max(w["orderLevel"], o + SPREAD) + self.rutschen
            elif w["direction"] == "SELL" and lo <= w["orderLevel"] + 1e-9:
                level = min(w["orderLevel"], o) - self.rutschen
            else:
                continue
            del self.orders[deal]
            deal = "P" + deal[1:]
            self._neu(deal, w["direction"], level, w["orderSize"], w["stop"])
            self._stop(deal, level - (SPREAD if w["direction"] == "BUY" else 0), h, lo)
        self.bid = float(c)


def spiele(bars: pd.DataFrame, broker: Broker, von: str, bis: str, erster: int = 0) -> tuple[dict, list, list]:
    """Alle Tage von `von` bis vor `bis`: ein Lauf je Viertelstunde von 6 Uhr (plus erster Minuten) bis 20:15 Uhr
    Broker-Zeit. Rückgabe: letzter Stand, Trades, Ereignisse."""
    st: dict = {}
    trades, log = [], []
    lokal = bars.index.tz_localize("UTC").tz_convert(tb.ORT).tz_localize(None)
    tage = lokal.normalize()
    minute = lokal.hour * 60 + lokal.minute
    werte = bars[["open", "high", "low", "close"]].to_numpy(float)
    for tag in pd.unique(tage[(tage >= von) & (tage < bis)]):
        if pd.Timestamp(tag).weekday() >= 5:
            continue
        for i in np.nonzero((tage == tag) & (minute >= 360) & (minute <= 1215))[0]:
            t = bars.index[i]
            o, h, lo, c = werte[i]
            if minute[i] % 15 == 0 and minute[i] >= 360 + erster:
                broker.t, broker.bid = t + pd.Timedelta(minutes=1), round(float(o), 3)
                st, ev, neu, _ = tb.run(broker, st, broker.t.tz_localize("UTC").to_pydatetime())
                trades += neu
                log += ev
            broker.kerze(t, o, h, lo, c)
    return st, trades, log


def lade(pfad: str) -> pd.DataFrame:
    d = pd.read_csv(pfad)
    t = pd.to_datetime(d.iloc[:, 0]).dt.tz_localize(None) + pd.Timedelta(hours=2)
    t = t.dt.tz_localize(tb.ORT, ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    b = d.iloc[:, 1:5].astype(float)
    b.columns, b.index = ["open", "high", "low", "close"], t
    b = b[~b.index.isna()]
    return b[~b.index.duplicated()].sort_index()


def vergleich(trades: list[dict], test: pd.DataFrame) -> str:
    """Tag und Richtung jedes Trades gegen die Liste des Tests (Spalten t in Broker-Zeit und d)."""
    bot = [(t["id"].split()[1], t["richtung"]) for t in trades]
    soll = [(str(t.date()), int(d)) for t, d in zip(pd.to_datetime(test["t"]), test["d"])]
    return (f"{len(set(soll) & set(bot))} von {len(soll)} Trades des Tests gefunden, "
            f"{len(set(bot) - set(soll))} dazu (beide Orders in einem Takt)")


def main(argv: list[str]) -> int:
    pfad, von, bis = argv[:3]
    tb.vorab_ok = lambda: True              # die Gegenprobe läuft vor dem Siegel
    tb.KONTO = "111111115555"
    bars = lade(pfad)
    bars = bars[(bars.index >= pd.Timestamp(von) - pd.Timedelta(days=3)) & (bars.index < pd.Timestamp(bis))]
    test = pd.read_csv(argv[3], parse_dates=["t"]) if len(argv) > 3 else None
    for erster in (0, 15):
        _, trades, log = spiele(bars, Broker(bars, tb.KONTO), von, bis, erster)
        r = np.array([t["r"] for t in trades])
        print(f"erster Lauf 6:{erster:02d} Uhr: {len(r)} Trades, Gewinnfaktor {tb.kb.pf(r):.3f}, {r.sum():+.1f} R, "
              f"Ereignisse { {k: sum(e['event'] == k for e in log) for k in sorted({e['event'] for e in log})} }")
        if test is not None:
            t = test[(test["markt"] == "USDJPY") & (test["t"] >= von) & (test["t"] < bis)]
            print("  " + vergleich(trades, t))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
