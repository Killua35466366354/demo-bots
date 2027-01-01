"""suche/ruecksetzer_lagen.py an erfundenen Trades, ohne Kursdateien."""
import numpy as np
import pandas as pd
import yaml

from suche import ruecksetzer_lagen as rl


def _trades():
    ein = pd.to_datetime(["2022-01-03 20:00", "2022-01-05 20:00", "2022-02-01 20:00", "2022-03-01 20:00"])
    return pd.DataFrame(dict(ein=ein, aus=ein + pd.Timedelta(days=4), d=[1, 1, 1, -1], r=[.2, .4, -1., .1], ruhe=1., abst=[.05, .01, .031, -.02],
                             vix=15., m20=0., f5=[-.01, -.04, -.03, .05], tief=[-.02, -.06, -.01, -.2]))


def test_siegel_und_programm_passen():
    assert rl.siegel_ok()
    assert yaml.safe_load(rl.VORAB.read_text(encoding="utf-8"))["ruecksetzer_lagen"]["programm_sha256"] == rl.sha(rl.__file__)


def test_zeichen_an_den_grenzen_und_verkaeufe_bleiben():
    z = rl.zeichen(_trades())
    assert z["abstand"].tolist() == [True, False, True, True]
    assert z["rueckgang"].tolist() == [True, False, True, True]
    assert z["nahe_hoch"].tolist() == [True, False, False, False]


def test_nahe_kaeufe_sind_ein_fall():
    f = rl.faelle(_trades())
    assert len(f) == 3 and np.isclose(f.r.iloc[0], .3) and f.abst.iloc[0] == .05


def test_staerke_wie_von_hand():
    r = np.array([1., 2., 3., -1.]); m = np.array([[True, True, False, False]])
    assert np.isclose(rl.staerke(m, r)[0, 0], (1.5 - 1.) / (r.std() * 1.))


def test_rueckgang_und_gewinnfaktor():
    assert np.isclose(rl.rueckgang([1., -.5, -1., 2.]), 1.5) and np.isclose(rl.rueckgang([-1., 2.]), 1.)
    assert np.isclose(rl.pf([2., -1.]), 2.)
