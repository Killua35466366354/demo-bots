"""Tests für suche/spaetmelder_bot.py: Der Bot wählt die Fälle wie der versiegelte Test im Repo portfolio-manager
(erste NT 10-Q oder NT 10-K je Firma in 90 Tagen, Kürzel an einer großen US-Börse, über 5 Dollar, Median-Umsatz über
20 Mio. Dollar), verkauft die Aktie am ersten Handelstag nach D ab 9:30 New York, kauft US500 im gleichen Dollarwert und
schließt beide Teile am 60. Handelstag ab 15:40 New York (suche/VORAB_spaetmelder_short_bot.yaml). Er handelt nur auf
Account 1 und meldet sich bei Capital.com nur an, wenn etwas fällig ist. Alle Firmen, Kurse, Schlüssel und
Kontonummern hier sind erfunden."""
import gzip
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from suche import spaetmelder_bot as sb

ROOT = Path(__file__).resolve().parents[1]
HAUPT = "111111113150"
KONTO1 = "111111111111"
TOKEN = "geheim-tiingo-123"
EURUSD = 1.1


# --------------------------------------------------------------------------------------------------------------------
# Erfundene SEC, erfundenes Tiingo, erfundener Broker

def zeile(form, firma, cik, datum, tages=True):
    d = datum.replace("-", "") if tages else datum
    return f"{form:<17}{firma:<62}{cik:<12}{d:<12}edgar/data/{cik}/0000000000-26-000001.txt"


KOPF = ("Description:           Daily Index of EDGAR Dissemination Feed by Form Type\n"
        "Last Data Received:    Dec 4, 2026\n\n\n"
        "Form Type   Company Name                                                  CIK         Date Filed  File Name\n"
        + "-" * 141 + "\n")


def verzeichnis(zeilen, tages=True):
    return KOPF + "\n".join(zeile(*z, tages=tages) for z in zeilen) + "\n"


# Tagesverzeichnis nach Firmen (company.*.idx), Kopf wie bei der SEC über zwei Zeilen umbrochen
KOPF_FIRMA = ("Description:           Daily Index of EDGAR Dissemination Feed by Company Name\n"
              "Last Data Received:    Dec 7, 2026\n\n\n"
              f"{'Company Name':<62}Form Type   CIK\n      Date Filed  File Name\n" + "-" * 141 + "\n")


def verzeichnis_firma(zeilen):
    """Dieselben Zeilen wie verzeichnis(), nach Firma sortiert, Firma vorn."""
    z = sorted(zeilen, key=lambda x: (x[1], x[0]))
    return KOPF_FIRMA + "\n".join(
        f"{firma:<62}{form:<17}{cik:<12}{datum.replace('-', ''):<12}edgar/data/{cik}/0000000000-26-000001.txt"
        for form, firma, cik, datum in z) + "\n"


# So beantwortet die SEC unter /Archives eine Datei, die es nicht gibt (gesehen am 11.12.2026)
FEHLT = (b'<?xml version="1.0" encoding="UTF-8"?>\n<Error><Code>AccessDenied</Code><Message>Access Denied</Message>'
         b'<RequestId>X</RequestId><HostId>Y</HostId></Error>')


KARTE = {"fields": ["cik", "name", "ticker", "exchange"],
         "data": [[222, "ABC CORP", "ABC", "Nasdaq"], [222, "ABC CORP", "ABCW", "Nasdaq"],
                  [444, "BERK", "BRK.B", "NYSE"], [555, "OTC CO", "OTCC", "OTC"], [111, "OLD CO", "OLD", "NYSE"],
                  [666, "TEUER", "TEU", "NYSE"], [777, "BAM", "BAM", "NYSE"], [888, "PCT", "PCT", "Nasdaq"],
                  [999, "BILLIG", "CHEAP", "NYSE"], [1010, "DUENN", "THIN", "NYSE"]]}


class Antwort:
    def __init__(self, status, content=b"", daten=None):
        self.status_code, self.content, self._daten = status, content, daten

    def json(self):
        if self._daten is None:
            return json.loads(self.content)
        return self._daten


def tiingo_reihe(bis, preis=40.0, stueck=1_000_000, tage=45, schwanken=0.0):
    """Tageszeilen wie bei Tiingo bis einschließlich `bis` (nur Handelstage der Börse New York)."""
    out, d = [], sb._tag(bis)
    while len(out) < tage:
        if sb.handelstag(d):
            out.append({"date": f"{d.isoformat()}T00:00:00.000Z", "close": preis * (1 + schwanken * len(out)),
                        "volume": stueck, "adjClose": preis / 2, "open": preis})
        d -= timedelta(days=1)
    return out[::-1]


class Netz:
    """SEC und Tiingo zum Testen."""

    def __init__(self):
        self.quartale: dict[str, str] = {}
        self.tage: dict[str, str] = {}
        self.karte = KARTE
        self.tiingo: dict[str, list | int] = {}
        self.urls: list[str] = []
        self.tiingo_abrufe: list[tuple] = []
        self.sec_status = 200

    def __call__(self, url, headers=None, params=None, timeout=None):
        self.urls.append(url)
        if url.startswith("https://www.sec.gov/"):
            assert headers == {"User-Agent": sb.UA_SEC} and "@" in sb.UA_SEC and "kiron" not in sb.UA_SEC.lower()
            if self.sec_status != 200:
                return Antwort(self.sec_status)
            if url == sb.TICKER_URL:
                return Antwort(200, json.dumps(self.karte).encode())
            if url in self.quartale:
                return Antwort(200, gzip.compress(self.quartale[url].encode("latin-1")))
            if url in self.tage:
                return Antwort(200, self.tage[url].encode("latin-1"))
            return Antwort(403, FEHLT) if url.startswith(sb.SEC) else Antwort(404)
        assert url.startswith("https://api.tiingo.com/tiingo/daily/") and url.endswith("/prices")
        assert headers["Authorization"] == f"Token {TOKEN}"
        tic = url.split("/daily/")[1].split("/")[0]
        self.tiingo_abrufe.append((tic, params["startDate"], params["endDate"]))
        x = self.tiingo.get(tic, 404)
        if isinstance(x, int):
            return Antwort(x, b'{"detail": "Error: Ticker not found"}')
        bis = params["endDate"]
        return Antwort(200, daten=[z for z in x if params["startDate"] <= z["date"][:10] <= bis])

    def tiingo_n(self):
        return len(self.tiingo_abrufe)


class CapitalError(RuntimeError):
    pass


