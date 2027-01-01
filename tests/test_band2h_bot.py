"""Ausbruch aus dem 2-Std.-Band (suche/band2h_bot.py): Regel ohne Blick in die Zukunft, Wochen gegen den nachgestellten Broker aus
tests/test_uebung_bots.py, Wochenende, Frist, fremde Positionen. Alle Kurse und Kontonummern hier sind erfunden."""
from __future__ import annotations

import json
from datetime import timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import band2h_bot as bb
from suche import mitnutzer, schluss_pruefen
from suche import uebung_bots as ub
from suche import uebung_regeln as ur
from suche import wache
from tests.test_uebung_bots import HAUPT, KONTO, Boerse, _reihe, _stunden

mitnutzer.bots()                    # erst mit der echten journal/konten.json importieren, dann die Fixture unten

ROOT = Path(__file__).resolve().parents[1]
REGEL = yaml.safe_load(bb.VORAB.read_text(encoding="utf-8"))
W = REGEL["bot"]["werte"]
MINUTE = pd.Timedelta(minutes=1)
START = pd.Timestamp("2027-01-18 00:00")


class Drei(Boerse):
    """Dieselbe Börse mit US100, US500 und Dollar/Yen auf Account 4. Gewinn und Verlust bei Dollar/Yen sind in Yen."""

    def accounts(self):
        return [{**a, "accountName": "Account 4" if a["accountId"] == KONTO else a["accountName"]} for a in super().accounts()]

    def market(self, epic):
        if epic == "EURJPY":
            return {"snapshot": {"bid": 160.0, "offer": 160.0}}
        if epic not in bb.BOT.maerkte:
            return super().market(epic)
        bid, frisch = self.bid(epic)
        yen = epic == "USDJPY"
        klein = {"US100": 0.001, "US500": 0.01, "USDJPY": 100.0}[epic]
        return {"snapshot": {"bid": bid, "offer": bid + self.spread[epic], "decimalPlacesFactor": 3 if yen else 1,
                             "marketStatus": "TRADEABLE" if frisch and epic not in self.zu else "CLOSED"},
                "instrument": {"currency": "JPY" if yen else "USD", "lotSize": 1, "marginFactor": 3.33 if yen else 5, "marginFactorUnit": "PERCENTAGE"},
                "dealingRules": {"minDealSize": {"value": klein}, "minSizeIncrement": {"value": klein},
                                 "minStopOrProfitDistance": {"unit": "PERCENTAGE", "value": 0.01}}}


@pytest.fixture(scope="module")
def kurse():
    ende = "2027-03-06"
    k = {"US100": _reihe("US100", 24000, 0.0004, 430, 11, ende=ende, trend=3e-6), "US500": _reihe("US100", 6800, 0.0003, 430, 12, ende=ende, trend=3e-6),
         "USDJPY": _reihe("USDJPY", 155, 0.00015, 430, 13, ende=ende)}
    ny = ur._ort(k["USDJPY"].index, ur.NY)               # Dollar/Yen hat keine Pause am Tag, aber dasselbe Wochenende
    k["USDJPY"] = k["USDJPY"][~((ny.weekday == 5) | ((ny.weekday == 4) & (ny.hour >= 17)) | ((ny.weekday == 6) & (ny.hour < 17)))]
    return k


@pytest.fixture(autouse=True)
def _konto(monkeypatch):
    monkeypatch.setattr(bb, "KONTO", KONTO)
    monkeypatch.setattr(ub, "regeln", lambda bot: REGEL["bot"])


