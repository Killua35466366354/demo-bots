"""Öl nach einem Kriegsschock (suche/oel_schock_bot.py): Meldung des Welt-Checkers, Eröffnung, Order, Ausstieg am fünften Tag, Schluss
für immer. Ohne Netz, gegen den nachgestellten Broker aus tests/test_uebung_bots.py."""
from __future__ import annotations

import json
from datetime import timezone

import pandas as pd
import pytest
import yaml

from suche import krypto4h_bot as kb
from suche import oel_schock_bot as ob
from suche import uebung_bots as ub
from suche import uebung_regeln as ur
from suche import wache
from tests.test_uebung_bots import HAUPT, KONTO, Boerse, _reihe, _stunden

REGEL = yaml.safe_load(ob.VORAB.read_text(encoding="utf-8"))
W = REGEL["bot"]["werte"]
MO, DI = pd.Timestamp("2027-01-11 14:30"), pd.Timestamp("2027-01-12 14:30")      # Eröffnung 9:30 New York im Winter


class Oel(Boerse):
    """Dieselbe Börse mit Öl: kleinste Größe ein Fass, Hebel 10, und der Broker nennt seine Gebühr über Nacht."""

    def __init__(self, kurse, now, nacht=-0.01, klein=0.1, **kw):
        super().__init__({ob.EPIC: kurse}, now, spread={ob.EPIC: 0.04}, **kw)
        self.nacht, self.klein = nacht, klein

    def market(self, epic):
        if epic != ob.EPIC:
            return super().market(epic)
        bid, frisch = self.bid(epic)
        return {"snapshot": {"bid": bid, "offer": bid + self.spread[epic], "decimalPlacesFactor": 2,
                             "marketStatus": "TRADEABLE" if frisch and epic not in self.zu else "CLOSED"},
                "instrument": {"currency": "USD", "lotSize": 1, "marginFactor": 10, "marginFactorUnit": "PERCENTAGE",
                               "overnightFee": {"longRate": self.nacht, "shortRate": 0.0}},
                "dealingRules": {"minDealSize": {"value": self.klein}, "minSizeIncrement": {"value": self.klein},
                                 "minStopOrProfitDistance": {"unit": "PERCENTAGE", "value": 0.01}}}


@pytest.fixture(scope="module")
def kurse():
    return _reihe("GOLD", 70.0, 0.0004, 80, 5, ende="2027-02-10")         # die Handelszeiten von Gold passen auch für Öl


@pytest.fixture(autouse=True)
def _konto(monkeypatch):
    monkeypatch.setattr(ub, "KONTO", KONTO)
    monkeypatch.setattr(ub, "regeln", lambda bot: REGEL["bot"])


def _z(wann, nr=1, **kw):
    return {"nr": nr, "geschrieben": f"{pd.Timestamp(wann):%Y-%m-%dT%H:%M:%SZ}", "stufe": "ANLAGE", "ort": "SAU", **kw}


def _datei(tmp_path, zeilen, gelesen):
    p = tmp_path / "schock.json"
    p.write_text(json.dumps({"gelesen": f"{pd.Timestamp(gelesen):%Y-%m-%dT%H:%M:%SZ}", "zeilen": zeilen}), encoding="utf-8")
    return ob.lies_meldungen(p)


class Spiel:
    def __init__(self, b):
        self.b, self.st, self.log, self.trades, self.anmeldungen = b, {}, [], [], 0

    def lauf(self, t, meldungen, send=True):
        self.b.lauf_bis(t)
        r = ub.regeln(ob.BOT)
        if not ob.faellig(self.st, meldungen, self.b.now, r):
            self.st = json.loads(json.dumps(ob.ohne_broker(self.st, meldungen, self.b.now, r)))
            return None
        self.anmeldungen += 1
        x = ob.run(self.b, self.st, self.b.now.to_pydatetime().replace(tzinfo=timezone.utc), send, meldungen)
        assert self.b.account_id == HAUPT                                  # das Konto wird immer zurückgestellt
        assert not [e for e in x.log if e["event"] == "Fehler"], x.log
        self.st = json.loads(json.dumps(x.st, default=str))
        self.log += x.log
        self.trades += x.fertige
        return x

    @property
    def m(self):
        return self.st["maerkte"][ob.EPIC]

    def status(self):
        return ub.status(ob.BOT, self.st, REGEL["bot"])


