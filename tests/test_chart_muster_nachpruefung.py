"""Tests für suche/chart_muster_nachpruefung.py. Kein echtes Ergebnis."""
from suche import chart_muster as cm
from suche import chart_muster_nachpruefung as cn
from suche import zeitebenen as ze
from suche.runde1 import journal_lines, last_value, sha256_text


def test_regeldatei_versiegelt():
    assert last_value(journal_lines(), cn.KEY) == sha256_text(cn.VORAB.read_text(encoding="utf-8"))


def test_nur_die_acht_muster_sonst_gleich():
    neu, alt = cn.lade_vorab(pruefen=False), cm.lade_vorab(pruefen=True)
    assert set(alt["varianten"]) - set(neu["varianten"]) == {"bild_punkte", "bild_aehnlich", "bild_cnn"}
    assert all(neu["varianten"][n] == alt["varianten"][n] for n in neu["varianten"])
    assert neu["huerden"] == {**alt["huerden"], "holm_anzahl": len(alt["varianten"]) + len(neu["varianten"])}
    assert {k: v for k, v in neu.items() if k not in ("varianten", "huerden")} == \
        {k: v for k, v in alt.items() if k not in ("varianten", "huerden")}


def test_rechnet_mit_den_berichtigten_wendepunkten_und_stellt_zurueck(monkeypatch):
    gesehen, original = [], cm.zickzack
    monkeypatch.setattr(cm, "rechne", lambda *a, **k: gesehen.append(cm.zickzack) or ({}, None))
    cn.rechne(None, cn.lade_vorab(pruefen=False))
    assert gesehen == [ze.zickzack] and cm.zickzack is original
