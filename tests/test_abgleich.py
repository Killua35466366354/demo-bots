"""Der stündliche Vergleich zwischen Konto und Buch (suche/abgleich.py). Alle Kontonummern sind erfunden."""

from __future__ import annotations

import ast
import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from suche import abgleich as ab
from suche import schluss_pruefen as sp
from suche import wache

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2027, 1, 4, 10, 1, tzinfo=timezone.utc)
EINS, ZWEI, HAUPT = "900000000000000001", "900000000000000002", "900000000000000009"
KONTEN = {"vix-sprung": EINS, "gold-grossbox": EINS, "buendel9": ZWEI, "gold-cb": HAUPT, "…0001": EINS}


def pos(deal, epic="GOLD", size=0.5, seite="BUY", auf="2027-01-04T09:00:00.123"):
    return {"position": {"dealId": deal, "size": size, "direction": seite, "createdDateUTC": auf}, "market": {"epic": epic}}


class Client:
    """Kennt nur lesende Aufrufe: Eine Order oder ein Schluss wäre ein AttributeError."""

    def __init__(self, liegt=None, bar=None, kaputt=()):
        self.liegt, self.bar, self.kaputt = liegt or {}, bar or {}, set(kaputt)
        self.account_id, self.wechsel, self.raus = HAUPT, [], 0

    def login(self):
        self.wechsel.append("login")

    def logout(self):
        self.raus += 1

    def accounts(self):
        namen = {EINS: "Account 5", ZWEI: "Vortag USDJPY", HAUPT: "Haupt", "900000000000000007": "ohne Bots"}
        return [{"accountId": k, "accountName": n, "balance": {"deposit": self.bar.get(k, 1000.0), "balance": 1.0}}
                for k, n in namen.items()]

    def switch_account(self, konto):
        self.account_id = konto
        self.wechsel.append(konto)

    def positions(self):
        if self.account_id in self.kaputt:
            raise RuntimeError(f"Konto {self.account_id} nicht lesbar")
        return self.liegt.get(self.account_id, [])


def lege(journal, name, inhalt):
    pfad = journal / name
    pfad.parent.mkdir(parents=True, exist_ok=True)
    zeilen = isinstance(inhalt, list)
    pfad.write_text("".join(json.dumps(z, ensure_ascii=False) + "\n" for z in inhalt) if zeilen
                    else json.dumps(inhalt, ensure_ascii=False), encoding="utf-8")


def lesen(client, journal, stunde=0.0, konten=KONTEN):
    return ab.lesung(client, konten, journal, T0 + timedelta(hours=stunde), schlafen=lambda s: None)


def arten(stand):
    return [(b["art"], b["dealId"], b["mal"]) for b in stand["befunde"]]


# ---------- Buch ----------

