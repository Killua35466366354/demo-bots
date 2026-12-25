"""Muster für hohen Einsatz (VORAB_hoher_einsatz.yaml): Rechenregeln, mit erfundenen Zahlen."""
import numpy as np
import pandas as pd
import pytest

from suche import hoher_einsatz as he


def test_muster_grenzen_und_fehlende_werte():
    m = pd.DataFrame({"wach": [1.5, 1.0, 1.1, np.nan], "weg24": [1.0, 0.1, 0.1, np.nan], "stop": [0.5, 0.24, 0.25, np.nan],
                      "stimmen": [0.0, 2.0, 2.0, 0.0], "vix": [0.0, -0.05, -0.04, np.nan]})
    w = he.muster(m)
    assert list(w) == ["erwacht", "frisch_aus_der_ruhe", "angst_laesst_nach", "strategien_einig", "drei_von_fuenf"]
    assert w["erwacht"].tolist() == [True, False, False, False]
    assert w["frisch_aus_der_ruhe"].tolist() == [False, True, False, False]
    assert w["angst_laesst_nach"].tolist() == [False, True, False, False]
    assert w["strategien_einig"].tolist() == [False, True, True, False]
    assert w["drei_von_fuenf"].tolist() == [False, True, True, False]


def test_faktor_deckel():
    assert he.faktor(np.array([True, True, True, False]), np.array([0.005, 0.02, 0.04, 0.005])).tolist() == pytest.approx([3, 1.5, 1, 1])


def test_mehrgewinn_vergleicht_dasselbe_risiko():
    a, wahl = np.full(4, 0.005), np.array([True, False, False, False])
    assert he.mehrgewinn(wahl, a, np.ones(4)).sum() == pytest.approx(0)                 # sind alle Trades gleich gut, bringt das Muster nichts
    assert he.mehrgewinn(wahl, a, np.array([1.0, 0, 0, 0])).sum() == pytest.approx(5 * (3 - 1.5))


def test_stimmen_zaehlen_nur_vorher():
    ein = np.array(["2024-01-02T12:00"], "datetime64[ns]")
    b = np.array(["2024-01-01T11:59", "2024-01-01T12:00", "2024-01-02T09:00", "2024-01-02T10:00", "2024-01-02T11:00", "2024-01-02T12:00"], "datetime64[ns]")
    fam = np.array(["alt", "a", "b", "b", "c", "jetzt"])
    assert he.stimmen(ein, np.array([1]), b, np.array([1, 1, 1, 1, -1, 1]), fam).tolist() == [1.0]       # a und b dafür, c dagegen


def test_vix_kennt_nur_den_tag_davor():
    v = pd.Series([20.0, 10.0, 30.0], pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]))
    vor_17, nach_17 = "2024-01-04 21:00", "2024-01-04 22:30"                            # 16 Uhr und 17:30 Uhr in New York
    assert he.vix_sprung(v, pd.to_datetime([vor_17, nach_17])).tolist() == pytest.approx([-0.5, 2.0])


def test_verschieben_und_holm():
    r = np.r_[np.full(30, 1.0), np.full(270, -0.1)]
    wahl = np.r_[np.ones(30, bool), np.zeros(270, bool)]
    a = np.full(300, 0.005)
    assert he.p_verschoben(wahl, a, r, [np.arange(300)], laeufe=300) < 0.03
    assert he.holm({"a": 0.01, "b": 0.04, "c": 0.03}) == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})
