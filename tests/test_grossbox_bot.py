"""Tests für gold/grossbox_bot.py: Modell wie die Gesamtrechnung (kein Blick in die Zukunft), Größen, Kauf und Verkauf
auf Account 6 (nie das Hauptkonto, nie die Dateien des Gold-Bots), Einstand nach dem ersten Ziel, Ausstieg bei neuer
Box, Sperren und Pause."""
import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from gold import grossbox_bot as gb
from gold import tiktok_schatten as ts
from suche.demo_bots import Quote, with_now_bar

HAUPT = "111111113150"
NOW = pd.Timestamp("2026-03-04 15:17", tz="UTC").to_pydatetime()


def _q(**kw):
    base = dict(bid=4000.0, offer=4000.3, tradeable=True, currency="USD", lot=1.0, min_size=0.01, size_step=0.01,
                margin_pct=5.0, decimals=2, min_dist=0.1, eur_rate=1.08)
    base.update(kw)
    return Quote(**base)


# --------------------------------------------------------------------------------------------------------------------
# Modell

def _zufall(n=1400, seed=4):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-05 00:00", periods=n, freq="15min")
    c = 4000 + np.cumsum(rng.normal(0.15, 3, n))
    o = np.r_[4000, c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0, 2, n)
    lo = np.minimum(o, c) - rng.uniform(0, 2, n)
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c}, index=idx), pd.Series(0.3, index=idx)


def test_modell_ist_gross_box_ohne_kerzenfilter():
    bars, sp = _zufall()
    b = ts.basis(bars, sp)
    trades, gd = gb.modell(b)
    m15, h1, h4 = ts.ebene(b, "15m"), ts.ebene(b, "1h"), ts.ebene(b, "4h")
    assert [t["einstieg_zeit"] for t in trades] == [t["einstieg_zeit"] for t in ts.gross_box(b, m15, h1, h4, False)]
    assert {t["richtung"] for t in trades} <= {1, -1} and len(gd) == len(b)
    # jeder Trade geht in Richtung der großen Box zu seinem Einstieg
    assert trades and all(gd[t["_j0"]] == t["richtung"] for t in trades)


def test_live_wie_gesamtrechnung():
    """Je Lauf nur die fertigen Kerzen plus eine Kerze "jetzt": dieselben Einstiege und dieselben Box-Enden wie die
    Rechnung über alle Kerzen."""
    bars, sp = _zufall()
    b = ts.basis(bars, sp)
    trades, gd = gb.modell(b)
    n_all = len(bars)
    ab = n_all - 300
    gesamt = {t["_j0"]: (t["richtung"], t["art"]) for t in trades if t["_j0"] >= ab}
    live, box = {}, {}
    for k in range(ab, n_all):
        t_ph = bars.index[k - 1] + pd.Timedelta("15min")
        b2, s2 = with_now_bar(bars.iloc[:k], sp.iloc[:k], t_ph, bars["open"].iloc[k], bars["open"].iloc[k] + 0.3)
        bb = ts.basis(b2, s2)
        tr, g = gb.modell(bb, len(bb) - 1)
        kand = [t for t in tr if t["_j0"] == len(bb) - 1]
        if kand:
            live[k] = (kand[0]["richtung"], kand[0]["art"])
        box[k] = int(g[len(bb) - 1])
    assert len(gesamt) >= 5 and live == gesamt
    assert box == {k: int(gd[k]) for k in range(ab, n_all)}


def test_groessen():
    sizes, _ = gb.groessen(20.0, _q())
    assert sizes == [0.09, 0.18]                    # 5 € * 1,08 / 20 $ = 0,27 Unzen, ein Drittel und zwei Drittel
    sizes, warum = gb.groessen(2000.0, _q())
    assert sizes is None and "zu grob" in warum
    sizes, _ = gb.groessen(1.0, _q())
    assert sum(sizes) <= gb.MAX_OZ_TRADE + 1e-9


# --------------------------------------------------------------------------------------------------------------------
# Der Lauf auf dem Demokonto

class Antwort:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


class Konto:
    """Capital.com zum Testen: Hauptkonto und Account 6, Gold-Positionen auf Account 6, Kerzen ohne Netz."""

    def __init__(self, bid=4000.0, offer=4000.3, konto6=True):
        self.account_id = HAUPT
        self.bid, self.offer = bid, offer
        self.konto6 = konto6
        self.pos: dict[str, dict] = {}
        self.fremd: list[dict] = []
        self.acts: dict[str, list] = {}
        self.calls: list = []
        self.refs: dict = {}
        self.nr = 0

    def accounts(self):
        out = [{"accountId": HAUPT, "balance": {"balance": 990.0, "available": 900.0}}]
        if self.konto6:
            out.append({"accountId": gb.KONTO, "balance": {"balance": 1000.0, "available": 1000.0}})
        return out

    def switch_account(self, aid):
        self.calls.append(("konto", aid))
        self.account_id = aid

    def market(self, epic):
        if epic == "GOLD":
            return {"snapshot": {"bid": self.bid, "offer": self.offer, "marketStatus": "TRADEABLE",
                                 "decimalPlacesFactor": 2},
                    "instrument": {"currency": "USD", "lotSize": 1, "marginFactor": 5, "marginFactorUnit": "PERCENTAGE"},
                    "dealingRules": {"minDealSize": {"value": 0.01}, "minSizeIncrement": {"value": 0.01},
                                     "minStopOrProfitDistance": {"unit": "POINTS", "value": 0.1}}}
        return {"snapshot": {"bid": 1.08, "offer": 1.08}}

    def positions(self):
        assert self.account_id == gb.KONTO, "Groß-Box darf nur auf Account 6 Positionen lesen"
        return [{"market": {"epic": "GOLD"}, "position": p} for p in self.pos.values()] + self.fremd

    def prices(self, epic, resolution, max_bars):
        return []

    def _get(self, path, **params):
        return {"prices": []}

    def _request(self, method, path, json=None):
        assert self.account_id == gb.KONTO
        self.calls.append((method, path, json))
        self.nr += 1
        ref = f"R{self.nr}"
        if method == "POST" and path == "/positions":
            deal = f"D{self.nr}"
            d = 1 if json["direction"] == "BUY" else -1
            level = self.offer if d > 0 else self.bid
            p = {"dealId": deal, "level": level, "size": json["size"], "direction": json["direction"],
                 "stopLevel": round(level - d * json["stopDistance"], 2)}
            if json.get("profitDistance"):
                p["profitLevel"] = round(level + d * json["profitDistance"], 2)
            self.pos[deal] = p
            self.refs[ref] = {"dealStatus": "ACCEPTED", "affectedDeals": [{"dealId": deal}], "level": level}
        elif method == "PUT":
            deal = path.rsplit("/", 1)[1]
            self.pos[deal].update(dict(json))
            if "profitLevel" not in json:
                self.pos[deal].pop("profitLevel", None)
            self.refs[ref] = {"dealStatus": "ACCEPTED"}
        return Antwort({"dealReference": ref})

    def confirm(self, ref):
        return self.refs.get(ref, {"dealStatus": "ACCEPTED"})

    def close_position(self, deal_id):
        assert self.account_id == gb.KONTO
        self.calls.append(("DELETE", deal_id))
        p = self.pos.pop(deal_id)
        return {"dealStatus": "ACCEPTED", "level": self.bid if p.get("direction") == "BUY" else self.offer}

    def activity(self, deal_id, since, until):
        return self.acts.get(deal_id, [])


