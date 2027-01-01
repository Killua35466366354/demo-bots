"""Tests für suche/tokio_bot.py: Der Bot legt um 6 Uhr Broker-Zeit zwei Stop-Orders an die Spanne von 2 bis 6 Uhr, handelt
nur den ersten Ausbruch, schließt um 20 Uhr und bucht jeden Trade, auch wenn beide Orders in einem Takt auslösen. Er
handelt nur auf Account 7 und fasst Fremdes nie an. Alle Kurse und Kontonummern hier sind erfunden."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import mitnutzer
from suche import tokio_bot as tb
from suche import tokio_gegenprobe as gp

mitnutzer.bots()                    # erst mit der echten journal/konten.json importieren, dann die Fixture unten

ROOT = Path(__file__).resolve().parents[1]
HAUPT = "111111113150"
KONTO_V = "111111115555"
TAG = "2026-01-14"                  # Mittwoch, Winterzeit
HOCH, TIEF = 150.4, 150.0


@pytest.fixture(autouse=True)
def erfundenes_konto(monkeypatch):
    monkeypatch.setattr(tb, "KONTO", KONTO_V)
    monkeypatch.setattr(tb, "vorab_ok", lambda: True)


def tag_kurse(tag: str, punkte: list[tuple[float, float]]) -> pd.DataFrame:
    """5-Minuten-Kerzen eines Tages in UTC: von 2 bis 6 Uhr Broker-Zeit pendelt der Kurs zwischen TIEF und HOCH und endet
    bei 150,2, danach läuft er gerade durch die Punkte (Stunde, Kurs)."""
    minuten = np.arange(120, 1440, 5)
    xs = [360 / 60, *[p[0] for p in punkte], 24.0]
    ys = [150.2, *[p[1] for p in punkte], punkte[-1][1]]
    linie = np.interp(np.append(minuten, 1440) / 60, xs, ys)
    zeilen = []
    for i, m in enumerate(minuten):
        if m < 360:
            o, c = 150.2, 150.2
            h, lo = (HOCH, TIEF) if m % 60 == 0 else (150.25, 150.15)
        else:
            o, c = linie[i], linie[i + 1]
            h, lo = max(o, c), min(o, c)
        zeilen.append((o, h, lo, c))
    t = (pd.Timestamp(tag) + pd.to_timedelta(minuten, unit="min")).tz_localize(tb.ORT).tz_convert("UTC").tz_localize(None)
    return pd.DataFrame(np.round(zeilen, 3), index=t, columns=["open", "high", "low", "close"])


def spiel(bars, tag=TAG, broker=None, erster=0):
    broker = broker or gp.Broker(bars, KONTO_V)
    bis = str((pd.Timestamp(tag) + pd.Timedelta(days=1)).date())
    st, trades, log = gp.spiele(bars, broker, tag, bis, erster)
    return broker, st, trades, log


def namen(log):
    return [e["event"] for e in log]


def orders(broker):
    return [j for m, p, j in broker.calls if (m, p) == ("POST", "/workingorders")]


def lauf(broker, st, uhr: str, tag=TAG, send=True):
    """Ein einzelner Lauf zu dieser Uhrzeit (Broker-Zeit)."""
    broker.t = pd.Timestamp(f"{tag} {uhr}").tz_localize(tb.ORT).tz_convert("UTC").tz_localize(None)
    return tb.run(broker, st, broker.t.tz_localize("UTC").to_pydatetime(), send)


STEIGT = [(8, 150.3), (9, 150.8), (20, 151.6)]
FAELLT = [(8, 150.1), (9, 149.6), (20, 149.0)]
RUHIG = [(12, 150.3), (20, 150.1)]


# ---- der normale Tag ----

@pytest.mark.parametrize("tag, utc_stunde", [(TAG, "04:01"), ("2026-07-15", "03:01")])
def test_orders_um_sechs_uhr_broker_zeit_im_winter_und_im_sommer(tag, utc_stunde):
    b, st, trades, log = spiel(tag_kurse(tag, STEIGT), tag)
    gelegt = next(e for e in log if e["event"] == "Stop-Orders gelegt")
    assert gelegt["time"][11:16] == utc_stunde
    kauf, verkauf = orders(b)
    assert (kauf["direction"], kauf["level"], kauf["stopLevel"]) == ("BUY", round(HOCH + gp.SPREAD, 3), TIEF)
    assert (verkauf["direction"], verkauf["level"], verkauf["stopLevel"]) == ("SELL", TIEF, round(HOCH + gp.SPREAD, 3))
    assert all(o["type"] == "STOP" and "profitLevel" not in o for o in (kauf, verkauf))
    assert kauf["goodTillDate"] == str(tb.utc_um(tag, 19)).replace(" ", "T")
    assert trades[0]["closed_utc"][11:16] == {"04:01": "18:01", "03:01": "17:01"}[utc_stunde]


@pytest.mark.parametrize("weg, richtung", [(STEIGT, 1), (FAELLT, -1)])
def test_erster_ausbruch_bis_zwanzig_uhr(weg, richtung):
    b, st, trades, log = spiel(tag_kurse(TAG, weg))
    assert len(trades) == 1 and not b.pos and not b.orders
    t = trades[0]
    assert (t["richtung"], t["grund"], t["id"]) == (richtung, "zeit", f"USDJPY {TAG} {'long' if richtung > 0 else 'short'}")
    schluss = b.bars["open"][tb.utc_um(TAG, 20)] + (0 if richtung > 0 else gp.SPREAD)
    assert t["exit"] == pytest.approx(schluss, abs=0.002)
    assert t["r"] == pytest.approx(richtung * (t["exit"] - t["entry"]) / t["dist"], abs=0.002) and t["r"] > 2
    assert t["naechte"] == 0 and t["gebuehr_r"] == 0
    assert any(m == "DELETE" for m, *_ in b.calls), "die andere Order wird gelöscht"
    assert st["maerkte"]["USDJPY"]["orders"] is None and st["trades"] == 1


def test_einsatz_ist_fuenf_euro():
    b, _, trades, _ = spiel(tag_kurse(TAG, STEIGT))
    risiko = orders(b)[0]["size"] * (HOCH + gp.SPREAD - TIEF) / gp.EURJPY
    assert 4.5 < risiko <= tb.RISIKO_EUR
    assert trades[0]["pnl_eur"] == pytest.approx(trades[0]["r"] * risiko, abs=0.1)


def test_stop_beim_broker_wird_gebucht_und_es_gibt_keinen_zweiten_trade():
    b, st, trades, log = spiel(tag_kurse(TAG, [(8, 150.3), (9, 150.6), (11, 149.5), (14, 151.5), (20, 151.0)]))
    assert [t["grund"] for t in trades] == ["stop"] and trades[0]["r"] == pytest.approx(-1.02, abs=0.03)
    assert len(orders(b)) == 2, "nach dem ersten Ausbruch keine neuen Orders am selben Tag"


def test_kein_ausbruch_loescht_beide_orders():
    b, st, trades, log = spiel(tag_kurse(TAG, RUHIG))
    assert not trades and not b.orders and not b.pos
    m = st["maerkte"]["USDJPY"]
    assert m["orders"] is None and not m.get("rest") and namen(log) == ["Stop-Orders gelegt"]
    assert m["letzte_pruefung"]["ergebnis"].startswith("kein Ausbruch")


def test_zu_breite_spanne_ist_kein_trade():
    k = tag_kurse(TAG, STEIGT)
    k.loc[k.index[5], "high"] = TIEF * 1.009
    b, st, trades, log = spiel(k)
    assert namen(log) == ["kein Trade heute"] and not b.calls


def test_am_wochenende_nichts():
    k = tag_kurse("2026-01-17", STEIGT)
    b = gp.Broker(k, KONTO_V)
    st, log, _, _ = lauf(b, {}, "06:01", "2026-01-17")
    assert not log and not b.calls


def test_zwei_tage_hintereinander():
    k = pd.concat([tag_kurse(TAG, STEIGT), tag_kurse("2026-01-15", FAELLT)])
    b = gp.Broker(k, KONTO_V)
    _, trades, _ = gp.spiele(k, b, TAG, "2026-01-16")
    assert [t["richtung"] for t in trades] == [1, -1]


# ---- beide Orders, Fehler, Verspätung ----

def beide_in_einer_kerze(minute=8 * 60 + 2 * 5):
    k = tag_kurse(TAG, RUHIG)
    t = tb.utc_um(TAG, 0) + pd.Timedelta(minutes=minute)
    k.loc[t, ["high", "low"]] = [HOCH + 0.1, TIEF - 0.1]
    return k, t


def test_loesen_beide_in_einer_kerze_aus_stehen_beide_verluste_im_journal():
    k, _ = beide_in_einer_kerze()
    b, st, trades, _ = spiel(k)
    zu = [a for a in b.acts if a["source"] == "SL"]
    assert len(trades) == len(zu) == 2 and sorted(t["richtung"] for t in trades) == [-1, 1]
    assert all(t["r"] < -1 for t in trades) and len({t["dealId"] for t in trades}) == 2
    assert st["trades"] == 2 and st["summe_r"] == pytest.approx(sum(t["r"] for t in trades))


def test_zweite_order_loest_vor_dem_naechsten_lauf_aus():
    """Kauf ausgelöst und ausgestoppt, dabei löst der Verkauf aus und läuft weiter: beide zählen, der zweite bis 20 Uhr."""
    k = tag_kurse(TAG, [(8.0, 150.35), (8.1, 150.45), (8.2, 149.8), (20, 149.2)])
    b, st, trades, log = spiel(k)
    assert [(t["richtung"], t["grund"]) for t in trades] == [(1, "stop"), (-1, "zeit")]
    assert not b.pos and not b.orders


def test_loeschen_scheitert_und_die_zweite_order_loest_spaeter_aus():
    k = tag_kurse(TAG, [(8, 150.35), (9, 150.7), (11, 149.6), (20, 149.0)])
    b = gp.Broker(k, KONTO_V)
    b.loeschen_scheitert = True
    b, st, trades, log = spiel(k, broker=b)
    assert "Stop-Order nicht gelöscht" in namen(log)
    assert [(t["richtung"], t["grund"]) for t in trades] == [(1, "stop"), (-1, "zeit")]
    assert not b.pos and st["maerkte"]["USDJPY"]["rest"] is None


@pytest.mark.parametrize("weg, richtung", [(STEIGT, 1), (FAELLT, -1)])
def test_spaeter_lauf_holt_den_ausbruch_nach(weg, richtung):
    k = tag_kurse(TAG, [(6.2, 150.2 + richtung * 0.4), *weg[1:]])
    b, st, trades, log = spiel(k, erster=15)
    assert not orders(b) and len(trades) == 1 and trades[0]["richtung"] == richtung
    markt = [j for m, p, j in b.calls if p == "/positions"]
    assert len(markt) == 1 and markt[0]["stopLevel"] == (TIEF if richtung > 0 else round(HOCH + gp.SPREAD, 3))
    assert trades[0]["grund"] == "zeit"


def test_nachgeholter_trade_merkt_sich_die_position_nicht_die_order():
    """Direkt nach der Order ist die Liste noch leer. Mit der Nummer der Order hielte der nächste Lauf den Trade für zu."""
    k = tag_kurse(TAG, [(6.2, 150.7), *STEIGT[1:]])
    b = gp.Broker(k, KONTO_V)
    b.liste_spaeter = True
    b, st, trades, log = spiel(k, broker=b, erster=15)
    assert [t["grund"] for t in trades] == ["zeit"] and trades[0]["dealId"].startswith("P") and not b.pos


def test_nach_sechs_uhr_fuenfundvierzig_legt_er_nichts_mehr():
    b, st, trades, log = spiel(tag_kurse(TAG, STEIGT), erster=45)
    assert not trades and not b.calls
    assert st["maerkte"]["USDJPY"]["letzte_pruefung"]["ergebnis"].startswith("verpasst")


def test_fehlende_kerzen_warten_und_dann_kein_trade():
    k = tag_kurse(TAG, STEIGT)
    lokal = k.index.tz_localize("UTC").tz_convert(tb.ORT).hour
    b, st, trades, log = spiel(k[(lokal < 2) | (lokal >= 4)])
    assert not trades and not orders(b)


def test_zweite_order_abgelehnt_dann_neuer_versuch():
    k = tag_kurse(TAG, STEIGT)
    b = gp.Broker(k, KONTO_V)
    b.ablehnen = {2}
    b, st, trades, log = spiel(k, broker=b)
    assert namen(log)[:2] == ["Stop-Order nicht angenommen", "Stop-Orders gelegt"]
    assert len(orders(b)) == 4 and len(trades) == 1 and not b.orders


def test_order_ohne_antwort_liegt_nie_doppelt():
    k = tag_kurse(TAG, STEIGT)
    b = gp.Broker(k, KONTO_V)
    b.fehler = {1}
    st, log, _, _ = lauf(b, {}, "06:01")
    assert len(b.orders) == 1 and st["maerkte"]["USDJPY"]["versuch"]
    st, log, _, _ = lauf(b, st, "06:16")
    assert sorted(o["direction"] for o in b.orders.values()) == ["BUY", "SELL"]
    assert st["maerkte"]["USDJPY"]["versuch"] is None


def test_order_ohne_antwort_die_ausloest_wird_gefuehrt():
    k = tag_kurse(TAG, [(6.1, 150.45), *STEIGT[1:]])
    b = gp.Broker(k, KONTO_V)
    b.fehler = {1}
    b, st, trades, log = spiel(k, broker=b)
    assert len(trades) == 1 and trades[0]["grund"] == "zeit" and not b.pos and not b.orders


def test_marktorder_ohne_antwort_wird_im_naechsten_lauf_gefunden():
    k = tag_kurse(TAG, [(6.2, 150.7), *STEIGT[1:]])
    b = gp.Broker(k, KONTO_V)
    b.fehler = {1}
    b, st, trades, log = spiel(k, broker=b, erster=15)
    assert "Order ohne Bestätigung" in namen(log)
    assert len(trades) == 1 and len([1 for m, p, _ in b.calls if p == "/positions"]) == 1 and not b.pos


# ---- Sperren ----

def test_ohne_siegel_keine_order(monkeypatch):
    monkeypatch.setattr(tb, "vorab_ok", lambda: False)
    b, st, trades, log = spiel(tag_kurse(TAG, STEIGT))
    assert not b.calls and namen(log) == ["Einstieg ausgelassen"]


def test_fremde_position_sperrt_und_bleibt_unberuehrt():
    k = tag_kurse(TAG, STEIGT)
    b = gp.Broker(k, KONTO_V)
    b.fremd = [{"market": {"epic": "USDJPY"}, "position": {"dealId": "FREMD", "direction": "BUY", "size": 700, "level": 149.0,
                                                          "stopLevel": 148.0}}]
    b, st, trades, log = spiel(k, broker=b)
    assert not b.calls and not trades and "fremde Position" in log[0]["gruende"][0]


def test_andere_maerkte_auf_dem_konto_stoeren_nicht():
    k = tag_kurse(TAG, STEIGT)
    b = gp.Broker(k, KONTO_V)
    b.fremd = [{"market": {"epic": "DE40"}, "position": {"dealId": "FREMD", "direction": "BUY", "size": 1, "level": 24000.0}}]
    assert len(spiel(k, broker=b)[2]) == 1


def test_zu_wenig_freies_geld():
    k = tag_kurse(TAG, STEIGT)
    b = gp.Broker(k, KONTO_V)
    b.frei = 20.0
    b, st, trades, log = spiel(k, broker=b)
    assert not b.calls and "Margin" in log[0]["gruende"][0]


def test_pause_nach_minus_25_r():
    k = tag_kurse(TAG, FAELLT)
    st, log, _, _ = lauf(gp.Broker(k, KONTO_V), {"pausiert": {"grund": "Pause"}}, "06:01")
    assert namen(log) == ["Einstieg ausgelassen"] and "Pause" in tb.status(st)


def test_probelauf_sendet_nichts():
    b = gp.Broker(tag_kurse(TAG, STEIGT), KONTO_V)
    b.bid = 150.2
    st, log, _, _ = lauf(b, {}, "06:01", send=False)
    assert namen(log) == ["würde zwei Stop-Orders legen"] and not b.calls
    assert not st["maerkte"]["USDJPY"].get("letzter_tag")


def test_ohne_konto_oder_auf_dem_hauptkonto_nie(monkeypatch):
    k = tag_kurse(TAG, STEIGT)
    for konto in ("", HAUPT):
        monkeypatch.setattr(tb, "KONTO", konto)
        b = gp.Broker(k, KONTO_V)
        st, log, _, _ = lauf(b, {}, "06:01")
        assert namen(log) == ["kein Konto"] and not b.calls
    monkeypatch.setattr(tb, "KONTO", "111111116666")
    assert namen(lauf(gp.Broker(k, KONTO_V), {}, "06:01")[1]) == ["kein Konto"]


def test_das_aktive_konto_steht_nachher_wieder_auf_dem_alten():
    b, *_ = spiel(tag_kurse(TAG, STEIGT))
    assert b.account_id == HAUPT


# ---- Regel, Journal, Einbau ----

def zufallskurse(tage=60, seed=3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = pd.date_range("2026-02-02", periods=tage * 288, freq="5min")
    lokal = t.tz_localize("UTC").tz_convert(tb.ORT)
    x = 150 * np.exp(np.cumsum(rng.normal(0, 0.0004, len(t))))
    o = np.concatenate([[150.0], x[:-1]])
    aus = np.abs(rng.normal(0, 0.0003, (2, len(t)))) * 150
    k = pd.DataFrame({"open": o, "high": np.maximum(o, x) + aus[0], "low": np.minimum(o, x) - aus[1], "close": x}, index=t)
    return k[lokal.dayofweek < 5].round(3)


def test_auf_zufaelligen_kursen_dieselben_trades_wie_die_regel():
    """Die Regel des Tests noch einmal in wenigen Zeilen: erster Ausbruch nach 6 Uhr je Tag, Richtung und Tag wie der Bot."""
    k = zufallskurse()
    lokal = k.index.tz_localize("UTC").tz_convert(tb.ORT).tz_localize(None)
    soll = []
    for tag, g in k.groupby(lokal.normalize()):
        h = g.index.tz_localize("UTC").tz_convert(tb.ORT).hour
        s, r = g[(h >= 2) & (h < 6)], g[(h >= 6) & (h < 19)]
        if len(s) < 34 or not len(r):
            continue
        hoch, tief = s["high"].max(), s["low"].min()
        if (hoch - tief) / tief > tb.MAX_SPANNE:
            continue
        auf, ab = r["high"] >= hoch, r["low"] <= tief
        if (auf | ab).any():
            i = (auf | ab).idxmax()
            soll.append((str(tag.date()), 0 if auf[i] and ab[i] else 1 if auf[i] else -1))
    b = gp.Broker(k, KONTO_V, rutschen=0.0)
    _, trades, _ = gp.spiele(k, b, "2026-02-02", "2026-04-04")
    ist = {}
    for t in trades:
        ist.setdefault(t["id"].split()[1], t["richtung"])
    assert len(soll) > 25 and set(ist) == {t for t, _ in soll}
    assert all(d in (0, ist[t]) for t, d in soll)
    assert not b.pos and not b.orders
    assert len(trades) == len([a for a in b.acts if a["source"] == "USER"]) - sum(t["grund"] == "zeit" for t in trades)


def test_schreiben_nur_eigene_dateien_und_nur_bei_neuem(tmp_path):
    b, st, trades, log = spiel(tag_kurse(TAG, STEIGT))
    jdir, seite = tmp_path / "tokio-usdjpy", tmp_path / "tokio-usdjpy.json"
    assert tb.schreiben(st, log, trades, {}, jdir, seite)
    assert sorted(p.name for p in jdir.iterdir()) == ["log.jsonl", "state.json", "trades.jsonl"]
    text = seite.read_text(encoding="utf-8")
    d = json.loads(text)
    assert d["zusammenfassung"]["trades"] == 1 and d["konto"] == "Account 7"
    assert KONTO_V not in text and KONTO_V not in (jdir / "log.jsonl").read_text(encoding="utf-8")
    st2 = {**st, "stand": "später"}
    assert not tb.schreiben(st2, [], [], {}, jdir, seite)


def test_zahlen_im_code_stehen_so_in_der_regeldatei():
    v = yaml.safe_load(tb.VORAB.read_text(encoding="utf-8"))["tokio_usdjpy"]
    r = v["regel"]
    assert (r["spanne_von"], r["spanne_bis"], r["orders_bis"], r["schluss"]) == (
        tb.SPANNE_VON, tb.SPANNE_BIS, tb.ORDERS_BIS, tb.SCHLUSS)
    assert (r["zeitzone"], r["max_spanne_pct"] / 100, r["risiko_eur"]) == (tb.ORT, pytest.approx(tb.MAX_SPANNE), tb.RISIKO_EUR)
    assert v["bot"] == tb.BOT_ID and v["konto"]["name"] == tb.KONTO_NAME
    assert v["ausfuehrung"]["frist_min"] == tb.FRIST_MIN and v["ausfuehrung"]["margin_anteil"] == tb.MARGE_ANTEIL
    assert v["urteil"]["pause_r"] == tb.kb.PAUSE_R


def test_eigener_schritt_im_15_minuten_lauf():
    text = (ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    schritt = next(s for s in yaml.safe_load(text)["jobs"].popitem()[1]["steps"] if s.get("id") == "tokio")
    assert schritt["continue-on-error"] is True and "python -m suche.tokio_bot" in schritt["run"]
    assert "tests/test_tokio_bot.py" in schritt["run"]


def test_konto_kommt_aus_dem_namen_und_ist_nie_das_hauptkonto():
    erfunden = {"haupt": HAUPT, "frei": [], "zuordnung": {"x": KONTO_V}, "konten": [{"id": "…5555", "name": "Account 7"}]}
    assert tb.konto_id(erfunden) == KONTO_V
    echt = tb.konto_id()
    assert echt and not echt.endswith(tb.HAUPT_ENDUNG)


@pytest.mark.parametrize("uhr, stand, muss", [
    ("05:46", {}, False), ("06:01", {}, True), ("06:01", {"letzter_tag": TAG}, False), ("19:01", {"orders": {"x": 1}}, True),
    ("23:01", {"trade": {"x": 1}}, True), ("02:01", {"rest": {"x": 1}}, True)])
def test_anmeldung_nur_wenn_etwas_zu_tun_ist(uhr, stand, muss):
    jetzt = pd.Timestamp(f"{TAG} {uhr}").tz_localize(tb.ORT).tz_convert("UTC").to_pydatetime()
    assert tb.faellig({"maerkte": {"USDJPY": stand}}, jetzt) is muss
    samstag = pd.Timestamp("2026-01-17 12:01").tz_localize(tb.ORT).tz_convert("UTC").to_pydatetime()
    assert not tb.faellig({}, samstag)


# ---- die Order ist weg, und der Bot sieht weder Position noch Schluss ----

def blind(broker, von: str, bis: str, was: str):
    """Zwischen diesen Uhrzeiten (Broker-Zeit) ist die Kontoaktivität nicht lesbar (fehler), noch leer (leer), oder auch die Position fehlt (liste)."""
    get, positions = broker._get, broker.positions
    a, b = (pd.Timestamp(f"{TAG} {x}").tz_localize(tb.ORT).tz_convert("UTC").tz_localize(None) for x in (von, bis))

    def lies(path, **p):
        if path == "/history/activity" and a <= broker.t <= b:
            if was == "fehler":
                raise RuntimeError("Zeitüberschreitung")
            return {"activities": []}
        return get(path, **p)
    broker._get, broker.positions = lies, lambda: [] if was == "liste" and a <= broker.t <= b else positions()


@pytest.mark.parametrize("was", ["fehler", "leer"])
def test_erster_verlust_noch_nicht_lesbar_wird_spaeter_gebucht(was):
    """Kauf und Stop zwischen zwei Läufen, der Verkauf läuft weiter: Auch der erste Verlust gehört ins Journal."""
    k = tag_kurse(TAG, [(8.0, 150.35), (8.1, 150.45), (8.2, 149.8), (20, 149.2)])
    b = gp.Broker(k, KONTO_V)
    blind(b, "08:12", "08:40", was)
    b, st, trades, log = spiel(k, broker=b)
    assert [(t["richtung"], t["grund"]) for t in trades] == [(1, "stop"), (-1, "zeit")]
    assert st["trades"] == 2 and st["maerkte"]["USDJPY"]["nachsehen"] is None and not b.pos and not b.orders


def test_position_erst_im_naechsten_lauf_in_der_liste_wird_bis_zwanzig_uhr_gefuehrt():
    k = tag_kurse(TAG, STEIGT)
    b, *_ = spiel(k)
    auf = tb.ort(pd.Timestamp(b.acts[0]["dateUTC"]))
    b = gp.Broker(k, KONTO_V)
    blind(b, f"{auf:%H:%M}", f"{auf + pd.Timedelta(minutes=15):%H:%M}", "liste")
    b, st, trades, log = spiel(k, broker=b)
    assert [t["grund"] for t in trades] == ["zeit"] and not b.pos and not b.orders


def test_von_hand_geloeschte_orders_sucht_er_nur_eine_stunde():
    b = gp.Broker(tag_kurse(TAG, RUHIG), KONTO_V)
    b.bid = 150.2
    st, *_ = lauf(b, {}, "06:01")
    b.orders.clear()
    for uhr, sucht in (("06:16", True), ("07:01", True), ("07:16", False)):
        st, log, trades, _ = lauf(b, st, uhr)
        assert bool(st["maerkte"]["USDJPY"]["nachsehen"]) is sucht and not trades
    assert not tb.faellig(st, pd.Timestamp(f"{TAG} 07:31").tz_localize(tb.ORT).to_pydatetime())


def test_neue_orders_beenden_das_nachsehen_nach_der_alten():
    """6:01 kommt keine Antwort, 6:16 ist die Kontoaktivität nicht lesbar, und der Bot legt neue Orders mit denselben Kursen. Löst eine aus, gehört
    die Position zu ihnen: Die andere Order wird gelöscht, sonst gäbe es einen zweiten Trade am selben Tag."""
    b = gp.Broker(tag_kurse(TAG, RUHIG), KONTO_V)
    b.bid = 150.2
    echt, get = b._request, b._get
    b._request = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Zeitüberschreitung"))
    st, *_ = lauf(b, {}, "06:01")
    b._request = echt

    def kaputt(path, **p):
        if path == "/history/activity":
            raise RuntimeError("Zeitüberschreitung")
        return get(path, **p)
    b._get = kaputt
    st, *_ = lauf(b, st, "06:16")
    b._get = get
    assert st["maerkte"]["USDJPY"]["orders"] and not st["maerkte"]["USDJPY"].get("nachsehen")
    b.kerze(b.t, 150.3, 150.45, 150.3, 150.45)               # der Kauf löst aus
    st, *_ = lauf(b, st, "06:31")
    assert st["maerkte"]["USDJPY"]["trade"] and not b.orders
    b.kerze(b.t, 150.1, 150.1, 149.9, 149.9)                 # fällt durch bis unter den Stop
    lauf(b, st, "06:46")
    assert not b.pos
