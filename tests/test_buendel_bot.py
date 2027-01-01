"""Bündel ohne Gold und Gold-Bündel (suche/buendel_bot.py): kopieren Trades der Mitglieder auf "Vortag USDJPY",
nur mit erfundenen Kontonummern und einem erfundenen Broker."""
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from suche import buendel_bot as bb
from suche.demo_bots import Quote

HAUPT, QUELLE, BUENDEL = "9000003150", "9000001111", "9000002222"
JETZT = datetime(2026, 11, 23, 15, 0, tzinfo=timezone.utc)
REGEL = bb.lade_regel()                                  # die erste Regel von buendel9 (9 Mitglieder)
OHNE_GOLD = bb.lade_regel(bb.VORAB_OHNE_GOLD)            # buendel9 seit 26.11.2026
GOLD = bb.lade_regel(bb.VORAB_GOLD)                      # das Gold-Bündel seit 26.11.2026


class Antwort:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


class Broker:
    """Capital.com zum Testen: Hauptkonto, ein Konto der Mitglieder und das Bündel-Konto."""

    def __init__(self, frei=990.0, hedging=True, margin=5.0):
        self.account_id = HAUPT
        self.frei, self.hedging, self.margin = frei, hedging, margin
        self.pos: dict[str, dict[str, dict]] = {HAUPT: {}, QUELLE: {}, BUENDEL: {}}
        self.acts: dict[str, list] = {}
        self.calls: list = []
        self.refs: dict = {}
        self.nr = 0
        self.order_fehler = False
        self.hedging_fehler = False
        self.kurs = {"DE40": 20000.0, "GOLD": 4000.0, "GBPUSD": 1.30}
        self.uhr = JETZT                                 # Eröffnungszeit neuer Positionen beim Broker

    def accounts(self):
        return [{"accountId": HAUPT, "accountName": "Account", "currency": "EUR", "balance": {"available": 900.0}},
                {"accountId": QUELLE, "accountName": "Account 1", "currency": "EUR", "balance": {"available": 900.0}},
                {"accountId": BUENDEL, "accountName": "Vortag USDJPY", "currency": "EUR",
                 "balance": {"balance": 1000.0, "available": self.frei}}]

    def switch_account(self, aid):
        self.calls.append(("konto", aid))
        self.account_id = aid

    def quelle(self, deal, epic="DE40", richtung="BUY", level=20000.0, stop=19950.0, ziel=20500.0, alter_min=5):
        self.pos[QUELLE][deal] = {"dealId": deal, "epic": epic, "direction": richtung, "level": level, "size": 0.1,
                                  "stopLevel": stop, "profitLevel": ziel,
                                  "createdDateUTC": (JETZT - timedelta(minutes=alter_min)).strftime("%Y-%m-%dT%H:%M:%S.000")}

    def positions(self):
        return [{"market": {"epic": p["epic"]}, "position": p} for p in self.pos[self.account_id].values()]

    def market(self, epic):
        if epic in self.kurs:
            cur = {"DE40": "EUR", "GOLD": "USD", "GBPUSD": "USD"}[epic]
            b = self.kurs[epic]
            return {"snapshot": {"bid": b, "offer": b + (1.2 if epic == "DE40" else 0.3), "decimalPlacesFactor": 2,
                                 "marketStatus": "TRADEABLE"},
                    "instrument": {"currency": cur, "lotSize": 1, "marginFactor": self.margin,
                                   "marginFactorUnit": "PERCENTAGE"},
                    "dealingRules": {"minDealSize": {"value": 0.01}, "minSizeIncrement": {"value": 0.01},
                                     "minStopOrProfitDistance": {"unit": "POINTS", "value": 1.0}}}
        return {"snapshot": {"bid": 1.08, "offer": 1.08}}          # EURUSD

    def _get(self, path, **params):
        assert path == "/accounts/preferences" and self.account_id == BUENDEL
        return {"hedgingMode": self.hedging}

    def _request(self, method, path, json=None):
        assert self.account_id == BUENDEL, "der Bot darf nur auf dem Bündel-Konto etwas ändern"
        self.calls.append((method, path, json))
        if path == "/accounts/preferences":
            if self.hedging_fehler:
                raise RuntimeError("geht nicht")
            self.hedging = bool(json["hedgingMode"])
            return Antwort({})
        if method == "PUT":
            deal = path.rsplit("/", 1)[1]
            self.pos[BUENDEL][deal].update(json)
            self.nr += 1
            self.refs[f"R{self.nr}"] = {"dealStatus": "ACCEPTED"}
            return Antwort({"dealReference": f"R{self.nr}"})
        assert method == "POST" and path == "/positions"
        if self.order_fehler:
            raise RuntimeError("Zeitüberschreitung")
        self.nr += 1
        ref, deal = f"R{self.nr}", f"K{self.nr}"
        level = self.market(json["epic"])["snapshot"]["offer" if json["direction"] == "BUY" else "bid"]
        self.pos[BUENDEL][deal] = {"dealId": deal, "epic": json["epic"], "direction": json["direction"],
                                   "level": level, "size": json["size"], "stopLevel": json["stopLevel"],
                                   "profitLevel": json.get("profitLevel"),
                                   "createdDateUTC": (self.uhr + timedelta(seconds=20)).strftime("%Y-%m-%dT%H:%M:%S.000")}
        # wie Capital.com: oben die Deal-ID der Order, unter affectedDeals die der Position
        self.refs[ref] = {"dealStatus": "ACCEPTED", "dealId": f"O{self.nr}", "affectedDeals": [{"dealId": deal}],
                          "level": level}
        return Antwort({"dealReference": ref})

    def confirm(self, ref):
        return self.refs.get(ref, {"dealStatus": "ACCEPTED"})

    def close_position(self, deal_id):
        assert self.account_id == BUENDEL
        self.calls.append(("DELETE", deal_id))
        p = self.pos[BUENDEL].pop(deal_id)
        b = self.kurs[p["epic"]]
        return {"dealStatus": "ACCEPTED", "level": b if p["direction"] == "BUY" else b + 1.2}

    def activity(self, deal_id, since, until):
        return self.acts.get(deal_id, [])

    def posts(self):
        return [c for c in self.calls if c[0] == "POST"]


@pytest.fixture(autouse=True)
def umgebung(monkeypatch):
    monkeypatch.setattr(bb, "KONTO", BUENDEL)
    monkeypatch.setattr(bb, "vorab_ok", lambda *a, **k: True)
    monkeypatch.setattr(bb, "_konto_aus_code", lambda modul: QUELLE)
    monkeypatch.setattr(bb.standby_liste, "grund", lambda bot_id: None)      # die echte Liste ändert sich mit Kirons Wort