def _bars_fuer(now, n=1300, kurs=4000.0):
    ende = pd.Timestamp(now).tz_convert(None).floor("15min") - pd.Timedelta("15min")
    idx = pd.date_range(end=ende, periods=n, freq="15min")
    x = np.full(n, kurs)
    return pd.DataFrame({"open": x, "high": x + 1, "low": x - 1, "close": x}, index=idx), pd.Series(0.3, index=idx)


@pytest.fixture
def welt(monkeypatch):
    """Kerzen und Modell zum Einstellen: modell["trades"] gibt gb.modell zurück (j0 "jetzt" = Kerze jetzt),
    modell["box"] ist die Richtung der großen Box in der Kerze "jetzt", modell["trend"] der Tagestrend (None: nicht lesbar)."""
    welt = {"trades": [], "box": 1, "kerzen": None, "trend": 1, "gelesen": 0}

    def stunden(*a):
        welt["gelesen"] += 1
        if welt["trend"] is None:
            raise RuntimeError("503")
        return _stunden(welt["trend"])

    def modell(b, n=None):
        n = len(b) - 1 if n is None else n
        trades = [dict(t, _j0=n if t["_j0"] == "jetzt" else t["_j0"]) for t in welt["trades"]]
        gd = np.zeros(len(b), int)
        gd[n] = welt["box"]
        return trades, gd

    from gold.bot import konten, rules
    from suche import krypto4h_bot
    monkeypatch.setattr(krypto4h_bot, "stundenkerzen", stunden)
    monkeypatch.setattr(gb.time, "sleep", lambda s: None)
    monkeypatch.setattr(konten, "load", lambda *a: {})
    monkeypatch.setattr(rules, "bars_from_prices", lambda prices, now, tf: welt["kerzen"])
    monkeypatch.setattr(gb, "modell", modell)
    monkeypatch.setattr(gb, "vorab_ok", lambda: True)
    welt["kerzen"] = _bars_fuer(NOW)
    return welt


def _signal(d=1, j0="jetzt", dist=20.0, art="b"):
    return {"_j0": j0, "richtung": d, "r_usd": dist, "signal": "2026-03-04 15:00:00", "einstieg": 4000.0, "art": art,
            "einstieg_zeit": "2026-03-04 15:15:00", "offen": True}


def test_kauf_zwei_teile_auf_account_6(welt):
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, log, fertig, blick = gb.run(k, {}, NOW)
    assert len(st["offen"]) == 1 and st["offen"][0]["richtung"] == 1
    teile = st["offen"][0]["teile"]
    assert [t["size"] for t in teile] == [0.09, 0.18]
    assert teile[0]["ziel"] == 4020.3 and teile[1]["ziel"] is None and {t["stop"] for t in teile} == {3980.3}
    posts = [c for c in k.calls if c[0] == "POST"]
    assert len(posts) == 2 and all(c[2]["direction"] == "BUY" and c[2]["stopDistance"] == 20.0 for c in posts)
    assert posts[0][2]["profitDistance"] == 20.0 and "profitDistance" not in posts[1][2]
    assert k.calls[0] == ("konto", gb.KONTO) and k.account_id == HAUPT       # zurück aufs Hauptkonto
    assert blick["grosse_box"] == "Kauf"
    # Nächster Lauf mit derselben Kerze: kein zweiter Trade
    st2, _, _, _ = gb.run(k, st, NOW)
    assert len([c for c in k.calls if c[0] == "POST"]) == 2 and len(st2["offen"]) == 1


def test_verkauf(welt):
    welt["trades"] = [_signal(d=-1)]
    welt["box"] = welt["trend"] = -1
    k = Konto()
    st, _, _, _ = gb.run(k, {}, NOW)
    teile = st["offen"][0]["teile"]
    assert st["offen"][0]["richtung"] == -1 and teile[0]["ziel"] == 3980.0 and {t["stop"] for t in teile} == {4020.0}
    assert all(c[2]["direction"] == "SELL" for c in k.calls if c[0] == "POST")


def _teil2(k: Konto, fall: str):
    """Order für Teil 2: "404" führt aus, aber die Bestätigung kommt nicht (13.11.2026), "weg" führt nicht aus und bestätigt
    nichts, "abgelehnt" ist eine Ablehnung des Brokers."""
    echt, ref_fehlt = k._request, []

    def request(method, path, json=None):
        zweite = method == "POST" and sum(c[0] == "POST" for c in k.calls) == 1
        antwort = echt(method, path, json)
        if zweite:
            if fall != "404":
                k.pos.pop(f"D{k.nr}")
            if fall == "abgelehnt":
                k.refs[antwort.data["dealReference"]] = {"dealStatus": "REJECTED", "reason": "RISK_CHECK"}
            else:
                ref_fehlt.append(antwort.data["dealReference"])
        return antwort

    def confirm(ref):
        if ref in ref_fehlt:
            raise RuntimeError('GET /confirms -> 404: {"errorCode":"error.not-found.dealReference"}')
        return k.refs.get(ref, {"dealStatus": "ACCEPTED"})

    k._request, k.confirm = request, confirm


