"""Tests für suche/chart_muster.py (suche/VORAB_chart_muster.yaml). Nur erfundene Kerzen, kein echtes Ergebnis, kein torch."""
import numpy as np

from suche import chart_muster as cm
from suche.runde1 import journal_lines, last_value, sha256_text

P_MUSTER = {"zickzack_atr": 2.0, "puffer_atr": 0.25, "tol_atr": 1.0, "max_breite": 60, "vorlauf": 0.5, "kopf_atr": 0.5,
            "schulter_tol_atr": 1.5, "hals_tol_atr": 1.5, "flach_atr": 0.25, "enger": 0.8, "mast_atr": 4.0,
            "tempo_atr": 0.5, "ruecklauf": 0.5, "fahne_max": 2.0, "kerze_atr": 1.0, "docht": 0.6, "beruehr_atr": 0.25,
            "durch_atr": 0.5, "alter_min": 5, "marken": 10}


def kerzen_aus_weg(punkte, schritt=0.5):
    """Schlusskurse entlang gerader Stücke zwischen den Punkten (je Kerze schritt weit, oder (ziel, schritt)).
    Eröffnung ist der Schluss davor, Hoch und Tief 0,1 über und unter dem Körper. ATR überall 1."""
    c = [float(punkte[0])]
    for p in punkte[1:]:
        ziel, st = (p if isinstance(p, tuple) else (p, schritt))
        n = max(int(round(abs(ziel - c[-1]) / st)), 1)
        c.extend(np.linspace(c[-1], ziel, n + 1)[1:].tolist())
    C = np.array(c)
    O = np.r_[C[0], C[:-1]]
    H, L = np.maximum(O, C) + 0.1, np.minimum(O, C) - 0.1
    return {"O": O, "H": H, "L": L, "C": C}, np.ones(len(C))


def treffer(muster, k, atr):
    z = cm.zickzack(k["H"], k["L"], atr, P_MUSTER["zickzack_atr"])
    return cm.MUSTER[muster](k, atr, z, P_MUSTER)


def gespiegelt(k):
    return {"O": -k["O"], "H": -k["L"], "L": -k["H"], "C": -k["C"]}


def test_regeldatei_versiegelt_und_elf_fassungen():
    assert last_value(journal_lines(), cm.KEY) == sha256_text(cm.VORAB.read_text(encoding="utf-8"))
    cfg = cm.lade_vorab()
    assert len(cfg["varianten"]) == 11
    assert cfg["huerden"]["holm_anzahl"] == 11
    for v in cfg["varianten"].values():
        assert len(v["maerkte"]) == 20
    assert len(cfg["gemeinsam"]["bild"]["bild_maerkte"]) == 20


def test_zickzack_wendepunkte_wechseln_und_stehen_erst_spaeter_fest():
    k, atr = kerzen_aus_weg([0, 10, 6, 10.2, 3])
    z = cm.zickzack(k["H"], k["L"], atr, 2.0)
    assert list(z["typ"]) == [-1, 1, -1, 1]
    assert (z["jf"] > z["je"]).all()
    assert np.isclose(z["preis"][1], 10.1)
    assert np.isclose(z["preis"][2], 5.9)
    assert np.isclose(z["preis"][3], 10.3)


def test_zickzack_kennt_die_zukunft_nicht():
    rng = np.random.default_rng(7)
    C = 100 + np.cumsum(rng.normal(0, 1, 3000))
    O = np.r_[C[0], C[:-1]]
    H, L = np.maximum(O, C) + rng.random(3000), np.minimum(O, C) - rng.random(3000)
    k = {"O": O, "H": H, "L": L, "C": C}
    atr = cm.rb._wilder(np.r_[np.nan, np.fmax(H[1:] - L[1:], np.fmax(abs(H[1:] - C[:-1]), abs(L[1:] - C[:-1])))], 14)
    voll = cm.zickzack(H, L, atr, 2.0)
    for name in cm.MUSTER:
        alle = cm.MUSTER[name](k, atr, voll, P_MUSTER)
        for cut in (700, 1500, 2333):
            kk = {x: k[x][:cut] for x in k}
            zz = cm.zickzack(kk["H"], kk["L"], atr[:cut], 2.0)
            fest = voll["jf"] < cut
            for f in ("typ", "je", "preis", "jf"):
                assert np.array_equal(zz[f], voll[f][fest])
            teil = cm.MUSTER[name](kk, atr[:cut], zz, P_MUSTER)
            assert [t for t in alle if t[0] < cut] == teil, name


