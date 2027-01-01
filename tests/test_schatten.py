"""Schatten-Labor (suche/schatten.py, suche/VORAB_schatten.yaml): Zählen ohne Order, Holm, Stufen."""
import inspect
import io
import re
import zipfile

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
    for n, (erste, spalte) in sch.REIHEN.items():                               # schon ganz da, kein Netz im Test
        (kurs / "monate" / f"{n}_2026-11.csv").write_text(f"{erste},{spalte}\n2026-11-30,1.0\n", encoding="utf-8")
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


# ---------------------------------------------------------------------------------------------------------------------
# Fremde Reihen (VIX, Zinsen, DIX, Funding): jeden Monat neu holen und nie mit stehen gebliebenen Werten zählen. Bis zum
# 23.12.2026 endeten sie am 18.11.2026, neun Fassungen hätten ohne Warnung null Trades gezählt.

ZAEHLT_AB = "2026-11-23"


def _reihe(n, bis, von="2026-11-02", ohne=(), wert=1.0):
    erste, spalte = sch.REIHEN[n]
    tage = [t.date().isoformat() for t in pd.bdate_range(von, bis)]
    return f"{erste},{spalte}\n" + "".join(f"{t},{'' if t in ohne else wert}\n" for t in tage)


def _funding_zip(monat, bis=None):
    t = pd.date_range(monat + "-01", bis or pd.Timestamp(monat + "-01") + pd.offsets.MonthEnd(0) + pd.Timedelta(hours=16), freq="8h")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("f.csv", pd.DataFrame({"calc_time": t.astype("datetime64[ms]").astype("int64"), "funding_interval_hours": 8,
                                          "last_funding_rate": 0.0001}).to_csv(index=False))
    return b.getvalue()


def _arbeit(tmp_path, bis="2026-12-30", funding=("2026-11", "2026-12"), kerzen="2026-12-31 21:55", **je_reihe):
    arbeit = tmp_path / "arbeit"
    (arbeit / "fred").mkdir(parents=True)
    (arbeit / "funding").mkdir()
    for sym in ("SPXUSD", "BTCUSD"):
        np.savez(arbeit / f"{sym}.npz", t=np.array([kerzen], "datetime64[ns]"))
    for n in sch.REIHEN:
        text = je_reihe.get(n, _reihe(n, bis, ohne=("2026-11-26", "2026-12-25")))
        (arbeit / "DIX.csv" if n == "DIX" else arbeit / "fred" / f"{n}.csv").write_text(text, encoding="utf-8")
    for m in funding:
        (arbeit / "funding" / f"BTCUSDT-fundingRate-{m}.zip").write_bytes(_funding_zip(m))
    return arbeit


def test_jede_reihe_der_gezaehlten_fassungen_wird_nachgeladen():
    from suche import grosse_runde as gr
    v, z = sch.lade_vorab(pruefen=False), sch.lade_zusatz(pruefen=False)
    namen = set()
    for cfg in [sch.runde(r)[0](False) for r in v["schatten"]["runden"]] + [sch.zusatz_cfg(z, pruefen=False)]:
        for x in cfg["varianten"].values():
            namen |= set(re.findall(r"'reihe': '(\w+)'", str(cfg.get("regeln", {}).get(x["regel"]))))
    assert {"VIXCLS", "DGS10", "DGS2", "DFII10", "DIX"} <= namen
    im_modell = re.findall(r'"([A-Z][A-Z0-9]{2,})"', inspect.getsource(gr.merkmale) + inspect.getsource(gr.zusatz_merkmale))
    assert "VXVCLS" in im_modell
    assert namen | set(im_modell) == set(sch.REIHEN)


def test_frische_reihen_gehen_durch(tmp_path):
    bis = sch.pruefe_reihen(_arbeit(tmp_path), ZAEHLT_AB)                    # mit leeren Feiertagen und Wochenenden
    assert bis["VIXCLS"] == bis["DIX"] == "2026-12-30" and bis["BTCUSDT Funding"] == "2026-12-31"
    assert set(bis) == {*sch.REIHEN, "BTCUSDT Funding"}                      # ETH hat hier keine Kerzen


