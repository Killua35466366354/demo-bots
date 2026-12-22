"""Schatten-Labor (suche/schatten.py, suche/VORAB_schatten.yaml): Zählen ohne Order, Holm, Stufen."""
import numpy as np
import pandas as pd
import pytest

from suche import schatten as sch


def test_alle_52_fassungen_mit_gueltigem_siegel():
    v = sch.lade_vorab(pruefen=True)
    alle = sch.fassungen(v, pruefen=True)                  # jede Runde prüft dabei ihr eigenes Siegel
    assert len(alle) == v["schatten"]["fassungen"] == 52
    assert "notizen_runde:ausbruch4h_welt_ziel_1r" in alle
    assert v["schatten"]["zaehlt_ab"] >= "2026-11-21"      # nur Kerzen nach dem Siegel


def test_holm_der_reihe_nach():
    p = {"a": 0.001, "b": 0.012, "c": 0.02, "d": 0.5}
    assert sch.holm(p, 0.05) == {"a", "b", "c"}            # 0,001 <= 0,0125, 0,012 <= 0,0167, 0,02 <= 0,025, 0,5 > 0,05
    assert sch.holm({"a": 0.02, "b": 0.001}, 0.05) == {"a", "b"}
    assert sch.holm({"a": 0.03, "b": 0.04}, 0.05) == set()


def test_vorzeichen_test():
    gut = np.full(30, 1.0)
    assert sch.p_vorzeichen(gut, 2000, 1) < 0.001
    rng = np.random.default_rng(3)
    zufall = rng.choice([-1.0, 1.0], 200)
    assert 0.01 < sch.p_vorzeichen(zufall - zufall.mean(), 2000, 1) < 0.99
    assert sch.p_vorzeichen(np.array([]), 100, 1) == 1.0


def _e(**x):
    e = {"trades": 120, "tage": 90, "gewinnfaktor": 1.5, "gewinnfaktor_robust": 1.2, "summe_R": 20.0,
         "letzte_61_tage_R": 5.0, "neuere_haelfte_gewinnfaktor": 1.3}
    e.update(x)
    return e


def test_stufen():
    s = sch.lade_vorab(pruefen=False)["schatten"]["stufen"]
    assert sch.stufe(_e(), s, holm_ok=True) == "kandidat"
    assert sch.stufe(_e(), s, holm_ok=False) == "fruehzeichen"          # ohne Holm nie Kandidat
    assert sch.stufe(_e(tage=40), s, holm_ok=True) == "fruehzeichen"
    assert sch.stufe(_e(letzte_61_tage_R=-0.5), s, holm_ok=True) == "fruehzeichen"
    assert sch.stufe(_e(trades=39), s, holm_ok=True) == "zaehlt"
    assert sch.stufe(_e(trades=45, gewinnfaktor=0.8, summe_R=-5.0), s, holm_ok=False) == "schwach"
    assert sch.stufe(_e(trades=45, gewinnfaktor=1.1), s, holm_ok=False) == "zaehlt"


def test_kennzahlen():
    w = pd.DataFrame({"ein_utc": pd.date_range("2026-12-01", periods=4, freq="20D"),
                      "aus_utc": pd.date_range("2026-12-01 05:00", periods=4, freq="20D"),
                      "R": [1.0, -1.0, 2.0, -0.5], "R_robust": [0.9, -1.1, 1.9, -0.6]})
    e = sch.kennzahlen(w, "2027-02-10")
    assert e["trades"] == 4 and e["summe_R"] == 1.5 and e["gewinnfaktor"] == 2.0
    assert e["neuere_haelfte_gewinnfaktor"] == 4.0 and e["tage"] == 71
    assert e["letzte_61_tage_R"] == 0.5                                  # nur Ausstiege ab 11.12.2026: -1 +2 -0,5


