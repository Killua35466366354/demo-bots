"""Die fünf Übungs-Bots (suche/uebung_bots.py): Regeln ohne Blick in die Zukunft, ganze Tage gegen einen nachgestellten Broker."""
from __future__ import annotations

import functools
import json
from datetime import timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import uebung_bots as ub
from suche import uebung_regeln as ur

ROOT = Path(__file__).resolve().parents[1]
HAUPT, KONTO = "9000001", "9000500"                      # erfundene Nummern
SPREAD = {"GOLD": 0.5, "BTCUSD": 50.0, "ETHUSD": 1.75, "US100": 1.0}      


class Antwort:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


class Boerse:
    """Capital.com zum Testen auf 5-Minuten-Kerzen (Bid). `now` ist die Uhr, `lauf_bis` löst Stops und Ziele aus."""

    def __init__(self, kurse: dict[str, pd.DataFrame], now, frei=932.0, hedging=False, spread=None):
        self.k, self.now = kurse, pd.Timestamp(now)
        self.i = {e: d.index.values for e, d in kurse.items()}
        self.r = {(e, f): d.resample(f).agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
                  for e, d in kurse.items() for f in ("1h", "30min")}
        self.spread = spread or SPREAD
        self.frei, self.hedging, self.account_id = frei, hedging, HAUPT
        self.pos, self.acts, self.refs, self.calls, self.nr = {}, {}, {}, [], 0
        self.fremd: list[dict] = []
        self.order_fehler = self.ablehnen = self.weg = False
        self.zu = set()

    # ---- Uhr ----
    def bid(self, epic):
        j = np.searchsorted(self.i[epic], self.now.to_datetime64(), side="right") - 1
        z = self.k[epic].iloc[j]
        frisch = self.now - self.k[epic].index[j] < pd.Timedelta(minutes=5)
        return float(z["open"] if frisch else z["close"]), frisch

    def lauf_bis(self, t):
        t = pd.Timestamp(t)
        for deal, p in list(self.pos.items()):
            d, sp = (1 if p["direction"] == "BUY" else -1), self.spread[p["epic"]]
            a, b = np.searchsorted(self.i[p["epic"]], [self.now.to_datetime64(), t.to_datetime64()], side="left")
            for zeit, z in self.k[p["epic"]].iloc[a:b].iterrows():
                stop, ziel = p["stopLevel"], p.get("profitLevel")
                if (z["low"] <= stop) if d > 0 else (z["high"] + sp >= stop):
                    grund, level = "SL", (min(stop, z["open"]) if d > 0 else max(stop, z["open"] + sp))
                elif ziel and ((z["high"] >= ziel) if d > 0 else (z["low"] + sp <= ziel)):
                    grund, level = "TP", ziel
                else:
                    continue
                self.schluss(deal, level, grund, zeit)
                break
        self.now = t

    def schluss(self, deal, level, quelle, zeit):
        self.pos.pop(deal)
        self.acts.setdefault(deal, []).append({"dateUTC": f"{zeit:%Y-%m-%dT%H:%M:%S}", "source": quelle, "type": "POSITION",
                                               "status": "ACCEPTED", "details": {"level": level}})

    # ---- Schnittstelle ----
    def accounts(self):
        return [{"accountId": HAUPT, "accountName": "Account", "balance": {"available": 900.0}},
                {"accountId": KONTO, "accountName": "US500", "balance": {"available": self.frei}}]

    def switch_account(self, aid):
        self.account_id = aid

    def positions(self):
        assert self.account_id == KONTO
        return [{"market": {"epic": p["epic"]}, "position": p} for p in [*self.pos.values(), *self.fremd]]

    def market(self, epic):
        if epic == "EURUSD":
            return {"snapshot": {"bid": 1.10, "offer": 1.10}}
        bid, frisch = self.bid(epic)
        klein = {"GOLD": 0.01, "BTCUSD": 0.0001, "ETHUSD": 0.001}[epic]
        return {"snapshot": {"bid": bid, "offer": bid + self.spread[epic], "decimalPlacesFactor": 2,
                             "marketStatus": "TRADEABLE" if frisch and epic not in self.zu else "CLOSED"},
                "instrument": {"currency": "USD", "lotSize": 1, "marginFactor": 5 if epic == "GOLD" else 50,
                               "marginFactorUnit": "PERCENTAGE"},
                "dealingRules": {"minDealSize": {"value": klein}, "minSizeIncrement": {"value": klein},
                                 "minStopOrProfitDistance": {"unit": "PERCENTAGE", "value": 0.01}}}

    def _kerzen(self, d):
        namen = [f"{n}Price" for n in ("open", "high", "low", "close")]
        zeit = d.index.strftime("%Y-%m-%dT%H:%M:%S")
        return [{"snapshotTimeUTC": t, **{n: {"bid": x, "ask": x + 1} for n, x in zip(namen, z)}}
                for t, z in zip(zeit, d[["open", "high", "low", "close"]].to_numpy(float).tolist())]

    def prices(self, epic, res, n):
        assert res == "MINUTE_5"
        d = self.k[epic]
        j = np.searchsorted(self.i[epic], self.now.to_datetime64(), side="right")
        teil = d.iloc[max(j - n, 0):j].copy()
        if len(teil) and self.now - teil.index[-1] < pd.Timedelta(minutes=5):      # die laufende Kerze kennt nur ihren Anfang
            teil.iloc[-1] = teil.iloc[-1]["open"]
        return self._kerzen(teil)

    def _get(self, path, **p):
        if path == "/accounts/preferences":
            return {"hedgingMode": self.hedging}
        epic, frist = path.rsplit("/", 1)[1], {"HOUR": "1h", "MINUTE_30": "30min"}[p["resolution"]]
        von, bis = pd.Timestamp(p["from"]), min(pd.Timestamp(p["to"]), self.now)
        assert p["max"] <= 1000 and bis - von <= 1000 * pd.Timedelta(frist)
        d = self.r[epic, frist]
        return {"prices": self._kerzen(d[(d.index >= von) & (d.index + pd.Timedelta(frist) <= bis)])}

    def _request(self, method, path, json=None):
        assert self.account_id == KONTO, "nur auf dem Konto US500"
        self.calls.append((method, path, json))
        if path == "/accounts/preferences":
            assert not self.pos and not self.fremd, "Capital.com schaltet nur ohne offene Position um"
            self.hedging = bool(json["hedgingMode"])
            return Antwort({})
        assert (method, path) == ("POST", "/positions")
        self.nr += 1
        ref, deal, m = f"R{self.nr}", f"D{self.nr}", self.market(json["epic"])["snapshot"]
        if self.ablehnen:
            self.refs[ref] = {"dealStatus": "REJECTED", "reason": "RISK_CHECK"}
            return Antwort({"dealReference": ref})
        level = m["offer"] if json["direction"] == "BUY" else m["bid"]
        self.pos[deal] = {"dealId": deal, "epic": json["epic"], "direction": json["direction"], "level": level, "size": json["size"],
                          "stopLevel": json["stopLevel"], "profitLevel": json.get("profitLevel")}
        if self.order_fehler:
            raise RuntimeError("Zeitüberschreitung")
        self.refs[ref] = {"dealStatus": "ACCEPTED", "dealId": f"O{self.nr}", "affectedDeals": [{"dealId": deal}], "level": level}
        return Antwort({"dealReference": ref})

    def confirm(self, ref):
        return self.refs[ref]

    def close_position(self, deal):
        assert self.account_id == KONTO
        self.calls.append(("DELETE", deal, None))
        p = self.pos[deal]
        m = self.market(p["epic"])["snapshot"]
        level = m["bid"] if p["direction"] == "BUY" else m["offer"]
        self.schluss(deal, level, "USER", self.now)
        return {"dealStatus": "ACCEPTED", "level": level}

    def activity(self, deal, von, bis):
        return self.acts.get(deal, [])


