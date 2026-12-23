"""Eine Anmeldung für alle Bots eines Laufs (23.12.2026, gold/bot/capital.py, Umgebung CAPITAL_SITZUNG).

Der Broker hier führt wie Capital.com je Sitzung ein aktives Konto und nimmt höchstens 20 Anmeldungen in 5 Minuten an.
Alles erfunden, kein Netz."""
import json
import os
from pathlib import Path

import pytest
import yaml

from gold.bot import capital
from gold.bot.capital import CapitalClient, CapitalError, CapitalRateLimit

ROOT = Path(__file__).resolve().parent.parent
KONTEN = ("haupt", "k1", "k2")


class Resp:
    def __init__(self, status=200, payload=None, headers=None):
        self.status_code, self.ok, self.text = status, status < 400, ""
        self.payload, self.headers = payload or {}, headers or {}

    def json(self):
        return self.payload


class Broker:
    def __init__(self, uhr):
        self.uhr, self.sitzungen, self.anmeldungen, self.orders, self.anfragen = uhr, {}, [], [], []
        self.put_kaputt = False             # der Wechsel klappt beim Broker, aber die Antwort kommt nie an
        self.nennt_konto = True

    def request(self, method, url, headers=None, json=None, **kw):
        pfad = url.split("/api/v1")[1]
        self.anfragen.append((method, pfad))
        if (method, pfad) == ("POST", "/session"):
            if sum(self.uhr.t - t < 300 for t in self.anmeldungen) >= 20:
                return Resp(429)
            self.anmeldungen.append(self.uhr.t)
            cst = f"cst{len(self.anmeldungen)}"
            self.sitzungen[cst] = {"konto": "haupt", "token": "t0"}
            return Resp(payload={"currentAccountId": "haupt"}, headers={"CST": cst, "X-SECURITY-TOKEN": "t0"})
        s = self.sitzungen.get(headers.get("CST"))
        if s is None or s["token"] != headers.get("X-SECURITY-TOKEN"):
            return Resp(401)
        if (method, pfad) == ("PUT", "/session"):
            if json["accountId"] == s["konto"]:
                return Resp(400)
            s["konto"] = json["accountId"]
            if self.put_kaputt:
                raise ConnectionError("keine Antwort")
            s["token"] = f"t-{s['konto']}-{len(self.anfragen)}"                     # neues Token nach jedem Wechsel
            return Resp(headers={"X-SECURITY-TOKEN": s["token"]})
        if (method, pfad) == ("DELETE", "/session"):
            del self.sitzungen[headers["CST"]]
            return Resp()
        if (method, pfad) == ("GET", "/session"):
            return Resp(payload={"accountId": s["konto"]} if self.nennt_konto else {})
        if (method, pfad) == ("POST", "/positions"):
            self.orders.append(s["konto"])
            return Resp(payload={"dealReference": "r"})
        return Resp(payload={"dealStatus": "ACCEPTED"})


class Uhr:
    t = 1_000_000.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += s


@pytest.fixture
def welt(monkeypatch, tmp_path):
    uhr = Uhr()
    monkeypatch.setattr(capital, "time", uhr)
    datei = tmp_path / "sitzung.json"
    monkeypatch.setenv("CAPITAL_SITZUNG", str(datei))
    return Broker(uhr), uhr, datei


def bot(broker, konto, schluessel="k", abstand=3):
    """Ein Bot wie im 15-Minuten-Lauf: anmelden, auf sein Konto, Order, zurück, abmelden."""
    c = CapitalClient(schluessel, "i", "p", session=broker)
    try:
        c.login()
        vorher = c.account_id
        c.switch_account(konto)
        c.open_position("GOLD", "BUY", 0.5)
        c.switch_account(vorher)
    finally:
        try:
            c.logout()
        except CapitalError:
            pass
        broker.uhr.t += abstand
    return c


def test_ohne_die_datei_ist_die_21_anmeldung_zu_viel(welt, monkeypatch):
    """So scheiterte die Gold-Staffel am 23.12.2026 seit 04:03 UTC in jedem dritten Lauf."""
    broker, _, datei = welt
    monkeypatch.delenv("CAPITAL_SITZUNG")
    for i in range(20):
        bot(broker, KONTEN[i % 3])
    with pytest.raises(CapitalRateLimit):
        bot(broker, "k1")
    assert not datei.exists() and broker.sitzungen == {}, "ohne CAPITAL_SITZUNG schließt jeder Bot seine Sitzung wie bisher"


