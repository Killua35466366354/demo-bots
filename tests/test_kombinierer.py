"""Kombinierer (suche/kombinierer.py, suche/VORAB_schatten.yaml): ein Konto, ein Topf, feste Kontoregeln."""
import pandas as pd
import pytest

from suche import kombinierer as k

OHNE = {"hoechstens_offen": None, "je_markt_hoechstens": None, "tagesstopp_pct": None, "gesamtbremse_pct": None}


def t(i, markt, ein, aus, r):
    return {"id": f"b{i}", "markt": markt, "ein": pd.Timestamp(ein), "aus": pd.Timestamp(aus), "r": r}


def test_ohne_grenzen_zaehlt_jeden_trade_und_leere_monate():
    tr = [t(1, "A", "2026-01-05 10:00", "2026-01-05 12:00", 2.0), t(2, "B", "2026-03-02 10:00", "2026-03-02 11:00", -1.0)]
    e = k.topf(tr, OHNE, 1000.0, 10.0)
    assert e["genommen"] == 2 and e["summe_eur"] == 10.0 and e["endstand_eur"] == 1010.0
    assert list(e["monate"]) == ["2026-01", "2026-02", "2026-03"]          # ein Monat ohne Trade zählt mit 0 €
    assert e["schnitt_monat_eur"] == pytest.approx(10.0 / 3, abs=0.01) and e["monate_im_minus"] == 1


def test_hoechstens_offen_und_je_markt():
    tr = [t(1, "A", "2026-01-05 10:00", "2026-01-05 15:00", 1.0), t(2, "B", "2026-01-05 10:05", "2026-01-05 15:00", 1.0),
          t(3, "C", "2026-01-05 10:10", "2026-01-05 15:00", 1.0), t(4, "A", "2026-01-05 16:00", "2026-01-05 17:00", 1.0)]
    e = k.topf(tr, {**OHNE, "hoechstens_offen": 2}, 1000.0, 10.0)
    assert e["genommen"] == 3 and e["verpasst"] == {"hoechstens_offen": 1}
    tr.append(t(5, "A", "2026-01-05 16:30", "2026-01-05 18:00", 5.0))    # A ist noch belegt (Trade 4 bis 17:00)
    e = k.topf(tr, {**OHNE, "je_markt_hoechstens": 1}, 1000.0, 10.0)
    assert e["verpasst"] == {"je_markt": 1} and e["summe_eur"] == 40.0     # Trade 4 kam nach dem Ausstieg von Trade 1


def test_ausstieg_genau_beim_einstieg_macht_platz():
    tr = [t(1, "A", "2026-01-05 10:00", "2026-01-05 12:00", 1.0), t(2, "A", "2026-01-05 12:00", "2026-01-05 13:00", 1.0)]
    assert k.topf(tr, {**OHNE, "je_markt_hoechstens": 1}, 1000.0, 10.0)["genommen"] == 2


def test_tagesstopp_zaehlt_nur_geschlossene_trades_des_tages():
    tr = [t(1, "A", "2026-01-05 08:00", "2026-01-05 09:00", -3.0), t(2, "B", "2026-01-05 10:00", "2026-01-05 11:00", 1.0),
          t(3, "B", "2026-01-06 10:00", "2026-01-06 11:00", 1.0)]
    e = k.topf(tr, {**OHNE, "tagesstopp_pct": 3}, 1000.0, 10.0)
    assert e["verpasst"] == {"tagesstopp": 1} and e["genommen"] == 2


def test_gesamtbremse_stoppt_alles_danach():
    tr = [t(i, "A", f"2026-01-{5 + i:02d} 10:00", f"2026-01-{5 + i:02d} 11:00", -10.0) for i in range(3)]
    tr.append(t(9, "B", "2026-01-20 10:00", "2026-01-20 11:00", 50.0))
    e = k.topf(tr, {**OHNE, "gesamtbremse_pct": 20}, 1000.0, 10.0)
    assert e["genommen"] == 2 and e["verpasst"] == {"gesamtbremse": 2} and e["summe_eur"] == -200.0
    assert e["gesamtbremse_seit"].startswith("2026-01-07")


def test_regeln_sind_versiegelt_und_wie_im_plan():
    rg = k.regel(pruefen=True)
    assert rg is not None, "Prüfsumme von VORAB_schatten.yaml fehlt im Protokoll"
    assert rg["topf_eur"] == 1000 and rg["risiko_je_trade_pct"] == 1.0
    assert rg["regeln"]["konto"] == {"hoechstens_offen": 3, "je_markt_hoechstens": 1, "tagesstopp_pct": 3,
                                     "gesamtbremse_pct": 20}