@pytest.mark.parametrize("fall, wort", [
    ({"VIXCLS": _reihe("VIXCLS", "2026-11-18")}, "VIXCLS hat keinen Wert zwischen 2026-11-18 und 2026-12-31"),
    ({"DGS2": _reihe("DGS2", "2026-12-30", ohne=[f"2026-12-{t:02d}" for t in range(7, 12)])}, "zwischen 2026-12-04 und 2026-12-14"),
    ({"DIX": _reihe("DIX", "2026-12-24")}, "DIX hat keinen Wert zwischen 2026-12-24 und 2026-12-31"),
    ({"DGS10": _reihe("DGS10", "2026-12-30", von="2026-11-25")}, "DGS10 hat keinen Wert vor dem 2026-11-23"),
    ({"funding": ("2026-10", "2026-11")}, "BTCUSDT Funding hat keinen Wert zwischen 2026-11-30 und 2026-12-31"),
    ({"funding": ("2026-11",), "kerzen": "2027-01-29 21:55", "bis": "2027-01-29"}, "BTCUSDT Funding"),
    ({"funding": ()}, "BTCUSDT Funding fehlt im Arbeitsordner")])
def test_alte_oder_lueckenhafte_reihen_brechen_ab(tmp_path, fall, wort):
    arbeit = _arbeit(tmp_path, **fall)
    with pytest.raises(SystemExit, match=wort):
        sch.pruefe_reihen(arbeit, ZAEHLT_AB)


def test_zaehlen_schreibt_nichts_mit_alten_reihen(tmp_path, monkeypatch):
    arbeit = _arbeit(tmp_path)
    (arbeit / "fred" / "DFII10.csv").unlink()
    zeilen = []
    monkeypatch.setattr(sch, "ERGEBNIS", tmp_path / "ergebnis")
    monkeypatch.setattr(sch, "journal_add", zeilen.append)
    monkeypatch.setattr(sch, "zaehle", lambda *a, **k: pytest.fail("darf nicht zählen"))
    with pytest.raises(SystemExit, match="DFII10 fehlt im Arbeitsordner"):
        sch.main(["zaehlen", str(arbeit)])
    assert zeilen == [] and not list(tmp_path.glob("ergebnis*"))


def test_runden_lesen_den_arbeitsordner_und_danach_wieder_die_festen_dateien(tmp_path):
    from suche import grosse_runde as gr
    vorher = gr.FRED, gr.FUNDING, dict(gr.FREMD)
    arbeit = _arbeit(tmp_path, VIXCLS=_reihe("VIXCLS", "2026-12-30", wert=42.0))
    with pytest.raises(ZeroDivisionError):
        with sch.fremde_reihen(arbeit):
            assert gr.fred("VIXCLS")[1][-1] == 42.0 and str(gr.fred("DIX")[0][-1]) == "2026-12-30"
            assert len(gr.funding("BTCUSDT")[0]) == 61 * 3
            1 / 0
    assert (gr.FRED, gr.FUNDING, gr.FREMD) == vorher


class _Netz:
    """Statt requests.Session: antwortet mit den Texten in da, sonst 404."""
    def __init__(self, da):
        self.da, self.gefragt = da, []

    def get(self, url, timeout=None):
        self.gefragt.append(url)
        inhalt = next((v for k, v in self.da.items() if k in url), None)
        roh = inhalt.encode() if isinstance(inhalt, str) else inhalt or b""
        return type("Antwort", (), {"ok": inhalt is not None, "content": roh, "text": roh.decode("latin-1")})()


def _cboe(bis, wert=5.0):
    """Wie die Datei von Cboe: Datum amerikanisch, vier Kurse je Tag."""
    return "DATE,OPEN,HIGH,LOW,CLOSE\n" + "".join(f"{t:%m/%d/%Y},1,99,1,{wert}\n" for t in pd.bdate_range("2026-01-02", bis))


def _zins(jahr, bis=None, wert=5.0):
    """Wie eine Jahresdatei des Finanzministeriums: neuester Tag zuerst, nominal und real in einem Kopf."""
    tage = pd.bdate_range(f"{jahr}-01-02", bis or f"{jahr}-12-31")[::-1]
    return 'Date,"1 Mo","2 Yr","10 Yr","10 YR"\n' + "".join(f"{t:%m/%d/%Y},1,{wert},{wert},{wert}\n" for t in tage)


def _kurs(tmp_path):
    kurs = tmp_path / "kurs"
    for o in ("fred", "krypto/roh", "krypto/funding", "monate"):
        (kurs / o).mkdir(parents=True)
    for n in sch.GRUND_REIHEN:
        (kurs / "fred" / f"{n}.csv").write_text(_reihe(n, "2026-11-18", von="2026-01-02", wert=5.0), encoding="utf-8")
    (kurs / "krypto" / "funding" / "BTCUSDT-fundingRate-2026-10.zip").write_bytes(_funding_zip("2026-10"))
    return kurs