def test_dreissig_bots_brauchen_eine_anmeldung_und_jeder_handelt_auf_seinem_konto(welt):
    broker, _, datei = welt
    konten = [KONTEN[i % 3] for i in range(30)]
    for k in konten:
        bot(broker, k)
    assert len(broker.anmeldungen) == 1 and broker.orders == konten
    assert ("DELETE", "/session") not in broker.anfragen
    d = json.loads(datei.read_text())
    assert d["konto"] == "haupt" and next(iter(broker.sitzungen.values()))["konto"] == "haupt"
    assert oct(os.stat(datei).st_mode & 0o777) == "0o600" and '"p"' not in datei.read_text()


def test_auch_ein_bot_der_nicht_zurueckwechselt_gibt_das_startkonto_weiter(welt):
    broker, _, _ = welt
    c = CapitalClient("k", "i", "p", session=broker)
    c.login()
    c.switch_account("k2")
    c.logout()
    c = CapitalClient("k", "i", "p", session=broker)
    assert c.login() == {"currentAccountId": "haupt"} and c.account_id == "haupt"
    c.open_position("GOLD", "BUY", 0.5)
    assert broker.orders == ["haupt"] and len(broker.anmeldungen) == 1


def test_nach_einem_wechsel_ohne_antwort_wird_nichts_weitergegeben(welt):
    """Der Broker steht dann vielleicht schon auf dem anderen Konto. Der nächste Bot darf davon nie erben."""
    broker, _, datei = welt
    broker.put_kaputt = True
    with pytest.raises(ConnectionError):
        bot(broker, "k1")
    assert not datei.exists()
    broker.put_kaputt = False
    bot(broker, "haupt")
    assert broker.orders == ["haupt"] and len(broker.anmeldungen) == 2


def test_nach_einem_wechsel_ohne_antwort_gilt_kein_konto_als_aktiv(welt, monkeypatch):
    """Sonst täte der nächste Wechsel auf das alte Konto nichts, und der Bot läse und handelte auf dem falschen. So könnte
    das Gold-Bündel nach buendel9 (gleiches Konto, gleiche Anmeldung) seine Kopien nicht finden."""
    broker, _, _ = welt
    monkeypatch.delenv("CAPITAL_SITZUNG")
    c = CapitalClient("k", "i", "p", session=broker)
    c.login()
    c.switch_account("k1")
    broker.put_kaputt = True
    with pytest.raises(ConnectionError):
        c.switch_account("haupt")
    broker.put_kaputt = False
    assert c.account_id is None, "die Bots handeln nur, wenn ihr Konto als aktiv gilt"
    c.switch_account("k1")
    c.open_position("GOLD", "BUY", 0.5)
    assert broker.orders == ["k1"]


def test_scheitert_der_weg_zurueck_wird_die_sitzung_geschlossen(welt):
    broker, _, datei = welt
    c = CapitalClient("k", "i", "p", session=broker)
    c.login()
    c.switch_account("k1")
    broker.put_kaputt = True
    c.logout()
    assert not datei.exists() and broker.sitzungen == {} and broker.anfragen[-1] == ("DELETE", "/session")


def test_ein_abgestuerzter_bot_hinterlaesst_keine_sitzung(welt):
    broker, _, datei = welt
    bot(broker, "k1")
    c = CapitalClient("k", "i", "p", session=broker)
    c.login()                               # nimmt die Datei an sich und kommt nie zu logout
    c.switch_account("k2")
    assert not datei.exists()
    bot(broker, "k1")
    assert broker.orders == ["k1", "k1"] and len(broker.anmeldungen) == 2


@pytest.mark.parametrize("fall", ["alt", "beendet", "anderer Schlüssel", "kaputt", "aus der Zukunft", "ohne Token",
                                  "anderes Konto aktiv", "Broker nennt kein Konto"])
def test_sonst_meldet_sich_der_bot_selbst_an(welt, fall, capsys):
    broker, uhr, datei = welt
    assert capital.SITZUNG_HOECHSTENS < 600, "bei Capital.com gilt eine Sitzung nur 10 Minuten"
    bot(broker, "k1")
    d = json.loads(datei.read_text())
    schluessel = "k"
    if fall == "alt":
        uhr.t += capital.SITZUNG_HOECHSTENS
    elif fall == "beendet":
        broker.sitzungen.clear()
    elif fall == "anderer Schlüssel":
        schluessel = "k9"
    elif fall == "kaputt":
        datei.write_text("{")
    elif fall == "aus der Zukunft":
        datei.write_text(json.dumps({**d, "zeit": uhr.t + 60}))
    elif fall == "ohne Token":
        datei.write_text(json.dumps({**d, "tokens": {}}))
    elif fall == "anderes Konto aktiv":
        next(iter(broker.sitzungen.values()))["konto"] = "k1"
    else:
        broker.nennt_konto = False
    bot(broker, "k2", schluessel)
    assert broker.orders == ["k1", "k2"] and len(broker.anmeldungen) == 2
    text = capsys.readouterr().out
    assert not any(t in text for t in ("cst1", "t0", "haupt")), "nie ein Token oder Konto im öffentlichen Log"


