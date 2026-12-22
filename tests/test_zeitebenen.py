"""Tests für suche/zeitebenen.py (suche/VORAB_zeitebenen.yaml). Nur erfundene Kurse, kein echtes Ergebnis."""
import numpy as np
import pandas as pd
import pytest

from suche import chart_muster as cm
from suche import rueckblick as rb
from suche import zeitebenen as ze
from suche.runde1 import journal_lines, last_value, sha256_text

CFG = ze.lade_vorab(pruefen=False)
P = CFG["gemeinsam"]
KEINE = np.array([], dtype="datetime64[ns]")


def baue_markt(ordner, sym="XAUUSD", saat=1, tage=300, bis=None, spiegel=None, saegen=0.0):
    """Erfundener Zufallskurs in Fünf-Minuten-Kerzen, werktags von 18:00 bis 17:00 New York. bis schneidet hinten ab,
    spiegel rechnet jeden Kurs in spiegel minus Kurs um."""
    ny = pd.date_range("2024-01-01 18:00", periods=tage * 288, freq="5min")
    ny = ny[((ny + pd.Timedelta(hours=7)).weekday < 5) & (ny.hour != 17)]
    t = ny.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    ny, t = ny[~t.isna()], t[~t.isna()].tz_convert("UTC").tz_localize(None)
    rng = np.random.default_rng(saat)
    schritt = rng.normal(0.0, 1.0, len(t))
    c = 5000.0 + np.cumsum(schritt)
    o = np.r_[5000.0, c[:-1]]
    h, l = np.maximum(o, c) + rng.random(len(t)), np.minimum(o, c) - rng.random(len(t))
    if spiegel is not None:
        o, h, l, c = spiegel - o, spiegel - l, spiegel - h, spiegel - c
    tag = (ny + pd.Timedelta(hours=7)).normalize().values.astype("datetime64[D]")
    ok = np.ones(len(t), bool) if bis is None else t.values <= np.datetime64(bis)
    np.savez(ordner / f"{sym}.npz", t=t.values.astype("datetime64[ns]")[ok], o=o[ok], h=h[ok], l=l[ok], c=c[ok],
             sp=np.full(int(ok.sum()), 0.2), nymin=np.asarray(ny.hour * 60 + ny.minute, dtype=np.int32)[ok], tag=tag[ok],
             prof=np.full(96, 0.2))
    return rb.Markt(sym, ordner, CFG)


def alle_signale(m, name):
    return ze.regel(m, CFG, {**P, **CFG["regeln"][name]}, KEINE)


def kerzen(*reihe):
    """(Eröffnung, Hoch, Tief, Schluss) je Kerze, Spread 0,2."""
    o, h, l, c = (np.array(x, float) for x in zip(*reihe))
    return o, h, l, c, np.full(len(o), 0.2)


def trade(k, d, sd, zd, art, imax=99):
    return ze._trade_art(*k, 0, d, sd, zd, ze.AUSSTIEG[art], 3.0, imax, 1.0, 0.5)


# ---------------------------------------------------------------------------------------------------------------------
# Regeldatei

def test_regeldatei_versiegelt():
    assert last_value(journal_lines(), ze.KEY) == sha256_text(ze.VORAB.read_text(encoding="utf-8"))


def test_zwoelf_fassungen_und_vier_kontrollen():
    regeln = [CFG["regeln"][v["regel"]] for v in CFG["varianten"].values()]
    echte = [r for r in regeln if not r.get("kontrolle")]
    kontrollen = [r for r in regeln if r.get("kontrolle")]
    assert {(r["einstieg"], r["ausstieg"]) for r in echte} == \
        {(e, a) for e in ("ausbruch", "ruecklauf", "mitte", "fehlausbruch") for a in ("fest", "sichern", "abwarten")}
    assert len(echte) == CFG["huerden"]["holm_anzahl"] == 12 and all(r["mit_klein"] for r in echte)
    assert len(kontrollen) == 4 and all(not r["mit_klein"] and r["ausstieg"] == "fest" for r in kontrollen)
    assert all(v["maerkte"] == ["SPXUSD", "NSXUSD", "GRXEUR", "UKXGBP", "JPXJPY", "XAUUSD", "EURUSD", "GBPUSD", "USDJPY"]
               for v in CFG["varianten"].values())


