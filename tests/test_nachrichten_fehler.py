import numpy as np
import pandas as pd
import pytest

from suche import nachrichten_fehler as f


@pytest.mark.parametrize("brutto, weg, art", [(0.1, 2, "nur Kosten"), (-0.5, 0.5, "zu spät"), (-0.5, -0.5, "anders verstanden"),
                                              (-0.2, 0.1, "keine Wirkung"), (-0.25, 0.1, "drehte danach")])
def test_erste_passende_art(brutto, weg, art):
    assert f.fehler_art(brutto, weg) == art


def test_weglassen_nennt_nur_die_eigene_gruppe():
    t = pd.DataFrame(dict(klasse=["C", "C", "A", "A", "A"], richtung=[-1, 1, 1, 1, 1], weg_vor_atr=[0, 0, 3, 0, 0],
                          art=["markt", "markt", "markt", "firma", "markt"], trend_s=[1, 1, 1, 1, -0.1]))
    w = f.weglassen(t)
    assert [list(np.flatnonzero(w[n])) for n in w] == [[0], [2], [3], [4]]


def test_p_erkennt_schlechte_gruppe_und_bleibt_sonst_unauffaellig():
    rng = np.random.default_rng(1)
    woche, weg = np.repeat(np.arange(80), 5), np.tile([True, False, False, True, False], 80)
    r = rng.normal(0, 0.5, 400)
    assert f.p_schlechter(r - weg * 0.4, weg, woche, 2000, 3) < 0.01
    assert f.p_schlechter(r + weg * 0.4, weg, woche, 2000, 3) > 0.95


def test_festgelegte_regeldatei_passt_zum_programm():
    regel = f.yaml.safe_load(f.VORAB.read_text(encoding="utf-8"))
    leer = pd.DataFrame(dict(klasse=[], richtung=[], weg_vor_atr=[], art=[], trend_s=[]))
    assert set(f.weglassen(leer)) == set(regel["weglassen"]) - {"bemerkung"}
    assert regel["urteil"]["p"] == 0.05
