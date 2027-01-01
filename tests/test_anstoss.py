"""suche/anstoss.py: Wann das Programm für das Bot-Konto im privaten Repo laufen soll."""
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from suche import anstoss

MITTAG = datetime(2026, 12, 23, 12, 1, tzinfo=timezone.utc)
WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"
BOX = {"offen": [{"id": "a", "teile": [{"dealId": "g1", "size": 0.04, "stop": 3616.8, "ziel": 3536.3, "offen": True},
                                       {"dealId": "g2", "size": 0.08, "stop": 3616.9, "ziel": None, "offen": True}]}], "letzter_lauf": "1"}


@pytest.fixture
def repo(tmp_path):
    def git(*teile):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                        *teile], check=True, capture_output=True)
    git("init", "-q")
    pfad = tmp_path / "journal" / "gold-grossbox" / "state.json"
    pfad.parent.mkdir(parents=True)
    pfad.write_text(json.dumps(BOX), encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "Stand")
    return tmp_path


def setze(repo, bot, st):
    pfad = repo / "journal" / bot / "state.json"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(st), encoding="utf-8")


def box(**teil):
    st = json.loads(json.dumps(BOX))
    st["offen"][0]["teile"][0].update(teil)
    return st


@pytest.mark.parametrize("neu,erwartet", [
    (BOX, False), ({**BOX, "letzter_lauf": "2"}, False),            # nur die Zeit des Laufs ist neu
    (box(kurs=3570.0), False), (box(stop=3576.6), True), (box(offen=False), True), (box(ziel=3530.0), True), ({"offen": []}, True),
    (box(weg_seit="2026-12-23T11:46:00+00:00"), True)])             # beim Broker schon zu, im Buch noch offen
def test_nur_eine_aenderung_an_einer_position_zaehlt(repo, neu, erwartet):
    setze(repo, "gold-grossbox", neu)
    assert anstoss.weiter(["gold-grossbox"], False, MITTAG, repo) is erwartet
    assert not anstoss.weiter(["gold-cb"], False, MITTAG, repo) and not anstoss.weiter([], True, MITTAG, repo)      # nicht freigegeben


def test_erster_zustand(repo):
    setze(repo, "welt-ausbruch4h", {"maerkte": {"GRXEUR": {"trade": None}}})
    assert not anstoss.geaendert("welt-ausbruch4h", repo) and not anstoss.geaendert("vix-sprung", repo)
    setze(repo, "welt-ausbruch4h", {"maerkte": {"GRXEUR": {"trade": {"dealId": "w", "stop": 1.0}}}})
    assert anstoss.geaendert("welt-ausbruch4h", repo)


@pytest.mark.parametrize("bot,leer,voll", [
    ("nachlegen", {"kopien": {}}, {"kopien": {"q1": {"dealId": "n", "quelle_deal": "q1", "stop": 1.0}}}),
    ("band-ausbruch2h", {"maerkte": {"US100": {"trade": None}}}, {"maerkte": {"US100": {"trade": {"dealId": "b", "stop": 1.0}}}}),
    ("williams-us", {"maerkte": {"US500": {"trade": None}}}, {"maerkte": {"US500": {"trade": {"dealId": "w", "stop": 1.0}}}}),
    ("tokio-usdjpy", {"maerkte": {"USDJPY": {"trade": None, "orders": {"long": {"dealId": "o1"}, "short": {"dealId": "o2"}}}}},
     {"maerkte": {"USDJPY": {"trade": {"dealId": "t", "stop": 1.0}, "orders": {"short": {"dealId": "o2"}}}}})])
def test_die_bots_der_zweiten_runde(repo, bot, leer, voll):
    setze(repo, bot, leer)
    assert not anstoss.weiter([bot], False, MITTAG, repo)
    setze(repo, bot, voll)
    assert anstoss.weiter([bot], False, MITTAG, repo) and anstoss.offen(bot, MITTAG, repo)


