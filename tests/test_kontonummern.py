"""Kontonummern der Demokonten stehen nur dort, wo ein Bot sie zum Handeln braucht (CLAUDE.md, Regel 10): als Konstante im
Code, in versiegelten Regeldateien und in journal/konten.json. Alle anderen Dateien nennen höchstens die letzten vier
Stellen (…1234). Fund der großen Prüfung vom 23.12.2026.

Läuft nur im PR, nie vor einem Bot. Die Meldungen nennen nur Datei und Feld, nie eine Nummer."""
import json
import subprocess
from pathlib import Path

from gold.bot import konten
from suche import mitnutzer

ROOT = Path(__file__).resolve().parents[1]
# Bis zum ersten Lauf nach der Umstellung steht in diesen Dateien noch die volle Nummer, und nur in diesen Feldern. Jeder
# Bot kürzt sie beim nächsten Schreiben selbst. Danach kann die Liste weg.
UMSTELLUNG = {f"journal/{b}/state.json" for b in ("buendel9", "gold-buendel", "v1-wachsend", "r6-bots", "r7-nasdaq-bot",
                                                  "us100-ruecksetzer", "us30-ruecksetzer", "us500-bot")}
FELDER = ("konto_id", "quelle_konto")


def _nummern() -> set[str]:
    k = konten.load()
    voll = mitnutzer.volle_nummern(k) | {str(b["konto"]) for b in mitnutzer.bots() if b["konto"]}
    return voll | {str(u["konto_id"]) for u in k.get("uebergaben") or [] if u.get("konto_id")}


def _ohne_felder(x):
    if isinstance(x, dict):
        return {k: _ohne_felder(v) for k, v in x.items() if k not in FELDER}
    return [_ohne_felder(v) for v in x] if isinstance(x, list) else x


def test_endungen_der_echten_konten_sind_verschieden():
    """Die Journale nennen nur die letzten vier Stellen. Das geht, solange sie eindeutig sind."""
    voll = _nummern()
    assert len(voll) >= 8 and all(len(v) > 8 for v in voll)
    assert len({v[-4:] for v in voll}) == len(voll), "zwei Konten haben dieselben letzten vier Stellen"


def test_keine_volle_kontonummer_in_journalen_tests_und_texten():
    voll, treffer = _nummern(), []
    dateien = subprocess.run(["git", "ls-files", "journal", "tests", "docs", "*.md", ".github"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split("\n")
    assert len(dateien) > 100
    for name in sorted(set(dateien) - {"", "journal/konten.json"}):
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if name in UMSTELLUNG:
            text = json.dumps(_ohne_felder(json.loads(text)))
        if any(v in text for v in voll):
            treffer.append(name)
    assert not treffer, f"volle Kontonummer in {', '.join(treffer)}, nur die letzten vier Stellen sind erlaubt"


def test_volle_nummer_nur_bei_genau_einem_treffer():
    k = {"zuordnung": {"a": "900000000001", "b": None}, "frei": ["900000000002"], "haupt": "900000000003"}
    alle = mitnutzer.volle_nummern(k)
    assert alle == {"900000000001", "900000000002", "900000000003"} and mitnutzer.volle_nummern(None) == set()
    assert mitnutzer.volle_nummer("…0002", alle) == "900000000002"
    assert mitnutzer.volle_nummer("900000000009", alle) == "900000000009"      # alte Dateien nennen die ganze Nummer
    for leer in (None, "", "…", "…2", "…9999", "…abcd"):
        assert mitnutzer.volle_nummer(leer, alle) == "", leer
    assert mitnutzer.volle_nummer("…0002", alle | {"700000000002"}) == ""