class Spiel:
    """Die Läufe eines Tages hintereinander, mit dem Stand von Lauf zu Lauf wie im Journal (einmal durch JSON)."""

    def __init__(self, b: Boerse, staende=None):
        self.b, self.st, self.tw, self.trades, self.log, self.fehler = b, staende or {}, {}, [], [], []

    def lauf(self, t, send=True):
        self.b.lauf_bis(t)
        now = self.b.now
        nur = [x.bot_id for x in ub.BOTS if ub.faellig(x, self.st.get(x.bot_id) or {}, now, ub.regeln(x))]
        if not nur:
            return {}
        laeufe, tw, fehler = ub.run(self.b, self.st, now.to_pydatetime().replace(tzinfo=timezone.utc), send, self.tw, nur)
        assert self.b.account_id == HAUPT                   # das Konto wird immer zurückgestellt
        self.fehler += fehler
        self.tw = json.loads(json.dumps(tw))
        for k, x in laeufe.items():
            self.st[k] = json.loads(json.dumps(x.st, default=str))
            self.log += [{"bot": k, **z} for z in x.log]
            self.trades += [{"bot": k, **z} for z in x.fertige]
        return laeufe

    def bis(self, von, bis, minute=1):
        for t in pd.date_range(pd.Timestamp(von) + pd.Timedelta(minutes=minute), bis, freq="15min"):
            self.lauf(t)


