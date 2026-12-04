"""Tests für suche/wechsler_vorwaerts.py (Monats-Wechsel vorwärts, suche/VORAB_wechsler_vorwaerts.yaml).
Nur erfundene Bots und Zahlen, kein echtes Ergebnis."""
import json
import os
import subprocess

import pytest

from suche import wechsler_vorwaerts as wv


def test_regeldatei_versiegelt():
    cfg = wv.check_vorab()
    assert "drei Bots" in cfg["regel"]
    assert "0,025" in cfg["urteil"]["erster_blick"]


def test_monate():
    assert wv.monat_plus("2027-01", -1) == "2026-12"
    assert wv.monat_plus("2027-12", 1) == "2028-01"
    assert wv.monate("2027-01", "2027-06") == ["2027-01", "2027-02", "2027-03", "2027-04", "2027-05", "2027-06"]


def _w(monate, standby=False, aktiv=True, einheit="R"):
    return {"monate": {m: {"summe_r": s, "trades": n} for m, (s, n) in monate.items()},
            "standby": standby, "aktiv": aktiv, "einheit": einheit}


def test_kandidaten_ausschluesse_und_wahl():
    werte = {
        "a": _w({"2026-12": (3.0, 2)}),
        "b": _w({"2026-12": (3.0, 5)}),          # gleiche Summe wie a, mehr Trades: vor a
        "c": _w({"2026-12": (9.0, 1)}, standby=True),
        "d": _w({"2026-12": (8.0, 1)}, aktiv=False),
        "e": _w({"2026-12": (7.0, 1)}, einheit="%"),
        "buendel9": _w({"2026-12": (20.0, 9)}),  # Kopierer zählt nie
        "gold-cb-long": _w({"2026-12": (6.0, 1)}),
        "f": _w({"2026-12": (-1.0, 4)}),
        "g": _w({"2026-11": (50.0, 3)}),          # kein Trade im Vormonat
        "h": _w({"2026-12": (3.0, 2)}),          # gleich wie a: Name entscheidet
    }
    kand = wv.kandidaten(werte, "2026-12")
    assert [k["bot"] for k in kand] == ["a", "b", "f", "h"]
    assert wv.waehle(kand) == ["b", "a", "h"]
    assert wv.kontrolle(kand) == ["b", "f", "a"]


def test_ergebnis_zaehlt_standby_aber_keine_nachbilder():
    werte = {"a": _w({"2027-01": (2.0, 1)}, standby=True), "v1-wachsend": _w({"2027-01": (9.0, 3)}),
             "e": _w({"2027-01": (5.0, 1)}, einheit="%"), "b": _w({"2027-02": (1.0, 1)})}
    assert wv.ergebnis(werte, "2027-01") == {"a": 2.0}


def test_bewerte_rechnet_s_a_und_zufall():
    kand = [{"bot": n, "summe_r": s, "trades": 1} for n, s in (("a", 5.0), ("b", 4.0), ("c", 3.0), ("d", 1.0))]
    zeilen = [{"monat": "2027-01", "kandidaten": kand, "ergebnis": {"a": 3.0, "b": 3.0, "c": 3.0, "d": -3.0, "x": 0.0}},
              {"monat": "2027-02", "kandidaten": kand[:2], "ergebnis": {"a": 1.0}}]
    b = wv.bewerte(zeilen, laeufe=500)
    m1, m2 = b["monate"]
    assert m1["gewaehlt"] == ["a", "b", "c"] and m1["S"] == 3.0 and m1["A"] == pytest.approx(6.0 / 5, abs=1e-4)
    assert m2["gewaehlt"] == ["a", "b"] and m2["S"] == pytest.approx(1 / 3, abs=1e-4) and m2["A"] == 1.0
    assert b["besser"] == 1 and b["summe_S"] == pytest.approx(3 + 1 / 3, abs=1e-4)
    # Zufall: Monat 1 trifft mit 1/4 die beste Dreiergruppe ohne d, Monat 2 nimmt immer a und b
    assert 0.2 < b["p"] < 0.32
    assert wv.bewerte(zeilen, laeufe=500) == b                  # gleiche Saat, gleiches Ergebnis


def test_urteil_schwellen():
    gut = {"summe_S": 10.0, "summe_A": 4.0, "besser": 4, "p": 0.02, "zahl_monate": 6}
    assert wv.urteil(gut, wv.ERSTER_BLICK)["bestanden"]
    knapp = {**gut, "p": 0.03}
    u = wv.urteil(knapp, wv.ERSTER_BLICK)
    assert not u["bestanden"] and u["weiter_zaehlen"]
    schlecht = {**gut, "p": 0.25}
    assert not wv.urteil(schlecht, wv.ERSTER_BLICK)["weiter_zaehlen"]
    assert not wv.urteil({**gut, "besser": 3}, wv.ERSTER_BLICK)["bestanden"]
    assert not wv.urteil({**gut, "summe_S": 4.0}, wv.ERSTER_BLICK)["bestanden"]
    zwoelf = {**gut, "besser": 8, "zahl_monate": 12}
    assert wv.urteil(zwoelf, wv.ZWEITER_BLICK)["bestanden"]
    assert not wv.urteil(zwoelf, wv.ZWEITER_BLICK)["weiter_zaehlen"]


