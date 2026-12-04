"""Tests für suche/wechsler.py (Komitee "Bots je nach Marktlage abwechseln"). Nur erfundene Daten."""
import numpy as np
import pandas as pd

from suche import wechsler as w


def test_holm_schrittweise():
    assert w.holm({"a": 0.01, "b": 0.016, "c": 0.024, "d": 0.05}) == {"a": True, "b": True, "c": True, "d": True}
    assert w.holm({"a": 0.01, "b": 0.06, "c": 0.001, "d": 0.001})["b"] is False
    assert w.holm({"a": 0.02, "b": 0.001, "c": 0.5, "d": 0.6}) == {"b": True, "a": False, "c": False, "d": False}


def test_streich_p_null_und_klar():
    r = np.r_[np.full(50, -1.0), np.full(50, 1.0)]
    weg = np.r_[np.ones(10, bool), np.zeros(90, bool)]          # nur Verlierer gestrichen
    assert w.streich_p(r, weg, laeufe=500)["p"] < 0.01
    assert w.streich_p(r, np.zeros(100, bool))["m"] == 0


def test_monats_p_alle_moeglichkeiten():
    liste = w.monate(*w.HAUPT)
    je = pd.Series(1.0, index=liste)
    je[liste[5]] = -10.0
    out = w.monats_p(je, [liste[5]])
    assert out["k"] == 1 and out["moeglichkeiten"] == 34 and abs(out["p"] - 1 / 34) < 1e-4


def test_schalter_monate_nimmt_vormonat():
    assert w.schalter_monate({"2025-03": 1, "2025-04": 0}, ["2025-04", "2025-05"]) == ["2025-04"]


def test_paar_findet_eingebaute_rueckkehr_und_nicht_ohne():
    mit = w.erfundenes_paar(7, True, jahre_n=1.5)
    tr = mit.handel(w.PAAR["gold_silber_tag"]["snap"], 60, 20, von="2024-01-01")
    assert len(tr) > 3 and (w.pf(tr.r) or 0) > 1.0
    assert set(tr.grund) <= {"ziel", "stop", "zeit", "datenende"}


def test_bewertung_huerden():
    ein = pd.date_range("2024-01-02", periods=120, freq="7D")
    df = pd.DataFrame({"ein": ein, "r": np.tile([1.0, -0.5], 60)})
    b = w.bewertung(df)
    assert b["haupt"]["trades"] == 120 - int((ein > pd.Timestamp(w.HAUPT[1])).sum())
    assert b["huerden"]["gewinnfaktor"]