def test_bei_london_zaehlen_die_anderen_bots_derselben_datei_nicht(repo):
    setze(repo, "r6-bots", {"bots": {"r6-noise": {"open": {"dealId": "n", "size": 1}}, "r6-london-gbpusd": {"open": None}}})
    assert not anstoss.geaendert("r6-london-gbpusd", repo) and not anstoss.offen("r6-london-gbpusd", MITTAG, repo)
    setze(repo, "r6-bots", {"bots": {"r6-london-gbpusd": {"open": {"dealId": "l", "size": 1}}}})
    assert anstoss.geaendert("r6-london-gbpusd", repo) and anstoss.offen("r6-london-gbpusd", MITTAG, repo)


@pytest.mark.parametrize("st,zu_vor_stunden,zeit,erwartet", [
    (BOX, None, "2026-12-23T14:01", True), (BOX, None, "2026-12-23T15:01", False), (BOX, None, "2026-12-23T14:16", False), (BOX, None, "2026-12-26T12:01", False),
    ({"offen": []}, None, "2026-12-23T14:01", False), ({"offen": []}, 2.9, "2026-12-23T14:01", True),
    ({"offen": []}, 3.1, "2026-12-23T14:01", False),
    ({"offen": []}, None, "2026-12-23T06:01", True), ({"offen": []}, None, "2026-12-26T06:01", False)])        # einmal am Tag, werktags
def test_im_takt_nur_solange_etwas_offen_ist(repo, st, zu_vor_stunden, zeit, erwartet):
    jetzt = datetime.fromisoformat(zeit).replace(tzinfo=timezone.utc)
    setze(repo, "gold-grossbox", st)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qam", "x"], check=False)
    if zu_vor_stunden:
        zu = (jetzt - timedelta(hours=zu_vor_stunden)).replace(tzinfo=None).isoformat()
        (repo / "journal/gold-grossbox/trades.jsonl").write_text(json.dumps({"dealId": "g0", "closed_utc": zu}) + "\n", encoding="utf-8")
    assert anstoss.weiter(["gold-grossbox"], True, jetzt, repo) is erwartet
    assert not anstoss.weiter(["gold-grossbox"], False, jetzt, repo)


def test_ein_kaputter_zustand_haelt_die_anderen_bots_nicht_auf(repo):
    (repo / "journal" / "gold-state.json").write_text('{"open_trade": {"si', encoding="utf-8")
    assert not anstoss.weiter(["gold-cb"], False, MITTAG, repo)                    # sonst stieße er jeden Lauf an
    assert anstoss.weiter(["gold-cb"], True, MITTAG, repo)                         # aber der Takt bleibt
    setze(repo, "gold-grossbox", {"offen": []})
    assert anstoss.weiter(["gold-cb", "gold-grossbox"], False, MITTAG, repo)


def test_die_variable_nennt_die_bots(monkeypatch, capsys):
    gefragt = []
    monkeypatch.setattr(anstoss, "weiter", lambda bots, takt, jetzt: gefragt.append((bots, takt)) or bool(bots))
    monkeypatch.setattr(anstoss, "im_takt", lambda bots, jetzt: True)
    assert anstoss.main(["--takt", "--bots", " gold-cb, gold-zonen ,pine-k5,"]) == 0 and anstoss.main(["--bots", ""]) == 0
    assert gefragt == [(["gold-cb", "gold-zonen"], True), ([], False)]
    aus = capsys.readouterr()
    assert aus.out == "weiter=ja\ntakt=ja\nweiter=nein\ntakt=nein\n" and "pine-k5" in aus.err       # ohne --takt nie takt=ja


