"""Bündel: kopiert die Trades laufender Demo-Bots auf ein Capital.com-DEMOKONTO. Nie echtes Geld.

    python -m suche.buendel_bot              # ein Lauf: Kopien führen, neue Trades der Mitglieder kopieren
    python -m suche.buendel_bot --dry-run    # nur rechnen und zeigen, keine Order
    python -m suche.buendel_bot --regel suche/VORAB_gold_buendel_bot.yaml   # ein anderes Bündel derselben Art
    python -m suche.buendel_bot --regel A.yaml --regel B.yaml               # mehrere nacheinander, eine Anmeldung

Welches Bündel ein Lauf führt, sagt seine Regeldatei (bot_id, Mitglieder). Seit Kirons Wahl vom 26.11.2026 09:59 UTC
("Zwei Bündel auf einem Konto") laufen zwei Bündel auf "Vortag USDJPY": das Gold-Bündel (gold-buendel, die drei
Gold-Bots, suche/VORAB_gold_buendel_bot.yaml) und buendel9 ohne Gold (die sechs anderen,
suche/VORAB_buendel9_ohne_gold.yaml). Jedes hält die Kopien des anderen für fremd und fasst sie nie an.

Seit Kirons Wahl vom 26.11.2026 13:36 UTC ("Eigener Demo-Bot auf Account 3") läuft derselbe Code ein drittes Mal als
v1-wachsend (suche/VORAB_v1_wachsend_bot.yaml) auf "Account 3", das er mit krypto-bollinger (BTCUSD, ETHUSD) teilt. Er
kopiert alle 9 Bots von V1 mit 2 % Risiko vom eigenen gedachten Kontostand (Start 1.000 €, Gewinne gehen zurück ins
Konto), ohne Bremse, nur mit der Grenze des Brokers (Margin aller Kopien höchstens 100 % des gedachten Kontostands,
beim Broker bleiben 250 € frei). Die Kopien der Bündel auf "Vortag USDJPY" liegen auf einem anderen Konto und sind
für ihn nicht fremd.

Seit Kirons Auftrag vom 23.12.2026 22:44 UTC läuft er ein viertes Mal als Verbund-Bot (`verbund`, suche/VORAB_verbund_bot.yaml),
auch auf "Account 3". Er kopiert fast alle Bots, und wie viel Einsatz ein Trade bekommt, rechnet suche/verbund.py (Zeitplan,
Einspringen, Verstärken, Gegenstrategie, Weltcheck). Trades, die V1 dort auch kopiert, kopiert er trotzdem, aber beide fassen die
Kopien des anderen nie an.

Seit Kirons Wort vom 25.12.2026 07:28 UTC ("Soll sich auf spezifische Bots beziehen, die besonders viel Profit machen und halt
regelmäßig Profit machen") löst v1-regelmaessig (suche/VORAB_v1_regelmaessig_bot.yaml, "Account 3") den alten V1 ab. Er kopiert nur
drei Bots und bucht die Gebühr über Nacht selbst. v1-wachsend steht im Standby, seine offenen Kopien laufen zu Ende.

Seit Kirons Auftrag vom 25.12.2026 10:03 UTC (Muster suchen, spezifischer werden) läuft er auch als Gold-Karte (`gold-karte`,
suche/VORAB_gold_karte_bot.yaml, "Account 3"). Er kopiert die vier Gold-Bots, klar schlechte Trades nach suche/gold_karte.py nur mit halbem
Einsatz. Hat die Karte noch keine Antwort, weil Kerzen fehlen, fragt der nächste Lauf wieder.

Seit Kirons Auftrag vom 25.12.2026 13:01 UTC (der News-Checker passt die Strategien jede Woche an) läuft er auch als Wochenplan (`wochenplan`,
suche/VORAB_wochenplan_bot.yaml, "Account 3", ab dem 03.01.2027). Er kopiert 15 Bots, und der Plan der Woche sagt je Gruppe und Richtung, ob ein
Trade den halben, vollen oder 1,5-fachen Einsatz bekommt (suche/wochenplan.py).

Seit Kirons Worten vom 25.12.2026 19:14 UTC ("versuche das Glück mitzunehmen") läuft er auch als Mit der Nachricht (`mit-nachricht`,
suche/VORAB_mit_nachricht_bot.yaml, "Account 3"). Er kopiert nur Trades, die in den 24 Stunden nach einer großen US-Zahl in die Richtung der ersten Stunde
gehen (suche/mit_nachricht.py).

Kirons Wahl vom 20.11.2026 16:20 UTC auf der Karte "Wie soll das Bündel aller Strategien jetzt auf Demo laufen?": "Ein
Konto mit 9 Bots". Davor sein Wunsch 15:57 UTC: ein Bot, der alle Strategien gleichzeitig mit demselben Geld handelt.
Seit 16:27 UTC ist die Zahl der Demokonten voll, darum teilt das Bündel das Konto "Vortag USDJPY" mit dem Kern-Bot
Vortag GBP/USD (anderer Markt) und dem ruhenden pine-hand. Regeln, Zahlen und Urteil stehen in
suche/VORAB_buendel9_bot.yaml, Prüfsumme im Protokoll vor der ersten Kopie. Ohne passende Prüfsumme kopiert der Bot
nichts Neues.

Was ein Lauf tut (alle 15 Minuten im Lauf demo-bots.yml, nach den Bots dieses Laufs):
- Er liest aus den Dateien der Mitglieder ihre offenen Trades (Deal-ID und Konto) und beim Broker auf deren Konten
  die Positionen dazu (Richtung, Stop, Ziel, Eröffnung). Er ändert dort nichts.
- Jeder Trade eines Mitglieds, der höchstens 30 Minuten alt ist, bekommt eine Kopie auf "Vortag USDJPY": dieselbe
  Richtung, derselbe Stop-Kurs, dasselbe Ziel, Größe für 7 € Risiko bis zum Stop. Eine Kopie je Trade, eine
  gescheiterte Order wird nie wiederholt. Einen Trade, den das andere Bündel des Kontos schon kopiert hat, kopiert
  er nicht noch einmal.
- Ändert die Quelle Stop oder Ziel, gleicht er die Kopie an. Ist der Trade der Quelle zu, schließt er die Kopie.
- Konto-Wächter: Margin aller Kopien höchstens 50 % von gedachten 700 € plus Ergebnis, beim Broker bleiben nach jeder
  Kopie mindestens 250 € frei, ab 30 % unter dem Höchststand nichts Neues mehr. Ohne Hedging höchstens eine Kopie je
  Markt. Ein Mitglied mit 40 Demo-Trades und Gewinnfaktor unter 1,2 bekommt keine neuen Kopien mehr.
- Er kennt seine Kopien an der Deal-ID und fasst nie eine fremde Position an. Findet er eine Kopie unter ihrer Deal-ID
  nicht, sucht er sie nach Markt, Richtung, Größe und Eröffnungszeit, bevor er sie als geschlossen bucht (Fehler bis
  26.11.2026, siehe passende_position).
- Er schreibt nur journal/<bot_id>/ und journal/<bot_id>.json (buendel9 oder gold-buendel).
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import math
import os
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from gold.bot.konten import HAUPT_ENDUNG  # Hauptkonto des Gold-Bots, hier nie handeln
from gold.bot.konten import kurz as _kurz
from suche import gold_karte
from suche import schluss as belegt_pruefung
from suche import standby as standby_liste
from suche import mit_nachricht, verbund, wochenplan
from suche.mitnutzer import volle_nummer, volle_nummern

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / "journal"
BOT_ID = "buendel9"
NAME = "Bündel aus 9 Bots"
KONTO_NAME = "Vortag USDJPY"          # geteilt mit r6-vortag-gbpusd (GBPUSD) und pine-hand (ruht)
SPERR_MAERKTE = ("GBPUSD",)            # Märkte der anderen Bots dieses Kontos, hier nie eine Kopie
VORAB = ROOT / "suche" / "VORAB_buendel9_bot.yaml"            # die erste Regel von buendel9 (bis 26.11.2026)
KEY = "VORAB_buendel9_bot sha256 "
VORAB_OHNE_GOLD = ROOT / "suche" / "VORAB_buendel9_ohne_gold.yaml"   # buendel9 seit Kirons Wahl vom 26.11.2026
KEY_OHNE_GOLD = "VORAB_buendel9_ohne_gold sha256 "
VORAB_GOLD = ROOT / "suche" / "VORAB_gold_buendel_bot.yaml"          # das Gold-Bündel seit Kirons Wahl vom 26.11.2026
KEY_GOLD = "VORAB_gold_buendel_bot sha256 "
GOLD_ID = "gold-buendel"
BUENDEL = (BOT_ID, GOLD_ID)            # alle Bündel auf "Vortag USDJPY": jedes hält die Kopien der anderen für fremd
VORAB_V1 = ROOT / "suche" / "VORAB_v1_wachsend_bot.yaml"             # V1 mit wachsendem Einsatz seit Kirons Wahl vom 26.11.2026
KEY_V1 = "VORAB_v1_wachsend_bot sha256 "
V1_ID = "v1-wachsend"
V1_KONTO_NAME = "Account 3"            # geteilt mit krypto-bollinger (BTCUSD, ETHUSD) und dem Verbund-Bot
VORAB_V1_REGEL = ROOT / "suche" / "VORAB_v1_regelmaessig_bot.yaml"   # V1 nur mit regelmäßigen Bots seit Kirons Wort vom 25.12.2026
KEY_V1_REGEL = "VORAB_v1_regelmaessig_bot sha256 "
V1_REGEL_ID = "v1-regelmaessig"        # auch auf "Account 3", löst V1 mit wachsendem Einsatz ab
VORAB_VERBUND = ROOT / "suche" / "VORAB_verbund_bot.yaml"            # der Verbund-Bot seit Kirons Auftrag vom 23.12.2026
KEY_VERBUND = "VORAB_verbund_bot sha256 "
VERBUND_ID = verbund.BOT_ID            # auch auf "Account 3"
VORAB_KARTE = ROOT / "suche" / "VORAB_gold_karte_bot.yaml"           # die Gold-Karte seit Kirons Auftrag vom 25.12.2026
KEY_KARTE = "VORAB_gold_karte_bot sha256 "
KARTE_ID = gold_karte.BOT_ID           # auch auf "Account 3"
VORAB_WOCHE = ROOT / "suche" / "VORAB_wochenplan_bot.yaml"           # der Wochenplan seit Kirons Auftrag vom 25.12.2026
KEY_WOCHE = "VORAB_wochenplan_bot sha256 "
WOCHE_ID = wochenplan.BOT_ID           # auch auf "Account 3"
VORAB_NACHRICHT = ROOT / "suche" / "VORAB_mit_nachricht_bot.yaml"    # Mit der Nachricht seit Kirons Worten vom 25.12.2026 19:14 UTC
KEY_NACHRICHT = "VORAB_mit_nachricht_bot sha256 "
NACHRICHT_ID = mit_nachricht.BOT_ID    # auch auf "Account 3"
PLAENE = ("verbund", "karte", "plan", mit_nachricht.FELD)              # unter diesen Namen merkt sich eine Kopie, warum sie so groß ist
ALLE_KOPIERER = (*BUENDEL, V1_ID, VERBUND_ID, V1_REGEL_ID, KARTE_ID, WOCHE_ID, NACHRICHT_ID)      # kein Kopierer schreibt je in die Dateien eines anderen
JDIR = J / "buendel9"
COCKPIT = J / "buendel9.json"
FREMDE_DATEIEN = ("gold-trades.jsonl", "gold-state.json", "konten.json", "r6-bots.json", "vergleich.json")
SCHLUSS_WARTEN = pd.Timedelta(hours=1)  # so lange sucht der Bot den Schlusskurs einer Kopie beim Broker, dann schätzt er
GESCHAETZT = "beim Broker zu, Schlusskurs geschätzt (Stop)"
ZUORDNUNG = pd.Timedelta(minutes=5)    # so weit darf die Eröffnung beim Broker neben der Uhrzeit der Kopie liegen
NACHPRUEFEN = pd.Timedelta(days=30)    # so lange sucht er eine als geschätzt gebuchte Kopie noch unter seinen Positionen
GESEHEN_TAGE = 3                       # so lange merkt er sich Trades, die er nicht kopiert hat
HEDGING_WIEDER = pd.Timedelta(hours=1)
NOCHMAL_LESEN = 1.5                    # Sekunden bis zur zweiten Lesung, bevor eine Quelle als beim Broker zu gilt
FMT = "%Y-%m-%dT%H:%M:%S"
SEITE = {1: "Kauf", -1: "Verkauf"}
REGEL = ("Kopiert jeden neuen Trade von 9 Demo-Bots (Gold-Bot C/B, Gold-Zonen, Gold 4-Std.-Ausbruch, Rücksetzer US500 "
         "und US100, Noise-Band Nasdaq, Scalper DAX und Nasdaq, 4-Std.-Ausbruch DAX/FTSE/Nikkei) mit 7 € Risiko auf "
         "gedachte 700 €. Stop und Ziel wie die Quelle, raus, wenn die Quelle rausgeht. Konto-Wächter: Margin höchstens "
         "50 % des Kontostands, Bremse ab 30 % Rückgang.")
TEST = ("Backtest November 2024 bis Oktober 2026 (Auskunft): 1.019 von 1.025 Trades passen durch den Wächter, +64,0 € im "
        "Monat auf 700 € (9,1 % Rendite pro Monat), schlimmster Rückgang 137 €, 5 von 24 Monaten im Minus. Kaufen die "
        "Kopien der Scalper so spät wie live, sind es 47,5 € (6,8 %). Die 9 sind an denselben Monaten ausgesucht, live "
        "wird es weniger. 43 % des Gewinns kamen von den Scalpern, deren Test durchgefallen ist.")


# --------------------------------------------------------------------------------------------------------------------
# Regel und Konto

def lade_regel(pfad: Path = VORAB) -> dict:
    """Der Abschnitt der Regeldatei, benannt wie die Datei ohne "VORAB_" (VORAB_buendel9_bot.yaml: buendel9_bot)."""
    import yaml
    return yaml.safe_load(Path(pfad).read_text(encoding="utf-8"))[Path(pfad).stem.removeprefix("VORAB_")]


def vorab_ok(pfad: Path = VORAB) -> bool:
    """Ist die Regeldatei versiegelt (letzte Zeile im Protokoll mit ihrer Prüfsumme)? Nur dann kopiert der Bot."""
    from suche.runde1 import journal_lines, last_value, sha256_text
    pfad = Path(pfad)
    if not pfad.exists():
        return False
    return last_value(journal_lines(), f"{pfad.stem} sha256 ") == sha256_text(pfad.read_text(encoding="utf-8"))


def bot_id(regel: dict) -> str:
    return str(regel.get("bot_id") or BOT_ID)


def fremde_kopien(eigen: str, jdir: Path = J, buendel: tuple[str, ...] = BUENDEL) -> dict[str, dict]:
    """Die offenen Kopien der anderen Bündel auf demselben Konto (aus ihrem state.json), Trade der Quelle -> Kopie.
    Ihre Positionen fasst das Bündel nie an, auch nicht beim Wiederfinden einer Kopie (passende_position), ihre Trades
    kopiert es nicht ein zweites Mal, und ohne Hedging zählen ihre Märkte wie eigene Kopien."""
    out: dict[str, dict] = {}
    for b in buendel:
        if b == eigen:
            continue
        pfad = jdir / b / "state.json"
        with contextlib.suppress(OSError, ValueError, AttributeError):
            daten = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
            out.update({str(qd): dict(k) for qd, k in (daten.get("kopien") or {}).items() if isinstance(k, dict)})
    return out


def nachbar_kopien(eigen: str, konto_name: str, jdir: Path = J) -> list[dict]:
    """Die offenen Kopien aller anderen Kopierer, die auf demselben Konto liegen können. Anders als fremde_kopien fragt das nicht die
    Regeldatei: Die von V1 nennt nur ihn selbst, denn sie ist älter als der Verbund-Bot. Eine Kopie eines anderen Kopierers fasst
    trotzdem keiner an, auch nicht beim Wiederfinden nach Markt, Größe und Zeit."""
    auf = {b: V1_KONTO_NAME for b in (V1_ID, VERBUND_ID, V1_REGEL_ID, KARTE_ID, WOCHE_ID, NACHRICHT_ID)}
    andere = [b for b in ALLE_KOPIERER if _norm(auf.get(b, KONTO_NAME)) == _norm(konto_name)]
    # je Kopierer einzeln: Zwei können denselben Trade kopiert haben, und fremde_kopien nennt je Trade nur eine Kopie
    return [k for b in andere for k in fremde_kopien(eigen, jdir, (b,)).values()]


def nachbar_versuche(eigen: str, konto_name: str, jdir: Path = J) -> list[dict]:
    """Die Orders der anderen Kopierer dieses Kontos, auf die noch keine Antwort kam. Ihre Position kann schon liegen, steht aber in keinem Buch."""
    out: list[dict] = []
    for b in ALLE_KOPIERER:
        if b == eigen or _norm(KONTO_NAME if b in BUENDEL else V1_KONTO_NAME) != _norm(konto_name):
            continue
        pfad = jdir / b / "state.json"
        with contextlib.suppress(OSError, ValueError, AttributeError):
            daten = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
            out += [k for k in (daten.get("versuche") or {}).values() if isinstance(k, dict)]
    return out


def kopieren_auch(eigen: str, konto_name: str, quelle: str) -> list[str]:
    """Die anderen Kopierer dieses Kontos, die nicht ruhen und dieselbe Quelle kopieren. Eine Position ohne Buch kann dann auch ihre sein."""
    regeln = [lade_regel(p) for p in LAUFENDE_REGELN]
    return [bot_id(r) for r in regeln if bot_id(r) != eigen and _norm(r.get("konto_name")) == _norm(konto_name)
            and quelle in (r.get("mitglieder") or {}) and not standby_liste.grund(bot_id(r))]


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von "Vortag USDJPY" aus journal/konten.json, gesucht nach dem Namen. Leer, wenn es das
    Konto dort nicht genau einmal gibt. Die Nummer wird nie abgetippt und nie ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


def v1_konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von "Account 3" für V1 mit wachsendem Einsatz, gesucht nach dem Namen wie konto_id."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(V1_KONTO_NAME, konten_daten)


V1_KONTO = v1_konto_id()


def konto_fuer(name: str) -> str:
    """Die Kontonummer zum Kontonamen einer Regeldatei. Nur die beiden Konten der Kopierer, sonst leer."""
    if _norm(name) == _norm(KONTO_NAME):
        return KONTO
    if _norm(name) == _norm(V1_KONTO_NAME):
        return V1_KONTO
    return ""


def _norm(text) -> str:
    return unicodedata.normalize("NFC", str(text or "")).strip().casefold()


def _num(x) -> float | None:
    try:
        return None if x is None or x == "" else float(x)
    except (TypeError, ValueError):
        return None


def _jetzt(now: datetime) -> pd.Timestamp:
    t = pd.Timestamp(now)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t


def _zeit(x) -> pd.Timestamp | None:
    try:
        t = pd.Timestamp(str(x).replace("Z", ""))
    except (TypeError, ValueError):
        return None
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t


def deal_aus_bestaetigung(conf: dict | None) -> str:
    """Die Deal-ID der Position aus der Bestätigung einer Order. Capital.com schreibt oben die Deal-ID der Order und
    unter affectedDeals die der Position, die beiden sind verschieden. Bis zum 26.11.2026 nahm das Bündel die obere:
    Unter ihr fand es keine seiner 7 Kopien unter seinen Positionen und buchte jede nach gut einer Stunde mit -1 R als
    "beim Broker zu", obwohl vier davon noch offen lagen. Die anderen Bots nehmen wie hier zuerst affectedDeals."""
    conf = conf or {}
    return str((conf.get("affectedDeals") or [{}])[0].get("dealId") or conf.get("dealId") or "")


def passende_position(k: dict, eigene: dict, vergeben: set[str], sperr: tuple[str, ...] = SPERR_MAERKTE) -> str | None:
    """Die eigene Position zu einer Kopie, deren Deal-ID unter den Positionen fehlt: derselbe Markt, dieselbe Richtung,
    dieselbe Größe, beim Broker höchstens 5 Minuten neben der Uhrzeit der Kopie eröffnet, nie GBPUSD (Vortag GBP/USD)
    und keiner anderen Kopie zugeordnet. Nur bei genau einem Treffer die Deal-ID, sonst None."""
    auf = _zeit(k.get("opened_utc"))
    if auf is None or k.get("epic") in sperr:
        return None
    seite = "BUY" if int(k["richtung"]) > 0 else "SELL"
    treffer = []
    for did, p in eigene.items():
        pos, mk = p.get("position") or {}, p.get("market") or {}
        epic = str(mk.get("epic") or pos.get("epic") or "")
        if did in vergeben or epic != k.get("epic") or epic in sperr:
            continue
        size = _num(pos.get("size"))
        if str(pos.get("direction")).upper() != seite or size is None or abs(size - float(k["size"])) > 1e-9:
            continue
        eroeffnet = _zeit(pos["createdDateUTC"]) if pos.get("createdDateUTC") else None   # nie die Ortszeit
        if eroeffnet is not None and abs(eroeffnet - auf) <= ZUORDNUNG:
            treffer.append(did)
    return treffer[0] if len(treffer) == 1 else None


# --------------------------------------------------------------------------------------------------------------------
# Die Mitglieder: offene Trades aus ihren eigenen Dateien (ohne Netz)

def _konto_aus_code(modul: str) -> str:
    import importlib
    return str(getattr(importlib.import_module(modul), "KONTO", "") or "")


def _stuecke(daten: dict, feld: str) -> list[dict]:
    """Die offenen Stücke eines Bots, der einen Trade in mehreren Teilen hält (Groß-Box: Liste unter `feld`, je Trade `teile`). Jedes
    Stück hat seine eigene Deal-ID und bekommt eine eigene Kopie mit seinem Anteil am geplanten Trade."""
    out = []
    for tr in daten.get(feld) or []:
        teile = [t for t in tr.get("teile") or [] if t.get("dealId")]
        plan = max(float(tr.get("size_geplant") or 0), sum(float(t["size"]) for t in teile))
        out += [{"dealId": t["dealId"], "anteil": round(float(t["size"]) / plan, 6), "trade": str(teile[0]["dealId"])}
                for t in teile if t.get("offen")]
    return out


def _feld(daten: dict, feld: str) -> list[dict]:
    """Die offenen Trades unter `feld` (Punkt-Pfad, * = alle Einträge einer Ebene)."""
    stufe: list = [daten]
    for teil in feld.split("."):
        neu: list = []
        for x in stufe:
            if not isinstance(x, dict):
                continue
            neu += list(x.values()) if teil == "*" else [x.get(teil)]
        stufe = neu
    return [x for x in stufe if isinstance(x, dict) and x.get("dealId")]


def quell_deals(regel: dict, jdir: Path = J, konten_daten: dict | None = None) -> tuple[list[dict], set[str], list[str]]:
    """Offene Trades der Mitglieder: [{bot, konto, dealId}], die Mitglieder, deren Datei lesbar war, und Fehler.

    Das Konto kommt aus dem Code des Mitglieds (Konstante KONTO), aus seiner Datei (konto_id) oder ist das Hauptkonto
    (gold-cb). In der Datei steht nur die Endung (…1234). Die volle Nummer dazu kommt aus allen Nummern in konten.json,
    nicht aus der Zuordnung des Mitglieds: Löst die Prüfung es ab, solange sein Trade läuft, gehört die Zuordnung schon
    einem anderen, seine Datei nennt aber noch das richtige Konto. Ein Mitglied ohne lesbare Datei oder ohne eindeutiges
    Konto zählt als nicht gelesen: dann schließt der Bot keine Kopie dieses Mitglieds, weil er nicht weiß, ob die Quelle
    noch offen ist."""
    if konten_daten is None:
        from gold.bot import konten
        konten_daten = konten.load()
    out, gelesen, fehler = [], set(), []
    for bot, m in {**(regel.get("mitglieder") or {}), **(regel.get("auslaufend") or {})}.items():
        pfad = jdir / m["datei"]
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
            art = str(m["konto"])
            if art == "haupt":
                konto = str((konten_daten or {}).get("haupt") or "")
            elif art == "konto_id":
                stelle = daten                          # bei mehreren Bots in einer Datei steht das Konto beim Bot (konto_feld)
                for teil in str(m.get("konto_feld") or "konto_id").split("."):
                    stelle = (stelle or {}).get(teil)
                konto = volle_nummer(stelle, volle_nummern(konten_daten))
            else:
                konto = _konto_aus_code(art)
            trades = _stuecke(daten, m["feld"]) if m.get("stuecke") else _feld(daten, m["feld"])
        except Exception as err:            # noqa: BLE001 - ein Mitglied hält die anderen nie auf
            fehler.append(f"{bot}: {type(err).__name__}")
            continue
        if trades and not konto:
            fehler.append(f"{bot}: kein Konto")
            continue
        gelesen.add(bot)
        out += [{"bot": bot, "konto": konto, "dealId": str(t["dealId"]), **{k: t[k] for k in ("anteil", "trade") if m.get("stuecke")}}
                for t in trades]
    return out, gelesen, fehler


def mitglieder_raus(regel: dict, vergleich: dict | None) -> dict[str, str]:
    """Mitglieder, die ihr eigenes Urteil nicht bestanden haben (VORAB_wechsel: 40 Trades, Gewinnfaktor unter 1,2),
    aus journal/vergleich.json, und auslaufende Mitglieder der Regeldatei (nur ihre offenen Kopien laufen zu Ende).
    Bot -> Grund."""
    w = (regel.get("waechter") or {}).get("mitglied_raus") or {}
    n, pf_min = int(w.get("trades", 40)), float(w.get("gewinnfaktor_unter", 1.2))
    zeilen = list((vergleich or {}).get("rangliste") or []) + list((vergleich or {}).get("wunsch") or [])
    out = {b: str((m or {}).get("grund") or "läuft aus") for b, m in (regel.get("auslaufend") or {}).items()}
    for z in zeilen:
        bid = z.get("id")
        if bid not in (regel.get("mitglieder") or {}) or bid in out:
            continue
        ist = z.get("ist") or {}
        genau = _num(ist.get("pf_genau"))                     # 1,196 steht unter pf_r als 1,2 und liegt doch unter 1,2
        trades, pf = int(ist.get("trades") or 0), _num(ist.get("pf_r")) if genau is None else genau
        if trades >= n and pf is not None and pf < pf_min:
            from suche.vergleich import _knapp
            out[bid] = f"{trades} Demo-Trades, Gewinnfaktor {_knapp(pf, pf_min)} unter {pf_min:.1f}"
    return out


# --------------------------------------------------------------------------------------------------------------------
# Größe und Margin (ohne Netz)

def euro_je_punkt(q) -> float:
    """So viele Euro ist eine Größe von 1 je Kurspunkt wert."""
    return (q.lot or 1) / (q.eur_rate or 1)


def groesse(risiko_eur: float, dist: float, q, faktor: float) -> tuple[float | None, str]:
    """Größe für risiko_eur bis zum Stop, auf die Schrittweite abgerundet, mindestens die kleinste Größe. None, wenn
    der Euro-Kurs fehlt oder die kleinste Größe mehr als faktor mal risiko_eur riskieren würde."""
    if not q.eur_rate or dist <= 0:
        return None, "Euro-Kurs oder Stop-Abstand fehlt"
    je = dist * euro_je_punkt(q)
    step = q.size_step or q.min_size
    roh = risiko_eur / je
    size = round(max(math.floor(round(roh / step, 9)) * step, q.min_size), 8)
    if size * je > faktor * risiko_eur:
        return None, f"kleinste Größe zu grob ({size * je:.2f} € Risiko statt {risiko_eur:.0f} €)"
    return size, ""


def margin_eur(size: float, kurs: float, q) -> float:
    return size * kurs * euro_je_punkt(q) * q.margin_pct / 100


def _rund(x: float, q) -> float:
    return round(float(x), q.decimals if q.decimals < 6 else 2)


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Abgebrochen(RuntimeError):
    """Ein Lauf ist mittendrin gescheitert. Trägt den Stand bis dahin: Was er schon beim Broker getan hat, muss ins Buch."""

    def __init__(self, lauf: Lauf, fehler: Exception):
        super().__init__(f"{type(fehler).__name__}: {str(fehler)[:300]}")
        self.ergebnis = (lauf.st, lauf.log, lauf.fertige)


class Lauf:
    """Ein Lauf. Alle Order-, Änderungs- und Schließ-Aufrufe gehen über diese Klasse, damit ein Trockenlauf
    (send_orders=False) nichts beim Broker ändert."""

    def __init__(self, client, state: dict, now: datetime, regel: dict, send_orders: bool = True,
                 siegel: bool = True):
        self.client = client
        self.st = copy.deepcopy(state or {})
        self.now = _jetzt(now)
        self.stamp = self.now.strftime(FMT)
        self.regel = regel
        self.send = send_orders
        self.siegel = siegel
        self.bot_id = bot_id(regel)
        self.konto_name = str(regel.get("konto_name") or KONTO_NAME)
        self.konto = konto_fuer(self.konto_name)
        self.sperr = tuple(regel.get("sperr_maerkte") or SPERR_MAERKTE)
        self.nachbarn = tuple(regel.get("buendel_auf_konto") or BUENDEL)
        self.kontenliste: set[str] = set()  # alle Konten, die der Broker nennt, für die Endung unter quelle_konto
        self.fremde: dict[str, dict] = {}   # offene Kopien der anderen Bündel auf diesem Konto (fremde_kopien)
        self.nachbar: list[dict] = []       # offene Kopien aller Kopierer auf diesem Konto (nachbar_kopien)
        self.nachbar_offen: list[dict] = [] # Orders der anderen Kopierer ohne Antwort (nachbar_versuche)
        self.doppelt = bool((regel.get("kopieren") or {}).get("doppelt_auf_konto"))    # Verbund-Bot: auch, was V1 dort kopiert
        self.erster_lauf = not (state or {}).get("start")
        self.log: list[dict] = []
        self.fertige: list[dict] = []
        self.kurse: dict = {}
        self.quotes: dict = {}
        self.warten: set[str] = set()       # Trades, die dieser Lauf nicht kopieren darf, der nächste sieht wieder nach
        g = regel["geld"]
        self.kapital, self.risiko, self.faktor = float(g["kapital_eur"]), float(g["risiko_eur"]), float(g["max_risiko_faktor"])
        self.risiko_anteil = None if g.get("risiko_anteil") is None else float(g["risiko_anteil"])
        w = regel["waechter"]
        self.margin_anteil = float(w["margin_anteil"])
        self.bremse = None if w.get("bremse_rueckgang") is None else float(w["bremse_rueckgang"])   # None: keine Bremse
        self.frei_danach = float(w.get("frei_danach_eur", 0))
        self.frist = pd.Timedelta(minutes=int(regel["kopieren"]["frist_minuten"]))
        for k, v in (("format", 1), ("start", self.stamp), ("kopien", {}), ("gesehen", {}), ("fertig", {}), ("summe_eur", 0.0),
                     ("summe_r", 0.0), ("trades", 0)):
            self.st.setdefault(k, v)
        self.st.setdefault("hoechst", self.stand())
        self.einsatz = None                 # Verbund-Bot: Einsatz je Trade, Gold-Karte: voller oder halber Einsatz, Wochenplan: Stufe der Woche
        self.plan_feld = next((f for f in PLAENE[1:] if regel.get(f)), "verbund")
        if regel.get("karte"):
            self.einsatz = gold_karte.Karte(self)
        elif regel.get("verbund"):
            self.einsatz = verbund.Einsatz(self)
        elif regel.get("plan"):
            self.einsatz = wochenplan.Plan(self)
        elif regel.get(mit_nachricht.FELD):
            self.einsatz = mit_nachricht.Richtung(self)

    @property
    def fremd(self) -> set[str]:
        """Deal-IDs der Kopien der anderen Kopierer: fremde Positionen."""
        return {str(k["dealId"]) for k in [*self.fremde.values(), *self.nachbar] if k.get("dealId")}

    def ev(self, event: str, **kw) -> None:
        self.log.append({"time": self.stamp, "event": event, **kw})

    def stand(self) -> float:
        """Gedachter Kontostand: das Kapital der Regel (700 € oder 1.000 €) plus das Ergebnis aller fertigen Kopien."""
        return round(self.kapital + float(self.st.get("summe_eur") or 0), 2)

    def risiko_jetzt(self) -> float:
        """Risiko einer neuen Kopie in Euro: fest (7 € der Bündel) oder ein Anteil des gedachten Kontostands
        (V1 mit wachsendem Einsatz: 2 %, Gewinne gehen zurück ins Konto)."""
        if self.risiko_anteil is None:
            return self.risiko
        return round(self.risiko_anteil * self.stand(), 2)

    def neue_regel(self, name: str) -> None:
        """Merkt sich die Regeldatei des Laufs. Wechselt sie (Kirons Wahl vom 26.11.2026: buendel9 ohne Gold), steht
        der Wechsel mit Zeit in st["regeln"] und st["regel_seit"]. Kontostand, Höchststand, Bremse und Zählung laufen
        weiter wie bisher: das Urteil zählt nach VORAB_aufstieg_alle.yaml alle Kopien in journal/<bot>/trades.jsonl seit
        dem Start. Ein Zustand mit Start, aber ohne Eintrag, lief unter der ersten Regel von buendel9."""
        alt = self.st.get("vorab") or (VORAB.name if not self.erster_lauf and self.bot_id == BOT_ID else None)
        if alt and alt != name:
            self.st.setdefault("regeln", []).append({"vorab": alt, "bis": self.stamp})
            self.st["regel_seit"] = self.stamp
            self.ev("neue Regel", alt=alt, neu=name)
        self.st["vorab"] = name

    def nur_mein_konto(self) -> None:
        if not self.konto or str(self.client.account_id) != self.konto:
            raise RuntimeError(f"aktives Konto ist nicht {self.konto_name}, nichts gesendet")

    def quote(self, epic: str):
        from suche.demo_bots import eur_rate, quote_from_market
        if epic not in self.quotes:
            q = quote_from_market(self.client.market(epic), None)
            q.eur_rate = eur_rate(self.client, q.currency, self.kurse)
            self.quotes[epic] = q
        return self.quotes[epic]

    def merke(self, quelle_deal: str, bot: str, grund: str, **mehr) -> None:
        if quelle_deal not in self.st["gesehen"]:
            self.st["gesehen"][quelle_deal] = {"bot": bot, "zeit": self.stamp, "grund": grund}
            self.ev("nicht kopiert", quelle=bot, quelle_deal=quelle_deal, grund=grund, **mehr)

    def aufraeumen(self, noch_offen: set[str]) -> None:
        """Nicht kopierte Trades vergisst er nach 3 Tagen, aber nur, wenn die Quelle sie nicht mehr offen hat."""
        grenze = self.now - pd.Timedelta(days=GESEHEN_TAGE)
        self.st["gesehen"] = {k: v for k, v in self.st["gesehen"].items()
                              if k in noch_offen or (_zeit(v.get("zeit")) or self.now) >= grenze}
        self.st["fertig"] = {k: t for k, t in self.st["fertig"].items() if k in noch_offen or (_zeit(t) or self.now) >= grenze}

    # ---- Hedging ----

    def hedging_an(self) -> bool:
        """Ist der Hedging-Modus des Kontos an? Wenn nicht, einschalten (höchstens einmal je Stunde versuchen). Ohne
        Hedging gilt: höchstens eine Kopie je Markt."""
        try:
            an = bool((self.client._get("/accounts/preferences") or {}).get("hedgingMode"))
        except Exception as err:            # noqa: BLE001 - dann ohne Hedging
            self.ev("Hedging nicht lesbar", fehler=str(err)[:200])
            return False
        if an or not self.send:
            self.st["hedging"] = an
            return an
        letzt = _zeit(self.st.get("hedging_versuch"))
        if letzt is not None and self.now - letzt < HEDGING_WIEDER:
            return False
        self.st["hedging_versuch"] = self.stamp
        try:
            self.nur_mein_konto()
            self.client._request("PUT", "/accounts/preferences", json={"hedgingMode": True})
            an = bool((self.client._get("/accounts/preferences") or {}).get("hedgingMode"))
        except Exception as err:            # noqa: BLE001
            self.ev("Hedging nicht eingeschaltet", fehler=str(err)[:200])
            an = False
        if an:
            self.ev("Hedging eingeschaltet")
        self.st["hedging"] = an
        return an

    # ---- Kopien führen ----

    def buche(self, k: dict, level: float, grund: str, wann: pd.Timestamp, geschaetzt: bool = False) -> None:
        d = int(k["richtung"])
        dist = abs(float(k["entry"]) - float(k["stop_start"]))
        r = d * (level - float(k["entry"])) / dist if dist else 0.0
        eur = d * (level - float(k["entry"])) * float(k["size"]) * float(k["lot"]) / float(k["eur_rate"] or 1)
        rec = {"id": self.bot_id, "quelle": k["quelle"], "quelle_deal": k["quelle_deal"], "dealId": k["dealId"],
               "epic": k["epic"], "richtung": d, "size": k["size"], "entry": k["entry"], "stop_start": k["stop_start"],
               "stop": k.get("stop"), "ziel": k.get("ziel"), "exit": round(float(level), 6), "grund": grund,
               "geschaetzt": geschaetzt, "opened_utc": k["opened_utc"], "closed_utc": wann.strftime(FMT),
               "risiko_eur": k.get("risiko_eur"), "r": round(r, 4), "eur": round(eur, 2),
               **{f: k[f] for f in PLAENE if k.get(f)}}
        if self.regel.get("nachtgebuehr"):  # V1 mit regelmäßigen Bots bucht die Gebühr über Nacht selbst, in R und in Euro
            from suche.vergleich import nachtgebuehr
            g = nachtgebuehr(rec, self.regel["nachtgebuehr"]) or 0.0
            r, eur = r - g, eur - g * dist * float(k["size"]) * float(k["lot"]) / float(k["eur_rate"] or 1)
            rec.update(r_roh=rec["r"], gebuehr_r=round(g, 4), r=round(r, 4), eur=round(eur, 2))
        self.fertige.append(rec)
        del self.st["kopien"][k["quelle_deal"]]
        # je Trade der Quelle höchstens eine Kopie, auch wenn die Quelle noch offen und jünger als 30 Minuten ist
        self.st["fertig"][k["quelle_deal"]] = self.stamp
        self.ev("Kopie zu", quelle=k["quelle"], dealId=k["dealId"], kurs=rec["exit"], grund=grund, r=rec["r"],
                eur=rec["eur"], geschaetzt=geschaetzt)
        self.st["summe_eur"] = round(float(self.st["summe_eur"]) + eur, 2)
        self.st["summe_r"] = round(float(self.st["summe_r"]) + r, 4)
        self.st["trades"] = int(self.st["trades"]) + 1
        self.st["hoechst"] = max(float(self.st.get("hoechst") or self.kapital), self.stand())
        if (self.bremse is not None and not self.st.get("gebremst")
                and self.stand() <= float(self.st["hoechst"]) * (1 - self.bremse)):
            self.st["gebremst"] = {"zeit": self.stamp, "stand": self.stand(), "hoechst": self.st["hoechst"]}
            self.ev("Bremse", stand=self.stand(), hoechst=self.st["hoechst"])

    def schliesse(self, k: dict, warum: str) -> None:
        if not self.send:
            self.ev("würde schließen", dealId=k["dealId"], warum=warum)
            return
        try:
            self.nur_mein_konto()
            conf = self.client.close_position(k["dealId"])
        except Exception as err:            # noqa: BLE001 - nächster Lauf versucht es wieder, der Stop liegt beim Broker
            belegt_pruefung.merken(k, warum, None)
            self.ev("schließen fehlgeschlagen", dealId=k["dealId"], warum=warum, fehler=str(err)[:200])
            return
        if str((conf or {}).get("dealStatus") or "").upper() == "REJECTED":
            # nichts merken: Die Kopie liegt sicher noch offen, ein Schluss danach kann auch von Hand sein
            self.ev("schließen abgelehnt", dealId=k["dealId"], warum=warum, grund=(conf or {}).get("reason"))
            return
        try:
            q = self.quote(k["epic"])
            kurs = q.bid if int(k["richtung"]) > 0 else q.offer
        except Exception as err:            # noqa: BLE001 - dann zählt nur, ob die Position weg ist
            print(f"Kurs {k['epic']} nach dem Schluss nicht lesbar: {err}")
            kurs = None
        abstand = abs(float(k["entry"]) - float(k["stop_start"])) if k.get("stop_start") is not None else None
        level, offen = belegt_pruefung.belegt(self.client, conf, k["dealId"], kurs, abstand)
        if level is None:                   # nichts buchen: der nächste Lauf schließt wieder oder liest den Schlusskurs
            belegt_pruefung.merken(k, warum, kurs)
            self.ev("Schluss nicht belegt", dealId=k["dealId"], warum=warum, **offen)
            return
        if offen:
            self.ev(belegt_pruefung.ANDERER_KURS, dealId=k["dealId"], warum=warum, **offen)
        self.buche(k, level, warum, self.now)

    def angleichen(self, k: dict, stop: float | None, ziel: float | None) -> None:
        if stop is None:
            return
        q = self.quote(k["epic"])
        body = {"stopLevel": _rund(stop, q)}
        if ziel is not None:
            body["profitLevel"] = _rund(ziel, q)
        if not self.send:
            self.ev("würde angleichen", dealId=k["dealId"], **body)
            return
        try:
            self.nur_mein_konto()
            ref = self.client._request("PUT", f"/positions/{k['dealId']}", json=body).json().get("dealReference")
            conf = self.client.confirm(ref) if ref else {}
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            self.ev("angleichen fehlgeschlagen", dealId=k["dealId"], fehler=str(err)[:200])
            return
        if conf and str(conf.get("dealStatus") or "").upper() == "REJECTED":
            self.ev("angleichen abgelehnt", dealId=k["dealId"], grund=conf.get("reason"))
            return
        k["stop"], k["ziel"] = body["stopLevel"], body.get("profitLevel")
        k["stop_quelle"], k["ziel_quelle"] = stop, ziel
        self.ev("angeglichen", quelle=k["quelle"], dealId=k["dealId"], **body)

    def fuehren(self, deals: list[dict], gelesen: set[str], quell_pos: dict, konten_ok: set[str],
                eigene: dict) -> None:
        """Jede offene Kopie: beim Broker zu (buchen), Quelle zu (schließen) oder Stop und Ziel angleichen."""
        offen_quelle = {d["dealId"] for d in deals}
        vergeben = {k["dealId"] for k in self.st["kopien"].values() if k["dealId"] in eigene} | self.fremd
        for qd, k in list(self.st["kopien"].items()):
            if k["dealId"] not in eigene:
                neu = passende_position(k, eigene, vergeben, self.sperr)
                if neu is None:
                    self.weg(k)
                    continue
                self.ev("Deal-ID berichtigt", quelle=k["quelle"], quelle_deal=qd, alt=k["dealId"], dealId=neu)
                k["dealId"] = neu
                vergeben.add(neu)
            k.pop("weg_seit", None)
            if k["quelle"] in gelesen and qd not in offen_quelle:
                self.schliesse(k, "Quelle zu")
                continue
            if volle_nummer(k.get("quelle_konto"), self.kontenliste | konten_ok) in konten_ok and qd not in quell_pos:
                self.schliesse(k, "Quelle beim Broker zu")
                continue
            p = (quell_pos.get(qd) or {}).get("position") or {}
            if p and qd in offen_quelle:                    # die Quelle läuft weiter, ein alter Versuch zählt nicht mehr
                k.pop("schliessen_versucht", None)
                k.pop("schliessen_kurs", None)
            stop, ziel = _num(p.get("stopLevel")), _num(p.get("profitLevel"))
            if p and (stop != _num(k.get("stop_quelle")) or ziel != _num(k.get("ziel_quelle"))):
                self.angleichen(k, stop, ziel)

    def weg(self, k: dict) -> None:
        """Die Kopie ist beim Broker zu (Stop oder Ziel). Schlusskurs aus der Kontoaktivität, nach 1 Std. geschätzt. Hat
        der Bot sie vorher selbst geschlossen, ohne dass der Schluss belegt war, zählt sein Grund: Die Kontoaktivität nennt
        ihn USER wie einen Ausstieg von Hand, und den zählt der Aufstieg nicht mit (suche/VORAB_aufstieg_regel.yaml)."""
        from suche.demo_bots import broker_exit
        level, quelle = broker_exit(self.client, {"dealId": k["dealId"], "opened_utc": k["opened_utc"]},
                                    self.now.to_pydatetime())
        if level is not None:
            if k.get("schliessen_versucht"):
                level, quelle, _ = belegt_pruefung.nach_versuch(k, float(level), quelle)
            self.buche(k, float(level), {"SL": "Stop", "TP": "Ziel"}.get(quelle, quelle or "beim Broker zu"), self.now)
            return
        seit = _zeit(k.get("weg_seit"))
        if seit is None:
            k["weg_seit"] = self.stamp
            return
        if self.now - seit >= SCHLUSS_WARTEN:
            if k.get("schliessen_versucht") and k.get("schliessen_kurs") is not None:
                self.buche(k, float(k["schliessen_kurs"]), k["schliessen_versucht"], self.now, geschaetzt=True)
                return
            self.buche(k, float(k.get("stop") or k["stop_start"]), GESCHAETZT, self.now, geschaetzt=True)

    def nachpruefen(self, gebucht: list[dict], eigene: dict, deals: list[dict]) -> None:
        """Als geschätzt gebuchte Kopien der letzten 30 Tage, deren Position noch offen liegt (Fehler der Deal-ID bis
        26.11.2026, siehe deal_aus_bestaetigung): Er führt die Kopie wieder und nimmt die falsche Buchung zurück. Sie
        kommt aus trades.jsonl nach storniert.jsonl (schreiben). Ist die Quelle schon zu, schließt fuehren die Kopie
        danach wie jede andere zum Markt. Liegt keine passende Position mehr offen, bleibt die Buchung, wie sie ist."""
        storniert = {(s["dealId"], s["quelle_deal"]) for s in self.st.get("storniert") or []}
        vergeben = {k["dealId"] for k in self.st["kopien"].values()} | self.fremd
        konto_von = {d["dealId"]: d["konto"] for d in deals}
        for t in gebucht:
            qd = t.get("quelle_deal")
            zu = _zeit(t.get("closed_utc"))
            if (not t.get("geschaetzt") or t.get("grund") != GESCHAETZT or not qd or qd in self.st["kopien"]
                    or (t.get("dealId"), qd) in storniert or zu is None or self.now - zu > NACHPRUEFEN):
                continue
            did = passende_position(t, eigene, vergeben, self.sperr)
            if did is None:
                continue
            try:
                q = self.quote(t["epic"])
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder
                self.ev("Kopie nicht wieder geführt", quelle_deal=qd, fehler=str(err)[:200])
                continue
            pos = eigene[did].get("position") or {}
            stop, ziel = _num(pos.get("stopLevel")), _num(pos.get("profitLevel"))
            self.st["kopien"][qd] = {
                "quelle": t["quelle"], "quelle_deal": qd, "epic": t["epic"], "richtung": int(t["richtung"]),
                "size": t["size"], "stop": stop, "ziel": ziel,
                "margin_eur": round(margin_eur(float(t["size"]), float(t["entry"]), q), 2),
                "risiko_eur": t.get("risiko_eur"), "dealId": did, "entry": t["entry"], "stop_start": t["stop_start"],
                "stop_quelle": stop, "ziel_quelle": ziel, "quelle_konto": _kurz(konto_von.get(qd)), "lot": q.lot,
                "eur_rate": q.eur_rate, "opened_utc": t["opened_utc"], "wieder_seit": self.stamp,
                **{f: t[f] for f in PLAENE if t.get(f)}}
            self.st["gesehen"].pop(qd, None)
            self.st["fertig"].pop(qd, None)
            vergeben.add(did)
            self.st["summe_eur"] = round(float(self.st["summe_eur"]) - float(t.get("eur") or 0), 2)
            self.st["summe_r"] = round(float(self.st["summe_r"]) - float(t.get("r") or 0), 4)
            self.st["trades"] = int(self.st["trades"]) - 1
            self.st["hoechst"] = max(float(self.st.get("hoechst") or self.kapital), self.stand())
            self.st.setdefault("storniert", []).append(
                {"dealId": t.get("dealId"), "quelle_deal": qd, "neu": did, "zeit": self.stamp, "r": t.get("r"),
                 "eur": t.get("eur")})
            self.ev("Kopie wieder geführt", quelle=t["quelle"], quelle_deal=qd, alt=t.get("dealId"), dealId=did,
                    zurueck_r=t.get("r"), zurueck_eur=t.get("eur"))

    def unklare(self, eigene: dict) -> None:
        """Eine Order ohne Antwort kann trotzdem angekommen sein. Liegt genau eine passende Position da, die keinem anderen Bot gehört, führt er
        sie als Kopie. Ein zweites Mal gesendet wird nie."""
        for qd, k in list(self.st["versuche"].items()):
            k = k if isinstance(k, dict) else {}            # bis 01.01.2027 stand hier nur die Uhrzeit
            did = None if qd in self.st["kopien"] else passende_position(
                k, eigene, {x["dealId"] for x in self.st["kopien"].values()} | self.fremd, self.sperr)
            if did is not None:
                entry = _num((eigene[did].get("position") or {}).get("level")) or k["entry"]
                self.st["kopien"][qd] = {**k, "dealId": did, "entry": entry}
                self.st["gesehen"].pop(qd, None)
                self.ev("Order ohne Antwort liegt beim Broker", quelle=k["quelle"], quelle_deal=qd, dealId=did, entry=entry)
            elif qd not in self.st["kopien"]:
                self.merke(qd, k.get("quelle") or "?", "Order im letzten Lauf ohne Antwort, nicht wiederholt")
            del self.st["versuche"][qd]

    def uebernehmen(self, deals: list[dict], quell_pos: dict, eigene: dict) -> None:
        """Eine Position dieses Kontos, die in keinem Buch steht und genau zu einem offenen Trade einer Quelle passt (Markt, Richtung,
        Stop, Ziel, nach der Quelle eröffnet): Die Order ging durch, aber der Stand des Laufs ging verloren. Er führt sie als Kopie, statt
        sie liegen zu lassen oder den Trade ein zweites Mal zu kopieren. Passen mehrere oder kann sie auch einem anderen Kopierer dieses
        Kontos gehören, kopiert er nichts und lässt alle liegen, der Abgleich meldet sie. Was zu einer Order eines anderen Kopierers passt,
        auf die noch keine Antwort kam, gehört ihm: Er findet sie im nächsten Lauf selbst (unklare)."""
        seine = {did for did in eigene for k in self.nachbar_offen if passende_position(k, {did: eigene[did]}, set(), self.sperr)}
        for d in deals:
            qd, p = d["dealId"], quell_pos.get(d["dealId"])
            if p is None or qd in {*self.st["kopien"], *self.st["fertig"], *self.st["gesehen"]}:
                continue
            pos, mk = p.get("position") or {}, p.get("market") or {}
            epic, stop = str(mk.get("epic") or pos.get("epic") or ""), _num(pos.get("stopLevel"))
            auf = _zeit(pos.get("createdDateUTC")) if pos.get("createdDateUTC") else None
            if not epic or epic in self.sperr or stop is None or auf is None:
                continue
            vergeben, ziel = {k["dealId"] for k in self.st["kopien"].values()} | self.fremd | seine, _num(pos.get("profitLevel"))
            passt = []
            for did, e in eigene.items():
                ep, em = e.get("position") or {}, e.get("market") or {}
                da = _zeit(ep.get("createdDateUTC")) if ep.get("createdDateUTC") else None
                es, ez = _num(ep.get("stopLevel")), _num(ep.get("profitLevel"))     # am Ziel sieht man die zwei Stücke der Groß-Box
                if (did not in vergeben and str(em.get("epic") or ep.get("epic") or "") == epic and ep.get("direction") == pos.get("direction")
                        and es is not None and abs(es - stop) <= 1e-5 * abs(stop) and (ez is None) == (ziel is None)
                        and (ziel is None or abs(ez - ziel) <= 1e-5 * abs(ziel)) and da is not None and auf <= da <= auf + self.frist + ZUORDNUNG):
                    passt.append((did, ep, da))
            if not passt:
                continue
            if len(passt) > 1:
                self.merke(qd, d["bot"], f"{len(passt)} Positionen ohne Buch passen dazu, nachsehen")
                continue
            andere = kopieren_auch(self.bot_id, self.konto_name, d["bot"])
            if andere:
                self.merke(qd, d["bot"], f"Position ohne Buch passt dazu, kann aber auch {', '.join(andere)} gehören, nachsehen")
                continue
            did, ep, da = passt[0]
            try:
                q = self.quote(epic)
                size, entry = float(ep["size"]), float(ep["level"])
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder, bis dahin keine zweite Order
                self.ev("Position ohne Buch nicht übernommen", quelle=d["bot"], quelle_deal=qd, dealId=did, fehler=str(err)[:200])
                self.warten.add(qd)
                continue
            seite = 1 if str(pos.get("direction")).upper() == "BUY" else -1
            self.st["kopien"][qd] = {
                "quelle": d["bot"], "quelle_deal": qd, "epic": epic, "richtung": seite, "size": size, "stop": _num(ep.get("stopLevel")),
                "ziel": _num(ep.get("profitLevel")), "margin_eur": round(margin_eur(size, entry, q), 2),
                "risiko_eur": round(size * abs(entry - stop) * euro_je_punkt(q), 2), "dealId": did, "entry": entry,
                "stop_start": _num(ep.get("stopLevel")), "stop_quelle": stop, "ziel_quelle": ziel, "quelle_konto": _kurz(d["konto"]),
                "lot": q.lot, "eur_rate": q.eur_rate, "opened_utc": da.strftime(FMT), "quelle_opened_utc": auf.strftime(FMT),
                "uebernommen": self.stamp,
                # ohne den alten Plan, aber so, dass die Zählung je Trade und in Prozent vom Konto ihn mitnimmt
                **({self.plan_feld: {"trade": str(d.get("trade") or qd), "konto_eur": self.stand()}} if self.einsatz is not None else {})}
            self.ev("Position ohne Buch übernommen", quelle=d["bot"], quelle_deal=qd, dealId=did, epic=epic, size=size, entry=entry)

    # ---- Standby ----

    def standby(self) -> str | None:
        """Standby (suche/VORAB_standby.yaml, Liste suche/standby.yaml): keine neue Kopie, offene Kopien laufen nach den
        Regeln zu Ende. Trades, die eine Quelle in dieser Zeit öffnet, kopiert er auch danach nicht."""
        g = standby_liste.grund(self.bot_id)
        if g != self.st.get("standby"):
            self.ev("Standby" if g else "Standby beendet", grund=g or self.st.get("standby"))
        self.st["standby"] = g
        return g

    # ---- Neue Kopien ----

    def offene_margin(self) -> float:
        return round(sum(float(k.get("margin_eur") or 0) for k in self.st["kopien"].values()), 2)

    def neue(self, deals: list[dict], quell_pos: dict, konten_ok: set[str], raus: dict[str, str],
             available: float | None, hedging: bool) -> None:
        for d in deals:
            qd, bot = d["dealId"], d["bot"]
            if qd in self.st["kopien"] or qd in self.st["gesehen"]:
                continue
            if qd in self.fremde and not self.doppelt:
                self.merke(qd, bot, "schon vom anderen Bündel dieses Kontos kopiert")
                continue
            p = quell_pos.get(qd)
            if p is None:
                if d["konto"] in konten_ok:
                    self.merke(qd, bot, "Quelle beim Broker schon zu")
                continue
            pos, mk = p.get("position") or {}, p.get("market") or {}
            epic = str(mk.get("epic") or pos.get("epic") or "")
            seite = 1 if str(pos.get("direction")).upper() == "BUY" else -1
            eroeffnet = _zeit(pos.get("createdDateUTC") or pos.get("createdDate"))
            stop, ziel = _num(pos.get("stopLevel")), _num(pos.get("profitLevel"))
            if eroeffnet is None or self.now - eroeffnet > self.frist:
                self.merke(qd, bot, f"älter als {int(self.frist.total_seconds() // 60)} Minuten")
                continue
            if not self.siegel:
                self.merke(qd, bot, "Siegel fehlt")
                continue
            if self.st.get("gebremst"):
                self.merke(qd, bot, f"Bremse: {self.bremse or 0:.0%} unter dem Höchststand".replace("%", " %"))
                continue
            if self.stand() <= 0:
                self.merke(qd, bot, "Konto leer: gedachter Kontostand 0 € oder darunter")
                continue
            if bot in raus:
                self.merke(qd, bot, "Mitglied raus: " + raus[bot])
                continue
            if not epic or epic in self.sperr:
                self.merke(qd, bot, f"Markt {epic or '?'} ist hier gesperrt")
                continue
            if stop is None:
                self.merke(qd, bot, "Quelle ohne Stop")
                continue
            if not hedging and any(k.get("epic") == epic for k in [*self.st["kopien"].values(), *self.fremde.values(), *self.nachbar]):
                self.merke(qd, bot, "ohne Hedging höchstens eine Kopie je Markt")
                continue
            try:
                q = self.quote(epic)
            except Exception as err:        # noqa: BLE001
                self.merke(qd, bot, f"Markt nicht lesbar ({type(err).__name__})")
                continue
            if not q.tradeable:
                self.merke(qd, bot, "Markt zu")
                continue
            kurs = q.offer if seite > 0 else q.bid
            dist = seite * (kurs - stop)
            if dist <= max(q.min_dist, 0.0):
                self.merke(qd, bot, "Kurs schon am oder hinter dem Stop der Quelle")
                continue
            risiko, plan = self.risiko_jetzt(), None
            if self.einsatz is not None:
                plan = self.einsatz.einsatz(d, epic, seite, eroeffnet, kurs * q.margin_pct / 100 / dist,
                                            None if available is None else available - self.frei_danach, raus)
                if plan.get("warten"):                     # Gold-Karte ohne Antwort: der nächste Lauf versucht es, bis die Frist um ist
                    continue
                if plan.get("grund"):
                    self.merke(qd, bot, plan["grund"], **{self.plan_feld: plan})
                    continue
                risiko = plan["ziel_eur"]
            size, warum = groesse(risiko, dist, q, self.faktor)
            if size is None:
                self.merke(qd, bot, warum)
                continue
            if plan is not None and "platz_eur" in plan and size * dist * euro_je_punkt(q) > plan["platz_eur"] + 0.01:
                self.merke(qd, bot, f"kleinste Größe passt nicht unter die Grenzen ({plan['platz_eur']:.2f} € Risiko frei)")
                continue
            marg = round(margin_eur(size, kurs, q), 2)
            if self.offene_margin() + marg > self.margin_anteil * self.stand():
                self.merke(qd, bot, f"Margin {self.offene_margin() + marg:.0f} € über "
                                    f"{self.margin_anteil * 100:.0f} % von {self.stand():.0f} €")
                continue
            if available is not None and available - marg < self.frei_danach:
                self.merke(qd, bot, f"beim Broker blieben nur {available - marg:.0f} € frei")
                continue
            body = {"epic": epic, "direction": "BUY" if seite > 0 else "SELL", "size": size, "guaranteedStop": False,
                    "stopLevel": _rund(stop, q)}
            if ziel is not None:
                body["profitLevel"] = _rund(ziel, q)
            info = {"quelle": bot, "quelle_deal": qd, "epic": epic, "richtung": seite, "size": size,
                    "stop": body["stopLevel"], "ziel": body.get("profitLevel"), "margin_eur": marg,
                    "risiko_eur": round(size * dist * euro_je_punkt(q), 2), **({self.plan_feld: plan} if plan else {})}
            if not self.send:
                self.ev("würde kopieren", kurs=kurs, **info)
                continue
            kopie = {**info, "entry": kurs, "stop_start": body["stopLevel"], "stop_quelle": stop, "ziel_quelle": ziel,
                     "quelle_konto": _kurz(d["konto"]), "lot": q.lot, "eur_rate": q.eur_rate, "opened_utc": self.stamp,
                     "quelle_opened_utc": eroeffnet.strftime(FMT)}
            self.merke_versuch(qd, kopie)
            try:
                self.nur_mein_konto()
                ref = self.client._request("POST", "/positions", json=body).json()["dealReference"]
                conf = self.client.confirm(ref)
            except Exception as err:        # noqa: BLE001 - nie wiederholen
                self.merke(qd, bot, f"Order fehlgeschlagen ({str(err)[:120]})")
                continue
            if str((conf or {}).get("dealStatus") or "").upper() == "REJECTED":
                self.merke(qd, bot, f"Order abgelehnt ({(conf or {}).get('reason')})")
                self.st["versuche"].pop(qd, None)
                continue
            deal = deal_aus_bestaetigung(conf)
            if not deal:
                self.merke(qd, bot, "Order ohne Deal-ID in der Bestätigung, nachsehen")
                continue
            entry = _num((conf or {}).get("level")) or kurs
            self.st["versuche"].pop(qd, None)
            self.st["kopien"][qd] = {**kopie, "dealId": deal, "entry": entry}
            if available is not None:
                available -= marg
            self.ev("kopiert", dealId=deal, entry=entry, **info)

    def merke_versuch(self, qd: str, kopie: dict) -> None:
        """Vor dem Senden: Kommt keine Antwort oder bricht der Lauf mitten in der Order ab, sendet der nächste Lauf nie ein zweites Mal und
        sucht die Position beim Broker (unklare)."""
        self.st.setdefault("versuche", {})[qd] = kopie


def quell_positionen(client, erwartet: set[str]) -> dict[str, dict]:
    """Die Positionen des Quellkontos, auf dem der Client gerade steht. Fehlt ein Trade, den das Buch noch offen nennt und der hier kopiert ist,
    liest er ein zweites Mal: Eine einzelne leere Antwort schließt nie eine Kopie."""
    hier = {str((p.get("position") or {}).get("dealId") or ""): p for p in client.positions()}
    if erwartet - set(hier):
        time.sleep(NOCHMAL_LESEN)
        hier |= {str((p.get("position") or {}).get("dealId") or ""): p for p in client.positions()}
    return {did: p for did, p in hier.items() if did}


def run(client, state: dict, now: datetime, send_orders: bool = True, jdir: Path = J,
        konten_daten: dict | None = None, regel: dict | None = None,
        gebucht: list[dict] | None = None, vorab: Path = VORAB) -> tuple[dict, list[dict], list[dict]]:
    """Ein Lauf des Bündels der Regeldatei `vorab`. Rückgabe: neuer Stand, Ereignisse, fertige Kopien. `gebucht` sind
    die fertigen Kopien aus trades.jsonl (ohne Angabe aus jdir/<bot_id>/trades.jsonl), für nachpruefen."""
    regel = regel or lade_regel(vorab)
    siegel = vorab_ok(vorab)
    lauf = Lauf(client, state, now, regel, send_orders, siegel=siegel)
    konto, konto_name = lauf.konto, lauf.konto_name
    if _norm(konto_name) not in {_norm(KONTO_NAME), _norm(V1_KONTO_NAME)}:   # nur die Konten der Kopierer
        lauf.ev("kein Konto", konto=str(regel.get("konto_name")))
        lauf.st["stand"] = lauf.stamp
        return lauf.st, lauf.log, []
    for k in (lauf.st.get("kopien") or {}).values():    # bis 23.12.2026 stand hier die volle Nummer, das Repo ist öffentlich
        if k.get("quelle_konto"):
            k["quelle_konto"] = _kurz(k["quelle_konto"])
    lauf.fremde = fremde_kopien(lauf.bot_id, jdir, lauf.nachbarn)
    lauf.nachbar = nachbar_kopien(lauf.bot_id, konto_name, jdir)
    lauf.nachbar_offen = nachbar_versuche(lauf.bot_id, konto_name, jdir)
    lauf.neue_regel(Path(vorab).name)
    lauf.st.setdefault("versuche", {})
    if not konto or konto.endswith(HAUPT_ENDUNG):
        lauf.ev("kein Konto", konto=konto_name)
        lauf.st["stand"] = lauf.stamp
        return lauf.st, lauf.log, []
    konten = client.accounts()
    lauf.kontenliste = {str(a["accountId"]) for a in konten if a.get("accountId")}
    acc = next((a for a in konten if str(a.get("accountId")) == konto), None)
    if acc is None or _norm(acc.get("accountName") or konto_name) != _norm(konto_name):
        lauf.ev("kein Konto", konto=konto_name)
        lauf.st["stand"] = lauf.stamp
        return lauf.st, lauf.log, []
    euro = str(acc.get("currency") or "EUR").upper() == str(regel.get("waehrung") or "EUR").upper()
    available = _num((acc.get("balance") or {}).get("available"))
    deals, gelesen, fehler = quell_deals(regel, jdir, konten_daten)
    for f in fehler:
        lauf.ev("Mitglied nicht lesbar", fehler=f)
    mitglied_konten = {d["konto"] for d in deals}
    if konto in mitglied_konten:                  # ein Mitglied auf diesem Konto: Quelle und Kopie wären nicht zu trennen
        lauf.ev("Mitglied auf dem Bündel-Konto, nichts kopiert")
        deals = [d for d in deals if d["konto"] != konto]
    try:
        vergleich = json.loads((jdir / "vergleich.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        vergleich = None
    raus = mitglieder_raus(regel, vergleich)
    vorher = client.account_id
    quell_pos, konten_ok = {}, set()
    try:
        for qk in sorted({d["konto"] for d in deals}):
            try:
                client.switch_account(qk)
                quell_pos.update(quell_positionen(client, {d["dealId"] for d in deals if d["konto"] == qk} & set(lauf.st["kopien"])))
                konten_ok.add(qk)
            except Exception as err:        # noqa: BLE001 - dann bleibt alles dieses Kontos, wie es ist
                lauf.ev("Quellkonto nicht lesbar", fehler=str(err)[:200])
        quell_pos = {d["dealId"]: quell_pos[d["dealId"]] for d in deals if d["dealId"] in quell_pos}
        client.switch_account(konto)
        eigene = {str((p.get("position") or {}).get("dealId")): p for p in client.positions()}
        if gebucht is None:
            gebucht = _lies_jsonl(jdir / lauf.bot_id / "trades.jsonl")
        lauf.unklare(eigene)
        lauf.nachpruefen(gebucht, eigene, deals)
        lauf.fuehren(deals, gelesen, quell_pos, konten_ok, eigene)
        ruht = lauf.standby()
        if not ruht:                                     # wer ruht, öffnet nichts: Was ohne Buch daliegt, ist nicht seins (Probe des Bot-Kontos)
            lauf.uebernehmen(deals, quell_pos, eigene)
        if regel.get("karte") or regel.get("plan"):
            lauf.einsatz.vorbereiten(jdir)
        neu = [d for d in deals if d["dealId"] not in {*lauf.st["kopien"], *lauf.st["gesehen"], *lauf.st["fertig"], *lauf.warten}]
        if neu:
            if ruht:                                     # auch der Hedging-Schalter des Kontos bleibt, wie er ist
                for d in neu:
                    lauf.merke(d["dealId"], d["bot"], ruht)
            elif not euro:
                for d in neu:
                    lauf.merke(d["dealId"], d["bot"], "Konto nicht in Euro")
            else:
                lauf.neue(neu, quell_pos, konten_ok, raus, available, lauf.hedging_an())
        lauf.aufraeumen({d["dealId"] for d in deals})
        if regel.get(mit_nachricht.FELD):
            lauf.st[mit_nachricht.FELD] = lauf.einsatz.stand()
        lauf.st["raus"] = raus
        lauf.st["stand"] = lauf.stamp
        return lauf.st, lauf.log, lauf.fertige
    except Exception as err:
        lauf.ev("Lauf abgebrochen", fehler=f"{type(err).__name__}: {str(err)[:200]}")
        lauf.st["stand"] = lauf.stamp
        raise Abgebrochen(lauf, err) from err
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != client.account_id:
                client.switch_account(vorher)


# --------------------------------------------------------------------------------------------------------------------
# Journal und Cockpit

def bewertung(trades: list[dict]) -> dict:
    r = [float(t["r"]) for t in trades if t.get("r") is not None]
    gew, verl = sum(x for x in r if x > 0), -sum(x for x in r if x < 0)
    pf = round(gew / verl, 2) if verl else None
    return {"trades": len(r), "summe_r": round(sum(r), 2), "gewinnfaktor": pf, "pf_r": pf,     # pf_r wie die anderen Bots
            "summe_eur": round(sum(float(t.get("eur") or 0) for t in trades), 2),           # liest das Cockpit
            "urteil": "Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3"}


def bewertung_verbund(trades: list[dict]) -> dict:
    """Wie bewertung, aber jeder Trade zählt mit seinem Einsatz: Ergebnis in Prozent des gedachten Kontos."""
    p = [t["pct"] for t in verbund.in_prozent(trades)]
    gew, verl = sum(x for x in p if x > 0), -sum(x for x in p if x < 0)
    return {"trades": len(p), "summe_pct": round(sum(p), 2), "gewinnfaktor": round(gew / verl, 2) if verl else None,
            "summe_eur": round(sum(float(t.get("eur") or 0) for t in trades), 2), "urteil": verbund.AUFSTIEG["text"]}


def status(st: dict, kapital: float = 700.0) -> str:
    if st.get("gebremst"):
        return f"Bremse seit {str(st['gebremst']['zeit'])[:16]} UTC, kopiert nichts Neues mehr, nur Kirons Entscheidung"
    n = len(st.get("kopien") or {})
    if st.get("standby"):
        return f"{st['standby']}. {n} Kopie{'n' if n != 1 else ''} noch offen"
    if st.get("pausiert"):
        return f"Pause seit {str(st['pausiert']['seit'])[:16]} UTC ({st['pausiert']['grund']}), zurück nur mit Kirons Wort"
    stand = float(kapital) + float(st.get("summe_eur") or 0)
    teil = f"{n} Kopie offen" if n == 1 else f"{n} Kopien offen"
    return f"{teil}, gedachter Kontostand {stand:.2f} € nach {int(st.get('trades') or 0)} fertigen Kopien"


def _risiko_naechste(st: dict, regel: dict) -> float:
    """Risiko der nächsten Kopie in Euro: fest oder 2 % des gedachten Kontostands (V1 mit wachsendem Einsatz)."""
    g = regel["geld"]
    if g.get("risiko_anteil") is None:
        return float(g["risiko_eur"])
    return round(float(g["risiko_anteil"]) * (float(g["kapital_eur"]) + float(st.get("summe_eur") or 0)), 2)


def zaehlt_ab(start: str | None, ab_utc: str | None) -> str | None:
    """Start für die Karte: der erste Lauf, aber nie vor dem Tag, ab dem die Regeldatei zählt (`ab_utc`). Sonst begännen die 61 Tage zu früh."""
    return max(start, ab_utc) if start and ab_utc else start


def cockpit(st: dict, alle: list[dict], regel: dict, vorab: Path = VORAB) -> dict:
    offen = [{k: v.get(k) for k in ("quelle", "epic", "richtung", "entry", "stop", "ziel", "size", "risiko_eur",
                                     "margin_eur", "opened_utc")} for v in (st.get("kopien") or {}).values()]
    text, test = regel.get("text") or REGEL, regel.get("backtest_text") or TEST
    vorab = Path(vorab)
    ab = st.get("regel_seit")
    bewerte = bewertung_verbund if regel.get("verbund") else bewertung
    mehr = {"mit_und_ohne": verbund.mit_und_ohne(alle, regel["verbund"])} if regel.get("verbund") else {}
    for feld in PLAENE[1:]:                 # die zwei Stücke eines Groß-Box-Trades zählen als ein Trade
        if regel.get(feld):
            mehr, alle = {feld: st.get(feld)}, gold_karte.je_trade(alle, gold_karte.offene_trades(st, feld), feld)
    ab_utc = next((regel[f]["ab_utc"] for f in PLAENE if (regel.get(f) or {}).get("ab_utc")), None)
    return {"bot": bot_id(regel), "name": regel.get("name") or NAME, "konto": regel.get("konto_name") or KONTO_NAME,
            "stand": st.get("stand"), "start": zaehlt_ab(st.get("start"), ab_utc),
            "status": status(st, regel["geld"]["kapital_eur"]), "regel": text, "backtest": test, "test": test,
            "vorab": f"suche/{vorab.name}", "vorab_ok": vorab_ok(vorab),
            "mitglieder": list((regel.get("mitglieder") or {}).keys()),
            "auslaufend": list((regel.get("auslaufend") or {}).keys()),
            "raus": st.get("raus") or {}, "kapital_eur": regel["geld"]["kapital_eur"],
            "kontostand_gedacht_eur": round(float(regel["geld"]["kapital_eur"]) + float(st.get("summe_eur") or 0), 2),
            "risiko_naechste_kopie_eur": _risiko_naechste(st, regel),
            "hedging": st.get("hedging"), "standby": st.get("standby"), "offen": offen, "zusammenfassung": bewerte(alle), **mehr,
            "regel_seit": ab, "regeln_vorher": st.get("regeln") or [],
            "seit_regel": bewerte([t for t in alle if str(t.get("opened_utc") or "") >= str(ab)]) if ab else None,
            "letzte_trades": alle[-10:]}


def _ohne_zeit(st: dict) -> dict:
    return {k: v for k, v in (st or {}).items() if k != "stand"}


def _lies_jsonl(path: Path) -> list[dict]:
    out = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError):
                out.append(json.loads(line))
    return out


def stornieren(st: dict, jdir: Path) -> int:
    """Falsche Buchungen, die nachpruefen zurückgenommen hat, kommen aus trades.jsonl nach storniert.jsonl. Nichts geht
    verloren, jede Zeile steht danach in storniert.jsonl mit Zeit und neuer Deal-ID. Rückgabe: Zahl der Zeilen."""
    weg = {(s["dealId"], s["quelle_deal"]): s for s in st.get("storniert") or []}
    pfad = jdir / "trades.jsonl"
    if not weg or not pfad.exists():
        return 0
    bleiben, raus = [], []
    for line in pfad.read_text(encoding="utf-8").splitlines():
        try:
            t = json.loads(line)
        except ValueError:
            bleiben.append(line)
            continue
        s = weg.get((t.get("dealId"), t.get("quelle_deal")))
        if s is None:
            bleiben.append(line)
        else:
            raus.append({**t, "storniert": s["zeit"], "neue_dealId": s["neu"],
                         "warum": "Kopie lag noch offen, falsche Deal-ID bis 26.11.2026"})
    if raus:
        with open(jdir / "storniert.jsonl", "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in raus)
        pfad.write_text("".join(line + "\n" for line in bleiben), encoding="utf-8")
    return len(raus)


def schreiben(st: dict, log: list[dict], fertige: list[dict], regel: dict, jdir: Path | None = None,
              cockpit_pfad: Path | None = None, vorab: Path = VORAB) -> bool:
    """Schreibt Zustand, Log, Kopien und Cockpit. Hat sich außer der Uhrzeit nichts geändert, schreibt der Lauf nichts.
    Ohne Angabe: journal/<bot_id>/ und journal/<bot_id>.json. Nie die Dateien eines anderen Bots oder Bündels."""
    eigen = bot_id(regel)
    jdir = Path(jdir) if jdir is not None else J / eigen
    cockpit_pfad = Path(cockpit_pfad) if cockpit_pfad is not None else J / f"{eigen}.json"
    andere = {n for b in ALLE_KOPIERER if b != eigen for n in (b, f"{b}.json")}
    for p in (jdir, cockpit_pfad):
        if p.name in FREMDE_DATEIEN or p.name in andere:
            raise RuntimeError(f"{p} gehört einem anderen Bot")
    if cockpit_pfad.suffix != ".json":                    # nie eine Regeldatei überschreiben
        raise RuntimeError(f"{cockpit_pfad} ist keine Karte im Journal")
    pfad = jdir / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    if alt is not None and not log and not fertige and _ohne_zeit(alt) == _ohne_zeit(st) and cockpit_pfad.exists():
        return False
    jdir.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(st, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    stornieren(st, jdir)
    for name, rows in (("log.jsonl", log), ("trades.jsonl", fertige)):
        if rows:
            with open(jdir / name, "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows)
    alle = _lies_jsonl(jdir / "trades.jsonl")
    cockpit_pfad.write_text(json.dumps(cockpit(st, alle, regel, vorab), ensure_ascii=False, indent=1, default=str)
                            + "\n", encoding="utf-8")
    return True


# buendel9 ohne Gold, Gold-Bündel, V1 mit wachsendem Einsatz (Standby), V1 mit regelmäßigen Bots, Verbund-Bot, Gold-Karte, Wochenplan,
# Mit der Nachricht
LAUFENDE_REGELN = (VORAB_OHNE_GOLD, VORAB_GOLD, VORAB_V1, VORAB_V1_REGEL, VORAB_VERBUND, VORAB_KARTE, VORAB_WOCHE, VORAB_NACHRICHT)


def ein_kopierer(client, vorab: Path, dry_run: bool = False, now: datetime | None = None) -> dict:
    """Ein Lauf eines Kopierers mit einer schon angemeldeten Sitzung: Zustand lesen, run, Ergebnis zeigen, schreiben."""
    regel = lade_regel(vorab)
    path = J / bot_id(regel) / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    try:
        st, log, fertige = run(client, state, now or datetime.now(timezone.utc), send_orders=not dry_run, regel=regel,
                               vorab=vorab)
    except Abgebrochen as err:              # was bis dahin beim Broker geschah, gehört ins Buch, der Lauf gilt trotzdem als gescheitert
        if not dry_run:
            schreiben(*err.ergebnis, regel, vorab=vorab)
        raise
    out = {"bot": bot_id(regel), "ereignisse": log, "fertig": fertige,
           "status": status(st, regel["geld"]["kapital_eur"])}
    print(json.dumps(out, ensure_ascii=False, default=str))
    if not dry_run:
        schreiben(st, log, fertige, regel, vorab=vorab)
    return out


def main(argv: list[str]) -> int:
    """Alle Kopierer eines Laufs teilen EINE Anmeldung. Bis zum 26.11.2026 meldete sich jeder in einem eigenen Schritt
    an. Im ersten Lauf mit V1 (26.11.2026 14:19 UTC) kamen drei Anmeldungen kurz hintereinander, Capital.com antwortete
    gold-buendel, v1-wachsend und danach der Kunden-Stimmung mit "Rate-Limit erreicht für /session", auch nach drei
    Versuchen in 12 s. Ein Fehler in einem Kopierer hält die anderen nie auf. Dann endet der Lauf mit 1, damit die
    Wache den Schritt als gescheitert zählt."""
    import traceback

    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    ap.add_argument("--regel", action="append", default=None,
                    help="Regeldatei eines Kopierers, auch mehrmals in der Reihenfolge des Laufs (Standard: buendel9 "
                         "ohne Gold)")
    args = ap.parse_args(argv)
    erlaubt = {x.resolve() for x in LAUFENDE_REGELN}
    vorabs: list[Path] = []
    for r in args.regel or [str(VORAB_OHNE_GOLD.relative_to(ROOT))]:
        vorab = ROOT / r
        if vorab.resolve() not in erlaubt:
            raise SystemExit(f"{r} ist keine Regeldatei eines laufenden Bündels")
        if vorab.resolve() in {v.resolve() for v in vorabs}:
            raise SystemExit(f"{r} steht zweimal da, jeder Kopierer läuft höchstens einmal je Lauf")
        vorabs.append(vorab)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten, Bündel übersprungen")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    gescheitert = []
    try:
        for vorab in vorabs:
            try:
                ein_kopierer(client, vorab, args.dry_run)
            except Exception as err:        # noqa: BLE001 - die anderen Kopierer laufen weiter
                gescheitert.append(vorab.name)
                print(json.dumps({"regel": f"suche/{vorab.name}", "fehler": f"{type(err).__name__}: {str(err)[:300]}"},
                                 ensure_ascii=False))
                traceback.print_exc()
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    return 1 if gescheitert else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
