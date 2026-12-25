"""Ein Schluss zum Markt zählt erst, wenn die Position weg ist und der Kurs passt (suche/schluss.py)."""

from __future__ import annotations

import importlib
import inspect

import pytest

from suche import schluss


class Konto:
    def __init__(self, deals=(), fehler=False):
        self.deals, self.fehler = list(deals), fehler

    def positions(self):
        if self.fehler:
            raise RuntimeError("Zeitüberschreitung")
        return [{"market": {"epic": "US500"}, "position": {"dealId": d}} for d in self.deals]


def test_belegt_nur_wenn_die_position_weg_ist_und_der_kurs_passt():
    assert schluss.belegt(Konto(), {"dealStatus": "ACCEPTED", "level": 7296.0}, "D1", 7295.5, 367.3) == (7296.0, {})
    assert schluss.belegt(Konto(), {"dealStatus": "ACCEPTED"}, "D1", 7295.5, 367.3) == (7295.5, {})   # ohne Kurs
    level, info = schluss.belegt(Konto(["D1"]), {"level": 7296.0}, "D1", 7295.5, 367.3)               # noch offen
    assert level is None and info["noch_offen"] is True
    level, info = schluss.belegt(Konto(), {"level": 0.24}, "D1", 7296.0, 367.3)                       # 27.11.2026
    assert level is None and info == {"kurs_bestaetigt": 0.24, "kurs_lauf": 7296.0, "noch_offen": False}
    assert schluss.belegt(Konto(["D2"]), {"level": 7210.0}, "D1", 7296.0, 367.3) == (7210.0, {})     # 86 < 92


@pytest.mark.parametrize("bestaetigt, kurs, abstand", [
    (1525.74, 1557.0, 31.737166),          # 19.12.2026 Ether: bestätigt wurde der Einstiegskurs
    (58993.6, 59891.0, 2842.8),            # 08.12.2026 Nikkei: die Quelle bekam 59.890,3, der Zwilling 59.902,8
    (7000.0, 7296.0, 367.3)])              # vor dem 22.12.2026 noch gebucht, weil näher als ein Stop-Abstand
def test_ein_falsch_bestaetigter_kurs_wird_nicht_gebucht(bestaetigt, kurs, abstand):
    angaben = {"kurs_bestaetigt": bestaetigt, "kurs_lauf": kurs, "noch_offen": False}
    assert schluss.belegt(Konto(["D2"]), {"level": bestaetigt}, "D1", kurs, abstand) == (kurs, angaben)
    assert schluss.belegt(Konto(["D1"]), {"level": bestaetigt}, "D1", kurs, abstand)[0] is None        # liegt noch da
    assert schluss.belegt(Konto(fehler=True), {"level": bestaetigt}, "D1", kurs, abstand)[0] is None   # Liste fehlt
    assert schluss.belegt(Konto(), {"level": 2 * kurs - bestaetigt}, "D1", kurs, abstand)[0] == kurs   # andere Seite


def test_die_grenze_ist_ein_viertel_stop_abstand():
    assert schluss.belegt(Konto(), {"level": 102.5}, "D1", 100.0, 10.0) == (102.5, {})
    assert schluss.belegt(Konto(), {"level": 102.6}, "D1", 100.0, 10.0)[0] == 100.0
    assert schluss.belegt(Konto(), {"level": 110.0}, "D1", 100.0, 10.0)[0] == 100.0
    assert schluss.belegt(Konto(), {"level": 110.1}, "D1", 100.0, 10.0)[0] is None                     # wie bisher
    assert schluss.belegt(Konto(), {"level": 102.6}, "D1", 100.0, -10.0)[0] == 100.0


def test_ohne_liste_der_positionen_zaehlt_der_kurs():
    assert schluss.belegt(Konto(fehler=True), {"level": 7296.0}, "D1", 7295.5, 367.3) == (7296.0, {})
    level, info = schluss.belegt(Konto(fehler=True), {"level": 0.24}, "D1", 7296.0, 367.3)
    assert level is None and info["noch_offen"] is None


def test_grund_und_kurs_nach_einem_schluss_ohne_beleg():
    op = {}
    assert schluss.nach_versuch(op, 100.0, "USER") == (100.0, "USER", False)          # nie versucht: von Hand
    assert schluss.nach_versuch(op, None, "") == (None, "SL", True)                    # wie bisher: Stop geschätzt
    schluss.merken(op, "zeit", 101.5)
    assert schluss.nach_versuch(op, 101.4, "USER") == (101.4, "zeit", False)           # der Bot selbst
    assert schluss.nach_versuch(op, 99.0, "SL") == (99.0, "SL", False)                 # der Stop war schneller
    assert schluss.nach_versuch(op, None, "") == (101.5, "zeit", True)                 # Kurs des Laufs, nicht der Stop


def test_ohne_kurs_des_laufs_zaehlt_nur_die_liste():
    assert schluss.belegt(Konto(), {"level": 0.24}, "D1", None, None) == (0.24, {})
    assert schluss.belegt(Konto(), {}, "D1", None, 5.0)[0] is None                     # gar kein Kurs: nichts buchen
    assert schluss.belegt(Konto(["D1"]), {"level": 7296.0}, "D1", None, None)[0] is None


@pytest.mark.parametrize("name", ["suche.modell_indizes_bot", "suche.vix_sprung_bot", "suche.williams_bot",
                                  "suche.krypto4h_bot", "suche.welt4h_bot", "suche.krypto_bollinger_bot", "suche.tokio_bot", "suche.uebung_bots",
                                  "suche.oel_schock_bot", "suche.us100_vorboerse_bot", "suche.band2h_bot", "suche.buendel_bot", "suche.spaetmelder_bot", "gold.ausbruch4h_bot"])