def test_kontrolle_kann_nie_bestehen():
    gut = {"trades": 500, "gewinnfaktor": 2.0, "gewinnfaktor_robust": 1.9, "haelfte_1": {"gewinnfaktor": 2.0},
           "haelfte_2": {"gewinnfaktor": 2.0}, "jahr_2026": {"trades": 100, "gewinnfaktor": 2.0},
           "zufall": {"p": 0.0001, "z": 6.0, "geschlagen_pct": 100.0}}
    erg = {"ausbruch_fest": dict(gut), "ohne_ausbruch": dict(gut)}
    ze.urteile(erg, CFG)
    assert erg["ausbruch_fest"]["urteil"] == "bestanden" and erg["ohne_ausbruch"]["urteil"] == "Kontrolle"


# ---------------------------------------------------------------------------------------------------------------------
# Ausstiege

@pytest.mark.parametrize("d", [1, -1])
def test_fest_rechnet_wie_die_alte_maschine(d):
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(0, 0.3, 4000))
    o = np.r_[100.0, c[:-1]] + rng.normal(0, 0.05, 4000)
    h, l = np.maximum(o, c) + 0.2 * rng.random(4000), np.minimum(o, c) - 0.2 * rng.random(4000)
    sp = 0.05 + 0.05 * rng.random(4000)
    for i0 in range(0, 3900, 37):
        sd, zd = 0.5 + 2 * rng.random(), 0.5 + 3 * rng.random()
        alt = rb._trade(o, h, l, c, sp, i0, d, np.nan, sd, zd, i0 + 300, 1.5, 0.5)
        neu = ze._trade_art(o, h, l, c, sp, i0, d, sd, zd, 0, 3.0, i0 + 300, 1.5, 0.5)
        assert alt[0] == neu[0] and np.isclose(alt[1], neu[1]) and np.isclose(alt[2], neu[2])


def test_sichern_nimmt_die_haelfte_und_verliert_danach_nichts_mehr():
    k = kerzen((100, 100.5, 99.8, 100.4), (100.4, 102.1, 100.3, 101.8), (101.8, 101.9, 99.0, 99.2), (99.2, 99.3, 90, 90))
    ex, pnl, e, zustand = trade(k, 1, 2.0, 4.0, "sichern")
    assert e == pytest.approx(100.2) and ex == 2 and zustand == 1
    assert pnl == pytest.approx(0.5 * (102.0 - 100.2) + 0.5 * (0.0 - 0.1))        # Hälfte bei +2, Rest auf Einstand mit Rutschen
    assert trade(k, 1, 2.0, 4.0, "fest")[1] == pytest.approx(98.0 - 0.1 - 100.2)  # ohne Sichern voller Verlust


def test_sichern_nimmt_am_ziel_beide_haelften():
    k = kerzen((100, 100.5, 99.8, 100.4), (100.4, 102.1, 100.3, 101.8), (101.8, 104.5, 101.7, 104.2))
    ex, pnl, _, _ = trade(k, 1, 2.0, 4.0, "sichern")
    assert ex == 2 and pnl == pytest.approx(0.5 * 1.8 + 0.5 * 3.8)


def test_abwarten_kommt_auf_null_oder_verliert_das_dreifache():
    zurueck = kerzen((100, 100.5, 99.8, 100.4), (100.4, 100.4, 97.9, 98.0), (98, 99, 97, 98.5), (98.5, 100.6, 98.4, 100.5))
    ex, pnl, _, zustand = trade(zurueck, 1, 2.0, 4.0, "abwarten")
    assert ex == 3 and zustand == 1 and pnl == pytest.approx(0.0)
    assert trade(zurueck, 1, 2.0, 4.0, "fest")[1] == pytest.approx(-2.3)
    weiter = kerzen((100, 100.5, 99.8, 100.4), (100.4, 100.4, 97.9, 98.0), (98, 98.2, 93.9, 94.0))
    ex, pnl, _, _ = trade(weiter, 1, 2.0, 4.0, "abwarten")
    assert ex == 2 and pnl == pytest.approx(94.0 - 0.1 - 100.2)


