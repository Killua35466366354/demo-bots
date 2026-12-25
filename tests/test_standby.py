"""Standby für Demo-Bots (Kirons Wort vom 03.12.2026, suche/VORAB_standby.yaml, Liste suche/standby.yaml).

Was die Bots im Standby tun, prüfen tests/test_r6_bots.py, tests/test_krypto4h_bot.py und tests/test_buendel_bot.py. Hier: die Liste selbst, das
Siegel der Regel und der Helfer suche/standby.py."""
from __future__ import annotations

import pandas as pd
import yaml

from suche import buendel_bot as bb
from suche import demo_pruefung as dp
from suche import krypto4h_bot as kb
from suche import krypto_bollinger_bot as bo
from suche import nachlegen_bot as nb
from suche import r6_bots as rb
from suche import scalper_bot as sb
from suche import standby
from suche.runde1 import journal_lines, last_value
from suche.runde3 import sha256_text

VORAB = dp.ROOT / "suche" / "VORAB_standby.yaml"


def test_regel_ist_versiegelt_und_nennt_die_rueckkehr():
    text = VORAB.read_text(encoding="utf-8")
    assert last_value(journal_lines(), "VORAB_standby sha256 ") == sha256_text(text), \
        "Prüfsumme von suche/VORAB_standby.yaml fehlt im Protokoll oder passt nicht"
    r = yaml.safe_load(text)["standby"]
    assert set(r["zurueck"]) == {"kirons_karte", "weltvorhersage"}
    assert "15.01.2027" in r["zurueck"]["weltvorhersage"] and "versiegelt" in r["zurueck"]["weltvorhersage"]


def test_jeder_eintrag_hat_kirons_wort_ein_datum_und_zahlen():
    sb = standby.liste()
    assert sb, "suche/standby.yaml ist leer oder fehlt"
    for bot_id, e in sb.items():
        assert dp.kirons_wort(e.get("grund")), f"{bot_id}: Grund beginnt nicht mit 'Kirons Wort vom TT.MM.JJJJ'"
        assert pd.Timestamp(str(e["seit"])) >= pd.Timestamp("2026-12-03"), f"{bot_id}: seit vor der Regel"
        assert e.get("zahlen"), f"{bot_id}: ohne die Zahlen der Auswahl"


def test_nur_bots_deren_code_den_standby_kennt():
    """Ein Eintrag für einen Bot, dessen Code den Standby nicht liest, hätte keine Wirkung."""
    kennt = {b.bot_id for b in rb.BOTS + sb.BOTS} | {kb.BOT_ID, bo.BOT_ID, bb.BOT_ID, bb.GOLD_ID, bb.V1_ID, bb.V1_REGEL_ID, bb.VERBUND_ID, bb.KARTE_ID, bb.WOCHE_ID,
                                                       bb.NACHRICHT_ID, nb.BOT_ID}
    assert set(standby.liste()) <= kennt, f"ohne Wirkung: {sorted(set(standby.liste()) - kennt)}"


def test_auswahl_vom_03_12_2026():
    """Kirons Wort vom 03.12.2026: die vier Bots ohne Gold mit -2 R oder weniger seit Start."""
    assert set(standby.liste()) >= {"r6-vortag-gbpusd", "r6-vortag-eurusd", "r6-vortag-eurusd-1atr",
                                     "krypto-ausbruch4h"}


def test_grund(tmp_path):
    datei = tmp_path / "standby.yaml"
    datei.write_text('standby:\n  bot-a:\n    seit: "2026-12-03"\n    grund: "Kirons Wort vom 03.12.2026: x"\n',
                     encoding="utf-8")
    assert standby.grund("bot-a", datei) == "Standby seit 2026-12-03 (Kirons Wort vom 03.12.2026: x)"
    assert standby.grund("bot-b", datei) is None
    datei.write_text("standby: {}\n", encoding="utf-8")
    assert standby.grund("bot-a", datei) is None
    # nicht lesbar: lieber nichts Neues als ein Trade gegen Kirons Wort
    datei.write_text("standby: [kaputt\n", encoding="utf-8")
    assert standby.grund("bot-a", datei).startswith("Standby, weil suche/standby.yaml nicht lesbar ist")
    assert standby.grund("bot-a", tmp_path / "fehlt.yaml").startswith("Standby, weil")


def test_eine_liste_statt_einer_zuordnung_haelt_alle_bots_an(tmp_path):
    """Ein Tippfehler in der Liste (Striche statt Namen) darf keinen Bot aus dem Standby fallen lassen."""
    datei = tmp_path / "standby.yaml"
    datei.write_text("standby:\n  - r6-vortag-eurusd\n", encoding="utf-8")
    assert "nicht lesbar" in standby.grund("r6-vortag-eurusd", datei)
    assert "nicht lesbar" in standby.grund("irgendein-bot", datei)