class Konto:
    """Capital.com zum Testen: Hauptkonto und Account 1, US500 und einige Aktien."""

    def __init__(self, frei=900.0):
        self.account_id = HAUPT
        self.frei = frei
        self.maerkte = {"US500": {"bid": 6800.0, "offer": 6800.6, "auf": True, "min": 0.01, "typ": "INDICES",
                                  "margin": 5},
                        "ABC": {"bid": 40.0, "offer": 40.05, "auf": True, "min": 1.0, "typ": "SHARES", "margin": 20}}
        self.suche = {"ABC": [{"epic": "ABC", "instrumentType": "SHARES"}, {"epic": "ABCW", "instrumentType": "SHARES"}]}
        self.pos: dict[str, dict] = {}
        self.versteckt: set[str] = set()
        self.fremd: list[dict] = []
        self.acts: dict[str, list] = {}
        self.calls: list = []
        self.refs: dict = {}
        self.nr = 0
        self.ablehnen: set[str] = set()
        self.ohne_bestaetigung: set[str] = set()
        self.anmeldungen = 0

    def accounts(self):
        return [{"accountId": HAUPT, "balance": {"available": 500.0}},
                {"accountId": KONTO1, "balance": {"balance": 1000.0, "available": self.frei}}]

    def switch_account(self, aid):
        self.calls.append(("konto", aid))
        self.account_id = aid

    def market(self, epic):
        if epic == "EURUSD":
            return {"snapshot": {"bid": EURUSD, "offer": EURUSD}}
        if epic not in self.maerkte:
            raise CapitalError(f"GET /markets/{epic} -> 404")
        m = self.maerkte[epic]
        return {"instrument": {"epic": epic, "type": m["typ"], "currency": m.get("waehrung", "USD"), "lotSize": 1,
                               "marginFactor": m["margin"], "marginFactorUnit": "PERCENTAGE"},
                "snapshot": {"bid": m["bid"], "offer": m["offer"], "decimalPlacesFactor": 2,
                             "marketStatus": "TRADEABLE" if m["auf"] else "CLOSED"},
                "dealingRules": {"minDealSize": {"value": m["min"]}, "minSizeIncrement": {"value": m["min"]},
                                 "minStopOrProfitDistance": {"unit": "PERCENTAGE", "value": 1.0}}}

    def _get(self, path, **params):
        assert path == "/markets"
        self.calls.append(("suche", params["searchTerm"]))
        return {"markets": self.suche.get(params["searchTerm"], [])}

    def positions(self):
        assert self.account_id == KONTO1, "der Bot darf nur auf Account 1 Positionen lesen"
        out = []
        for p in self.pos.values():
            if p["dealId"] in self.versteckt:
                continue
            m = self.maerkte[p["epic"]]
            out.append({"market": {"epic": p["epic"], "bid": m["bid"], "offer": m["offer"]}, "position": p})
        return out + self.fremd

    def _request(self, method, path, json=None):
        assert self.account_id == KONTO1
        assert method == "POST" and path == "/positions"
        assert "stopLevel" not in json and "profitLevel" not in json and json["guaranteedStop"] is False
        self.calls.append((method, path, json))
        self.nr += 1
        ref, deal = f"R{self.nr}", f"D{self.nr}"
        if json["epic"] in self.ablehnen:
            self.refs[ref] = {"dealStatus": "REJECTED", "reason": "RISK_CHECK"}
            return Antwort(200, daten={"dealReference": ref})
        m = self.maerkte[json["epic"]]
        level = m["bid"] if json["direction"] == "SELL" else m["offer"]
        self.pos[deal] = {"dealId": deal, "epic": json["epic"], "level": level, "size": json["size"],
                          "direction": json["direction"]}
        self.refs[ref] = {"dealStatus": "ACCEPTED", "affectedDeals": [{"dealId": deal}], "level": level}
        if json["epic"] in self.ohne_bestaetigung:
            self.versteckt.add(deal)
            raise RuntimeError("Zeitüberschreitung")
        return Antwort(200, daten={"dealReference": ref})

    def confirm(self, ref):
        return self.refs.get(ref, {"dealStatus": "ACCEPTED"})

    def close_position(self, deal_id):
        assert self.account_id == KONTO1
        self.calls.append(("DELETE", deal_id))
        p = self.pos.pop(deal_id)
        m = self.maerkte[p["epic"]]
        return {"dealStatus": "ACCEPTED", "level": m["offer"] if p["direction"] == "SELL" else m["bid"]}

    def activity(self, deal_id, since, until):
        assert until - since <= timedelta(days=1)
        return self.acts.get(deal_id, [])

    def posts(self):
        return [c for c in self.calls if c[0] == "POST"]


@pytest.fixture(autouse=True)
def _welt(monkeypatch):
    monkeypatch.setattr(sb, "vorab_ok", lambda: True)
    monkeypatch.setattr(sb, "KONTO", KONTO1)


def utc(t):
    return pd.Timestamp(t).tz_localize("UTC").to_pydatetime()


def ny(tag, uhr):
    """Uhrzeit New York als UTC für run()."""
    return utc(sb.utc_von(tag, datetime.strptime(uhr, "%H:%M").time()))


class Welt:
    """Eine erfundene Woche: Der Bot startet am Montag, 07.12.2026. ABC CORP meldet am Montag abends NT 10-Q."""

    def __init__(self, frei=900.0):
        self.netz = Netz()
        self.konto = Konto(frei)
        q4 = [("NT 10-K", "OLD CO", 111, "2026-11-16"), ("NT 10-Q", "ALT CORP", 4444, "2026-10-01"),
              ("NT 10-Q", "ABC CORP", 222, "2026-08-14"), ("NT 10-Q", "LETZTE", 1234, "2026-12-04")]
        q3 = [("NT 10-Q", "ABC CORP", 222, "2026-08-14")]
        q2 = [("NT 10-K", "NOCH ALT", 9999, "2026-04-01")]
        self.netz.quartale = {sb.url_quartal(2026, 4): verzeichnis(q4, tages=False),
                              sb.url_quartal(2026, 3): verzeichnis(q3, tages=False),
                              sb.url_quartal(2026, 2): verzeichnis(q2, tages=False)}
        self.netz.tage[sb.url_tag("2026-12-07")] = verzeichnis([
            ("10-Q", "IRGENDWER", 5, "2026-12-07"),
            ("NT 10-K", "OLD CO", 111, "2026-12-07"),        # 21 Tage nach der letzten: zählt nicht
            ("NT 10-Q", "ABC CORP", 222, "2026-12-07"),      # 115 Tage nach der letzten: zählt
            ("NT 10-Q", "NOTICK", 333, "2026-12-07"),        # ohne Kürzel
            ("NT 10-Q/A", "ABC CORP", 222, "2026-12-07"),    # Berichtigung, keine Spätmeldung
            ("NT 10-Q", "OTC CO", 555, "2026-12-07")])       # nur OTC: ohne Kürzel
        self.netz.tiingo["ABC"] = tiingo_reihe("2026-12-07")
        self.st: dict = {}
        self.logins = 0

    def client_fn(self):
        self.logins += 1
        self.konto.anmeldungen += 1
        return self.konto

    def lauf(self, jetzt, send=True, token=TOKEN, kurse_ruhen=None):
        lauf = sb.run(self.st, jetzt, send_orders=send, get=self.netz, token=token, client_fn=self.client_fn,
                      konto=KONTO1, kurse_ruhen=kurse_ruhen)
        if send:
            self.st = lauf.st
        return lauf

    def bis_paar(self):
        self.lauf(ny("2026-12-07", "10:00"))
        self.lauf(ny("2026-12-07", "21:00"))
        return self.lauf(ny("2026-12-08", "09:31"))


# --------------------------------------------------------------------------------------------------------------------
# Meldungen, 90-Tage-Regel, Kürzel und Filter wie im Test

def test_tagesverzeichnis_und_quartalsverzeichnis_lesen():
    tag = ("NT 10-Q          MUSTER CHIPS CORP                                             9000001     20261204    "
           "edgar/data/9000001/0009000001-26-000095.txt")
    quartal = ("NT 10-Q          BEISPIEL PHARMA, INC                                          900002      2026-11-06  "
               "edgar/data/900002/0009999999-26-123628.txt          ")
    text = KOPF + "\n".join([tag, quartal, zeile("NT 10-Q/A", "X", 1, "2026-12-04"), zeile("10-Q", "Y", 2, "2026-12-04"),
                             zeile("NT 10-K", "FUND 2", 1804011, "2026-12-04"), zeile("NT N-CEN", "Z", 3, "2026-12-04")])
    m = sb.meldungen_aus(text)
    assert [(x["form"], x["cik"], x["firma"], x["datum"]) for x in m] == [
        ("NT 10-Q", "9000001", "MUSTER CHIPS CORP", "2026-12-04"), ("NT 10-Q", "900002", "BEISPIEL PHARMA, INC", "2026-11-06"),
        ("NT 10-K", "1804011", "FUND 2", "2026-12-04")]


def _test_spaetmeldungen(alle):
    """spaetmeldungen() aus welt/forensik.py im Repo portfolio-manager (Commit ee1c37a), wörtlich nachgebaut."""
    nts = sorted((m for m in alle if m["form"] in ("NT 10-Q", "NT 10-K")), key=lambda m: (m["cik"], m["datum"]))
    raus, letzte = [], {}
    for m in nts:
        d = date.fromisoformat(m["datum"])
        vor = letzte.get(m["cik"])
        if vor is None or (d - vor).days >= 90:
            raus.append(m)
            letzte[m["cik"]] = d
    return raus


def test_neunzig_tage_wie_im_test_auch_tag_fuer_tag():
    rng = random.Random(3)
    alle = []
    for _ in range(3000):
        d = date(2024, 1, 1) + timedelta(days=rng.randrange(0, 900))
        alle.append({"form": rng.choice(["NT 10-Q", "NT 10-K"]), "cik": str(rng.randrange(1, 60)), "firma": "F",
                     "datum": d.isoformat()})
    soll = {(m["cik"], m["datum"]) for m in _test_spaetmeldungen(alle)}
    assert soll == {(m["cik"], m["datum"]) for m in sb.zaehlen(alle, {})}
    letzte, ist = {}, set()                                  # Tag für Tag wie im Betrieb, mit Kürzen
    for tag in sorted({m["datum"] for m in alle}):
        ist |= {(m["cik"], m["datum"]) for m in sb.zaehlen([m for m in alle if m["datum"] == tag], letzte)}
        letzte = sb.kuerzen(letzte, tag)
    assert ist == soll