def test_jeder_bot_bucht_den_schluss_nur_mit_beleg(name):
    modul = __import__(name, fromlist=["x"])
    quelle = inspect.getsource(modul.Lauf.schliesse)
    assert "belegt_pruefung.belegt(" in quelle and '"Schluss nicht belegt"' in quelle


def test_nach_einer_ablehnung_merkt_sich_kein_bot_seinen_grund():
    """Capital.com lehnt den Schluss ab: Die Position liegt sicher noch offen. Merkte sich der Bot trotzdem seinen Grund,
    zählte ein Schluss von Hand danach als seiner, und der Aufstieg ließe den Hand-Ausstieg mitzählen."""
    from gold import ausbruch4h_bot, ausbruch4h_vier, grossbox_bot
    from suche import (buendel_bot, krypto4h_bot, krypto_bollinger_bot, modell_indizes_bot, spaetmelder_bot, tokio_bot,
                       vix_sprung_bot, welt4h_bot, williams_bot)
    klassen = [m.Lauf for m in (ausbruch4h_bot, buendel_bot, grossbox_bot, krypto4h_bot, krypto_bollinger_bot,
                                modell_indizes_bot, spaetmelder_bot, tokio_bot, vix_sprung_bot, welt4h_bot, williams_bot)]
    for klasse in [*klassen, ausbruch4h_vier.Stueck]:
        _, danach = inspect.getsource(klasse.schliesse).split('== "REJECTED":')
        ablehnung = danach.split("return")[0]
        assert "abgelehnt" in ablehnung, klasse.__module__
        assert "schliessen_versucht" not in ablehnung and "merken(" not in ablehnung, klasse.__module__


def test_die_aelteren_bots_buchen_den_schluss_nur_mit_beleg():
    """Rücksetzer (demo_bots, us500), London, Vortag, Noise und Nasdaq Noise schließen nicht in Lauf.schliesse."""
    from suche import demo_bots, london_bot, r6_bots
    for funktion in (demo_bots.run, london_bot.run, r6_bots._schliessen):
        quelle = inspect.getsource(funktion)
        assert quelle.count("close_position(") == 1 and "belegt_pruefung.belegt(" in quelle
        assert '"Schluss nicht belegt"' in quelle


AUF = "2026-12-21T07:01:56"


def az(zeit, source, level, *actions):
    return {"dateUTC": f"2026-12-21T{zeit}", "source": source, "level": level, "actions": list(actions)}


@pytest.mark.parametrize("actions", [(), ("POSITION_CLOSED",)])
def test_ein_schluss_von_hand_wird_gefunden_auch_ohne_actions(actions):
    """Die Eröffnung durch den Bot steht dort auch als USER, eine Minute nach der Startzeit des Laufs."""
    zeilen = [az("12:30:10.100", "USER", 4050.0, *actions), az("07:02:58.500", "USER", 4000.0)]
    assert schluss.schluss_zeile(zeilen, AUF, 4000.0)["level"] == 4050.0


def test_die_eroeffnung_gilt_nie_als_schluss():
    assert schluss.schluss_zeile([az("07:02:58.500", "USER", 4000.0)], AUF, 4000.0) is None
    assert schluss.schluss_zeile([az("07:02:58.500", "USER", 4000.3)], AUF, 4000.0) is None   # Füllkurs etwas anders
    assert schluss.schluss_zeile([az("07:09:00.000", "USER", 4000.0)], AUF + "+00:00", 4000.0) is None
    assert schluss.schluss_zeile([], AUF, 4000.0) is None
    assert schluss.schluss_zeile([az("", "USER", 4050.0), az("09:00:00", "USER", None)], AUF, 4000.0) is None


def test_ein_nachgezogener_stop_gilt_nie_als_schluss():
    """Der Bot schiebt den Stop, das steht als USER mit einem Kurs in der Aktivität. Schließt die Position danach und der
    Broker zeigt den Schluss noch nicht, darf dieser Kurs nicht gebucht werden."""
    from gold.bot.runner import close_activity
    zeilen = [az("07:02:58.500", "USER", 4000.0, "POSITION_OPENED"), az("09:00:00", "USER", 4012.0, "STOP_LIMIT_AMENDED")]
    assert schluss.schluss_zeile(zeilen, AUF, 4000.0) is None and close_activity(zeilen, AUF) is None


def test_ein_eindeutiger_schluss_geht_vor():
    zeilen = [az("09:00:00", "SL", 3960.0), az("09:00:05", "USER", 3970.0), az("07:02:00", "USER", 4000.0)]
    assert schluss.schluss_zeile(zeilen, AUF, 4000.0)["source"] == "SL"
    assert schluss.schluss_zeile([az("09:00:00", "DEALER", 10.0)], AUF, 9.0) is None
    assert schluss.schluss_zeile([az("09:00:00", "DEALER", 10.0)], AUF, 9.0, ("SL", "DEALER"))["level"] == 10.0


@pytest.mark.parametrize("name", ["gold.ausbruch4h_bot", "gold.zonen_bot", "suche.krypto_bollinger_bot", "suche.krypto4h_bot",
                                  "suche.modell_indizes_bot", "suche.vix_sprung_bot", "suche.williams_bot",
                                  "suche.welt4h_bot", "suche.spaetmelder_bot"])
def test_neun_bots_suchen_den_schluss_mit_derselben_funktion(name):
    assert "belegt_pruefung.schluss_zeile(rows" in inspect.getsource(importlib.import_module(name))