def test_verkauf_misst_am_briefkurs():
    k = kerzen((100, 100.2, 99.5, 99.6), (99.6, 101.85, 99.5, 101.0), (101, 101, 95, 95))
    ex, pnl, e, _ = trade(k, -1, 2.0, 4.0, "fest")
    assert e == 100 and ex == 1 and pnl == pytest.approx(-(2.0 + 0.1))             # 101,85 plus Spread erreicht 102


# ---------------------------------------------------------------------------------------------------------------------
# Einstiege

NAMEN = [n for n, r in CFG["regeln"].items() if r["ausstieg"] == "fest"]


def test_kein_einstieg_kennt_die_zukunft(tmp_path):
    ganz = baue_markt(tmp_path, tage=700)
    voll = {n: alle_signale(ganz, n) for n in NAMEN}
    assert all(len(s) >= 5 for s in voll.values()), {n: len(s) for n, s in voll.items()}
    for schnitt in ("2024-05-14T13:35", "2024-07-03T09:10", "2025-04-17T15:55"):
        halb = baue_markt(tmp_path, tage=700, bis=schnitt)
        for n in NAMEN:
            grenze = halb.n - 2
            a = [(s["i0"], s["d"], round(s["sd"], 6), round(s["zd"], 6)) for s in voll[n] if s["i0"] <= grenze]
            b = [(s["i0"], s["d"], round(s["sd"], 6), round(s["zd"], 6)) for s in alle_signale(halb, n) if s["i0"] <= grenze]
            assert sorted(a) == sorted(b), (n, schnitt)


def test_kauf_und_verkauf_sind_spiegelbilder(tmp_path):
    a = baue_markt(tmp_path, tage=200)
    signale_a = {n: alle_signale(a, n) for n in NAMEN}
    b = baue_markt(tmp_path, tage=200, spiegel=10000.0)
    for n in NAMEN:
        x = sorted((s["i0"], s["d"], round(s["sd"], 4), round(s["zd"], 4)) for s in signale_a[n])
        y = sorted((s["i0"], -s["d"], round(s["sd"], 4), round(s["zd"], 4)) for s in alle_signale(b, n))
        assert x == y, n


def test_filter_macht_ausbrueche_nur_weniger_und_jeder_liegt_am_alten_hoch(tmp_path):
    m = baue_markt(tmp_path, tage=300)
    x = ze.lage(m, 1, P)
    mit = ze.treffer(m, 1, "ausbruch", True, P)
    ohne = ze.treffer(m, 1, "ausbruch", False, P)
    assert 0 < len(mit) <= len(ohne)
    for i, stop, ziel in mit:
        assert x["alt_hoch"][i] < m.c[i] <= x["alt_hoch"][i] + P["nah_atr"] * x["atr"][i]
        assert x["gross"][i] and x["klein"][i] and np.isnan(ziel)
        assert stop == pytest.approx(x["alt_hoch"][i] - P["stop_atr"] * x["atr"][i])


def test_mitte_kauft_in_der_mitte_und_zielt_auf_das_alte_hoch(tmp_path):
    m = baue_markt(tmp_path, tage=300)
    for d in (1, -1):
        x = ze.lage(m, d, P)
        for i, stop, ziel in ze.treffer(m, d, "mitte", True, P):
            teil = (x["C"][i] - x["alt_tief"][i]) / (x["alt_hoch"][i] - x["alt_tief"][i])
            assert 0.35 <= teil <= 0.65 and ziel == x["alt_hoch"][i] and stop < x["alt_tief"][i]