def test_uhr_beginnt_nur_bei_einer_gezaehlten_meldung_neu():
    m = [{"form": "NT 10-Q", "cik": "1", "firma": "F", "datum": d} for d in
         ("2026-01-01", "2026-03-15", "2026-04-01", "2026-06-29", "2026-06-30")]        # 89 und 90 Tage
    assert [x["datum"] for x in sb.zaehlen(m, {})] == ["2026-01-01", "2026-04-01", "2026-06-30"]


def test_kuerzel_wie_im_test():
    karte = sb.ticker_karte(KARTE)
    assert karte["222"] == "ABC"                       # der erste Eintrag je CIK
    assert karte["444"] == "BRK-B"                     # Punkt wird Bindestrich
    assert "555" not in karte                          # OTC zählt nicht


def test_filter_am_tag_d():
    z = sb.tiingo_zeilen(tiingo_reihe("2026-12-07"))
    assert sb.filter_am_tag_d(z, "2026-12-07") == ("bereit", {"preis_d": 40.0, "umsatz_median_mio": 40.0})
    assert sb.filter_am_tag_d(z[:-1], "2026-12-07")[0] == "warten"                      # Kurs vom Tag D fehlt noch
    assert sb.filter_am_tag_d(z[-21:], "2026-12-07")[0] == "bereit"                      # 20 Tage vor D reichen
    assert sb.filter_am_tag_d(z[-20:], "2026-12-07")[0] == "ohne_kurse"
    billig = sb.tiingo_zeilen(tiingo_reihe("2026-12-07", preis=4.99, stueck=10_000_000))
    assert sb.filter_am_tag_d(billig, "2026-12-07")[0] == "zu_billig"
    duenn = sb.tiingo_zeilen(tiingo_reihe("2026-12-07", preis=40.0, stueck=499_000))
    assert sb.filter_am_tag_d(duenn, "2026-12-07") == ("zu_wenig_umsatz", {"preis_d": 40.0, "umsatz_median_mio": 19.96})
    # Median, nicht Mittel: ein einzelner Riesentag hebt den Umsatz nicht über die Grenze
    spitze = sb.tiingo_zeilen(tiingo_reihe("2026-12-07", stueck=400_000))
    spitze[-1]["volume"] = 100_000_000
    assert sb.filter_am_tag_d(spitze, "2026-12-07")[0] == "zu_wenig_umsatz"
    # Karfreitag 2027 (Börse zu, SEC offen): Kurs vom Donnerstag zählt
    kf = sb.tiingo_zeilen(tiingo_reihe("2027-03-25"))
    assert sb.filter_am_tag_d(kf, "2027-03-26")[0] == "bereit"


def test_kalender():
    assert sb.naechster_handelstag("2026-12-04") == date(2026, 12, 7)          # Freitag -> Montag
    assert sb.naechster_handelstag("2026-12-24") == date(2026, 12, 28)         # Weihnachten
    assert sb.naechster_handelstag("2027-03-25") == date(2027, 3, 29)          # Karfreitag
    assert sb.tag_nr("2026-12-08", 60) == date(2027, 3, 5)                      # von Hand gezählt
    assert sb.tag_nr("2026-12-08", 1) == date(2026, 12, 8)
    assert sb.handelstage("2026-12-08", "2027-03-05") == 60
    assert sb.letzter_handelstag_bis("2026-12-27") == date(2026, 12, 24)
    for d in sb.FEIERTAGE | sb.KURZE_TAGE:
        assert date.fromisoformat(d).weekday() < 5, d
    assert not sb.FEIERTAGE & sb.KURZE_TAGE
    assert {d[:4] for d in sb.FEIERTAGE} == {"2024", "2025", "2026", "2027", "2028"} and sb.KALENDER_BIS == 2028
    assert sb.utc_von("2027-03-05", sb.AUS_AB) == pd.Timestamp("2027-03-05 20:40")   # Winterzeit
    assert sb.utc_von("2027-06-01", sb.EIN_AB) == pd.Timestamp("2027-06-01 13:30")   # Sommerzeit
    assert sb.aus_uhr("2026-12-24") == sb.AUS_AB_KURZ and sb.schluss_uhr("2026-12-24").hour == 13


def test_quartale_beim_ersten_lauf():
    assert sb.quartale("2026-12-07") == [(2026, 2), (2026, 3), (2026, 4)]
    assert sb.quartale("2027-02-01") == [(2026, 3), (2026, 4), (2027, 1)]
    assert sb.url_tag("2026-12-04").endswith("/daily-index/2026/QTR4/form.20261204.idx")


def test_epic_varianten_und_groesse():
    assert sb.epic_varianten("BRK-B") == ["BRK-B", "BRK.B", "BRKB", "BRK-BUS"]
    assert sb.epic_varianten("pct") == ["PCT", "PCTUS"]
    from suche.demo_bots import Quote
    q = Quote(40.0, 40.05, True, "USD", 1.0, 1.0, 1.0, 20.0, 2, 0.0, EURUSD)
    assert sb.groesse_auf(136.0, 40.0, q) == 3.0
    assert sb.groesse_auf(10.0, 40.0, q) == 1.0                                 # mindestens die kleinste Größe
    u = Quote(6800.0, 6800.6, True, "USD", 1.0, 0.01, 0.01, 5.0, 1, 0.0, EURUSD)
    assert sb.groesse_auf(120.0, 6800.6, u) == 0.02


# --------------------------------------------------------------------------------------------------------------------
# Ablauf im Betrieb

def test_erster_lauf_liest_quartale_nur_fuer_die_90_tage_regel_und_meldet_sich_nicht_an():
    w = Welt()
    lauf = w.lauf(ny("2026-12-07", "10:00"))
    sec = w.st["sec"]
    assert sec["gesehen_bis"] == "2026-12-04" and sec["erster_lauf"]["quartale"] == ["2026Q2", "2026Q3", "2026Q4"]
    assert sec["letzte"] == {"111": "2026-11-16", "4444": "2026-10-01", "1234": "2026-12-04"}   # 14.08. ist zu alt
    assert w.st["kandidaten"] == [] and w.st["zaehler"] == {} and w.logins == 0
    assert sb.url_tag("2026-12-07") not in w.netz.urls                        # vor 20:00 New York nicht abgerufen
    assert lauf.blick["anmeldung"] == []


def test_meldung_wird_fall_und_besteht_den_filter_noch_am_abend():
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"))
    lauf = w.lauf(ny("2026-12-07", "21:00"))
    assert w.st["sec"]["gesehen_bis"] == "2026-12-07"
    (k,) = w.st["kandidaten"]
    assert (k["id"], k["form"], k["tag_d"], k["einstieg_tag"], k["status"]) == (
        "ABC 2026-12-07", "NT 10-Q", "2026-12-07", "2026-12-08", "bereit")
    assert set(k) == {"id", "ticker", "cik", "firma", "form", "tag_d", "einstieg_tag", "status", "seit"}   # nie Kurs, Umsatz
    assert w.st["zaehler"] == {"meldungen": 3, "ohne_ticker": 2}
    assert w.netz.tiingo_abrufe == [("ABC", "2026-09-28", "2026-12-07")]
    assert w.logins == 0 and TOKEN not in json.dumps(lauf.log)
    assert w.st["sec"]["letzte"]["222"] == "2026-12-07" and w.st["sec"]["letzte"]["111"] == "2026-11-16"
    w.lauf(ny("2026-12-07", "21:15"))
    assert w.netz.urls.count(sb.url_tag("2026-12-07")) == 1                     # jeder Tag nur einmal gelesen


def test_einstieg_aktie_verkaufen_und_us500_kaufen_ohne_stop():
    w = Welt()
    lauf = w.bis_paar()
    assert w.logins == 1
    (sell, buy) = [c[2] for c in w.konto.posts()]
    assert sell == {"epic": "ABC", "direction": "SELL", "size": 3.0, "guaranteedStop": False}
    assert buy == {"epic": "US500", "direction": "BUY", "size": 0.02, "guaranteedStop": False}
    (p,) = w.st["paare"]
    assert p["aktie"]["entry"] == 40.0 and p["us500"]["entry"] == 6800.6 and p["aus_tag"] == "2027-03-05"
    assert p["ziel_usd"] == pytest.approx(0.02 * 6800.3, abs=0.01)
    assert w.st["kandidaten"] == [] and w.st["zaehler"]["eroeffnet"] == 1
    (e,) = [x for x in lauf.ereignisse if x["ergebnis"] == "eroeffnet"]
    assert e["epic"] == "ABC" and e["tag_d"] == "2026-12-07"
    assert w.konto.calls[0] == ("konto", KONTO1) and w.konto.calls[-1] == ("konto", HAUPT)