def test_demo_trades_wie_im_vergleich():
    """Der Kombinierer zählt genau die Trades, die der Demo-Vergleich für die Gruppe und die Kern-Kombi zählt."""
    g, v = k.demo_gruppen()
    if v.get("gruppe"):
        assert len(g["demo_gruppe"]) == v["gruppe"]["ist"]["trades"]
        r = sum(x["r"] for x in g["demo_gruppe"])
        assert r == pytest.approx(v["gruppe"]["ist"]["summe_r"], abs=0.02)
    assert len(g["demo_kern"]) == v["kombi"]["ist"]["trades"]
    for x in g["demo_gruppe"]:
        assert x["ein"] <= x["aus"] and x["markt"]


def test_satz_ohne_doppelpunkt_und_semikolon():
    rg = k.regel(pruefen=False)
    tr = [t(1, "A", "2026-01-05 10:00", "2026-01-05 12:00", 2.0)]
    s = {"tag": "2026-01-06", "gruppen": {"demo_gruppe": k.alle_regeln(tr, rg)}}
    satz = k.satz(s)
    assert "+20 €" in satz and ":" not in satz and ";" not in satz and "Nicht dabei" not in satz


def _vergleich(mitglieder, draussen, streng=None):
    """streng: (Mitglieder ohne Hand-Bots, ihre Trades ohne Hand-Ausstiege) oder None ohne VORAB_aufstieg_regel.yaml."""
    def vergleich(now=None, sammeln=None):
        zeit = {"opened_utc": "2026-12-01T10:00:00", "closed_utc": "2026-12-01T12:00:00"}
        sammeln["gruppe"] = {"gold-cb": [{**zeit, "r": 2.0, "entry": 4000.0, "stop_start": 3980.0}],
                             "pine-tp3": [{**zeit, "r": -3.0, "entry": 4000.0, "stop_start": 3990.0}], "scalp-de40": []}
        sammeln["kern"] = {}
        gruppe = {"mitglieder": mitglieder, "draussen": [{"id": b, "warum": "Gewinnfaktor"} for b in draussen]}
        sammeln["gruppe_streng"] = None
        if streng:
            sammeln["gruppe_streng"] = {b: ts for b, ts in sammeln["gruppe"].items() if b in streng[0]} | streng[1]
            gruppe["streng"] = {"mitglieder": streng[0], "draussen": []}
        return {"gruppe": gruppe}
    return vergleich


def test_herausgefallene_bots_werden_genannt_und_daneben_gerechnet(monkeypatch):
    from suche import vergleich as vg
    monkeypatch.setattr(k, "_gold_duo", lambda now: None)
    monkeypatch.setattr(vg, "vergleich", _vergleich(["gold-cb", "scalp-de40"], ["pine-tp3"]))
    s = k.stand()
    assert s["draussen"] == ["pine-tp3"] and list(s["gruppen"]) == ["demo_gruppe", "demo_kern", "demo_mit_draussen"]
    assert s["gruppen"]["demo_gruppe"]["ohne_grenzen"]["summe_eur"] == 20.0          # die versiegelte Gruppe bleibt
    mit = s["gruppen"]["demo_mit_draussen"]["ohne_grenzen"]
    assert mit["summe_eur"] == -10.0 and mit["trades"] == 2 and s["margin_geschaetzt"]["demo_mit_draussen"] == [0, 2]
    assert "Nicht dabei ist pine-tp3" in s["satz"] and "−10 € nach 2 Trades" in s["satz"]
    assert ":" not in s["satz"] and ";" not in s["satz"]
    text = k.bericht(s)
    assert "## Gruppe aller Bots (wie im Demo-Vergleich), ohne pine-tp3" in text
    assert "## Zum Vergleich die Gruppe mit pine-tp3" in text


def test_ohne_herausgefallene_trades_kein_vergleich(monkeypatch):
    from suche import vergleich as vg
    monkeypatch.setattr(k, "_gold_duo", lambda now: None)
    monkeypatch.setattr(vg, "vergleich", _vergleich(["gold-cb", "pine-tp3"], ["scalp-de40"]))   # draussen, aber ohne Trade
    s = k.stand()
    assert "draussen" not in s and "demo_mit_draussen" not in s["gruppen"] and "Nicht dabei" not in s["satz"]
    assert "Zum Vergleich die Gruppe" not in k.bericht(s)


