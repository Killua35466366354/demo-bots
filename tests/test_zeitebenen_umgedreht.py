"""Tests für suche/zeitebenen_umgedreht.py (suche/VORAB_zeitebenen_umgedreht.yaml). Nur erfundene Kurse, kein echtes Ergebnis."""
import numpy as np
import pytest

from suche import rueckblick as rb
from suche import zeitebenen as ze
from suche import zeitebenen_umgedreht as zu
from suche.runde1 import journal_lines, last_value, sha256_text
from tests.test_zeitebenen import KEINE, baue_markt, kerzen

CFG = zu.lade_vorab(pruefen=False)


def trade(k, d, sd, zd, art, not_r=3.0, imax=99):
    return zu._trade_neu(*k, 0, d, sd, zd, art, not_r, imax, 1.0, 0.5)


def test_regeldatei_versiegelt():
    assert last_value(journal_lines(), zu.KEY) == sha256_text(zu.VORAB.read_text(encoding="utf-8"))


def test_vierundzwanzig_fassungen_und_vier_kontrollen():
    r = CFG["regeln"]
    um = {x["vorlage"] for x in r.values() if x.get("spiegel")}
    frueh = {(x["vorlage"], x["ziel_anteil"]) for x in r.values() if "ziel_anteil" in x}
    alt = {x["vorlage"] for x in r.values() if x.get("kontrolle")}
    vorlage = CFG["vorlage_regeln"]
    assert um == {n for n, x in vorlage.items() if not x.get("kontrolle")} and len(um) == 12
    assert frueh == {(n, a) for n in alt for a in (0.25, 0.5, 0.75)}
    assert alt == {n for n, x in vorlage.items() if x["ausstieg"] == "fest" and not x.get("kontrolle")}
    assert len(r) == 28 and CFG["huerden"]["holm_anzahl"] == 24 and CFG["huerden"]["hoechstens_kandidat"]
    assert all(set(p) <= set(r) for p in CFG["vergleiche"]["paare"].values())


def test_bestehen_geht_nicht_nur_kandidat():
    gut = {"trades": 500, "gewinnfaktor": 2.0, "gewinnfaktor_robust": 1.9, "haelfte_1": {"gewinnfaktor": 2.0},
           "haelfte_2": {"gewinnfaktor": 2.0}, "jahr_2026": {"trades": 100, "gewinnfaktor": 2.0},
           "zufall": {"p": 0.0001, "z": 6.0, "geschlagen_pct": 100.0}}
    erg = {"um_ausbruch_fest": dict(gut), "alt_ausbruch": dict(gut)}
    ze.urteile(erg, CFG)
    assert erg["um_ausbruch_fest"]["urteil"] == "Kandidat" and erg["alt_ausbruch"]["urteil"] == "Kontrolle"


# ---------------------------------------------------------------------------------------------------------------------
# Ausstiege

def test_laufen_verkauft_nicht_am_ziel_und_sichert_den_einstand():
    hoch = kerzen((100, 100.5, 99.8, 100.4), (100.4, 102.1, 100.3, 101.8), (101.8, 106.2, 101.7, 106.0))
    ex, pnl, e, zustand = trade(hoch, 1, 4.0, 2.0, zu.LAUFEN)
    assert ex == 2 and zustand == 1 and pnl == pytest.approx(106.0 - 100.2)        # neues Ziel beim Dreifachen
    zurueck = kerzen((100, 100.5, 99.8, 100.4), (100.4, 102.1, 100.3, 101.8), (101.8, 101.9, 99.0, 99.2), (99, 99, 90, 90))
    ex, pnl, _, _ = trade(zurueck, 1, 4.0, 2.0, zu.LAUFEN)
    assert ex == 2 and pnl == pytest.approx(-0.1)                                  # Einstand mit Rutschen
    runter = kerzen((100, 100.5, 99.8, 100.4), (100.4, 100.5, 95.0, 95.5))
    assert trade(runter, 1, 4.0, 2.0, zu.LAUFEN)[1] == pytest.approx(-4.0 - 0.1 - 0.2)


