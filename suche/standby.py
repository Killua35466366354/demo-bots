"""Standby für Demo-Bots (Kirons Wort vom 03.12.2026, Regel suche/VORAB_standby.yaml, Liste suche/standby.yaml).

Ein Bot im Standby öffnet nichts Neues und legt keine neuen Orders. Eine offene Position führt er nach seinen Regeln zu
Ende, sein Konto behält er. Zurück kommt er nur per PR, der ihn aus suche/standby.yaml nimmt (Kirons Karte, oder nach den
Bedingungen der Regeldatei für ein Signal der Weltvorhersage). Kein Programm nimmt einen Bot von selbst aus dem Standby.

Den Standby kennen die Bots in suche/r6_bots.py (Vortag, London, Noise), suche/krypto4h_bot.py,
suche/krypto_bollinger_bot.py, suche/scalper_bot.py, suche/nachlegen_bot.py und die sieben Kopierer in suche/buendel_bot.py. Ein Eintrag für einen anderen Bot hätte keine Wirkung, darum prüft tests/test_standby.py jeden Eintrag.

Ist die Liste nicht lesbar, gilt jeder Bot, der fragt, als im Standby: lieber nichts Neues als ein Trade gegen Kirons Wort.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATEI = ROOT / "suche" / "standby.yaml"


def liste(datei: Path = DATEI) -> dict[str, dict]:
    """Alle Einträge {bot_id: {"seit", "grund", "zahlen"}}. Wirft, wenn die Datei fehlt oder kaputt ist."""
    daten = yaml.safe_load(datei.read_text(encoding="utf-8")) or {}
    sb = daten.get("standby") or {}
    if not isinstance(sb, dict):
        raise ValueError("Abschnitt standby ist keine Zuordnung")
    return {str(k): dict(v or {}) for k, v in sb.items()}


def grund(bot_id: str, datei: Path = DATEI) -> str | None:
    """Text für Log und Cockpit, wenn der Bot im Standby steht, sonst None."""
    try:
        sb = liste(datei)
    except Exception as err:            # noqa: BLE001 - kaputte Liste: nichts Neues (VORAB_standby.yaml)
        return f"Standby, weil suche/standby.yaml nicht lesbar ist ({type(err).__name__})"
    e = sb.get(bot_id)
    if e is None:
        return None
    return f"Standby seit {e.get('seit')} ({e.get('grund') or 'ohne Grund'})"
