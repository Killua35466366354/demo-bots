"""Tests für suche/vortag_stop_1min.py, nur auf erfundenen Minuten (keine Kursdateien nötig)."""
import numpy as np
import pandas as pd
import pytest

from suche import vortag_stop_1min as v
from suche.runde4b import atr_rma

P = 0.0001


def test_siegel_steht_im_protokoll():
    cfg = v.check_vorab()
    assert set(cfg["stop_varianten"]) >= set(v.WEITEN)
    assert cfg["daten"]["spread_pips"] == {"EURUSD": 0.7, "GBPUSD": 1.3, "GBPJPY": 2.8}


def test_uhr_winter_gleich_sommer_eine_stunde_frueher_luecke_faellt_weg():
    roh = pd.to_datetime(["2024-01-15 10:00", "2024-07-15 10:00", "2024-03-31 01:30", "2024-10-27 01:30"])
    idx, ok = v.uhr_umrechnen(roh)
    assert list(ok) == [True, True, False, False]
    assert list(idx) == [pd.Timestamp("2024-01-15 10:00"), pd.Timestamp("2024-07-15 09:00")]


def test_minuten_doppelte_der_letzte_gilt():
    df = pd.DataFrame({"utc": ["2024-01-15 10:00", "2024-01-15 10:00", "2024-01-15 10:01"],
                       "open": [1, 2, 3], "high": [1, 2, 3], "low": [1, 2, 3], "close": [1, 2, 3]})
    m = v.minuten(df)
    assert list(m["open"]) == [2.0, 3.0]


def _arrays(zeilen):
    a = np.array(zeilen, float)
    return v.Arrays(a[:, 0], a[:, 1], a[:, 2], a[:, 3])


def _setup(d=1, marke=1.1000, ref=None, spanne=0.0040, i_ende=5, schluss=False):
    return v.Setup(tag="2024-01-09", d=d, marke=marke, ref=marke if ref is None else ref, spanne=spanne, atr=0.0010,
                   atr_ausbruch=0.0010, i_ein=0, i_q_ende=3, i_ende=i_ende, schluss=schluss, luecke=False,
                   einstieg_utc="2024-01-09 09:47:00")


# Einstiegsminute eröffnet 1.0992, fällt auf 1.0990 (unter den Stop 1.0995), steigt dann auf 1.1003 durch die Marke.
# Pfad O,L,H,C: das Tief liegt vor dem Auslösen. Danach flach, Ausstieg zur Eröffnung von Minute 5 (1.1004).
LESARTEN_MINUTEN = [[1.0992, 1.1003, 1.0990, 1.1001]] + [[1.1002] * 4] * 4 + [[1.1004, 1.1004, 1.1004, 1.1004]]


def test_lesarten_der_einstiegsminute():
    a, s = _arrays(LESARTEN_MINUTEN), _setup()
    sp, ru, ab = 0.7 * P, 0.5 * P, 5 * P
    ein, risiko = 1.1000 + sp + ru, 1.1000 + sp - (1.1000 - ab)
    streng = v.spiele(a, s, 1, ab, sp, ru, "streng")
    assert streng["grund"] == "stop" and streng["min"] == 0 and streng["in_viertelstunde"]
    assert streng["r"] == pytest.approx((1.0995 - ru - ein) / risiko)
    freundlich = v.spiele(a, s, 1, ab, sp, ru, "freundlich")
    assert freundlich["grund"] == "zeit" and freundlich["min"] == 5
    assert freundlich["r"] == pytest.approx((1.1004 - ein) / risiko)
    naechste = v.spiele(a, s, 1, ab, sp, ru, "ab_naechster_minute")
    assert naechste["r"] == pytest.approx(freundlich["r"])


def test_freundlich_stop_nach_dem_ausloesen():
    # Pfad O,H,L,C (Eröffnung näher am Hoch): erst durch die Marke, dann unter den Stop -> auch freundlich gestoppt.
    a = _arrays([[1.1001, 1.1003, 1.0990, 1.0994]] + [[1.0994] * 4] * 5)
    r = v.spiele(a, _setup(), 1, 5 * P, 0.0, 0.0, "freundlich")
    assert r["grund"] == "stop" and r["r"] == pytest.approx(-1.0)


def test_stop_und_ziel_in_derselben_spaeteren_minute_zaehlt_stop():
    a = _arrays([[1.1000, 1.1001, 1.0999, 1.1000], [1.1000, 1.1020, 1.0990, 1.1000]] + [[1.1000] * 4] * 4)
    r = v.spiele(a, _setup(), 1, 5 * P, 0.0, 0.0, "streng")
    assert r["grund"] == "stop" and r["min"] == 1 and r["in_viertelstunde"]


