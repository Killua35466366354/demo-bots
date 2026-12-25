"""Verbund-Bot (suche/verbund.py und der vierte Kopierer in suche/buendel_bot.py, Regeln suche/VORAB_verbund_bot.yaml):
Einsatz je Trade, Grenzen, Weltcheck und das gemeinsame Konto mit V1. Nur erfundene Kontonummern und ein erfundener Broker."""
import json
from datetime import timedelta, timezone

import pandas as pd
import pytest

from suche import buendel_bot as bb
from suche import verbund as vb
from tests.test_buendel_bot import (BUENDEL, HAUPT, JETZT, QUELLE, V1, BrokerV1, umgebung,  # noqa: F401 - umgebung wirkt von selbst
                                    v1_lauf)

REGEL = bb.lade_regel(bb.VORAB_VERBUND)
R = REGEL["verbund"]
Z = R["zeitplan"]
T = pd.Timestamp(JETZT.astimezone(timezone.utc)).tz_localize(None)      # Montag, 23.11.2026, 15:00 UTC


def tageskerzen(bis: str, n: int = 320, trend: bool = True, stunde: int = 0, sonntage: bool = False, spanne: float = 0.01,
                spanne_neu: float | None = None) -> list[dict]:
    """Tageskerzen wie von Capital.com. Die Kerze eines Handelstags beginnt um `stunde` Uhr UTC, ab 21 Uhr am Vorabend."""
    out, tage = [], pd.date_range(end=bis, periods=n, freq="D")
    kurs = 4000.0
    for i, tag in enumerate(tage):
        wt = tag.weekday()
        if wt == 5 or (wt == 6 and not sonntage):
            continue
        kurs *= 1.002 if trend or i % 2 else 0.998
        s = spanne_neu if spanne_neu is not None and i >= n - 14 else spanne
        start = tag + pd.Timedelta(hours=stunde) - (pd.Timedelta(days=1) if stunde >= 21 else pd.Timedelta(0))
        halb = kurs * s / 2 * (0.1 if wt == 6 else 1)
        out.append({"snapshotTimeUTC": start.strftime("%Y-%m-%dT%H:%M:%S"), "highPrice": {"bid": kurs + halb},
                    "lowPrice": {"bid": kurs - halb}, "closePrice": {"bid": kurs}})
    return out


class Broker(BrokerV1):
    """"Account 3" mit Tageskerzen. `kerzen` je Markt, ohne Eintrag gibt es einen Fehler wie bei einer Störung."""

    def __init__(self, kerzen=None, **kw):
        super().__init__(**{"frei": 5000.0, **kw})
        self.kerzen = {} if kerzen is None else kerzen
        self.gelesen = []

    def market(self, epic):
        m = super().market(epic)
        if epic == "GBPUSD":                               # bei Devisen sind Abstand und Aufschlag kleiner als beim DAX
            m["snapshot"]["offer"] = m["snapshot"]["bid"] + 0.0001
            m["snapshot"]["decimalPlacesFactor"] = 5
            m["dealingRules"]["minStopOrProfitDistance"]["value"] = 0.0005
        return m

    def prices(self, epic, resolution, max_count):
        self.gelesen.append((epic, resolution, max_count))
        return self.kerzen[epic]


@pytest.fixture(autouse=True)
def konto(monkeypatch, tmp_path):
    monkeypatch.setattr(bb, "V1_KONTO", BUENDEL)
    monkeypatch.setenv("VERBUND_WELT", str(tmp_path / "keine-datei.json"))