@pytest.mark.parametrize("st,zeit,weiter,takt", [
    (BOX, "2026-12-23T14:01", True, True), ({"offen": []}, "2026-12-23T06:01", True, True),       # nur der Takt, nur der Tageslauf
    (box(stop=3576.6), "2026-12-23T14:01", True, True), (box(stop=3576.6), "2026-12-23T06:01", True, True),       # zugleich eine Änderung
    (box(stop=3576.6), "2026-12-23T14:16", True, False), (box(stop=3576.6), "2026-12-23T15:01", True, False),     # nur eine Änderung
    (BOX, "2026-12-23T14:16", False, False)])
def test_der_takt_wird_auch_gemeldet_wenn_sich_zugleich_etwas_aendert(repo, st, zeit, weiter, takt):
    jetzt = datetime.fromisoformat(zeit).replace(tzinfo=timezone.utc)
    setze(repo, "gold-grossbox", st)
    assert (anstoss.weiter(["gold-grossbox"], True, jetzt, repo), anstoss.im_takt(["gold-grossbox"], jetzt, repo)) == (weiter, takt)
    assert not anstoss.im_takt([], jetzt, repo)                                    # ohne freigegebenen Bot nie


def test_nur_der_15_minuten_lauf_meldet_den_start_und_haelt_damit_nichts_auf():
    for name in ("demo-bots.yml", "pine5m.yml", "gold-bot.yml"):
        los = next(s for s in yaml.safe_load((WF / name).read_text(encoding="utf-8"))["jobs"]["run"]["steps"] if s.get("name") == "Bot-Konto anstoßen")
        text = los["run"]
        assert ("echtkonto/start" in text) is (name == "demo-bots.yml") is ("TAKT" in los["env"])
        if "TAKT" in los["env"]:
            assert los["env"]["TAKT"] == "${{ steps.anstoss.outputs.takt }}"
            assert text.index("Kein ECHTKONTO_ANSTOSS") < text.index("echtkonto/start") < text.index("dispatches")
            assert "|| true" in next(z for z in text.splitlines() if "echtkonto/start" in z)


@pytest.mark.parametrize("zeit,erwartet", [
    ("2026-12-23T14:01", True), ("2026-12-23T14:16", False), ("2026-12-25T21:02", True), ("2026-12-25T22:02", False),
    ("2026-12-26T12:02", False), ("2026-12-27T20:02", False), ("2026-12-27T21:02", True)])
def test_einmal_je_stunde_solange_die_maerkte_offen_sind(zeit, erwartet):
    assert anstoss.erster_lauf_der_stunde(datetime.fromisoformat(zeit).replace(tzinfo=timezone.utc)) is erwartet


@pytest.mark.parametrize("name,takt", [("demo-bots.yml", True), ("pine5m.yml", False), ("gold-bot.yml", False)])
def test_geprueft_wird_vor_dem_sichern_und_angestossen_danach(name, takt):
    steps = yaml.safe_load((WF / name).read_text(encoding="utf-8"))["jobs"]["run"]["steps"]
    namen = [str(s.get("name")) for s in steps]
    vor, sichern, los = (next(i for i, n in enumerate(namen) if n == x)
                         for x in ("Bot-Konto, hat sich etwas geändert", "Journal sichern", "Bot-Konto anstoßen"))
    assert vor == sichern - 1 and los == sichern + 1
    assert ("--takt" in steps[vor]["run"]) is takt
    for s in (steps[vor], steps[los]):
        assert s["continue-on-error"] is True and "!cancelled()" in s["if"]
    assert "steps.anstoss.outputs.weiter == 'ja'" in steps[los]["if"] and "secrets.CAPITAL" not in str(steps[los])
    assert steps[vor]["env"] == {"BOTS": "${{ vars.ECHTKONTO_BOTS }}"} and '--bots "$BOTS"' in steps[vor]["run"]
    assert "echtkonto.yml/dispatches" in steps[los]["run"] and "echtkonto/fail" in steps[los]["run"]
    assert sum("ECHTKONTO_ANSTOSS" in str(s.get("env")) for s in steps) == 1                 # nur dieser Schritt kennt den Schlüssel
