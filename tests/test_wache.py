"""Wache: Siegel aller Regeldateien und stille Fehler der Bot-Schritte (suche/wache.py; Befunde B-05, B-06 und B-09 der
Projekt-Prüfung vom 11.11.2026)."""
import json
from pathlib import Path

import yaml

from suche import wache

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"


# ---------- Siegel ----------

def test_alle_siegel_stimmen():
    """Macht einen PR rot, der eine Siegel-Zeile verliert (so geschehen bei #30 und #35 beim Lösen eines Konflikts) oder
    eine Regeldatei nach dem Festlegen ändert. Dann würden die Bots nach dem Merge nichts mehr öffnen."""
    probleme = wache.siegel_pruefen()
    assert probleme == [], ("Siegel fehlt oder passt nicht. Eine Regeldatei wird nie nachträglich geändert, und beim Lösen "
                            "eines Konflikts in journal/strategie-suche-protokoll.md bleiben beide Seiten Zeile für Zeile "
                            "erhalten:\n" + "\n".join(p["text"] for p in probleme))


def test_wache_rechnet_wie_die_bots():
    from suche.runde1 import journal_lines, last_value
    from suche.runde3 import sha256_text
    dateien = wache.vorab_dateien()
    assert len(dateien) >= 39 and all(p.name.startswith("VORAB") for p in dateien)
    zeilen = journal_lines()
    for p in dateien:
        text = p.read_text(encoding="utf-8")
        assert wache.sha256_text(text) == sha256_text(text)
        assert wache.letzter_wert(zeilen, f"{p.stem} sha256 ") == last_value(zeilen, f"{p.stem} sha256 ")


def test_jede_regeldatei_der_laufenden_bots_wird_bewacht():
    from gold import ausbruch4h_bot, ausbruch4h_vier, grossbox_bot, hand_bot, pine5m_bot, zonen_bot
    from gold.bot import schalter
    from suche import demo_pruefung, gold_staffel_bot, krypto_bollinger_bot, modell_indizes_bot, scalper_bot, vergleich
    from suche import band2h_bot, buendel_bot, krypto4h_bot, nachlegen_bot, spaetmelder_bot, tokio_bot, uebung_bots, us100_vorboerse_bot
    from suche import vix_sprung_bot, welt4h_bot, williams_bot
    bewacht = {f"{p.stem} sha256 " for p in wache.vorab_dateien()}
    keys = {ausbruch4h_bot.KEY, ausbruch4h_vier.KEY, welt4h_bot.KEY, krypto_bollinger_bot.KEY, modell_indizes_bot.KEY, vix_sprung_bot.KEY,
            williams_bot.KEY, krypto4h_bot.KEY, buendel_bot.KEY, buendel_bot.KEY_OHNE_GOLD, buendel_bot.KEY_GOLD, buendel_bot.KEY_V1,
            grossbox_bot.KEY, hand_bot.KEY, zonen_bot.KEY, pine5m_bot.KEY, pine5m_bot.KEY_PRUEFER, pine5m_bot.KEY_K5, pine5m_bot.KEY_4H,
            schalter.KEY, gold_staffel_bot.KEY, gold_staffel_bot.KEY_ABFANG, scalper_bot.KEY, vergleich.KEY,
            demo_pruefung.KEY, demo_pruefung.LABOR_KEY, demo_pruefung.MESS_KEY, demo_pruefung.RUTSCH_KEY,
            demo_pruefung.FRIST_KEY, demo_pruefung.WOCHE_KEY, spaetmelder_bot.KEY,
            tokio_bot.KEY, us100_vorboerse_bot.KEY, band2h_bot.KEY, nachlegen_bot.KEY, *(b.key for b in uebung_bots.BOTS)}
    assert keys <= bewacht, f"nicht bewacht: {sorted(keys - bewacht)}"


def test_ausnahmen_sind_begruendet_und_es_gibt_die_dateien():
    for rel, grund in wache.AUSNAHMEN.items():
        assert (ROOT / rel).exists() and len(grund) > 10


def _mini(tmp_path, zeilen, inhalt="regel: 1\n"):
    (tmp_path / "suche").mkdir()
    (tmp_path / "gold" / "bot").mkdir(parents=True)
    (tmp_path / "journal").mkdir()
    (tmp_path / "suche" / "VORAB_test.yaml").write_text(inhalt, encoding="utf-8")
    (tmp_path / wache.PROTOKOLL).write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    return wache.sha256_text(inhalt)