class Spiel:
    def __init__(self, kurse, now, **kw):
        self.b = Drei(kurse, now, spread={"US100": 1.8, "US500": 0.6, "USDJPY": 0.01}, **kw)
        self.st, self.log, self.trades, self.anmeldungen = {}, [], [], []

    def lauf(self, t, send=True):
        self.b.lauf_bis(t)
        if not bb.faellig(self.st, self.b.now, ub.regeln(bb.BOT)):
            self.st = json.loads(json.dumps(bb.leer(self.st, self.b.now)))
            return None
        self.anmeldungen.append(self.b.now)
        x = bb.run(self.b, self.st, self.b.now.to_pydatetime().replace(tzinfo=timezone.utc), send)
        assert self.b.account_id == HAUPT                                  # das Konto wird immer zurückgestellt
        assert not [e for e in x.log if e["event"] == "Fehler"], x.log
        self.st = json.loads(json.dumps(x.st, default=str))
        self.log += x.log
        self.trades += x.fertige
        return x

    def bis(self, von, bis):
        for t in pd.date_range(pd.Timestamp(von) + MINUTE, bis, freq="15min"):
            self.lauf(t)

    def m(self, sym="US100"):
        return self.st["maerkte"][sym]

    def status(self):
        return bb.status(self.st, ub.regeln(bb.BOT), self.b.now)


def _nur(monkeypatch, **lagen):
    """Ersetzt die Regel: Markt -> (Richtung, Stop-Abstand, Ziel-Abstand)."""
    monkeypatch.setattr(bb.Lauf, "lage_band2h", lambda self, w: (lagen.get(self.sym), {}))


# ---- Regeldatei ----

def test_regeldatei_passt_zum_code_und_ist_versiegelt():
    from suche.runde1 import journal_lines, last_value, sha256_text
    text, r = bb.VORAB.read_text(encoding="utf-8"), REGEL["bot"]
    assert (r["id"], r["name"], r["regel"], tuple(r["maerkte"])) == (bb.BOT.bot_id, bb.BOT.name, bb.BOT.regel, bb.BOT.maerkte)
    assert REGEL["konto"]["name"] == bb.KONTO_NAME == "Account 4" and r["risiko_eur"] == 5.0 and set(W["maerkte"]) == set(bb.BOT.maerkte)
    assert REGEL["ausfuehrung"]["frist_min"] == ub.FRIST.total_seconds() / 60 and REGEL["ausfuehrung"]["pause_r"] == ub.kb.PAUSE_R
    assert "KEIN versiegelter Test bestanden" in text and "Kein versiegelter Test" in r["rueckblick"]
    assert last_value(journal_lines(), bb.KEY) == sha256_text(text)


def test_ohne_passendes_siegel_oeffnet_er_nichts(monkeypatch, kurse):
    monkeypatch.setattr(ub, "regeln", lambda bot: None)
    s = Spiel(kurse, START)
    s.lauf(START + pd.Timedelta(hours=5, minutes=1))
    assert not s.anmeldungen and not s.b.calls and s.status().startswith("keine Order: Regeln nicht festgelegt")
    assert bb.faellig({"maerkte": {"US100": {"trade": {"dealId": "D1"}}}}, START, None)          # ein offener Trade wird trotzdem geführt


# ---- Kerzen und Signale ----

def test_kerzen_beginnen_um_18_uhr_new_york_auch_in_der_sommerzeit(kurse):
    for tag in ("2027-01-20", "2026-07-15"):
        k = bb.kerzen(_stunden(kurse["US100"]).loc[tag: str((pd.Timestamp(tag) + pd.Timedelta(days=1)).date())])
        ny = ur._ort(k.index, ur.NY)
        assert set(ny.hour % 2) == {0} and 18 in set(ny.hour)
    st = _stunden(kurse["US100"])
    k = bb.kerzen(st)
    ende = pd.Timestamp("2027-01-20 19:00")                                # 14 Uhr New York
    zwei = st.loc[ende - pd.Timedelta(hours=2): ende - pd.Timedelta(hours=1)]
    assert len(zwei) == 2 and k.loc[ende].tolist() == [zwei["open"].iloc[0], zwei["high"].max(), zwei["low"].min(), zwei["close"].iloc[1]]
    pause = pd.Timestamp("2027-01-20 23:00")                               # die Kerze ab 16 Uhr hat bei den Indizes nur eine Stunde
    assert k.loc[pause, "close"] == st.loc[pause - pd.Timedelta(hours=2), "close"]
    for t in pd.date_range("2027-03-12", "2027-03-16", freq="17min"):      # über die Zeitumstellung, sie liegt am Wochenende
        if ub.gold_zu(t):
            continue
        g = bb.grenze(t)
        assert pd.Timedelta(0) <= t - g < pd.Timedelta(hours=2) and ur._ort([g], ur.NY)[0].hour % 2 == 0


