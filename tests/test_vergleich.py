"""Vergleich der Demo-Profite und Aufstiegs-Check (suche/vergleich.py, suche/VORAB_aufstieg.yaml)."""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import vergleich as vg

REGEL = yaml.safe_load(open("suche/VORAB_aufstieg.yaml", encoding="utf-8"))["aufstieg"]


def _t(rs):
    t0 = pd.Timestamp("2027-01-01 15:00")
    return [{"r": r, "pnl_eur": r * 2, "closed_utc": (t0 + pd.Timedelta(days=i)).isoformat()} for i, r in enumerate(rs)]


def test_rule_is_registered_in_protocol():
    assert vg.regel() == REGEL, "Prüfsumme von VORAB_aufstieg.yaml fehlt im Protokoll oder ist veraltet"


def test_kennzahlen_drawdown_and_profit_factor():
    z = vg.kennzahlen(_t([1, -1, -1, 2, -0.5]))
    assert z["trades"] == 5 and z["gewonnen"] == 2 and z["summe_r"] == 0.5
    assert z["pf_r"] == round(3 / 2.5, 2) and z["rueckgang_r"] == 2.0 and z["eur"] == 1.0
    assert vg.kennzahlen(_t([1, 2]))["pf_r"] is None          # ohne Verlust: hoch


def test_single_needs_40_trades_and_all_hurdles():
    e = REGEL["einzeln"]
    assert vg.pruefe(_t([1] * 39), e, 3)["status"] == "sammelt"
    gut = [1.0, -1.0, 1.0] * 14                                  # 42 Trades, Gewinnfaktor 2
    assert vg.pruefe(_t(gut), e, 6)["status"] == "reif"
    p = vg.pruefe(_t(gut), e, 0.5)
    assert p["status"] == "nicht_reif" and "Rückgang" in p["text"]
    spaet_schlecht = [1.0] * 25 + [-1.0, -1.0, 0.5] * 5         # vorne Glück, die neuere Hälfte verliert
    p = vg.pruefe(_t(spaet_schlecht), e, 30)
    assert p["status"] == "nicht_reif" and "neuere Hälfte" in p["text"]
    p = vg.pruefe(_t([1.0, -1.0] * 20), e, 30)                    # Gewinnfaktor 1,0
    assert p["status"] == "nicht_reif" and "Gewinnfaktor" in p["text"]


def test_kombi_needs_60_trades():
    k = REGEL["kombi"]
    assert vg.pruefe(_t([1.0, -1.0, 1.0] * 19), k)["status"] == "sammelt"      # 57 Trades
    assert vg.pruefe(_t([1.0, -1.0, 1.0] * 20), k)["status"] == "reif"


def test_report_ranks_live_bots_and_kombi_only_holds_kept_strategies():
    v = vg.vergleich(datetime(2026, 11, 7, 8, 0, tzinfo=timezone.utc))
    aus = yaml.safe_load(open("suche/auswahl.yaml", encoding="utf-8"))["auswahl"]
    ids = [b["id"] for b in v["rangliste"]]
    zu = json.load(open("journal/konten.json", encoding="utf-8")).get("zuordnung") or {}
    # Eine neu behaltene Strategie steht erst in der Rangliste, wenn ersatz() ihr ein Konto gegeben hat (nächster Lauf).
    assert vg.GOLD in ids and {b for b in aus["behalten"] if b in zu} <= set(ids)
    assert [b["rang"] for b in v["rangliste"]] == list(range(1, len(ids) + 1))
    aktiv = [b["aktiv"] for b in v["rangliste"]]
    assert aktiv == sorted(aktiv, reverse=True)                 # aktive Bots zuerst
    assert set(v["kombi"]["mitglieder"]) | {d["id"] for d in v["kombi"]["draussen"]} <= set(aus["behalten"])
    assert v["regel_aufstieg"] == "festgelegt"
    assert all(b["aufstieg"]["status"] in ("sammelt", "nicht_reif", "reif") for b in v["rangliste"]
               if b["aktiv"] and b["gruppe"] not in ("messung", "zwilling"))
    # Zwillinge haben ihren eigenen Stand nach suche/VORAB_zwilling.yaml (suche/zwilling.stand), auch wenn sie nach der
    # Regel früh enden. So endete der Groß-Box-Zwilling am 11.12.2026 nach 25 Trades (Gewinnfaktor unter 0,6).
    zw_status = ("sammelt", "frist", "reif", "frueh_ende", "nicht_besser", "beendet", "keine_regel")
    for b in v["rangliste"]:
        if b["gruppe"] == "zwilling":
            assert b["aufstieg"]["status"] in zw_status
            assert b["aktiv"] or b["aufstieg"]["status"] == "beendet"       # nur mit ende_utc nicht mehr aktiv
    # Mess-Zeile "Gold nur Long" (suche/VORAB_messbots.yaml): nur C-Trades, nie ein Aufstieg, nie in der Kombi
    gl = next(b for b in v["rangliste"] if b["id"] == vg.GOLD_LONG)
    g = next(b for b in v["rangliste"] if b["id"] == vg.GOLD)
    assert gl["gruppe"] == "messung" and gl["aufstieg"]["status"] == "messung" and gl["ist"]["trades"] <= g["ist"]["trades"]
    assert vg.GOLD_LONG not in v["kombi"]["mitglieder"]
    assert vg.GOLD_START == "2026-11-03T09:05:00"               # fürs Urteil zählt nur die jetzige Regel (1-ATR-Stop)
    assert all(b["aufstieg"] is None for b in v["rangliste"] if not b["aktiv"] and b["gruppe"] != "zwilling")
    assert "| # | Strategie |" in vg.text(v) and v["tag"] == "2026-11-07"


def _echtgeld_staende(v: dict) -> list[dict]:
    """Alle Stände, bei denen "reif" den Schritt zu echtem Geld meint. Ein Zwilling ist "reif", wenn er sein Original auf
    Demo ersetzen darf (suche/VORAB_zwilling.yaml). Er steigt nie auf und hat darum nie eine Zeile zum Glück."""
    zwl = [b["aufstieg"] for b in v["rangliste"] if b["gruppe"] == "zwilling" and b.get("aufstieg")]
    assert not any("glueck" in a for a in zwl)
    return ([b["aufstieg"] for b in v["rangliste"] + v["wunsch"] if b.get("aufstieg") and b.get("gruppe") != "zwilling"]
            + [v["kombi"]["aufstieg"], v["gruppe"]["aufstieg"]])


def test_wunsch_bots_stehen_in_eigener_gruppe_und_nie_in_rangliste_oder_kombi():
    from suche import mitnutzer as mn
    v = vg.vergleich(datetime(2026, 11, 11, 8, 0, tzinfo=timezone.utc))
    w = {b["id"]: b for b in v["wunsch"]}
    from suche import zwilling as zw
    zwillinge = set(zw.eintraege())             # sie stehen mit ihrem eigenen Stand in der Rangliste, nie doppelt
    assert set(w) == {b["bot"] for b in mn.aktive()} - zwillinge and v["wunsch_fehler"] is None
    assert zwillinge <= {b["id"] for b in v["rangliste"] if b["gruppe"] == "zwilling"}
    assert {"pine-k5", "scalp-us100", "scalp-de40", "scalp-j225", "gold-praezise", "gold-grossbox"} <= set(w)
    assert "gold-staffel" not in w              # öffnet seit 25.12.2026 nichts Neues (Kirons Wort), zählt nur noch in der Gruppe
    assert "pine-tp3" not in w                  # seit 22.11.2026 abgeschaltet (Kirons Wort), zählt nur noch in der Gruppe
    assert not set(w) & {b["id"] for b in v["rangliste"]}
    assert not set(w) & (set(v["kombi"]["mitglieder"]) | {d["id"] for d in v["kombi"]["draussen"]})
    for bid, b in w.items():
        p = vg.J / bid / "trades.jsonl"
        n = sum(1 for z in p.read_text(encoding="utf-8").splitlines() if z.strip()) if p.exists() else 0
        assert b["ist"]["trades"] <= n and b["konto"] and b["vorab"], bid
    t = vg.text(v)
    assert "## Auf Kirons Wunsch" in t and "Pine-Gold Hand auf Account 5" in t and "suche/VORAB_scalping_opens.yaml" in t
    assert "Der Gold-Bot zählt hier ab 2026-11-03 09:05 UTC" in t
    # die Dateien hängen weiter nur vom Tag und den Trades ab, nicht von der Uhrzeit des Laufs
    assert vg.vergleich(datetime(2026, 11, 11, 20, 0, tzinfo=timezone.utc)) == v


def test_wunsch_gruppe_haelt_den_vergleich_nie_auf(monkeypatch):
    from suche import mitnutzer as mn

    def kaputt():
        raise RuntimeError("Bot-Code fehlt")
    monkeypatch.setattr(mn, "aktive", kaputt)
    v = vg.vergleich(datetime(2026, 11, 11, 8, 0, tzinfo=timezone.utc))
    assert v["wunsch"] == [] and "nicht lesbar" in v["wunsch_fehler"] and v["rangliste"]
    assert "ließ sich nicht lesen" in vg.text(v)


def test_bots_ohne_stop_zaehlen_in_prozent():
    # Nikkei-Scalper (scalp-j225): kein Stop, darum kein R, nur Prozent vom Kurs; vorher stand er mit 0 Trades da
    ohne_r = [{"pct": 0.03, "pnl_eur": 0.01, "closed_utc": "2026-11-12T06:33:30"},
              {"pct": -0.05, "closed_utc": "2026-11-13T06:33:30"}, {"pct": None, "opened_utc": "2026-11-14T06:00:00"}]
    assert vg._einheit(ohne_r) == "pct"
    z = vg.kennzahlen(ohne_r, "pct")
    assert z["trades"] == 2 and z["summe_r"] == -0.02 and z["pf_r"] == 0.6 and z["gewonnen"] == 1
    mit_r = [{"r": -1.0, "pct": -0.3, "closed_utc": "2026-11-11T09:18:36"}, {"pct": 0.1, "closed_utc": "2026-11-12"}]
    assert vg._einheit(mit_r) == "r" and vg._einheit([]) == "r"
    v = vg.vergleich(datetime(2026, 11, 14, 8, 0, tzinfo=timezone.utc))
    assert all(b["einheit"] in ("R", "%") for b in v["wunsch"])


# ---- Aufstieg für alle Bots (suche/VORAB_aufstieg_alle.yaml, Kirons Wahl vom 18.11.2026 "2 Monate und 100 Trades") ----
ALLE = yaml.safe_load(open("suche/VORAB_aufstieg_alle.yaml", encoding="utf-8"))["aufstieg_alle"]
Z = ALLE["zeit"]
START = "2027-01-01"                                             # erster Trade von _t()
TAG = pd.Timestamp("2027-04-20")                                 # 109 Tage nach START, alle Trades von _t() bis 102 davor


def _td(paare):
    """Trades als (R, Tag nach START)."""
    t0 = pd.Timestamp("2027-01-01 15:00")
    return [{"r": r, "closed_utc": (t0 + pd.Timedelta(days=d)).isoformat()} for r, d in paare]


def test_regel_alle_ist_versiegelt_und_haelt_kirons_wahl():
    assert vg.regel_alle() == ALLE, "Prüfsumme von VORAB_aufstieg_alle.yaml fehlt im Protokoll oder ist veraltet"
    assert vg.regel() == REGEL                                   # die alte Datei bleibt versiegelt und unverändert
    for teil, pf in (("einzeln_kern", 1.2), ("einzeln", 1.3), ("kombi", 1.2), ("gruppe", 1.3)):
        assert ALLE[teil]["ab_trades"] == 100 and ALLE[teil]["pf_mindestens"] == pf, teil
        assert ALLE[teil]["zweite_haelfte_pf_mindestens"] == 1.0 and ALLE[teil]["summe_r_ueber"] == 0, teil
    assert Z["mindestens_tage"] == 61 and Z["letzte_tage"] == 61 and Z["summe_letzte_tage_ueber"] == 0
    aus = yaml.safe_load(open("suche/auswahl.yaml", encoding="utf-8"))["auswahl"]
    assert set(ALLE["kern"]) == set(aus["behalten"])              # genau die sechs Kern-Bots
    assert set(ALLE["kern"]) <= set(ALLE["gruppe"]["mitglieder"])
    assert set(ALLE["gruppe"]["gold"]) <= set(ALLE["gruppe"]["mitglieder"])
    mess = set(json.load(open("journal/konten.json", encoding="utf-8")).get("messung") or {})
    assert not mess & set(ALLE["gruppe"]["mitglieder"]) and vg.GOLD_LONG not in ALLE["gruppe"]["mitglieder"]


