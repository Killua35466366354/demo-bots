"""Tests für suche/nachrichten_ereignisse.py (suche/VORAB_nachrichten_ereignisse.yaml). Nur erfundene Kerzen, kein Ergebnis."""
import numpy as np
import pandas as pd
import pytest

from suche import nachrichten_ereignisse as ne
from suche.runde1 import journal_lines, last_value, sha256_text

REGEL = ne.lade_regel(None, False)


class Erfunden:
    """Kurse mit fester Tagesspanne 1 und Schluss 100, einzelne Kerzen werden im Test geändert."""

    def __init__(self, tage="2026-01-01", n=60):
        index = pd.bdate_range(tage, periods=n)
        self.d = pd.DataFrame(dict(open=100.0, high=100.5, low=99.5, close=100.0, atr=0.01, roh=100.0, umsatz=1e9), index=index)

    def tag(self, reihe):
        return self.d

    def feld(self, art, reihe):
        k = ne.Kurse.__new__(ne.Kurse)
        k._feld, k._tag, k._stunde = {}, {reihe: self.d}, {reihe: None}
        return k.feld(art, reihe)


def test_regeldatei_versiegelt_und_dreizehn_tests():
    assert last_value(journal_lines(), ne.KEY) == sha256_text(ne.VORAB.read_text(encoding="utf-8"))
    assert len(REGEL["tests"]) == 13
    assert set(REGEL["auskunft_je_klasse"]) <= set(REGEL["tests"])


def test_einstieg_erst_am_tag_nach_der_nachricht():
    k = Erfunden()
    freitag = k.d.index[k.d.index.weekday == 4][5]
    x = ne.tagestrade(k, "SPY", freitag, 1, 2, "markt", REGEL)
    assert pd.Timestamp(x["ein"]) == freitag + pd.Timedelta(days=3)            # Meldung am Freitag, Kauf am Montag
    samstag = ne.tagestrade(k, "SPY", freitag + pd.Timedelta(days=1), 1, 2, "markt", REGEL)
    assert samstag["ein"] == x["ein"]
    coin = ne.tagestrade(k, "BTC-USD", freitag - pd.Timedelta(days=2), 1, 2, "markt", REGEL)
    assert pd.Timestamp(coin["ein"]) == freitag                                # Coins einen Tag später


def test_nichts_nach_dem_einstieg_aendert_auswahl_und_groesse():
    k = Erfunden()
    tag = k.d.index[40]
    a = ne.tagestrade(k, "SPY", tag, 1, 5, "markt", REGEL)
    k.d.iloc[42:, :4] = [101, 130, 100, 125]
    k.d.iloc[41:, 4] = 0.5
    b = ne.tagestrade(k, "SPY", tag, 1, 5, "markt", REGEL)
    assert a["weg_vor_atr"] == b["weg_vor_atr"] and a["kosten_r"] == b["kosten_r"] and b["brutto_r"] == pytest.approx(12.5)


def test_leerverkauf_gegen_us500():
    k = Erfunden()
    x = ne.leertrade(k, "XYZ", k.d.index[30], 20, REGEL)
    assert x["brutto_r"] == pytest.approx(0) and x["kosten_r"] == pytest.approx((0.23 + 4 * 0.10) / 10)
    assert ne.leertrade(k, "XYZ", k.d.index[45], 20, REGEL) is None                # noch nicht fertig
    k.d["roh"] = 4.0
    assert ne.leertrade(k, "XYZ", k.d.index[30], 20, REGEL) is None                # Aktie unter 5 Dollar


def test_stop_und_luecke():
    k = Erfunden()
    tag, i = k.d.index[40], 41
    k.d.iloc[i + 1, k.d.columns.get_loc("low")] = 97.0
    assert ne.tagestrade(k, "SPY", tag, 1, 5, "markt", REGEL)["brutto_r"] == pytest.approx(-1)
    assert ne.tagestrade(k, "SPY", tag, -1, 5, "markt", REGEL)["brutto_r"] == pytest.approx(0)
    k.d.iloc[i + 1, k.d.columns.get_loc("open")] = 96.0                         # Eröffnung unter dem Stop
    assert ne.tagestrade(k, "SPY", tag, 1, 5, "markt", REGEL)["brutto_r"] == pytest.approx(-2)