def journal(tmp_path, scalp=None, gold_cb=None, us500=None, welt=None, vergleich=None):
    """Dateien der Mitglieder im erfundenen Journal."""
    for bot, m in REGEL["mitglieder"].items():
        p = tmp_path / m["datei"]
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_text("{}", encoding="utf-8")
    if scalp is not None:
        (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": scalp}), encoding="utf-8")
    if gold_cb is not None:
        (tmp_path / "gold-state.json").write_text(json.dumps({"open_trade": gold_cb}), encoding="utf-8")
    if us500 is not None:
        (tmp_path / "us500-bot/state.json").write_text(json.dumps({"open": us500, "konto_id": QUELLE}), encoding="utf-8")
    if welt is not None:
        (tmp_path / "welt-ausbruch4h/state.json").write_text(
            json.dumps({"maerkte": {"GRXEUR": {"trade": welt}, "UKXGBP": {"trade": None}}}), encoding="utf-8")
    if vergleich is not None:
        (tmp_path / "vergleich.json").write_text(json.dumps(vergleich), encoding="utf-8")
    return tmp_path


def lauf(broker, tmp_path, state=None, now=JETZT, send=True):
    return bb.run(broker, state or {}, now, send_orders=send, jdir=tmp_path, konten_daten={"haupt": HAUPT}, regel=REGEL)


def test_die_regel_kommt_aus_der_versiegelten_datei():
    assert REGEL["konto_name"] == bb.KONTO_NAME == "Vortag USDJPY"
    assert REGEL["geld"] == {"kapital_eur": 700, "risiko_eur": 7, "max_risiko_faktor": 2.0}
    assert REGEL["waechter"]["margin_anteil"] == 0.5 and REGEL["waechter"]["bremse_rueckgang"] == 0.3
    assert REGEL["waechter"]["frei_danach_eur"] == 250 and REGEL["kopieren"]["frist_minuten"] == 30
    assert set(REGEL["mitglieder"]) == {"gold-cb", "gold-zonen", "gold-ausbruch4h", "us500-ruecksetzer",
                                        "r5-ruecksetzer-us100", "r7-nasdaq-noise-long", "scalp-de40", "scalp-us100",
                                        "welt-ausbruch4h"}


def test_das_echte_konto_ist_vortag_usdjpy_und_keins_der_mitglieder(monkeypatch):
    """Mit dem echten journal/konten.json: Das Bündel teilt "Vortag USDJPY" nur mit Vortag GBP/USD und pine-hand."""
    from gold import ausbruch4h_bot, zonen_bot
    from gold.bot import konten
    from suche import mitnutzer, scalper_bot, welt4h_bot
    k = konten.load()
    echt = bb.konto_id(k)
    monkeypatch.setattr(bb, "KONTO", echt)           # die Liste der Mitnutzer mit dem echten Konto des Bündels
    assert echt and not echt.endswith(bb.HAUPT_ENDUNG)
    # Hält Vortag GBP/USD das Konto unter der Prüfung, ist es seins. Löst die Prüfung ihn ab, steht es frei. Der Test
    # hängt an keinem Bot der Prüfung, sonst stünde der Schritt aller drei Kopierer nach jeder Ablösung still (so stand
    # Williams am 01.12.2026, als Noise USD/JPY abgelöst war).
    gbp = k["zuordnung"].get("r6-vortag-gbpusd")
    assert str(gbp) == echt if gbp is not None else echt in [str(a) for a in k.get("frei") or []]
    mitglieder = {str(k["haupt"]), scalper_bot.KONTO, zonen_bot.KONTO, ausbruch4h_bot.KONTO, welt4h_bot.KONTO}
    mitglieder |= {str(k["zuordnung"][b]) for b in ("us500-ruecksetzer", "r5-ruecksetzer-us100", "r7-nasdaq-noise-long")
                   if b in k["zuordnung"]}
    assert echt not in mitglieder
    andere = {b for b, aid in k["zuordnung"].items() if str(aid) == echt}
    andere |= {b["bot"] for b in mitnutzer.bots() if b["konto"] == echt}
    assert andere - {"r6-vortag-gbpusd"} == {"pine-hand", "buendel9", "gold-buendel"}
    assert bb.SPERR_MAERKTE == ("GBPUSD",)


def test_quell_deals_liest_jede_art_von_datei(tmp_path):
    j = journal(tmp_path, scalp={"dealId": "S1"}, gold_cb={"dealId": "G1"}, us500={"dealId": "U1"},
                welt={"dealId": "W1"})
    deals, gelesen, fehler = bb.quell_deals(REGEL, j, {"haupt": HAUPT})
    assert fehler == [] and gelesen == set(REGEL["mitglieder"])
    assert {(d["bot"], d["dealId"], d["konto"]) for d in deals} == {
        ("scalp-de40", "S1", QUELLE), ("gold-cb", "G1", HAUPT), ("us500-ruecksetzer", "U1", QUELLE),
        ("welt-ausbruch4h", "W1", QUELLE)}


def test_groesse_fuer_7_euro_und_nie_mehr_als_doppelt():
    q = Quote(4000.0, 4000.3, True, "USD", 1.0, 0.01, 0.01, 5.0, 2, 0.1, 1.08)
    size, _ = bb.groesse(7.0, 10.0, q, 2.0)
    assert size == 0.75 and size * 10 / 1.08 <= 7.0
    grob = Quote(4000.0, 4000.3, True, "USD", 1.0, 1.0, 1.0, 5.0, 2, 0.1, 1.08)
    assert bb.groesse(7.0, 10.0, grob, 2.0)[0] == 1.0        # kleinste Größe riskiert 9,26 €, unter 14 €
    assert bb.groesse(7.0, 20.0, grob, 2.0)[0] is None       # 18,52 € wären mehr als doppelt so viel wie 7 €
    assert round(bb.margin_eur(0.75, 4000.0, q), 2) == round(0.75 * 4000 * 0.05 / 1.08, 2)


def test_kopiert_einen_neuen_trade_mit_stop_ziel_und_7_euro(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, log, fertig = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (post,) = b.posts()
    body = post[2]
    assert body["epic"] == "DE40" and body["direction"] == "BUY"
    assert body["stopLevel"] == 19950.0 and body["profitLevel"] == 20500.0
    assert body["size"] == 0.13                      # 7 € / (20001,2 - 19950) = 0,136, abgerundet
    k = st["kopien"]["S1"]
    assert k["dealId"] == "K1" and k["quelle"] == "scalp-de40" and k["stop_start"] == 19950.0
    assert any(e["event"] == "kopiert" for e in log) and fertig == []
    # der nächste Lauf kopiert denselben Trade nie ein zweites Mal
    st2, _, _ = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert len(b.posts()) == 1 and st2["kopien"]["S1"]["dealId"] == "K1"


def test_deal_id_der_position_nicht_der_order():
    """Fehler bis 26.11.2026: Das Bündel nahm die obere Deal-ID (Order) und fand keine Kopie unter seinen Positionen."""
    conf = {"dealStatus": "ACCEPTED", "dealId": "ORDER", "affectedDeals": [{"dealId": "POSITION", "status": "OPENED"}]}
    assert bb.deal_aus_bestaetigung(conf) == "POSITION"
    assert bb.deal_aus_bestaetigung({"dealId": "NUR"}) == "NUR" and bb.deal_aus_bestaetigung(None) == ""


def _gold(deal, size, created, richtung="SELL", level=4050.0, stop=4080.0, ziel=None, epic="GOLD"):
    return {"dealId": deal, "epic": epic, "direction": richtung, "level": level, "size": size, "stopLevel": stop,
            "profitLevel": ziel, "createdDateUTC": created.strftime("%Y-%m-%dT%H:%M:%S.000")}


def test_falsche_deal_id_wird_ueber_markt_groesse_und_zeit_berichtigt(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    st["kopien"]["S1"]["dealId"] = "O1"              # so merkte es sich der Bot bis zum 26.11.2026
    b.pos[BUENDEL]["V1"] = _gold("V1", 0.13, JETZT, richtung="BUY", level=1.3, stop=1.29, epic="GBPUSD")
    st2, log, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert st2["kopien"]["S1"]["dealId"] == "K1" and fertig == [] and "weg_seit" not in st2["kopien"]["S1"]
    (e,) = [e for e in log if e["event"] == "Deal-ID berichtigt"]
    assert e["alt"] == "O1" and e["dealId"] == "K1"
    assert not [c for c in b.calls if c[0] == "DELETE"]


def test_berichtigt_nie_gbpusd_eine_andere_groesse_oder_eine_spaetere_position():
    k = {"epic": "GOLD", "richtung": -1, "size": 0.26, "opened_utc": "2026-11-23T18:17:08"}
    t0 = pd.Timestamp("2026-11-23T18:17:08")
    def eigene(*pos):
        return {p["dealId"]: {"market": {"epic": p["epic"]}, "position": p} for p in pos}
    assert bb.passende_position(k, eigene(_gold("A", 0.26, t0 + pd.Timedelta(seconds=40))), set()) == "A"
    assert bb.passende_position(k, eigene(_gold("A", 0.27, t0)), set()) is None            # andere Größe
    assert bb.passende_position(k, eigene(_gold("A", 0.26, t0, richtung="BUY")), set()) is None
    assert bb.passende_position(k, eigene(_gold("A", 0.26, t0 + pd.Timedelta(minutes=20))), set()) is None
    assert bb.passende_position(k, eigene(_gold("A", 0.26, t0)), {"A"}) is None           # schon einer Kopie
    assert bb.passende_position(k, eigene(_gold("A", 0.26, t0), _gold("B", 0.26, t0)), set()) is None  # zwei
    g = {**k, "epic": "GBPUSD"}
    assert bb.passende_position(g, eigene(_gold("A", 0.26, t0, epic="GBPUSD")), set()) is None
    ohne = _gold("A", 0.26, t0)
    del ohne["createdDateUTC"]
    assert bb.passende_position(k, eigene(ohne), set()) is None


def test_falsch_gebuchte_offene_kopien_werden_wieder_gefuehrt(tmp_path):
    """Der Fall vom 20. bis 26.11.2026: Kopien als "beim Broker zu" mit -1 R gebucht, obwohl sie offen lagen."""
    b = Broker()
    auf_a, auf_b = JETZT - timedelta(days=2), JETZT - timedelta(minutes=100)
    def rec(qd, quelle, epic, richtung, size, entry, stop, auf, eur, deal):
        return {"id": "buendel9", "quelle": quelle, "quelle_deal": qd, "dealId": deal, "epic": epic,
                "richtung": richtung, "size": size, "entry": entry, "stop_start": stop, "stop": stop, "ziel": None,
                "exit": stop, "grund": bb.GESCHAETZT, "geschaetzt": True, "opened_utc": auf.strftime(bb.FMT),
                "closed_utc": (auf + timedelta(minutes=75)).strftime(bb.FMT), "risiko_eur": 7.0, "r": -1.0,
                "eur": eur}
    alt = [rec("G-alt", "gold-cb", "GOLD", -1, 0.26, 4050.0, 4080.0, auf_a, -7.0, "O-A"),       # Quelle schon zu
           rec("S-alt", "scalp-de40", "DE40", 1, 0.13, 20001.2, 19950.0, auf_b, -6.66, "O-B"),  # Quelle offen
           rec("Z-alt", "gold-zonen", "GOLD", -1, 0.15, 4050.0, 4100.0, auf_a, -6.75, "O-C"),   # wirklich zu
           rec("D-alt", "gold-cb", "GOLD", -1, 0.5, 4050.0, 4064.0, JETZT - timedelta(days=40), -7.0, "O-D")]
    b.pos[BUENDEL]["K-A"] = _gold("K-A", 0.26, auf_a + timedelta(seconds=20))
    b.pos[BUENDEL]["K-B"] = _gold("K-B", 0.13, auf_b + timedelta(seconds=30), richtung="BUY", level=20001.2,
                                  stop=19950.0, ziel=20500.0, epic="DE40")
    b.pos[BUENDEL]["K-D"] = _gold("K-D", 0.5, JETZT - timedelta(days=40), stop=4064.0)   # zu alt, bleibt liegen
    b.pos[BUENDEL]["V1"] = _gold("V1", 0.13, auf_b, richtung="BUY", level=1.3, stop=1.29, epic="GBPUSD")
    b.quelle("S-alt", alter_min=100)
    b.pos[QUELLE]["S-alt"]["stopLevel"] = 20001.2    # die Quelle hat den Stop inzwischen nachgezogen
    j = journal(tmp_path, scalp={"dealId": "S-alt"})
    (tmp_path / "buendel9").mkdir()
    (tmp_path / "buendel9/trades.jsonl").write_text("".join(json.dumps(t) + "\n" for t in alt), encoding="utf-8")
    st0 = {"kopien": {}, "gesehen": {"G-alt": {"bot": "gold-cb", "zeit": auf_a.strftime(bb.FMT), "grund": "alt"},
                                     "S-alt": {"bot": "scalp-de40", "zeit": auf_b.strftime(bb.FMT), "grund": "alt"}},
           "summe_eur": -27.41, "summe_r": -4.0, "trades": 4, "hoechst": 700.0}
    st, log, fertig = lauf(b, j, st0)
    wieder = [e for e in log if e["event"] == "Kopie wieder geführt"]
    assert {(e["alt"], e["dealId"]) for e in wieder} == {("O-A", "K-A"), ("O-B", "K-B")}
    (t,) = fertig                                    # Quelle von A ist zu: die Kopie geht wie jede andere raus
    assert ("DELETE", "K-A") in b.calls and t["grund"] == "Quelle zu" and t["dealId"] == "K-A"
    assert t["r"] == pytest.approx((4050.0 - 4001.2) / 30, abs=1e-3)
    k = st["kopien"]["S-alt"]                        # B wird geführt und an den Stop der Quelle angeglichen
    assert k["dealId"] == "K-B" and k["quelle_konto"] == "…1111" and k["stop"] == 20001.2
    assert ("PUT", "/positions/K-B", {"stopLevel": 20001.2, "profitLevel": 20500.0}) in b.calls
    assert set(st["kopien"]) == {"S-alt"} and "S-alt" not in st["gesehen"] and "G-alt" not in st["gesehen"]
    assert st["trades"] == 3 and st["summe_r"] == pytest.approx(-2.0 + t["r"], abs=1e-3)
    assert st["summe_eur"] == pytest.approx(-27.41 + 7.0 + 6.66 + t["eur"], abs=0.01)
    assert not [c for c in b.calls if c[0] == "DELETE" and c[1] in ("K-D", "V1")]
    assert not [c for c in b.calls if c[0] == "PUT" and c[1] in ("/positions/K-D", "/positions/V1")]
    assert bb.schreiben(st, log, fertig, REGEL, tmp_path / "buendel9", tmp_path / "buendel9.json")
    bleiben = [json.loads(x) for x in (tmp_path / "buendel9/trades.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(x["quelle_deal"], x["dealId"]) for x in bleiben] == [("Z-alt", "O-C"), ("D-alt", "O-D"), ("G-alt", "K-A")]
    storno = [json.loads(x) for x in (tmp_path / "buendel9/storniert.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(x["dealId"], x["neue_dealId"]) for x in storno] == [("O-A", "K-A"), ("O-B", "K-B")]
    karte = json.loads((tmp_path / "buendel9.json").read_text(encoding="utf-8"))
    assert karte["zusammenfassung"]["trades"] == 3 == st["trades"]
    assert karte["kontostand_gedacht_eur"] == pytest.approx(700 + st["summe_eur"], abs=0.01)
    # der nächste Lauf nimmt nichts ein zweites Mal zurück und schreibt nichts doppelt
    st2, log2, fertig2 = lauf(b, j, st, now=JETZT + timedelta(minutes=15))
    assert not [e for e in log2 if e["event"] == "Kopie wieder geführt"] and fertig2 == []
    assert st2["trades"] == 3 and st2["summe_eur"] == st["summe_eur"]
    assert bb.stornieren(st2, tmp_path / "buendel9") == 0


def test_im_standby_keine_neue_kopie_und_die_alte_laeuft_zu_ende(tmp_path, monkeypatch):
    b = Broker(hedging=False)
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    st, _, _ = lauf(b, j)
    assert set(st["kopien"]) == {"S1"}

    b.hedging, n = False, len(b.calls)
    grund = "Standby seit 2027-01-02 (Kirons Wort vom 28.12.2026: Probe)"
    monkeypatch.setattr(bb.standby_liste, "grund", lambda bot_id: grund if bot_id == "buendel9" else None)
    b.quelle("G1", epic="GOLD", level=4000.0, stop=3980.0, ziel=4100.0)
    journal(tmp_path, gold_cb={"dealId": "G1"})
    st2, log2, _ = lauf(b, j, st, now=JETZT + timedelta(minutes=5))
    assert set(st2["kopien"]) == {"S1"} and st2["gesehen"]["G1"]["grund"] == grund
    assert not [c for c in b.calls[n:] if c[0] != "konto"], "weder Order noch Hedging-Schalter"
    assert [e["event"] for e in log2 if "Standby" in e["event"]] == ["Standby"]
    assert bb.status(st2) == grund + ". 1 Kopie noch offen"

    b.pos[QUELLE].pop("S1")                                              # Quelle zu: die alte Kopie schließt er wie immer
    journal(tmp_path, scalp=None)
    (j / "scalp-de40/state.json").write_text("{}", encoding="utf-8")
    st3, log3, fertig = lauf(b, j, st2, now=JETZT + timedelta(minutes=20))
    assert not st3["kopien"] and [t["grund"] for t in fertig] == ["Quelle zu"]
    assert not [e for e in log3 if "Standby" in e["event"]], "nur der Wechsel steht im Log"

    monkeypatch.setattr(bb.standby_liste, "grund", lambda bot_id: None)     # zurück: G1 aus der Pause holt er nicht nach
    m = len(b.posts())
    st4, log4, _ = lauf(b, j, st3, now=JETZT + timedelta(minutes=25))
    assert not st4["kopien"] and len(b.posts()) == m and st4["standby"] is None
    assert [e["event"] for e in log4 if "Standby" in e["event"]] == ["Standby beendet"]


def test_ein_alter_trade_wird_nicht_kopiert(tmp_path):
    b = Broker()
    b.quelle("S1", alter_min=40)
    st, log, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    assert b.posts() == [] and "älter als 30" in st["gesehen"]["S1"]["grund"]


def test_eine_gescheiterte_order_wird_nie_wiederholt(tmp_path):
    b = Broker()
    b.order_fehler = True
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    assert "Order fehlgeschlagen" in st["gesehen"]["S1"]["grund"]
    assert len(b.posts()) == 1                       # der eine Versuch
    b.order_fehler = False
    st2, _, _ = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert len(b.posts()) == 1 and st2["kopien"] == {} and st2.get("versuche") == {}
    assert "Order fehlgeschlagen" in st2["gesehen"]["S1"]["grund"]


def test_quelle_zu_schliesst_die_kopie_und_bucht_r(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.kurs["DE40"] = 20051.2                         # 50 Punkte über dem Einstieg der Kopie
    st2, log, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert ("DELETE", "K1") in b.calls and st2["kopien"] == {}
    (t,) = fertig
    assert t["grund"] == "Quelle zu" and t["r"] == pytest.approx(50 / 51.2, abs=1e-3)
    assert t["eur"] == pytest.approx(50 * 0.13, abs=0.01) and st2["trades"] == 1
    assert st2["summe_eur"] == pytest.approx(6.5, abs=0.01) and t["closed_utc"] and t["opened_utc"]


def test_schluss_ohne_beleg_bucht_keine_kopie(tmp_path):
    """Wie beim Vorhersage-Modell am 27.11.2026: bestätigt mit Kurs 0,24, die Kopie liegt weiter offen."""
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    echt = b.close_position
    b.close_position = lambda deal_id: (b.calls.append(("DELETE", deal_id)) or {"dealStatus": "ACCEPTED", "level": 0.24})
    st2, log, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert ("DELETE", "K1") in b.calls and not fertig and "S1" in st2["kopien"] and st2["trades"] == 0
    ev = [e for e in log if e["event"] == "Schluss nicht belegt"][0]
    assert ev["noch_offen"] is True and ev["kurs_bestaetigt"] == 0.24
    b.close_position = echt
    st3, _, fertig = lauf(b, tmp_path, st2, now=JETZT + timedelta(minutes=30))   # nächster Lauf schließt wieder
    assert fertig[0]["grund"] == "Quelle zu" and st3["kopien"] == {} and st3["trades"] == 1


@pytest.mark.parametrize("aktivitaet, exit_, geschaetzt", [("USER", 20050.0, False), ("SL", 19950.0, False), (None, 20051.2, True)])
def test_ein_eigener_schluss_ohne_beleg_ist_kein_ausstieg_von_hand(tmp_path, aktivitaet, exit_, geschaetzt):
    """Der Bot schließt, der Beleg fehlt, die Position ist aber weg. Die Kontoaktivität nennt den Schluss USER, wie von
    Hand. Gebucht wird trotzdem der Grund des Bots, sonst zählte der Aufstieg den Trade nicht mit. War der Stop schneller,
    bleibt es ein Stop. Ohne Eintrag gilt nach einer Stunde der Kurs des Laufs, nicht der Stop."""
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.kurs["DE40"] = 20051.2
    echt = b.close_position
    b.close_position = lambda deal_id: {**echt(deal_id), "level": 0.24}              # zu, aber der Kurs ist Unsinn
    st2, log, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert not fertig and st2["kopien"]["S1"]["schliessen_versucht"] == "Quelle zu"
    assert [e for e in log if e["event"] == "Schluss nicht belegt"][0]["noch_offen"] is False
    if aktivitaet:
        b.acts["K1"] = [{"dateUTC": (JETZT + timedelta(minutes=16)).strftime("%Y-%m-%dT%H:%M:%S"), "source": aktivitaet,
                         "type": "POSITION", "status": "ACCEPTED", "details": {"level": exit_, "actions": []}}]
    st3, _, fertig = lauf(b, tmp_path, st2, now=JETZT + timedelta(minutes=30))
    if geschaetzt:
        assert not fertig
        st3, _, fertig = lauf(b, tmp_path, st3, now=JETZT + timedelta(minutes=95))
    (t,) = fertig
    assert t["grund"] == ("Stop" if aktivitaet == "SL" else "Quelle zu") and t["geschaetzt"] is geschaetzt
    assert t["exit"] == exit_ and st3["kopien"] == {} and st3["trades"] == 1


def test_laeuft_die_quelle_weiter_zaehlt_ein_alter_versuch_nicht_mehr(tmp_path):
    """Am 27.11.2026 buchte der Index-Bot seinen Trade und nahm ihn wieder auf, weil die Position noch lag. Schließt danach
    jemand die Kopie von Hand, ist das kein Schluss des Bots."""
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    datei = tmp_path / "scalp-de40/state.json"
    offen = datei.read_text(encoding="utf-8")
    datei.write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.close_position = lambda deal_id: {"dealStatus": "ACCEPTED", "level": 0.24}                  # liegt weiter offen
    st, _, _ = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert st["kopien"]["S1"]["schliessen_versucht"] == "Quelle zu"
    datei.write_text(offen, encoding="utf-8")
    st, _, _ = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=30))
    assert "schliessen_versucht" not in st["kopien"]["S1"] and "schliessen_kurs" not in st["kopien"]["S1"]
    del b.pos[BUENDEL]["K1"]
    b.acts["K1"] = [{"dateUTC": (JETZT + timedelta(minutes=40)).strftime("%Y-%m-%dT%H:%M:%S"), "source": "USER",
                     "type": "POSITION", "status": "ACCEPTED", "details": {"level": 20030.0, "actions": []}}]
    _, _, (t,) = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=45))
    assert t["grund"] == "USER" and t["exit"] == 20030.0


def test_ein_abgelehnter_schluss_wird_nicht_gemerkt(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.close_position = lambda deal_id: {"dealStatus": "REJECTED", "reason": "MARKET_CLOSED"}
    st, log, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert not fertig and [e for e in log if e["event"] == "schließen abgelehnt"]
    assert "schliessen_versucht" not in st["kopien"]["S1"]


def test_quelle_beim_broker_zu_schliesst_die_kopie(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    del b.pos[QUELLE]["S1"]                          # Stop der Quelle ausgelöst, ihre Datei weiß es noch nicht
    st2, _, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert ("DELETE", "K1") in b.calls and fertig[0]["grund"] == "Quelle beim Broker zu"


def test_kopie_beim_broker_zu_wird_aus_der_aktivitaet_gebucht(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    del b.pos[BUENDEL]["K1"]
    b.acts["K1"] = [{"dateUTC": (JETZT + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%S"), "source": "SL",
                     "type": "POSITION", "status": "ACCEPTED", "details": {"level": 19950.0, "actions": []}}]
    st2, _, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    (t,) = fertig
    assert t["grund"] == "Stop" and t["r"] == pytest.approx(-1.0) and not t["geschaetzt"]
    assert not [c for c in b.calls if c[0] == "DELETE"]


def test_stop_der_quelle_wird_angeglichen(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    b.pos[QUELLE]["S1"]["stopLevel"] = 20001.2       # Quelle zieht den Stop auf Einstand
    st2, log, _ = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    puts = [c for c in b.calls if c[0] == "PUT" and c[1].startswith("/positions/")]
    assert puts == [("PUT", "/positions/K1", {"stopLevel": 20001.2, "profitLevel": 20500.0})]
    assert st2["kopien"]["S1"]["stop"] == 20001.2 and st2["kopien"]["S1"]["stop_start"] == 19950.0
    lauf(b, tmp_path, st2, now=JETZT + timedelta(minutes=30))
    assert len([c for c in b.calls if c[0] == "PUT" and c[1].startswith("/positions/")]) == 1


def test_waechter_margin_und_frei_danach(tmp_path):
    b = Broker(margin=100.0)                         # Margin = ganzer Positionswert: 0,13 x 20.001 € = 2.600 €
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    assert b.posts() == [] and "über 50 % von 700 €" in st["gesehen"]["S1"]["grund"]
    b2 = Broker(frei=300.0)                          # 130 € Margin, danach blieben nur 170 € frei
    b2.quelle("S2")
    st2, _, _ = lauf(b2, journal(tmp_path, scalp={"dealId": "S2"}))
    assert b2.posts() == [] and "blieben nur" in st2["gesehen"]["S2"]["grund"]


def test_bremse_ab_30_prozent_unter_dem_hoechststand(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    st["summe_eur"], st["hoechst"] = -205.0, 700.0     # gedacht 495 €, der Verlust von 6,66 € bremst unter 490 €
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.kurs["DE40"] = 19950.0
    st2, log, _ = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert st2.get("gebremst") and any(e["event"] == "Bremse" for e in log)
    b.quelle("S9")
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": {"dealId": "S9"}}), encoding="utf-8")
    st3, _, _ = lauf(b, tmp_path, st2, now=JETZT + timedelta(minutes=20))
    assert len(b.posts()) == 1 and "Bremse" in st3["gesehen"]["S9"]["grund"]


def test_mitglied_mit_40_trades_unter_1_2_bekommt_keine_kopie(tmp_path):
    b = Broker()
    b.quelle("S1")
    v = {"rangliste": [], "wunsch": [{"id": "scalp-de40", "ist": {"trades": 40, "pf_r": 1.05}},
                                     {"id": "gold-cb", "ist": {"trades": 12, "pf_r": 0.5}}]}
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}, vergleich=v))
    assert b.posts() == [] and "Mitglied raus" in st["gesehen"]["S1"]["grund"]
    assert set(st["raus"]) == {"scalp-de40"}


def test_mitglied_knapp_unter_1_2_geht_auch_raus():
    """Die Regel sagt "Gewinnfaktor unter 1,2". 1,196 steht in vergleich.json gerundet als 1,2 und muss trotzdem raus."""
    from suche.vergleich import kennzahlen
    knapp = kennzahlen([{"r": 1.196}, {"r": -1.0}] * 20)
    assert (knapp["trades"], knapp["pf_r"], knapp["pf_genau"]) == (40, 1.2, 1.196)
    ist = lambda **k: {"rangliste": [{"id": "scalp-de40", "ist": {"trades": 40, **k}}], "wunsch": []}   # noqa: E731
    assert bb.mitglieder_raus(REGEL, ist(pf_r=1.2, pf_genau=1.196)) == {
        "scalp-de40": "40 Demo-Trades, Gewinnfaktor 1.196 unter 1.2"}
    for drin in ({"pf_r": 1.2, "pf_genau": 1.2}, {"pf_r": 1.2}, {"pf_r": None, "pf_genau": None}):
        assert bb.mitglieder_raus(REGEL, ist(**drin)) == {}, drin
    genau = kennzahlen([{"r": 0.12}, {"r": -0.1}] * 20)                  # genau 1,2 fällt nicht am Rechenrest
    assert bb.mitglieder_raus(REGEL, {"rangliste": [{"id": "scalp-de40", "ist": genau}]}) == {}


def test_ohne_hedging_hoechstens_eine_kopie_je_markt(tmp_path):
    b = Broker(hedging=False)
    b.hedging_fehler = True
    b.quelle("S1")
    b.quelle("U1", richtung="SELL", level=20000.0, stop=20060.0, ziel=None)
    st, log, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}, us500={"dealId": "U1"}))
    assert len(b.posts()) == 1 and st["hedging"] is False
    (kopiert,) = st["kopien"]                        # die Mitglieder kommen in der Reihenfolge der Regeldatei
    (nicht,) = {"S1", "U1"} - {kopiert}
    assert "eine Kopie je Markt" in st["gesehen"][nicht]["grund"]
    b2 = Broker(hedging=False)
    b2.quelle("S1")
    b2.quelle("U1", richtung="SELL", level=20000.0, stop=20060.0, ziel=None)
    st2, log2, _ = lauf(b2, journal(tmp_path, scalp={"dealId": "S1"}, us500={"dealId": "U1"}))
    assert len(b2.posts()) == 2 and any(e["event"] == "Hedging eingeschaltet" for e in log2)
    (verkauf,) = [p[2] for p in b2.posts() if p[2]["direction"] == "SELL"]
    assert "profitLevel" not in verkauf and verkauf["stopLevel"] == 20060.0


def test_gesperrter_markt_ohne_stop_und_ohne_siegel(tmp_path, monkeypatch):
    b = Broker()
    b.quelle("S1", epic="GBPUSD", level=1.30, stop=1.29, ziel=None)
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    assert b.posts() == [] and "gesperrt" in st["gesehen"]["S1"]["grund"]
    b2 = Broker()
    b2.quelle("S2", stop=None)
    st2, _, _ = lauf(b2, journal(tmp_path, scalp={"dealId": "S2"}))
    assert b2.posts() == [] and st2["gesehen"]["S2"]["grund"] == "Quelle ohne Stop"
    monkeypatch.setattr(bb, "vorab_ok", lambda *a, **k: False)
    b3 = Broker()
    b3.quelle("S3")
    st3, _, _ = lauf(b3, journal(tmp_path, scalp={"dealId": "S3"}))
    assert b3.posts() == [] and st3["gesehen"]["S3"]["grund"] == "Siegel fehlt"


def test_ohne_konto_oder_auf_dem_hauptkonto_nichts(tmp_path, monkeypatch):
    b = Broker()
    b.quelle("S1")
    for konto in ("", HAUPT):
        monkeypatch.setattr(bb, "KONTO", konto)
        st, log, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
        assert log[-1]["event"] == "kein Konto" and b.calls == []


def test_trockenlauf_sendet_nichts(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, log, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}), send=False)
    assert b.posts() == [] and st["kopien"] == {} and any(e["event"] == "würde kopieren" for e in log)


def test_schreibt_nur_eigene_dateien_und_nur_bei_aenderung(tmp_path):
    b = Broker()
    b.quelle("S1")
    st, log, fertig = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    jdir, karte = tmp_path / "buendel9", tmp_path / "buendel9.json"
    assert bb.schreiben(st, log, fertig, REGEL, jdir, karte)
    k = json.loads(karte.read_text(encoding="utf-8"))
    assert k["bot"] == "buendel9" and k["konto"] == "Vortag USDJPY" and len(k["offen"]) == 1
    assert k["zusammenfassung"]["trades"] == 0 and k["kontostand_gedacht_eur"] == 700.0
    assert k["zusammenfassung"]["summe_eur"] == 0.0 and k["zusammenfassung"]["pf_r"] is None   # Felder des Cockpits
    z = bb.bewertung([{"r": 1.0, "eur": 7.0}, {"r": -0.5, "eur": -3.5}])
    assert z["summe_eur"] == 3.5 and z["pf_r"] == z["gewinnfaktor"] == 2.0 and z["summe_r"] == 0.5
    st2 = {**st, "stand": "später"}
    assert not bb.schreiben(st2, [], [], REGEL, jdir, karte)
    with pytest.raises(RuntimeError):
        bb.schreiben(st, log, fertig, REGEL, tmp_path / "x", tmp_path / "konten.json")


def test_die_karte_im_journal_passt_zum_vergleich():
    """Die Karten im echten Journal. Bis zum ersten Lauf nach dem Merge nennt die von buendel9 noch die erste Regel,
    die des Gold-Bündels gibt es erst nach seinem ersten Lauf."""
    erlaubt = {"buendel9": ("VORAB_buendel9_bot.yaml", "VORAB_buendel9_ohne_gold.yaml"),
               "gold-buendel": ("VORAB_gold_buendel_bot.yaml",)}
    gelesen = 0
    for bid, dateien in erlaubt.items():
        pfad = bb.J / f"{bid}.json"
        if not pfad.exists():
            assert bid == bb.GOLD_ID
            continue
        karte = json.loads(pfad.read_text(encoding="utf-8"))
        assert karte["vorab"] in {f"suche/{d}" for d in dateien}
        regel = bb.lade_regel(bb.ROOT / karte["vorab"])
        assert karte["bot"] == bid == regel["bot_id"] and karte["konto"] == bb.KONTO_NAME
        assert karte["name"] == regel["name"] and karte["mitglieder"] == list(regel["mitglieder"])
        assert karte["start"] is None or pd.Timestamp(karte["start"]) >= pd.Timestamp("2026-11-20")
        assert karte["kapital_eur"] == 700
        gelesen += 1
    assert gelesen >= 1


# ---------- Zwei Bündel auf einem Konto (Kirons Wahl vom 26.11.2026 09:59 UTC) ----------

def _kopie(qd, deal, quelle, opened, epic="GOLD", richtung=-1, size=0.5, entry=4000.0, stop=4020.0, konto=HAUPT):
    return {"quelle": quelle, "quelle_deal": qd, "epic": epic, "richtung": richtung, "size": size, "stop": stop,
            "ziel": None, "margin_eur": 90.0, "risiko_eur": 7.0, "dealId": deal, "entry": entry, "stop_start": stop,
            "stop_quelle": stop, "ziel_quelle": None, "quelle_konto": konto, "lot": 1.0, "eur_rate": 1.08,
            "opened_utc": opened.strftime(bb.FMT)}


def gold_lauf(broker, tmp_path, state=None, now=JETZT, regel=GOLD, vorab=bb.VORAB_GOLD):
    return bb.run(broker, state or {}, now, jdir=tmp_path, konten_daten={"haupt": HAUPT}, regel=regel, vorab=vorab)


def test_die_neunerliste_teilt_sich_in_gold_und_den_rest():
    assert GOLD["bot_id"] == bb.GOLD_ID == "gold-buendel" and OHNE_GOLD["bot_id"] == bb.BOT_ID == "buendel9"
    gold, rest = set(GOLD["mitglieder"]), set(OHNE_GOLD["mitglieder"])
    assert gold == {"gold-cb", "gold-zonen", "gold-ausbruch4h"} and not gold & rest
    assert gold | rest == set(REGEL["mitglieder"])
    assert set(OHNE_GOLD["auslaufend"]) == gold and "auslaufend" not in GOLD
    for bot in REGEL["mitglieder"]:                   # dieselben Dateien wie in der ersten Regel
        neu = {**GOLD["mitglieder"], **OHNE_GOLD["mitglieder"]}[bot]
        assert neu == REGEL["mitglieder"][bot]
        if bot in gold:
            assert {k: v for k, v in OHNE_GOLD["auslaufend"][bot].items() if k != "grund"} == REGEL["mitglieder"][bot]
    for r in (GOLD, OHNE_GOLD):                       # Geld, Wächter und Frist wie in der ersten Regel
        assert r["konto_name"] == "Vortag USDJPY" and r["geld"] == REGEL["geld"]
        assert r["kopieren"]["frist_minuten"] == 30
        for k in ("margin_anteil", "frei_danach_eur", "bremse_rueckgang", "mitglied_raus"):
            assert r["waechter"][k] == REGEL["waechter"][k]
    assert bb.BUENDEL == ("buendel9", "gold-buendel")


def test_gold_buendel_kopiert_nur_gold_kauf_und_verkauf(tmp_path):
    """Kauf oder Verkauf kommt allein von der Quelle (Kirons Wunsch: "nicht nur short sondern shorts und longs")."""
    b = Broker()
    b.pos[HAUPT]["G1"] = _gold("G1", 1.0, JETZT - timedelta(minutes=5), richtung="BUY", level=4000.0, stop=3980.0,
                               ziel=4040.0)
    b.quelle("S1")                                     # ein Scalper-Trade, kein Mitglied des Gold-Bündels
    j = journal(tmp_path, scalp={"dealId": "S1"}, gold_cb={"dealId": "G1"})
    st, log, _ = gold_lauf(b, j)
    (post,) = b.posts()
    assert post[2]["epic"] == "GOLD" and post[2]["direction"] == "BUY" and post[2]["stopLevel"] == 3980.0
    assert set(st["kopien"]) == {"G1"} and "S1" not in st["gesehen"] and st["vorab"] == bb.VORAB_GOLD.name
    assert not any(e["event"] == "neue Regel" for e in log) and st.get("regeln") is None
    b.pos[QUELLE]["Z1"] = _gold("Z1", 1.0, JETZT + timedelta(minutes=10), richtung="SELL", level=4000.0, stop=4020.0)
    (tmp_path / "gold-zonen/state.json").write_text(json.dumps({"trade": {"dealId": "Z1"}}), encoding="utf-8")
    st2, _, _ = gold_lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert [p[2]["direction"] for p in b.posts()] == ["BUY", "SELL"] and set(st2["kopien"]) == {"G1", "Z1"}
    assert st2["kopien"]["Z1"]["quelle"] == "gold-zonen" and st2["kopien"]["Z1"]["richtung"] == -1


def test_jedes_buendel_fasst_die_kopien_des_anderen_nie_an(tmp_path):
    b = Broker()
    offen = JETZT - timedelta(minutes=50)
    # buendel9 hält K9 (eine Gold-Kopie aus der Zeit mit 9 Mitgliedern), das Gold-Bündel hat eine Kopie mit falscher
    # Deal-ID, die nach Markt, Richtung, Größe und Zeit genau auf K9 passen würde
    b.pos[BUENDEL]["K9"] = _gold("K9", 0.5, offen + timedelta(seconds=20), level=4000.0, stop=4020.0)
    (tmp_path / "buendel9").mkdir()
    (tmp_path / "buendel9" / "state.json").write_text(
        json.dumps({"kopien": {"G7": _kopie("G7", "K9", "gold-cb", offen)}}), encoding="utf-8")
    j = journal(tmp_path, gold_cb={"dealId": "G7"})
    b.pos[HAUPT]["G7"] = _gold("G7", 1.0, offen, level=4000.0, stop=4020.0)
    st0 = {"start": "2026-11-23T14:00:00", "kopien": {"G8": _kopie("G8", "O1", "gold-cb", offen)}, "gesehen": {},
           "summe_eur": 0.0, "summe_r": 0.0, "trades": 0, "hoechst": 700.0}
    st, log, fertig = gold_lauf(b, j, st0)
    assert not any(e["event"] == "Deal-ID berichtigt" for e in log) and fertig == []
    assert st["kopien"]["G8"]["dealId"] == "O1" and st["kopien"]["G8"].get("weg_seit")
    assert "K9" in b.pos[BUENDEL] and not any(c[:2] == ("DELETE", "K9") for c in b.calls)
    # G7 hat buendel9 schon kopiert: das Gold-Bündel kopiert ihn nicht ein zweites Mal
    b.pos[HAUPT]["G7"]["createdDateUTC"] = (JETZT - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S.000")
    st2, _, _ = gold_lauf(b, j, {"start": "2026-11-23T14:00:00"})
    assert b.posts() == [] and "anderen Bündel" in st2["gesehen"]["G7"]["grund"]
    # und umgekehrt: buendel9 schließt die Kopie des Gold-Bündels nie, auch wenn er seine eigene sucht
    (tmp_path / "gold-buendel").mkdir()
    (tmp_path / "gold-buendel" / "state.json").write_text(
        json.dumps({"kopien": {"G8": _kopie("G8", "K9", "gold-cb", offen)}}), encoding="utf-8")
    (tmp_path / "buendel9" / "state.json").unlink()
    st3, log3, _ = gold_lauf(b, j, {**st0, "kopien": {"G6": _kopie("G6", "O2", "gold-cb", offen)}}, regel=OHNE_GOLD,
                             vorab=bb.VORAB_OHNE_GOLD)
    assert not any(e["event"] == "Deal-ID berichtigt" for e in log3) and st3["kopien"]["G6"]["dealId"] == "O2"
    assert "K9" in b.pos[BUENDEL]


def test_ohne_hedging_zaehlen_die_maerkte_des_anderen_buendels(tmp_path):
    b = Broker(hedging=False)
    b.hedging_fehler = True
    (tmp_path / "buendel9").mkdir()
    (tmp_path / "buendel9" / "state.json").write_text(
        json.dumps({"kopien": {"G7": _kopie("G7", "K9", "gold-cb", JETZT - timedelta(hours=2))}}), encoding="utf-8")
    b.pos[HAUPT]["G1"] = _gold("G1", 1.0, JETZT - timedelta(minutes=5))
    st, _, _ = gold_lauf(b, journal(tmp_path, gold_cb={"dealId": "G1"}))
    assert b.posts() == [] and "eine Kopie je Markt" in st["gesehen"]["G1"]["grund"]


def test_buendel9_ohne_gold_kopiert_kein_gold_mehr_und_fuehrt_offene_gold_kopien_zu_ende(tmp_path):
    b = Broker()
    offen = JETZT - timedelta(hours=3)
    b.pos[BUENDEL]["K0"] = _gold("K0", 0.5, offen + timedelta(seconds=20), level=4000.0, stop=4020.0)
    b.kurs["GOLD"] = 3990.0                            # die alte Gold-Kopie (Verkauf bei 4000) liegt 10 Punkte vorn
    b.pos[HAUPT]["G1"] = _gold("G1", 1.0, JETZT - timedelta(minutes=5))   # ein neuer Trade von Gold-Bot C/B
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"}, gold_cb={"dealId": "G1"})   # G0 ist bei der Quelle zu
    st0 = {"start": "2026-11-20T18:03:32", "kopien": {"G0": _kopie("G0", "K0", "gold-cb", offen)}, "gesehen": {},
           "summe_eur": -9.62, "summe_r": -1.3349, "trades": 6, "hoechst": 700.0}
    st, log, fertig = gold_lauf(b, j, st0, regel=OHNE_GOLD, vorab=bb.VORAB_OHNE_GOLD)
    (t,) = fertig
    assert t["quelle"] == "gold-cb" and t["grund"] == "Quelle zu" and ("DELETE", "K0") in b.calls
    assert t["r"] == pytest.approx((4000.0 - 3991.2) / 20, abs=1e-4)
    # Kontostand und Zählung laufen weiter (VORAB_aufstieg_alle: alle Kopien seit dem Start zählen)
    assert st["trades"] == 7 and st["summe_eur"] == pytest.approx(-9.62 + t["eur"], abs=0.01)
    assert st["start"] == "2026-11-20T18:03:32" and st["hoechst"] == 700.0
    assert st["vorab"] == bb.VORAB_OHNE_GOLD.name and st["regel_seit"] == JETZT.strftime(bb.FMT)
    assert st["regeln"] == [{"vorab": bb.VORAB.name, "bis": JETZT.strftime(bb.FMT)}]
    assert [e for e in log if e["event"] == "neue Regel"] == [
        {"time": JETZT.strftime(bb.FMT), "event": "neue Regel", "alt": bb.VORAB.name, "neu": bb.VORAB_OHNE_GOLD.name}]
    # der neue Gold-Trade bekommt hier keine Kopie mehr, der Scalper-Trade schon
    assert "Gold-Bündel" in st["gesehen"]["G1"]["grund"] and set(st["kopien"]) == {"S1"}
    assert [p[2]["epic"] for p in b.posts()] == ["DE40"]
    st2, log2, _ = gold_lauf(b, j, st, now=JETZT + timedelta(minutes=15), regel=OHNE_GOLD, vorab=bb.VORAB_OHNE_GOLD)
    assert not any(e["event"] == "neue Regel" for e in log2) and st2["regeln"] == st["regeln"]


def test_karte_und_dateien_des_gold_buendels(tmp_path):
    b = Broker()
    b.pos[HAUPT]["G1"] = _gold("G1", 1.0, JETZT - timedelta(minutes=5))
    st, log, fertig = gold_lauf(b, journal(tmp_path, gold_cb={"dealId": "G1"}))
    jdir, karte = tmp_path / "gold-buendel", tmp_path / "gold-buendel.json"
    assert bb.schreiben(st, log, fertig, GOLD, jdir, karte, vorab=bb.VORAB_GOLD)
    k = json.loads(karte.read_text(encoding="utf-8"))
    assert k["bot"] == "gold-buendel" and k["name"] == GOLD["name"] and k["vorab"] == "suche/VORAB_gold_buendel_bot.yaml"
    assert k["mitglieder"] == ["gold-cb", "gold-zonen", "gold-ausbruch4h"] and k["auslaufend"] == []
    assert k["regel"] == " ".join(GOLD["text"].split()) and "Käufe" in k["backtest"] and len(k["offen"]) == 1
    assert k["start"] == JETZT.strftime(bb.FMT) and k["regel_seit"] is None
    assert json.loads((jdir / "state.json").read_text(encoding="utf-8"))["kopien"]["G1"]["quelle"] == "gold-cb"
    for fremd in (("buendel9", "x.json"), ("x", "buendel9.json"), ("x", "gold-state.json")):
        with pytest.raises(RuntimeError):
            bb.schreiben(st, log, fertig, GOLD, tmp_path / fremd[0], tmp_path / fremd[1], vorab=bb.VORAB_GOLD)
    with pytest.raises(RuntimeError):                  # und buendel9 schreibt nie in die Dateien des Gold-Bündels
        bb.schreiben(st, log, fertig, OHNE_GOLD, jdir, tmp_path / "y.json", vorab=bb.VORAB_OHNE_GOLD)


def test_main_nimmt_nur_die_regeln_der_laufenden_buendel(monkeypatch, capsys):
    from gold.bot.runner import CRED_KEYS
    for k in CRED_KEYS:
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(SystemExit):
        bb.main(["--regel", "suche/VORAB_buendel9_bot.yaml"])
    with pytest.raises(SystemExit):
        bb.main(["--regel", "suche/VORAB_aufstieg_alle.yaml"])
    with pytest.raises(SystemExit):                    # erlaubte Regel, aber eine verbotene dabei: nichts läuft
        bb.main(["--regel", "suche/VORAB_gold_buendel_bot.yaml", "--regel", "suche/VORAB_buendel9_bot.yaml"])
    with pytest.raises(SystemExit):                    # jeder Kopierer höchstens einmal je Lauf
        bb.main(["--regel", "suche/VORAB_gold_buendel_bot.yaml", "--regel", "suche/VORAB_gold_buendel_bot.yaml"])
    for regel in ("suche/VORAB_gold_buendel_bot.yaml", "suche/VORAB_buendel9_ohne_gold.yaml",
                  "suche/VORAB_v1_wachsend_bot.yaml", "suche/VORAB_v1_regelmaessig_bot.yaml", None):
        assert bb.main(["--regel", regel] if regel else []) == 0
    assert capsys.readouterr().out.count("Keine Capital.com-Zugangsdaten") == 5


class Sitzung:
    """Zählt Anmeldungen. Steht für CapitalClient in main."""
    angemeldet: list = []

    def __init__(self, *creds, environment):
        assert environment == "demo"
        self.account_id = HAUPT

    def login(self):
        Sitzung.angemeldet.append("login")

    def logout(self):
        Sitzung.angemeldet.append("logout")


def test_alle_kopierer_teilen_eine_anmeldung_und_ein_fehler_haelt_keinen_auf(monkeypatch, capsys):
    """Seit dem 26.11.2026 14:19 UTC: drei Anmeldungen kurz hintereinander rissen das Limit von Capital.com für /session."""
    from gold.bot import capital
    from gold.bot.runner import CRED_KEYS
    for k in CRED_KEYS:
        monkeypatch.setenv(k, "erfunden")
    Sitzung.angemeldet = []
    monkeypatch.setattr(capital, "CapitalClient", Sitzung)
    gelaufen, geschrieben = [], []

    def run(client, state, now, send_orders=True, regel=None, vorab=None, **kw):
        assert isinstance(client, Sitzung) and Sitzung.angemeldet == ["login"]
        gelaufen.append(Path(vorab).name)
        if Path(vorab) == bb.VORAB_GOLD:
            raise RuntimeError("Rate-Limit erreicht für /positions")
        return {"kopien": {}, "trades": 0}, [], []

    monkeypatch.setattr(bb, "run", run)
    monkeypatch.setattr(bb, "schreiben", lambda st, log, fertige, regel, **kw: geschrieben.append(regel["bot_id"]))
    alle = ["--regel", "suche/VORAB_buendel9_ohne_gold.yaml", "--regel", "suche/VORAB_gold_buendel_bot.yaml",
            "--regel", "suche/VORAB_v1_wachsend_bot.yaml"]
    assert bb.main(alle) == 1                          # einer gescheitert: der Schritt zählt als gescheitert
    assert Sitzung.angemeldet == ["login", "logout"]
    assert gelaufen == ["VORAB_buendel9_ohne_gold.yaml", "VORAB_gold_buendel_bot.yaml", "VORAB_v1_wachsend_bot.yaml"]
    assert geschrieben == ["buendel9", "v1-wachsend"]
    out = capsys.readouterr().out
    assert '"fehler": "RuntimeError: Rate-Limit erreicht für /positions"' in out and '"bot": "v1-wachsend"' in out
    Sitzung.angemeldet, gelaufen[:], geschrieben[:] = [], [], []
    assert bb.main(alle[:2] + alle[4:] + ["--dry-run"]) == 0
    assert Sitzung.angemeldet == ["login", "logout"] and geschrieben == []
    assert gelaufen == ["VORAB_buendel9_ohne_gold.yaml", "VORAB_v1_wachsend_bot.yaml"]


def test_die_kopierer_laufen_in_einem_schritt_des_15_minuten_laufs():
    import yaml
    steps = yaml.safe_load((bb.ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8"))
    steps = steps["jobs"]["run"]["steps"]
    pos = {s.get("id"): i for i, s in enumerate(steps) if s.get("id")}
    b = steps[pos["buendel"]]
    assert "gold_buendel" not in pos and "v1_wachsend" not in pos
    assert ("--regel suche/VORAB_buendel9_ohne_gold.yaml --regel suche/VORAB_gold_buendel_bot.yaml "
            "--regel suche/VORAB_v1_wachsend_bot.yaml --regel suche/VORAB_v1_regelmaessig_bot.yaml "
            "--regel suche/VORAB_verbund_bot.yaml --regel suche/VORAB_gold_karte_bot.yaml "
            "--regel suche/VORAB_wochenplan_bot.yaml --regel suche/VORAB_mit_nachricht_bot.yaml") in b["run"]
    assert b["run"].count("python -m suche.buendel_bot $REGELN") == 2 and "--dry-run" in b["run"]
    assert "tests/test_buendel_bot.py tests/test_verbund.py tests/test_gold_karte.py tests/test_wochenplan.py tests/test_mit_nachricht.py" in b["run"] and "touch .tests-ok/buendel" in b["run"]
    assert b["continue-on-error"] is True and "!cancelled()" in b["if"]
    assert pos["krypto4h"] < pos["buendel"] < pos["vergleich"]
    # nie die erste Regel von buendel9 mit 9 Mitgliedern
    assert "VORAB_buendel9_bot.yaml" not in b["run"]
    assert {x.name for x in bb.LAUFENDE_REGELN} == {"VORAB_buendel9_ohne_gold.yaml", "VORAB_gold_buendel_bot.yaml",
                                                    "VORAB_v1_wachsend_bot.yaml", "VORAB_v1_regelmaessig_bot.yaml",
                                                    "VORAB_verbund_bot.yaml", "VORAB_gold_karte_bot.yaml",
                                                    "VORAB_wochenplan_bot.yaml", "VORAB_mit_nachricht_bot.yaml"}


# ---------- V1 mit wachsendem Einsatz auf "Account 3" (Kirons Wahl vom 26.11.2026 13:36 UTC) ----------

V1 = bb.lade_regel(bb.VORAB_V1)


class BrokerV1(Broker):
    """Wie Broker, das Konto des Kopierers heißt aber "Account 3" (geteilt mit krypto-bollinger)."""

    def accounts(self):
        return [{**a, "accountName": "Account 3"} if a["accountId"] == BUENDEL else a for a in super().accounts()]


@pytest.fixture
def v1_konto(monkeypatch):
    monkeypatch.setattr(bb, "V1_KONTO", BUENDEL)


def v1_lauf(broker, tmp_path, state=None, now=JETZT, send=True):
    return bb.run(broker, state or {}, now, send_orders=send, jdir=tmp_path, konten_daten={"haupt": HAUPT}, regel=V1,
                  vorab=bb.VORAB_V1)


def test_v1_regel_kopiert_die_9_bots_mit_2_prozent_und_ohne_bremse():
    assert V1["bot_id"] == bb.V1_ID == "v1-wachsend" and V1["konto_name"] == bb.V1_KONTO_NAME == "Account 3"
    assert V1["mitglieder"] == REGEL["mitglieder"]          # dieselben 9 wie die erste Regel von buendel9
    assert V1["geld"] == {"kapital_eur": 1000, "risiko_anteil": 0.02, "risiko_eur": 20, "max_risiko_faktor": 2.0}
    w = V1["waechter"]
    assert w["margin_anteil"] == 1.0 and w["frei_danach_eur"] == 250 and w["bremse_rueckgang"] is None
    ohne_text = lambda m: {k: v for k, v in m.items() if k != "text"}           # noqa: E731
    assert ohne_text(w["mitglied_raus"]) == ohne_text(REGEL["waechter"]["mitglied_raus"])
    assert V1["kopieren"]["frist_minuten"] == 30
    assert V1["sperr_maerkte"] == ["BTCUSD", "ETHUSD"] and V1["buendel_auf_konto"] == ["v1-wachsend"]
    assert "auslaufend" not in V1 and bb.ALLE_KOPIERER == ("buendel9", "gold-buendel", "v1-wachsend", "verbund",
                                                                      "v1-regelmaessig", "gold-karte", "wochenplan", "mit-nachricht")


def test_v1_echtes_konto_ist_account_3_wie_krypto_bollinger_und_keins_der_mitglieder():
    """Mit dem echten journal/konten.json: "Account 3" teilen beide V1 nur mit dem Bollinger-Bot Krypto und dem Verbund-Bot."""
    from gold import ausbruch4h_bot, zonen_bot
    from gold.bot import konten
    from suche import krypto_bollinger_bot, mitnutzer, scalper_bot, welt4h_bot
    k = konten.load()
    echt = bb.v1_konto_id(k)
    assert echt and echt == str(krypto_bollinger_bot.KONTO) and not echt.endswith(bb.HAUPT_ENDUNG)
    assert echt != bb.konto_id(k)                             # nie das Konto der beiden Bündel
    mitglieder = {str(k["haupt"]), scalper_bot.KONTO, zonen_bot.KONTO, ausbruch4h_bot.KONTO, welt4h_bot.KONTO}
    mitglieder |= {str(k["zuordnung"][b]) for b in ("us500-ruecksetzer", "r5-ruecksetzer-us100", "r7-nasdaq-noise-long")
                   if b in k["zuordnung"]}                       # ein von der Prüfung abgelöster Bot hat kein Konto mehr
    assert echt not in mitglieder
    andere = {b for b, aid in k["zuordnung"].items() if str(aid) == echt}
    andere |= {b["bot"] for b in mitnutzer.bots() if b["konto"] == echt}
    assert andere == {"krypto-bollinger", "v1-wachsend", "v1-regelmaessig", "verbund", "gold-karte", "wochenplan", "mit-nachricht"}
    assert set(krypto_bollinger_bot.MAERKTE.values()) == set(V1["sperr_maerkte"])   # jeder Markt des Nachbarn gesperrt


def test_v1_einsatz_waechst_mit_dem_gedachten_kontostand(tmp_path, v1_konto):
    b = BrokerV1()
    b.quelle("S1")
    st, log, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (post,) = b.posts()
    assert post[2]["size"] == 0.39                           # 2 % von 1.000 € = 20 € / 51,2 Punkte = 0,39
    assert st["kopien"]["S1"]["risiko_eur"] == pytest.approx(0.39 * 51.2, abs=0.01)
    for summe, size in ((500.0, 0.58), (-500.0, 0.19)):     # 1.500 €: 30 €, 500 €: 10 €
        b2 = BrokerV1()
        b2.quelle("S2")
        st2, _, _ = v1_lauf(b2, journal(tmp_path, scalp={"dealId": "S2"}), {"summe_eur": summe})
        assert [p[2]["size"] for p in b2.posts()] == [size]
    lv = bb.Lauf(BrokerV1(), {"summe_eur": 250.0}, JETZT, V1, True, siegel=True)
    assert lv.risiko_jetzt() == 25.0 and lv.bremse is None and lv.konto == BUENDEL
    assert lv.sperr == ("BTCUSD", "ETHUSD") and lv.nachbarn == ("v1-wachsend",)
    lb = bb.Lauf(Broker(), {"summe_eur": 250.0}, JETZT, GOLD, True, siegel=True)
    assert lb.risiko_jetzt() == 7.0 and lb.bremse == 0.3 and lb.sperr == ("GBPUSD",)


def test_v1_ohne_bremse_auch_weit_unter_dem_hoechststand(tmp_path, v1_konto):
    b = BrokerV1()
    b.quelle("S1")
    st0 = {"start": "2026-11-26T15:00:00", "summe_eur": -440.0, "hoechst": 1500.0, "trades": 20}
    st, _, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}), st0)
    assert [p[2]["size"] for p in b.posts()] == [0.21]       # 2 % von 560 € = 11,20 €
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.kurs["DE40"] = 19950.0
    st2, log, fertig = v1_lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    assert len(fertig) == 1 and fertig[0]["eur"] < 0 and st2["trades"] == 21
    assert not st2.get("gebremst") and not any(e["event"] == "Bremse" for e in log)
    assert bb.status(st2, 1000).startswith("0 Kopien offen, gedachter Kontostand 5")
    b.kurs["DE40"] = 20000.0
    b.quelle("S9")
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": {"dealId": "S9"}}), encoding="utf-8")
    st3, _, _ = v1_lauf(b, tmp_path, st2, now=JETZT + timedelta(minutes=20))
    assert [p[2]["size"] for p in b.posts()] == [0.21, 0.21] and "S9" in st3["kopien"]   # 2 % von 549 € = 10,99 €


def test_v1_kopiert_nichts_wenn_das_gedachte_konto_leer_ist(tmp_path, v1_konto):
    b = BrokerV1()
    b.quelle("S1")
    st, _, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}), {"summe_eur": -1000.0})
    assert b.posts() == [] and st["gesehen"]["S1"]["grund"].startswith("Konto leer")