def test_einzeln_braucht_100_trades_und_61_tage():
    e = ALLE["einzeln"]
    gut = [1.0, -1.0, 1.0] * 34                                  # 102 Trades, Gewinnfaktor 2
    p = vg.pruefe(_t(gut[:99]), e, None, "r", Z, START, TAG)
    assert p["status"] == "sammelt" and p["text"] == "99 von 100 Demo-Trades, 109 von 61 Tagen"
    assert vg.pruefe(_t(gut), e, None, "r", Z, START, TAG)["status"] == "reif"
    p = vg.pruefe(_t(gut), e, None, "r", Z, "2027-02-19", TAG)    # 100 Trades, aber erst 60 Tage
    assert p["status"] == "sammelt" and p["text"] == "102 von 100 Demo-Trades, 60 von 61 Tagen"
    assert vg.pruefe(_t(gut), e, None, "r", Z, "2027-02-18", TAG)["status"] == "reif"   # genau 61 Tage reichen
    assert vg.pruefe(_t(gut), e, None, "r", Z, None, TAG)["status"] == "sammelt"         # ohne Start kein Aufstieg


def test_kern_braucht_1_2_alle_anderen_1_3():
    knapp = [1.25, -1.0] * 51                                    # 102 Trades, Gewinnfaktor 1,25
    assert vg.pruefe(_t(knapp), ALLE["einzeln_kern"], 30, "r", Z, START, TAG)["status"] == "reif"
    p = vg.pruefe(_t(knapp), ALLE["einzeln"], 30, "r", Z, START, TAG)
    assert p["status"] == "nicht_reif" and "unter 1.3" in p["text"]


def test_die_letzten_61_tage_muessen_im_plus_sein():
    e = ALLE["einzeln"]
    gut = list(zip([1.0, -1.0, 1.0] * 34, range(102)))           # Tag 0 bis 101, Gewinnfaktor 2
    spaet = gut + [(-1.0, 150), (-1.0, 151), (-1.0, 152)]         # danach nur noch drei Verluste
    tag = pd.Timestamp("2027-06-20")                             # 170 Tage nach START, die letzten 61 ab Tag 109
    p = vg.pruefe(_td(spaet), e, None, "r", Z, START, tag)
    assert p["status"] == "nicht_reif" and p["text"] == "letzte 61 Tage -3.00 R nicht über 0"
    p = vg.pruefe(_td(gut), e, None, "r", Z, START, tag)           # gar kein Trade in den letzten 61 Tagen
    assert p["status"] == "nicht_reif" and "letzte 61 Tage +0.00 R" in p["text"]
    assert vg.pruefe(_td(spaet + [(4.0, 160)]), e, None, "r", Z, START, tag)["status"] == "reif"
    assert vg.pruefe(_td(spaet), e)["status"] == "reif"          # die alte Regel ohne Zeit hätte ihn durchgelassen


def test_einzeln_rechnet_auch_in_prozent():
    t0 = pd.Timestamp("2027-01-01 15:00")
    tr = [{"pct": x, "r": None, "closed_utc": (t0 + pd.Timedelta(days=i)).isoformat()}
          for i, x in enumerate([0.4, -0.2, 0.3] * 34)]
    assert vg.pruefe(tr, ALLE["einzeln"], None, "pct", Z, START, TAG)["status"] == "reif"
    assert vg.pruefe(tr, ALLE["einzeln"], None, "r", Z, START, TAG)["status"] == "sammelt"  # ohne R zählt er in R nicht


def _g(**mitglieder):
    g = dict(ALLE["gruppe"])
    g["mitglieder"] = list(mitglieder)
    g["gold"] = [m for m in mitglieder if m.startswith("gold")]
    return g, {m: _t(rs) for m, rs in mitglieder.items()}


def test_gruppe_braucht_100_trades_61_tage_und_nicht_nur_ein_starkes_mitglied():
    g, tr = _g(a=[1.0, -1.0, 1.0] * 20, b=[1.0, -1.0, 1.0] * 14)          # 102 Trades, beide gut
    p = vg.pruefe_gruppe(tr, g, Z, START, TAG)
    assert p["aufstieg"]["status"] == "reif" and p["ist"]["trades"] == 102 and not p["draussen"]
    assert vg.pruefe_gruppe(tr, g, Z, "2027-03-01", TAG)["aufstieg"]["status"] == "sammelt"   # erst 50 Tage
    g, tr = _g(a=[1.0, -1.0, 1.0] * 20, b=[1.0, -1.0, 1.0] * 13)          # 99 Trades
    assert vg.pruefe_gruppe(tr, g, Z, START, TAG)["aufstieg"]["status"] == "sammelt"
    # a trägt alles, b verliert (Gewinnfaktor 0,81, bleibt drin, weil unter 20 Trades): ohne a nicht über 1,0
    g, tr = _g(a=[3.0, -1.0] * 45, b=[0.9, -1.0] * 9 + [-1.0])
    p = vg.pruefe_gruppe(tr, g, Z, START, TAG)
    assert p["bestes"] == "a" and p["aufstieg"]["status"] == "nicht_reif" and "ohne ihr bestes Mitglied" in p["aufstieg"]["text"]


def test_gruppe_mitglied_faellt_heraus_und_dann_gilt_1_4():
    schwach = [1.0, -1.0, -1.0] * 8                                          # 24 Trades, Gewinnfaktor 0,5
    g, tr = _g(a=[1.35, -1.0] * 30, b=[1.35, -1.0] * 30, c=schwach)          # Rest: Gewinnfaktor 1,35
    p = vg.pruefe_gruppe(tr, g, Z, START, TAG)
    assert [d["id"] for d in p["draussen"]] == ["c"] and p["mitglieder"] == ["a", "b"]
    assert p["aufstieg"]["status"] == "nicht_reif" and "unter 1.4" in p["aufstieg"]["text"]
    g, tr = _g(a=[1.35, -1.0] * 30, b=[1.35, -1.0] * 30)                     # ohne Ausfall reicht 1,35
    assert vg.pruefe_gruppe(tr, g, Z, START, TAG)["aufstieg"]["status"] == "reif"
    g, tr = _g(a=[1.25, -1.0] * 30, b=[1.25, -1.0] * 30)                     # 1,25 reicht der Gruppe nie
    assert vg.pruefe_gruppe(tr, g, Z, START, TAG)["aufstieg"]["status"] == "nicht_reif"


def test_gruppe_zaehlt_alle_gold_bots_als_ein_mitglied():
    gold = [2.0, -1.0] * 25                                                  # je 50 Trades, +25 R
    rest = [1.0, -1.05] * 25                                                 # 50 Trades, knapp unter 1,0
    g, tr = _g(gold_a=gold, gold_b=gold, x=rest)
    p = vg.pruefe_gruppe(tr, g, Z, START, TAG)
    assert p["bestes"] == "gold" and p["aufstieg"]["status"] == "nicht_reif"
    g["gold"] = []                                                           # zählten sie einzeln, bliebe Gold im Rest
    assert vg.pruefe_gruppe(tr, g, Z, START, TAG)["aufstieg"]["status"] == "reif"


def test_vergleich_nutzt_100_trades_und_61_tage_fuer_alle():
    v = vg.vergleich(datetime(2026, 11, 18, 21, 0, tzinfo=timezone.utc))
    assert v["regel_aufstieg_alle"] == "festgelegt"
    for b in v["rangliste"] + v["wunsch"]:
        if b.get("gruppe") in ("messung", "zwilling") or not b.get("aktiv", True):
            continue
        a = b["aufstieg"]
        assert a["status"] in ("sammelt", "nicht_reif", "reif"), b["id"]
        assert a["status"] != "sammelt" or ("von 100 Demo-Trades" in a["text"] and "von 61 Tagen" in a["text"]), b["id"]
    # der Verbund-Bot misst nur, er ist der einzige Bot auf Kirons Wunsch ohne Weg zu echtem Geld
    (vb,) = [b for b in v["wunsch"] if b.get("gruppe") == "messung"]
    assert vb["id"] == "verbund" and vb["aufstieg"]["status"] == "messung" and vb["einheit"] == "%"
    k = v["kombi"]["aufstieg"]
    assert k["status"] != "sammelt" or "von 100 Demo-Trades" in k["text"]
    g = v["gruppe"]
    assert g["fest"] == len(ALLE["gruppe"]["mitglieder"]) and g["aufstieg"]["status"] in ("sammelt", "nicht_reif", "reif")
    assert set(g["mitglieder"]) | {d["id"] for d in g["draussen"]} <= set(ALLE["gruppe"]["mitglieder"])
    t = vg.text(v)
    assert "**Gruppe aller Bots (" in t and "| Aufstieg |" in t and "61 Tage" in v["hinweis"]
    assert vg.vergleich(datetime(2026, 11, 18, 8, 0, tzinfo=timezone.utc)) == v       # hängt nur vom Tag ab


def test_neuere_haelfte_steht_schon_vor_100_trades_da_und_ist_der_schnitt_der_huerde():
    trades = _t([1.0, 1.0, 1.0, -1.0, 0.5])
    h = vg.neuere_haelfte(trades)
    assert h["trades"] == 3 and h["summe_r"] == 0.5 and h["pf_r"] == 1.5      # ab der Hälfte, der mittlere zählt zur neueren
    assert vg.neuere_haelfte([]) == vg.kennzahlen([])
    assert vg.neuere_haelfte([{"pct": 1.0}, {"pct": -2.0}], "pct")["pf_r"] == 0.0
    # Auch auf den echten Journalen: Anzeige und Hürde nehmen denselben Schnitt, je Bot auf den gezählten Trades
    echt = {}
    v = vg.vergleich(sammeln=echt)
    for bid, ts in echt["gruppe"].items():
        mit_r = [t for t in ts if t.get("r") is not None]
        assert vg.neuere_haelfte(ts) == vg.kennzahlen(mit_r[len(mit_r) // 2:]), bid
    for b in v["wunsch"] + v["rangliste"]:
        h = b.get("neuere_haelfte")
        if b.get("gruppe") in ("messung", "zwilling") or b.get("aktiv") is False:
            assert h is None, f"{b['id']}: pruefe läuft hier nicht"
        else:
            assert 0 <= h["trades"] <= (b["ist"]["trades"] + 1) // 2, b["id"]
    s = v["gruppe"]["streng"]
    for x in (v["kombi"], v["gruppe"], s):
        assert x["neuere_haelfte"]["trades"] == x["ist"]["trades"] - x["ist"]["trades"] // 2


def test_ohne_siegel_der_neuen_datei_gilt_die_alte_regel(monkeypatch):
    monkeypatch.setattr(vg, "regel_alle", lambda: None)
    v = vg.vergleich(datetime(2026, 11, 18, 21, 0, tzinfo=timezone.utc))
    assert v["regel_aufstieg_alle"] == "Prüfsumme fehlt" and v["gruppe"] is None
    for b in v["rangliste"]:
        if b["aktiv"] and b["gruppe"] not in ("messung", "zwilling") and b["aufstieg"]["status"] == "sammelt":
            assert b["aufstieg"]["text"].endswith("von 40 Demo-Trades"), b["id"]
    assert v["kombi"]["aufstieg"]["status"] != "sammelt" or v["kombi"]["aufstieg"]["text"].endswith("von 60 Demo-Trades")
    assert all(b["aufstieg"]["status"] == "keine_regel" for b in v["wunsch"] if b.get("gruppe") != "messung")
    assert [b["id"] for b in v["wunsch"] if b.get("gruppe") == "messung"] == ["verbund"]
    assert "40 Trades, Kombi 60" in v["hinweis"]


def test_vortag_bots_brauchen_seit_21_11_die_hoehere_huerde():
    vt = vg.regel_vortag()
    assert vt is not None, "Prüfsumme von VORAB_aufstieg_vortag.yaml fehlt im Protokoll oder ist veraltet"
    assert set(vt["bots"]) == {"r6-vortag-eurusd", "r6-vortag-gbpusd", "r6-vortag-gbpjpy"}
    assert set(vt["bots"]) <= set(ALLE["kern"])
    assert vg.kern_bots(ALLE, vt) == {"us500-ruecksetzer", "r5-ruecksetzer-us100", "r7-nasdaq-noise-long"}
    assert vg.kern_bots(ALLE, None) == set(ALLE["kern"])           # ohne Siegel bleibt alles wie vorher
    assert vg.kern_bots(None, vt) == set()
    v = vg.vergleich(datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc))
    assert v["regel_aufstieg_vortag"] == "festgelegt" and "VORAB_aufstieg_vortag" in v["hinweis"]


def test_vergleich_gibt_den_vortag_bots_die_huerde_1_3(monkeypatch):
    gesehen = []
    echt = vg.pruefe

    def merke(trades, k, *a, **kw):
        gesehen.append(k)
        return echt(trades, k, *a, **kw)
    monkeypatch.setattr(vg, "pruefe", merke)
    # Eigene Zuordnung mit einem Kern-Bot und einer erfundenen Kontonummer: Löst die Prüfung alle Bots ab, stünde im echten
    # journal/konten.json keiner mehr, und dieser Test hielte vor dem Vergleich den ganzen Schritt an.
    kern_bot = ALLE["kern"][2]
    lesen = vg.wb._read

    def konten(pfad, sonst):
        k = lesen(pfad, sonst)
        return {**k, "zuordnung": {kern_bot: "111122223333"}} if pfad.name == "konten.json" else k
    monkeypatch.setattr(vg.wb, "_read", konten)
    monkeypatch.setattr(vg, "kern_bots", lambda rg_alle, rg_vortag: {"x"} if rg_vortag else set(rg_alle["kern"]))
    vg.vergleich(datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc))
    assert gesehen and ALLE["einzeln_kern"] not in gesehen         # kein Bot aus der Rangliste heißt "x"
    gesehen.clear()
    monkeypatch.setattr(vg, "regel_vortag", lambda: None)
    vg.vergleich(datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc))
    assert ALLE["einzeln_kern"] in gesehen                         # ohne das neue Siegel wieder 1,2 für die Kern-Bots


