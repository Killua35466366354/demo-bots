"""Tests für suche/pine_k5_zonenziel.py: Pine-K5 mit Ziel an der nächsten Zone des 4-Std.-Charts (nur Rechnung).

Regeln suche/VORAB_pine_k5_zonenziel.yaml. Geprüft wird ohne echte Kursdaten: die Zielwahl (nur fertige, gültige
Zonen der Gegenseite ab 1 Pine-R), die Füllung, die Lesart (Stop vor Ziel, wenn die 1-Min.-Kerzen nichts klären),
das Zusammenspiel mit dem Abfänger und das Zusammenfassen der 1-Min.-Kerzen zu 5-Min.-Kerzen."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from suche import gold_zonen as gz
from suche import pine5m_abfang4h as a4
from suche import pine_k5_zonenziel as zz


def _zone(typ, innen, k_best, k_bruch=-1):
    return gz.Zone(typ=typ, aussen=innen + typ * 1.0, innen=float(innen), atr=2.0,
                   k_best=k_best, k_ende=k_best + 10, k_bruch=k_bruch)


def _markt_mit_zonen(zonen, k_bis):
    ns = SimpleNamespace()
    ns.gzm = SimpleNamespace(k_bis=np.asarray(k_bis, dtype=np.int64))
    ns.zz = sorted(zonen, key=lambda z: z.k_best)
    ns.z_best = np.array([z.k_best for z in ns.zz], dtype=np.int64)
    return ns


def test_vorab_passt_zum_code():
    text = zz.VORAB.read_text(encoding="utf-8")
    assert "mindestens 1 R" in text and zz.MIN_ZIEL_R == 1.0
    assert zz.DATEI in text and "echtem UTC" in text
    for name in zz.VARIANTEN:
        assert name in text
    assert zz.HAUPT == "zonenziel" and "Haupt-Variante, vorab benannt" in text
    assert "zählt der Stop, nie das" in text
    # Die Zonen-Rechnung kommt unverändert aus dem versiegelten Gold-Zonen-Test.
    assert gz.SWING == 5 and (gz.ZONE_MIN_ATR, gz.ZONE_MAX_ATR) == (0.15, 0.75) and gz.ABLAUF_KERZEN == 180
    assert "Swing 5 Kerzen" in text and "0,15 bis 0,75" in text and "180 4-Std.-Kerzen" in text


def test_ziel_nimmt_die_naechste_gegenzone_ab_1r():
    # 4-Std.-Kerzen 0..3 enden bei den 5-Min.-Kerzen 10, 20, 30, 40. Einstieg bei Kerze 35: fertig sind 0..2.
    zonen = [
        _zone(-1, 104, 1),             # Widerstand, nur 0,8 R entfernt: wird übersprungen
        _zone(-1, 107, 1, k_bruch=2),  # gebrochen vor dem Einstieg: ungültig
        _zone(-1, 110, 1),             # 2 R entfernt: das Ziel
        _zone(-1, 120, 2),             # 4 R entfernt: gültig, aber weiter weg
        _zone(-1, 108, 3),             # erst am Schluss der laufenden 4-Std.-Kerze bestätigt: zählt nicht (Auflage d)
        _zone(1, 90, 1),               # Unterstützung: falsche Seite für einen Long
    ]
    ns = _markt_mit_zonen(zonen, [10, 20, 30, 40])
    assert zz.Markt.ziel(ns, 35, 1, 100.0, 0.5, 5.0) == (110.0, 2.0)


def test_ziel_short_rechnet_den_spread_und_ohne_zone_kein_ziel():
    ns = _markt_mit_zonen([_zone(1, 90, 1)], [10, 20, 30, 40])
    linie, zr = zz.Markt.ziel(ns, 35, -1, 100.0, 0.5, 5.0)
    assert linie == 90.0 and zr == pytest.approx((100.0 - 90.0 - 0.5) / 5.0)
    assert zz.Markt.ziel(ns, 35, 1, 100.0, 0.5, 5.0) is None         # Long findet keine Gegenzone
    assert zz.Markt.ziel(ns, 5, -1, 100.0, 0.5, 5.0) is None         # vor der ersten fertigen 4-Std.-Kerze


def test_ziel_laesst_abgelaufene_zonen_aus():
    k_bis = np.arange(10, 10 + 5 * 200, 5)                           # 200 4-Std.-Kerzen
    alt = _zone(-1, 110, 0)                                          # k4 = 190: 0 + 180 < 190, abgelaufen
    frisch = _zone(-1, 115, 100)
    ns = _markt_mit_zonen([alt, frisch], k_bis)
    i0 = int(k_bis[190]) + 2
    assert zz.Markt.ziel(ns, i0, 1, 100.0, 0.5, 5.0) == (115.0, 3.0)


def test_ziel_treffer_fuellt_am_ziel_oder_an_der_eroeffnung():
    opn = np.array([0.0, 0.3, 0.6, 2.4])
    fav = np.array([0.4, 0.9, 2.1, 2.5])
    assert zz.ziel_treffer(opn, fav, 3, 2.0) == (2, 2.0)             # Hoch erreicht das Ziel: zum Ziel
    assert zz.ziel_treffer(opn, fav, 3, 2.3) == (3, 2.4)             # Eröffnung jenseits: zur Eröffnung
    assert zz.ziel_treffer(opn, fav, 1, 2.0) is None                 # vor dem Pine-Ausstieg nicht erreicht
    assert zz.ziel_treffer(opn, fav, 3, None) is None                # Trade ohne Ziel


def test_ziel_und_stop_ohne_ziel_wie_der_abfaenger(monkeypatch):
    monkeypatch.setattr(a4, "WARTEN_KERZEN", 1)
    opn = np.array([0.0, 0.2, 0.6, 0.9, 0.5, 0.3])
    fav = np.array([0.1, 0.7, 1.0, 1.0, 0.6, 0.4])
    adv = np.array([-0.2, 0.1, 0.5, 0.6, 0.45, 0.2])
    k, res = a4.nachziehen(opn, fav, adv, 1, 5)
    assert zz.ziel_und_stop(opn, fav, adv, 5, None, None) == (k, res, "abfang4h") == (4, 0.5, "abfang4h")


def test_ziel_und_stop_ziel_vor_der_uebernahme(monkeypatch):
    monkeypatch.setattr(a4, "WARTEN_KERZEN", 3)
    opn = np.array([0.0, 0.2, 0.4, 0.5])
    fav = np.array([0.1, 1.3, 0.5, 0.6])
    adv = np.array([-0.2, 0.1, 0.3, 0.4])
    assert zz.ziel_und_stop(opn, fav, adv, 3, 1.2, None) == (1, 1.2, "zone")


def test_ziel_und_stop_fragt_die_1min_kerzen(monkeypatch):
    monkeypatch.setattr(a4, "WARTEN_KERZEN", 1)
    # Kerze 3: bestes 1,5 nach Kerze 2, Stop 1,0; Tief 0,9 und Hoch 2,1 berühren beide Stop und Ziel 2,0.
    opn = np.array([0.0, 0.5, 1.2, 1.4])
    fav = np.array([0.2, 0.9, 1.5, 2.1])
    adv = np.array([-0.1, 0.3, 1.1, 0.9])
    antworten = []

    def zuerst(j, stop):
        antworten.append((j, stop))
        return "ziel"

    assert zz.ziel_und_stop(opn, fav, adv, 3, 2.0, zuerst) == (3, 2.0, "zone")
    assert antworten == [(3, 1.0)]
    assert zz.ziel_und_stop(opn, fav, adv, 3, 2.0, lambda j, stop: "stop") == (3, 1.0, "abfang4h")


def test_zuerst_liest_die_1min_kerzen_und_im_zweifel_der_stop():
    x = np.array
    ns = SimpleNamespace(grenze=x([0, 3]), h1=x([103.0, 104.5, 101.0, 100.0]), l1=x([99.0, 99.5, 98.5, 100.0]))
    # Long, entry 100, r 2: Stop -1 R bei 98, Ziel 2 R bei 104. Kerze 1 erreicht erst das Ziel.
    assert zz.Markt._zuerst(ns, 0, 1, 100.0, 0.5, 2.0, -1.0, 2.0) == "ziel"
    ns2 = SimpleNamespace(grenze=x([0, 3]), h1=x([103.0, 104.5, 101.0]), l1=x([97.5, 99.5, 98.5]))
    assert zz.Markt._zuerst(ns2, 0, 1, 100.0, 0.5, 2.0, -1.0, 2.0) == "stop"   # Kerze 0 erreicht erst den Stop
    ns3 = SimpleNamespace(grenze=x([0, 3]), h1=x([105.0, 101.0, 101.0]), l1=x([97.0, 99.5, 98.5]))
    assert zz.Markt._zuerst(ns3, 0, 1, 100.0, 0.5, 2.0, -1.0, 2.0) == "stop"   # beide in derselben 1-Min.-Kerze
    ns4 = SimpleNamespace(grenze=x([0, 0]), h1=x([]), l1=x([]))
    assert zz.Markt._zuerst(ns4, 0, 1, 100.0, 0.5, 2.0, -1.0, 2.0) == "stop"   # keine 1-Min.-Kerze: der Stop
    # Short: Stop auf adv (Hoch), Ziel auf fav (Tief), beides mit Spread.
    ns5 = SimpleNamespace(grenze=x([0, 2]), h1=x([100.5, 100.0]), l1=x([99.0, 95.0]))
    assert zz.Markt._zuerst(ns5, 0, -1, 100.0, 0.5, 2.0, -1.0, 2.0) == "ziel"  # Ziel bei 95,5 in Kerze 1, Stop 101,5 nie


def test_lade_utc_fasst_zu_5min_kerzen_zusammen(tmp_path):
    idx = pd.to_datetime(["2024-03-04 07:00", "2024-03-04 07:01", "2024-03-04 07:04",
                          "2024-03-04 07:17", "2024-03-04 07:18"])
    df = pd.DataFrame({"utc": idx, "open": [1.0, 2.0, 3.0, 7.0, 8.0], "high": [1.5, 2.5, 3.5, 7.5, 8.5],
                       "low": [0.5, 1.5, 2.5, 6.5, 7.5], "close": [1.2, 2.2, 3.2, 7.2, 8.2]})
    df.to_csv(tmp_path / zz.DATEI, index=False, compression="gzip")
    df5, df1 = zz.lade_utc(tmp_path)
    assert list(df5.index) == [pd.Timestamp("2024-03-04 07:00"), pd.Timestamp("2024-03-04 07:15")]
    k = df5.iloc[0]
    assert (k["open"], k["high"], k["low"], k["close"]) == (1.0, 3.5, 0.5, 3.2)   # leere Kerzen fallen weg
    assert len(df1) == 5


def test_vorab_ist_versiegelt():
    from suche.runde1 import journal_lines, last_value, sha256_text
    assert last_value(journal_lines(), zz.KEY) == sha256_text(zz.VORAB.read_text(encoding="utf-8"))