def test_zaehle_nur_geschlossene_trades_ab_zaehlbeginn(tmp_path, monkeypatch):
    t = pd.date_range("2026-11-01", "2026-12-31 23:55", freq="5min").values
    np.savez(tmp_path / "AAA.npz", t=t)
    tr = pd.DataFrame({"variante": ["x", "x", "x"], "markt": ["AAA"] * 3,
                       "ein_utc": pd.to_datetime(["2026-11-20 10:00", "2026-12-01 10:00", "2026-12-31 20:00"]),
                       "aus_utc": pd.to_datetime(["2026-11-24 10:00", "2026-12-02 10:00", "2026-12-31 23:55"]),
                       "R": [1.0, -1.0, 3.0], "R_robust": [1.0, -1.0, 3.0]})
    cfg = {"varianten": {"x": {"regel": "probe", "maerkte": ["AAA"]}}}
    monkeypatch.setattr(sch, "runde", lambda name: ((lambda pruefen=True: cfg), (lambda *a, **k: ({}, tr.copy()))))
    v = sch.lade_vorab(pruefen=False)
    v["schatten"] = {**v["schatten"], "runden": {"probe": "-"}, "fassungen": 1}
    erg, trades, bis = sch.zaehle(tmp_path, v, "2026-11-23", pruefen=False)
    assert bis == "2026-12-31" and len(trades) == 1                     # vor dem Zählbeginn und am Datenende offen: nein
    assert erg["probe:x"]["trades"] == 1 and erg["probe:x"]["summe_R"] == -1.0 and erg["probe:x"]["stufe"] == "zaehlt"


def test_falsche_zahl_der_fassungen_bricht_ab(monkeypatch):
    v = sch.lade_vorab(pruefen=False)
    v["schatten"] = {**v["schatten"], "fassungen": 51}
    with pytest.raises(SystemExit):
        sch.zaehle(sch.ROOT, v, "2026-11-23", pruefen=False)


# ---------------------------------------------------------------------------------------------------------------------
# Die 53. Fassung (suche/VORAB_schatten_modell_breit.yaml, Kirons Wahl vom 20.11.2026)

def test_zusatz_versiegelt_und_nur_modell_breit():
    v, z = sch.lade_vorab(pruefen=True), sch.lade_zusatz(pruefen=True)
    zus = sch.fassungen_zusatz(z, pruefen=True)
    assert list(zus) == ["trade_notizen:modell_breit"]
    assert len(sch.fassungen(v, pruefen=True)) + len(zus) == z["fassungen_gesamt"] == 53
    assert z["zaehlt_ab"] == v["schatten"]["zaehlt_ab"]


def test_alte_saat_bleibt_und_holm_ueber_alle():
    v = sch.lade_vorab(pruefen=False)
    alle = {"a:x": {"regel": "x"}, "c:y": {"regel": "y"}}
    zus = {"b:z": {"regel": "z", "zusatz": True}}          # sortiert zwischen den alten, bekommt trotzdem die Saat danach
    tr = pd.DataFrame({"fassung": ["a:x"] * 3 + ["c:y"] * 3 + ["b:z"] * 3,
                       "ein_utc": pd.date_range("2026-12-01", periods=9, freq="D"),
                       "aus_utc": pd.date_range("2026-12-01 05:00", periods=9, freq="D"),
                       "R": [1.0, -0.5, 2.0] * 3, "R_robust": [0.9, -0.6, 1.9] * 3})
    ohne = sch.bewerte(tr, alle, v, "2026-12-31")
    mit = sch.bewerte(tr, alle, v, "2026-12-31", zus)
    assert ohne["a:x"]["p"] == mit["a:x"]["p"] and ohne["c:y"]["p"] == mit["c:y"]["p"]
    assert set(mit) == {"a:x", "b:z", "c:y"}


def test_termine_jahre_nur_mit_allen_drei_arten():
    j = sch.termine_jahre()
    assert {2023, 2024, 2025, 2026} <= j
    assert all(isinstance(x, int) for x in j)


def test_falsche_gesamtzahl_bricht_ab():
    v, z = sch.lade_vorab(pruefen=False), sch.lade_zusatz(pruefen=False)
    with pytest.raises(SystemExit):
        sch.zaehle(sch.ROOT, v, "2026-11-23", pruefen=False, z={**z, "fassungen_gesamt": 54})


# ---------------------------------------------------------------------------------------------------------------------
# Nachladen: ein Teilmonat von HistData zählt nicht als geladen (Befund vom 04.12.2026, November nur bis 13.11.)