def test_nachladen_holt_reihen_und_funding_als_neue_dateien(tmp_path, monkeypatch):
    import requests

    from suche import rueckblick_daten as rd
    kurs = _kurs(tmp_path)
    fest = {p: p.read_bytes() for o in ("fred", "krypto/funding") for p in (kurs / o).iterdir()}
    monkeypatch.setattr(rd, "MAERKTE", [])
    netz = _Netz({"rates-2026.csv": _zins(2026, "2026-12-29"), "DIX.csv": _reihe("DIX", "2026-12-18"),
                  "BTCUSDT-fundingRate-2026-12": _funding_zip("2026-12")})     # die Datei 2027 gibt es noch nicht
    monkeypatch.setattr(requests, "Session", lambda: netz)
    out = sch.nachladen(kurs, "2026-12")
    assert "DGS10 2026-12: geladen bis 2026-12-29" in out and "BTCUSDT Funding 2026-12: geladen" in out
    assert "DIX 2026-12: erst bis 2026-12-18, nicht gespeichert" in out and "ETHUSDT Funding 2026-12: bei Binance noch nicht da" in out
    assert not (kurs / "monate" / "DIX_2026-12.csv").exists()
    netz.da.update({"rates-2026.csv": _zins(2026), "rates-2027.csv": _zins(2027, "2027-01-05"), "DIX.csv": _reihe("DIX", "2027-01-05")})
    out = sch.nachladen(kurs, "2026-12")                                     # die letzten Tage fehlten, also noch einmal
    assert "DFII10 2026-12: geladen bis 2027-01-05" in out and "DIX 2026-12: geladen bis 2027-01-05" in out
    netz.gefragt.clear()
    sch.nachladen(kurs, "2026-12")
    assert not [u for u in netz.gefragt if "treasury" in u or "DIX" in u or "BTCUSDT-fundingRate" in u]   # jetzt ist alles da
    assert {p: p.read_bytes() for o in ("fred", "krypto/funding") for p in (kurs / o).iterdir()} == fest


def test_zinsen_ohne_ein_altes_jahr_werden_nicht_gespeichert(tmp_path, monkeypatch):
    import requests

    from suche import rueckblick_daten as rd
    kurs = _kurs(tmp_path)
    monkeypatch.setattr(rd, "MAERKTE", [])
    monkeypatch.setattr(requests, "Session", lambda: _Netz({"rates-2027.csv": _zins(2027, "2027-02-26")}))
    assert "DGS2 2027-02: nicht geladen" in sch.nachladen(kurs, "2027-02")
    assert not list((kurs / "monate").iterdir())


def test_kein_abruf_bei_fred_und_nichts_von_cboe_im_kursordner(tmp_path, monkeypatch):
    """FRED verbietet Abrufe durch Programme, die Werte von Cboe werden nicht aufgehoben (suche/VORAB_schatten_reihen.yaml)."""
    import requests

    from suche import rueckblick_daten as rd
    kurs = _kurs(tmp_path)
    (kurs / "krypto" / "roh").rmdir()
    monkeypatch.setattr(rd, "MAERKTE", [])
    netz = _Netz({"VIX_History": _cboe("2027-01-04"), "VIX3M_History": _cboe("2027-01-04"), "rates-2026.csv": _zins(2026)})
    monkeypatch.setattr(requests, "Session", lambda: netz)
    sch.nachladen(kurs, "2026-12")
    assert not [u for u in netz.gefragt if "cboe" in u]
    sch.baue_arbeit(kurs, tmp_path / "arbeit")
    assert len([u for u in netz.gefragt if "cboe" in u]) == 2 and not [u for u in netz.gefragt if "fred" in u.lower()]
    assert sorted(x.name for x in (kurs / "monate").iterdir()) == [f"{n}_2026-12.csv" for n in sorted(sch.ZINS_REIHEN)]
    assert "stlouisfed" not in inspect.getsource(sch) + str(sch.lade_quellen())


@pytest.mark.parametrize("ort", ["kurs/arbeit", "kurs"])
def test_arbeitsordner_liegt_nie_im_kursordner_oder_im_repo(tmp_path, ort):
    kurs = _kurs(tmp_path)
    for ziel in (tmp_path / ort, sch.ROOT / "arbeit"):
        with pytest.raises(SystemExit, match="nicht im Kursordner"):
            sch.baue_arbeit(kurs, ziel)
    assert not (sch.ROOT / "arbeit").exists()