@functools.cache
def _regeln(bot):
    return yaml.safe_load(bot.vorab.read_text(encoding="utf-8"))["bot"]


@pytest.fixture(autouse=True)
def _konto(monkeypatch):
    monkeypatch.setattr(ub, "KONTO", KONTO)
    monkeypatch.setattr(ub, "regeln", _regeln)


def _reihe(epic: str, start: float, streuung: float, tage: int, saat: int, ende="2026-10-20", trend=0.0) -> pd.DataFrame:
    """Erfundene 5-Minuten-Kerzen: Zufallsschritte, Gold und US100 mit Wochenende und einer Stunde Pause am Tag."""
    t = pd.date_range(end=ende, periods=tage * 288, freq="5min")
    if epic in ("GOLD", "US100"):
        ny = ur._ort(t, ur.NY)
        t = t[(ny.hour != 17) & ~((ny.weekday == 5) | ((ny.weekday == 4) & (ny.hour >= 17)) | ((ny.weekday == 6) & (ny.hour < 18)))]
    z = np.random.default_rng(saat)
    c = start * np.exp(np.cumsum(z.standard_t(4, len(t)) * streuung + trend))
    o = np.r_[start, c[:-1]]
    rand = np.abs(z.normal(0, streuung, (2, len(t)))) * c / 2
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + rand[0], "low": np.minimum(o, c) - rand[1], "close": c}, index=t)


@pytest.fixture(scope="module")
def kurse():
    return {"GOLD": _reihe("GOLD", 3000, 0.0005, 330, 1, trend=5e-6), "BTCUSD": _reihe("BTCUSD", 70000, 0.0014, 230, 2),
            "ETHUSD": _reihe("ETHUSD", 2500, 0.0018, 230, 3), "US100": _reihe("US100", 20000, 0.0007, 230, 4)}


def _stunden(d):
    return d.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def _werte(bot_id):
    return next(_regeln(b)["werte"] for b in ub.BOTS if b.bot_id == bot_id)