def test_ohne_faelliges_meldet_sich_der_bot_nie_an():
    w = Welt()
    w.bis_paar()
    for t in (ny("2026-12-08", "10:30"), ny("2026-12-08", "15:20"), ny("2026-12-09", "03:00"),
              ny("2026-12-12", "15:45")):                                      # Samstag
        w.lauf(t)
    assert w.logins == 1
    w.lauf(ny("2026-12-08", "15:41"))                                          # täglicher Abgleich
    w.lauf(ny("2026-12-08", "15:56"))
    assert w.logins == 2 and w.st["abgleich_tag"] == "2026-12-08"


def test_ausstieg_am_60_handelstag_und_buchung_in_r():
    w = Welt()
    w.bis_paar()
    w.konto.maerkte["ABC"].update(bid=30.0, offer=30.05)
    w.konto.maerkte["US500"].update(bid=6900.0, offer=6900.6)
    w.lauf(ny("2027-03-04", "15:41"))
    assert w.st["paare"] and not [c for c in w.konto.calls if c[0] == "DELETE"]
    lauf = w.lauf(ny("2027-03-05", "15:41"))
    assert {c[1] for c in w.konto.calls if c[0] == "DELETE"} == {"D1", "D2"} and not w.konto.pos
    (t,) = lauf.fertige
    pnl = 3 * (40.0 - 30.05) + 0.02 * (6900.0 - 6800.6)
    assert t["pnl_usd"] == pytest.approx(pnl, abs=0.01) and t["r_usd"] == pytest.approx(12.0)
    assert t["handelstage"] == 60 and t["leihe_r"] == pytest.approx(0.12)
    assert t["r"] == pytest.approx(pnl / 12.0 - 0.12, abs=1e-3) and t["pnl_eur"] == pytest.approx(pnl / EURUSD, abs=0.01)
    assert t["aktie_grund"] == t["us500_grund"] == "zeit" and t["form"] == "NT 10-Q" and t["tag"] == "2026-12-08"
    assert w.st["paare"] == [] and w.st["trades"] == 1 and w.st["summe_r"] == t["r"]


def test_nach_einer_ablehnung_merkt_sich_der_bot_nichts_und_schliesst_im_naechsten_lauf():
    w = Welt()
    w.bis_paar()
    echt = w.konto.close_position
    w.konto.close_position = lambda deal_id: {"dealStatus": "REJECTED", "reason": "RISK_CHECK"}
    lauf = w.lauf(ny("2027-03-05", "15:41"))
    p, = w.st["paare"]
    assert not lauf.fertige and "schliessen_versucht" not in p["aktie"] and "schliessen_versucht" not in p["us500"]
    w.konto.close_position = echt
    (t,) = w.lauf(ny("2027-03-05", "15:56")).fertige
    assert t["aktie_grund"] == t["us500_grund"] == "zeit" and not w.konto.pos


def test_ausstieg_vor_15_40_nicht_und_am_kurzen_tag_ab_12_40():
    w = Welt()
    w.bis_paar()
    w.st["paare"][0]["aus_tag"] = "2026-12-24"
    w.lauf(ny("2026-12-24", "12:35"))
    assert not [c for c in w.konto.calls if c[0] == "DELETE"]
    w.lauf(ny("2026-12-24", "12:41"))
    assert len([c for c in w.konto.calls if c[0] == "DELETE"]) == 2


def test_gegengewicht_abgelehnt_aktie_sofort_zu_kein_trade():
    w = Welt()
    w.konto.ablehnen = {"US500"}
    lauf = w.bis_paar()
    assert [c[2]["epic"] for c in w.konto.posts()] == ["ABC", "US500"]
    assert [c for c in w.konto.calls if c[0] == "DELETE"] == [("DELETE", "D1")] and not w.konto.pos
    (a,) = lauf.abgebrochen
    assert a["pnl_usd"] == pytest.approx(3 * (40.0 - 40.05)) and lauf.fertige == []
    assert w.st["paare"] == [] and w.st["trades"] == 0 and w.st["zaehler"]["abgebrochen"] == 1


def test_ein_teil_beim_broker_weg_der_andere_wird_geschlossen():
    w = Welt()
    w.bis_paar()
    w.konto.pos.pop("D2")                                                      # US500 vom Broker geschlossen
    w.konto.acts["D2"] = [{"dateUTC": "2026-12-10T15:00:00", "source": "CLOSE_OUT", "type": "POSITION",
                           "status": "ACCEPTED", "details": {"level": 6750.0, "actions": [{"actionType": "POSITION_CLOSED"}]}}]
    lauf = w.lauf(ny("2026-12-10", "15:41"))
    (t,) = lauf.fertige
    assert t["us500_exit"] == 6750.0 and t["us500_grund"] == "beim Broker (CLOSE_OUT)" and t["aktie_grund"] == "teil_weg"
    assert t["handelstage"] == 3 and t["leihe_r"] == pytest.approx(0.006)
    assert not w.konto.pos


def test_teil_weg_ohne_schlusskurs_wird_nach_einer_stunde_geschaetzt():
    w = Welt()
    w.bis_paar()
    w.st["paare"][0]["aktie"]["kurs"] = 38.0
    w.konto.pos.pop("D1")                                                      # Aktie weg, Kontoaktivität leer
    w.lauf(ny("2026-12-10", "15:41"))
    assert w.st["paare"][0]["aktie"]["weg_seit"] and "D2" in w.konto.pos
    lauf = w.lauf(ny("2026-12-11", "09:45"))                                   # Teil weg: nächster Lauf mit offenem Markt
    (t,) = lauf.fertige
    assert t["aktie_exit"] == 38.0 and t["exit_geschaetzt"] and t["us500_grund"] == "teil_weg" and not w.konto.pos


def test_verkauf_ohne_bestaetigung_wird_uebernommen_und_nie_wiederholt():
    w = Welt()
    w.konto.ohne_bestaetigung = {"ABC"}
    lauf = w.bis_paar()
    assert [c[2]["epic"] for c in w.konto.posts()] == ["ABC"]                  # ohne Position kein Gegengewicht
    (k,) = w.st["kandidaten"]
    assert k["status"] == "ungeklaert" and any(e["event"] == "Verkauf ohne Bestätigung" for e in lauf.log)
    w.konto.versteckt.clear()
    w.konto.ohne_bestaetigung = set()
    w.lauf(ny("2026-12-08", "09:46"))
    assert [c[2]["epic"] for c in w.konto.posts()] == ["ABC", "US500"]
    (p,) = w.st["paare"]
    assert p["aktie"]["dealId"] == "D1" and p["us500"]["dealId"] == "D2" and w.st["kandidaten"] == []


def test_verkauf_ohne_bestaetigung_und_ohne_position_ist_erledigt():
    w = Welt()
    w.konto.ohne_bestaetigung = {"ABC"}
    w.bis_paar()
    w.konto.pos.clear()
    w.konto.versteckt.clear()
    lauf = w.lauf(ny("2026-12-08", "09:46"))
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["abgelehnt"] and len(w.konto.posts()) == 1


def test_kauf_us500_ohne_bestaetigung_wird_uebernommen():
    w = Welt()
    w.konto.ohne_bestaetigung = {"US500"}
    w.bis_paar()
    (p,) = w.st["paare"]
    assert p["us500"] is None and p["us500_ungeklaert"]["size"] == 0.02
    w.konto.versteckt.clear()
    w.lauf(ny("2026-12-08", "09:46"))
    (p,) = w.st["paare"]
    assert p["us500"]["dealId"] == "D2" and "us500_ungeklaert" not in p and len(w.konto.posts()) == 2


def test_kauf_us500_ohne_bestaetigung_und_ohne_position_schliesst_die_aktie():
    w = Welt()
    w.konto.ohne_bestaetigung = {"US500"}
    w.bis_paar()
    w.konto.pos.pop("D2")
    w.konto.versteckt.clear()
    lauf = w.lauf(ny("2026-12-08", "09:46"))
    assert lauf.abgebrochen and not w.konto.pos and w.st["paare"] == [] and len(w.konto.posts()) == 2