# ---- Regeldatei ----

def test_regeldatei_passt_zum_code_und_ist_versiegelt():
    from suche.runde1 import journal_lines, last_value, sha256_text
    text, r = ob.VORAB.read_text(encoding="utf-8"), REGEL["bot"]
    assert (r["id"], r["name"], r["regel"], tuple(r["maerkte"])) == (ob.BOT.bot_id, ob.BOT.name, ob.BOT.regel, ob.BOT.maerkte)
    assert REGEL["konto"]["name"] == ob.KONTO_NAME == "US500" and r["risiko_eur"] == 10.0 and r["quelle"] == "welt/schock"
    assert "KEIN versiegelter Test bestanden" in text and "Kein versiegelter Test" in r["rueckblick"]
    assert last_value(journal_lines(), ob.KEY) == sha256_text(text)


def test_ohne_passendes_siegel_oeffnet_er_nichts(monkeypatch, tmp_path, kurse):
    monkeypatch.setattr(ub, "regeln", lambda bot: None)
    m = _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20")
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    s.lauf(MO + pd.Timedelta(minutes=5), m)
    assert s.anmeldungen == 0 and not s.b.calls
    assert ub.status(ob.BOT, s.st, None).startswith("keine Order: Regeln nicht festgelegt")
    assert ob.faellig({"maerkte": {ob.EPIC: {"trade": {"dealId": "D1"}}}}, m, MO, None)          # ein offener Trade wird trotzdem geführt


def test_groesse_mit_eigenem_risiko_und_ohne_wie_bisher():
    from suche.demo_bots import Quote
    q = Quote(70.0, 70.04, True, "USD", 1.0, 0.1, 0.1, 10.0, 2, 0.01, 1.10)
    for dist in (0.4, 1.0, 2.7, 9.0):
        assert kb.groesse(dist, q) == kb.groesse(dist, q, None) == kb.groesse(dist, q, kb.RISIKO_EUR) == kb.groesse(dist, q, 5.0)
    assert kb.groesse(2.2, q, 10.0) == (5.0, "") and kb.groesse(2.2, q) == (2.5, "")
    grob = Quote(70.0, 70.04, True, "USD", 1.0, 1.0, 1.0, 10.0, 2, 0.01, 1.10)
    assert kb.groesse(20.0, grob, 10.0) == (1.0, "")                       # 18 € statt 10 € ist noch erlaubt
    assert kb.groesse(23.0, grob, 10.0)[0] is None and "statt 10 €" in kb.groesse(23.0, grob, 10.0)[1]


# ---- Zeit und Meldungen ----

def test_eroeffnung_kennt_sommerzeit_feiertag_und_wochenende():
    t = pd.Timestamp
    assert ob.eroeffnung(t("2027-01-11 14:29")) is None and ob.eroeffnung(t("2027-01-11 14:30")) == MO
    assert ob.eroeffnung(t("2027-07-06 13:31")) == t("2027-07-06 13:30")
    for zu in ("2027-01-18 15:00", "2027-01-16 15:00", "2027-01-17 15:00"):                      # Martin-Luther-King-Tag, Wochenende
        assert ob.eroeffnung(t(zu)) is None
    assert ob.eroeffnung(t("2029-01-10 15:00")) is None                    # hinter dem Kalender öffnet er nichts
    assert ob.ausstieg(MO, 5) == t("2027-01-15 21:00") and ob.ausstieg(DI, 5) == t("2027-01-19 21:00")
    assert ob.ausstieg(t("2027-11-22 14:30"), 4) == t("2027-11-26 18:00")  # kurzer Tag nach Thanksgiving


def test_eine_meldung_gilt_nur_am_selben_tag_bis_zur_eroeffnung(tmp_path):
    zeiten = pd.date_range("2027-01-11 00:10", "2027-01-27 23:50", freq="37min")
    m = _datei(tmp_path, [_z(t, nr=i) for i, t in enumerate(zeiten)], zeiten[-1])
    tage = [t for t in pd.date_range("2027-01-11", "2027-01-27") if ob.boerse.handelstag(t.date())]
    offen = [ob.boerse.utc_von(t.date(), ob.AUF) for t in tage]
    je = [ob.passende(m, t, W) for t in offen]
    assert all(je) and all(t.normalize() <= z["zeit"] <= t for t, x in zip(offen, je) for z in x)       # nie eine Meldung aus der Zukunft
    nummern = [z["nr"] for x in je for z in x]
    assert len(nummern) == len(set(nummern))


