"""Nachlegen beim Comeback (suche/nachlegen_bot.py, Regeln suche/VORAB_nachlegen_bot.yaml): Signal auf fertigen Kerzen, eine Entscheidung je Trade,
Größe am ersten Stop, die Stücke der Groß-Box, Ausstieg mit der Quelle. Nur erfundene Kontonummern, Kurse und ein erfundener Broker."""
import json
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import abgleich, mitnutzer
from suche import buendel_bot as bb
from suche import nachlegen_bot as nb
from tests.test_buendel_bot import BUENDEL, HAUPT, JETZT, QUELLE, Broker

REGEL = bb.lade_regel(nb.VORAB)
JE = pd.Timestamp(JETZT.replace(tzinfo=None))                          # 15:00 UTC
KAUF = JE - pd.Timedelta(minutes=5)                                    # die Quelle kaufte in der Kerze 14:55


class BrokerK(Broker):
    """Der erfundene Broker der Bündel mit "Account 1" als Konto des Bots und 5-Minuten-Kerzen."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.kerzen: dict[str, list[tuple]] = {}
        self.kerzen_fehler = False

    def accounts(self):
        return [{"accountId": HAUPT, "accountName": "Account", "currency": "EUR", "balance": {"available": 900.0}},
                {"accountId": QUELLE, "accountName": "Account 2", "currency": "EUR", "balance": {"available": 900.0}},
                {"accountId": BUENDEL, "accountName": "Account 1", "currency": "EUR", "balance": {"balance": 1000.0, "available": self.frei}}]

    def prices(self, epic, resolution, maximal):
        assert resolution == "MINUTE_5" and 0 < maximal <= 1000
        if self.kerzen_fehler:
            raise RuntimeError("Zeitüberschreitung")
        return [{"snapshotTimeUTC": t.strftime("%Y-%m-%dT%H:%M:%S"),
                 **{f"{f}Price": {"bid": x, "ask": x + 0.3} for f, x in zip(("open", "high", "low", "close"), k)}}
                for t, *k in self.kerzen.get(epic, [])][-maximal:]


@pytest.fixture(autouse=True)
def umgebung(monkeypatch):
    monkeypatch.setattr(nb, "KONTO", BUENDEL)
    monkeypatch.setattr(bb, "vorab_ok", lambda *a, **k: True)
    monkeypatch.setattr(bb, "_konto_aus_code", lambda modul: QUELLE)
    monkeypatch.setattr(bb.standby_liste, "grund", lambda bot_id: None)


def schreib(ort, name, daten):
    p = ort / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(daten), encoding="utf-8")


def zonen(ort, deal="Z1"):
    schreib(ort, "gold-zonen/state.json", {"trade": {"dealId": deal} if deal else None})


def lauf(broker, ort, state=None, minuten=0, send=True):
    broker.uhr = JETZT + timedelta(minutes=minuten)
    return nb.run(broker, state or {}, broker.uhr, send_orders=send, jdir=ort, konten_daten={"haupt": HAUPT}, regel=REGEL)


def gold(b, deal="Z1", richtung="BUY", level=4000.0, stop=3980.0, ziel=4060.0, alter_min=5):
    b.quelle(deal, epic="GOLD", richtung=richtung, level=level, stop=stop, ziel=ziel, alter_min=alter_min)


def comeback(b, ab=KAUF, epic="GOLD", kurs=4000.0, dist=20.0, d=1):
    """Einstiegskerze, 0,6 Stop-Abstände ins Minus, eine ruhige Kerze, Schluss 0,3 Stop-Abstände im Plus."""
    k = lambda auf, zu: (kurs + d * auf * dist, kurs + max(d * auf, d * zu) * dist, kurs + min(d * auf, d * zu) * dist, kurs + d * zu * dist)     # noqa: E731
    wege = [(0, 0), (0, -0.6), (-0.6, -0.1), (-0.1, 0.3)]
    b.kerzen[epic] = [(ab + i * nb.KERZE, *k(*w)) for i, w in enumerate(wege)]
    b.kurs[epic] = kurs + d * 0.3 * dist


def nach_dem_comeback(tmp_path, **kw):
    """Erster Blick um 15:00, das Comeback schließt um 15:15, der nächste Lauf ist um 15:16."""
    b = BrokerK(**kw)
    gold(b)
    zonen(tmp_path)
    b.kurs["GOLD"] = 3999.0
    b.kerzen["GOLD"] = [(KAUF, 4000.0, 4000.0, 3999.0, 3999.0)]
    eins = lauf(b, tmp_path)
    assert not b.posts() and eins.st["beobachtet"]["Z1"]["dist"] == 20.0
    comeback(b)
    return b, eins.st


# ---------- die Regeldatei ----------

def test_regel_ist_versiegelt_und_passt_zum_code():
    from suche import vergleich as vg
    from suche.runde1 import journal_lines, last_value, sha256_text
    assert last_value(journal_lines(), nb.KEY) == sha256_text(nb.VORAB.read_text(encoding="utf-8"))
    assert REGEL["bot_id"] == nb.BOT_ID == "nachlegen" and REGEL["name"] == nb.NAME and REGEL["konto_name"] == nb.KONTO_NAME == "Account 1"
    s = REGEL["signal"]
    assert (s["minus_r"], s["plus_r"], s["alter_minuten"], s["sehen_minuten"], s["hoechstens"]) == (0.5, 0.25, 30, 60, 4)
    assert REGEL["geld"] == {"kapital_eur": 500, "risiko_eur": 5, "max_risiko_faktor": 2.0} and "nachtgebuehr" in REGEL
    nacht = vg.regel_nacht()
    assert {k: v for k, v in REGEL["nachtgebuehr"].items() if k in nacht} == {k: nacht[k] for k in REGEL["nachtgebuehr"] if k in nacht}
    assert "18:03 UTC" in REGEL["wahl"] and "mehr Einsatz" in nb.VORAB.read_text(encoding="utf-8")


def test_nur_billige_maerkte_und_auf_den_maerkten_der_scalper_nur_ihr_eigener_trade():
    """Regel 15, und ein Scalper öffnet nichts, solange eine fremde Position auf seinem Markt liegt."""
    from suche import scalper_bot
    m = REGEL["mitglieder"]
    assert {e for x in m.values() for e in x["maerkte"]} <= {"US100", "DE40", "GOLD", "J225", "US500", "USDJPY"}
    for s in scalper_bot.BOTS:
        assert {b for b, x in m.items() if s.epic in x["maerkte"]} <= {s.bot_id}, s.bot_id
    assert not {"pine-k5", "gold-ausbruch4h-vier", "gold-praezise", "spaetmelder-short"} & set(m)


def test_konto_ist_account_1_und_in_mitnutzer_eingetragen(monkeypatch):
    monkeypatch.undo()
    (e,) = [x for x in mitnutzer.bots() if x["bot"] == nb.BOT_ID]
    assert e["konto"] == nb.KONTO and e["konto_name"] == "Account 1" and e["neu"]
    assert nb.KONTO and not nb.KONTO.endswith(bb.HAUPT_ENDUNG)


# ---------- das Signal ----------

def kerzen(zeilen, ab=KAUF, spread=0.0):
    zeit = pd.date_range(ab, periods=len(zeilen), freq="5min")
    return pd.DataFrame(zeilen, columns=["open", "high", "low", "close"], index=zeit, dtype=float), pd.Series(spread, index=zeit)


def beobachtet(d=1, entry=100.0, dist=10.0):
    return {"richtung": d, "entry": entry, "dist": dist, "bis": KAUF.strftime(bb.FMT)}


def test_erst_ein_halber_stop_im_minus_dann_schluss_im_plus():
    b = beobachtet()
    nb.pruefe(b, *kerzen([(100, 100, 90.5, 99), (99, 103, 95.1, 103)]), 0.5, 0.25)
    assert "tief_ab" not in b                                          # die Einstiegskerze zählt nicht, 4,9 sind weniger als ein halber Stop
    b = beobachtet()
    nb.pruefe(b, *kerzen([(100, 100, 100, 100), (100, 103, 95, 103)]), 0.5, 0.25)
    assert b["tief_ab"] == "2026-11-23T15:00:00" and "signal_ab" not in b       # die Kerze des Tiefs ist nie das Comeback
    nb.pruefe(b, *kerzen([(103, 109, 100, 102.4), (102, 103, 101, 102.5)], ab=KAUF + 2 * nb.KERZE), 0.5, 0.25)
    assert b["signal_ab"] == "2026-11-23T15:15:00"                      # ein Hoch reicht nicht, der Schluss zählt. Die Zeit ist das Ende der Kerze


def test_verkauf_zaehlt_mit_dem_ask():
    k = [(100, 100, 100, 100), (100, 104.8, 100, 104), (104, 104, 97, 97.4)]
    ohne, mit = beobachtet(-1), beobachtet(-1)
    nb.pruefe(ohne, *kerzen(k), 0.5, 0.25)
    nb.pruefe(mit, *kerzen(k, spread=0.3), 0.5, 0.25)
    assert "tief_ab" not in ohne and mit["tief_ab"] == "2026-11-23T15:00:00" and "signal_ab" not in mit      # 97,4 + 0,3 sind keine 2,5 im Plus


def test_in_vielen_laeufen_kommt_dasselbe_heraus_wie_in_einem():
    rng = np.random.default_rng(3)
    treffer = 0
    for _ in range(200):
        c = 100 + rng.normal(0, 2.5, 60).cumsum()
        o = np.r_[100, c[:-1]]
        k, sp = kerzen(np.c_[o, np.maximum(o, c) + 1, np.minimum(o, c) - 1, c], spread=0.2)
        d = int(rng.choice([1, -1]))
        ganz, stueck = beobachtet(d), beobachtet(d)
        nb.pruefe(ganz, k, sp, 0.5, 0.25)
        for bis in sorted(rng.choice(range(1, 60), 9, replace=False)) + [60]:
            if not stueck.get("signal_ab"):
                nb.pruefe(stueck, k[:bis], sp[:bis], 0.5, 0.25)
        assert {x: ganz.get(x) for x in ("tief_ab", "signal_ab")} == {x: stueck.get(x) for x in ("tief_ab", "signal_ab")}
        treffer += "signal_ab" in ganz
    assert 40 < treffer < 200


# ---------- der Lauf ----------

def test_legt_beim_comeback_mit_5_euro_nach_und_nur_einmal(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    zwei = lauf(b, tmp_path, st, 16)
    (post,) = b.posts()
    assert post[2]["epic"] == "GOLD" and post[2]["direction"] == "BUY" and post[2]["stopLevel"] == 3980.0 and post[2]["profitLevel"] == 4060.0
    k = zwei.st["kopien"]["Z1"]
    assert k["quelle"] == "gold-zonen" and k["entry"] == 4006.3 and k["stop_start"] == 3980.0
    assert k["size"] == 0.2 and k["risiko_eur"] == round(0.2 * 26.3 / 1.08, 2) <= 5.0           # 5 € / 26,3 Punkte / 1,08
    assert k["plan"]["signal_ab"] == "2026-11-23T15:15:00" and k["plan"]["trade"] == "Z1" and k["plan"]["quelle_entry"] == 4000.0
    drei = lauf(b, tmp_path, zwei.st, 31)
    assert len(b.posts()) == 1 and list(drei.st["kopien"]) == ["Z1"]
    assert b.account_id == HAUPT                                       # danach ist wieder das Konto von vorher aktiv


def test_verkauf_genauso(tmp_path):
    b = BrokerK()
    gold(b, richtung="SELL", stop=4020.0, ziel=3940.0)
    zonen(tmp_path)
    b.kerzen["GOLD"] = [(KAUF, 4000.0, 4000.0, 4000.0, 4000.0)]
    st = lauf(b, tmp_path).st
    comeback(b, d=-1)
    k = lauf(b, tmp_path, st, 16).st["kopien"]["Z1"]
    assert k["richtung"] == -1 and k["entry"] == 3994.0 and k["stop"] == 4020.0 and k["size"] == 0.2


def test_ohne_comeback_keine_order(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    b.kerzen["GOLD"].pop()
    zwei = lauf(b, tmp_path, st, 16)
    assert not b.posts() and zwei.st["beobachtet"]["Z1"]["tief_ab"] and "signal_ab" not in zwei.st["beobachtet"]["Z1"]


@pytest.mark.parametrize("was,grund", [("spaet", "Minuten her"), ("schlechter", "schlechter als beim ersten Kauf"), ("vier", "schon 4 Trades offen"),
                                       ("pause", "Pause"), ("wenig frei", "€ frei"), ("siegel", "Siegel fehlt"), ("order", "Order fehlgeschlagen"),
                                       ("gegen", "ohne Hedging")])
def test_kein_nachlegen_und_auch_spaeter_nicht_mehr(tmp_path, monkeypatch, was, grund):
    b, st = nach_dem_comeback(tmp_path)
    minuten = 46 if was == "spaet" else 16
    if was == "schlechter":
        b.kurs["GOLD"] = 3999.0
    elif was == "vier":
        for i in range(4):
            b.pos[BUENDEL][f"A{i}"] = {"dealId": f"A{i}", "epic": "US100", "direction": "BUY", "level": 1.0, "size": 1, "stopLevel": 0.5}
            st["kopien"][f"Q{i}"] = {"quelle": "weg", "quelle_deal": f"Q{i}", "dealId": f"A{i}", "epic": "US100", "richtung": 1, "entry": 1.0,
                                     "stop_start": 0.5, "size": 1, "margin_eur": 1, "opened_utc": "2026-11-23T14:00:00", "plan": {"trade": f"Q{i}"}}
    elif was == "pause":
        st["pausiert"] = {"seit": "2026-11-23T14:00:00", "grund": "-25 R"}
    elif was == "wenig frei":
        b.frei = 420.0
    elif was == "siegel":
        monkeypatch.setattr(bb, "vorab_ok", lambda *a, **k: False)
    elif was == "order":
        b.order_fehler = True
    elif was == "gegen":
        b.hedging, b.hedging_fehler = False, True
        b.pos[BUENDEL]["F1"] = {"dealId": "F1", "epic": "GOLD", "direction": "SELL", "level": 4001.0, "size": 1, "stopLevel": 4020.0}
    zwei = lauf(b, tmp_path, st, minuten)
    assert "Z1" not in zwei.st["kopien"] and grund in zwei.st["gesehen"]["Z1"]["grund"], zwei.st["gesehen"]
    vorher = len(b.posts())
    b.order_fehler, b.frei, b.hedging, b.hedging_fehler = False, 990.0, True, False
    monkeypatch.setattr(bb, "vorab_ok", lambda *a, **k: True)
    b.kurs["GOLD"] = 4007.0
    drei = lauf(b, tmp_path, zwei.st, minuten + 5)
    assert len(b.posts()) == vorher == (was == "order") and "Z1" not in drei.st["kopien"]


def test_ohne_hedging_geht_es_wenn_keine_gegenposition_liegt(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    b.hedging, b.hedging_fehler = False, True
    b.pos[BUENDEL]["F1"] = {"dealId": "F1", "epic": "GOLD", "direction": "BUY", "level": 4001.0, "size": 1, "stopLevel": 3900.0}
    assert "Z1" in lauf(b, tmp_path, st, 16).st["kopien"]


def test_beim_ersten_blick_zu_alt_oder_ohne_stop(tmp_path):
    b = BrokerK()
    zonen(tmp_path)
    gold(b, alter_min=61)
    assert "älter als 60 Minuten" in lauf(b, tmp_path).st["gesehen"]["Z1"]["grund"]
    gold(b, stop=None)
    assert lauf(b, tmp_path).st["gesehen"]["Z1"]["grund"] == "Quelle ohne Stop"


def test_die_groesse_haengt_am_ersten_stop_auch_wenn_er_nachgezogen_ist(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    b.pos[QUELLE]["Z1"]["stopLevel"] = 3995.0
    k = lauf(b, tmp_path, st, 16).st["kopien"]["Z1"]
    assert k["stop"] == 3995.0 and k["stop_start"] == 3980.0 and k["size"] == 0.2 and k["risiko_eur"] == round(0.2 * 26.3 / 1.08, 2)


def test_zwei_stuecke_der_grossbox_sind_ein_trade_mit_zusammen_5_euro(tmp_path):
    b = BrokerK()
    for deal, ziel in (("B1", 4060.0), ("B2", None)):
        gold(b, deal, ziel=ziel)
    schreib(tmp_path, "gold-grossbox/state.json", {"offen": [{"size_geplant": 0.2, "teile": [
        {"dealId": "B1", "size": 0.1, "offen": True}, {"dealId": "B2", "size": 0.1, "offen": True}]}]})
    b.kerzen["GOLD"] = [(KAUF, 4000.0, 4000.0, 4000.0, 4000.0)]
    st = lauf(b, tmp_path).st
    assert list(st["beobachtet"]) == ["B1"]
    comeback(b)
    zwei = lauf(b, tmp_path, st, 16)
    k = zwei.st["kopien"]
    assert set(k) == {"B1", "B2"} and k["B1"]["size"] == k["B2"]["size"] == 0.1 and zwei.offene_trades() == {"B1"}
    schreib(tmp_path, "gold-grossbox/state.json", {"offen": []})
    b.kurs["GOLD"] = 4050.0
    drei = lauf(b, tmp_path, zwei.st, 31)
    assert len(drei.fertige) == 2 and not drei.st["kopien"]
    (t,) = nb.je_trade(drei.fertige, drei.st)
    assert t["stuecke"] == 2 and t["r"] == pytest.approx((4050.0 - 4006.3) / 26.3, abs=0.01)


def test_schliesst_mit_der_quelle_und_zieht_die_nachtgebuehr_ab(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    st = lauf(b, tmp_path, st, 16).st
    zonen(tmp_path, None)
    b.kurs["GOLD"] = 4030.0
    drei = lauf(b, tmp_path, st, 60 * 24)
    (t,) = drei.fertige
    assert ("DELETE", "K1") in b.calls and t["grund"] == "Quelle zu" and t["exit"] == 4030.0 and not drei.st["kopien"]
    assert t["r_roh"] == pytest.approx((4030.0 - 4006.3) / 26.3, abs=1e-3) and t["gebuehr_r"] > 0 and t["r"] == pytest.approx(t["r_roh"] - t["gebuehr_r"], abs=1e-3)


def test_fremde_position_wird_nie_als_eigene_gefuehrt(tmp_path):
    """Die eigene Kopie ist weg, daneben liegt eine Position eines anderen Bots mit gleichem Markt, gleicher Größe und Zeit."""
    b, st = nach_dem_comeback(tmp_path)
    st = lauf(b, tmp_path, st, 16).st
    p = b.pos[BUENDEL].pop("K1")
    b.pos[BUENDEL]["P9"] = {**p, "dealId": "P9"}
    schreib(tmp_path, "gold-praezise/state.json", {"trade": {"dealId": "P9"}})
    drei = lauf(b, tmp_path, st, 31)
    assert drei.st["kopien"]["Z1"]["dealId"] == "K1" and drei.st["kopien"]["Z1"]["weg_seit"] and "P9" in b.pos[BUENDEL]


def test_pause_nach_25_r_minus_und_offene_laufen_weiter(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    st = lauf(b, tmp_path, st, 16).st
    (tmp_path / "nachlegen").mkdir()
    zeilen = [{"quelle_deal": f"X{i}", "dealId": f"Y{i}", "r": -1.0, "risiko_eur": 5, "eur": -5, "opened_utc": "2026-11-20T10:00:00",
               "closed_utc": "2026-11-20T11:00:00", "plan": {"trade": f"X{i}"}} for i in range(25)]
    (tmp_path / "nachlegen/trades.jsonl").write_text("".join(json.dumps(z) + "\n" for z in zeilen), encoding="utf-8")
    drei = lauf(b, tmp_path, st, 31)
    assert drei.st["pausiert"]["grund"].startswith("-25") and "K1" in b.pos[BUENDEL]
    assert "Pause" in nb.status(drei.st, REGEL) and "Kirons Wort" in nb.status(drei.st, REGEL)


def test_standby_oeffnet_nichts_und_auch_danach_nicht_fuer_alte_trades(tmp_path, monkeypatch):
    b, st = nach_dem_comeback(tmp_path)
    monkeypatch.setattr(bb.standby_liste, "grund", lambda bot_id: "Standby seit 04.01.2027")
    st = lauf(b, tmp_path, st, 16).st
    monkeypatch.setattr(bb.standby_liste, "grund", lambda bot_id: None)
    assert not lauf(b, tmp_path, st, 20).st["kopien"] and not b.posts()


def test_trockenlauf_sendet_nichts(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    b.hedging = False
    zwei = lauf(b, tmp_path, st, 16, send=False)
    assert {c[0] for c in b.calls} == {"konto"} and not zwei.st["kopien"]
    assert any(e["event"] == "würde kopieren" for e in zwei.log)


def test_kerzen_nicht_lesbar_holt_der_naechste_lauf_nach(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    b.kerzen_fehler = True
    zwei = lauf(b, tmp_path, st, 16)
    assert any(e["event"] == "Kerzen nicht lesbar" for e in zwei.log) and not b.posts() and "nicht lesbar: GOLD" in nb.status(zwei.st, REGEL)
    b.kerzen_fehler = False
    assert "Z1" in lauf(b, tmp_path, zwei.st, 31).st["kopien"]


def test_quellkonto_nicht_lesbar_laesst_alles_wie_es_ist(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    st = lauf(b, tmp_path, st, 16).st
    (tmp_path / "gold-zonen/state.json").write_text("{kaputt", encoding="utf-8")
    drei = lauf(b, tmp_path, st, 31)
    assert "Z1" in drei.st["kopien"] and "Z1" in drei.st["beobachtet"] and not drei.fertige


def test_ohne_konto_steht_es_im_status(monkeypatch, tmp_path):
    monkeypatch.setattr(nb, "KONTO", "")
    x = lauf(BrokerK(), tmp_path)
    assert [e["event"] for e in x.log] == ["kein Konto"] and "nichts gehandelt" in nb.status(x.st, REGEL)


# ---------- Journal und Eintrag im Repo ----------

def test_schreibt_nur_seine_dateien_und_abgleich_und_vergleich_finden_ihn(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    x = lauf(b, tmp_path, st, 16)
    vorher = {p for p in tmp_path.rglob("*") if p.is_file()}
    assert nb.schreiben(x.st, x.log, x.fertige, REGEL, tmp_path) and not nb.schreiben(x.st, [], [], REGEL, tmp_path)
    neu = {str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file()} - {str(p.relative_to(tmp_path)) for p in vorher}
    assert neu == {"nachlegen/state.json", "nachlegen/log.jsonl", "nachlegen.json"}
    k = json.loads((tmp_path / "nachlegen.json").read_text(encoding="utf-8"))
    assert k["bot"] == "nachlegen" and k["konto"] == "Account 1" and k["uebung"] and len(k["offen"]) == 1 and k["vorab"] == f"suche/{nb.VORAB.name}"
    assert abgleich.buch(tmp_path)["K1"]["bot"] == "nachlegen"
    assert QUELLE not in (tmp_path / "nachlegen/state.json").read_text(encoding="utf-8")       # nie eine volle Kontonummer im Journal


def test_vergleich_zaehlt_zwei_stuecke_als_einen_trade(tmp_path, monkeypatch):
    from suche import schluss_pruefen, vergleich, wechsler_vorwaerts
    assert nb.BOT_ID in schluss_pruefen.KOPIEN and nb.BOT_ID in wechsler_vorwaerts.NACHBILDER
    zeile = {"id": "nachlegen", "epic": "GOLD", "richtung": 1, "entry": 4000.0, "stop_start": 3980.0, "risiko_eur": 2.5, "eur": 2.5, "r": 1.0,
             "opened_utc": "2027-01-05T10:05:00", "closed_utc": "2027-01-05T15:00:00", "grund": "Quelle zu"}
    zeilen = [{**zeile, "dealId": f"K{i}", "quelle_deal": f"B{i}", "plan": {"trade": "B1", "einsatz": 1.0}} for i in (1, 2)]
    (tmp_path / "nachlegen").mkdir()
    (tmp_path / "nachlegen/trades.jsonl").write_text("".join(json.dumps(z) + "\n" for z in zeilen), encoding="utf-8")
    monkeypatch.setattr(vergleich, "J", tmp_path)
    (t,) = vergleich._trades("nachlegen")
    assert t["r"] == pytest.approx(1.0) and t["stuecke"] == 2


def test_eigener_schritt_im_15_minuten_lauf():
    text = (bb.ROOT / ".github/workflows/demo-bots.yml").read_text(encoding="utf-8")
    schritte = yaml.safe_load(text)["jobs"]
    alle = [s for j in schritte.values() for s in j["steps"]]
    ids = [s.get("id") for s in alle]
    s = alle[ids.index("nachlegen")]
    assert ids.index("buendel") < ids.index("nachlegen") < ids.index("schlusskurse") and s["continue-on-error"] is True
    assert "python -m suche.nachlegen_bot --dry-run" in s["run"] and "tests/test_nachlegen_bot.py" in s["run"] and "touch .tests-ok/nachlegen" in s["run"]


def test_startkarte_im_journal_und_beschreibung():
    karte = json.loads((nb.J / "nachlegen.json").read_text(encoding="utf-8"))
    assert karte["bot"] == "nachlegen" and karte["vorab"] == f"suche/{nb.VORAB.name}" and karte["vorab_ok"] and karte["uebung"]
    assert karte["mitglieder"] == list(REGEL["mitglieder"]) and karte["konto"] == "Account 1" and nb.konto_nach_name(nb.KONTO_NAME) not in json.dumps(karte)
    text = (bb.ROOT / "docs/bots/nachlegen.md").read_text(encoding="utf-8")
    assert all(f"`{b}`" in text for b in REGEL["mitglieder"]) and "nie in Gruppe oder Kombi" in text and "[docs/bots/nachlegen.md]" in (
        bb.ROOT / "CLAUDE.md").read_text(encoding="utf-8")


# ---------- Störungen: Was beim Broker geschah, steht danach im Buch, und kein Comeback wird zweimal gekauft ----------

def antwort_fehlt(b):
    """Die Order kommt beim Broker an, seine Antwort aber nicht beim Bot."""
    echt = b._request

    def request(method, path, json=None):
        a = echt(method, path, json)
        if method == "POST":
            raise RuntimeError("Zeitüberschreitung")
        return a
    b._request = request


def test_order_ohne_antwort_wird_gefuehrt_auch_wenn_die_quelle_schon_zu_ist(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    antwort_fehlt(b)
    zwei = lauf(b, tmp_path, st, 16)
    assert not zwei.st["kopien"] and "K1" in b.pos[BUENDEL]
    drei = lauf(b, tmp_path, zwei.st, 31)
    k = drei.st["kopien"]["Z1"]
    assert len(b.posts()) == 1 and not drei.st["versuche"] and "Z1" not in drei.st["gesehen"]
    assert (k["dealId"], k["entry"], k["stop_start"], k["plan"]["trade"]) == ("K1", 4006.3, 3980.0, "Z1")
    zonen(tmp_path, None)
    b.kurs["GOLD"] = 4030.0
    for stand in (drei.st, zwei.st):                  # einmal sah der Bot die Position vorher, einmal schloss die Quelle davor
        b.pos[BUENDEL]["K1"] = b.pos[BUENDEL].get("K1") or k_pos
        k_pos = dict(b.pos[BUENDEL]["K1"])
        (t,) = lauf(b, tmp_path, stand, 46).fertige
        assert t["grund"] == "Quelle zu" and t["r_roh"] == pytest.approx((4030.0 - 4006.3) / 26.3, abs=1e-3) and not b.pos[BUENDEL]


def test_order_ohne_antwort_nimmt_nie_die_position_eines_anderen_bots(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    antwort_fehlt(b)
    zwei = lauf(b, tmp_path, st, 16)
    b.pos[BUENDEL]["P9"] = {**b.pos[BUENDEL].pop("K1"), "dealId": "P9"}
    schreib(tmp_path, "gold-praezise/state.json", {"trade": {"dealId": "P9"}})
    for stand in (zwei.st, st):
        drei = lauf(b, tmp_path, stand, 31)
        assert "P9" not in {k["dealId"] for k in drei.st["kopien"].values()} and "P9" in b.pos[BUENDEL]


def test_verlorener_stand_kauft_dasselbe_comeback_nicht_noch_einmal(tmp_path):
    b, st = nach_dem_comeback(tmp_path)
    eins = lauf(b, tmp_path, json.loads(json.dumps(st)), 16)         # dieser Stand kommt nie ins Journal
    zwei = lauf(b, tmp_path, st, 31)
    felder = ("dealId", "entry", "size", "stop", "stop_start", "ziel", "risiko_eur", "margin_eur", "quelle")
    alt, neu = eins.st["kopien"]["Z1"], zwei.st["kopien"]["Z1"]
    assert len(b.posts()) == 1 and [alt[f] for f in felder] == [neu[f] for f in felder]
    assert all(neu["plan"][f] == alt["plan"][f] for f in neu["plan"]) and zwei.st["beobachtet"]["Z1"]["erledigt"]
    assert not lauf(b, tmp_path, zwei.st, 46).log and len(b.posts()) == 1


def test_eine_position_ohne_comeback_wird_nie_uebernommen(tmp_path):
    """Dieselbe Lage vor dem Comeback: Die Position kann nicht von diesem Bot sein."""
    b, st = nach_dem_comeback(tmp_path)
    lauf(b, tmp_path, json.loads(json.dumps(st)), 16)
    b.kerzen["GOLD"].pop()
    zwei = lauf(b, tmp_path, st, 31)
    assert not zwei.st["kopien"] and "K1" in b.pos[BUENDEL]


def test_eine_einzelne_leere_antwort_des_quellkontos_schliesst_keine_kopie(tmp_path, monkeypatch):
    b, st = nach_dem_comeback(tmp_path)
    st = lauf(b, tmp_path, st, 16).st
    echt, leer = b.positions, [1]
    monkeypatch.setattr(bb.time, "sleep", lambda s: None)
    b.positions = lambda: [] if b.account_id == QUELLE and leer and leer.pop() else echt()
    zwei = lauf(b, tmp_path, st, 31)
    assert not leer and not zwei.fertige and set(zwei.st["kopien"]) == {"Z1"}


def test_bricht_ein_lauf_nach_der_order_ab_steht_die_kopie_trotzdem_im_buch(tmp_path, monkeypatch):
    b, st = nach_dem_comeback(tmp_path)
    monkeypatch.setattr(nb.Lauf, "aufraeumen", lambda self, offen: {}["kaputt"])
    with pytest.raises(bb.Abgebrochen) as err:
        lauf(b, tmp_path, st, 16)
    st2, log, fertig = err.value.ergebnis
    assert set(st2["kopien"]) == {"Z1"} and log[-1]["event"] == "Lauf abgebrochen" and not fertig
    monkeypatch.setattr(nb, "J", tmp_path)
    monkeypatch.setattr(nb, "run", lambda *a, **k: (_ for _ in ()).throw(err.value))
    monkeypatch.setattr("gold.bot.capital.CapitalClient", lambda *a, **k: type("C", (), {"login": lambda s: None, "logout": lambda s: None})())
    monkeypatch.setattr("gold.bot.runner.clean_credentials", lambda env: ("a", "b", "c"))
    gesichert = {}
    monkeypatch.setattr(nb, "schreiben", lambda st, log, fertige, regel: gesichert.update(st))
    with pytest.raises(bb.Abgebrochen):
        nb.main([])
    assert set(gesichert["kopien"]) == {"Z1"}
