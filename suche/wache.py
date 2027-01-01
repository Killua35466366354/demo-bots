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

4. Bots, die grün laufen und nicht handeln können (VK-40). Manche Bots fanden ihr Konto oder eine Datenquelle nicht und
   schrieben das nur in ihren Status in journal/<bot>.json. Der Lauf blieb grün: Der 4-Std.-Ausbruch DAX/FTSE/Nikkei
   handelte bis zum 20.11.2026 nie, der VIX-Sprung wartete vom 23.11. bis 05.12.2026 auf einen Wert, der immer zu spät
   kam. Steht so ein Grund zu lange da (STUMM), meldet es der Check "bot-stumm". Er ist getrennt von "bot-schritte", weil
   healthchecks.io nur beim Wechsel auf rot eine E-Mail schickt und ein stummer Bot sonst einen kaputten Schritt
   verdeckt. Was Kiron kennt und so lassen will, steht in STUMM_BEKANNT.
   Einige Bots haben keinen solchen Status (Scalper, Pine-Gold, Gold-Hand). Sie schreiben "kein Konto" nur in ihr
   journal/<bot>/log.jsonl. Darum zählt seit dem 23.12.2026 auch das letzte Ereignis dort (STUMM_EREIGNIS, VK-48).
   Beides erkennt nur Wortlaute, die jemand vorher kannte. Darum schaut die Wache auch nach, wann ein Bot zuletzt wirklich
   eine Kerze oder einen Tag geprüft hat (HERZ). Steht das in einem Markt vier Werktage still, meldet es derselbe Check.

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
import re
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
CHECK_STUMM = "bot-stumm"
ABGLEICH = "journal/abgleich/state.json"   # schreibt suche/abgleich.py jede Stunde
ABGLEICH_ALT = timedelta(hours=3)          # so lange darf die letzte Lesung her sein
# Gründe im Status eines Bots, aus denen er nicht handeln kann, und wie lange sie dastehen dürfen (gezählt ohne Samstag und
# Sonntag). Der erste Treffer zählt. "kein Ausbruch", "wartet auf das nächste Signal" oder eine Pause gehören nicht dazu.
STUMM = (
    # ein abgefangener Fehler, der Schritt bleibt grün (Rücksetzer, Noise, r6-bots): drei Läufe, wie bei den Schritten
    (re.compile(r"^Fehler: "), timedelta(minutes=45)),
    # Konto nicht gefunden, noch keins bekommen oder von einer fremden Position belegt: heilt nicht von selbst
    (re.compile(r"nichts gehandelt|wartet auf ein eigenes|, Bot wartet"), timedelta(hours=3)),
    # Gold-Zonen, aber nicht am Wochenende und nicht in der täglichen Handelspause
    (re.compile(r"^keine Order: (?!.*(?:Wochenende|nicht handelbar)).*(?:kein Plan|Plan älter|fremde Gold|nicht festgelegt"
                r"|vergeben)"), timedelta(hours=3)),
    # Öl nach einem Kriegsschock: Eine Meldung war da und es kam keine Order. Der Status steht nur bis zum nächsten Handelstag.
    (re.compile(r"Kriegsschock verpasst"), timedelta(hours=3)),
    # Eine Quelle darf einen Tag fehlen: Bei einem Einstieg am Tag steht der Status danach rund 24 Stunden.
    (re.compile(r"noch nicht veröffentlicht|nicht lesbar|verpasst, kein Lauf"), timedelta(hours=26)),
    # So endet jede Kerze am Wochenende und an Feiertagen, aber auch, wenn Kerzen fehlen oder ein Siegel nicht passt.
    (re.compile(r"verfallen: In der Frist kam kein Lauf"), timedelta(hours=72)),
    # Gold-Staffel mit genaueren Einstiegen: ohne neue Termine in gold/v2/termine.yaml steigt sie nie wieder ein
    (re.compile(r"US-Termine in gold/v2/termine\.yaml sind abgelaufen"), timedelta(hours=3)),
)
# Dasselbe für Bots ohne Status: Diese Ereignisse schreiben sie bei jedem Lauf als letzte Zeile in ihr log.jsonl, solange
# der Grund da ist. Ist die Zeile älter als EREIGNIS_ALT, ist er vorbei. "Fehler" fehlt hier, damit scheitert der Schritt.
STUMM_EREIGNIS = re.compile(r"^(kein Konto|anderes Konto aktiv|Regeln nicht versiegelt|zu wenig Kerzen|Karte nicht lesbar)")
EREIGNIS_FRIST = timedelta(hours=3)
EREIGNIS_ALT = timedelta(hours=1)
# Was bekannt ist und so bleiben soll, je Bot mit dem ganzen Grund. Sonst kommt jede Woche derselbe Alarm.
# modell-indizes: Cboe schreibt den VIX nach der Frist des Bots (suche/VORAB_modell_indizes_2027.yaml, 22.12.2026).
STUMM_BEKANNT = {"modell-indizes": re.compile(r"noch nicht veröffentlicht: (VIX|VXV)\w* vom [\d-]+(, (VIX|VXV)\w* vom [\d-]+)*"
                                              r"(, kein Einstieg)?$")}