def test_fehlausbruch_war_erst_unter_dem_alten_tief(tmp_path):
    m = baue_markt(tmp_path, tage=300)
    x = ze.lage(m, 1, P)
    for i, stop, _ in ze.treffer(m, 1, "fehlausbruch", True, P):
        tiefst = x["L"][max(0, i - 288):i + 1].min()
        assert stop < tiefst + 1e-9 or stop < x["alt_tief"][i]
        assert m.c[i] > stop


def test_zickzack_jede_kerze_liefert_hoechstens_einen_wendepunkt():
    rng = np.random.default_rng(5)
    c = 100 + np.cumsum(rng.normal(0, 1, 5000))
    o = np.r_[100.0, c[:-1]]
    h, l = np.maximum(o, c) + rng.exponential(1.0, 5000), np.minimum(o, c) - rng.exponential(1.0, 5000)
    atr = np.r_[np.full(20, np.nan), np.full(4980, 2.0)]
    z = ze.zickzack(h, l, atr, 2.0)
    assert len(z["je"]) > 200
    assert (np.diff(z["je"]) > 0).all() and (z["jf"] >= z["je"]).all() and (np.diff(z["jf"]) >= 0).all()
    assert (z["typ"][1:] == -z["typ"][:-1]).all()
    for typ, je, pr in zip(z["typ"], z["je"], z["preis"]):
        assert pr == (h[je] if typ > 0 else l[je])
    # vom Extrem bis zum Feststehen kam kein höheres Hoch (tieferes Tief), und der Kurs lief mindestens zwei ATR zurück
    for typ, je, pr, jf in zip(z["typ"], z["je"], z["preis"], z["jf"]):
        if typ > 0:
            assert h[je:jf + 1].max() == pr and pr - l[je + 1:jf + 1].min() >= 4.0
        else:
            assert l[je:jf + 1].min() == pr and h[je + 1:jf + 1].max() - pr >= 4.0


def test_zickzack_eine_breite_kerze_ist_kein_hoch_und_tief_zugleich():
    h = np.array([10, 11, 12, 13, 12.5, 9.5, 9.0, 8.8, 9.2, 10.5, 11.5])
    l = np.array([9, 10, 11, 12, 6.0, 8.5, 8.0, 7.9, 8.4, 9.5, 10.5])
    z = ze.zickzack(h, l, np.full(len(h), 1.0), 2.0)
    assert list(zip(z["typ"], z["je"], z["preis"]))[:3] == [(-1, 0, 9.0), (1, 3, 13.0), (-1, 4, 6.0)]
    alt = cm.zickzack(h, l, np.full(len(h), 1.0), 2.0)
    assert (np.diff(alt["je"]) == 0).any()                # so rechnete die Chart-Muster-Runde


def test_kleine_ebene_nimmt_nur_fertige_kerzen(tmp_path):
    m = baue_markt(tmp_path, tage=30)
    _, c30 = ze.kleine_ebene(m, 30, 20, 5)
    minute = (m.t.astype("datetime64[m]").astype(np.int64)) % 30
    for i in range(400, 700):
        # Schluss der letzten Kerze, die auf :25 oder :55 beginnt, bis einschließlich i
        j = i
        while minute[j] != 25:
            j -= 1
        if m.t[i] - m.t[j] < np.timedelta64(30, "m"):
            assert c30[i] == m.c[j]


def test_ein_trade_gleichzeitig_und_zwilling_ohne_verschiebung_ist_echt(tmp_path):
    m = baue_markt(tmp_path, tage=300)
    for n in ("ausbruch_fest", "ausbruch_sichern", "ausbruch_abwarten"):
        tr = ze.echte_trades(m, alle_signale(m, n), CFG)
        assert (tr["ein_utc"].to_numpy()[1:] > tr["aus_utc"].to_numpy()[:-1]).all()
        tr = tr[(tr["g"] > 20) & (tr["g"] < len(m.gi) - 30)]
        a, b = 20, len(m.gi) - 30
        assert ze.zwillings_summen(m, tr, a, b, np.array([0]), CFG)[0] == pytest.approx(tr["R"].sum(), abs=1e-6)
