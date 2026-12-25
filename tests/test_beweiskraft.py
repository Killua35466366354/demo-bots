"""Rechenhilfen in suche/beweiskraft.py. Alle Zahlen sind erfunden, kein Kurs und kein Konto."""
import math

import numpy as np
import pytest
import yaml

from suche import beweiskraft as bk

GLUECK = yaml.safe_load(open("suche/VORAB_gluecksrechnung.yaml", encoding="utf-8"))["gluecksrechnung"]


def _zufalls_p(saat, n):
    return {f"v{i}": float(p) for i, p in enumerate(np.random.default_rng(saat).beta(0.4, 3, n))}


def test_holm_wie_die_alten_funktionen():
    from suche import cyber_8k, fenster_sperre, schatten, sicherheitsgurt, verlust_sperre, wechsler
    for saat in range(200):
        ps = _zufalls_p(saat, 1 + saat % 9)
        neu = bk.holm(ps)
        ok = {k for k, v in neu.items() if v["bestanden"]}
        assert ok == {k for k, v in verlust_sperre.holm(ps).items() if v} == {k for k, v in wechsler.holm(ps).items() if v}
        assert ok == schatten.holm(ps, 0.05)
        assert ok == sicherheitsgurt.holm(ps, 0.05, len(ps))
        assert {k: v["p_holm"] for k, v in neu.items()} == pytest.approx(cyber_8k.holm(ps))
        fest = bk.holm(ps, anzahl=len(ps) + 4)
        assert {k for k, v in fest.items() if v["bestanden"]} == sicherheitsgurt.holm(ps, 0.05, len(ps) + 4)
        alt = bk.holm(ps, alte=fenster_sperre.VERLUST_P)
        assert {k: v["bestanden"] for k, v in alt.items()} == fenster_sperre.holm7(ps)


def test_holm_grenzen_und_falsche_eingaben():
    a = bk.holm({"a": 0.01, "b": 0.03, "c": 0.02})
    assert [round(a[k]["grenze"], 4) for k in "acb"] == [0.0167, 0.025, 0.05]
    assert all(v["bestanden"] for v in a.values())
    b = bk.holm({"a": 0.02, "b": 0.001}, alte={"x": 0.03})
    assert b["b"]["bestanden"] and b["a"]["bestanden"] and set(b) == {"a", "b"}
    assert not bk.holm({"a": 0.03, "b": 0.04})["b"]["bestanden"]      # die kleinste scheitert, dann scheitern alle
    for falsch in ({"ps": {"a": 0.1}, "alte": {"a": 0.2}}, {"ps": {"a": 0.1, "b": 0.2}, "anzahl": 1}, {"ps": {"a": 1.2}},
                   {"ps": {"a": float("nan")}}):
        with pytest.raises(ValueError):
            bk.holm(**falsch)


def test_romano_wolf_haelt_die_fehlerrate_und_ist_bei_aehnlichen_fassungen_schaerfer():
    rng = np.random.default_rng(1)
    namen, falsch, rw_ok, holm_ok, welten = list("abcdefgh"), 0, 0, 0, 300

    def ziehen(n):                                     # acht fast gleiche Fassungen
        return 0.95 * rng.normal(size=(n, 1)) + math.sqrt(1 - 0.95 ** 2) * rng.normal(size=(n, 8))
    zufall = ziehen(2000)
    for _ in range(welten):
        null = dict(zip(namen, ziehen(1)[0]))
        falsch += min(bk.romano_wolf(null, zufall, namen).values()) <= 0.05
        mit = {k: v + 2.3 for k, v in null.items()}
        rw_ok += bk.romano_wolf(mit, zufall, namen)["a"] <= 0.05
        einzeln = {k: float((1 + (zufall[:, i] >= mit[k]).sum()) / 2001) for i, k in enumerate(namen)}
        holm_ok += bk.holm(einzeln)["a"]["bestanden"]
    assert falsch / welten <= 0.09
    assert rw_ok > holm_ok