def test_fehlende_und_falsche_siegel_werden_erkannt(tmp_path):
    h = _mini(tmp_path, ["# Protokoll"])
    p = wache.siegel_pruefen(tmp_path)
    assert [x["problem"] for x in p] == ["fehlt"] and "VORAB_test" in p[0]["text"]
    prot = tmp_path / wache.PROTOKOLL
    prot.write_text(f"- 2026-11-10 10:00 UTC: festgelegt. VORAB_test sha256 {h}\n", encoding="utf-8")
    assert wache.siegel_pruefen(tmp_path) == []
    # eine spätere Zeile mit anderer Prüfsumme zählt (die letzte gilt), genau wie bei den Bots
    prot.write_text(prot.read_text(encoding="utf-8") + "- später: VORAB_test sha256 " + "0" * 64 + "\n", encoding="utf-8")
    assert [x["problem"] for x in wache.siegel_pruefen(tmp_path)] == ["passt nicht"]
    # die Datei nachträglich geändert
    prot.write_text(f"- VORAB_test sha256 {h}.\n", encoding="utf-8")
    assert wache.siegel_pruefen(tmp_path) == []                      # Punkt am Zeilenende zählt nicht mit
    (tmp_path / "suche" / "VORAB_test.yaml").write_text("regel: 2\n", encoding="utf-8")
    assert [x["problem"] for x in wache.siegel_pruefen(tmp_path)] == ["passt nicht"]
    # eine Regeldatei unter gold/ wird genauso geprüft
    (tmp_path / "gold" / "bot" / "VORAB_extra.yaml").write_text("x: 1\n", encoding="utf-8")
    assert {x["datei"] for x in wache.siegel_pruefen(tmp_path)} == {"gold/bot/VORAB_extra.yaml", "suche/VORAB_test.yaml"}


def test_verlorene_zeile_aus_dem_echten_protokoll_wird_gefunden(tmp_path):
    """Wie bei #30: Die Zeile einer echten Regeldatei fehlt nach dem Lösen des Konflikts."""
    echt = (ROOT / wache.PROTOKOLL).read_text(encoding="utf-8").splitlines()
    name = "VORAB_pine5m_abfang4h"
    ohne = [z for z in echt if f"{name} sha256 " not in z]
    assert len(ohne) < len(echt)
    _mini(tmp_path, ohne, (ROOT / "suche" / f"{name}.yaml").read_text(encoding="utf-8"))
    (tmp_path / "suche" / "VORAB_test.yaml").rename(tmp_path / "suche" / f"{name}.yaml")
    p = wache.siegel_pruefen(tmp_path)
    assert [x["datei"] for x in p] == [f"suche/{name}.yaml"] and p[0]["problem"] == "fehlt"


def test_ohne_protokoll_ist_das_ein_problem(tmp_path):
    (tmp_path / "suche").mkdir()
    (tmp_path / "gold").mkdir()
    assert wache.siegel_pruefen(tmp_path)[0]["problem"] == "fehlt"


# ---------- Schritte ----------

def _steps(**ergebnis):
    return {k: {"outcome": v, "conclusion": "success", "outputs": {}} for k, v in ergebnis.items()}


def test_zaehlung_in_folge_und_zuruecksetzen():
    assert wache.gescheitert(_steps(r6="failure", us500="success", r7="skipped")) == ["r6"]
    assert wache.gescheitert(None) == [] and wache.gescheitert("kaputt") == []
    z1 = wache.zaehlen({}, ["r6"], "t1")
    z2 = wache.zaehlen(z1, ["r6", "us500"], "t2")
    z3 = wache.zaehlen(z2, ["r6"], "t3")
    assert z1 == {"r6": {"in_folge": 1, "seit": "t1"}}
    assert z2 == {"r6": {"in_folge": 2, "seit": "t1"}, "us500": {"in_folge": 1, "seit": "t2"}}
    assert z3 == {"r6": {"in_folge": 3, "seit": "t1"}} and wache.alarm(z3) == ["r6"] and wache.alarm(z2) == []
    assert wache.zaehlen(z3, ["r6"], "t4") == z3                      # bleibt bei 3 stehen: die Datei ändert sich nicht mehr
    assert wache.zaehlen(z3, [], "t5") == {}                          # ein guter Lauf setzt zurück
    assert wache.zaehlen({"r6": "kaputt"}, ["r6"], "t6") == {"r6": {"in_folge": 1, "seit": "t6"}}


def _welt(tmp_path):
    h = _mini(tmp_path, [])
    (tmp_path / wache.PROTOKOLL).write_text(f"- VORAB_test sha256 {h}\n", encoding="utf-8")
    post = []
    return post, (lambda url, text: post.append((url, text)))


def test_ein_aussetzer_meldet_nichts_drei_in_folge_schon(tmp_path):
    post, senden = _welt(tmp_path)
    pfad = tmp_path / wache.ZUSTAND["demo-bots"]
    fehler = _steps(r6="failure", us500="success")
    for i, erwartet in enumerate([False, False, True], 1):
        out = wache.lauf("demo-bots", tmp_path, fehler, "KEY", stamp=f"t{i}", senden=senden)
        assert (out["alarm"] == ["r6"]) is erwartet
        url = [u for u, _ in post if "/bot-schritte" in u][-1]
        assert url.endswith("/bot-schritte/fail?create=1") is erwartet
    assert json.loads(pfad.read_text(encoding="utf-8"))["schritte"]["r6"] == {"in_folge": 3, "seit": "t1"}
    assert "r6" in [t for u, t in post if "/bot-schritte/fail" in u][-1]
    # vierter Fehlerlauf: Alarm bleibt, die Datei ändert sich nicht mehr
    vorher = pfad.read_text(encoding="utf-8")
    out = wache.lauf("demo-bots", tmp_path, fehler, "KEY", stamp="t4", senden=senden)
    assert out["alarm"] == ["r6"] and not out["gespeichert"] and pfad.read_text(encoding="utf-8") == vorher
    # ein guter Lauf: Entwarnung
    out = wache.lauf("demo-bots", tmp_path, _steps(r6="success"), "KEY", stamp="t5", senden=senden)
    assert out["alarm"] == [] and out["gespeichert"] and post[-1][0].endswith("/bot-schritte?create=1")
    assert all("/KEY/" in u for u, _ in post)