def test_v1_grenze_des_brokers_100_prozent_und_250_euro_frei(tmp_path, v1_konto):
    b = BrokerV1(margin=100.0)                       # Margin = ganzer Positionswert: 0,39 x 20.001 € = 7.800 €
    b.quelle("S1")
    st, _, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    assert b.posts() == [] and "über 100 % von 1000 €" in st["gesehen"]["S1"]["grund"]
    b2 = BrokerV1(frei=600.0)                        # 390 € Margin, danach blieben nur 210 € für den Bollinger-Bot
    b2.quelle("S2")
    st2, _, _ = v1_lauf(b2, journal(tmp_path, scalp={"dealId": "S2"}))
    assert b2.posts() == [] and "blieben nur 210 €" in st2["gesehen"]["S2"]["grund"]


def test_v1_nie_bitcoin_oder_ether_des_bollinger_bots(tmp_path, v1_konto):
    for epic in ("BTCUSD", "ETHUSD"):
        b = BrokerV1()
        b.quelle("S1", epic=epic, level=3000.0, stop=2900.0, ziel=None)
        st, _, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
        assert b.posts() == [] and "gesperrt" in st["gesehen"]["S1"]["grund"]
    # beim Wiederfinden einer Kopie nach Markt, Richtung, Größe und Zeit nie eine Position des Bollinger-Bots
    offen = JETZT - timedelta(minutes=30)
    k = _kopie("Q1", "O1", "scalp-de40", offen, epic="BTCUSD", richtung=1, size=0.01)
    eigene = {"B1": {"market": {"epic": "BTCUSD"},
                     "position": _gold("B1", 0.01, offen + timedelta(seconds=20), richtung="BUY", epic="BTCUSD")}}
    assert bb.passende_position(k, eigene, set(), ("BTCUSD", "ETHUSD")) is None
    assert bb.passende_position(k, eigene, set(), ("GBPUSD",)) == "B1"     # nur die Sperre hält ihn ab


