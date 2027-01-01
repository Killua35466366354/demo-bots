"""Wochenplan (suche/wochenplan.py und der Kopierer wochenplan in suche/buendel_bot.py, Regeln suche/VORAB_wochenplan_bot.yaml): Prüfung der Datei von
außen, Stufen je Trade, Zählung und Sicherungen, dazu der Baukasten suche/wochen_regeln.py. Nur erfundene Konten, Pläne und Kurse."""
import copy
import json
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from suche import buendel_bot as bb
from suche import gold_karte
from suche import wochen_regeln as wr
from suche import wochenplan as wp
from tests.test_buendel_bot import BUENDEL, HAUPT, JETZT, QUELLE, BrokerV1, umgebung, v1_konto  # noqa: F401 - umgebung wirkt von selbst

REGEL = bb.lade_regel(bb.VORAB_WOCHE)
P = REGEL["plan"]
T = pd.Timestamp


def zeile(nr=1, gruppe="gold", seite="BUY", faktor=1.5, gruende=("NACHRICHT", "TREND", "UNRUHE"), leser=3, **mehr):
    return {"nr": nr, "gruppe": gruppe, "seite": seite, "faktor": faktor, "gruende": list(gruende), "leser": leser, **mehr}


def text(*zeilen, woche="2026-11-23", stand=1):
    return json.dumps({"woche": woche, "stand": stand, "entscheidungen": list(zeilen)})


def plan(*zeilen, gesehen="2026-11-22T18:00:00", **kw):
    return {"gesehen": gesehen, **wp.pruefe(text(*zeilen, **kw), P)}


# ---------- die Regeldatei ----------

def test_regel_ist_versiegelt_und_der_rahmen_ist_fest():
    from suche.runde1 import journal_lines, last_value, sha256_text
    roh = bb.VORAB_WOCHE.read_text(encoding="utf-8")
    assert last_value(journal_lines(), bb.KEY_WOCHE) == sha256_text(roh) and "KEIN Beweis" in roh
    assert REGEL["bot_id"] == bb.WOCHE_ID == wp.BOT_ID == "wochenplan" and REGEL["konto_name"] == bb.V1_KONTO_NAME == "Account 3"
    assert P["stufen"] == {"schwach": 0.5, "stark": 1.5} and P["hoechstens_je_woche"] == {"alle": 4, "stark": 2, "schwach": 2}
    assert (P["mindestens_gruende"], P["gilt_std"], P["gruppe_seite_hoechstens"], P["schluss_ab_r"]) == (3, 96, 4, -12)
    assert P["pflicht"] == {"schwach": ["NACHRICHT"], "stark": ["NACHRICHT", "TREND"]} and P["leser"] == {"von": 3, "mindestens": 2}
    assert REGEL["geld"] == {"kapital_eur": 500, "risiko_anteil": 0.01, "risiko_eur": 5, "max_risiko_faktor": 2.0}
    assert wp.montag(T(P["ab_utc"])) == T("2027-01-04") and len(REGEL["mitglieder"]) == 15
    assert len(P["vorschrift"]["sha256"]) == 64 and REGEL["buendel_auf_konto"] == ["wochenplan"]


def test_jeder_markt_der_mitglieder_gehoert_zu_genau_einer_gruppe_und_die_quellen_stimmen():
    alle = [e for x in P["gruppen"].values() for e in x["maerkte"]]
    assert len(alle) == len(set(alle)) and {e for m in REGEL["mitglieder"].values() for e in m["maerkte"]} == set(alle)
    verbund = bb.lade_regel(bb.VORAB_VERBUND)["mitglieder"]
    for bot, m in REGEL["mitglieder"].items():                                  # dieselben Dateien und Konten wie beim Verbund-Bot
        assert {k: verbund[bot][k] for k in ("datei", "feld", "konto", "maerkte")} == {k: m[k] for k in ("datei", "feld", "konto", "maerkte")}
    from suche import vergleich as vg
    regel = vg.regel_nacht()
    assert {k: regel[k] for k in REGEL["nachtgebuehr"] if k in regel} == {k: v for k, v in REGEL["nachtgebuehr"].items() if k in regel}


