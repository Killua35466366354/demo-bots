"""Tests für suche/termin_runde.py (Ruhiger Termin-Bot). Nur erfundene Kurse, keine Kursdateien."""
import numpy as np
import pandas as pd
import yaml

from suche import termin_runde as tr
from suche.runde1 import sha256_text

D = lambda s: np.datetime64(s, "D")                                  # noqa: E731


def test_boersentage_ohne_wochenende_und_feiertage():
    bt = tr.boersentage(np.array(["2025-07-04"], dtype="datetime64[D]"), "2025-06-30", "2025-07-08")
    assert [str(x) for x in bt] == ["2025-06-30", "2025-07-01", "2025-07-02", "2025-07-03", "2025-07-07", "2025-07-08"]


def test_feiertag_am_montag_gibt_donnerstag_und_freitag():
    paare = tr.vor_feiertagen(np.array(["2025-01-20"], dtype="datetime64[D]"))   # Martin Luther King Day
    assert paare == [(D("2025-01-16"), D("2025-01-17"))]


def test_karfreitag_und_ostermontag_geben_ein_paar():
    paare = tr.vor_feiertagen(np.array(["2025-04-18", "2025-04-21"], dtype="datetime64[D]"))
    assert paare == [(D("2025-04-16"), D("2025-04-17"))]


def test_ezb_donnerstag_gibt_dienstag_und_mittwoch():
    paare = tr.vor_terminen(np.array(["2025-03-06"], dtype="datetime64[D]"), np.array([], dtype="datetime64[D]"))
    assert paare == [(D("2025-03-04"), D("2025-03-05"))]


def test_zusammenlegen_haelt_durch():
    paare = [(D("2025-04-16"), D("2025-04-17"), "feiertag"), (D("2025-04-15"), D("2025-04-16"), "ezb"),
             (D("2025-05-01"), D("2025-05-02"), "feiertag")]
    assert tr.zusammenlegen(paare) == [(D("2025-04-15"), D("2025-04-17"), "ezb+feiertag"),
                                       (D("2025-05-01"), D("2025-05-02"), "feiertag")]


def test_kalender_datei_und_pruefsumme():
    kal = tr.kalender()
    assert D("2025-01-09") in kal["feiertage"]["NYSE"]                  # Trauertag Carter
    assert D("2022-09-19") in kal["feiertage"]["XLON"]                  # Staatsbegräbnis
    assert D("2025-04-17") in kal["ezb"] and len(kal["ezb"]) == 96
    cfg = yaml.safe_load(tr.VORAB.read_text(encoding="utf-8"))["termin_runde"]
    assert cfg["daten"]["kalender_sha256"] == sha256_text(tr.KALENDER.read_text(encoding="utf-8"))


def test_dax_ezb_vor_karfreitag_wird_ein_trade():
    cfg = tr.lade_vorab(pruefen=False)
    paare = tr.termin_paare("GRXEUR", cfg["regeln"]["termin_ruhig"], tr.kalender())
    assert (D("2025-04-15"), D("2025-04-17"), "ezb+feiertag") in paare
    assert not any(a == D("2025-04-16") for a, _, _ in paare)


class _Markt:
    """Erfundener US-Markt mit 5-Minuten-Kerzen von 18:00 New York am Vorabend bis 16:15, am 03.07.2025 nur bis 13:15."""
    def __init__(self, tage: list[str], kurz: dict[str, str]):
        zeiten = []
        for tag in tage:
            ende = kurz.get(tag, "16:10")
            ab = pd.Timestamp(tag) - pd.Timedelta(days=1) + pd.Timedelta(hours=18)
            bis = pd.Timestamp(f"{tag} {ende}")
            zeiten += list(pd.date_range(ab, bis, freq="5min"))
        ny = pd.DatetimeIndex(zeiten)
        self.sym, self.n = "SPXUSD", len(ny)
        self.t = ny.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
        tag = (ny + pd.Timedelta(hours=7)).normalize().values.astype("datetime64[D]")
        self.tage, self.first = np.unique(tag, return_index=True)
        self.tix = np.searchsorted(self.tage, tag)
        self.gi = np.arange(len(self.tage))
        self.gpos = np.arange(len(self.tage))
        self.gtag = self.tage
        self.atr_vor = np.full(len(self.tage), 40.0)
        self.o = np.full(self.n, 6000.0)


def _p():
    return {"toleranz_min": 10, "stop_atr": 3.0, "ort": {"SPXUSD": {"boerse": "NYSE", "zone": "America/New_York",
                                                                     "schluss_min": 960}}}


def test_regel_kauft_zum_schluss_und_verkauft_am_kurzen_tag_frueher():
    m = _Markt(["2025-06-30", "2025-07-01", "2025-07-02", "2025-07-03"], {"2025-07-03": "13:10"})
    kal = {"feiertage": {"NYSE": np.array(["2025-07-04"], dtype="datetime64[D]")}, "ezb": np.array([], dtype="datetime64[D]")}
    sig = tr.regel_termin(m, {}, _p(), kal)
    assert len(sig) == 1
    s = sig[0]
    assert m.t[s["i0"]] == np.datetime64("2025-07-02T20:00")              # 16:00 New York (Sommerzeit)
    assert s["t_max"] == np.datetime64("2025-07-03T17:10")                # letzte Kerze vor 16:00 am kurzen Tag
    assert s["d"] == 1 and s["sd"] == 120.0 and s["teil"] == "feiertag"


def test_regel_ohne_handelstag_kein_trade():
    m = _Markt(["2025-06-30", "2025-07-01", "2025-07-03"], {})           # 02.07. fehlt in den Kursen
    kal = {"feiertage": {"NYSE": np.array(["2025-07-04"], dtype="datetime64[D]")}, "ezb": np.array([], dtype="datetime64[D]")}
    assert tr.regel_termin(m, {}, _p(), kal) == []
    assert tr.kerze_zum_schluss(m, D("2025-07-02"), 960, "America/New_York", 10) == -1