def test_v1_und_die_buendel_halten_sich_nicht_fuer_fremd(tmp_path, v1_konto):
    """Die Bündel kopieren auf "Vortag USDJPY", V1 auf "Account 3": Derselbe Trade bekommt auf jedem Konto eine Kopie."""
    offen = JETZT - timedelta(minutes=5)
    for b_id in ("buendel9", "v1-wachsend"):
        (tmp_path / b_id).mkdir(exist_ok=True)
        (tmp_path / b_id / "state.json").write_text(
            json.dumps({"kopien": {"S1": _kopie("S1", "K7", "scalp-de40", offen, epic="DE40", richtung=1, size=0.13,
                                               entry=20001.2, stop=19950.0, konto=QUELLE)}}), encoding="utf-8")
    b = BrokerV1()
    b.quelle("S1")
    st, _, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}), {"start": "2026-11-26T15:00:00"})
    assert len(b.posts()) == 1 and "S1" in st["kopien"]
    (tmp_path / "v1-wachsend" / "state.json").write_text(
        json.dumps({"kopien": {"S2": _kopie("S2", "K8", "scalp-de40", offen, epic="DE40", richtung=1, size=0.39,
                                           entry=20001.2, stop=19950.0, konto=QUELLE)}}), encoding="utf-8")
    (tmp_path / "buendel9" / "state.json").unlink()
    b2 = Broker()
    b2.quelle("S2")
    st2, _, _ = lauf(b2, journal(tmp_path, scalp={"dealId": "S2"}))
    assert len(b2.posts()) == 1 and "S2" in st2["kopien"]


