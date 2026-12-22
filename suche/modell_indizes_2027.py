"""Zahlen für 2027 für den Demo-Bot modell-indizes (suche/modell_indizes_bot.py). Regel: suche/VORAB_modell_indizes_2027.yaml.

    python -m suche.modell_indizes_2027 gewichte <Arbeit>                     schreibt suche/modell_indizes_gewichte_2027.json
    python -m suche.modell_indizes_2027 pruefen <Arbeit> <Ausgabe.json> [SYM ...]   Bot gegen Test mit der neuen Datei
    python -m suche.modell_indizes_2027 empfindlichkeit <Arbeit> <Ausgabe.json>     ein Tag ältere Werte
    python -m suche.modell_indizes_2027 --festlegen                           Prüfsumme der Regeldatei ins Protokoll

<Arbeit> ist derselbe Ordner wie in suche/modell_indizes_gegenprobe.py (Kurse des Tests bis 30.10.2026). Gerechnet wird
nur mit den Funktionen von dort, hier kommt keine neue Rechnung dazu. Kirons Wahl vom 22.12.2026 10:28 UTC: "Ja, mit
Kursen bis Oktober". Die Zahlen für 2024, 2025 und 2026 müssen Zeichen für Zeichen die der alten Datei sein, sonst bricht
das Programm ab. Die alte Regeldatei und die alten Zahlen bleiben als Beleg unverändert im Repo.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

from suche import modell_indizes_bot as mb
from suche import modell_indizes_gegenprobe as gp

SUCHE = pathlib.Path(__file__).resolve().parent
ALT = gp.ALT
ALT_SHA = "b69c7dbf82a74450ac6ea4b77811554ead2f8626e86eaafec4e0f70247ce120b"
NEU = SUCHE / "modell_indizes_gewichte_2027.json"
VORAB = SUCHE / "VORAB_modell_indizes_2027.yaml"
KEY = "VORAB_modell_indizes_2027 sha256 "
JAHRE = [2024, 2025, 2026, 2027]


def alte_zahlen() -> dict:
    roh = ALT.read_bytes()
    if hashlib.sha256(roh).hexdigest() != ALT_SHA:
        raise SystemExit("Die alte Gewichtsdatei passt nicht mehr zu ihrer Prüfsumme")
    return json.loads(roh)


def gleich_wie_alt(neu: dict, alt: dict) -> None:
    """2024, 2025 und 2026 Zeichen für Zeichen gleich, dieselben Märkte und Merkmale, 2027 aus allen Jahren davor."""
    for feld in ("fassung", "maerkte", "merkmale"):
        if json.dumps(neu[feld]) != json.dumps(alt[feld]):
            raise SystemExit(f"{feld} weicht von der alten Datei ab")
    for j in ("2024", "2025", "2026"):
        if json.dumps(neu["jahre"][j]) != json.dumps(alt["jahre"][j]):
            raise SystemExit(f"{j} weicht von der alten Datei ab")
    if sorted(neu["jahre"]) != [str(j) for j in JAHRE] or neu["jahre"]["2027"]["lernjahre"] != list(range(2015, 2027)):
        raise SystemExit("2027 lernt nicht aus 2015 bis 2026")


def main(argv: list[str]) -> int:
    if argv[:1] == ["--festlegen"]:
        from suche.runde1 import journal_add, sha256_text
        summe = sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(f"{KEY}{summe}")
        print(KEY + summe)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    if modus == "gewichte":
        neu = gp.gewichte_bauen(arbeit, JAHRE)
        neu["quelle"] = neu["quelle"].replace("modell_indizes_gegenprobe", "modell_indizes_2027")
        gleich_wie_alt(neu, alte_zahlen())
        NEU.write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(hashlib.sha256(NEU.read_bytes()).hexdigest(), neu["jahre"]["2027"]["lernzeilen"])
        return 0
    cfg, gew = mb.lade_cfg(pruefen=True), json.loads(NEU.read_text(encoding="utf-8"))
    if cfg is None or len(argv) < 3:
        raise SystemExit("Regeldateien passen nicht oder die Ausgabe fehlt")
    von, bis = cfg["fenster"]["von"], cfg["fenster"]["bis"]
    if modus == "pruefen":
        out = {sym: gp.gegenprobe(sym, arbeit, cfg, gew, von, bis) for sym in argv[3:] or mb.gruppe(cfg)}
    elif modus == "empfindlichkeit":
        out = gp.empfindlichkeit(arbeit, cfg, gew, von, bis)
    else:
        raise SystemExit(__doc__)
    pathlib.Path(argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
