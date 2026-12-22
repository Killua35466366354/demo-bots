"""Tests für suche/schwarm_tracker.py (suche/VORAB_schwarm_wege.yaml, suche/VORAB_tracker.yaml). Nur erfundene Kurse, kein echtes
Ergebnis."""
import hashlib

import numpy as np
import pytest

from suche import rueckblick as rb
from suche import schwarm_tracker as st
from suche import zeitebenen as ze
from suche.runde1 import journal_lines, last_value, sha256_text
from tests.test_zeitebenen import KEINE, baue_markt, kerzen

CFG = {r: st.lade_vorab(r, pruefen=False) for r in st.RUNDEN}


def trade(k, d, sd, zd, scharf, imax=99, kf=1.0, rutsch=0.5):
    return st._trade_tracker(*k, 0, d, sd, zd, st.TRACKER, scharf, imax, kf, rutsch)


@pytest.mark.parametrize("runde", list(st.RUNDEN))
def test_regeldatei_versiegelt(runde):
    assert last_value(journal_lines(), st.schluessel(runde)) == sha256_text(st.vorab(runde).read_text(encoding="utf-8"))


def test_wege_sind_die_versiegelten():
    import yaml
    summen = yaml.safe_load(st.vorab("schwarm").read_text(encoding="utf-8"))["schwarm_wege"]["wege"]["pruefsummen"]
    assert len(summen) == 7
    for weg, summe in summen.items():
        assert hashlib.sha256((st.ROOT / "suche" / "schwarm" / f"{weg}.py").read_bytes()).hexdigest() == summe, weg


def test_fassungen():
    s, t = CFG["schwarm"]["regeln"], CFG["tracker"]["regeln"]
    assert {(r["weg"], r.get("tracker")) for r in s.values()} == {(w, x) for w in {r["weg"] for r in s.values()} for x in (None, "frueh", "halb")}
    assert len(s) == CFG["schwarm"]["huerden"]["holm_anzahl"] == 21
    assert {r["weg"] for r in s.values() if r.get("hoechstens_kandidat")} == {"uhrzeit", "ruhe", "karte", "grossbild"}
    echte = {n: r for n, r in t.items() if not r.get("kontrolle")}
    assert len(echte) == CFG["tracker"]["huerden"]["holm_anzahl"] == 24 and len(t) == 32
    assert CFG["tracker"]["huerden"]["hoechstens_kandidat"] and not CFG["schwarm"]["huerden"]["hoechstens_kandidat"]
    for cfg in CFG.values():
        assert all(set(p) <= set(cfg["regeln"]) for p in cfg["vergleiche"]["paare"].values())
        assert cfg["tracker"]["zurueck"] == st.ZURUECK


def test_bestehen_nur_wenn_die_probe_nicht_dagegen_spricht():
    gut = {"trades": 500, "gewinnfaktor": 2.0, "gewinnfaktor_robust": 1.9, "haelfte_1": {"gewinnfaktor": 2.0},
           "haelfte_2": {"gewinnfaktor": 2.0}, "jahr_2026": {"trades": 100, "gewinnfaktor": 2.0},
           "zufall": {"p": 0.0001, "z": 6.0, "geschlagen_pct": 100.0}}

    def urteile(runde, namen, monkeypatch):
        monkeypatch.setattr(ze, "rechne", lambda *a, **k: (lambda e: (ze.urteile(e, CFG[runde]), (e, None))[1])({n: dict(gut) for n in namen}))
        kurse = st.Kurse(None, CFG[runde])
        return {n: e["urteil"] for n, e in st.rechne(kurse, CFG[runde])[0].items()}

    with pytest.MonkeyPatch.context() as mp:
        assert urteile("schwarm", ["weg", "weg_halb", "ruhe"], mp) == {"weg": "bestanden", "weg_halb": "bestanden", "ruhe": "Kandidat"}
        assert urteile("tracker", ["ausbruch_halb", "ausbruch_ohne"], mp) == {"ausbruch_halb": "Kandidat", "ausbruch_ohne": "Kontrolle"}


# ---------------------------------------------------------------------------------------------------------------------
# Der Tracker