def _commit(repo, datum, dateien):
    for pfad, inhalt in dateien.items():
        p = repo / pfad
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(inhalt, encoding="utf-8")
    env = {**os.environ, "GIT_AUTHOR_DATE": datum, "GIT_COMMITTER_DATE": datum, "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, env=env)
    subprocess.run(["git", "commit", "-q", "-m", datum], cwd=repo, check=True, env=env)


def _vergleich(rangliste, wunsch):
    return json.dumps({"rangliste": rangliste, "wunsch": wunsch})


def test_stand_aus_der_git_geschichte(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    ein_trade = json.dumps({"closed_utc": "2026-12-10T10:00:00", "r": 2.5}) + "\n"
    # Stand vor dem 1. Januar: x und y handelten im Dezember, z ist im Standby, w misst nur Prozent
    _commit(tmp_path, "2026-12-31T23:50:00+00:00", {
        "journal/vergleich.json": _vergleich(
            [{"id": "x", "aktiv": True, "standby": None, "monate": {"2026-12": {"trades": 3, "summe_r": 4.0}}},
             {"id": "z", "aktiv": True, "standby": "Standby seit", "monate": {"2026-12": {"trades": 1, "summe_r": 9.0}}}],
            [{"id": "y", "standby": None}, {"id": "w", "standby": None, "einheit": "%"}]),
        "journal/y/trades.jsonl": ein_trade + json.dumps({"closed_utc": None, "r": None}) + "\n",
        "journal/w/trades.jsonl": json.dumps({"closed_utc": "2026-12-11T10:00:00", "pct": 3.0}) + "\n"})
    # Nach Mitternacht kommt ein später Trade für Dezember dazu: zählt für die Wahl nicht mehr
    _commit(tmp_path, "2027-01-01T00:10:00+00:00", {
        "journal/y/trades.jsonl": ein_trade + json.dumps({"closed_utc": "2026-12-31T23:59:00", "r": 10.0}) + "\n"})
    # Stand vor dem 1. Februar: Ergebnisse im Januar
    _commit(tmp_path, "2027-01-31T22:00:00+00:00", {
        "journal/vergleich.json": _vergleich(
            [{"id": "x", "aktiv": True, "standby": None,
              "monate": {"2026-12": {"trades": 3, "summe_r": 4.0}, "2027-01": {"trades": 2, "summe_r": -1.0}}},
             {"id": "z", "aktiv": True, "standby": "Standby seit", "monate": {"2027-01": {"trades": 1, "summe_r": 1.0}}}],
            [{"id": "y", "standby": None}]),
        "journal/y/trades.jsonl": ein_trade + json.dumps({"closed_utc": "2027-01-05T10:00:00", "r": 3.0}) + "\n"})
    z = wv.zeile("2027-01", tmp_path, "main")
    assert [k["bot"] for k in z["kandidaten"]] == ["x", "y"]
    assert {k["bot"]: k["summe_r"] for k in z["kandidaten"]} == {"x": 4.0, "y": 2.5}
    assert wv.waehle(z["kandidaten"]) == ["x", "y"]
    assert z["ergebnis"] == {"x": -1.0, "z": 1.0, "y": 3.0}
    assert wv.stand("2026-12", tmp_path, "main") is None


def test_gruppen_zuordnung_der_heutigen_bots():
    assert wv.gruppe("pine-k5") == "Gold" and wv.gruppe("gold-grossbox-weiter125") == "Gold"
    assert wv.gruppe("us500-ruecksetzer") == "US-Kauf" and wv.gruppe("r5-ruecksetzer-us30") == "US-Kauf"
    assert wv.gruppe("r6-vortag-eurusd-1atr") == "Devisen" and wv.gruppe("krypto-bollinger") == "Krypto"
    assert wv.gruppe("modell-indizes") == "Indizes und Scalper" and wv.gruppe("scalp-de40") == "Indizes und Scalper"
    assert wv.gruppe("gold-buendel") is None and wv.gruppe("gold-cb-long") is None and wv.gruppe("neu-bot") is None


def test_gruppen_ergebnis_friert_mitglieder_ein():
    start = {"gold-cb": _w({}), "pine-k5": _w({}, standby=True), "r6-alt": _w({}, aktiv=False),
             "scalp-j225": _w({}, einheit="%"), "buendel9": _w({}), "williams-us": _w({}), "neu-bot": _w({})}
    ende = {**start, "gold-cb": _w({"2027-01": (2.0, 1)}), "pine-k5": _w({"2027-01": (-3.0, 4)}),
            "gold-zonen": _w({"2027-01": (9.0, 1)}),               # erst im Monat dazugekommen: zählt nicht
            "buendel9": _w({"2027-01": (5.0, 2)}), "williams-us": _w({"2027-02": (1.0, 1)})}
    e = wv.gruppen_ergebnis(start, ende, "2027-01")
    g = e["gruppen"]
    assert g["Gold"] == {"mitglieder": ["gold-cb", "pine-k5"], "summe_r": -1.0, "trades": 5, "gueltig": True,
                         "im_plus": False}
    assert g["US-Kauf"]["mitglieder"] == ["williams-us"] and not g["US-Kauf"]["gueltig"]
    assert g["US-Kauf"]["im_plus"] is None
    assert g["Devisen"]["mitglieder"] == [] and g["Indizes und Scalper"]["mitglieder"] == []
    assert e["ohne_gruppe"] == ["neu-bot"]
