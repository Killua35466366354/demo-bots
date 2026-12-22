"""Tests für den Chart-Blick (suche/chart_blick.py): Plan ohne Vorausblick, Spiegel, Antworten und Lesarten."""
import numpy as np
import pytest
import yaml

from suche import chart_blick as cb
from suche.runde1 import journal_lines, last_value, sha256_text

CFG = yaml.safe_load(cb.VORAB.read_text(encoding="utf-8"))["chart_blick"]
P = CFG["bilder"]


def tage(n=760):
    return np.arange(np.datetime64("2023-11-01"), np.datetime64("2023-11-01") + np.timedelta64(n * 2, "D"))[:n]


def gebaut():
    t = tage()
    return t, cb.plan(cb.chart_tage([t], str(t[80]), str(t[-7]), P["chart_tage"], P["abstand_min"]), P)


def test_regeldatei_versiegelt_und_drei_fassungen():
    assert last_value(journal_lines(), cb.KEY) == sha256_text(cb.VORAB.read_text(encoding="utf-8"))
    assert len(CFG["varianten"]) == CFG["huerden"]["holm_anzahl"] == 3
    assert sorted(sum(P["gruppen"], [])) == sorted(CFG["varianten"]["blick_alle"]["maerkte"])
    assert len(set(sum(P["gruppen"], []))) == 20


def test_jeder_chart_einmal_echt_und_einmal_gespiegelt():
    _, k = gebaut()
    assert len(k) == 1200
    assert len({(x["leser"], x["bild"], x["feld"]) for x in k}) == 1200
    assert len({(x["markt"], x["tag"], x["gespiegelt"]) for x in k}) == 1200
    assert {x["bild"] for x in k} == set(range(1, 11)) and {x["feld"] for x in k} == set(range(1, 13))


def test_kein_leser_sieht_die_naechsten_tage_eines_anderen_charts():
    t, k = gebaut()
    stelle = {str(x): i for i, x in enumerate(t)}
    h = CFG["gemeinsam"]["handel"]["horizont_tage"]
    for l in range(1, P["leser"] + 1):
        enden = sorted({stelle[x["tag"]] for x in k if x["leser"] == l})
        # Der spätere Chart beginnt erst nach den fünf Tagen des früheren
        assert min(b - P["tage"] + 1 - (a + h) for a, b in zip(enden, enden[1:])) >= 1
        paare = [(x["markt"], x["tag"]) for x in k if x["leser"] == l]
        assert len(paare) == len(set(paare)) == 120


def test_zu_dichte_tage_brechen_ab():
    t = tage(300)
    with pytest.raises(SystemExit):
        cb.chart_tage([t], str(t[0]), str(t[-1]), 60, 11)


def kerzen(n=120):
    rng = np.random.default_rng(3)
    C = 100 * np.exp(np.cumsum(rng.normal(0, .01, n)))
    O = np.r_[C[0], C[:-1]]
    return {"O": O, "H": np.maximum(O, C) * 1.004, "L": np.minimum(O, C) * .997, "C": C, "tag": tage(n)}


def test_chart_zeigt_nur_tage_bis_zum_chart_tag_und_fuellt_die_kachel():
    tk = kerzen()
    a = cb.chart(tk, str(tk["tag"][90]), 50, 20, False)
    spaeter = {n: v.copy() for n, v in tk.items()}
    for n in "OHLC":
        spaeter[n][91:] *= 3
    b = cb.chart(spaeter, str(tk["tag"][90]), 50, 20, False)
    for n in "OHLCM":
        assert np.array_equal(a[n], b[n]) and len(a[n]) == 50
    assert np.isclose(min(a["L"].min(), a["M"].min()), 0) and np.isclose(max(a["H"].max(), a["M"].max()), 1)


def test_gespiegelt_ist_genau_auf_dem_kopf():
    tk = kerzen()
    a, b = (cb.chart(tk, str(tk["tag"][100]), 50, 20, s) for s in (False, True))
    assert np.allclose(b["C"], 1 - a["C"]) and np.allclose(b["O"], 1 - a["O"])
    assert np.allclose(b["H"], 1 - a["L"]) and np.allclose(b["L"], 1 - a["H"]) and np.allclose(b["M"], 1 - a["M"])


def test_lesarten():
    k = [{"leser": 1, "bild": 1, "feld": 1, "markt": "A", "tag": "x", "gespiegelt": 0},
         {"leser": 6, "bild": 1, "feld": 1, "markt": "A", "tag": "x", "gespiegelt": 1}]
    a = {(1, 1, 1): {"richtung": 1, "sicherheit": 1, "muster": ""}, (6, 1, 1): {"richtung": -1, "sicherheit": 3, "muster": ""}}
    e = cb.blicke(k, a)[("A", "x")]
    assert e["spiegel"] == 1                       # fällt auf dem Kopf heißt steigt
    assert cb.richtung(e, {"lesart": "echt", "sicher_ab": 1}) == 1
    assert cb.richtung(e, {"lesart": "echt", "sicher_ab": 2}) == 0
    assert cb.richtung(e, {"lesart": "einig"}) == 1
    a[(6, 1, 1)]["richtung"] = 1
    assert cb.richtung(cb.blicke(k, a)[("A", "x")], {"lesart": "einig"}) == 0


def test_antworten_muessen_vollstaendig_und_eindeutig_sein(tmp_path):
    felder = [{"leser": 1, "bild": 1, "feld": f} for f in (1, 2)]
    kopf = "bild,feld,richtung,sicherheit,muster\n"
    (tmp_path / "antwort_leser01.csv").write_text(kopf + "1,1,1,2,Trend\n1,2,0,1,nichts\n", encoding="utf-8")
    a = cb.einsammeln(tmp_path, felder, tmp_path / "alle.csv")
    assert a[(1, 1, 1)] == {"richtung": 1, "sicherheit": 2, "muster": "Trend"}
    for kaputt in ("1,1,1,2,Trend\n", "1,1,1,2,Trend\n1,1,1,2,Trend\n", "1,1,5,2,Trend\n1,2,0,1,x\n"):
        (tmp_path / "antwort_leser01.csv").write_text(kopf + kaputt, encoding="utf-8")
        with pytest.raises(SystemExit):
            cb.einsammeln(tmp_path, felder, tmp_path / "alle.csv")


def test_erkennungsprobe_zaehlt_nur_markt_und_monat_zugleich(tmp_path):
    _, k = gebaut()
    e = cb.plan_erkennung(k, P)
    assert len(e) == 48 and not any(x["gespiegelt"] for x in e) and {x["bild"] for x in e} == {1, 2, 3, 4}
    zeilen = ["bild,feld,markt,monat"]
    for n, x in enumerate(e):
        monat = np.datetime64(x["tag"], "M") + np.timedelta64(1 if n < 2 else 7, "M")
        zeilen.append(f"{x['bild']},{x['feld']},{x['markt'] if n != 1 else 'falsch'},{monat}")
    (tmp_path / "e.csv").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    assert cb.erkannt(e, tmp_path / "e.csv") == {"charts": 48, "markt": 47, "monat": 2, "beides": 1}