def journal(tmp_path, **offen):
    """Journal aller Mitglieder. offen["gold_zonen"]="Z1" legt einen offenen Trade in der Datei von gold-zonen an."""
    for m in REGEL["mitglieder"].values():
        p = tmp_path / m["datei"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    je_datei: dict = {}
    for name, deal in offen.items():
        bot = name.replace("_", "-")
        m = REGEL["mitglieder"][bot]
        d = je_datei.setdefault(m["datei"], {})
        if m["konto"] == "konto_id" and not m.get("konto_feld"):
            d["konto_id"] = QUELLE
        trade = deal if isinstance(deal, (dict, list)) else {"dealId": deal}
        stufen = m["feld"].replace("*", "M").split(".")
        for s in stufen[:-1]:
            d = d.setdefault(s, {})
        d[stufen[-1]] = trade
        if m.get("konto_feld"):
            d["konto_id"] = QUELLE
    for datei, d in je_datei.items():
        (tmp_path / datei).write_text(json.dumps(d), encoding="utf-8")
    return tmp_path


def lauf(broker, tmp_path, state=None, now=JETZT, send=True):
    return bb.run(broker, state or {}, now, send_orders=send, jdir=tmp_path, konten_daten={"haupt": HAUPT, "frei": [QUELLE]},
                  regel=REGEL, vorab=bb.VORAB_VERBUND)


def sichern(st, fertige, regel, tmp_path):
    """Schreibt Zustand und Karte wie der echte Lauf, aber ins erfundene Journal."""
    bb.schreiben(st, [], fertige, regel, tmp_path / regel["bot_id"], tmp_path / f"{regel['bot_id']}.json")


def test_eine_karte_ueberschreibt_nie_eine_regeldatei(tmp_path):
    with pytest.raises(RuntimeError, match="keine Karte"):
        bb.schreiben({}, [], [], REGEL, tmp_path / "verbund", tmp_path / "VORAB_verbund_bot.yaml")
    assert not list(tmp_path.iterdir())


def leerer_lauf(broker=None, state=None, regel=REGEL, now=JETZT):
    """Ein Lauf-Objekt ohne Broker, nur für die Rechnung."""
    x = bb.Lauf(broker, state or {}, now, regel, True, True)
    return x


def fake_kopie(bot, seite, risiko, epic="GOLD", margin=10.0):
    return {"quelle": bot, "epic": epic, "richtung": seite, "risiko_eur": risiko, "margin_eur": margin, "dealId": f"X-{bot}-{seite}"}


# ---------- Regeldatei ----------

def test_regel_passt_zu_den_bots_und_zu_ihrem_konto():
    assert REGEL["bot_id"] == bb.VERBUND_ID == vb.BOT_ID == "verbund" and REGEL["konto_name"] == bb.V1_KONTO_NAME == "Account 3"
    assert REGEL["geld"]["kapital_eur"] * REGEL["geld"]["risiko_anteil"] == REGEL["geld"]["risiko_eur"] == 5
    assert set(REGEL["mitglieder"]) == set(Z["vorteil"]) and len(REGEL["mitglieder"]) == 19
    assert {m["gruppe"] for m in REGEL["mitglieder"].values()} == set(Z["abweichung"]) == {"gold", "index", "devisen"}
    assert set(REGEL["sperr_maerkte"]) == {"BTCUSD", "ETHUSD"}
    assert not {e for m in REGEL["mitglieder"].values() for e in m["maerkte"]} & set(REGEL["sperr_maerkte"])
    assert not {"krypto-bollinger", "pine-k5", "gold-ausbruch4h-vier", "uebung-coinbase"} & set(REGEL["mitglieder"])
    for g, teile in Z["abweichung"].items():
        assert set(teile) == set(vb.STUFEN), g
        for k, werte in teile.items():
            assert set(werte) <= set(vb.STUFEN[k]), (g, k)
    assert R["welt"]["von"] == "2027-01-04" and R["welt"]["bis"] == "2027-01-29" and R["welt"]["anteil"] == 0.25


def test_maerkte_der_mitglieder_stimmen_mit_ihrem_code():
    """Der Bot fragt, ob ein Mitglied in allen seinen Märkten pausiert. Dafür muss die Liste stimmen."""
    from suche import modell_indizes_bot, tokio_bot, vix_sprung_bot, welt4h_bot, williams_bot
    m = REGEL["mitglieder"]
    for bot, modul in {"modell-indizes": modell_indizes_bot, "tokio-usdjpy": tokio_bot, "vix-sprung": vix_sprung_bot,
                       "welt-ausbruch4h": welt4h_bot, "williams-us": williams_bot}.items():
        echt = getattr(modul, "MAERKTE", None) or getattr(modul, "EPICS", None)
        if echt is None:
            echt = [modul.EPIC]
        werte = echt.values() if isinstance(echt, dict) else echt
        epics = {w if isinstance(w, str) else w["epic"] if isinstance(w, dict) else getattr(w, "epic", w) for w in werte}
        assert set(m[bot]["maerkte"]) == epics, bot


def test_neue_uebungs_bots_auf_gold_zaehlen_vorsichtig():
    """Ohne einen einzigen Demo-Trade: halbe Mitte in der Tabelle, zusammen eine Wette, und Krypto bleibt draußen."""
    from suche import uebung_bots
    gold = {b.bot_id for b in uebung_bots.BOTS if b.maerkte == ("GOLD",)}
    assert gold == {b for b in REGEL["mitglieder"] if b.startswith("uebung-")} == {"uebung-gold-hoch15", "uebung-gold-schub"}
    assert all(Z["vorteil"][b] == pytest.approx(Z["mitte"] / 2, abs=1e-5) for b in gold)
    assert {REGEL["mitglieder"][b]["wette"] for b in gold} == {"uebung-gold"}
    x = leerer_lauf(Broker())
    x.st["kopien"] = {str(i): fake_kopie(b, 1, 5) for i, b in enumerate(sorted(gold))}
    assert x.einsatz.teile("gold-zonen", "GOLD", 1, T, {})["verstaerken"] == 1.25


# ---------- Merkmale ----------

def test_merkmale_zeit_nach_berliner_uhr_und_us_terminen():
    assert vb.merkmale_zeit(T) == {"tageszeit": "nachmittag", "wochentag": "mo", "termin": "sonst"}
    assert vb.merkmale_zeit(pd.Timestamp("2026-07-01 05:59"))["tageszeit"] == "nacht"          # 07:59 im Sommer
    assert vb.merkmale_zeit(pd.Timestamp("2026-07-01 06:00"))["tageszeit"] == "vormittag"
    assert vb.merkmale_zeit(pd.Timestamp("2026-12-01 17:00"))["tageszeit"] == "abend"          # 18:00 im Winter
    assert vb.merkmale_zeit(pd.Timestamp("2026-11-22 23:30"))["wochentag"] == "mo"             # in Berlin ist schon Montag
    termin = vb.termine()[-3]
    assert vb.merkmale_zeit(termin)["termin"] == "tag_davor" == vb.merkmale_zeit(termin - pd.Timedelta(hours=24))["termin"]
    assert vb.merkmale_zeit(termin - pd.Timedelta(hours=24, minutes=1))["termin"] in ("sonst", "tag_davor")
    assert any(z >= pd.Timestamp("2027-06-01") for z in vb.termine()), "Termine für 2027 fehlen in gold/v2/termine.yaml"


@pytest.mark.parametrize("stunde", [0, 21, 22, 23])
def test_lage_bei_jeder_startzeit_der_tageskerze(stunde):
    a = vb.lage(tageskerzen("2026-11-23", stunde=stunde), T, Z)
    assert (a["marktlage"], a["unruhe"]) == ("trend", "normal")
    b = vb.lage(tageskerzen("2026-11-23", stunde=stunde, trend=False), T, Z)
    assert b["marktlage"] == "seitwaerts"
    c = vb.lage(tageskerzen("2026-11-23", stunde=stunde, spanne_neu=0.02), T, Z)
    assert c["unruhe"] == "unruhig"


def test_lage_nimmt_nie_den_laufenden_tag():
    kerzen = tageskerzen("2026-11-23")
    vorher = vb.lage(kerzen, T, Z)
    assert vorher["bis"] == "2026-11-21T00:00"                     # Freitag, der Montag läuft noch
    kerzen[-1]["highPrice"]["bid"] *= 3
    kerzen[-1]["closePrice"]["bid"] *= 0.5
    assert vb.lage(kerzen, T, Z) == vorher


def test_lage_rechnet_die_sonntagskerze_zum_montag():
    ohne, mit = tageskerzen("2026-11-20"), tageskerzen("2026-11-20", sonntage=True)
    n = lambda k: len({pd.Timestamp(x["snapshotTimeUTC"]).normalize() for x in k})             # noqa: E731
    assert n(mit) > n(ohne)
    # dieselben Handelstage: eine kleine Sonntagskerze darf die mittlere Tagesspanne nicht drücken
    assert vb.lage(mit, T, Z)["unruhe"] == "normal"
    # nur ein Sonntag nach der letzten vollen Kerze: der Montag zählt erst, wenn er selbst fertig ist
    assert vb.lage(tageskerzen("2026-11-22", sonntage=True), T, Z)["bis"] == "2026-11-21T00:00"


def test_lage_bleibt_leer_bei_alten_fehlenden_oder_kaputten_kerzen():
    leer = {"marktlage": None, "unruhe": None, "bis": None}
    assert vb.lage([], T, Z) == vb.lage(None, T, Z) == leer
    assert vb.lage(tageskerzen("2026-11-13"), T, Z) == leer                                    # älter als 6 Tage
    kurz = vb.lage(tageskerzen("2026-11-23", n=100), T, Z)
    assert kurz["marktlage"] == "trend" and kurz["unruhe"] is None                             # zu wenig für die Unruhe
    kaputt = tageskerzen("2026-11-23")
    kaputt[5] = {"snapshotTimeUTC": None, "highPrice": None}
    assert vb.lage(kaputt, T, Z)["marktlage"] == "trend"


# ---------- Der Faktor ----------

def test_vorhersage_und_zeitfaktor():
    m = {"tageszeit": "nacht", "wochentag": "mo", "marktlage": "trend", "unruhe": "normal", "termin": "sonst"}
    e = vb.vorhersage(Z, "gold-cb", "gold", m)
    assert e == pytest.approx(0.12688 + 0.09763 + 0.03771 + 0.15312 + 0.02214 + 0.01352)
    assert vb.zeitfaktor(e, Z) == 1.5
    assert vb.zeitfaktor(0.0, Z) == vb.zeitfaktor(-0.1, Z) == 0.0
    assert vb.zeitfaktor(0.001, Z) == 0.5 and vb.zeitfaktor(Z["bezug"], Z) == pytest.approx(1.0)
    ohne = vb.vorhersage(Z, "gold-cb", "gold", {**m, "marktlage": None, "unruhe": None})
    assert ohne == pytest.approx(e - 0.15312 - 0.02214)
    assert vb.vorhersage(Z, "neuer-bot", "krypto", m) == Z["mitte"]


def test_gesamt_hat_hoechstens_den_faktor_zwei_und_eine_gegenstrategie_mindestens_eins():
    assert vb.gesamt(1.5, 1.5, 1.5, False, 1.25, R) == 2.0
    assert vb.gesamt(0.0, 1.5, 1.5, True, 1.25, R) == 0.0                 # Pause bleibt Pause
    assert vb.gesamt(0.5, 1.0, 1.0, False, 1.0, R) == 0.5
    assert vb.gesamt(0.5, 1.0, 1.0, True, 1.0, R) == 1.0
    assert vb.gesamt(1.0, 1.0, 1.25, False, 0.75, R) == pytest.approx(0.9375)
    v = {"zeit": 0.8, "einspringen": 1.2, "verstaerken": 1.25, "gegen": False, "welt": 1.25}
    assert vb.ohne_teil(v, "zeit", R) == pytest.approx(1.2 * 1.25 * 1.25)
    assert vb.ohne_teil(v, "welt", R) == pytest.approx(0.8 * 1.2 * 1.25)
    assert vb.ohne_teil({**v, "gegen": True, "zeit": 0.5, "einspringen": 1.0, "verstaerken": 1.0}, "gegen", R) == pytest.approx(0.625)


def test_verstaerken_zaehlt_dieselbe_wette_einmal_und_nur_dieselbe_richtung_und_gruppe():
    x = leerer_lauf(Broker())
    v = lambda bot, seite=1, epic="GOLD": x.einsatz.teile(bot, epic, seite, T, {})             # noqa: E731
    assert v("gold-zonen")["verstaerken"] == 1.0
    x.st["kopien"] = {"1": fake_kopie("gold-cb", 1, 5), "2": fake_kopie("gold-staffel", 1, 5)}
    assert v("gold-zonen")["verstaerken"] == 1.25 and v("gold-zonen")["mit"] == ["gold-cb"]    # beide sind eine Wette
    assert v("gold-staffel")["verstaerken"] == 1.0                                             # die eigene Wette zählt nie
    assert v("gold-zonen", -1)["verstaerken"] == 1.0
    assert v("scalp-de40", 1, "DE40")["verstaerken"] == 1.0                                    # andere Gruppe
    x.st["kopien"] |= {"3": fake_kopie("gold-ausbruch4h", 1, 5), "4": fake_kopie("gold-grossbox", 1, 5)}
    assert v("gold-zonen")["verstaerken"] == 1.5                                               # höchstens plus 50 %


def test_gegenstrategie_wird_nie_verkleinert():
    x = leerer_lauf(Broker())
    x.st["kopien"] = {"1": fake_kopie("gold-ausbruch4h", 1, 5)}
    v = x.einsatz.teile("gold-staffel", "GOLD", -1, T, {})
    assert v["gegen"] is True and v["zeit"] < 0.7 and v["gesamt"] == 1.0
    assert x.einsatz.teile("gold-staffel", "GOLD", 1, T, {})["gegen"] is False


def test_pausieren_bots_springen_die_anderen_ein():
    x = leerer_lauf(Broker())
    abend = pd.Timestamp("2026-11-25 18:00")                               # Mittwoch abend, schlecht für Gold
    x.now = abend
    assert x.einsatz.zeit("gold-staffel", "GOLD", abend)[0] < 0
    v = x.einsatz.teile("gold-staffel", "GOLD", 1, abend, {})
    assert v["zeit"] == 0 and v["grund"] == "Zeitplan: Pause"
    n, pause = x.einsatz.pausen(abend, {})
    assert n == 19 and pause >= 3
    w = x.einsatz.teile("scalp-de40", "DE40", 1, abend, {})
    assert w["einspringen"] == pytest.approx(min(19 / (19 - pause), 1.5), abs=1e-4) and w["pausen"] == pause
    # ein ausgeschiedenes Mitglied zählt weder als Bot noch als Pause
    n2, pause2 = x.einsatz.pausen(abend, {"gold-staffel": "zu schwach"})
    assert (n2, pause2) == (18, pause - 1)


# ---------- Grenzen ----------

def einsatz(x, bot="gold-zonen", epic="GOLD", seite=1, je_euro=1.0, frei=5000.0, deal="D", **mehr):
    return x.einsatz.einsatz({"bot": bot, "dealId": deal, **mehr}, epic, seite, T, je_euro, frei, {})


def fester_faktor(monkeypatch, faktor):
    monkeypatch.setattr(vb.Einsatz, "teile", lambda self, *a: {"zeit": faktor, "einspringen": 1.0, "verstaerken": 1.0, "gegen": False,
                                                              "welt": 1.0, "gesamt": faktor})


def test_grundeinsatz_waechst_und_schrumpft_mit_dem_gedachten_konto(monkeypatch):
    fester_faktor(monkeypatch, 1.0)
    assert einsatz(leerer_lauf())["ziel_eur"] == 5.0
    assert einsatz(leerer_lauf(state={"summe_eur": 250.0}))["ziel_eur"] == 7.5
    assert einsatz(leerer_lauf(state={"summe_eur": -50.0, "hoechst": 500.0}))["ziel_eur"] == 4.5


def test_halber_einsatz_nach_einem_tiefen_rueckgang(monkeypatch):
    fester_faktor(monkeypatch, 1.0)
    x = leerer_lauf(state={"summe_eur": -75.0, "hoechst": 500.0})                              # 15 % unter dem Hoch
    assert einsatz(x)["ziel_eur"] == pytest.approx(4.25 / 2) and x.st["halb"] is True
    x = leerer_lauf(state={"summe_eur": -50.0, "hoechst": 500.0, "halb": True})                # 10 %, noch nicht unter 7,5 %
    assert einsatz(x)["ziel_eur"] == 2.25
    x = leerer_lauf(state={"summe_eur": -35.0, "hoechst": 500.0, "halb": True})                # 7 %, wieder voll
    assert einsatz(x)["ziel_eur"] == 4.65 and x.st["halb"] is False


def test_gruppe_hoechstens_vier_prozent_und_zusammen_hoechstens_acht(monkeypatch):
    fester_faktor(monkeypatch, 2.0)
    x = leerer_lauf()
    x.st["kopien"] = {"1": fake_kopie("gold-cb", 1, 13)}                                       # 4 % von 500 € sind 20 €
    v = einsatz(x)
    assert v["ziel_eur"] == 7.0 and v["begrenzt"] == "Gruppe"
    x.st["kopien"] = {"1": fake_kopie("gold-cb", 1, 18)}
    assert einsatz(x)["grund"] == "Grenze Gruppe: nur noch 2.00 € Risiko frei"                 # weniger als der halbe Grundeinsatz
    assert einsatz(x, seite=-1, deal="E")["ziel_eur"] == 10.0                                  # dagegen ist Platz
    x.st["kopien"] = {"1": fake_kopie("gold-cb", 1, 17), "2": fake_kopie("scalp-de40", 1, 17), "3": fake_kopie("tokio-usdjpy", 1, 3)}
    v = einsatz(x, bot="r6-london-gbpusd", epic="GBPUSD", deal="F")
    assert v["ziel_eur"] == 3.0 and v["begrenzt"] == "alles zusammen"


def test_margin_hoechstens_die_haelfte_und_geld_beim_broker_bleibt_frei(monkeypatch):
    fester_faktor(monkeypatch, 1.0)
    x = leerer_lauf()
    x.st["kopien"] = {"1": fake_kopie("scalp-de40", 1, 5, margin=200.0)}                       # 50 % von 500 € sind 250 €
    v = einsatz(x, je_euro=12.5)
    assert v["ziel_eur"] == 4.0 and v["begrenzt"] == "Margin"
    assert einsatz(x, je_euro=25.0, deal="E")["grund"].startswith("Grenze Margin")
    assert einsatz(x, frei=1.0, deal="F")["grund"].startswith("Grenze Margin")
    assert einsatz(x, frei=-20.0, deal="G")["grund"] == "Grenze Margin: nur noch 0.00 € Risiko frei"


@pytest.mark.parametrize("summe", [0.0, 0.01, 13.37, 33.33, -7.77, 777.77])
def test_faktor_einhalb_faellt_nie_durch_runden_weg(monkeypatch, summe):
    """Vor dem Start gefunden: Der gerundete Einsatz lag mal knapp unter dem halben Grundeinsatz, und jeder zweite kleine Trade fiel weg."""
    fester_faktor(monkeypatch, 0.5)
    v = einsatz(leerer_lauf(state={"summe_eur": summe, "hoechst": max(500.0, 500.0 + summe)}))
    assert not v.get("grund") and v["ziel_eur"] == pytest.approx(0.005 * (500 + summe), abs=1e-3)


# ---------- Weltcheck ----------

def welt_datei(tmp_path, monkeypatch, *zeilen, roh=None):
    p = tmp_path / "welt.json"
    p.write_text(roh if roh is not None else json.dumps({"zeilen": list(zeilen)}), encoding="utf-8")
    monkeypatch.setenv("VERBUND_WELT", str(p))
    return p


def zeile(markt="GOLD", richtung="LONG", von="2027-01-05T08:00", bis="2027-01-05T20:00", geschrieben="2027-01-05T07:30", **mehr):
    return {"markt": markt, "richtung": richtung, "von": von, "bis": bis, "geschrieben": geschrieben, **mehr}


def test_welt_lesen_nimmt_nur_saubere_zeilen(tmp_path, monkeypatch):
    welt_datei(tmp_path, monkeypatch, zeile(), zeile(richtung="KAUF"), zeile(bis="2027-01-08T08:01"), zeile(bis="2027-01-05T07:00"),
               zeile(von="kaputt"), {"markt": "GOLD"}, "Text", None, zeile(von=None), zeile("DAX", "SHORT", geschrieben="2027-01-05T07:40Z"),
               zeile("BTC", "NICHTS"))
    z = vb.welt_lesen()
    assert [(x["markt"], x["richtung"]) for x in z] == [("GOLD", 1), ("DAX", -1), ("BTC", 0)]
    assert all(x["geschrieben"].tzinfo is None for x in z)


@pytest.mark.parametrize("roh", ["", "kein json", "[]", "{}", '{"zeilen": 5}', '{"zeilen": null}', '{"zeilen": {"a": 1}}', "x" * 60_000])
def test_eine_kaputte_oder_riesige_datei_zaehlt_nicht(tmp_path, monkeypatch, roh):
    welt_datei(tmp_path, monkeypatch, roh=roh)
    assert vb.welt_lesen() == []


def test_ohne_datei_kein_weltcheck(tmp_path):
    assert vb.welt_lesen(tmp_path / "fehlt.json") == [] == vb.welt_lesen()


def test_welt_tipp_gilt_nur_in_seinem_zeitraum_und_erst_wenn_er_geschrieben_ist(tmp_path, monkeypatch):
    welt_datei(tmp_path, monkeypatch, zeile(), zeile(richtung="SHORT", geschrieben="2027-01-05T09:00"))
    z = vb.welt_lesen()
    t = lambda s: pd.Timestamp(f"2027-01-05 {s}")                          # noqa: E731
    assert vb.welt_tipp(z, "GOLD", t("07:59")) is None and vb.welt_tipp(z, "GOLD", t("20:00")) is None
    assert vb.welt_tipp(z, "GOLD", t("08:00")) == 1 and vb.welt_tipp(z, "GOLD", t("09:00")) == -1
    assert vb.welt_tipp(z, "DAX", t("10:00")) is None and vb.welt_tipp(z, None, t("10:00")) is None


def test_die_zeile_von_freitagnacht_gilt_bis_montag_frueh(tmp_path, monkeypatch):
    welt_datei(tmp_path, monkeypatch, zeile(von="2027-01-08T20:00Z", bis="2027-01-11T08:00Z", geschrieben="2027-01-08T19:45Z"))
    z = vb.welt_lesen()
    assert vb.welt_tipp(z, "GOLD", pd.Timestamp("2027-01-11 07:59")) == 1 and vb.welt_tipp(z, "GOLD", pd.Timestamp("2027-01-11 08:00")) is None


def test_welt_faktor_nur_in_den_vier_wochen_und_hoechstens_ein_viertel():
    w = R["welt"]
    f = lambda tipp, seite, tag: vb.welt_faktor(tipp, seite, pd.Timestamp(tag), w)            # noqa: E731
    assert f(1, 1, "2027-01-05 10:00") == 1.25 and f(-1, 1, "2027-01-05 10:00") == 0.75
    assert f(-1, -1, "2027-01-05 10:00") == 1.25 and f(1, -1, "2027-01-05 10:00") == 0.75
    assert f(0, 1, "2027-01-05 10:00") == f(None, 1, "2027-01-05 10:00") == 1.0
    assert f(1, 1, "2027-01-03 22:59") == 1.0 and f(1, 1, "2027-01-03 23:00") == 1.25          # Mitternacht in Berlin
    assert f(1, 1, "2027-01-29 22:59") == 1.25 and f(1, 1, "2027-01-29 23:00") == 1.0


def test_widerspruch_des_weltchecks_verkleinert_aber_laesst_nie_einen_trade_fallen(tmp_path, monkeypatch):
    welt_datei(tmp_path, monkeypatch, zeile(richtung="SHORT"))
    jetzt = pd.Timestamp("2027-01-05 10:00")
    x = leerer_lauf(Broker(), now=jetzt.tz_localize("UTC").to_pydatetime())
    d = {"bot": "gold-staffel", "dealId": "D"}
    monkeypatch.setattr(vb, "vorhersage", lambda *a: 0.01)                 # der kleinste Zeitfaktor 0,5
    v = x.einsatz.einsatz(d, "GOLD", 1, jetzt, 1.0, 5000.0, {})
    assert v["welt"] == 0.75 and v["welt_tipp"] == -1 and v["gesamt"] == 0.375 and not v.get("grund")
    assert v["ziel_eur"] == 1.875
    ohne = x.einsatz.teile("tokio-usdjpy", "USDJPY", 1, jetzt, {})         # für diesen Markt schreibt der Weltcheck nichts
    assert ohne["welt"] == 1.0 and ohne["welt_tipp"] is None


# ---------- Ganzer Lauf mit erfundenem Broker ----------

def test_kopie_mit_eigenem_einsatz_und_allen_teilen_im_buch(tmp_path):
    b = Broker({"DE40": tageskerzen("2026-11-23")})
    b.quelle("S1")
    st, log, _ = lauf(b, journal(tmp_path, scalp_de40="S1"))
    (post,) = b.posts()
    k = st["kopien"]["S1"]
    v = k["verbund"]
    e = 0.16997 - 0.00115 - 0.00304 - 0.00678 + 0.01061                    # Bot, Montag, Trend, ruhig, kein Termin
    assert v["vorhersage"] == pytest.approx(e, abs=1e-5) and v["zeit"] == pytest.approx(e / Z["bezug"], abs=1e-4)
    assert v["merkmale"] == {"tageszeit": "nachmittag", "wochentag": "mo", "termin": "sonst", "marktlage": "trend", "unruhe": "normal"}
    assert v["konto_eur"] == 500 and v["basis_eur"] == 5.0 and v["ziel_eur"] == pytest.approx(5 * v["gesamt"], abs=1e-3)
    assert post[2]["size"] == int(v["ziel_eur"] / 51.2 * 100) / 100 and post[2]["epic"] == "DE40"
    assert post[2]["stopLevel"] == 19950.0 and post[2]["profitLevel"] == 20500.0
    assert st["lage"]["DE40"]["tag"] == "2026-11-23" and b.gelesen.count(("DE40", "DAY", vb.KERZEN)) == 1
    assert not any("Fehler" in str(x.get("event")) for x in log)


def test_ohne_tageskerzen_kopiert_er_trotzdem(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, log, _ = lauf(b, journal(tmp_path, scalp_de40="S1"))
    v = st["kopien"]["S1"]["verbund"]
    assert v["merkmale"]["marktlage"] is None and v["merkmale"]["unruhe"] is None and v["gesamt"] > 0
    assert [x["epic"] for x in log if x["event"].startswith("Marktlage nicht lesbar")].count("DE40") == 1
    assert len(b.posts()) == 1


def test_pause_steht_mit_deal_id_und_vorhersage_im_log_und_wird_nie_nachgeholt(tmp_path):
    abend = JETZT.replace(day=25, hour=18)                                 # Mittwoch, 19 Uhr in Berlin
    b = Broker()
    b.uhr = abend
    b.quelle("G1", epic="GOLD", level=4000.0, stop=3980.0, ziel=4060.0, alter_min=-(2 * 24 + 3) * 60 + 5)
    j = journal(tmp_path, gold_staffel={"dealId": "G1"})
    st, log, _ = lauf(b, j, now=abend)
    (x,) = [x for x in log if x["event"] == "nicht kopiert"]
    assert (x["quelle"], x["quelle_deal"], x["grund"]) == ("gold-staffel", "G1", "Zeitplan: Pause")
    assert x["verbund"]["vorhersage"] < 0 and not b.posts()
    st, log, _ = lauf(b, j, st, now=abend + timedelta(minutes=15))
    assert not b.posts() and not [x for x in log if x["event"] == "nicht kopiert"]


def test_gewinn_und_verlust_werden_mit_ihrem_einsatz_gebucht(tmp_path):
    b = Broker({"DE40": tageskerzen("2026-11-23")})
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp_de40="S1"))
    b.pos[QUELLE].pop("S1")
    b.kurs["DE40"] = 20101.2
    st, log, fertige = lauf(b, journal(tmp_path), st, now=JETZT + timedelta(minutes=15))
    (t,) = fertige
    assert t["verbund"]["gesamt"] > 1 and t["eur"] == pytest.approx(100 * t["size"], abs=0.02)
    assert st["summe_eur"] == t["eur"] and not st["kopien"]
    (p,) = vb.in_prozent(fertige)
    assert p["pct"] == pytest.approx(t["eur"] / 5, abs=1e-4)
    karte = bb.cockpit(st, fertige, REGEL, bb.VORAB_VERBUND)
    assert karte["bot"] == "verbund" and karte["zusammenfassung"]["summe_pct"] == pytest.approx(p["pct"], abs=0.01)
    mo = karte["mit_und_ohne"]
    assert mo["trades"] == 1 and mo["wie_gehandelt"] == t["eur"] and mo["ohne_welt"] == mo["wie_gehandelt"]
    assert mo["ohne_zeit"] == pytest.approx(t["eur"] / t["verbund"]["zeit"], abs=0.02)