def test_tracker_gibt_hoechstens_die_haelfte_zurueck():
    # Einstieg 100,2 (Ask). Bester Gewinn 4,0 in Kerze 1, darum liegt der Stop ab Kerze 2 bei plus 2,0 (Kurs 102,2)
    k = kerzen((100, 100.5, 99.8, 100.4), (100.4, 104.2, 100.3, 104.0), (104.0, 104.1, 101.0, 101.2), (101, 101, 90, 90))
    ex, pnl, e, zustand = trade(k, 1, 4.0, 8.0, 1.0)
    assert (ex, zustand, e) == (2, 1, pytest.approx(100.2)) and pnl == pytest.approx(2.0 - 0.1)
    # ohne Tracker wäre derselbe Trade im Stop
    assert ze._trade_art(*k, 0, 1, 4.0, 8.0, 0, 0.0, 99, 1.0, 0.5)[1] < -4.0


def test_tracker_verkauf_ist_das_spiegelbild():
    k = kerzen((100, 100.2, 99.5, 99.6), (99.6, 99.7, 95.8, 96.0), (96.0, 99.0, 95.9, 98.8), (99, 110, 99, 110))
    ex, pnl, e, zustand = trade(k, -1, 4.0, 8.0, 1.0)                              # bester Gewinn 100 minus 96,0 (Ask) = 4,0
    assert (ex, zustand, e) == (2, 1, pytest.approx(100.0)) and pnl == pytest.approx(2.0 - 0.1)


def test_tracker_wird_erst_nach_der_kerze_und_erst_ab_der_schwelle_scharf():
    gleiche = kerzen((100, 104.2, 99.0, 99.2), (99.2, 99.4, 99.0, 99.3), (99.3, 99.4, 95.0, 95.0))
    ex, pnl, _, zustand = trade(gleiche, 1, 4.0, 8.0, 1.0)                          # Rückfall in derselben Kerze, raus zur nächsten Eröffnung
    assert (ex, zustand) == (1, 1) and pnl == pytest.approx(99.2 - 0.1 - 100.2)
    knapp = kerzen((100, 100.5, 99.8, 100.4), (100.4, 104.1, 100.3, 104.0), (104.0, 104.1, 101.0, 101.2), (101, 101, 90, 90))
    ex, pnl, _, zustand = trade(knapp, 1, 4.0, 8.0, 1.0)                            # bester Gewinn 3,9 von 4,0
    assert (ex, zustand) == (3, 0) and pnl == pytest.approx(-4.0 - 0.1 - 0.2)


def test_tracker_stop_steigt_nur_und_ziel_bleibt():
    k = kerzen((100, 100.5, 99.8, 100.4), (100.4, 104.2, 100.4, 104.0), (104.0, 106.2, 103.5, 105.0), (105.0, 105.1, 103.3, 103.4), (103.4, 103.5, 103.0, 103.1))
    ex, pnl, _, _ = trade(k, 1, 4.0, 8.0, 1.0)
    assert ex == 4 and pnl == pytest.approx(3.0 - 0.1)                              # bester Gewinn 6,0, Stop bei plus 3,0
    ziel = kerzen((100, 100.5, 99.8, 100.4), (100.4, 104.2, 100.4, 104.0), (104.0, 108.5, 103.5, 108.0))
    assert trade(ziel, 1, 4.0, 8.0, 1.0)[:2] == (2, pytest.approx(7.8))


@pytest.mark.parametrize("d", [1, -1])
def test_unerreichbar_scharf_ist_wie_ohne_tracker(tmp_path, d):
    m = baue_markt(tmp_path, tage=60)
    rng = np.random.default_rng(3)
    for i0 in rng.integers(300, m.n - 2000, 40):
        a = (m.o, m.h, m.l, m.c, m.sp, int(i0), d, 12.0, 20.0)
        ohne = ze._trade_art(*a, 0, 0.0, int(i0) + 600, 1.0, 0.5)
        assert st._trade_tracker(*a, st.TRACKER, 1e9, int(i0) + 600, 1.0, 0.5)[:3] == ohne[:3]
        assert st._trade_tracker(*a, 0, 0.0, int(i0) + 600, 1.0, 0.5) == ohne
        ganz_ohne = rb._trade(m.o, m.h, m.l, m.c, m.sp, int(i0), d, np.nan, 12.0, 0.0, int(i0) + 600, 1.0, 0.5)
        fern = st._trade_tracker(m.o, m.h, m.l, m.c, m.sp, int(i0), d, 12.0, st.KEIN_ZIEL * 12.0, 0, 0.0, int(i0) + 600, 1.0, 0.5)
        assert fern[:3] == pytest.approx(ganz_ohne)