# ---- Hand-Ausstiege und Hand-Bots (suche/VORAB_aufstieg_regel.yaml, Kirons Wahl vom 10.12.2026 "V2, V3, V6") ----
HAND = yaml.safe_load(open("suche/VORAB_aufstieg_regel.yaml", encoding="utf-8"))["aufstieg_regel"]
GLUECK = yaml.safe_load(open("suche/VORAB_gluecksrechnung.yaml", encoding="utf-8"))["gluecksrechnung"]


def test_aufstieg_regel_und_gluecksrechnung_sind_versiegelt():
    assert vg.regel_hand() == HAND, "Prüfsumme von VORAB_aufstieg_regel.yaml fehlt im Protokoll oder ist veraltet"
    assert vg.regel_glueck() == GLUECK, "Prüfsumme von VORAB_gluecksrechnung.yaml fehlt im Protokoll oder ist veraltet"
    assert HAND["hand_bots"] == ["pine-k5"] and HAND["hand_ausstieg"]["quellen"] == ["USER"]
    assert set(HAND["hand_bots"]) <= set(ALLE["gruppe"]["mitglieder"])   # bisher in der Gruppe, darum der neue Abschnitt
    assert not set(HAND["hand_bots"]) & set(ALLE["kern"])
    assert GLUECK["laeufe"] == 20000 and GLUECK["saat"] == 20261210 and GLUECK["wenige_werte"] == 30
    assert vg.regel_alle() == ALLE and vg.regel_vortag() is not None     # die älteren Dateien bleiben, wie sie sind


def _log(tmp_path, *ereignisse):
    log = tmp_path / "log.jsonl"
    log.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ereignisse), encoding="utf-8")
    return log


def test_hand_ausstieg_nur_ohne_eigenen_schluss_im_log(tmp_path):
    log = _log(tmp_path, {"event": "Abfänger schließt", "dealId": "A"}, {"event": "Abfänger gesetzt", "dealId": "B"},
               {"event": "Notausstieg", "deals": ["C"]}, {"event": "Prüfer schließt", "dealId": "F"})
    tr = [{"dealId": "A", "quelle": "USER", "r": 2.0}, {"dealId": "B", "quelle": "USER", "r": 3.0},
          {"dealId": "C", "quelle": "USER", "r": -1.0}, {"dealId": "D", "quelle": "SL", "r": -1.0},
          {"reason": "von Hand geschlossen", "r": 1.5}, {"dealId": "F", "quelle": "user", "r": 0.5},
          {"dealId": "G", "reason": "Stop beim Broker", "r": -1.0}]
    ohne, hand = vg.ohne_hand(tr, HAND, log)
    assert [t["r"] for t in hand] == [3.0, 1.5]                  # B (nur Stop nachgezogen) und der Trade ohne dealId
    assert [t.get("dealId") for t in ohne] == ["A", "C", "D", "F", "G"]
    assert vg.ohne_hand(tr, HAND, None)[1] == [t for t in tr if t.get("dealId") in ("A", "B", "C", "F")
                                               or t.get("reason") == "von Hand geschlossen"]   # ohne Log zählt nur die Quelle
    assert vg.ohne_hand(tr, None, log) == (tr, [])                # ohne Siegel gibt es keine Hand-Ausstiege
    h = vg._hand_info(hand, tr)
    assert h == {"trades": 2, "summe": 4.5, "regel_trades": 5, "regel_summe": -0.5}


def test_streng_reif_nur_wenn_beide_reif():
    reif, nicht = {"status": "reif", "text": "reif"}, {"status": "nicht_reif", "text": "Gewinnfaktor 0.90 unter 1.3"}
    sammelt = {"status": "sammelt", "text": "80 von 100 Demo-Trades"}
    assert vg.streng(reif, reif) is reif and vg.streng(nicht, reif) is nicht and vg.streng(sammelt, nicht) is sammelt
    assert vg.streng(reif, nicht) == {"status": "nicht_reif", "text": "ohne Hand-Ausstiege: Gewinnfaktor 0.90 unter 1.3"}
    assert vg.streng(reif, sammelt, "x: ") == {"status": "sammelt", "text": "x: 80 von 100 Demo-Trades"}


def test_hand_ausstieg_auch_als_beim_broker_user_und_in_einem_teil(tmp_path):
    """So schreiben ihn die Bots, die ihren Schluss selbst in der Kontoaktivität nachlesen, und die Groß-Box je Teil."""
    trades = [{"dealId": "A", "grund": "beim Broker (USER)", "r": 1.0}, {"dealId": "B", "grund": "beim Broker (CLOSE_OUT)", "r": -1.0},
              {"id": "C", "teile": [{"grund": "ziel"}, {"grund": "beim Broker (USER)"}], "r": 0.8},
              {"id": "D", "teile": [{"grund": "ziel"}, {"grund": "stop"}], "r": 0.2}, {"dealId": "E", "grund": "zeit", "r": 0.1},
              {"id": "F", "aktie_grund": "zeit", "us500_grund": "beim Broker (USER)", "r": 0.7},
              {"id": "G", "aktie_grund": "beim Broker (USER)", "us500_grund": "teil_weg", "r": 0.6},
              {"id": "H", "aktie_grund": "beim Broker (SL)", "us500_grund": "teil_weg", "r": -0.4}]
    ohne, hand = vg.ohne_hand(trades, HAND, None)
    assert [t["r"] for t in hand] == [1.0, 0.8, 0.7, 0.6] and [t["r"] for t in ohne] == [-1.0, 0.2, 0.1, -0.4]


def test_ein_bot_der_nur_durch_hand_ausstiege_besteht_ist_nicht_reif(tmp_path):
    e = ALLE["einzeln"]
    tr = _t([1.0, -1.0] * 50 + [4.0] * 12)                          # 112 Trades, die letzten 12 von Hand
    for i, t in enumerate(tr):
        t["dealId"], t["quelle"] = f"d{i}", "USER" if i >= 100 else "SL"
    ohne, hand = vg.ohne_hand(tr, HAND, _log(tmp_path, {"event": "eröffnet", "dealId": "d1"}))
    assert len(hand) == 12 and len(ohne) == 100
    mit = vg.pruefe(tr, e, None, "r", Z, START, pd.Timestamp("2027-05-01"))
    assert mit["status"] == "reif"
    a = vg.streng(mit, vg.pruefe(ohne, e, None, "r", Z, START, pd.Timestamp("2027-05-01")))
    assert a["status"] == "nicht_reif" and a["text"].startswith("ohne Hand-Ausstiege: ")


def test_pine_k5_steigt_nur_allein_auf_und_zaehlt_nie_in_gruppe_oder_kombi(monkeypatch):
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_glueck", lambda: None)
    monkeypatch.setattr(vg, "regel_beweis", lambda: None)
    v = vg.vergleich(datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc))
    assert v["regel_aufstieg_hand"] == "festgelegt" and "VORAB_aufstieg_regel" in v["hinweis"]
    pk = next(b for b in v["wunsch"] if b["id"] == "pine-k5")
    assert pk["hand_bot"] and pk["hand"]["trades"] >= 15 and pk["hand"]["summe"] > pk["hand"]["regel_summe"]
    assert pk["hand"]["trades"] + pk["hand"]["regel_trades"] == pk["ist"]["trades"]
    assert pk["aufstieg"]["text"].startswith(f"{pk['ist']['trades']} von 100 Demo-Trades")    # allein mit allen Trades
    g = v["gruppe"]
    assert g["fest"] == len(ALLE["gruppe"]["mitglieder"])                                   # die alte Prüfung bleibt
    assert g["streng"]["fest"] == len(ALLE["gruppe"]["mitglieder"]) - 1
    assert "pine-k5" not in g["streng"]["mitglieder"] and "pine-k5" not in {d["id"] for d in g["streng"]["draussen"]}
    assert g["streng"]["ist"]["trades"] < g["ist"]["trades"]
    assert "pine-k5" not in v["kombi"]["mitglieder"]
    t = vg.text(v)
    assert "Hand-Bot, Regel-Ausstiege" in t and "Ohne Hand-Bots und Hand-Ausstiege" in t
    assert not any("gezaehlt" in b or "huerde" in b for b in v["rangliste"] + v["wunsch"])
    json.dumps(v)                                                  # bleibt als journal/vergleich.json schreibbar


def test_ohne_siegel_bleibt_der_aufstieg_wie_vorher(monkeypatch):
    monkeypatch.setattr(vg, "regel_hand", lambda: None)
    monkeypatch.setattr(vg, "regel_glueck", lambda: None)
    monkeypatch.setattr(vg, "regel_beweis", lambda: None)
    v = vg.vergleich(datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc))
    assert v["regel_aufstieg_hand"] == "Prüfsumme fehlt" and v["regel_glueck"] == "Prüfsumme fehlt"
    assert "streng" not in v["gruppe"] and "VORAB_aufstieg_regel" not in v["hinweis"]
    assert all(b.get("hand") is None for b in v["rangliste"] + v["wunsch"])
    assert not any("glueck" in (b.get("aufstieg") or {}) for b in v["rangliste"] + v["wunsch"])


# ---- Glücks-Rechnung (suche/VORAB_gluecksrechnung.yaml) ----

def test_glueck_ist_fest_und_hoehere_huerde_ist_seltener():
    w = [1.0, -1.0] * 60
    a = vg.glueck(w, 1.3, GLUECK)
    assert a == vg.glueck(w, 1.3, GLUECK) and a["werte"] == "eigene" and a["trades_je_lauf"] == 120
    assert 0.03 < a["chance"] < 0.2                               # Münzwurf: 1,3 schafft er selten, aber nicht nie
    assert vg.glueck(w, 1.2, GLUECK)["chance"] > a["chance"] > vg.glueck(w, 1.5, GLUECK)["chance"]
    assert vg.glueck([x + 0.5 for x in w], 1.3, GLUECK)["chance"] == a["chance"]   # ein Vorteil wird herausgerechnet


def test_glueck_nimmt_bei_wenigen_werten_alle_bots():
    p = vg.glueck([2.0, -1.0] * 10, 1.3, GLUECK, pool=[1.0, -1.0] * 60)
    assert p["werte"] == "alle Bots" and p["trades_je_lauf"] == 100
    assert vg.glueck([2.0] * 5, 1.3, GLUECK, pool=[]) is None