def test_ruhiger_lauf_schreibt_nur_beim_ersten_mal(tmp_path):
    post, senden = _welt(tmp_path)
    a = wache.lauf("demo-bots", tmp_path, _steps(r6="success"), "KEY", stamp="t1", senden=senden)
    b = wache.lauf("demo-bots", tmp_path, _steps(r6="success"), "KEY", stamp="t2", senden=senden)
    assert a["gespeichert"] and not b["gespeichert"]
    assert [u.split("/KEY/")[1] for u, _ in post] == ["siegel?create=1", "bot-stumm?create=1", "bot-schritte?create=1"] * 2


def test_fehlendes_siegel_meldet_sofort(tmp_path):
    post, senden = _welt(tmp_path)
    (tmp_path / wache.PROTOKOLL).write_text("# leer\n", encoding="utf-8")
    out = wache.lauf("demo-bots", tmp_path, {}, "KEY", stamp="t1", senden=senden)
    assert out["siegel"] and post[0][0].endswith("/siegel/fail?create=1") and "VORAB_test" in post[0][1]
    assert json.loads((tmp_path / wache.ZUSTAND["demo-bots"]).read_text(encoding="utf-8"))["siegel"]


def test_fuenf_minuten_lauf_zaehlt_nur_und_der_grosse_lauf_meldet(tmp_path):
    post, senden = _welt(tmp_path)
    for i in range(3):
        out = wache.lauf("pine5m", tmp_path, _steps(scalper="failure", staffel="success"), "KEY", stamp=f"t{i}",
                         senden=senden)
    assert post == [] and out["alarm"] == ["scalper"] and out["siegel"] is None
    assert (tmp_path / wache.ZUSTAND["pine5m"]).name.startswith("pine-")      # wird vom 5-Minuten-Lauf mitgesichert
    out = wache.lauf("demo-bots", tmp_path, _steps(r6="success"), "KEY", stamp="t9", senden=senden)
    assert out["alarm"] == ["pine5m/scalper"] and post[-1][0].endswith("/bot-schritte/fail?create=1")


def test_trockenlauf_und_fehlender_schluessel_aendern_nichts(tmp_path, capsys):
    post, senden = _welt(tmp_path)
    out = wache.lauf("demo-bots", tmp_path, _steps(r6="failure"), "KEY", trocken=True, senden=senden)
    assert post == [] and not out["gespeichert"] and not (tmp_path / wache.ZUSTAND["demo-bots"]).exists()
    assert wache.ping("siegel", True, None) is False and wache.ping("siegel", True, "") is False

    def kaputt(url, text):
        raise OSError("Netz weg: " + url)
    assert wache.ping("siegel", False, "GEHEIM123", "x", kaputt) is False
    assert "GEHEIM123" not in capsys.readouterr().out                  # der Schlüssel steht nie im Protokoll


def test_main_haelt_nie_einen_lauf_auf(monkeypatch, capsys):
    monkeypatch.setenv("STEPS_JSON", "kein json")
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.delenv("HC_PING_KEY", raising=False)
    assert wache.main(["--lauf", "demo-bots"]) == 0
    assert wache.main(["--lauf", "gibt-es-nicht"]) == 0
    assert wache.main(["--lauf"]) == 0
    assert wache.main([]) == 0 and "Regeldateien geprüft, 0 Probleme" in capsys.readouterr().out


# ---------- Workflows ----------

def _schritte(name):
    d = yaml.safe_load((WF / name).read_text(encoding="utf-8"))
    return d["jobs"]["run"]["steps"]


def _pos(steps, teil):
    return next(i for i, s in enumerate(steps) if teil in str(s.get("name") or ""))


def test_wache_laeuft_im_15_minuten_lauf_nach_den_bots_und_vor_dem_sichern():
    steps = _schritte("demo-bots.yml")
    w = steps[_pos(steps, "Wache")]
    assert w["run"] == "python -m suche.wache --lauf demo-bots"
    assert w["continue-on-error"] is True and "!cancelled()" in w["if"]
    assert w["env"]["STEPS_JSON"] == "${{ toJSON(steps) }}" and "HC_PING_KEY" in w["env"]
    ids = [s.get("id") for s in steps[:_pos(steps, "Wache")] if s.get("id")]
    assert len(ids) == len(set(ids))
    # jeder Schritt, der einen Bot oder die Prüfung startet, hat eine ID, sonst sieht die Wache ihn nicht
    for s in steps[:_pos(steps, "Wache")]:
        if "python -m " in str(s.get("run") or "") and s.get("continue-on-error"):
            assert s.get("id"), f"Schritt ohne ID: {s.get('name')}"
    assert _pos(steps, "Wache") < _pos(steps, "Journal sichern") < _pos(steps, "Lebenszeichen")
    # die Wache zählt nicht zu den Testgruppen
    assert "tests-ok" not in w["run"]


