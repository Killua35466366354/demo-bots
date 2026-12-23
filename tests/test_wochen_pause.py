"""Tests für suche/wochen_pause.py (suche/VORAB_wochen_pause.yaml). Nur erfundene Trades, kein echtes Ergebnis."""
import numpy as np
import pandas as pd
import pytest

try:
    from suche import wochen_pause as wp
except ImportError:                      # solange das Programm noch neben dieser Datei liegt
    import wochen_pause as wp

# Handelswoche 10: Sonntag 12.01.2025, 22:00 UTC (17:00 New York, Winterzeit) bis Sonntag 19.01.2025, 22:00 UTC.


def _a(zeilen):
    """zeilen: (bot, ein, aus, r) in UTC"""
    return wp.Ablauf(wp.vorbereiten(pd.DataFrame([(b, "GOLD", e, x, r) for b, e, x, r in zeilen],
                                                 columns=["id", "markt", "ein", "aus", "r"])))


def _gesperrt(a, fassung="bot_woche"):
    maske, _ = a.pausen(fassung)
    return [(b, e.strftime("%d.%m. %H:%M")) for b, e, m in zip(a.t["id"], a.t["ein"], maske) if m]


def _woche(utc):
    w, lage = wp.handelswoche(pd.Series([utc]))
    return int(w[0]), int(lage[0])


# --- Regeldatei -------------------------------------------------------------------------------------------------------

def test_regeldatei_versiegelt_und_im_programm():
    cfg = wp.check_vorab()
    assert set(wp.FASSUNGEN) <= set(cfg["fassungen"]) and len(cfg["trades"]["bots"]) == 11
    zufall, holm, probe = cfg["messen"]["zufall"], cfg["messen"]["holm"], cfg["probelauf"]
    assert "10.000 Läufen" in zufall and f"Startwert {wp.SAAT}" in zufall and wp.LAEUFE == 10_000
    assert all(f"{p:.4f}".replace(".", ",") in holm for p in wp.ALTE_P.values()) and len(wp.ALTE_P) == 7
    assert f"200 Läufe (Startwert {wp.SAAT_PROBE})" in probe["ohne_vorteil"] and "500" in probe["ohne_vorteil"]
    assert "0,15 R" in probe["mit_vorteil"] and "0,0056" in probe["mit_vorteil"]
    assert "104 ganze Handelswochen" in cfg["hauptzeitraum"] and "−5 R" in cfg["fassungen"]["gruppe_woche"]


def test_andere_pruefsumme_haelt_an(tmp_path, monkeypatch):
    (tmp_path / "liste.csv").write_text("id\n", encoding="utf-8")
    monkeypatch.setattr(wp, "PROJEKT", tmp_path)
    with pytest.raises(SystemExit, match="andere Prüfsumme"):
        wp.laden({"trades": {"datei": "Projektordner liste.csv", "sha256": "0" * 64, "bots": ["a"]}})
    andere = tmp_path / "VORAB_wochen_pause.yaml"
    andere.write_text(wp.VORAB.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    monkeypatch.setattr(wp, "VORAB", andere)
    with pytest.raises(SystemExit, match="nicht im Protokoll"):
        wp.check_vorab()


# --- Woche und Sommerzeit ---------------------------------------------------------------------------------------------

def test_woche_beginnt_sonntag_17_uhr_new_york():
    assert _woche("2024-11-03 21:59:59")[0] == -1
    assert _woche("2024-11-03 22:00:00") == (0, 0)
    assert _woche("2026-11-01 21:59:59")[0] == 103        # letzte Sekunde der 104. Woche
    assert _woche("2026-11-01 22:00:00")[0] == 104


def test_sommerzeitwechsel_new_york():
    # New York stellt am 09.03.2025 vor und am 02.11.2025 zurück. 17:00 New York ist dann 21:00 statt 22:00 UTC.
    assert _woche("2025-03-02 22:00:00")[1] == 0 and _woche("2025-03-09 21:00:00")[1] == 0
    assert _woche("2025-03-09 20:59:59")[0] + 1 == _woche("2025-03-09 21:00:00")[0]
    assert _woche("2025-10-26 21:00:00")[1] == 0 and _woche("2025-11-02 22:00:00")[1] == 0
    assert _woche("2025-11-02 21:59:59")[0] + 1 == _woche("2025-11-02 22:00:00")[0]
    # Dienstag 10:00 New York hat vor und nach dem Wechsel dieselbe Lage in der Woche.
    assert _woche("2025-03-04 15:00:00")[1] == _woche("2025-03-11 14:00:00")[1] == (24 + 17) * 3600


def test_pause_endet_in_der_wechselwoche_eine_stunde_frueher_in_utc():
    a = _a([("a", "2025-03-04 10:00", "2025-03-04 11:00", -1.0),
            ("a", "2025-03-09 20:30", "2025-03-10 11:00", 1.0),      # 16:30 New York, noch die alte Woche
            ("a", "2025-03-09 21:30", "2025-03-10 12:00", 1.0)])     # 17:30 New York, neue Woche
    assert _gesperrt(a) == [("a", "09.03. 20:30")]


def test_nur_einstiege_im_hauptzeitraum():
    a = _a([("a", "2024-11-01 10:00", "2024-11-04 10:00", -9.0),     # angebrochene Woche, zählt nicht
            ("a", "2024-11-05 10:00", "2024-11-05 11:00", 1.0),
            ("a", "2026-10-30 10:00", "2026-11-03 10:00", 1.0),
            ("a", "2026-11-02 10:00", "2026-11-02 11:00", 1.0)])     # Woche 105
    assert a.n == 2 and _gesperrt(a) == []


# --- Pause je Bot -----------------------------------------------------------------------------------------------------

def test_pause_beginnt_und_montag_wieder_an():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", -1.0),     # Montag im Minus
            ("a", "2025-01-14 10:00", "2025-01-14 11:00", 3.0),      # gesperrt
            ("a", "2025-01-17 10:00", "2025-01-17 11:00", -2.0),     # gesperrt, zählt auch nicht für die nächste Woche
            ("a", "2025-01-19 23:00", "2025-01-20 11:00", 1.0),      # Sonntagabend, neue Woche: wieder an
            ("a", "2025-01-21 10:00", "2025-01-21 11:00", 1.0),
            ("b", "2025-01-14 10:00", "2025-01-14 11:00", 1.0)])     # anderer Bot handelt weiter
    assert _gesperrt(a) == [("a", "14.01. 10:00"), ("a", "17.01. 10:00")]
    _, liste = a.pausen("bot_woche")
    assert [(p["wer"], p["woche"]) for p in liste] == [("a", 10)]