def test_v1_nur_auf_account_3(tmp_path, monkeypatch, v1_konto):
    b = Broker()                                     # das Konto heißt beim Broker "Vortag USDJPY"
    b.quelle("S1")
    st, log, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    assert log[-1] == {"time": JETZT.strftime(bb.FMT), "event": "kein Konto", "konto": "Account 3"}
    assert b.posts() == [] and not [c for c in b.calls if c[0] == "konto"]
    for konto in ("", HAUPT):
        monkeypatch.setattr(bb, "V1_KONTO", konto)
        b2 = BrokerV1()
        b2.quelle("S1")
        st2, log2, _ = v1_lauf(b2, journal(tmp_path, scalp={"dealId": "S1"}))
        assert log2[-1]["event"] == "kein Konto" and b2.calls == []
    assert bb.konto_fuer("Account 3") == bb.V1_KONTO and bb.konto_fuer("Vortag USDJPY") == bb.KONTO
    assert bb.konto_fuer("Account 5") == ""


def test_karte_und_dateien_von_v1(tmp_path, v1_konto):
    b = BrokerV1()
    b.quelle("S1")
    st, log, fertig = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    jdir, karte = tmp_path / "v1-wachsend", tmp_path / "v1-wachsend.json"
    assert bb.schreiben(st, log, fertig, V1, jdir, karte, vorab=bb.VORAB_V1)
    k = json.loads(karte.read_text(encoding="utf-8"))
    assert k["bot"] == "v1-wachsend" and k["konto"] == "Account 3" and k["vorab"] == "suche/VORAB_v1_wachsend_bot.yaml"
    assert k["kapital_eur"] == 1000 and k["kontostand_gedacht_eur"] == 1000.0 and k["risiko_naechste_kopie_eur"] == 20.0
    assert k["mitglieder"] == list(REGEL["mitglieder"]) and len(k["offen"]) == 1
    assert bb._risiko_naechste({"summe_eur": 500.0}, V1) == 30.0 and bb._risiko_naechste({"summe_eur": 500.0}, GOLD) == 7.0
    for fremd in (("buendel9", "x.json"), ("x", "gold-buendel.json"), ("x", "vergleich.json")):
        with pytest.raises(RuntimeError):
            bb.schreiben(st, log, fertig, V1, tmp_path / fremd[0], tmp_path / fremd[1], vorab=bb.VORAB_V1)
    for r, v in ((GOLD, bb.VORAB_GOLD), (OHNE_GOLD, bb.VORAB_OHNE_GOLD)):   # kein Bündel schreibt in die Dateien von V1
        with pytest.raises(RuntimeError):
            bb.schreiben(st, log, fertig, r, jdir, tmp_path / "y.json", vorab=v)
        with pytest.raises(RuntimeError):
            bb.schreiben(st, log, fertig, r, tmp_path / "y", karte, vorab=v)