def test_luecke_unter_den_stop_fuellt_zur_eroeffnung_mit_rutschen():
    a = _arrays([[1.1000, 1.1001, 1.0999, 1.1000], [1.0990, 1.0991, 1.0985, 1.0988]] + [[1.0988] * 4] * 4)
    ru = 0.5 * P
    r = v.spiele(a, _setup(), 1, 5 * P, 0.0, ru, "streng")
    assert r["r"] == pytest.approx((1.0990 - ru - (1.1000 + ru)) / (5 * P))


def test_ziel_mit_luecke_zur_eroeffnung_ohne_rutschen():
    a = _arrays([[1.1000, 1.1001, 1.0999, 1.1000], [1.1015, 1.1016, 1.1014, 1.1015]] + [[1.1015] * 4] * 4)
    r = v.spiele(a, _setup(), 1, 5 * P, 0.0, 0.5 * P, "streng")
    assert r["grund"] == "ziel"
    assert r["r"] == pytest.approx((1.1015 - (1.1000 + 0.5 * P)) / (5 * P))


def test_short_stop_am_ask():
    # Short an pl 1.0960, Stop 1.0965. Bid-Hoch 1.09645 liegt unter dem Stop, mit 1 Pip Spread darüber.
    a = _arrays([[1.0961, 1.0961, 1.0959, 1.0959], [1.0960, 1.09645, 1.0958, 1.0960]] + [[1.0960] * 4] * 4)
    s = _setup(d=-1, marke=1.0960)
    mit = v.spiele(a, s, -1, 5 * P, 1 * P, 0.0, "ab_naechster_minute")
    ohne = v.spiele(a, s, -1, 5 * P, 0.0, 0.0, "ab_naechster_minute")
    assert mit["grund"] == "stop" and mit["r"] == pytest.approx(-1.0)
    assert ohne["grund"] == "zeit"


def test_gespiegelter_trade_gleiche_marke():
    # Echt Long an 1.1000. Gespiegelt: Short an derselben Marke, Stop 1.1005, Ziel 1.1000 - 0,25 x Spanne.
    a = _arrays([[1.1000, 1.1001, 1.0999, 1.1000], [1.1000, 1.1000, 1.0989, 1.0990]] + [[1.0990] * 4] * 4)
    s = _setup()
    r = v.spiele(a, s, -1, 5 * P, 0.0, 0.0, "streng")
    assert r["grund"] == "ziel" and r["r"] == pytest.approx(10 * P / (5 * P))


def test_zeit_ausstieg_short_zahlt_spread_und_schluss_variante():
    a = _arrays([[1.0960, 1.0960, 1.0959, 1.0960], [1.0958] * 4, [1.0957] * 4])
    s = _setup(d=-1, marke=1.0960, i_ende=2, schluss=True)
    r = v.spiele(a, s, -1, 5 * P, 1 * P, 0.0, "streng")
    assert r["grund"] == "zeit" and r["r"] == pytest.approx((1.0960 - (1.0957 + 1 * P)) / (5 * P))


def test_abstand_der_weiten():
    s = _setup(spanne=0.0040)
    s.atr, s.atr_ausbruch = 0.0010, 0.0008
    assert v.abstand(s, "S10") == pytest.approx(0.0004)
    assert v.abstand(s, "A05") == pytest.approx(0.0005)
    assert v.abstand(s, "A10") == pytest.approx(0.0010)
    assert v.abstand(s, "A20") == pytest.approx(0.0020)
    assert v.abstand(s, "A05_ausbruch") == pytest.approx(0.0004)


# --- Tage und Einstiege auf erfundenen Minuten (Januar: New York = UTC - 5, HistData-Zeit = UTC) -------------------

def _tage_minuten() -> pd.DataFrame:
    idx = pd.date_range("2024-01-07 23:00", "2024-01-10 21:59", freq="1min")
    df = pd.DataFrame({"open": 1.1000, "high": 1.1002, "low": 1.0998, "close": 1.1000}, index=idx)
    mon = (idx >= "2024-01-07 23:00") & (idx < "2024-01-08 22:00")
    df.loc[pd.Timestamp("2024-01-08 12:00"), "high"] = 1.1010
    df.loc[pd.Timestamp("2024-01-08 13:00"), "low"] = 1.0990
    # Dienstag: Ausbruch über 1.1010 um 9:47 UTC (4:47 New York), Ziel 1.1015 um 11:00 UTC
    df.loc[pd.Timestamp("2024-01-09 09:45"):pd.Timestamp("2024-01-09 09:46"), "high"] = 1.1008
    df.loc[pd.Timestamp("2024-01-09 09:47"), ["open", "high", "low", "close"]] = [1.1008, 1.1012, 1.1007, 1.1011]
    df.loc[pd.Timestamp("2024-01-09 09:48"):pd.Timestamp("2024-01-09 10:59"), ["open", "high", "low", "close"]] = \
        [1.1011, 1.1012, 1.1009, 1.1011]
    df.loc[pd.Timestamp("2024-01-09 11:00"), ["open", "high", "low", "close"]] = [1.1011, 1.1016, 1.1010, 1.1015]
    # Mittwoch: Ausbruch schon um 3:00 New York (8:00 UTC) -> kein Trade
    df.loc[pd.Timestamp("2024-01-10 08:00"), "high"] = 1.1030
    assert mon.sum() == 23 * 60
    return df