# Bots, die in jeder Handelszeit mindestens einmal am Tag eine Kerze oder einen Tag prüfen und das in ihren Stand schreiben. Nicht dabei:
# Kopierer, Groß-Box, Gold-Zonen und gold-praezise, sie schreiben nur bei einem Signal. Endet ein Bot, kommt er hier heraus.
HERZ = ("gold-cb", "gold-ausbruch4h", "gold-ausbruch4h-vier", "welt-ausbruch4h", "krypto-ausbruch4h", "krypto-bollinger", "modell-indizes",
        "vix-sprung", "williams-us", "tokio-usdjpy", "scalp-de40", "scalp-us100", "pine-k5", "uebung-coinbase", "uebung-gold-hoch15",
        "uebung-gold-schub", "uebung-krypto-band4h", "uebung-krypto-us100", "oel-schock", "band-ausbruch2h", "us100-vorboerse")
HERZ_FRIST = timedelta(hours=96)           # ohne Samstag und Sonntag, so bleiben Ostern, Weihnachten und die goldene Woche in Tokio still
# Diese beiden schreiben bei offenem Trade nichts. Er darf sieben Tage (suche/VORAB_uebung_gold_hoch15.yaml) und fünf Handelstage liegen.
HERZ_LANG = {"uebung-gold-hoch15": timedelta(hours=168), "oel-schock": timedelta(hours=168)}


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


# ---------- Bots, die grün laufen und nicht handeln können ----------

def stumm_art(text: str) -> int | None:
    """Der Platz des ersten passenden Grundes in STUMM."""
    return next((i for i, (muster, _) in enumerate(STUMM) if muster.search(text)), None)


def letztes_ereignis(pfad: Path) -> tuple[str, datetime] | None:
    """Text und Zeit (UTC) der letzten lesbaren Zeile eines log.jsonl."""
    try:
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return None
    for zeile in reversed(zeilen):
        try:
            e = json.loads(zeile)
            zeit = datetime.fromisoformat(str(e["time"]))
            return str(e["event"]), zeit if zeit.tzinfo else zeit.replace(tzinfo=timezone.utc)
        except (ValueError, KeyError, TypeError):
            continue
    return None


def stumme_ereignisse(root: Path, stamp: str) -> dict[str, dict]:
    """Bot -> Grund aus der letzten Zeile seines log.jsonl, wenn er damit nicht handeln kann und die Zeile frisch ist."""
    jetzt, out = _zeit(stamp), {}
    for pfad in sorted((root / "journal").glob("*/log.jsonl")):
        letztes = letztes_ereignis(pfad)
        if jetzt and letztes and STUMM_EREIGNIS.search(letztes[0]) and jetzt - letztes[1] <= EREIGNIS_ALT:
            out[pfad.parent.name] = {"frist": EREIGNIS_FRIST / timedelta(hours=1), "grund": letztes[0][:500]}
    return out


def stumme(root: Path) -> dict[str, dict]:
    """Bot -> Grund aus seinem Status, wenn er damit nicht handeln kann, und die Frist dazu in Stunden. Die Frist wird am
    ganzen Status bestimmt und mitgespeichert, denn der Grund kann hinter der Stelle stehen, an der der Text gekürzt wird.
    Der Status steht in journal/<bot>.json oben oder unter "blick", bei Dateien für mehrere Bots (r6-bots.json) unter
    "bots"."""
    out = {}
    for pfad in sorted((root / "journal").glob("*.json")):
        d = lesen(pfad)
        teile = [(pfad.stem, d), (pfad.stem, d.get("blick"))]
        teile += [(str(b.get("bot") or pfad.stem), b) for b in d.get("bots") or [] if isinstance(b, dict)] \
            if isinstance(d.get("bots"), list) else []
        for bot, teil in teile:
            text = teil.get("status") if isinstance(teil, dict) else None
            bekannt = STUMM_BEKANNT.get(bot)
            art = stumm_art(text) if isinstance(text, str) else None
            if art is not None and not (bekannt and bekannt.search(text)):
                out[bot] = {"frist": STUMM[art][1] / timedelta(hours=1), "grund": re.sub(r"\d{6,}", "***", text)[:500]}
    return out


