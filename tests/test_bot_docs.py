"""Die Beschreibungen der Bots stehen in docs/bots/. CLAUDE.md verlinkt jede Datei, und jeder Link führt zu einer Datei."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs" / "bots"


def _links():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    return set(re.findall(r"\]\((docs/bots/[^)]+\.md)\)", text))


def test_jeder_link_in_claude_md_fuehrt_zu_einer_datei():
    links = _links()
    assert links, "CLAUDE.md verlinkt keine Datei in docs/bots/"
    fehlend = sorted(l for l in links if not (ROOT / l).is_file())
    assert not fehlend, f"CLAUDE.md verlinkt Dateien, die es nicht gibt: {fehlend}"


def test_jede_datei_in_docs_bots_steht_in_claude_md():
    links = _links()
    dateien = {f"docs/bots/{p.name}" for p in DOCS.glob("*.md")}
    ohne_link = sorted(dateien - links)
    assert not ohne_link, f"Diese Dateien fehlen in der Tabelle 'Die Bots einzeln' in CLAUDE.md: {ohne_link}"


def test_jede_datei_beginnt_mit_einer_ueberschrift():
    for p in DOCS.glob("*.md"):
        erste = p.read_text(encoding="utf-8").splitlines()[0]
        assert erste.startswith("# "), f"{p.name} beginnt nicht mit '# '"