def test_teil_2_ohne_bestaetigung_liegt_trotzdem_beim_broker(welt):
    """Der Bot findet die Position in der Liste, führt sie und nimmt den nächsten Einstieg nicht als fremd."""
    welt["trades"] = [_signal(d=-1)]
    welt["box"] = welt["trend"] = -1
    k = Konto()
    _teil2(k, "404")
    st, log, _, _ = gb.run(k, {}, NOW)
    assert [t["size"] for t in st["offen"][0]["teile"]] == [0.09, 0.18]
    assert {t["dealId"] for t in st["offen"][0]["teile"]} == set(k.pos)
    assert {"Order fehlgeschlagen", "Position trotzdem beim Broker", "Verkauf eröffnet"} <= {x["event"] for x in log}
    _, log, _, _ = gb.run(k, st, NOW)
    assert "fremde Gold-Position" not in {x["event"] for x in log}


@pytest.mark.parametrize("fall", ["weg", "abgelehnt"])
def test_nur_ein_drittel_zaehlt_als_ein_drittel(welt, fall):
    """Kommt Teil 2 nicht zustande, ist nur ein Drittel des Risikos eingesetzt, im Gewinn wie im Verlust."""
    for kurs, grund, r in ((4020.3, "TP", 0.333), (3980.3, "SL", -0.333)):
        welt["trades"] = [_signal(d=1)]
        k = Konto()
        _teil2(k, fall)
        st, log, _, _ = gb.run(k, {}, NOW)
        tr = st["offen"][0]
        assert [t["size"] for t in tr["teile"]] == [0.09] and tr["size_geplant"] == 0.27
        k.acts = {tr["teile"][0]["dealId"]: _zu(kurs, grund)}
        k.pos.clear()
        welt["trades"] = []
        _, _, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=15))
        assert fertig[0]["r"] == r and fertig[0]["size"] == 0.09 and fertig[0]["size_geplant"] == 0.27


def test_positionen_nach_der_order_nicht_lesbar(welt):
    """Teil 1 ist offen und muss ins Buch, auch wenn die Liste danach nicht kommt. Dann zählt die Bestätigung."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    echt = k.positions

    def positions():
        if any(c[0] == "POST" for c in k.calls):
            raise RuntimeError("Netz weg")
        return echt()

    k.positions = positions
    st, log, _, _ = gb.run(k, {}, NOW)
    assert {t["dealId"] for t in st["offen"][0]["teile"]} == set(k.pos) and len(k.pos) == 2
    assert [x["event"] for x in log].count("Positionen nicht lesbar") == 2


def test_teil_2_bekommt_nie_die_nummer_von_teil_1(welt):
    """Nach Teil 1 ist die Liste nicht lesbar, nach Teil 2 zeigt sie erst Teil 1. Neu ist er darin trotzdem nicht, der Bot kennt ihn schon."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    echt = k.positions

    def positions():
        n = sum(c[0] == "POST" for c in k.calls)
        if n == 1:
            raise RuntimeError("Netz weg")
        return echt()[:1] if n == 2 else echt()

    k.positions = positions
    st, *_ = gb.run(k, {}, NOW)
    assert {t["dealId"] for t in st["offen"][0]["teile"]} == set(k.pos) and len(k.pos) == 2