# Für Tests mit den echten Trade-Dateien: Fällt später ein Mitglied heraus, hätte die Gruppe am 20.01.2027 vielleicht keine
# 100 Trades, und der Test würde im Betrieb rot, ohne dass etwas kaputt ist. Hier fällt darum nur pine-tp3 heraus (beendet,
# Gewinnfaktor 0,52 nach 49 Trades).
GRUPPE_FEST = {**ALLE, "gruppe": {**ALLE["gruppe"], "jedes_mitglied": {"ab_trades": 49, "pf_mindestens": 0.6}}}


def test_glueck_steht_erst_ab_100_trades_und_61_tagen(monkeypatch):
    monkeypatch.setattr(vg, "regel_alle", lambda: GRUPPE_FEST)
    monkeypatch.setattr(vg, "regel_prueftage", lambda: None)
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_glueck", lambda: GLUECK)
    monkeypatch.setattr(vg, "regel_beweis", lambda: None)          # ohne ihr Siegel gilt weiter die Glücks-Zeile
    v = vg.vergleich(datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc))
    assert v["regel_glueck"] == "festgelegt" and v["regel_beweis"] == "Prüfsumme fehlt"
    for a in _echtgeld_staende(v):
        assert ("glueck" in a) == (a["status"] in ("reif", "nicht_reif")), a
    v = vg.vergleich(datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc))   # die Gruppe hat dann 100 Trades und 61 Tage
    gl = v["gruppe"]["aufstieg"].get("glueck")
    assert v["gruppe"]["aufstieg"]["status"] in ("reif", "nicht_reif") and gl is not None
    assert gl["huerde"] == ALLE["gruppe"]["pf_mindestens"] and 0 <= gl["chance"] <= 1 and gl["unterwegs"] >= 3
    assert gl["erwartet"] == round(gl["unterwegs"] * gl["chance"], 1)
    assert gl["text"].startswith("Ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten schafft diese Hürde in etwa ")
    assert f"Unterwegs sind {gl['unterwegs']} Bots" in gl["text"] and gl["text"] in vg.text(v)


# ---- Beweis-Zeile (suche/VORAB_beweiszeile.yaml, Vorschlag VK-05) ----
BEWEIS = yaml.safe_load(open("suche/VORAB_beweiszeile.yaml", encoding="utf-8"))["beweiszeile"]


def test_beweiszeile_ist_versiegelt_und_rechnet_wie_die_gluecks_zeile():
    assert vg.regel_beweis() == BEWEIS, "Prüfsumme von VORAB_beweiszeile.yaml fehlt im Protokoll oder ist veraltet"
    assert all(BEWEIS[k] == GLUECK[k] for k in ("laeufe", "saat", "wenige_werte"))
    w = [2.0, -1.0, -1.0] * 50
    ein = vg.beweis(w, 1.3, BEWEIS, 150)
    assert ein["chance"] == ein["chance_nachsehen"] == vg.glueck(w, 1.3, GLUECK)["chance"] and ein["erster_blick"] == 150
    assert ein["vorteil"] == 0.14 and ein["trades_je_lauf"] == 150      # ein Zehntel der Streuung von 1,41 R


def test_beweiszeile_zaehlt_jeden_blick_und_den_kleinen_vorteil():
    w = [2.0, -1.0, -1.0] * 50
    b = vg.beweis(w, 1.3, BEWEIS, 100)
    assert b == vg.beweis(w, 1.3, BEWEIS, 100)
    assert b["chance"] < b["chance_nachsehen"] < b["chance_klein"] and b["mal"] > 1
    assert b["chance_nachsehen"] > vg.beweis(w, 1.3, BEWEIS, 140)["chance_nachsehen"]       # weniger Blicke, weniger Glück
    assert vg.beweis(w, 1.4, BEWEIS, 100)["chance_nachsehen"] < b["chance_nachsehen"]
    p = vg.beweis([2.0, -1.0] * 10, 1.3, BEWEIS, 100, pool=w)
    assert p["werte"] == "alle Bots" and p["trades_je_lauf"] == 100 == p["erster_blick"]
    assert vg.beweis([2.0] * 5, 1.3, BEWEIS, 100, pool=[]) is None


def test_erster_blick_ist_tag_61_oder_der_hundertste_trade():
    zeit = ALLE["zeit"]
    ts = _t([1.0] * 200)                                               # ein Trade je Tag ab dem 01.01.2027, 15 Uhr
    assert vg.erster_blick(ts, "r", "2027-01-01T09:00:00", zeit, 100) == 100
    ts = [{**x, "closed_utc": (pd.Timestamp("2027-01-01") + pd.Timedelta(hours=6 * i)).isoformat()} for i, x in enumerate(ts)]
    assert vg.erster_blick(ts, "r", "2027-01-01T09:00:00", zeit, 100) == 200
    ts = ts + [{"r": 1.0, "closed_utc": "2027-03-02T23:59:00"}, {"r": 1.0, "closed_utc": "2027-03-03T00:00:00"},
               {"r": None, "closed_utc": "2027-03-01T00:00:00"}]
    assert vg.erster_blick(ts, "r", "2027-01-01T09:00:00", zeit, 100) == 201     # der 03.03. ist Tag 61
    assert vg.pruefe(ts, ALLE["einzeln"], zeit=zeit, start="2027-01-01", tag=pd.Timestamp("2027-03-02"))["status"] == "sammelt"
    assert vg.pruefe(ts, ALLE["einzeln"], zeit=zeit, start="2027-01-01", tag=pd.Timestamp("2027-03-03"))["status"] != "sammelt"
    assert vg.erster_blick(ts, "r", None, zeit, 100) == 100


def test_beweiszeile_ersetzt_die_gluecks_zeile_und_nimmt_die_huerde_die_gilt(monkeypatch):
    monkeypatch.setattr(vg, "regel_alle", lambda: GRUPPE_FEST)
    monkeypatch.setattr(vg, "regel_prueftage", lambda: None)          # ohne Prüftage zählt jeder Trade als Blick
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_beweis", lambda: BEWEIS)
    v = vg.vergleich(datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc))   # die Gruppe hat dann 100 Trades und 61 Tage
    assert v["regel_beweis"] == "festgelegt"
    for a in _echtgeld_staende(v):
        assert ("glueck" in a) == (a["status"] in ("reif", "nicht_reif")), a
    g, gl = v["gruppe"], v["gruppe"]["aufstieg"]["glueck"]
    assert [d["id"] for d in g["streng"]["draussen"]] == ["pine-tp3"]
    soll = ALLE["gruppe"]["pf_nach_ausfall"]
    # bei einem einzigen Blick können beide Glücks-Zahlen an der Rundung des Gewinnfaktors um ein paar Läufe abweichen
    assert gl["huerde"] == soll and 0 <= gl["chance"] <= gl["chance_nachsehen"] + 0.005 and gl["chance_klein"] <= 1
    assert gl["chance_nachsehen"] <= gl["chance_klein"]
    assert gl["trades_je_lauf"] == max(g["streng"]["ist"]["trades"], 100) and gl["erster_blick"] <= gl["trades_je_lauf"]
    assert gl["erwartet"] == round(gl["unterwegs"] * gl["chance_nachsehen"], 1)
    assert gl["text"].startswith("Ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten schafft diese Hürde in etwa ")
    assert "Ein Bot mit kleinem Vorteil (" in gl["text"] and f"Unterwegs sind {gl['unterwegs']} Bots" in gl["text"]
    assert gl["text"] in vg.text(v)
    assert not any(k in b for b in v["rangliste"] + v["wunsch"] for k in ("gezaehlt", "huerde", "erster_blick"))


def test_beweis_text_sagt_beide_gluecks_zahlen():
    gl = {"chance": 0.167, "chance_nachsehen": 0.322, "chance_klein": 0.807, "vorteil": 0.15, "mal": 2.5,
          "erster_blick": 100, "trades_je_lauf": 200, "unterwegs": 20, "erwartet": 6.4}
    assert vg._beweis_text(gl) == (
        "Ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten schafft diese Hürde in etwa 17 von 100 Fällen, wenn man "
        "einmal nachsieht, und in etwa 32, wenn man so oft nachsieht wie hier. Ein Bot mit kleinem Vorteil (0,15 R je "
        "Trade) schafft sie in etwa 81 von 100 Fällen, also 2,5-mal so oft. Unterwegs sind 20 Bots, ohne jeden Vorteil "
        "bestünden davon im Mittel etwa 6,4.")
    ein = vg._beweis_text({**gl, "erster_blick": 200, "mal": None}, "%")
    assert "nachsieht" not in ein and "mal so oft" not in ein and "0,15 % je Trade" in ein


# ---- Feste Prüftage (suche/VORAB_prueftage.yaml, Kirons Wahl vom 22.12.2026 "Feste Tage, Gruppe bis 10.03.") ----
TAGE = yaml.safe_load(open("suche/VORAB_prueftage.yaml", encoding="utf-8"))["prueftage"]
AB = "2027-01-01"                                                     # Start der Beispiele, Tag 61 ist der 03.03.2027


def _reihe(rs, je_tag=1, ab=AB, **mehr):
    """Trades mit je_tag Schlüssen am Tag, gleichmäßig verteilt, der erste um 01:00 Uhr."""
    t0 = pd.Timestamp(ab) + pd.Timedelta(hours=1)
    return [{"r": r, "closed_utc": (t0 + pd.Timedelta(hours=24 / je_tag * i)).isoformat(timespec="seconds"), **mehr}
            for i, r in enumerate(rs)]


def _allein(trades, tag, ohne=None, rp=TAGE):
    return vg.aufstieg_bot(trades, ohne, ALLE["einzeln"], None, "r", Z, AB, pd.Timestamp(tag), rp)


def test_prueftage_sind_versiegelt_und_lassen_die_huerden_wie_sie_sind():
    assert vg.regel_prueftage() == TAGE, "Prüfsumme von VORAB_prueftage.yaml fehlt im Protokoll oder ist veraltet"
    assert TAGE["punkte"] == [100, 200, 400] and TAGE["gruppe_ende"]["letzter_tag"] == "2027-03-10"
    assert all(ALLE[k]["ab_trades"] == TAGE["punkte"][0] for k in ("einzeln", "einzeln_kern", "kombi", "gruppe"))
    assert vg.regel_alle() == ALLE and vg.regel_hand() == HAND and vg.regel_vortag() is not None


def test_erster_prueftag_ist_tag_61_oder_der_hundertste_trade():
    def tage(ts, tag):
        return [(p["tag"], p["trades"]) for p in vg.prueftage(lambda b: len(vg._bis(ts, b)), [t["closed_utc"] for t in ts],
                                                              TAGE["punkte"], Z, AB, pd.Timestamp(tag))]
    langsam = _reihe([1.0] * 420)                                     # ein Trade am Tag, an Tag 61 sind es 61
    assert tage(langsam, "2027-04-09") == [] and tage(langsam, "2027-04-10") == [("2027-04-10", 100)]
    assert tage(langsam, "2028-12-31") == [("2027-04-10", 100), ("2027-07-19", 200), ("2028-02-04", 400)]
    schnell = _reihe([1.0] * 420, 2)                                  # zwei am Tag, an Tag 61 sind es 122
    assert tage(schnell, "2027-03-02") == [] and tage(schnell, "2027-03-03") == [("2027-03-03", 122)]
    assert tage(schnell, "2027-12-31") == [("2027-03-03", 122), ("2027-04-10", 200), ("2027-07-19", 400)]
    sehr = _reihe([1.0] * 420, 4)                                     # 244 an Tag 61, der Punkt 200 fällt weg
    assert tage(sehr, "2027-12-31") == [("2027-03-03", 244), ("2027-04-10", 400)]
    assert tage(_reihe([1.0] * 500, 8), "2027-12-31") == [("2027-03-03", 488)]
    assert vg.prueftage(lambda b: 500, [], TAGE["punkte"], Z, None, pd.Timestamp("2027-12-31")) == []