def test_monat_vollstaendig():
    assert not sch.monat_vollstaendig("2026-11-13 21:55:00", "2026-11")
    assert sch.monat_vollstaendig("2026-11-30 21:55:00", "2026-11")
    assert sch.monat_vollstaendig("2026-10-30 20:55:00", "2026-10")          # Monatsende am Samstag
    assert sch.monat_vollstaendig("2026-12-31 21:55:00", "2026-12")
    assert not sch.monat_vollstaendig(None, "2026-11")


def test_nachladen_speichert_keinen_teilmonat_und_ersetzt_ihn_spaeter(tmp_path, monkeypatch):
    from suche import daten as hd
    from suche import rueckblick_daten as rd
    kurs = tmp_path / "kurs"
    (kurs / "monate").mkdir(parents=True)
    (kurs / "SPXUSD_5min.csv.gz").write_bytes(b"")                          # nur die Grunddatei zählt als Markt
    (kurs / "monate" / "DIX_2026-11.csv").write_text("date,dix\n", encoding="utf-8")   # schon da, kein Netz im Test
    monkeypatch.setattr(rd, "MAERKTE", ["SPXUSD"])
    bis = {"wert": "2026-11-13 21:55"}

    def bars(_):
        t = pd.date_range("2026-11-02", bis["wert"], freq="5min")
        return pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0}, index=t)

    monkeypatch.setattr(hd, "fetch", lambda *a, **k: b"zip")
    monkeypatch.setattr(hd, "parse_zip", lambda b: b)
    monkeypatch.setattr(hd, "to_bars", lambda df, f: bars(df))
    ziel = kurs / "monate" / "SPXUSD_5min_2026-11.csv.gz"
    out = sch.nachladen(kurs, "2026-11")
    assert not ziel.exists() and any("nicht gespeichert" in z for z in out)
    pd.DataFrame({"utc": ["2026-11-13 21:55:00"], "close": [1.0]}).to_csv(ziel, index=False, compression="gzip")
    bis["wert"] = "2026-11-30 21:55"                                         # ein alter Teilmonat wird ersetzt
    out = sch.nachladen(kurs, "2026-11")
    assert any("geladen bis 2026-11-30" in z for z in out)
    assert sch.monat_vollstaendig(sch._letzte_kerze(ziel), "2026-11")
    assert sch.nachladen(kurs, "2026-11") == []                              # ganzer Monat wird nicht neu geholt


# ---------------------------------------------------------------------------------------------------------------------
# Der geeichte Glücksvergleich (suche/VORAB_schatten_eichung.yaml, Vorschlag VK-28) macht die Hürde nur strenger

def _eich(**neu):
    return {**sch.lade_eichung(pruefen=False), "welten": 4000, **neu}


def _vorwaerts(fassung, r):
    n = len(r)
    ein = pd.Timestamp("2026-11-24") + pd.to_timedelta(np.arange(n) * 16, unit="h")
    return pd.DataFrame({"fassung": fassung, "ein_utc": ein, "aus_utc": ein + pd.Timedelta(hours=5), "R": r, "R_robust": r})


def _alt(r):
    return pd.DataFrame({"ein_utc": pd.date_range("2024-01-02", periods=len(r), freq="D").astype(str), "R": r})


def test_eichung_ist_versiegelt_und_gilt_fuer_alle_53():
    e = sch.lade_eichung(pruefen=True)
    v, z = sch.lade_vorab(pruefen=True), sch.lade_zusatz(pruefen=True)
    assert e["ab_trades"] == v["schatten"]["stufen"]["kandidat"]["trades"]
    assert e["holm_alpha"] == v["schatten"]["stufen"]["kandidat"]["holm_alpha"]
    alle = {**sch.fassungen(v, pruefen=False), **sch.fassungen_zusatz(z, pruefen=False)}
    alte = sch.alte_trades(alle, e["pruefsummen"])
    assert set(alte) == set(alle) and len(alle) == 53 and min(len(a) for a in alte.values()) >= e["ab_alten_trades"]
    schief = {n.split(":")[1] for n, a in alte.items() if a["R"].skew() < e["seltene_grosse_verluste"]["schiefe_unter"]}
    assert schief == set(e["seltene_grosse_verluste"]["fassungen"])
    with pytest.raises(SystemExit):
        sch.alte_trades(alle, {**e["pruefsummen"], "grosse_runde": "0" * 64})


