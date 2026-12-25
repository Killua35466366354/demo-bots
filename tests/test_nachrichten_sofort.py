"""Tests für suche/nachrichten_sofort.py (suche/VORAB_nachrichten_sofort.yaml). Nur erfundene Kerzen, kein Ergebnis."""
import numpy as np
import pandas as pd
import pytest

from suche import nachrichten_sofort as ns
from suche.runde1 import journal_lines, last_value, sha256_text


@pytest.fixture
def regel():
    return ns.lade_regel(None, False)


def _markt(saat=1, sprung=0.0, bei="2026-03-10 14:03"):
    """60 Tage rund um die Uhr, kleine Zufallsschritte, auf Wunsch ein Sprung in der ersten Kerze nach `bei`."""
    t = pd.date_range("2026-01-20", periods=60 * 288, freq="5min")
    schritt = np.random.default_rng(saat).normal(0, 0.0002, len(t))
    i = int(t.searchsorted(pd.Timestamp(bei)))
    schritt[i] += sprung
    c = 100 * np.exp(np.cumsum(schritt))
    o = np.r_[100, c[:-1]]
    m = ns.Markt(pd.DataFrame(dict(open=o, high=np.maximum(o, c), low=np.minimum(o, c), close=c), index=t))
    m.f = {k: v.copy() for k, v in m.f.items()}
    return m


T = np.datetime64("2026-03-10T14:03", "ns")


def test_regeldatei_versiegelt_und_holm_ueber_beide_runden(regel):
    assert last_value(journal_lines(), ns.KEY) == sha256_text(ns.VORAB.read_text(encoding="utf-8"))
    assert len(regel["tests"]) == 4 and regel["zufall"]["holm_anzahl"] == 17


def test_ausloeser_nimmt_den_staerksten_ruck(regel):
    m = {"XAUUSD": _markt(1), "XAGUSD": _markt(2, -0.02), "EURUSD": _markt(3, 0.01)}
    assert ns.ausloeser(m, T, regel) == ("XAGUSD", -1)
    assert ns.ausloeser({"XAUUSD": _markt(1)}, T, regel) is None


def test_ausloeser_sieht_nichts_nach_dem_einstieg(regel):
    m = _markt(2, -0.02)
    vorher = ns.ausloeser({"XAGUSD": m}, T, regel)
    i = int(np.searchsorted(m.zeit, np.datetime64("2026-03-10T14:20", "ns")))   # ab der vierten Kerze nach dem Beitrag
    for k in m.f:
        m.f[k][i:] *= 1.5
    assert ns.ausloeser({"XAGUSD": m}, T, regel) == vorher == ("XAGUSD", -1)


def test_unruhe_vor_dem_beitrag_zaehlt_nicht(regel):
    m = _markt(2, -0.02)
    i = int(np.searchsorted(m.zeit, np.datetime64("2026-03-10T13:45", "ns")))
    for k in m.f:
        m.f[k][i:] *= 1.03
    assert ns.ausloeser({"XAGUSD": m}, T, regel) is None


def test_einstieg_stop_und_kosten(regel):
    m = _markt(1)
    ein = np.datetime64("2026-03-10T14:28", "ns")
    x = ns.trade(m, "XAUUSD", ein, 1, regel["tests"]["S1_folgen_selber_tag"], regel)
    assert str(x["ein"])[:16] == "2026-03-10T14:30" and str(x["aus"])[:16] == "2026-03-10T20:40"
    assert x["kosten_r"] * m.atr_vor(ein) == pytest.approx(2 * 0.015 / 100)
    i = int(np.searchsorted(m.zeit, ein)) + 5
    m.f["low"][i] = m.f["open"][i] * 0.5
    assert ns.trade(m, "XAUUSD", ein, 1, regel["tests"]["S2_folgen_zwei_tage"], regel)["brutto_r"] == pytest.approx(-1)


def test_vergleich_nur_ohne_grossen_beitrag(regel):
    posts = np.array(["2026-03-10T14:03", "2026-03-12T13:00"], "datetime64[ns]")
    z = ns.vergleichszeiten([posts[0]], posts, regel)
    assert np.datetime64("2026-03-11T14:03", "ns") in z and np.datetime64("2026-03-12T14:03", "ns") not in z and len(z) == 39