def test_startkarte_von_v1_im_journal():
    """Die Karte im echten Journal: bis zum ersten Lauf nach dem Merge die Startkarte, danach die des Bots."""
    karte = json.loads((bb.J / "v1-wachsend.json").read_text(encoding="utf-8"))
    assert karte["bot"] == bb.V1_ID and karte["konto"] == bb.V1_KONTO_NAME == "Account 3"
    assert karte["vorab"] == "suche/VORAB_v1_wachsend_bot.yaml" and karte["name"] == V1["name"]
    assert karte["kapital_eur"] == 1000 and karte["mitglieder"] == list(V1["mitglieder"])
    assert karte["start"] is None or pd.Timestamp(karte["start"]) >= pd.Timestamp("2026-11-26")


# ---------- V1 nur mit regelmäßigen Bots auf "Account 3" (Kirons Wort vom 25.12.2026 07:28 UTC) ----------

V1R = bb.lade_regel(bb.VORAB_V1_REGEL)


def v1r_lauf(broker, tmp_path, gold=None, state=None, now=JETZT):
    """Ein Lauf mit einem Trade des Gold 4-Std.-Ausbruchs in seiner Datei (oder keinem)."""
    for m in V1R["mitglieder"].values():
        p = tmp_path / m["datei"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"trade": None, "maerkte": {}}), encoding="utf-8")
    (tmp_path / "gold-ausbruch4h/state.json").write_text(json.dumps({"trade": gold}), encoding="utf-8")
    return bb.run(broker, state or {}, now, send_orders=True, jdir=tmp_path, konten_daten={"haupt": HAUPT}, regel=V1R,
                  vorab=bb.VORAB_V1_REGEL)