def test_punkt_zaehlt_nur_beim_ersten_mal_und_ein_sprung_ist_ein_prueftag():
    stand = {"2027-03-03": 150, "2027-03-05T10:00:00": 205, "2027-03-06T10:00:00": 180, "2027-03-07T10:00:00": 201,
             "2027-03-08T10:00:00": 390, "2027-03-09T10:00:00": 420}
    pt = vg.prueftage(stand.get, list(stand)[1:], TAGE["punkte"], Z, AB, pd.Timestamp("2027-06-01"))
    assert [(p["tag"], p["trades"]) for p in pt] == [("2027-03-03", 150), ("2027-03-05", 205), ("2027-03-09", 420)]
    stand = {"2027-03-03": 99, "2027-03-05T10:00:00": 230}
    pt = vg.prueftage(stand.get, list(stand)[1:], TAGE["punkte"], Z, AB, pd.Timestamp("2027-06-01"))
    assert [(p["tag"], p["trades"]) for p in pt] == [("2027-03-05", 230)]


def test_zwischen_den_prueftagen_aendert_sich_kein_nein():
    schlecht, gut = [1.0, -1.0] * 50, [1.0, 1.0, -1.0] * 40
    ts = _reihe(schlecht + gut)                                       # 100 Trades mit 1,0, danach nur noch gute
    a = _allein(ts, "2027-07-18")
    assert vg.pruefe(_allein_bis(ts, "2027-07-19"), ALLE["einzeln"], None, "r", Z, AB, pd.Timestamp("2027-07-18"))[
        "status"] == "reif"                                           # der alte Weg hätte hier Ja gesagt
    assert a["status"] == "nicht_reif" and a["prueftage"]["naechster_nach_trades"] == 200
    assert a["text"] == ("Prüftag am 10.04.2027 nach 100 Trades nicht bestanden (Gewinnfaktor 1.00 unter 1.3; Summe +0.00 R "
                         "nicht über 0; letzte 61 Tage +0.00 R nicht über 0), nächster nach 200 Trades")
    a = _allein(ts, "2027-08-07")
    assert a["status"] == "reif" and [p["bestanden"] for p in a["prueftage"]["stand"]] == [False, True]
    assert a["text"].startswith("reif für Kirons Entscheidung")
    assert _allein(ts, "2027-08-07", rp=None) == vg.pruefe(ts, ALLE["einzeln"], None, "r", Z, AB, pd.Timestamp("2027-08-07"))


def _allein_bis(ts, tag):
    return [t for t in ts if t["closed_utc"] < tag]


def test_bestanden_reicht_nicht_wenn_die_huerden_heute_nicht_halten():
    ts = _reihe([1.0, 1.0, -1.0] * 34 + [-1.0] * 40)
    assert _allein(_allein_bis(ts, "2027-04-11"), "2027-04-10")["status"] == "reif"
    a = _allein(ts, "2027-05-22")
    assert a["status"] == "nicht_reif" and a["prueftage"]["stand"][0]["bestanden"]
    assert a["text"].startswith("Prüftag am 10.04.2027 nach 100 Trades bestanden, heute aber nicht (Gewinnfaktor ")


def test_nach_400_trades_gibt_es_keinen_prueftag_mehr():
    ts = _reihe([1.0, -1.0] * 200 + [1.0] * 200, 4)
    a = _allein(ts, "2027-06-30")
    assert a["status"] == "nicht_reif" and a["prueftage"]["naechster_nach_trades"] is None
    assert a["text"].endswith(", kein weiterer Prüftag") and a["prueftage"]["stand"][-1]["trades"] == 400


def test_vor_dem_ersten_prueftag_steht_der_text_wie_bisher():
    ts = _reihe([1.0, 1.0, -1.0] * 30)
    a = _allein(ts, "2027-04-01")
    assert a == {"status": "sammelt", "text": "90 von 100 Demo-Trades, 90 von 61 Tagen"}
    # 110 Trades, davon 20 von Hand: gezählt sind erst 90, also noch kein Prüftag
    viele = _reihe([1.0, -1.0] * 45 + [-1.0] * 20)
    a = _allein(viele, "2027-04-21", ohne=viele[:90])
    assert a == {"status": "sammelt", "text": "ohne Hand-Ausstiege: 90 von 100 Demo-Trades, 110 von 61 Tagen"}


def test_prueftag_braucht_beide_pruefungen_und_zaehlt_ohne_hand():
    ts = vg._sortiert(_reihe([1.0, -1.0] * 60) + _reihe([3.0] * 20, 1, "2027-03-05", hand=True))
    ohne = [t for t in ts if not t.get("hand")]
    a = _allein(ts, "2027-05-01", ohne=ohne)
    assert [(p["trades"], p["tag"]) for p in a["prueftage"]["stand"]] == [(100, "2027-04-10")]  # 120 mit Hand, 100 ohne
    assert a["status"] == "nicht_reif" and "ohne Hand-Ausstiege: Gewinnfaktor 1.00 unter 1.3" in a["text"]
    a = _allein(ts, "2027-05-01")                                                        # ein Hand-Bot zählt alle
    assert a["status"] == "reif" and a["prueftage"]["stand"][0]["tag"] < "2027-04-10"


def _gruppe_bei(trades, tag, rp=TAGE, ohne=None, g_ohne=None):
    return vg.aufstieg_gruppe(trades, G5, ohne, g_ohne, Z, AB, pd.Timestamp(tag), rp)


G5 = {**ALLE["gruppe"], "mitglieder": ["a", "b", "c", "gold1"], "gold": ["gold1"]}
GUT = [1.0, 1.0, -1.0]


def test_gruppe_endet_am_10_maerz_wenn_sie_nicht_reif_ist():
    ts = {"a": _reihe(GUT * 40), "b": _reihe([1.0, -1.0] * 60), "gold1": _reihe([1.0, -1.0] * 60)}
    a = _gruppe_bei(ts, "2027-03-10")
    assert a["status"] == "nicht_reif" and [p["trades"] for p in a["prueftage"]["stand"]] == [183, 201]
    b = _gruppe_bei(ts, "2027-03-11")
    assert b["status"] == "beendet" and b["text"].startswith("Am 10.03.2027 nicht reif, damit kein Weg mehr zu echtem Geld (")
    assert "nächster" not in b["text"] and b["prueftage"]["naechster_nach_trades"] is None
    spaeter = {k: v + _reihe([1.0] * 200, 4, "2027-05-02") for k, v in ts.items()}                  # zu spät gut
    assert _gruppe_bei(spaeter, "2027-08-01")["status"] == "beendet"
    assert _gruppe_bei(spaeter, "2027-08-01", rp=None)["status"] == "reif"                           # ohne Siegel wie vorher


def test_reife_gruppe_laeuft_nach_dem_10_maerz_weiter():
    ts = {k: _reihe(GUT * 50) for k in ("a", "b", "gold1")}
    a = _gruppe_bei(ts, "2027-03-11")
    assert a["status"] == "reif" and [p["trades"] for p in a["prueftage"]["stand"]] == [183, 201]
    a = _gruppe_bei(ts, "2027-05-20")
    assert a["status"] == "reif" and [p["trades"] for p in a["prueftage"]["stand"]] == [183, 201, 402]


def test_gruppe_zaehlt_an_jedem_prueftag_mit_den_mitgliedern_von_damals():
    # c verliert erst spät und fällt am 16.03. heraus. An Tag 61 zählt es noch mit.
    c = _reihe([1.0] * 61) + _reihe([-1.0] * 70, 6, "2027-03-05")
    ts = {"a": _reihe(GUT * 40), "b": _reihe(GUT * 40), "c": c}
    a = _gruppe_bei(ts, "2027-03-10")
    assert [p["trades"] for p in a["prueftage"]["stand"]] == [183, 200] and "c" in vg.pruefe_gruppe(
        {k: vg._bis(v, "2027-03-10") for k, v in ts.items()}, G5, Z, AB, pd.Timestamp("2027-03-10"))["mitglieder"]
    heute = vg.pruefe_gruppe(ts, G5, Z, AB, pd.Timestamp("2027-03-20"))
    assert [d["id"] for d in heute["draussen"]] == ["c"] and heute["ist"]["trades"] == 240


def test_kombi_hat_dieselben_prueftage():
    k, jm = ALLE["kombi"], ALLE["kombi"]["jedes_mitglied"]
    ts = {"a": _reihe(GUT * 34)[:100], "b": _reihe([-1.0] * 30)}            # b fällt nach 10 Trades heraus
    a = vg.aufstieg_kombi(ts, None, k, jm, Z, AB, pd.Timestamp("2027-04-10"), TAGE)
    assert a["status"] == "reif" and [p["trades"] for p in a["prueftage"]["stand"]] == [100]
    a = vg.aufstieg_kombi(ts, {"a": ts["a"][::2]}, k, jm, Z, AB, pd.Timestamp("2027-04-10"), TAGE)
    assert a == {"status": "sammelt", "text": "ohne Hand-Bots und Hand-Ausstiege: 50 von 100 Demo-Trades, 99 von 61 Tagen"}


def test_prueftage_wie_ein_programm_das_nach_jedem_trade_laeuft():
    """Gegenprobe: Ein einfaches Programm, das nach jedem Trade läuft und sich seine Prüftage merkt, kommt auf dasselbe."""
    rng = np.random.default_rng(5)
    for lauf in range(12):
        ts = {k: _reihe(rng.choice([1.6, -1.0], 160, p=[0.5, 0.5]), float(rng.choice([0.7, 1, 1.5])),
                        f"2027-01-0{rng.integers(1, 6)}") for k in ("a", "b", "c", "gold1")}
        gemerkt, offen, letzter = [], list(TAGE["punkte"]), None
        for tag in pd.date_range("2027-03-03", "2027-03-10"):
            d = tag.date().isoformat()
            if tag == pd.Timestamp("2027-03-03"):
                zeiten = [d]
            else:
                zeiten = []
            zeiten += sorted({t["closed_utc"] for x in ts.values() for t in x if t["closed_utc"][:10] == d})
            for z in zeiten:
                g = vg.pruefe_gruppe({k: [t for t in x if t["closed_utc"] <= z] for k, x in ts.items()}, G5, Z, AB, tag)
                if offen and g["ist"]["trades"] >= offen[0]:
                    gemerkt.append((d, g["ist"]["trades"]))
                    offen = [p for p in offen if p > g["ist"]["trades"]]
                    letzter = g["aufstieg"]["status"]
            bis_heute = {k: [t for t in x if t["closed_utc"][:10] <= d] for k, x in ts.items()}
            heute = vg.pruefe_gruppe(bis_heute, G5, Z, AB, tag)["aufstieg"]["status"]
            soll = "sammelt" if letzter is None else "reif" if letzter == heute == "reif" else "nicht_reif"
            for daten in (ts, bis_heute):                      # spätere Trades ändern keinen früheren Prüftag
                a = _gruppe_bei(daten, tag)
                assert [(p["tag"], p["trades"]) for p in (a.get("prueftage") or {"stand": []})["stand"]] == gemerkt
            assert a["status"] == soll, (lauf, d)


def test_beweiszeile_nimmt_nur_die_prueftage_als_blicke():
    w = [2.0, -1.0, -1.0] * 70                                       # 210 Trades heute, Prüftage bei 100 und 200
    b = vg.beweis(w, 1.3, BEWEIS, 100, blicke=[100, 200])
    assert b["trades_je_lauf"] == 200 and b["erster_blick"] == 100
    assert b["chance"] < b["chance_nachsehen"] < vg.beweis(w, 1.3, BEWEIS, 100)["chance_nachsehen"]
    ein = vg.beweis(w, 1.3, BEWEIS, 100, blicke=[130])
    assert ein["trades_je_lauf"] == ein["erster_blick"] == 130 and abs(ein["chance"] - ein["chance_nachsehen"]) <= 0.005
    assert "nachsieht" not in vg._beweis_text({**ein, "unterwegs": 3, "erwartet": 0.4})