def test_mit_und_ohne_haelt_dieselben_grenzen_ein():
    v = {"zeit": 1.5, "einspringen": 1.0, "verstaerken": 1.0, "gegen": False, "welt": 1.25, "gesamt": 1.875, "basis_eur": 5.0,
         "platz_eur": 6.0, "konto_eur": 500.0}
    aus = vb.mit_und_ohne([{"eur": 6.0, "verbund": v}, {"eur": -3.0, "verbund": {**v, "platz_eur": 40.0}}, {"eur": 9.0}], R)
    assert aus["trades"] == 2 and aus["wie_gehandelt"] == 3.0
    assert aus["ohne_welt"] == pytest.approx(6.0 - 3 * 1.5 / 1.875, abs=0.01)      # der erste war schon an der Grenze
    assert aus["ohne_zeit"] == pytest.approx(6.0 - 3 * 1.25 / 1.875, abs=0.01)     # auch 1,25 mal 5 € passt nicht unter 6 €


# ---------- Dasselbe Konto wie V1 ----------

def test_v1_und_verbund_kopieren_denselben_trade_und_fassen_sich_nie_an(tmp_path):
    b = Broker({"DE40": tageskerzen("2026-11-23")})
    b.quelle("S1")
    j = journal(tmp_path, scalp_de40="S1")
    st1, _, _ = v1_lauf(b, j)
    sichern(st1, [], V1, j)
    st, log, _ = lauf(b, j)
    assert len(b.posts()) == 2 and st["kopien"]["S1"]["dealId"] != st1["kopien"]["S1"]["dealId"]
    sichern(st, [], REGEL, j)
    # die Quelle ist zu: jeder schließt genau seine eigene Kopie
    b.pos[QUELLE].pop("S1")
    journal(tmp_path)
    mein, sein = st["kopien"]["S1"]["dealId"], st1["kopien"]["S1"]["dealId"]
    st1, _, f1 = v1_lauf(b, j, st1, now=JETZT + timedelta(minutes=15))
    assert [t["dealId"] for t in f1] == [sein] and mein in b.pos[BUENDEL]
    sichern(st1, f1, V1, j)
    st, _, f = lauf(b, j, st, now=JETZT + timedelta(minutes=15))
    assert [t["dealId"] for t in f] == [mein] and not b.pos[BUENDEL]