def test_romano_wolf_mit_einer_fassung_ist_der_einfache_p_wert():
    z = np.random.default_rng(2).normal(size=(999, 1))
    assert bk.romano_wolf({"a": 1.5}, z, ["a"])["a"] == pytest.approx((1 + (z[:, 0] >= 1.5).sum()) / 1000)
    p = bk.romano_wolf({"a": 3.0, "b": 0.0}, np.random.default_rng(3).normal(size=(999, 2)), ["a", "b"])
    assert p["a"] < 0.05 < p["b"]
    with pytest.raises(ValueError):
        bk.romano_wolf({"a": 1.0, "b": 1.0}, z, ["a", "b"])


def test_deflated_sharpe_trifft_das_beispiel_aus_dem_aufsatz():
    # Bailey und López de Prado 2014: Sharpe 2,5 im Jahr, 1.250 Tage, Schiefe -3, Wölbung 10, 100 Versuche, Varianz 0,5
    d = bk._dsr(2.5 / math.sqrt(250), 1250, -3, 10, 100, math.sqrt(0.5 / 250))
    assert d["bestes_ohne_vorteil"] == pytest.approx(0.1132, abs=1e-4)
    assert d["sicherheit"] == pytest.approx(0.9004, abs=2e-4)
    r = np.random.default_rng(4).normal(0.2, 1.5, 500)
    wenige, viele = bk.deflated_sharpe(r, 1, 0.05), bk.deflated_sharpe(r, 1000, 0.05)
    assert wenige["bestes_ohne_vorteil"] == 0 and wenige["sicherheit"] > viele["sicherheit"]


def test_noetige_trades_und_trennschaerfe_passen_zusammen():
    n = bk.noetige_trades()
    assert n == 619 and bk.trennschaerfe(n) == pytest.approx(0.8, abs=0.001)
    assert bk.noetige_trades(fassungen=9) > n and bk.trennschaerfe(100) < 0.3
    rng = np.random.default_rng(5)                      # Gegenprobe mit gezogenen Trades
    x = rng.normal(0.15, 1.5, size=(4000, 300))
    t = x.mean(axis=1) / (1.5 / math.sqrt(300))
    assert (t > 1.645).mean() == pytest.approx(bk.trennschaerfe(300), abs=0.03)


def test_chance_ohne_vorteil_ist_genau_die_gluecks_rechnung():
    from suche import vergleich as vg
    w = [2.0, -1.0, -1.0, 1.5, -0.4] * 24
    for huerde in (1.2, 1.3):
        assert bk.chance(w, huerde, GLUECK, vorteil=0.0) == vg.glueck(w, huerde, GLUECK)["chance"]
    pool = [1.0, -1.0] * 60
    assert bk.chance([2.0, -1.0] * 10, 1.3, GLUECK, pool, 0.0) == vg.glueck([2.0, -1.0] * 10, 1.3, GLUECK, pool)["chance"]
    assert bk.chance([2.0] * 5, 1.3, GLUECK) is None


def test_chance_steigt_mit_vorteil_und_mit_mehr_trades():
    w = [2.0, -1.0, -1.0, 1.5, -0.4] * 24
    ohne, klein, gross = (bk.chance(w, 1.2, GLUECK, vorteil=v) for v in (0.0, 0.15, 0.4))
    assert ohne < klein < gross
    assert bk.chance(w, 1.2, GLUECK, vorteil=0.0, trades=400) < ohne
    b = bk.beleg(ohne, klein)
    assert b["mal"] > 1 and 0.1 < b["echt"] < 1
    assert bk.beleg(0.0, 0.5) == {"mal": None, "echt": 1.0}


def test_chance_haengt_nicht_an_der_groesse_eines_r():
    w = [2.0, -1.0, -1.0, 1.5, -0.4] * 24
    a, b = bk.chance(w, 1.2, GLUECK), bk.chance([x * 0.2 for x in w], 1.2, GLUECK)      # weiter Stop, kleine R-Werte
    assert abs(a - b) < 0.02                                                            # nur die Rundung der Summe
    assert bk.chance([x * 0.2 for x in w], 1.2, GLUECK, vorteil=0.15) > 0.95             # fest 0,15 R wäre dort riesig


