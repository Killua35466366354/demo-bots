"""Die Probe für tests.yml: Tests vor den Bot-Schritten, mit Zugangsdaten und nachdem die Prüfung ihre Bots abgelöst hat."""

import json
from pathlib import Path

from suche import probe_abgeloest as pa

ROOT = Path(__file__).resolve().parents[1]
KONT = {"zuordnung": {"a": "111111110001", "b": "111111110002"}, "frei": ["111111110003"], "stand_utc": "2026-12-22T17:16:35",
        "abgeloest": {"alt": {"an": None, "seit": "2026-11-30T10:16:27"}}}


def _repo(tmp_path, test: str) -> Path:
    root = tmp_path / "repo"
    for ordner in ("journal", "tests", ".github/workflows"):
        (root / ordner).mkdir(parents=True)
    (root / "journal/konten.json").write_text(json.dumps(KONT), encoding="utf-8")
    (root / "tests/test_a.py").write_text("import json\n\n\ndef test_a():\n    k = json.load(open('journal/konten.json'))\n"
                                          f"    assert {test}\n", encoding="utf-8")
    (root / ".github/workflows/demo-bots.yml").write_text("run: python -m pytest -q tests/test_a.py\n", encoding="utf-8")
    return root


def test_abloesen_macht_alle_konten_frei_und_laesst_das_original_stehen():
    vorher = json.dumps(KONT)
    neu = pa.abgeloest(KONT)
    assert neu["zuordnung"] == {} and set(neu["abgeloest"]) == {"alt", "a", "b"}
    assert neu["frei"] == ["111111110003", "111111110001", "111111110002"]
    assert json.dumps(KONT) == vorher
    assert pa.abgeloest({}) == {"abgeloest": {}, "frei": [], "zuordnung": {}}


def test_ein_test_wie_bei_williams_faellt_auf(tmp_path, capsys):
    """Der Fall vom 01.12.2026: Der Test verlangt, dass ein Bot der Prüfung sein Konto noch hält."""
    root = _repo(tmp_path, "k['zuordnung']['a'] == '111111110001'")
    assert pa.probe(root) == ["tests/test_a.py"]
    aus = capsys.readouterr().out
    assert "0 von 1 Testdateien grün" in aus and "111111110001" not in aus       # keine Kontonummer im öffentlichen Log
    assert json.loads((root / "journal/konten.json").read_text(encoding="utf-8")) == KONT


def test_ein_test_der_beide_faelle_kennt_bleibt_gruen(tmp_path):
    assert pa.probe(_repo(tmp_path, "k['zuordnung'].get('a') or '111111110001' in k['frei']")) == []


def test_ein_test_der_ohne_zugangsdaten_rechnet_faellt_auf(tmp_path, monkeypatch):
    """Der Fall vom 23.12.2026: Der Test war im PR-Check grün, weil dort keine Zugangsdaten in der Umgebung stehen."""
    monkeypatch.delenv("CAPITAL_API_KEY", raising=False)
    monkeypatch.setenv("NO_PROXY", "*")
    root = _repo(tmp_path, "'CAPITAL_API_KEY' not in __import__('os').environ")
    assert pa.probe(root) == []                                                  # dieser Workflow gibt kein Secret weiter
    wf = root / ".github/workflows/demo-bots.yml"
    wf.write_text(wf.read_text(encoding="utf-8") + "env: ${{ secrets.CAPITAL_API_KEY }}\n", encoding="utf-8")
    assert pa.probe(root) == ["tests/test_a.py"]
    env = pa.umgebung(root)
    assert env["CAPITAL_API_KEY"] == "erfunden" and env["NO_PROXY"] == "" and env["HTTPS_PROXY"] == "http://127.0.0.1:9"


def test_die_probe_kennt_alle_secrets_der_bot_schritte():
    env = pa.umgebung()
    assert all(env[n] == "erfunden" for n in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_API_PASSWORD",
                                              "TIINGO_TOKEN", "NTFY_TOKEN"))


def test_die_probe_kennt_die_bot_schritte_und_laeuft_bei_jedem_pr():
    dateien = pa.testdateien()
    assert {"tests/test_williams_bot.py", "tests/test_krypto4h_bot.py", "tests/test_zonen_bot.py",
            "tests/test_gold_bot.py"} <= set(dateien)
    assert all((ROOT / d).exists() for d in dateien)
    wf = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    assert "python -m suche.probe_abgeloest" in wf