def test_fuenf_minuten_lauf_hat_wache_und_lebenszeichen():
    steps = _schritte("pine5m.yml")
    w = steps[_pos(steps, "Wache")]
    assert w["run"] == "python -m suche.wache --lauf pine5m" and w["continue-on-error"] is True
    assert {"pine", "scalper", "staffel", "zonen"} <= {s.get("id") for s in steps}
    assert _pos(steps, "Wache") < _pos(steps, "Journal sichern") < _pos(steps, "Lebenszeichen")
    sichern = steps[_pos(steps, "Journal sichern")]["run"]
    assert "'journal/pine-*'" in sichern                               # nimmt journal/pine-wache.json mit
    assert "'journal/gold-zonen*'" in sichern
    leb = steps[-1]
    assert leb["name"] == "Lebenszeichen" and leb["continue-on-error"] is True and "!cancelled()" in leb["if"]
    assert "hc-ping.com/${HC_PING_KEY}/pine5m${pfad}?create=1" in leb["run"]
    assert leb["env"] == {"HC_PING_KEY": "${{ secrets.HC_PING_KEY }}", "ERGEBNIS": "${{ job.status }}"}


# ---------- Fehler in 24 Stunden (17.12.2026) ----------

def _stempel(minuten):
    from datetime import datetime, timedelta, timezone
    return (datetime(2026, 12, 14, 0, 3, tzinfo=timezone.utc) + timedelta(minutes=minuten)).strftime(wache.STAMP)


def test_tag_zaehlung_fenster_und_deckel():
    z = {}
    for i in range(1, 8):
        z = wache.tag_zaehlen(z, {}, ["zonen"], _stempel(15 * i))
    assert z == {"zonen": {"seit": _stempel(15), "fehler": wache.TAG_ALARM_AB}}
    assert wache.tag_alarm(z) == ["zonen"]
    assert wache.tag_zaehlen(z, {}, [], _stempel(15 + 24 * 60 - 1)) == z           # Fenster läuft noch
    assert wache.tag_zaehlen(z, {}, [], _stempel(15 + 24 * 60)) == {}              # Fenster vorbei
    neu = wache.tag_zaehlen(z, {}, ["zonen"], _stempel(15 + 24 * 60))
    assert neu == {"zonen": {"seit": _stempel(15 + 24 * 60), "fehler": 1}} and wache.tag_alarm(neu) == []
    # schon ALARM_AB Läufe in Folge: der Alarm steht, das Fenster zählt nicht weiter
    voll = {"zonen": {"in_folge": wache.ALARM_AB, "seit": "x"}}
    assert wache.tag_zaehlen({"zonen": {"seit": _stempel(0), "fehler": 3}}, voll, ["zonen"], _stempel(5)) == \
        {"zonen": {"seit": _stempel(0), "fehler": 3}}
    assert wache.tag_zaehlen({"zonen": "kaputt", "x": {"fehler": "y"}}, "kaputt", [], _stempel(0)) == {}
    assert wache.tag_alarm("kaputt") == [] and wache.tag_alarm({"a": {"fehler": "nix"}}) == []


def test_jeder_dritte_lauf_scheitert_und_wird_trotzdem_gemeldet(tmp_path):
    """So scheiterte Gold-Zonen seit dem 14.12.2026: nie drei Läufe in Folge, also bisher nie eine Meldung."""
    post, senden = _welt(tmp_path)
    alarme = []
    for i in range(18):
        ergebnis = "failure" if i % 3 == 0 else "success"
        out = wache.lauf("pine5m", tmp_path, _steps(zonen=ergebnis, staffel="success"), "KEY",
                         stamp=_stempel(5 * i), senden=senden)
        alarme.append(out["alarm"])
        assert out["zustand"]["schritte"].get("zonen", {}).get("in_folge", 0) < wache.ALARM_AB
    assert alarme[14] == [] and alarme[15] == ["zonen"] and alarme[-1] == ["zonen"]
    assert post == []                                         # der 5-Minuten-Lauf meldet nie selbst
    out = wache.lauf("demo-bots", tmp_path, _steps(r6="success"), "KEY", stamp=_stempel(90), senden=senden)
    assert out["alarm"] == ["pine5m/zonen"]
    url, text = post[-1]
    assert url.endswith("/bot-schritte/fail?create=1") and "pine5m/zonen" in text and "24 Stunden" in text
    # nach 24 Stunden ohne neuen Fehler ist alles wieder still
    wache.lauf("pine5m", tmp_path, _steps(zonen="success"), "KEY", stamp=_stempel(24 * 60), senden=senden)
    out = wache.lauf("demo-bots", tmp_path, _steps(r6="success"), "KEY", stamp=_stempel(24 * 60 + 1), senden=senden)
    assert out["alarm"] == [] and post[-1][0].endswith("/bot-schritte?create=1")
    assert "tag" not in json.loads((tmp_path / wache.ZUSTAND["pine5m"]).read_text(encoding="utf-8"))