def test_wer_nur_die_alten_huerden_besteht_bekommt_keine_karte():
    v = sch.lade_vorab(pruefen=False)
    alle = {"a:x": {"regel": "x"}}
    r = np.where(np.arange(110) % 11 == 5, -0.4, 0.3)
    tr = _vorwaerts("a:x", r)
    ohne = sch.bewerte(tr, alle, v, "2027-03-01")["a:x"]
    assert ohne["stufe"] == "kandidat" and "p_geeicht" not in ohne and "hinweis" not in ohne
    # Rückblick mit derselben Form: Die Vorwärts-Summe ist für eine Fassung ohne Vorteil unerreichbar, sie bleibt Kandidat
    klar = sch.bewerte(tr, alle, v, "2027-03-01", eich=_eich(), alte={"a:x": _alt(np.tile(r, 4))})["a:x"]
    assert klar["holm_geeicht"] and klar["geeicht_ok"] and klar["stufe"] == "kandidat"
    # Rückblick mit viel mehr Streuung, dieselbe Summe ist dort Alltag
    breit = {"a:x": _alt(np.tile([3.0, -3.0], 150))}
    mit = sch.bewerte(tr, alle, v, "2027-03-01", eich=_eich(), alte=breit)["a:x"]
    assert mit["p"] == ohne["p"] and mit["holm"] and not mit["holm_geeicht"] and mit["stufe"] == "glueck_moeglich"
    text = sch.bericht({"a:x": mit}, "2027-03-01", "2026-11-23")
    assert "Glück möglich, keine Karte" in text and "Kandidaten 0, Glück möglich 1" in text
    # Unter 30 alten Trades ist die Form nicht bekannt
    kurz = sch.bewerte(tr, alle, v, "2027-03-01", eich=_eich(), alte={"a:x": _alt(r[:29])})["a:x"]
    assert kurz["p_geeicht"] == 1.0 and kurz["stufe"] == "glueck_moeglich"


def test_seltene_grosse_verluste_bekommen_nie_eine_karte():
    v = sch.lade_vorab(pruefen=False)
    r = np.where(np.arange(120) % 40 == 7, -0.3, 0.3)                      # vorwärts fehlt der große Verlust
    alte = {"a:geduld": _alt(np.where(np.arange(500) % 50 == 7, -9.0, 0.3))}  # im Rückblick jeder 50. Trade
    e = sch.bewerte(_vorwaerts("a:geduld", r), {"a:geduld": {"regel": "x"}}, v, "2027-03-01", eich=_eich(holm_alpha=1.0),
                    alte=alte)["a:geduld"]
    assert e["holm"] and e["holm_geeicht"] and not e["geeicht_ok"] and e["stufe"] == "glueck_moeglich"
    assert e["grosse_verluste"] == {"erwartet": 2.4, "gesehen": 0}
    assert "Verluste ab 0,5 R waren 2,4 zu erwarten, gekommen sind 0. Diese Fassung bekommt keine Karte" in e["hinweis"]


def test_eichung_macht_nie_jemanden_neu_zum_kandidaten():
    """Auch wer das geeichte Maß glatt besteht, braucht weiter jede alte Hürde. Unter 100 Trades ist p immer 1."""
    v = sch.lade_vorab(pruefen=False)
    rng = np.random.default_rng(7)
    for i in range(40):
        n = int(rng.integers(30, 200))
        r = rng.choice([1.4, -1.0], n, p=[0.55, 0.45])
        tr, alte = _vorwaerts("a:x", r), {"a:x": _alt(rng.choice([1.4, -1.0], 300, p=[0.42, 0.58]))}
        ohne = sch.bewerte(tr, {"a:x": {"regel": "x"}}, v, "2027-06-01")["a:x"]
        mit = sch.bewerte(tr, {"a:x": {"regel": "x"}}, v, "2027-06-01", eich=_eich(welten=500), alte=alte)["a:x"]
        assert mit["stufe"] == ohne["stufe"] or (ohne["stufe"], mit["stufe"]) == ("kandidat", "glueck_moeglich")
        assert n >= 100 or mit["p_geeicht"] == 1.0