def test_hand_bot_steht_nicht_im_ersten_satz_sondern_daneben(monkeypatch):
    """pine-k5 zählt für echtes Geld nie in der Gruppe (suche/VORAB_aufstieg_regel.yaml), am 01.01.2027 kam ihr Plus ganz von ihm."""
    from suche import vergleich as vg
    monkeypatch.setattr(k, "_gold_duo", lambda now: None)
    monkeypatch.setattr(vg, "vergleich", _vergleich(["gold-cb", "pine-tp3"], [], (["pine-tp3"], {})))      # gold-cb als Hand-Bot
    s = k.stand()
    assert list(s["gruppen"]) == ["demo_streng", "demo_gruppe", "demo_kern"] and s["hand_bots"] == ["gold-cb"]
    assert [s["gruppen"][g]["ohne_grenzen"]["summe_eur"] for g in ("demo_streng", "demo_gruppe")] == [-30.0, -10.0]
    assert "stehen bei −30 € nach 1 Trades" in s["satz"] and "Nicht dabei ist gold-cb, weil Kiron dort von Hand" in s["satz"]
    assert "Mit diesen Trades sind es ohne Grenzen −10 € nach 2 Trades" in s["satz"] and ":" not in s["satz"]
    assert k.bericht(s).index("## Gruppe aller Bots ohne Hand-Ausstiege") < k.bericht(s).index("## Zum Vergleich die Gruppe mit Kirons")


def test_einzelner_hand_ausstieg_und_kein_hand_ausstieg(monkeypatch):
    from suche import vergleich as vg
    monkeypatch.setattr(k, "_gold_duo", lambda now: None)
    alle = ["gold-cb", "pine-tp3"]
    monkeypatch.setattr(vg, "vergleich", _vergleich(alle, [], (["gold-cb"], {"pine-tp3": []})))
    s = k.stand()
    assert s["gruppen"]["demo_streng"]["ohne_grenzen"]["summe_eur"] == 20.0
    monkeypatch.setattr(vg, "vergleich", _vergleich(alle, [], (alle, {"pine-tp3": []})))             # nur ein Trade von Hand
    s = k.stand()
    assert s["hand_bots"] == [] and "Nicht dabei sind die Trades, die Kiron von Hand geschlossen hat." in s["satz"]
    monkeypatch.setattr(vg, "vergleich", _vergleich(alle, [], (alle, {})))                            # alles wie immer
    s = k.stand()
    assert list(s["gruppen"]) == ["demo_gruppe", "demo_kern"] and "von Hand" not in s["satz"] and "hand_bots" not in s


def test_strenge_gruppe_wie_im_vergleich():
    g, v = k.demo_gruppen()
    if "demo_streng" in g:
        assert len(g["demo_streng"]) == v["gruppe"]["streng"]["ist"]["trades"]
        assert sum(x["r"] for x in g["demo_streng"]) == pytest.approx(v["gruppe"]["streng"]["ist"]["summe_r"], abs=0.02)
        assert "pine-k5" not in {x["id"] for x in g["demo_streng"]}


# ---------------------------------------------------------------------------------------------------------------------
# Margin-Ampel (suche/VORAB_kombinierer_margin.yaml)

def test_margin_regel_versiegelt_und_wie_besprochen():
    m = k.regel_margin(pruefen=True)
    assert m is not None, "Prüfsumme von VORAB_kombinierer_margin.yaml fehlt im Protokoll"
    assert m["regeln"]["konto_margin"] == {"hoechstens_offen": 3, "je_markt_hoechstens": 1, "tagesstopp_pct": 3,
                                           "gesamtbremse_pct": 20, "margin_hoechstens_pct": 30}
    assert m["margin"]["hebel"]["EURUSD"] == 30 and m["margin"]["hebel"]["GOLD"] == 20
    alle = k.mit_margin(k.regel(pruefen=True), m)["regeln"]
    assert alle["konto"] == {"hoechstens_offen": 3, "je_markt_hoechstens": 1, "tagesstopp_pct": 3,
                             "gesamtbremse_pct": 20}                     # die alten Regeln bleiben unverändert


def test_margin_eines_vortag_trades():
    m = k.regel_margin(pruefen=False)
    roh = {"entry": 1.10453, "stop_level": 1.10479, "exit": 1.1048, "r": -1.038}
    a = k.stop_abstand(roh)
    assert a == pytest.approx(0.00026)
    assert 10 * k.margin_je_r("EURUSD", roh["entry"], a, m) == pytest.approx(1416, abs=1)   # mehr als der ganze Topf
    assert k.stop_abstand({"entry": 2000.0, "exit": 2010.0, "r": 0.5}) == pytest.approx(20.0)  # aus Ausstieg und R
    assert k.stop_abstand({"entry": 2000.0, "exit": 2001.0, "r": 0.1}) is None                  # R zu klein
    assert k.margin_je_r("XYZ", 100.0, 1.0, m) == pytest.approx(10.0)                          # Hebel sonst 10