# ---------- Bots, die grün laufen und nicht handeln können (VK-40) ----------

ALT = {"kein_konto": {"blick": {"status": "Account 7 nicht gefunden, nichts gehandelt"}},
       "vix": {"status": "kein Trade offen. Zuletzt (Handelstag 2026-12-01): VIX vom 2026-11-30 noch nicht veröffentlicht, kein Einstieg"},
       "sec": {"status": "SEC nicht lesbar seit 2026-12-08T01:02 UTC"}}


def _stumm(tmp_path, bot, inhalt, minuten):
    """Ein Lauf der Wache ab Montag, 30.11.2026, 00:00 UTC. Rückgabe: ihre Meldung zum Check "bot-stumm"."""
    from datetime import datetime, timedelta
    (tmp_path / "journal").mkdir(exist_ok=True)
    (tmp_path / "journal" / f"{bot}.json").write_text(json.dumps(inhalt), encoding="utf-8")
    gesendet = []
    wache.lauf("demo-bots", tmp_path, {}, "KEY", stamp=(datetime(2026, 11, 30) + timedelta(minutes=minuten)).strftime(wache.STAMP),
               senden=lambda url, text: gesendet.append((url, text)))
    return next(text for url, text in gesendet if "/bot-stumm" in url)


def test_ein_bot_ohne_konto_faellt_nach_drei_stunden_auf(tmp_path):
    ruhig = "jeder Bot kann handeln"
    assert [_stumm(tmp_path, "welt-ausbruch4h", ALT["kein_konto"], m) for m in (0, 165)] == [ruhig, ruhig]
    text = _stumm(tmp_path, "welt-ausbruch4h", ALT["kein_konto"], 180)
    assert text == "welt-ausbruch4h läuft, kann aber seit 2026-11-30T00:00Z nicht handeln: Account 7 nicht gefunden, nichts gehandelt"
    assert _stumm(tmp_path, "welt-ausbruch4h", {"status": "kein Trade offen. Letzte Kerze: kein Ausbruch"}, 195) == ruhig
    assert "stumm" not in json.loads((tmp_path / "journal" / "wache.json").read_text(encoding="utf-8"))
    assert _stumm(tmp_path, "welt-ausbruch4h", ALT["kein_konto"], 210) == ruhig                      # zählt neu


def test_eine_quelle_darf_einen_tag_fehlen_und_das_wochenende_zaehlt_nicht(tmp_path):
    tag = 24 * 60
    freitag = 4 * tag + 23 * 60 + 17                              # Freitag 23:17 UTC
    assert "vix-sprung" not in _stumm(tmp_path, "vix-sprung", ALT["vix"], freitag)
    neu = {"status": ALT["vix"]["status"].replace("2026-11-30", "2026-12-04")}                      # anderes Datum, derselbe Grund
    assert "vix-sprung" not in _stumm(tmp_path, "vix-sprung", neu, 7 * tag + 23 * 60 + 17)           # Montag: 24 Stunden
    assert "vix-sprung läuft, kann aber seit 2026-12-04T23:17Z" in _stumm(tmp_path, "vix-sprung", neu, 8 * tag + 3 * 60)
    assert "2026-11-30 noch nicht" in (tmp_path / "journal" / "wache.json").read_text(encoding="utf-8")


def test_der_bekannte_grund_meldet_sich_nicht_ein_neuer_daneben_schon(tmp_path):
    kopf = "kein Trade offen. Zuletzt (Handelstag 2026-12-15): noch nicht veröffentlicht: "
    for text, stumm in (("VIXCLS vom 2026-12-14, kein Einstieg", False), ("VIXCLS vom 2026-12-14, VXVCLS vom 2026-12-14", False),
                        ("VIXCLS vom 2026-12-14, DGS10 vom 2026-12-14, kein Einstieg", True)):
        (tmp_path / "journal").mkdir(exist_ok=True)
        (tmp_path / "journal" / "modell-indizes.json").write_text(json.dumps({"status": kopf + text}), encoding="utf-8")
        assert (wache.stumme(tmp_path) != {}) is stumm, text
    (tmp_path / "journal" / "modell-indizes.json").unlink()
    (tmp_path / "journal" / "vix-sprung.json").write_text(json.dumps({"status": kopf + "VIXCLS vom 2026-12-14"}), encoding="utf-8")
    assert list(wache.stumme(tmp_path)) == ["vix-sprung"]                                          # gilt nur für den einen Bot