@pytest.mark.parametrize("anders", [{"stufe": "DROHUNG"}, {"stufe": None}, {"stufe": ["ANLAGE"]}, {"ort": "$(rm -rf)"}, {"ort": 5},
                                    {"geschrieben": "2027-01-10T23:59:00Z"}, {"geschrieben": "2027-01-11T14:31:00Z"},
                                    {"geschrieben": "kaputt"}, {"nr": "x"}, {"nr": float("inf")}])
def test_was_nicht_genau_passt_loest_nichts_aus(tmp_path, anders):
    gut = _z("2027-01-11 07:20")
    assert len(ob.passende(_datei(tmp_path, [gut], MO), MO, W)) == 1
    assert ob.passende(_datei(tmp_path, [{**gut, **anders}], MO), MO, W) == []


def test_meldungen_vor_dem_start_zaehlen_nie(tmp_path):
    m = _datei(tmp_path, [_z("2027-01-10 20:00"), _z("2027-01-08 07:20")], "2027-01-11 07:20")
    assert ob.passende(m, pd.Timestamp("2027-01-11 14:30"), W) == [] and ob.passende(m, pd.Timestamp("2027-01-08 14:30"), W) == []


def test_zweite_fassung_aendert_nur_quelle_und_start():
    """Die Tageschronik ersetzt die Nachrichten-Dateien (VORAB_oel_schock_tagesseite.yaml). Trade, Risiko und Urteil bleiben, das Zählen beginnt neu."""
    from suche.runde1 import journal_lines, last_value, sha256_text
    text = (ob.ROOT / "suche" / "VORAB_oel_schock.yaml").read_text(encoding="utf-8")
    alt, neu = yaml.safe_load(text), REGEL
    assert last_value(journal_lines(), "VORAB_oel_schock sha256 ") == sha256_text(text)              # die erste Fassung liegt unverändert da
    assert ob.VORAB.name == "VORAB_oel_schock_tagesseite.yaml" and neu["bot"]["fassung_ab"] == W["ab_utc"] == "2027-01-11T00:00:00"
    assert {k: v for k, v in alt["bot"]["werte"].items() if k != "ab_utc"} == {k: v for k, v in W.items() if k != "ab_utc"}
    assert {k: v for k, v in neu["bot"].items() if k not in ("werte", "fassung_ab")} == {k: v for k, v in alt["bot"].items() if k != "werte"}
    assert alt["konto"] == neu["konto"] and alt["rueckblick"] == neu["rueckblick"] and alt["urteil"]["gut"] == neu["urteil"]["gut"]
    assert neu["lesen"]["vorschrift_sha256"] != alt["lesen"]["vorschrift_sha256"]


def test_karte_nennt_den_neuen_beginn_der_zaehlung(monkeypatch):
    karte = ub.cockpit(ob.BOT, {}, [], {})
    assert karte["fassung_ab"] == "2027-01-11T00:00:00" and karte["vorab"] == "suche/VORAB_oel_schock_tagesseite.yaml"
    monkeypatch.setattr(ub, "regeln", lambda bot: {"text": "x"})
    assert "fassung_ab" not in ub.cockpit(ub.BOTS[0], {}, [], {}) and ub.BOTS[0].vorab.name == "VORAB_uebung_gold_hoch15.yaml"


def test_datei_fehlt_oder_ist_kaputt(tmp_path):
    p = tmp_path / "x.json"
    assert ob.lies_meldungen(p) is None
    for text in ("", "[]", "{}", "[" * 60000, '{"gelesen": 1e999, "zeilen": []}', '{"gelesen": "x", "zeilen": []}', '{"gelesen": null, "zeilen": []}', '{"gelesen": "2027-01-04T07:00:00Z"}'):
        p.write_text(text, encoding="utf-8")
        assert ob.lies_meldungen(p) is None, text
    p.write_text('{"gelesen": "2027-01-04T07:00:00Z", "zeilen": [5, null, {}]}', encoding="utf-8")
    assert ob.lies_meldungen(p)["zeilen"] == []