def test_margin_ampel_im_topf():
    regel = {**OHNE, "margin_hoechstens_pct": 30}
    tr = [t(1, "A", "2026-01-05 10:00", "2026-01-05 15:00", 1.0), t(2, "B", "2026-01-05 10:05", "2026-01-05 15:00", 1.0),
          t(3, "C", "2026-01-05 10:10", "2026-01-05 15:00", 1.0), t(4, "D", "2026-01-05 10:15", "2026-01-05 15:00", 1.0)]
    for x, mj in zip(tr, [15.0, 10.0, 50.0, None]):
        x["margin_je_r"] = mj                       # 150 €, 100 €, 500 € und unbekannt bei 10 € je R
    e = k.topf(tr, regel, 1000.0, 10.0)
    assert e["genommen"] == 2 and e["verpasst"] == {"margin": 1, "margin_unbekannt": 1}
    assert e["groesste_margin_eur"] == 250.0
    tr[1]["margin_je_r"] = 16.0                     # 150 + 160 = 310 € > 300 €
    assert k.topf(tr, regel, 1000.0, 10.0)["verpasst"]["margin"] == 2
    assert k.topf(tr, OHNE, 1000.0, 10.0)["genommen"] == 4      # ohne Ampel zählt Margin nicht


def test_margin_auffuellen_nach_bot_dann_markt():
    tr = [{"id": "a", "markt": "GOLD", "margin_je_r": 10.0}, {"id": "a", "markt": "GOLD", "margin_je_r": 14.0},
          {"id": "a", "markt": "GOLD", "margin_je_r": None}, {"id": "b", "markt": "GOLD", "margin_je_r": None},
          {"id": "c", "markt": "DE40", "margin_je_r": None}]
    k.margin_auffuellen(tr)
    assert tr[2]["margin_je_r"] == 12.0 and tr[2]["margin_geschaetzt"]
    assert tr[3]["margin_je_r"] == 12.0                                  # Median des Marktes
    assert tr[4]["margin_je_r"] is None                                  # nichts bekannt: Margin unbekannt


# ---------------------------------------------------------------------------------------------------------------------
# Erster Stop statt nachgezogener Stop (suche/VORAB_kombinierer_margin_stop.yaml)

def test_margin_nimmt_den_ersten_stop():
    staffel = {"entry": 3898.92, "stop": 3894.94, "dist": 16.2, "exit": 3894.94, "r": -0.246}    # stop ist nachgezogen
    assert k.stop_abstand(staffel) == 16.2
    assert k.stop_abstand(staffel, erster_stop=False) == pytest.approx(3.98)
    assert k.stop_abstand({"entry": 100.0, "stop_start": 98.0, "stop": 99.5, "dist": 1.0}) == 2.0
    assert k.stop_abstand({"entry": 100.0, "stop_plan": 103.0, "stop_level": 99.0}) == 3.0
    assert k.stop_abstand({"entry": 100.0, "stop_dist": 4.0, "stop": 99.0}) == 4.0
    assert k.stop_abstand({"entry": 100.0, "stop": 99.0}) == 1.0                                 # nur ein Feld bekannt
    assert k.stop_abstand({"entry": 100.0, "stop_start": 60.0, "dist": 0, "stop": True, "exit": 104.0, "r": 2.0}) == 2.0
    assert k.stop_abstand({"entry": None, "dist": 1.0}) is None and k.stop_abstand({"entry": 100.0}) is None


def test_neue_reihenfolge_gilt_nur_mit_siegel(monkeypatch):
    m = k.regel_margin(pruefen=True)
    assert m["erster_stop"], "Prüfsumme von VORAB_kombinierer_margin_stop.yaml fehlt im Protokoll"
    roh = [{"entry": 3898.92, "stop": 3894.94, "dist": 16.2, "exit": 3894.94, "r": -0.246,
            "opened_utc": "2026-11-13T10:00:00", "closed_utc": "2026-11-13T11:00:00"}]
    neu = k.als_konto_trades("gold-staffel", roh, m)[0]["margin_je_r"]
    assert neu == pytest.approx(3898.92 / 16.2 / 20)
    monkeypatch.setattr(k, "journal_lines", lambda: [f"- x: {k.KEY_M}{k.sha256_text(k.VORAB_M.read_text(encoding='utf-8'))}"])
    alt = k.regel_margin(pruefen=True)
    assert alt is not None and not alt["erster_stop"]
    assert k.als_konto_trades("gold-staffel", roh, alt)[0]["margin_je_r"] == pytest.approx(3898.92 / 3.98 / 20)
