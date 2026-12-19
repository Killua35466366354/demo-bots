"""Tests für suche/sicherheitsgurt.py (suche/VORAB_sicherheitsgurt.yaml). Nur erfundene Trades, kein echtes Ergebnis."""
import numpy as np
import pandas as pd
import pytest

from suche import sicherheitsgurt as sg
from suche.runde1 import journal_lines, last_value, sha256_text

CFG = {"konto": {"start": 1000.0, "abzug_R": 0.0, "anteil": 0.02}}


def _t(zeilen, margin=0.0):
    """zeilen: (ein, aus, r), nacheinander auf einem Konto."""
    t = pd.DataFrame(zeilen, columns=["ein", "aus", "r"])
    t["ein"] = pd.to_datetime(t["ein"])
    t["aus"] = pd.to_datetime(t["aus"])
    t["margin_je_r"] = margin
    return t


def _reihe(rs, margin=0.0):
    tag = pd.Timestamp("2026-01-05")
    return _t([(tag + pd.Timedelta(days=i, hours=10), tag + pd.Timedelta(days=i, hours=11), r)
               for i, r in enumerate(rs)], margin)


def test_regeldatei_versiegelt_und_zwei_gurte():
    assert last_value(journal_lines(), sg.KEY) == sha256_text(sg.VORAB.read_text(encoding="utf-8"))
    cfg = sg.lade_vorab()
    assert set(cfg["gurte"]) == {"halb", "stufen"}
    for g in cfg["gurte"].values():
        assert g["ab_rueckgang"][0] == 0.0
        assert len(g["ab_rueckgang"]) == len(g["anteil"])


def test_fester_einsatz_waechst_mit_dem_konto():
    k = sg.Konto(_reihe([1.0, -1.0]), CFG)
    ende, tief, broker = k.fest(0.02)
    # 1000 + 20 = 1020, dann 2 % von 1020 = 20,40 verloren
    assert ende == pytest.approx(999.6)
    assert tief == pytest.approx(20.4 / 1020)
    assert broker == 0


def test_gurt_nimmt_im_rueckgang_weniger():
    k = sg.Konto(_reihe([-1.0, 1.0]), CFG)
    ende, _, _ = k.mit([0.0, 0.01], [0.02, 0.01])
    # 1000 - 20 = 980 (2 % unter dem Hoch), dann nur 1 % von 980 = 9,80 gewonnen
    assert ende == pytest.approx(989.8)
    ende_fest, _, _ = k.fest(0.02)
    assert ende_fest == pytest.approx(980 + 19.6)


def test_abzug_je_trade():
    k = sg.Konto(_reihe([1.0]), {"konto": {"start": 1000.0, "abzug_R": 0.1, "anteil": 0.02}})
    assert k.fest(0.02)[0] == pytest.approx(1018.0)


def test_broker_laesst_trade_ohne_margin_aus():
    # Margin je R 60: 2 % von 1000 = 20 R-Einsatz braucht 1.200 € Margin, mehr als das Konto.
    k = sg.Konto(_reihe([1.0, 1.0], margin=60.0), CFG)
    ende, _, broker = k.fest(0.02)
    assert broker == 2
    assert ende == pytest.approx(1000.0)


def test_schluss_vor_eroeffnung_in_derselben_minute():
    # Trade 1 schließt um 11:00, Trade 2 öffnet um 11:00: Trade 2 rechnet schon mit dem neuen Kontostand.
    t = _t([("2026-01-05 10:00", "2026-01-05 11:00", 1.0), ("2026-01-05 11:00", "2026-01-05 12:00", 1.0)])
    ende, _, _ = sg.Konto(t, CFG).fest(0.02)
    assert ende == pytest.approx(1020 + 20.4)


def test_gleich_tief_findet_den_festen_einsatz():
    k = sg.Konto(_reihe([-1.0, -1.0, 3.0]), CFG)
    ziel = k.fest(0.01)[1]
    assert ziel == pytest.approx(1 - 0.99 ** 2)
    assert k.gleich_tief(ziel, 0.001, 0.02, 40) == pytest.approx(0.01, rel=1e-6)


def test_vergleich_rechnet_vorteil():
    cfg = {"konto": CFG["konto"], "vergleich": {"fest_unten": 0.001, "fest_oben": 0.02, "schritte": 40}}
    k = sg.Konto(_reihe([-1.0, -1.0, 3.0, 2.0]), cfg)
    v = sg.vergleich(k, {"ab_rueckgang": [0.0, 0.01], "anteil": [0.02, 0.01]}, cfg)
    assert v["tief_fest"] == pytest.approx(v["tief_gurt"], abs=1e-6)
    assert v["vorteil"] == pytest.approx(v["ende_gurt"] / v["ende_fest"] - 1)
    assert np.isfinite(v["ende_2pct"])
