"""Schlusskurse, die ein Bot selbst gebucht hat, werden einmal in der Kontoaktivität nachgeprüft (suche/schluss_pruefen.py).
Alle Kontonummern sind erfunden."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
import yaml

from suche import schluss_pruefen as sp

ROOT = Path(__file__).resolve().parents[1]
JETZT = datetime(2026, 12, 20, 0, 0, tzinfo=timezone.utc)
TS = pd.Timestamp(JETZT)

# der echte Trade vom 18.12.2026, Schluss am 19.12. mit dem Einstiegskurs bestätigt
ETHER = {"id": "ETHUSD 2026-12-18T22:00", "markt": "ETHUSD", "epic": "ETHUSD", "richtung": 1, "dealId": "D-ETH",
         "size": 0.168, "entry": 1525.74, "stop": 1492.58, "dist": 31.737166, "opened_utc": "2026-12-18T22:17:20",
         "exit": 1525.74, "grund": "zeit", "closed_utc": "2026-12-19T22:16:54", "r_roh": 0.0, "gebuehr_r": 0.026,
         "r": -0.026, "pnl_waehrung": 0.0, "pnl_eur": 0.0}
NIKKEI = {"id": "buendel9", "quelle": "welt-ausbruch4h", "dealId": "D-JP", "epic": "J225", "richtung": -1, "size": 0.43,
          "entry": 59158.5, "stop_start": 62001.3, "exit": 58993.6, "grund": "Quelle zu",
          "opened_utc": "2026-12-07T15:02:58", "closed_utc": "2026-12-08T07:02:14", "r": 0.058, "eur": 0.41}


def zeile(kurs, zeit, quelle="USER", **mehr):
    return {"dateUTC": zeit, "source": quelle, "type": "POSITION", "status": "ACCEPTED", "details": {"level": kurs}, **mehr}


class Client:
    """Kennt nur lesende Aufrufe: Eine Order oder ein Schluss wäre ein AttributeError."""

    def __init__(self, zeilen, fehler=False):
        self.zeilen, self.fehler, self.konten, self.fragen = zeilen, fehler, [], []

    def switch_account(self, konto):
        self.konten.append(konto)

    def activity(self, deal, von, bis):
        self.fragen.append((deal, von, bis))
        if self.fehler:
            raise RuntimeError("Zeitüberschreitung")
        return self.zeilen.get(deal, [])

    def market(self, epic):
        kurs = {"EURUSD": 1.10, "EURJPY": 173.0}.get(epic, 100.0)
        return {"snapshot": {"bid": kurs, "offer": kurs, "marketStatus": "TRADEABLE"}, "dealingRules": {},
                "instrument": {"currency": "JPY" if epic == "J225" else "USD", "lotSize": 1}}


def lege(tmp_path, bot, *trades):
    (tmp_path / bot).mkdir(exist_ok=True)
    (tmp_path / bot / "trades.jsonl").write_text("".join(json.dumps(t) + "\n" for t in trades), encoding="utf-8")


def lies(tmp_path, bot, name="trades.jsonl"):
    return [json.loads(x) for x in (tmp_path / bot / name).read_text(encoding="utf-8").splitlines()]


def test_der_falsche_ether_kurs_wird_berichtigt(tmp_path):
    stop = {**ETHER, "id": "davor", "grund": "stop", "dealId": "D-STOP"}
    lege(tmp_path, "krypto-bollinger", stop, ETHER)
    c = Client({"D-ETH": [zeile(1557.31, "2026-12-19T22:17:05.120"), zeile(1525.74, "2026-12-18T22:17:27.300")]})
    erg = sp.pruefe(c, {"krypto-bollinger": "111"}, tmp_path, JETZT)
    davor, t = lies(tmp_path, "krypto-bollinger")
    assert davor == stop and c.konten == ["111"] and [f[0] for f in c.fragen] == ["D-ETH"]
    assert t["exit"] == 1557.31 and t["exit_confirm"] == 1525.74 and t["exit_geprueft"] is True and t["berichtigt"]
    assert t["exit_quelle"] == "USER"
    assert t["r_roh"] == round((1557.31 - 1525.74) / 31.737166, 3) and t["r"] == pytest.approx(t["r_roh"] - 0.026, abs=1e-3)
    assert t["pnl_waehrung"] == round(31.57 * 0.168, 2) and t["pnl_eur"] == round(31.57 * 0.168 / 1.10, 2)
    geaendert = {"exit", "r", "r_roh", "pnl_waehrung", "pnl_eur"}                 # sonst bleibt jedes Feld, wie es war
    assert {k: t[k] for k in ETHER if k not in geaendert} == {k: v for k, v in ETHER.items() if k not in geaendert}
    log = lies(tmp_path, "krypto-bollinger", "log.jsonl")
    assert len(log) == 1 and log[0]["event"] == "Schlusskurs berichtigt" and log[0]["kurs_alt"] == 1525.74
    assert erg[0]["ergebnis"] == "berichtigt" and "111" not in json.dumps(erg)
    assert erg[0]["quelle"] == "USER"
    # der nächste Lauf fragt nicht noch einmal
    assert sp.auftraege(tmp_path, TS) == {} and sp.pruefe(c, {"krypto-bollinger": "111"}, tmp_path, JETZT) == []


def test_die_kopie_im_buendel_wird_auch_schlechter(tmp_path):
    lege(tmp_path, "buendel9", NIKKEI)
    c = Client({"D-JP": [zeile(59900.0, "2026-12-08T07:02:21")]})
    sp.pruefe(c, {"buendel9": "222"}, tmp_path, JETZT)
    t, = lies(tmp_path, "buendel9")
    assert t["exit"] == 59900.0 and t["exit_confirm"] == 58993.6 and t["quelle"] == "welt-ausbruch4h"
    assert t["r"] == pytest.approx(-741.5 / 2842.8, abs=1e-3) and t["eur"] == round(0.41 - 906.4 * 0.43 / 173.0, 2)


def test_was_sonst_in_r_steckt_bleibt_darin():
    """R ändert sich nur um den Unterschied der Kurse, eine Gebühr darin bleibt stehen, egal wie das Feld heißt."""
    t = {**ETHER, "exit": 1541.0, "r_roh": 0.481, "r": 0.4, "pnl_waehrung": 2.56, "pnl_eur": None}
    neu = sp.berichtigt("krypto-bollinger", t, 1541.0 + 31.737166, 1.0, 1.10, "jetzt")
    assert neu["r"] == 1.4 and neu["r_roh"] == 1.481 and neu["pnl_eur"] is None
    assert neu["pnl_waehrung"] == round(2.56 + 31.737166 * 0.168, 2)


def grossbox(*teile, **mehr):
    """Ein Trade der Groß-Box, gebucht wie in gold/grossbox_bot.py. Teile: (Nummer, Größe, Einstieg, Schluss, Grund)."""
    ts = [{"dealId": f"D-G{nr}", "size": size, "entry": entry, "exit": ende, "grund": grund, "ziel_nr": nr}
          for nr, size, entry, ende, grund in teile]
    d, dist, size = 1, 20.0, sum(x["size"] for x in ts)
    geld = sum(x["size"] * d * (x["exit"] - x["entry"]) for x in ts)
    return {"id": "2026-12-15T14:00", "opened_utc": "2026-12-15T14:01:46", "dist": dist, "richtung": d, "size": size,
            "entry": round(sum(x["size"] * x["entry"] for x in ts) / size, 2),
            "exit": round(sum(x["size"] * x["exit"] for x in ts) / size, 2), "closed_utc": "2026-12-16T21:01:51",
            "r": round(geld / (size * dist), 3), "pnl_usd": round(geld, 2), "pnl_eur": round(geld / 1.10, 2),
            "teile": ts, "erstes_ziel": True, **mehr}


def test_der_teil_einer_gross_box_wird_berichtigt(tmp_path):
    """Nur der Teil, den der Bot selbst schloss. Danach steht der Trade so da, als wäre er gleich richtig gebucht."""
    falsch = grossbox((1, 0.1, 4000.0, 4020.0, "ziel"), (2, 0.2, 4000.2, 4000.2, "neue_box"))
    richtig = grossbox((1, 0.1, 4000.0, 4020.0, "ziel"), (2, 0.2, 4000.2, 4012.5, "neue_box"))
    lege(tmp_path, "gold-grossbox", falsch)
    c = Client({"D-G2": [zeile(4012.5, "2026-12-16T21:01:58"), zeile(4000.2, "2026-12-15T14:01:50")]})
    erg = sp.pruefe(c, {"gold-grossbox": "333"}, tmp_path, JETZT)
    t, = lies(tmp_path, "gold-grossbox")
    assert [f[0] for f in c.fragen] == ["D-G2"] and erg[0]["teil"] == 2 and erg[0]["ergebnis"] == "berichtigt"
    assert t["r"] == pytest.approx(richtig["r"], abs=1e-3) and t["exit"] == pytest.approx(richtig["exit"], abs=0.01)
    assert t["pnl_usd"] == pytest.approx(richtig["pnl_usd"], abs=0.01)
    assert t["pnl_eur"] == pytest.approx(richtig["pnl_eur"], abs=0.02)
    assert t["exit_confirm"] == falsch["exit"] and t["berichtigt"]
    assert t["teile"][0] == falsch["teile"][0]
    assert t["teile"][1] == {**falsch["teile"][1], "exit": 4012.5, "exit_confirm": 4000.2, "berichtigt": t["berichtigt"],
                             "exit_quelle": "USER", "exit_geprueft": True}
    gleich = set(falsch) - {"exit", "r", "pnl_usd", "pnl_eur", "teile"}
    assert {k: t[k] for k in gleich} == {k: falsch[k] for k in gleich}
    log = lies(tmp_path, "gold-grossbox", "log.jsonl")
    assert len(log) == 1 and log[0]["dealId"] == "D-G2" and log[0]["kurs_alt"] == 4000.2 and log[0]["kurs_neu"] == 4012.5
    assert log[0]["r_alt"] == falsch["r"] and log[0]["r_neu"] == t["r"]
    assert sp.auftraege(tmp_path, TS) == {}


def test_zwei_falsche_teile_und_einer_steht_erst_spaeter_in_der_aktivitaet(tmp_path):
    falsch = grossbox((1, 0.1, 4000.0, 4000.0, "neue_box"), (2, 0.2, 4000.2, 4000.2, "neue_box"))
    richtig = grossbox((1, 0.1, 4000.0, 4011.0, "neue_box"), (2, 0.2, 4000.2, 4012.0, "neue_box"))
    lege(tmp_path, "gold-grossbox", falsch)
    c = Client({"D-G2": [zeile(4012.0, "2026-12-16T21:01:58")]})
    frueh = datetime(2026, 12, 16, 21, 30, tzinfo=timezone.utc)
    erg = sp.pruefe(c, {"gold-grossbox": "333"}, tmp_path, frueh)
    assert [e["ergebnis"] for e in erg] == ["Schluss noch nicht in der Kontoaktivität", "berichtigt"]
    c.zeilen["D-G1"] = [zeile(4011.0, "2026-12-16T21:01:55")]
    sp.pruefe(c, {"gold-grossbox": "333"}, tmp_path, frueh + timedelta(minutes=15))
    t, = lies(tmp_path, "gold-grossbox")
    assert [f[0] for f in c.fragen] == ["D-G1", "D-G2", "D-G1"]                   # Teil 2 fragt nicht noch einmal
    assert t["r"] == pytest.approx(richtig["r"], abs=2e-3) and t["exit"] == pytest.approx(richtig["exit"], abs=0.01)
    assert t["pnl_usd"] == pytest.approx(richtig["pnl_usd"], abs=0.02)
    assert t["exit_confirm"] == falsch["exit"] and all(x["exit_geprueft"] for x in t["teile"])


def test_welche_teile_der_gross_box_nachgeprueft_werden():
    def dran(*teile, **mehr):
        return [nr for nr, s in sp.stuecke("gold-grossbox", grossbox(*teile, **mehr)) if sp.offen(s, TS)]
    for grund in ("stop", "ziel", "einstand", "beim Broker (USER)"):
        assert dran((1, 0.1, 4000.0, 4001.0, grund)) == [], grund
    assert dran((1, 0.1, 4000.0, 4020.0, "ziel"), (2, 0.2, 4000.0, 4001.0, "neue_box")) == [1]
    # am Einstieg schließt meist der Stop beim Broker, liegt der Kurs zu nah, der Bot selbst zum Markt
    t = grossbox((1, 0.1, 4000.0, 4001.0, "einstand"))
    t["teile"][0].update(selbst=True, closed_utc="2026-12-16T20:16:51")
    (_, s), = sp.stuecke("gold-grossbox", t)
    assert sp.offen(s, TS) and s["closed_utc"] == "2026-12-16T20:16:51"            # die Zeit des Teils, nicht des Trades
    assert sp.stuecke("gold-grossbox", {}) == [] and sp.stuecke("vix-sprung", ETHER) == [(None, ETHER)]


def runde(*schluesse, offen=()):
    """Stücke und Runde von gold-ausbruch4h-vier, gebucht mit dem Code des Bots. Schlüsse: (Versatz, Schlusskurs, Grund)."""
    from gold import ausbruch4h_vier as vb
    v = vb.Vier(None, {}, datetime(2026, 12, 18, 20, tzinfo=timezone.utc), e={}, bisher=[], original=[])
    v.st["runden"] = []
    for versatz, *_ in [*schluesse, *offen]:
        vb.runde_zuordnen(v.st["runden"], versatz, f"2026-12-18T{versatz // 60:02d}", 1.2)
    for versatz, ende, grund in schluesse:
        r = (ende - 4000.0) / 40.0
        v.stueck_fertig(versatz, {"id": f"2026-12-18T{versatz // 60:02d}", "richtung": 1, "dealId": f"D-V{versatz}", "size": 0.03,
                                  "entry": 4000.0, "stop": 3960.0, "dist": 40.0, "opened_utc": "2026-12-18T00:16:00",
                                  "exit": ende, "grund": grund, "closed_utc": "2026-12-18T16:16:20", "r_roh": round(r, 3),
                                  "gebuehr_r": 0.01, "r": round(r - 0.01, 3), "pnl_usd": round((ende - 4000) * 0.03, 2),
                                  "pnl_eur": round((ende - 4000) * 0.03 / 1.10, 2)})
    v.runden_buchen()
    return v


def lege_runde(tmp_path, v):
    lege(tmp_path, "gold-ausbruch4h-vier", *v.runden_fertig)
    (tmp_path / "gold-ausbruch4h-vier" / "stuecke.jsonl").write_text(
        "".join(json.dumps(s) + "\n" for s in v.stuecke_fertig), encoding="utf-8")


def test_ein_stueck_wird_berichtigt_und_seine_runde_neu_gezaehlt(tmp_path):
    """Danach stehen Stück und Runde da, als wären sie gleich richtig gebucht."""
    falsch, richtig = (runde((0, 4000.0, "zeit"), (60, 4031.0, "zeit"), (120, 3960.0, "stop")),
                       runde((0, 4032.5, "zeit"), (60, 4031.0, "zeit"), (120, 3960.0, "stop")))
    lege_runde(tmp_path, falsch)
    c = Client({"D-V0": [zeile(4032.5, "2026-12-18T16:16:25"), zeile(4000.0, "2026-12-18T00:16:02")],
                "D-V60": [zeile(4031.0, "2026-12-18T16:16:25")]})
    erg = sp.pruefe(c, {"gold-ausbruch4h-vier": "444"}, tmp_path, JETZT)
    assert sorted(f[0] for f in c.fragen) == ["D-V0", "D-V60"] and sorted(e["ergebnis"] for e in erg) == ["berichtigt", "stimmt"]
    s0, s60, s120 = lies(tmp_path, "gold-ausbruch4h-vier", "stuecke.jsonl")
    assert s0["exit"] == 4032.5 and s0["exit_confirm"] == 4000.0 and s0["exit_geprueft"] and s60["exit_geprueft"]
    assert s120 == falsch.stuecke_fertig[2]                                    # der Stop kam schon aus der Kontoaktivität
    t, = lies(tmp_path, "gold-ausbruch4h-vier")
    soll = richtig.runden_fertig[0]
    assert t["r"] == pytest.approx(soll["r"], abs=1e-3) and t["pnl_eur"] == pytest.approx(soll["pnl_eur"], abs=0.02)
    assert t["r_confirm"] == falsch.runden_fertig[0]["r"] and t["berichtigt"]
    assert [x["r"] for x in t["stuecke"]] == pytest.approx([x["r"] for x in soll["stuecke"]], abs=1e-3)
    gleich = set(soll) - {"r", "pnl_eur", "stuecke"}
    assert {k: t[k] for k in gleich} == {k: soll[k] for k in gleich}
    assert sp.auftraege(tmp_path, TS) == {}


def test_ein_stueck_einer_offenen_runde_wartet(tmp_path):
    """Es liegt auch noch im Zustand des Bots. Geprüft wird es, wenn die Runde in trades.jsonl steht."""
    v = runde((0, 4000.0, "zeit"), offen=[(60,)])
    assert not v.runden_fertig
    lege_runde(tmp_path, v)
    assert sp.auftraege(tmp_path, TS) == {}
    fertig = runde((0, 4000.0, "zeit"), (60, 4031.0, "stop"))
    lege_runde(tmp_path, fertig)
    assert sp.auftraege(tmp_path, TS) == {"gold-ausbruch4h-vier": [0]}


def test_eine_andere_runde_mit_gleicher_uhrzeit_bleibt(tmp_path):
    v = runde((0, 4000.0, "zeit"))
    fremd = {**v.runden_fertig[0], "id": "x", "stuecke": [{**v.runden_fertig[0]["stuecke"][0], "versatz": 60}]}
    lege_runde(tmp_path, v)
    lege(tmp_path, "gold-ausbruch4h-vier", fremd, v.runden_fertig[0])
    sp.pruefe(Client({"D-V0": [zeile(4032.5, "2026-12-18T16:16:25")]}), {"gold-ausbruch4h-vier": "444"}, tmp_path, JETZT)
    a, b = lies(tmp_path, "gold-ausbruch4h-vier")
    assert a == fremd and b["r"] == pytest.approx((32.5 / 40 - 0.01) / 4, abs=1e-3)


def test_gleicher_kurs_wird_nur_abgehakt(tmp_path):
    lege(tmp_path, "vix-sprung", {**ETHER, "exit": 1557.31, "r": 0.969})
    sp.pruefe(Client({"D-ETH": [zeile(1557.31, "2026-12-19T22:17:05")]}), {"vix-sprung": "1"}, tmp_path, JETZT)
    t, = lies(tmp_path, "vix-sprung")
    assert t == {**ETHER, "exit": 1557.31, "r": 0.969, "exit_geprueft": True}
    assert not (tmp_path / "vix-sprung" / "log.jsonl").exists()


@pytest.mark.parametrize("zeilen", [
    [],                                                                       # der Broker zeigt nichts
    [zeile(1525.74, "2026-12-18T22:17:27")],                                  # nur die Eröffnung
    [zeile(0.24, "2026-12-19T22:17:05")],                                     # kein Kurs dieses Marktes
    [zeile(1557.0, "2026-12-19T22:17:05", type="EDIT_STOP_AND_LIMIT")],       # nur ein geänderter Stop
    [zeile(1557.0, "2026-12-19T22:17:05", status="REJECTED")]])
def test_ohne_eindeutigen_schluss_bleibt_der_kurs(tmp_path, zeilen):
    lege(tmp_path, "krypto-bollinger", ETHER)
    sp.pruefe(Client({"D-ETH": zeilen}), {"krypto-bollinger": "1"}, tmp_path, JETZT)              # nach knapp 2 Stunden
    assert lies(tmp_path, "krypto-bollinger") == [ETHER]                                          # bleibt offen
    sp.pruefe(Client({"D-ETH": zeilen}), {"krypto-bollinger": "1"}, tmp_path, JETZT + timedelta(hours=23))
    assert lies(tmp_path, "krypto-bollinger") == [{**ETHER, "exit_geprueft": False}]


def test_ein_schluss_der_spaet_in_der_aktivitaet_steht_wird_noch_berichtigt(tmp_path):
    lege(tmp_path, "krypto-bollinger", ETHER)
    erg = sp.pruefe(Client({}), {"krypto-bollinger": "1"}, tmp_path, JETZT)
    assert erg[0]["ergebnis"] == "Schluss noch nicht in der Kontoaktivität"
    c = Client({"D-ETH": [zeile(1557.31, "2026-12-19T22:17:05")]})
    sp.pruefe(c, {"krypto-bollinger": "1"}, tmp_path, JETZT + timedelta(hours=3))
    t, = lies(tmp_path, "krypto-bollinger")
    assert t["exit"] == 1557.31 and t["exit_geprueft"] is True


def test_ein_lesefehler_aendert_nichts_und_der_naechste_lauf_versucht_es_wieder(tmp_path):
    lege(tmp_path, "krypto-bollinger", ETHER)
    vorher = (tmp_path / "krypto-bollinger" / "trades.jsonl").read_bytes()
    erg = sp.pruefe(Client({}, fehler=True), {"krypto-bollinger": "1"}, tmp_path, JETZT)
    assert "nicht lesbar" in erg[0]["ergebnis"]
    sp.pruefe(Client({}), {}, tmp_path, JETZT)                                # Konto unbekannt
    assert (tmp_path / "krypto-bollinger" / "trades.jsonl").read_bytes() == vorher
    assert sp.auftraege(tmp_path, TS) == {"krypto-bollinger": [0]}


def test_nur_eigene_schluesse_im_zeitfenster():
    assert sp.offen(ETHER, TS)
    for grund in ("stop", "Stop", "ziel", "Ziel", "beim Broker (USER)", "beim Broker zu, Schlusskurs geschätzt (Stop)", None):
        assert not sp.offen({**ETHER, "grund": grund}, TS), grund
    assert not sp.offen({**ETHER, "exit_geprueft": False}, TS)
    assert not sp.offen({**ETHER, "geschaetzt": True}, TS) and not sp.offen({**ETHER, "exit_geschaetzt": True}, TS)
    assert sp.offen({**NIKKEI, "geschaetzt": False}, TS)
    assert not sp.offen({**ETHER, "closed_utc": "2026-12-19T23:55:00"}, TS)   # vor 5 Minuten, noch zu früh
    assert not sp.offen({**ETHER, "closed_utc": "2026-11-01T00:00:00"}, TS)   # älter als 30 Tage
    assert not sp.offen({**ETHER, "dealId": None}, TS) and not sp.offen({**ETHER, "closed_utc": None}, TS)


def test_die_eroeffnung_gilt_auch_bei_einem_kurzen_trade_nie_als_schluss():
    """Eine gute Minute nach dem Einstieg zu: Die Eröffnung liegt im Fenster vor dem Schluss, zählt aber nicht."""
    kurz = {**ETHER, "opened_utc": "2026-12-19T22:15:30"}
    auf, zu = zeile(1525.74, "2026-12-19T22:15:40"), zeile(1500.0, "2026-12-19T22:16:55")
    assert sp.schlusskurs(Client({"D-ETH": [auf]}), kurz, TS) == (None, "")
    assert sp.schlusskurs(Client({"D-ETH": [auf, zu]}), kurz, TS) == (1500.0, "USER")
    c = Client({"D-ETH": [zu]})                                     # Schluss vor dem Einstieg: kein Fenster, keine Abfrage
    assert sp.schlusskurs(c, {**ETHER, "opened_utc": "2026-12-19T23:00:00"}, TS) == (None, "") and c.fragen == []


def test_hoechstens_vierzig_abfragen_die_neuesten_zuerst(tmp_path):
    zeiten = pd.date_range("2026-12-01", periods=50, freq="h").strftime("%Y-%m-%dT%H:%M:%S")
    lege(tmp_path, "modell-indizes", *({**ETHER, "dealId": f"D{i}", "opened_utc": "2026-11-30T00:00:00", "closed_utc": z}
                                      for i, z in enumerate(zeiten)))
    auf = sp.auftraege(tmp_path, TS)
    assert sorted(auf["modell-indizes"]) == list(range(10, 50))


# ---------- Bots mit anderen Feldnamen: Rücksetzer, London, Vortag, Noise und Short nach Spätmeldung ----------

AUF, ZU = "2026-12-17T20:01:45.310", pd.Timestamp("2026-12-18T20:01:31.236844")


def aus_london(kurs, grund="zeit", **op):
    """Gebucht vom gemeinsamen Code der Rücksetzer, von Nasdaq Noise und London (suche/london_bot.py)."""
    from suche import london_bot, us500_bot
    return london_bot.buche({"side": -1, "entry": 7350.9, "stop_dist": 435.3, "size": 0.01, "lot": 1, "dealId": "D-ALT",
                             "currency": "USD", "eur_rate": 1.10, "opened_utc": AUF, "konto_kurz": "…0001", **op},
                            kurs, ZU, grund, None, us500_bot.US500)


def aus_r6(kurs, grund="zeit", **op):
    """Gebucht von den Devisen-Bots (suche/r6_bots.py), mit fünf Nachkommastellen und `stop_level`."""
    from suche import r6_bots
    bot = next(b for b in r6_bots.BOTS if b.epic == "GBPUSD")
    return r6_bots.buche(bot, {"side": 1, "entry": 1.30098, "stop_level": 1.29898, "size": 6800.0, "lot": 1, "dealId": "D-ALT",
                               "currency": "USD", "eur_rate": 1.10, "opened_utc": AUF, "konto_kurz": "…0002", **op},
                         kurs, ZU, grund, None)


def aus_demo(kurs, grund="signal", **op):
    """Gebucht von den Bots der Runde 3 (suche/demo_bots.py), dort steckt die Nachtgebühr in R."""
    from suche import demo_bots
    bot = {"id": "dax", "name": "DAX", "epic": "DE40", "zeitrahmen": "15min", "logik": "gold"}
    return demo_bots.trade_record(bot, {"side": 1, "entry": 25860.5, "stop_dist": 41.3, "size": 0.001, "lot": 1,
                                        "dealId": "D-ALT", "t_sig": None, "currency": "USD", "eur_rate": 1.10,
                                        "opened_utc": AUF, "konto": "990001", **op}, kurs, ZU, grund, 6.0, False, None)


@pytest.mark.parametrize("ordner,buche,falsch,richtig", [
    ("us500-bot", aus_london, 7350.9, 7292.5), ("r6-bots", aus_r6, 1.30098, 1.30213), ("r6-bots", aus_r6, 1.30213, 1.30212),
    ("demo-bots", aus_demo, 25880.0, 25901.5)])
def test_nach_der_berichtigung_steht_der_trade_wie_gleich_richtig_gebucht(tmp_path, ordner, buche, falsch, richtig):
    vorher, soll = buche(falsch), buche(richtig)
    lege(tmp_path, ordner, vorher)
    c = Client({"D-ALT": [zeile(richtig, "2026-12-18T20:01:33"), zeile(vorher["entry"], "2026-12-17T20:01:45.200")]})
    erg = sp.pruefe(c, {vorher["konto"]: "990001"}, tmp_path, JETZT)
    t, = lies(tmp_path, ordner)
    assert erg[0]["ergebnis"] == "berichtigt" and erg[0]["bot"] == vorher["bot"] and c.konten == ["990001"]
    assert t["exit"] == richtig and t["exit_confirm"] == falsch and t["exit_quelle"] == "USER" and t["exit_geprueft"] is True
    assert t["r"] == pytest.approx(soll["r"], abs=1.5e-3) and t["pnl"] == pytest.approx(soll["pnl"], abs=2e-4)
    assert t["pnl_eur"] == pytest.approx(soll["pnl_eur"], abs=0.02)
    if "pct" in soll:
        assert t["pct"] == pytest.approx(soll["pct"], abs=2e-4)
    gleich = set(vorher) - {"exit", "r", "pct", "pnl", "pnl_eur"}                 # Grund und Zeit bleiben, wie sie waren
    assert {k: t[k] for k in gleich} == json.loads(json.dumps({k: vorher[k] for k in gleich}))
    log, = lies(tmp_path, ordner, "log.jsonl")
    assert log["bot"] == vorher["bot"] and log["epic"] == vorher["epic"] and "990001" not in json.dumps([log, erg])
    assert sp.auftraege(tmp_path, TS) == {}


def test_zwei_bots_in_einer_datei_jeder_auf_seinem_konto(tmp_path):
    a, b = {**aus_r6(1.30098), "bot": "a"}, {**aus_r6(1.30098), "bot": "b", "dealId": "D-B", "konto": "…0003"}
    fremd = {**aus_r6(1.30098), "bot": "c", "dealId": "D-C", "konto": "…0009"}
    lege(tmp_path, "r6-bots", a, b, fremd)
    c = Client({"D-ALT": [zeile(1.30100, "2026-12-18T20:01:33")], "D-B": [zeile(1.30200, "2026-12-18T20:01:33")]})
    erg = sp.pruefe(c, {"…0002": "990002", "…0003": "990003"}, tmp_path, JETZT)
    assert c.konten == ["990002", "990003"] and [f[0] for f in c.fragen] == ["D-ALT", "D-B"]
    x, y, z = lies(tmp_path, "r6-bots")
    assert (x["exit"], y["exit"]) == (1.301, 1.302) and z == json.loads(json.dumps(fremd))
    assert "kein Konto" in [e["ergebnis"] for e in erg]


def test_ein_geschaetzter_schluss_wird_spaeter_noch_gefunden(tmp_path):
    """Der Schluss war nicht belegt, der nächste Lauf buchte ihn geschätzt. Geschlossen hat ihn ein Lauf viel früher."""
    vorher = {**aus_r6(1.30098, opened_utc="2026-12-18T09:01:20"), "geschaetzt": True}
    auf = zeile(1.30098, "2026-12-18T09:02:59")                       # über eine Minute nach `opened_utc` (Zeit des Laufs)
    lege(tmp_path, "r6-bots", vorher)
    frueh = ZU.tz_localize("UTC").to_pydatetime() + timedelta(hours=1)
    erg = sp.pruefe(Client({"D-ALT": [auf]}), {"…0002": "1"}, tmp_path, frueh)      # die Eröffnung ist nie der Schluss
    assert erg[0]["ergebnis"] == "Schluss noch nicht in der Kontoaktivität"
    c = Client({"D-ALT": [auf, zeile(1.30150, "2026-12-18T18:31:33")]})
    sp.pruefe(c, {"…0002": "1"}, tmp_path, JETZT)
    t, = lies(tmp_path, "r6-bots")
    assert t["exit"] == 1.3015 and t["geschaetzt"] is False and t["exit_geprueft"] is True
    lang = {**vorher, "opened_utc": AUF}
    lege(tmp_path, "r6-bots", lang)
    c = Client({})
    sp.pruefe(c, {"…0002": "1"}, tmp_path, JETZT + timedelta(days=2))
    (_, von, bis), = c.fragen
    assert timedelta(hours=23) < bis - von < timedelta(days=1)                       # mehr erlaubt Capital.com nicht
    t, = lies(tmp_path, "r6-bots")
    assert t["geschaetzt"] is True and t["exit_geprueft"] is False                   # nicht gefunden bleibt geschätzt


def test_welche_schluesse_der_alten_bots_nachgeprueft_werden():
    from suche import demo_bots, london_bot, r6_bots
    vom_broker = {"SL", "TP", "USER", "CLOSE_OUT"}
    for modul in (demo_bots, london_bot, r6_bots):
        for grund, text in modul.GRUND.items():
            (_, s), = sp.stuecke("r6-bots", {**aus_r6(1.302), "reason": text})
            assert sp.offen(s, TS) is (grund not in vom_broker), (modul.__name__, grund)
    for grund in ("DEALER", "SYSTEM", ""):                                            # unbekannte Quelle beim Broker
        (_, s), = sp.stuecke("r6-bots", {**aus_r6(1.302), "reason": grund})
        assert not sp.offen(s, TS), grund
    (_, s), = sp.stuecke("r6-bots", {**aus_r6(1.302), "dealId": None})
    assert not sp.offen(s, TS)


def test_jeder_ordner_dieser_bots_steht_in_der_liste():
    from suche import demo_bots, london_bot, r6_bots, r7_nasdaq_bot, us500_bot
    ordner = {b.jdir for m in (london_bot, r7_nasdaq_bot, us500_bot) for b in vars(m).values() if isinstance(b, london_bot.BotDef)}
    ordner |= {demo_bots.JDIR, r6_bots.JDIR}
    assert {o.name for o in ordner} == set(sp.ALTE)


def paar(aktie=80.0, us500=6500.0, **mehr):
    """Ein Paar, gebucht vom Short nach Spätmeldung selbst (suche/spaetmelder_bot.py, buchen)."""
    from suche import spaetmelder_bot as sb
    zu = "2026-12-18T20:46:31"
    p = {"id": "XYZ 2026-10-01", "ticker": "XYZ", "epic": "XYZ", "einstieg_tag": "2026-10-01", "opened_utc": "2026-10-01T19:46:10",
         "aktie": {"dealId": "D-AK", "size": 2.0, "lot": 1, "entry": 100.0, "exit": aktie, "grund": "zeit", "closed_utc": zu},
         "us500": {"dealId": "D-US", "size": 0.03, "lot": 1, "entry": 6700.0, "exit": us500, "grund": "zeit", "closed_utc": zu}}
    for feld, wert in mehr.items():
        bein, _, name = feld.partition("_")
        p[bein][name] = wert
    lauf = SimpleNamespace(st={"paare": [p], "summe_r": 0, "trades": 0}, eur=1.10, fertige=[], ev=lambda *a, **k: None)
    sb.Lauf.buchen(lauf, p)
    return lauf.fertige[0]


def test_beide_teile_eines_paars_werden_berichtigt(tmp_path):
    """Die Aktie fiel seit dem Einstieg um 40 %, das ist kein Grund zum Zweifeln: Ein Paar läuft 60 Handelstage."""
    falsch, soll = paar(aktie=62.0, us500=6700.0), paar(aktie=60.0, us500=6512.5)
    lege(tmp_path, "spaetmelder-short", falsch)
    c = Client({"D-AK": [zeile(60.0, "2026-12-18T20:46:40")], "D-US": [zeile(6512.5, "2026-12-18T20:46:44")]})
    erg = sp.pruefe(c, {"spaetmelder-short": "990004"}, tmp_path, JETZT)
    t, = lies(tmp_path, "spaetmelder-short")
    assert [(e["teil"], e["ergebnis"]) for e in erg] == [("aktie", "berichtigt"), ("us500", "berichtigt")]
    assert (t["aktie_exit"], t["us500_exit"]) == (60.0, 6512.5)
    assert (t["aktie_exit_confirm"], t["us500_exit_confirm"]) == (62.0, 6700.0)
    for feld in ("r", "r_roh", "pnl_aktie_usd", "pnl_us500_usd", "pnl_usd", "pnl_eur"):
        assert t[feld] == pytest.approx(soll[feld], abs=0.02 if feld.startswith("pnl") else 2e-3), feld
    assert t["aktie_exit_geprueft"] is True and t["us500_exit_geprueft"] is True and t["leihe_r"] == falsch["leihe_r"]
    assert [x["dealId"] for x in lies(tmp_path, "spaetmelder-short", "log.jsonl")] == ["D-AK", "D-US"]
    assert sp.auftraege(tmp_path, TS) == {}


def test_ein_geschaetzter_teil_eines_paars(tmp_path):
    vom_broker = paar(aktie_grund="beim Broker (SL)", us500_grund="beim Broker (unbekannt)", us500_exit_geschaetzt=True)
    assert vom_broker["exit_geschaetzt"] is True
    lege(tmp_path, "spaetmelder-short", vom_broker)
    c = Client({"D-US": [zeile(6500.0, "2026-12-18T15:01:44")]})
    erg = sp.pruefe(c, {"spaetmelder-short": "1"}, tmp_path, JETZT)
    t, = lies(tmp_path, "spaetmelder-short")
    assert [f[0] for f in c.fragen] == ["D-US"] and erg[0]["ergebnis"] == "stimmt" and t["r"] == vom_broker["r"]
    assert t["us500_exit_geprueft"] is True and t["us500_exit_geschaetzt"] is False and t["exit_geschaetzt"] is False
    assert t["us500_grund"] == "beim Broker (USER)" and t["aktie_grund"] == "beim Broker (SL)" and ist_hand(t)
    assert "aktie_exit_geprueft" not in t


def ist_hand(t):
    """Zählt der Aufstieg diesen Trade als Hand-Ausstieg (suche/vergleich.py mit den Texten aus VORAB_aufstieg_regel.yaml)?"""
    from suche import vergleich as vg
    rh = yaml.safe_load((ROOT / "suche/VORAB_aufstieg_regel.yaml").read_text(encoding="utf-8"))["aufstieg_regel"]
    return bool(vg.ohne_hand([t], rh, None)[1])


def test_ein_als_stop_geschaetzter_schluss_wird_nachgeholt(tmp_path):
    """Fand ein Bot den Schluss eine Stunde lang nicht, bucht er den Stop und liest nie mehr nach. War es ein Schluss von
    Hand, steht das danach im Grund, sonst zählte ihn der Aufstieg mit."""
    t0 = {**ETHER, "exit": 1492.58, "grund": "stop", "exit_geschaetzt": True, "r_roh": -1.045, "r": -1.071}
    lege(tmp_path, "krypto-bollinger", t0)
    c = Client({"D-ETH": [zeile(1557.31, "2026-12-19T18:02:05"), zeile(1525.74, "2026-12-18T22:17:27")]})
    sp.pruefe(c, {"krypto-bollinger": "1"}, tmp_path, JETZT)
    t, = lies(tmp_path, "krypto-bollinger")
    assert t["exit"] == 1557.31 and t["exit_geschaetzt"] is False and t["exit_quelle"] == "USER"
    assert t["grund"] == "beim Broker (USER)" and ist_hand(t) and not ist_hand(t0)
    assert t["r_roh"] == pytest.approx(0.995, abs=2e-3)


def test_der_grund_einer_schaetzung_heisst_danach_nach_der_quelle(tmp_path):
    def danach(ordner, t, quelle, konto="…0002"):
        lege(tmp_path, ordner, t)
        c = Client({"D-ALT": [zeile(1.30150, "2026-12-18T18:31:33", quelle)]})
        sp.pruefe(c, {konto: "1"}, tmp_path, JETZT)
        neu, = lies(tmp_path, ordner)
        assert neu["exit"] == 1.3015 and neu["geschaetzt"] is False
        return neu
    stop = {**aus_r6(None, "SL"), "geschaetzt": True}
    assert stop["reason"] == "Stop beim Broker" and stop["exit"] == 1.29898
    hand = danach("r6-bots", stop, "USER")
    assert hand["reason"] == "von Hand geschlossen" and ist_hand(hand)
    assert danach("r6-bots", stop, "TP")["reason"] == "Ziel beim Broker"
    assert danach("r6-bots", stop, "SL")["reason"] == "Stop beim Broker"
    ohne = zeile(1.30150, "2026-12-18T18:31:33", None)                    # POSITION_CLOSED, aber keine Quelle
    ohne["details"]["actions"] = [{"actionType": "POSITION_CLOSED"}]
    lege(tmp_path, "r6-bots", stop)
    sp.pruefe(Client({"D-ALT": [ohne]}), {"…0002": "1"}, tmp_path, JETZT)
    assert lies(tmp_path, "r6-bots")[0]["reason"] == "unbekannt"
    selbst = {**aus_r6(1.30098, "zeit"), "geschaetzt": True}              # hier hatte der Bot selbst geschlossen
    t = danach("r6-bots", selbst, "USER")
    assert t["reason"] == selbst["reason"] and not ist_hand(t)


def test_ein_geschaetzter_teil_der_gross_box(tmp_path):
    """Fand der Bot den Schluss eines Teils nicht gleich, bucht er sofort den Stop. Hier schloss ihn Kiron von Hand."""
    vorher = grossbox((1, 0.1, 4000.0, 4020.0, "ziel"), (2, 0.2, 4000.0, 3980.0, "stop"))
    vorher["teile"][0].update(selbst=False, geschaetzt=False)
    vorher["teile"][1].update(selbst=False, geschaetzt=True, closed_utc="2026-12-16T18:16:51")
    lege(tmp_path, "gold-grossbox", vorher)
    c = Client({"D-G2": [zeile(4007.0, "2026-12-16T18:03:20"), zeile(4000.0, "2026-12-15T14:01:50")]})
    sp.pruefe(c, {"gold-grossbox": "333"}, tmp_path, JETZT)
    t, = lies(tmp_path, "gold-grossbox")
    assert [f[0] for f in c.fragen] == ["D-G2"] and t["teile"][0] == vorher["teile"][0]
    teil = t["teile"][1]
    assert teil["exit"] == 4007.0 and teil["geschaetzt"] is False and teil["grund"] == "beim Broker (USER)" and ist_hand(t)
    assert t["r"] == pytest.approx((0.1 * 20 + 0.2 * 7) / (0.3 * 20), abs=1e-3) and sp.auftraege(tmp_path, TS) == {}


def ohne_bekanntes_konto(tmp_path, monkeypatch, abgleich_faellig: bool):
    from suche import abgleich
    lege(tmp_path, "r6-bots", {**aus_r6(1.302), "closed_utc": (pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=1)).isoformat()})
    monkeypatch.setattr(sp, "JOURNAL", tmp_path)
    monkeypatch.setattr(sp, "alle_konten", lambda: {})
    monkeypatch.setattr(sp, "pruefe", lambda *a, **k: pytest.fail("ohne Konto gibt es nichts nachzuprüfen"))
    monkeypatch.setattr(abgleich, "faellig", lambda *a: abgleich_faellig)


def test_ohne_bekanntes_konto_keine_anmeldung(tmp_path, monkeypatch, capsys):
    from gold.bot import capital
    ohne_bekanntes_konto(tmp_path, monkeypatch, abgleich_faellig=False)
    monkeypatch.setattr(capital, "CapitalClient", lambda *a, **k: pytest.fail("Anmeldung"))
    assert sp.main([]) == 0 and "nichts nachgeprüft" in capsys.readouterr().out


def test_ein_faelliger_abgleich_laeuft_auch_ohne_bekanntes_konto(tmp_path, monkeypatch, capsys):
    from gold.bot import capital
    from suche import abgleich
    ohne_bekanntes_konto(tmp_path, monkeypatch, abgleich_faellig=True)
    getan = []
    client = SimpleNamespace(account_id="1", login=lambda: getan.append("an"), logout=lambda: getan.append("ab"),
                             switch_account=lambda konto: getan.append(f"zurück auf {konto}"))
    monkeypatch.setattr(capital, "CapitalClient", lambda *a, **k: client)
    monkeypatch.setattr(abgleich, "lesung", lambda *a, **k: getan.append("Abgleich"))
    assert sp.main([]) == 0 and "nichts nachgeprüft" in capsys.readouterr().out
    assert getan == ["an", "Abgleich", "zurück auf 1", "ab"]


def test_tests_kennen_nur_erfundene_zugangsdaten():
    """Die Bot-Schritte testen mit den echten Zugangsdaten in der Umgebung (tests/conftest.py)."""
    from gold.bot.runner import CRED_KEYS
    assert {os.environ[name] for name in CRED_KEYS} == {"erfunden"}


def test_das_konto_einer_zeile_kommt_aus_der_kontoliste(monkeypatch):
    from gold.bot import konten
    from suche import mitnutzer
    monkeypatch.setattr(mitnutzer, "bots", lambda: [{"bot": "vix-sprung", "konto": "550001"}])
    monkeypatch.setattr(konten, "load", lambda: {"zuordnung": {"x": "660002"}, "frei": ["770003", "880004"], "haupt": "990004",
                                                 "uebergaben": [{"konto_id": "110005"}, {"zeit": "ohne Konto"}]})
    assert sp.alle_konten() == {"vix-sprung": "550001", "…0001": "550001", "…0002": "660002", "…0003": "770003",
                                "…0005": "110005"}                     # …0004 gibt es zweimal, also gilt es für keins


def test_keine_datei_aus_dem_fuenf_minuten_lauf():
    """Schreiben zwei Läufe dieselbe trades.jsonl, scheitert das Sichern des ganzen Journals."""
    lauf5 = (ROOT / ".github/workflows/pine5m.yml").read_text(encoding="utf-8")
    from gold import zonen_bot
    from suche import gold_staffel_bot, scalper_bot
    assert all(m in lauf5 for m in ("gold.pine5m_bot", "suche.scalper_bot", "suche.gold_staffel_bot", "gold.zonen_bot"))
    dort = {b.bot_id for b in scalper_bot.BOTS} | {gold_staffel_bot.BOT_ID, zonen_bot.BOT_ID}
    assert not dort & set(sp.BOTS + sp.ALTE) and not any(b.startswith("pine") for b in sp.BOTS + sp.ALTE)
    assert "schluss_pruefen" not in lauf5


def test_jeder_bot_hat_ein_konto_und_das_echte_journal_ist_lesbar():
    from suche import mitnutzer
    assert set(sp.BOTS) <= {b["bot"] for b in mitnutzer.bots()}
    sp.auftraege(sp.JOURNAL, pd.Timestamp.now(tz="UTC"))                       # wirft nicht


def test_der_schritt_steht_nach_den_bots_und_vor_dem_vergleich():
    schritte = yaml.safe_load((ROOT / ".github/workflows/demo-bots.yml").read_text(encoding="utf-8"))["jobs"]
    schritte = next(iter(schritte.values()))["steps"]
    ids = [s.get("id") for s in schritte]
    assert ids.index("buendel") < ids.index("schlusskurse") < ids.index("vergleich")
    s = schritte[ids.index("schlusskurse")]
    assert s["continue-on-error"] is True and "dry_run != true" in s["if"]
    assert "python -m suche.schluss_pruefen" in s["run"]


def test_eine_ablehnung_ohne_grund_nennt_die_antwort():
    from gold.bot.capital import mit_grund
    ok = {"dealStatus": "ACCEPTED", "level": 1.0}
    assert mit_grund(ok) is ok
    mit = {"dealStatus": "REJECTED", "reason": "RISK_CHECK"}
    assert mit_grund(mit) is mit
    assert "MARKET_CLOSED" in mit_grund({"dealStatus": "REJECTED", "rejectReason": "MARKET_CLOSED"})["reason"]
    grund = mit_grund({"dealStatus": "REJECTED", "status": "DELETED 1234567", "epic": "DE40", "dealId": "D9", "level": 25874.5,
                       "accountId": "7654321", "irgendwas": "x", "reason": None})["reason"]
    assert "DELETED" in grund and "DE40" in grund and "25874.5" in grund
    assert not any(x in grund for x in ("D9", "1234567", "7654321", "irgendwas"))     # Repo und Logs sind öffentlich
