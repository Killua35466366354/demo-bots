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
Felder an jedem Teil, den der Bot selbst geschlossen hat. Jede Berichtigung steht im Log des Bots. Die Zustände der Bots
(Summe R für die Pause, Kontostand der Bündel) rechnet es nicht um. Es sendet keine Order und liest beim Broker nur. Gibt
es nichts nachzuprüfen, meldet es sich gar nicht erst an.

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
           "gold-ausbruch4h")                              # Stop-Abstand steht in `dist`
KOPIEN = ("buendel9", "gold-buendel", "v1-wachsend")       # Stop-Abstand ist Einstieg minus `stop_start`
TEILE = ("gold-grossbox",)                                 # ein Trade aus mehreren `teile`, jeder mit eigenem Schluss
# Nur Bots aus demselben Workflow (demo-bots.yml). Die Dateien der Pine-Bots, Scalper, Gold-Staffel und Gold-Zonen schreibt
# der 5-Minuten-Lauf. Änderte dieser Schritt dort eine Zeile, während der andere Lauf eine anhängt, ließe sich das Journal
# des ganzen Laufs nicht mehr sichern. Aus demo-bots.yml fehlen noch der Zwilling gold-ausbruch4h-vier (Runden aus mehreren
# Stücken) und die Bots mit anderen Feldnamen: Rücksetzer (R5 und US500), London, Vortag, Noise und Short nach
# Spätmeldung. Für sie gilt bis dahin nur die Grenze von einem Viertel Stop-Abstand in suche/schluss.py.
BOTS = EINZELN + KOPIEN + TEILE
VOM_BROKER = ("stop", "ziel", "einstand")                  # diese Kurse kommen schon aus der Kontoaktivität
WARTEN = pd.Timedelta(minutes=10)      # so lange nach dem Schluss sieht es frühestens nach
AUFGEBEN = pd.Timedelta(hours=24)      # so lange sucht es jeden Lauf wieder, wenn der Broker den Schluss noch nicht zeigt
FRIST = pd.Timedelta(days=30)          # ältere Trades bleiben, wie sie sind (wie beim Gold-Bot)
VOR, NACH = pd.Timedelta(minutes=2), pd.Timedelta(minutes=15)      # Fenster um den Lauf, der geschlossen hat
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


def stuecke(bot: str, t: dict) -> list[tuple[int | None, dict]]:
    """Was beim Broker einzeln schloss, als (Nummer des Teils, Trade): der Trade selbst mit der Nummer None oder jeder Teil
    eines Trades aus `TEILE`. Ein Teil ohne eigene Schlusszeit (gebucht bis zum 22.12.2026) bekommt die des Trades: Bis
    dahin schloss der Bot nur den letzten Rest eines Trades selbst. `selbst` heißt, der Bot hat geschlossen, auch wenn der
    Grund wie ein Stop am Einstieg heißt ("einstand")."""
    if bot not in TEILE:
        return [(None, t)]
    kopf = {k: t[k] for k in ("id", "epic", "opened_utc", "closed_utc") if k in t}
    return [(nr, {**kopf, **{k: v for k, v in teil.items() if v is not None},
                  "grund": "selbst" if teil.get("selbst") else teil.get("grund")})
            for nr, teil in enumerate(t.get("teile") or [])]


def _setze(t: dict, nr: int | None, felder: dict) -> dict:
    if nr is None:
        return {**t, **felder}
    return {**t, "teile": [{**teil, **felder} if i == nr else teil for i, teil in enumerate(t["teile"])]}