def test_v1_regelmaessig_ist_v1_mit_drei_bots_und_ist_versiegelt():
    from suche.runde1 import journal_lines, last_value, sha256_text
    assert last_value(journal_lines(), bb.KEY_V1_REGEL) == sha256_text(bb.VORAB_V1_REGEL.read_text(encoding="utf-8"))
    assert V1R["bot_id"] == bb.V1_REGEL_ID == "v1-regelmaessig" and V1R["konto_name"] == bb.V1_KONTO_NAME == "Account 3"
    assert set(V1R["mitglieder"]) == {"gold-ausbruch4h", "modell-indizes", "vix-sprung"}
    assert V1R["mitglieder"]["gold-ausbruch4h"] == V1["mitglieder"]["gold-ausbruch4h"]
    ohne_text = lambda m: {k: v for k, v in m.items() if k not in ("text", "nachbar", "nie", "hedging", "hebel_hinweis")}   # noqa: E731
    ohne_raus = lambda w: {k: v for k, v in ohne_text(w).items() if k != "mitglied_raus"}                                 # noqa: E731
    assert V1R["geld"] == V1["geld"] and V1R["sperr_maerkte"] == V1["sperr_maerkte"]
    assert ohne_raus(V1R["waechter"]) == ohne_raus(V1["waechter"])
    assert ohne_text(V1R["waechter"]["mitglied_raus"]) == ohne_text(V1["waechter"]["mitglied_raus"])
    assert V1R["kopieren"]["frist_minuten"] == V1["kopieren"]["frist_minuten"] == 30
    assert V1R["buendel_auf_konto"] == ["v1-regelmaessig"]                      # was der Verbund-Bot kopiert, kopiert er trotzdem
    assert "KEIN versiegelter Test bestanden" in bb.VORAB_V1_REGEL.read_text(encoding="utf-8")
    from suche import vergleich as vg
    regel = vg.regel_nacht()
    assert {k: V1R["nachtgebuehr"][k] for k in ("saetze_pct_jahr", "metall", "krypto", "ohne_epic")} == {
        k: regel[k] for k in ("saetze_pct_jahr", "metall", "krypto", "ohne_epic")}


def test_jedes_mitglied_von_v1_regelmaessig_schreibt_seine_datei_so_wie_die_regel_sie_liest():
    """Mit dem echten Journal: Das Feld gibt es in der Datei des Bots, und sein Konto steht im Code."""
    from suche import modell_indizes_bot, vix_sprung_bot
    from gold import ausbruch4h_bot
    code = {"gold-ausbruch4h": ausbruch4h_bot, "modell-indizes": modell_indizes_bot, "vix-sprung": vix_sprung_bot}
    for bot, m in V1R["mitglieder"].items():
        assert code[bot].BOT_ID == bot and m["konto"] == code[bot].__name__ and code[bot].KONTO
        st = json.loads((bb.J / m["datei"]).read_text(encoding="utf-8"))
        assert ("trade" in st) if m["feld"] == "trade" else all("trade" in x for x in st["maerkte"].values()) and st["maerkte"], bot


def test_v1_regelmaessig_bucht_die_gebuehr_ueber_nacht_selbst(tmp_path, v1_konto):
    b = BrokerV1()
    b.quelle("G1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, _, _ = v1r_lauf(b, tmp_path, {"dealId": "G1"})
    (post,) = b.posts()
    assert post[2]["epic"] == "GOLD" and post[2]["stopLevel"] == 3960.0 and post[2]["size"] == 0.53      # 20 € * 1,08 / 40,3
    b.kurs["GOLD"] = 4040.6                                                     # genau 1 R besser als der Einstieg
    st, _, (t,) = v1r_lauf(b, tmp_path, None, st, now=JETZT + timedelta(days=2))
    g = 0.065 / 365 * 2 * 4000.3 / 40.3                                         # 6,5 % im Jahr auf den Wert, zwei Nächte
    assert t["r_roh"] == pytest.approx(1.0, abs=0.001) and t["gebuehr_r"] == pytest.approx(g, abs=1e-4)
    assert t["r"] == pytest.approx(1 - g, abs=0.001) and t["eur"] == pytest.approx(0.53 * 40.3 / 1.08 * (1 - g), abs=0.02)
    assert st["summe_r"] == pytest.approx(t["r"], abs=1e-3) and st["summe_eur"] == pytest.approx(t["eur"], abs=0.01)
    from suche import vergleich as vg
    assert vg.nachtgebuehr(t, vg.regel_nacht()) == 0.0                          # der Vergleich zieht sie nie noch einmal ab


def test_die_anderen_kopierer_buchen_wie_bisher(tmp_path, v1_konto):
    b = BrokerV1()
    b.quelle("S1")
    st, _, _ = v1_lauf(b, journal(tmp_path, scalp={"dealId": "S1"}))
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    _, _, (t,) = v1_lauf(b, tmp_path, st, now=JETZT + timedelta(days=2))
    assert "gebuehr_r" not in t and "r_roh" not in t


def test_startkarte_von_v1_regelmaessig_im_journal():
    """Die Karte liegt vor dem ersten Lauf da, sonst fehlt der Bot im Vergleich."""
    karte = json.loads((bb.J / "v1-regelmaessig.json").read_text(encoding="utf-8"))
    assert karte["bot"] == "v1-regelmaessig" and karte["vorab"] == "suche/VORAB_v1_regelmaessig_bot.yaml" and karte["vorab_ok"]
    assert karte["mitglieder"] == list(V1R["mitglieder"]) and karte["konto"] == "Account 3"
    assert karte["start"] is None or pd.Timestamp(karte["start"]) >= pd.Timestamp("2026-12-25")


def test_v1_wachsend_ruht_und_v1_regelmaessig_nicht():
    """Mit der echten Liste: Kiron will V1 nur noch mit regelmäßigen Bots, und das Bündel ohne Gold bleibt pausiert."""
    from suche import standby
    ruht = standby.liste()
    assert {"v1-wachsend", "buendel9"} <= set(ruht) and "v1-regelmaessig" not in ruht
    assert all("25.12.2026" in ruht[b]["grund"] for b in ("v1-wachsend", "buendel9"))


# ---------- Kontonummern nur mit der Endung (große Prüfung vom 23.12.2026, das Repo ist öffentlich) ----------

KONTEN = {"zuordnung": {"us500-ruecksetzer": QUELLE, "x": BUENDEL}, "haupt": HAUPT, "frei": ["9000004444"]}


def _us500(tmp_path, konto_id, deal="U1"):
    j = journal(tmp_path)
    (j / "us500-bot/state.json").write_text(json.dumps({"open": {"dealId": deal} if deal else None, "konto_id": konto_id}),
                                            encoding="utf-8")
    return j


def test_konto_des_mitglieds_kommt_aus_der_endung(tmp_path):
    def lies(konto_id, konten_daten=KONTEN, deal="U1"):
        deals, gelesen, fehler = bb.quell_deals(REGEL, _us500(tmp_path, konto_id, deal), konten_daten)
        return [d["konto"] for d in deals], "us500-ruecksetzer" in gelesen, fehler
    assert lies("…1111") == lies(QUELLE) == ([QUELLE], True, [])                # neue und alte Datei
    # Während sein Trade noch läuft, löst die Prüfung den Bot ab: Die Zuordnung zeigt woandershin oder ist weg, das Konto
    # liegt unter frei oder bei seinem Nachfolger. Es zählt die Endung in seiner Datei.
    assert lies("…1111", {**KONTEN, "zuordnung": {"us500-ruecksetzer": BUENDEL, "neuer-bot": QUELLE}})[0] == [QUELLE]
    assert lies("…4444", {**KONTEN, "zuordnung": {}})[0] == ["9000004444"] and lies("…3150")[0] == [HAUPT]
    kein = ([], False, ["us500-ruecksetzer: kein Konto"])                      # nicht gelesen: keine Kopie wird geschlossen
    assert lies("…7777") == kein and lies("…") == kein and lies("") == kein and lies(None) == kein
    assert lies("…1111", {**KONTEN, "frei": ["8000001111"]}) == kein            # zwei Konten mit derselben Endung
    assert lies("…7777", deal=None) == ([], True, [])                          # ohne offenen Trade braucht es kein Konto


@pytest.mark.parametrize("in_datei,in_kopie", [("…1111", QUELLE), (QUELLE, "…1111"), ("…1111", "…1111"), (QUELLE, QUELLE)])
def test_alte_und_neue_dateien_gelten_nebeneinander(tmp_path, in_datei, in_kopie):
    """Im ersten Lauf nach der Umstellung ist die Datei des Rücksetzers noch lang und die Kopie schon kurz oder umgekehrt."""
    def ein_lauf(b, kopie):
        return bb.run(b, {"kopien": {"U1": kopie}}, JETZT, jdir=_us500(tmp_path, in_datei), konten_daten=KONTEN, regel=REGEL)

    def broker(quelle_offen):
        b = Broker()
        b.pos[BUENDEL]["K1"] = {"dealId": "K1", "epic": "DE40", "direction": "BUY", "level": 20001.2, "size": 0.13,
                                "stopLevel": 19950.0, "profitLevel": 20500.0}
        if quelle_offen:
            b.quelle("U1")
        return b

    kopie = {**_kopie("U1", "K1", "us500-ruecksetzer", JETZT - timedelta(minutes=30), epic="DE40", richtung=1, size=0.13,
                      entry=20001.2, stop=19950.0, konto=in_kopie), "ziel": 20500.0, "ziel_quelle": 20500.0}
    b = broker(True)
    st, _, fertig = ein_lauf(b, dict(kopie))
    assert fertig == [] and st["kopien"]["U1"]["quelle_konto"] == "…1111" and not [c for c in b.calls if c[0] == "DELETE"]
    b = broker(False)                                                          # beim Broker ist die Quelle schon zu
    st, _, fertig = ein_lauf(b, dict(kopie))
    assert ("DELETE", "K1") in b.calls and fertig[0]["grund"] == "Quelle beim Broker zu"


def test_kopie_ohne_eindeutiges_quellkonto_bleibt_offen(tmp_path):
    for kennung, mehr in (("…7777", []), (None, []), ("…1111", ["8000001111"])):
        b = Broker()
        b.pos[BUENDEL]["K1"] = {"dealId": "K1", "epic": "DE40", "direction": "BUY", "level": 20001.2, "size": 0.13,
                                "stopLevel": 19950.0, "profitLevel": 20500.0}
        echt = b.accounts
        b.accounts = lambda: echt() + [{"accountId": a, "accountName": "Account 9", "currency": "EUR"} for a in mehr]
        kopie = {**_kopie("U1", "K1", "us500-ruecksetzer", JETZT - timedelta(minutes=30), epic="DE40", richtung=1,
                          size=0.13, entry=20001.2, stop=19950.0, konto=kennung)}
        st, _, fertig = bb.run(b, {"kopien": {"U1": kopie}}, JETZT, jdir=_us500(tmp_path, QUELLE), konten_daten=KONTEN,
                               regel=REGEL)
        assert fertig == [] and "U1" in st["kopien"] and not [c for c in b.calls if c[0] == "DELETE"], kennung


def test_eine_neue_kopie_nennt_nur_die_endung(tmp_path):
    b = Broker()
    b.quelle("U1")
    st, _, _ = bb.run(b, {}, JETZT, jdir=_us500(tmp_path, "…1111"), konten_daten=KONTEN, regel=REGEL)
    assert st["kopien"]["U1"]["quelle_konto"] == "…1111" and QUELLE not in json.dumps(st)
    assert ("konto", QUELLE) in b.calls                                        # beim Broker zählt weiter die volle Nummer


# ---- Störungen: Was beim Broker geschah, steht danach im Buch, und kein Trade wird zweimal kopiert ----

def _zu(minuten, level, quelle="USER"):
    return [{"dateUTC": (JETZT + timedelta(minutes=minuten)).strftime("%Y-%m-%dT%H:%M:%S"), "source": quelle, "type": "POSITION",
             "status": "ACCEPTED", "details": {"level": level, "actions": [{"actionType": "POSITION_CLOSED"}]}}]


def test_ging_der_stand_verloren_wird_die_position_uebernommen_und_nicht_noch_einmal_kopiert(tmp_path):
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    alt, _, _ = lauf(b, j)                           # dieser Stand kommt nie ins Journal
    b.uhr = spaeter = JETZT + timedelta(minutes=15)
    st, log, _ = lauf(b, j, now=spaeter)
    assert len(b.posts()) == 1 and set(st["kopien"]) == {"S1"}
    for feld in ("dealId", "size", "entry", "stop", "stop_start", "richtung", "epic", "risiko_eur", "margin_eur"):
        assert st["kopien"]["S1"][feld] == alt["kopien"]["S1"][feld], feld
    assert [x["event"] for x in log if "ohne Buch" in x["event"]] == ["Position ohne Buch übernommen"]


def test_zwei_positionen_ohne_buch_dann_weder_uebernehmen_noch_kopieren(tmp_path):
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    lauf(b, j)
    b.pos[BUENDEL]["K9"] = {**b.pos[BUENDEL]["K1"], "dealId": "K9"}
    st, _, _ = lauf(b, j, now=JETZT + timedelta(minutes=15))
    assert len(b.posts()) == 1 and not st["kopien"] and "nachsehen" in st["gesehen"]["S1"]["grund"]


def test_nie_eine_position_mit_anderem_stop_oder_eines_anderen_kopierers_uebernehmen(tmp_path):
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    lauf(b, j)
    b.pos[BUENDEL]["K1"]["stopLevel"] = 19940.0      # gehört nicht zu S1
    st, _, _ = lauf(b, j, now=JETZT + timedelta(minutes=15))
    assert st["kopien"]["S1"]["dealId"] == "K2"
    (tmp_path / "gold-buendel").mkdir()
    (tmp_path / "gold-buendel/state.json").write_text(json.dumps({"kopien": {"X": {**st["kopien"]["S1"]}}}), encoding="utf-8")
    st2, log, _ = lauf(b, j, now=JETZT + timedelta(minutes=20))
    assert not [x for x in log if "übernommen" in x["event"]]


def test_faellt_die_bestaetigung_aus_fuehrt_der_naechste_lauf_die_position(tmp_path):
    b = Broker()
    b.quelle("S1")
    j, echt = journal(tmp_path, scalp={"dealId": "S1"}), b.confirm

    def kaputt(ref):
        raise RuntimeError("502 Bad Gateway")
    b.confirm = kaputt
    st, _, _ = lauf(b, j)
    assert not st["kopien"] and "Order fehlgeschlagen" in st["gesehen"]["S1"]["grund"]
    b.confirm = echt
    st, _, _ = lauf(b, j, st, now=JETZT + timedelta(minutes=15))
    assert set(st["kopien"]) == {"S1"} and "S1" not in st["gesehen"] and len(b.posts()) == 1
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    st, _, fertig = lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=30))
    assert not b.pos[BUENDEL] and fertig[0]["grund"] == "Quelle zu"