def test_die_regel_sieht_nicht_in_die_zukunft(kurse):
    for sym in bb.BOT.maerkte:
        m, st = W["maerkte"][sym], _stunden(kurse[sym])
        ganz = bb.signale(st, m, W)
        assert len(ganz) > 40 and set(ganz["d"]) == ({1} if m["seite"] == "Kauf" else {1, -1})
        trend = bb.tagestrend(st, ganz.index)
        for bis in pd.to_datetime(["2026-08-04 14:00", "2026-11-18 03:00", "2027-02-10 21:00"]):
            kurz = st[st.index < bis]
            teil = bb.signale(kurz, m, W)
            pd.testing.assert_frame_equal(teil[teil.index <= bis], ganz[ganz.index <= bis], check_freq=False)
            n = int((ganz.index <= bis).sum())
            assert (bb.tagestrend(kurz, ganz.index[:n]) == trend[:n]).all()


def test_wenige_wochen_kerzen_geben_dieselben_signale_wie_alle(kurse):
    """Der Bot holt nur TAGE_BAND Tage Stundenkerzen. RSI und ATR sind dann eingeschwungen."""
    for sym in bb.BOT.maerkte:
        m, st = W["maerkte"][sym], _stunden(kurse[sym])
        ganz = bb.signale(st, m, W)
        for t in ganz.index[ganz.index > "2026-06-01"][::7]:
            teil = bb.signale(st[(st.index >= t - pd.Timedelta(days=bb.TAGE_BAND)) & (st.index < t)], m, W)
            assert teil.index[-1] == t and teil["d"].iloc[-1] == ganz.loc[t, "d"] and teil["sd"].iloc[-1] == pytest.approx(ganz.loc[t, "sd"], rel=1e-4)


# ---- Wochen gegen den nachgestellten Broker ----

def test_sechs_wochen_nimmt_er_jedes_signal_oder_nennt_den_grund(kurse):
    ende = pd.Timestamp("2027-03-05 21:00")
    s = Spiel(kurse, "2027-01-17 23:00")
    s.bis("2027-01-17 23:00", ende)
    offen = [m["trade"] for m in s.st["maerkte"].values() if m.get("trade")]
    alle = [*s.trades, *offen]
    assert len(s.trades) > 15 and {t["markt"] for t in alle} == set(bb.BOT.maerkte) and {t["grund"] for t in s.trades} == {"stop", "ziel", "zeit"}
    for sym in bb.BOT.maerkte:
        m, st = W["maerkte"][sym], _stunden(kurse[sym])
        g = bb.signale(st, m, W)
        if m["trend"]:
            g = g[bb.tagestrend(st, g.index) == g["d"].to_numpy()]
        g = g[(g.index >= START) & (g.index < ende)]
        mein = {pd.Timestamp(t["grenze"]): t for t in alle if t["markt"] == sym}
        assert mein and set(mein) <= set(g.index)
        for t, x in mein.items():
            assert x["richtung"] == g.loc[t, "d"] and x["dist"] == pytest.approx(g.loc[t, "sd"], rel=1e-3) and x["spaet_min"] == 1
            if x.get("grund") == "zeit":
                zu = pd.Timestamp(x["closed_utc"]).tz_localize(None)
                assert zu >= t + pd.Timedelta(hours=m["halte_std"]) and (zu - t <= pd.Timedelta(hours=m["halte_std"] + 1) or t.weekday() == 4), x
            assert x.get("grund") != "ziel" or m["ziel_stops"]
        for t in g.index.difference(list(mein)):           # ausgelassen nur, wenn ein Trade lief, eben zuging oder der Markt zu war
            vorher = [x for z, x in mein.items() if z < t]
            zu = ub.gold_zu(t) or bb.ohne_kerze(sym, t) or not (kurse[sym].index == t).any()
            lief = vorher and pd.Timestamp(vorher[-1].get("closed_utc") or ende).tz_localize(None) >= t if vorher else False
            assert zu or lief, (sym, t)
    for t in s.trades:
        assert t["r"] > -3 and t["gebuehr_r"] >= 0 and t["size"] > 0
    # Zwischen zwei Kerzen meldet er sich nur an, wenn etwas offen ist
    assert not [t for t in s.anmeldungen if ub.gold_zu(t)]
    assert not [e for e in s.log if e["event"] in ("Order abgelehnt", "Order ohne Bestätigung")]


