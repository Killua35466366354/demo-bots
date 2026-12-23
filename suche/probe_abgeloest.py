"""Probe für tests.yml: Bleiben die Tests vor den Bot-Schritten auch im Betrieb grün, wenn die Prüfung nach 15/40 Trades
Bots ablöst?

Jeder Bot-Schritt lässt vor dem Lauf seine Tests laufen. Wird einer rot, handelt der Bot nicht. Am 01.12.2026 stand
Williams %R einen Tag still, weil sein Test noch verlangte, dass Noise USD/JPY sein Konto hält. Die Prüfung hatte Noise am
Abend vorher abgelöst. Beim Merge war der Test grün, denn da stand die alte Zuordnung noch in journal/konten.json.

Darum kopiert dieses Programm das Repo in einen Ordner außerhalb, löst dort alle Bots der Prüfung ab, ihre Konten stehen
dann frei, und lässt jede Testdatei aus den drei Bot-Workflows einzeln laufen. Das echte journal/konten.json ändert es nie.

Dazu stehen in der Umgebung erfundene Zugangsdaten, so wie im Bot-Schritt die echten. Im PR-Check fehlen sie sonst. Am
23.12.2026 um 00:01 UTC wurde ein Test von schluss_pruefen.py nur im Betrieb rot, weil dort Zugangsdaten da waren. Ins Netz
kommt kein Test, er landet an einer toten Adresse.

    python -m suche.probe_abgeloest
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ("demo-bots.yml", "pine5m.yml", "gold-bot.yml")
GRUND = "nach 15 Demo-Trades Gewinnfaktor 0.42, deutlich unter 0.6 (nur Probe)"


def abgeloest(kont: dict) -> dict:
    """journal/konten.json, nachdem die Prüfung jeden ihrer Bots ohne Nachfolger abgelöst hat."""
    neu = json.loads(json.dumps(kont))
    abl, frei = neu.setdefault("abgeloest", {}), neu.setdefault("frei", [])
    for bot, konto in (neu.get("zuordnung") or {}).items():
        abl[bot] = {"an": None, "seit": neu.get("stand_utc"), "grund": GRUND,
                    "messung": {"trades": 15, "pf": 0.42, "summe_r": -1.0}}
        if konto not in frei:
            frei.append(konto)
    neu["zuordnung"] = {}
    return neu


def testdateien(root: Path = ROOT) -> list[str]:
    """Alle Testdateien, die ein Bot-Workflow vor einem Schritt aufruft."""
    return sorted({t for w in WORKFLOWS if (root / ".github/workflows" / w).exists()
                   for t in re.findall(r"tests/test_\w+\.py", (root / ".github/workflows" / w).read_text(encoding="utf-8"))})


def umgebung(root: Path = ROOT) -> dict[str, str]:
    """Die Umgebung eines Bot-Schritts: jedes Secret der Bot-Workflows mit einem erfundenen Wert, dazu kein Weg ins Netz."""
    namen = {n for w in WORKFLOWS if (root / ".github/workflows" / w).exists()
             for n in re.findall(r"secrets\.([A-Z0-9_]+)", (root / ".github/workflows" / w).read_text(encoding="utf-8"))}
    tot = {n: "http://127.0.0.1:9" for n in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")}
    return {**os.environ, **tot, "NO_PROXY": "", "no_proxy": "", **{n: "erfunden" for n in namen}}


def probe(root: Path = ROOT) -> list[str]:
    """Die Testdateien, die im Betrieb nach dem Ablösen rot sind. Jede läuft in einem eigenen Prozess, wie im Workflow."""
    dateien = testdateien(root)
    if not dateien:
        raise RuntimeError("keine Testdateien in den Bot-Workflows gefunden")
    with tempfile.TemporaryDirectory() as tmp:
        kopie = Path(tmp) / "repo"
        shutil.copytree(root, kopie, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        pfad = kopie / "journal" / "konten.json"
        pfad.write_text(json.dumps(abgeloest(json.loads(pfad.read_text(encoding="utf-8"))), ensure_ascii=False, indent=1),
                        encoding="utf-8")

        env = umgebung(root)

        def lauf(datei: str) -> tuple[str, int, str]:
            p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", datei], cwd=kopie,
                               capture_output=True, text=True, env=env)
            return datei, p.returncode, p.stdout + p.stderr

        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            ergebnisse = list(pool.map(lauf, dateien))
    rot = [datei for datei, code, _ in ergebnisse if code]
    for datei, code, text in ergebnisse:
        if code:
            print(f"--- {datei} ist rot ---\n" + re.sub(r"\d{12,}", "***", text[-4000:]))   # das Log ist öffentlich
    print(f"{len(dateien) - len(rot)} von {len(dateien)} Testdateien grün, mit Zugangsdaten und abgelösten Bots")
    return rot


def main() -> int:
    rot = probe()
    if rot:
        print("Diese Tests hielten ihren Bot im Betrieb an: " + ", ".join(rot)
              + ". Ein Test darf nicht verlangen, dass ein Bot der Prüfung sein Konto hält oder dass Zugangsdaten fehlen "
              "(CLAUDE.md, Arbeiten im Repo).")
    return 1 if rot else 0


if __name__ == "__main__":
    raise SystemExit(main())
