"""Nachrichten anders lesen: Siegel, Rechenhelfer und kein Blick nach vorn. Ohne Projektordner, nur erfundene Kurse."""
import numpy as np
import pandas as pd
import pytest

from suche import nachrichten_anders as na
from suche.runde1 import journal_lines, last_value, sha256_text


def reihe(o, h, l, c, start="2025-01-06"):
    tag = pd.bdate_range(start, periods=len(o)).to_numpy().astype("datetime64[D]")
    return {"tag": tag, "o": np.array(o, float), "h": np.array(h, float), "l": np.array(l, float), "a": np.array(c, float)}


FLACH = reihe([100] * 6, [100] * 6, [100] * 6, [100] * 6)


def test_siegel_passt():
    assert last_value(journal_lines(), na.KEY) == sha256_text(na.VORAB.read_text(encoding="utf-8"))
    regel, _ = na.lade_regel()
    assert len(regel["fassungen"]) == len(set(regel["fassungen"])) == 18
    assert set(regel["pruefsummen"]) >= {f"ereignisse/{n}.csv" for n in regel["listen"]}


def test_aktien_trade_gegen_den_markt():
    r = reihe([10] * 6, [11] * 6, [9] * 6, [10, 10, 10, 12, 10, 10])
    assert na.aktien_trade(r, FLACH, 1, 3, 1, 0.01, 0.0) == pytest.approx(0.19)
    assert na.aktien_trade(r, FLACH, 1, 3, -1, 0.01, 0.005) == pytest.approx(-0.2 - 0.01 - 0.003)
    assert na.aktien_trade(r, FLACH, 4, 3, 1, 0.0, 0.0) is None                                  # Reihe zu kurz


def test_aktien_trade_stop_und_luecke():
    r = reihe([10, 10, 10, 14, 10, 10], [10, 10, 12, 15, 10, 10], [10] * 6, [10] * 6)
    assert na.aktien_trade(r, FLACH, 1, 4, -1, 0.0, 0.0, stop=0.25) == pytest.approx(-0.4)       # Lücke über den Stop
    r["h"][2] = 13
    assert na.aktien_trade(r, FLACH, 1, 4, -1, 0.0, 0.0, stop=0.25) == pytest.approx(-0.25)


def test_coin_trade_short():
    t = np.arange(6) * 3600
    o, h, l = np.array([10, 10, 9, 8, 8, 8.0]), np.array([10, 10, 9, 8, 8, 8.0]), np.array([10, 9, 8, 8, 8, 8.0])
    r, ende = na.coin_trade(t, o, h, l, o, 3600, 4 * 3600, -1, 0.25, 0.01)
    assert r == pytest.approx((0.2 - 0.01) / 0.25) and ende == 4 * 3600
    h2, o2 = h.copy(), o.copy()
    h2[3], o2[3] = 14, 13
    assert na.coin_trade(t, o2, h2, l, o2, 3600, 4 * 3600, -1, 0.25, 0.0)[0] == pytest.approx(-0.3 / 0.25)
    assert na.coin_trade(t, o, h, l, o, 6 * 3600, 9 * 3600, -1, 0.25, 0.0) is None


def test_index_trade_stop_zaehlt_vor_dem_ziel():
    d = pd.DataFrame({"open": [100, 100, 100.0], "high": [102, 100, 100.0], "low": [98, 100, 100.0]})
    assert na.index_trade(d, 0, 2, 1, 99, 101, 0.5) == pytest.approx((-1.5, -1.75))
    d.loc[0, "low"] = 100
    assert na.index_trade(d, 0, 2, 1, 99, 101, 0.5) == pytest.approx((0.5, 0.25))


def test_einstieg_erst_nach_der_meldung():
    r = FLACH                                                                                    # Montag, 06.01.2025
    assert na.handelstag_nach(r, pd.Timestamp("2025-01-07 08:00")) == 1
    assert na.handelstag_nach(r, pd.Timestamp("2025-01-07 09:15")) == 2
    assert na.handelstag_nach(r, pd.Timestamp("2025-01-10 17:00")) == 5


def test_leser_findet_ein_muster_und_kennt_die_zukunft_nicht():
    rng = np.random.default_rng(1)
    x = pd.DataFrame(rng.normal(size=(1200, 4)), columns=list("abcd"))
    y = 0.05 * np.sign(x.a.to_numpy()) + rng.normal(0, 0.05, 1200)
    regel = {"zaehmung": 20, "nachbarn": 100}
    v = na.leser(x[:900], y[:900], x[900:], regel)
    assert np.corrcoef(v, y[900:])[0, 1] > 0.5
    assert np.allclose(v[:50], na.leser(x[:900], y[:900], x[900:950], regel))                    # hängt nicht an späteren Fällen


def test_p_wert_zaehlt_gruppen_nicht_einzelne_trades():
    rng = np.random.default_rng(2)
    tag = np.repeat(np.arange(30), 20)
    werte = np.repeat(rng.normal(0.3, 1, 30), 20)
    assert na.t_gruppen(werte, tag) > 10 * na.t_gruppen(werte, np.arange(600))
    assert na.t_gruppen(werte[:100], tag[:100]) == 1.0                                            # nur fünf Gruppen


def test_urteil_nennt_jeden_grund():
    regel = na.lade_regel(False)[0]["bestanden_wenn"]
    gut = {"trades": 120, "pf": 1.3, "pf15": 1.1, "pf_h1": 1.2, "pf_h2": 1.2, "pf_2026": 1.1, "mittel_r": 0.2}
    assert na.urteil(gut, 0.1, 0.01, regel) == []
    assert na.urteil({**gut, "trades": 99, "pf": 1.199, "pf_2026": None}, 0.3, 0.05, regel) == [
        "zu wenige Trades", "Gewinnfaktor", "2026", "Zufall", "Holm"]
    assert na.urteil({"trades": 0}, None, 1.0, regel) == ["keine Trades"]