@pytest.mark.parametrize("teil", [1, 2])
def test_order_ohne_antwort_findet_der_naechste_lauf(welt, teil):
    """Bestätigung und Liste der Positionen kommen nicht, die Order ist aber durch. Der nächste Lauf führt die Position,
    statt sie fünf Tage lang für fremd zu halten (13. bis 18.11.2026)."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    echt = {"positions": k.positions, "confirm": k.confirm}

    def still(name):
        def antwort(*a):
            if sum(c[0] == "POST" for c in k.calls) >= teil:
                raise RuntimeError("Netz weg")
            return echt[name](*a)
        return antwort

    k.positions, k.confirm = still("positions"), still("confirm")
    st, *_ = gb.run(k, {}, NOW)
    k.positions, k.confirm = echt["positions"], echt["confirm"]
    welt["trades"] = []
    st, log, _, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert {t["dealId"] for tr in st["offen"] for t in tr["teile"]} == set(k.pos) and len(k.pos) == teil
    assert [t["ziel"] for t in st["offen"][0]["teile"]] == [4020.3, None][:teil] and st["offen"][0]["size_geplant"] == 0.27
    assert "fremde Gold-Position" not in {x["event"] for x in log} and "ungeklaert" not in st


def test_order_ohne_antwort_die_nie_ankam_ist_nach_einer_stunde_vergessen(welt):
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    _teil2(k, "weg")
    st, *_ = gb.run(k, {}, NOW)
    welt["trades"] = []
    for minuten in (15, 30, 45, 60, 75):
        st, log, _, _ = gb.run(k, st, NOW + timedelta(minutes=minuten))
    assert "ungeklaert" not in st and len(st["offen"][0]["teile"]) == 1
    fremd = {"dealId": "HAND", "direction": "BUY", "size": 0.18, "level": 4000.0, "stopLevel": 3980.0}
    k.fremd = [{"market": {"epic": "GOLD"}, "position": fremd}]
    st, log, _, _ = gb.run(k, st, NOW + timedelta(minutes=90))
    assert "fremde Gold-Position" in {x["event"] for x in log} and len(st["offen"][0]["teile"]) == 1


def test_nie_auf_dem_hauptkonto(welt):
    welt["trades"] = [_signal()]
    k = Konto(konto6=False)
    st, log, _, blick = gb.run(k, {}, NOW)
    assert not st["offen"] and not [c for c in k.calls if c[0] in ("POST", "konto")]
    assert log[0]["event"] == "kein Konto" and not gb.KONTO.endswith(gb.HAUPT_ENDUNG)


def test_sperren_und_grenzen(welt, monkeypatch):
    welt["trades"] = [_signal()]
    k = Konto()
    k.fremd = [{"market": {"epic": "GOLD"}, "position": {"dealId": "FREMD", "level": 3990.0, "size": 1}}]
    st, log, _, _ = gb.run(k, {}, NOW)
    assert not st["offen"] and "fremde Gold-Position auf dem Konto" in log[-1]["gruende"]
    k.fremd = []
    st, log, _, _ = gb.run(k, {"pausiert": {"seit": "x", "grund": "y"}}, NOW)
    assert not st["offen"] and "Pause ab -25 R" in log[-1]["gruende"]
    # schon 3 offen
    drei = {"offen": [_offener(f"T{i}") for i in range(3)]}
    for tr in drei["offen"]:
        _pos_aus(k, tr)
    st, log, _, _ = gb.run(k, drei, NOW)
    assert len(st["offen"]) == 3 and "schon 3 Trades offen" in log[-1]["gruende"]
    # anderer Gold-Bot laut journal/konten.json auf Account 6
    from gold.bot import konten
    monkeypatch.setattr(konten, "load", lambda *a: {"zuordnung": {"gold2": gb.KONTO, "r6-london-gbpusd": gb.KONTO}})
    st, log, _, _ = gb.run(Konto(), {}, NOW)
    assert not st["offen"] and any("gold2" in g for g in log[-1]["gruende"])


def test_ohne_siegel_nichts(welt, monkeypatch):
    monkeypatch.setattr(gb, "vorab_ok", lambda: False)
    welt["trades"] = [_signal()]
    k = Konto()
    st, log, _, _ = gb.run(k, {}, NOW)
    assert not st["offen"] and "VORAB_gold_grossbox.yaml oder VORAB_gold_grossbox_trend.yaml nicht festgelegt" in log[-1]["gruende"]
    assert "fassung_ab" not in st                     # die neue Zählung beginnt erst mit gültigem Siegel


def test_signal_zu_alt(welt):
    welt["trades"] = [_signal()]
    spaet = pd.Timestamp("2026-03-04 15:40", tz="UTC").to_pydatetime()
    welt["kerzen"] = _bars_fuer(NOW)                  # Kerze "jetzt" bleibt 15:15, der Lauf kommt 25 Min. später
    st, log, _, _ = gb.run(Konto(), {}, spaet)
    assert not st["offen"] and "Signal zu alt" in log[-1]["gruende"]


def _offener(tid="a", d=1, entry=4000.0, dist=20.0):
    return {"id": tid, "art": "b", "richtung": d, "einstieg_zeit": "2026-03-04 12:15:00", "dist": dist,
            "opened_utc": "2026-03-04T12:16:00", "tp1": False, "einstand": None, "box_ende": None, "signal": "s",
            "teile": [{"dealId": f"{tid}P{i}", "size": s, "entry": entry, "stop": entry - d * dist, "ziel": z,
                       "ziel_orig": z, "ziel_nr": i + 1, "offen": True}
                      for i, (s, z) in enumerate(((0.09, entry + d * dist), (0.18, None)))]}


def _pos_aus(k, tr):
    for t in tr["teile"]:
        if t["offen"]:
            k.pos[t["dealId"]] = {"dealId": t["dealId"], "level": t["entry"], "size": t["size"],
                                  "direction": "BUY" if tr["richtung"] > 0 else "SELL",
                                  "stopLevel": t["stop"], "profitLevel": t["ziel"]}


def test_erstes_ziel_dann_einstand(welt):
    tr = _offener()
    k = Konto(bid=4022.0, offer=4022.3)
    _pos_aus(k, tr)
    del k.pos["aP0"]                                             # erstes Drittel am Ziel geschlossen
    k.acts["aP0"] = [{"dateUTC": "2026-03-04T14:00:00", "source": "TP", "type": "POSITION", "status": "ACCEPTED",
                      "details": {"level": 4020.0, "actions": [{"actionType": "POSITION_CLOSED"}]}}]
    st, log, _, _ = gb.run(k, {"offen": [tr]}, NOW)
    t = st["offen"][0]
    assert t["tp1"] and t["einstand"] and t["teile"][0]["grund"] == "ziel"
    assert k.pos["aP1"]["stopLevel"] == 4000.0 and "profitLevel" not in k.pos["aP1"]
    # Danach Stop am Einstand: Trade fertig mit 1/3 * 1 R
    del k.pos["aP1"]
    k.acts["aP1"] = [{"dateUTC": "2026-03-04T15:10:00", "source": "SL", "type": "POSITION", "status": "ACCEPTED",
                      "details": {"level": 4000.0, "actions": [{"actionType": "POSITION_CLOSED"}]}}]
    st2, _, fertig, _ = gb.run(k, st, NOW)
    assert not st2["offen"] and fertig[0]["r"] == pytest.approx(1 / 3, abs=1e-3)
    assert [x["grund"] for x in fertig[0]["teile"]] == ["ziel", "einstand"] and fertig[0]["seite"] == "Kauf"


def test_einstand_zu_nah_schliesst_zum_markt(welt):
    tr = _offener()
    tr["tp1"] = True
    tr["teile"][0].update(offen=False, exit=4020.0, grund="ziel")
    k = Konto(bid=4000.05, offer=4000.35)                        # Kurs schon fast am Einstieg
    _pos_aus(k, tr)
    st, log, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
    assert not st["offen"] and ("DELETE", "aP1") in k.calls
    assert fertig[0]["teile"][1]["grund"] == "einstand"


def test_neue_box_schliesst_im_plus_und_im_minus(welt):
    welt["box"] = 0                                             # 1 Std. und 4 Std. nicht mehr einig: Box zu Ende
    for bid, r in ((4010.0, 0.5), (3990.0, -0.5)):
        tr = _offener()
        k = Konto(bid=bid, offer=bid + 0.3)
        _pos_aus(k, tr)
        st, log, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
        assert not st["offen"] and fertig[0]["r"] == pytest.approx(r, abs=1e-3)
        assert {x["grund"] for x in fertig[0]["teile"]} == {"neue_box"}
        assert any(e["event"] == "Box zu Ende" for e in log)


def test_box_dreht_alter_trade_zu_neuer_in_gegenrichtung(welt):
    welt["box"] = welt["trend"] = -1
    welt["trades"] = [_signal(d=-1, art="a")]
    tr = _offener()
    k = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k, tr)
    st, log, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
    assert fertig and fertig[0]["richtung"] == 1
    assert len(st["offen"]) == 1 and st["offen"][0]["richtung"] == -1
    # schlägt das Schließen fehl, kommt kein Trade der Gegenrichtung dazu (kein Hedging)
    k2 = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k2, tr)
    k2.close_position = lambda deal_id: (_ for _ in ()).throw(RuntimeError("Netz weg"))
    st2, log2, _, _ = gb.run(k2, {"offen": [tr]}, NOW)
    assert [x["richtung"] for x in st2["offen"]] == [1]
    assert "ein Trade der Gegenrichtung ist noch offen (kein Hedging)" in log2[-1]["gruende"]


def _zu(kurs, quelle="USER", zeit="2026-03-04T15:20:00"):
    return [{"dateUTC": zeit, "source": quelle, "type": "POSITION", "status": "ACCEPTED",
             "details": {"level": kurs, "actions": [{"actionType": "POSITION_CLOSED"}]}}]


@pytest.mark.parametrize("antwort", [{"dealStatus": "ACCEPTED", "level": 0.24}, {"dealStatus": "REJECTED", "reason": "TEST"}])
def test_schluss_ohne_beleg_bucht_nichts_und_der_naechste_lauf_schliesst_wieder(welt, antwort):
    """Bestätigt mit Unsinnskurs (so am 27.11.2026 beim Vorhersage-Modell) oder abgelehnt: Die Position liegt weiter
    offen. Der nächste Lauf schließt wieder, auch wenn die Box inzwischen zurückgedreht hat."""
    welt["box"] = 0
    tr = _offener()
    k = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k, tr)
    echt, versuche = k.close_position, []
    k.close_position = lambda deal_id: versuche.append(deal_id) or dict(antwort)
    st, log, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
    assert versuche == ["aP0", "aP1"] and not fertig and not st.get("trades") and st["summe_r"] == 0.0
    assert all(t["offen"] and t.get("exit") is None for t in st["offen"][0]["teile"])
    abgelehnt = antwort["dealStatus"] == "REJECTED"
    # Nach einer Ablehnung liegt der Teil sicher noch offen. Dann merkt sich der Bot nichts, sonst zählte ein Schluss von
    # Hand danach als seiner.
    assert {t.get("schliessen_versucht") for t in st["offen"][0]["teile"]} == {None if abgelehnt else "neue_box"}
    ereignis = "schließen abgelehnt" if abgelehnt else "Schluss nicht belegt"
    assert len([e for e in log if e["event"] == ereignis]) == 2
    k.close_position = echt
    welt["box"] = 1
    st, log, fertig, _ = gb.run(k, st, NOW)
    assert not st["offen"] and not k.pos and fertig[0]["r"] == pytest.approx(0.5, abs=1e-3)
    assert {x["grund"] for x in fertig[0]["teile"]} == {"neue_box"}


@pytest.mark.parametrize("zeile_da", [True, False])
def test_position_weg_aber_kurs_unglaubwuerdig(welt, zeile_da):
    """Der Schluss kommt aus der Kontoaktivität und behält den Grund des Bots, obwohl der Broker USER schreibt. Steht dort
    nichts, gilt der Kurs des Laufs und nicht der Stop."""
    welt["box"] = 0
    tr = _offener()
    k = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k, tr)
    echt = k.close_position
    k.close_position = lambda deal_id: {**echt(deal_id), "level": 0.24}
    st, log, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
    assert not fertig and not k.pos and len(st["offen"]) == 1
    if zeile_da:
        k.acts = {f"aP{i}": _zu(4009.0) for i in range(2)}
    k.bid, k.offer = 3985.0, 3985.3
    st, log, fertig, _ = gb.run(k, st, NOW)
    assert not st["offen"] and {x["grund"] for x in fertig[0]["teile"]} == {"neue_box"}
    assert fertig[0]["exit"] == (4009.0 if zeile_da else 4010.0)


def test_jeder_teil_sagt_wer_ihn_wann_geschlossen_hat(welt):
    """Danach sucht suche/schluss_pruefen.py den Schlusskurs in der Kontoaktivität."""
    welt["box"] = 0
    tr = _offener()
    k = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k, tr)
    del k.pos["aP0"]                                             # Teil 1 am Ziel, Teil 2 schließt der Bot
    k.acts = {"aP0": _zu(4020.0, "TP", "2026-03-04T15:10:00")}
    st, _, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
    jetzt = str(NOW)[:19].replace(" ", "T")
    assert [(x["grund"], x["selbst"], x["closed_utc"]) for x in fertig[0]["teile"]] == [
        ("ziel", False, jetzt), ("neue_box", True, jetzt)]
    # Schluss ohne Beleg, die Position war aber weg: Der nächste Lauf bucht, geschlossen hat der Lauf davor
    tr = _offener()
    k = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k, tr)
    echt = k.close_position
    k.close_position = lambda deal_id: {**echt(deal_id), "level": 0.24}
    st, *_ = gb.run(k, {"offen": [tr]}, NOW)
    st, _, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert fertig[0]["closed_utc"] > jetzt
    assert {(x["grund"], x["selbst"], x["closed_utc"]) for x in fertig[0]["teile"]} == {("neue_box", True, jetzt)}


def test_ein_teil_ohne_lesbaren_schluss_ist_als_geschaetzt_markiert(welt):
    """Er wird sofort als Stop gebucht. Die Marke sagt suche/schluss_pruefen.py, dass der richtige Kurs noch fehlt."""
    welt["box"] = 0
    tr = _offener()
    k = Konto(bid=4010.0, offer=4010.3)
    k.acts = {"aP0": _zu(4020.0, "TP", "2026-03-04T15:10:00")}
    _, _, fertig, _ = gb.run(k, {"offen": [tr]}, NOW)
    assert [(x["grund"], x["selbst"], x["geschaetzt"]) for x in fertig[0]["teile"]] == [
        ("ziel", False, False), ("stop", False, True)]


def test_ziel_erst_spaeter_lesbar_gibt_trotzdem_den_einstand(welt):
    """Der Broker zeigt den Schluss am ersten Ziel erst einen Lauf später (so am 31.12.2026 bei gold-praezise). Der Bot
    wartet darauf, statt den Teil als Stop zu buchen, und setzt dann den Stop des Rests auf den Einstieg."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, *_ = gb.run(k, {}, NOW)
    eins, zwei = [t["dealId"] for t in st["offen"][0]["teile"]]
    welt["trades"] = []
    k.pos.pop(eins)
    k.bid, k.offer = 4021.0, 4021.3
    st, log, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert st["offen"][0]["teile"][0]["offen"] and not fertig and k.pos[zwei]["stopLevel"] == 3980.3
    assert "Teil beim Broker zu, Schlusskurs noch nicht lesbar" in {x["event"] for x in log}
    k.acts = {eins: _zu(4020.3, "TP")}
    st, *_ = gb.run(k, st, NOW + timedelta(minutes=30))
    assert st["offen"][0]["teile"][0]["grund"] == "ziel" and k.pos[zwei]["stopLevel"] == 4000.3