def test_nachbar_kopien_kennt_nur_kopierer_auf_demselben_konto(tmp_path):
    for bot, deal in (("v1-wachsend", "A"), ("verbund", "B"), ("buendel9", "C"), ("v1-regelmaessig", "D")):
        (tmp_path / bot).mkdir()
        (tmp_path / bot / "state.json").write_text(json.dumps({"kopien": {"S1": {"dealId": deal, "epic": "DE40"}}}), encoding="utf-8")
    deals = lambda bot, konto: {k["dealId"] for k in bb.nachbar_kopien(bot, konto, tmp_path)}     # noqa: E731
    assert deals("v1-wachsend", "Account 3") == {"B", "D"}
    assert deals("v1-regelmaessig", "Account 3") == {"A", "B"}
    assert deals("verbund", "Account 3") == {"A", "D"}
    assert deals("gold-buendel", "Vortag USDJPY") == {"C"} and deals("buendel9", "Vortag USDJPY") == set()


def test_v1_verwechselt_eine_kopie_des_verbund_bots_nie_mit_seiner(tmp_path):
    """Order von V1 ohne Antwort. Auf dem Konto liegt eine gleiche Position, sie gehört aber dem Verbund-Bot."""
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp_de40="S1")
    st, _, _ = lauf(b, j)
    sichern(st, [], REGEL, j)
    k = st["kopien"]["S1"]
    versuch = {"S1": {**{x: k[x] for x in ("quelle", "epic", "richtung", "size", "stop", "ziel", "margin_eur", "risiko_eur")},
                      "quelle_deal": "S1", "zeit": JETZT.strftime(bb.FMT), "quelle_konto": QUELLE[-4:]}}
    st1, _, _ = v1_lauf(b, j, {"start": "2026-11-26T00:00:00", "versuche": versuch}, now=JETZT + timedelta(minutes=15))
    assert k["dealId"] not in {x["dealId"] for x in st1["kopien"].values()}
    assert k["dealId"] in b.pos[BUENDEL]