# ---------- die Datei von außen ----------

def test_ein_guter_plan_wird_gelesen():
    d = wp.pruefe(text(zeile(2, "us", "SELL", 0.5, ("NACHRICHT", "UMFELD", "UNRUHE"), 2), zeile(1)), P)
    assert d["woche"] == "2026-11-23" and [z["nr"] for z in d["entscheidungen"]] == [1, 2] and d["entscheidungen"][1]["faktor"] == 0.5
    assert wp.pruefe(text(), P)["entscheidungen"] == []                          # kein Eingriff ist ein gültiger Plan


@pytest.mark.parametrize("schlecht", [
    "", "kein json", "[]", "{}", text(woche="2026-11-24"), text(woche="2026-11-23T10:00:00"), text(stand=0), text(stand=True), text(stand="1"),
    text(zeile(faktor=2.0)), text(zeile(faktor=0)), text(zeile(faktor=1.0)), text(zeile(faktor="1.5")), text(zeile(faktor=True)), text(zeile(faktor=float("nan"))),
    text(zeile(gruppe="oel")), text(zeile(seite="LONG")), text(zeile(nr=0)), text(zeile(nr="1")), text(zeile(leser=1)), text(zeile(leser=4)), text(zeile(leser=None)),
    text(zeile(gruende=("NACHRICHT", "TREND"))), text(zeile(gruende=("NACHRICHT", "UMFELD", "UNRUHE"))), text(zeile(gruende=("TREND", "UMFELD", "UNRUHE"))),
    text(zeile(faktor=0.5, gruende=("TREND", "UMFELD", "UNRUHE"))), text(zeile(gruende=("NACHRICHT", "TREND", "STIMMUNG"))), text(zeile(gruende=("NACHRICHT", "TREND", "TREND"))),
    text(zeile(bemerkung="x")), text(zeile(1), zeile(1, "us")), text(zeile(1), zeile(2)), json.dumps({"woche": "2026-11-23", "stand": 1, "entscheidungen": ["x"]}),
])
def test_alles_andere_wird_abgelehnt(schlecht):
    with pytest.raises((ValueError, TypeError, KeyError)):
        wp.pruefe(schlecht, P)


def test_eine_neue_fassung_darf_nur_beenden_oder_hinzufuegen():
    erste = plan(zeile(1), zeile(2, "us", "BUY"))
    wp.passt_dazu(wp.pruefe(text(zeile(1), stand=2), P), [erste], P)                                   # 2 beendet
    wp.passt_dazu(wp.pruefe(text(zeile(1), zeile(3, "yen", "SELL", 0.5), stand=2), P), [erste], P)          # 3 dazu
    zweite = plan(zeile(1), stand=2)
    for z, stand, wort in ((zeile(1), 1, "nicht neuer"), (zeile(1, faktor=0.5), 3, "geändert"), (zeile(1, seite="SELL"), 3, "geändert"),
                           (zeile(2, "us", "BUY"), 3, "schon beendet")):
        with pytest.raises(ValueError, match=wort):
            wp.passt_dazu(wp.pruefe(text(z, stand=stand), P), [erste, zweite], P)
    naechste = wp.pruefe(text(zeile(1), woche="2026-11-30", stand=3), P)
    with pytest.raises(ValueError, match="geändert"):                                                   # jede Woche braucht neue Nummern
        wp.passt_dazu(naechste, [erste, zweite], P)
    wp.passt_dazu(wp.pruefe(text(zeile(3), woche="2026-11-30", stand=3), P), [erste, zweite], P)