def test_kosten_spread_und_naechte():
    assert ne.kosten("SPY", 3, "markt", REGEL) == pytest.approx((0.03 + 3 * 0.023) / 100)
    assert ne.kosten("SLV", 1, "markt", REGEL) == pytest.approx((0.12 + 0.011) / 100)
    assert ne.kosten("SOL-USD", 2, "markt", REGEL) == pytest.approx((0.50 + 0.124) / 100)
    assert ne.kosten("BA", 0, "firma", REGEL) == pytest.approx(0.20 / 100)


def test_dollar_paare_drehen_die_richtung(tmp_path):
    assert ne.reihe_von("USDTRY") == ("TUR", -1) and ne.reihe_von("$BRK.B") == ("BRK-B", 1) and ne.reihe_von("USDRUB") is None
    pd.DataFrame([dict(pid=1, klasse="A", markt="USDTRY", richtung=1, staerke=2, sicher="hoch", news="x", tag="2026-01-02"),
                  dict(pid=1, klasse="A", markt="TUR", richtung=-1, staerke=3, sicher="hoch", news="x", tag="2026-01-02"),
                  dict(pid=2, klasse="A", markt="GLD", richtung=1, staerke=2, sicher="hoch", news="x", tag="2026-01-02"),
                  dict(pid=2, klasse="A", markt="GLD", richtung=-1, staerke=2, sicher="hoch", news="x", tag="2026-01-02")]
                 ).to_csv(tmp_path / "k.csv", index=False)
    d = ne.lade_kennzeichen(tmp_path, "k.csv")
    assert d[["reihe", "richtung", "staerke"]].values.tolist() == [["TUR", -1, 3]]   # doppelt nur einmal, Widerspruch fällt weg


def test_je_markt_nur_eine_position():
    t = lambda reihe, ein, aus, r=1: dict(reihe=reihe, ein=np.datetime64(ein), aus=np.datetime64(aus), richtung=r)
    x = ne.nacheinander([t("A", "2026-01-05", "2026-01-07"), t("A", "2026-01-07", "2026-01-09"), t("A", "2026-01-08", "2026-01-09"),
                         t("B", "2026-01-07", "2026-01-08"), t("B", "2026-01-07", "2026-01-08", -1)])
    assert [str(e["ein"])[:10] for e in x] == ["2026-01-05", "2026-01-08"]


def test_grosser_sprung_erst_nach_dem_schluss_an_dem_er_gross_war():
    k = Erfunden(n=120)
    rng = np.random.default_rng(1)
    k.d["close"] = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 120)))
    n = 100
    k.d.iloc[n:, k.d.columns.get_loc("close")] *= 1.025 / (k.d["close"].iloc[n] / k.d["close"].iloc[n - 1])
    k.d.iloc[n + 1:, k.d.columns.get_loc("close")] *= 1.06 / (k.d["close"].iloc[n + 1] / k.d["close"].iloc[n])
    assert ne.sprung_signal(k, "SLV", k.d.index[n], REGEL) == (k.d.index[n + 1], 1)


def test_beitrag_naechste_volle_stunde_und_ausstieg_am_folgetag(tmp_path):
    zeit = pd.date_range("2026-01-01", "2026-03-31", freq="h", tz="UTC")
    s = pd.DataFrame(dict(open=100.0, high=100.2, low=99.8, close=100.0), index=zeit)
    k = Erfunden(n=70)
    felder = ne.Kurse.__new__(ne.Kurse)
    felder._feld, felder._tag, felder._stunde = {}, {"BTC-USD": k.d}, {"BTC-USD": s}
    felder.tag = lambda reihe: k.d
    x = ne.stundentrade(felder, "BTC-USD", pd.Timestamp("2026-02-10 09:57", tz="UTC"), 1, 2, "markt", REGEL)
    assert str(x["ein"])[:16] == "2026-02-10T11:00" and str(x["aus"])[:16] == "2026-02-11T23:00"   # 10:00 wäre nur 3 Minuten
    spaeter = ne.stundentrade(felder, "BTC-USD", pd.Timestamp("2026-02-10 09:57", tz="UTC"), 1, 2, "markt", REGEL, 3)
    assert str(spaeter["ein"])[:16] == "2026-02-13T11:00"


def test_vorzeichen_je_woche_nicht_je_trade():
    t = [dict(r=1.0, ein=np.datetime64("2026-01-05"))] * 50
    assert ne.p_zeichen(t, "W", 2000, 1) == pytest.approx(0.5, abs=0.05)        # 50 Trades einer Woche sind ein einziger Fall