def test_order_ohne_antwort_und_die_quelle_schliesst_vor_dem_naechsten_lauf(tmp_path):
    """Dann gibt es keinen offenen Trade mehr, zu dem die Position passt. Der Bot erkennt sie an seinem eigenen Versuch und schließt sie."""
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    b.confirm = lambda ref: (_ for _ in ()).throw(RuntimeError("502 Bad Gateway"))
    st, _, _ = lauf(b, j)
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    st, log, fertig = lauf(b, j, st, now=JETZT + timedelta(minutes=15))
    assert not b.pos[BUENDEL] and [t["grund"] for t in fertig] == ["Quelle zu"] and not st["versuche"]
    assert [e["event"] for e in log] == ["Order ohne Antwort liegt beim Broker", "Kopie zu"]


def test_ist_die_kopie_zu_bekommt_derselbe_trade_keine_zweite(tmp_path):
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    st, _, _ = lauf(b, j)
    del b.pos[BUENDEL]["K1"]                         # von Hand geschlossen, die Quelle läuft weiter
    b.acts["K1"] = _zu(10, 19990.0)
    for minuten in (15, 20):
        st, _, _ = lauf(b, j, st, now=JETZT + timedelta(minutes=minuten))
    assert len(b.posts()) == 1 and not st["kopien"] and st["trades"] == 1


def test_bricht_ein_lauf_ab_bleibt_ein_fertiger_schluss_im_buch(tmp_path):
    """Kopie S1 ist schon geschlossen, dann ist der Kurs für das Nachziehen der Gold-Kopie nicht lesbar."""
    b = Broker()
    b.quelle("S1")
    b.pos[HAUPT]["G1"] = {"dealId": "G1", "epic": "GOLD", "direction": "BUY", "level": 4000.0, "size": 1, "stopLevel": 3980.0,
                          "profitLevel": None, "createdDateUTC": (JETZT - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S.000")}
    st, _, _ = lauf(b, journal(tmp_path, scalp={"dealId": "S1"}, gold_cb={"dealId": "G1"}))
    st["kopien"] = {k: st["kopien"][k] for k in ("S1", "G1")}
    (tmp_path / "scalp-de40/state.json").write_text(json.dumps({"offen": None}), encoding="utf-8")
    b.pos[HAUPT]["G1"]["stopLevel"] = 3995.0
    echt = b.market
    b.market = lambda epic: {}["500"] if epic == "GOLD" else echt(epic)
    with pytest.raises(bb.Abgebrochen) as err:
        lauf(b, tmp_path, st, now=JETZT + timedelta(minutes=15))
    st2, log, fertig = err.value.ergebnis
    assert [t["grund"] for t in fertig] == ["Quelle zu"] and set(st2["kopien"]) == {"G1"} and st2["trades"] == 1
    assert log[-1]["event"] == "Lauf abgebrochen"


def test_ein_abgebrochener_lauf_schreibt_sein_buch_und_gilt_als_gescheitert(tmp_path, monkeypatch):
    b = Broker()
    lauf_ = bb.Lauf(b, {}, JETZT, REGEL)
    lauf_.st["kopien"]["S1"] = {"dealId": "K1", "quelle": "scalp-de40"}

    def run(*a, **k):
        raise bb.Abgebrochen(lauf_, RuntimeError("500"))
    monkeypatch.setattr(bb, "run", run)
    monkeypatch.setattr(bb, "J", tmp_path)
    with pytest.raises(bb.Abgebrochen):
        bb.ein_kopierer(b, bb.VORAB_OHNE_GOLD, now=JETZT)
    assert set(json.loads((tmp_path / "buendel9/state.json").read_text(encoding="utf-8"))["kopien"]) == {"S1"}


def test_eine_einzelne_leere_antwort_des_quellkontos_schliesst_keine_kopie(tmp_path, monkeypatch):
    b = Broker()
    b.quelle("S1")
    j = journal(tmp_path, scalp={"dealId": "S1"})
    st, _, _ = lauf(b, j)
    echt, leer = b.positions, [1]
    monkeypatch.setattr(bb.time, "sleep", lambda s: None)
    b.positions = lambda: [] if b.account_id == QUELLE and leer and leer.pop() else echt()
    st, _, fertig = lauf(b, j, st, now=JETZT + timedelta(minutes=15))
    assert not fertig and set(st["kopien"]) == {"S1"}


def test_zwei_stuecke_mit_demselben_stop_werden_am_ziel_unterschieden(tmp_path):
    """Die Groß-Box hält einen Trade in zwei Stücken mit demselben Stop, eins mit Ziel und eins ohne."""
    b = Broker()
    b.quelle("S1", ziel=20050.0)
    b.quelle("W1", ziel=None)
    j = journal(tmp_path, scalp={"dealId": "S1"}, welt={"dealId": "W1"})
    alt, _, _ = lauf(b, j)
    assert len(b.posts()) == 2
    st, _, _ = lauf(b, j, now=JETZT + timedelta(minutes=15))
    assert len(b.posts()) == 2 and {q: k["dealId"] for q, k in st["kopien"].items()} == {q: k["dealId"] for q, k in alt["kopien"].items()}


# ---- Mehrere Programme auf einem Konto (Gegenprobe vom 01.01.2027) ----

def _lauf_von(b, ort, vorab, minuten, schreibe=True):
    """Ein Lauf des Kopierers dieser Regeldatei, der danach sein Buch schreibt wie im 15-Minuten-Lauf."""
    regel = bb.lade_regel(vorab)
    b.uhr = JETZT + timedelta(minutes=minuten)
    konten = type(b).accounts
    b.accounts = lambda: [{**a, "accountName": regel["konto_name"]} if a["accountId"] == BUENDEL else a for a in konten(b)]
    p = ort / bb.bot_id(regel) / "state.json"
    st, log, fertig = bb.run(b, json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}, b.uhr, jdir=ort,
                             konten_daten={"haupt": HAUPT}, regel=regel, vorab=vorab)
    if schreibe:
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(st), encoding="utf-8")
    return st, log, fertig


def _gold_cb(b, ort, deal="G1"):
    b.pos[HAUPT]["G1"] = {"dealId": "G1", "epic": "GOLD", "direction": "BUY", "level": 4000.0, "size": 1, "stopLevel": 3980.0, "profitLevel": 4040.0,
                          "createdDateUTC": (JETZT - timedelta(minutes=4)).strftime("%Y-%m-%dT%H:%M:%S.120")}
    (ort / "gold-state.json").write_text(json.dumps({"open_trade": {"dealId": deal} if deal else None}), encoding="utf-8")


def test_ein_ruhendes_buendel_fasst_die_position_des_bot_kontos_nie_an(tmp_path, monkeypatch):
    """Auf "Vortag USDJPY" kopiert ab dem 04.01.2027 ein anderes Programm dieselben Quellen mit demselben Stop und Ziel."""
    monkeypatch.setattr(bb.standby_liste, "grund", lambda b: "ruht" if b in ("buendel9", "gold-buendel") else None)
    b = Broker()
    _gold_cb(b, tmp_path)
    b.pos[BUENDEL]["ECHT"] = {**b.pos[HAUPT]["G1"], "dealId": "ECHT", "level": 4000.4, "size": 0.03,
                              "createdDateUTC": (JETZT - timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%S.500")}
    st, _, _ = _lauf_von(b, tmp_path, bb.VORAB_GOLD, 0)
    b.pos[HAUPT]["G1"]["stopLevel"] = 3995.0
    _lauf_von(b, tmp_path, bb.VORAB_GOLD, 15)
    (tmp_path / "gold-state.json").write_text(json.dumps({"open_trade": None}), encoding="utf-8")
    _, _, fertig = _lauf_von(b, tmp_path, bb.VORAB_GOLD, 30)
    assert not st["kopien"] and not fertig and b.pos[BUENDEL]["ECHT"]["stopLevel"] == 3980.0


def test_der_zweite_kopierer_laesst_dem_ersten_seine_order_ohne_antwort(tmp_path, monkeypatch):
    """Account 3, derselbe Schritt: V1 sendet und bekommt keine Antwort, die Position liegt. Sekunden später läuft die Gold-Karte."""
    monkeypatch.setattr(bb, "V1_KONTO", BUENDEL)
    b = Broker()
    _gold_cb(b, tmp_path)
    echt, einmal = b.confirm, [1]

    def confirm(ref):
        if einmal and einmal.pop():
            raise RuntimeError("502 Bad Gateway")
        return echt(ref)
    b.confirm = confirm
    _lauf_von(b, tmp_path, bb.VORAB_V1, 0)
    karte, _, _ = _lauf_von(b, tmp_path, bb.VORAB_KARTE, 0.3)
    v1, _, _ = _lauf_von(b, tmp_path, bb.VORAB_V1, 15)
    assert v1["kopien"]["G1"]["dealId"] == "K1" and "K1" not in {k["dealId"] for k in karte["kopien"].values()}


def test_nach_verlorenem_stand_nimmt_kein_kopierer_die_position_eines_anderen(tmp_path, monkeypatch):
    """Nur V1 hatte gekauft. Mit der Nachricht hätte diesen Trade nach seiner Regel nie genommen und darf ihn auch nicht übernehmen."""
    monkeypatch.setattr(bb, "V1_KONTO", BUENDEL)
    b = Broker()
    _gold_cb(b, tmp_path)
    _lauf_von(b, tmp_path, bb.VORAB_V1, 0, schreibe=False)
    st, log, _ = _lauf_von(b, tmp_path, bb.VORAB_NACHRICHT, 15)
    assert not st["kopien"] and "kann aber auch" in st["gesehen"]["G1"]["grund"] and len(b.posts()) == 1