def schlusskurs(client, t: dict, jetzt: pd.Timestamp) -> tuple[float | None, str]:
    """(Kurs, Quelle), zu dem die Position laut Kontoaktivität schloss, (None, "") ohne eindeutigen Schluss. Das Fenster
    beginnt erst kurz vor dem Schluss: Die Eröffnung steht dort auch, mit dem Einstiegskurs, und darf nie als Schluss
    gelten."""
    from gold.bot.runner import _activity_rows, close_activity
    zu = _zeit(t["closed_utc"])
    auf = _zeit(t.get("opened_utc"))
    von = zu - VOR if auf is None else max(zu - VOR, auf + pd.Timedelta(minutes=1))
    bis = min(zu + NACH, jetzt)
    if von >= bis:
        return None, ""
    zeilen = [z for z in _activity_rows(client, t["dealId"], von.to_pydatetime(), bis.to_pydatetime())
              if _zeit(z.get("dateUTC")) is not None and von <= _zeit(z["dateUTC"]) <= bis]
    schluss = close_activity(zeilen, von.isoformat()) or {}
    kurs = _zahl(schluss.get("level"))
    if not kurs or abs(kurs / float(t["entry"]) - 1) > GLAUBHAFT:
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
    Buchen das Mittel der Teile nach Größe (gold/grossbox_bot.py, buchen). R und Geld ändern sich nur um den Unterschied
    der beiden Kurse. Der Trade behält seinen ersten Schlusskurs in `exit_confirm`, auch wenn zwei Teile falsch waren."""
    teil = t["teile"][nr]
    neu = _setze(t, nr, {"exit": round(float(kurs), 4), "exit_confirm": teil["exit"], "berichtigt": stempel})
    groesse = sum(float(x["size"]) for x in neu["teile"])
    geld = int(t["richtung"]) * (float(kurs) - float(teil["exit"])) * float(teil["size"])
    neu.update(exit=round(sum(float(x["size"]) * float(x["exit"]) for x in neu["teile"]) / groesse, 2),
               exit_confirm=t.get("exit_confirm", t["exit"]), berichtigt=stempel)
    for feld, plus, stellen in (("r", geld / (groesse * float(t["dist"])), 3), ("pnl_usd", geld * lot, 2),
                                ("pnl_eur", geld * lot / eur_kurs if eur_kurs else None, 2)):
        if t.get(feld) is not None and plus is not None:
            neu[feld] = round(float(t[feld]) + plus, stellen)
    return neu


def _zeilen(pfad: Path) -> list[str]:
    return pfad.read_text(encoding="utf-8").splitlines() if pfad.exists() else []


def auftraege(journal: Path, jetzt: pd.Timestamp, hoechstens: int = HOECHSTENS) -> dict[str, list[int]]:
    """Je Bot die Zeilen seiner trades.jsonl, die noch nachgeprüft werden, die neuesten zuerst."""
    alle = []
    for bot in BOTS:
        for i, zeile in enumerate(_zeilen(journal / bot / "trades.jsonl")):
            t = json.loads(zeile) if zeile.strip() else {}
            if any(offen(s, jetzt) for _, s in stuecke(bot, t)):
                alle.append((_zeit(t["closed_utc"]), bot, i))
    out: dict[str, list[int]] = {}
    for _, bot, i in sorted(alle, reverse=True)[:hoechstens]:
        out.setdefault(bot, []).append(i)
    return out


def pruefe(client, konten: dict[str, str], journal: Path, jetzt: datetime, hoechstens: int = HOECHSTENS) -> list[dict]:
    """Prüft alle offenen Zeilen nach und schreibt sie. Rückgabe: eine Angabe je geprüftem Trade oder Teil. Ist ein
    Konto oder die Kontoaktivität nicht lesbar, bleibt die Zeile, wie sie ist, und der nächste Lauf versucht es wieder."""
    from suche.demo_bots import eur_rate, quote_from_market
    ts = _zeit(jetzt)
    stempel = ts.isoformat(timespec="seconds")
    ergebnis, rates = [], {}
    # Bots auf demselben Konto nacheinander: Capital.com nimmt nur wenige Wechsel kurz hintereinander an
    for bot, nummern in sorted(auftraege(journal, ts, hoechstens).items(), key=lambda x: konten.get(x[0]) or ""):
        if not konten.get(bot):
            ergebnis.append({"bot": bot, "ergebnis": "kein Konto"})
            continue
        try:
            client.switch_account(konten[bot])
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            ergebnis.append({"bot": bot, "ergebnis": f"Konto nicht erreichbar: {type(err).__name__}"})
            continue
        pfad = journal / bot / "trades.jsonl"
        zeilen, log = _zeilen(pfad), []
        for i, nr in [(i, nr) for i in nummern for nr, s in stuecke(bot, json.loads(zeilen[i])) if offen(s, ts)]:
            t = json.loads(zeilen[i])
            s = dict(stuecke(bot, t))[nr]
            wer = {"bot": bot, "trade": t.get("id"), **({} if nr is None else {"teil": nr + 1}), "zu": s["closed_utc"]}
            try:
                kurs, quelle = schlusskurs(client, s, ts)
                if kurs is None and ts - _zeit(s["closed_utc"]) < AUFGEBEN:
                    ergebnis.append({**wer, "ergebnis": "Schluss noch nicht in der Kontoaktivität"})
                    continue
                if kurs is None:
                    neu = _setze(t, nr, {"exit_geprueft": False})
                    ergebnis.append({**wer, "ergebnis": "Schluss beim Broker nicht gefunden"})
                elif abs(kurs - float(s["exit"])) < 5e-5:
                    neu = _setze(t, nr, {"exit_geprueft": True})
                    ergebnis.append({**wer, "ergebnis": "stimmt"})
                else:
                    q = quote_from_market(client.market(t.get("epic") or "GOLD"), None)
                    wie = (q.lot, eur_rate(client, q.currency, rates), stempel)
                    neu = berichtigt(bot, t, kurs, *wie) if nr is None else berichtigt_teil(t, nr, kurs, *wie)
                    neu = _setze(neu, nr, {"exit_quelle": quelle, "exit_geprueft": True})
                    angaben = {"kurs_alt": s["exit"], "kurs_neu": dict(stuecke(bot, neu))[nr]["exit"],
                               "r_alt": t.get("r"), "r_neu": neu["r"]}
                    ergebnis.append({**wer, "ergebnis": "berichtigt", **angaben})
                    log.append({"time": stempel, "event": "Schlusskurs berichtigt", "markt": t.get("markt"),
                                "epic": t.get("epic"), "trade": t.get("id"), "dealId": s["dealId"],
                                "geschlossen": s["closed_utc"], **angaben})
            except Exception as err:        # noqa: BLE001 - der nächste Lauf versucht es wieder
                ergebnis.append({**wer, "ergebnis": f"nicht lesbar: {str(err)[:120]}"})
                continue
            zeilen[i] = json.dumps(neu, ensure_ascii=False, default=str)
        neuer_text = "\n".join(zeilen) + "\n"
        if neuer_text != pfad.read_text(encoding="utf-8"):
            pfad.write_text(neuer_text, encoding="utf-8")
        if log:
            with open(journal / bot / "log.jsonl", "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(z, ensure_ascii=False, default=str) + "\n" for z in log)
    return ergebnis


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials
    from suche import mitnutzer

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nur-zeigen", action="store_true", help="nur zeigen, was offen ist, ohne Anmeldung")
    args = ap.parse_args(argv)
    jetzt = datetime.now(timezone.utc)
    auf = auftraege(JOURNAL, _zeit(jetzt))
    print("Offene Schlusskurse:", {bot: len(n) for bot, n in auf.items()} or "keine")
    if args.nur_zeigen or not auf:
        return 0
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten, nichts nachgeprüft")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    try:
        ergebnis = pruefe(client, {b["bot"]: str(b["konto"] or "") for b in mitnutzer.bots()}, JOURNAL, jetzt)
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    for e in ergebnis:
        print(json.dumps(e, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