def test_marke_ordnet_alte_tests_ein():
    assert bk.marke(100, 0.80) == "klar schlecht" and bk.marke(100, 0.85) == "zu wenig Daten"
    assert bk.marke(1000, 1.12) == "klar schlecht" and bk.marke(945, 1.21) == "genug Daten, andere Hürde"
    assert bk.marke(None, 1.3) == bk.marke(50, None) == "nicht einzuordnen"


def test_ein_blick_ist_genau_chance_und_viele_blicke_finden_mehr_glueck():
    w = [2.0, -1.0, -1.0, 1.5, -1.0, 0.3] * 30
    for vorteil in (0.0, None):
        ein = bk.chance_beim_nachsehen(w, 1.3, GLUECK, [180], vorteil)
        assert ein == {"einmal": bk.chance(w, 1.3, GLUECK, vorteil=vorteil), "jedes_mal": ein["einmal"]}
    fest = bk.chance_beim_nachsehen(w, 1.3, GLUECK, [100, 200, 400], 0.0)
    oft = bk.chance_beim_nachsehen(w, 1.3, GLUECK, range(100, 401), 0.0)
    assert oft["jedes_mal"] <= fest["jedes_mal"] < fest["einmal"] < oft["einmal"]
    with pytest.raises(ValueError):
        bk.chance_beim_nachsehen(w, 1.3, GLUECK, [])


# ---------------------------------------------------------------- ganze Handelstage (VK-28)

def test_ziehe_tage_zieht_nur_ganze_tage_in_ihrer_reihenfolge():
    w, tage = [1.0, 10.0, 2.0, 3.0, 20.0], ["a", "b", "a", "a", "b"]          # Tag a: 1, 2, 3 und Tag b: 10, 20
    x = bk.ziehe_tage(np.array(w), tage, 400, 7, np.random.default_rng(1))
    assert x.shape == (400, 7)
    kette = x.ravel().tolist()
    danach = {1.0: {2.0}, 2.0: {3.0}, 10.0: {20.0}, 3.0: {1.0, 10.0}, 20.0: {1.0, 10.0}}
    assert all(b in danach[a] for a, b in zip(kette, kette[1:]))
    assert 0.45 < kette.count(1.0) / (kette.count(1.0) + kette.count(10.0)) < 0.55    # jeder Tag gleich oft, nicht jeder Trade
    with pytest.raises(ValueError):
        bk.ziehe_tage(np.array(w), tage[:3], 10, 5, np.random.default_rng(1))


def test_ganze_tage_machen_glueck_haeufiger_wenn_trades_eines_tages_zusammenhaengen():
    rng = np.random.default_rng(3)
    zusammen = np.repeat(rng.choice([1.5, -1.0], 60, p=[0.4, 0.6]), 4).tolist()       # vier gleiche Trades je Tag
    tage = np.repeat(np.arange(60), 4).tolist()
    einzeln, block = bk.chance(zusammen, 1.3, GLUECK, vorteil=0.0), bk.chance(zusammen, 1.3, GLUECK, vorteil=0.0, tage=tage)
    assert block > einzeln + 0.05
    # Ein Trade je Tag: ganze Tage und einzelne Trades sind dasselbe, bis auf die Ziehung
    allein = bk.chance(zusammen, 1.3, GLUECK, vorteil=0.0, tage=list(range(240)))
    assert allein == pytest.approx(einzeln, abs=0.015)
    ein = bk.chance_beim_nachsehen(zusammen, 1.3, GLUECK, [240], 0.0, tage)
    assert ein["einmal"] == pytest.approx(block, abs=0.002)
    # Zu wenige eigene Werte: Pool, einzeln gezogen, die Tage zählen nicht
    wenig = [2.0, -1.0] * 10
    assert bk.chance(wenig, 1.3, GLUECK, zusammen, 0.0, tage=[1] * 20) == bk.chance(wenig, 1.3, GLUECK, zusammen, 0.0)