def test_ohne_hedging_keine_zweite_kopie_im_markt_von_v1(tmp_path):
    b = Broker(hedging=False)
    b.hedging_fehler = True
    b.quelle("S1")
    j = journal(tmp_path, scalp_de40="S1")
    st1, _, _ = v1_lauf(b, j)
    assert len(st1["kopien"]) == 1
    sichern(st1, [], V1, j)
    st, _, _ = lauf(b, j)
    assert not st["kopien"] and "Hedging" in st["gesehen"]["S1"]["grund"]


def test_das_echte_konto_ist_account_3_und_keins_der_mitglieder():
    from gold.bot import konten
    k = konten.load()
    echt = bb.v1_konto_id(k)
    assert echt and not echt.endswith(bb.HAUPT_ENDUNG)
    for bot, m in REGEL["mitglieder"].items():
        if m["konto"] not in ("haupt", "konto_id"):
            import importlib
            assert str(importlib.import_module(m["konto"]).KONTO) != echt, bot
    assert echt not in {str(k["zuordnung"][b]) for b in REGEL["mitglieder"] if b in k["zuordnung"]}


# ---------- Mitglieder mit besonderen Dateien ----------

def test_grossbox_bekommt_je_stueck_eine_kopie_mit_ihrem_anteil(tmp_path):
    b = Broker({"GOLD": tageskerzen("2026-11-23")})
    for deal, ziel in (("T1", 4020.0), ("T2", 4040.0)):
        b.quelle(deal, epic="GOLD", level=4000.0, stop=3980.0, ziel=ziel)
    trade = {"size_geplant": 0.4, "teile": [{"dealId": "T1", "size": 0.1, "offen": True}, {"dealId": "T2", "size": 0.3, "offen": True},
                                            {"dealId": "T3", "size": 0.0, "offen": False}, {"dealId": None, "size": 0.0, "offen": True}]}
    st, log, _ = lauf(b, journal(tmp_path, gold_grossbox=[trade]))
    v1, v2 = (st["kopien"][d]["verbund"] for d in ("T1", "T2"))
    assert v1["basis_eur"] == pytest.approx(1.25) and v2["basis_eur"] == pytest.approx(3.75)
    assert v1["gesamt"] == v2["gesamt"] and v2["mit"] == []                # das erste Stück verstärkt nie das zweite