def test_hoechstens_vier_je_woche_auch_mit_beendeten():
    a = plan(zeile(1), zeile(2, "us", "BUY"), zeile(3, "us", "SELL", 0.5), zeile(4, "yen", "SELL", 0.5))
    ohne = plan(stand=2)
    with pytest.raises(ValueError, match="zu viele"):
        wp.passt_dazu(wp.pruefe(text(zeile(5, "welt", "BUY", 0.5), stand=3), P), [a, ohne], P)
    with pytest.raises(ValueError, match="Stufe stark"):
        wp.passt_dazu(wp.pruefe(text(zeile(1), zeile(2, "us"), zeile(3, "yen")), P), [], P)


# ---------- welche Stufe bekommt ein Trade ----------

def test_ein_trade_bekommt_die_fassung_die_vor_ihm_da_war():
    a, b = plan(zeile(1)), plan(stand=2, gesehen="2026-11-24T08:00:00")
    f = lambda t, g="gold", s=1, w=(a, b): wp.faktor(list(w), g, s, T(t), P)                              # noqa: E731
    assert f("2026-11-22T17:59") == (1.0, None) and f("2026-11-22T18:00") == (1.5, 1)
    assert f("2026-11-23T10:00", s=-1) == (1.0, None) and f("2026-11-23T10:00", "us") == (1.0, None)
    assert f("2026-11-24T07:59") == (1.5, 1) and f("2026-11-24T08:00") == (1.0, None)                       # beendet gilt erst ab dann
    assert f("2026-11-26T18:00", w=[a]) == (1.5, 1) and f("2026-11-26T18:01", w=[a]) == (1.0, None)          # 96 Stunden ohne Kontrolle
    frisch = plan(zeile(1), gesehen="2026-11-26T08:00:00")
    assert f("2026-11-27T21:59", w=[frisch]) == (1.5, 1) and f("2026-11-27T22:00", w=[frisch]) == (1.0, None)      # Freitagabend
    assert f("2026-11-29T18:00", w=[frisch]) == (1.0, None)                                                 # die neue Woche braucht einen neuen Plan


def test_montag_der_handelswoche():
    assert wp.montag(T("2026-11-22T16:59")) == T("2026-11-16") and wp.montag(T("2026-11-22T17:00")) == T("2026-11-23")
    assert wp.montag(T("2026-11-27T21:00")) == T("2026-11-23") and wp.wochenende(T("2026-11-23")) == T("2026-11-27T22:00")


# ---------- der laufende Bot ----------

@pytest.fixture
def regel(v1_konto):                                                               # noqa: F811
    r = copy.deepcopy(REGEL)
    r["plan"]["ab_utc"] = "2026-11-16T00:00:00"
    return r


@pytest.fixture
def datei(tmp_path, monkeypatch):
    p = tmp_path / "welt" / "woche.json"
    p.parent.mkdir()
    monkeypatch.setattr(wp, "QUELLE", p)
    return p


