"""Wache: fehlende Siegel und stille Fehler der Bot-Schritte melden. Liest nur, spricht mit keinem Broker.

Projekt-Prüfung vom 11.11.2026, Befunde B-06 und B-09.

1. Siegel. Jede Regeldatei suche/VORAB*.yaml und gold/**/VORAB*.yaml gilt nur, wenn ihre Prüfsumme im Protokoll
   journal/strategie-suche-protokoll.md steht ("<Dateiname ohne .yaml> sha256 <Prüfsumme>", die letzte Zeile zählt).
   Fehlt die Zeile oder passt sie nicht, öffnen die Bots richtigerweise nichts mehr. Bisher hat das aber niemand
   gemeldet: Bei demo-bots #30 und #35 ging beim Lösen eines Konflikts im Web je eine Siegel-Zeile verloren.
   - Im PR: tests/test_wache.py verlangt, dass alle Siegel stimmen. Ein PR, der eine Zeile verliert, wird rot.
   - Im Betrieb: Der 15-Minuten-Lauf meldet das Ergebnis an healthchecks.io (Check "siegel"). Kiron bekommt eine E-Mail.
2. Stille Fehler. Die Bot-Schritte laufen mit continue-on-error, damit ein Fehler die anderen Bots nie aufhält. Der Lauf
   bleibt dabei grün, und das Lebenszeichen auch. Die Wache zählt je Schritt, wie oft er in Folge gescheitert ist
   (journal/wache.json, für den 5-Minuten-Lauf journal/pine-wache.json). Ab ALARM_AB Läufen in Folge meldet der
   15-Minuten-Lauf das an healthchecks.io (Check "bot-schritte"). Ein einzelner Aussetzer der Börsen-Schnittstelle
   löst nichts aus. Die Dateien ändern sich nur, wenn sich die Zählung ändert.
   Seit dem 17.12.2026 zählt die Wache zusätzlich je Schritt die Fehler in 24 Stunden (Schlüssel "tag"). Ab
   TAG_ALARM_AB Fehlern meldet sie auch dann, wenn der Schritt nie ALARM_AB Läufe in Folge scheitert. Anlass: Der
   Gold-Zonen-Schritt scheiterte seit dem 14.12.2026 bis zu 90-mal am Tag an der Anmeldung, aber immer nur jeden dritten
   Lauf, und niemand bekam eine Meldung.

3. Abgleich Konto gegen Buch (seit 22.12.2026). suche/abgleich.py vergleicht jede Stunde, was auf den Demokonten liegt,
   mit dem Buch der Bots. Die Wache meldet das Ergebnis als eigenen Check "abgleich", auch wenn seit ABGLEICH_ALT keine
   Lesung mehr gelang.

Die Wache ändert keinen Bot, keine Regel und kein Siegel. Sie nutzt nur die Standardbibliothek, damit ein Fehler in
einem Bot-Modul sie nicht mitreißt. Jeder eigene Fehler wird ausgegeben und nie weitergereicht.

    python -m suche.wache                    # Siegel prüfen und anzeigen
    python -m suche.wache --lauf demo-bots   # im 15-Minuten-Lauf: Siegel und Schritte, Zählung speichern, melden
    python -m suche.wache --lauf pine5m      # im 5-Minuten-Lauf: nur die Schritte zählen (gemeldet wird im 15-Minuten-Lauf)

Umgebung im Workflow: STEPS_JSON (toJSON(steps)), HC_PING_KEY (Secret, wird nie ausgegeben), DRY_RUN.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOKOLL = "journal/strategie-suche-protokoll.md"
# Ausnahmen mit Grund. gold/backtest/VORAB.yaml sind die Regeln des Gold-Backtests aus dem privaten Repo, ihr Siegel
# steht dort in journal/gold-backtest-protokoll.md. Der Schlüssel "VORAB sha256 " gehört in diesem Repo suche/VORAB.yaml.
AUSNAHMEN = {"gold/backtest/VORAB.yaml": "Siegel im privaten Repo (journal/gold-backtest-protokoll.md)"}
ALARM_AB = 3                               # so viele Läufe in Folge muss ein Schritt scheitern
TAG_ALARM_AB = 6                           # oder so viele Fehler in einem Fenster von TAG_FENSTER
TAG_FENSTER = timedelta(hours=24)
STAMP = "%Y-%m-%dT%H:%MZ"
ZUSTAND = {"demo-bots": "journal/wache.json", "pine5m": "journal/pine-wache.json"}
CHECK_SIEGEL = "siegel"
CHECK_SCHRITTE = "bot-schritte"
CHECK_ABGLEICH = "abgleich"
ABGLEICH = "journal/abgleich/state.json"   # schreibt suche/abgleich.py jede Stunde
ABGLEICH_ALT = timedelta(hours=3)          # so lange darf die letzte Lesung her sein


# ---------- Siegel ----------

def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def letzter_wert(zeilen: list[str], key: str) -> str | None:
    """Wie suche/runde1.py last_value: der Wert hinter `key` in der letzten Zeile, die ihn enthält."""
    for zeile in reversed(zeilen):
        if key in zeile:
            teile = zeile.split(key, 1)[1].split()
            return teile[0].rstrip(".,;") if teile else ""
    return None


def vorab_dateien(root: Path = ROOT) -> list[Path]:
    alle = [*(root / "suche").glob("VORAB*.yaml"), *(root / "gold").rglob("VORAB*.yaml")]
    return sorted(p for p in alle if p.relative_to(root).as_posix() not in AUSNAHMEN)


def siegel_pruefen(root: Path = ROOT) -> list[dict]:
    """Alle Regeldateien gegen das Protokoll. Rückgabe: je Problem {"datei", "problem", "text"}; leer heißt alles gut."""
    prot = root / PROTOKOLL
    if not prot.exists():
        return [{"datei": PROTOKOLL, "problem": "fehlt", "text": f"{PROTOKOLL} fehlt, kein Siegel prüfbar"}]
    zeilen = prot.read_text(encoding="utf-8").splitlines()
    out = []
    for p in vorab_dateien(root):
        rel = p.relative_to(root).as_posix()
        soll = sha256_text(p.read_text(encoding="utf-8"))
        ist = letzter_wert(zeilen, f"{p.stem} sha256 ")
        if ist is None:
            out.append({"datei": rel, "problem": "fehlt",
                        "text": f"{rel}: keine Siegel-Zeile \"{p.stem} sha256 …\" im Protokoll"})
        elif ist != soll:
            out.append({"datei": rel, "problem": "passt nicht",
                        "text": f"{rel}: die letzte Siegel-Zeile passt nicht zur Datei (Datei oder Zeile geändert)"})
    return out


# ---------- Schritte ----------

def gescheitert(steps) -> list[str]:
    """IDs der Schritte mit outcome "failure" (das Ergebnis vor continue-on-error)."""
    if not isinstance(steps, dict):
        return []
    return sorted(k for k, v in steps.items() if isinstance(v, dict) and v.get("outcome") == "failure")


def zaehlen(alt, fehler: list[str], stamp: str) -> dict:
    """Neue Zählung je Schritt: Läufe in Folge gescheitert (höchstens ALARM_AB, damit die Datei danach still bleibt) und
    seit wann. Ein Schritt, der diesmal nicht gescheitert ist, fällt heraus."""
    alt = alt if isinstance(alt, dict) else {}
    neu = {}
    for sid in fehler:
        a = alt.get(sid) if isinstance(alt.get(sid), dict) else {}
        try:
            bisher = int(a.get("in_folge") or 0)
        except (TypeError, ValueError):
            bisher = 0
        neu[sid] = {"in_folge": min(bisher + 1, ALARM_AB), "seit": a.get("seit") or stamp}
    return neu


def _zeit(stamp) -> datetime | None:
    try:
        return datetime.strptime(str(stamp), STAMP).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def tag_zaehlen(alt_tag, alt_schritte, fehler: list[str], stamp: str) -> dict:
    """Fehler je Schritt in einem Fenster von 24 Stunden ab seinem ersten Fehler (höchstens TAG_ALARM_AB, damit die
    Datei danach still bleibt). Ein abgelaufenes Fenster fällt heraus, der nächste Fehler beginnt ein neues. Ein Fehler
    zählt nicht, solange der Schritt schon ALARM_AB Läufe in Folge gescheitert ist, denn dann steht der Alarm ohnehin."""
    alt_tag = alt_tag if isinstance(alt_tag, dict) else {}
    alt_schritte = alt_schritte if isinstance(alt_schritte, dict) else {}
    jetzt = _zeit(stamp)
    neu = {}
    for sid, v in alt_tag.items():
        if not isinstance(v, dict):
            continue
        seit = _zeit(v.get("seit"))
        if jetzt is not None and seit is not None and jetzt - seit >= TAG_FENSTER:
            continue
        try:
            n = int(v.get("fehler") or 0)
        except (TypeError, ValueError):
            continue
        neu[sid] = {"seit": v.get("seit"), "fehler": min(n, TAG_ALARM_AB)}
    for sid in fehler:
        a = alt_schritte.get(sid)
        try:
            in_folge = int(a.get("in_folge") or 0) if isinstance(a, dict) else 0
        except (TypeError, ValueError):
            in_folge = 0
        if in_folge >= ALARM_AB:
            continue
        if sid in neu:
            neu[sid]["fehler"] = min(neu[sid]["fehler"] + 1, TAG_ALARM_AB)
        else:
            neu[sid] = {"seit": stamp, "fehler": 1}
    return neu


def tag_alarm(tag) -> list[str]:
    if not isinstance(tag, dict):
        return []
    out = []
    for k, v in tag.items():
        try:
            if isinstance(v, dict) and int(v.get("fehler") or 0) >= TAG_ALARM_AB:
                out.append(k)
        except (TypeError, ValueError):
            pass
    return sorted(out)


def alle_alarme(zustand: dict) -> list[str]:
    """Schritte mit ALARM_AB Läufen in Folge oder TAG_ALARM_AB Fehlern im 24-Std.-Fenster."""
    return sorted(set(alarm(zustand.get("schritte"))) | set(tag_alarm(zustand.get("tag"))))


def alarm(schritte) -> list[str]:
    if not isinstance(schritte, dict):
        return []
    return sorted(k for k, v in schritte.items() if isinstance(v, dict) and int(v.get("in_folge") or 0) >= ALARM_AB)


def lesen(pfad: Path) -> dict:
    try:
        d = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def zustand_neu(lauf: str, alt: dict, steps, siegel: list[dict] | None, stamp: str) -> dict:
    """Der neue Inhalt der Zustandsdatei. Ohne Uhrzeit des Laufs, damit ein ruhiger Lauf nichts ändert."""
    fehler = gescheitert(steps)
    neu = {"format": 1, "lauf": lauf, "schritte": zaehlen(alt.get("schritte"), fehler, stamp)}
    tag = tag_zaehlen(alt.get("tag"), alt.get("schritte"), fehler, stamp)
    if tag:
        neu["tag"] = tag
    if siegel is not None:
        neu["siegel"] = [s["text"] for s in siegel]
    return neu


# ---------- Abgleich Konto gegen Buch ----------

def abgleich_texte(zustand: dict, stamp: str) -> list[str] | None:
    """Was der stündliche Abgleich zu melden hat, leer heißt alles gut. None vor der ersten Lesung (dann keine Meldung)."""
    if not zustand:
        return None
    out = [str(t) for t in zustand.get("alarm") or []]
    jetzt = _zeit(stamp)
    try:
        alt = jetzt is not None and jetzt - datetime.fromisoformat(str(zustand.get("stand"))) > ABGLEICH_ALT
    except (TypeError, ValueError):
        alt = True
    if alt:
        out.append(f"Seit {zustand.get('stand')} ist kein Abgleich der Konten mehr gelungen")
    return out


# ---------- Melden ----------

def ping(slug: str, ok: bool, key: str | None, text: str = "", senden=None) -> bool:
    """Meldung an healthchecks.io. Ohne Schlüssel passiert nichts. Der Schlüssel wird nie ausgegeben."""
    if not key:
        print(f"Kein HC_PING_KEY: keine Meldung für {slug}")
        return False
    url = f"https://hc-ping.com/{key}/{slug}{'' if ok else '/fail'}?create=1"
    try:
        if senden is not None:
            senden(url, text)
        else:
            req = urllib.request.Request(url, data=text.encode("utf-8")[:9000], method="POST")
            with urllib.request.urlopen(req, timeout=10) as antwort:
                antwort.read()
    except Exception as e:                          # noqa: BLE001 - die Meldung darf den Lauf nie stören
        print(f"Meldung {slug} nicht gesendet ({type(e).__name__})")
        return False
    print(f"Meldung {slug} gesendet ({'gut' if ok else 'ALARM'})")
    return True


def lauf(name: str, root: Path = ROOT, steps=None, key: str | None = None, trocken: bool = False,
         stamp: str | None = None, senden=None) -> dict:
    """Ein Durchgang der Wache für den Lauf `name`. Rückgabe: was geprüft, gespeichert und gemeldet wurde."""
    stamp = stamp or datetime.now(timezone.utc).strftime(STAMP)
    pfad = root / ZUSTAND[name]
    alt = lesen(pfad)
    siegel = siegel_pruefen(root) if name == "demo-bots" else None
    neu = zustand_neu(name, alt, steps, siegel, stamp)
    geaendert = neu != alt
    if geaendert and not trocken:
        pfad.write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    out = {"lauf": name, "gescheitert": gescheitert(steps), "zustand": neu, "gespeichert": geaendert and not trocken,
           "siegel": siegel, "alarm": alle_alarme(neu)}
    if name != "demo-bots":
        return out
    # Der 15-Minuten-Lauf meldet auch für den 5-Minuten-Lauf, so gibt es je Check nur einen Absender.
    pine = alle_alarme(lesen(root / ZUSTAND["pine5m"]))
    out["alarm"] = out["alarm"] + [f"pine5m/{s}" for s in pine]
    abgleich = out["abgleich"] = abgleich_texte(lesen(root / ABGLEICH), stamp)
    if trocken:
        return out
    ping(CHECK_SIEGEL, not siegel, key,
         "alle Siegel stimmen" if not siegel else "\n".join(s["text"] for s in siegel), senden)
    ping(CHECK_SCHRITTE, not out["alarm"], key,
         "kein Schritt scheitert wiederholt" if not out["alarm"]
         else (f"{ALARM_AB} Läufe in Folge oder {TAG_ALARM_AB}-mal in 24 Stunden gescheitert: "
               + ", ".join(out["alarm"])), senden)
    if abgleich is not None:
        ping(CHECK_ABGLEICH, not abgleich, key, "Konten und Bücher stimmen überein" if not abgleich
             else "\n".join(abgleich), senden)
    return out


def main(argv: list[str]) -> int:
    try:
        if "--lauf" not in argv:
            probleme = siegel_pruefen()
            print(f"{len(vorab_dateien())} Regeldateien geprüft, {len(probleme)} Probleme")
            for p in probleme:
                print("  " + p["text"])
            return 0
        name = argv[argv.index("--lauf") + 1]
        if name not in ZUSTAND:
            print(f"Unbekannter Lauf {name!r}, bekannt: {sorted(ZUSTAND)}")
            return 0
        try:
            steps = json.loads(os.environ.get("STEPS_JSON") or "{}")
        except ValueError:
            steps = {}
        out = lauf(name, steps=steps, key=os.environ.get("HC_PING_KEY"),
                   trocken=os.environ.get("DRY_RUN") == "true")
        print(json.dumps(out, ensure_ascii=False, indent=1))
    except Exception as e:                          # noqa: BLE001 - die Wache hält nie einen Lauf auf
        print(f"Wache: eigener Fehler ({type(e).__name__}: {e})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
