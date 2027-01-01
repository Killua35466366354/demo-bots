"""Sagt, ob das Programm für das Bot-Konto im privaten Repo portfolio-manager gleich laufen soll.

Das Programm dort kopiert Trades der Bots von hier auf ein eigenes Konto. Es liest dafür nur das Journal dieses Repos. Damit eine Kopie
nach ein, zwei Minuten kommt, stoßen es die drei Läufe hier an. Jeder Lauf dort kostet Minuten, von denen auch der Wächter für das
echte Depot lebt. Darum geht es nur um die Bots, die dort freigegeben sind (Variable ECHTKONTO_BOTS, Namen mit Komma), und nur wenn

- sich an einer ihrer offenen Positionen etwas geändert hat: neu, zu, zum Teil zu, anderer Stop oder anderes Ziel,
- oder mit --takt alle zwei Stunden, solange einer von ihnen etwas offen hat oder es in den letzten drei Stunden geschlossen hat,
- und mit --takt werktags einmal am Tag um 6 Uhr UTC, für Buchungen, Kontostand und Lebenszeichen.

Vom 23.11. bis 22.12.2026 wären das mit der Großen Box allein rund 210 Läufe gewesen, mit allen elf Bots rund 460.

    python -m suche.anstoss [--takt] --bots gold-grossbox,gold-cb >> "$GITHUB_OUTPUT"      schreibt weiter=ja oder weiter=nein

Dazu schreibt es takt=ja, wenn der Lauf im Zwei-Stunden-Takt oder um 6 Uhr dran ist, auch wenn sich zugleich eine Position geändert hat. Nur
dann meldet demo-bots.yml vor dem Anstoß einen Start an healthchecks.io. Kommt danach eine Stunde lang kein guter Lauf, geht eine E-Mail
hinaus. Bei jedem Anstoß wäre das falsch: Der nächste Start schöbe die Frist immer weiter hinaus.

Aufgerufen wird es vor "Journal sichern": Es vergleicht das Journal auf der Platte mit dem letzten Commit. Es liest nur, kein Bot
liest sein Ergebnis, und ein Fehler hier hält nichts auf. Ein Zustand, der sich nicht lesen lässt, stößt nichts an, zählt aber für den
Takt als offen.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Dieselben fünfzehn Bots wie echtgeld/quelle.py im Repo portfolio-manager: Zustand und Datei der geschlossenen Trades
BOTS = {"gold-cb": ("gold-state.json", "gold-trades.jsonl"), "r6-london-gbpusd": ("r6-bots/state.json", "r6-bots/trades.jsonl"),
        **{bot: (f"{bot}/state.json", f"{bot}/trades.jsonl") for bot in (
            "gold-staffel", "gold-zonen", "scalp-de40", "scalp-us100", "gold-grossbox", "gold-ausbruch4h", "welt-ausbruch4h",
            "modell-indizes", "vix-sprung", "nachlegen", "band-ausbruch2h", "williams-us", "tokio-usdjpy")}}
FELDER = ("size", "stop", "stop_level", "tp", "ziel", "ziel_broker", "ziel_level", "offen",
          "weg_seit")                   # steht nicht mehr in der Liste des Kontos, der Bot bucht den Schluss erst mit Beleg
TAKT = 2                                 # Stunden
NACHLAUF = timedelta(hours=3)            # so lange nach einem Schluss läuft der Takt noch weiter, falls die Kopie noch liegt
TAGESLAUF = 6                            # Stunde in UTC, eine aus dem Takt


def positionen(st) -> set[str]:
    """Jede Position in einem Zustand mit allem, was eine Kopie nachmacht, egal an welcher Stelle der Bot sie führt."""
    if isinstance(st, list):
        return {x for v in st for x in positionen(v)}
    if not isinstance(st, dict):
        return set()
    eigene = {json.dumps([st["dealId"], *(st.get(f) for f in FELDER)])} if st.get("dealId") else set()
    return eigene | {x for v in st.values() for x in positionen(v)}


def eigene(bot: str, text: str) -> set[str]:
    st = json.loads(text)
    if bot == "r6-london-gbpusd" and st:
        st = st["bots"].get(bot)                     # dort stehen noch andere Bots
    elif bot == "tokio-usdjpy" and st:               # dort stehen auch seine Stop-Orders, die noch kein Trade sind
        st = [m.get("trade") for m in st["maerkte"].values()]
    return positionen(st)


def geaendert(bot: str, repo: Path = ROOT) -> bool:
    pfad = repo / "journal" / BOTS[bot][0]
    if not pfad.exists():
        return False
    alt = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:journal/{BOTS[bot][0]}"], capture_output=True, text=True, timeout=60)
    return eigene(bot, alt.stdout if alt.returncode == 0 else "{}") != eigene(bot, pfad.read_text(encoding="utf-8"))


def offen(bot: str, jetzt: datetime, repo: Path = ROOT) -> bool:
    """Hat der Bot etwas offen, oder war vor kurzem noch etwas offen?"""
    zustand, trades = (repo / "journal" / x for x in BOTS[bot])
    if not zustand.exists():
        return False
    if eigene(bot, zustand.read_text(encoding="utf-8")):
        return True
    zeilen = trades.read_text(encoding="utf-8").splitlines()[-20:] if trades.exists() else []
    for t in (json.loads(z) for z in zeilen if z.strip()):
        if t.get("bot", bot) == bot and t.get("closed_utc"):
            zu = datetime.fromisoformat(str(t["closed_utc"]).replace("Z", "+00:00"))
            if jetzt - (zu if zu.tzinfo else zu.replace(tzinfo=timezone.utc)) < NACHLAUF:
                return True
    return False


def erster_lauf_der_stunde(jetzt: datetime) -> bool:
    """Der 15-Minuten-Lauf zur vollen Stunde, von Sonntag 21 Uhr bis Freitag 22 Uhr UTC. Vom 07.12. bis 23.12.2026 gab es in 308 von 310
    Stunden genau einen, der in der ersten Viertelstunde fertig war."""
    tag = jetzt.weekday()
    zu = tag == 5 or tag == 4 and jetzt.hour >= 22 or tag == 6 and jetzt.hour < 21
    return not zu and jetzt.minute < 15


def frage(was, bot: str, wenn_kaputt: bool, *mehr) -> bool:
    try:
        return was(bot, *mehr)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as err:
        print(f"{bot}: Zustand nicht lesbar ({type(err).__name__})", file=sys.stderr)
        return wenn_kaputt


def im_takt(bots: list[str], jetzt: datetime, repo: Path = ROOT) -> bool:
    """Ist der Zwei-Stunden-Takt oder der Tageslauf um 6 Uhr dran, egal ob sich gerade etwas geändert hat?"""
    if not bots or jetzt.hour % TAKT or not erster_lauf_der_stunde(jetzt):
        return False
    return jetzt.hour == TAGESLAUF and jetzt.weekday() < 5 or any(frage(offen, b, True, jetzt, repo) for b in bots)


def weiter(bots: list[str], takt: bool, jetzt: datetime, repo: Path = ROOT) -> bool:
    return any([frage(geaendert, b, False, repo) for b in bots]) or takt and im_takt(bots, jetzt, repo)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--takt", action="store_true")
    p.add_argument("--bots", default="")
    a = p.parse_args(argv)
    namen = [b.strip() for b in a.bots.split(",") if b.strip()]
    if fremd := [b for b in namen if b not in BOTS]:
        print(f"Unbekannt in ECHTKONTO_BOTS: {', '.join(fremd)}", file=sys.stderr)
    bots, jetzt = [b for b in namen if b in BOTS], datetime.now(timezone.utc)
    print(f"weiter={'ja' if weiter(bots, a.takt, jetzt) else 'nein'}")
    print(f"takt={'ja' if a.takt and im_takt(bots, jetzt) else 'nein'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
