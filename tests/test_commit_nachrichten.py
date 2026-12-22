"""Sperre für Modellnamen in neuen Commits (CLAUDE.md, Regel 12, Vorschlag VK-16 des Verbesserungs-Komitees).

Die Arbeitsumgebung hängt an Commits eine Mitautor-Zeile mit dem Namen des Modells an. Die Regel verbietet das. Richtig
ist "Co-Authored-By: Claude <noreply@anthropic.com>".

Geprüft werden nur Commits, die noch nicht auf main sind und nach AB entstanden. Die älteren auf main und auf offenen
Zweigen bleiben, wie sie sind. In GitHub Actions zählt nur der Lauf eines PRs. Ein Lauf auf main prüft nichts, damit
diese Sperre nie einen Bot oder den Wächter aufhält.
"""
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
AB = datetime(2026, 12, 23, tzinfo=timezone.utc)

# Ohne Liste der Modelle, denn auch Code nennt keine: ein Mitautor "Claude" mit Zusatz, eine Modell-Kennung
# (claude-<name>-<zahl>) oder "Claude <Name> <x.y>" im Text.
MUSTER = (re.compile(r"^co-authored-by:[ \t]*claude(?![ \t]*(?:code[ \t]*)?<).*$", re.I | re.M),
          re.compile(r"\bclaude-[a-z]+-\d{1,2}(?!\d)", re.I),
          re.compile(r"\bClaude [A-Z][a-z]+ \d{1,2}\.\d\b"))


def modellname(text: str) -> str | None:
    """Die erste Fundstelle eines Modellnamens in einer Commit-Nachricht, sonst None."""
    return next((m.group(0).strip() for p in MUSTER if (m := p.search(text))), None)


def _git(repo: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def neue_commits(repo: Path, env: dict) -> list[tuple[str, datetime, str]]:
    """Commits, die noch nicht auf main sind, als (Kennung, Zeit, Nachricht)."""
    if env.get("GITHUB_ACTIONS") == "true":
        if env.get("GITHUB_EVENT_NAME") != "pull_request":
            return []
        spanne = "HEAD^1..HEAD^2"                       # GitHub prüft den Merge aus main (^1) und dem PR (^2)
    else:
        spanne = "origin/main..HEAD"
    out = _git(repo, "log", "--format=%h%x00%cI%x00%B%x01", spanne)
    teile = [c.strip("\n").split("\x00") for c in (out or "").split("\x01") if c.strip("\n")]
    return [(k, datetime.fromisoformat(z), text) for k, z, text in teile]


def verstoesse(commits: list[tuple[str, datetime, str]]) -> list[str]:
    return [f"{k}: {fund}" for k, zeit, text in commits if zeit >= AB and (fund := modellname(text))]


def test_neue_commits_nennen_kein_modell():
    funde = verstoesse(neue_commits(ROOT, dict(os.environ)))
    assert not funde, (
        "Modellname in der Commit-Nachricht (CLAUDE.md, Regel 12):\n  " + "\n  ".join(funde) +
        '\nRichtig ist "Co-Authored-By: Claude <noreply@anthropic.com>". Noch nicht gepusht: Nachricht mit '
        "git commit --amend ändern. Schon gepusht: neuer Zweig von main mit demselben Inhalt, kein Force-Push.")


def test_modellname_wird_erkannt_und_erlaubtes_bleibt():
    for text in ("Titel\n\nCo-Authored-By: Claude Beispiel 1.2 <noreply@anthropic.com>",
                 "co-authored-by: claude beispiel <noreply@anthropic.com>",
                 "Läuft jetzt mit claude-beispiel-9", "Gerechnet mit Claude Beispiel 1.2 am Abend"):
        assert modellname(text), text
    for text in ("Titel\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/x_1",
                 "Co-Authored-By: Claude Code <noreply@anthropic.com>", "Co-Authored-By: Kiron <k@example.org>",
                 "Merge branch 'claude/project-thread-1a2b3c' into claude/verwalter-etappe-17978886271442",
                 "Claude prüft am 21.12. die Etappe 1", "Wächter: 2026-12-21T22:43Z"):
        assert modellname(text) is None, text


def _repo(tmp_path: Path):
    def git(*args, zeit="2027-01-05T10:00:00+00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": zeit, "GIT_COMMITTER_DATE": zeit, "GIT_CONFIG_GLOBAL": os.devnull}
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.org",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, env=env)
    git("init", "-q", "-b", "main")
    return git


SCHLECHT = "Neu\n\nCo-Authored-By: Claude Beispiel 1.2 <noreply@anthropic.com>"


def test_nur_neue_commits_ausserhalb_von_main_zaehlen(tmp_path):
    git = _repo(tmp_path)
    git("commit", "-q", "--allow-empty", "-m", SCHLECHT)                      # schon auf main
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    assert neue_commits(tmp_path, {}) == []
    git("checkout", "-q", "-b", "zweig")
    git("commit", "-q", "--allow-empty", "-m", SCHLECHT, zeit="2026-12-22T23:59:59+00:00")   # vor AB
    assert len(neue_commits(tmp_path, {})) == 1 and verstoesse(neue_commits(tmp_path, {})) == []
    git("commit", "-q", "--allow-empty", "-m", SCHLECHT)
    assert len(verstoesse(neue_commits(tmp_path, {}))) == 1
    # GitHub: Der PR-Lauf sieht den Merge aus main und Zweig, jeder andere Lauf prüft nichts
    git("checkout", "-q", "main")
    git("merge", "-q", "--no-ff", "-m", "Merge", "zweig")
    actions = {"GITHUB_ACTIONS": "true"}
    assert len(verstoesse(neue_commits(tmp_path, {**actions, "GITHUB_EVENT_NAME": "pull_request"}))) == 1
    for ereignis in ("schedule", "workflow_dispatch", "push"):
        assert neue_commits(tmp_path, {**actions, "GITHUB_EVENT_NAME": ereignis}) == []


def test_ohne_git_oder_ohne_main_wird_nichts_geprueft(tmp_path):
    assert neue_commits(tmp_path, {}) == []


def test_der_pr_lauf_holt_die_commits_des_prs():
    """Ohne fetch-depth 0 kennt der PR-Lauf nur einen Commit, und die Sperre sähe nichts."""
    d = yaml.safe_load((ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8"))
    holen = [s for j in d["jobs"].values() for s in j["steps"] if str(s.get("uses", "")).startswith("actions/checkout@")]
    assert holen and all((s.get("with") or {}).get("fetch-depth") == 0 for s in holen)