@pytest.mark.parametrize("zustand, erwartet", [
    ({"trade": {"dealId": "A", "size": 0.2, "richtung": -1}, "trades": 7}, [("A", 0.2, -1)]),                # 4-Std.-Ausbruch
    ({"open_trade": {"dealId": "A", "size": 1, "side": "short", "direction": "SELL"}}, [("A", 1.0, -1)]),    # Gold-Bot
    ({"open": {"dealId": "A", "size": 1.5, "side": 1}, "orders": {"long": {"dealId": "O"}}}, [("A", 1.5, 1)]),  # London
    ({"offen": {"dealId": "A", "size": 2, "richtung": 1, "gold_deal": "X"}}, [("A", 2.0, 1)]),              # Staffel, Scalper
    ({"offen": [{"dealId": "A", "size": 2, "richtung": 1}, {"dealId": "B", "size": 1, "richtung": -1}]},    # Pine, Hand
     [("A", 2.0, 1), ("B", 1.0, -1)]),
    ({"offen": [{"richtung": -1, "teile": [{"dealId": "A", "size": 0.1, "offen": False},                    # Groß-Box
                                           {"dealId": "B", "size": 0.2, "offen": True}]}]}, [("B", 0.2, -1)]),
    ({"kopien": {"Q": {"dealId": "A", "quelle_deal": "Q", "size": 0.4, "richtung": 1}},                     # Bündel
      "storniert": [{"dealId": "Z"}]}, [("A", 0.4, 1)]),
    ({"paare": [{"aktie": {"dealId": "A", "size": 3}, "us500": {"dealId": "B", "size": 0.1}},               # Spätmeldung
                {"aktie": {"dealId": "C", "size": 3, "exit": 9.9}, "us500": None}]}, [("A", 3.0, -1), ("B", 0.1, 1)]),
    ({"maerkte": {"DAX": {"trade": {"dealId": "A", "size": 1, "richtung": 1}}, "FTSE": {"trade": None}}}, [("A", 1.0, 1)]),
    ({"stuecke": {"60": {"trade": {"dealId": "A", "size": 1, "richtung": 1}}, "0": {}}}, [("A", 1.0, 1)]),  # vier Startzeiten
    ({"bots": {"x": {"open": {"dealId": "A", "size": 1, "side": -1}}}, "maerkte": {"US100": {"tag": 1.0}}}, [("A", 1.0, -1)]),
    ({"trade": {"entry": 1.0}, "offen": 2, "open": None, "bots": []}, []),                                  # Schatten, Reste
    (None, []),
])
def test_offene_positionen_aus_jeder_art_von_zustand(zustand, erwartet):
    assert [(p["dealId"], p["size"], p["richtung"]) for p in ab.offene(zustand)] == erwartet


def test_das_echte_journal_ist_lesbar_und_jedes_konto_bekannt():
    ab.buch(sp.JOURNAL)                                                                                     # wirft nicht
    konten = ab.konten_der_bots()
    from suche import mitnutzer
    assert all(konten.get(b["bot"]) for b in mitnutzer.bots()) and konten[ab.GOLD_CB]


# ---------- Positionen ----------

def test_alles_stimmt(tmp_path):
    lege(tmp_path, "vix-sprung/state.json", {"trade": {"dealId": "A", "size": 0.5, "richtung": 1}})
    lege(tmp_path, "gold-state.json", {"open_trade": {"dealId": "G", "size": 1, "side": "long"}})
    c = Client({EINS: [pos("A")], HAUPT: [pos("G", size=1)]})
    stand = lesen(c, tmp_path)
    assert stand["befunde"] == [] and stand["alarm"] == [] and (stand["beim_broker"], stand["im_buch"]) == (2, 2)
    assert c.wechsel == [EINS, ZWEI, HAUPT]                    # das Konto ohne Bots bleibt außen vor


def test_erst_zwei_lesungen_nacheinander_zaehlen(tmp_path):
    lege(tmp_path, "vix-sprung/state.json", {"trade": {"dealId": "A", "size": 0.5, "richtung": 1}})
    leer, da = Client(), Client({EINS: [pos("A")]})
    assert arten(lesen(leer, tmp_path, 0)) == [("fehlt beim Broker", "A", 1)]
    assert arten(lesen(da, tmp_path, 1)) == []                 # der andere Lauf war nur schneller
    assert arten(lesen(leer, tmp_path, 2)) == [("fehlt beim Broker", "A", 1)]
    stand = lesen(leer, tmp_path, 3)
    assert arten(stand) == [("fehlt beim Broker", "A", 2)] and stand["befunde"][0]["bot"] == "vix-sprung"
    assert stand["befunde"][0]["seit"].startswith("2027-01-04T12:01") and stand["befunde"][0]["bestaetigt"].startswith("2027-01-04T13:01")
    lege(tmp_path, "vix-sprung/state.json", {"trade": {"dealId": "B", "size": 0.5, "richtung": 1}})
    assert arten(lesen(leer, tmp_path, 4)) == [("fehlt beim Broker", "B", 1)]          # eine andere Nummer beginnt neu