def test_pause_erst_wenn_die_summe_kippt():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", 2.0),
            ("a", "2025-01-14 10:00", "2025-01-14 11:00", -1.0),     # Summe +1: weiter
            ("a", "2025-01-15 10:00", "2025-01-15 11:00", -1.5),     # Summe −0,5: Pause
            ("a", "2025-01-16 10:00", "2025-01-16 11:00", 1.0)])
    assert _gesperrt(a) == [("a", "16.01. 10:00")]


def test_gleichstand_ist_keine_pause():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", 0.1),
            ("a", "2025-01-13 12:00", "2025-01-13 13:00", 0.2),
            ("a", "2025-01-13 14:00", "2025-01-13 15:00", -0.3),     # genau 0, auch mit Rechenrest
            ("a", "2025-01-14 10:00", "2025-01-14 11:00", 1.0),
            ("b", "2025-01-13 10:00", "2025-01-13 11:00", -0.1),
            ("b", "2025-01-13 10:30", "2025-01-13 12:00", 0.1),      # läuft schon, holt auf 0 auf, Pause bleibt
            ("b", "2025-01-14 10:00", "2025-01-14 11:00", 1.0)])
    assert _gesperrt(a) == [("b", "14.01. 10:00")]


def test_einstieg_zur_selben_zeit_wie_der_schluss_ist_frei():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", -1.0),
            ("a", "2025-01-13 11:00", "2025-01-13 12:00", 1.0),      # der Schluss um 11:00 ist noch nicht bekannt
            ("a", "2025-01-13 11:01", "2025-01-13 12:00", 1.0)])
    assert _gesperrt(a) == [("a", "13.01. 11:01")]


def test_schluesse_zur_selben_zeit_werden_zusammen_gebucht():
    a = _a([("a", "2025-01-13 09:00", "2025-01-13 11:00", -1.0),
            ("a", "2025-01-13 10:00", "2025-01-13 11:00", 1.5),      # zusammen +0,5, egal in welcher Reihenfolge
            ("a", "2025-01-14 10:00", "2025-01-14 11:00", 1.0)])
    assert _gesperrt(a) == []


def test_laufender_trade_laeuft_weiter_und_hebt_die_pause_nicht_auf():
    a = _a([("a", "2025-01-13 09:00", "2025-01-15 11:00", 5.0),      # läuft beim Beginn der Pause schon
            ("a", "2025-01-13 10:00", "2025-01-13 11:00", -1.0),     # Pause ab Montag 11:00
            ("a", "2025-01-16 10:00", "2025-01-16 11:00", 1.0)])     # Summe wäre +4, die Pause bleibt
    maske, _ = a.pausen("bot_woche")
    assert _gesperrt(a) == [("a", "16.01. 10:00")]
    assert a.r[~maske].sum() == 4.0                                  # der laufende Trade zählt mit