def test_ein_abgefangener_fehler_faellt_nach_drei_laeufen_auf_auch_in_der_sammeldatei(tmp_path):
    bots = {"bots": [{"bot": "r6-vortag-gbpusd", "status": "Fehler: POST /workingorders -> 400"},
                     {"bot": "r6-london-gbpusd", "status": "wartet auf das nächste Signal"}]}
    assert _stumm(tmp_path, "r6-bots", bots, 30) == "jeder Bot kann handeln"
    assert _stumm(tmp_path, "r6-bots", bots, 74) == "jeder Bot kann handeln"
    assert _stumm(tmp_path, "r6-bots", bots, 75).startswith("r6-vortag-gbpusd läuft, kann aber seit 2026-11-30T00:30Z nicht")


def test_ein_anderer_grund_zaehlt_neu(tmp_path):
    assert _stumm(tmp_path, "vix-sprung", ALT["vix"], 0) == _stumm(tmp_path, "vix-sprung", {"status": "Fehler: x"}, 25 * 60)
    assert "seit 2026-12-01T01:00Z" in _stumm(tmp_path, "vix-sprung", {"status": "Fehler: y"}, 26 * 60)


def test_die_frist_kommt_vom_ganzen_text_auch_wenn_der_grund_weit_hinten_steht(tmp_path):
    """Echter Status vom 05.12.2026. Früher wurde er vor dem Bestimmen der Frist gekürzt, dann galten 45 Minuten statt drei
    Tagen. Es fiel im Nachspiel nicht auf, weil es immer samstags geschah."""
    lang = {"status": "Standby seit 2026-12-03 (Kirons Wort vom 03.12.2026 13:08 UTC: die Bots, die zu viel Minus machen, auf "
                      "Standby). kein Trade offen. Letzte Kerze (bis 2026-12-05 07:00 UTC): verfallen: In der Frist kam kein Lauf "
                      "zum Zug (Markt zu, Stundenkerze fehlte oder Lauf fiel aus)"}
    assert _stumm(tmp_path, "krypto-ausbruch4h", lang, 0) == "jeder Bot kann handeln"
    assert _stumm(tmp_path, "krypto-ausbruch4h", lang, 72 * 60 - 1) == "jeder Bot kann handeln"
    assert _stumm(tmp_path, "krypto-ausbruch4h", lang, 72 * 60).endswith("oder Lauf fiel aus)")
    spaet = {"status": "x" * 900 + " SEC nicht lesbar seit gestern"}                                # noch weiter hinten
    assert "vix-sprung" not in _stumm(tmp_path, "vix-sprung", spaet, 5 * 24 * 60)
    assert wache.stumme(tmp_path)["vix-sprung"]["frist"] == 26


def test_was_kein_ausfall_ist_zaehlt_nicht_und_wie_lange_der_rest_dastehen_darf():
    frei = "Markt gerade nicht handelbar"
    grenzen = {"Fehler: Rate-Limit erreicht für /session": 0.75, "wartet auf ein eigenes Demokonto": 3,
               "fremde Position auf diesem Markt, Bot wartet": 3, "keine Order: kein Plan": 3,
               "keine Order: fremde Gold-Order auf dem Konto; Plan nicht aus dieser Stunde": 3, "SEC nicht lesbar seit x": 26,
               "kein Trade offen. Öl (2027-01-07 14:30): Kriegsschock verpasst, in der Frist kam kein Lauf zum Zug (Stundenkerzen nicht lesbar)": 3,
               "kein Trade offen. 2026-12-28: verpasst, kein Lauf konnte bis 6:45 Uhr Broker-Zeit Orders legen": 26,
               "kein Trade offen. Letzte Kerze (bis 2026-11-28 03:00 UTC): verfallen: In der Frist kam kein Lauf zum Zug": 72,
               "kein Trade offen. Gold (2027-12-01 14:30): kein Einstieg, US-Termine in gold/v2/termine.yaml sind abgelaufen": 3}
    for text, stunden in grenzen.items():
        assert wache.STUMM[wache.stumm_art(text)][1].total_seconds() == stunden * 3600, text
    for text in ("wartet auf das nächste Signal", "keine Order: " + frei, "keine Order: Plan älter als 4 Stunden; " + frei,
                 "keine Order: Wochenende (Freitag 16:45 bis Sonntag 18:05 Uhr New York); kein Plan", "Pause: drei Verluste in Folge",
                 "keine Order, wartet auf den nächsten Bruch einer Zone", "beendet am 12.12.2026", "2 Kopien offen"):
        assert wache.stumm_art(text) is None, text


