"""Tests für suche/fenster_sperre.py (suche/VORAB_fenster_sperre.yaml). Nur erfundene Trades, kein echtes Ergebnis."""
import pandas as pd

from suche import fenster_sperre as fs


def _t(zeilen):
    """zeilen: (bot, ein, aus, r)"""
    t = pd.DataFrame([(b, "GOLD", e, a, r) for b, e, a, r in zeilen], columns=["bot", "markt", "ein", "aus", "r"])
    t["ein"] = pd.to_datetime(t["ein"])
    t["aus"] = pd.to_datetime(t["aus"])
    return t.sort_values(["bot", "ein", "aus"], kind="mergesort").reset_index(drop=True)


def _reihe(bot, rs, start="2026-01-01"):
    tag = pd.Timestamp(start)
    return [(bot, tag + pd.Timedelta(days=i, hours=10), tag + pd.Timedelta(days=i, hours=11), r)
            for i, r in enumerate(rs)]


def test_regeldatei_versiegelt():
    cfg = fs.check_vorab()
    assert set(cfg["varianten"]) == set(fs.VARIANTEN)
    assert cfg["urteil"]["zeitraum"] == ["2024-11-01", "2026-10-31"]
    assert "20261218" in cfg["urteil"]["streich_vergleich"] and "2.000" in cfg["urteil"]["streich_vergleich"]
    assert "0,2249" in cfg["urteil"]["holm"] and "0,0205" in cfg["urteil"]["holm"] and "0,3368" in cfg["urteil"]["holm"]


def test_summe_fenster_mit_anfang_und_schatten():
    # 3er-Fenster zum Prüfen der Logik: Trades 1-3 frei (Fenster nicht voll), Trade 4 sieht -1,-1,+1 = -1: gesperrt.
    t = _t(_reihe("a", [-1, -1, 1, 5, 1, -1]))
    m = fs.sperre_fenster(t, 3, "summe", 0)
    # Trade 5 sieht -1,+1,+5 (gesperrter Trade 4 zählt im Schatten): frei. Trade 6 sieht +1,+5,+1: frei.
    assert list(m) == [False, False, False, True, False, False]


def test_summe_genau_null_wird_gesperrt():
    t = _t(_reihe("a", [0.1, 0.2, -0.3, 1.0]))
    assert list(fs.sperre_fenster(t, 3, "summe", 0)) == [False, False, False, True]


def test_plus_zaehlt_gewinner_nicht_summe():
    # 4er-Fenster, Grenze 3 Gewinner: +0,1 +0,1 +0,1 -5 hat 3 Gewinner (frei), obwohl die Summe tief im Minus ist.
    t = _t(_reihe("a", [0.1, 0.1, 0.1, -5, 1, 1]))
    m = fs.sperre_fenster(t, 4, "plus", 3)
    # Trade 5 sieht 0.1,0.1,0.1,-5: 3 Gewinner, frei. Trade 6 sieht 0.1,0.1,-5,1: 3 Gewinner, frei.
    assert list(m) == [False, False, False, False, False, False]
    m2 = fs.sperre_fenster(_t(_reihe("a", [0.1, -1, 0.1, -5, 1, 1])), 4, "plus", 3)
    assert list(m2) == [False, False, False, False, True, True]


def test_nur_geschlossene_trades_und_nur_derselbe_bot():
    t = _t([("a", "2026-01-01 10:00", "2026-01-01 11:00", -1.0),
            ("a", "2026-01-02 09:00", "2026-01-02 12:00", 3.0),    # noch offen, wenn der nächste einsteigt
            ("a", "2026-01-02 10:00", "2026-01-02 11:00", 1.0),    # Fenster 1: sieht nur -1: gesperrt
            ("a", "2026-01-02 12:00", "2026-01-02 13:00", 1.0),    # Ausstieg 12:00 genau beim Einstieg: noch nicht bekannt
            ("b", "2026-01-03 10:00", "2026-01-03 11:00", 1.0)])   # anderer Bot, nichts geschlossen: frei
    m = dict(zip(zip(t["bot"], t["ein"].astype(str)), fs.sperre_fenster(t, 1, "summe", 0)))
    assert m[("a", "2026-01-02 10:00:00")]
    # Um 12:00 ist der Trade von 10:00 (+1, Ausstieg 11:00) der letzte bekannte, der von 09:00 endet erst um 12:00.
    assert not m[("a", "2026-01-02 12:00:00")]
    assert not m[("b", "2026-01-03 10:00:00")]


def test_holm_ueber_sieben():
    # Kleinstes p muss unter 0,05/7 liegen. 0,006 besteht, 0,0075 nicht.
    assert fs.holm7({"kiron_15_von_20": 1.0, "summe_20": 0.006, "summe_10": 0.5, "summe_40": 0.5})["summe_20"]
    assert not fs.holm7({"kiron_15_von_20": 1.0, "summe_20": 0.0075, "summe_10": 0.5, "summe_40": 0.5})["summe_20"]
    # Zweites p (0,0205 der Verlust-Sperre steht dazwischen) muss unter 0,05/6 liegen.
    h = fs.holm7({"kiron_15_von_20": 0.001, "summe_20": 0.008, "summe_10": 0.5, "summe_40": 0.5})
    assert h["kiron_15_von_20"] and h["summe_20"] and not h["summe_10"]


def test_varianten_wie_in_der_regeldatei():
    assert fs.VARIANTEN == {"kiron_15_von_20": (20, "plus", 15), "summe_20": (20, "summe", 0),
                            "summe_10": (10, "summe", 0), "summe_40": (40, "summe", 0)}
    assert fs.SAAT == 20261218 and fs.SAAT_PROBE == 20261219 and fs.LAEUFE == 2000