def test_trade_ueber_das_wochenende_zaehlt_in_der_woche_seines_schlusses():
    a = _a([("a", "2025-01-16 10:00", "2025-01-20 11:00", -1.0),     # Beginn Woche 10, Schluss Woche 11
            ("a", "2025-01-17 10:00", "2025-01-17 11:00", 1.0),      # frei, das Minus kommt erst am Montag
            ("a", "2025-01-21 10:00", "2025-01-21 11:00", 1.0)])     # gesperrt
    assert _gesperrt(a) == [("a", "21.01. 10:00")]


def test_gesperrter_trade_zaehlt_auch_in_der_folgewoche_nicht():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", -1.0),
            ("a", "2025-01-16 10:00", "2025-01-20 11:00", -3.0),     # gesperrt, hätte am Montag geschlossen
            ("a", "2025-01-21 10:00", "2025-01-21 11:00", 1.0)])     # darum frei
    assert _gesperrt(a) == [("a", "16.01. 10:00")]


# --- Pause der Gruppe -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("dritter, frei", [(-1.0, False), (-0.99, True)])
def test_gruppe_ab_genau_minus_fuenf(dritter, frei):
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", -2.0),
            ("b", "2025-01-13 12:00", "2025-01-13 13:00", -2.0),     # −4: noch frei
            ("c", "2025-01-14 10:00", "2025-01-14 11:00", dritter),
            ("d", "2025-01-15 10:00", "2025-01-15 11:00", 1.0),
            ("a", "2025-01-20 10:00", "2025-01-20 11:00", 1.0)])     # neue Woche
    assert _gesperrt(a, "gruppe_woche") == ([] if frei else [("d", "15.01. 10:00")])


# --- Zufall, Holm, Urteil ---------------------------------------------------------------------------------------------

def test_tafel_verschiebt_die_pause_mit_uhrzeit_in_new_york():
    # Pause in Woche 10 ab Montag 06:00 New York. In Woche 40 (Sommerzeit) sind das 10:00 UTC statt 11:00 UTC.
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", -1.0),
            ("a", "2025-01-14 10:00", "2025-01-14 11:00", 3.0),
            ("a", "2025-08-11 10:00", "2025-08-11 12:00", 7.0),      # genau 06:00 New York: nicht danach
            ("a", "2025-08-11 10:30", "2025-08-11 12:00", 5.0),
            ("b", "2025-08-12 10:00", "2025-08-12 11:00", 9.0)])     # anderer Bot, nie von dieser Pause getroffen
    _, liste = a.pausen("bot_woche")
    tafel = wp.verschiebe_tafel(a, liste, a.r)
    assert tafel[10, 10] == 3.0 and tafel[10, 40] == 5.0 and tafel.sum() == 8.0
    d = wp.abstand_zum_mittel(a, a.r)
    assert d[a.t["id"] == "b"].tolist() == [0.0] and d[a.t["id"] == "a"].tolist() == [-4.5, -0.5, 3.5, 1.5]


class _Reihe:
    """Zufall mit fester Folge von Mischungen."""
    def __init__(self, folge):
        self.folge = iter(folge)

    def permutation(self, n):
        return next(self.folge)


def test_p_zaehlt_laeufe_die_so_klein_sind_wie_das_echte():
    tafel = np.zeros((wp.WOCHEN, wp.WOCHEN))
    tafel[0, 0], tafel[0, 1], tafel[0, 2] = -2.0, -3.0, 4.0
    gleich = np.arange(wp.WOCHEN)
    eins, zwei = gleich.copy(), gleich.copy()
    eins[[0, 1]], zwei[[0, 2]] = [1, 0], [2, 0]
    t, p = wp.zufall_p(tafel, 3, _Reihe([gleich, eins, zwei]))
    assert t == -2.0 and p == (1 + 2) / 4


