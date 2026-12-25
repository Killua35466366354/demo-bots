"""Tests für suche/nachrichten_muster.py (suche/VORAB_nachrichten_muster.yaml). Nur erfundene Nachrichten und Kerzen, kein Ergebnis."""
import pandas as pd
import pytest
import yaml

from suche import nachrichten_ereignisse as ne
from suche import nachrichten_muster as nm
from suche.runde1 import journal_lines, last_value, sha256_text
from tests.test_nachrichten_ereignisse import Erfunden

TEXT = nm.VORAB.read_text(encoding="utf-8")
REGEL = yaml.safe_load(TEXT)
TRADE = {**REGEL, "fonds": set(REGEL["fonds"]), "trade": {**ne.lade_regel(None, True), "stop_atr": REGEL["stop_atr"]}}
FALL = dict(nr="N1", tag=pd.Timestamp("2025-03-03"), news="Meldung", klasse="C", absender="USREG", schritt="INKRAFT", thema="SANKTION_ANDERE", neu=1,
            direkt="TUR", nutzniesser="", richtung=-1, ueberraschung=2, umkehrbar=1, dauer="DAUER")


def faelle(*zeilen):
    return pd.DataFrame([{**FALL, "nr": f"N{i}", **z} for i, z in enumerate(zeilen)])


def test_versiegelt_und_fuenf_muster_festgelegt():
    assert last_value(journal_lines(), nm.KEY) == sha256_text(TEXT)
    assert [n for n, m in REGEL["muster"].items() if m["festgelegt"]] == ["ministerium_dagegen", "zoll_einigung_dagegen", "gericht_folgen",
                                                                          "ausfall_dagegen", "iran_worte_folgen"]
    assert len(REGEL["muster"]) == 18


def test_probe_endet_vor_dem_urteil():
    for m in REGEL["muster"].values():
        assert m["probe"][1] <= m["urteil"][0]


def test_ministerium_kauft_gegen_die_sanktion_nur_vom_amt_und_nur_neu():
    d = faelle({}, dict(absender="TRUMP"), dict(neu=0), dict(klasse="D"))
    assert nm.treffer(d, "ministerium_dagegen", None) == [(FALL["tag"], "TUR", 1, None, "Meldung")]


def test_einigung_verkauft_nur_das_fertige_abkommen():
    d = faelle(dict(thema="ZOLL_NAFTA", schritt="ENDE", direkt="EWC", richtung=1), dict(thema="ZOLL_NAFTA", schritt="PAUSE", direkt="EWW", richtung=1))
    assert [(x[1], x[2]) for x in nm.treffer(d, "zoll_einigung_dagegen", None)] == [("EWC", -1)]


def test_gericht_folgt_und_ausfall_geht_dagegen():
    d = faelle(dict(absender="GERICHT", klasse="L", direkt="UBER", richtung=-1), dict(absender="BEHOERDE", klasse="L", direkt="JNJ"),
               dict(thema="GAS", schritt="AUSFALL", direkt="UNG", richtung=1))
    assert [(x[1], x[2]) for x in nm.treffer(d, "gericht_folgen", None)] == [("UBER", -1)]
    assert [(x[1], x[2]) for x in nm.treffer(d, "ausfall_dagegen", None)] == [("UNG", -1)]


def test_iran_folgt_dem_beitrag_mit_oel_einmal_am_tag():
    iran = dict(thema="IRAN", absender="TRUMP")
    tag2 = pd.Timestamp("2025-03-10")
    d = faelle({**iran, "klasse": "A", "schritt": "DROHUNG"}, {**iran, "klasse": "A", "schritt": "TERMIN"}, {**iran, "klasse": "B", "schritt": "PAUSE", "tag": tag2},
               dict(thema="IRAN", klasse="A", schritt="DROHUNG", tag=pd.Timestamp("2025-03-20")))
    assert [x[:3] for x in nm.treffer(d, "iran_worte_folgen", None)] == [(FALL["tag"], "USO", 1), (tag2, "USO", -1)]


@pytest.mark.parametrize("halten", [5, 10])
def test_einstieg_am_tag_danach_und_nur_ein_trade_je_markt(halten):
    k = Erfunden()
    tag = k.d.index[25]
    liste = [(tag, "TUR", 1, None, "a"), (k.d.index[27], "TUR", 1, None, "b"), (k.d.index[25 + halten + 2], "TUR", 1, None, "c")]
    x = nm.trades(liste, k, TRADE, dict(halten=halten))
    assert [t["news"] for t in x] == ["a", "c"]
    assert pd.Timestamp(x[0]["ein"]) == k.d.index[26] and pd.Timestamp(x[0]["aus"]) == k.d.index[25 + halten]
    assert x[0]["r"] < 0 and x[0]["brutto_r"] == pytest.approx(0)              # Kurs steht still, nur die Kosten bleiben


def test_unbekanntes_muster_ist_ein_fehler():
    with pytest.raises(KeyError):
        nm.treffer(faelle({}), "gibt_es_nicht", None)