def test_teil_mit_ziel_ohne_schluss_gilt_nach_einer_stunde_als_stop(welt):
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, *_ = gb.run(k, {}, NOW)
    eins = st["offen"][0]["teile"][0]["dealId"]
    welt["trades"] = []
    k.pos.pop(eins)
    for minuten in (15, 30, 45, 60):
        st, *_ = gb.run(k, st, NOW + timedelta(minutes=minuten))
        assert st["offen"][0]["teile"][0]["offen"]
    st, *_ = gb.run(k, st, NOW + timedelta(minutes=75))
    teil = st["offen"][0]["teile"][0]
    assert (teil["offen"], teil["grund"], teil["geschaetzt"]) == (False, "stop", True) and "weg_seit" not in teil


def test_eine_leere_liste_vergisst_kein_stueck(welt):
    """Der Broker liefert einmal eine leere Liste. Teil 1 wartet auf seinen Schluss, Teil 2 gilt als Stop. Steht Teil 2 danach wieder
    da, führt ihn der Bot weiter, sonst öffnet er nach einer gedrehten Box die Gegenrichtung neben dem eigenen Stück."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, *_ = gb.run(k, {}, NOW)
    welt["trades"], echt, k.positions = [], k.positions, lambda: []
    st, *_ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert [t["offen"] for t in st["offen"][0]["teile"]] == [True, False]
    k.positions = echt
    st, log, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=30))
    assert [t["offen"] for t in st["offen"][0]["teile"]] == [True, True] and not fertig
    assert "Teil doch noch beim Broker" in {x["event"] for x in log} and "weg_seit" not in st["offen"][0]["teile"][0]
    welt["box"] = -1
    st, _, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=45))
    assert not k.pos and [x["grund"] for x in fertig[0]["teile"]] == ["neue_box", "neue_box"]


def test_eine_einzelne_leere_antwort_schliesst_keinen_teil(welt):
    """Vor `weg_seit` liest der Bot ein zweites Mal, denn das Bot-Konto verkauft seine Kopie, sobald das Feld dasteht."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, *_ = gb.run(k, {}, NOW)
    welt["trades"], echt, antworten = [], k.positions, [[]]
    k.positions = lambda: antworten.pop(0) if antworten else echt()
    st, log, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    teile = st["offen"][0]["teile"]
    assert [t["offen"] for t in teile] == [True, True] and not fertig and not antworten
    assert not any("weg_seit" in t or t.get("geschaetzt") for t in teile), log


