"""Tests für suche/verlust_sperre.py (suche/VORAB_verlust_sperre.yaml). Nur erfundene Trades, kein echtes Ergebnis."""
import numpy as np
import pandas as pd

from suche import verlust_sperre as vs


def _t(zeilen):
    """zeilen: (bot, markt, ein, aus, r)"""
    t = pd.DataFrame(zeilen, columns=["bot", "markt", "ein", "aus", "r"])
    t["ein"] = pd.to_datetime(t["ein"])
    t["aus"] = pd.to_datetime(t["aus"])
    return t.sort_values(["bot", "ein", "aus"], kind="mergesort").reset_index(drop=True)


def test_regeldatei_versiegelt():
    cfg = vs.check_vorab()
    assert set(cfg["varianten"]) == set(vs.VARIANTEN)
    assert cfg["urteil"]["zeitraum"]["gelernte_stunde"] == ["2026-01-01", "2026-10-31"]
    assert "2.000" in cfg["urteil"]["streich_vergleich"] and "20261205" in cfg["urteil"]["streich_vergleich"]


def test_sperre_nach_zwei_eigenen_verlusten():
    t = _t([("a", "GOLD", "2026-01-01 10:00", "2026-01-01 11:00", -1.0),
            ("a", "GOLD", "2026-01-02 10:00", "2026-01-02 11:00", -1.0),
            ("a", "GOLD", "2026-01-03 10:00", "2026-01-03 11:00", 2.0),    # gesperrt, gewinnt im Schatten
            ("a", "GOLD", "2026-01-04 10:00", "2026-01-04 11:00", -1.0),   # frei: letzte zwei -1, +2
            ("a", "GOLD", "2026-01-05 09:00", "2026-01-05 12:00", -1.0),   # frei: letzte zwei +2, -1
            ("a", "GOLD", "2026-01-05 10:00", "2026-01-05 11:00", 1.0),    # frei: Trade von 09:00 ist noch offen
            ("a", "GOLD", "2026-01-06 10:00", "2026-01-06 11:00", 1.0),    # letzte zwei: 1.0 (11:00), -1 (12:00)
            ("b", "GOLD", "2026-01-03 12:00", "2026-01-03 13:00", 1.0)])   # anderer Bot: frei
    m = vs.sperre_bot_zwei(t)
    assert list(m) == [False, False, True, False, False, False, False, False]


def test_sperre_nach_vollem_stop_auf_dem_markt():
    t = _t([("a", "GOLD", "2026-01-01 08:00", "2026-01-01 10:00", -1.0),
            ("b", "GOLD", "2026-01-01 20:00", "2026-01-01 21:00", 1.0),   # 10 Std. nach dem Stop: gesperrt
            ("b", "GOLD", "2026-01-02 10:01", "2026-01-02 11:00", 1.0),   # 24 Std. vorbei: frei
            ("c", "US500", "2026-01-01 12:00", "2026-01-01 13:00", 1.0),  # anderer Markt: frei
            ("a", "GOLD", "2026-01-03 08:00", "2026-01-03 09:00", -0.5),  # kein voller Stop
            ("b", "GOLD", "2026-01-03 10:00", "2026-01-03 11:00", 1.0),
            ("b", "GOLD", "2026-01-01 10:00", "2026-01-01 10:30", 1.0)])  # Einstieg genau beim Stop: noch nicht bekannt
    m = dict(zip(zip(t["bot"], t["ein"].astype(str)), vs.sperre_markt(t)))
    assert m[("b", "2026-01-01 20:00:00")] and not m[("b", "2026-01-02 10:01:00")]
    assert not m[("c", "2026-01-01 12:00:00")] and not m[("b", "2026-01-03 10:00:00")]
    assert not m[("b", "2026-01-01 10:00:00")]


def test_gelernte_stunde():
    zeilen = []
    for i in range(20):
        tag = pd.Timestamp("2025-01-01") + pd.Timedelta(days=i)
        zeilen.append(("a", "GOLD", tag + pd.Timedelta(hours=8), tag + pd.Timedelta(hours=9), -0.5))
        zeilen.append(("a", "GOLD", tag + pd.Timedelta(hours=14), tag + pd.Timedelta(hours=15), 1.0))
        zeilen.append(("b", "US500", tag + pd.Timedelta(hours=15), tag + pd.Timedelta(hours=16), -1.0))  # nur ein Block
        zeilen.append(("c", "DE40", tag + pd.Timedelta(hours=2), tag + pd.Timedelta(hours=3), 0.5))
        zeilen.append(("c", "DE40", tag + pd.Timedelta(hours=20), tag + pd.Timedelta(hours=21), 0.2))   # nie unter 0
    zeilen += [("a", "GOLD", "2026-02-02 07:00", "2026-02-02 08:00", -1.0),
               ("a", "GOLD", "2026-02-02 13:00", "2026-02-02 14:00", -1.0),
               ("a", "GOLD", "2025-12-30 07:00", "2025-12-30 08:00", -1.0)]
    t = _t(zeilen)
    wahl = vs.stunden_wahl(t, ("2024-11-01", "2025-12-31"))
    assert list(wahl) == ["a"] and wahl["a"]["block"] == 1 and wahl["a"]["stunden"] == "6-11"
    m = vs.sperre_stunde(t, wahl, "2026-01-01")
    gesperrt = t[m]
    assert len(gesperrt) == 1 and str(gesperrt["ein"].iloc[0]) == "2026-02-02 07:00:00"


def test_streich_vergleich_und_holm():
    rng = np.random.default_rng(1)
    r = np.array([-1.0] * 10 + [0.5] * 90)
    t = _t([("a", "GOLD", pd.Timestamp("2026-01-01") + pd.Timedelta(hours=i), pd.Timestamp("2026-01-01")
             + pd.Timedelta(hours=i, minutes=30), x) for i, x in enumerate(r)])
    schlecht = (t["r"] < 0).to_numpy()
    s, p = vs.streich_p(t, schlecht, 500, rng)
    assert s == -10.0 and p < 0.01
    s2, p2 = vs.streich_p(t, ~schlecht, 500, rng)
    assert p2 == 1.0
    assert vs.holm({"x": 0.01, "y": 0.02, "z": 0.2}) == {"x": True, "y": True, "z": False}
    assert vs.holm({"x": 0.02, "y": 0.001, "z": 0.03}) == {"x": True, "y": True, "z": True}
    assert vs.holm({"x": 0.02, "y": 0.02, "z": 0.02}) == {"x": False, "y": False, "z": False}


def test_bestanden_braucht_alles():
    e = {"gesperrt": 40, "S": -12.0, "haelften": [{"summe_r": -5.0}, {"summe_r": -7.0}], "gf_vorher": 1.1,
         "gf_nachher": 1.3}
    assert vs.bestanden(e, True)["bestanden"]
    assert not vs.bestanden(e, False)["bestanden"]
    assert not vs.bestanden({**e, "gesperrt": 29}, True)["bestanden"]
    assert not vs.bestanden({**e, "haelften": [{"summe_r": -13.0}, {"summe_r": 1.0}]}, True)["bestanden"]
    assert not vs.bestanden({**e, "gf_nachher": 1.05}, True)["bestanden"]