def test_halbieren_nimmt_halben_verlust_und_wartet_auf_einstand():
    zurueck = kerzen((100, 100.5, 99.8, 100.4), (100.4, 100.4, 97.9, 98.2), (98.2, 100.3, 98.0, 100.2), (100, 101, 100, 101))
    ex, pnl, _, zustand = trade(zurueck, 1, 4.0, 2.0, zu.HALBIEREN)
    assert ex == 2 and zustand == 1 and pnl == pytest.approx(0.5 * (-2.0 - 0.1 - 0.2))
    durch = kerzen((100, 100.5, 99.8, 100.4), (100.4, 100.4, 95.0, 95.5))
    assert trade(durch, 1, 4.0, 2.0, zu.HALBIEREN)[1] == pytest.approx(0.5 * (-2.3) + 0.5 * (-4.3))
    luecke = kerzen((100, 100.5, 99.8, 100.4), (97.0, 97.5, 96.9, 97.0), (97, 100.2, 97, 100))
    assert trade(luecke, 1, 4.0, 2.0, zu.HALBIEREN)[1] == pytest.approx(0.5 * (97.0 - 100.2 - 0.1))
    gut = kerzen((100, 100.5, 99.8, 100.4), (100.4, 102.1, 100.3, 101.8))
    assert trade(gut, 1, 4.0, 2.0, zu.HALBIEREN)[1] == pytest.approx(1.8)


@pytest.mark.parametrize("art", [0, 1, 2])
@pytest.mark.parametrize("d", [1, -1])
def test_ohne_kosten_ist_der_spiegel_das_gegenteil(art, d):
    """Feine Kerzen ohne Spread: Der Spiegel verliert, was die alte Fassung gewinnt. Nur Kerzen, die über eine Marke
    hinausschießen, weichen ab, und zwar immer höchstens um eine Kerze."""
    rng = np.random.default_rng(5)
    c = 100 + np.cumsum(rng.choice([-0.01, 0.01], 60000))
    o = np.r_[100.0, c[:-1]]
    h, l, null = np.maximum(o, c), np.minimum(o, c), np.zeros(60000)
    abweichung = []
    for i0 in range(0, 40000, 997):
        s = {"i0": i0, "d": d, "sd": 0.505, "zd": 1.005, "art": art, "not_r": 3.0}
        u = zu.umdrehen(s)
        a = zu._trade_neu(o, h, l, c, null, i0, d, s["sd"], s["zd"], art, 3.0, 59999, 1.0, 0.0)
        b = zu._trade_neu(o, h, l, c, null, i0, u["d"], u["sd"], u["zd"], u["art"], 3.0, 59999, 1.0, 0.0)
        abweichung.append(a[1] + b[1])
    assert u["d"] == -d and u["sd"] == 1.005 and u["zd"] == 0.505
    assert np.abs(abweichung).max() < 0.03


# ---------------------------------------------------------------------------------------------------------------------
# Fassungen

def test_gleiche_einstiege_wie_die_vorlage(tmp_path):
    m = baue_markt(tmp_path, tage=400)
    for n, r in CFG["regeln"].items():
        alt = ze.regel(m, CFG, {**CFG["gemeinsam"], **CFG["vorlage_regeln"][r["vorlage"]]}, KEINE)
        neu = zu.signale(n, m, CFG, KEINE)
        assert len(alt) == len(neu) > 0
        for a, b in zip(alt, neu):
            assert a["i0"] == b["i0"] and a["t_max"] == b["t_max"]
            if r.get("spiegel"):
                assert (b["d"], b["sd"], b["zd"]) == (-a["d"], a["zd"], a["sd"])
            else:
                assert b["d"] == a["d"] and b["sd"] == a["sd"] and b["zd"] == pytest.approx(a["zd"] * r.get("ziel_anteil", 1.0))
    spaet = zu.signale("alt_ausbruch", m, {**CFG, "spaeter_kerzen": 1}, KEINE)
    assert [s["i0"] for s in spaet] == [s["i0"] + 1 for s in zu.signale("alt_ausbruch", m, CFG, KEINE)]


def test_runde_raeumt_hinter_sich_auf():
    vorher = (ze.signale, ze._trade_art, ze._viele_art, rb.Markt)
    with zu._diese_runde(ohne_kosten=True):
        assert ze.signale is zu.signale and ze._trade_art is zu._trade_neu and rb.Markt is not vorher[3]
    assert (ze.signale, ze._trade_art, ze._viele_art, rb.Markt) == vorher


def test_kontrolle_rechnet_wie_die_vorlage(tmp_path):
    m = baue_markt(tmp_path, tage=400)
    r = {**CFG["gemeinsam"], **CFG["vorlage_regeln"]["ausbruch_fest"]}
    alt = ze.echte_trades(m, ze.regel(m, CFG, r, KEINE), CFG)
    with zu._diese_runde():
        neu = ze.echte_trades(m, ze.signale("alt_ausbruch", m, CFG, KEINE), CFG)
    assert np.allclose(alt["R"], neu["R"]) and len(alt) > 20
