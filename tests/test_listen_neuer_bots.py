"""Zwei Listen, die ein neuer Bot nicht vergessen darf. Läuft nur in tests.yml, nie vor einem Bot-Schritt."""
import re
from pathlib import Path

import yaml

from suche import mitnutzer
from suche import schluss_pruefen as sp

ROOT = Path(__file__).resolve().parents[1]
FUENF_MINUTEN = {"scalp-us100", "scalp-de40", "scalp-j225", "pine-k5", "pine-tp3", "gold-staffel", "gold-zonen"}      # eigener Lauf, siehe schluss_pruefen.py
ZU_ENDE = {"gold-hand", "pine-hand", "gold-grossbox-weiter125", "asien-bot", "gold-short", "pine-tp3"}      # öffnen nichts mehr
AM_SELBEN_TAG_ZU = {"scalp-us100", "scalp-de40", "scalp-j225", "r6-vortag-eurusd", "r6-vortag-gbpusd", "r6-vortag-gbpjpy", "r6-noise-usdjpy",
                    "r6-london-gbpusd"}      # halten nie über Nacht
NUR_MESSUNG = {"verbund"}      # wird nie reif, zählt nicht in Gruppe oder Kombi


def test_jeder_bot_steht_beim_nachpruefen_der_schlusskurse():
    ordner = {p.parent.name for p in (ROOT / "journal").glob("*/state.json")}
    fehlt = ({b["bot"] for b in mitnutzer.bots()} | ordner) - set(sp.BOTS) - set(sp.ALTE) - FUENF_MINUTEN - ZU_ENDE - {"abgleich"}
    assert not fehlt, f"In BOTS oder ALTE von suche/schluss_pruefen.py eintragen: {sorted(fehlt)}"


def _mit_vorlagen(datei: str) -> str:
    """Der Code eines Bots und der Bots, von denen er erbt (Tokio und die Übungs-Bots buchen über krypto4h_bot)."""
    code = (ROOT / datei).read_text(encoding="utf-8")
    for paket, name in re.findall(r"^from (gold|suche) import (ausbruch4h_bot|krypto4h_bot) as", code, re.M):
        code += (ROOT / paket / f"{name}.py").read_text(encoding="utf-8")
    return code


def _bucht_selbst(bot: str, datei: str) -> bool:
    """Ein Kopierer zieht die Gebühr nur ab, wenn seine eigene Regeldatei den Abschnitt nachtgebuehr hat."""
    if datei in ("suche/buendel_bot.py", "suche/nachlegen_bot.py"):
        regel = ROOT / "suche" / f"VORAB_{bot.replace('-', '_')}_bot.yaml"
        return regel.exists() and "nachtgebuehr" in yaml.safe_load(regel.read_text(encoding="utf-8"))[regel.stem.removeprefix("VORAB_")]
    return "gebuehr_r" in _mit_vorlagen(datei)


def test_jeder_bot_bucht_die_gebuehr_ueber_nacht_oder_steht_in_einer_regeldatei():
    fest = {b["bot"]: b["quelle"] for b in mitnutzer.bots()}
    wahl = yaml.safe_load((ROOT / "suche/auswahl.yaml").read_text(encoding="utf-8"))["auswahl"]
    regel = {b for f in (ROOT / "suche").glob("VORAB_aufstieg_nachtgebuehr*.yaml")
             for b in yaml.safe_load(f.read_text(encoding="utf-8"))["aufstieg_nachtgebuehr"]["bots"]}
    selbst = {b for b, datei in fest.items() if _bucht_selbst(b, datei)}
    alle = set(fest) | {b for teil in ("behalten", "verbessern", "labor") for b in wahl[teil]}
    fehlt = alle - regel - selbst - AM_SELBEN_TAG_ZU - NUR_MESSUNG - ZU_ENDE
    assert not fehlt, ("Hält über Nacht und bucht die Gebühr nicht (Feld gebuehr_r) und steht in keiner suche/VORAB_aufstieg_nachtgebuehr*.yaml: "
                       f"{sorted(fehlt)}")