def test_als_geschlossen_gebucht_und_liegt_noch(tmp_path):
    """So war es am 26.11.2026: Das Bündel buchte vier Kopien als zu, die noch lagen."""
    lege(tmp_path, "buendel9/state.json", {"kopien": {}})
    lege(tmp_path, "buendel9/trades.jsonl", [{"dealId": "K", "quelle_deal": "Q", "eur": -7.0, "closed_utc": "2027-01-04T08:00:00"}])
    stand = lesen(Client({ZWEI: [pos("K", "US100"), pos("Q", "US100")]}), tmp_path)
    assert arten(stand) == [("als zu gebucht", "K", 1), ("unbekannt", "Q", 1)]         # quelle_deal gehört nicht dem Bündel
    assert stand["befunde"][0]["bot"] == "buendel9" and stand["befunde"][0]["konto"] == "Vortag USDJPY"


def test_teile_und_vergessene_positionen(tmp_path):
    lege(tmp_path, "gold-grossbox/trades.jsonl", [{"id": 1, "teile": [{"dealId": "T1"}, {"dealId": "T2"}], "pnl_eur": 1}])
    lege(tmp_path, "vix-sprung/log.jsonl", [{"time": "2027-01-04T09:00:05", "event": "Kauf eröffnet", "dealId": "V"}])
    stand = lesen(Client({EINS: [pos("T2"), pos("V", "US500")]}), tmp_path)
    assert [(b["art"], b["dealId"], b["bot"]) for b in stand["befunde"]] == [
        ("als zu gebucht", "T2", "gold-grossbox"), ("vergessen", "V", "vix-sprung")]


def test_order_ohne_klare_antwort_kam_doch_an(tmp_path):
    """suche/buendel_bot.py schreibt "Order fehlgeschlagen" und sucht die Position nicht mehr. Kam sie an, gehört sie
    niemandem."""
    lege(tmp_path, "buendel9/state.json", {"kopien": {}})
    lege(tmp_path, "buendel9/log.jsonl", [
        {"time": "2027-01-04T09:02:10", "event": "nicht kopiert", "quelle": "x", "quelle_deal": "Q",
         "grund": "Order fehlgeschlagen (Zeitüberschreitung)"}])
    c = Client({ZWEI: [pos("NEU", "US100"), pos("ALT", "US100", auf="2027-01-03T09:00:00")]})
    lesen(c, tmp_path)
    stand = lesen(c, tmp_path, 1)
    assert arten(stand) == [("ohne Antwort", "NEU", 2), ("unbekannt", "ALT", 2)] and stand["befunde"][0]["bot"] == "buendel9"


def test_order_ohne_antwort_nur_im_selben_markt_auch_bei_bots_unter_der_pruefung(tmp_path):
    lege(tmp_path, "r6-bots/log.jsonl", [{"time": "2027-01-04T09:02:10", "bot": "r6-x", "epic": "GBPUSD",
                                          "event": "Order fehlgeschlagen"}])
    konten = {**KONTEN, "r6-x": EINS}
    stand = lesen(Client({EINS: [pos("P", "GBPUSD"), pos("F", "GOLD")]}), tmp_path, konten=konten)
    assert [(b["art"], b["dealId"], b["bot"]) for b in stand["befunde"]] == [("ohne Antwort", "P", "r6-x"), ("unbekannt", "F", None)]


@pytest.mark.parametrize("mehr, anders", [({}, False), ({"size": 0.4}, True), ({"seite": "SELL"}, True), ({"size": None}, False)])
def test_groesse_und_richtung(tmp_path, mehr, anders):
    lege(tmp_path, "vix-sprung/state.json", {"trade": {"dealId": "A", "size": 0.5, "richtung": 1}})
    stand = lesen(Client({EINS: [pos("A", **mehr)]}), tmp_path)
    assert arten(stand) == ([("anders", "A", 1)] if anders else [])