def test_tracker_schafft_auf_zufallskursen_keinen_vorteil():
    """Ohne Kosten und ohne Vorteil im Kurs bringt der Tracker im Mittel nichts und kostet nichts."""
    rng = np.random.default_rng(7)
    summe = []
    for _ in range(1500):
        c = 1000.0 + np.cumsum(rng.normal(0.0, 0.25, 200 * 5))                      # fünf feine Schritte je Kerze
        r = c.reshape(-1, 5)
        o = np.r_[1000.0, r[:-1, -1]]
        k = (o, np.maximum(o, r.max(1)), np.minimum(o, r.min(1)), r[:, -1], np.zeros(len(o)))
        summe.append(trade(k, 1, 4.0, 8.0, 0.5, imax=150, rutsch=0.0)[1] / 4.0)
    summe = np.array(summe)
    assert abs(summe.mean()) < 3.5 * summe.std() / np.sqrt(len(summe))


# ---------------------------------------------------------------------------------------------------------------------
# Fassungen

def test_ausstieg_der_fassungen():
    t = CFG["tracker"]["tracker"]
    s = {"i0": 5, "d": 1, "sd": 4.0, "zd": 8.0, "t_max": None}
    x = st.ausstieg(s, {"tracker": "halb"}, t)
    assert (x["d"], x["sd"], x["zd"], x["art"], x["not_r"]) == (1, 4.0, 8.0, st.TRACKER, 1.0)
    x = st.ausstieg(s, {"tracker": "frueh", "spiegel": True}, t)
    assert (x["d"], x["sd"], x["zd"], x["not_r"]) == (-1, 8.0, 4.0, 0.125)          # ein Viertel von 4 Punkten, geteilt durch 8
    x = st.ausstieg(s, {"tracker": "halb", "ohne_ziel": True}, t)
    assert (x["zd"], x["not_r"]) == (4000.0, 1.0)
    x = st.ausstieg({**s, "zd": 0.0}, {}, t)
    assert (x["zd"], x["art"], x["not_r"]) == (4000.0, 0, 0.0)
    assert st.ausstieg({**s, "zd": 0.0}, {"tracker": "halb"}, t)["not_r"] == 1.0


@pytest.fixture(scope="module")
def ordner(tmp_path_factory):
    p = tmp_path_factory.mktemp("kurse")
    for i, sym in enumerate(["XAUUSD", "XAGUSD", "EURUSD", "USDJPY"]):
        baue_markt(p, sym, saat=i + 1, tage=260)
    return p


@pytest.mark.parametrize("weg", ["weg", "nachbarn", "uhrzeit", "karte", "ruhe", "grossbild"])
def test_wege_kennen_die_zukunft_nicht(ordner, tmp_path, weg):
    """Signale vor dem Schnitt bleiben gleich, wenn die Kurse danach fehlen."""
    schnitt = np.datetime64("2024-10-16T13:35")
    for i, sym in enumerate(["XAUUSD", "XAGUSD", "EURUSD", "USDJPY"]):
        baue_markt(tmp_path, sym, saat=i + 1, tage=260, bis=schnitt)
    regel = st.modul(weg).signale
    sym = "USDJPY" if weg == "grossbild" else "XAUUSD"
    voll, halb = (st.Kurse(p, CFG["schwarm"]).lade for p in (ordner, tmp_path))
    n = halb(sym).n
    alt = {(s["i0"], s["d"], round(s["sd"], 9)) for s in regel(sym, voll) if s["i0"] < n - 1}
    neu = {(s["i0"], s["d"], round(s["sd"], 9)) for s in regel(sym, halb) if s["i0"] < n - 1}
    assert alt == neu and (len(alt) > 0 or weg in ("ruhe", "grossbild"))


