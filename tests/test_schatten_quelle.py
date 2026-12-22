"""Zweite Kursquelle des Schatten-Labors (suche/schatten_quelle.py, suche/VORAB_schatten_quelle.yaml)."""
import json

import numpy as np
import pandas as pd
import pytest

from suche import rueckblick_daten as rd
from suche import schatten as sch
from suche import schatten_quelle as sq

MONAT = "2026-11"


def _kurs(ix, saat=1):
    rng = np.random.default_rng(saat)
    c = 100 + np.cumsum(rng.normal(0, 0.05, len(ix)))
    o = np.r_[100, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.02, "low": np.minimum(o, c) - 0.02, "close": c}, index=ix)


def _woche(ix):
    """Handelszeiten wie bei einem Index: So 18:00 bis Fr 17:00 New York, jeden Tag zu zwischen 16:15 und 18:00."""
    ny = ix.tz_localize("UTC").tz_convert(rd.NY)
    m = ny.hour * 60 + ny.minute
    offen = (m < 975) | (m >= 1080)
    return ix[np.asarray(offen & ~((ny.dayofweek == 4) & (m >= 1020)) & (ny.dayofweek != 5) & ~((ny.dayofweek == 6) & (m < 1080)))]


@pytest.fixture()
def welt(tmp_path, monkeypatch):
    """Ein Markt. HistData bis 30.10. als Grunddatei und bis 13.11. als Teilmonat, Capital.com den ganzen November,
    dort mit Kerzen in der Pause und einem kleinen festen Kursunterschied."""
    monkeypatch.setattr(rd, "MAERKTE", {"SPXUSD": ("US500", "index")})
    alle = pd.date_range("2026-08-02 22:00", "2026-11-30 23:55", freq="5min")
    echt = _kurs(alle)
    kurs, kerzen = tmp_path / "daten", tmp_path / "kerzen"
    (kurs / "monate").mkdir(parents=True)
    kerzen.mkdir()

    def hist(von, bis, datei):
        df = echt.loc[_woche(alle)][von:bis].copy()
        df.index = sq.datei_zeit(df.index)
        df.to_csv(datei, index_label="utc", compression="gzip")

    def cap(df):
        aus = pd.DataFrame({f"{x}_{s}": df[x] + d for s, d in (("bid", 0.01), ("ask", 0.05)) for x in sq.OHLC})
        aus["volume"] = 1
        aus.to_csv(kerzen / "US500_MINUTE_5.csv.gz", index_label="utc", compression="gzip")

    hist("2026-08-02", "2026-10-30 21:00", kurs / "SPXUSD_5min.csv.gz")
    hist("2026-11-01 12:00", "2026-11-13 21:00", kurs / "monate" / f"SPXUSD_5min_{MONAT}.csv.gz")
    cap(echt["2026-11-01":])
    v = {"plaetze": {"ab": "2026-08-01", "anteil_wochen": 0.5}, "monat": {"gefuellt_mindestens": 0.9},
         "abgleich": {"kerzen_mindestens": 2000, "fehlt_hoechstens": 0.05, "abweichung_hoechstens": 0.5,
                      "tagesspanne_von": 0.9, "tagesspanne_bis": 1.1}}
    return kurs, kerzen, v, echt, cap


def test_siegel_und_zahlen_der_regeldatei():
    v = sq.lade_vorab(pruefen=True)
    assert v["plaetze"]["anteil_wochen"] == 0.5 and v["abgleich"]["kerzen_mindestens"] == 2000
    assert len(rd.MAERKTE) == v["maerkte"] == 20


def test_uhr_ist_die_genaue_umkehrung():
    for tag in ("2026-07-01", "2026-10-28", "2026-11-04", "2027-03-20"):     # Sommer, Übergang, Winter
        ix = pd.date_range(tag, periods=288, freq="5min")
        assert (rd.echtes_utc(sq.datei_zeit(ix)) == ix).all()


def test_monat_wird_uebernommen_und_vom_labor_gelesen(welt):
    kurs, kerzen, v, echt, _ = welt
    z = sq.uebernehmen(kurs, kerzen, MONAT, v)["SPXUSD"]
    assert z["abgleich"]["fehler"] == [] and z["gefuellt"] > 0.95
    neu = sq.in_utc(pd.read_csv(kurs / "monate" / f"SPXUSD_5min_{MONAT}.csv.gz", index_col=0, parse_dates=True))
    assert neu.index[-1] >= pd.Timestamp("2026-11-30 20:00") and len(neu) == len(_woche(neu.index))   # Pause bleibt leer
    assert np.allclose(neu["close"], echt.loc[neu.index, "close"] + 0.01)                              # Bid, nicht Ask
    assert (kurs / "monate" / "teil" / f"SPXUSD_5min_{MONAT}.csv.gz").exists()                          # Teilmonat bleibt
    assert sch.monat_vollstaendig(sch._letzte_kerze(kurs / "monate" / f"SPXUSD_5min_{MONAT}.csv.gz"), MONAT)
    assert sq.uebernehmen(kurs, kerzen, MONAT, v) == {}                                                 # nur einmal


@pytest.mark.parametrize("fehler,text", [
    (lambda e: e["2026-11-01":].shift(12).dropna(), "Uhr verschoben"),
    (lambda e: _kurs(e["2026-11-01":].index, saat=9), "Kurse weichen zu stark ab"),
    (lambda e: e["2026-11-01":"2026-11-20"], "nicht vollständig"),
])
def test_schlechte_kerzen_aendern_nichts(welt, fehler, text):
    kurs, kerzen, v, echt, cap = welt
    ziel = kurs / "monate" / f"SPXUSD_5min_{MONAT}.csv.gz"
    vorher = ziel.read_bytes()
    cap(fehler(echt))
    with pytest.raises(SystemExit, match=text):
        sq.uebernehmen(kurs, kerzen, MONAT, v)
    assert ziel.read_bytes() == vorher and not (kurs / "monate" / "quelle.json").exists()


def test_ohne_abgleich_nur_wenn_der_markt_schon_bestanden_hat(welt):
    kurs, kerzen, v, _, _ = welt
    (kurs / "monate" / f"SPXUSD_5min_{MONAT}.csv.gz").unlink()
    with pytest.raises(SystemExit, match="noch nie gegen HistData"):
        sq.uebernehmen(kurs, kerzen, MONAT, v)
    (kurs / "monate" / "quelle.json").write_text(json.dumps({"geprueft": ["SPXUSD"], "monate": {}}), encoding="utf-8")
    assert "abgleich" not in sq.uebernehmen(kurs, kerzen, MONAT, v)["SPXUSD"]
