"""Vergleich der Demo-Profite aller Bots und Aufstiegs-Check (nur Capital.com-Demo, nie echtes Geld).

Kirons Wunsch vom 05.11.2026, 10:17 UTC: alle Demo-Bots laufen die nächsten Wochen live, "die profite dann abgleichen
und bewerten"; was profitabel ist (allein oder mehrere zusammen), kommt später mit echtem Geld auf ein Konto im privaten
Repo. Dieses Modul liest nur Dateien (journal/, suche/*.yaml), spricht mit keinem Broker und ändert keinen Bot:

1. Rangliste aller Bots mit Demo-Lauf: Demo-Trades seit dem jetzigen Konto, Summe R, Gewinnfaktor auf R, Demo-Euro,
   größter Rückgang in R. Daneben das Soll: so viele Trades und R hätte die Strategie im selben Zeitraum im Schnitt der
   Bewertung 2025-2026 gemacht (journal/portfolio.json, 1 % Risiko auf 1.000 € = 10 € je R).
2. Die Kombi: alle Strategien unter "behalten" (suche/auswahl.yaml) zusammen, so wie sie später auf einem Konto lägen,
   mit Monatssummen.
3. Aufstieg je Strategie und für die Kombi: "reif für Kirons Entscheidung" oder warum noch nicht. Es gilt
   suche/VORAB_aufstieg_alle.yaml (Punkt 5), solange ihre Prüfsumme im Protokoll steht, sonst suche/VORAB_aufstieg.yaml.
   Es entscheidet immer Kiron.
4. Eigene Gruppe "auf Kirons Wunsch" (Projekt-Prüfung 11.11.2026, Befund B-19): die Bots mit festem Konto aus
   suche/mitnutzer.py (Pine-Bots, Scalper, Gold-Staffel, Groß-Box). Sie stehen nicht unter der Prüfung nach 15/40 Trades,
   nicht in der Rangliste und nicht in der Kombi. Über sie urteilt ihre eigene Regeldatei, den Aufstieg prüft Punkt 5.
   Hier stehen sie, damit kein Urteil vergessen wird: Demo-Trades und R aus ihrer eigenen Trade-Datei, das Urteil als der
   Text, den der Bot selbst schreibt.
5. Aufstieg nach suche/VORAB_aufstieg_alle.yaml (Kirons Wahl vom 18.11.2026 "2 Monate und 100 Trades", nur wenn ihre
   Prüfsumme im Protokoll steht): jeder Bot allein, die Kombi und die feste Gruppe aller Bots brauchen 100 Trades,
   mindestens 61 Tage und in den letzten 61 Tagen eine Summe über 0. Gewinnfaktor 1,2 für die sechs Kern-Bots und ihre
   Kombi, 1,3 für alle anderen und die Gruppe. Seit Kirons Wahl vom 21.11.2026 brauchen die drei Vortag-Bots allein
   ebenfalls 1,3 (suche/VORAB_aufstieg_vortag.yaml, nur wenn versiegelt). Auch hier entscheidet immer Kiron.
6. Hand-Ausstiege nach suche/VORAB_aufstieg_regel.yaml (Kirons Wahl vom 10.12.2026, nur wenn versiegelt): Pine-K5 ist ein
   Hand-Bot, steigt nur allein auf und zählt nie in Gruppe oder Kombi. Jeder andere Bot, die Kombi und die Gruppe müssen
   die Hürden zusätzlich ohne die Trades bestehen, die Kiron von Hand geschlossen hat.
7. Glücks-Rechnung nach suche/VORAB_gluecksrechnung.yaml (nur wenn versiegelt): ab 100 Trades und 61 Tagen steht beim
   Aufstieg, wie oft ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten dieselbe Hürde schafft. Nur Anzeige.
8. Beweis-Zeile nach suche/VORAB_beweiszeile.yaml (VK-05, nur wenn versiegelt): ersetzt den Text aus Punkt 7. Sie zählt
   auch das ständige Nachsehen, nennt die Chance eines Bots mit kleinem Vorteil und rechnet mit der Hürde, die wirklich
   gilt (Gruppe 1,4, wenn ein Mitglied herausgefallen ist). Mit suche/VORAB_beweiszeile_tage.yaml (VK-28, nur wenn
   versiegelt) zieht sie ganze Tage statt einzelner Trades. Nur Anzeige.
9. Feste Prüftage nach suche/VORAB_prueftage.yaml (Kirons Wahl vom 22.12.2026 "Feste Tage, Gruppe bis 10.03.", nur wenn
   versiegelt): Die Hürden zählen nur noch nach 100, 200 und 400 gezählten Trades, frühestens an Tag 61. Reif ist nur, wer
   den letzten Prüftag bestanden hat und die Hürden auch heute hält. Ist die Gruppe am 10.03.2027 nicht reif, endet sie als
   Weg zu echtem Geld.
10. Gebühr über Nacht nach suche/VORAB_aufstieg_nachtgebuehr.yaml (nur wenn versiegelt): Die Groß-Box, Pine-K5, die Bündel
   und einige andere buchen ihr R ohne diese Gebühr. Hier wird sie abgezogen, bevor irgendetwas gezählt wird. Zwei Bots, die
   dort fehlen, stehen in suche/VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml.

    python -m suche.vergleich                # Text
    python -m suche.vergleich --schreiben    # dazu journal/vergleich.json und journal/vergleich.md

Die Dateien hängen nur vom Tag und den Trades ab, nicht von der Uhrzeit: ein Lauf ohne neuen Trade ändert sie höchstens
einmal am Tag.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft as bk
from suche import demo_pruefung as dp
from suche import standby
from suche import gold_karte, mit_nachricht, verbund, wochenplan
from suche import wochenbericht as wb

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / "journal"
VORAB = ROOT / "suche" / "VORAB_aufstieg.yaml"
KEY = "VORAB_aufstieg sha256 "
VORAB_ALLE = ROOT / "suche" / "VORAB_aufstieg_alle.yaml"
KEY_ALLE = "VORAB_aufstieg_alle sha256 "
VORAB_VORTAG = ROOT / "suche" / "VORAB_aufstieg_vortag.yaml"
KEY_VORTAG = "VORAB_aufstieg_vortag sha256 "
VORAB_REGEL = ROOT / "suche" / "VORAB_aufstieg_regel.yaml"
KEY_REGEL = "VORAB_aufstieg_regel sha256 "
VORAB_GLUECK = ROOT / "suche" / "VORAB_gluecksrechnung.yaml"
KEY_GLUECK = "VORAB_gluecksrechnung sha256 "
VORAB_BEWEIS = ROOT / "suche" / "VORAB_beweiszeile.yaml"
KEY_BEWEIS = "VORAB_beweiszeile sha256 "
VORAB_TAGE = ROOT / "suche" / "VORAB_beweiszeile_tage.yaml"
KEY_TAGE = "VORAB_beweiszeile_tage sha256 "
VORAB_PRUEFTAGE = ROOT / "suche" / "VORAB_prueftage.yaml"
KEY_PRUEFTAGE = "VORAB_prueftage sha256 "
VORAB_NACHT = ROOT / "suche" / "VORAB_aufstieg_nachtgebuehr.yaml"
KEY_NACHT = "VORAB_aufstieg_nachtgebuehr sha256 "
VORAB_NACHT_2 = ROOT / "suche" / "VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml"
KEY_NACHT_2 = "VORAB_aufstieg_nachtgebuehr_ergaenzung sha256 "
AUSWAHL = ROOT / "suche" / "auswahl.yaml"
WOCHEN_BEWERTUNG = (pd.Timestamp("2026-10-30") - pd.Timestamp("2025-01-01")).days / 7   # Fenster der Bewertung
EUR_JE_R = 10.0                     # 1 % Risiko auf 1.000 €
GOLD = dp.HAUPT_BOT                 # Gold-Bot C/B auf dem Hauptkonto
GOLD_LONG = "gold-cb-long"           # Mess-Zeile: nur die C-Trades des Gold-Bots (suche/VORAB_messbots.yaml)
# Nachträge zum Rückblick einer Karte. Der Text selbst steht in der versiegelten Regeldatei und bleibt dort, wie er war.
NACHTRAG = {"buendel9": "Nachtrag vom 23.12.2026: Diese Zahlen sind zu gut. Die Kopien der Scalper steigen live rund 17 "
                        "Minuten nach dem Plan ein. So nachgerechnet bleiben für 2026 grob 20 € im Monat (knapp 3 % "
                        "Rendite pro Monat).",
            "v1-wachsend": "Nachtrag vom 23.12.2026: Diese Zahlen sind zu gut. Mit der heutigen Gold-Regel und "
                           "Scalper-Kopien, die wie live rund 15 Minuten nach dem Plan kaufen, werden ab 01.2026 aus "
                           "1.000 € rund 1.200 € statt 2.309 € und ab 11.2024 rund 2.150 € statt 11.112 €. Der tiefste "
                           "Rückgang ist dann 60 % statt 50 %.",
            "gold-buendel": "Nachtrag vom 23.12.2026: Mit der heutigen Gold-Regel und der richtigen Uhr sind es 380 "
                            "Trades, rund 30 € im Monat und für 2026 rund 17 €. Kaufen die Kopien so spät wie live, "
                            "bleibt für 2026 kaum etwas übrig. Diese letzte Aussage ist unsicher, weil sie an wenigen "
                            "großen Gewinnern hängt.",
            "scalp-us100": "Nachtrag vom 24.12.2026: Mit der richtigen Uhr ist der Gewinnfaktor ab 11/2024 rund 1,7 statt "
                           "2,06 und ab 01/2024 1,46.",
            "scalp-de40": "Nachtrag vom 24.12.2026: Mit der richtigen Uhr und dem Kauf, wie er live passiert (3 bis 4 "
                          "Minuten später), sind es 129 Trades mit Gewinnfaktor 1,48, für 2026 nur 1,04.",
            "scalp-j225": "Nachtrag vom 24.12.2026: Mit der richtigen Uhr ist der Gewinnfaktor ab 11/2024 1,09 statt 1,53, mit "
                          "1,5-fachen Kosten 0,95 und ab 01/2024 0,99. Der Satz mit den Zufallsläufen gilt nicht mehr."}
MESS_TEXT = {"status": "messung", "text": "Mess-Bot: Vergleich mit Vortag EUR/USD, kein Aufstieg"}
# Gold fürs Urteil: nur Trades mit der jetzigen Regel (Stop 1 x ATR seit 03.11.2026 09:05 UTC, gleicher Start wie
# gold/bot/VORAB_sicherheit.yaml). Der Wochenbericht zeigt zusätzlich alle Demo-Trades seit 31.10. (Kritik D7).
GOLD_START = "2026-11-03T09:05:00"
WINZIG = 1e-9                       # Rechenrest von Kommazahlen, kein Spielraum bei einer Hürde
BESTANDEN_40 = "bestanden nach 40 Trades"   # so steht es im Journal der Bots, urteil_text zeigt es ehrlicher an


def _versiegelt(datei: Path, key: str, abschnitt: str) -> dict | None:
    from suche.runde1 import journal_lines, last_value
    from suche.runde3 import sha256_text
    if not datei.exists():
        return None
    text = datei.read_text(encoding="utf-8")
    if last_value(journal_lines(), key) != sha256_text(text):
        return None
    return yaml.safe_load(text)[abschnitt]


def regel() -> dict | None:
    """Die Regel aus VORAB_aufstieg.yaml, nur wenn ihre Prüfsumme im Protokoll steht."""
    return _versiegelt(VORAB, KEY, "aufstieg")


def regel_alle() -> dict | None:
    """Die Regel aus VORAB_aufstieg_alle.yaml (alle Bots, die Kombi und die Gruppe), nur wenn versiegelt."""
    return _versiegelt(VORAB_ALLE, KEY_ALLE, "aufstieg_alle")


def regel_vortag() -> dict | None:
    """Die strengere Hürde für die drei Vortag-Bots (VORAB_aufstieg_vortag.yaml, Kirons Wahl vom 21.11.2026), nur wenn
    versiegelt."""
    return _versiegelt(VORAB_VORTAG, KEY_VORTAG, "aufstieg_vortag")


def regel_hand() -> dict | None:
    """Hand-Ausstiege zählen für den Aufstieg nicht, Hand-Bots steigen nur allein auf (VORAB_aufstieg_regel.yaml, Kirons
    Wahl vom 10.12.2026), nur wenn versiegelt."""
    return _versiegelt(VORAB_REGEL, KEY_REGEL, "aufstieg_regel")


def regel_glueck() -> dict | None:
    """Die Glücks-Rechnung für jede reif-Karte (VORAB_gluecksrechnung.yaml), nur wenn versiegelt."""
    return _versiegelt(VORAB_GLUECK, KEY_GLUECK, "gluecksrechnung")


def regel_beweis() -> dict | None:
    """Die Beweis-Zeile für jede reif-Karte (VORAB_beweiszeile.yaml), nur wenn versiegelt. Sonst gilt die Glücks-Zeile."""
    return _versiegelt(VORAB_BEWEIS, KEY_BEWEIS, "beweiszeile")


def regel_beweis_tage() -> dict | None:
    """Die Beweis-Zeile zieht ganze Tage (VORAB_beweiszeile_tage.yaml, Vorschlag VK-28), nur wenn versiegelt. Sonst zieht sie
    einzelne Trades."""
    return _versiegelt(VORAB_TAGE, KEY_TAGE, "beweiszeile_tage")


def regel_prueftage() -> dict | None:
    """Feste Prüftage und das Ende der Gruppe (VORAB_prueftage.yaml, Kirons Wahl vom 22.12.2026), nur wenn versiegelt. Sonst
    zählt wie vorher jeder Lauf."""
    return _versiegelt(VORAB_PRUEFTAGE, KEY_PRUEFTAGE, "prueftage")


def regel_nacht() -> dict | None:
    """Die Gebühr über Nacht für Bots, die R ohne sie buchen (VORAB_aufstieg_nachtgebuehr.yaml), nur wenn versiegelt."""
    return _versiegelt(VORAB_NACHT, KEY_NACHT, "aufstieg_nachtgebuehr")


def regel_nacht_2() -> dict | None:
    """Dieselbe Gebühr für die zwei Bots, die dort fehlen (VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml), nur wenn versiegelt."""
    return _versiegelt(VORAB_NACHT_2, KEY_NACHT_2, "aufstieg_nachtgebuehr")


def _naechte(auf: str, zu: str) -> int:
    """Kalendernächte über 17:00 New York zwischen Einstieg und Schluss."""
    def tag(x: str):
        t = pd.Timestamp(x)
        t = t.tz_localize("UTC") if t.tzinfo is None else t
        return (t.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).date()
    return max((tag(zu) - tag(auf)).days, 0)


def nachtgebuehr(t: dict, rn: dict) -> float | None:
    """Gebühr eines Trades in R. None, wenn er über Nacht lief und sein Stop-Abstand oder seine Seite fehlt."""
    if t.get("gebuehr_r") is not None:
        return 0.0                                      # der Bot hat sie schon abgezogen
    auf, zu, ein = t.get("opened_utc"), t.get("closed_utc"), t.get("entry")
    if not auf or not zu:
        return None
    n = _naechte(str(auf), str(zu))
    if n == 0:
        return 0.0
    dist = t.get("dist") or t.get("stop_dist")
    anfang = t.get("stop_start") if t.get("stop_start") is not None else t.get("stop")
    if not dist and ein is not None and anfang is not None:
        dist = abs(float(ein) - float(anfang))
    seite = {"long": 1, "short": -1}.get(str(t.get("side")), t.get("richtung"))
    if not dist or ein is None or seite not in (1, -1):
        return None
    epic = t.get("epic")
    art = (rn["ohne_epic"] if not epic else "metall" if epic in rn["metall"] else "krypto" if epic in rn["krypto"]
           else "fx" if len(epic) == 6 and epic.isalpha() else "index")
    satz = float(rn["saetze_pct_jahr"][art]["long" if seite == 1 else "short"])
    return satz / 100 / 365 * n * float(ein) / float(dist)


def nachtgebuehr_paar(t: dict, rn: dict) -> float | None:
    """Gebühr eines Paars (Aktie verkauft, US500 gekauft) in R über der schon gebuchten Leihe. None, wenn Zeiten oder
    Dollarwerte fehlen."""
    auf, zu, wert, r_usd = t.get("opened_utc"), t.get("closed_utc"), t.get("wert_usd"), t.get("r_usd")
    if not auf or not zu or not wert or not r_usd:
        return None
    us500 = float(t.get("us500_size") or 0) * float(t.get("us500_entry") or 0) or float(wert)
    satz = rn["saetze_pct_jahr"]["index"]
    usd = sum(float(satz[seite]) / 100 / 365 * _naechte(str(auf), str(t.get(f"{teil}_closed_utc") or zu)) * w
              for teil, seite, w in (("aktie", "short", float(wert)), ("us500", "long", us500)))
    return max(usd / float(r_usd) - float(t.get("leihe_r") or 0), 0.0)


def mit_gebuehr(bid: str, trades: list[dict], rn: dict | None) -> list[dict]:
    """Die Trades mit dem R nach Gebühr. Der gebuchte Wert steht daneben als r_gebucht. Die Trade-Datei bleibt."""
    if rn is None or bid not in rn["bots"]:
        rn = regel_nacht_2()
    if rn is None or bid not in rn["bots"]:
        return trades
    rechne = nachtgebuehr_paar if bid in (rn.get("paare") or []) else nachtgebuehr
    out = []
    for t in trades:
        g = rechne(t, rn) if t.get("r") is not None else 0.0
        out.append(t if not g else {**t, "r": round(float(t["r"]) - g, 4), "r_gebucht": t["r"], "nachtgebuehr_r": round(g, 4)})
    return out


def _gebuehr_summe(trades: list[dict]) -> float | None:
    return round(sum(float(t.get("nachtgebuehr_r") or 0) for t in trades), 2) or None


def _log_von(datei: Path | None) -> Path | None:
    """Das Log neben einer Trade-Datei journal/<bot>/trades.jsonl, sonst keins (z. B. journal/gold-trades.jsonl)."""
    return datei.parent / "log.jsonl" if datei is not None and datei.name == "trades.jsonl" else None


def eigene_schluesse(log: Path | None, rh: dict) -> set[str]:
    """Die dealIds, die der Bot laut seinem Log selbst über die Schnittstelle geschlossen hat. Der Broker bucht solche
    Schlüsse trotzdem mit der Quelle USER (Pine-K5: Abfänger, Prüfer, Notausstieg)."""
    namen = set(rh["hand_ausstieg"]["eigene_schluesse"])
    out: set[str] = set()
    for e in wb._lines(log) if log is not None else []:
        if str(e.get("event") or "") not in namen:
            continue
        if e.get("dealId"):
            out.add(str(e["dealId"]))
        for d in e.get("deals") or []:
            out.add(str(d.get("dealId") if isinstance(d, dict) else d))
    return out


def _nach_quelle_hand(t: dict, rh: dict) -> bool:
    """Nennt der Trade die Quelle USER, allein oder als "beim Broker (USER)"? So schreiben sie die Bots, die ihren Schluss
    selbst in der Kontoaktivität nachlesen. Bei einem Trade aus mehreren Teilen (Groß-Box) reicht ein Teil, bei einem Paar
    (Short nach Spätmeldung, Felder aktie_grund und us500_grund) eine Seite. Strenger geht es nicht: Reif ist nur, wer mit
    und ohne diese Trades besteht."""
    h = rh["hand_ausstieg"]
    quellen = {str(q).upper() for q in h["quellen"]}
    texte = set(h["texte"]) | {f"beim Broker ({q})" for q in h["quellen"]}
    return any(str(x.get(f) or "").upper() in quellen or str(x.get(f) or "") in texte
               for x in (t, *(t.get("teile") or []), {"quelle": t.get("aktie_grund"), "grund": t.get("us500_grund")})
               for f in ("quelle", "reason", "grund"))


def ohne_hand(trades: list[dict], rh: dict | None, log: Path | None) -> tuple[list[dict], list[dict]]:
    """(Trades ohne Hand-Ausstieg, Trades mit Hand-Ausstieg) nach VORAB_aufstieg_regel.yaml. Ein Trade endet von Hand,
    wenn seine Quelle oder sein Grund es sagt und das Log des Bots für seine dealId keinen eigenen Schluss zeigt. Ohne
    Siegel (rh None) gibt es keine Hand-Ausstiege."""
    if rh is None:
        return list(trades), []
    kandidaten = [t for t in trades if _nach_quelle_hand(t, rh)]
    if not kandidaten:
        return list(trades), []
    eigene = eigene_schluesse(log, rh)
    hand = [t for t in kandidaten if not t.get("dealId") or str(t["dealId"]) not in eigene]
    ids = {id(t) for t in hand}
    return [t for t in trades if id(t) not in ids], hand


def _hand_info(hand: list[dict], alle: list[dict], feld: str = "r") -> dict:
    """Zahl und Summe der Hand-Ausstiege und der Regel-Ausstiege (für die Anzeige und die Karte eines Hand-Bots)."""
    def summe(ts):
        return round(sum(float(t[feld]) for t in ts if t.get(feld) is not None), 2)
    ids = {id(t) for t in hand}
    regel_ts = [t for t in alle if id(t) not in ids]
    return {"trades": len(hand), "summe": summe(hand), "regel_trades": len(regel_ts), "regel_summe": summe(regel_ts)}


def streng(a: dict, b: dict, praefix: str = "ohne Hand-Ausstiege: ") -> dict:
    """Reif nur, wenn beide Prüfungen reif sind (VORAB_aufstieg_regel.yaml). Sonst gilt der Text der Prüfung, die nicht
    reif ist, die alte zuerst."""
    if a.get("status") != "reif" or b.get("status") == "reif":
        return a
    return {"status": b["status"], "text": praefix + b["text"]}


def glueck(werte: list[float], huerde: float, rgl: dict, pool: list[float] | None = None) -> dict | None:
    """Wie oft schafft ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten die Hürde (VORAB_gluecksrechnung.yaml)?
    Die Werte werden um ihren Mittelwert verschoben und mit Zurücklegen gezogen, laeufe Mal je so viele wie gezählt
    (mindestens 100). Bestanden heißt Gewinnfaktor ab huerde, Summe über 0 und neuere Hälfte ab 1,0, verglichen wie in
    pruefe(), der Gewinnfaktor also ohne Runden. Unter wenige_werte eigenen Werten zählen die Werte aller Bots (pool)."""
    eigene = len(werte) >= int(rgl["wenige_werte"])
    w = np.asarray(werte if eigene else (pool or []), dtype=float)
    if w.size == 0:
        return None
    w = w - w.mean()
    n = max(len(werte), 100)
    laeufe = int(rgl["laeufe"])
    rng = np.random.default_rng(int(rgl["saat"]))

    def pf_ab(x: np.ndarray, mindestens: float) -> np.ndarray:
        g = np.where(x > 0, x, 0.0).sum(axis=1)
        v = -np.where(x < 0, x, 0.0).sum(axis=1)
        return (v == 0) | (g / np.where(v == 0, 1.0, v) >= mindestens - WINZIG)

    ok, block = 0, max(1, 2_000_000 // n)
    for ab in range(0, laeufe, block):
        x = rng.choice(w, size=(min(block, laeufe - ab), n), replace=True)
        ok += int((pf_ab(x, huerde) & (np.round(x.sum(axis=1), 2) > 0) & pf_ab(x[:, n // 2:], 1.0)).sum())
    return {"chance": round(ok / laeufe, 3), "werte": "eigene" if eigene else "alle Bots", "trades_je_lauf": n,
            "huerde": huerde}


def _glueck_text(gl: dict) -> str:
    de = wb._de
    return (f"Ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten schafft diese Hürde in etwa "
            f"{de(gl['chance'] * 100, 0, False)} von 100 Fällen. Unterwegs sind {gl['unterwegs']} Bots, ohne jeden "
            f"Vorteil bestünden davon im Mittel etwa {de(gl['erwartet'], 1, False)}.")


def erster_blick(trades: list[dict], feld: str, start, zeit: dict | None, ab_trades: int) -> int:
    """Bei so vielen gezählten Trades hat pruefe() die Hürde zum ersten Mal geprüft (VORAB_beweiszeile.yaml): alle mit
    Schluss vor dem Ende der ersten mindestens_tage Tage, mindestens ab_trades."""
    s = wb._ts(start) if start is not None and not isinstance(start, pd.Timestamp) else start
    if s is None or not zeit:
        return ab_trades
    ende = (pd.Timestamp(s.date()) + pd.Timedelta(days=zeit["mindestens_tage"])).date().isoformat()
    return max(ab_trades, sum(1 for t in trades if t.get(feld) is not None and str(t.get("closed_utc") or "") < ende))


def beweis(werte: list[float], huerde: float, rb: dict, erster: int, pool: list[float] | None = None,
           blicke: list[int] | None = None, tage: list[str] | None = None) -> dict | None:
    """Was beweist das Bestehen der Hürde (VORAB_beweiszeile.yaml)? chance ist das Glück bei einem einzigen Blick (dieselbe
    Rechnung wie glueck()), chance_nachsehen das Glück bei einem Blick nach jedem Trade seit erster, chance_klein die
    Chance eines Bots mit kleinem Vorteil bei denselben Blicken. Mit blicke (den Trade-Zahlen der Prüftage bis heute,
    VORAB_prueftage.yaml) zählen nur diese, und gerechnet wird bis zum letzten Prüftag. Mit tage (je Wert der Tag seines
    Schlusses, VORAB_beweiszeile_tage.yaml) werden ganze Tage gezogen."""
    eigene = len(werte) >= int(rb["wenige_werte"])
    tage = tage if eigene else None
    w = werte if eigene else (pool or [])
    if not w:
        return None
    n = blicke[-1] if blicke else max(len(werte), 100)
    blicke = blicke or list(range(min(max(erster, 100), n), n + 1))
    einmal = bk.chance(w, huerde, rb, vorteil=0.0, trades=n, tage=tage)
    ohne = bk.chance_beim_nachsehen(w, huerde, rb, blicke, 0.0, tage)["einmal"]
    klein = bk.chance_beim_nachsehen(w, huerde, rb, blicke, tage=tage)["einmal"]
    return {"chance": einmal, "chance_nachsehen": ohne, "chance_klein": klein,
            "vorteil": round(bk.VORTEIL_JE_STREUUNG * float(np.std(w)), 2), "mal": bk.beleg(ohne, klein)["mal"],
            "erster_blick": blicke[0], "werte": "eigene" if eigene else "alle Bots", "trades_je_lauf": n, "huerde": huerde,
            "gezogen": "einzelne Trades" if tage is None else f"ganze Tage ({len(set(tage))})"}


def _beweis_text(gl: dict, einheit: str = "R") -> str:
    de = wb._de

    def von100(x: float) -> str:
        return de(x * 100, 0, False)
    oft = "" if gl["erster_blick"] == gl["trades_je_lauf"] else (
        f", wenn man einmal nachsieht, und in etwa {von100(gl['chance_nachsehen'])}, wenn man so oft nachsieht wie hier")
    mal = "" if gl["mal"] is None else f", also {de(gl['mal'], 1, False)}-mal so oft"
    return (f"Ein Bot ohne Vorteil mit denselben Gewinnen und Verlusten schafft diese Hürde in etwa "
            f"{von100(gl['chance'])} von 100 Fällen{oft}. Ein Bot mit kleinem Vorteil ({de(gl['vorteil'], 2, False)} "
            f"{einheit} je Trade) schafft sie in etwa {von100(gl['chance_klein'])} von 100 Fällen{mal}. Unterwegs sind "
            f"{gl['unterwegs']} Bots, ohne jeden Vorteil bestünden davon im Mittel etwa {de(gl['erwartet'], 1, False)}.")


def kern_bots(rg_alle: dict | None, rg_vortag: dict | None) -> set[str]:
    """Die Bots mit der milderen Hürde "einzeln_kern": "kern" aus VORAB_aufstieg_alle.yaml ohne die Bots aus
    VORAB_aufstieg_vortag.yaml."""
    return set((rg_alle or {}).get("kern") or []) - set((rg_vortag or {}).get("bots") or [])


def euro(t: dict) -> float | None:
    """Der Gewinn eines Trades in Euro. Die vier Kopierer (suche/buendel_bot.py) schreiben ihn als eur, alle anderen als
    pnl_eur. Ein Schatten ohne Order hat keinen."""
    x = t.get("pnl_eur") if t.get("pnl_eur") is not None else t.get("eur")
    return None if x is None else float(x)


def _pf_genau(trades: list[dict], feld: str = "r") -> float | None:
    """Der Gewinnfaktor ohne Runden, für jede Hürde. None ohne Verlust-Trade. Gerundet wird nur für die Anzeige."""
    r = [float(t[feld]) for t in trades if t.get(feld) is not None]
    g, v = sum(x for x in r if x > 0), -sum(x for x in r if x < 0)
    return None if v == 0 else g / v


def _rueckgang(trades: list[dict], feld: str = "r") -> float:
    """Der größte Rückgang vom höchsten Stand, ohne Runden."""
    hoch = summe = rueck = 0.0
    for x in (float(t[feld]) for t in trades if t.get(feld) is not None):
        summe += x
        hoch = max(hoch, summe)
        rueck = max(rueck, hoch - summe)
    return rueck


def kennzahlen(trades: list[dict], feld: str = "r") -> dict:
    """Trades nach Schlusszeit sortiert: Anzahl, Treffer, Summe R, Gewinnfaktor, Euro, größter Rückgang in R, gerundet für
    die Anzeige. Mit feld="pct" dieselben Zahlen in Prozent vom Kurs (für Bots ohne Stop, die kein R haben); die Schlüssel
    heißen gleich."""
    r = [float(t[feld]) for t in trades if t.get(feld) is not None]
    pf = _pf_genau(trades, feld)
    eur = [x for x in map(euro, trades) if x is not None]
    return {"trades": len(r), "gewonnen": sum(1 for x in r if x > 0),
            "treffer_pct": None if not r else round(100 * sum(1 for x in r if x > 0) / len(r), 1),
            "summe_r": round(sum(r), 2), "pf_r": None if pf is None else round(pf, 2),
            "pf_genau": None if pf is None else round(pf, 6),       # für die Hürde der Bündel (buendel_bot.mitglieder_raus)
            "eur": round(sum(eur), 2), "rueckgang_r": round(_rueckgang(trades, feld), 2)}


def neuere_haelfte(trades: list[dict], feld: str = "r") -> dict:
    """Kennzahlen der neueren Hälfte. pruefe nimmt sie für die Aufstiegs-Hürde, und als Feld neuere_haelfte steht sie auch
    vor 100 Trades und 61 Tagen in vergleich.json. Das Feld ist nur Anzeige und kein "Hürde bestanden": Es zählt ohne
    Hand-Ausstiege (nur ein Hand-Bot mit allen), die Hürde prüft dann beides, mit und ohne. Wo pruefe nicht läuft
    (Zwilling, Mess-Bot, beendeter Bot), steht None. trades nach Schlusszeit sortiert."""
    return kennzahlen(_neuere(trades, feld), feld)


def _neuere(trades: list[dict], feld: str = "r") -> list[dict]:
    """Die Trades der neueren Hälfte, bei einer ungeraden Zahl mit dem mittleren."""
    ts = [t for t in trades if t.get(feld) is not None]
    return ts[len(ts) // 2:]


def zwei_monate(trades: list[dict], tag: pd.Timestamp, feld: str = "r") -> dict:
    """Die letzten 30 Tage bis tag und die 30 Tage davor einzeln. Nur Anzeige und keine Hürde: Kiron nennt einen Bot
    profitabel, wenn er in zwei Monaten hintereinander gut war (22.12.2026), darum steht beides auf jeder reif-Karte."""
    def monat(bis: pd.Timestamp) -> dict:
        von = bis - pd.Timedelta(days=29)
        a, b = von.date().isoformat(), bis.date().isoformat()
        return {"von": a, "bis": b, **kennzahlen([t for t in trades if a <= str(t.get("closed_utc") or "")[:10] <= b], feld)}
    davor, letzter = monat(tag - pd.Timedelta(days=30)), monat(tag)
    return {"davor": davor, "letzter": letzter, "beide_im_plus": davor["summe_r"] > 0 and letzter["summe_r"] > 0}


def _zwei_monate_text(z: dict, einheit: str = "R") -> str:
    de = wb._de

    def monat(m: dict) -> str:
        zeitraum = f"Vom {_datum(m['von'])} bis {_datum(m['bis'])}"
        if not m["trades"]:
            return f"{zeitraum} gab es keinen Trade"
        pf = "ohne Verlust-Trade" if m["pf_r"] is None else f"Gewinnfaktor {de(m['pf_r'], 2, False)}"
        return f"{zeitraum} {m['trades']} Trades, {de(m['summe_r'])} {einheit} ({de(m['eur'])} €), {pf}"
    return f"Die beiden Monate einzeln, nur als Auskunft. {monat(z['davor'])}. {monat(z['letzter'])}"


def _pf_ok(pf: float | None, mindestens: float) -> bool:
    """Erreicht der ungerundete Gewinnfaktor die Hürde? Die Regeldateien sagen "mindestens", 1,1981 schafft 1,2 also nicht.
    WINZIG fängt nur den Rechenrest von Kommazahlen auf. Ohne Verlust-Trade gilt der Gewinnfaktor als hoch."""
    return pf is None or pf >= mindestens - WINZIG


def urteil_text(text):
    """Das Urteil laut Bot, ohne dass es nach Beweis klingt. Ein Bot ohne Vorteil übersteht die 40 Trades in rund drei von
    zehn Fällen. War die Chance vorher 50 zu 50, ist sie danach etwa 61 zu 39 (Rechnung vom 23.12.2026). Die Regel und das
    Journal des Bots bleiben, wie sie sind, nur die Anzeige ändert sich."""
    if not isinstance(text, str) or not text.startswith(BESTANDEN_40):
        return text
    return "Bremse nach 40 Trades überstanden, kein Beweis" + text[len(BESTANDEN_40):]


def _knapp(x: float, grenze: float, stellen: int = 2) -> str:
    """Die Zahl mit so vielen Stellen, dass sie nicht gleich aussieht wie die Grenze. Sonst stünde dort "1.20 unter 1.2"."""
    while stellen < 6 and round(x, stellen) == round(grenze, stellen):
        stellen += 1
    return f"{x:.{stellen}f}"


def _tage(start, tag: pd.Timestamp | None) -> int:
    """Ganze Tage vom Start bis zum Tag der Prüfung (UTC), ohne Start 0."""
    s = wb._ts(start) if start is not None and not isinstance(start, pd.Timestamp) else start
    if s is None or tag is None:
        return 0
    return max((tag.date() - s.date()).days, 0)


def _start(trades: list[dict], start=None):
    """Der Start aus der Karte oder Zählung, sonst der erste Trade (Einstieg, sonst Schluss)."""
    if start:
        return start
    zeiten = [str(t.get("opened_utc") or t.get("closed_utc") or "") for t in trades]
    zeiten = [z for z in zeiten if z]
    return min(zeiten) if zeiten else None


def pruefe(trades: list[dict], k: dict, rueckgang_max: float | None = None, feld: str = "r",
           zeit: dict | None = None, start=None, tag: pd.Timestamp | None = None) -> dict:
    """Aufstieg nach den Kriterien k (einzeln oder kombi aus VORAB_aufstieg.yaml, einzeln_kern, einzeln oder kombi aus
    VORAB_aufstieg_alle.yaml). trades nach Schlusszeit sortiert. feld="pct" für einen Bot ohne Stop, der in Prozent vom
    Kurs misst. Mit zeit (VORAB_aufstieg_alle.yaml) zählen dazu die Tage seit start bis tag und die Summe der letzten
    Tage."""
    z = kennzahlen(trades, feld)
    n, ab = z["trades"], k["ab_trades"]
    einheit = "R" if feld == "r" else "%"
    tage = _tage(start, tag) if zeit else None
    if n < ab or (zeit and tage < zeit["mindestens_tage"]):
        txt = f"{n} von {ab} Demo-Trades"
        return {"status": "sammelt", "text": txt if not zeit else f"{txt}, {tage} von {zeit['mindestens_tage']} Tagen"}
    fehlt = []
    pf = _pf_genau(trades, feld)
    if not _pf_ok(pf, k["pf_mindestens"]):
        fehlt.append(f"Gewinnfaktor {_knapp(pf, k['pf_mindestens'])} unter {k['pf_mindestens']}")
    if z["summe_r"] <= k["summe_r_ueber"]:
        fehlt.append(f"Summe {z['summe_r']:+.2f} {einheit} nicht über {k['summe_r_ueber']}")
    if zeit:
        ab_tag = (tag - pd.Timedelta(days=zeit["letzte_tage"])).date().isoformat()
        letzte = round(sum(float(t[feld]) for t in trades
                           if t.get(feld) is not None and str(t.get("closed_utc") or "") >= ab_tag), 2)
        if letzte <= zeit["summe_letzte_tage_ueber"]:
            fehlt.append(f"letzte {zeit['letzte_tage']} Tage {letzte:+.2f} {einheit} nicht über "
                         f"{zeit['summe_letzte_tage_ueber']}")
    pf2 = _pf_genau(_neuere(trades, feld), feld)
    if not _pf_ok(pf2, k["zweite_haelfte_pf_mindestens"]):
        fehlt.append(f"neuere Hälfte Gewinnfaktor {_knapp(pf2, k['zweite_haelfte_pf_mindestens'])} unter "
                     f"{k['zweite_haelfte_pf_mindestens']}")
    rueck = _rueckgang(trades, feld)
    if rueckgang_max is not None and rueck > rueckgang_max + WINZIG:
        fehlt.append(f"Rückgang {_knapp(rueck, rueckgang_max, 1)} R über {_knapp(rueckgang_max, rueck, 1)} R")
    if fehlt:
        return {"status": "nicht_reif", "text": "; ".join(fehlt)}
    return {"status": "reif", "text": "reif für Kirons Entscheidung (echtes Geld nur nach seinem Ja und einem PR)"}


def _bis(trades: list[dict], bis: str | None) -> list[dict]:
    """Die Trades mit Schluss bis zu diesem Zeitpunkt (UTC). Ein bloßes Datum heißt vor Beginn dieses Tages, None alle."""
    return trades if bis is None else [t for t in trades if str(t.get("closed_utc") or "") <= bis]


def prueftage(zaehle, momente: list[str], punkte: list[int], zeit: dict, start, tag: pd.Timestamp) -> list[dict]:
    """Die Prüftage bis tag (VORAB_prueftage.yaml), je mit Tag, Zeitpunkt (für _bis) und Zahl der gezählten Trades.
    zaehle(bis) nennt die gezählten Trades bis zu einem Zeitpunkt, momente sind die Schlusszeiten, an denen sie sich ändern
    kann. Der erste ist Tag 61, wenn bis dahin schon der erste Punkt erreicht ist, sonst der Trade, der ihn erreicht."""
    s = wb._ts(start) if start is not None and not isinstance(start, pd.Timestamp) else start
    if s is None:
        return []
    ab = pd.Timestamp(s.date()) + pd.Timedelta(days=zeit["mindestens_tage"])
    heute = tag.date().isoformat()
    if ab.date().isoformat() > heute:
        return []
    ab_tag = ab.date().isoformat()
    out, offen, n = [], sorted(punkte), zaehle(ab_tag)
    if n >= offen[0]:
        out.append({"tag": ab_tag, "bis": ab_tag, "trades": n})
        offen = [p for p in offen if p > n]
    for m in sorted({str(x) for x in momente if x}):
        if not offen or m[:10] > heute:
            break
        if m <= ab_tag:
            continue
        n = zaehle(m)
        if n >= offen[0]:
            out.append({"tag": m[:10], "bis": m, "trades": n})
            offen = [p for p in offen if p > n]
    return out


def aufstieg(alle, gezaehlt, zaehle, momente: list[str], rp: dict | None, zeit: dict | None, start, tag: pd.Timestamp,
             praefix: str = "ohne Hand-Ausstiege: ", bis: str | None = None) -> dict:
    """Der Aufstieg eines Bots, der Kombi oder der Gruppe. alle(bis, tag) prüft die Hürden mit allen Trades bis zu einem
    Zeitpunkt, gezaehlt(bis, tag) dasselbe nur mit den Trades, die nach VORAB_aufstieg_regel.yaml zählen (None, wenn es
    dieselben sind). Mit rp (VORAB_prueftage.yaml) zählen die Hürden nur an den Prüftagen: Reif ist, wer den letzten
    bestanden hat und die Hürden auch heute hält. Ohne rp gilt die Prüfung von heute."""
    def beide(b, t):
        a = alle(b, t)
        return a if gezaehlt is None else streng(a, gezaehlt(b, t), praefix)

    def am_prueftag(b, t):
        """(bestanden, Text). Die Zahl der Trades am Prüftag ist die der gezählten Trades, darum gilt zuerst ihr Text.
        Scheitert nur die Prüfung mit allen Trades, sagt der Text das dazu."""
        a = alle(b, t)
        if gezaehlt is None:
            return a["status"] == "reif", a["text"]
        g = gezaehlt(b, t)
        if g["status"] != "reif":
            return False, praefix + g["text"]
        return a["status"] == "reif", a["text"] if a["status"] == "reif" else "mit allen Trades: " + a["text"]

    heute = beide(bis, tag)
    if rp is None or not zeit:
        return heute
    pt = prueftage(zaehle, momente, rp["punkte"], zeit, start, tag)
    if not pt:
        g = None if gezaehlt is None else gezaehlt(bis, tag)
        if g is not None and g["status"] == "sammelt" and g["text"] != alle(bis, tag)["text"]:
            return {"status": "sammelt", "text": praefix + g["text"]}      # die gezählten Trades, nicht die höhere Zahl
        return heute if heute["status"] == "sammelt" else {"status": "sammelt", "text": "noch kein Prüftag"}
    stand = []
    for p in pt:
        ok, txt = am_prueftag(p["bis"], pd.Timestamp(p["tag"]))
        stand.append({"tag": p["tag"], "trades": p["trades"], "bestanden": ok, "text": txt})
    letzter = stand[-1]
    naechster = next((x for x in sorted(rp["punkte"]) if x > letzter["trades"]), None)
    wann = f"Prüftag am {_datum(letzter['tag'])} nach {letzter['trades']} Trades"
    if not letzter["bestanden"]:
        out = {"status": "nicht_reif", "text": f"{wann} nicht bestanden ({letzter['text']}), " + (
            f"nächster nach {naechster} Trades" if naechster else "kein weiterer Prüftag")}
    elif heute["status"] != "reif":
        out = {"status": "nicht_reif", "text": f"{wann} bestanden, heute aber nicht ({am_prueftag(bis, tag)[1]})"}
    else:
        out = dict(heute)
    return {**out, "prueftage": {"stand": stand, "naechster_nach_trades": naechster}}


def _datum(tag: str) -> str:
    return f"{tag[8:10]}.{tag[5:7]}.{tag[:4]}"


def aufstieg_bot(trades: list[dict], ohne: list[dict] | None, k: dict, rueckgang_max: float | None, feld: str,
                 zeit: dict | None, start, tag: pd.Timestamp, rp: dict | None) -> dict:
    """Ein Bot allein. ohne sind seine Trades ohne Hand-Ausstiege, None heißt, dass alle zählen (kein Hand-Ausstieg oder
    ein Hand-Bot)."""
    def pr(ts):
        return lambda bis, t: pruefe(_bis(ts, bis), k, rueckgang_max, feld, zeit, start, t)

    zaehlt = [t for t in (trades if ohne is None else ohne) if t.get(feld) is not None]
    return aufstieg(pr(trades), None if ohne is None else pr(ohne), lambda bis: len(_bis(zaehlt, bis)),
                    [t.get("closed_utc") for t in zaehlt], rp, zeit, start, tag)


def _kombi_drin(trades: dict[str, list[dict]], jm: dict) -> tuple[list[str], list[dict]]:
    """(Mitglieder der Kombi, herausgefallene mit Grund) nach jedes_mitglied."""
    drin, aus = [], []
    for bid, ts in trades.items():
        n, pf = kennzahlen(ts)["trades"], _pf_genau(ts)
        if n >= jm["ab_trades"] and not _pf_ok(pf, jm["pf_mindestens"]):
            aus.append({"id": bid, "warum": f"Gewinnfaktor {_knapp(pf, jm['pf_mindestens'])} nach {n} Trades"})
        else:
            drin.append(bid)
    return drin, aus


def aufstieg_kombi(trades: dict[str, list[dict]], ohne: dict[str, list[dict]] | None, k: dict, jm: dict, zeit: dict | None,
                   start, tag: pd.Timestamp, rp: dict | None) -> dict:
    """Die Kombi der Kern-Bots. ohne sind die Trades je Bot ohne Hand-Bots und Hand-Ausstiege, None heißt dieselben."""
    def zusammen(ts, bis):
        ts = {bid: _bis(x, bis) for bid, x in ts.items()}
        return _sortiert([t for bid in _kombi_drin(ts, jm)[0] for t in ts[bid]])

    def pr(ts):
        return lambda bis, t: pruefe(zusammen(ts, bis), k, zeit=zeit, start=start, tag=t)

    zaehlt = trades if ohne is None else ohne
    return aufstieg(pr(trades), None if ohne is None else pr(ohne),
                    lambda bis: kennzahlen(zusammen(zaehlt, bis))["trades"],
                    [t.get("closed_utc") for ts in zaehlt.values() for t in ts], rp, zeit, start, tag,
                    "ohne Hand-Bots und Hand-Ausstiege: ")


def aufstieg_gruppe(trades: dict[str, list[dict]], g: dict, ohne: dict[str, list[dict]] | None, g_ohne: dict | None,
                    zeit: dict, start, tag: pd.Timestamp, rp: dict | None) -> dict:
    """Die feste Gruppe. ohne und g_ohne sind die Trades und die Gruppe ohne Hand-Bots und Hand-Ausstiege, None heißt
    dieselben. Mit rp endet sie nach gruppe_ende.letzter_tag, wenn sie an diesem Tag nicht reif ist."""
    def stand(ts, gr, bis, t):
        return pruefe_gruppe({bid: _bis(x, bis) for bid, x in ts.items()}, gr, zeit, start, t)

    zaehlt, gz = (trades, g) if ohne is None else (ohne, g_ohne)
    momente = [t.get("closed_utc") for bid in gz["mitglieder"] for t in zaehlt.get(bid) or [] if t.get("r") is not None]

    def am(t, bis=None):
        return aufstieg(lambda b, x: stand(trades, g, b, x)["aufstieg"],
                        None if ohne is None else lambda b, x: stand(ohne, g_ohne, b, x)["aufstieg"],
                        lambda b: stand(zaehlt, gz, b, t)["ist"]["trades"], momente, rp, zeit, start, t,
                        "ohne Hand-Bots und Hand-Ausstiege: ", bis)

    ende = pd.Timestamp(rp["gruppe_ende"]["letzter_tag"]) if rp else None
    if ende is not None and tag > ende:
        a = am(ende, (ende + pd.Timedelta(days=1)).date().isoformat())
        if a["status"] != "reif":
            pt = a.get("prueftage") or {"stand": []}
            grund = a["text"].removesuffix(f", nächster nach {pt.get('naechster_nach_trades')} Trades")
            return {"status": "beendet", "text": f"Am {_datum(ende.date().isoformat())} nicht reif, damit kein Weg mehr zu "
                                                 f"echtem Geld ({grund}). Die Bots laufen als Demo weiter",
                    "prueftage": {**pt, "naechster_nach_trades": None}}
    return am(tag)


def pruefe_gruppe(mitglied_trades: dict[str, list[dict]], g: dict, zeit: dict | None = None, start=None,
                  tag: pd.Timestamp | None = None) -> dict:
    """Die feste Gruppe aus VORAB_aufstieg_alle.yaml: alle Mitglieder zusammen, nur Trades mit R. Ein Mitglied ab
    jedes_mitglied.ab_trades mit Gewinnfaktor darunter fällt heraus, dann braucht der Rest pf_nach_ausfall. Ohne das
    Mitglied mit der höchsten Summe R (alle Gold-Bots als eines) muss der Rest über ohne_bestes_pf_ueber liegen. start
    ist der früheste Start der Mitglieder."""
    jm = g["jedes_mitglied"]
    mit_r = {bid: _sortiert([t for t in ts if t.get("r") is not None]) for bid, ts in mitglied_trades.items()}
    draussen, drin = [], []
    for bid in g["mitglieder"]:
        if bid not in mit_r:
            continue
        n, pf = kennzahlen(mit_r[bid])["trades"], _pf_genau(mit_r[bid])
        if n >= jm["ab_trades"] and not _pf_ok(pf, jm["pf_mindestens"]):
            draussen.append({"id": bid, "warum": f"Gewinnfaktor {_knapp(pf, jm['pf_mindestens'])} nach {n} Trades"})
        else:
            drin.append(bid)
    alle = _sortiert([t for bid in drin for t in mit_r[bid]])
    k = dict(g)
    if draussen:
        k["pf_mindestens"] = g["pf_nach_ausfall"]
    a = pruefe(alle, k, zeit=zeit, start=start, tag=tag)
    einheiten: dict[str, list[dict]] = {}
    for bid in drin:
        einheiten.setdefault("gold" if bid in set(g.get("gold") or []) else bid, []).extend(mit_r[bid])
    bestes = max(einheiten, key=lambda e: (round(sum(float(t["r"]) for t in einheiten[e]), 6), e), default=None)
    rest = _sortiert([t for e, ts in einheiten.items() if e != bestes for t in ts])
    ohne, pf_ohne = kennzahlen(rest), _pf_genau(rest)
    if a["status"] == "reif" and not (rest and (pf_ohne is None or pf_ohne > g["ohne_bestes_pf_ueber"] + WINZIG)):
        pf = "–" if pf_ohne is None else _knapp(pf_ohne, g["ohne_bestes_pf_ueber"])
        a = {"status": "nicht_reif", "text": f"ohne ihr bestes Mitglied ({bestes}) Gewinnfaktor {pf}, nötig über "
                                              f"{g['ohne_bestes_pf_ueber']}"}
    return {"fest": len(g["mitglieder"]), "mitglieder": drin, "draussen": draussen, "ist": kennzahlen(alle),
            "neuere_haelfte": neuere_haelfte(alle), "monate": _monate(alle),
            "bestes": bestes, "ohne_bestes": ohne, "aufstieg": a}


def _monate(trades: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for t in trades:
        m = str(t.get("closed_utc") or "")[:7]
        if len(m) == 7 and t.get("r") is not None:
            e = out.setdefault(m, {"trades": 0, "summe_r": 0.0, "eur": 0.0})
            e["trades"] += 1
            e["summe_r"] += float(t["r"])
            e["eur"] += euro(t) or 0.0
    return {m: {**e, "summe_r": round(e["summe_r"], 2), "eur": round(e["eur"], 2)} for m, e in sorted(out.items())}


def _soll(p: dict, seit: pd.Timestamp, tag: pd.Timestamp) -> dict | None:
    """Erwartung im Zeitraum seit..tag im Schnitt der Bewertung 2025-2026."""
    if not p.get("trades"):
        return None
    wochen = max((tag - seit).total_seconds() / 604800, 0.0)
    return {"wochen": round(wochen, 1), "trades": round(p["trades"] / WOCHEN_BEWERTUNG * wochen, 1),
            "summe_r": None if p.get("eur_1000") is None
            else round(p["eur_1000"] / EUR_JE_R / WOCHEN_BEWERTUNG * wochen, 2)}


def _ende(bid: str, kont: dict) -> str | None:
    """Der Tag, an dem ein Bot beendet (suche/r6_bots.py, BEENDET) oder abgelöst wurde (journal/konten.json)."""
    try:
        from suche.r6_bots import BEENDET
    except Exception:                                   # noqa: BLE001 - ein Fehler dort hält den Vergleich nie auf
        BEENDET = {}
    e = BEENDET.get(bid) or (kont.get("abgeloest") or {}).get(bid) or {}
    return str(e.get("seit") or "")[:10] or None


def _soll_bis_ende(p: dict, seit: pd.Timestamp, ende: str | None, tag: pd.Timestamp) -> dict | None:
    """Das Soll eines beendeten Bots vom Start bis zu seinem Ende. Ohne bekanntes Ende gibt es keines."""
    return None if ende is None else _soll(p, seit, min(pd.Timestamp(ende), tag))


def _gruppe(bid: str, aus: dict, abgeloest: set, mess: set = frozenset()) -> str:
    if bid in mess:
        return "messung"                            # Mess-Bot (suche/VORAB_messbots.yaml), kein Kandidat für echtes Geld
    for g in ("behalten", "verbessern", "labor", "abschalten"):
        if bid in (aus.get(g) or {}):
            return g
    return "abgeloest" if bid in abgeloest else "labor"


def _sortiert(trades: list[dict]) -> list[dict]:
    return sorted(trades, key=lambda t: str(t.get("closed_utc") or ""))


def _zwillinge(laeufe: dict) -> tuple[dict, dict | None]:
    """Einträge aus suche/zwillinge.yaml mit Trade-Datei (ein Fehler dort hält den Vergleich nie auf)."""
    try:
        from suche import zwilling as zw
        liste = {z: e for z, e in zw.eintraege().items() if isinstance(e, dict) and e.get("trades")
                 and e.get("start_utc") and e.get("original") and z not in laeufe}
        return liste, zw.regel()
    except Exception:                                   # noqa: BLE001
        return {}, None


def _zwilling_konto(e: dict) -> str:
    """Wo ein laufender Zwilling handelt: im Schatten oder auf dem Demokonto, das sein Eintrag beim Namen nennt."""
    return "Schatten (keine Order)" if str(e.get("konto")) == "schatten" else str(e.get("konto"))


def _zwilling_stand(bid: str, e: dict, rg: dict | None, trades: list[dict], laeufe: dict, kont: dict, now) -> dict:
    """Stand eines Zwillings gegen sein Original im selben Zeitraum (suche/VORAB_zwilling.yaml)."""
    if rg is None:
        return {"status": "keine_regel", "text": "Prüfsumme von VORAB_zwilling.yaml fehlt"}
    from suche import zwilling as zw
    org = e["original"]
    ab = max(str(e["start_utc"]), str(dp.seit_wann(kont, org) or ""))
    if org in laeufe:
        o = dp.demo_trades(laeufe[org], org, ab)
    else:                                               # Bot mit festem Konto im Code (suche/mitnutzer.py)
        o = [t for t in wb._lines(J / org / "trades.jsonl") if str(t.get("closed_utc") or "") >= ab]
    st = zw.stand(trades, o, rg, str(e["start_utc"]), now, e)
    return {"status": st["status"], "text": st["text"], "original": org}


def _einheit(trades: list[dict]) -> str:
    """"r", wenn die Trades R haben. "pct" nur, wenn kein Trade R hat, aber jeder Prozent vom Kurs (Bot ohne Stop,
    z. B. der Nikkei-Scalper scalp-j225); dann misst er in Prozent, und ohne das stünde er mit 0 Trades da."""
    zu = [t for t in trades if t.get("closed_utc")]
    if zu and not any(t.get("r") is not None for t in zu) and all(t.get("pct") is not None for t in zu):
        return "pct"
    return "r"


def _mit_nachtrag(bid: str, text: str | None) -> str | None:
    return " ".join(x for x in (text, NACHTRAG.get(bid)) if x) or None


def _trades(bid: str) -> list[dict]:
    """Die fertigen Trades aus journal/<bot>/trades.jsonl. Gold-Karte, Wochenplan, Nachlegen und Mit der Nachricht kopieren jedes Stück der
    Groß-Box einzeln, hier zählt der ganze Trade."""
    alle = wb._lines(J / bid / "trades.jsonl")
    feld = {gold_karte.BOT_ID: "karte", wochenplan.BOT_ID: "plan", "nachlegen": "plan", mit_nachricht.BOT_ID: mit_nachricht.FELD}.get(bid)
    if feld:
        alle = gold_karte.je_trade(alle, gold_karte.offene_trades(wb._read(J / bid / "state.json", {}) or {}, feld), feld)
    return alle


def seit_fassung(trades: list[dict], ab: str | None) -> list[dict]:
    """Nur die Trades, die mit der jetzigen Regel aufgingen (Feld `fassung_ab` in der Karte des Bots), ohne `ab` alle."""
    return [t for t in trades if ab is None or (wb._ts(t.get("opened_utc")) or wb._ts(t.get("closed_utc"))) >= wb._ts(ab)]


def _wunsch(rg_alle: dict | None = None, tag: pd.Timestamp | None = None, rh: dict | None = None,
            rp: dict | None = None, rn: dict | None = None) -> tuple[list[dict], str | None, dict[str, list[dict]]]:
    """Bots mit festem Konto (suche/mitnutzer.py), die neue Trades öffnen: eine Zeile je Bot aus seinem eigenen Journal
    (journal/<bot>.json und journal/<bot>/trades.jsonl), mit dem Aufstieg nach VORAB_aufstieg_alle.yaml (einzeln). Dazu
    die Trades je Bot für die Gruppe. Mit rh (VORAB_aufstieg_regel.yaml) steigt ein Hand-Bot mit allen Trades auf, jeder
    andere muss zusätzlich ohne seine Hand-Ausstiege bestehen. Hat Kirons Wort die Regel eines Bots geändert (`fassung_ab` in seiner
    Karte, Regel 14), zählt er allein erst ab da. `seit` und die Trades für die Gruppe bleiben, dort fällt nichts nach dem Ergebnis
    weg. Ein Fehler hier hält den Vergleich nie auf."""
    try:
        from suche import mitnutzer
        from suche import zwilling as zw
        zwillinge = set(zw.eintraege())                 # sie stehen mit ihrem eigenen Stand in der Rangliste
        liste = [b for b in mitnutzer.aktive() if b["bot"] not in zwillinge]
    except Exception as e:                              # noqa: BLE001
        return [], f"suche/mitnutzer.py nicht lesbar ({type(e).__name__})", {}
    out, alle_trades = [], {}
    for b in liste:
        bid = b["bot"]
        karte = wb._read(J / f"{bid}.json", {})
        karte = karte if isinstance(karte, dict) else {}
        alle = _trades(bid)
        feld = _einheit(alle)
        mess = bid == verbund.BOT_ID                    # nur zum Messen, nie auf dem Weg zu echtem Geld
        if mess:                                        # zählt in Prozent des gedachten Kontos, weil jeder Trade anders viel einsetzt
            alle, feld = verbund.in_prozent(alle), "pct"
        trades = mit_gebuehr(bid, _sortiert([t for t in alle if t.get(feld) is not None]), rn)
        alle_trades[bid] = trades
        z = karte.get("zusammenfassung") if isinstance(karte.get("zusammenfassung"), dict) else {}
        seit = str(karte.get("start") or "")[:10] or None
        fassung, vorher = karte.get("fassung_ab"), None
        if fassung:
            trades = seit_fassung(alle_trades[bid], fassung)
            vorher = kennzahlen([t for t in alle_trades[bid] if t not in trades], feld)
        beginn = fassung or _start(trades, seit)        # ab hier zählt der Bot allein
        hand_bot = rh is not None and bid in set(rh["hand_bots"])
        ohne, hand = ohne_hand(trades, rh, J / bid / "log.jsonl")
        if mess:
            auf = dict(verbund.AUFSTIEG)
        elif rg_alle is None:
            auf = {"status": "keine_regel", "text": "Prüfsumme von VORAB_aufstieg_alle.yaml fehlt"}
        else:
            auf = aufstieg_bot(trades, ohne if hand and not hand_bot else None, rg_alle["einzeln"], None, feld,
                               rg_alle["zeit"], beginn, tag, rp)
        out.append({"id": bid, "name": str(karte.get("name") or bid).split(" (")[0], "konto": b["konto_name"],
                    "standby": standby.grund(bid),
                    "seit": seit, "start": _start(alle_trades[bid], seit), "ist": kennzahlen(trades, feld),
                    **({"fassung_ab": fassung, "vor_der_fassung": vorher} if fassung else {}),
                    "einheit": "%" if feld == "pct" else "R", "nachtgebuehr_r": _gebuehr_summe(trades),
                    "urteil": urteil_text(z.get("urteil")), "vorab": karte.get("vorab"),
                    "test": _mit_nachtrag(bid, karte.get("test") or karte.get("backtest")),
                    "hand_bot": hand_bot, "hand": _hand_info(hand, trades, feld) if hand else None,
                    "neuere_haelfte": None if rg_alle is None or mess else neuere_haelfte(trades if hand_bot else ohne, feld),
                    "gezaehlt": trades if hand_bot else ohne, **({"gruppe": "messung"} if mess else {}),
                    "erster_blick": None if rg_alle is None or mess else erster_blick(
                        trades if hand_bot else ohne, feld, beginn, rg_alle["zeit"],
                        rg_alle["einzeln"]["ab_trades"]),
                    "aufstieg": auf})
    return out, None, alle_trades


def _abgeschaltet(schon: set[str], rh: dict | None = None, rn: dict | None = None) -> list[dict]:
    """Bots mit festem Konto, die nichts Neues mehr öffnen (suche/mitnutzer.py, neu ist False) und Trades haben: je eine
    Zeile für die Rangliste mit aktiv False, wie ein abgelöster Bot der Prüfung. Sonst fehlten ihre Trades im Monat der
    Abschaltung bei allen, die Monate vergleichen (suche/wechsler_vorwaerts.py, Fund M09 vom 23.12.2026), und ein Bot, der
    wegen Verlusten ausgeht, zählte dort 0. In die Kombi kommen sie nicht, in der Gruppe zählen sie wie bisher.
    monate steht hier ohne Abzug der Gebühr über Nacht: Solange der Bot läuft, liest der Wechsler das gebuchte r aus
    seinem Journal, und an der Abschaltung soll sich seine Monatssumme nicht ändern."""
    try:
        from suche import mitnutzer
        liste = [b["bot"] for b in mitnutzer.bots() if not b["neu"] and b["bot"] not in schon]
    except Exception:                                   # noqa: BLE001 - den Fehler meldet schon _wunsch
        return []
    out = []
    for bid in liste:
        karte = wb._read(J / f"{bid}.json", {})
        karte = karte if isinstance(karte, dict) else {}
        alle = _trades(bid)
        feld = _einheit(alle)
        roh = _sortiert([t for t in alle if t.get(feld) is not None])
        if not roh:
            continue                                    # nie gehandelt
        trades = mit_gebuehr(bid, roh, rn)
        hand = ohne_hand(trades, rh, J / bid / "log.jsonl")[1]
        start = wb._ts(_start(trades, karte.get("start")))
        out.append({"id": bid, "name": str(karte.get("name") or bid).split(" (")[0], "markt": None,
                    "gruppe": "abgeschaltet", "aktiv": False, "standby": None, "konto": None,
                    "seit": None if start is None else start.isoformat(), "ist": kennzahlen(trades, feld),
                    "einheit": "%" if feld == "pct" else "R", "soll": None, "abweichung_r": None, "bewertung": None,
                    "monate": _monate(roh), "nachtgebuehr_r": _gebuehr_summe(trades),
                    "hand": _hand_info(hand, trades, feld) if hand else None, "neuere_haelfte": None, "aufstieg": None})
    return out


def vergleich(now: datetime | None = None, sammeln: dict | None = None) -> dict:
    """Der Demo-Vergleich. Mit sammeln (ein leeres dict) legt er dort die Trades ab, die er für die Gruppe ("gruppe")
    und die Kern-Kombi ("kern") zählt, je Bot, damit suche/kombinierer.py keine zweite Liste führen muss."""
    now = now or datetime.now(timezone.utc)
    tag = pd.Timestamp(now.astimezone(timezone.utc).date())
    rg = regel()
    rg_alle = regel_alle()
    rg_vortag = regel_vortag()
    kern = kern_bots(rg_alle, rg_vortag)
    zeit = (rg_alle or {}).get("zeit")
    aus = (yaml.safe_load(AUSWAHL.read_text(encoding="utf-8")) or {}).get("auswahl") or {} if AUSWAHL.exists() else {}
    seit_aus = (aus.get("seit") or "2026-11-04")
    pf = wb._read(J / "portfolio.json", {})
    kont = wb._read(J / "konten.json", {})
    rang = {b.get("id"): b for b in pf.get("bots") or []}
    namen = {w[0]: (w[1], w[2]) for w in wb.WEITERE}
    cfg = yaml.safe_load((ROOT / "suche" / "demo_bots.yaml").read_text(encoding="utf-8")) or {}
    namen.update({b["id"]: (b.get("name") or b["id"], b.get("epic")) for b in list(cfg.get("bots") or [])
                  + list(cfg.get("extra_bots") or [])})
    konto_name = {str(k.get("id")): k.get("name") for k in kont.get("konten") or []}
    zu = kont.get("zuordnung") or {}
    abgeloest = set(kont.get("abgeloest") or {}) | set(cfg.get("abgeloest") or {}) | set(dp._r6_beendet())
    mess = set(kont.get("messung") or {})

    rh, rp, rn = regel_hand(), regel_prueftage(), regel_nacht()
    hand_bots = set((rh or {}).get("hand_bots") or [])
    laeufe = {GOLD: J / "gold-trades.jsonl", **dp.laeufe()}
    zwl, zw_rg = _zwillinge(laeufe)
    zeilen, alle_trades, starts, logs = [], {}, {}, {}
    for bid, datei in {**laeufe, **{z: ROOT / e["trades"] for z, e in zwl.items()}}.items():
        if bid in zwl:
            seit = str(zwl[bid]["start_utc"])           # ein Zwilling zählt ab seinem Start (suche/VORAB_zwilling.yaml)
            trades = [t for t in dp.demo_trades(datei, bid, seit) if t.get("bot") == bid]
        elif bid == GOLD:
            seit = GOLD_START
            trades = [t for t in wb._lines(datei) if str(t.get("closed_utc") or "") >= seit]
        else:
            seit = dp.seit_wann(kont, bid)
            trades = dp.demo_trades(datei, bid, seit)
        trades = mit_gebuehr(bid, _sortiert(trades), rn)
        logs[bid] = _log_von(datei)
        aktiv = bid == GOLD or bid in zu or (bid in zwl and not zwl[bid].get("ende_utc"))
        if not aktiv and not trades:
            continue                                    # nie gelaufen oder abgelöst ohne Demo-Trade
        alle_trades[bid] = trades
        p = rang.get(bid, {})
        z = kennzahlen(trades)
        start = wb._ts(seit or seit_aus) or tag
        starts[bid] = start
        soll = _soll(p, start, tag) if aktiv else None
        # Nach VORAB_aufstieg_alle.yaml (Kirons Wahl vom 18.11.2026), solange versiegelt, sonst nach VORAB_aufstieg.yaml
        if rg_alle is not None:
            ek = rg_alle["einzeln_kern"] if bid in kern else rg_alle["einzeln"]
        else:
            ek = (rg or {}).get("einzeln")
        rueck_max = None
        if ek and p.get("eur_1000_rueckgang") is not None:
            rr = ek["rueckgang_r"]
            rueck_max = max(rr["mal_bewertung"] * p["eur_1000_rueckgang"] / EUR_JE_R, rr["mindestens"])
        name, markt = namen.get(bid, (p.get("name") or ("Gold C/B" if bid == GOLD else bid), p.get("markt")))
        if bid in zwl:
            e = zwl[bid]
            name = e.get("name") or f"Zwilling von {namen.get(e['original'], (e['original'],))[0]}"
            markt = markt or namen.get(e["original"], (None, None))[1]
        ohne, hand = ohne_hand(trades, rh, logs[bid])
        if bid in zwl:
            auf = _zwilling_stand(bid, zwl[bid], zw_rg, trades, laeufe, kont, now)
        elif not aktiv:
            auf = None
        elif bid in mess:
            auf = MESS_TEXT
        elif ek is None:
            auf = {"status": "keine_regel", "text": "Prüfsumme von VORAB_aufstieg.yaml fehlt"}
        else:
            # VORAB_aufstieg_regel.yaml: zusätzlich ohne Hand-Ausstiege
            auf = aufstieg_bot(trades, ohne if hand and bid not in hand_bots else None, ek, rueck_max, "r", zeit, start,
                               tag, rp)
        zeilen.append({
            "id": bid, "name": p.get("name") or name, "markt": p.get("markt") or markt or ("Gold" if bid == GOLD else None),
            "gruppe": "zwilling" if bid in zwl else _gruppe(bid, aus, abgeloest, mess), "aktiv": aktiv,
            "standby": standby.grund(bid) if aktiv else None,     # suche/VORAB_standby.yaml
            "konto": "Hauptkonto" if bid == GOLD else _zwilling_konto(zwl[bid]) if bid in zwl and aktiv
            else konto_name.get("…" + str(zu.get(bid, ""))[-4:]) if aktiv else None,
            "seit": None if start is None else start.isoformat(), "ist": z, "soll": soll,
            "abweichung_r": None if not soll or soll["summe_r"] is None else round(z["summe_r"] - soll["summe_r"], 2),
            "bewertung": None if not p else {"rang": p.get("rang"), "pf": p.get("pf"), "eur_1000": p.get("eur_1000"),
                                             "bestanden": p.get("bestanden")},
            "monate": _monate(trades), "nachtgebuehr_r": _gebuehr_summe(trades),
            "hand": _hand_info(hand, trades) if hand else None,
            "neuere_haelfte": None if bid in zwl or not aktiv or bid in mess or ek is None
            else neuere_haelfte(trades if bid in hand_bots else ohne),
            "gezaehlt": trades if bid in hand_bots else ohne,
            "huerde": None if not ek else ek["pf_mindestens"],
            "erster_blick": None if not ek else erster_blick(trades if bid in hand_bots else ohne, "r", start, zeit,
                                                             ek["ab_trades"]),
            "aufstieg": auf})
    # ---- Mess-Zeile "Gold nur Long" (Kritik F2/D4, suche/VORAB_messbots.yaml): die C-Trades des Hauptkontos ----
    if GOLD in alle_trades:
        lt = [t for t in alle_trades[GOLD] if (t.get("strategy") or ("C" if t.get("side") == "long" else "B")) == "C"]
        zeilen.append({"id": GOLD_LONG, "name": "Gold nur Long (Teil C)", "markt": "Gold", "gruppe": "messung",
                       "aktiv": True, "konto": "Hauptkonto (aus Gold C/B)", "seit": GOLD_START, "ist": kennzahlen(lt),
                       "soll": None, "abweichung_r": None, "bewertung": None, "monate": _monate(lt),
                       "aufstieg": {"status": "messung", "text": "Mess-Zeile: C allein gegen C und B, Urteil mit dem "
                                    "Gold-Bot Ende Januar 2027 (verpasst C-Signale, solange B offen ist)"}})
    zeilen += _abgeschaltet({b["id"] for b in zeilen}, rh, rn)
    zeilen.sort(key=lambda b: (not b["aktiv"], -b["ist"]["summe_r"], (b["bewertung"] or {}).get("rang") or 999))
    for i, b in enumerate(zeilen, 1):
        b["rang"] = i

    # ---- Kombi: alle "behalten" zusammen, so wie sie später auf einem Konto lägen ----
    mitglieder = [bid for bid in (aus.get("behalten") or {}) if bid in alle_trades]
    kr = rg_alle["kombi"] if rg_alle is not None else (rg or {}).get("kombi")
    jm = (kr or {}).get("jedes_mitglied") or {"ab_trades": 10, "pf_mindestens": 1.0}
    drin, k_aus = _kombi_drin({bid: alle_trades[bid] for bid in mitglieder}, jm)
    kt = _sortiert([t for bid in drin for t in alle_trades[bid]])
    # Ein beendetes Mitglied zählt im Ist weiter, darum hat es auch ein Soll, aber nur bis zu seinem Ende
    soll_je = {b["id"]: b["soll"] if b["aktiv"] else _soll_bis_ende(rang.get(b["id"], {}), starts[b["id"]],
                                                                    _ende(b["id"], kont), tag) for b in zeilen
               if b["id"] in drin}
    soll_k = [x for x in soll_je.values() if x]
    k_start = min((starts[b] for b in mitglieder), default=None)
    kombi = {"mitglieder": drin, "draussen": k_aus, "ist": kennzahlen(kt), "neuere_haelfte": neuere_haelfte(kt),
             "monate": _monate(kt),
             "soll": {"trades": round(sum(s["trades"] for s in soll_k), 1),
                      "summe_r": round(sum(s["summe_r"] or 0 for s in soll_k), 2),
                      "ohne_soll": [bid for bid, x in soll_je.items() if not x]},
             "aufstieg": {"status": "keine_regel", "text": "Prüfsumme von VORAB_aufstieg.yaml fehlt"}}
    kt_streng, k_ohne = kt, None
    if kr is not None and rh is not None:              # VORAB_aufstieg_regel.yaml: ohne Hand-Bots und Hand-Ausstiege
        ohne = {bid: ohne_hand(alle_trades[bid], rh, logs.get(bid))[0] for bid in mitglieder if bid not in hand_bots}
        drin2 = _kombi_drin(ohne, jm)[0]
        kt_streng = _sortiert([t for bid in drin2 for t in ohne[bid]])
        if drin2 != drin or len(kt_streng) != len(kt):
            kombi["streng"] = {"mitglieder": drin2, "ist": kennzahlen(kt_streng),
                               "neuere_haelfte": neuere_haelfte(kt_streng),
                               "aufstieg": pruefe(kt_streng, kr, zeit=zeit, start=k_start, tag=tag)}
            k_ohne = ohne
    if kr is not None:
        kombi["aufstieg"] = aufstieg_kombi({bid: alle_trades[bid] for bid in mitglieder}, k_ohne, kr, jm, zeit, k_start, tag,
                                           rp)
    if sammeln is not None:
        sammeln["kern"] = {bid: alle_trades[bid] for bid in drin}
    letzte = max((str(t.get("closed_utc")) for ts in alle_trades.values() for t in ts if t.get("closed_utc")), default=None)
    wunsch, wunsch_fehler, wunsch_trades = _wunsch(rg_alle, tag, rh, rp, rn)
    if sammeln is not None:
        sammeln["alle"] = {**wunsch_trades, **alle_trades}      # jeder Bot, auch ohne Gruppe (suche/vorteil.py)
    starts.update({b["id"]: wb._ts(b["start"]) for b in wunsch if b.get("start")})
    # ---- Gruppe aller Bots (VORAB_aufstieg_alle.yaml): Mitglieder fest seit dem Siegel, auch abgeschaltete zählen ----
    gruppe = None
    if rg_alle is not None:
        gt = {}
        for bid in rg_alle["gruppe"]["mitglieder"]:
            if bid in alle_trades:
                gt[bid] = alle_trades[bid]
            elif bid in wunsch_trades:
                gt[bid] = wunsch_trades[bid]
            elif (J / bid / "trades.jsonl").exists():
                gt[bid] = mit_gebuehr(bid, _sortiert(wb._lines(J / bid / "trades.jsonl")), rn)    # abgeschaltet
                starts.setdefault(bid, wb._ts(_start(gt[bid])))
        st = [starts[b] for b in gt if starts.get(b) is not None]
        g2 = gt2 = None
        gruppe = pruefe_gruppe(gt, rg_alle["gruppe"], zeit, min(st, default=None), tag)
        gruppe_ts, gruppe_raus = _sortiert([t for bid in gruppe["mitglieder"] for t in gt[bid]]), gruppe["draussen"]
        if rh is not None:                             # VORAB_aufstieg_regel.yaml: ohne Hand-Bots und Hand-Ausstiege
            g2 = dict(rg_alle["gruppe"])
            g2["mitglieder"] = [m for m in g2["mitglieder"] if m not in hand_bots]
            g2["gold"] = [m for m in g2.get("gold") or [] if m not in hand_bots]
            gt2 = {bid: ohne_hand(ts, rh, logs.get(bid, J / bid / "log.jsonl"))[0] for bid, ts in gt.items()
                   if bid not in hand_bots}
            s2 = pruefe_gruppe(gt2, g2, zeit, min(st, default=None), tag)
            gruppe["streng"] = {k: s2[k] for k in ("fest", "mitglieder", "draussen", "ist", "neuere_haelfte", "bestes",
                                                   "ohne_bestes", "aufstieg")}
            gruppe_ts, gruppe_raus = _sortiert([t for bid in s2["mitglieder"] for t in gt2[bid]]), s2["draussen"]
        gruppe["aufstieg"] = aufstieg_gruppe(gt, rg_alle["gruppe"], gt2, g2, zeit, min(st, default=None), tag, rp)
        if rp is not None:
            gruppe["ende"] = rp["gruppe_ende"]["letzter_tag"]
        if sammeln is not None:
            sammeln["gruppe"] = gt
            sammeln["gruppe_streng"] = gt2             # ohne Hand-Bots und Hand-Ausstiege, None ohne Siegel
    # ---- Beweis-Zeile (VORAB_beweiszeile.yaml), sonst Glücks-Rechnung (VORAB_gluecksrechnung.yaml): erst ab 100 Trades
    # und 61 Tagen, nur Anzeige ----
    einzeln_pf = ((rg_alle or {}).get("einzeln") or {}).get("pf_mindestens")
    werte = {}                              # id(aufstieg) -> (gezählte Werte, Hürde, in R?, erster Blick, ihre Tage)

    def zaehlt(a: dict, ts: list[dict], huerde: float | None, feld: str, erster: int) -> None:
        mit = [t for t in ts if t.get(feld) is not None]
        tage = [str(t.get("closed_utc") or "")[:10] for t in mit]     # fehlt eine Schlusszeit, zieht die Zeile wie früher
        werte[id(a)] = ([float(t[feld]) for t in mit], huerde, feld == "r", erster, tage if all(tage) else None)
        if a.get("status") == "reif":                   # beide Monate einzeln, nur auf der reif-Karte
            a["zwei_monate"] = zwei_monate(ts, tag, feld)
            a["zwei_monate"]["text"] = _zwei_monate_text(a["zwei_monate"], "R" if feld == "r" else "%")

    for b in zeilen + wunsch:
        gez, huerde, erster = b.pop("gezaehlt", None), b.pop("huerde", None) or einzeln_pf, b.pop("erster_blick", None)
        if gez is not None and b.get("aufstieg"):
            zaehlt(b["aufstieg"], gez, huerde, "r" if b.get("einheit", "R") == "R" else "pct", erster or 100)
    rgl, rb, rt = regel_glueck(), regel_beweis(), regel_beweis_tage()
    if (rgl is not None or rb is not None) and rg_alle is not None:
        status = ("sammelt", "nicht_reif", "reif")
        bots = [b["aufstieg"] for b in zeilen if b.get("aktiv") and b["gruppe"] not in ("messung", "zwilling")
                and b.get("aufstieg")] + [b["aufstieg"] for b in wunsch if b.get("aufstieg")]
        pool = [x for a in bots if a.get("status") in status and id(a) in werte and werte[id(a)][2]
                for x in werte[id(a)][0]]
        if kr is not None:
            zaehlt(kombi["aufstieg"], kt_streng, kr["pf_mindestens"], "r",
                   erster_blick(kt_streng, "r", k_start, zeit, kr["ab_trades"]))
        if gruppe is not None:
            g = rg_alle["gruppe"]
            zaehlt(gruppe["aufstieg"], gruppe_ts,
                   g["pf_nach_ausfall"] if rb is not None and gruppe_raus else g["pf_mindestens"], "r",
                   erster_blick(gruppe_ts, "r", min(st, default=None), zeit, g["ab_trades"]))
        auf = bots + [kombi["aufstieg"]] + ([gruppe["aufstieg"]] if gruppe else [])
        unterwegs = sum(1 for a in auf if a.get("status") in status)
        for a in auf:
            if a.get("status") in ("reif", "nicht_reif") and id(a) in werte and werte[id(a)][1] is not None:
                w, huerde, in_r, erster, tage = werte[id(a)]
                blicke = [p["trades"] for p in (a.get("prueftage") or {}).get("stand") or []] or None
                gl = glueck(w, float(huerde), rgl, pool) if rb is None else beweis(w, float(huerde), rb, erster, pool,
                                                                                   blicke, tage if rt else None)
                if gl is not None:
                    gl["unterwegs"] = unterwegs
                    gl["erwartet"] = round(unterwegs * gl["chance" if rb is None else "chance_nachsehen"], 1)
                    gl["text"] = _glueck_text(gl) if rb is None else _beweis_text(gl, "R" if in_r else "%")
                    a["glueck"] = gl
    return {"format": 1, "tag": tag.date().isoformat(), "letzter_trade_utc": letzte,
            "regel_aufstieg": "festgelegt" if rg else "Prüfsumme fehlt",
            "regel_aufstieg_alle": "festgelegt" if rg_alle else "Prüfsumme fehlt",
            "regel_aufstieg_vortag": "festgelegt" if rg_vortag else "Prüfsumme fehlt",
            "regel_aufstieg_hand": "festgelegt" if rh else "Prüfsumme fehlt",
            "regel_glueck": "festgelegt" if rgl else "Prüfsumme fehlt",
            "regel_beweis": "festgelegt" if rb else "Prüfsumme fehlt",
            "regel_beweis_tage": "festgelegt" if rt else "Prüfsumme fehlt",
            "regel_prueftage": "festgelegt" if rp else "Prüfsumme fehlt",
            "regel_nachtgebuehr": "festgelegt" if rn else "Prüfsumme fehlt",
            "rangliste": zeilen, "kombi": kombi, "gruppe": gruppe, "wunsch": wunsch, "wunsch_fehler": wunsch_fehler,
            "hinweis": "Nur Demokonten (Spielgeld, kleinste Größen): verglichen wird in R. Soll = Schnitt der Bewertung "
                       "2025-2026 im selben Zeitraum (1 % Risiko auf 1.000 € = 10 € je R). Wenige Trades sagen fast "
                       "nichts; über echtes Geld entscheidet immer Kiron. " + (
                           "Aufstieg nach suche/VORAB_aufstieg_alle.yaml: 100 Trades und mindestens 61 Tage, die "
                           "letzten 61 Tage im Plus, Gewinnfaktor 1,2 für die Kern-Bots und ihre Kombi, 1,3 für alle "
                           "anderen und die Gruppe." + (
                               " Die drei Vortag-Bots brauchen allein 1,3 (suche/VORAB_aufstieg_vortag.yaml)."
                               if rg_vortag is not None else "") + (
                               " Hand-Ausstiege zählen für den Aufstieg nicht, Pine-K5 steigt als Hand-Bot nur allein "
                               "auf und zählt nie in Gruppe oder Kombi (suche/VORAB_aufstieg_regel.yaml)."
                               if rh is not None else "") + (
                               " Geprüft wird nur nach 100, 200 und 400 gezählten Trades, frühestens an Tag 61 "
                               "(suche/VORAB_prueftage.yaml)." if rp is not None else "") + (
                               " Bei Bots, die ihr R ohne die Gebühr über Nacht buchen, ist sie hier abgezogen "
                               "(suche/VORAB_aufstieg_nachtgebuehr.yaml)." if rn is not None else "")
                           if rg_alle is not None else
                           "Aufstieg nach suche/VORAB_aufstieg.yaml (40 Trades, Kombi 60).")}


def _auf_text(b: dict) -> str:
    """Aufstieg mit Hand-Ausstiegen (VORAB_aufstieg_regel.yaml) und Beweis-Zeile (VORAB_beweiszeile.yaml)."""
    de = wb._de
    a = b.get("aufstieg")
    if not a:
        return "–"
    teile = [a["text"]]
    h, e = b.get("hand"), b.get("einheit") or "R"
    if h and b.get("hand_bot"):
        teile.append(f"Hand-Bot, Regel-Ausstiege {h['regel_trades']} Trades {de(h['regel_summe'])} {e}, "
                     f"Hand-Ausstiege {h['trades']} Trades {de(h['summe'])} {e}")
    elif h:
        teile.append(f"{h['trades']} Hand-Ausstiege mit {de(h['summe'])} {e} zählen für den Aufstieg nicht")
    if a.get("zwei_monate"):
        teile.append(a["zwei_monate"]["text"])
    if a.get("glueck"):
        teile.append(a["glueck"]["text"])
    return ". ".join(x.rstrip(".") for x in teile)


def text(v: dict) -> str:
    de = wb._de
    z = [f"# Demo-Vergleich, Stand {v['tag']}", "",
         "Nur Demokonten. Verglichen wird in R (1 R = Risiko bis zum Stop). Soll = Schnitt der Bewertung 2025-2026 im "
         "selben Zeitraum.", "",
         "| # | Strategie | Gruppe | Demo-Trades | Summe R | Gewinnfaktor | Demo-€ | Soll bisher | Aufstieg |",
         "|---|---|---|---|---|---|---|---|---|"]
    for b in v["rangliste"]:
        i, s = b["ist"], b["soll"]
        soll = "–" if not s else f"{de(s['trades'], 1, False)} Trades, {de(s['summe_r'])} R"
        auf = _auf_text(b)
        name = b["name"] + (" (Standby)" if b.get("standby") else "")
        einheit = " %" if b.get("einheit") == "%" else ""             # ein Bot ohne Stop hat kein R
        z.append(f"| {b['rang']} | {name} | {b['gruppe']} | {i['trades']} | {de(i['summe_r'])}{einheit} | "
                 f"{de(i['pf_r'], 2, False)} | {de(i['eur'])} | {soll} | {auf} |")
    k = v["kombi"]
    i = k["ist"]
    ohne = "" if not k["soll"].get("ohne_soll") else f" (ohne Soll für {', '.join(k['soll']['ohne_soll'])})"
    z += ["", f"**Kombi ({len(k['mitglieder'])} Kern-Strategien auf einem Konto):** {i['trades']} Trades, "
          f"{de(i['summe_r'])} R, Gewinnfaktor {de(i['pf_r'], 2, False)}, Soll bisher {de(k['soll']['trades'], 1, False)} "
          f"Trades und {de(k['soll']['summe_r'])} R{ohne}. Aufstieg: {_auf_text(k)}."]
    if k.get("streng"):
        i2 = k["streng"]["ist"]
        z.append(f"Ohne Hand-Bots und Hand-Ausstiege (suche/VORAB_aufstieg_regel.yaml): {i2['trades']} Trades, "
                 f"{de(i2['summe_r'])} R, Gewinnfaktor {de(i2['pf_r'], 2, False)}.")
    if k["draussen"]:
        z.append("Aus der Kombi gefallen: " + ", ".join(f"{d['id']} ({d['warum']})" for d in k["draussen"]) + ".")
    if k["monate"]:
        z += ["", "| Monat | Kombi-Trades | Summe R | mit 1.000 € bei 1 % |", "|---|---|---|---|"]
        for m, e in k["monate"].items():
            z.append(f"| {m} | {e['trades']} | {de(e['summe_r'])} | {de(e['summe_r'] * EUR_JE_R, 0)} € |")
    g = v.get("gruppe")
    if g:
        i = g["ist"]
        z += ["", f"**Gruppe aller Bots ({g['fest']} feste Mitglieder, davon {len(g['draussen'])} herausgefallen, "
              "suche/VORAB_aufstieg_alle.yaml):** "
              f"{i['trades']} Trades, {de(i['summe_r'])} R, Gewinnfaktor {de(i['pf_r'], 2, False)}. "
              f"Aufstieg: {_auf_text(g)}."]
        if g.get("streng"):
            i2 = g["streng"]["ist"]
            z.append(f"Ohne Hand-Bots und Hand-Ausstiege (suche/VORAB_aufstieg_regel.yaml, {g['streng']['fest']} "
                     f"feste Mitglieder): {i2['trades']} Trades, {de(i2['summe_r'])} R, Gewinnfaktor "
                     f"{de(i2['pf_r'], 2, False)}.")
        if g.get("ende") and g["aufstieg"]["status"] != "beendet":
            z.append(f"Ist die Gruppe am {_datum(g['ende'])} nicht reif, endet sie als Weg zu echtem Geld "
                     "(suche/VORAB_prueftage.yaml).")
        if g["draussen"]:
            z.append("Aus der Gruppe gefallen: " + ", ".join(f"{d['id']} ({d['warum']})" for d in g["draussen"]) + ".")
    w = v.get("wunsch") or []
    if w or v.get("wunsch_fehler"):
        z += ["", "## Auf Kirons Wunsch, außerhalb der Prüfung nach 15 und 40 Trades", "",
              "Diese Bots haben ein festes Konto (suche/mitnutzer.py). Sie stehen nicht in der Rangliste und nicht in der "
              "Kombi. Ihr Urteil nach 40 Trades steht in ihrer eigenen Regeldatei. Den Weg zu echtem Geld regelt "
              "suche/VORAB_aufstieg_alle.yaml (Spalte Aufstieg). Wird einer abgeschaltet, steht er unten in der Rangliste. "
              "Seine Monatssummen in journal/vergleich.json sind dort wie im Journal gebucht, ohne Abzug der Gebühr über "
              "Nacht.", ""]
    if v.get("wunsch_fehler"):
        z.append(f"Die Liste ließ sich nicht lesen: {v['wunsch_fehler']}.")
    if w:
        z += ["| Bot | Konto | seit | Demo-Trades | Summe | Gewinnfaktor | Demo-€ | Urteil laut Bot | Regeldatei | "
              "Aufstieg |", "|---|---|---|---|---|---|---|---|---|---|"]
        for b in w:
            i = b["ist"]
            summe = f"{de(i['summe_r'])} {b.get('einheit') or 'R'}"
            auf = _auf_text(b)
            name = b["name"] + (" (Standby)" if b.get("standby") else "")
            if b.get("fassung_ab"):
                name += (f" (Regel geändert am {_datum(b['fassung_ab'])}, vorher {b['vor_der_fassung']['trades']} Trades und "
                         f"{de(b['vor_der_fassung']['summe_r'])} {b.get('einheit') or 'R'})")
            z.append(f"| {name} | {b['konto']} | {str(b.get('fassung_ab') or b['seit'] or '–')[:10]} | {i['trades']} | {summe} | "
                     f"{de(i['pf_r'], 2, False)} | {de(i['eur'])} | {b['urteil'] or '–'} | {b['vorab'] or '–'} | {auf} |")
    z += ["", f"Der Gold-Bot zählt hier ab {GOLD_START[:10]} {GOLD_START[11:16]} UTC (seit dem Stop 1 x ATR). Der "
          "Wochenbericht zählt alle seine Demo-Trades seit dem 31.10.2026, darum kann dort ein Trade mehr stehen."]
    return "\n".join(z) + "\n"


def main(argv: list[str]) -> int:
    v = vergleich()
    t = text(v)
    if "--schreiben" in argv:
        (J / "vergleich.json").write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (J / "vergleich.md").write_text(t, encoding="utf-8")
    print(t)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