def test_london_liest_sein_konto_beim_bot_und_nicht_in_der_datei(tmp_path):
    b = Broker()
    b.quelle("L1", epic="GBPUSD", level=1.30, stop=1.295, ziel=1.31)
    st, _, _ = lauf(b, journal(tmp_path, r6_london_gbpusd="L1"))
    assert st["kopien"]["L1"]["quelle"] == "r6-london-gbpusd" and st["kopien"]["L1"]["quelle_konto"].endswith(QUELLE[-4:])


@pytest.mark.parametrize("bot", sorted(REGEL["mitglieder"]))
def test_jedes_mitglied_wird_gelesen(tmp_path, bot):
    trade = {"dealId": "D1"}
    if REGEL["mitglieder"][bot].get("stuecke"):
        trade = [{"size_geplant": 1, "teile": [{"dealId": "D1", "size": 1, "offen": True}]}]
    deals, gelesen, fehler = bb.quell_deals(REGEL, journal(tmp_path, **{bot.replace("-", "_"): trade}), {"haupt": HAUPT, "frei": [QUELLE]})
    assert [(d["bot"], d["dealId"]) for d in deals] == [(bot, "D1")] and not fehler and len(gelesen) == 19
    assert deals[0]["konto"] == (HAUPT if bot == "gold-cb" else QUELLE)


