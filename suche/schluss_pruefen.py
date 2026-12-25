"""Prüft jeden Schlusskurs, den ein Bot selbst gebucht hat, einmal in der Kontoaktivität nach und berichtigt ihn.

Schließt ein Bot zum Markt, bucht er den Kurs aus der Bestätigung von Capital.com. Dieser Kurs ist manchmal falsch:
- 18.11.2026 gold-cb: bestätigt 3849,28, geschlossen bei 3773,50 (das Konto belegt es). Seitdem prüft der Gold-Bot jeden
  eigenen Schluss nach (gold/bot/runner.py, check_bot_closes). Dieses Programm macht dasselbe für die anderen Bots.
- 27.11.2026 modell-indizes: bestätigt 0,24, die Position lag noch da.
- 08.12.2026 buendel9, Nikkei: bestätigt 58.993,6, zwei andere Bots bekamen in derselben Minute 59.890,3 und 59.902,8.
- 19.12.2026 krypto-bollinger, Ether: bestätigt 1.525,74 (genau der Einstieg), der Markt stand bei rund 1.557.
suche/schluss.py fängt grobe Fälle beim Schließen ab. Direkt danach ist die Kontoaktivität aber meist noch leer, darum
kommt der sichere Kurs erst ein paar Minuten später.

Was es ändert: nur die Zeilen in journal/<bot>/trades.jsonl. Der alte Kurs bleibt als `exit_confirm` in der Zeile stehen,
`exit_geprueft` sagt, dass nachgesehen wurde (false: der Broker zeigt den Schluss auch nach 24 Stunden nicht, bis dahin
sieht jeder Lauf wieder nach). Ein Trade der Groß-Box besteht aus mehreren Teilen mit eigenem Schluss, dort stehen diese
Felder an jedem Teil, den der Bot selbst geschlossen hat oder dessen Schluss er nur schätzte. Short nach Spätmeldung hat
zwei Schlüsse je Zeile, dort heißen sie aktie_exit_confirm, us500_exit_geprueft und so weiter. Der Zwilling
gold-ausbruch4h-vier führt seine Stücke in stuecke.jsonl und zählt Runden in trades.jsonl: Berichtigt wird das Stück, und
seine Runde wird neu zusammengezählt. Zeigt der Broker zu einem geschätzten Schluss einen Ausstieg von Hand, steht das
danach auch im Grund. Jede Berichtigung steht im Log des Bots. Die Zustände der Bots (Summe R für die Pause, Kontostand
der Bündel) rechnet es nicht um. Es sendet keine Order und liest beim Broker nur. Gibt es nichts nachzuprüfen, meldet es
sich gar nicht erst an. Einmal in der Stunde vergleicht es mit derselben Anmeldung die Konten mit dem Buch der Bots
(suche/abgleich.py).

    python -m suche.schluss_pruefen                # nachprüfen und schreiben
    python -m suche.schluss_pruefen --nur-zeigen   # nur zeigen, was offen ist, ohne Anmeldung
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = ROOT / "journal"
EINZELN = ("krypto-bollinger", "krypto-ausbruch4h", "welt-ausbruch4h", "modell-indizes", "vix-sprung", "williams-us",
           "gold-ausbruch4h", "tokio-usdjpy", "uebung-gold-hoch15", "uebung-gold-schub", "uebung-krypto-us100",
           "uebung-krypto-band4h", "uebung-coinbase", "gold-praezise", "oel-schock", "us100-vorboerse",
           "band-ausbruch2h")      # Stop-Abstand steht in `dist`
KOPIEN = ("buendel9", "gold-buendel", "v1-wachsend", "v1-regelmaessig", "verbund", "gold-karte", "wochenplan", "nachlegen", "mit-nachricht")      # Stop-Abstand ist Einstieg minus `stop_start`
TEILE = ("gold-grossbox",)                                 # ein Trade aus mehreren `teile`, jeder mit eigenem Schluss
RUNDEN = ("gold-ausbruch4h-vier",)                         # Stücke in stuecke.jsonl (wie EINZELN), Runden in trades.jsonl
# Nur Bots aus demselben Workflow (demo-bots.yml). Die Dateien der Pine-Bots, Scalper, Gold-Staffel und Gold-Zonen schreibt
# der 5-Minuten-Lauf. Änderte dieser Schritt dort eine Zeile, während der andere Lauf eine anhängt, ließe sich das Journal
# des ganzen Laufs nicht mehr sichern.
PAARE = ("spaetmelder-short",)         # zwei Schlüsse je Zeile, Felder aktie_* (Verkauf) und us500_* (Kauf)
BOTS = EINZELN + KOPIEN + TEILE + RUNDEN + PAARE
# Ordner der Rücksetzer (R3, R5, US500), London-, Vortag- und Noise-Bots: Felder `side`, `reason` und `stop_dist` oder
# `stop_level`. In einer Datei stehen mehrere Bots, und ein Konto kann nach der Prüfung zu einem anderen Bot wechseln.
# Darum kommt das Konto aus der Zeile, dort steht es gekürzt.
ALTE = ("demo-bots", "us500-bot", "us100-ruecksetzer", "us30-ruecksetzer", "r7-nasdaq-bot", "r6-bots", "london-bot")
VOM_BROKER = ("stop", "ziel", "einstand")                  # diese Kurse kommen schon aus der Kontoaktivität
ALTE_VOM_BROKER = ("Stop beim Broker", "Ziel beim Broker", "von Hand geschlossen", "Zwangsschließung (zu wenig Margin)")
WARTEN = pd.Timedelta(minutes=10)      # so lange nach dem Schluss sieht es frühestens nach
AUFGEBEN = pd.Timedelta(hours=24)      # so lange sucht es jeden Lauf wieder, wenn der Broker den Schluss noch nicht zeigt
FRIST = pd.Timedelta(days=30)          # ältere Trades bleiben, wie sie sind (wie beim Gold-Bot)
VOR, NACH = pd.Timedelta(minutes=2), pd.Timedelta(minutes=15)      # Fenster um den Lauf, der geschlossen hat
VOR_LANG = pd.Timedelta(hours=23)      # Fenster für geschätzte Schlüsse, PAARE und ALTE: Sie buchen einen Schluss ohne Beleg
#                                        erst Läufe später. Mit NACH bleibt es unter dem einen Tag, den Capital.com erlaubt
HOECHSTENS = 40                        # Abfragen je Lauf, der Rest kommt im nächsten
GLAUBHAFT = 0.2                        # weiter als 20 % vom Einstieg ist kein Schlusskurs (0,24 am 27.11.2026)


def _zeit(x) -> pd.Timestamp | None:
    t = pd.to_datetime(x, utc=True, errors="coerce")
    return None if pd.isna(t) else t


def _zahl(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def offen(t: dict, jetzt: pd.Timestamp) -> bool:
    """Hat der Bot diesen Trade selbst geschlossen, und ist der Schlusskurs noch nicht nachgeprüft?"""
    grund = str(t.get("grund") or "").lower()
    zu = _zeit(t.get("closed_utc"))
    if ("exit_geprueft" in t or t.get("geschaetzt") or t.get("exit_geschaetzt")      # geschätzte führt der Bot selbst nach
            or not grund or grund in VOM_BROKER or grund.startswith("beim broker")
            or not t.get("dealId") or zu is None or None in (_zahl(t.get("entry")), _zahl(t.get("exit")))):
        return False
    return WARTEN <= jetzt - zu <= FRIST


def _aus_alten(t: dict) -> dict:
    """Ein Trade aus `ALTE` mit den Feldnamen von `EINZELN`. Diese Bots führen einen geschätzten Schluss nie nach, darum
    ist er offen, egal welcher Grund dasteht."""
    grund = str(t.get("reason") or "")
    if t.get("geschaetzt"):
        grund = "geschätzt"
    elif grund in ALTE_VOM_BROKER or grund.isupper():          # eine unbekannte Quelle steht dort in Großbuchstaben
        grund = "stop"
    dist = _zahl(t.get("stop_dist"))
    if not dist and None not in (_zahl(t.get("entry")), _zahl(t.get("stop_level"))):
        dist = abs(float(t["entry"]) - float(t["stop_level"]))
    return {**t, "richtung": 1 if t.get("side") == "long" else -1, "grund": grund, "dist": dist or None,
            "geschaetzt": False, "lang": True}


def _aus_paar(t: dict, bein: str) -> dict:
    """Ein Teil eines Paars. Es läuft 60 Handelstage, darum misst GLAUBHAFT dort am gebuchten Schluss (`bezug`)."""
    s = {f: t[f"{bein}_{f}"] for f in ("dealId", "size", "entry", "exit", "grund", "closed_utc", "exit_geprueft")
         if f"{bein}_{f}" in t}
    if t.get(f"{bein}_exit_geschaetzt"):
        s["grund"] = "geschätzt"
    return {**s, "epic": t.get("epic") if bein == "aktie" else "US500", "opened_utc": t.get("opened_utc"),
            "richtung": -1 if bein == "aktie" else 1, "bezug": s.get("exit"), "lang": True}


def stuecke(bot: str, t: dict) -> list[tuple[int | str | None, dict]]:
    """Was beim Broker einzeln schloss, als (Nummer des Teils, Trade): der Trade selbst mit der Nummer None oder jeder Teil
    eines Trades aus `TEILE`, bei `PAARE` mit seinem Namen statt der Nummer. Ein Teil der Groß-Box ohne eigene Schlusszeit
    (gebucht bis zum 22.12.2026) bekommt die des Trades: Bis dahin schloss der Bot nur den letzten Rest eines Trades
    selbst. `selbst` heißt, der Bot hat geschlossen, auch wenn der Grund wie ein Stop am Einstieg heißt ("einstand")."""
    if bot in ALTE:
        return [(None, _aus_alten(t))]
    if bot in PAARE:
        return [(bein, _aus_paar(t, bein)) for bein in ("aktie", "us500")]
    if bot in EINZELN + RUNDEN and t.get("exit_geschaetzt"):   # auch sie lesen einen geschätzten Schluss nie nach
        return [(None, {**t, "grund": "geschätzt", "exit_geschaetzt": False, "lang": True})]
    if bot not in TEILE:
        return [(None, t)]
    kopf = {k: t[k] for k in ("id", "epic", "opened_utc", "closed_utc") if k in t}
    return [(nr, {**kopf, **{k: v for k, v in teil.items() if v is not None}, "geschaetzt": False,
                  "lang": bool(teil.get("geschaetzt")), "grund": "selbst" if teil.get("selbst") else
                  "geschätzt" if teil.get("geschaetzt") else teil.get("grund")})
            for nr, teil in enumerate(t.get("teile") or [])]


def _setze(t: dict, nr: int | str | None, felder: dict) -> dict:
    if nr is None:
        return {**t, **felder}
    if isinstance(nr, str):
        return {**t, **{f"{nr}_{k}": v for k, v in felder.items()}}
    return {**t, "teile": [{**teil, **felder} if i == nr else teil for i, teil in enumerate(t["teile"])]}


def _abgehakt(bot: str, t: dict, nr: int | str | None, quelle: str) -> dict:
    """Die Zeile, wenn der Broker den Schluss zeigt. Eine Schätzung ist dann keine mehr, und ihr Grund heißt nach der
    Quelle: Sie steht als Stop da, auch wenn Kiron von Hand geschlossen hat, und einen Hand-Ausstieg zählt der Aufstieg
    nicht mit (suche/VORAB_aufstieg_regel.yaml). Hatte der Bot vorher selbst geschlossen, bleibt sein Grund."""
    from suche.demo_bots import GRUND
    teil = (t["teile"][nr] if isinstance(nr, int) else t if nr is None else
            {k.removeprefix(f"{nr}_"): v for k, v in t.items() if k.startswith(f"{nr}_")})
    felder = {f: False for f in ("geschaetzt", "exit_geschaetzt") if teil.get(f)}
    feld = "reason" if bot in ALTE else "grund"
    alt = str(teil.get(feld) or "")
    if felder and quelle != "SL" and (alt in VOM_BROKER + ALTE_VOM_BROKER or alt.startswith("beim Broker")):
        name = quelle or "unbekannt"
        felder[feld] = GRUND.get(name, name) if bot in ALTE else "ziel" if name == "TP" else f"beim Broker ({name})"
    neu = _setze(t, nr, {"exit_geprueft": True, **felder})
    if isinstance(nr, str) and felder:
        neu["exit_geschaetzt"] = any(neu.get(f"{bein}_exit_geschaetzt") for bein in ("aktie", "us500"))
    return neu


def schlusskurs(client, t: dict, jetzt: pd.Timestamp) -> tuple[float | None, str]:
    """(Kurs, Quelle), zu dem die Position laut Kontoaktivität schloss, (None, "") ohne eindeutigen Schluss. Das Fenster
    beginnt erst kurz vor dem Schluss: Die Eröffnung steht dort auch, mit dem Einstiegskurs, und darf nie als Schluss
    gelten."""
    from gold.bot.runner import _activity_rows, close_activity
    zu = _zeit(t["closed_utc"])
    auf = _zeit(t.get("opened_utc"))
    von = zu - VOR
    if t.get("lang"):                       # die Eröffnung kann ein paar Minuten nach `opened_utc` liegen (Zeit des Laufs)
        von = min(von, zu - VOR_LANG if auf is None else max(zu - VOR_LANG, auf + pd.Timedelta(minutes=5)))
    if auf is not None:
        von = max(von, auf + pd.Timedelta(minutes=1))
    bis = min(zu + NACH, jetzt)
    if von >= bis:
        return None, ""
    zeilen = [z for z in _activity_rows(client, t["dealId"], von.to_pydatetime(), bis.to_pydatetime())
              if _zeit(z.get("dateUTC")) is not None and von <= _zeit(z["dateUTC"]) <= bis]
    schluss = close_activity(zeilen, von.isoformat()) or {}
    kurs = _zahl(schluss.get("level"))
    if not kurs or abs(kurs / float(t.get("bezug") or t["entry"]) - 1) > GLAUBHAFT:
        return None, ""
    return kurs, str(schluss.get("source") or "")


def berichtigt(bot: str, t: dict, kurs: float, lot: float, eur_kurs: float | None, stempel: str) -> dict:
    """Die Zeile mit dem Kurs aus der Kontoaktivität. R und Geld ändern sich nur um den Unterschied der beiden Kurse, so
    bleibt alles andere darin stehen (Nachtgebühr). `eur_kurs`: Währung des Marktes je Euro. `closed_utc`, `grund`,
    `quelle` und `dealId` bleiben unverändert."""
    entry, alt = float(t["entry"]), float(t["exit"])
    mehr = int(t["richtung"]) * (float(kurs) - alt)
    abstand = abs(entry - float(t["stop_start"])) if bot in KOPIEN else float(t["dist"])
    geld = mehr * float(t["size"]) * lot
    neu = {**t, "exit": round(float(kurs), 4), "exit_confirm": t["exit"], "berichtigt": stempel}
    for feld, plus, stellen in (("r", mehr / abstand, 4 if bot in KOPIEN else 3), ("r_roh", mehr / abstand, 3),
                                ("pnl_waehrung", geld, 2), ("pnl_usd", geld, 2),
                                ("pnl_eur", geld / eur_kurs if eur_kurs else None, 2),
                                ("eur", geld / eur_kurs if eur_kurs else None, 2)):
        if t.get(feld) is not None and plus is not None:
            neu[feld] = round(float(t[feld]) + plus, stellen)
    return neu


def berichtigt_teil(t: dict, nr: int, kurs: float, lot: float, eur_kurs: float | None, stempel: str) -> dict:
    """Der Trade aus mehreren Teilen mit dem richtigen Schlusskurs für Teil `nr`. Der Schlusskurs des Trades ist wie beim
    Buchen das Mittel der Teile nach Größe, R zählt auf die geplante Größe (gold/grossbox_bot.py, buchen). R und Geld
    ändern sich nur um den Unterschied der beiden Kurse. Der Trade behält seinen ersten Schlusskurs in `exit_confirm`,
    auch wenn zwei Teile falsch waren."""
    teil = t["teile"][nr]
    neu = _setze(t, nr, {"exit": round(float(kurs), 4), "exit_confirm": teil["exit"], "berichtigt": stempel})
    groesse = sum(float(x["size"]) for x in neu["teile"])
    geld = int(t["richtung"]) * (float(kurs) - float(teil["exit"])) * float(teil["size"])
    neu.update(exit=round(sum(float(x["size"]) * float(x["exit"]) for x in neu["teile"]) / groesse, 2),
               exit_confirm=t.get("exit_confirm", t["exit"]), berichtigt=stempel)
    plan = max(float(t.get("size_geplant") or 0), groesse)
    for feld, plus, stellen in (("r", geld / (plan * float(t["dist"])), 3), ("pnl_usd", geld * lot, 2),
                                ("pnl_eur", geld * lot / eur_kurs if eur_kurs else None, 2)):
        if t.get(feld) is not None and plus is not None:
            neu[feld] = round(float(t[feld]) + plus, stellen)
    return neu


def berichtigt_alt(t: dict, kurs: float, lot: float, eur_kurs: float | None, stempel: str) -> dict:
    """Wie berichtigt() für die Felder von `ALTE`. Der Kurs behält sechs Stellen, dort stehen auch Devisen."""
    s = _aus_alten(t)
    mehr = s["richtung"] * (float(kurs) - float(t["exit"]))
    geld = mehr * float(t["size"]) * lot
    neu = {**t, "exit": round(float(kurs), 6), "exit_confirm": t["exit"], "berichtigt": stempel}
    for feld, plus, stellen in (("r", mehr / s["dist"] if s["dist"] else None, 3),
                                ("pct", mehr / float(t["entry"]) * 100, 4), ("pnl", geld, 4),
                                ("pnl_eur", geld / eur_kurs if eur_kurs else None, 2)):
        if t.get(feld) is not None and plus is not None:
            neu[feld] = round(float(t[feld]) + plus, stellen)
    return neu


def berichtigt_paar(t: dict, bein: str, kurs: float, lot: float, eur_kurs: float | None, stempel: str) -> dict:
    """Das Paar aus Aktie und US500 mit dem richtigen Schlusskurs für einen Teil (suche/spaetmelder_bot.py, buchen)."""
    s = _aus_paar(t, bein)
    geld = s["richtung"] * (float(kurs) - float(s["exit"])) * float(s["size"]) * lot
    r = geld / float(t["r_usd"]) if t.get("r_usd") else None
    neu = _setze({**t, "berichtigt": stempel}, bein, {"exit": round(float(kurs), 4), "exit_confirm": s["exit"]})
    for feld, plus, stellen in (("r", r, 3), ("r_roh", r, 3), (f"pnl_{bein}_usd", geld, 2), ("pnl_usd", geld, 2),
                                ("pnl_eur", geld / eur_kurs if eur_kurs else None, 2)):
        if t.get(feld) is not None and plus is not None:
            neu[feld] = round(float(t[feld]) + plus, stellen)
    return neu


def _neu_gerechnet(bot: str, t: dict, nr: int | str | None, *wie) -> dict:
    if bot in ALTE:
        return berichtigt_alt(t, *wie)
    if bot in PAARE:
        return berichtigt_paar(t, nr, *wie)
    return berichtigt(bot, t, *wie) if nr is None else berichtigt_teil(t, nr, *wie)


def datei(journal: Path, bot: str) -> Path:
    """Die Datei mit den Schlüssen des Bots: seine Trades, beim Zwilling mit vier Startzeiten seine Stücke."""
    return journal / bot / ("stuecke.jsonl" if bot in RUNDEN else "trades.jsonl")


def _schluessel(stueck: dict) -> tuple:
    return stueck.get("versatz"), stueck.get("id")


def fertige_stuecke(journal: Path, bot: str) -> set[tuple]:
    """Die Stücke, deren Runde schon in trades.jsonl steht. Solange eine Runde offen ist, liegt ihr Stück auch noch im Zustand
    des Bots, und den fasst dieses Programm nicht an. Es prüft das Stück dann, wenn die Runde fertig ist."""
    return {_schluessel(s) for z in _zeilen(journal / bot / "trades.jsonl") if z.strip() for s in json.loads(z)["stuecke"]}


def runde_nachziehen(zeilen: list[str], neu: dict, stempel: str) -> list[str]:
    """Die Zeilen von trades.jsonl, in denen die Runde des berichtigten Stücks neu zusammengezählt ist, gerechnet wie beim
    Buchen (gold/ausbruch4h_vier.py, runde_fertig). `r_confirm` ist das R der Runde vor der ersten Berichtigung."""
    from gold.ausbruch4h_vier import runde_fertig
    out = []
    for z in zeilen:
        t = json.loads(z) if z.strip() else {}
        if any(_schluessel(s) == _schluessel(neu) for s in t.get("stuecke") or []):
            teile = [{**s, **{f: neu.get(f) for f in ("r", "pnl_eur", "grund")}} if _schluessel(s) == _schluessel(neu) else s
                     for s in t["stuecke"]]
            t = {**t, **runde_fertig({"id": t["id"], "stuecke": teile}), "r_confirm": t.get("r_confirm", t["r"]),
                 "berichtigt": stempel}
            z = json.dumps(t, ensure_ascii=False, default=str)
        out.append(z)
    return out


def _schreiben(pfad: Path, zeilen: list[str]) -> None:
    text = "\n".join(zeilen) + "\n"
    if zeilen and text != pfad.read_text(encoding="utf-8"):
        pfad.write_text(text, encoding="utf-8")


def _zeilen(pfad: Path) -> list[str]:
    return pfad.read_text(encoding="utf-8").splitlines() if pfad.exists() else []


def auftraege(journal: Path, jetzt: pd.Timestamp, hoechstens: int = HOECHSTENS) -> dict[str, list[int]]:
    """Je Bot die Zeilen seiner trades.jsonl, die noch nachgeprüft werden, die neuesten zuerst."""
    alle = []
    for bot in BOTS + ALTE:
        fertig = fertige_stuecke(journal, bot) if bot in RUNDEN else None
        for i, zeile in enumerate(_zeilen(datei(journal, bot))):
            t = json.loads(zeile) if zeile.strip() else {}
            if (fertig is None or _schluessel(t) in fertig) and any(offen(s, jetzt) for _, s in stuecke(bot, t)):
                alle.append((_zeit(t["closed_utc"]), bot, i))
    out: dict[str, list[int]] = {}
    for _, bot, i in sorted(alle, reverse=True)[:hoechstens]:
        out.setdefault(bot, []).append(i)
    return out


def nach_konto(auf: dict[str, list[int]], konten: dict[str, str], journal: Path) -> dict[tuple[str, str], list[int]]:
    """Die Zeilen aus auftraege() je (Konto, Bot), das Konto ist leer, wenn es nicht bekannt ist."""
    out: dict[tuple[str, str], list[int]] = {}
    for bot, nummern in auf.items():
        zeilen = _zeilen(datei(journal, bot))
        for i in nummern:
            konto = konten.get(str(json.loads(zeilen[i]).get("konto") or "") if bot in ALTE else bot) or ""
            out.setdefault((konto, bot), []).append(i)
    return out


def pruefe(client, konten: dict[str, str], journal: Path, jetzt: datetime, hoechstens: int = HOECHSTENS) -> list[dict]:
    """Prüft alle offenen Zeilen nach und schreibt sie. Rückgabe: eine Angabe je geprüftem Trade oder Teil. Ist ein
    Konto oder die Kontoaktivität nicht lesbar, bleibt die Zeile, wie sie ist, und der nächste Lauf versucht es wieder."""
    from suche.demo_bots import eur_rate, quote_from_market
    ts = _zeit(jetzt)
    stempel = ts.isoformat(timespec="seconds")
    ergebnis, rates = [], {}
    # Bots auf demselben Konto nacheinander: Capital.com nimmt nur wenige Wechsel kurz hintereinander an
    for (konto, bot), nummern in sorted(nach_konto(auftraege(journal, ts, hoechstens), konten, journal).items()):
        if not konto:
            ergebnis.append({"bot": bot, "ergebnis": "kein Konto"})
            continue
        try:
            client.switch_account(konto)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            ergebnis.append({"bot": bot, "ergebnis": f"Konto nicht erreichbar: {type(err).__name__}"})
            continue
        pfad = datei(journal, bot)
        runden_pfad = journal / bot / "trades.jsonl" if bot in RUNDEN else None
        zeilen, log = _zeilen(pfad), []
        runden = _zeilen(runden_pfad) if runden_pfad else []
        for i, nr in [(n, nr) for n in nummern for nr, s in stuecke(bot, json.loads(zeilen[n])) if offen(s, ts)]:
            t = json.loads(zeilen[i])
            s = dict(stuecke(bot, t))[nr]
            name = t.get("bot") or bot if bot in ALTE else bot
            wer = {"bot": name, "trade": t.get("id"), "zu": s["closed_utc"],
                   **({} if nr is None else {"teil": nr if isinstance(nr, str) else nr + 1})}
            try:
                kurs, quelle = schlusskurs(client, s, ts)
                if kurs is not None:
                    wer["quelle"] = quelle
                if kurs is None and ts - _zeit(s["closed_utc"]) < AUFGEBEN:
                    ergebnis.append({**wer, "ergebnis": "Schluss noch nicht in der Kontoaktivität"})
                    continue
                if kurs is None:
                    neu = _setze(t, nr, {"exit_geprueft": False})
                    ergebnis.append({**wer, "ergebnis": "Schluss beim Broker nicht gefunden"})
                elif abs(kurs - float(s["exit"])) < (5e-7 if bot in ALTE else 5e-5):      # so genau bucht der Bot
                    neu = _abgehakt(bot, t, nr, quelle)
                    ergebnis.append({**wer, "ergebnis": "stimmt"})
                else:
                    q = quote_from_market(client.market(s.get("epic") or "GOLD"), None)
                    neu = _neu_gerechnet(bot, t, nr, kurs, q.lot, eur_rate(client, q.currency, rates), stempel)
                    neu = _setze(_abgehakt(bot, neu, nr, quelle), nr, {"exit_quelle": quelle})
                    angaben = {"kurs_alt": s["exit"], "kurs_neu": dict(stuecke(bot, neu))[nr]["exit"],
                               "r_alt": t.get("r"), "r_neu": neu.get("r")}
                    if runden_pfad:
                        runden = runde_nachziehen(runden, neu, stempel)
                    ergebnis.append({**wer, "ergebnis": "berichtigt", **angaben})
                    log.append({"time": stempel, **({"bot": name} if bot in ALTE else {}),
                                "event": "Schlusskurs berichtigt", "markt": t.get("markt"), "epic": s.get("epic"),
                                "trade": t.get("id"), "dealId": s["dealId"], "geschlossen": s["closed_utc"], **angaben})
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder
                ergebnis.append({**wer, "ergebnis": f"nicht lesbar: {str(err)[:120]}"})
                continue
            zeilen[i] = json.dumps(neu, ensure_ascii=False, default=str)
        if runden_pfad:
            _schreiben(runden_pfad, runden)
        _schreiben(pfad, zeilen)
        if log:
            with open(journal / bot / "log.jsonl", "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(z, ensure_ascii=False, default=str) + "\n" for z in log)
    return ergebnis


def alle_konten() -> dict[str, str]:
    """Das volle Konto je Bot mit festem Konto, dazu je gekürztem Konto (…1234) für `ALTE`. Haben zwei Konten dieselben
    letzten Stellen, fehlt die Kürzung. Die vollen Nummern werden nie ausgegeben."""
    from gold.bot import konten
    from suche import mitnutzer
    out = {b["bot"]: str(b["konto"] or "") for b in mitnutzer.bots()}
    k = konten.load()
    voll = {*out.values(), *(k.get("zuordnung") or {}).values(), *(k.get("frei") or []), k.get("haupt"),
            *(u.get("konto_id") for u in k.get("uebergaben") or [])}
    kurz: dict[str, list[str]] = {}
    for konto in sorted({str(x) for x in voll if x}):
        kurz.setdefault(konten.kurz(konto), []).append(konto)
    return {**out, **{k4: x[0] for k4, x in kurz.items() if len(x) == 1}}


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials
    from suche import abgleich

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nur-zeigen", action="store_true", help="nur zeigen, was offen ist, ohne Anmeldung")
    args = ap.parse_args(argv)
    jetzt = datetime.now(timezone.utc)
    auf = auftraege(JOURNAL, _zeit(jetzt))
    print("Offene Schlusskurse:", {bot: len(n) for bot, n in auf.items()} or "keine")
    vergleichen = abgleich.faellig(JOURNAL, jetzt)
    if args.nur_zeigen or not (auf or vergleichen):
        return 0
    konten = alle_konten()
    if auf and not any(konto for konto, _ in nach_konto(auf, konten, JOURNAL)):
        print("Zu keiner Zeile ist das Konto bekannt, nichts nachgeprüft")
        auf = {}
        if not vergleichen:
            return 0
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten, nichts nachgeprüft")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    vorher, ergebnis = client.account_id, []
    try:
        if auf:
            ergebnis = pruefe(client, konten, JOURNAL, jetzt)
        if vergleichen:                     # nach dem Nachprüfen, damit das Geld schon mit dem berichtigten Kurs rechnet
            try:
                abgleich.lesung(client, abgleich.konten_der_bots(), JOURNAL, jetzt)
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder, sonst meldet es die Wache
                print(f"Abgleich nicht gelungen ({type(err).__name__})")
    finally:
        with contextlib.suppress(Exception):
            client.switch_account(vorher)   # wie die Bots: am Ende ist wieder das Konto aktiv, das es vorher war
        with contextlib.suppress(Exception):
            client.logout()
    for e in ergebnis:
        print(json.dumps(e, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