def test_ein_konto_nicht_lesbar(tmp_path, capsys):
    """Dann kann dort alles liegen: Nichts gilt als fehlend, und alte Befunde bleiben unverändert stehen."""
    lege(tmp_path, "vix-sprung/state.json", {"trade": {"dealId": "A", "size": 0.5, "richtung": 1}})
    liegt = {ZWEI: [pos("K")]}
    lesen(Client(liegt), tmp_path)
    assert arten(lesen(Client(liegt, kaputt={ZWEI}), tmp_path, 1)) == [("fehlt beim Broker", "A", 1), ("unbekannt", "K", 1)]
    stand = lesen(Client(liegt), tmp_path, 2)
    assert arten(stand) == [("fehlt beim Broker", "A", 2), ("unbekannt", "K", 2)] and stand["nicht_lesbar"] == {}
    aus = capsys.readouterr().out
    assert "Vortag USDJPY nicht lesbar (RuntimeError)" in aus


def test_ein_konto_das_nicht_lesbar_bleibt_wird_gemeldet(tmp_path):
    """Sonst merkt es niemand: Der Stand ist frisch, und "fehlt beim Broker" ruht für alle Konten."""
    lesen(Client(), tmp_path, -200)                                  # die Probewoche ist vorbei
    texte = [lesen(Client(kaputt={ZWEI}), tmp_path, h)["alarm"] for h in range(4)]
    assert texte[:3] == [[], [], []] and len(texte[3]) == 1
    assert texte[3][0].startswith("Vortag USDJPY ist seit 04.01. 10:01 UTC nicht lesbar")
    assert lesen(Client(), tmp_path, 4)["alarm"] == [] == lesen(Client(kaputt={ZWEI}), tmp_path, 5)["alarm"]


def test_ein_kaputter_zustand_gibt_keine_lesung(tmp_path):
    (tmp_path / "vix-sprung").mkdir()
    (tmp_path / "vix-sprung" / "state.json").write_text("{kaputt", encoding="utf-8")
    with pytest.raises(ValueError):
        lesen(Client({EINS: [pos("A")]}), tmp_path)
    assert not (tmp_path / "abgleich").exists()


def test_eine_vergessene_position_des_gold_bots(tmp_path):
    lege(tmp_path, "gold-decisions.jsonl", [{"time": "2027-01-04T09:00:05", "results": [{"dealId": "O", "position_dealId": "G"}]}])
    stand = lesen(Client({HAUPT: [pos("G")]}), tmp_path)
    assert [(b["art"], b["bot"]) for b in stand["befunde"]] == [("vergessen", "gold-cb")]


# ---------- Was die Bots schon gelesen haben ----------

def ablegen(ordner, konto, minuten, positionen):
    ordner.mkdir(exist_ok=True)
    (ordner / f"{konto}.json").write_text(json.dumps({"zeit": T0.timestamp() - 60 * minuten, "positionen": positionen}))


def test_fragt_nur_konten_die_kein_bot_gelesen_hat(tmp_path, monkeypatch, capsys):
    ordner, journal = tmp_path / "gelesen", tmp_path / "journal"
    monkeypatch.setenv("POSITIONEN_ORDNER", str(ordner))
    lege(journal, "vix-sprung/state.json", {"trade": {"dealId": "A", "size": 0.5, "richtung": 1}})
    ablegen(ordner, EINS, 4, [pos("A")])
    ablegen(ordner, ZWEI, 16, [pos("ALT")])                    # zu alt, etwa von einem hängenden Lauf
    (ordner / f"{HAUPT}.json").write_text("{kaputt")
    c = Client({ZWEI: [pos("K")]})
    stand = lesen(c, journal)
    assert c.wechsel == [ZWEI, HAUPT] and arten(stand) == [("unbekannt", "K", 1)]
    assert "3 Konten (2 selbst gefragt)" in capsys.readouterr().out