def test_vergleich_zeigt_die_prueftage_und_das_ende_der_gruppe(monkeypatch):
    monkeypatch.setattr(vg, "regel_alle", lambda: GRUPPE_FEST)
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_beweis", lambda: BEWEIS)
    monkeypatch.setattr(vg, "regel_prueftage", lambda: TAGE)
    v = vg.vergleich(datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc))
    a = v["gruppe"]["aufstieg"]
    assert v["regel_prueftage"] == "festgelegt" and "VORAB_prueftage" in v["hinweis"] and v["gruppe"]["ende"] == "2027-03-10"
    st = a["prueftage"]["stand"]
    assert st[0]["tag"] == "2027-01-03" and st[0]["trades"] >= 100                       # Tag 61 seit dem 03.11.2026
    assert a["glueck"]["erster_blick"] == st[0]["trades"] and a["glueck"]["trades_je_lauf"] == st[-1]["trades"]
    for x in [b["aufstieg"] for b in v["rangliste"] + v["wunsch"] if b.get("aufstieg") and b.get("gruppe") != "zwilling"]:
        assert ("prueftage" in x) == ("glueck" in x) == (x["status"] in ("reif", "nicht_reif")), x
    assert "Ist die Gruppe am 10.03.2027 nicht reif, endet sie als Weg zu echtem Geld" in vg.text(v)
    json.dumps(v)
    monkeypatch.setattr(vg, "regel_prueftage", lambda: None)
    v = vg.vergleich(datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc))
    assert v["regel_prueftage"] == "Prüfsumme fehlt" and "ende" not in v["gruppe"] and "prueftage" not in v["gruppe"]["aufstieg"]


# ---- Beide Monate einzeln auf der reif-Karte (Kirons Sicht vom 22.12.2026, nur Anzeige) ----

def test_zwei_monate_trennt_die_letzten_30_tage_von_den_30_davor():
    tag = pd.Timestamp("2027-01-03")
    ts = [{"r": r, "pnl_eur": 5 * r, "closed_utc": f"{z}T12:00:00"} for z, r in (
        ("2026-11-04", 9.0),                                          # vor beiden Monaten
        ("2026-11-05", 2.0), ("2026-12-04", -1.0),                    # erster und letzter Tag des Monats davor
        ("2026-12-05", 1.0), ("2027-01-03", 0.5))]                    # erster und letzter Tag des letzten Monats
    z = vg.zwei_monate(ts, tag)
    assert (z["davor"]["von"], z["davor"]["bis"]) == ("2026-11-05", "2026-12-04")
    assert (z["letzter"]["von"], z["letzter"]["bis"]) == ("2026-12-05", "2027-01-03")
    assert (z["davor"]["trades"], z["davor"]["summe_r"], z["davor"]["pf_r"]) == (2, 1.0, 2.0)
    assert (z["letzter"]["trades"], z["letzter"]["summe_r"], z["letzter"]["pf_r"]) == (2, 1.5, None)
    assert z["beide_im_plus"] and not vg.zwei_monate(ts[:3], tag)["beide_im_plus"]
    assert vg._zwei_monate_text(z) == (
        "Die beiden Monate einzeln, nur als Auskunft. Vom 05.11.2026 bis 04.12.2026 2 Trades, +1,00 R (+5,00 €), "
        "Gewinnfaktor 2,00. Vom 05.12.2026 bis 03.01.2027 2 Trades, +1,50 R (+7,50 €), ohne Verlust-Trade")
    assert vg._zwei_monate_text(vg.zwei_monate(ts[:3], tag)).endswith("Vom 05.12.2026 bis 03.01.2027 gab es keinen Trade")


def test_beide_monate_stehen_nur_auf_der_reif_karte_und_aendern_kein_urteil(monkeypatch):
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_beweis", lambda: BEWEIS)
    monkeypatch.setattr(vg, "regel_prueftage", lambda: TAGE)
    jetzt = datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc)

    def alle(v):
        return [b["aufstieg"] for b in v["rangliste"] + v["wunsch"] if b.get("aufstieg") and b.get("gruppe") != "zwilling"]
    v = vg.vergleich(jetzt)
    for a in alle(v) + [v["kombi"]["aufstieg"], v["gruppe"]["aufstieg"]]:
        assert ("zwei_monate" in a) == (a["status"] == "reif"), a
    monkeypatch.setattr(vg, "aufstieg_bot", lambda *a, **k: {"status": "reif", "text": "alle Hürden bestanden"})
    v = vg.vergleich(jetzt)
    reif = [a for a in alle(v) if a["status"] == "reif"]
    assert reif and all("zwei_monate" in a for a in reif)
    assert "alle Hürden bestanden. Die beiden Monate einzeln, nur als Auskunft. Vom " in vg.text(v)
    json.dumps(v)


def test_nachtrag_steht_hinter_dem_rueckblick_und_nur_beim_betroffenen_bot():
    assert vg._mit_nachtrag("gold-zonen", "Backtest.") == "Backtest." and vg._mit_nachtrag("gold-zonen", None) is None
    text = vg._mit_nachtrag("buendel9", "Backtest.")
    assert text.startswith("Backtest. Nachtrag vom 23.12.2026") and "knapp 3 % Rendite pro Monat" in text
    assert "rund 1.200 € statt 2.309 €" in vg._mit_nachtrag("v1-wachsend", None)
    assert vg._mit_nachtrag("gold-buendel", "Backtest.").startswith("Backtest. Nachtrag vom 23.12.2026")
    from suche import mitnutzer                          # ein Tippfehler in der Kennung ließe den Nachtrag still weg
    assert set(vg.NACHTRAG) <= {b["bot"] for b in mitnutzer.bots()}


# ---- Die Beweis-Zeile zieht ganze Tage (suche/VORAB_beweiszeile_tage.yaml, Vorschlag VK-28) ----

def test_beweiszeile_tage_ist_versiegelt():
    datei = yaml.safe_load(open("suche/VORAB_beweiszeile_tage.yaml", encoding="utf-8"))["beweiszeile_tage"]
    assert vg.regel_beweis_tage() == datei, "Prüfsumme von VORAB_beweiszeile_tage.yaml fehlt im Protokoll oder ist veraltet"


def test_beweis_mit_tagen_ist_strenger_und_ohne_tage_wie_bisher():
    w = np.repeat(np.random.default_rng(3).choice([1.5, -1.0], 50, p=[0.42, 0.58]), 4).tolist()
    tage = [f"2027-01-{i // 4:03d}" for i in range(200)]
    alt, neu = vg.beweis(w, 1.3, BEWEIS, 100, blicke=[100, 200]), vg.beweis(w, 1.3, BEWEIS, 100, blicke=[100, 200], tage=tage)
    assert alt["gezogen"] == "einzelne Trades" and neu["gezogen"] == "ganze Tage (50)"
    assert neu["chance_nachsehen"] > alt["chance_nachsehen"] + 0.03 and neu["chance"] > alt["chance"]
    assert {k: v for k, v in alt.items() if k != "gezogen"}.keys() == {k: v for k, v in neu.items() if k != "gezogen"}.keys()


@pytest.mark.parametrize("siegel", [True, False])
def test_ohne_siegel_gilt_die_alte_beweiszeile(monkeypatch, siegel):
    """Fehlt das Siegel der neuen Datei, rechnet der Vergleich die alte Zeile, sonst zieht er ganze Tage."""
    gesehen = []
    echt = vg.beweis
    monkeypatch.setattr(vg, "beweis", lambda *a, **k: gesehen.append(a[6] if len(a) > 6 else k.get("tage")) or echt(*a, **k))
    monkeypatch.setattr(vg, "regel_beweis", lambda: BEWEIS)
    monkeypatch.setattr(vg, "regel_beweis_tage", lambda: {"tag": "x"} if siegel else None)
    monkeypatch.setattr(vg, "regel_alle", lambda: GRUPPE_FEST)
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_prueftage", lambda: TAGE)
    v = vg.vergleich(datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc))   # die Gruppe hat dann 100 Trades und 61 Tage
    assert v["regel_beweis_tage"] == ("festgelegt" if siegel else "Prüfsumme fehlt")
    assert gesehen and all((t is not None) == siegel for t in gesehen)
    gl = v["gruppe"]["aufstieg"]["glueck"]
    assert gl["gezogen"].startswith("ganze Tage (") if siegel else gl["gezogen"] == "einzelne Trades"


# ---- Gebühr über Nacht (suche/VORAB_aufstieg_nachtgebuehr.yaml, 22.12.2026) ----
NACHT = yaml.safe_load(open("suche/VORAB_aufstieg_nachtgebuehr.yaml", encoding="utf-8"))["aufstieg_nachtgebuehr"]


def _n(auf, zu, **mehr):
    return {"opened_utc": auf, "closed_utc": zu, "entry": 3650.0, "dist": 20.0, "richtung": 1, "r": 1.0, **mehr}


def test_nachtgebuehr_ist_versiegelt_und_nur_kosten():
    assert vg.regel_nacht() == NACHT, "Prüfsumme von VORAB_aufstieg_nachtgebuehr.yaml fehlt im Protokoll oder ist veraltet"
    assert all(v > 0 for s in NACHT["saetze_pct_jahr"].values() for v in s.values())


def test_nachtgebuehr_zaehlt_kalendernaechte_ueber_17_uhr_new_york():
    eine = 6.5 / 100 / 365 * 3650 / 20
    # 21:59 UTC ist im Dezember 16:59 in New York, 22:01 ist 17:01
    assert vg.nachtgebuehr(_n("2026-12-15T10:00:00", "2026-12-15T21:59:00"), NACHT) == 0.0
    assert vg.nachtgebuehr(_n("2026-12-15T10:00:00", "2026-12-15T22:01:00"), NACHT) == pytest.approx(eine)
    assert vg.nachtgebuehr(_n("2026-10-20T10:00:00", "2026-10-20T21:01:00"), NACHT) == pytest.approx(eine)      # Sommerzeit
    assert vg.nachtgebuehr(_n("2026-12-18T10:00:00", "2026-12-21T10:00:00+00:00"), NACHT) == pytest.approx(3 * eine)
    kurz = vg.nachtgebuehr(_n("2026-12-15T10:00:00", "2026-12-16T10:00:00", richtung=-1), NACHT)
    assert kurz == pytest.approx(eine * 2.0 / 6.5)                                  # auch ein Verkauf kostet


def test_nachtgebuehr_kennt_die_felder_aller_bots():
    zeit = {"opened_utc": "2026-12-15T10:00:00", "closed_utc": "2026-12-16T10:00:00", "r": 1.0}
    soll = 6.5 / 100 / 365 * 100 / 5
    assert vg.nachtgebuehr({**zeit, "entry": 100.0, "stop_dist": 5.0, "side": "long", "epic": "US500"}, NACHT) == pytest.approx(soll)
    kopie = {**zeit, "entry": 100.0, "stop_start": 95.0, "stop": 99.0, "richtung": 1, "epic": "DE40"}
    assert vg.nachtgebuehr(kopie, NACHT) == pytest.approx(soll)                     # der erste Stop, nicht der nachgezogene
    assert vg.nachtgebuehr({**zeit, "entry": 100.0, "stop": 95.0, "side": "long"}, NACHT) == pytest.approx(soll)      # gold-cb
    assert vg.nachtgebuehr({**kopie, "epic": "BTCUSD"}, NACHT) == pytest.approx(soll * 20 / 6.5)
    assert vg.nachtgebuehr({**kopie, "epic": "GBPJPY"}, NACHT) == pytest.approx(soll * 2 / 6.5)
    assert vg.nachtgebuehr({**kopie, "gebuehr_r": 0.02}, NACHT) == 0.0              # schon abgezogen, nie doppelt
    assert vg.nachtgebuehr({**zeit, "entry": 100.0, "richtung": 1}, NACHT) is None


def test_mit_gebuehr_laesst_datei_und_andere_bots_in_ruhe():
    alt = [_n("2026-12-15T10:00:00", "2026-12-16T10:00:00"), _n("2026-12-15T10:00:00", "2026-12-15T11:00:00")]
    neu = vg.mit_gebuehr("gold-grossbox", alt, NACHT)
    assert neu[0]["r"] < 1.0 and neu[0]["r_gebucht"] == 1.0 and neu[1] is alt[1] and alt[0]["r"] == 1.0
    assert vg.mit_gebuehr("gold-zonen", alt, NACHT) is alt and vg.mit_gebuehr("gold-grossbox", alt, None) is alt


def test_kein_echter_trade_ohne_berechenbare_gebuehr():
    """Jeder Trade der gelisteten Bots bis zum Tag der Regel hat alles, was die Rechnung braucht. Spätere Trades prüft
    dieser Test nicht, er läuft im Betrieb vor der Rangliste und darf sie nicht anhalten."""
    v: dict = {}
    vg.vergleich(datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc), sammeln=v)
    trades = [(b, t) for teil in v.values() for b, ts in teil.items() if b in NACHT["bots"] for t in ts
              if str(t.get("closed_utc")) < "2026-12-22T21"]
    assert trades
    assert not [(b, t.get("dealId")) for b, t in trades if t.get("r") is not None and vg.nachtgebuehr(t, NACHT) is None]