# ---- ganze Wochen ----

def test_ein_trade_vom_schock_bis_zum_fuenften_tag(tmp_path, kurse):
    b = Oel(kurse, "2027-01-11 07:00")
    s = Spiel(b)
    m = _datei(tmp_path, [_z("2027-01-11 07:20", nr=9)], "2027-01-11 07:20")
    s.lauf("2027-01-11 14:20", m)
    assert s.anmeldungen == 0                                              # vor der Eröffnung meldet er sich gar nicht an
    x = s.lauf("2027-01-11 14:35", m)
    tr = s.m["trade"]
    atr = float(ur.vom_vortag(ur.tage(_stunden(kurse[kurse.index < "2027-01-11 14:00"]), False), [MO])[0][0])
    assert tr["richtung"] == 1 and tr["dist"] == pytest.approx(2 * atr, rel=1e-3) and tr["ziel"] is None and tr["meldungen"] == ["ANLAGE SAU"]
    bid = b.bid(ob.EPIC)[0]
    assert tr["stop"] == pytest.approx(bid - 2 * atr, abs=0.011) and b.pos[tr["dealId"]]["stopLevel"] == tr["stop"]
    assert tr["size"] * tr["dist"] / 1.10 == pytest.approx(10.0, abs=0.6) and tr["bis_utc"] == "2027-01-15 21:00:00"
    assert "Öl: Kauf offen" in s.status() and x.risiko == 10.0
    s.lauf("2027-01-12 14:35", _datei(tmp_path, [_z("2027-01-12 07:20", nr=10)], "2027-01-12 07:20"))        # zweite Meldung, Trade offen
    assert s.m["trade"]["dealId"] == tr["dealId"] and "ein Trade ist offen" in s.m["letzte_pruefung"]["ergebnis"] and b.nr == 1
    leer = _datei(tmp_path, [], "2027-01-15 07:20")
    s.lauf("2027-01-15 20:50", leer)
    assert s.m["trade"] and not s.trades
    s.lauf("2027-01-15 21:05", leer)
    assert s.m["trade"] is None and not b.pos
    f = s.trades[0]
    assert f["grund"] == "zeit" and f["naechte"] == 4 and f["meldungen"] == ["ANLAGE SAU"]
    satz = max(0.065, 0.01 / 100 * 365)
    assert f["gebuehr_r"] == pytest.approx(satz * 4 / 365 * f["entry"] / f["dist"], abs=1e-3)
    assert f["r"] == pytest.approx((f["exit"] - f["entry"]) / f["dist"] - f["gebuehr_r"], abs=2e-3)
    vorher = s.anmeldungen
    s.lauf("2027-01-15 21:20", leer)
    assert s.anmeldungen == vorher and s.m["letzte_pruefung"]["ergebnis"] == "kein Kriegsschock gemeldet"


def test_eine_meldung_gibt_nur_eine_order(tmp_path, kurse):
    b = Oel(kurse, "2027-01-11 07:00")
    b.ablehnen = True
    s = Spiel(b)
    m = _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20")
    for minute in (32, 47, 62):
        s.lauf(MO + pd.Timedelta(minutes=minute - 30), m)
    s.lauf(DI + pd.Timedelta(minutes=5), m)
    assert b.nr == 1 and s.m["trade"] is None


