"""Das Buch der Werkstatt: jede Idee, jede Rechnung, jede Anpassung, nur angehängt. So bleibt sichtbar, wie viel probiert wurde.

Es liegt im Projektordner (strategie-ki/buch.jsonl), nicht im Repo, damit eine neue Zeile keinen Pull Request braucht.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib

BUCH = pathlib.Path("/mnt/project-files/strategie-ki/buch.jsonl")
ARTEN = ("idee", "rueckblick", "verstaendnis", "anpassung", "eingefroren", "gezaehlt", "urteil", "demo", "aus")
KI_IDEEN_JE_MONAT = 3


def lies(buch: pathlib.Path = BUCH) -> list[dict]:
    return [json.loads(z) for z in buch.read_text(encoding="utf-8").splitlines() if z.strip()] if buch.exists() else []


def schreibe(art: str, name: str, buch: pathlib.Path = BUCH, jetzt: dt.datetime | None = None, **mehr) -> dict:
    """Hängt eine Zeile an. Eine KI-Idee über der Monatsgrenze oder ein doppelter Name wird abgelehnt."""
    if art not in ARTEN:
        raise ValueError(f"unbekannte Art {art}")
    jetzt = jetzt or dt.datetime.now(dt.timezone.utc)
    alt = lies(buch)
    if art == "idee":
        if any(z["art"] == "idee" and z["name"] == name for z in alt):
            raise ValueError(f"{name} steht schon im Buch. Eine Abwandlung bekommt einen neuen Namen oder ist eine Anpassung")
        monat = jetzt.strftime("%Y-%m")
        if mehr.get("von") != "Kiron" and sum(z["art"] == "idee" and z.get("von") != "Kiron" and z["utc"].startswith(monat) for z in alt) >= KI_IDEEN_JE_MONAT:
            raise ValueError(f"schon {KI_IDEEN_JE_MONAT} Ideen der KI im Monat {monat}")
    zeile = {"utc": jetzt.strftime("%Y-%m-%dT%H:%M:%SZ"), "art": art, "name": name, **mehr}
    buch.parent.mkdir(parents=True, exist_ok=True)
    with buch.open("a", encoding="utf-8") as f:
        f.write(json.dumps(zeile, ensure_ascii=False) + "\n")
    return zeile


def siegel(datei: pathlib.Path) -> str:
    return hashlib.sha256(pathlib.Path(datei).read_bytes()).hexdigest()


def anpassungen(name: str, zeilen: list[dict]) -> int:
    return sum(z["art"] == "anpassung" and z["name"] == name for z in zeilen)
