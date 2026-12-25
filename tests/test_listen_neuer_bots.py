"""Eine Liste, die ein neuer Bot nicht vergessen darf. Läuft nur in tests.yml, nie vor einem Bot-Schritt."""
from pathlib import Path

from suche import mitnutzer
from suche import schluss_pruefen as sp

ROOT = Path(__file__).resolve().parents[1]
FUENF_MINUTEN = {"scalp-us100", "scalp-de40", "scalp-j225", "pine-k5", "pine-tp3", "gold-staffel", "gold-zonen"}      # eigener Lauf, siehe schluss_pruefen.py
ZU_ENDE = {"gold-hand", "pine-hand", "gold-grossbox-weiter125", "asien-bot", "gold-short", "pine-tp3"}      # öffnen nichts mehr


def test_jeder_bot_steht_beim_nachpruefen_der_schlusskurse():
    ordner = {p.parent.name for p in (ROOT / "journal").glob("*/state.json")}
    fehlt = ({b["bot"] for b in mitnutzer.bots()} | ordner) - set(sp.BOTS) - set(sp.ALTE) - FUENF_MINUTEN - ZU_ENDE - {"abgleich"}
    assert not fehlt, f"In BOTS oder ALTE von suche/schluss_pruefen.py eintragen: {sorted(fehlt)}"
