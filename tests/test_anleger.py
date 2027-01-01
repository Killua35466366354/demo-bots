"""Zeichen der Anleger (suche/anleger.py), nur mit erfundenen Kursen und Berichten."""
import numpy as np
import pandas as pd

from suche import anleger as A

TAGE = pd.bdate_range("2022-01-03", periods=120)


def schluesse(us_sturz, gold_am_tag, i=100):
    us, go = np.tile([.005, -.005], 60), np.tile([.002, -.002], 60)
    us[i], go[i] = us_sturz, gold_am_tag
    return pd.DataFrame({"US500": 4000 * np.exp(us.cumsum()), "GOLD": 1800 * np.exp(go.cumsum())}, TAGE)


def test_flucht_ins_gold_und_alles_raus():
    assert A.verkaufstage(schluesse(-.03, .01)).iloc[100:106].tolist() == [1, 1, 1, 1, 1, 0]
    assert A.verkaufstage(schluesse(-.03, -.01)).iloc[100:106].tolist() == [-1, -1, -1, -1, -1, 0]
    assert (A.verkaufstage(schluesse(-.004, -.01)) == 0).all()


def test_zeichen_gilt_erst_am_naechsten_handelstag_und_nur_fuer_index_kaeufe():
    c = schluesse(-.03, .01).assign(US100=1.0, USDJPY=1.0)
    leer = pd.DataFrame({"aussteiger": False, "eindecker": False, "klemme": False}, pd.date_range("2022-01-03", periods=30, freq="W-MON"))
    fertig = (A.verkaufstage(c), {m: leer for m in A.BERICHT})
    tag = TAGE[100]
    t = pd.DataFrame({"ein": [tag + pd.Timedelta("15h"), tag + pd.Timedelta("22h"), tag + pd.Timedelta("22h"), tag + pd.Timedelta("22h")],
                      "markt": ["US500", "US500", "US500", "GOLD"], "d": [1, 1, -1, 1]})
    assert A.faktoren(t, fertig)["art_des_verkaufs"].tolist() == [1.0, 1.5, 1.0, 1.0]


def test_bericht_ist_erst_am_montag_bekannt_und_feiertage_machen_ihn_unbekannt():
    di = pd.DatetimeIndex(["2022-03-01", "2022-11-22", "2025-10-07"])         # normal, Woche von Thanksgiving, Haushaltsstillstand
    assert A.bekannt_am_montag(di).tolist() == [True, False, False]
    b = pd.DataFrame({"netto": [5., 4., 3.], "anteil": [.5, .4, .3], "offen": [100., 90., 80.]}, pd.to_datetime(["2022-03-01", "2022-03-08", "2022-03-15"]))
    k = pd.Series([100., 99., 98.], b.index)
    w = A.wochen_zeichen(b, k)
    assert not w.aussteiger["2022-03-07"] and w.aussteiger["2022-03-14"] and w.aussteiger["2022-03-21"]
    assert not w.aussteiger["2022-03-28"]                                     # älter als 10 Tage


def test_mehrgewinn_ist_null_wenn_alle_gleich_viel_setzen():
    r, a = np.array([1., -1., 2.]), np.array([.005, .005, .01])
    assert abs(A.mehrgewinn(np.full(3, 1.5), a, r).sum()) < 1e-9
    assert A.mehrgewinn(np.array([.5, .5, 1.5]), a, r).sum() > 0