def test_ein_teil_der_auf_seinen_schluss_wartet_haelt_kein_neues_signal_auf(welt):
    """Beide Teile sind am Stop zu, die Kontoaktivität zeigt es noch nicht, und die Gegenrichtung gibt ein Signal. Das kommt nach einem
    Stop oft vor und darf nicht an einem Trade scheitern, der beim Broker gar nicht mehr liegt."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, *_ = gb.run(k, {}, NOW)
    alte = [t["dealId"] for t in st["offen"][0]["teile"]]
    k.pos.clear()
    welt["trades"], welt["box"] = [_signal(d=-1)], -1
    st["letzte_kerze"] = None
    st["trend"] = None
    welt["trend"] = -1
    st, log, _, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert not [x for x in log if x["event"] == "Einstieg ausgelassen"], log
    k.acts = {d: _zu(3980.3, "SL") for d in alte}
    welt["trades"] = []
    st, _, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=30))
    assert [x["grund"] for x in fertig[0]["teile"]] == ["stop", "stop"] and {tr["richtung"] for tr in st["offen"]} == {-1}


def test_neue_box_schliesst_den_rest_auch_waehrend_er_auf_den_schluss_wartet(welt):
    """Dreht die große Box in dieser Zeit, schließt der Rest sofort. Den verschwundenen Teil fasst der Bot nicht an."""
    welt["trades"] = [_signal(d=1)]
    k = Konto()
    st, *_ = gb.run(k, {}, NOW)
    eins, zwei = [t["dealId"] for t in st["offen"][0]["teile"]]
    welt["trades"], welt["box"] = [], -1
    k.pos.pop(eins)
    st, *_ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert [c for c in k.calls if c[0] == "DELETE"] == [("DELETE", zwei)]
    k.acts = {eins: _zu(4020.3, "TP")}
    _, _, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=30))
    assert [x["grund"] for x in fertig[0]["teile"]] == ["ziel", "neue_box"]


def test_stop_nach_einem_versuch_heisst_weiter_stop(welt):
    welt["box"] = 0
    tr = _offener()
    k = Konto(bid=3985.0, offer=3985.3)
    _pos_aus(k, tr)
    k.close_position = lambda deal_id: (_ for _ in ()).throw(RuntimeError("Netz weg"))
    st, *_ = gb.run(k, {"offen": [tr]}, NOW)
    k.pos.clear()
    k.acts = {f"aP{i}": _zu(3980.0, "SL") for i in range(2)}
    st, _, fertig, _ = gb.run(k, st, NOW)
    assert fertig[0]["r"] == -1.0 and {x["grund"] for x in fertig[0]["teile"]} == {"stop"}


def test_einstand_scheitert_dann_versucht_es_der_naechste_lauf(welt):
    """Kurs zu nah am Einstieg und der Schluss ohne Beleg: ein Versuch je Lauf, auch wenn die Box endet. Danach steht der
    Kurs wieder weit weg, der Stop geht auf den Einstieg, und der alte Versuch zählt nicht mehr."""
    welt["box"] = 0
    tr = _offener()
    tr["tp1"] = True
    tr["teile"][0].update(offen=False, exit=4020.0, grund="ziel")
    k = Konto(bid=4000.05, offer=4000.35)
    _pos_aus(k, tr)
    echt, versuche = k.close_position, []
    k.close_position = lambda deal_id: versuche.append(deal_id) or {"dealStatus": "ACCEPTED", "level": 0.24}
    st, *_ = gb.run(k, {"offen": [tr]}, NOW)
    t = st["offen"][0]
    assert versuche == ["aP1"] and t["einstand"] is None and t["teile"][1]["schliessen_versucht"] == "einstand"
    # ohne Ende der Box: der Stop geht im nächsten Lauf auf den Einstieg
    welt["box"], t["box_ende"] = 1, None
    k.close_position = echt
    k.bid, k.offer = 4010.0, 4010.3
    st, log, fertig, _ = gb.run(k, st, NOW)
    t = st["offen"][0]
    assert not fertig and t["einstand"] and k.pos["aP1"]["stopLevel"] == 4000.0
    assert "schliessen_versucht" not in t["teile"][1] and "schliessen_kurs" not in t["teile"][1]
    k.pos.clear()                                                # später schließt Kiron von Hand: kein Schluss des Bots
    k.acts["aP1"] = _zu(4008.0)
    st, _, fertig, _ = gb.run(k, st, NOW)
    assert fertig[0]["teile"][1]["grund"] == "beim Broker (USER)"


def test_schlusskurs_eines_drittels_wird_auf_die_geplante_groesse_berichtigt():
    """Der Schritt "Schlusskurse nachprüfen" teilt wie der Bot durch die geplante Größe, bei alten Trades ohne das Feld
    durch die Größe der Teile."""
    from suche.schluss_pruefen import berichtigt_teil
    t = {"id": "x", "richtung": 1, "dist": 10.0, "size": 0.04, "size_geplant": 0.12, "entry": 4000.0, "exit": 4010.0,
         "r": 0.333, "pnl_usd": 0.4, "pnl_eur": 0.37,
         "teile": [{"dealId": "a", "size": 0.04, "entry": 4000.0, "exit": 4010.0, "grund": "ziel", "ziel_nr": 1}]}
    neu = berichtigt_teil(t, 0, 4004.0, 1.0, 1.08, "2026-12-23T00:00:00")
    assert neu["r"] == pytest.approx(0.04 * 4.0 / (0.12 * 10.0), abs=1e-3) and neu["exit_confirm"] == 4010.0
    alt = berichtigt_teil({**{k: v for k, v in t.items() if k != "size_geplant"}, "r": 1.0}, 0, 4004.0, 1.0, 1.08, "s")
    assert alt["r"] == 0.4


def test_pause_ab_minus_25_r(welt):
    tr = _offener()
    k = Konto(bid=3980.0, offer=3980.3)
    k.acts = {f"aP{i}": [{"dateUTC": "2026-03-04T15:00:00", "source": "SL", "type": "POSITION", "status": "ACCEPTED",
                          "details": {"level": 3980.0, "actions": []}}] for i in range(2)}
    st, log, fertig, _ = gb.run(k, {"offen": [tr], "summe_r": -24.5, "trades": 60, "fassung_ab": "2026-03-01T00:00:00"}, NOW)
    assert fertig[0]["r"] == -1.0 and st["summe_r"] == -25.5 and st["pausiert"]


def test_trockenlauf_aendert_nichts(welt):
    welt["trades"] = [_signal()]
    k = Konto()
    st, log, _, _ = gb.run(k, {}, NOW, send_orders=False)
    assert not [c for c in k.calls if c[0] in ("POST", "PUT", "DELETE")] and log[-1]["event"] == "würde kaufen"


def _stunden(trend: int, tage=400):
    """Stundenkerzen bis kurz vor NOW, die jeden Tag gleich weit steigen (1) oder fallen (-1). Bei 0 fallen sie erst am letzten Tag."""
    idx = pd.date_range(end=pd.Timestamp("2026-03-04 14:00"), periods=24 * tage, freq="h")
    x = 3000 + np.arange(len(idx)) * (0.1 if trend >= 0 else -0.1)
    if trend == 0:
        x[idx >= pd.Timestamp("2026-03-02 22:00")] = 3000.0
    return pd.DataFrame({"open": x, "high": x + 1, "low": x - 1, "close": x}, index=idx)


@pytest.mark.parametrize("d", [1, -1])
@pytest.mark.parametrize("trend", [1, -1])
def test_oeffnet_nur_mit_dem_tagestrend(welt, d, trend):
    welt["trades"], welt["trend"], welt["box"] = [_signal(d=d)], trend, d
    k = Konto()
    st, log, _, blick = gb.run(k, {}, NOW)
    assert blick["tagestrend"] == {1: "aufwärts", -1: "abwärts"}[trend]
    if d != trend:                                                # ausgelassen, aber mit Kurs und Stop zum Nachrechnen notiert
        assert not st["offen"] and not [c for c in k.calls if c[0] == "POST"]
        assert log[-1]["event"] == "Einstieg ausgelassen" and log[-1]["gruende"] == [gb.TREND_AUS]
        assert log[-1]["kurs"] == (k.offer if d > 0 else k.bid) and log[-1]["dist"] == 20.0
        return
    tr = st["offen"][0]
    assert (tr["tagestrend"], tr["tagestrend_tag"]) == (trend, "2026-03-03")      # der letzte fertige Handelstag
    welt["trades"], welt["box"] = [], -d                          # die große Box dreht, der Trade geht raus
    _, _, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert fertig[0]["tagestrend"] == trend and fertig[0]["tagestrend_tag"] == "2026-03-03"


@pytest.mark.parametrize("trend, grund", [(0, gb.TREND_AUS), (None, "Tagestrend nicht lesbar")])
def test_ohne_klaren_tagestrend_kein_einstieg(welt, trend, grund):
    welt["trades"], welt["trend"] = [_signal(d=1)], trend
    st, log, _, _ = gb.run(Konto(), {}, NOW)
    assert not st["offen"] and st["stand"] and log[-1]["gruende"] == [grund]


def test_tagestrend_nur_einmal_je_handelstag_gelesen(welt):
    st, _, _, _ = gb.run(Konto(), {}, NOW)                        # 04.03. 15:17 UTC, gilt bis zum Ende des Handelstags
    assert st["trend"]["gilt_bis"].startswith("2026-03-04 22:01") and welt["gelesen"] == 1
    st, _, _, _ = gb.run(Konto(), st, NOW + timedelta(hours=6))
    assert welt["gelesen"] == 1
    welt["trend"] = None                                          # nach 22 Uhr UTC gilt der alte nicht mehr, auch wenn nichts lesbar ist
    welt["trades"] = [_signal(d=1)]
    spaet = pd.Timestamp("2026-03-04 23:02", tz="UTC").to_pydatetime()
    welt["kerzen"] = _bars_fuer(spaet)
    st, log, _, _ = gb.run(Konto(), st, spaet)
    assert welt["gelesen"] == 2 and not st["offen"] and "Tagestrend nicht lesbar" in log[-1]["gruende"]


def test_offener_trade_gegen_den_trend_laeuft_zu_ende_und_zaehlt_zur_alten_fassung(welt):
    welt["trend"] = -1
    tr = _offener()                                               # ein Kauf von vor der Regel
    k = Konto(bid=4010.0, offer=4010.3)
    _pos_aus(k, tr)
    st, log, fertig, _ = gb.run(k, {"offen": [tr], "summe_r": 10.49, "trades": 50}, NOW)
    assert len(st["offen"]) == 1 and not fertig and not [c for c in k.calls if c[0] == "DELETE"]
    assert (st["summe_r"], st["trades"]) == (0.0, 0) and st["fassung_ab"].startswith("2026-03-04T15:1")
    assert sum(e["event"] == "ab jetzt nur mit dem Tagestrend" for e in log) == 1
    ab, welt["box"] = st["fassung_ab"], -1                        # die Box dreht, er geht raus und zählt nicht zur neuen Fassung
    st, log, fertig, _ = gb.run(k, st, NOW + timedelta(minutes=15))
    assert len(fertig) == 1 and (st["summe_r"], st["trades"]) == (0.0, 0) and st["fassung_ab"] == ab
    assert not any(e["event"] == "ab jetzt nur mit dem Tagestrend" for e in log)


def test_karte_zaehlt_ab_der_neuen_fassung(tmp_path):
    alt = [{"r": -1.0, "pnl_eur": -5.0, "opened_utc": "2026-12-20T10:00:00", "closed_utc": "2026-12-28T10:00:00"}] * 20
    neu = [{"r": 2.0, "pnl_eur": 10.0, "opened_utc": "2026-12-28T11:00:00", "closed_utc": "2026-12-28T12:00:00"}]
    gb.schreiben({"offen": [], "stand": "x", "start": "2026-11-11T00:00:00", "fassung_ab": "2026-12-28T09:01:00"}, [], alt + neu, {},
                 tmp_path / "gg", tmp_path / "gold-grossbox.json")
    c = json.loads((tmp_path / "gold-grossbox.json").read_text(encoding="utf-8"))
    assert c["fassung_ab"] == "2026-12-28T09:01:00" and c["start"].startswith("2026-11-11")
    assert c["zusammenfassung"]["trades"] == 1 and c["alle_seit_start"]["trades"] == 21 and "urteil" not in c["alle_seit_start"]


def test_schreibt_nur_eigene_dateien(tmp_path):
    gb.schreiben({"offen": [], "stand": "x", "fassung_ab": "2026-03-01T00:00:00"}, [{"event": "e"}],
                 [{"r": 1.0, "pnl_eur": 4.0, "opened_utc": "2026-03-04T12:16:00"}], {"grosse_box": "Kauf"},
                 tmp_path / "gg", tmp_path / "gold-grossbox.json")
    assert sorted(p.name for p in (tmp_path / "gg").iterdir()) == ["log.jsonl", "state.json", "trades.jsonl"]
    c = json.loads((tmp_path / "gold-grossbox.json").read_text(encoding="utf-8"))
    assert c["zusammenfassung"]["trades"] == 1 and c["status"].startswith("kein Trade offen")
    with pytest.raises(RuntimeError):
        gb.schreiben({}, [], [], {}, tmp_path / "x", tmp_path / "gold-state.json")
    assert gb.JDIR.name == "gold-grossbox" and gb.COCKPIT.name not in gb.GOLD_BOT_DATEIEN


def test_urteil_nach_40():
    gut = [{"r": 2.0}] * 20 + [{"r": -1.0}] * 20
    assert gb.bewertung(gut)["urteil"].startswith("bestanden")
    schlecht = [{"r": -1.0}] * 12 + [{"r": 0.5}] * 3
    assert gb.bewertung(schlecht)["urteil"].startswith("Zwischencheck")


def test_vorab_und_workflow():
    vorab = gb.VORAB.read_text(encoding="utf-8")
    assert gb.KONTO in vorab and "-25 R" in vorab and "5 Euro Risiko" in vorab
    neu = yaml.safe_load(gb.VORAB_TREND.read_text(encoding="utf-8"))["gold_grossbox_trend"]
    assert neu["bot"] == "gold-grossbox" and neu["tagestrend"]["ema"] == 50
    wf = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    assert "tests/test_grossbox_bot.py" in wf and "python -m gold.grossbox_bot" in wf
    assert "touch .tests-ok/gold_grossbox" in wf