def test_fehlerseite_statt_reihe_wird_nicht_gespeichert(tmp_path, monkeypatch):
    import requests

    from suche import rueckblick_daten as rd
    kurs = _kurs(tmp_path)
    monkeypatch.setattr(rd, "MAERKTE", [])
    seite = "<html>Wartung</html>"
    monkeypatch.setattr(requests, "Session", lambda: _Netz({"treasury": seite, "DIX": seite, "cboe": seite, "fundingRate": "<html>"}))
    out = sch.nachladen(kurs, "2026-12")
    assert {"DGS10 2026-12: nicht geladen", "DIX 2026-12: nicht geladen"} <= set(out) and not list((kurs / "monate").iterdir())
    arbeit = tmp_path / "arbeit"
    (arbeit / "fred").mkdir(parents=True)
    (arbeit / "fred" / "VIXCLS.csv").write_text(_reihe("VIXCLS", "2026-12-30"), encoding="utf-8")   # Stand eines früheren Laufs
    (kurs / "krypto" / "roh").rmdir()
    out = sch.baue_arbeit(kurs, arbeit)
    assert {"VIXCLS": "keine neuen Werte bekommen, die Reihe fehlt im Arbeitsordner"} in out
    assert not list((arbeit / "fred").iterdir())                             # dann bricht "zaehlen" ab


def _arbeit_aus_quellen(tmp_path, monkeypatch, vix):
    import requests
    kurs = _kurs(tmp_path)
    for n in sch.ZINS_REIHEN:
        for monat, bis, wert in (("2026-11", "2026-12-02", 6.0), ("2026-12", "2027-01-04", 7.0)):
            alt, neu = (_reihe(n, b, von=v, wert=w) for v, b, w in (("2026-01-02", "2026-11-18", 5.0), ("2026-11-19", bis, wert)))
            (kurs / "monate" / f"{n}_{monat}.csv").write_text(alt + neu.split("\n", 1)[1], encoding="utf-8")
    (kurs / "monate" / "BTCUSDT-fundingRate-2026-11.zip").write_bytes(_funding_zip("2026-11"))
    (kurs / "krypto" / "roh").rmdir()                                        # keine Krypto-Kerzen in diesem Test
    monkeypatch.setattr(requests, "Session", lambda: _Netz({"VIX_History": vix, "VIX3M_History": _cboe("2027-01-04")}))
    return kurs, tmp_path / "arbeit"


def test_arbeitsordner_behaelt_die_versiegelten_werte_und_haengt_neue_tage_an(tmp_path, monkeypatch):
    vix = _cboe("2026-11-18").replace("03/04/2026,1,99,1,5.0", "03/04/2026,1,99,1,5.5")   # ein Tag anders, die Grunddatei gilt
    vix += _cboe("2027-01-04", wert=7.0).split("11/18/2026,1,99,1,7.0\n")[1]
    kurs, arbeit = _arbeit_aus_quellen(tmp_path, monkeypatch, vix)
    out = sch.baue_arbeit(kurs, arbeit)
    for n in ("VIXCLS", "DGS10"):
        w = pd.read_csv(arbeit / "fred" / f"{n}.csv", index_col=0)[n]
        assert (w[:"2026-11-18"] == 5.0).all() and (w["2026-11-19":] == 7.0).all() and w.index[-1] == "2027-01-04"
        assert w.index.is_unique and w.index.is_monotonic_increasing
        assert (arbeit / "fred" / f"{n}.csv").read_text().startswith((kurs / "fred" / f"{n}.csv").read_text())
    vol, zins = (next(z for z in out if n in z) for n in ("VIXCLS", "DGS10"))
    assert vol["VIXCLS"] == "Cboe, frisch gelesen" and (vol["gemeinsame Tage"], vol["davon anders"]) == (229, 1)
    assert zins["DGS10"] == "DGS10_2026-12.csv" and (zins["gemeinsame Tage"], zins["davon anders"]) == (229, 0)
    assert sorted(x.name for x in (arbeit / "funding").iterdir()) == [f"BTCUSDT-fundingRate-2026-{m}.zip" for m in (10, 11)]


@pytest.mark.parametrize("vix", [_cboe("2027-01-04", wert=5.1),                                         # andere Werte
                                 _cboe("2027-01-04").replace("/2026,1,99,1", "/2020,1,99,1")])           # kaum gemeinsame Tage
def test_quelle_die_nicht_zur_grunddatei_passt_bricht_ab(tmp_path, monkeypatch, vix):
    kurs, arbeit = _arbeit_aus_quellen(tmp_path, monkeypatch, vix)
    with pytest.raises(SystemExit, match="VIXCLS: die neue Quelle passt nicht"):
        sch.baue_arbeit(kurs, arbeit)
    assert not (arbeit / "fred" / "VIXCLS.csv").exists()
