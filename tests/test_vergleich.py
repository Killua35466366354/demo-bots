"""Vergleich der Demo-Profite und Aufstiegs-Check (suche/vergleich.py, suche/VORAB_aufstieg.yaml)."""
import json
from datetime import datetime, timezone

import pandas as pd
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
    assert {"pine-k5", "scalp-us100", "scalp-de40", "scalp-j225", "gold-staffel", "gold-grossbox"} <= set(w)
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
    assert all(b["aufstieg"]["status"] == "keine_regel" for b in v["wunsch"])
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


def test_glueck_steht_erst_ab_100_trades_und_61_tagen(monkeypatch):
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
    monkeypatch.setattr(vg, "regel_hand", lambda: HAND)
    monkeypatch.setattr(vg, "regel_beweis", lambda: BEWEIS)
    v = vg.vergleich(datetime(2027, 1, 20, 18, 0, tzinfo=timezone.utc))   # die Gruppe hat dann 100 Trades und 61 Tage
    assert v["regel_beweis"] == "festgelegt"
    for a in _echtgeld_staende(v):
        assert ("glueck" in a) == (a["status"] in ("reif", "nicht_reif")), a
    g, gl = v["gruppe"], v["gruppe"]["aufstieg"]["glueck"]
    soll = ALLE["gruppe"]["pf_nach_ausfall" if g["streng"]["draussen"] else "pf_mindestens"]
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