def test_risiko_stop_und_ziel_in_euro_und_yen(kurse, monkeypatch):
    _nur(monkeypatch, US100=(1, 100.0, 100.0), USDJPY=(-1, 0.6, 0.0))
    t = pd.Timestamp("2027-01-20 15:01")
    s = Spiel(kurse, t)
    s.lauf(t)
    a, y = s.m()["trade"], s.m("USDJPY")["trade"]
    assert a["size"] * 100 / 1.10 == pytest.approx(5, abs=0.1) and y["size"] * 0.6 / 160 == pytest.approx(5, abs=0.4)
    bid = s.b.bid("US100")[0]
    assert (a["stop"], a["ziel"]) == (round(bid - 100, 1), round(bid + 100, 1)) and y["ziel"] is None and y["stop"] > s.b.bid("USDJPY")[0]
    assert {p["direction"] for p in s.b.pos.values()} == {"BUY", "SELL"} and not s.b.hedging      # er stellt am Konto nichts um
    assert (a["satz_nacht"], y["satz_nacht"]) == (0.065, 0.02) and s.m("US500")["trade"] is None
    assert "US100: Kauf offen" in s.status() and "Dollar/Yen: Verkauf offen" in s.status()


def test_nach_der_haltezeit_ist_schluss_und_erst_die_naechste_kerze_zaehlt(kurse, monkeypatch):
    _nur(monkeypatch, US100=(1, 9000.0, 9000.0))
    t = pd.Timestamp("2027-01-20 13:01")
    s = Spiel(kurse, t)
    s.lauf(t)
    erster = s.m()["trade"]
    s.lauf("2027-01-20 20:46")
    assert s.m()["trade"]["dealId"] == erster["dealId"]
    s.lauf("2027-01-20 21:01")
    assert s.trades[0]["grund"] == "zeit" and s.m()["trade"] is None and "Trade ging eben zu" in s.m()["letzte_pruefung"]["ergebnis"]
    s.lauf("2027-01-20 21:16")
    assert s.b.nr == 1
    s.lauf("2027-01-20 23:01")
    assert s.b.nr == 2 and s.m()["trade"]


def test_ueber_das_wochenende(kurse, monkeypatch):
    """Freitag gekauft, die Haltezeit endet, wenn der Markt zu ist: Der erste Lauf am Sonntag schließt. Dann gibt es noch keine Kerze."""
    _nur(monkeypatch, US100=(1, 9000.0, 9000.0))
    s = Spiel(kurse, "2027-01-22 17:01")
    s.lauf("2027-01-22 17:01")
    assert s.m()["trade"]["bis_utc"] == "2027-01-23 01:00:00"
    n = len(s.anmeldungen)
    s.bis("2027-01-22 22:15", "2027-01-24 22:59")
    assert len(s.anmeldungen) == n and s.m()["trade"]
    s.lauf("2027-01-24 23:01")
    assert s.trades[0]["grund"] == "zeit" and s.trades[0]["naechte"] >= 2 and s.m()["trade"] is None
    s.st["maerkte"]["US100"]["letzte_grenze"] = None
    s.lauf("2027-01-24 23:16")
    assert "die Woche beginnt" in s.m()["letzte_pruefung"]["ergebnis"] and wache.stumm_art(s.status()) is None and s.b.nr == 1


