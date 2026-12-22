"""Schlusskurse, die ein Bot selbst gebucht hat, werden einmal in der Kontoaktivität nachgeprüft (suche/schluss_pruefen.py).
Alle Kontonummern sind erfunden."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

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


def test_hoechstens_vierzig_abfragen_die_neuesten_zuerst(tmp_path):
    zeiten = pd.date_range("2026-12-01", periods=50, freq="h").strftime("%Y-%m-%dT%H:%M:%S")
    lege(tmp_path, "modell-indizes", *({**ETHER, "dealId": f"D{i}", "opened_utc": "2026-11-30T00:00:00", "closed_utc": z}
                                      for i, z in enumerate(zeiten)))
    auf = sp.auftraege(tmp_path, TS)
    assert sorted(auf["modell-indizes"]) == list(range(10, 50))


def test_keine_datei_aus_dem_fuenf_minuten_lauf():
    """Schreiben zwei Läufe dieselbe trades.jsonl, scheitert das Sichern des ganzen Journals."""
    lauf5 = (ROOT / ".github/workflows/pine5m.yml").read_text(encoding="utf-8")
    from gold import zonen_bot
    from suche import gold_staffel_bot, scalper_bot
    assert all(m in lauf5 for m in ("gold.pine5m_bot", "suche.scalper_bot", "suche.gold_staffel_bot", "gold.zonen_bot"))
    dort = {b.bot_id for b in scalper_bot.BOTS} | {gold_staffel_bot.BOT_ID, zonen_bot.BOT_ID}
    assert not dort & set(sp.BOTS) and not any(b.startswith("pine") for b in sp.BOTS)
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