@pytest.mark.parametrize("fall", ["fremd_us500", "fremd_aktie", "pause", "vorab", "margin"])
def test_sperren(fall, monkeypatch):
    w = Welt(frei=320.0 if fall == "margin" else 900.0)
    if fall in ("fremd_us500", "fremd_aktie"):
        epic, richtung = ("US500", "SELL") if fall == "fremd_us500" else ("ABC", "BUY")
        w.konto.fremd = [{"market": {"epic": epic}, "position": {"dealId": "F1", "direction": richtung, "size": 1}}]
    if fall == "pause":
        w.st = {"pausiert": {"seit": "x", "grund": "y"}}
    if fall == "vorab":
        monkeypatch.setattr(sb, "vorab_ok", lambda: False)
    lauf = w.bis_paar()
    assert w.konto.posts() == [] and w.st["paare"] == []
    (e,) = lauf.ereignisse
    assert e["ergebnis"] == "sperre" and w.st["zaehler"]["sperre"] == 1
    if fall == "margin":
        assert "300 €" in e["text"]


def test_margin_zaehlt_das_paar_aus_demselben_lauf():
    w = Welt(frei=345.0)                                                       # 28 € und 31 € Margin
    w.netz.tage[sb.url_tag("2026-12-07")] += zeile("NT 10-K", "BERK", 444, "2026-12-07") + "\n"
    w.netz.tiingo["BRK-B"] = tiingo_reihe("2026-12-07", preis=45.0)
    w.konto.maerkte["BRK.B"] = {"bid": 45.0, "offer": 45.05, "auf": True, "min": 1.0, "typ": "SHARES", "margin": 20}
    w.konto.suche["BRK-B"] = [{"epic": "BRK.B", "instrumentType": "SHARES"}]
    lauf = w.bis_paar()
    assert [x["ergebnis"] for x in sorted(lauf.ereignisse, key=lambda x: x["ticker"])] == ["eroeffnet", "sperre"]


def test_zu_teuer_und_nicht_bei_capital():
    w = Welt()
    w.konto.maerkte["ABC"].update(bid=400.0, offer=400.4)
    lauf = w.bis_paar()
    (e,) = lauf.ereignisse
    assert e["ergebnis"] == "zu_teuer" and w.konto.posts() == []
    w = Welt()
    w.konto.suche["ABC"] = [{"epic": "ABCca", "instrumentType": "SHARES"}]
    w.konto.maerkte["ABCca"] = w.konto.maerkte.pop("ABC")
    lauf = w.bis_paar()
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["nicht_bei_capital"] and w.konto.posts() == []


def test_markt_mit_us_dahinter_und_aktie_in_anderer_waehrung():
    w = Welt()
    w.konto.suche["ABC"] = [{"epic": "ABCus", "instrumentType": "SHARES"}]
    w.konto.maerkte["ABCus"] = w.konto.maerkte.pop("ABC")
    w.bis_paar()
    assert w.konto.posts()[0][2]["epic"] == "ABCus"
    w = Welt()
    w.konto.maerkte["ABC"]["waehrung"] = "EUR"
    lauf = w.bis_paar()
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["nicht_bei_capital"]


def test_frist_markt_zu_und_verfallen():
    w = Welt()
    w.konto.maerkte["ABC"]["auf"] = False
    w.lauf(ny("2026-12-07", "10:00"))
    w.lauf(ny("2026-12-07", "21:00"))
    w.lauf(ny("2026-12-08", "09:31"))
    assert w.st["kandidaten"][0]["warte"] == "ABC bei Capital.com noch zu"
    w.lauf(ny("2026-12-08", "10:14"))
    lauf = w.lauf(ny("2026-12-08", "10:16"))
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["verfallen"] and w.konto.posts() == []
    assert w.logins == 2                                                       # nach 10:15 keine Anmeldung mehr


def test_kurs_vom_tag_d_fehlt_bis_zur_frist():
    w = Welt()
    w.netz.tiingo["ABC"] = tiingo_reihe("2026-12-04")
    w.lauf(ny("2026-12-07", "10:00"))
    w.lauf(ny("2026-12-07", "21:00"))
    w.lauf(ny("2026-12-07", "21:15"))                                          # erst nach einer Stunde wieder
    assert w.netz.tiingo_n() == 1 and "noch nicht bei Tiingo" in w.st["kandidaten"][0]["warte"]
    w.lauf(ny("2026-12-07", "22:01"))
    assert w.netz.tiingo_n() == 2
    lauf = w.lauf(ny("2026-12-08", "10:16"))
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["ohne_kurse"] and w.logins == 0


def test_tiingo_kennt_die_aktie_nicht_und_ohne_schluessel():
    w = Welt()
    del w.netz.tiingo["ABC"]
    w.lauf(ny("2026-12-07", "10:00"))
    lauf = w.lauf(ny("2026-12-07", "21:00"))
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["ohne_kurse"]
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"), token="")
    w.lauf(ny("2026-12-07", "21:00"), token="")
    assert w.netz.tiingo_n() == 0 and "TIINGO_TOKEN" in w.st["kandidaten"][0]["warte"]


def test_tiingo_hoechstens_zehn_je_lauf_und_45_je_stunde():
    w = Welt()
    viele = [("NT 10-Q", f"FIRMA {i}", 5000 + i, "2026-12-07") for i in range(60)]
    w.netz.karte = {"fields": KARTE["fields"], "data": [[5000 + i, "F", f"T{i}", "NYSE"] for i in range(60)]}
    w.netz.tage[sb.url_tag("2026-12-07")] = verzeichnis(viele)
    for i in range(60):
        w.netz.tiingo[f"T{i}"] = tiingo_reihe("2026-12-07", stueck=10)        # zu wenig Umsatz
    w.lauf(ny("2026-12-07", "10:00"))
    w.lauf(ny("2026-12-07", "21:00"))
    assert w.netz.tiingo_n() == sb.TIINGO_JE_LAUF
    for m in (1, 2, 3, 4, 5, 6):
        w.lauf(ny("2026-12-07", "21:00") + timedelta(minutes=m))
    stunde = pd.Timestamp(ny("2026-12-07", "21:00")).strftime("%Y-%m-%dT%H")
    assert w.netz.tiingo_n() == sb.TIINGO_JE_STUNDE == w.st["tiingo"]["n_stunde"] and w.st["tiingo"]["stunde"] == stunde
    w.lauf(ny("2026-12-07", "22:00") + timedelta(minutes=1))
    assert w.netz.tiingo_n() == sb.TIINGO_JE_STUNDE + sb.TIINGO_JE_LAUF
    assert w.st["zaehler"]["zu_wenig_umsatz"] == sb.TIINGO_JE_STUNDE + sb.TIINGO_JE_LAUF


def test_tiingo_fehler_wird_einmal_gemeldet():
    w = Welt()
    w.netz.tiingo["ABC"] = 500
    w.lauf(ny("2026-12-07", "10:00"))
    a = w.lauf(ny("2026-12-07", "21:00"))
    b = w.lauf(ny("2026-12-07", "21:15"))
    assert [e["event"] for e in a.log].count("Tiingo nicht lesbar") == 1
    assert "Tiingo nicht lesbar" not in [e["event"] for e in b.log] and w.st["kandidaten"][0]["status"] == "kurse"


def test_sec_feiertag_wird_uebersprungen_und_fehler_gemeldet():
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"))
    w.st["sec"]["gesehen_bis"] = "2026-11-10"
    w.netz.tage[sb.url_tag("2026-11-12")] = verzeichnis([])                   # 11.11. Veterans Day: kein Verzeichnis
    w.lauf(ny("2026-11-12", "21:00"))
    assert w.st["sec"]["gesehen_bis"] == "2026-11-12"
    w2 = Welt()
    w2.netz.sec_status = 403
    lauf = w2.lauf(ny("2026-12-07", "10:00"))
    assert any(e["event"] == "SEC nicht lesbar" for e in lauf.log) and "SEC nicht lesbar seit" in sb.status(w2.st)
    assert not any(e["event"] == "SEC nicht lesbar" for e in w2.lauf(ny("2026-12-07", "10:15")).log)


def test_verzeichnis_nach_firmen_gibt_dieselben_meldungen_wie_nach_form():
    zeilen = [("NT 10-K", "ZETA FUND, L.P.", 1804011, "2026-12-07"), ("NT 10-Q", "ABC CORP", 222, "2026-12-07"),
              ("NT 10-Q/A", "ABC CORP", 222, "2026-12-07"), ("10-Q", "IRGENDWER", 5, "2026-12-07"),
              ("NT 10-Q", "A" * 61, 77, "2026-12-07"), ("NT 10-K", "ABC CORP", 222, "2026-12-07"),
              ("NT N-CEN", "FONDS", 3, "2026-12-07"), ("SC 13D", "13D HOLDING", 9, "2026-12-07")]
    nach_form = sorted(zeilen, key=lambda x: (x[0], x[1]))
    a = sb.meldungen_aus(verzeichnis(nach_form))
    b = sb.meldungen_aus_firmen(verzeichnis_firma(zeilen))
    assert a == b and len(a) == 4 and [m["form"] for m in a] == ["NT 10-K", "NT 10-K", "NT 10-Q", "NT 10-Q"]
    assert sb.zaehlen(a, {}) == sb.zaehlen(b, {})          # gleiche Reihenfolge, also auch gleiche 90-Tage-Regel
    assert sb.url_tag("2026-12-07", "company").endswith("/daily-index/2026/QTR4/company.20261207.idx")