def test_der_client_legt_ab_was_er_liest_und_stoert_nie(tmp_path, monkeypatch):
    from gold.bot.capital import CapitalClient

    def client(konto=EINS):
        c = CapitalClient("k", "i", "p")
        c.account_id, c._get = konto, lambda pfad, **p: {"positions": [pos("A")]}
        return c
    ordner = tmp_path / "neu" / "gelesen"
    assert client().positions() == [pos("A")] and not ordner.exists()          # ohne Angabe passiert nichts
    monkeypatch.setenv("POSITIONEN_ORDNER", str(ordner))
    assert client(None).positions() == [pos("A")] and not ordner.exists()      # Konto unbekannt
    client().positions()
    assert ab.vom_bot_gelesen(EINS, ab.pd.Timestamp.now(tz="UTC")) == [pos("A")]
    assert ab.vom_bot_gelesen(ZWEI, ab.pd.Timestamp.now(tz="UTC")) is None
    (tmp_path / "datei").write_text("x")
    monkeypatch.setenv("POSITIONEN_ORDNER", str(tmp_path / "datei"))           # nicht beschreibbar
    assert client().positions() == [pos("A")]


def test_der_ordner_liegt_ausserhalb_des_repos():
    import yaml
    jobs = yaml.safe_load((ROOT / ".github/workflows/demo-bots.yml").read_text(encoding="utf-8"))["jobs"]
    assert next(iter(jobs.values()))["env"]["POSITIONEN_ORDNER"].startswith("/tmp/")
    import os
    assert "POSITIONEN_ORDNER" not in os.environ                               # tests/conftest.py


# ---------- Alarm ----------

def test_eine_woche_nur_mitschreiben_dann_alarm_und_von_hand_nur_einen_tag(tmp_path):
    lege(tmp_path, "vix-sprung/state.json", {"trade": {"dealId": "A", "size": 0.5, "richtung": 1, "epic": "US500"}})
    c = Client()
    for h in range(0, 24 * 7, 12):
        assert lesen(c, tmp_path, h)["alarm"] == []
    stand = lesen(c, tmp_path, 24 * 7)
    assert stand["alarm"] == ["US500 steht bei vix-sprung als offen im Buch, liegt aber auf keinem Konto (seit 04.01. 10:01 UTC)"]
    c.liegt = {EINS: [pos("H")]}                               # Kiron eröffnet selbst eine Position
    assert len(lesen(c, tmp_path, 24 * 7 + 1)["alarm"]) == 1   # erste Lesung: noch nicht
    texte = lesen(c, tmp_path, 24 * 7 + 2)["alarm"]
    assert len(texte) == 2 and "GOLD liegt auf Account 5 und gehört keinem Bot. Hast du sie selbst eröffnet" in texte[1]
    assert len(lesen(c, tmp_path, 24 * 7 + 25)["alarm"]) == 2
    stand = lesen(c, tmp_path, 24 * 7 + 26)
    assert len(stand["alarm"]) == 1 and len(stand["befunde"]) == 2      # steht noch im Stand, meldet sich aber nicht mehr


def test_waehrend_der_probe_des_bot_kontos_kein_alarm_wegen_fremder_positionen(tmp_path, monkeypatch):
    konten = {**KONTEN, "gold-buendel": ZWEI}
    probe = {"buendel9": {}, "gold-buendel": {}}
    monkeypatch.setattr(ab.standby, "liste", lambda: probe)
    lege(tmp_path, "gold-buendel/trades.jsonl", [{"dealId": "Z", "closed_utc": "2027-01-04T09:30:00"}])
    c = Client()
    lesen(c, tmp_path, 0, konten)
    c.liegt = {ZWEI: [pos("P"), pos("Z")], EINS: [pos("H")]}
    lesen(c, tmp_path, 24 * 7, konten)
    stand = lesen(c, tmp_path, 24 * 7 + 1, konten)
    assert {b["dealId"] for b in stand["befunde"]} == {"P", "Z", "H"}                 # im Stand steht alles
    assert len(stand["alarm"]) == 2 and not [t for t in stand["alarm"] if "Vortag USDJPY und gehört keinem" in t]
    assert any("als geschlossen gebucht" in t for t in stand["alarm"]) and any("Account 5 und gehört" in t for t in stand["alarm"])
    probe.pop("gold-buendel")                                                        # die Probe ist vorbei
    assert len(lesen(c, tmp_path, 24 * 7 + 2, konten)["alarm"]) == 3

    def kaputt():
        raise ValueError("nicht lesbar")
    monkeypatch.setattr(ab.standby, "liste", kaputt)
    assert ab.probe_konten({"Vortag USDJPY": ["buendel9", "gold-buendel"]}) == set()