def test_die_echten_dateien_der_mitglieder_sind_lesbar():
    from gold.bot import konten
    _, gelesen, fehler = bb.quell_deals(REGEL, bb.J, konten.load())
    assert gelesen == set(REGEL["mitglieder"]) and not fehler


# ---------- Ablauf ----------

def test_startkarte_im_journal():
    """Bis zum ersten Lauf nach dem Merge die Startkarte, danach die des Bots."""
    karte = json.loads((bb.J / "verbund.json").read_text(encoding="utf-8"))
    assert karte["bot"] == "verbund" and karte["konto"] == "Account 3" and karte["vorab"] == "suche/VORAB_verbund_bot.yaml"
    assert karte["kapital_eur"] == 500 and karte["mitglieder"] == list(REGEL["mitglieder"])
    assert karte["start"] is None or pd.Timestamp(karte["start"]) >= pd.Timestamp("2026-12-23")


def test_workflow_holt_den_weltcheck_nur_als_datei_und_nie_als_pflicht():
    import yaml
    steps = yaml.safe_load((bb.ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8"))["jobs"]["run"]["steps"]
    (s,) = [x for x in steps if x.get("id") == "buendel"]
    (zeile_,) = [x for x in s["run"].splitlines() if "welt/kompass" in x]
    assert "timeout" in zeile_ and "|| rm -f .welt/verbund.json" in zeile_ and "head -c" in zeile_
    assert "checkout" not in zeile_ and "merge" not in zeile_ and "main" not in zeile_
    assert ".welt/" in (bb.ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert vb.WELT_DATEI == bb.ROOT / ".welt" / "verbund.json"


def test_vergleich_zaehlt_den_verbund_in_prozent_und_nie_als_reif(tmp_path):
    assert vb.AUFSTIEG["status"] == "messung"
    alt = {"eur": 5.0, "r": 1.0}                                           # ohne Kontostand kein Wert in Prozent
    neu = {"eur": -4.0, "r": -1.0, "verbund": {"konto_eur": 800.0}}
    assert [t["pct"] for t in vb.in_prozent([alt, neu, {**neu, "eur": None}])] == [-0.5]
    b = bb.bewertung_verbund([neu, {**neu, "eur": 8.0}])
    assert b["trades"] == 2 and b["gewinnfaktor"] == 2.0 and b["summe_pct"] == 0.5 and "nie von selbst" in b["urteil"]