def test_setups_wie_live():
    m = _tage_minuten()
    st = v.setups(m, "2024-01-01", "2024-12-31")
    assert len(st) == 1
    s = st[0]
    assert (s.tag, s.d, s.marke, s.ref, s.luecke) == ("2024-01-09", 1, 1.1010, 1.1010, False)
    assert s.einstieg_utc == "2024-01-09 09:47:00"
    assert s.spanne == pytest.approx(0.0020)
    t = m.index
    assert t[s.i_ein] == pd.Timestamp("2024-01-09 09:47")
    assert t[s.i_q_ende] == pd.Timestamp("2024-01-09 10:00")
    assert t[s.i_ende] == pd.Timestamp("2024-01-09 21:45") and not s.schluss
    q = v.viertelstunden(m)
    atr = pd.Series(atr_rma(q["high"].to_numpy(), q["low"].to_numpy(), q["close"].to_numpy(), 14), index=q.index)
    assert s.atr == pytest.approx(atr[pd.Timestamp("2024-01-09 09:15")])
    assert s.atr_ausbruch == pytest.approx(atr[pd.Timestamp("2024-01-09 09:30")])
    a = v.Arrays(*(m[k].to_numpy(float) for k in ("open", "high", "low", "close")))
    r = v.spiele(a, s, 1, v.abstand(s, "A20"), 0.0, 0.0, "streng")
    assert r["grund"] == "ziel"


def test_kein_trade_wenn_eine_viertelstunde_ueber_hoch_und_unter_tief():
    m = _tage_minuten()
    m.loc[pd.Timestamp("2024-01-09 09:50"), "low"] = 1.0985       # dieselbe Viertelstunde 9:45 bis 10:00 UTC
    assert v.setups(m, "2024-01-09", "2024-01-09") == []


def test_kein_trade_wenn_ausbruch_ab_16_30_new_york():
    m = _tage_minuten()
    m.loc[pd.Timestamp("2024-01-09 09:47"):pd.Timestamp("2024-01-09 11:00"), ["open", "high", "low", "close"]] = \
        [1.1000, 1.1002, 1.0998, 1.1000]
    m.loc[pd.Timestamp("2024-01-09 21:31"), "high"] = 1.1012       # 16:31 New York
    assert v.setups(m, "2024-01-09", "2024-01-09") == []


# --- Vorprüfung ---------------------------------------------------------------------------------------------------

def test_vorpruefung_erkennt_falsche_uhr():
    idx = pd.date_range("2025-12-01", "2025-12-05", freq="1min", inclusive="left")
    rng = np.random.default_rng(1)
    c = 1.1 + np.cumsum(rng.normal(0, 0.00005, len(idx)))
    m = pd.DataFrame({"open": c, "high": c, "low": c, "close": c}, index=idx)
    q = m.resample("15min").agg({"close": "last"})
    cap = pd.DataFrame({"close_bid": q["close"].to_numpy()}, index=q.index)
    assert v.vorpruefung(m, cap, P, 0.4)["ok"]
    spaet = cap.copy()
    spaet.index = spaet.index + pd.Timedelta(hours=1)
    assert not v.vorpruefung(m, spaet, P, 0.4)["ok"]


def test_kennzahlen_und_bootstrap():
    tr = [{"r": 2.0, "grund": "ziel", "min": 30, "in_viertelstunde": False},
          {"r": -1.0, "grund": "stop", "min": 0, "in_viertelstunde": True},
          {"r": -1.0, "grund": "stop", "min": 5, "in_viertelstunde": True}]
    k = v.kennzahlen(tr, np.array([1.5, 3.0, 4.0]))
    assert k["pf"] == 1.0 and k["trades"] == 3 and k["rueckgang_r"] == 2.0
    assert k["stop_einstiegsminute"] == pytest.approx(0.333) and k["stop_unter_2_pips"] == pytest.approx(0.333)
    assert v.bootstrap_p(np.array([1.0, 1.0]), np.random.default_rng(0), 2000) == 0.0