def test_die_wache_meldet_den_abgleich(tmp_path):
    jetzt = "2027-01-12T10:46Z"
    assert wache.abgleich_texte({}, jetzt) is None                       # vor der ersten Lesung keine Meldung
    gut = {"stand": "2027-01-12T10:01:00+00:00", "alarm": []}
    assert wache.abgleich_texte(gut, jetzt) == []
    assert wache.abgleich_texte({**gut, "alarm": ["x"]}, jetzt) == ["x"]
    assert "kein Abgleich" in wache.abgleich_texte(gut, "2027-01-12T13:31Z")[0]
    assert "kein Abgleich" in wache.abgleich_texte({"alarm": []}, jetzt)[0]
    (tmp_path / "journal").mkdir()
    (tmp_path / wache.PROTOKOLL).write_text("x\n", encoding="utf-8")
    post = []

    def lauf():
        post.clear()
        wache.lauf("demo-bots", tmp_path, {}, "KEY", stamp=jetzt, senden=lambda url, text: post.append((url, text)))
        return [(u.split("/KEY/")[1], t) for u, t in post if "abgleich" in u]
    assert lauf() == []
    lege(tmp_path, "journal/abgleich/state.json", gut)
    assert lauf() == [("abgleich?create=1", "Konten und Bücher stimmen überein")]
    lege(tmp_path, "journal/abgleich/state.json", {**gut, "alarm": ["GOLD liegt", "US500 fehlt"]})
    assert lauf() == [("abgleich/fail?create=1", "GOLD liegt\nUS500 fehlt")]
    assert wache.lauf("demo-bots", tmp_path, {}, "KEY", stamp=jetzt, senden=lambda *a: None)["alarm"] == []   # eigener Check


# ---------- Geld ----------

def test_geld_einmal_am_tag(tmp_path):
    lege(tmp_path, "vix-sprung/trades.jsonl", [{"dealId": "1", "pnl_eur": 3.0}])
    lege(tmp_path, "us500-bot/trades.jsonl", [{"konto": "…0001", "pnl_eur": -1.0}, {"konto": "…7777", "pnl_eur": 50.0}])
    lege(tmp_path, "gold-trades.jsonl", [{"dealId": "2", "pnl_eur": 9.0}])
    pfad = tmp_path / "abgleich" / "geld.jsonl"
    stand = lesen(Client(bar={EINS: 500.0}), tmp_path, 0)
    assert stand["geld"]["Account 5"]["gebucht"] == 2.0 and stand["geld"]["Haupt"]["gebucht"] == 9.0 and not pfad.exists()
    lege(tmp_path, "vix-sprung/trades.jsonl", [{"dealId": "1", "pnl_eur": 3.0}, {"dealId": "3", "pnl_eur": 4.0}])
    lesen(Client(bar={EINS: 503.7}), tmp_path, 5)
    assert not pfad.exists()                                                              # derselbe Tag
    lesen(Client({EINS: [pos("X")]}, bar={EINS: 503.7}), tmp_path, 20)
    zeilen = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]
    assert [z["konto"] for z in zeilen] == ["Account 5", "Haupt", "Vortag USDJPY"]
    assert zeilen[0] == {"tag": "2027-01-05", "konto": "Account 5", "bar": 3.7, "gebucht": 4.0, "rest": -0.3, "offen": 1}
    lesen(Client(bar={EINS: 900.0}), tmp_path, 44, konten={**KONTEN, "neu": EINS})         # ein Bot kam dazu: beginnt neu
    assert [json.loads(z)["konto"] for z in pfad.read_text(encoding="utf-8").splitlines()[3:]] == ["Haupt", "Vortag USDJPY"]


