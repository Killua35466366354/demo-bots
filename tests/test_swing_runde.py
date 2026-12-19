"""Tests für suche/swing_runde.py (suche/VORAB_swing_runde.yaml). Nur erfundene Kerzen, kein echtes Ergebnis."""
import numpy as np

from suche import swing_runde as sw
from suche.runde1 import journal_lines, last_value, sha256_text


def test_regeldatei_versiegelt_und_acht_fassungen():
    assert last_value(journal_lines(), sw.KEY) == sha256_text(sw.VORAB.read_text(encoding="utf-8"))
    cfg = sw.lade_vorab()
    assert len(cfg["varianten"]) == 8
    assert cfg["huerden"]["holm_anzahl"] == 8
    for v in cfg["varianten"].values():
        assert len(v["maerkte"]) == 9


def test_swing_tief_und_hoch_mit_zwei_kerzen_flanke():
    #            0    1    2    3    4    5    6    7    8
    L = np.array([5.0, 4.0, 3.0, 1.0, 2.0, 3.0, 4.0, 3.5, 3.6])
    H = np.array([6.0, 5.0, 4.0, 2.0, 3.0, 4.0, 9.0, 4.5, 4.6])
    tief, hoch = sw.swings(H, L, np.ones(9, bool), 2)
    assert list(tief) == [3]
    assert list(hoch) == [6]


def test_gleiches_tief_danach_zaehlt_davor_nicht():
    # Rechts darf das Tief gleich sein (<=), links muss es echt kleiner sein (<). So zählt bei zwei gleichen Tiefs
    # nur das erste.
    L = np.array([5.0, 4.0, 1.0, 1.0, 3.0, 4.0, 5.0])
    H = L + 1.0
    tief, _ = sw.swings(H, L, np.ones(7, bool), 2)
    assert list(tief) == [2]


def test_unvolle_kerze_verhindert_swing():
    L = np.array([5.0, 4.0, 3.0, 1.0, 2.0, 3.0, 4.0])
    H = L + 1.0
    voll = np.ones(7, bool)
    voll[4] = False
    tief, _ = sw.swings(H, L, voll, 2)
    assert list(tief) == []


def test_letzter_fester_swing():
    fest_ab = np.array([10, 20, 30])
    werte = np.array([1.5, 2.5, 3.5])
    assert np.isnan(sw._letzter_fester(fest_ab, werte, 9))
    assert sw._letzter_fester(fest_ab, werte, 10) == 1.5
    assert sw._letzter_fester(fest_ab, werte, 29) == 2.5
    assert sw._letzter_fester(fest_ab, werte, 99) == 3.5