def test_die_bots_schreiben_ihre_gruende_noch_so():
    """Ändert ein Bot seinen Wortlaut, sähe die Wache ihn nicht mehr."""
    kerzen, konto = "verfallen: In der Frist kam kein Lauf", "nichts gehandelt"
    woerter = {"suche/modell_indizes_bot": ("noch nicht veröffentlicht: ", "nicht lesbar, kein Einstieg"),
               "suche/vix_sprung_bot": ("noch nicht veröffentlicht", "nicht lesbar, kein Einstieg"),
               "suche/spaetmelder_bot": ("SEC nicht lesbar seit",), "suche/williams_bot": (konto,),
               "suche/welt4h_bot": (konto, kerzen), "suche/krypto_bollinger_bot": (konto, kerzen),
               "suche/krypto4h_bot": (kerzen,), "suche/tokio_bot": (konto, "verpasst, kein Lauf"),
               "suche/us100_vorboerse_bot": (konto, "verpasst, kein Lauf"), "suche/band2h_bot": (konto, "nicht lesbar"),
               "suche/nachlegen_bot": (konto, "nicht lesbar"),
               "suche/oel_schock_bot": (konto, "Kriegsschock verpasst", "nicht lesbar"),
               "suche/uebung_bots": (konto, kerzen, "nicht lesbar"), "gold/ausbruch4h_bot": (kerzen,), "gold/ausbruch4h_vier": (kerzen,),
               "suche/r6_bots": ("wartet auf ein eigenes", "Fehler: "), "suche/demo_bots": (", Bot wartet", "Fehler: "),
               "gold/zonen_bot": ("keine Order: ", "kein Plan", "Plan älter", "fremde Gold", "nicht festgelegt", "vergeben",
                                  "Wochenende", "nicht handelbar")}
    for name, teile in woerter.items():
        code = (ROOT / f"{name}.py").read_text(encoding="utf-8")
        assert all(t in code for t in teile), name


def _ereignis(tmp_path, bot, zeit, event, danach=""):
    ordner = tmp_path / "journal" / bot
    ordner.mkdir(parents=True, exist_ok=True)
    with open(ordner / "log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": zeit, "bot": bot, "event": event}) + "\n" + danach)


def test_ein_bot_ohne_status_faellt_ueber_sein_letztes_ereignis_auf(tmp_path):
    """Scalper, Pine-Gold und Gold-Hand haben keinen Status, "kein Konto" steht nur in ihrem log.jsonl (VK-48)."""
    ruhig, leer = "jeder Bot kann handeln", {"letzte_entscheidung": {"action": "none"}}
    _ereignis(tmp_path, "scalp-us100", "2026-11-29T23:58:00", "eröffnet")
    assert _stumm(tmp_path, "scalp-us100", leer, 0) == ruhig
    for m in range(15, 196, 15):                                        # der Bot schreibt es bei jedem Lauf
        _ereignis(tmp_path, "scalp-us100", f"2026-11-30T{m // 60:02d}:{m % 60:02d}:00", "kein Konto", danach="{kaputt\n")
        text = _stumm(tmp_path, "scalp-us100", leer, m)
        assert (text == ruhig) is (m < 195), m
    assert text == "scalp-us100 läuft, kann aber seit 2026-11-30T00:15Z nicht handeln: kein Konto"
    assert _stumm(tmp_path, "scalp-us100", leer, 195 + 60) != ruhig     # höchstens eine Stunde alt: gilt noch
    assert _stumm(tmp_path, "scalp-us100", leer, 195 + 61) == ruhig     # der Bot schreibt es nicht mehr: vorbei


def test_welche_ereignisse_zaehlen_und_ein_status_geht_vor(tmp_path):
    zeit, stamp = "2026-11-30 08:00:00+00:00", "2026-11-30T08:10Z"
    for event, stumm in (("kein Konto", True), ("anderes Konto aktiv, nichts getan", True), ("zu wenig Kerzen", True),
                         ("Regeln nicht versiegelt, nichts getan", True), ("kein Trade", False), ("Markt zu", False),
                         ("Fehler", False), ("Order abgelehnt", False)):
        _ereignis(tmp_path, "pine-k5", zeit, event)
        assert bool(wache.stumme_ereignisse(tmp_path, stamp)) is stumm, event
    _ereignis(tmp_path, "vix-sprung", zeit, "kein Konto")
    (tmp_path / "journal" / "vix-sprung.json").write_text(json.dumps(ALT["vix"]), encoding="utf-8")
    out = wache.lauf("demo-bots", tmp_path, {}, None, stamp=stamp)["zustand"]["stumm"]
    assert list(out) == ["vix-sprung"] and out["vix-sprung"]["frist"] == 26


def test_die_bots_ohne_status_schreiben_ihre_ereignisse_noch_so():
    woerter = {"suche/scalper_bot": ("kein Konto", "anderes Konto aktiv", "Regeln nicht versiegelt"),
               "gold/pine5m_bot": ("kein Konto", "anderes Konto aktiv", "zu wenig Kerzen"),
               "gold/hand_bot": ("kein Konto", "zu wenig Kerzen"),
               "suche/gold_staffel_bot": ("kein Konto", "anderes Konto aktiv", "Regeln nicht versiegelt")}
    for name, teile in woerter.items():
        code = (ROOT / f"{name}.py").read_text(encoding="utf-8")
        assert all(f'ev("{t}' in code or f'"event": "{t}' in code for t in teile), name


def test_das_echte_journal_ist_lesbar():
    assert isinstance(wache.stumme(ROOT), dict)
    for pfad in (ROOT / "journal").glob("*/log.jsonl"):
        assert wache.letztes_ereignis(pfad), pfad.parent.name