# ---------- Zufallstest ----------

def test_eine_gerade_eroeffnete_position_fehlt_nicht(tmp_path):
    """Die Lesung des Bots ist älter als seine Order, und kurz vor der nächsten Lesung schließt der Broker die Position."""
    auf = T0 - timedelta(minutes=5)
    lege(tmp_path, "vix-sprung/state.json", {"offen": [{"dealId": "A", "opened_utc": auf.isoformat()}]})
    assert lesen(Client(), tmp_path)["befunde"] == []
    assert [b.get("bestaetigt") for b in lesen(Client(), tmp_path, 1)["befunde"]] == [None]
    assert lesen(Client(), tmp_path, 2)["befunde"][0]["bestaetigt"]            # fehlt sie weiter, fällt sie doch auf


def test_zufall_kein_fehlalarm_und_jeder_fehler_faellt_auf(tmp_path):
    """100 erfundene Verläufe auf einer Zeitachse in Minuten. Die Lesung und das Buch sind bei jedem Vergleich unabhängig
    voneinander bis zu 14 Minuten alt. Ohne Fehler wird nie etwas bestätigt. Ein eingebauter Fehler ist zwei Lesungen
    später bestätigt, und nur er."""
    for nr in range(100):
        z = random.Random(nr)
        journal = tmp_path / str(nr)
        fehler = z.choice([None, "fehlt", "zu", "vergessen", "groesse"])
        trades = {}
        for n in range(z.randint(2, 14)):
            auf = z.randint(-60, 419)
            trades[f"D{n}"] = {"auf": auf, "zu": auf + z.choice([z.randint(1, 30), z.randint(30, 500)]),
                               "size": z.choice([0.1, 0.5]), "richtung": z.choice([1, -1])}
        # kaputt geht eine Position, die in der Lesung davor schon überall richtig stand und danach offen bleibt
        wann = z.randint(1, 5)
        geht = [d for d, t in trades.items() if t["auf"] <= wann * 60 - 80 and t["zu"] > wann * 60 - 60]
        kaputt = z.choice(geht) if fehler and geht else None
        if kaputt:
            trades[kaputt]["zu"] = 10_000

        def zeit(minute):
            return (T0 + timedelta(minutes=minute)).isoformat()

        def offen(minute):
            return {d: t for d, t in trades.items() if t["auf"] <= minute < t["zu"]}

        for h in range(8):
            liegt, m = offen(h * 60 - z.randint(0, 14)), h * 60 - z.randint(0, 14)
            fuehrt = {d: {"dealId": d, "size": t["size"], "richtung": t["richtung"], "opened_utc": zeit(t["auf"])}
                      for d, t in offen(m).items()}
            zeilen = [{"dealId": d, "pnl_eur": 1.0} for d, t in trades.items() if t["zu"] <= m]
            if kaputt and h >= wann:
                if fehler == "fehlt":
                    liegt.pop(kaputt)
                elif fehler == "groesse":
                    liegt[kaputt] = {**trades[kaputt], "size": 0.3}
                else:
                    fuehrt.pop(kaputt)
                    zeilen += [{"dealId": kaputt, "pnl_eur": 0.0}] if fehler == "zu" else []
            lege(journal, "vix-sprung/state.json", {"offen": list(fuehrt.values())})
            lege(journal, "vix-sprung/trades.jsonl", zeilen)
            lege(journal, "vix-sprung/log.jsonl", [{"time": zeit(t["auf"]), "event": "eröffnet", "dealId": d}
                                                   for d, t in trades.items() if t["auf"] <= m])
            c = Client({EINS: [pos(d, size=p["size"], seite="BUY" if p["richtung"] > 0 else "SELL", auf=zeit(p["auf"]))
                               for d, p in liegt.items()]})
            sicher = [(b["art"], b["dealId"]) for b in lesen(c, journal, h)["befunde"] if b.get("bestaetigt")]
            art = {"fehlt": "fehlt beim Broker", "zu": "als zu gebucht", "vergessen": "vergessen", "groesse": "anders"}.get(fehler)
            assert sicher == ([(art, kaputt)] if kaputt and h > wann else []), (nr, h, fehler)


