"""Tests für suche/gold_extrem.py (suche/VORAB_gold_extrem.yaml). Nur erfundene Kerzen, kein echtes Ergebnis."""
import types

import numpy as np
import pytest

from suche import gold_extrem as ge
from suche.runde1 import journal_lines, last_value, sha256_text


def test_regeldatei_versiegelt_und_acht_fassungen_nur_gold():
    assert last_value(journal_lines(), ge.KEY) == sha256_text(ge.VORAB.read_text(encoding="utf-8"))
    cfg = ge.lade_vorab()
    assert len(cfg["varianten"]) == cfg["huerden"]["holm_anzahl"] == 8
    assert all(v["maerkte"] == ["XAUUSD"] for v in cfg["varianten"].values())


def test_frisch_nur_beim_ersten_erreichen():
    x = np.array([0.2, 1.0, 1.4, 0.9, 1.1, -0.5, -1.0, -2.0, np.nan, -1.2])
    assert list(ge.frisch(x, 1.0)) == [0, 1, 0, 0, 1, 0, -1, 0, 0, -1]


def test_fenster_in_berliner_zeit_und_nacht_bis_zum_naechsten_handelstag():
    tage = np.array(["2026-01-08", "2026-01-09", "2026-01-12", "2026-07-01"], "datetime64[D]")
    von, bis = ge.fenster_zeiten(tage, "TAG")
    assert von[0] == np.datetime64("2026-01-08T08:00") and bis[0] == np.datetime64("2026-01-08T20:00")
    assert von[3] == np.datetime64("2026-07-01T07:00")                       # Sommerzeit
    von, bis = ge.fenster_zeiten(tage, "NACHT")
    assert von[1] == np.datetime64("2026-01-09T20:00") and bis[1] == np.datetime64("2026-01-12T08:00")
    assert np.isnat(bis[-1])
    with pytest.raises(SystemExit):
        ge.fenster_zeiten(tage, "MITTAG")


def _markt(n=2000):
    """Gerade Linie, 5-Minuten-Kerzen ab Montag 05.01.2026 00:00 UTC."""
    t = np.datetime64("2026-01-05T00:00", "ns") + np.arange(n) * np.timedelta64(5, "m")
    c = np.full(n, 100.0)
    m = types.SimpleNamespace(t=t, c=c, o=c.copy(), n=n, tix=np.zeros(n, np.int64), gpos=np.array([1]),
                              ms17=np.full(n, 300), gc=np.full(30, 100.0), atr_vor=np.full(30, 2.0),
                              trend_vor=np.zeros(30, np.int64))
    return m


CFG = {"daten": {"pause_min": 60},
       "messung": {"kerzen": 276, "schnitt_tage": 1, "halte_stunden": 24, "stop_atr": 1.0, "sperre_utc": [1255, 1385]}}


def test_signal_sieht_nur_fertige_kerzen_und_handelt_auf_der_richtigen_seite():
    m = _markt()
    m.c[600:] = 97.0                                                          # Sturz um 1,5 ATR in Kerze 600 (02:00)
    for handel, d in (("zurueck", 1), ("weiter", -1)):
        sig = ge.regel_extrem(m, CFG, {"mass": "weg", "schwelle": 1.0, "handel": handel}, np.array([], "datetime64[ns]"))
        assert len(sig) == 1
        assert sig[0]["i0"] == 612                                            # nächste volle Stunde, nicht Kerze 600
        assert sig[0]["d"] == d and sig[0]["sd"] == 2.0
        assert sig[0]["t_max"] == m.t[612] + np.timedelta64(24, "h")


def test_freitag_haelt_bis_montag():
    m = _markt()
    m.c[1300:] = 97.0                                                         # Freitag 09.01. 12:20
    sig = ge.regel_extrem(m, CFG, {"mass": "weg", "schwelle": 1.0, "handel": "weiter"}, np.array([], "datetime64[ns]"))
    assert m.t[sig[0]["i0"]] == np.datetime64("2026-01-09T13:00")
    assert sig[0]["t_max"] == np.datetime64("2026-01-12T13:00")


def test_grund_durch_termin_und_unbekannte_bedingung(monkeypatch):
    m = _markt()
    m.c[600:] = 97.0
    cfg = {**CFG, "messung": {**CFG["messung"], "streuung_punkte": 4, "dollar_streuungen": 0.5, "termin_stunden": 24}}
    monkeypatch.setattr(ge, "dollar_weg", lambda m, von, bis, p: np.full(len(von), np.nan))
    p = {"mass": "weg", "schwelle": 1.0, "handel": "weiter"}
    termin = np.array(["2026-01-06T13:30"], "datetime64[ns]")                 # 12,5 Stunden vor dem Signal
    alt = np.array(["2026-01-05T13:30"], "datetime64[ns]")                    # 36,5 Stunden davor
    assert len(ge.regel_extrem(m, cfg, {**p, "bedingung": "mit_grund"}, termin)) == 1
    assert len(ge.regel_extrem(m, cfg, {**p, "bedingung": "ohne_grund"}, termin)) == 0
    assert len(ge.regel_extrem(m, cfg, {**p, "bedingung": "mit_grund"}, alt)) == 0
    assert len(ge.regel_extrem(m, cfg, {**p, "bedingung": "ohne_grund"}, alt)) == 1
    with pytest.raises(SystemExit):
        ge.regel_extrem(m, cfg, {**p, "bedingung": "mond"}, termin)


def test_log_kurs_nimmt_nur_fertige_und_frische_kerzen():
    m = _markt(20)
    m.c[:] = np.arange(1, 21, dtype=float)
    zeit = np.array(["2026-01-05T00:04", "2026-01-05T00:05", "2026-01-05T00:12", "2026-01-05T09:00"], "datetime64[ns]")
    w = ge.log_kurs(m, zeit, 120)
    assert np.isnan(w[0]) and np.isnan(w[3])
    assert np.exp(w[1]) == pytest.approx(1.0) and np.exp(w[2]) == pytest.approx(2.0)
