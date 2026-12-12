"""Tests für suche/unruhe_gold_vorwaerts.py (Unruhe-Sperre auf den Gold-Bots nach vorn gezählt,
suche/VORAB_unruhe_gold_vorwaerts.yaml). Nur erfundene Kurse und Trades, kein echtes Ergebnis, kein Netz."""
import numpy as np
import pandas as pd

from suche import unruhe_gold_vorwaerts as u


def test_regeldatei_versiegelt_und_passt_zum_programm():
    cfg = u.check_vorab()
    assert cfg["bots"] == list(u.BOTS)
    assert pd.Timestamp(cfg["start"].rstrip("Z")) == u.START
    assert "0,025" in cfg["urteil"]["eine_regel"] and "1,25" in cfg["sperre"]
    assert "30 gesperrte und 30 behaltene" in cfg["urteil"]["bestanden"]
    assert "10.000 Läufe, Saat 20261213" in cfg["messung"]["zufall"]
    assert len(cfg["daten"]["tages_tabelle_sha256"]) == 64
    assert u.ERSTER_BLICK["frueheste_rechnung"] in cfg["urteil"]["erster_blick"].replace("05.07.2027", "2027-07-05")


def test_handelstag_new_york():
    t = u.tag_ny(["2026-12-10 23:00", "2026-12-10 21:00", "2026-07-09 22:00", "2026-07-09 20:00"])
    assert [str(x.date()) for x in t] == ["2026-12-11", "2026-12-10", "2026-07-10", "2026-07-09"]


def _tage(n=320, start="2025-06-02", saat=1):
    rng = np.random.default_rng(saat)
    idx = pd.bdate_range(start, periods=n)
    c = 2000 + np.cumsum(rng.normal(0, 5, n))
    sp = rng.uniform(0.005, 0.02, n) * c
    return pd.DataFrame({"h": c + sp / 2, "l": c - sp / 2, "c": c}, index=idx)


def test_q_sieht_den_einstiegstag_und_spaeter_nicht():
    t = _tage()
    tag = t.index[300]
    q1 = u.q_reihe(u.spannen(t))
    t2 = t.copy()
    t2.loc[t2.index >= tag, "h"] *= 3.0
    q2 = u.q_reihe(u.spannen(t2))
    einstieg = [tag + pd.Timedelta(hours=14)]
    assert np.allclose(u.q_fuer(einstieg, q1), u.q_fuer(einstieg, q2))
    folgetag = [t.index[301] + pd.Timedelta(hours=14)]
    assert not np.allclose(u.q_fuer(folgetag, q1), u.q_fuer(folgetag, q2))


def test_kein_q_wenn_kurse_fehlen():
    t = _tage(n=200, start="2026-02-02")
    q = u.q_reihe(u.spannen(t))
    letzter = t.index[-1]
    assert not np.isnan(u.q_fuer([letzter + pd.Timedelta(days=3)], q)[0])
    assert np.isnan(u.q_fuer([letzter + pd.Timedelta(days=9)], q)[0])


def _fassung(kerzen, **anders):
    f = {"epic": "GOLD", "timeframe": "60min", "price": "bid", "columns": list(u.SPALTEN), "bars": kerzen}
    f.update(anders)
    return f


def test_stundenkerzen_letzte_zaehlt_nie_und_neueste_gewinnt():
    alt = _fassung([["2026-12-01 01:00:00", 1, 2, 0.5, 1.5], ["2026-12-01 02:00:00", 1, 9, 0.1, 1.0]])
    neu = _fassung([["2026-12-01 02:00:00", 1, 3, 0.9, 1.2], ["2026-12-01 03:00:00", 1, 4, 0.8, 1.1]])
    fremd = _fassung([["2026-12-01 01:00:00", 7, 7, 7, 7], ["x", 0, 0, 0, 0]], epic="OIL_BRENT")
    s = u.stundenkerzen([alt, neu, fremd])
    assert list(s.index.astype(str)) == ["2026-12-01 01:00:00", "2026-12-01 02:00:00"]
    assert s.loc["2026-12-01 02:00:00", "high"] == 3 and s.loc["2026-12-01 01:00:00", "high"] == 2


def test_tage_capital_braucht_12_stunden_und_erst_ab_wechsel():
    zeiten = list(pd.date_range("2026-12-01 00:00", periods=12, freq="h"))      # Handelstag 01.12., 12 Kerzen
    zeiten += list(pd.date_range("2026-12-02 00:00", periods=11, freq="h"))     # Handelstag 02.12., 11 Kerzen
    zeiten += list(pd.date_range("2026-10-28 00:00", periods=20, freq="h"))     # vor dem Wechsel
    df = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 1.0, "close": 1.5}, index=pd.DatetimeIndex(zeiten))
    t = u.tage_capital(df)
    assert [str(x.date()) for x in t.index] == ["2026-12-01"]


def test_hand_ausstieg():
    assert u.von_hand({"grund": "beim Broker (USER)"})
    assert u.von_hand({"teile": [{"grund": "stop"}, {"grund": "beim Broker (USER)"}]})
    assert u.von_hand({"grund": "von Hand geschlossen"})
    assert not u.von_hand({"grund": "einstand", "teile": [{"grund": "neue_box"}, {"grund": "ziel"}]})
    assert not u.von_hand({"grund": "beim Broker (SL)"})


