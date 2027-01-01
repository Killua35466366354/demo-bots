"""Tests für suche/us100_vorboerse_bot.py: Der Bot legt kurz vor dem New Yorker Börsenstart zwei Stop-Orders an die Spanne seit 8:30 Uhr, handelt nur
den ersten Ausbruch, schließt eine zweite Position sofort und alles um 16 Uhr. Er bucht jeden Trade und misst, wie viel schlechter der Broker
ausführt. Er handelt nur auf Account 2 und fasst Fremdes nie an. Alle Kurse und Kontonummern hier sind erfunden."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import mitnutzer
from suche import us100_vorboerse_bot as ub
from suche import us100_vorboerse_probe as pr

mitnutzer.bots()                    # erst mit der echten journal/konten.json importieren, dann die Fixture unten

ROOT = Path(__file__).resolve().parents[1]
HAUPT = "111222333000111222"
KONTO_V = "111222333000999888"
TAG = "2027-01-13"                  # Mittwoch, Winterzeit
HOCH, TIEF, MITTE = 24060.0, 24000.0, 24030.0
KAUF = round(HOCH + pr.SPREAD, 1)
DIST = round(KAUF - TIEF, 1)


@pytest.fixture(autouse=True)
def erfundenes_konto(monkeypatch):
    monkeypatch.setattr(ub, "KONTO", KONTO_V)
    monkeypatch.setattr(ub, "vorab_ok", lambda: True)


def tag_kurse(tag: str, punkte: list[tuple[float, float]]) -> pd.DataFrame:
    """5-Minuten-Kerzen eines Tages in UTC: von 8 Uhr bis 9:15 Uhr New York pendelt der Kurs zwischen TIEF und HOCH und endet in der MITTE, bis
    9:30 Uhr bleibt er dort, danach läuft er gerade durch die Punkte (Stunde, Kurs)."""
    minuten = np.arange(480, 985, 5)
    linie = np.interp(np.append(minuten, 985) / 60, [9.5, *[p[0] for p in punkte], 17.0], [MITTE, *[p[1] for p in punkte], punkte[-1][1]])
    zeilen = []
    for i, m in enumerate(minuten):
        if m < 555:
            zeilen.append((MITTE, *((HOCH, TIEF) if m % 20 == 0 else (MITTE + 5, MITTE - 5)), MITTE))
        else:
            zeilen.append((linie[i], max(linie[i], linie[i + 1]), min(linie[i], linie[i + 1]), linie[i + 1]))
    return pd.DataFrame(np.round(zeilen, 1), index=[ub.utc_um(tag, int(m)) for m in minuten], columns=["open", "high", "low", "close"])


def spiel(bars, tag=TAG, broker=None, erster=555):
    broker = broker or pr.Broker(bars, KONTO_V)
    st, trades, log = pr.spiele(bars, broker, tag, str((pd.Timestamp(tag) + pd.Timedelta(days=1)).date()), erster)
    return broker, st, trades, log


def namen(log):
    return [e["event"] for e in log]


def orders(broker):
    return [j for m, p, j in broker.calls if (m, p) == ("POST", "/workingorders")]


def lauf(broker, st, minute: int, tag=TAG, send=True):
    """Ein einzelner Lauf zu dieser Minute (New York)."""
    broker.t = ub.utc_um(tag, minute)
    return ub.run(broker, st, broker.t.tz_localize("UTC").to_pydatetime(), send)


STEIGT = [(9.6, 24035), (10, 24090), (16, 24241.8)]
FAELLT = [(9.6, 24025), (10, 23970), (16, 23820)]
RUHIG = [(12, 24050), (16, 24010)]


# ---- der normale Tag ----

@pytest.mark.parametrize("tag, legen, bis, schluss", [(TAG, "14:16", "20:00:00", "21:01"), ("2027-07-14", "13:16", "19:00:00", "20:01"),
                                                      ("2027-03-17", "13:16", "19:00:00", "20:01")])
def test_orders_kurz_vor_dem_boersenstart_in_new_yorker_zeit(tag, legen, bis, schluss):
    """Auch in den Wochen, in denen die USA schon Sommerzeit haben und Berlin noch nicht (17.03.2027)."""
    b, st, trades, log = spiel(tag_kurse(tag, STEIGT), tag)
    assert next(e for e in log if e["event"] == "Stop-Orders gelegt")["time"][11:16] == legen
    kauf, verkauf = orders(b)
    assert (kauf["direction"], kauf["level"], kauf["stopLevel"]) == ("BUY", KAUF, TIEF)
    assert (verkauf["direction"], verkauf["level"], verkauf["stopLevel"]) == ("SELL", TIEF, KAUF)
    assert all(o["type"] == "STOP" and "profitLevel" not in o and o["goodTillDate"] == f"{tag}T{bis}" for o in (kauf, verkauf))
    assert [t["grund"] for t in trades] == ["zeit"] and trades[0]["closed_utc"][11:16] == schluss


@pytest.mark.parametrize("weg, richtung", [(STEIGT, 1), (FAELLT, -1)])
def test_erster_ausbruch_bis_sechzehn_uhr(weg, richtung):
    b, st, trades, log = spiel(tag_kurse(TAG, weg))
    assert len(trades) == 1 and not b.pos and not b.orders
    t = trades[0]
    assert (t["richtung"], t["grund"], t["id"], t["zweite"]) == (richtung, "zeit", f"US100 {TAG} {'long' if richtung > 0 else 'short'}", False)
    assert t["exit"] == pytest.approx(weg[-1][1] + (0 if richtung > 0 else pr.SPREAD), abs=0.2)
    assert t["r"] == pytest.approx(richtung * (t["exit"] - t["entry"]) / DIST, abs=0.002) and t["r"] > 2.8
    assert t["naechte"] == 0 and t["gebuehr_r"] == 0 and t["rutschen_ein"] == 0 and t["rutschen_stop"] is None
    assert any(m == "DELETE" for m, *_ in b.calls), "die andere Order wird gelöscht"
    assert st["maerkte"]["US100"]["orders"] is None and st["trades"] == 1 and st["rutschen"] == {"ausfuehrungen": 1, "punkte": 0.0}


def test_einsatz_ist_fuenf_euro_und_nie_mehr():
    b, _, trades, _ = spiel(tag_kurse(TAG, STEIGT))
    risiko = orders(b)[0]["size"] * DIST / pr.EURUSD
    assert 4.9 < risiko <= ub.RISIKO_EUR and trades[0]["pnl_eur"] == pytest.approx(trades[0]["r"] * risiko, abs=0.1)


def test_stop_beim_broker_wird_gebucht_und_es_gibt_keinen_zweiten_trade():
    b, st, trades, log = spiel(tag_kurse(TAG, [(9.6, 24035), (10, 24080), (12, 23950), (14, 24200), (16, 24100)]))
    assert [t["grund"] for t in trades] == ["stop"] and trades[0]["r"] == pytest.approx(-1.0, abs=0.01) and trades[0]["rutschen_stop"] == 0
    assert len(orders(b)) == 2, "nach dem ersten Ausbruch keine neuen Orders am selben Tag"


def test_ohne_ausbruch_sind_um_fuenfzehn_uhr_beide_orders_weg():
    b, st, trades, log = spiel(tag_kurse(TAG, [(12, 24050), (15.3, 24040), (15.6, 24200), (16, 24200)]))
    m = st["maerkte"]["US100"]
    assert not trades and not b.orders and not b.pos and m["orders"] is None and not m.get("rest")
    assert m["letzte_pruefung"]["ergebnis"].startswith("kein Ausbruch") and namen(log) == ["Stop-Orders gelegt"]


@pytest.mark.parametrize("tag", ["2027-01-16", "2027-01-18", "2027-11-26", "2027-12-24"])
def test_nur_an_ganzen_boersentagen(tag):
    """Samstag, Martin-Luther-King-Tag, der halbe Tag nach Thanksgiving und Heiligabend 2027 (Börse zu)."""
    k = tag_kurse(tag, STEIGT)
    b = pr.Broker(k, KONTO_V)
    st, log, _, _ = lauf(b, {}, 556, tag)
    assert not log and not b.calls and not ub.faellig({}, pd.Timestamp(ub.utc_um(tag, 556)).tz_localize("UTC").to_pydatetime())


def test_vor_dem_ersten_tag_und_nach_dem_kalender_nichts():
    for tag in ("2026-12-23", f"{ub.boerse.KALENDER_BIS + 1}-01-15"):
        b = pr.Broker(tag_kurse(tag, STEIGT), KONTO_V)
        st, log, _, _ = lauf(b, {}, 556, tag)
        assert not log and not b.calls, tag
    assert pd.Timestamp(ub.AB).dayofweek == 0 and ub.ganzer_boersentag(ub.AB)


def test_zwei_tage_hintereinander():
    k = pd.concat([tag_kurse(TAG, STEIGT), tag_kurse("2027-01-14", FAELLT)])
    b = pr.Broker(k, KONTO_V)
    _, trades, _ = pr.spiele(k, b, TAG, "2027-01-15")
    assert [t["richtung"] for t in trades] == [1, -1] and len({t["dealId"] for t in trades}) == 2


def test_die_laufende_kerze_und_der_kurs_jetzt_zaehlen_zur_spanne():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.bid = 24061.0
    b.kerze_jetzt = (ub.utc_um(TAG, 555), 24030.0, 24066.0, 24030.0, 24061.0)
    lauf(b, {}, 556)
    kauf, verkauf = orders(b)
    assert kauf["level"] == round(24066.0 + pr.SPREAD, 1) and verkauf["level"] == TIEF


def test_steht_der_kurs_am_rand_haelt_die_order_abstand():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.bid, b.min_dist = HOCH, 3.0
    lauf(b, {}, 556)
    assert orders(b)[0]["level"] == round(HOCH + 3.0 + pr.SPREAD, 1) and len(b.orders) == 2


def test_fehlende_oder_alte_kerzen_keine_orders():
    k = tag_kurse(TAG, STEIGT)
    for weg in (k.index < ub.utc_um(TAG, 535), k.index >= ub.utc_um(TAG, 540)):          # nur noch 4 Kerzen, oder die letzte ist zu alt
        b = pr.Broker(k[weg], KONTO_V)
        b.bid = MITTE
        st, log, _, _ = lauf(b, {}, 556)
        assert not b.calls and st["maerkte"]["US100"].get("letzter_tag") != TAG
        st, *_ = lauf(b, st, 571)
        assert "verpasst, kein Lauf" in ub.status(st)


# ---- beide Orders, Fehler, Verspätung ----

M5 = 1 / 12
ZACKE = [(9.5 + M5, 24064), (9.5 + 2 * M5, 23990), (10, 23960), (16, 23900)]      # erst Kauf, dann am Stop vorbei nach unten, alles vor 9:46 Uhr


def test_loesen_beide_vor_dem_naechsten_lauf_aus_wird_die_zweite_sofort_geschlossen():
    b, st, trades, log = spiel(tag_kurse(TAG, ZACKE))
    assert [(t["richtung"], t["grund"], t["zweite"]) for t in trades] == [(1, "stop", False), (-1, ub.ZWEITE, True)]
    assert trades[1]["closed_utc"][11:16] == "14:46" and not b.pos and not b.orders and st["trades"] == 2
    assert st["summe_r"] == pytest.approx(sum(t["r"] for t in trades), abs=0.002)


def test_beide_verluste_stehen_im_journal():
    b, st, trades, log = spiel(tag_kurse(TAG, [(9.5 + M5, 24064), (9.5 + 2 * M5, 23995), (9.5 + 3 * M5, 24064), (16, 24064)]))
    assert [(t["richtung"], t["grund"]) for t in trades] == [(1, "stop"), (-1, "stop")] and all(-1.1 < t["r"] < -0.95 for t in trades)
    assert len([a for a in b.acts if a["source"] == "SL"]) == 2 and not b.pos and trades[1]["zweite"]


def test_ohne_hedging_schliesst_die_gegenorder_die_position():
    """Account 2 hat kein Hedging. Kommt die Gegenorder vor dem Stop dran, schließt sie die erste Position, und der Broker nennt als Quelle USER.
    Das ist ein voller Verlust nach der Regel und darf nie als Schluss von Hand gelten, sonst fehlte er bei den Hürden."""
    from suche import vergleich
    k = tag_kurse(TAG, ZACKE)
    b = pr.Broker(k, KONTO_V)
    b.gegenorder_schliesst = True
    b, st, trades, log = spiel(k, broker=b)
    assert [(t["richtung"], t["grund"]) for t in trades] == [(1, ub.GEGENORDER)] and trades[0]["r"] == pytest.approx(-1.0, abs=0.01)
    assert trades[0]["rutschen_stop"] == 0 and not b.pos and not b.orders
    regel = {"hand_ausstieg": {"quellen": ["USER"], "texte": ["von Hand geschlossen"], "eigene_schluesse": []}}
    assert vergleich.ohne_hand(trades, regel, None) == (trades, [])


def test_schluss_von_hand_bleibt_ein_schluss_von_hand():
    b = pr.Broker(tag_kurse(TAG, STEIGT), KONTO_V)
    b.bid = MITTE
    st, *_ = lauf(b, {}, 556)
    b.t = ub.utc_um(TAG, 580)
    b.laufe(24090)
    st, *_ = lauf(b, st, 586)
    b.t = ub.utc_um(TAG, 590)
    b.switch_account(KONTO_V)
    b.close_position(st["maerkte"]["US100"]["trade"]["dealId"])
    st, log, fertig, _ = lauf(b, st, 601)
    assert [t["grund"] for t in fertig] == ["beim Broker (USER)"] and fertig[0]["r"] > 0


def test_loeschen_scheitert_und_die_zweite_order_loest_spaeter_aus():
    k = tag_kurse(TAG, [(9.6, 24035), (10, 24090), (12.05, 23950), (16, 23800)])
    b = pr.Broker(k, KONTO_V)
    b.loeschen_scheitert = True
    b, st, trades, log = spiel(k, broker=b)
    assert "Stop-Order nicht gelöscht" in namen(log)
    assert [(t["richtung"], t["grund"], t["zweite"]) for t in trades] == [(1, "stop", False), (-1, ub.ZWEITE, True)]
    assert not b.pos and not st["maerkte"]["US100"].get("rest") and trades[1]["r"] < 1, "die zweite läuft nicht bis 16 Uhr mit"


def test_abgelehnte_order_bekommt_im_selben_lauf_einen_zweiten_versuch():
    for nummer in (1, 2):
        k = tag_kurse(TAG, STEIGT)
        b = pr.Broker(k, KONTO_V)
        b.ablehnen = {nummer}
        b, st, trades, log = spiel(k, broker=b)
        assert namen(log)[:2] == ["Stop-Order nicht angenommen", "Stop-Orders gelegt"] and log[0]["time"] == log[1]["time"]
        assert len(orders(b)) == 2 + nummer and len(trades) == 1 and not b.orders and st["maerkte"]["US100"]["versuch"] is None


def test_zweimal_abgelehnt_dann_kein_trade_und_kein_dritter_versuch():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.ablehnen = {1, 2, 3, 4}
    b, st, trades, log = spiel(k, broker=b)
    assert len(orders(b)) == 2 and not trades and not b.orders and "verpasst" in ub.status(st)


def test_order_ohne_antwort_liegt_nie_doppelt_und_wird_geraeumt():
    k = tag_kurse(TAG, RUHIG)
    b = pr.Broker(k, KONTO_V)
    b.bid, b.fehler = MITTE, {1}
    st, log, _, _ = lauf(b, {}, 556)
    assert len(b.orders) == 1 and st["maerkte"]["US100"]["versuch"] and len(orders(b)) == 1
    assert ub.faellig(st, ub.utc_um(TAG, 571).tz_localize("UTC").to_pydatetime())
    st, log, _, _ = lauf(b, st, 571)
    assert not b.orders and not st["maerkte"]["US100"].get("versuch") and "verpasst" in ub.status(st)


def test_order_ohne_antwort_die_ausloest_wird_gefuehrt():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.fehler = {1}
    b, st, trades, log = spiel(k[k.index != ub.utc_um(TAG, 570)], broker=b)
    assert not b.pos and not b.orders and st["maerkte"]["US100"].get("trade") is None
    b2 = pr.Broker(k, KONTO_V)
    b2.bid, b2.fehler = MITTE, {1}
    st, *_ = lauf(b2, {}, 556)
    b2.t = ub.utc_um(TAG, 570)
    b2.laufe(24090)                                   # die Order ohne Antwort hat ausgelöst
    st, log, _, _ = lauf(b2, st, 571)
    assert st["maerkte"]["US100"]["trade"]["richtung"] == 1 and len(b2.pos) == 1
    st, log, fertig, _ = lauf(b2, st, 961)
    assert [t["grund"] for t in fertig] == ["zeit"] and not b2.pos


def test_nach_dem_boersenstart_legt_er_nichts_mehr_und_die_wache_erkennt_es():
    from suche import wache
    b, st, trades, log = spiel(tag_kurse(TAG, STEIGT), erster=570)
    assert not trades and not b.calls and st["maerkte"]["US100"]["letzte_pruefung"]["ergebnis"].startswith("verpasst, kein Lauf")
    assert wache.stumm_art(ub.status(st)) is not None


def test_nie_eine_order_zum_markt():
    """Der Vorteil lebt von den ersten Minuten. Wer den Ausbruch verpasst, läuft ihm nicht nach."""
    quelle = (ROOT / "suche" / "us100_vorboerse_bot.py").read_text(encoding="utf-8")
    assert '"/positions"' not in quelle and '"MARKET"' not in quelle


# ---- Rutschen ----

def test_rutschen_wird_je_ausfuehrung_gemessen():
    k = tag_kurse(TAG, [(9.6, 24035), (10, 24080), (12, 23950), (16, 23950)])
    b = pr.Broker(k, KONTO_V, rutschen=2.0)
    b, st, trades, log = spiel(k, broker=b)
    assert (trades[0]["rutschen_ein"], trades[0]["rutschen_stop"]) == (2.0, 2.0)
    assert st["rutschen"] == {"ausfuehrungen": 2, "punkte": 4.0} and ub.rutschen_mittel(st) == 2.0


@pytest.mark.parametrize("punkte, trades, pause", [(5.0, 29, True), (5.0, 10, False), (3.0, 29, False)])
def test_zu_viel_rutschen_haelt_den_bot_an(punkte, trades, pause):
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V, rutschen=punkte)
    st = {"trades": trades, "summe_r": 5.0, "rutschen": {"ausfuehrungen": 40, "punkte": 40 * punkte}}
    b.bid = MITTE
    st, *_ = lauf(b, st, 556)
    b.t = ub.utc_um(TAG, 580)
    b.laufe(24090)
    st, *_ = lauf(b, st, 586)
    st, log, fertig, _ = lauf(b, st, 961)
    assert len(fertig) == 1 and bool(st.get("pausiert")) is pause
    if pause:
        assert "Punkte schlechter" in ub.status(st)
        morgen = tag_kurse("2027-01-14", STEIGT)
        b2 = pr.Broker(morgen, KONTO_V)
        b2.bid = MITTE
        assert namen(lauf(b2, st, 556, "2027-01-14")[1]) == ["Einstieg ausgelassen"] and not b2.calls


# ---- Sperren ----

def test_ohne_siegel_keine_order(monkeypatch):
    monkeypatch.setattr(ub, "vorab_ok", lambda: False)
    b, st, trades, log = spiel(tag_kurse(TAG, STEIGT))
    assert not b.calls and namen(log) == ["Einstieg ausgelassen"] and "nicht festgelegt" in ub.status(st)


def test_fremde_position_sperrt_und_bleibt_unberuehrt():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.fremd = [{"market": {"epic": "US100"}, "position": {"dealId": "FREMD", "direction": "BUY", "size": 0.1, "level": 24000.0, "stopLevel": 23000.0}}]
    b, st, trades, log = spiel(k, broker=b)
    assert not b.calls and not trades and "fremde Position" in log[0]["gruende"][0]


def test_gold_zonen_auf_demselben_konto_stoert_nicht():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.fremd = [{"market": {"epic": "GOLD"}, "position": {"dealId": "GOLD1", "direction": "BUY", "size": 1, "level": 4300.0}}]
    b, st, trades, log = spiel(k, broker=b)
    assert len(trades) == 1 and not [c for c in b.calls if "GOLD1" in str(c)]


def test_zu_wenig_freies_geld_und_pause():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    b.frei = 20.0
    b, st, trades, log = spiel(k, broker=b)
    assert not b.calls and "Margin" in log[0]["gruende"][0]
    b = pr.Broker(k, KONTO_V)
    b.bid = MITTE
    st, log, _, _ = lauf(b, {"pausiert": {"grund": "Pause"}}, 556)
    assert namen(log) == ["Einstieg ausgelassen"] and "Pause" in ub.status(st) and not b.calls


def test_probelauf_sendet_nichts():
    b = pr.Broker(tag_kurse(TAG, STEIGT), KONTO_V)
    b.bid = MITTE
    st, log, _, _ = lauf(b, {}, 556, send=False)
    assert namen(log) == ["würde zwei Stop-Orders legen"] and not b.calls and not st["maerkte"]["US100"].get("letzter_tag")


def test_ohne_konto_oder_auf_dem_hauptkonto_nie(monkeypatch):
    k = tag_kurse(TAG, STEIGT)
    for konto in ("", "111222333" + ub.tb.HAUPT_ENDUNG, "111222333000777666"):
        monkeypatch.setattr(ub, "KONTO", konto)
        b = pr.Broker(k, KONTO_V)
        st, log, _, blick = lauf(b, {}, 556)
        assert namen(log) == ["kein Konto"] and not b.calls and "nichts gehandelt" in blick["status"]


def test_das_aktive_konto_steht_nachher_wieder_auf_dem_alten():
    b, *_ = spiel(tag_kurse(TAG, STEIGT))
    assert b.account_id == HAUPT


# ---- Anmeldungen, Journal, Regeldatei, Einbau ----

def test_meldet_sich_nur_an_wenn_etwas_zu_tun_ist():
    um = lambda m, tag=TAG: ub.utc_um(tag, m).tz_localize("UTC").to_pydatetime()      # noqa: E731
    fertig = {"maerkte": {"US100": {"trade": None, "letzter_tag": TAG}}}
    assert not ub.faellig({}, um(540)) and ub.faellig({}, um(556)) and not ub.faellig(fertig, um(556)) and not ub.faellig({}, um(556, "2026-12-23"))
    for feld in ("trade", "orders", "rest", "versuch"):
        assert ub.faellig({"maerkte": {"US100": {"letzter_tag": TAG, feld: {"x": 1}}}}, um(700)), feld


def test_journal_wird_geschrieben_und_ohne_aenderung_nicht_noch_einmal(tmp_path):
    b, st, trades, log = spiel(tag_kurse(TAG, STEIGT))
    jdir, karte = tmp_path / "us100-vorboerse", tmp_path / "us100-vorboerse.json"
    assert ub.schreiben(st, log, trades, {"markt": "US100"}, jdir, karte)
    assert not ub.schreiben({**st, "stand": "später"}, [], [], {}, jdir, karte)
    c = json.loads(karte.read_text(encoding="utf-8"))
    assert c["bot"] == ub.BOT_ID and c["zusammenfassung"]["trades"] == 1 and c["rutschen_punkte"] == 0.0 and c["vorab_ok"] is True
    assert KONTO_V not in karte.read_text(encoding="utf-8") + (jdir / "state.json").read_text(encoding="utf-8") + (jdir / "log.jsonl").read_text(encoding="utf-8")


def test_urteil_nach_vierzig_und_nach_hundert_trades():
    def u(r):
        return ub.urteil([{"r": x} for x in r])
    schlecht, knapp, gut = [-1.0] * 9 + [4.0], [-1.0] * 9 + [8.0], [-1.0] * 9 + [12.0]
    assert u([]) == "übt (0 von 100 Trades)" and "stoppen" not in u(schlecht * 3) and "stoppen" in u(schlecht * 4)
    assert "stoppen" not in u(knapp * 9) and "stoppen" in u(knapp * 10) and "übt weiter" in u(gut * 10)
    assert "stoppen" in u(knapp * 10 + gut * 10), "die ersten 100 Trades zählen, wie bei den anderen Bots"


def test_regeldatei_und_code_sagen_dasselbe():
    y = yaml.safe_load(ub.VORAB.read_text(encoding="utf-8"))
    r, a = y["regel"], y["ausfuehrung"]
    uhr = lambda t: int(t.split(":")[0]) * 60 + int(t.split(":")[1])      # noqa: E731
    assert (y["bot"]["id"], y["bot"]["name"], y["bot"]["markt"], str(y["bot"]["ab"])) == (ub.BOT_ID, ub.NAME, ub.EPIC, ub.AB)
    assert [uhr(r[k]) for k in ("spanne_ab", "orders_ab", "orders_spaetestens", "orders_gelten_bis", "schluss")] == [
        ub.SPANNE_AB, ub.LEGEN_AB, ub.LEGEN_BIS, ub.ORDERS_BIS, ub.SCHLUSS]
    assert (r["mindestens_kerzen"], r["mindestabstand_punkte"], r["risiko_eur"]) == (ub.MIN_KERZEN, ub.LUFT_PUNKTE, ub.RISIKO_EUR)
    assert (a["margin_anteil"], a["rutschen"]["nach_trades"], a["rutschen"]["hoechstens_punkte"], a["pause_r"]) == (
        ub.MARGE_ANTEIL, ub.RUTSCHEN_NACH, ub.RUTSCHEN_MAX, ub.kb.PAUSE_R)
    assert (y["urteil"]["nach_40_gewinnfaktor"], y["urteil"]["nach_100_gewinnfaktor"]) == (ub.NACH_40[1], ub.NACH_100[1])
    assert y["konto"]["name"] == ub.KONTO_NAME and "KEIN versiegelter Test" in ub.VORAB.read_text(encoding="utf-8")


def test_konto_kommt_aus_der_liste_und_ist_nie_das_hauptkonto():
    from suche.mitnutzer import bots, konto_nach_name
    echt = konto_nach_name("Account 2")
    assert ub.konto_id() == echt and echt and not echt.endswith(ub.tb.HAUPT_ENDUNG)
    assert sorted(b["bot"] for b in bots() if b["konto"] == echt and b["neu"] and b["bot"] != ub.BOT_ID) == ["gold-zonen"]
    assert ub.konto_id({}) == ""


def test_workflow_ruft_den_bot_mit_seinen_tests_auf():
    text = (ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    schritt = text.split("id: us100_vorboerse")[1].split("- name:")[0]
    assert "tests/test_us100_vorboerse_bot.py" in schritt and "python -m suche.us100_vorboerse_bot --dry-run" in schritt
    assert "continue-on-error: true" in schritt


# ---- die Order ist weg, und der Bot sieht weder Position noch Schluss ----

AUF_UND_ZU = [(9 + 35 / 60, 24030), (9 + 40 / 60, 24075), (9.75, 23990.0), (9 + 50 / 60, 24030), (16, 24030)]


def blind(broker, von: int, bis: int, was: str):
    """Zwischen diesen Minuten (New York) ist die Kontoaktivität nicht lesbar (fehler), noch leer (leer), oder auch die Position fehlt (liste)."""
    get, positions = broker._get, broker.positions

    def jetzt():
        return ub.utc_um(TAG, von) <= broker.t <= ub.utc_um(TAG, bis)

    def lies(path, **p):
        if path == "/history/activity" and jetzt():
            if was == "fehler":
                raise RuntimeError("Zeitüberschreitung")
            return {"activities": []}
        return get(path, **p)
    broker._get, broker.positions = lies, lambda: [] if was == "liste" and jetzt() else positions()


@pytest.mark.parametrize("was", ["fehler", "leer"])
@pytest.mark.parametrize("bis", [590, 620])
def test_schluss_noch_nicht_lesbar_wird_spaeter_gebucht(was, bis):
    """Zwischen zwei Läufen auf und wieder zu: Ist die Kontoaktivität da gerade nicht lesbar, darf der Verlust nicht im Journal fehlen."""
    k = tag_kurse(TAG, AUF_UND_ZU)
    b = pr.Broker(k, KONTO_V)
    b.gegenorder_schliesst = True
    blind(b, 580, bis, was)
    b, st, trades, log = spiel(k, broker=b)
    assert [(t["grund"], t["zweite"]) for t in trades] == [(ub.GEGENORDER, False)] and trades[0]["r"] == pytest.approx(-1, abs=0.01)
    assert st["trades"] == 1 and st["maerkte"]["US100"]["nachsehen"] is None and not b.pos and not b.orders


def test_position_erst_im_naechsten_lauf_in_der_liste_wird_bis_sechzehn_uhr_gefuehrt():
    k = tag_kurse(TAG, STEIGT)
    b = pr.Broker(k, KONTO_V)
    spiel(k, broker=b)
    auf = pd.Timestamp(b.acts[0]["dateUTC"])
    minute = int((auf - ub.utc_um(TAG, 0)).total_seconds() // 60)
    b = pr.Broker(k, KONTO_V)
    blind(b, minute, minute + 15, "liste")
    b, st, trades, log = spiel(k, broker=b)
    assert [(t["grund"], t["zweite"]) for t in trades] == [("zeit", False)] and not b.pos and not b.orders


def test_von_hand_geloeschte_orders_sucht_er_nur_eine_stunde():
    b = pr.Broker(tag_kurse(TAG, RUHIG), KONTO_V)
    b.bid = MITTE
    st, *_ = lauf(b, {}, 556)
    b.orders.clear()
    for minute, sucht in ((571, True), (616, True), (631, False)):
        st, log, trades, _ = lauf(b, st, minute)
        assert bool(st["maerkte"]["US100"]["nachsehen"]) is sucht and not trades
    assert not ub.faellig(st, pd.Timestamp(ub.utc_um(TAG, 646)).tz_localize("UTC").to_pydatetime())


def test_die_zweite_position_wird_auch_dann_sofort_geschlossen_wenn_sie_spaet_in_der_liste_steht():
    """Beide Orders haben ausgelöst, ein Lauf lang zeigt der Broker weder Position noch Schluss."""
    b = pr.Broker(tag_kurse(TAG, RUHIG), KONTO_V)
    b.bid = MITTE
    st, *_ = lauf(b, {}, 556)
    b.t = ub.utc_um(TAG, 575)
    b.kerze(MITTE, HOCH + 15, MITTE, HOCH + 10)
    b.t += pd.Timedelta(minutes=5)
    b.kerze(HOCH, HOCH, TIEF - 10, TIEF - 8)
    get, pos = b._get, b.positions
    b.positions = lambda: []
    b._get = lambda path, **p: {"activities": []} if path == "/history/activity" else get(path, **p)
    st, *_ = lauf(b, st, 586)
    b.positions, b._get, alle = pos, get, []
    for minute in (601, 616):
        st, _, trades, _ = lauf(b, st, minute)
        alle += trades
    assert not b.pos and [t["zweite"] for t in alle] == [False, True] and not st["maerkte"]["US100"]["trade"]