def test_ist_die_datei_nicht_schreibbar_laeuft_alles_wie_bisher(welt, monkeypatch, tmp_path):
    broker, _, _ = welt
    monkeypatch.setenv("CAPITAL_SITZUNG", str(tmp_path / "gibt" / "es" / "nicht.json"))
    bot(broker, "k1")
    bot(broker, "k2")
    assert broker.orders == ["k1", "k2"] and len(broker.anmeldungen) == 2 and broker.sitzungen == {}


def test_ohne_die_umgebung_sind_alle_anfragen_wie_vorher(welt, monkeypatch):
    """Für den Gold-Bot und den 5-Minuten-Lauf ändert sich nichts, auch wenn zufällig eine Datei herumliegt."""
    broker, _, datei = welt
    bot(broker, "k1")
    for wert in (None, "", "  "):
        if wert is None:
            monkeypatch.delenv("CAPITAL_SITZUNG")
        else:
            monkeypatch.setenv("CAPITAL_SITZUNG", wert)
        broker.anfragen.clear()
        bot(broker, "k2")
        assert broker.anfragen == [("POST", "/session"), ("PUT", "/session"), ("POST", "/positions"),
                                   ("GET", "/confirms/r"), ("PUT", "/session"), ("DELETE", "/session")]
    assert datei.exists()


def test_der_letzte_schritt_meldet_ab_und_loescht_die_datei(welt, monkeypatch):
    broker, _, datei = welt
    assert capital.sitzung_schliessen(broker) == "keine gemeinsame Sitzung offen" and broker.anfragen == []
    bot(broker, "k1")
    assert len(broker.sitzungen) == 1
    assert capital.sitzung_schliessen(broker) == "gemeinsame Sitzung abgemeldet"
    assert broker.sitzungen == {} and not datei.exists() and broker.anfragen[-1] == ("DELETE", "/session")
    bot(broker, "k1")
    broker.sitzungen.clear()
    assert "nicht abgemeldet (CapitalError)" in capital.sitzung_schliessen(broker) and not datei.exists()
    datei.write_text("{")
    assert "unlesbar" in capital.sitzung_schliessen(broker) and not datei.exists()
    monkeypatch.delenv("CAPITAL_SITZUNG")
    assert capital.sitzung_schliessen(broker) == "keine gemeinsame Sitzung offen"


def test_nur_der_15_minuten_lauf_teilt_sich_die_sitzung():
    """Die Datei liegt außerhalb des Repos (kein Commit, kein Cache). Gold-Bot und 5-Minuten-Lauf bleiben wie bisher."""
    hier = {}
    for f in (ROOT / ".github" / "workflows").glob("*.yml"):
        text = f.read_text(encoding="utf-8")
        if "CAPITAL_SITZUNG" in text:
            hier[f.name] = next(iter(yaml.safe_load(text)["jobs"].values()))["env"]["CAPITAL_SITZUNG"]
            assert text.count(hier[f.name]) == 1, "sonst nirgends im Workflow, auch nicht im Cache"
    assert list(hier) == ["demo-bots.yml"] and hier["demo-bots.yml"].startswith("/tmp/")
    lauf = yaml.safe_load((ROOT / ".github/workflows/demo-bots.yml").read_text(encoding="utf-8"))["jobs"]["run"]
    schritte = lauf["steps"]
    namen = [s.get("name") for s in schritte]
    ab = namen.index("Gemeinsame Sitzung schließen")
    letzter_bot = max(i for i, s in enumerate(schritte) if "CAPITAL_API_KEY" in (s.get("env") or {}))
    assert schritte[ab]["if"] == "${{ always() }}" and ab > letzter_bot, "erst wenn kein Bot mehr kommt"
    assert "CAPITAL_SITZUNG" not in os.environ      # tests/conftest.py: Kein Test nimmt einem Bot die Sitzung weg
