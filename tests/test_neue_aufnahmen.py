"""Gegenprobe Neue Aufnahmen: Siegel und Auswahl der Ereignisse. Nur erfundene Zahlen."""
import numpy as np
import pandas as pd
import yaml

from suche import nachrichten_anders as na
from suche import neue_aufnahmen as neu
from suche.runde1 import journal_lines, last_value, sha256_text

TAG = 86400
REGEL = {"ereignis": {"kontrakt_mindestens_tage": 1, "nicht_in_erster_liste_tage": 14, "abstand_tage": 7}}


def test_siegel_passt_und_trade_ist_derselbe():
    assert last_value(journal_lines(), neu.KEY) == sha256_text(neu.VORAB.read_text(encoding="utf-8"))
    alt = na.lade_regel()[0]["coins"]["aufnahme"]
    t = yaml.safe_load(neu.VORAB.read_text(encoding="utf-8"))["neue_aufnahmen"]["trade"]
    assert (t["stunden_danach"], t["tage"], t["stop"]) == (alt["stunden_danach"], alt["tage"], alt["stop"])


def test_ereignisse_ohne_doppelte_und_ohne_erste_liste():
    roh = pd.DataFrame([("coinbase", "A", "AUSDT", 100 * TAG), ("bithumb", "A", "AUSDT", 103 * TAG), ("bithumb", "B", "BUSDT", 100 * TAG),
                        ("bithumb", "C", "CUSDT", 100 * TAG), ("bithumb", "D", "DUSDT", 100 * TAG), ("bithumb", "E", "EUSDT", 100 * TAG)],
                       columns=["boerse", "coin", "kontrakt", "zeit"])
    erste = pd.DataFrame({"coin": ["B", "C"], "zeit": [90 * TAG, 120 * TAG]})
    beginn = {"AUSDT": (0, 900 * TAG), "BUSDT": (0, 900 * TAG), "CUSDT": (0, 900 * TAG), "DUSDT": (100 * TAG - 3600, 900 * TAG),
              "EUSDT": (0, 100 * TAG + 3600)}
    d = neu.ereignisse(roh, erste, beginn, REGEL)
    assert list(zip(d.boerse, d.coin)) == [("bithumb", "C"), ("coinbase", "A")]                  # B nah an Liste 1, D zu jung, E zu Ende


def test_andere_coins_ohne_den_eigenen_und_ohne_junge():
    t = np.arange(0, 60 * TAG, 3600)
    def reihe(faktor, ab=0):
        k = np.linspace(100, 100 * faktor, len(t))[ab:]
        return {"t": t[ab:], "o": k, "h": k, "l": k, "c": k}

    class Co:
        reihe = {}
    Co.reihe = {"X": reihe(0.5), "Y": reihe(1.0), "Z": reihe(1.1, ab=24 * 20)}
    trade = {"tage": 7, "stop": 0.25}
    regel = {"zahl": 3, "kontrakt_mindestens_tage": 30}
    w = neu.andere(Co, ["X", "Y", "Z"], "X", 40 * TAG, trade, 0.0, regel, np.random.default_rng(1))
    assert w == 0.0                                                                              # nur Y zählt, und Y steht still