def test_fehlt_das_verzeichnis_nach_form_liest_er_das_nach_firmen():
    """Ab 07.12.2026 gab es bei der SEC nur noch company.*.idx. Der Bot las bis zum 11.12. nichts mehr."""
    w = Welt()
    tag = w.netz.tage.pop(sb.url_tag("2026-12-07"))
    zeilen = [("NT 10-Q", "ABC CORP", 222, "2026-12-07"), ("NT 10-K", "OLD CO", 111, "2026-12-07")]
    assert "ABC CORP" in tag
    w.netz.tage[sb.url_tag("2026-12-07", "company")] = verzeichnis_firma(zeilen)
    w.lauf(ny("2026-12-07", "10:00"))
    lauf = w.lauf(ny("2026-12-07", "21:00"))
    gelesen = [e for e in lauf.log if e["event"] == "Tagesverzeichnis gelesen"]
    assert gelesen and gelesen[0]["datei"] == "company.idx" and gelesen[0]["mit_kuerzel"] == ["ABC"]
    assert w.st["sec"]["gesehen_bis"] == "2026-12-07" and "fehler" not in w.st["sec"]
    assert [k["id"] for k in w.st["kandidaten"]] == ["ABC 2026-12-07"]
    w.lauf(ny("2026-12-08", "09:31"))
    assert [(c[2]["epic"], c[2]["direction"]) for c in w.konto.posts()] == [("ABC", "SELL"), ("US500", "BUY")]


def test_fehlende_datei_ist_kein_fehler_eine_sperre_schon():
    w = Welt()
    tag = w.netz.tage.pop(sb.url_tag("2026-12-07"))
    w.lauf(ny("2026-12-07", "10:00"))
    assert all(e["event"] != "SEC nicht lesbar" for e in w.lauf(ny("2026-12-07", "20:05")).log)   # noch nicht da
    assert "fehler" not in w.st["sec"] and w.st["sec"]["gesehen_bis"] == "2026-12-04"
    w.netz.tage[sb.url_tag("2026-12-07")] = tag                                # um 22:02 New York da
    w.lauf(ny("2026-12-07", "22:15"))
    assert w.st["sec"]["gesehen_bis"] == "2026-12-07" and w.st["kandidaten"][0]["ticker"] == "ABC"
    sperre = Welt()
    alt = sperre.netz.__call__

    def gesperrt(url, **kw):
        if url.startswith(sb.SEC + "/daily-index/"):
            return Antwort(403, b"<html>Your Request Originates from an Undeclared Automated Tool</html>")
        return alt(url, **kw)
    sperre.netz = gesperrt
    sperre.lauf(ny("2026-12-07", "10:00"))
    lauf = sperre.lauf(ny("2026-12-07", "21:00"))
    assert [e["fehler"] for e in lauf.log if e["event"] == "SEC nicht lesbar"] == ["SEC form.20261207.idx -> 403"]


def test_alarm_wenn_die_sec_zu_lange_nicht_lesbar_ist_oder_tage_fehlen(monkeypatch):
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"))
    w.netz.sec_status = 403
    w.lauf(ny("2026-12-07", "21:00"))
    assert "alarm" not in w.st and w.st["sec"]["fehler"]["seit"].startswith("2026-12-08T02")
    lauf = w.lauf(ny("2026-12-09", "10:00"))                  # 26 Std. vorbei
    assert w.st["alarm"].startswith("SEC seit 2026-12-08T02") and sb.status(w.st).startswith("Alarm: SEC seit")
    assert [e["event"] for e in lauf.log].count("Alarm") == 1
    assert "Alarm" not in [e["event"] for e in w.lauf(ny("2026-12-09", "10:15")).log]     # nur einmal ins Log
    w.netz.sec_status = 200
    lauf = w.lauf(ny("2026-12-09", "21:00"))
    assert "alarm" not in w.st and "Alarm vorbei" in [e["event"] for e in lauf.log]
    assert w.st["sec"]["gesehen_bis"] == "2026-12-07"          # 08.12. und 09.12. gibt es im Test nicht
    # Ohne Fehler, aber ohne Dateien: ab 3 ungelesenen Handelstagen vor heute
    stumm = Welt()
    stumm.lauf(ny("2026-12-07", "10:00"))
    stumm.netz.tage.clear()
    stumm.lauf(ny("2026-12-10", "10:00"))                     # 07., 08., 09. fehlen
    assert stumm.st["alarm"].startswith("Tagesverzeichnis der SEC seit 2026-12-04 nicht gelesen (3 Handelstage)")
    vorher = Welt()
    vorher.lauf(ny("2026-12-07", "10:00"))
    vorher.netz.tage.clear()
    vorher.lauf(ny("2026-12-09", "23:00"))                    # 07. und 08. fehlen: noch kein Alarm
    assert "alarm" not in vorher.st


def test_alarm_wenn_ein_fall_wartet_und_tiingo_ausfaellt():
    w = Welt()
    w.netz.tiingo["ABC"] = 500
    w.lauf(ny("2026-12-07", "10:00"))
    w.lauf(ny("2026-12-07", "21:00"))                          # der Fall kommt, Tiingo antwortet mit 500
    w.lauf(ny("2026-12-07", "23:45"))
    assert "alarm" not in w.st and w.st["tiingo"]["fehler_seit"].startswith("2026-12-08T02:00")
    lauf = w.lauf(ny("2026-12-08", "00:00"))                   # 3 Stunden ohne Kurse
    assert w.st["alarm"] == "Tiingo seit 2026-12-08T02:00 UTC nicht lesbar (Tiingo 500), ein Fall wartet auf Kurse"
    assert sb.status(w.st).startswith("Alarm: Tiingo seit") and [e["event"] for e in lauf.log].count("Alarm") == 1
    assert "Alarm" not in [e["event"] for e in w.lauf(ny("2026-12-08", "00:15")).log]     # nur einmal ins Log
    w.netz.tiingo["ABC"] = tiingo_reihe("2026-12-07")
    lauf = w.lauf(ny("2026-12-08", "00:30"))                   # wieder lesbar, der Fall geht normal weiter
    assert "alarm" not in w.st and {"Tiingo wieder lesbar", "Alarm vorbei"} <= {e["event"] for e in lauf.log}
    assert w.st["kandidaten"][0]["status"] == "bereit" and "fehler_seit" not in w.st["tiingo"]


def test_alarm_von_tiingo_endet_mit_dem_fall_und_zaehlt_nicht_fuer_den_naechsten():
    w = Welt()
    w.netz.tiingo["ABC"] = 500
    w.lauf(ny("2026-12-07", "10:00"))
    w.lauf(ny("2026-12-07", "21:00"))
    w.lauf(ny("2026-12-08", "09:00"))
    assert w.st["alarm"].startswith("Tiingo seit")
    lauf = w.lauf(ny("2026-12-08", "10:16"))                   # Frist vorbei: kein Fall wartet mehr
    assert [e["ergebnis"] for e in lauf.ereignisse] == ["ohne_kurse"] and "alarm" not in w.st
    w.lauf(ny("2026-12-08", "10:30"))
    assert "fehler" not in w.st["tiingo"] and "fehler_seit" not in w.st["tiingo"]
    w.netz.tage[sb.url_tag("2026-12-08")] = verzeichnis([("NT 10-Q", "TEUER", 666, "2026-12-08")])
    w.netz.tiingo["TEU"] = 500
    w.lauf(ny("2026-12-08", "21:00"))                          # neuer Fall, neuer Ausfall: die Uhr beginnt neu
    assert w.st["kandidaten"][0]["ticker"] == "TEU" and "alarm" not in w.st


