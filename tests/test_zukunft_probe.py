"""Findet die Zukunfts-Probe einen eingebauten Schummel, und lässt sie einen ehrlichen Rechner in Ruhe? Nur erfundene Kurse."""
import numpy as np
import pandas as pd
import pytest

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche import zukunft_probe as zp

FENSTER, MITTE = ("2024-03-01", "2024-12-30"), "2024-08-01"


@pytest.fixture(scope="module")
def arbeit(tmp_path_factory):
    """Ein Jahr erfundene 5-Minuten-Kerzen mit den Handelszeiten von Gold, dazu ein erfundener VIX."""
    ziel = tmp_path_factory.mktemp("arbeit")
    t = pd.date_range("2024-01-01 23:00", "2024-12-31 21:55", freq="5min")
    ny = t.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    tag = (ny + pd.Timedelta(hours=7)).normalize()
    offen = (tag.weekday < 5) & (ny.hour != 17)
    t, ny, tag = t[offen], ny[offen], tag[offen]
    rng = np.random.default_rng(7)
    c = 2000 * np.exp(np.cumsum(rng.normal(0, 0.0006, len(t))))
    o = np.r_[2000.0, c[:-1]] * np.exp(rng.normal(0, 0.0001, len(t)))                  # kleine Lücke zur Kerze davor
    spanne = np.abs(rng.normal(0, 0.0004, (2, len(t)))) * c
    np.savez(ziel / "XAUUSD.npz", t=t.values.astype("datetime64[ns]"), o=o, h=np.maximum(o, c) + spanne[0], l=np.minimum(o, c) - spanne[1],
             c=c, sp=np.full(len(t), 0.4), nymin=np.asarray(ny.hour * 60 + ny.minute, np.int32), tag=tag.values.astype("datetime64[D]"),
             prof=np.full(96, 0.4))
    return ziel


@pytest.fixture(scope="module")
def cfg():
    v = rb.lade_vorab(False)
    return {**v, "varianten": {"gold": {"regel": "ausbruch4h", "maerkte": ["XAUUSD"]}}}


def _probe(arbeit, cfg):
    return zp.probe(arbeit, rb.rechne, cfg, je=12, fenster=FENSTER, mitte=MITTE)


def test_ehrlicher_rechner_ist_in_ordnung(arbeit, cfg):
    p = _probe(arbeit, cfg)
    assert len(p) == 12 and p["trades_vor"].max() > 20
    assert zp.urteil(p) == "in Ordnung"
    assert (p["anders_nach"] > 0).mean() > 0.8                          # die Zukunft war wirklich eine andere


def test_filter_mit_dem_ganzen_zeitraum_faellt_auf(arbeit, cfg, monkeypatch):
    """Ein Mittelwert über alle Tage kennt auch die Tage nach dem Trade."""
    echt = rb.echte_trades

    def schummel(m, sig, c):
        grenze = np.nanmedian(m.atr_vor)
        return echt(m, [s for s in sig if m.atr_vor[m.gpos[m.tix[s["i0"]]]] > grenze], c)

    monkeypatch.setattr(rb, "echte_trades", schummel)
    assert zp.urteil(_probe(arbeit, cfg)) == "sieht in die Zukunft"


def test_blick_auf_die_naechste_kerze_faellt_auf(arbeit, cfg, monkeypatch):
    echt = rb.echte_trades

    def schummel(m, sig, c):
        return echt(m, [s for s in sig if (m.c[s["i0"]] - m.o[s["i0"]]) * s["d"] >= 0], c)

    monkeypatch.setattr(rb, "echte_trades", schummel)
    assert zp.urteil(_probe(arbeit, cfg)) == "nachsehen"


def test_andere_kurse_lassen_die_vergangenheit(arbeit):
    d = dict(np.load(arbeit / "XAUUSD.npz"))
    T = d["t"][5000]
    n = zp.andere_kurse(d, T)
    for k in "ohlc":
        assert (n[k][:5000] == d[k][:5000]).all()
    assert n["o"][5000] == d["o"][5000] and n["c"][5000] != d["c"][5000]
    assert (n["h"] >= np.maximum(n["o"], n["c"]) - 1e-9).all() and (n["l"] <= np.minimum(n["o"], n["c"]) + 1e-9).all()


def test_tageswert_steht_erst_um_17_uhr_new_york_fest():
    d, w = np.array(["2024-07-01", "2024-07-02", "2024-07-03"], "datetime64[D]"), np.array([10.0, 11.0, 12.0])
    assert list(zp.andere_reihe(d, w, np.datetime64("2024-07-02T20:55")) == w) == [True, False, False]       # 16:55 Uhr
    assert list(zp.andere_reihe(d, w, np.datetime64("2024-07-02T21:00")) == w) == [True, True, False]        # 17:00 Uhr


def test_nach_der_probe_ist_alles_wieder_wie_vorher(arbeit):
    vorher = np.load, gr.fred, gr.funding
    with pytest.raises(RuntimeError), zp.zukunft_ab(np.datetime64("2024-07-01"), {}):
        assert np.load is not vorher[0]
        raise RuntimeError
    assert (np.load, gr.fred, gr.funding) == vorher