def test_unbekannter_lauf_und_kaputte_protokolle_halten_nichts_auf(tmp_path, capsys):
    assert wache.main(["--lauf", "gibt-es-nicht"]) == 0 and "Unbekannter Lauf" in capsys.readouterr().out
    assert wache.letztes_ereignis(tmp_path / "fehlt.jsonl") is None
    (tmp_path / "leer.jsonl").write_text("kein json\n[]\n{}\n", encoding="utf-8")
    assert wache.letztes_ereignis(tmp_path / "leer.jsonl") is None
    gesendet = []
    assert wache.ping("siegel", True, None, senden=lambda *a: gesendet.append(a)) is False and gesendet == []


# ---------- Herzschlag: wann hat der Bot zuletzt geprüft? ----------

def _herz(tmp_path, bot, stand, stamp, karte=None):
    ziel = tmp_path / "journal" / ("gold-state.json" if bot == "gold-cb" else f"{bot}/state.json")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(stand), encoding="utf-8")
    (tmp_path / "journal" / f"{bot}.json").write_text(json.dumps(karte or {"status": "wartet auf das nächste Signal"}), encoding="utf-8")
    gesendet = []
    wache.lauf("demo-bots", tmp_path, {}, "KEY", stamp=stamp, senden=lambda url, text: gesendet.append((url, text)))
    return next(text for url, text in gesendet if "/bot-stumm" in url)


def test_ein_bot_der_gruen_laeuft_und_nichts_mehr_prueft_faellt_nach_vier_werktagen_auf(tmp_path):
    ruhig = "jeder Bot kann handeln"
    stand = {"letzte_grenze": "2026-12-09 15:00:00", "letzte_pruefung": {"grenze": "2026-12-09 15:00:00", "ergebnis": "kein Ausbruch"}}
    assert _herz(tmp_path, "gold-ausbruch4h", stand, "2026-12-15T14:00Z") == ruhig                # Mittwoch bis Dienstag: 95 Stunden
    text = _herz(tmp_path, "gold-ausbruch4h", stand, "2026-12-15T15:00Z")
    assert text.startswith("gold-ausbruch4h läuft, kann aber seit 2026-12-15T15:00Z nicht handeln: keine Kerze und kein Tag mehr geprüft, seit 2026-12-09 15:00")
    stand["letzte_grenze"] = "2026-12-15 15:00:00"
    assert _herz(tmp_path, "gold-ausbruch4h", stand, "2026-12-15T15:15Z") == ruhig


def test_ein_stiller_markt_neben_einem_laufenden_und_gold_cb_ohne_frische_kerze(tmp_path):
    maerkte = {"GRXEUR": {"letzte_grenze": "2026-12-16 15:00:00"}, "UKXGBP": {"letzte_grenze": "2026-12-10 15:00:00"}}
    text = _herz(tmp_path, "welt-ausbruch4h", {"maerkte": maerkte}, "2026-12-16T15:15Z")
    assert "UKXGBP seit 2026-12-10 15:00" in text and "GRXEUR" not in text
    assert "gold-cb läuft" in _herz(tmp_path, "gold-cb", {"last_bar": "2026-12-10T21:00:00"}, "2026-12-16T21:15Z")


def test_zwei_bots_duerfen_mit_offenem_trade_laenger_schweigen(tmp_path):
    for bot, markt in (("oel-schock", "OIL_CRUDE"), ("uebung-gold-hoch15", "GOLD")):
        stand = {"maerkte": {markt: {"letzte_grenze": "2027-01-11 14:30:00", "trade": {"dealId": "D1"}}}}
        assert _herz(tmp_path, bot, stand, "2027-01-15T21:05Z") == "jeder Bot kann handeln"       # fünfter Handelstag, Ausstieg
        assert _herz(tmp_path, bot, stand, "2027-01-19T12:00Z") == "jeder Bot kann handeln"
        assert f"{bot} läuft, kann aber" in _herz(tmp_path, bot, stand, "2027-01-20T14:30Z")


def test_feiertage_standby_und_ein_neuer_bot_sind_still(tmp_path):
    ruhig = "jeder Bot kann handeln"
    assert _herz(tmp_path, "gold-cb", {"last_bar": "2026-12-24T18:00:00"}, "2026-12-28T00:15Z") == ruhig               # Weihnachten
    assert _herz(tmp_path, "gold-cb", {"last_bar": "2027-03-25T20:00:00"}, "2027-03-30T00:15Z") == ruhig               # Ostern
    tag = {"maerkte": {"UKXGBP": {"letzter_tag": "2027-03-25", "letzte_pruefung": {"tag": "2027-03-25"}}}}
    assert _herz(tmp_path, "modell-indizes", tag, "2027-03-30T20:45Z") == ruhig                                       # Ostern, Bot mit einem Tag
    assert _herz(tmp_path, "scalp-de40", {"tag_erledigt": "2026-12-01", "standby": "Standby seit 2026-12-01"}, "2027-03-30T00:30Z").find("scalp-de40") == -1
    assert _herz(tmp_path, "oel-schock", {}, "2027-03-30T00:45Z").find("oel-schock") == -1