def test_messen_passt_zu_den_gesperrten_trades():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", -1.0), ("a", "2025-01-14 10:00", "2025-01-14 11:00", -3.0),
            ("a", "2026-01-13 10:00", "2026-01-13 11:00", -1.0), ("a", "2026-01-14 10:00", "2026-01-14 11:00", 2.0),
            ("a", "2026-02-10 10:00", "2026-02-10 11:00", 2.0)])
    e = wp.messen(a, "bot_woche", 20, np.random.default_rng(1))
    assert (e["gesperrt"], e["wochen_mit_pause"], e["S"], e["S_haelfte_1"], e["S_haelfte_2"], e["S_ab_2026"]) == \
        (2, 2, -1.0, -3.0, 2.0, 2.0)
    assert e["T"] == pytest.approx(-1.0 - 2 * a.r.mean())
    g = wp.gesperrte_liste(a, "bot_woche")
    assert g["woche"].tolist() == [11, 63] and g["pause_beginn"].astype(str).tolist() == ["2025-01-13 11:00:00", "2026-01-13 11:00:00"]


def test_probelauf_mischt_nur_im_eigenen_bot_und_laesst_die_trades_heil():
    a = _a([("a", f"2025-01-{t} 10:00", f"2025-01-{t} 11:00", r) for t, r in [(13, 1.0), (14, -2.0), (15, 3.0)]]
           + [("b", f"2025-01-{t} 12:00", f"2025-01-{t} 13:00", r) for t, r in [(13, 10.0), (14, -20.0)]])
    vorher = a.r.copy()
    r = wp.mische_r(a, np.random.default_rng(3))
    assert sorted(r[a.je_bot["a"]]) == [-2.0, 1.0, 3.0] and sorted(r[a.je_bot["b"]]) == [-20.0, 10.0]
    p = wp.probelauf(a, np.random.default_rng(3), 0.15, laeufe=3, mischungen=5)
    assert set(p) == set(wp.FASSUNGEN) and (a.r == vorher).all()


def test_holm_ueber_neun():
    h = wp.beweiskraft.holm({"bot_woche": 0.0055, "gruppe_woche": 0.0062}, alte=wp.ALTE_P)
    assert h["bot_woche"]["grenze"] == pytest.approx(0.05 / 9) and h["bot_woche"]["bestanden"]
    assert h["gruppe_woche"]["grenze"] == pytest.approx(0.05 / 8) and h["gruppe_woche"]["bestanden"]
    assert not wp.beweiskraft.holm({"bot_woche": 0.0056}, alte=wp.ALTE_P, anzahl=9)["bot_woche"]["bestanden"]


def test_urteil_verlangt_jede_huerde():
    gut = {"gesperrt": 100, "wochen_mit_pause": 15, "S": -9.0, "S_haelfte_1": -4.0, "S_haelfte_2": -5.0, "S_ab_2026": -1.0}
    ja, nein = {"bestanden": True}, {"bestanden": False}
    assert wp.urteil(gut, ja, True)["wort"] == "bestanden"
    assert wp.urteil(gut, nein, True)["wort"] == "durchgefallen" and not wp.urteil(gut, ja, False)["bestanden"]
    for feld in ("S", "S_haelfte_1", "S_haelfte_2", "S_ab_2026"):
        assert wp.urteil({**gut, feld: 0.0}, ja, True)["wort"] == "durchgefallen"
    assert wp.urteil({**gut, "gesperrt": 99}, ja, True)["wort"] == "greift zu selten"
    assert wp.urteil({**gut, "wochen_mit_pause": 14}, ja, True)["wort"] == "greift zu selten"


def test_auskunft_tal_woche_monat_und_kleinerer_einsatz():
    a = _a([("a", "2025-01-13 10:00", "2025-01-13 11:00", 2.0), ("a", "2025-01-14 10:00", "2025-01-14 11:00", -3.0),
            ("a", "2025-01-15 10:00", "2025-01-15 11:00", -1.0),     # gesperrt
            ("a", "2025-02-03 10:00", "2025-02-03 11:00", 5.0)])
    maske, liste = a.pausen("bot_woche")
    x = wp.auskunft(a, maske, liste)
    assert x["ohne_pause"]["tal"] == 4.0 and x["mit_pause"]["tal"] == 3.0
    assert x["ohne_pause"]["schlechteste_woche"] == -2.0 and x["mit_pause"]["schlechtester_monat"] == -1.0
    assert x["fester_einsatz_gleich_tief"]["anteil"] == 0.75 and x["fester_einsatz_gleich_tief"]["summe_r"] == 2.25
    assert x["je_bot"]["a"] == {"trades": 4, "gesperrt": 1, "S": -1.0, "summe_ohne": 3.0, "summe_mit": 4.0, "wochen_mit_pause": 1}


def test_tal_beginnt_bei_null_und_bucht_gleiche_zeit_zusammen():
    z = pd.Series(pd.to_datetime(["2025-01-13 11:00", "2025-01-13 11:00", "2025-01-13 12:00"]))
    assert wp.tiefstes_tal(z, np.array([-3.0, 2.0, -1.0])) == 2.0