def test_probelauf_sendet_nichts(tmp_path, kurse):
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    s.lauf(MO + pd.Timedelta(minutes=5), _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20"), send=False)
    assert not s.b.calls and s.log[-1]["event"] == "würde kaufen"


def test_hoehere_gebuehr_des_brokers_wird_gebucht(tmp_path, kurse):
    m = _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20")
    for nacht, satz in ((-0.05, 0.1825), (0.03, 0.065), (None, 0.065), ("x", 0.065), (-7, 0.065)):
        s = Spiel(Oel(kurse, "2027-01-11 07:00", nacht=nacht))
        s.lauf(MO + pd.Timedelta(minutes=5), m)
        assert s.m["trade"]["satz_nacht"] == pytest.approx(satz), nacht


def test_nach_vier_r_verlust_ist_fuer_immer_schluss(tmp_path, kurse):
    absturz = kurse.copy()
    tief = absturz.index >= "2027-01-11 18:00"
    absturz.loc[tief] = absturz.loc[tief] * 0.85
    s = Spiel(Oel(absturz, "2027-01-11 07:00"))
    s.st = {"summe_r": -2.5, "trades": 3, "maerkte": {ob.EPIC: {"trade": None}}}
    s.lauf(MO + pd.Timedelta(minutes=5), _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20"))
    s.lauf("2027-01-11 18:20", None)
    assert s.trades[0]["grund"] == "stop" and s.st["summe_r"] <= -4 and "Schluss für immer" in s.st["pausiert"]["grund"]
    assert s.status().startswith("Pause: ") and wache.stumm_art(s.status()) is None
    n = s.anmeldungen
    s.lauf(DI + pd.Timedelta(minutes=5), _datei(tmp_path, [_z("2027-01-12 07:20")], "2027-01-12 07:20"))
    assert s.anmeldungen == n and s.b.nr == 1


def test_ende_der_zaehlung_bevor_der_boersenkalender_endet(tmp_path):
    t = pd.Timestamp("2028-12-04 14:35")
    m = _datei(tmp_path, [_z("2028-12-04 07:20")], "2028-12-04 07:20")
    assert not ob.faellig({}, m, t, REGEL["bot"])
    assert ob.ausstieg(pd.Timestamp("2028-11-30 14:30"), 5).year == 2028 <= ob.boerse.KALENDER_BIS
    assert "öffnet nichts mehr" in ob.ohne_broker({}, m, t, REGEL["bot"])["maerkte"][ob.EPIC]["letzte_pruefung"]["ergebnis"]


def test_verpasste_frist_und_stummer_welt_checker_fallen_auf(tmp_path, kurse):
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    s.lauf("2027-01-11 14:35", None)
    assert s.m.get("letzte_grenze") is None                               # noch in der Frist, der nächste Lauf holt die Datei vielleicht
    s.lauf("2027-01-11 15:35", None)
    assert ob.STUMM_TEXT in s.status() and wache.STUMM[wache.stumm_art(s.status())][1].total_seconds() == 26 * 3600
    s.lauf("2027-01-12 14:35", _datei(tmp_path, [], "2027-01-12 07:20"))
    assert "kein Kriegsschock gemeldet" in s.status() and wache.stumm_art(s.status()) is None
    s.lauf("2027-01-13 15:35", _datei(tmp_path, [], "2027-01-12 07:20"))                         # die Datei ist von gestern
    assert "zuletzt gelesen 12.01. 07:20 UTC" in s.status() and wache.stumm_art(s.status()) is not None
    s.lauf("2027-01-14 16:00", _datei(tmp_path, [_z("2027-01-14 07:20")], "2027-01-14 07:20"))   # erster Lauf erst nach der Frist
    assert ob.VERPASST in s.status() and wache.STUMM[wache.stumm_art(s.status())][1].total_seconds() == 3 * 3600 and not s.b.calls


def test_eine_meldung_nach_der_eroeffnung_kauft_nicht_und_faellt_auf(tmp_path, kurse):
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    s.lauf(MO + pd.Timedelta(minutes=5), _datei(tmp_path, [], "2027-01-08 07:20"))              # der Morgenlauf kommt heute erst nach der Eröffnung
    s.lauf(MO + pd.Timedelta(minutes=35), _datei(tmp_path, [_z(MO + pd.Timedelta(minutes=30))], MO + pd.Timedelta(minutes=30)))
    assert ob.VERPASST in s.status() and "nach der Eröffnung" in s.status() and not s.b.calls
    assert wache.STUMM[wache.stumm_art(s.status())][1].total_seconds() == 3 * 3600


def test_ein_lauf_ohne_netz_kostet_keine_meldung(tmp_path, kurse):
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    m = _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20")
    s.lauf(MO + pd.Timedelta(minutes=5), None)                             # git fetch ging schief
    s.lauf(MO + pd.Timedelta(minutes=20), m)
    assert s.m["trade"]["spaet_min"] == 20


def test_verlorenes_journal_gibt_keine_zweite_order(tmp_path, kurse):
    b = Oel(kurse, "2027-01-11 07:00")
    s = Spiel(b)
    m = _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20")
    s.lauf(MO + pd.Timedelta(minutes=5), m)
    s.st = {}
    s.lauf(MO + pd.Timedelta(minutes=20), m)
    assert b.nr == 1 and s.m["trade"] is None and "liegt schon Öl" in s.status() and wache.stumm_art(s.status()) is not None


def test_schluss_gilt_auch_wenn_der_letzte_trade_ohne_regeldatei_zuging(tmp_path, kurse):
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    s.st = {"summe_r": -4.2, "trades": 4, "maerkte": {ob.EPIC: {"trade": None}}}
    s.lauf(MO + pd.Timedelta(minutes=5), _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20"))
    assert s.anmeldungen == 0 and "Schluss für immer" in s.status()


def test_vor_dem_start_wartet_er_still():
    st = ob.ohne_broker({}, None, pd.Timestamp("2026-12-28 15:00"), REGEL["bot"])
    text = ub.status(ob.BOT, st, REGEL["bot"])
    assert "wartet auf den Start am 11.01.2027" in text and wache.stumm_art(text) is None


def test_markt_zu_wartet_bis_zum_ende_der_frist(tmp_path, kurse):
    b = Oel(kurse, "2027-01-11 07:00")
    b.zu.add(ob.EPIC)
    s = Spiel(b)
    m = _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20")
    s.lauf(MO + pd.Timedelta(minutes=5), m)
    assert s.m.get("letzte_grenze") is None and not b.calls
    b.zu.clear()
    s.lauf(MO + pd.Timedelta(minutes=50), m)
    assert s.m["trade"] and s.m["trade"]["spaet_min"] == 50


def test_fremde_positionen_bleiben_liegen(tmp_path, kurse):
    b = Oel(kurse, "2027-01-11 07:00")
    b.fremd = [{"dealId": "F1", "epic": "GOLD", "direction": "SELL", "level": 4000.0, "size": 1.0, "stopLevel": 4100.0}]
    s = Spiel(b)
    s.lauf(MO + pd.Timedelta(minutes=5), _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20"))
    s.lauf("2027-01-15 21:05", None)
    assert [c[1] for c in b.calls if c[0] == "DELETE"] == [s.trades[0]["dealId"]] != ["F1"]


def test_die_karte_zaehlt_die_tage_erst_ab_dem_start_der_regeldatei(tmp_path):
    ab = ub.regeln(ob.BOT)["werte"]["ab_utc"]
    for start, soll in (("2026-12-25T11:04:31", ab), ("2027-02-01T08:00:00", "2027-02-01T08:00:00")):
        assert ub.cockpit(ob.BOT, {"start": start}, [], {})["start"] == soll


def test_journal_passt_zu_abgleich_und_karte(tmp_path, kurse):
    s = Spiel(Oel(kurse, "2027-01-11 07:00"))
    x = s.lauf(MO + pd.Timedelta(minutes=5), _datei(tmp_path, [_z("2027-01-11 07:20")], "2027-01-11 07:20"))
    ub.schreiben(ob.BOT, x.st, x.log, x.fertige, x.blick, tmp_path)
    karte = json.loads((tmp_path / "oel-schock.json").read_text(encoding="utf-8"))
    assert karte["konto"] == "US500" and karte["uebung"] and karte["vorab"] == "suche/VORAB_oel_schock_tagesseite.yaml" and len(karte["offen"]) == 1
    from suche import abgleich
    assert s.m["trade"]["dealId"] in json.dumps(abgleich.offene(json.loads((tmp_path / "oel-schock" / "state.json").read_text(encoding="utf-8"))),
                                                default=str)


def test_der_workflow_holt_nur_eine_datei_und_prueft_sie_nicht_als_code():
    text = (ub.ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    teil = text[text.index("id: oel_schock"):]
    teil = teil[:teil.index("      - name:")]
    assert "git fetch -q --depth 1 origin welt/schock" in teil and "git show FETCH_HEAD:schock.json | head -c 60000" in teil
    assert "git checkout" not in teil and "git merge" not in teil and "python -m suche.oel_schock_bot --dry-run" in teil