def test_kurse_von_tiingo_stehen_in_keiner_datei(tmp_path, monkeypatch, capsys):
    """Von der Meldung bis zum Ausstieg, bestanden, zu billig und zu wenig Umsatz: Weder die Dateien im Journal noch die
    Ausgabe des Laufs (öffentlich bei GitHub) nennen einen Kurs oder Umsatz von Tiingo."""
    kurse = {"ABC": 41.2357, "CHEAP": 3.1379, "THIN": 47.9153}
    w = Welt()
    w.netz.tage[sb.url_tag("2026-12-07")] = verzeichnis([("NT 10-Q", "ABC CORP", 222, "2026-12-07"),
                                                         ("NT 10-Q", "BILLIG", 999, "2026-12-07"),
                                                         ("NT 10-Q", "DUENN", 1010, "2026-12-07")])
    stueck = {"ABC": 1_000_003, "CHEAP": 1_000_003, "THIN": 100_003}
    for t, preis in kurse.items():
        w.netz.tiingo[t] = tiingo_reihe("2026-12-07", preis=preis, stueck=stueck[t])
    j, karte = tmp_path / "spaetmelder-short", tmp_path / "spaetmelder-short.json"
    echt = sb.run

    def ein_lauf(state, jetzt, **k):
        return echt(w.st, uhr[0], get=w.netz, client_fn=w.client_fn, konto=KONTO1, token=TOKEN, kurse_ruhen=None)
    monkeypatch.setattr(sb, "run", ein_lauf)
    monkeypatch.setattr(sb, "JDIR", j)
    monkeypatch.setattr(sb, "schreiben", lambda lauf, _s=sb.schreiben: _s(lauf, j, karte))
    ausgabe = ""
    for tag, zeit in (("2026-12-07", "10:00"), ("2026-12-07", "21:00"), ("2026-12-08", "09:31"),
                      ("2027-03-05", "15:41")):
        uhr = [ny(tag, zeit)]
        if tag == "2027-03-05":                                                # die SEC-Tage dazwischen sind hier egal
            w.st["sec"]["gesehen_bis"] = "2027-03-04"
        assert sb.main([]) == 0
        w.st = json.loads((j / "state.json").read_text(encoding="utf-8"))
        ausgabe += capsys.readouterr().out
    faelle = [json.loads(z) for z in (j / "ereignisse.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {f["ticker"]: f["ergebnis"] for f in faelle} == {
        "ABC": "eroeffnet", "CHEAP": "zu_billig", "THIN": "zu_wenig_umsatz"}
    assert len((j / "trades.jsonl").read_text(encoding="utf-8").splitlines()) == 1
    alles = ausgabe + "".join(f.read_text(encoding="utf-8") for f in [*j.iterdir(), karte])
    for t, preis in kurse.items():
        assert str(preis) not in alles and f"{preis:.2f}" not in alles
        assert str(round(preis * stueck[t] / 1e6, 2)) not in alles
    assert "preis_d" not in alles and "umsatz_median" not in alles


def test_abrufe_bei_tiingo_ruhen_ohne_alarm_und_ohne_trade():
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"), kurse_ruhen="Pause")
    for tag, uhr in (("2026-12-07", "21:00"), ("2026-12-08", "01:00"), ("2026-12-08", "09:31")):
        lauf = w.lauf(ny(tag, uhr), kurse_ruhen="Pause")
        (k,) = w.st["kandidaten"]                              # der Fall wird weiter gelesen und gezählt
        assert k["status"] == "kurse" and k["warte"] == "Pause" and "alarm" not in w.st
    lauf = w.lauf(ny("2026-12-08", "10:16"), kurse_ruhen="Pause")
    assert [(e["ergebnis"], e["text"].endswith("(Pause)")) for e in lauf.ereignisse] == [("ohne_kurse", True)]
    assert w.netz.tiingo_n() == 0 and w.logins == 0 and w.konto.posts() == []


def test_ein_offenes_paar_schliesst_auch_wenn_die_abrufe_ruhen():
    w = Welt()
    w.bis_paar()
    w.st["paare"][0]["aus_tag"] = "2026-12-09"
    lauf = w.lauf(ny("2026-12-09", "15:41"), kurse_ruhen="Pause")
    assert len(lauf.fertige) == 1 and w.st["paare"] == []


def test_im_betrieb_ruhen_die_abrufe_bis_eine_neue_quelle_versiegelt_ist():
    """Der freie Zugang von Tiingo erlaubt kein Speichern (Bedingungen vom 03.12.2026). Wer die Quelle wechselt, braucht
    eine neue Regeldatei und ändert diesen Test zusammen mit KURSE_RUHEN."""
    assert sb.KURSE_RUHEN
    netz = Welt()
    lauf = sb.run({}, ny("2026-12-07", "21:00"), get=netz.netz, token=TOKEN, client_fn=netz.client_fn, konto=KONTO1)
    assert lauf.kurse_ruhen == sb.KURSE_RUHEN
    assert sb.KURSE_RUHEN in sb.cockpit(lauf.st, [], {})["hinweis"]


def test_alarm_ohne_tiingo_schluessel_nur_wenn_ein_fall_wartet():
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"), token="")
    assert "alarm" not in w.st                                 # kein Fall, kein Alarm
    w.lauf(ny("2026-12-07", "21:00"), token="")
    assert w.st["alarm"].startswith("kein Tiingo-Schlüssel (Secret TIINGO_TOKEN)")
    w.lauf(ny("2026-12-07", "21:15"))
    assert "alarm" not in w.st


def test_kein_alarm_wenn_tiingo_den_kurs_nur_noch_nicht_hat():
    w = Welt()
    w.netz.tiingo["ABC"] = tiingo_reihe("2026-12-04")          # so bei Aktien, die nicht mehr an der Börse sind
    w.lauf(ny("2026-12-07", "10:00"))
    for tag, uhr in (("2026-12-07", "21:00"), ("2026-12-08", "01:00"), ("2026-12-08", "10:00")):
        w.lauf(ny(tag, uhr))
        assert "alarm" not in w.st and "noch nicht bei Tiingo" in w.st["kandidaten"][0]["warte"]


def test_main_endet_mit_fehler_bei_alarm(monkeypatch, capsys):
    class FakeLauf:
        log, fertige, ereignisse, blick = [], [], [], {}
        st = {"alarm": "SEC seit 2026-12-08T01:02 UTC nicht lesbar", "sec": {}}
    monkeypatch.setattr(sb, "run", lambda *a, **k: FakeLauf())
    monkeypatch.delenv("TIINGO_TOKEN", raising=False)
    assert sb.main(["--dry-run"]) == 1
    FakeLauf.st = {"sec": {}}
    assert sb.main(["--dry-run"]) == 0
    assert "Alarm: SEC seit" in capsys.readouterr().err


def test_kuerzel_liste_fehlt_dann_bleibt_der_tag_ungelesen():
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"))
    w.netz.karte = None
    alt = w.netz.__call__

    def ohne_karte(url, **kw):
        if url == sb.TICKER_URL:
            return Antwort(404)
        return alt(url, **kw)
    w.netz = ohne_karte
    w.lauf(ny("2026-12-07", "21:00"))
    assert w.st["sec"]["gesehen_bis"] == "2026-12-04" and "222" not in w.st["sec"]["letzte"]
    assert w.st["kandidaten"] == [] and w.st["zaehler"] == {}


def test_trockenlauf_sendet_nichts():
    w = Welt()
    w.lauf(ny("2026-12-07", "10:00"))
    w.lauf(ny("2026-12-07", "21:00"))
    lauf = w.lauf(ny("2026-12-08", "09:31"), send=False)
    assert w.konto.posts() == [] and any(e["event"] == "würde verkaufen und US500 kaufen" for e in lauf.log)
    w.bis_paar()
    w.st["paare"][0]["aus_tag"] = "2026-12-09"
    w.lauf(ny("2026-12-09", "15:41"), send=False)
    assert not [c for c in w.konto.calls if c[0] == "DELETE"]


def test_nie_auf_dem_hauptkonto_und_nie_ohne_konto():
    for konto in ("", HAUPT):
        w = Welt()
        w.lauf(ny("2026-12-07", "10:00"))
        w.lauf(ny("2026-12-07", "21:00"))
        lauf = sb.run(w.st, ny("2026-12-08", "09:31"), get=w.netz, token=TOKEN, client_fn=w.client_fn, konto=konto)
        assert any(e["event"] == "kein Konto" for e in lauf.log) and w.konto.posts() == [] and w.logins == 0


def test_pause_ab_minus_25_r():
    w = Welt()
    w.bis_paar()
    w.st["summe_r"] = -24.0
    w.konto.maerkte["ABC"].update(bid=50.0, offer=50.05)                      # -2,5 R für den Short
    w.st["paare"][0]["aus_tag"] = "2026-12-09"
    w.lauf(ny("2026-12-09", "15:41"))
    assert w.st["pausiert"] and w.st["summe_r"] < sb.PAUSE_R


# --------------------------------------------------------------------------------------------------------------------
# Journal, Cockpit, Regeln, Workflow

def test_schreiben(tmp_path):
    w = Welt()
    lauf = w.bis_paar()
    j, c = tmp_path / "spaetmelder-short", tmp_path / "spaetmelder-short.json"
    assert sb.schreiben(lauf, j, c)
    leer = sb.run(w.st, ny("2026-12-08", "10:30"), get=w.netz, token=TOKEN, client_fn=w.client_fn, konto=KONTO1)
    assert not sb.schreiben(leer, j, c)                                      # nichts Neues, nichts geschrieben
    karte = json.loads(c.read_text(encoding="utf-8"))
    assert karte["bot"] == "spaetmelder-short" and karte["konto"] == "Account 1"
    assert karte["offen"][0]["ticker"] == "ABC" and karte["offen"][0]["aus_tag"] == "2027-03-05"
    assert karte["zusammenfassung"]["urteil"].startswith("läuft (0 von 40") and "bestanden, aber knapp" in karte["backtest"]
    assert karte["vorab"] == "suche/VORAB_spaetmelder_short_bot.yaml" and karte["zaehler"]["eroeffnet"] == 1
    assert (j / "ereignisse.jsonl").exists() and (j / "log.jsonl").exists()
    for f in [c, *j.iterdir()]:
        text = f.read_text(encoding="utf-8")
        assert KONTO1 not in text and TOKEN not in text, f
    for fremd in ("konten.json", "gold-staffel.json", "scalp-us100.json", "vix-sprung.json"):
        with pytest.raises(RuntimeError):
            sb.schreiben(lauf, j, tmp_path / fremd)


def test_r_jetzt_und_status():
    w = Welt()
    w.bis_paar()
    w.konto.maerkte["ABC"].update(bid=36.0, offer=36.0)
    w.lauf(ny("2026-12-08", "15:41"))
    p = w.st["paare"][0]
    assert sb.r_jetzt(p) == pytest.approx((3 * 4.0 + 0.02 * (6800.0 - 6800.6)) / 12.0, abs=0.01)
    assert sb.status(w.st).startswith("1 Paar offen, nächster Ausstieg ABC am 2027-03-05")


def test_bewertung():
    tr = [{"r": 1.0, "form": "NT 10-Q", "pnl_eur": 2}] * 25 + [{"r": -1.0, "form": "NT 10-K", "pnl_eur": -2}] * 15
    b = sb.bewertung(tr)
    assert b["trades"] == 40 and b["pf_r"] == pytest.approx(25 / 15, abs=1e-3) and b["urteil"].startswith("bestanden")
    assert b["je_form"] == {"NT 10-Q": {"trades": 25, "summe_r": 25.0}, "NT 10-K": {"trades": 15, "summe_r": -15.0}}
    assert sb.bewertung([{"r": -1.0}] * 15)["urteil"].startswith("Zwischencheck")
    assert sb.bewertung([{"r": 0.1}] * 39 + [{"r": -10.0}])["urteil"].startswith("durchgefallen")


def test_konto_wird_nach_dem_namen_gefunden():
    daten = {"konten": [{"id": "…1111", "name": "Account 1"}, {"id": "…2222", "name": "Account 2"}],
             "frei": [KONTO1, "999999992222"]}
    assert sb.konto_id(daten) == KONTO1
    assert sb.konto_id({"konten": [{"id": "…1111", "name": "Account 2"}], "frei": [KONTO1]}) == ""


def test_echtes_konto_ist_account_1_der_mitnutzer_und_nie_das_hauptkonto(monkeypatch):
    monkeypatch.undo()
    from suche import gold_praezise_bot, gold_staffel_bot, mitnutzer, nachlegen_bot, scalper_bot
    assert sb.KONTO and not sb.KONTO.endswith(sb.HAUPT_ENDUNG)
    assert sb.KONTO == scalper_bot.KONTO == gold_staffel_bot.KONTO
    b = {x["bot"]: x for x in mitnutzer.bots()}["spaetmelder-short"]
    assert b["konto_name"] == "Account 1" and b["neu"] and b["konto"] == sb.KONTO
    andere = {x["bot"] for x in mitnutzer.bots() if x["konto"] == sb.KONTO} - {"spaetmelder-short"}
    assert andere == {"gold-staffel", "gold-praezise", "nachlegen", "scalp-de40", "scalp-j225", "scalp-us100"}
    assert scalper_bot.BOTS and all(x.epic not in ("US500",) for x in scalper_bot.BOTS)
    assert gold_staffel_bot.EPIC != "US500" and gold_praezise_bot.BOT.maerkte == ("GOLD",)
    kopien = nachlegen_bot.bb.lade_regel(nachlegen_bot.VORAB)["mitglieder"].values()
    assert "US500" not in {m for x in kopien for m in x["maerkte"]}             # das Paar verkauft und kauft US500, dort legt niemand nach


def test_regeln_sind_versiegelt_und_passen_zum_code(monkeypatch):
    monkeypatch.undo()
    assert sb.vorab_ok(), "suche/VORAB_spaetmelder_short_bot.yaml braucht seine Prüfsumme im Protokoll"
    vorab = sb.VORAB.read_text(encoding="utf-8")
    assert sb.KONTO not in vorab and "Account 1" in vorab and TOKEN not in vorab
    for wort in ("ee1c37a", "8,35", "2,31", "0,0444", "Holm-p 0,0504", "Bartov", "11:42 UTC", "11:54 UTC",
                 "Ja, Demo-Bot bauen", "Ja, ich hole den Schlüssel", "49 der 56", "59 der 66", "VORAB_wechsel",
                 "VORAB_aufstieg_alle", "abgebrochen.jsonl", "Kein Stop"):
        assert wort in vorab, wort
    import yaml
    r = yaml.safe_load(vorab)["spaetmelder_short_bot"]
    assert r["bot"] == sb.BOT_ID and r["ereignis"]["formulare"] == list(sb.FORMS)
    assert r["ereignis"]["doppelte_tage"] == sb.DOPPELT_TAGE
    f = r["filter_am_tag_d"]
    assert (f["preis_min_usd"], f["umsatz_median_min_usd"], f["tage_umsatz"]) == (sb.PREIS_MIN, sb.UMSATZ_MIN,
                                                                                   sb.TAGE_UMSATZ)
    e = r["einstieg"]
    assert (e["ab_new_york"], e["bis_new_york"]) == (f"{sb.EIN_AB:%H:%M}", f"{sb.EIN_BIS:%H:%M}")
    assert e["us500_einheiten"] == sb.US500_EINHEITEN and e["max_faktor"] == sb.MAX_FAKTOR
    assert e["frei_bleibt_eur"] == sb.FREI_BLEIBT_EUR and len(e["sperren"]) == 4
    a = r["ausstieg"]
    assert a["handelstage"] == sb.HALTEN and "15:40" in a["zeit"] and "12:40" in a["zeit"]
    assert r["r"]["einheit_prozent"] / 100 == sb.R_ANTEIL
    assert r["r"]["leihe_prozent_je_5_handelstage"] / 100 == sb.LEIHE_JE_5 and r["pause_r"] == sb.PAUSE_R
    assert r["test"]["faelle_2024_26"] == 66


def test_ablauf_im_workflow():
    wf = (ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8")
    teil = wf.split("- name: Short nach Spätmeldung (Account 1)")[1].split("- name:")[0]
    assert "python -m pytest -q tests/test_spaetmelder_bot.py" in teil and "touch .tests-ok/spaetmelder" in teil
    assert "python -m suche.spaetmelder_bot --dry-run" in teil and "continue-on-error: true" in teil
    assert "TIINGO_TOKEN: ${{ secrets.TIINGO_TOKEN }}" in teil and "CAPITAL_API_KEY: ${{ secrets.CAPITAL_API_KEY }}" in teil
    assert "id: spaetmelder" in teil


def test_kein_netz_ausser_sec_und_tiingo():
    quelle = Path(sb.__file__).read_text(encoding="utf-8")
    assert "yahoo" not in quelle.lower() and "Mozilla" not in quelle
    assert sb.UA_SEC == "demo-bots-spaetmelder contact@example.org"
    assert "print(self.token" not in quelle and "TIINGO_TOKEN" in quelle


def test_zeitstempel_utc():
    assert pd.Timestamp(ny("2026-12-08", "09:31")).tz_convert(None) == pd.Timestamp("2026-12-08 14:31")
    assert datetime(2026, 12, 8, 14, 31, tzinfo=timezone.utc) == ny("2026-12-08", "09:31")