def zuletzt_geprueft(stand) -> dict[str, datetime]:
    """Markt (oder Startzeit) -> wann der Bot dort zuletzt eine Kerze oder einen Tag geprüft hat, ohne Märkte unter ""."""
    def zeit(x):
        try:
            z = datetime.fromisoformat(str(x)) + timedelta(days=len(str(x)) == 10)     # ein Tag ohne Uhrzeit zählt bis zu seinem Ende
            return z if z.tzinfo else z.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    if not isinstance(stand, dict):
        return {}
    teile = {k: v for f in ("maerkte", "stuecke") if isinstance(stand.get(f), dict) for k, v in stand[f].items() if isinstance(v, dict)}
    out = {}
    for k, v in (teile or {"": stand}).items():
        pruefung = v.get("letzte_pruefung") if isinstance(v.get("letzte_pruefung"), dict) else {}
        werte = [v.get(f) for f in ("letzte_grenze", "letzter_tag", "tag_erledigt", "last_bar", "letzte_kerze")]
        zeiten = [z for z in map(zeit, [*werte, pruefung.get("grenze"), pruefung.get("tag")]) if z]
        if zeiten:
            out[k] = max(zeiten)
    return out


def herzschlag(root: Path, stamp: str) -> dict[str, dict]:
    """Bot -> Grund, wenn er in einem Markt seit HERZ_FRIST nichts mehr geprüft hat. Im Standby zählt er nicht."""
    jetzt, out = _zeit(stamp), {}
    for bot in HERZ if jetzt else ():
        stand = lesen(root / "journal" / ("gold-state.json" if bot == "gold-cb" else f"{bot}/state.json"))
        still = [f"{k + ' ' if k else ''}seit {z:%Y-%m-%d %H:%M} UTC" for k, z in sorted(zuletzt_geprueft(stand).items())
                 if werktags(z, jetzt) >= HERZ_LANG.get(bot, HERZ_FRIST)]
        if still and not stand.get("standby"):
            out[bot] = {"frist": 0, "grund": "keine Kerze und kein Tag mehr geprüft, " + ", ".join(still)}
    return out


def stumm_zaehlen(alt, jetzt_da: dict[str, dict], stamp: str) -> dict[str, dict]:
    """Seit wann ein Bot ohne Pause einen Grund mit derselben Frist nennt. Es bleibt der erste Text stehen, damit ein neues
    Datum darin die Datei nicht bei jedem Lauf ändert. Ein Grund mit anderer Frist zählt neu."""
    out = {}
    for bot, neu in jetzt_da.items():
        a = alt.get(bot) if isinstance(alt, dict) else None
        gleich = isinstance(a, dict) and _zeit(a.get("seit")) and a.get("frist") == neu["frist"]
        out[bot] = a if gleich else {"seit": stamp, **neu}
    return out


def werktags(von: datetime, bis: datetime) -> timedelta:
    """Zeit zwischen zwei Zeitpunkten ohne Samstag und Sonntag (UTC)."""
    summe = timedelta()
    while von < bis:
        ende = min(bis, datetime(von.year, von.month, von.day, tzinfo=timezone.utc) + timedelta(days=1))
        if von.weekday() < 5:
            summe += ende - von
        von = ende
    return summe


def stumm_alarm(stumm, stamp: str) -> list[str]:
    jetzt, out = _zeit(stamp), []
    for bot, v in sorted((stumm or {}).items()):
        if jetzt and werktags(_zeit(v["seit"]), jetzt) >= timedelta(hours=v["frist"]):
            out.append(f"{bot} läuft, kann aber seit {v['seit']} nicht handeln: {v['grund']}")
    return out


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
    if name == "demo-bots":
        stumm = stumm_zaehlen(alt.get("stumm"), {**herzschlag(root, stamp), **stumme_ereignisse(root, stamp), **stumme(root)}, stamp)
        if stumm:
            neu["stumm"] = stumm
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
    stumm = out["stumm"] = stumm_alarm(neu.get("stumm"), stamp)
    abgleich = out["abgleich"] = abgleich_texte(lesen(root / ABGLEICH), stamp)
    if trocken:
        return out
    ping(CHECK_SIEGEL, not siegel, key,
         "alle Siegel stimmen" if not siegel else "\n".join(s["text"] for s in siegel), senden)
    ping(CHECK_STUMM, not stumm, key, "\n".join(stumm) or "jeder Bot kann handeln", senden)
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