def test_p_geeicht_haelt_die_grenze_wo_das_vorzeichen_zu_freundlich_ist():
    """Welten ohne Vorteil mit vielen kleinen Gewinnen und seltenen großen Verlusten: Der Vergleich mit zufälligem Vorzeichen
    meldet weit öfter p bis 1 %, als er darf, der geeichte hält sich daran."""
    from suche import schatten
    rng = np.random.default_rng(5)
    alte = np.where(rng.random(1500) < 0.03, -9.0, 0.28)
    alte, tage = alte - alte.mean(), np.arange(1500).tolist()
    vorzeichen = geeicht = 0
    for i in range(150):
        r = rng.choice(alte, 100)
        vorzeichen += schatten.p_vorzeichen(r, 1000, i) <= 0.01
        geeicht += bk.p_geeicht(float(r.sum()), 100, alte, tage, 1000, i) <= 0.01
    assert vorzeichen > 10 and geeicht <= 5                                   # erwartet 1,5 von 150
    assert bk.p_geeicht(1.0, 0, alte, tage, 100, 1) == 1.0 and bk.p_geeicht(1.0, 100, [], [], 100, 1) == 1.0


def test_kosten_zahl_sagt_was_eine_regel_ohne_vorteil_verliert():
    """Eine Regel ohne Vorteil vor Kosten endet im Jahr im Mittel so viele Jahres-Schwankungen im Minus, wie die Zahl sagt."""
    rng, ziel, kosten, n = np.random.default_rng(3), 2.0, 0.05, 400
    jahre = np.where(rng.random((4000, n)) < 1 / (1 + ziel), ziel, -1.0).sum(axis=1) - kosten * n
    zahl = bk.kosten_zahl(kosten, n, ziel_r=ziel)
    assert zahl == pytest.approx(0.05 / 2 ** 0.5 * 20)
    assert -jahre.mean() / jahre.std() == pytest.approx(zahl, abs=0.05)
    assert bk.kosten_zahl(0.1, 1000) > bk.KOSTEN_GRENZE > bk.kosten_zahl(0.005, 54, streuung=0.47)      # Scalper, Gold 4 Std.
    assert bk.kosten_zahl(0.0, 500) == 0.0
    for falsch in ({"kosten_r": -0.1, "trades_je_jahr": 10}, {"kosten_r": 0.1, "trades_je_jahr": 10, "ziel_r": 0},
                   {"kosten_r": 0.1, "trades_je_jahr": 10, "streuung": 0}):
        with pytest.raises(ValueError):
            bk.kosten_zahl(**falsch)


# ---------------------------------------------------------------- Zufallsvergleich mit gleichem Wochentag

def erfundener_markt(rng, montag_plus=0.0, wochen=145):
    """Werktage ohne ein paar Feiertage. Jeder Tag hat ein zufälliges Ergebnis, montags um montag_plus besser."""
    tage = np.busday_offset("2024-01-01", np.arange(wochen * 5))
    tage = np.delete(tage, rng.choice(len(tage), 25, replace=False))
    montags = np.is_busday(tage, weekmask="Mon")
    return tage, montags, rng.normal(0, 1, len(tage)) + montag_plus * montags


def mit_werten(werte, platz):
    return lambda wahl, k: werte[(platz[wahl] + k) % len(werte)].sum()


