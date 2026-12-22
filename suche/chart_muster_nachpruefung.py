"""Nachprüfung der acht Chart-Muster vom 21.12.2026 mit berichtigten Wendepunkten.

Regeln: suche/VORAB_chart_muster_nachpruefung.yaml, alles andere kommt aus der versiegelten suche/VORAB_chart_muster.yaml.

    python -m suche.chart_muster_nachpruefung probelauf <Arbeit> <Saat>   erfundener Markt ohne Vorteil
    python -m suche.chart_muster_nachpruefung --festlegen                 schreibt die Prüfsumme ins Protokoll
    python -m suche.chart_muster_nachpruefung rechnen <Arbeit>            die Rechnung (nur versiegelt, nur einmal)
"""
from __future__ import annotations

import pathlib
import sys

import yaml

from suche import chart_muster as cm
from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche import zeitebenen as ze
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_chart_muster_nachpruefung.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_chart_muster_nachpruefung"
KEY = "VORAB_chart_muster_nachpruefung sha256 "


def lade_vorab(pruefen: bool = True) -> dict:
    """Die Regeln der Muster-Runde, beschränkt auf die acht Muster und mit Holm über beide Blicke."""
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    neu = yaml.safe_load(text)["chart_muster_nachpruefung"]
    cfg = cm.lade_vorab(pruefen=True)
    return {**cfg, "varianten": {n: cfg["varianten"][n] for n in neu["varianten"]},
            "huerden": {**cfg["huerden"], "holm_anzahl": int(neu["holm_anzahl"])}}


def rechne(arbeit: pathlib.Path, cfg: dict, saat=None):
    f, alt = cfg["fenster"], cm.zickzack
    cm.zickzack = ze.zickzack
    try:
        return cm.rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat)
    finally:
        cm.zickzack = alt


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    if modus == "probelauf":
        cfg, saat = lade_vorab(pruefen=False), int(argv[2])
        erg, tr = rechne(arbeit, cfg, saat=saat)
        ziel, kopf = arbeit / f"probelauf_muster_nach_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
    elif modus == "rechnen":
        cfg = lade_vorab(pruefen=True)
        if pathlib.Path(str(ERGEBNIS) + ".json").exists():
            raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
        erg, tr = rechne(arbeit, cfg)
        ziel = ERGEBNIS
        kopf = {"modus": "Nachprüfung mit berichtigten Wendepunkten",
                "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": cfg["fenster"]}
    else:
        raise SystemExit(__doc__)
    gr.zusatz(tr, erg)
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    print("\n".join(ze.schreibe_zeile(n, e) for n, e in erg.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
