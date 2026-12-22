"""Runde "Neubau" (suche/VORAB_neubau.yaml): Siegel, kein Blick in die Zukunft, Hürden. Nur erfundene Kurse."""
import json

import numpy as np
import pandas as pd
import pytest

from suche import neubau as nb
from suche import rueckblick as rb
from suche import youtube_runde as yr
from suche.runde1 import journal_lines, last_value, sha256_text

CFG = nb.lade_vorab(pruefen=False)


def kurse(pfad, sym, saat, tage=420, drift=0.0):
    """Erfundene 5-Minuten-Kurse rund um die Uhr, mit der Datei-Form von rueckblick_daten."""
    rng = np.random.default_rng(saat)
    t = np.arange(np.datetime64("2022-01-01T00:00"), np.datetime64("2022-01-01T00:00") + np.timedelta64(tage, "D"),
                  np.timedelta64(5, "m")).astype("datetime64[ns]")
    langsam = np.repeat(rng.normal(0, 0.00015, len(t) // 1440 + 1), 1440)[:len(t)]      # Trends über Tage, damit Signale entstehen
    c = 1000 * np.exp(np.cumsum(rng.normal(drift, 0.001, len(t)) + langsam))
    o = np.r_[1000.0, c[:-1]]
    h, l = np.maximum(o, c) * (1 + rng.random(len(t)) * 5e-4), np.minimum(o, c) * (1 - rng.random(len(t)) * 5e-4)
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert(rb.NY).tz_localize(None)
    nymin = np.asarray(ny.hour * 60 + ny.minute)
    tag = (ny + pd.Timedelta(hours=7)).normalize().values.astype("datetime64[D]")
    np.savez(pfad / f"{sym}.npz", t=t, o=o, h=h, l=l, c=c, sp=np.full(len(t), 0.5), nymin=nymin, tag=tag, prof=np.full(96, 5e-4))
    return t, c


@pytest.fixture(scope="module")
def welt(tmp_path_factory):
    d = tmp_path_factory.mktemp("kurse")
    for i, s in enumerate(("BTCUSD", "ETHUSD", "NSXUSD")):
        kurse(d, s, i + 1)
    return d


def _markt(d, sym, bis="2030-01-01T00:00"):
    c = nb.cfg_kurse(CFG)
    c["kosten"]["fester_spread"] = {}
    return nb.markt(sym, d, c, bis)


def _signale(d, name, bis="2030-01-01T00:00"):
    f = CFG["fassungen"][name]
    vb = nb.vorbild_kurse(f["vorbild"], d, bis) if f.get("vorbild") else None
    m = _markt(d, f["maerkte"][0], bis)
    return m, nb.REGELN[f["regel"]](m, f["werte"], f["starts_min"][-1], vb)


def test_siegel_und_welten():
    assert last_value(journal_lines(), nb.KEY) == sha256_text(nb.VORAB.read_text(encoding="utf-8"))
    w = nb.welten_p(CFG)
    assert set(w) == set(CFG["fassungen"]) and all(len(x) == 600 for x in w.values())
    assert CFG["huerden"]["holm_anzahl"] == len(CFG["fassungen"]) == 3
    assert set(CFG["auskunft"]) == set(CFG["fassungen"])


@pytest.mark.parametrize("name", list(CFG["fassungen"]))
def test_kein_blick_in_die_zukunft(welt, name):
    m, alle = _signale(welt, name)
    assert len(alle) > 15
    schnitt = "2022-11-10T11:35"
    m2, kurz = _signale(welt, name, schnitt)
    grenze = np.datetime64(schnitt) - np.timedelta64(1, "D")
    a = [(str(m.t[s["i0"]]), s["d"], round(s["sd"], 6)) for s in alle if m.t[s["i0"]] < grenze]
    b = [(str(m2.t[s["i0"]]), s["d"], round(s["sd"], 6)) for s in kurz if m2.t[s["i0"]] < grenze]
    assert a == b and len(a) > 10


def test_vorbild_zaehlt_nur_fertige_kerzen(welt):
    f = CFG["fassungen"]["krypto_gegen_aktien"]
    m = _markt(welt, "BTCUSD")
    vt, vc = nb.vorbild_kurse("NSXUSD", welt, "2030-01-01T00:00")
    vorher = nb.regel_vorbild(m, f["werte"], 0, (vt, vc))
    neu = vc.copy()
    neu[vt % 1440 == 810] *= 2.0                                   # die Kerze, in der gekauft wird, darf nicht zählen
    assert [s["i0"] for s in nb.regel_vorbild(m, f["werte"], 0, (vt, neu))] == [s["i0"] for s in vorher]
    neu = vc.copy()
    neu[vt % 1440 == 805] *= 1 + 0.05 * np.sin(np.arange((vt % 1440 == 805).sum()))
    assert [s["i0"] for s in nb.regel_vorbild(m, f["werte"], 0, (vt, neu))] != [s["i0"] for s in vorher]


def test_vorbild_handelt_mit_dem_trend_und_gegen_das_vorbild(welt):
    m, sig = _signale(welt, "krypto_gegen_aktien")
    vt, vc = nb.vorbild_kurse("NSXUSD", welt, "2030-01-01T00:00")
    for s in sig:
        t0 = nb._minuten(m.t[[s["i0"]]])[0]
        assert t0 % 1440 == 810
        lauf = vc[np.searchsorted(vt, t0) - 1] / vc[np.searchsorted(vt, t0 - 1440) - 1] - 1
        assert np.sign(lauf) == -s["d"] == -nb._trend(m, np.array([s["i0"]]))[0]


def test_ohne_frisches_vorbild_kein_trade(welt):
    f = CFG["fassungen"]["krypto_gegen_aktien"]
    vt, vc = nb.vorbild_kurse("NSXUSD", welt, "2030-01-01T00:00")
    wochentag = (vt // 1440 + 3) % 7                                # 0 = Montag
    w = wochentag < 5
    m = _markt(welt, "BTCUSD")
    tage = [pd.Timestamp(m.t[s["i0"]]).weekday() for s in nb.regel_vorbild(m, f["werte"], 0, (vt[w], vc[w]))]
    assert tage and max(tage) <= 4


def test_us100_kauft_nur(welt):
    _, sig = _signale(welt, "us100_kanal_long")
    assert {s["d"] for s in sig} == {1}


def _gut(p=0.001):
    return {"trades": 150, "gewinnfaktor": 1.4, "gewinnfaktor_robust": 1.3, "haelften": [1.3, 1.5], "kosten_zahl": 0.4,
            "jahre": {2026: {"gewinnfaktor": 1.1}}, "je_start": {0: 1.3, 60: 1.2}, "zufall": {"p": p}}


def test_huerden_und_der_groessere_p_wert():
    namen = list(CFG["fassungen"])
    leer = {n: np.linspace(0.0005, 1, 600) for n in namen}
    e = {n: _gut() for n in namen}
    nb.urteile(e, CFG, leer)
    assert {x["urteil"] for x in e.values()} == {"bestanden"}
    e = {n: _gut() for n in namen}
    nb.urteile(e, CFG, {**leer, namen[0]: np.full(600, 0.0005)})    # erfundene Märkte schaffen das ständig
    assert e[namen[0]]["durchgefallen_bei"] == ["Zufall nach Holm"] and e[namen[0]]["zufall"]["p"] == 1.0
    for feld, wert, grund in (("trades", 99, "Trades"), ("gewinnfaktor", 1.19, "Gewinnfaktor"), ("haelften", [0.99, 2.0], "Hälften"),
                              ("je_start", {0: 0.98, 60: 1.6}, "Startzeiten"), ("je_start", {0: 1.1, 60: 1.12}, "Startzeiten"),
                              ("jahre", {2026: {"gewinnfaktor": 0.9}}, "2026"), ("kosten_zahl", 1.1, "Kosten-Zahl")):
        e = {n: _gut() for n in namen}
        e[namen[1]][feld] = wert
        nb.urteile(e, CFG, leer)
        assert e[namen[1]]["durchgefallen_bei"] == [grund] and e[namen[0]]["urteil"] == "bestanden"


def test_rechnung_laeuft_ganz_durch(welt):
    cfg = json.loads(json.dumps(CFG, default=str))
    cfg["kosten"]["fester_spread"] = {}
    erg, tr = nb.rechne(welt, cfg, "2022-04-01", "2023-02-20", "2022-09-01")
    assert set(erg) == set(cfg["fassungen"]) and not tr.empty
    for e in erg.values():
        assert 0 < e["zufall"]["p"] <= 1 and e["zufall"]["laeufe"] > 100