def test_wochen_verschiebung_trifft_immer_denselben_wochentag():
    tage, _, _ = erfundener_markt(np.random.default_rng(1))
    platz = np.arange(3, len(tage), 7)
    wochentag = np.array([t.astype(object).weekday() for t in tage])
    gesehen = []

    def summe(wahl, k):
        ziel = (platz[wahl] + k) % len(tage)
        assert (wochentag[ziel] == wochentag[platz[wahl]]).all()
        wochen = (tage[ziel].astype(np.int64) - tage[platz[wahl]].astype(np.int64)) // 7
        assert len(set(wochen % 145)) == 1                                    # alle gleich weit, im Kreis über 145 Wochen
        gesehen.append((int(wochen[0] % 145), int(wahl.sum())))
        return float(wahl.sum())
    summen, anzahl = bk.wochen_summen(tage, tage[platz], summe)
    assert len(summen) == 144 and (summen == anzahl).all()                    # kein Trade doppelt, keiner still verloren
    assert {w for w, _ in gesehen} == set(range(1, 145))
    assert anzahl.max() <= len(platz) and anzahl.mean() == pytest.approx(len(platz) * (1 - 25 / 725), rel=0.02)


def test_wer_nur_gern_montags_kauft_besteht_nicht_oefter_als_glueck():
    """Der Markt steigt montags. Die Regel kauft an zufälligen Montagen, sie kann also nichts. Der übliche Vergleich hält sie
    fast immer für gut, der mit gleichem Wochentag nur in rund 5 von 100 Fällen."""
    rng, streng, ueblich, n = np.random.default_rng(11), 0, 0, 400
    for _ in range(n):
        tage, montags, werte = erfundener_markt(rng, montag_plus=0.5)
        platz = np.sort(rng.choice(np.flatnonzero(montags), 60, replace=False))
        echt = werte[platz].sum()
        streng += bk.p_gleicher_wochentag(echt, 60, *bk.wochen_summen(tage, tage[platz], mit_werten(werte, platz)))["p"] <= 0.05
        zufall = np.array([werte[(platz + k) % len(tage)].sum() for k in range(1, len(tage))])
        ueblich += (1 + (zufall >= echt).sum()) / len(tage) <= 0.05
    assert 0.02 * n <= streng <= 0.085 * n
    assert ueblich > 0.6 * n


def test_eine_regel_mit_echtem_vorteil_besteht():
    rng, bestanden = np.random.default_rng(12), 0
    for _ in range(60):
        tage, montags, werte = erfundener_markt(rng, montag_plus=0.5)
        platz = np.sort(rng.choice(np.flatnonzero(montags), 60, replace=False))
        werte[platz] += 0.6                                                   # sie findet die guten Montage
        e = bk.p_gleicher_wochentag(werte[platz].sum(), 60, *bk.wochen_summen(tage, tage[platz], mit_werten(werte, platz)))
        bestanden += e["p"] <= 0.05
    assert bestanden >= 48


def test_wochen_vergleich_weist_falsche_eingaben_ab():
    tage, _, werte = erfundener_markt(np.random.default_rng(1))
    with pytest.raises(ValueError):
        bk.wochen_summen(tage, [np.datetime64("2024-01-06")], mit_werten(werte, np.array([0])))   # ein Samstag
    with pytest.raises(ValueError):
        bk.wochen_summen(tage[::-1], tage[:3], mit_werten(werte, np.arange(3)))
    with pytest.raises(ValueError):
        bk.p_gleicher_wochentag(1.0, 0, np.ones(50), np.ones(50))
    with pytest.raises(ValueError):
        bk.p_gleicher_wochentag(1.0, 5, np.ones(10), np.ones(10))


def test_streng_gelesen_zaehlt_den_beruehrten_stop_als_verlust():
    # Kauf bei 100, Stop 99: berührt und Gewinn gebucht, nicht berührt, berührt und schon als Verlust gebucht. Dann ein Verkauf.
    aus = bk.streng_gelesen([3.0, 3.0, -1.2, 2.0], [103, 103, 101, 101.5], [98.5, 99.5, 98, 97], [99, 99, 99, 101], [1, 1, 1, -1])
    assert aus.tolist() == [-1.0, 3.0, -1.2, -1.0]
    for falsch in (([], [], [], [], []), ([1], [2], [float("nan")], [1], [1]), ([1], [2], [1], [1], [0]), ([1, 2], [2], [1], [1], [1])):
        try:
            bk.streng_gelesen(*falsch)
        except ValueError:
            continue
        raise AssertionError(falsch)