def test_zaehlen_start_ende_offen_und_hand():
    tr = [
        {"opened_utc": "2026-12-12T23:59:00", "closed_utc": "2026-12-13T02:00:00", "r": 1.0},     # vor dem Start
        {"opened_utc": "2026-12-14T01:00:00", "closed_utc": "2026-12-14T02:00:00", "r": -1.0, "pnl_eur": -5},
        {"opened_utc": "2026-12-14T03:00:00", "r": None},                                          # offen
        {"opened_utc": "2026-12-14T04:00:00", "closed_utc": "2026-12-14T05:00:00", "r": 2.0,
         "grund": "beim Broker (USER)"},                                                           # von Hand
        {"opened_utc": "2027-07-01T00:00:00", "closed_utc": "2027-07-01T02:00:00", "r": 3.0},     # nach dem Fenster
    ]
    ts, weg = u.zaehlen(tr, pd.Timestamp(u.ERSTER_BLICK["bis"]))
    assert [t["r"] for t in ts] == [-1.0] and ts[0]["pnl_eur"] == -5.0
    assert weg == {"vor_start_oder_danach": 2, "offen_ohne_r": 1, "von_hand": 1}


def _t(tag, r, gesperrt, q=1.0):
    ts = pd.Timestamp(tag)
    return {"opened_utc": ts, "closed_utc": ts + pd.Timedelta(hours=2), "r": r, "pnl_eur": 5 * r,
            "gesperrt": gesperrt, "q": None if q is None else (1.5 if gesperrt else q)}


def test_zufall_trifft_die_groesse_der_sperre_genau():
    je_bot = {"gold-grossbox": [_t("2027-01-04", 1.0, i < 7) for i in range(20)],
              "gold-zonen": [_t("2027-01-05", 1.0, i < 3) for i in range(9)]}
    b = u.bewerte(je_bot, laeufe=500)
    assert b["S"] == 10.0 and b["S_zufall_mittel"] == 10.0 and b["p"] == 1.0
    assert (b["gesperrt"], b["behalten"]) == (10, 19)


def test_schlechte_gesperrte_trades_geben_kleines_p():
    rng = np.random.default_rng(3)
    gb = [_t("2027-01-04", float(rng.normal(-1.0 if i < 40 else 0.5, 0.5)), i < 40) for i in range(120)]
    gz = [_t("2027-01-05", float(rng.normal(-1.0 if i < 15 else 0.5, 0.5)), i < 15) for i in range(40)]
    b = u.bewerte({"gold-grossbox": gb, "gold-zonen": gz}, laeufe=2000)
    assert b["S"] < 0 and b["p"] < 0.01
    e = u.urteil(b)
    assert e["bestanden"] and e["zwilling_vorschlagen_fuer"] == ["gold-grossbox", "gold-zonen"]


def test_urteil_mindestzahl_kurse_und_zweiter_blick():
    basis = {"S": -5.0, "p": 0.01, "gesperrt": 40, "behalten": 60, "anteil_ohne_q": 0.0,
             "bots": {"gold-grossbox": {"m": -0.1}, "gold-zonen": {"m": 0.2}}}
    e = u.urteil(basis)
    assert e["bestanden"] and e["zwilling_vorschlagen_fuer"] == ["gold-grossbox"]
    assert u.urteil({**basis, "gesperrt": 29})["urteil"] == "zu wenig Trades"
    assert u.urteil({**basis, "anteil_ohne_q": 0.11})["urteil"] == "kein Urteil, Kurse fehlen"
    nein = u.urteil({**basis, "p": 0.15})
    assert not nein["bestanden"] and nein["weiter_zaehlen"]
    assert not u.urteil({**basis, "p": 0.25})["weiter_zaehlen"]
    assert not u.urteil({**basis, "S": 0.5})["bestanden"]


def test_auskunft_minus_monate_mit_und_ohne_sperre():
    ts = [_t("2027-01-04", -2.0, True), _t("2027-01-05", 1.0, False), _t("2027-02-03", -1.0, False),
          _t("2027-02-04", 3.0, True), _t("2027-03-01", 0.5, False, q=None)]
    z = u.bot_zahlen(ts)
    assert z["minus_monate_alle"] == 1 and z["minus_monate_behalten"] == 1
    assert z["monate_behalten"] == {"2027-01": 1.0, "2027-02": -1.0, "2027-03": 0.5}
    assert z["ohne_q"] == 1 and z["summe_gesperrt"] == 1.0 and z["euro_behalten"] == 2.5


def test_markieren_ohne_q_bleibt_behalten():
    t = _tage(n=200, start="2026-02-02")
    q = u.q_reihe(u.spannen(t))
    ts = [{"opened_utc": t.index[-1] + pd.Timedelta(days=20), "closed_utc": t.index[-1] + pd.Timedelta(days=20),
           "r": 1.0, "pnl_eur": 0.0}]
    m = u.markieren(ts, q)
    assert m[0]["q"] is None and m[0]["gesperrt"] is False