def test_abzug_macht_nie_einen_bot_besser(monkeypatch):
    jetzt = datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc)
    mit = vg.vergleich(jetzt)
    monkeypatch.setattr(vg, "regel_nacht", lambda: None)
    ohne = vg.vergleich(jetzt)
    for teil in ("rangliste", "wunsch"):
        alt = {b["id"]: b["ist"] for b in ohne[teil]}
        for b in mit[teil]:
            assert b["ist"]["trades"] == alt[b["id"]]["trades"] and b["ist"]["eur"] == alt[b["id"]]["eur"]
            assert b["ist"]["summe_r"] <= alt[b["id"]]["summe_r"] + 0.005


NACHT_2 = yaml.safe_load(open("suche/VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml", encoding="utf-8"))["aufstieg_nachtgebuehr"]


def _paar(**mehr):
    """So bucht suche/spaetmelder_bot.py ein Paar: 135 Dollar Aktie verkauft, 136 Dollar US500 gekauft, 1 R = 13,50 Dollar."""
    return {"opened_utc": "2026-12-15T14:35:00", "closed_utc": "2026-12-25T20:45:00", "aktie_closed_utc": "2026-12-25T20:45:00",
            "us500_closed_utc": "2026-12-25T20:45:00", "wert_usd": 135.0, "r_usd": 13.5, "us500_size": 0.02,
            "us500_entry": 6800.0, "leihe_r": 0.016, "r": 0.5, **mehr}


def test_ergaenzung_der_nachtgebuehr_nimmt_dieselben_saetze_und_nur_neue_bots():
    assert vg.regel_nacht_2() == NACHT_2, "Prüfsumme von VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml fehlt im Protokoll"
    assert not set(NACHT_2["bots"]) & set(NACHT["bots"]) and set(NACHT_2["paare"]) <= set(NACHT_2["bots"])
    for feld in ("saetze_pct_jahr", "metall", "krypto"):
        assert NACHT_2[feld] == NACHT[feld]


def test_gebuehr_fuer_den_nasdaq_bot_wie_bei_den_anderen():
    t = {"opened_utc": "2026-12-15T20:00:00", "closed_utc": "2026-12-16T20:00:00", "entry": 25000.0, "stop_dist": 290.0,
         "side": "long", "epic": "US100", "r": 1.0}
    neu = vg.mit_gebuehr("r7-nasdaq-noise-long", [t], NACHT)
    assert neu[0]["nachtgebuehr_r"] == round(0.065 / 365 * 25000 / 290, 4) and neu[0]["r_gebucht"] == 1.0


def test_gebuehr_fuer_das_paar_des_shorts_nach_spaetmeldung(monkeypatch):
    voll = 10 / 365 * (0.065 * 136 + 0.02 * 135) / 13.5
    g = vg.nachtgebuehr_paar(_paar(), NACHT_2)
    assert g == pytest.approx(voll - 0.016)                                   # die gebuchte Leihe zählt nicht zweimal
    assert vg.nachtgebuehr_paar(_paar(leihe_r=0.12), NACHT_2) == 0.0          # nie ein Gewinn
    frueher = vg.nachtgebuehr_paar(_paar(aktie_closed_utc="2026-12-20T20:45:00"), NACHT_2)      # ein Teil war eher zu
    assert frueher == pytest.approx((10 * 0.065 * 136 + 5 * 0.02 * 135) / 365 / 13.5 - 0.016)
    ohne = vg.nachtgebuehr_paar(_paar(us500_size=None), NACHT_2)
    assert ohne == pytest.approx(10 / 365 * 0.085 * 135 / 13.5 - 0.016)
    assert vg.nachtgebuehr_paar(_paar(r_usd=None), NACHT_2) is None
    neu = vg.mit_gebuehr("spaetmelder-short", [_paar()], NACHT)
    assert neu[0]["r"] == round(0.5 - g, 4) and neu[0]["r_gebucht"] == 0.5
    lang = _paar(closed_utc="2027-03-10T20:45:00", aktie_closed_utc=None, us500_closed_utc=None, leihe_r=0.12)
    assert vg.nachtgebuehr_paar(lang, NACHT_2) == pytest.approx(0.08, abs=0.01)      # 85 Nächte, so steht es in der Regeldatei
    monkeypatch.setattr(vg, "KEY_NACHT_2", "gibt es nicht sha256 ")
    assert vg.mit_gebuehr("spaetmelder-short", [_paar()], NACHT)[0]["r"] == 0.5      # ohne Siegel wie bisher


def test_das_paar_hat_im_journal_alle_felder_fuer_die_gebuehr():
    quelle = (vg.ROOT / "suche" / "spaetmelder_bot.py").read_text(encoding="utf-8")
    for feld in ('"wert_usd": round(', '"r_usd": round(', '"leihe_r": round(', '"size", "entry", "exit", "grund", "closed_utc"', '("us500", u)'):
        assert feld in quelle, feld


# ---- Hürden ohne Runden, Euro der Kopierer, Soll beendeter Bots (Funde der großen Prüfung vom 23.12.2026) ----

def _reif(rs, k=ALLE["einzeln"], rueck=None):
    return vg.pruefe(_t(rs), k, rueck, "r", Z, START, TAG)


def test_huerde_wird_ohne_runden_geprueft():
    knapp = _reif([1.298, -1.0] * 60)                                         # gerundet stünde hier 1,30
    assert knapp == {"status": "nicht_reif", "text": "Gewinnfaktor 1.298 unter 1.3"}
    assert _reif([1.3, -1.0] * 60)["status"] == "reif"                        # genau die Hürde besteht, auch mit Rechenrest
    assert _reif([0.13, -0.1] * 60)["status"] == "reif"
    assert vg.kennzahlen(_t([1.298, -1.0] * 60))["pf_r"] == 1.3               # die Anzeige bleibt gerundet
    haelfte = _reif([2.0, -1.0] * 30 + [0.996, -1.0] * 30)
    assert haelfte == {"status": "nicht_reif", "text": "neuere Hälfte Gewinnfaktor 0.996 unter 1.0"}


def test_rueckgang_wird_ohne_runden_geprueft():
    ts = [2.0] * 57 + [-1.0, -1.0, -1.004] + [2.0] * 60                       # größter Rückgang 3,004
    assert _reif(ts, rueck=3.004)["status"] == "reif"
    assert _reif(ts, rueck=3.0) == {"status": "nicht_reif", "text": "Rückgang 3.004 R über 3.000 R"}


def test_mitglied_mit_0_996_faellt_heraus():
    jm = ALLE["gruppe"]["jedes_mitglied"]
    schwach = [0.996, -1.0] * jm["ab_trades"]
    g, tr = _g(a=[2.0, -1.0] * 40, b=[2.0, -1.0] * 40, c=schwach)
    p = vg.pruefe_gruppe(tr, g, Z, START, TAG)
    assert p["draussen"] == [{"id": "c", "warum": f"Gewinnfaktor 0.996 nach {len(schwach)} Trades"}]
    drin, aus = vg._kombi_drin({"a": _t([2.0, -1.0] * 40), "c": _t(schwach)}, jm)
    assert drin == ["a"] and [x["id"] for x in aus] == ["c"]
    # Ohne das beste Mitglied muss der Rest über 1,0 liegen, auch hier zählt der genaue Wert
    g, tr = _g(a=[2.0, -1.0] * 60, b=[1.0, -1.0] * 40)
    assert vg.pruefe_gruppe(tr, g, Z, START, TAG)["aufstieg"]["status"] == "nicht_reif"
    g, tr = _g(a=[2.0, -1.0] * 60, b=[1.004, -1.0] * 40)
    assert vg.pruefe_gruppe(tr, g, Z, START, TAG)["aufstieg"]["status"] == "reif"


def test_gluecks_rechnung_rundet_die_huerde_auch_nicht():
    """Bei 100 Würfen mit +1 und -1 gibt es nur die Gewinnfaktoren 57/43 = 1,3256 und 58/42 = 1,381 in diesem Bereich.
    Gerundet schaffte 57/43 die Hürde 1,33, ohne Runden nicht."""
    from suche import beweiskraft as bk
    w = [1.0, -1.0] * 50
    assert vg.glueck(w, 1.32, GLUECK)["chance"] > vg.glueck(w, 1.33, GLUECK)["chance"] == vg.glueck(w, 1.36, GLUECK)["chance"]
    assert bk.chance(w, 1.33, GLUECK, vorteil=0.0) == vg.glueck(w, 1.33, GLUECK)["chance"]
    assert (bk.chance_beim_nachsehen(w, 1.33, GLUECK, [100], 0.0)["einmal"] == vg.glueck(w, 1.33, GLUECK)["chance"])


def test_euro_der_kopierer_stehen_in_kennzahlen_und_monaten():
    kopie = [{"r": 1.0, "eur": 7.5, "closed_utc": "2026-12-01T10:00:00"}, {"r": -1.0, "eur": -7.0, "closed_utc": "2026-12-02T10:00:00"}]
    assert vg.kennzahlen(kopie)["eur"] == 0.5 and vg._monate(kopie)["2026-12"]["eur"] == 0.5
    assert vg.euro({"pnl_eur": 0.0, "eur": 3.0}) == 0.0 and vg.euro({"pnl_eur": None, "eur": 3.0}) == 3.0
    assert vg.euro({"r": 1.0}) is None and vg.kennzahlen([{"r": 1.0}])["eur"] == 0      # ein Schatten ohne Order
    for b in vg.vergleich()["wunsch"]:
        if b["id"] in ("buendel9", "gold-buendel", "v1-wachsend", "v1-regelmaessig"):
            if not Path(f"journal/{b['id']}/trades.jsonl").exists():
                continue                        # noch kein Trade
            trades = [json.loads(z) for z in open(f"journal/{b['id']}/trades.jsonl", encoding="utf-8") if z.strip()]
            assert b["ist"]["eur"] == pytest.approx(sum(t.get("eur") or 0 for t in trades if t.get("r") is not None), abs=0.01)


def test_abgeschaltete_bots_zahlen_die_nachtgebuehr_in_der_gruppe_weiter(monkeypatch):
    from suche import mitnutzer
    jetzt = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
    vorher = vg.vergleich(jetzt)["gruppe"]
    echt = mitnutzer.aktive()
    monkeypatch.setattr(mitnutzer, "aktive", lambda: [b for b in echt if b["bot"] not in NACHT["bots"]])
    nachher = vg.vergleich(jetzt)["gruppe"]
    assert nachher["ist"] == vorher["ist"] and nachher["streng"]["ist"] == vorher["streng"]["ist"]


def test_beendeter_bot_hat_in_der_kombi_ein_soll_bis_zu_seinem_ende():
    p, seit, ende = {"trades": 95, "eur_1000": 950.0}, pd.Timestamp("2026-11-04"), "2026-11-25"
    drei = vg._soll_bis_ende(p, seit, ende, pd.Timestamp("2026-12-23"))
    assert drei["wochen"] == 3.0 and drei == vg._soll_bis_ende(p, seit, ende, pd.Timestamp("2027-02-01"))   # wächst nicht mehr
    assert vg._soll_bis_ende(p, seit, ende, pd.Timestamp("2026-11-11"))["wochen"] == 1.0
    assert vg._soll_bis_ende(p, seit, None, pd.Timestamp("2026-12-23")) is None
    assert vg._ende("r6-vortag-gbpjpy", {}) == "2026-11-22"
    assert vg._ende("x", {"abgeloest": {"x": {"seit": "2026-11-30T10:16:27"}}}) == "2026-11-30" and vg._ende("x", {}) is None
    v = vg.vergleich(datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc))
    laufend = sum(b["soll"]["trades"] for b in v["rangliste"] if b["id"] in v["kombi"]["mitglieder"] and b["soll"])
    beendet = {b["id"] for b in v["rangliste"] if b["id"] in v["kombi"]["mitglieder"] and not b["aktiv"]}
    if beendet - set(v["kombi"]["soll"]["ohne_soll"]):
        assert v["kombi"]["soll"]["trades"] > laufend
    v["kombi"]["soll"]["ohne_soll"] = ["x-bot"]
    assert " R (ohne Soll für x-bot). Aufstieg: " in vg.text(v)