def test_frist_feiertag_und_fehlende_kerze(kurse, monkeypatch):
    t = pd.Timestamp("2027-01-20 15:00")
    s = Spiel(kurse, t)
    s.b.zu = {"US100"}
    s.lauf(t + MINUTE)
    assert s.m()["letzte_pruefung"]["ergebnis"] == "Markt zu" and s.b.nr == 0
    s.lauf(t + pd.Timedelta(hours=2, minutes=40))
    assert ub.VERFALLEN in s.m()["letzte_pruefung"]["ergebnis"]            # kein Lauf in den ersten 25 Minuten
    s = Spiel(kurse, t)
    s.lauf(t + pd.Timedelta(minutes=40))
    assert s.m()["letzte_pruefung"]["ergebnis"] == "Start des Bots nach der Signalzeit"
    echt = ub.kb.stundenkerzen
    monkeypatch.setattr(ub.kb, "stundenkerzen", lambda *a: echt(*a).iloc[:-1])      # der Broker liefert die letzte Kerze zu spät
    s = Spiel(kurse, t)
    s.lauf(t + MINUTE)
    assert s.m().get("letzte_grenze") is None and s.m()["wartet"] == "die letzte Stundenkerze fehlt noch"
    monkeypatch.setattr(ub.kb, "stundenkerzen", echt)
    s.lauf(t + 16 * MINUTE)
    assert s.m()["letzte_grenze"] == str(t) and "wartet" not in s.m()


@pytest.mark.parametrize("sym", bb.MIT_PAUSE)
@pytest.mark.parametrize("t", ["2027-01-20 23:00", "2027-02-10 23:00"])
def test_kerze_bis_18_uhr_zaehlt_mit_und_ohne_pause_beim_broker(kurse, monkeypatch, sym, t):
    """Capital.com handelt US100 und US500 auch zwischen 17 und 18 Uhr New York. Bis zum 01.01.2027 wartete der Bot dann auf eine Kerze, die schon da
    war, und prüfte die Grenze um 18 Uhr nie ("die letzte Stundenkerze fehlt noch")."""
    monkeypatch.setattr(bb.Lauf, "trend", lambda self: 1)
    t = pd.Timestamp(t)
    ab = t - pd.Timedelta(hours=1)
    stunde = kurse[sym].loc[ab - pd.Timedelta(hours=1): ab - MINUTE]
    assert len(stunde) and not len(kurse[sym].loc[ab: t - MINUTE])
    ohne_pause = {**kurse, sym: pd.concat([kurse[sym], stunde.set_axis(stunde.index + pd.Timedelta(hours=1))]).sort_index()}
    for k, letzte in ((kurse, ab - pd.Timedelta(hours=1)), (ohne_pause, ab)):
        s = Spiel(k, t - pd.Timedelta(hours=4))
        s.st = {"start": "2026-01-01T00:00:00"}
        gesehen = []
        echt = bb.signale
        monkeypatch.setattr(bb, "signale", lambda st, m, w: gesehen.append(st.index[-1]) or echt(st, m, w))
        s.lauf(t + MINUTE)
        monkeypatch.setattr(bb, "signale", echt)
        assert letzte in gesehen and s.m(sym)["letzte_grenze"] == str(t) and "wartet" not in s.m(sym)


def test_gegen_den_tagestrend_nimmt_er_den_ausbruch_nicht(kurse, monkeypatch):
    monkeypatch.setattr(bb.Lauf, "trend", lambda self: -1)
    st = _stunden(kurse["US500"])
    g = bb.signale(st, W["maerkte"]["US500"], W)
    t = next(t for t in g.index if t > START and not ub.gold_zu(t) and not bb.ohne_kerze("US500", t) and (kurse["US500"].index == t).any())
    s = Spiel(kurse, t)
    s.lauf(t + MINUTE)
    assert s.m("US500")["trade"] is None and s.m("US500")["letzte_pruefung"]["grund"] == "Ausbruch gegen den Tagestrend (Kauf)"


# ---- Konto ----