def _aufschlag(kurse, sym):
    """Binance ist die Kursreihe selbst, Coinbase dieselbe mit einem Aufschlag, der alle paar Tage springt."""
    b = _stunden(kurse[sym])["close"]
    z = np.random.default_rng(9)
    return b * (1 + 1e-4 * np.repeat(z.normal(0, 1, len(b) // 48 + 1), 48)[: len(b)]), b


@pytest.fixture
def boersen_da(monkeypatch, kurse):
    """Coinbase und Binance ohne Netz. `uhr` ist die Börse, deren Zeit gilt."""
    uhr, reihen = {}, {sym: _aufschlag(kurse, sym) for sym in ub.PAARE}

    def hole(url):
        now = uhr["b"].now
        for sym, (produkt, paar) in ub.PAARE.items():
            cb, bn = reihen[sym]
            if f"/{produkt}/" in url:
                a, e = (pd.Timestamp(url.split(k)[1].split("Z")[0]) for k in ("start=", "end="))
                s = cb[(cb.index >= a) & (cb.index <= e) & (cb.index < now)]
                assert len(s) <= 300
                return [[int(t.timestamp()), 0, 0, 0, v, 1] for t, v in s.items()][::-1]
            if f"={paar}&" in url:
                return [[int(t.timestamp()) * 1000, "0", "0", "0", str(v), "1"] for t, v in bn[bn.index < now].iloc[-1000:].items()]
        raise AssertionError(url)
    monkeypatch.setattr(ub, "_json", hole)
    return uhr


# ---- Regeln ----

@pytest.mark.parametrize("bot", ub.BOTS, ids=lambda b: b.bot_id)
def test_regeldatei_passt_zum_code_und_ist_versiegelt(bot, monkeypatch):
    from suche.runde1 import journal_lines, last_value, sha256_text
    text = bot.vorab.read_text(encoding="utf-8")
    d = yaml.safe_load(text)
    r = d["bot"]
    assert (r["id"], r["name"], r["regel"], tuple(r["maerkte"])) == (bot.bot_id, bot.name, bot.regel, bot.maerkte)
    assert r["risiko_eur"] == ub.kb.RISIKO_EUR == 5.0 and set(r["nacht_pro_jahr"]) == {"kauf", "verkauf"}
    assert d["konto"]["name"] == ub.KONTO_NAME and d["ausfuehrung"]["frist_min"] == ub.FRIST.total_seconds() / 60
    assert "KEINEN versiegelten Test bestanden" in text and "Kein versiegelter Test" in r["rueckblick"]
    assert last_value(journal_lines(), bot.key) == sha256_text(text)
    if bot.regel == "hoch15":
        assert (r["werte"]["tage"], r["werte"]["min_stunden"]) == (ur.HOCH_TAGE, ur.MIN_STUNDEN_BROKER)


def test_ohne_passendes_siegel_oeffnet_der_bot_nichts(monkeypatch):
    monkeypatch.undo()                                      # die echte Funktion regeln
    from suche import runde1
    bot = ub.BOTS[0]
    assert ub.regeln(bot)["id"] == bot.bot_id
    monkeypatch.setattr(runde1, "journal_lines", lambda: [bot.key + "0" * 64])
    assert ub.regeln(bot) is None
    assert ub.status(bot, {}, None).startswith("keine Order: Regeln nicht festgelegt")
    assert not ub.faellig(bot, {}, pd.Timestamp("2026-10-14 10:01"), None)
    offen = {"maerkte": {"GOLD": {"trade": {"dealId": "D1"}}}}                # ein offener Trade wird trotzdem geführt
    assert ub.faellig(bot, offen, pd.Timestamp("2026-10-14 10:01"), None)


def _alle_signale(kurse, bis=None):
    k = {e: d if bis is None else d[d.index < bis] for e, d in kurse.items()}
    st = {e: _stunden(d) for e, d in k.items()}
    tg = {e: ur.tage(d, e != "GOLD") for e, d in st.items()}
    halb = k["US100"]["close"].resample("30min").last().dropna()
    halb.index += pd.Timedelta(minutes=30)
    aus = {("uebung-gold-schub", "GOLD"): ur.schub(st["GOLD"], tg["GOLD"], _werte("uebung-gold-schub"))}
    for sym in ("BTCUSD", "ETHUSD"):
        p = _werte("uebung-krypto-us100")
        t = pd.date_range("2026-03-10", k[sym].index[-1], freq="D").normalize() + pd.Timedelta(minutes=p["uhr_utc_min"])
        t = t[t <= k[sym].index[-1] + pd.Timedelta(minutes=5)]
        aus["uebung-krypto-us100", sym] = ur.gegen_vorbild(halb, tg[sym], t, p)
        aus["uebung-krypto-band4h", sym] = ur.band(st[sym], tg[sym], _werte("uebung-krypto-band4h"))
        cb, bn = (x[x.index < (bis or x.index[-1] + ub.STUNDE)] for x in _aufschlag(kurse, sym))
        aus["uebung-coinbase", sym] = ur.aufschlag(ur.aufschlag_z(cb, bn, _werte("uebung-coinbase")), tg[sym], _werte("uebung-coinbase"))
    return aus


def test_keine_regel_sieht_in_die_zukunft(kurse):
    """Alles nach einem Zeitpunkt abschneiden darf kein Signal davor ändern."""
    ganz = _alle_signale(kurse)
    assert all(len(s) > 5 for s in ganz.values()), {k: len(s) for k, s in ganz.items()}
    for bis in pd.to_datetime(["2026-08-03 14:00", "2026-09-09 13:30", "2026-10-01 07:00"]):
        for k, s in _alle_signale(kurse, bis).items():
            pd.testing.assert_frame_equal(s[s.index <= bis], ganz[k][ganz[k].index <= bis], check_freq=False, obj=str((k, bis)))


def test_die_marken_des_bots_sind_die_des_rueckblicks(kurse):
    st, p = _stunden(kurse["GOLD"]), _werte("uebung-gold-hoch15")
    alle = ur.marken(st, p)
    for tag in alle.index[[20, 60, 100, -1]]:
        vor = ur.broker_tage(st, tag)
        assert len(vor) == ur.HOCH_TAGE and vor.index[-1] < tag
        m = ur.marken_heute({str(i): [z["h"], z["l"]] for i, z in vor.iterrows()}, p)
        assert m == pytest.approx(tuple(alle.loc[tag]))
    assert all(np.isnan(ur.marken_heute({}, p)))


def test_ausbruch_und_ausstieg():
    assert ur.ausbruch(101, 99, 102, 100, 90) == 1 and ur.ausbruch(101, 100.5, 102, 100, 90) == 0
    assert ur.ausbruch(89, 88, 91, 100, 90) == -1 and ur.ausbruch(95, 94, 96, 100, 90) == 0
    p = {"halte_min": 1440, "ohne_wochenende": True}
    assert ur.ausstieg(pd.Timestamp("2026-10-16 10:00"), p) == pd.Timestamp("2026-10-19 10:00")       # Freitag auf Montag
    assert ur.ausstieg(pd.Timestamp("2026-10-14 10:00"), p) == pd.Timestamp("2026-10-15 10:00")
    assert ur.ausstieg(pd.Timestamp("2026-10-16 10:00"), {"halte_min": 1440}) == pd.Timestamp("2026-10-17 10:00")


# ---- ganze Tage ----

def test_sechs_tage_gegen_den_nachgestellten_broker(kurse, boersen_da):
    """Jeder Trade gehört zu einem Signal der Regel, jedes Signal wird genommen oder hat einen Grund, und das Buch stimmt mit
    dem Broker überein."""
    von, bis = pd.Timestamp("2026-09-12"), pd.Timestamp("2026-09-18 15:00")
    b = boersen_da["b"] = Boerse(kurse, von)
    s = Spiel(b)
    s.bis(von, bis)
    assert s.fehler == [] and b.hedging                     # eingeschaltet, solange nichts offen war
    soll = _alle_signale(kurse)
    offen = [{"bot": k, **m["trade"]} for k, st in s.st.items() for m in st["maerkte"].values() if m["trade"]]
    alle = [*s.trades, *offen]
    assert len({t["bot"] for t in alle}) >= 4, {t["bot"] for t in alle}
    for t in alle:
        if t["bot"] != "uebung-gold-hoch15":
            assert soll[t["bot"], t["markt"]].loc[pd.Timestamp(t["grenze"]), "d"] == t["richtung"], t
    genommen = {(t["bot"], t["markt"], t["grenze"]) for t in alle}
    for (bot, sym), x in soll.items():
        halten = pd.Timedelta(minutes=_werte(bot)["halte_min"])
        for zeit in x.index[(x.index > von) & (x.index < bis)]:
            if (bot, sym, str(zeit)) in genommen:
                continue
            belegt = [t for t in alle if (t["bot"], t["markt"]) == (bot, sym) and pd.Timestamp(t["grenze"]) < zeit]
            assert belegt and zeit - pd.Timestamp(belegt[-1]["grenze"]) <= halten + pd.Timedelta(days=2), (bot, sym, zeit)
    assert {str(t["dealId"]) for t in offen} == set(b.pos)
    assert len({t["dealId"] for t in alle}) == len(alle) == b.nr
    for t in s.trades:                                      # Stop höchstens ein wenig schlechter als 1 R, Zeit eingehalten
        assert t["grund"] in ("stop", "ziel", "zeit") and t["r"] > -1.6, t
    assert ur.HOCH_TAGE == len(s.tw["GOLD"]["spannen"])


# ---- einzelne Lagen ----

ZEIT = pd.Timestamp("2026-10-14 10:01")


def _nur(monkeypatch, **lagen):
    """Ersetzt die Lagen: Name der Regel -> (Richtung, Stop-Abstand, Ziel-Abstand) oder None."""
    for name in ("hoch15", "vorbild", "band", "schub", "aufschlag"):
        sig = lagen.get(name)
        monkeypatch.setattr(ub.Lauf, f"lage_{name}", lambda self, p, sig=sig: (sig, {"tag": "x"}))


def _spiel(kurse, now=ZEIT, **kw):
    return Spiel(Boerse(kurse, now, **kw))


def test_order_mit_stop_und_ziel_und_nie_zweimal(kurse, monkeypatch):
    _nur(monkeypatch, hoch15=(1, 20.0, 70.0))
    s = _spiel(kurse)
    s.lauf(ZEIT)
    bid = s.b.bid("GOLD")[0]
    (p,) = s.b.pos.values()
    assert p["direction"] == "BUY" and p["stopLevel"] == round(bid - 20, 2) and p["profitLevel"] == round(bid + 70, 2)
    assert p["size"] == pytest.approx(5 * 1.1 / 20, abs=0.01)                 # 5 Euro bis zum Stop
    s.lauf(ZEIT)                                                              # derselbe Lauf noch einmal
    s.lauf(ZEIT + pd.Timedelta(minutes=15))
    assert s.b.nr == 1
    tr = s.st["uebung-gold-hoch15"]["maerkte"]["GOLD"]["trade"]
    assert tr["dealId"] in s.b.pos and {"richtung", "size", "entry", "stop", "dist", "bis_utc", "opened_utc"} <= set(tr)
    s.b.schluss(tr["dealId"], tr["ziel"], "TP", s.b.now)
    _nur(monkeypatch)
    s.lauf(ZEIT + pd.Timedelta(minutes=30))
    assert s.trades[0]["grund"] == "ziel" and s.trades[0]["r"] > 3 and s.st["uebung-gold-hoch15"]["trades"] == 1


def test_zeitausstieg_und_neuer_trade_im_selben_lauf(kurse, monkeypatch):
    t = pd.Timestamp("2026-10-13 13:31")
    _nur(monkeypatch, vorbild=(-1, 20000.0, 0.0))
    s = _spiel(kurse, t)
    s.lauf(t)
    assert {p["direction"] for p in s.b.pos.values()} == {"SELL"} and len(s.b.pos) == 1      # bei Ether wäre der Stop über null
    s.lauf(t + pd.Timedelta(days=1))
    assert [x["grund"] for x in s.trades] == ["zeit"] and s.trades[0]["naechte"] == 1 and s.trades[0]["gebuehr_r"] > 0
    assert len(s.b.pos) == 1 and s.b.nr == 2


def test_frist_verfaellt_ohne_order(kurse, monkeypatch):
    _nur(monkeypatch, schub=(1, 40.0, 0.0))
    s = _spiel(kurse)
    s.lauf(ZEIT + pd.Timedelta(minutes=30))
    assert s.b.nr == 0
    m = s.st["uebung-gold-schub"]["maerkte"]["GOLD"]
    assert m["letzte_pruefung"]["ergebnis"] == "Start des Bots nach der Signalzeit"
    s.lauf(ZEIT + pd.Timedelta(minutes=95))
    assert "verfallen: In der Frist kam kein Lauf" in s.st["uebung-gold-schub"]["maerkte"]["GOLD"]["letzte_pruefung"]["ergebnis"]
    s.lauf(ZEIT + pd.Timedelta(minutes=135))
    assert s.b.nr == 1


def test_gegenposition_nur_mit_hedging(kurse, monkeypatch):
    fremd = {"dealId": "F1", "epic": "US500", "direction": "BUY", "level": 6000.0, "size": 0.1, "stopLevel": 5900.0}
    _nur(monkeypatch, hoch15=(1, 20.0, 70.0), schub=(-1, 40.0, 0.0))
    s = _spiel(kurse)
    s.b.fremd = [fremd]                                     # ein Index-Bot hat etwas offen, Hedging geht nicht an
    s.lauf(ZEIT)
    assert [p["direction"] for p in s.b.pos.values()] == ["BUY"] and not s.b.hedging
    gruende = [z["gruende"] for z in s.log if z["event"] == "Einstieg ausgelassen"]
    assert gruende == [["ohne Hedging würde die Order eine andere Position schließen"]]
    s = _spiel(kurse)
    s.lauf(ZEIT)
    assert sorted(p["direction"] for p in s.b.pos.values()) == ["BUY", "SELL"] and s.b.hedging and s.tw["hedging"]


def test_order_ohne_bestaetigung_wird_gefunden_und_nicht_verwechselt(kurse, monkeypatch):
    _nur(monkeypatch, hoch15=(1, 20.0, 70.0), schub=(1, 20.0, 0.0))
    s = _spiel(kurse)
    s.b.order_fehler = True
    echte = Boerse.positions
    monkeypatch.setattr(Boerse, "positions", lambda self: [] if self.nr else echte(self))     # die Liste kommt zu spät
    s.lauf(ZEIT)
    assert s.b.nr == 2 and all(s.st[b]["maerkte"]["GOLD"]["ungeklaert"] for b in ("uebung-gold-hoch15", "uebung-gold-schub"))
    monkeypatch.setattr(Boerse, "positions", echte)
    s.b.order_fehler = False
    s.b.pos.pop("D2")                                       # nur die Order des ersten Bots kam an
    s.lauf(ZEIT + pd.Timedelta(minutes=2))
    assert s.st["uebung-gold-hoch15"]["maerkte"]["GOLD"]["trade"]["dealId"] == "D1"
    assert s.st["uebung-gold-schub"]["maerkte"]["GOLD"]["trade"] is None      # er nimmt den Trade des anderen nicht
    assert s.b.nr == 2


def test_abgelehnte_order(kurse, monkeypatch):
    _nur(monkeypatch, schub=(1, 40.0, 0.0))
    s = _spiel(kurse)
    s.b.ablehnen = True
    s.lauf(ZEIT)
    s.lauf(ZEIT + pd.Timedelta(minutes=15))
    assert s.b.nr == 1 and not s.b.pos and [z["event"] for z in s.log] == ["Order abgelehnt"]
    assert "RISK_CHECK" in s.st["uebung-gold-schub"]["maerkte"]["GOLD"]["letzte_pruefung"]["ergebnis"]


def test_geld_bleibt_fuer_die_index_bots(kurse, monkeypatch):
    _nur(monkeypatch, band=(1, 1500.0, 0.0))
    s = _spiel(kurse, frei=202.0)
    s.lauf(ZEIT)
    grund = next(z["gruende"][0] for z in s.log if z["markt"] == "BTCUSD")
    assert s.b.nr == 0 and "200 € bleiben für die anderen Bots" in grund


def test_boerse_nicht_lesbar_wartet_und_verfaellt(kurse, monkeypatch):
    def kaputt(url):
        raise OSError("weg")
    monkeypatch.setattr(ub, "_json", kaputt)
    s = _spiel(kurse)
    s.lauf(ZEIT - pd.Timedelta(hours=1))
    s.lauf(ZEIT + pd.Timedelta(minutes=30))
    m = s.st["uebung-coinbase"]["maerkte"]["BTCUSD"]
    assert "nicht lesbar" in m["letzte_pruefung"]["ergebnis"] and s.fehler == []
    from suche import wache
    bot = next(b for b in ub.BOTS if b.bot_id == "uebung-coinbase")
    assert wache.stumm_art(ub.status(bot, s.st["uebung-coinbase"], {"werte": {}})) is not None       # die Wache sieht es


def test_ein_fehler_haelt_die_anderen_nicht_auf(kurse, monkeypatch):
    _nur(monkeypatch, schub=(1, 40.0, 0.0))
    monkeypatch.setattr(ub.Lauf, "lage_band", lambda self, p: 1 / 0)
    s = _spiel(kurse)
    s.lauf(ZEIT)
    assert len(s.fehler) == 1 and s.fehler[0].startswith("uebung-krypto-band4h: ZeroDivisionError") and s.b.nr == 1


def test_trockenlauf_und_falsches_konto_senden_nichts(kurse, monkeypatch):
    _nur(monkeypatch, schub=(1, 40.0, 0.0), hoch15=(1, 20.0, 70.0))
    s = _spiel(kurse)
    s.lauf(ZEIT, send=False)
    assert s.b.calls == [] and {z["event"] for z in s.log} == {"würde kaufen"}
    monkeypatch.setattr(ub, "KONTO", "")
    with pytest.raises(RuntimeError, match="nichts gehandelt"):
        ub.run(s.b, {}, ZEIT.to_pydatetime())
    monkeypatch.setattr(ub, "KONTO", "9000777")
    with pytest.raises(RuntimeError, match="nichts gehandelt"):
        ub.run(s.b, {}, ZEIT.to_pydatetime())
    assert s.b.calls == []


def test_am_wochenende_ruht_gold_und_krypto_laeuft_weiter():
    sa = pd.Timestamp("2026-10-17 10:01")
    da = {b.bot_id for b in ub.BOTS if ub.faellig(b, {}, sa, ub.regeln(b))}
    assert da == {"uebung-krypto-band4h", "uebung-coinbase"}
    assert ub.faellig(ub.BOTS[1], {}, pd.Timestamp("2026-10-17 13:31"), ub.regeln(ub.BOTS[1]))
    offen = {"maerkte": {"GOLD": {"trade": {"dealId": "D1"}}}}
    assert not ub.faellig(ub.BOTS[0], offen, sa, None)


# ---- Journal, Konto, Ablauf ----

def test_journal_ohne_kontonummer_und_nur_bei_aenderung(kurse, monkeypatch, tmp_path):
    _nur(monkeypatch, schub=(1, 40.0, 0.0))
    s = _spiel(kurse)
    lauf = s.lauf(ZEIT)["uebung-gold-schub"]
    bot = lauf.bot
    assert ub.schreiben(bot, lauf.st, lauf.log, lauf.fertige, lauf.blick, tmp_path)
    assert not ub.schreiben(bot, {**lauf.st, "stand": "später"}, [], [], {}, tmp_path)
    karte = json.loads((tmp_path / f"{bot.bot_id}.json").read_text(encoding="utf-8"))
    assert karte["uebung"] and karte["konto"] == "US500" and "Kauf offen" in karte["status"] and len(karte["offen"]) == 1
    assert "Kein versiegelter Test" in karte["backtest"]
    assert not any(KONTO in p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json*"))
    from suche import abgleich
    assert [x["dealId"] for x in abgleich.offene(json.loads(json.dumps(lauf.st)))] == ["D1"]      # der Abgleich findet ihn


def test_ohne_zugang_und_ohne_arbeit_meldet_er_sich_nicht_an(monkeypatch, capsys):
    from gold.bot import runner
    for k in runner.CRED_KEYS:
        monkeypatch.delenv(k, raising=False)
    assert ub.main([]) == 0 and "übersprungen" in capsys.readouterr().out
    for k in runner.CRED_KEYS:
        monkeypatch.setenv(k, "x")
    monkeypatch.setattr(ub, "faellig", lambda *a: False)
    assert ub.main([]) == 0 and "nichts zu tun" in capsys.readouterr().out


def test_konto_und_listen():
    from suche import krypto_bollinger_bot, mitnutzer, schluss_pruefen, tokio_bot
    alle = {b["bot"]: b for b in mitnutzer.bots()}
    for b in ub.BOTS:
        assert alle[b.bot_id]["konto_name"] == "US500" and alle[b.bot_id]["neu"] and b.bot_id in schluss_pruefen.EINZELN
        assert (ROOT / "journal" / f"{b.bot_id}.json").exists()
    konto = ub.konto_id()
    assert konto and not konto.endswith(ub.sb.HAUPT_ENDUNG)
    assert konto not in (tokio_bot.KONTO, krypto_bollinger_bot.KONTO)
    # auf dem Konto handelt sonst niemand Gold oder Krypto
    assert {b for b, e in alle.items() if e["konto"] == konto and not b.startswith("uebung-")} <= {"pine-tp3"}


def test_ablauf_im_workflow():
    wf = (ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    assert "python -m pytest -q tests/test_uebung_bots.py" in wf and "touch .tests-ok/uebung" in wf
    assert "python -m suche.uebung_bots --dry-run" in wf
    assert wf.index("suche.uebung_bots") < wf.index("suche.buendel_bot")
