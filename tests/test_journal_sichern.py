"""Der Schritt "Journal sichern" aller drei Läufe in einem leeren Übungs-Git: Das Buch eines Laufs darf nie verloren gehen, sonst kaufen
Bots im nächsten Lauf dasselbe noch einmal. Nichts geht nach außen."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
LAEUFE = {"demo-bots.yml": "journal/bot-a/trades.jsonl", "gold-bot.yml": "journal/gold-state.json", "pine5m.yml": "journal/pine-a/trades.jsonl"}
KEIN_NUTZER = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}


def _job(datei):
    return yaml.safe_load((ROOT / ".github/workflows" / datei).read_text(encoding="utf-8"))["jobs"]["run"]


def _schritt(datei):
    return next(s for s in _job(datei)["steps"] if s.get("name") == "Journal sichern")


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True, env={**os.environ, **KEIN_NUTZER}).stdout


@pytest.mark.parametrize("datei", LAEUFE)
@pytest.mark.parametrize("fall", ["ruhig", "anderer Lauf zwischen Pull und Push", "PR ändert dieselbe Zeile", "GitHub lehnt einmal ab"])
def test_das_buch_des_laufs_kommt_immer_an(tmp_path, datei, fall):
    fern, a, b, buch, echt = tmp_path / "fern.git", tmp_path / "lauf", tmp_path / "anderer", LAEUFE[datei], shutil.which("git")
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(fern))
    _git(tmp_path, "clone", "-q", str(fern), str(b))
    _git(b, "checkout", "-q", "-B", "main")
    _git(b, "config", "user.name", "x"), _git(b, "config", "user.email", "x@example.org")
    (b / buch).parent.mkdir(parents=True, exist_ok=True)
    (b / buch).write_text('{"n": 1, "kurs": 1}\n', encoding="utf-8")
    (b / "journal/fremd.jsonl").write_text("1\n", encoding="utf-8")
    _git(b, "add", "-A"), _git(b, "commit", "-qm", "Start"), _git(b, "push", "-q", "origin", "main")
    _git(tmp_path, "clone", "-q", str(fern), str(a))
    with open(a / buch, "a", encoding="utf-8") as fh:
        fh.write('{"n": 2, "neu": "offene Position"}\n')
    if fall == "PR ändert dieselbe Zeile":
        (b / buch).write_text('{"n": 1, "berichtigt": 1}\n', encoding="utf-8")
        _git(b, "commit", "-qam", "PR"), _git(b, "push", "-q", "origin", "main")
    einmal = {"anderer Lauf zwischen Pull und Push": f"(cd {b} && echo 2 >> journal/fremd.jsonl && {echt} commit -qam x && {echt} push -q origin main)",
              "GitHub lehnt einmal ab": "exit 1"}.get(fall)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    stoerung = f'if [ "$1" = push ] && [ ! -e {tmp_path}/schon ]; then touch {tmp_path}/schon; {einmal}; fi\n' if einmal else ""
    for name, text in (("git", f'#!/bin/bash\n{stoerung}exec {echt} "$@"\n'), ("sleep", "#!/bin/bash\n")):
        (bin_ / name).write_text(text, encoding="utf-8")
        (bin_ / name).chmod(0o755)
    r = subprocess.run(["bash", "-e", "-c", _schritt(datei)["run"]], cwd=a, capture_output=True, text=True,
                       env={**os.environ, **KEIN_NUTZER, "GITHUB_REF_NAME": "main", "PATH": f"{bin_}:{os.environ['PATH']}"})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "offene Position" in _git(tmp_path, f"--git-dir={fern}", "show", f"main:{buch}")
    assert ("::warning::" in r.stdout) == (fall == "PR ändert dieselbe Zeile")


def test_gesichert_wird_auch_nach_einem_fehler_oder_abbruch_und_die_zeit_reicht():
    assert all("always()" in _schritt(d)["if"] for d in LAEUFE)
    assert _job("demo-bots.yml")["timeout-minutes"] >= 12              # Tests 377 s, Störung 170 s, Push 50 s