def test_angepasster_spread_nur_fuer_die_punkte(ordner):
    kurse = st.Kurse(ordner, CFG["schwarm"])
    m, a = kurse.lade("XAUUSD"), kurse.lade_angepasst("XAUUSD")
    assert np.all(m.sp == 0.2) and np.median(a.sp) == pytest.approx(0.2, rel=0.05) and a.sp.std() > 0
    assert np.all(kurse.ohne_kosten("XAUUSD").sp == 0) and np.all(m.sp == 0.2)
    gesehen = []

    class Falsch:
        MAERKTE = ["XAUUSD"]

        @staticmethod
        def signale(sym, lade):
            gesehen.append(float(lade(sym).sp.std()))
            return []

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(st, "modul", lambda weg: Falsch)
        kurse.grund({"weg": "punkte"}, "XAUUSD", KEINE)
        kurse.grund({"weg": "ruhe"}, "XAUUSD", KEINE)
    assert gesehen[0] > 0 and gesehen[1] == 0


def test_lernende_punkte_lernen_nur_aus_beendeten_trades():
    from suche.schwarm import punkte as p
    rng = np.random.default_rng(1)
    n = 1200
    ein = np.datetime64("2020-01-01T00:00", "ns") + np.sort(rng.integers(0, 730 * 24 * 60, n)) * np.timedelta64(1, "m")

    def tafel(gift):
        X = np.random.default_rng(2).normal(size=(n, len(p.NAMEN)))
        R = X[:, 0] + np.random.default_rng(3).normal(size=n)
        aus = ein + np.timedelta64(2, "D")
        spaet = aus >= np.datetime64("2021-01-01")                                  # erst 2021 beendet, darf 2021 nicht mitlernen
        return {"X": X, "i0": np.arange(n), "d": np.ones(n, int), "sd": np.ones(n), "zd": np.ones(n), "t_max": aus,
                "R": np.where(spaet, gift, R), "ein": ein, "aus": aus, "fertig": np.ones(n, bool)}

    ergebnisse = []
    for gift in (0.0, 50.0):
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(p, "tafel", lambda m, g=gift: tafel(g))
            mp.setattr(p, "LERN", ["XAUUSD"])
            _, pkt, ja = p.punkte("XAUUSD", lambda s: s)
            ergebnisse.append((pkt, ja))
    j21 = ein >= np.datetime64("2021-01-01")
    assert np.isnan(ergebnisse[0][0][~j21]).all() and ergebnisse[0][1][j21].sum() > 20
    assert np.array_equal(ergebnisse[0][0][j21], ergebnisse[1][0][j21]) and np.array_equal(ergebnisse[0][1], ergebnisse[1][1])


def test_erfundene_maerkte_haben_eigene_vorzeichen(tmp_path):
    for sym in ("EURJPY", "USDJPY"):
        baue_markt(tmp_path, sym, saat=1, tage=100)
    a, b = (st.Markt(s, tmp_path, CFG["schwarm"], None, 1) for s in ("EURJPY", "USDJPY"))
    assert not np.array_equal(np.sign(np.diff(a.c)), np.sign(np.diff(b.c)))


def test_rechnung_laeuft_durch_und_raeumt_auf(ordner):
    vorher = (ze.signale, ze._trade_art, ze._viele_art, rb.Markt)
    cfg = dict(CFG["tracker"])
    namen = ["ausbruch_halb", "um_ausbruch_halb", "ausbruch_ohne", "um_ausbruch_ohne"]
    cfg["regeln"] = {n: cfg["regeln"][n] for n in namen}
    cfg["varianten"] = {n: {"regel": n, "maerkte": ["XAUUSD", "EURUSD"]} for n in namen}
    cfg["vergleiche"] = {"paare": {n: [n, n.replace("halb", "ohne")] for n in namen[:2]}, "min_z": 3.0}
    kurse = st.Kurse(ordner, cfg)
    erg, tr = st.rechne(kurse, cfg, mit_zwillingen=False)
    assert (ze.signale, ze._trade_art, ze._viele_art, rb.Markt) == vorher
    assert all(erg[n]["trades"] > 0 for n in namen)
    x = st.tausch(tr, cfg)["ausbruch_halb"]
    assert 0 < x["gemeinsam"] <= erg["ausbruch_ohne"]["trades"] and x["verlierer"] + x["gewinner"] == x["gemeinsam"]
    assert x["zusammen_R"] == pytest.approx(x["verlierer_gewinn_R"] + x["gewinner_verlust_R"], abs=0.11)
    gratis, _ = st.rechne(kurse, cfg, mit_zwillingen=False, ohne_kosten=True)
    assert gratis["ausbruch_ohne"]["summe_R"] > erg["ausbruch_ohne"]["summe_R"]
