"""Kirons vier Fragen als Ausstieg für Pine-K5 (suche/vier_fragen.py), nur auf erfundenen Kursen."""
import numpy as np
import pandas as pd
import pytest

from suche import pine5m_abfang4h as ab
from suche import vier_fragen as vf

VON, BIS = "2024-03-25", "2024-07-26"


@pytest.fixture(scope="module")
def lage():
    m = vf.Markt(vf.spec(), vf.welt(7, 160))
    return m, m.simuliere(VON, BIS, "ohne_kiron")


def test_nachzug_wie_versiegelt(lage):
    m, basis = lage
    assert len(basis) > 100
    for t in basis:
        opn, fav, adv, _ = m._profit(t["i0"], t["d"], t["sp"], t["entry"], t["r_dist"])
        h = ab.nachziehen(opn, fav, adv, ab.WARTEN_KERZEN, len(opn) - 1)
        assert h is None or (h[0] == t["kerzen"] and abs(h[1] - t["swap_r"] - t["r"]) < 1e-9)


def test_ohne_ausloeser_bleibt_alles_gleich(lage, monkeypatch):
    m, basis = lage
    monkeypatch.setitem(vf.Z, "genug_r", 1e9)
    assert vf.laufe(m, "f1_termin", basis) == basis
    assert [(x["i0"], x["ie"], x["r"]) for x in vf.laufe(m, "f1_termin", kand=m.kandidaten(VON, BIS))] == [
        (x["i0"], x["ie"], x["r"]) for x in basis]


@pytest.mark.parametrize("n", vf.VAR)
def test_nur_gewinner_nie_spaeter_und_nur_am_blick(lage, n):
    m, basis = lage
    neu = vf.laufe(m, n, basis)
    weg = [(a, b) for a, b in zip(neu, basis) if a["grund"] == "vier_fragen"]
    assert weg
    for a, b in weg:
        assert a["ie"] <= b["ie"] and m.blick[a["ie"] - 1] and m.stand(a["ie"] - 1, a) > 0
        assert a["r"] == pytest.approx(m.wert(a["d"], a["entry"], a["r_dist"], a["sp"], m.o[a["ie"]]) - a["swap_r"])
    assert all(a == b for a, b in zip(neu, basis) if a["grund"] != "vier_fragen")


def test_kein_blick_nach_vorn(lage):
    m, basis = lage
    schnitt = int(m.n * 0.6)
    m2 = vf.Markt(vf.spec(), m.df.iloc[:schnitt])
    b2 = [t for t in basis if t["ie"] < schnitt - 400]
    for n in vf.VAR:
        x1, x2 = vf.laufe(m, n, basis)[:len(b2)], vf.laufe(m2, n, m2.simuliere(VON, BIS, "ohne_kiron"))[:len(b2)]
        assert [(a["ie"], a["r"]) for a in x1] == [(a["ie"], a["r"]) for a in x2]


def test_fragen():
    a = {"genug": True, "news": True, "richtung": False, "sicher": True}
    assert vf.raus("f1_termin", a) and not vf.raus("f2_schub_vorbei", a) and vf.raus("f3_vier_fragen", a)
    assert not vf.raus("f3_vier_fragen", {**a, "sicher": False})
    assert not any(vf.raus(n, {"genug": False}) for n in vf.VAR)


def test_uhr_und_termine():
    idx = pd.DatetimeIndex(["2026-07-08 19:00", "2026-01-28 19:00"])           # Dateizeit, 14 Uhr New York
    assert list(vf.echtes_utc(idx)) == [pd.Timestamp("2026-07-08 18:00"), pd.Timestamp("2026-01-28 19:00")]
    ev = vf.alle_termine()
    assert np.datetime64("2026-07-08T18:00") in ev and np.datetime64("2026-01-28T19:00") in ev


def test_news_fenster():
    t = pd.date_range("2024-01-02", "2024-01-06", freq="5min", inclusive="left")
    k = np.full(len(t), 2000.0)
    m = vf.Markt(vf.spec(), pd.DataFrame({"open": k, "high": k, "low": k, "close": k}, index=t.rename("utc")))
    n = pd.Series(m.news, index=t + pd.Timedelta(minutes=5))
    # Fed-Protokoll 03.01.2024 19:00 UTC, Arbeitsmarkt 05.01. 13:30 UTC, Freitag ab 14 Uhr Berlin
    assert not n["2024-01-03 10:55"] and n["2024-01-03 11:00"] and n["2024-01-03 18:55"] and not n["2024-01-03 19:00"]
    assert n["2024-01-05 05:30"] and not n["2024-01-05 05:25"] and n["2024-01-05 15:00"]