def journal(ort, gold=None, gross=None, dax=None, zu=None):
    ort.mkdir(parents=True, exist_ok=True)
    for m in REGEL["mitglieder"].values():
        p = ort / m["datei"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    (ort / "gold-ausbruch4h/state.json").write_text(json.dumps({"trade": gold}), encoding="utf-8")
    (ort / "gold-grossbox/state.json").write_text(json.dumps({"offen": gross or []}), encoding="utf-8")
    (ort / "scalp-de40/state.json").write_text(json.dumps({"offen": dax}), encoding="utf-8")
    for bot, zeilen in (zu or {}).items():
        (ort / bot / "trades.jsonl").write_text("".join(json.dumps(z) + "\n" for z in zeilen), encoding="utf-8")
    return ort


def ein_lauf(broker, ort, regel, st=None, now=JETZT):                                # noqa: F811
    broker.uhr = now
    st, log, fertig = bb.run(broker, st or {}, now, jdir=ort, konten_daten={"haupt": HAUPT}, regel=regel, vorab=bb.VORAB_WOCHE)
    (ort / "wochenplan").mkdir(exist_ok=True)
    for name, zeilen in (("log.jsonl", log), ("trades.jsonl", fertig)):
        with open(ort / "wochenplan" / name, "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(z, default=str) + "\n" for z in zeilen)
    return json.loads(json.dumps(st, default=str)), log, fertig


def test_stark_schwach_und_normal_beim_broker(tmp_path, regel, datei):
    for faktor, gruende, soll in ((1.5, ("NACHRICHT", "TREND", "UMFELD"), 0.2), (0.5, ("NACHRICHT", "TREND", "UNRUHE"), 0.06), (None, (), 0.13)):
        datei.write_text(text(*([zeile(faktor=faktor, gruende=gruende)] if faktor else [])))
        b, ort = BrokerV1(), journal(tmp_path / f"j{faktor}")
        st, log, _ = ein_lauf(b, ort, regel, now=JETZT - timedelta(minutes=15))
        assert [x["event"] for x in log if "Plan" in x["event"]] == ["Plan gesehen"]
        b.quelle("G1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
        st, _, _ = ein_lauf(b, journal(ort, gold={"dealId": "G1"}), regel, st)
        (post,) = b.posts()
        assert post[2]["size"] == soll                                          # 7,50 €, 2,50 € oder 5 € mal 1,08 durch 40,3
        assert st["kopien"]["G1"]["plan"]["einsatz"] == (faktor or 1.0) and st["kopien"]["G1"]["plan"]["nr"] == (1 if faktor else None)


def test_ein_plan_wirkt_nie_auf_einen_trade_der_schon_offen_war(tmp_path, regel, datei):
    datei.write_text(text(zeile()))
    b = BrokerV1()
    b.quelle("G1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)                 # fünf Minuten alt, der Plan kommt erst in diesem Lauf
    st, _, _ = ein_lauf(b, journal(tmp_path / "j", gold={"dealId": "G1"}), regel)
    assert b.posts()[0][2]["size"] == 0.13 and st["kopien"]["G1"]["plan"]["einsatz"] == 1.0


def test_ein_falscher_plan_stoppt_nichts_und_der_alte_gilt_weiter(tmp_path, regel, datei):
    b, ort = BrokerV1(), journal(tmp_path / "j")
    datei.write_text(text(zeile()))
    st, _, _ = ein_lauf(b, ort, regel, now=JETZT - timedelta(minutes=45))
    datei.write_text(text(zeile(faktor=9), stand=2))
    st, log, _ = ein_lauf(b, ort, regel, st, now=JETZT - timedelta(minutes=30))
    assert [x["grund"] for x in log if x["event"] == "Plan abgelehnt"] == ["Entscheidung 1: Stufe nicht erlaubt"]
    st, log, _ = ein_lauf(b, ort, regel, st, now=JETZT - timedelta(minutes=15))
    assert not [x for x in log if "Plan" in x["event"]]                                  # einmal gemeldet reicht
    datei.unlink()
    b.quelle("G1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, _, _ = ein_lauf(b, journal(ort, gold={"dealId": "G1"}), regel, st)
    assert st["kopien"]["G1"]["plan"]["einsatz"] == 1.5 and len(st["plaene"]) == 1
    datei.write_bytes(b"\xff\xfe\x00")                                                 # kein Text
    ein_lauf(b, ort, regel, st, now=JETZT + timedelta(minutes=15))


def test_hoechstens_vier_volle_einsaetze_je_gruppe_und_seite(tmp_path, regel, datei):
    b = BrokerV1()
    lauf = bb.Lauf(b, {}, JETZT, regel)
    k = {"epic": "GOLD", "richtung": 1, "risiko_eur": 6.0}
    e = lambda seite=1, epic="GOLD", anteil=1.0: lauf.einsatz.einsatz({"dealId": "X", "anteil": anteil}, epic, seite, T(JETZT.replace(tzinfo=None)), 0.1, None, {})  # noqa: E731
    lauf.st["plaene"] = [plan(zeile())]
    assert e()["ziel_eur"] == 7.5 and e(anteil=1 / 3)["ziel_eur"] == 2.5
    lauf.st["kopien"] = {str(i): dict(k) for i in range(2)}
    assert e()["ziel_eur"] == 7.5 and e()["platz_eur"] == 8.0
    lauf.st["kopien"]["2"] = {**k, "risiko_eur": 3.0}
    assert e()["ziel_eur"] == 5.0                                                 # kleiner, passt noch zur Hälfte
    lauf.st["kopien"]["3"] = {**k, "risiko_eur": 3.0}
    assert "Grenze für gold Kauf" in e()["grund"] and e(-1)["ziel_eur"] == 5.0 and e(epic="US500")["ziel_eur"] == 5.0
    assert "zu keiner Gruppe" in e(epic="SILVER")["grund"]


def test_vor_dem_start_und_nach_dem_ende_keine_kopie(tmp_path, regel, datei):
    for ab, ende in (("2026-11-23T15:01:00", "2027-11-23T00:00:00"), ("2026-11-16T00:00:00", "2026-11-23T15:00:00")):
        regel["plan"].update(ab_utc=ab, ende_utc=ende)
        b = BrokerV1()
        b.quelle("G1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
        st, _, _ = ein_lauf(b, journal(tmp_path / ab[:10] / ende[:4], gold={"dealId": "G1"}), regel)
        assert not b.posts() and st["gesehen"]["G1"]["grund"].startswith("zählt vom")


def fertig(deal, auf, r, seite=1, **mehr):
    return {"dealId": deal, "epic": "GOLD", "richtung": seite, "r": r, "gebuehr_r": 0.0, "opened_utc": auf, "closed_utc": "2026-11-23T14:00:00", **mehr}


def test_gezaehlt_wird_jeder_trade_der_quellen_auch_ohne_kopie(tmp_path, regel, datei):
    datei.write_text(text(zeile(), zeile(2, "gold", "SELL", 0.5)))
    b, ort = BrokerV1(), journal(tmp_path / "j")
    st, _, _ = ein_lauf(b, ort, regel, now=JETZT - timedelta(hours=10))
    journal(ort, zu={"gold-ausbruch4h": [fertig("A", "2026-11-23T04:00:00", 1.0), fertig("B", "2026-11-23T06:00:00", 2.0),
                                        fertig("C", "2026-11-23T07:00:00", -1.0, -1), fertig("D", "2026-11-23T08:00:00", None)]})
    st, log, _ = ein_lauf(b, ort, regel, st)
    gez = {x["deal"]: (x["faktor"], x["nr"]) for x in log if x["event"] == "gezählt"}
    assert gez == {"B": (1.5, 1), "C": (0.5, 2)}                                          # A war vor dem ersten Lauf des Bots offen
    assert st["plan"]["trades"] == 2 and st["plan"]["mit_plan_r"] == 2.5 and st["plan"]["ohne_plan_r"] == 1.0 and st["plan"]["verteilung_r"] == 1.5
    assert st["plan"]["jetzt"]["stufen"] == {"gold BUY": 1.5, "gold SELL": 0.5}
    st, log, _ = ein_lauf(b, ort, regel, st, now=JETZT + timedelta(minutes=15))
    assert not [x for x in log if x["event"] == "gezählt"]                                   # nie doppelt
    journal(ort, zu={"gold-ausbruch4h": [fertig("B", "2026-11-23T06:00:00", 1.0), fertig("C", "2026-11-23T07:00:00", -1.0, -1)]})
    st, _, _ = ein_lauf(b, ort, regel, st, now=JETZT + timedelta(minutes=30))
    assert st["plan"]["mit_plan_r"] == 1.0                                                 # ein berichtigter Schlusskurs zählt nach


def test_bilanz_belohnt_nicht_wer_nur_mehr_einsetzt():
    buch = [{"deal": str(i), "r": r} for i, r in enumerate((3.0, -1.0, 2.0, -1.0))]
    alle = lambda *f: wp.bilanz([{"deal": str(i), "faktor": x, "nr": 1 if x != 1 else None} for i, x in enumerate(f)], buch)     # noqa: E731
    assert alle(1.5, 1.5, 1.5, 1.5)["verteilung_r"] == 0 and alle(1.5, 1.5, 1.5, 1.5)["mit_plan_r"] == 4.5
    assert alle(1.5, 0.5, 1.5, 0.5)["verteilung_r"] == 3.5 and alle(0.5, 1.5, 0.5, 1.5)["verteilung_r"] == -3.5
    assert alle(1.5, 1, 1, 1)["je_entscheidung"] == {"1": {"trades": 1, "mehr_als_ohne_plan_r": 1.5}} and wp.bilanz([], buch) == {"trades": 0}


def test_die_sicherung_schaltet_den_plan_fuer_immer_ab(tmp_path, regel, datei):
    datei.write_text(text(zeile()))
    b, ort = BrokerV1(), journal(tmp_path / "j")
    st, _, _ = ein_lauf(b, ort, regel, now=JETZT - timedelta(hours=10))
    verloren = [fertig(f"V{i}", "2026-11-23T06:00:00", -1.0) for i in range(24)]
    st, log, _ = ein_lauf(b, journal(ort, zu={"gold-ausbruch4h": verloren[:23]}), regel, st, now=JETZT - timedelta(minutes=30))
    assert "plan_aus" not in st and st["plan"]["mit_plan_r"] - st["plan"]["ohne_plan_r"] == -11.5
    st, log, _ = ein_lauf(b, journal(ort, zu={"gold-ausbruch4h": verloren}), regel, st, now=JETZT - timedelta(minutes=15))
    assert [x["event"] for x in log if x["event"] == "Plan aus"] and "-12.0 R" in st["plan_aus"]["grund"] and "aus" in st["plan"]["jetzt"]
    b.quelle("G1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, _, _ = ein_lauf(b, journal(ort, gold={"dealId": "G1"}, zu={"gold-ausbruch4h": verloren}), regel, st)
    assert st["kopien"]["G1"]["plan"]["einsatz"] == 1.0 and b.posts()[0][2]["size"] == 0.13


def test_gross_box_in_zwei_stuecken_und_die_karte(tmp_path, regel, datei):
    datei.write_text(text(zeile()))
    b, ort = BrokerV1(), journal(tmp_path / "j")
    st, _, _ = ein_lauf(b, ort, regel, now=JETZT - timedelta(minutes=15))
    auf = {"richtung": 1, "dist": 40.0, "size_geplant": 0.3, "opened_utc": (JETZT - timedelta(minutes=5)).strftime(bb.FMT),
           "teile": [{"dealId": "B1", "size": 0.1, "offen": True}, {"dealId": "B2", "size": 0.2, "offen": True}]}
    b.quelle("B1", epic="GOLD", level=4000.3, stop=3960.0, ziel=4040.0)
    b.quelle("B2", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, _, _ = ein_lauf(b, journal(ort, gross=[auf]), regel, st)
    assert [p[2]["size"] for p in b.posts()] == [0.06, 0.13] and gold_karte.offene_trades(st, "plan") == {"B1"}
    b.kurs["GOLD"] = 4040.6
    b.pos[QUELLE].clear()
    st, _, zu = ein_lauf(b, journal(ort), regel, st, now=JETZT + timedelta(minutes=15))
    assert len(zu) == 2 and all(k["plan"]["einsatz"] == 1.5 for k in zu)
    karte = bb.cockpit(st, zu, regel, bb.VORAB_WOCHE)
    assert karte["zusammenfassung"]["trades"] == 1 and karte["zusammenfassung"]["summe_r"] == pytest.approx(1.5, abs=0.02) and karte["plan"] == st["plan"]


def test_echtes_journal_ist_lesbar():
    """Jeder fertige Trade der 15 Bots im echten Journal zählt, sonst fehlt er still in der Bilanz."""
    buch = wp.buch_lesen(bb.J, REGEL["mitglieder"], P)
    for bot, m in REGEL["mitglieder"].items():
        ordner = (bb.J / m["datei"]).parent
        pfad = bb.J / "gold-trades.jsonl" if ordner == bb.J else ordner / "trades.jsonl"
        roh = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()] if pfad.exists() else []
        assert sum(x["bot"] == bot for x in buch) == len([t for t in roh if t.get("r") is not None]), bot


def test_startkarte_im_journal():
    karte = json.loads((bb.J / "wochenplan.json").read_text(encoding="utf-8"))
    assert karte["bot"] == "wochenplan" and karte["vorab"] == "suche/VORAB_wochenplan_bot.yaml" and karte["vorab_ok"]
    assert karte["mitglieder"] == list(REGEL["mitglieder"]) and karte["konto"] == "Account 3" and BUENDEL not in json.dumps(karte)


def test_die_karte_zaehlt_die_tage_erst_ab_dem_start_der_regeldatei():
    karte = lambda start: bb.cockpit({"start": start}, [], REGEL, bb.VORAB_WOCHE)["start"]                     # noqa: E731
    assert karte("2026-12-25T13:50:31") == "2027-01-03T17:00:00" and karte("2027-01-05T08:00:00") == "2027-01-05T08:00:00" and karte(None) is None
    v1 = bb.lade_regel(bb.VORAB_KARTE)
    assert bb.cockpit({"start": "2026-12-25T12:34:59"}, [], v1, bb.VORAB_KARTE)["start"] == "2026-12-25T12:34:59"      # ohne ab_utc wie bisher


def test_workflow_holt_nur_eine_datei_und_nie_code():
    w = (bb.ROOT / ".github/workflows/demo-bots.yml").read_text(encoding="utf-8")
    assert ("git fetch -q --depth 1 origin welt/woche && git show FETCH_HEAD:woche.json | head -c 60000 > .welt/woche.json "
            "|| rm -f .welt/woche.json") in w
    assert w.count("origin welt/woche") == 1 and P["zweig"] == "welt/woche" and wp.QUELLE.name == "woche.json" and wp.QUELLE.parent.name == ".welt"


# ---------- der Baukasten für Wochen-Ideen auf dem Papier ----------

def stunden(wochen=16, trend=0.0, seed=1):
    zeit = pd.date_range("2026-08-03", periods=24 * 7 * wochen, freq="h")
    zeit = zeit[(zeit + pd.Timedelta(hours=2)).weekday < 5]
    weg = np.random.default_rng(seed).normal(trend, 2e-3, len(zeit)).cumsum()
    c = 100 * np.exp(weg)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0005, "low": np.minimum(o, c) * 0.9995, "close": c}, index=zeit)


def test_wochen_ideen_kennen_die_zukunft_nicht():
    st = stunden()
    mo = T("2026-10-26")

    def rechne(x):
        _, atr, trend = wr.tage_und_atr(x)
        sig = wr.signale(x, atr)
        return {(e, d): wr.woche(x, atr, trend, sig, mo, e, d, mit_trend=False) for e in wr.EINSTIEGE for d in (1, -1)}

    alt = rechne(st)
    assert any(i is not None for i in alt.values())
    for k, i in alt.items():
        if i is None:
            continue
        neu = st.copy()
        neu.iloc[i + 1:] = (neu.iloc[i + 1:] * 1.7).to_numpy()                               # alles nach der Kerze des Einstiegs ist anders
        assert rechne(neu)[k] == i and mo - pd.Timedelta(days=1) <= st.index[i] <= wr.freitag(mo)


def test_wochen_idee_stop_und_laufen_lassen():
    n = 200
    zeit = pd.date_range("2026-10-25 22:00", periods=n, freq="h")
    c = np.r_[np.linspace(100, 110, 60), np.linspace(110, 100, n - 60)]
    st = pd.DataFrame({"open": np.r_[c[0], c[:-1]], "high": c + 0.1, "low": c - 0.1, "close": c}, index=zeit)
    gut, schlecht = wr.simuliere(st, 1, 1, 2.0), wr.simuliere(st, 1, -1, 2.0)
    assert gut["r_roh"] > 1 and schlecht["r_roh"] < 0 and schlecht["grund"] == "stop"