def test_vor_dem_start_meldet_er_sich_nie_an(kurse):
    s = Spiel(kurse, "2026-12-21 00:00")
    s.bis("2026-12-23 00:00", "2026-12-27 23:59")
    assert not s.anmeldungen and s.status() == "wartet auf den Start am 28.12.2026" and wache.stumm_art(s.status()) is None


def test_fremde_position_im_markt_laesst_er_liegen(kurse, monkeypatch):
    _nur(monkeypatch, US100=(1, 100.0, 100.0), US500=(1, 30.0, 90.0))
    t = pd.Timestamp("2027-01-20 15:01")
    s = Spiel(kurse, t)
    s.b.fremd = [{"dealId": "F1", "epic": "US100", "direction": "SELL", "level": 1.0, "size": 1.0, "stopLevel": 2.0},
                 {"dealId": "G1", "epic": "GOLD", "direction": "SELL", "level": 1.0, "size": 1.0, "stopLevel": 2.0}]
    s.lauf(t)
    assert "die nicht im Journal steht" in s.m()["letzte_pruefung"]["ergebnis"] and s.m("US500")["trade"] and s.b.nr == 1
    s.lauf(t + pd.Timedelta(hours=26))
    assert not [c for c in s.b.calls if c[0] == "DELETE" and c[1] in ("F1", "G1")] and not [c for c in s.b.calls if "preferences" in c[1]]


def test_probelauf_wenig_geld_und_falsches_konto(kurse, monkeypatch):
    _nur(monkeypatch, US100=(1, 100.0, 100.0))
    t = pd.Timestamp("2027-01-20 15:01")
    s = Spiel(kurse, t)
    s.lauf(t, send=False)
    assert not s.b.calls and s.log[-1]["event"] == "würde kaufen"
    s = Spiel(kurse, t, frei=210.0)
    s.lauf(t)
    assert s.b.nr == 0 and "200 € bleiben für die anderen Bots" in s.m()["letzte_pruefung"]["ergebnis"]
    monkeypatch.setattr(bb, "KONTO", "9999999")
    with pytest.raises(RuntimeError, match="nichts gehandelt"):
        bb.run(s.b, {}, t.to_pydatetime(), True)
    monkeypatch.setattr(bb, "KONTO", "")
    with pytest.raises(RuntimeError, match="nichts gehandelt"):
        bb.run(s.b, {}, t.to_pydatetime(), True)


def test_nach_25_r_verlust_macht_er_pause(kurse, monkeypatch):
    _nur(monkeypatch, US100=(1, 100.0, 100.0))
    t = pd.Timestamp("2027-01-20 15:01")
    s = Spiel(kurse, t)
    s.st = {"summe_r": -24.5, "trades": 60, "maerkte": {}}
    s.lauf(t)
    d = s.m()["trade"]["dealId"]
    s.b.schluss(d, s.m()["trade"]["stop"], "SL", t)
    s.lauf(t + pd.Timedelta(minutes=15))
    assert s.trades[0]["grund"] == "stop" and s.st["pausiert"] and s.status().startswith("Pause: ")
    s.lauf(t + pd.Timedelta(hours=2))
    assert s.b.nr == 1 and s.m()["trade"] is None


def test_order_ohne_bestaetigung_gibt_keine_zweite(kurse, monkeypatch):
    _nur(monkeypatch, US100=(1, 100.0, 100.0))
    t = pd.Timestamp("2027-01-20 15:01")
    s = Spiel(kurse, t)
    s.b.order_fehler = True
    s.lauf(t)
    s.b.order_fehler = False
    s.lauf(t + pd.Timedelta(minutes=15))
    assert s.b.nr == 1 and s.m()["trade"]["dealId"] == "D1"


# ---- Journal und Listen ----

