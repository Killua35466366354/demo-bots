"""Feste Pakete: Jeder Lauf installiert genau die geprüften Dateien (Kritik zum Echtgeld-Konto vom 22.12.2026).

Bis dahin standen in requirements.txt nur Mindestversionen. Der 5-Minuten-Lauf holte rund 288-mal am Tag die neueste Fassung
und führte sie in Schritten mit den Zugangsdaten von Capital.com aus. Am 22.12.2026 war eine davon erst Stunden alt."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
FEST = "pip install -r requirements.txt"


def eintraege(text: str) -> list[str]:
    """Jeder Eintrag von requirements.txt in einer Zeile, ohne Kommentare."""
    zeilen = [z for z in text.splitlines() if z.strip() and not z.strip().startswith("#")]
    return [" ".join(e.split()) for e in "\n".join(zeilen).replace("\\\n", " ").splitlines()]


def lose(text: str) -> list[str]:
    """Einträge ohne genaue Version oder ohne Prüfsumme."""
    return [e for e in eintraege(text) if not e.startswith("--only-binary")
            and not re.match(r"[A-Za-z0-9._-]+==[^\s;*]+( ; [^#]+?)?( --hash=sha256:[0-9a-f]{64})+$", e)]


def schritte(pfad: Path) -> list[dict]:
    d = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    return [s for j in d["jobs"].values() for s in j.get("steps", [])]


def test_jedes_paket_hat_eine_version_und_pruefsummen():
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert lose(text) == []
    # Nur fertige Pakete: Ein Quellpaket führt beim Installieren schon eigenen Code aus.
    assert "--only-binary :all:" in eintraege(text)


def test_lose_eintraege_fallen_auf():
    summe = "--hash=sha256:" + "a" * 64
    assert lose(f"--only-binary :all:\nabc==1.0 \\\n    {summe} \\\n    {summe}\n    # via x\n") == []
    assert lose(f"abc==1.0 ; sys_platform == 'win32' \\\n    {summe}\n") == []
    for schlecht in ("abc>=1.0", "abc", "abc==1.0", f"abc>=1.0 {summe}", f"abc==1.* {summe}",
                     "git+https://example.org/abc.git", "--index-url https://example.org/simple",
                     "--extra-index-url https://example.org/simple", "-r andere.txt"):
        assert lose(schlecht) == [schlecht]


def test_alles_aus_requirements_in_ist_fest_und_passt():
    fest = {canonicalize_name(m[1]): m[2] for e in eintraege((ROOT / "requirements.txt").read_text(encoding="utf-8"))
            if (m := re.match(r"([A-Za-z0-9._-]+)==([^\s;]+)", e))}
    gewollt = [Requirement(z.split("#")[0].strip()) for z in (ROOT / "requirements.in").read_text(encoding="utf-8").splitlines()
               if z.split("#")[0].strip()]
    assert len(gewollt) >= 6
    for r in gewollt:
        assert canonicalize_name(r.name) in fest, f"{r.name} fehlt in requirements.txt, dort neu schreiben"
        assert r.specifier.contains(fest[canonicalize_name(r.name)]), f"{r.name} passt nicht zu requirements.in"


@pytest.mark.parametrize("pfad", WORKFLOWS, ids=lambda p: p.name)
def test_kein_workflow_installiert_an_der_liste_vorbei(pfad):
    for s in schritte(pfad):
        for zeile in str(s.get("run", "")).splitlines():
            if re.search(r"\b(pip3?|uvx?|pipx|npm|npx)\b.*\b(install|add|run|download)\b|\bnpx\b|\buvx\b", zeile.split("#")[0]):
                assert zeile.strip() == FEST, f"{pfad.name}: {zeile.strip()}"


@pytest.mark.parametrize("pfad", WORKFLOWS, ids=lambda p: p.name)
def test_jede_action_haengt_an_einem_festen_commit(pfad):
    """@v4 ist nur ein Zeiger, den der Anbieter umhängen kann. Ein Commit bleibt, was er ist."""
    actions = [s["uses"] for s in schritte(pfad) if s.get("uses")]
    assert actions
    for a in actions:
        assert re.fullmatch(r"actions/[a-z-]+(/[a-z]+)?@[0-9a-f]{40}", a), f"{pfad.name}: {a}"


def test_die_adresse_des_echten_kontos_steht_nirgends():
    """Kein Programm und kein Workflow kennt die Adresse des echten Kontos von Capital.com. Der Client selbst wird in
    tests/test_gold_bot.py geprüft. Diese Datei läuft nur bei PRs, kein Bot-Schritt hängt an ihr."""
    dateien = [p for p in ROOT.rglob("*") if p.suffix in (".py", ".yml", ".yaml") and p.is_file()
               and not {".git", ".venv", "node_modules", "journal"} & set(p.relative_to(ROOT).parts)]
    treffer = [p.relative_to(ROOT).as_posix() for p in dateien
               if re.search(r"(?<!demo-)api-capital\.backend", p.read_text(encoding="utf-8", errors="replace"))]
    assert len(dateien) > 100 and treffer == []


def test_kein_bot_schritt_haengt_an_dieser_datei():
    for pfad in WORKFLOWS:
        assert "test_pakete" not in pfad.read_text(encoding="utf-8"), pfad.name
