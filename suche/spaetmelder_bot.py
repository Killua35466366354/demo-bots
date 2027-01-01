"""Short nach Spätmeldung (Bot spaetmelder-short), live auf einem Capital.com-DEMOKONTO. Nie echtes Geld.

    python -m suche.spaetmelder_bot              # ein Lauf: Meldungen lesen, Kurse prüfen, Paare öffnen und führen
    python -m suche.spaetmelder_bot --dry-run    # nur rechnen und zeigen, keine Order

Kirons Wunsch vom 06.12.2026 10:28 UTC, Firmen zu shorten, die sehr stark fallen werden, und das auch in den
Trading-Bots zu nutzen. Seine Wahl 11:42 UTC "Ja, Demo-Bot bauen" und 11:54 UTC "Ja, ich hole den Schlüssel" (Tiingo).
Regeln und Urteil stehen in suche/VORAB_spaetmelder_short_bot.yaml, Prüfsumme im Protokoll vor dem ersten Trade. Ohne
passende Prüfsumme öffnet der Bot nichts. Grundlage ist der versiegelte Test im Repo portfolio-manager
(welt/VORAB_forensik_spaetmeldung.yaml, Commit ee1c37a, Hypothese H2, Gruppe "liquide", 60 Handelstage).

Regel (wie im Test):
- Meldet eine Firma bei der SEC, dass ihr Quartals- oder Jahresbericht zu spät kommt (NT 10-Q oder NT 10-K), zählt je
  Firma nur die erste solche Meldung in 90 Kalendertagen. Tag D ist das Datum der Meldung im Verzeichnis der SEC.
- Die Aktie braucht ein Kürzel an Nasdaq, NYSE, NYSE American oder CBOE, am Tag D einen Schluss von mindestens 5 Dollar
  und in den 20 Handelstagen bis D im Median mindestens 20 Mio. Dollar Umsatz am Tag.
- Dann verkauft der Bot die Aktie am ersten Handelstag nach D (ab 9:30 bis 10:15 New York) und kauft gleich danach
  US500 im gleichen Dollarwert. Kein Stop, kein Ziel. Am 60. Handelstag (der Einstiegstag ist Tag 1) schließt er
  beide Teile ab 15:40 New York zum Markt.

Live-Ausführung:
- Meldungen aus dem Tagesverzeichnis der SEC (daily-index, form.<JJJJMMTT>.idx), abgerufen ab 20:00 New York am Tag
  selbst. Beim allerersten Lauf liest er die Quartalsverzeichnisse (full-index) der laufenden und der zwei vorigen
  Quartale, nur für die 90-Tage-Regel. Kürzel aus company_tickers_exchange.json der SEC vom Tag der Prüfung.
- Kurse und Umsätze von Tiingo (Tageskurse, nicht bereinigt, Schlüssel im Secret TIINGO_TOKEN). Der freie Zugang
  erlaubt 50 Abrufe in der Stunde, darum höchstens TIINGO_JE_LAUF Abrufe je Lauf. Fehlt der Kurs vom Tag D noch,
  fragt er nach einer Stunde wieder, bis zum Ende der Einstiegsfrist.
- Seit dem PR vom 31.12.2026 ruhen die Abrufe bei Tiingo (KURSE_RUHEN), bis es eine Kursquelle gibt, die das Speichern erlaubt.
  Kurs und Umsatz einer Aktie stehen nie in einer Datei des Repos und nie im Protokoll des Laufs.
- Bei Capital.com meldet er sich nur an, wenn etwas fällig ist: ein Einstieg in seiner Frist, ein Ausstieg, ein Teil,
  der beim Broker fehlt, eine Order ohne Bestätigung oder der tägliche Abgleich ab 15:40 New York.
- Nur Account 1, den er mit der Gold-Staffel und den Scalpern auf DAX, Nikkei und Nasdaq teilt (andere Märkte). Die
  Kontonummer findet er nach dem Namen über journal/konten.json (suche/mitnutzer.konto_nach_name). Er kennt seine
  Positionen an der Deal-ID. Liegt eine fremde Position auf derselben Aktie oder auf US500, öffnet er nichts.
- Ab -25 R seit Start nichts Neues mehr (Sicherung), zurück nur mit Kirons Entscheidung.
- Er schreibt nur journal/spaetmelder-short/ und journal/spaetmelder-short.json.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import gzip
import json
import os
import re
import statistics
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from gold import short_bot as sb
from suche import modell_indizes_bot as mb
from suche import rueckblick as rb
from suche import schluss as belegt_pruefung

ROOT = Path(__file__).resolve().parent.parent
BOT_ID = "spaetmelder-short"
NAME = "Short nach Spätmeldung (Aktie gegen US500)"
KONTO_NAME = "Account 1"              # geteilt mit gold-staffel (Gold) und den Scalpern auf DE40, J225, US100
HAUPT_ENDUNG = sb.HAUPT_ENDUNG        # Hauptkonto des Gold-Bots, hier nie handeln
US500 = "US500"
FORMS = ("NT 10-Q", "NT 10-K")
BOERSEN = ("Nasdaq", "NYSE", "NYSE American", "CBOE")
DOPPELT_TAGE = 90
PREIS_MIN = 5.0
UMSATZ_MIN = 20_000_000.0
TAGE_UMSATZ = 20
HALTEN = 60                           # Handelstage, der Einstiegstag ist Tag 1
US500_EINHEITEN = 0.02                # Zielwert der Aktie = 0,02 mal US500-Kurs (etwa 135 Dollar)
MAX_FAKTOR = 2.5                      # die kleinste Größe darf den Zielwert höchstens so weit übersteigen
FREI_BLEIBT_EUR = 300.0               # so viel freies Geld bleibt nach dem Paar mindestens (für die Mitnutzer)
R_ANTEIL = 0.10                       # 1 R = 10 % des Dollarwerts der Aktie bei Einstieg
LEIHE_JE_5 = 0.001                    # Leihgebühr des Tests: 0,10 % je 5 Handelstage
SCHLUSS_ABSTAND = 0.10                # ein bestätigter Schlusskurs darf so weit (Anteil) vom Kurs des Laufs liegen
PAUSE_R = -25.0
URTEIL_NACH, URTEIL_PF = 40, 1.2      # suche/VORAB_wechsel.yaml
ZWISCHEN_NACH, ZWISCHEN_PF = 15, 0.6
EIN_AB, EIN_BIS = time(9, 30), time(10, 15)
AUS_AB, AUS_AB_KURZ = time(15, 40), time(12, 40)
ZU, ZU_KURZ = time(16, 0), time(13, 0)
INDEX_AB = time(20, 0)                # das Tagesverzeichnis eines Tages frühestens ab 20:00 New York abrufen
QUARTALE_ERSTER_LAUF = 3              # laufendes und die zwei vorigen Quartale
TAGE_JE_LAUF = 10                     # höchstens so viele Tagesverzeichnisse je Lauf (nach einem Ausfall)
TIINGO_JE_LAUF, TIINGO_JE_STUNDE, TIINGO_JE_TAG, TIINGO_SYMBOLE_MONAT = 10, 45, 900, 480
TIINGO_VORLAUF_TAGE = 70              # so viele Kalendertage vor D fragt der Bot Kurse ab (gut 45 Handelstage)
TIINGO_WARTEN = pd.Timedelta(hours=1)  # fehlt der Kurs vom Tag D noch, fragt er erst nach dieser Zeit wieder
# Der freie Zugang von Tiingo erlaubt seit den Bedingungen vom 03.12.2026 (https://www.tiingo.com/tos, 1.6(a), 1.6(c))
# kein dauerhaftes Speichern mehr, auch nicht von Ergebnissen, die aus den Kursen gerechnet sind. Der Bot muss aber bis
# zum Einstieg am nächsten Tag behalten, ob ein Fall den Filter bestanden hat. Darum fragt er Tiingo nicht mehr, solange
# hier ein Grund steht. Fälle liest und zählt er weiter, sie enden als ohne_kurse, wie es die Regeldatei für fehlende
# Kurse vorsieht. Eine neue Quelle braucht eine neue versiegelte Regeldatei, erst dann wird das hier None.
KURSE_RUHEN: str | None = "Kursquelle wird gewechselt, bis dahin keine neuen Trades"
SCHLUSS_WARTEN = pd.Timedelta(hours=1)     # so lange sucht er den Schlusskurs beim Broker, dann schätzt er
UA_SEC = "demo-bots-spaetmelder contact@example.org"
SEC = "https://www.sec.gov/Archives/edgar"
TICKER_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
TIINGO_URL = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"
NY = ZoneInfo(rb.NY)
VORAB = ROOT / "suche" / "VORAB_spaetmelder_short_bot.yaml"
KEY = "VORAB_spaetmelder_short_bot sha256 "
JDIR = ROOT / "journal" / "spaetmelder-short"
COCKPIT = ROOT / "journal" / "spaetmelder-short.json"
FREMDE_DATEIEN = sb.GOLD_BOT_DATEIEN + ("konten.json", "r6-bots.json", "gold-staffel.json", "scalp-de40.json",
                                        "scalp-j225.json", "scalp-us100.json", "vix-sprung.json",
                                        "modell-indizes.json", "williams-us.json", "vergleich.json")
ZEILE = re.compile(r"^(.{12})(.*?)\s+(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\S+)\s*$")   # Quartalsverzeichnis
ZEILE_TAG = re.compile(r"^(.{12})(.*?)\s+(\d+)\s+(\d{8})\s+(\S+)\s*$")          # Tagesverzeichnis
ZEILE_FIRMA = re.compile(r"^(.*?)\s+(\d+)\s+(\d{8})\s+(\S+)\s*$")   # Tagesverzeichnis nach Firmen, ab Spalte Form
# Eine Datei, die es (noch) nicht gibt, beantwortet die SEC unter /Archives mit 403 und dieser Fehlermeldung ihres
# Speichers, nicht mit 404. Eine Sperre der SEC sieht anders aus und bleibt ein Fehler.
SEC_FEHLT = (b"<Code>AccessDenied</Code>", b"<Code>NoSuchKey</Code>")
# Alarm (Lauf endet mit Fehler, die Wache meldet nach 3 Läufen): SEC über 26 Std. nicht lesbar oder mindestens 3
# Handelstage vor heute ungelesen. Gefunden am 11.12.2026: Ab 07.12. gab es form.*.idx nicht mehr, der Bot war drei
# Tage blind, ohne dass es auffiel.
ALARM_STUNDEN = 26
ALARM_TAGE = 3
# Dazu Tiingo (seit 22.12.2026): Wartet ein Fall auf Kurse, hat er nur die Nacht bis 10:15 New York. Darum meldet der Bot
# schon nach 3 Stunden ohne lesbare Antwort und sofort, wenn der Schlüssel fehlt. Ohne wartenden Fall fragt er Tiingo
# nicht und meldet nichts.
ALARM_TIINGO_STUNDEN = 3
# Börse New York: ganze Feiertage und verkürzte Tage (Schluss 13:00) 2024 bis 2028. 2024 bis 2026 braucht nur die
# Gegenprobe gegen den Test. Ab 2029 fehlt der Kalender, der Bot meldet das im Cockpit.
FEIERTAGE = frozenset([
    "2024-01-01", "2024-01-15", "2024-02-19", "2024-03-29", "2024-05-27", "2024-06-19", "2024-07-04", "2024-09-02",
    "2024-11-28", "2024-12-25",
    "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26", "2025-06-19", "2025-07-04",
    "2025-09-01", "2025-11-27", "2025-12-25",
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07",
    "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06",
    "2027-11-25", "2027-12-24",
    "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04", "2028-09-04", "2028-11-23",
    "2028-12-25"])
KURZE_TAGE = frozenset(["2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03", "2025-11-28", "2025-12-24",
                        "2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24"])
KALENDER_BIS = 2028
SEITE = {"aktie": "Verkauf", "us500": "Kauf"}
REGEL = ("Short nach Spätmeldung: Nach der ersten Meldung NT 10-Q oder NT 10-K einer Firma in 90 Tagen verkauft der "
         "Bot die Aktie (über 5 Dollar, Median-Umsatz der 20 Tage bis D über 20 Mio. Dollar) am ersten Handelstag "
         "danach ab 9:30 New York und kauft US500 im gleichen Dollarwert. Etwa 135 Dollar je Aktie, kein Stop, kein "
         "Ziel. Beide Teile schließt er am 60. Handelstag ab 15:40 New York.")
TEST = ("Test im Repo portfolio-manager bestanden, aber knapp (welt/VORAB_forensik_spaetmeldung.yaml, H2): 66 Fälle "
        "2024 bis November 2026, Short gegen SPY nach Kosten im Mittel +8,35 %, Median +8,36 %, 67 % im Plus, "
        "Gewinnfaktor 2,31, Holm-p 0,0444. Bei Capital.com 59 der 66 Fälle, dort im Mittel +6,85 %, Gewinnfaktor 1,98. "
        "2015 bis 2023 nur +0,94 %, Gewinnfaktor 1,11, kein sicherer Vorteil. Nach suche/VORAB_bewertung_2024_26.yaml "
        "nicht bestanden, weil unter 100 Trades. Nachtrag vom 23.12.2026: Mit sieben Fällen von Firmen, die inzwischen "
        "übernommen sind, +7,3 %, Gewinnfaktor 2,15, Holm-p 0,056, also knapp nicht bestanden. Etwa 2 Fälle im Monat.")


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von Account 1 aus journal/konten.json, gesucht nach dem Namen (suche/mitnutzer.py
    konto_nach_name). Leer, wenn es das Konto dort nicht genau einmal gibt. Die Nummer wird nie abgetippt und nie
    ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


def _sha(text: str) -> str:
    from suche.runde1 import sha256_text
    return sha256_text(text)


def vorab_ok() -> bool:
    """Ist die Regeldatei des Bots versiegelt? Nur dann öffnet der Bot etwas."""
    from suche.runde1 import journal_lines, last_value
    if not VORAB.exists():
        return False
    return last_value(journal_lines(), KEY) == _sha(VORAB.read_text(encoding="utf-8"))


_num = sb._num


# --------------------------------------------------------------------------------------------------------------------
# Kalender der Börse New York

def _tag(x) -> date:
    return x if isinstance(x, date) and not isinstance(x, datetime) else date.fromisoformat(str(x)[:10])


def handelstag(d) -> bool:
    d = _tag(d)
    return d.weekday() < 5 and d.isoformat() not in FEIERTAGE


def naechster_handelstag(d) -> date:
    """Der erste Handelstag NACH d."""
    x = _tag(d) + timedelta(days=1)
    while not handelstag(x):
        x += timedelta(days=1)
    return x


def letzter_handelstag_bis(d) -> date:
    x = _tag(d)
    while not handelstag(x):
        x -= timedelta(days=1)
    return x


def tag_nr(start, n: int) -> date:
    """Der n-te Handelstag ab start (start ist ein Handelstag und Tag 1)."""
    x, k = _tag(start), 1
    while k < n:
        x += timedelta(days=1)
        if handelstag(x):
            k += 1
    return x


def handelstage(von, bis) -> int:
    """Handelstage von `von` bis einschließlich `bis`."""
    a, b = _tag(von), _tag(bis)
    n = 0
    while a <= b:
        n += handelstag(a)
        a += timedelta(days=1)
    return n


def utc_von(tag, uhr: time) -> pd.Timestamp:
    """Uhrzeit New York an diesem Tag als UTC (ohne Zeitzone, wie alle Zeiten des Bots)."""
    t = datetime.combine(_tag(tag), uhr, tzinfo=NY)
    return pd.Timestamp(t.astimezone(timezone.utc).replace(tzinfo=None))


def ny_von(t: pd.Timestamp) -> datetime:
    return pd.Timestamp(t).tz_localize("UTC").tz_convert(NY).to_pydatetime()


def schluss_uhr(d) -> time:
    return ZU_KURZ if _tag(d).isoformat() in KURZE_TAGE else ZU


def aus_uhr(d) -> time:
    return AUS_AB_KURZ if _tag(d).isoformat() in KURZE_TAGE else AUS_AB


# --------------------------------------------------------------------------------------------------------------------
# Meldungen der SEC (ohne Netz, testbar)

def meldungen_aus(text: str) -> list[dict]:
    """NT 10-Q und NT 10-K aus einem Verzeichnis der SEC (Tages- oder Quartalsverzeichnis, sortiert nach Formular).
    Die Form steht in den ersten 12 Zeichen, wie im Test."""
    raus = []
    for zeile in text.splitlines():
        form = zeile[:12].strip()
        if form not in FORMS:
            continue
        m = ZEILE_TAG.match(zeile) or ZEILE.match(zeile)
        if not m:
            continue
        datum = m.group(4)
        if "-" not in datum:
            datum = f"{datum[:4]}-{datum[4:6]}-{datum[6:]}"
        raus.append({"form": form, "cik": str(int(m.group(3))), "firma": m.group(2).strip(), "datum": datum,
                     "datei": m.group(5)})
    return raus


def meldungen_aus_firmen(text: str) -> list[dict]:
    """Dasselbe aus dem Tagesverzeichnis nach Firmen (company.<JJJJMMTT>.idx). Es hat dieselben Zeilen wie form.*.idx,
    nur nach Firma sortiert und mit der Firma vorn. Die Spalte der Form steht in der Kopfzeile. Sortiert nach Form,
    damit die Reihenfolge der von form.*.idx gleicht (dort nach Form, dann Firma)."""
    raus, spalte = [], None
    for zeile in text.splitlines():
        if spalte is None:
            if zeile.startswith("Company Name") and "Form Type" in zeile:
                spalte = zeile.index("Form Type")
            continue
        m = ZEILE_FIRMA.match(zeile[spalte:])
        if not m or m.group(1).strip() not in FORMS:
            continue
        d = m.group(3)
        raus.append({"form": m.group(1).strip(), "cik": str(int(m.group(2))), "firma": zeile[:spalte].strip(),
                     "datum": f"{d[:4]}-{d[4:6]}-{d[6:]}", "datei": m.group(4)})
    return sorted(raus, key=lambda x: x["form"])


def zaehlen(meldungen: list[dict], letzte: dict[str, str]) -> list[dict]:
    """Die erste Spätmeldung je Firma (CIK) in 90 Kalendertagen, wie spaetmeldungen() im Test. `letzte` (CIK -> Datum
    der letzten gezählten Meldung) wird fortgeschrieben. Die Uhr beginnt nur bei einer gezählten Meldung neu."""
    raus = []
    for m in sorted(meldungen, key=lambda x: (x["datum"], x["cik"])):     # stabil: Reihenfolge im Verzeichnis
        vor = letzte.get(m["cik"])
        if vor is None or (_tag(m["datum"]) - _tag(vor)).days >= DOPPELT_TAGE:
            raus.append(m)
            letzte[m["cik"]] = m["datum"]
    return raus


def kuerzen(letzte: dict[str, str], bis) -> dict[str, str]:
    """Nur Meldungen, die für die 90-Tage-Regel noch zählen können."""
    grenze = _tag(bis) - timedelta(days=DOPPELT_TAGE)
    return {cik: d for cik, d in letzte.items() if _tag(d) > grenze}


def ticker_karte(daten: dict) -> dict[str, str]:
    """CIK -> Kürzel, nur Nasdaq, NYSE, NYSE American und CBOE, der erste Eintrag je CIK, Punkt wird Bindestrich (wie
    ticker_karte() im Test)."""
    felder = daten.get("fields") or ["cik", "name", "ticker", "exchange"]
    i_cik, i_tic, i_b = felder.index("cik"), felder.index("ticker"), felder.index("exchange")
    karte: dict[str, str] = {}
    for zeile in daten.get("data") or []:
        cik, tic, boerse = str(zeile[i_cik]), zeile[i_tic], zeile[i_b]
        if boerse in BOERSEN and cik not in karte and tic:
            karte[cik] = str(tic).replace(".", "-")
    return karte


def quartale(heute, n: int = QUARTALE_ERSTER_LAUF) -> list[tuple[int, int]]:
    """Das laufende und die n-1 vorigen Quartale, älteste zuerst."""
    d = _tag(heute)
    j, q = d.year, (d.month - 1) // 3 + 1
    out = []
    for _ in range(n):
        out.append((j, q))
        j, q = (j, q - 1) if q > 1 else (j - 1, 4)
    return out[::-1]


def url_tag(d, art: str = "form") -> str:
    """Tagesverzeichnis der SEC, sortiert nach Form ("form") oder nach Firma ("company")."""
    d = _tag(d)
    return f"{SEC}/daily-index/{d.year}/QTR{(d.month - 1) // 3 + 1}/{art}.{d:%Y%m%d}.idx"


def url_quartal(j: int, q: int) -> str:
    return f"{SEC}/full-index/{j}/QTR{q}/form.gz"


# --------------------------------------------------------------------------------------------------------------------
# Kurse von Tiingo und der Filter am Tag D (ohne Netz, testbar)

def tiingo_zeilen(daten) -> list[dict]:
    """Tageszeilen von Tiingo: Datum, Schluss und Stückzahl, beide nicht bereinigt."""
    raus = []
    for z in daten or []:
        c, v = _num(z.get("close")), _num(z.get("volume"))
        if c is None or c <= 0 or not z.get("date"):
            continue
        raus.append({"tag": str(z["date"])[:10], "close": c, "volume": v or 0.0})
    return sorted(raus, key=lambda z: z["tag"])


def filter_am_tag_d(zeilen: list[dict], tag_d) -> tuple[str, dict]:
    """Der Filter des Tests am Tag D: (Ergebnis, Angaben). Ergebnis ist warten (Kurs vom letzten Handelstag bis D fehlt
    noch), ohne_kurse, zu_billig, zu_wenig_umsatz oder bereit. Preis ist der Schluss am letzten Handelstag bis D,
    Umsatz der Median von Schluss mal Stückzahl der 20 Handelstage bis D. Der Test verlangte 20 Tage vor D."""
    d = _tag(tag_d)
    soll = letzter_handelstag_bis(d).isoformat()
    bis = [z for z in zeilen if z["tag"] <= d.isoformat()]
    if not bis or bis[-1]["tag"] != soll:
        return "warten", {"letzter_kurs": bis[-1]["tag"] if bis else None, "soll": soll}
    if len(bis) < TAGE_UMSATZ + 1:
        return "ohne_kurse", {"zeilen": len(bis)}
    preis = bis[-1]["close"]
    umsatz = statistics.median(z["close"] * z["volume"] for z in bis[-TAGE_UMSATZ:])
    info = {"preis_d": round(preis, 4), "umsatz_median_mio": round(umsatz / 1e6, 2)}
    if preis < PREIS_MIN:
        return "zu_billig", info
    if umsatz < UMSATZ_MIN:
        return "zu_wenig_umsatz", info
    return "bereit", info


# --------------------------------------------------------------------------------------------------------------------
# Markt bei Capital.com und Größe

def epic_varianten(ticker: str) -> list[str]:
    """Kürzel, mit Punkt statt Bindestrich, ohne Bindestrich, mit "US" dahinter (groß geschrieben verglichen)."""
    t = ticker.upper()
    out = []
    for e in (t, t.replace("-", "."), t.replace("-", ""), t + "US"):
        if e not in out:
            out.append(e)
    return out


def finde_markt(client, ticker: str) -> tuple[str, dict] | None:
    """Die Aktie bei Capital.com: Suche nach dem Kürzel, Typ SHARES, Währung USD, Epic gleich einer der Varianten. Nur
    lesen. Findet die Suche nichts Passendes, fragt der Bot die Varianten einzeln ab."""
    varianten = epic_varianten(ticker)
    gefunden: list[str] = []
    try:
        for m in client._get("/markets", searchTerm=ticker).get("markets") or []:
            epic = str(m.get("epic") or "")
            if epic.upper() in varianten and m.get("instrumentType", "SHARES") == "SHARES" and epic not in gefunden:
                gefunden.append(epic)
    except Exception as err:                # noqa: BLE001 - dann nur die einzelnen Abfragen
        print(f"Suche nach {ticker} bei Capital.com nicht lesbar: {err}")
    gefunden.sort(key=lambda e: varianten.index(e.upper()))
    for epic in gefunden + [v for v in varianten if v not in {g.upper() for g in gefunden}]:
        try:
            markt = client.market(epic)
        except Exception:                   # noqa: BLE001 - diesen Epic gibt es nicht
            continue
        inst = markt.get("instrument") or {}
        if str(inst.get("type") or "SHARES") == "SHARES" and str(inst.get("currency") or "") == "USD":
            return str(inst.get("epic") or epic), markt
    return None


def groesse_auf(wert: float, preis: float, q) -> float:
    """Größe für diesen Dollarwert, auf die Schrittweite des Brokers gerundet, mindestens die kleinste Größe."""
    lot = q.lot or 1.0
    step = q.size_step or q.min_size or 1.0
    n = round(wert / (preis * lot) / step) if preis > 0 else 0
    return round(max(n * step, q.min_size or step), 8)


def pf(r) -> float | None:
    return rb.pf(np.asarray(r, dtype=float)) if len(r) else None


def bewertung(trades: list[dict]) -> dict:
    r = [float(t["r"]) for t in trades]
    n = len(r)
    g = pf(r)
    if n >= URTEIL_NACH:
        erste = r[:URTEIL_NACH]
        ok = (pf(erste) or 0) >= URTEIL_PF and sum(erste) > 0
        text = ("bestanden nach 40 Trades, Kiron entscheidet über den nächsten Schritt" if ok else
                "durchgefallen nach 40 Trades, Vorschlag an Kiron: stoppen oder neue Regeln mit neuem Vorab")
    elif n >= ZWISCHEN_NACH and (g or 0) < ZWISCHEN_PF:
        text = f"Zwischencheck nach {n} Trades: Gewinnfaktor unter {ZWISCHEN_PF}, Vorschlag an Kiron: stoppen"
    else:
        text = f"läuft ({n} von {URTEIL_NACH} Trades)"
    je_form: dict = {}
    for t in trades:
        x = je_form.setdefault(t.get("form") or "?", {"trades": 0, "summe_r": 0.0})
        x["trades"] += 1
        x["summe_r"] = round(x["summe_r"] + float(t["r"]), 3)
    return {"trades": n, "pf_r": None if g is None else round(float(min(g, 999.0)), 3),
            "summe_r": round(float(sum(r)), 2), "trefferquote": round(sum(x > 0 for x in r) / n, 3) if n else None,
            "summe_eur": round(float(sum(float(t.get("pnl_eur") or 0) for t in trades)), 2), "je_form": je_form,
            "urteil": text}


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Lauf:
    """Ein Lauf. Alle Abrufe im Netz gehen über `get` (SEC, Tiingo), alle Order- und Schließ-Aufrufe über diese Klasse,
    damit ein Trockenlauf (send_orders=False) nichts beim Broker ändert. Bei Capital.com meldet sich der Lauf nur über
    `client_fn` an, und nur wenn etwas fällig ist."""

    def __init__(self, state: dict, now: datetime, send_orders: bool = True, get=None, token: str | None = None,
                 client_fn=None, konto: str | None = None, kurse_ruhen: str | None = KURSE_RUHEN):
        self.st = copy.deepcopy(state or {})
        self.now = sb._jetzt(now)
        self.stamp = self.now.isoformat(timespec="seconds")
        self.ny = ny_von(self.now)
        self.send = send_orders
        self._get = get
        self.token = (token or "").strip()
        self.kurse_ruhen = kurse_ruhen
        self.client_fn = client_fn
        self.client = None
        self.konto = KONTO if konto is None else konto
        self.log: list[dict] = []
        self.fertige: list[dict] = []
        self.ereignisse: list[dict] = []
        self.abgebrochen: list[dict] = []
        self.blick: dict = {}
        self.gebunden = 0.0
        self.eur: float | None = None
        self.uq = None
        self.eigene_zu: set[str] = set()
        self._karte: dict | None = None
        self._tiingo_lauf = 0
        for k, v in (("format", 1), ("start", self.stamp), ("summe_r", 0.0), ("trades", 0), ("sec", {}),
                     ("tiingo", {}), ("kandidaten", []), ("paare", []), ("zaehler", {})):
            self.st.setdefault(k, v)

    # ---- Hilfen ----

    def ev(self, event: str, **kw) -> None:
        self.log.append({"time": self.stamp, "event": event, **kw})

    def zaehle(self, was: str, n: int = 1) -> None:
        z = self.st["zaehler"]
        z[was] = int(z.get(was, 0)) + n

    def get(self, url: str, **kw):
        if self._get is None:
            import requests
            self._get = requests.get
        return self._get(url, **kw)

    def hol_sec(self, url: str) -> bytes | None:
        """Datei von der SEC. None, wenn es sie nicht gibt (noch nicht da oder kein Verzeichnis an dem Tag): 404 oder
        403 mit der Meldung des Speichers (SEC_FEHLT). Sonst ein Fehler."""
        r = self.get(url, headers={"User-Agent": UA_SEC}, timeout=60)
        if r.status_code == 404:
            return None
        if r.status_code == 403 and any(s in (r.content or b"")[:1000] for s in SEC_FEHLT):
            return None
        if r.status_code != 200:
            raise RuntimeError(f"SEC {url.rsplit('/', 1)[-1]} -> {r.status_code}")
        return r.content

    def nur_mein_konto(self) -> None:
        if not self.konto or str(self.client.account_id) != self.konto:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    @property
    def heute(self) -> date:
        return self.ny.date()

    def meine_ids(self) -> set[str]:
        ids = set(self.eigene_zu)
        for p in self.st["paare"]:
            for bein in ("aktie", "us500"):
                if p.get(bein):
                    ids.add(str(p[bein]["dealId"]))
        return ids

    # ---- 1. Meldungen der SEC ----

    def meldungen(self) -> None:
        sec = self.st["sec"]
        try:
            if not sec.get("gesehen_bis"):
                self.erster_lauf()
            self.tagesverzeichnisse()
            if sec.pop("fehler", None):
                self.ev("SEC wieder lesbar")
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            text = str(err)[:200]
            alt = sec.get("fehler") or {}
            if alt.get("text") != text:
                self.ev("SEC nicht lesbar", fehler=text)
            sec["fehler"] = {"seit": alt.get("seit", self.stamp), "text": text}

    def erster_lauf(self) -> None:
        """Quartalsverzeichnisse der laufenden und der zwei vorigen Quartale, nur für die 90-Tage-Regel. Kein Fall
        daraus wird gehandelt."""
        rows, gelesen = [], []
        for j, q in quartale(self.heute):
            roh = self.hol_sec(url_quartal(j, q))
            if roh is None:
                continue
            rows += meldungen_aus(gzip.decompress(roh).decode("latin-1"))
            gelesen.append(f"{j}Q{q}")
        if not rows:
            raise RuntimeError("Quartalsverzeichnisse ohne Spätmeldungen")
        letzte: dict[str, str] = {}
        gezaehlt = zaehlen(rows, letzte)
        bis = max(r["datum"] for r in rows)
        self.st["sec"].update(gesehen_bis=bis, letzte=kuerzen(letzte, bis),
                              erster_lauf={"am": self.stamp, "quartale": gelesen, "meldungen": len(rows),
                                           "gezaehlt": len(gezaehlt)})
        self.ev("Spätmeldungen der letzten Quartale gelesen (nur für die 90-Tage-Regel)", quartale=gelesen,
                meldungen=len(rows), gezaehlt=len(gezaehlt), bis=bis)

    def tagesverzeichnisse(self) -> None:
        sec = self.st["sec"]
        d = _tag(sec["gesehen_bis"]) + timedelta(days=1)
        n = 0
        while d <= self.heute and n < TAGE_JE_LAUF:
            if d.weekday() >= 5:
                d += timedelta(days=1)
                continue
            if d == self.heute and self.ny.time() < INDEX_AB:
                break
            roh, art = self.hol_sec(url_tag(d)), "form"
            if roh is None:                  # seit 07.12.2026 schreibt die SEC teils nur company.*.idx (gleiche Zeilen)
                roh, art = self.hol_sec(url_tag(d, "company")), "company"
            n += 1
            if roh is not None:              # fehlt ein Tag davor, war die SEC dort zu (Feiertag des Bundes)
                text = roh.decode("latin-1")
                self.tag_lesen(d, meldungen_aus(text) if art == "form" else meldungen_aus_firmen(text), art)
                sec["gesehen_bis"] = d.isoformat()
            d += timedelta(days=1)

    def karte(self) -> dict[str, str]:
        if self._karte is None:
            roh = self.hol_sec(TICKER_URL)
            if roh is None:
                raise RuntimeError("company_tickers_exchange.json fehlt")
            self._karte = ticker_karte(json.loads(roh))
        return self._karte

    def tag_lesen(self, d: date, rows: list[dict], art: str = "form") -> None:
        sec = self.st["sec"]
        letzte = dict(sec.get("letzte") or {})
        gezaehlt = zaehlen(rows, letzte)
        karte = self.karte() if gezaehlt else {}    # ohne Kürzel-Liste bleibt der Tag ungelesen
        neu = []
        bekannt = {k["id"] for k in self.st["kandidaten"]}
        for m in gezaehlt:
            self.zaehle("meldungen")
            tic = karte.get(m["cik"])
            if not tic:
                self.zaehle("ohne_ticker")
                continue
            k = {"id": f"{tic} {m['datum']}", "ticker": tic, "cik": m["cik"], "firma": m["firma"], "form": m["form"],
                 "tag_d": m["datum"], "einstieg_tag": naechster_handelstag(m["datum"]).isoformat(), "status": "kurse",
                 "seit": self.stamp}
            if k["id"] not in bekannt:
                self.st["kandidaten"].append(k)
                neu.append(tic)
        sec["letzte"] = kuerzen(letzte, d)
        self.ev("Tagesverzeichnis gelesen", tag=d.isoformat(), spaetmeldungen=len(rows), gezaehlt=len(gezaehlt),
                mit_kuerzel=neu, **({} if art == "form" else {"datei": f"{art}.idx"}))

    def alarm(self) -> None:
        """Merkt sich einen Alarm im Zustand (st["alarm"]), wenn die SEC zu lange nicht lesbar ist, Tage fehlen oder ein
        Fall wartet und Tiingo keine Kurse liefert. main() endet dann mit Fehler, damit die Wache es zählt und nach 3
        Läufen meldet."""
        sec = self.st["sec"]
        grund = None
        f = sec.get("fehler")
        if f and self.now - pd.Timestamp(f["seit"]) > timedelta(hours=ALARM_STUNDEN):
            grund = f"SEC seit {f['seit'][:16]} UTC nicht lesbar ({f.get('text', '')})"
        elif sec.get("gesehen_bis"):
            von = _tag(sec["gesehen_bis"]) + timedelta(days=1)
            bis = self.heute - timedelta(days=1)
            fehlen = handelstage(von, bis) if von <= bis else 0
            if fehlen >= ALARM_TAGE:
                grund = f"Tagesverzeichnis der SEC seit {sec['gesehen_bis']} nicht gelesen ({fehlen} Handelstage)"
        grund = grund or self.alarm_tiingo()
        alt = self.st.get("alarm")
        if grund and grund != alt:
            self.ev("Alarm", grund=grund)
        elif alt and not grund:
            self.ev("Alarm vorbei", war=alt)
        if grund:
            self.st["alarm"] = grund
        else:
            self.st.pop("alarm", None)

    def alarm_tiingo(self) -> str | None:
        """Grund für einen Alarm, wenn ein Fall auf Kurse wartet und Tiingo sie nicht liefern kann. Ein Kurs, den Tiingo
        noch nicht hat, ist kein Ausfall, und solange die Abrufe ruhen, gibt es keinen."""
        if self.kurse_ruhen or not any(k["status"] == "kurse" for k in self.st["kandidaten"]):
            return None
        if not self.token:
            return "kein Tiingo-Schlüssel (Secret TIINGO_TOKEN), ein Fall wartet auf Kurse"
        t = self.st["tiingo"]
        seit = t.get("fehler_seit")
        if t.get("fehler") and seit and self.now - pd.Timestamp(seit) >= timedelta(hours=ALARM_TIINGO_STUNDEN):
            return f"Tiingo seit {seit[:16]} UTC nicht lesbar ({t['fehler']}), ein Fall wartet auf Kurse"
        return None

    # ---- 2. Kurse von Tiingo ----

    def tiingo_frei(self, ticker: str) -> str | None:
        """Grund, warum jetzt kein Abruf mehr geht, sonst None. Zählt den Abruf mit."""
        t = self.st["tiingo"]
        stunde, tag, monat = self.now.strftime("%Y-%m-%dT%H"), self.now.strftime("%Y-%m-%d"), self.now.strftime("%Y-%m")
        if t.get("stunde") != stunde:
            t.update(stunde=stunde, n_stunde=0)
        if t.get("tag") != tag:
            t.update(tag=tag, n_tag=0)
        if t.get("monat") != monat:
            t.update(monat=monat, symbole=[])
        if self._tiingo_lauf >= TIINGO_JE_LAUF:
            return "Abrufe dieses Laufs verbraucht"
        if t["n_stunde"] >= TIINGO_JE_STUNDE:
            return "Abrufe dieser Stunde verbraucht"
        if t["n_tag"] >= TIINGO_JE_TAG:
            return "Abrufe dieses Tages verbraucht"
        if ticker not in t["symbole"] and len(t["symbole"]) >= TIINGO_SYMBOLE_MONAT:
            return "Aktien dieses Monats verbraucht"
        self._tiingo_lauf += 1
        t["n_stunde"] += 1
        t["n_tag"] += 1
        if ticker not in t["symbole"]:
            t["symbole"].append(ticker)
        return None

    def tiingo(self, k: dict) -> tuple[str, object]:
        """("ok", Zeilen), ("unbekannt", None) bei 404 oder ("fehler", Text). Der Schlüssel steht nur im Kopf der
        Anfrage und nie im Log."""
        von = (_tag(k["tag_d"]) - timedelta(days=TIINGO_VORLAUF_TAGE)).isoformat()
        try:
            r = self.get(TIINGO_URL.format(ticker=k["ticker"]), params={"startDate": von, "endDate": k["tag_d"]},
                         headers={"Authorization": f"Token {self.token}", "Content-Type": "application/json"},
                         timeout=30)
        except Exception as err:            # noqa: BLE001
            return "fehler", type(err).__name__
        if r.status_code == 404:
            return "unbekannt", None
        if r.status_code != 200:
            return "fehler", f"Tiingo {r.status_code}"
        try:
            daten = r.json()
        except ValueError:
            return "fehler", "Tiingo ohne JSON"
        if not isinstance(daten, list):
            return "fehler", "Tiingo-Antwort ohne Kurse"
        return "ok", tiingo_zeilen(daten)

    def kurse(self) -> None:
        offen = sorted((k for k in self.st["kandidaten"] if k["status"] == "kurse"),
                       key=lambda k: (k["einstieg_tag"], k["tag_d"], k["ticker"]))
        if not offen:                        # ein alter Fehler zählt nicht für den nächsten Fall
            for f in ("fehler", "fehler_seit"):
                self.st["tiingo"].pop(f, None)
            return
        if self.kurse_ruhen:
            for k in offen:
                k["warte"] = self.kurse_ruhen
            return
        if not self.token:
            for k in offen:
                k["warte"] = "kein Tiingo-Schlüssel (Secret TIINGO_TOKEN)"
            return
        for k in offen:
            if k.get("naechster_versuch") and self.now < pd.Timestamp(k["naechster_versuch"]):
                continue
            if self.now > utc_von(k["einstieg_tag"], EIN_BIS):
                continue                     # erledigt ablauf()
            grund = self.tiingo_frei(k["ticker"])
            if grund:
                k["warte"] = grund
                continue
            was, x = self.tiingo(k)
            if was == "fehler":
                k["warte"] = str(x)
                if self.st["tiingo"].get("fehler") != str(x):
                    self.ev("Tiingo nicht lesbar", fehler=str(x), ticker=k["ticker"])
                self.st["tiingo"]["fehler"] = str(x)
                self.st["tiingo"].setdefault("fehler_seit", self.stamp)
                break
            self.st["tiingo"].pop("fehler_seit", None)
            if self.st["tiingo"].pop("fehler", None):
                self.ev("Tiingo wieder lesbar")
            if was == "unbekannt":
                self.erledigt(k, "ohne_kurse", "Tiingo kennt die Aktie nicht")
                continue
            code, info = filter_am_tag_d(x, k["tag_d"])
            if code == "warten":
                k["warte"] = f"Kurs vom {info['soll']} noch nicht bei Tiingo"
                k["naechster_versuch"] = (self.now + TIINGO_WARTEN).isoformat(timespec="seconds")
            elif code == "bereit":
                for f in ("warte", "naechster_versuch"):
                    k.pop(f, None)
                k["status"] = "bereit"
                self.ev("Filter am Tag D bestanden", id=k["id"])
            else:
                text = {"ohne_kurse": f"weniger als {TAGE_UMSATZ + 1} Handelstage bei Tiingo",
                        "zu_billig": f"Schluss am Tag D unter {PREIS_MIN:.0f} Dollar",
                        "zu_wenig_umsatz": f"Median-Umsatz unter {UMSATZ_MIN / 1e6:.0f} Mio. Dollar"}[code]
                self.erledigt(k, code, text)

    def erledigt(self, k: dict, code: str, text: str, **info) -> None:
        """Der Fall ist fertig (gehandelt oder nicht). Er zählt im Zustand mit und steht in ereignisse.jsonl."""
        self.st["kandidaten"] = [x for x in self.st["kandidaten"] if x is not k]
        self.zaehle(code)
        rec = {**{f: k.get(f) for f in ("id", "ticker", "cik", "firma", "form", "tag_d", "einstieg_tag", "epic")},
               "ergebnis": code, "text": text, "erledigt_utc": self.stamp, **info}
        self.ereignisse.append(rec)
        self.ev("Fall erledigt", id=k["id"], ergebnis=code, text=text)

    def ablauf(self) -> None:
        """Nach der Einstiegsfrist: ohne Kurs vom Tag D kein Trade (ohne_kurse), sonst verfallen. Beide zählen."""
        for k in list(self.st["kandidaten"]):
            if self.now <= utc_von(k["einstieg_tag"], EIN_BIS):
                continue
            if k["status"] == "kurse":
                self.erledigt(k, "ohne_kurse", "Kurs vom Tag D bis zum Ende der Einstiegsfrist nicht da"
                              + (f" ({k['warte']})" if k.get("warte") else ""))
            elif k["status"] == "bereit":
                self.erledigt(k, "verfallen", "Einstiegsfrist vorbei" + (f" ({k['warte']})" if k.get("warte") else ""))

    # ---- 3. Broker ----

    def aus_zeit(self, p: dict) -> pd.Timestamp:
        return utc_von(p["aus_tag"], aus_uhr(p["aus_tag"]))

    def faellig(self) -> list[str]:
        """Warum sich der Lauf jetzt bei Capital.com anmeldet. Leer: keine Anmeldung."""
        d, uhr = self.heute, self.ny.time()
        if not handelstag(d) or not (EIN_AB <= uhr < schluss_uhr(d)):
            return []
        heute = d.isoformat()
        gruende = []
        if any(k["status"] == "bereit" and k["einstieg_tag"] == heute and uhr <= EIN_BIS
               for k in self.st["kandidaten"]):
            gruende.append("einstieg")
        if any(k["status"] == "ungeklaert" for k in self.st["kandidaten"]):
            gruende.append("ungeklaert")
        for p in self.st["paare"]:
            beine = [p.get("aktie"), p.get("us500")]
            if self.now >= self.aus_zeit(p):
                gruende.append("ausstieg")
            if p.get("us500_ungeklaert") or p.get("us500") is None:
                gruende.append("gegengewicht")
            if any(b and (b.get("exit") is not None or b.get("weg_seit")) for b in beine):
                gruende.append("teil_weg")
        if self.st["paare"] and uhr >= aus_uhr(d) and self.st.get("abgleich_tag") != heute:
            gruende.append("taeglich")
        return sorted(set(gruende))

    def broker(self, gruende: list[str]) -> None:
        if not self.konto or self.konto.endswith(HAUPT_ENDUNG):
            self.ev("kein Konto", konto=KONTO_NAME)
            self.blick["broker"] = f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt"
            return
        try:
            self.client = self.client_fn()
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            self.ev("Anmeldung bei Capital.com fehlgeschlagen", fehler=str(err)[:200])
            return
        client = self.client
        konto = next((a for a in client.accounts() if str(a.get("accountId")) == self.konto), None)
        if konto is None:
            self.ev("kein Konto", konto=KONTO_NAME)
            return
        available = _num((konto.get("balance") or {}).get("available"))
        vorher = client.account_id
        client.switch_account(self.konto)
        try:
            from suche.demo_bots import eur_rate, quote_from_market
            self.eur = eur_rate(client, "USD", {})
            self.uq = quote_from_market(client.market(US500), self.eur)
            alle = client.positions()
            self.paare_fuehren(alle)
            if any(k["status"] in ("ungeklaert", "bereit") for k in self.st["kandidaten"]):
                alle = client.positions()
                self.aktien_klaeren(alle)
                self.einstiege(alle, available)
            if self.st["paare"] and "taeglich" in gruende:
                self.st["abgleich_tag"] = self.heute.isoformat()
        finally:
            with contextlib.suppress(Exception):
                if vorher and vorher != self.konto:
                    client.switch_account(vorher)

    def quote(self, epic: str):
        from suche.demo_bots import quote_from_market
        if epic == US500:
            return self.uq
        return quote_from_market(self.client.market(epic), self.eur)

    def kurs_raus(self, bein: str, q) -> float:
        """Zu diesem Kurs schließt ein Teil zum Markt: der Verkauf der Aktie am Ask, der Kauf von US500 am Bid."""
        return q.offer if bein == "aktie" else q.bid

    def schliesse(self, p: dict, bein: str, q, grund: str) -> bool:
        b = p[bein]
        kurs = self.kurs_raus(bein, q)
        if not self.send:
            self.ev("würde schließen", id=p["id"], teil=bein, dealId=b["dealId"], grund=grund, kurs=kurs)
            return False
        try:
            self.nur_mein_konto()
            conf = self.client.close_position(b["dealId"])
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            b["schliessen_versucht"] = grund
            self.ev("schließen fehlgeschlagen", id=p["id"], teil=bein, grund=grund, fehler=str(err)[:200])
            return False
        if str((conf or {}).get("dealStatus") or "").upper() == "REJECTED":
            # nichts merken: Der Teil liegt sicher noch offen, danach kann ihn auch der Broker oder eine Hand schließen
            self.ev("schließen abgelehnt", id=p["id"], teil=bein, grund=grund, antwort=(conf or {}).get("reason"))
            return False
        level, offen = belegt_pruefung.belegt(self.client, conf, b["dealId"], kurs, SCHLUSS_ABSTAND * kurs)
        if level is None:                   # nichts buchen: der nächste Lauf schließt wieder oder liest den Schluss
            b["schliessen_versucht"] = grund
            self.ev("Schluss nicht belegt", id=p["id"], teil=bein, grund=grund, **offen)
            return False
        if offen:
            self.ev(belegt_pruefung.ANDERER_KURS, id=p["id"], teil=bein, grund=grund, **offen)
        b.update(exit=float(level), grund=grund, closed_utc=self.stamp)
        self.eigene_zu.add(str(b["dealId"]))
        self.ev(f"{SEITE[bein]} geschlossen", id=p["id"], teil=bein, grund=grund, exit=float(level))
        return True

    def schluss_beim_broker(self, b: dict) -> tuple[float | None, str, pd.Timestamp]:
        """Schlusskurs, Quelle und Zeit aus der Kontoaktivität zu diesem Teil (höchstens die letzten 23 Std. 59
        Min.)."""
        von = max(pd.Timestamp(b["opened_utc"]) - pd.Timedelta(minutes=10),
                  self.now - pd.Timedelta(hours=23, minutes=59))
        try:
            acts = self.client.activity(b["dealId"], von.to_pydatetime(), self.now.to_pydatetime())
        except Exception as err:            # noqa: BLE001
            print(f"Kontoaktivität nicht lesbar: {err}")
            return None, "", self.now
        rows = [{"dateUTC": str(a.get("dateUTC") or ""), "source": a.get("source"),
                 "level": _num((a.get("details") or {}).get("level")),
                 "actions": [x.get("actionType") for x in (a.get("details") or {}).get("actions", [])]}
                for a in acts or []
                if a.get("type", "POSITION") == "POSITION" and a.get("status", "ACCEPTED") == "ACCEPTED"]
        zu = belegt_pruefung.schluss_zeile(rows, b["opened_utc"], b["entry"], ("SL", "TP", "CLOSE_OUT", "DEALER"))
        if zu is None:
            return None, "", self.now
        return zu["level"], str(zu["source"] or ""), mb._zeit(zu["dateUTC"], self.now)

    def bein_weg(self, p: dict, bein: str) -> None:
        """Ein Teil steht nicht mehr im Konto (Handelsstopp, Kapitalmaßnahme, Schluss durch den Broker)."""
        b = p[bein]
        level, quelle, wann = self.schluss_beim_broker(b)
        geschaetzt = level is None
        if geschaetzt:
            seit = b.setdefault("weg_seit", self.stamp)
            if self.now - pd.Timestamp(seit) < SCHLUSS_WARTEN:
                if seit == self.stamp:
                    self.ev("Teil beim Broker zu, Schlusskurs noch nicht lesbar", id=p["id"], teil=bein)
                return
            level, quelle, wann = b.get("kurs") or b["entry"], "unbekannt", pd.Timestamp(seit)
        grund = b.get("schliessen_versucht") or f"beim Broker ({quelle or 'unbekannt'})"
        b.update(exit=float(level), grund=grund, closed_utc=pd.Timestamp(wann).isoformat(timespec="seconds"))
        if geschaetzt:
            b["exit_geschaetzt"] = True
        self.ev("Teil beim Broker geschlossen", id=p["id"], teil=bein, exit=float(level), grund=grund,
                geschaetzt=geschaetzt)

    def us500_klaeren(self, p: dict, alle: list[dict]) -> None:
        """Ein Kauf von US500 ohne Bestätigung: Liegt er jetzt als Position da, gehört er zum Paar. Sonst fehlt das
        Gegengewicht, und der Bot schließt die Aktie."""
        o = p.get("us500_ungeklaert")
        if not o:
            return
        meine = self.meine_ids()
        neu = [x["position"] for x in alle if (x.get("market") or {}).get("epic") == US500
               and str(x["position"].get("dealId")) not in set(o["vorher"]) | meine
               and x["position"].get("direction") == "BUY"
               and abs((_num(x["position"].get("size")) or 0) - o["size"]) < 1e-9]
        if len(neu) == 1:
            p.pop("us500_ungeklaert")
            p["us500"] = self.bein_aus(neu[0], o["size"], self.uq, o["seit"], "BUY")
            self.ev("Kauf US500 ohne Bestätigung übernommen", id=p["id"], dealId=p["us500"]["dealId"])
        elif o["seit"] != self.stamp:
            p.pop("us500_ungeklaert")
            p["us500"] = None
            self.ev("Kauf US500 ohne Bestätigung liegt nicht beim Broker", id=p["id"], gefunden=len(neu))

    def paare_fuehren(self, alle: list[dict]) -> None:
        pos = {str(x["position"].get("dealId")): x for x in alle}
        for p in list(self.st["paare"]):
            try:
                self.paar_fuehren(p, alle, pos)
            except Exception as err:        # noqa: BLE001 - ein Paar hält die anderen nie auf
                self.ev("Fehler beim Führen", id=p.get("id"), fehler=f"{type(err).__name__}: {str(err)[:200]}")

    def paar_fuehren(self, p: dict, alle: list[dict], pos: dict) -> None:
        """Ein Paar: Teile abgleichen, ein fehlendes Gegengewicht oder einen fehlenden Teil schließen, am 60.
        Handelstag beide Teile schließen, dann buchen."""
        self.us500_klaeren(p, alle)
        for bein in ("aktie", "us500"):
            b = p.get(bein)
            if not b or b.get("exit") is not None:
                continue
            if b["dealId"] in pos:
                m = pos[b["dealId"]].get("market") or {}
                kurs = _num(m.get("offer") if bein == "aktie" else m.get("bid"))
                if kurs:
                    b["kurs"] = kurs
                b.pop("weg_seit", None)
            else:
                self.bein_weg(p, bein)
        if p.get("us500_ungeklaert"):
            return
        a, u = p["aktie"], p.get("us500")
        offen = [bein for bein, b in (("aktie", a), ("us500", u)) if b and b.get("exit") is None]
        if u is None:
            grund = "gegengewicht_fehlt"
        elif self.now >= self.aus_zeit(p):
            grund = "zeit"
        elif len(offen) == 1:
            grund = "teil_weg"
        else:
            grund = None
        for bein in offen if grund else []:
            if p[bein].get("weg_seit"):
                continue
            try:
                q = self.quote(p["epic"] if bein == "aktie" else US500)
            except Exception as err:    # noqa: BLE001
                self.ev("Kurs nicht lesbar", id=p["id"], teil=bein, fehler=str(err)[:200])
                continue
            if not q.tradeable:
                self.blick.setdefault("wartet", []).append(f"{p['id']}: {bein} zu schließen, Markt zu")
                continue
            self.schliesse(p, bein, q, grund)
        if all(b.get("exit") is not None for b in (a, u) if b):
            self.buchen(p)

    def buchen(self, p: dict) -> None:
        """Bucht das Paar als Trade in R, abzüglich der Leihgebühr des Tests. Fehlt das Gegengewicht, ist es kein Trade
        (abgebrochen.jsonl)."""
        self.st["paare"] = [x for x in self.st["paare"] if x is not p]
        a, u = p["aktie"], p.get("us500")
        pnl_a = float(a["size"]) * float(a.get("lot") or 1) * (float(a["entry"]) - float(a["exit"]))
        pnl_u = (0.0 if u is None else
                 float(u["size"]) * float(u.get("lot") or 1) * (float(u["exit"]) - float(u["entry"])))
        rate = self.eur or _num(p.get("eur_rate"))
        closed = max(b["closed_utc"] for b in (a, u) if b)
        basis = {f: p.get(f) for f in ("id", "ticker", "epic", "cik", "firma", "form", "tag_d", "einstieg_tag",
                                       "aus_tag", "opened_utc")}
        beine = {f"{bein}_{f}": (b or {}).get(f) for bein, b in (("aktie", a), ("us500", u))
                 for f in ("dealId", "size", "entry", "exit", "grund", "closed_utc", "exit_geschaetzt")}
        if u is None:
            rec = {**basis, **beine, "closed_utc": closed, "pnl_usd": round(pnl_a, 2),
                   "pnl_eur": round(pnl_a / rate, 2) if rate else None,
                   "grund": "Kauf von US500 abgelehnt oder nicht bestätigt, Aktie sofort wieder geschlossen"}
            self.abgebrochen.append(rec)
            self.zaehle("abgebrochen")
            self.ev("Paar abgebrochen (kein Gegengewicht)", id=p["id"], pnl_usd=rec["pnl_usd"])
            return
        wert = float(a["size"]) * float(a.get("lot") or 1) * float(a["entry"])
        r_usd = R_ANTEIL * wert
        tage = handelstage(p["einstieg_tag"], ny_von(pd.Timestamp(closed)).date())
        leihe_r = LEIHE_JE_5 * tage / 5 / R_ANTEIL
        r_roh = (pnl_a + pnl_u) / r_usd if r_usd else 0.0
        rec = {**basis, **beine, "tag": p["einstieg_tag"], "closed_utc": closed, "wert_usd": round(wert, 2),
               "r_usd": round(r_usd, 4), "handelstage": tage, "pnl_aktie_usd": round(pnl_a, 2),
               "pnl_us500_usd": round(pnl_u, 2), "pnl_usd": round(pnl_a + pnl_u, 2), "r_roh": round(r_roh, 3),
               "leihe_r": round(leihe_r, 3), "r": round(r_roh - leihe_r, 3),
               "pnl_eur": round((pnl_a + pnl_u) / rate, 2) if rate else None}
        if any(b.get("exit_geschaetzt") for b in (a, u)):
            rec["exit_geschaetzt"] = True
        self.fertige.append(rec)
        self.st["summe_r"] = round(float(self.st["summe_r"]) + rec["r"], 3)
        self.st["trades"] = int(self.st["trades"]) + 1
        self.ev("Trade fertig", id=p["id"], r=rec["r"], pnl_usd=rec["pnl_usd"], handelstage=tage)
        if self.st.get("pausiert") is None and self.st["summe_r"] <= PAUSE_R:
            self.st["pausiert"] = {"seit": self.stamp, "grund": f"Summe R seit Start {self.st['summe_r']} (Grenze "
                                                                f"{PAUSE_R}), zurück nur mit Kirons Entscheidung"}
            self.ev("Pause", grund=self.st["pausiert"]["grund"])

    def bein_aus(self, pos: dict, size: float, q, opened: str, richtung: str) -> dict:
        level = _num(pos.get("level")) or (q.bid if richtung == "SELL" else q.offer)
        return {"dealId": str(pos.get("dealId")), "size": float(size), "lot": float(q.lot or 1.0),
                "entry": float(level), "opened_utc": opened}

    # ---- Einstieg ----

    def aktien_klaeren(self, alle: list[dict]) -> None:
        """Ein Verkauf ohne Bestätigung: Liegt er jetzt als Position da, wird daraus das Paar (mit dem Kauf von US500
        in diesem Lauf). Sonst ist der Fall erledigt. Nie eine zweite Order."""
        meine = self.meine_ids()
        for k in [x for x in self.st["kandidaten"] if x["status"] == "ungeklaert"]:
            o = k["ungeklaert"]
            if o["seit"] == self.stamp:
                continue
            neu = [x["position"] for x in alle if (x.get("market") or {}).get("epic") == o["epic"]
                   and str(x["position"].get("dealId")) not in set(o["vorher"]) | meine
                   and x["position"].get("direction") == "SELL"
                   and abs((_num(x["position"].get("size")) or 0) - o["size"]) < 1e-9]
            if len(neu) != 1:
                self.erledigt(k, "abgelehnt", "Verkauf ohne Bestätigung liegt nicht beim Broker")
                continue
            try:
                q = self.quote(o["epic"])
            except Exception as err:        # noqa: BLE001
                self.ev("Kurs nicht lesbar", id=k["id"], fehler=str(err)[:200])
                continue
            p = self.neues_paar(k, o["epic"], self.bein_aus(neu[0], o["size"], q, o["seit"], "SELL"))
            self.ev("Verkauf ohne Bestätigung übernommen", id=k["id"], dealId=p["aktie"]["dealId"])
            self.gegengewicht(p, {str(x["position"].get("dealId")) for x in alle})

    def neues_paar(self, k: dict, epic: str, aktie: dict) -> dict:
        p = {**{f: k.get(f) for f in ("id", "ticker", "cik", "firma", "form", "tag_d", "einstieg_tag")},
             "epic": epic, "aus_tag": tag_nr(k["einstieg_tag"], HALTEN).isoformat(), "opened_utc": aktie["opened_utc"],
             "eur_rate": self.eur, "aktie": aktie, "us500": None}
        self.st["paare"].append(p)
        self.erledigt(k, "eroeffnet", "Aktie verkauft", epic=epic)
        return p

    def einstiege(self, alle: list[dict], available: float | None) -> None:
        heute, uhr = self.heute.isoformat(), self.ny.time()
        for k in sorted((x for x in self.st["kandidaten"] if x["status"] == "bereit" and x["einstieg_tag"] == heute),
                        key=lambda x: (x["tag_d"], x["ticker"])):
            if uhr > EIN_BIS:
                continue
            try:
                self.einstieg(k, alle, available)
            except Exception as err:        # noqa: BLE001 - nach einer gesendeten Order klärt der nächste Lauf
                self.ev("Fehler beim Einstieg", id=k["id"], status=k["status"],
                        fehler=f"{type(err).__name__}: {str(err)[:200]}")

    def einstieg(self, k: dict, alle: list[dict], available: float | None) -> None:
        from suche.demo_bots import quote_from_market
        if self.st.get("pausiert"):
            return self.erledigt(k, "sperre", f"Pause ab {PAUSE_R:.0f} R")
        if not vorab_ok():
            return self.erledigt(k, "sperre", "Regeln nicht festgelegt (Prüfsumme im Protokoll fehlt oder passt nicht)")
        uq = self.uq
        if not uq.tradeable:
            k["warte"] = "US500 gerade zu"
            return
        treffer = finde_markt(self.client, k["ticker"])
        if treffer is None:
            return self.erledigt(k, "nicht_bei_capital", "Capital.com hat die Aktie nicht (Typ SHARES, Dollar)")
        epic, markt = treffer
        q = quote_from_market(markt, self.eur)
        if not q.tradeable:
            k["warte"] = f"{epic} bei Capital.com noch zu"
            return
        meine = self.meine_ids()
        gruende = []
        for e in (epic, US500):
            if any((x.get("market") or {}).get("epic") == e and str(x["position"].get("dealId")) not in meine
                   for x in alle):
                gruende.append(f"fremde Position auf {e} im Konto")
        if any(p.get("epic") == epic for p in self.st["paare"]):
            gruende.append(f"schon ein Paar auf {epic}")
        if not self.eur:
            gruende.append("kein Kurs EUR/USD")
        ziel = US500_EINHEITEN * (uq.bid + uq.offer) / 2
        size = groesse_auf(ziel, q.bid, q)
        wert = size * (q.lot or 1) * q.bid
        info = {"epic": epic, "size": size, "wert_usd": round(wert, 2), "ziel_usd": round(ziel, 2), "bid": q.bid}
        if wert > MAX_FAKTOR * ziel:
            return self.erledigt(k, "zu_teuer", f"kleinste Größe {size} kostet {wert:.0f} Dollar, mehr als "
                                                f"{MAX_FAKTOR} mal {ziel:.0f} Dollar", **info)
        u_size = groesse_auf(wert, uq.offer, uq)
        marge = (wert * q.margin_pct / 100 + u_size * (uq.lot or 1) * uq.offer * uq.margin_pct / 100) / (self.eur or 1)
        frei = None if available is None else available - self.gebunden - marge
        info.update(us500_size=u_size, margin_eur=round(marge, 2))
        if frei is None or frei < FREI_BLEIBT_EUR:
            gruende.append(f"nach dem Paar blieben {0 if frei is None else frei:.0f} € frei, nötig "
                           f"{FREI_BLEIBT_EUR:.0f} €")
        if gruende:
            return self.erledigt(k, "sperre", "; ".join(gruende), **info)
        if not self.send:
            self.ev("würde verkaufen und US500 kaufen", id=k["id"], **info)
            k["warte"] = "Trockenlauf"
            return
        self.gebunden += marge
        vorher = {str(x["position"].get("dealId")) for x in alle} | meine
        # vor der Order: Der Fall gilt als gesendet. Nie eine zweite Order, der nächste Lauf sucht die Position.
        k["status"] = "ungeklaert"
        k["ungeklaert"] = {"epic": epic, "size": size, "vorher": sorted(vorher), "seit": self.stamp}
        body = {"epic": epic, "direction": "SELL", "size": size, "guaranteedStop": False}
        conf = None
        try:
            self.nur_mein_konto()
            ref = self.client._request("POST", "/positions", json=body).json()["dealReference"]
            conf = self.client.confirm(ref) or {}
        except Exception as err:            # noqa: BLE001 - kein zweiter Versuch, damit nichts doppelt entsteht
            self.ev("Verkauf ohne Bestätigung", id=k["id"], **info, fehler=str(err)[:200])
        if conf is not None and str(conf.get("dealStatus") or "").upper() == "REJECTED":
            return self.erledigt(k, "abgelehnt", f"Verkauf abgelehnt ({conf.get('reason')})", **info)
        neu = self.neue_position(epic, vorher, "SELL")
        deal = ((conf or {}).get("affectedDeals") or [{}])[0].get("dealId") or (conf or {}).get("dealId")
        if len(neu) != 1 and not (conf and deal):
            return                           # bleibt ungeklärt: der nächste Lauf sucht die Position
        pos = neu[0] if len(neu) == 1 else {"dealId": deal, "level": conf.get("level")}
        k.pop("ungeklaert", None)
        p = self.neues_paar(k, epic, self.bein_aus(pos, size, q, self.stamp, "SELL"))
        p["ziel_usd"] = round(ziel, 2)
        self.ev("Aktie verkauft", id=p["id"], **{f: p["aktie"][f] for f in ("dealId", "size", "entry")})
        self.gegengewicht(p, vorher | {p["aktie"]["dealId"]})

    def neue_position(self, epic: str, vorher: set[str], richtung: str) -> list[dict]:
        try:
            jetzt = [x["position"] for x in self.client.positions() if (x.get("market") or {}).get("epic") == epic]
        except Exception as err:            # noqa: BLE001
            print(f"Positionen nach der Order nicht lesbar: {err}")
            return []
        return [x for x in jetzt if str(x.get("dealId")) not in vorher and x.get("direction", richtung) == richtung]

    def gegengewicht(self, p: dict, vorher: set[str]) -> None:
        """Kauf von US500 im Dollarwert der Aktie, gleich nach dem Verkauf. Wird er abgelehnt, schließt der Bot die
        Aktie sofort wieder (abgebrochen.jsonl, kein Trade)."""
        uq, a = self.uq, p["aktie"]
        wert = float(a["size"]) * float(a.get("lot") or 1) * float(a["entry"])
        size = groesse_auf(wert, uq.offer, uq)
        body = {"epic": US500, "direction": "BUY", "size": size, "guaranteedStop": False}
        p["us500_ungeklaert"] = {"size": size, "vorher": sorted(vorher), "seit": self.stamp}   # vor der Order
        conf = None
        try:
            self.nur_mein_konto()
            ref = self.client._request("POST", "/positions", json=body).json()["dealReference"]
            conf = self.client.confirm(ref) or {}
        except Exception as err:            # noqa: BLE001 - kein zweiter Versuch
            self.ev("Kauf US500 ohne Bestätigung", id=p["id"], size=size, fehler=str(err)[:200])
        if conf is not None and str(conf.get("dealStatus") or "").upper() == "REJECTED":
            self.ev("Kauf US500 abgelehnt", id=p["id"], size=size, antwort=conf.get("reason"))
            p.pop("us500_ungeklaert", None)
            return self.abbrechen(p)
        neu = self.neue_position(US500, vorher, "BUY")
        deal = ((conf or {}).get("affectedDeals") or [{}])[0].get("dealId") or (conf or {}).get("dealId")
        if len(neu) == 1 or (conf and deal):
            pos = neu[0] if len(neu) == 1 else {"dealId": deal, "level": conf.get("level")}
            p.pop("us500_ungeklaert", None)
            p["us500"] = self.bein_aus(pos, size, uq, self.stamp, "BUY")
            self.ev("US500 gekauft", id=p["id"], **{f: p["us500"][f] for f in ("dealId", "size", "entry")})

    def abbrechen(self, p: dict) -> None:
        """Ohne Gegengewicht schließt der Bot die Aktie sofort. Klappt das nicht, versucht es der nächste Lauf."""
        p["us500"] = None
        try:
            q = self.quote(p["epic"])
        except Exception as err:            # noqa: BLE001
            self.ev("Kurs nicht lesbar", id=p["id"], fehler=str(err)[:200])
            return
        if self.schliesse(p, "aktie", q, "gegengewicht_fehlt"):
            self.buchen(p)


def run(state: dict, now: datetime, send_orders: bool = True, get=None, token: str | None = None, client_fn=None,
        konto: str | None = None, kurse_ruhen: str | None = KURSE_RUHEN) -> Lauf:
    """Ein Lauf: Meldungen, Kurse, dann (nur wenn fällig) der Broker, zuletzt die abgelaufenen Fälle."""
    lauf = Lauf(state, now, send_orders, get=get, token=token, client_fn=client_fn, konto=konto,
                kurse_ruhen=kurse_ruhen)
    lauf.meldungen()
    lauf.kurse()
    gruende = lauf.faellig()
    lauf.blick["anmeldung"] = gruende
    if gruende:
        try:
            lauf.broker(gruende)
        except Exception as err:            # noqa: BLE001 - Zustand wird trotzdem geschrieben, der nächste Lauf klärt
            lauf.ev("Fehler beim Broker", fehler=f"{type(err).__name__}: {str(err)[:200]}")
    lauf.ablauf()
    lauf.alarm()
    lauf.st["stand"] = lauf.stamp
    return lauf


# --------------------------------------------------------------------------------------------------------------------
# Journal und Cockpit

def r_jetzt(p: dict) -> float | None:
    """Ergebnis eines offenen Paars in R zum zuletzt gesehenen Kurs (ohne Leihgebühr), nur zur Anzeige."""
    a, u = p.get("aktie"), p.get("us500")
    if not a or not u or not a.get("kurs") or not u.get("kurs"):
        return None
    wert = float(a["size"]) * float(a.get("lot") or 1) * float(a["entry"])
    pnl = (float(a["size"]) * float(a.get("lot") or 1) * (float(a["entry"]) - float(a["kurs"]))
           + float(u["size"]) * float(u.get("lot") or 1) * (float(u["kurs"]) - float(u["entry"])))
    return round(pnl / (R_ANTEIL * wert), 2) if wert else None


def status(st: dict) -> str:
    if st.get("pausiert"):
        return "Pause: " + st["pausiert"]["grund"]
    teile = [f"Alarm: {st['alarm']}"] if st.get("alarm") else []
    paare = st.get("paare") or []
    if paare:
        naechster = min(paare, key=lambda p: p["aus_tag"])
        teile.append(f"{len(paare)} Paar{'e' if len(paare) > 1 else ''} offen, nächster Ausstieg "
                     f"{naechster['ticker']} am {naechster['aus_tag']}")
    k = st.get("kandidaten") or []
    if k:
        teile.append(f"{len(k)} Fall{'' if len(k) == 1 else 'e'} in Prüfung ("
                     + ", ".join(f"{x['ticker']} {x['status']}" for x in k[:5]) + ")")
    fehler = (st.get("sec") or {}).get("fehler")
    if fehler and not st.get("alarm"):
        teile.append(f"SEC nicht lesbar seit {fehler['seit'][:16]} UTC")
    if not teile:
        bis = (st.get("sec") or {}).get("gesehen_bis")
        return f"kein Paar offen, wartet auf neue Spätmeldungen (SEC gelesen bis {bis or 'noch nie'})"
    return ". ".join(teile)


def cockpit(st: dict, alle_trades: list[dict], blick: dict) -> dict:
    offen = [{**{f: p.get(f) for f in ("id", "ticker", "epic", "firma", "form", "tag_d", "einstieg_tag", "aus_tag",
                                        "opened_utc")},
              "aktie": {f: (p.get("aktie") or {}).get(f) for f in ("size", "entry", "kurs")},
              "us500": {f: (p.get("us500") or {}).get(f) for f in ("size", "entry", "kurs")},
              "r_jetzt": r_jetzt(p)} for p in st.get("paare") or []]
    jahr = int(str(st.get("stand") or "2026")[:4])
    kalender = ("" if jahr < KALENDER_BIS else f"Kalender der Börse New York nur bis {KALENDER_BIS}, bitte ergänzen")
    return {"bot": BOT_ID, "name": NAME, "konto": KONTO_NAME, "stand": st.get("stand"), "start": st.get("start"),
            "pausiert": st.get("pausiert"), "status": status(st), "regel": REGEL, "backtest": TEST,
            "vorab": "suche/VORAB_spaetmelder_short_bot.yaml", "vorab_ok": vorab_ok(), "offen": offen,
            "kandidaten": [{f: k.get(f) for f in ("id", "firma", "form", "tag_d", "einstieg_tag", "status", "warte")}
                           for k in st.get("kandidaten") or []],
            "zaehler": st.get("zaehler") or {}, "sec_gelesen_bis": (st.get("sec") or {}).get("gesehen_bis"),
            "zusammenfassung": bewertung(alle_trades), "letzte_trades": alle_trades[-10:], "blick": blick,
            "hinweis": ". ".join(x for x in (KURSE_RUHEN, kalender) if x) or None}


def _ohne_zeit(st: dict) -> dict:
    return {k: v for k, v in (st or {}).items() if k != "stand"}


def schreiben(lauf: Lauf, jdir: Path = JDIR, cockpit_pfad: Path = COCKPIT) -> bool:
    """Schreibt Zustand, Log, Trades, Fälle, Abbrüche und Cockpit. Hat sich außer der Uhrzeit nichts geändert, schreibt
    der Lauf nichts."""
    for p in (jdir, cockpit_pfad):
        if p.name in FREMDE_DATEIEN:
            raise RuntimeError(f"{p} gehört einem anderen Bot")
    pfad = jdir / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    zeilen = (("log.jsonl", lauf.log), ("trades.jsonl", lauf.fertige), ("ereignisse.jsonl", lauf.ereignisse),
              ("abgebrochen.jsonl", lauf.abgebrochen))
    if (alt is not None and not any(rows for _, rows in zeilen) and _ohne_zeit(alt) == _ohne_zeit(lauf.st)
            and cockpit_pfad.exists()):
        return False
    jdir.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(lauf.st, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    for name, rows in zeilen:
        if rows:
            with open(jdir / name, "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows)
    alle = sb._lies_jsonl(jdir / "trades.jsonl")
    cockpit_pfad.write_text(json.dumps(cockpit(lauf.st, alle, lauf.blick), ensure_ascii=False, indent=1, default=str)
                            + "\n", encoding="utf-8")
    return True


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    token = os.environ.get("TIINGO_TOKEN", "")
    path = JDIR / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    clients = []

    def anmelden():
        if not all(creds):
            raise RuntimeError("keine Capital.com-Zugangsdaten")
        client = CapitalClient(*creds, environment="demo")
        clients.append(client)
        mb.anmelden(client)
        return client

    try:
        lauf = run(state, datetime.now(timezone.utc), send_orders=not args.dry_run, token=token, client_fn=anmelden)
    finally:
        for client in clients:
            with contextlib.suppress(Exception):
                client.logout()
    print(json.dumps({"ereignisse": lauf.log, "fertig": lauf.fertige, "faelle": lauf.ereignisse,
                      "status": status(lauf.st), "blick": lauf.blick}, ensure_ascii=False, default=str))
    if not args.dry_run:
        schreiben(lauf)
    if lauf.st.get("alarm"):
        print("Alarm:", lauf.st["alarm"], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