def test_text_am_prueftag_nennt_die_gezaehlten_trades():
    """Pine-K5 zählt in der Gruppe nicht. Zahl und Gewinnfaktor gehören darum beide zu den gezählten Trades, sonst stünde
    dort die Zahl der einen und der Gewinnfaktor der anderen Rechnung."""
    ts = {"a": _reihe([1.0, -1.0] * 70, 2), "b": _reihe([1.2, -1.0] * 70, 2)}
    ohne, g_ohne = {"a": ts["a"]}, {**G5, "mitglieder": ["a"]}
    a = _gruppe_bei(ts, "2027-03-05", ohne=ohne, g_ohne=g_ohne)
    assert "nach 122 Trades nicht bestanden (ohne Hand-Bots und Hand-Ausstiege: Gewinnfaktor 1.00 unter 1.3" in a["text"]
    assert "1.10" not in a["text"]
    vorher = _gruppe_bei(ts, "2027-02-10", ohne=ohne, g_ohne=g_ohne)
    assert vorher["text"].startswith("ohne Hand-Bots und Hand-Ausstiege: ") and vorher["status"] == "sammelt"
    # Scheitern nur alle Trades zusammen, steht das ausdrücklich da
    gut = _reihe([2.0, -1.0] * 60)
    alle = vg._sortiert(gut + _reihe([-1.0] * 60, hand=True))
    a = _allein(alle, "2027-05-20", ohne=gut)
    assert a["status"] == "nicht_reif" and "nicht bestanden (mit allen Trades: Gewinnfaktor " in a["text"]


# ---- Abgeschaltete Bots mit festem Konto bleiben sichtbar (Fund M09 der großen Prüfung vom 23.12.2026) ----

def _wechsler(monkeypatch, v):
    """Was suche/wechsler_vorwaerts.py aus diesem Vergleich und den echten Journalen liest."""
    from suche import wechsler_vorwaerts as wv

    def datei(commit, pfad, repo):
        if pfad == "journal/vergleich.json":
            return json.dumps(v)
        p = vg.ROOT / pfad
        return p.read_text(encoding="utf-8") if p.exists() else None
    monkeypatch.setattr(wv, "_datei", datei)
    return wv, wv.monatswerte("x")


def test_abgeschalteter_bot_behaelt_seine_monate(monkeypatch):
    """Ein Bot mit festem Konto wird abgeschaltet (der mit der höchsten Gebühr über Nacht): Seine Trades zählen im Ergebnis
    des Monats weiter, er ist nur kein Kandidat mehr, und an Gruppe, Kombi und allen anderen Bots ändert sich nichts."""
    from suche import mitnutzer as mn
    from suche.wechsler_vorwaerts import NACHBILDER
    jetzt, bots = datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc), mn.bots
    an = vg.vergleich(jetzt)
    alt = max((b for b in an["wunsch"] if b["einheit"] == "R" and b["id"] not in NACHBILDER),
              key=lambda b: (b["nachtgebuehr_r"] or 0, b["ist"]["trades"]))
    bid = alt["id"]
    wv, w_an = _wechsler(monkeypatch, an)
    monkeypatch.setattr(mn, "bots", lambda: [{**b, "neu": b["neu"] and b["bot"] != bid} for b in bots()])
    aus = vg.vergleich(jetzt)
    neu = next(b for b in aus["rangliste"] if b["id"] == bid)
    assert neu["aktiv"] is False and neu["aufstieg"] is None and neu["gruppe"] == "abgeschaltet" and neu["konto"] is None
    assert neu["ist"] == alt["ist"] and neu["nachtgebuehr_r"] == alt["nachtgebuehr_r"]      # mit Abzug wie vorher
    assert bid not in {b["id"] for b in aus["wunsch"]}
    w_aus = _wechsler(monkeypatch, aus)[1]
    assert w_aus[bid]["monate"] and set(w_aus[bid]["monate"]) == set(w_an[bid]["monate"])
    for monat in w_an[bid]["monate"]:
        e_an, e_aus = wv.ergebnis(w_an, monat), wv.ergebnis(w_aus, monat)
        assert set(e_an) == set(e_aus) and e_an == pytest.approx(e_aus, abs=0.0051), monat
        kand = [k["bot"] for k in wv.kandidaten(w_an, monat)]
        assert [k["bot"] for k in wv.kandidaten(w_aus, monat)] == [b for b in kand if b != bid]
    assert aus["gruppe"]["ist"] == an["gruppe"]["ist"] and aus["kombi"] == an["kombi"]
    assert f"| {alt['name']} | abgeschaltet | {alt['ist']['trades']} | " in vg.text(aus)


def test_pine_tp3_steht_abgeschaltet_in_der_rangliste():
    v = vg.vergleich(datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc))
    b = next(b for b in v["rangliste"] if b["id"] == "pine-tp3")
    assert b["aktiv"] is False and b["monate"]["2026-11"] == {"trades": 49, "summe_r": -14.63, "eur": -71.99}
    assert "pine-hand" not in {b["id"] for b in v["rangliste"]}                         # hat nie gehandelt
    assert [b["aktiv"] for b in v["rangliste"]] == sorted((b["aktiv"] for b in v["rangliste"]), reverse=True)


def test_abgeschalteter_bot_ohne_stop_zeigt_prozent_und_keine_r_monate(monkeypatch, tmp_path):
    from suche import mitnutzer as mn
    monkeypatch.setattr(vg, "J", tmp_path)
    (tmp_path / "x-pct").mkdir()
    (tmp_path / "x-pct" / "trades.jsonl").write_text(json.dumps({"pct": -0.5, "closed_utc": "2027-01-04T10:00:00"}) + "\n")
    monkeypatch.setattr(mn, "bots", lambda: [{"bot": "x-pct", "neu": False}, {"bot": "x-nie", "neu": False}])
    (z,) = vg._abgeschaltet(set())
    assert (z["id"], z["einheit"], z["ist"]["summe_r"], z["monate"]) == ("x-pct", "%", -0.5, {})
    assert vg._abgeschaltet({"x-pct"}) == []

    def kaputt():
        raise RuntimeError("Bot-Code fehlt")
    monkeypatch.setattr(mn, "bots", kaputt)
    assert vg._abgeschaltet(set()) == []


def test_kein_journal_mit_trades_faellt_aus_dem_vergleich():
    """Ein abgeschalteter Bot bleibt in suche/mitnutzer.py mit neu False. Nimmt ihn jemand ganz heraus, fehlen seine Trades
    im Monatsvergleich wieder, und dieser Test wird rot."""
    from suche import demo_pruefung as dp
    from suche import mitnutzer as mn
    from suche import zwilling as zw
    bekannt = {b["bot"] for b in mn.bots()} | {p.parent.name for p in dp.laeufe().values()}
    bekannt |= {Path(e["trades"]).parent.name for e in zw.eintraege().values()}
    assert {p.parent.name for p in vg.J.glob("*/trades.jsonl")} <= bekannt


def test_monate_runden_erst_am_ende():
    ts = [{"r": 0.004, "pnl_eur": 0.004, "closed_utc": "2026-12-01T10:00:00"}] * 100
    assert vg._monate(ts) == {"2026-12": {"trades": 100, "summe_r": 0.4, "eur": 0.4}}


def test_bestanden_nach_40_trades_klingt_nicht_nach_beweis(monkeypatch):
    """Drei von zehn wertlosen Bots überstehen die 40 Trades. Die Anzeige sagt darum "Bremse überstanden, kein Beweis",
    für jeden Bot, der heute "bestanden nach 40 Trades" schreibt. Das Journal der Bots bleibt, wie es ist."""
    quellen = [p for o in ("suche", "gold") for p in (vg.ROOT / o).glob("*_bot.py")
               if '"bestanden nach 40' in p.read_text(encoding="utf-8")]
    assert len(quellen) >= 10
    for p in quellen:
        assert f'"{vg.BESTANDEN_40}, Kiron entscheidet' in p.read_text(encoding="utf-8"), p.name
    neu = "Bremse nach 40 Trades überstanden, kein Beweis, Kiron entscheidet über den nächsten Schritt"
    assert vg.urteil_text(vg.BESTANDEN_40 + ", Kiron entscheidet über den nächsten Schritt") == neu
    for gleich in ("läuft (9 von 40 Trades)", "durchgefallen nach 40 Trades, Vorschlag an Kiron: stoppen", None, ""):
        assert vg.urteil_text(gleich) == gleich

    echt = vg.wb._read

    def mit_urteil(pfad, sonst):
        x = echt(pfad, sonst)
        if pfad.name == "gold-zonen.json" and isinstance(x, dict):
            x = {**x, "zusammenfassung": {"urteil": vg.BESTANDEN_40 + ", Kiron entscheidet über den nächsten Schritt"}}
        return x
    monkeypatch.setattr(vg.wb, "_read", mit_urteil)
    v = vg.vergleich()
    assert next(b for b in v["wunsch"] if b["id"] == "gold-zonen")["urteil"] == neu
    assert neu in vg.text(v) and vg.BESTANDEN_40 not in vg.text(v)
    rg = {"frueh": {"ab_trades": 15}, "urteil": {"ab_trades": 40}}
    assert vg.dp.stand_text({"trades": 44}, rg) == "Bremse nach 40 Trades überstanden (44 Trades), kein Beweis"


def test_neue_fassung_zaehlt_allein_neu_und_in_der_gruppe_alles(monkeypatch, tmp_path):
    """Groß-Box seit dem Tagestrend (suche/VORAB_gold_grossbox_trend.yaml): allein ab `fassung_ab`, die Gruppe behält jeden Trade."""
    import shutil
    jetzt = datetime(2027, 1, 20, 8, 0, tzinfo=timezone.utc)
    shutil.copytree(vg.J, tmp_path / "journal")
    monkeypatch.setattr(vg, "J", tmp_path / "journal")
    j = tmp_path / "journal"
    karte = json.loads((j / "gold-grossbox.json").read_text(encoding="utf-8"))
    karte.pop("fassung_ab", None)
    zeile = {"richtung": 1, "pnl_eur": 5.0}
    alt = [{**zeile, "id": f"a{i}", "r": 1.0 if i % 2 else -0.5, "opened_utc": f"2026-12-{i + 1:02d}T10:00:00",
            "closed_utc": f"2026-12-{i + 1:02d}T15:00:00"} for i in range(20)]
    ueber = [{**zeile, "id": "u", "r": 3.0, "opened_utc": "2026-12-28T08:00:00", "closed_utc": "2026-12-29T15:00:00"}]
    neu = [{**zeile, "id": f"n{i}", "r": 2.0, "opened_utc": f"2027-01-{i + 4:02d}T10:00:00", "closed_utc": f"2027-01-{i + 4:02d}T15:00:00"}
           for i in range(3)]
    (j / "gold-grossbox" / "trades.jsonl").write_text("".join(json.dumps(t) + "\n" for t in alt + ueber + neu), encoding="utf-8")

    def lauf(**mehr):
        (j / "gold-grossbox.json").write_text(json.dumps({**karte, **mehr}), encoding="utf-8")
        v = vg.vergleich(jetzt)
        return v, next(b for b in v["wunsch"] if b["id"] == "gold-grossbox")
    v0, b0 = lauf()
    v1, b1 = lauf(fassung_ab="2026-12-28T09:01:00")
    assert b0["ist"]["trades"] == 24 and "fassung_ab" not in b0
    assert b1["fassung_ab"] == "2026-12-28T09:01:00" and b1["ist"]["trades"] == 3 and b1["ist"]["summe_r"] < 6.01
    assert b1["vor_der_fassung"]["trades"] == 21                  # auch der Trade, der beim Wechsel schon offen war
    assert (b1["seit"], b1["start"]) == (b0["seit"], b0["start"])      # danach zählen Gruppe und Tor weiter
    assert "3 " in b1["aufstieg"]["text"] and b1["aufstieg"]["status"] == "sammelt"
    assert v1["gruppe"] == v0["gruppe"] and v1["kombi"] == v0["kombi"] and v1["rangliste"] == v0["rangliste"]
    assert "Regel geändert am 28.12.2026, vorher 21 Trades" in vg.text(v1)
