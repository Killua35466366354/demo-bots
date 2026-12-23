"""Aussteige-Buch (suche/aussteige_buch.py), nur mit erfundenen Kursen und Trades."""
import json

import numpy as np
import pandas as pd
import pytest

from suche import aussteige_buch as ab

T0 = pd.Timestamp("2027-01-11 07:00")                      # Montag, 8 Uhr Berlin


def kurse(punkte, tage=2):
    """Gold in geraden Stücken, punkte = {Stunde ab T0: Kurs}."""
    t = pd.date_range(T0 - pd.Timedelta(hours=30), T0 + pd.Timedelta(days=tage), freq="5min")
    h = np.asarray((t - T0) / pd.Timedelta(hours=1))
    c = np.interp(h, list(punkte), list(punkte.values()))
    return pd.DataFrame({"open": np.r_[c[0], c[:-1]], "high": np.maximum(np.r_[c[0], c[:-1]], c),
                         "low": np.minimum(np.r_[c[0], c[:-1]], c), "close": c}, index=t.rename("utc"))


def trade(ein=0.2, aus=9.0, r=1.0, d=-1, entry=4000.0, nr="a", **mehr):
    z = lambda s: (T0 + pd.Timedelta(hours=s)).strftime("%Y-%m-%dT%H:%M:%S")
    return {"dealId": nr, "richtung": d, "entry": entry, "dist": 10.0, "opened_utc": z(ein), "closed_utc": z(aus), "r": r,
            "pnl_eur": 5 * r, "quelle": "SL", **mehr}


FALL = {0: 4000, 1: 4000, 3: 3970, 6: 3960, 9: 3990, 24: 4000}  # fällt drei Stunden, dreht dann
SPAET = T0 + pd.Timedelta(days=1)


def test_blicke_nur_ab_genug_und_im_takt():
    g = kurse(FALL)
    tr, grenze = ab.buch([trade()], [], g, SPAET)
    f, offen = ab.spiele(tr, g, grenze, {})
    assert f == [] and offen["zeit"] == "2027-01-11T10:00"      # letzte fertige Kerze ist die von 9:55
    assert offen["summe_r"] == pytest.approx((4000 - 3971.25 - 0.5) / 10, abs=0.01) and offen["sicher"]


def test_raus_braucht_zwei_gruende_und_bucht_die_naechste_kerze():
    g = kurse(FALL)
    for richtung, news, raus in (("weiter", "bleiben", False), ("dreht", "bleiben", True), ("weiter", "raus", True)):
        tr, grenze = ab.buch([trade()], [], g, SPAET)
        f, _ = ab.spiele(tr, g, grenze, {"2027-01-11T10:00": {"richtung": richtung, "news": news}})
        assert f[0]["raus"] is raus
        soll = ab.wert(tr[0], float(g.loc["2027-01-11 10:00", "open"])) if raus else 1.0
        assert tr[0]["r_checker"] == pytest.approx(soll) and tr[0]["r_bot"] == tr[0]["r_kiron"] == 1.0


def test_verlierer_bleiben_beim_bot():
    g = kurse(FALL)
    tr, grenze = ab.buch([trade(), trade(nr="b", d=1, entry=3972.0, ein=2.9, r=-1.0)], [], g, SPAET)
    f, _ = ab.spiele(tr, g, grenze, {"2027-01-11T10:00": {"richtung": "dreht", "news": "raus"}})
    assert f[0]["raus"] and tr[0]["r_checker"] != 1.0 and tr[1]["r_checker"] == -1.0


def test_hand_ausstieg_rechnet_den_abfaenger_weiter():
    g = kurse(FALL)
    t = trade(aus=2.5, r=2.0)
    tr, _ = ab.buch([t], [t], g, SPAET)
    # bester Schlusskurs 3960 nach sechs Stunden, Stop 5 $ dahinter, Ausstieg bei 3965
    assert tr[0]["hand"] and tr[0]["r_kiron"] == 2.0
    assert tr[0]["r_bot"] == pytest.approx((4000 - 3965 - 0.5) / 10, abs=0.02)
    assert T0 + pd.Timedelta(hours=6) < tr[0]["ende"] < T0 + pd.Timedelta(hours=7)


def test_kein_blick_nach_vorn():
    g = kurse(FALL)
    spaeter = g.copy()
    spaeter.loc[spaeter.index >= pd.Timestamp("2027-01-11 10:00"), :] = 5000.0
    a, b = (ab.spiele(ab.buch([trade()], [], k, SPAET)[0], k, SPAET, {})[1] for k in (g, spaeter))
    assert a == b


def test_alte_kerzen_bleiben():
    g = kurse(FALL)
    neu = g.iloc[-10:] + 100
    assert ab.verbinde(g.iloc[:-5], neu).loc[g.index[-6], "close"] == g["close"].iloc[-6]
    assert ab.verbinde(g.iloc[:-5], neu).loc[g.index[-1], "close"] == g["close"].iloc[-1] + 100


def test_wochenende_und_nacht_ohne_blick():
    g = kurse({0: 4000, 200: 4000}, tage=8)
    b = ab.blicke(g, T0 + pd.Timedelta(days=8)).tz_localize("UTC").tz_convert("Europe/Berlin")
    assert set(b.hour) == set(range(8, 23)) and set(b.weekday) == {0, 1, 2, 3, 4}


def test_weltblatt_nur_aus_der_vergangenheit(tmp_path):
    for n in ab.SYMBOLE:
        kurse(FALL).to_csv(tmp_path / f"kurse_{n}.csv")
    w = tmp_path / "w"
    w.mkdir()
    for tag, zeit in (("2027-01-11-morgen", "07:20"), ("2027-01-11-abend", "17:20")):
        (w / f"{tag}.json").write_text(json.dumps({
            "zeit": f"2027-01-11T{zeit}:00+00:00", "teile": {"Gold": {"neu": [tag], "schwellen": []}},
            "termine": [{"utc": "2027-01-11T13:30+00:00", "land": "USD", "titel": "CPI"},
                        {"utc": "2027-01-13T13:30+00:00", "land": "USD", "titel": "PPI"}]}), encoding="utf-8")
    _, offen = ab.spiele(ab.buch([trade()], [], kurse(FALL), SPAET)[0], kurse(FALL), SPAET, {})
    x = ab.lagebild(offen, tmp_path, w)
    assert x["weltblatt"]["neu"] == ["2027-01-11-morgen"] and x["weltblatt"]["termine_24_std"] == ["in 3.5 Std. USD CPI"]
    assert len(x["gold_je_stunde"]) == 13 and x["gold_je_stunde"][-1] == pytest.approx(3971.25, abs=0.06)


def test_stand_nennt_vor_40_phasen_keine_wahrscheinlichkeit():
    g = kurse(FALL)
    tr, grenze = ab.buch([trade()], [], g, SPAET)
    f, _ = ab.spiele(tr, g, grenze, {"2027-01-11T10:00": {"richtung": "dreht", "news": "raus"}})
    s = ab.stand(tr, f)
    assert s["phasen"] == 1 and s["bot"] == {"r": 1.0, "euro": 5.0} and s["checker"]["r"] > 1 and not any(k.startswith("p_") for k in s)