def test_doppeltop_short_und_doppelboden_long():
    k, atr = kerzen_aus_weg([0, 10, 6, 10.2, 3])
    t = treffer("doppel", k, atr)
    assert len(t) == 1
    j, d, stop, ziel = t[0]
    assert d == -1 and k["C"][j] < 5.9 + 1e-9 and k["C"][j - 1] >= 5.9 - 1e-9
    assert np.isclose(stop, 10.3 + 0.25)
    h = (10.1 + 10.3) / 2 - 5.9
    assert np.isclose(ziel, 5.9 - h)
    j2, d2, stop2, ziel2 = treffer("doppel", gespiegelt(k), atr)[0]
    assert (j2, d2) == (j, 1) and np.isclose(stop2, -stop) and np.isclose(ziel2, -ziel)


def test_doppeltop_ohne_signal_wenn_der_stop_vorher_faellt():
    k, atr = kerzen_aus_weg([0, 10, 6, 10.2, 8, 11, 3])
    assert not [t for t in treffer("doppel", k, atr) if t[1] == -1 and np.isclose(t[2], 10.55)]


def test_kopf_schulter_short_und_umgekehrt_long():
    k, atr = kerzen_aus_weg([0, 8, 5, 11, 5.2, 8.2, 2])
    t = treffer("kopf_schulter", k, atr)
    assert len(t) == 1
    j, d, stop, ziel = t[0]
    assert d == -1 and np.isclose(stop, 8.3 + 0.25) and ziel < k["C"][j]
    j2, d2, stop2, ziel2 = treffer("kopf_schulter", gespiegelt(k), atr)[0]
    assert (j2, d2) == (j, 1) and np.isclose(stop2, -stop) and np.isclose(ziel2, -ziel)


def test_dreieck_bruch_nach_oben_long():
    k, atr = kerzen_aus_weg([0, 10, 2, 8, 4, 12])
    t = [x for x in treffer("dreieck", k, atr) if x[1] == 1]
    assert len(t) == 1
    j, d, stop, ziel = t[0]
    assert np.isclose(stop, 3.9 - 0.25)
    assert ziel > k["C"][j]
    j2, d2, stop2, _ = [x for x in treffer("dreieck", gespiegelt(k), atr) if x[1] == -1][0]
    assert (j2, d2) == (j, -1) and np.isclose(stop2, -stop)


def test_fahne_nach_steilem_mast_long():
    k, atr = kerzen_aus_weg([0, (9, 1.0), (6, 0.5), (12, 0.5)])
    t = treffer("fahne", k, atr)
    assert len(t) == 1
    j, d, stop, ziel = t[0]
    assert d == 1 and np.isclose(stop, 5.9 - 0.25) and k["C"][j] > 9.1
    assert np.isclose(ziel, 9.1 + (9.1 - (-0.1)))


def test_fahne_ohne_signal_bei_langsamem_mast():
    k, atr = kerzen_aus_weg([0, (9, 0.25), (6, 0.5), (12, 0.5)])
    assert treffer("fahne", k, atr) == []


def test_hammer_an_altem_tief_long():
    k, atr = kerzen_aus_weg([6, 10, 4, 9, 5.2])
    n = len(k["C"])
    for x, v in (("O", 5.0), ("H", 5.3), ("L", 3.95), ("C", 5.2)):
        k[x] = np.r_[k[x], v]
    atr = np.ones(n + 1)
    t = [x for x in cm.muster_kerze(k, atr, cm.zickzack(k["H"], k["L"], atr, 2.0), P_MUSTER) if x[0] == n]
    assert t == [(n, 1, 3.95 - 0.25, None)]


def test_bild_kennt_den_naechsten_tag_nicht():
    rng = np.random.default_rng(3)
    C = 100 + np.cumsum(rng.normal(0, 1, 200))
    O = C + rng.normal(0, 0.3, 200)
    H, L = np.maximum(O, C) + 0.5, np.minimum(O, C) - 0.5
    p = {"bild_tage": 20, "bild_hoehe": 64, "linie_tage": 20}
    enden = np.array([100, 150])
    a = cm.bilder(O, H, L, C, enden, p)
    H2, C2 = H.copy(), C.copy()
    H2[101:], C2[101:] = H2[101:] + 50, C2[101:] + 50
    b = cm.bilder(O, H2, L, C2, enden, p)
    assert a.shape == (2, 64, 60)
    assert np.array_equal(a[0], b[0])
    assert not np.array_equal(a[1], b[1])
    assert set(np.unique(a)) <= {0, 255}