# ---------- Einbau ----------

def test_nie_eine_kontonummer_in_dateien_oder_ausgabe(tmp_path, capsys):
    c = Client({EINS: [pos("A")]}, kaputt={ZWEI})
    c.accounts = lambda: [{"accountId": k, "accountName": f"Konto {k}", "balance": {"deposit": 1}} for k in (EINS, ZWEI)]
    lesen(c, tmp_path)
    lesen(c, tmp_path, 25)
    text = capsys.readouterr().out + "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json*"))
    assert not re.search(r"9000000", text) and "Konto ***" in text


@pytest.fixture
def hauptprogramm(tmp_path, monkeypatch):
    from gold.bot import capital
    client = Client()
    monkeypatch.setattr(capital, "CapitalClient", lambda *a, **k: client)
    monkeypatch.setattr(sp, "JOURNAL", tmp_path)
    monkeypatch.setattr(sp, "alle_konten", lambda: KONTEN)
    monkeypatch.setattr(ab, "konten_der_bots", lambda: KONTEN)
    monkeypatch.setattr(ab, "PAUSE", 0)
    for k in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_API_PASSWORD"):
        monkeypatch.setenv(k, "x")
    return client


def test_haengt_am_nachpruefen_mit_einer_anmeldung_je_stunde(tmp_path, hauptprogramm):
    c = hauptprogramm
    assert sp.main([]) == 0
    assert c.wechsel == ["login", EINS, ZWEI, HAUPT, HAUPT] and c.raus == 1 and ab.lies(tmp_path)["konten"] == 3
    c.wechsel.clear()
    assert sp.main([]) == 0 and c.wechsel == []                 # eine Viertelstunde später: keine Anmeldung
    assert sp.main(["--nur-zeigen"]) == 0 and c.wechsel == []


def test_ein_fehler_im_abgleich_laesst_den_schritt_gruen(tmp_path, hauptprogramm, monkeypatch, capsys):
    monkeypatch.setattr(ab, "buch", lambda j: 1 / 0)
    assert sp.main([]) == 0 and hauptprogramm.raus == 1
    assert "Abgleich nicht gelungen (ZeroDivisionError)" in capsys.readouterr().out and not (tmp_path / "abgleich").exists()


def test_takt():
    assert ab.TAKT.total_seconds() == 55 * 60


# ---------- Nur Demo ----------

def test_kein_programm_ausser_der_anmeldeprobe_erreicht_das_echte_konto():
    """Der Schlüssel von Capital.com gilt für Demo und echt, nur die Adresse unterscheidet sie. Darum steht bei jedem
    Client fest `environment="demo"` im Code. Ausnahme ist gold/bot/login_check.py: Es meldet sich nur an und wieder ab,
    von Hand gestartet und nur mit Kirons Ja."""
    clients = 0
    for pfad in sorted([*(ROOT / "suche").rglob("*.py"), *(ROOT / "gold").rglob("*.py")]):
        name = pfad.relative_to(ROOT).as_posix()
        text = pfad.read_text(encoding="utf-8")
        assert name == "gold/bot/capital.py" or "backend-capital.com" not in text, name
        for k in ast.walk(ast.parse(text)):
            if isinstance(k, ast.Call) and getattr(k.func, "attr", getattr(k.func, "id", "")) == "CapitalClient":
                if name == "gold/bot/login_check.py":
                    continue
                clients += 1
                felder = {x.arg: x.value for x in k.keywords}
                assert None not in felder and "allow_live" not in felder, name
                assert isinstance(felder["environment"], ast.Constant) and felder["environment"].value == "demo", name
    assert clients >= 20
    from gold.bot.capital import CapitalClient
    with pytest.raises(PermissionError):
        CapitalClient("k", "i", "p", environment="live")