def test_journal_hat_die_felder_der_uebersicht_und_keine_kontonummer(kurse, monkeypatch, tmp_path):
    _nur(monkeypatch, US100=(1, 100.0, 100.0))
    t = pd.Timestamp("2027-01-20 15:01")
    s = Spiel(kurse, t)
    x = s.lauf(t)
    assert ub.schreiben(bb.BOT, x.st, x.log, x.fertige, x.blick, tmp_path)
    karte = json.loads((tmp_path / f"{bb.BOT_ID}.json").read_text(encoding="utf-8"))
    assert karte["konto"] == "Account 4" and karte["uebung"] and len(karte["offen"]) == 1 and karte["vorab"] == "suche/VORAB_band_ausbruch2h.yaml"
    assert KONTO not in "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json*"))
    from suche.abgleich import offene
    assert len(offene(json.loads((tmp_path / bb.BOT_ID / "state.json").read_text(encoding="utf-8")))) == 1


def test_steht_in_allen_listen_und_im_workflow():
    from gold import ausbruch4h_bot
    eintrag = {b["bot"]: b for b in mitnutzer.bots()}[bb.BOT_ID]
    assert eintrag["konto_name"] == "Account 4" and eintrag["neu"] and eintrag["quelle"] == "suche/band2h_bot.py"
    assert bb.konto_id() == ausbruch4h_bot.KONTO and ausbruch4h_bot.EPIC not in bb.BOT.maerkte and bb.BOT_ID in schluss_pruefen.EINZELN
    wf = (ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    assert "python -m pytest -q tests/test_band2h_bot.py" in wf and "touch .tests-ok/band_ausbruch2h" in wf
    assert wf.index("python -m suche.band2h_bot --dry-run") < wf.index("python -m suche.schluss_pruefen")
    quelle = (ROOT / "suche" / "band2h_bot.py").read_text(encoding="utf-8")
    assert "nachrichten" not in quelle and not any(len(z) > 11 and z.isdigit() for z in quelle.replace('"', " ").split())


def test_rueckblick_rechnet_mit_den_funktionen_des_bots(kurse):
    from suche import band2h_rueckblick as br

    class M:
        def __init__(self, d):
            self.t, self.n = d.index.values, len(d)
            self.o, self.h, self.l, self.c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    for sym in bb.BOT.maerkte:
        regel, st, m = W["maerkte"][sym], _stunden(kurse[sym]), M(kurse[sym])
        s = bb.signale(st, regel, W)
        aus = br.signale(sym, m, W)
        zeiten = pd.DatetimeIndex([m.t[x["i0"]] for x in aus])
        assert len(aus) > 20 and set(zeiten) <= set(s.index)
        for x, t in zip(aus, zeiten):
            assert (x["d"], x["sd"], x["zd"]) == (s.loc[t, "d"], s.loc[t, "sd"], regel["ziel_stops"] * s.loc[t, "sd"])
            assert x["t_max"] == np.datetime64(t + pd.Timedelta(hours=regel["halte_std"]), "ns")


@pytest.mark.parametrize("r, text", [
    ([-1.0] * 10 + [1.0] * 5, "übt (15 von 100 Trades)"),                                   # kein Zwischencheck nach 15, den hat diese Regel nicht
    ([1.1, -1.0] * 20, "übt (40 von 100 Trades)"),                                          # 1,1 ist nach 40 Trades kein Grund zu stoppen
    ([0.7, -1.0] * 20, "nach 40 Trades Gewinnfaktor unter 0.8, Vorschlag an Kiron: stoppen"),
    ([1.1, -1.0] * 50, "übt weiter (100 Trades), Aufstieg nur nach den Prüftagen"),
    ([0.9, -1.0] * 50, "nach 100 Trades nicht im Plus, Vorschlag an Kiron: stoppen")])
def test_urteil_auf_der_karte_kommt_aus_der_regeldatei(r, text):
    """VORAB_band_ausbruch2h.yaml: nach 40 Trades 0,8, nach 100 Trades 1,0. Die Übungs-Bots vom 23.12.2026 behalten ihr Urteil (1,2 nach 40)."""
    trades = [{"r": x, "markt": "US100", "pnl_eur": 5 * x} for x in r]
    assert ub.cockpit(bb.BOT, {"maerkte": {}}, trades, {})["zusammenfassung"]["urteil"] == text
    alt = ub.cockpit(ub.BOTS[0], {"maerkte": {}}, trades, {})["zusammenfassung"]
    assert alt == ub.kb.bewertung(trades)
