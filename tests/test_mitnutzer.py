"""Geteilte Konten werden nie automatisch vergeben (suche/mitnutzer.py, suche/demo_pruefung.py; Befund B-04 der
Projekt-Prüfung vom 11.11.2026). Konten stehen hier nur mit erfundenen Nummern oder den letzten 4 Stellen."""
import json
import re
from pathlib import Path

import pytest

from gold.bot import konten
from suche import demo_pruefung as dp
from suche import mitnutzer as mn

ROOT = Path(__file__).resolve().parents[1]
RG = {"frueh": {"ab_trades": 15, "wechsel_wenn_pf_unter": 0.6},
      "urteil": {"ab_trades": 40, "wechsel_wenn_pf_unter": 1.0, "wechsel_mit_ersatz_wenn_pf_unter": 1.2}}


def _welt(tmp_path, frei):
    f = tmp_path / "t.jsonl"
    f.write_text("")
    kont = {"zuordnung": {"b1": "1001", "gold-cb": "1000"}, "frei": list(frei)}
    pf = {"bots": [{"rang": 1, "id": "b1", "name": "B1", "bestanden": True, "rolle": "aktiv"},
                   {"rang": 2, "id": "x", "name": "X", "bestanden": True, "rolle": "nicht_gewaehlt"}]}
    return kont, pf, {"b1": f, "x": f}


def test_ohne_mitnutzer_bekommt_die_naechste_bestandene_strategie_das_freie_konto(tmp_path):
    kont, pf, dateien = _welt(tmp_path, ["1005"])
    log, _ = dp.pruefen(kont, pf, {}, "2026-12-01T10:00:00", RG, dateien)
    assert kont["zuordnung"]["x"] == "1005" and kont["frei"] == []
    assert [e["event"] for e in log] == ["freies Konto vergeben"]


def test_geteiltes_konto_bleibt_frei_und_wird_nur_einmal_gemeldet(tmp_path):
    kont, pf, dateien = _welt(tmp_path, ["1005"])
    mit = {"1005": ["gold-staffel", "scalp-de40"]}
    log, _ = dp.pruefen(kont, pf, {}, "2026-12-01T10:00:00", RG, dateien, mit=mit)
    assert "x" not in kont["zuordnung"] and kont["frei"] == ["1005"]
    assert [e["event"] for e in log] == ["freies Konto bleibt bei den Mitnutzern"]
    assert log[0]["konto"] == "…1005" and log[0]["bots"] == ["gold-staffel", "scalp-de40"]
    # zweiter Lauf: still, das Konto bleibt weiter frei stehen
    assert dp.pruefen(kont, pf, {}, "2026-12-01T10:15:00", RG, dateien, mit=mit)[0] == []
    assert kont["frei"] == ["1005"] and "x" not in kont["zuordnung"]
    # ändert sich die Besetzung, steht es einmal neu im Log
    mit2 = {"1005": ["gold-staffel"]}
    assert len(dp.pruefen(kont, pf, {}, "2026-12-01T10:30:00", RG, dateien, mit=mit2)[0]) == 1


def test_ein_zweites_freies_konto_ohne_mitnutzer_wird_weiter_vergeben(tmp_path):
    kont, pf, dateien = _welt(tmp_path, ["1005", "1006"])
    log, _ = dp.pruefen(kont, pf, {}, "2026-12-01T10:00:00", RG, dateien, mit={"1005": ["scalp-us100"]})
    assert kont["zuordnung"]["x"] == "1006" and kont["frei"] == ["1005"]
    assert {e["event"] for e in log} == {"freies Konto bleibt bei den Mitnutzern", "freies Konto vergeben"}


def test_labor_und_mess_bots_bekommen_kein_geteiltes_konto():
    lb = {"frei_lassen": 0, "bots": {"lab": {"konto": "1005"}}}
    kont = {"zuordnung": {}, "frei": ["1005"], "abgeloest": {"lab": {"an": None, "grund": "Kirons Auswahl"}}}
    assert dp.labor_vergeben(kont, lb, {"lab"}, {}, "2026-12-01T10:00:00", frozenset({"1005"})) == []
    assert kont["frei"] == ["1005"] and "lab" not in kont["zuordnung"]
    assert dp.labor_vergeben(kont, lb, {"lab"}, {}, "2026-12-01T10:00:00")[0]["event"] == "Labor-Konto vergeben"
    mb = {"mess": {"konto": "1007"}, "vergabe": {"frei_lassen": 0}}
    kont = {"zuordnung": {}, "frei": ["1007"]}
    assert dp.mess_vergeben(kont, mb, {"mess"}, "2026-12-01T10:00:00", frozenset({"1007"})) == []
    assert dp.mess_vergeben(kont, mb, {"mess"}, "2026-12-01T10:00:00")[0]["event"] == "Mess-Konto vergeben"


def test_geteilte_konten_zaehlen_im_labor_nicht_als_freie_reserve():
    lb = {"frei_lassen": 1, "bots": {"lab": {"konto": "1006"}}}
    kont = {"zuordnung": {}, "frei": ["1005", "1006"], "abgeloest": {"lab": {"an": None, "grund": "Kirons Auswahl"}}}
    # 1005 ist geteilt: es bleibt nur 1006 als freies Konto, und eines muss frei bleiben
    assert dp.labor_vergeben(kont, lb, {"lab"}, {}, "2026-12-01T10:00:00", frozenset({"1005"})) == []


def test_abloesung_auf_geteiltem_konto_nennt_die_mitnutzer(tmp_path):
    kont, pf, dateien = _welt(tmp_path, [])
    dateien["b1"].write_text("".join(json.dumps({"bot": "b1", "r": r, "closed_utc": f"2026-11-05T10:{i:02d}:00"}) + "\n"
                                     for i, r in enumerate([1.0] * 5 + [-1.0] * 10)))
    log, _ = dp.pruefen(kont, pf, {}, "2026-12-01T10:00:00", RG, dateien, mit={"1001": ["gold-grossbox"]})
    assert log[0]["event"] == "Bot abgelöst" and log[0]["an"] == "x" and log[0]["mitnutzer"] == ["gold-grossbox"]


def test_liste_nicht_lesbar_sperrt_jedes_freie_konto(monkeypatch):
    def kaputt():
        raise RuntimeError("Bot-Code fehlt")
    monkeypatch.setattr(mn, "konten", kaputt)
    mit = dp.mitnutzer_konten({"frei": ["1005", "1006"]})
    assert set(mit) == {"1005", "1006"} and "nicht lesbar" in mit["1005"][0]


def _unter_pruefung(kont, *bots):
    """Konten dieser Bots der Prüfung. Die Prüfung kann jeden davon jederzeit ablösen. Dann hat er kein Konto mehr, und das
    muss im Stand stehen (abgeloest) oder in BEENDET. Ein Bot, der ohne Eintrag fehlt, macht den Test rot."""
    from suche.r6_bots import BEENDET
    zuordnung, weg = kont["zuordnung"], kont.get("abgeloest") or {}
    ohne = [b for b in bots if b not in zuordnung and b not in weg and b not in BEENDET]
    assert not ohne, f"ohne Konto und nicht abgelöst: {ohne}"
    return [str(zuordnung[b]) for b in bots if b in zuordnung]


def test_abgeloeste_bots_haben_kein_konto_und_ein_fehlender_faellt_auf():
    kont = {"zuordnung": {"a": 1001, "b": "1002"}, "abgeloest": {"c": {"an": None}}}
    assert _unter_pruefung(kont, "a", "b", "c") == ["1001", "1002"]
    with pytest.raises(AssertionError, match="nicht abgelöst"):
        _unter_pruefung(kont, "a", "d")


def test_liste_kommt_aus_dem_code_der_bots():
    from gold import ausbruch4h_bot, ausbruch4h_vier, grossbox_bot, hand_bot, pine5m_bot, zonen_bot
    from suche import gold_praezise_bot, gold_staffel_bot, krypto_bollinger_bot, modell_indizes_bot, scalper_bot, vix_sprung_bot
    from suche import band2h_bot, buendel_bot, krypto4h_bot, nachlegen_bot, oel_schock_bot, spaetmelder_bot, tokio_bot, uebung_bots
    from suche import us100_vorboerse_bot, welt4h_bot, williams_bot
    alle = {b["bot"]: b for b in mn.bots()}
    erwartet = ({b.bot_id for b in scalper_bot.BOTS} | {b.bot_id for b in pine5m_bot.BOTS}
                | {gold_staffel_bot.BOT_ID, grossbox_bot.BOT_ID, hand_bot.BOT_ID, zonen_bot.BOT_ID,
                   ausbruch4h_bot.BOT_ID, ausbruch4h_vier.BOT_ID, welt4h_bot.BOT_ID, krypto_bollinger_bot.BOT_ID, modell_indizes_bot.BOT_ID,
                   vix_sprung_bot.BOT_ID, williams_bot.BOT_ID, krypto4h_bot.BOT_ID, buendel_bot.BOT_ID,
                   buendel_bot.GOLD_ID, buendel_bot.V1_ID, buendel_bot.V1_REGEL_ID, buendel_bot.VERBUND_ID, buendel_bot.KARTE_ID, buendel_bot.WOCHE_ID,
                   buendel_bot.NACHRICHT_ID,
                   spaetmelder_bot.BOT_ID, tokio_bot.BOT_ID, gold_praezise_bot.BOT_ID, oel_schock_bot.BOT_ID, us100_vorboerse_bot.BOT_ID,
                   band2h_bot.BOT_ID, nachlegen_bot.BOT_ID}
                | {b.bot_id for b in uebung_bots.BOTS})
    assert set(alle) == erwartet and len(mn.bots()) == len(erwartet)
    assert alle["gold-staffel"]["konto"] == gold_staffel_bot.KONTO == scalper_bot.KONTO
    # Die neue Gold-Staffel handelt auf dem Konto der alten. Darum darf die alte dort nie zugleich neue Trades öffnen.
    assert alle["gold-praezise"]["konto"] == gold_praezise_bot.KONTO == gold_staffel_bot.KONTO and alle["gold-praezise"]["neu"]
    assert alle["gold-staffel"]["neu"] is bool(gold_staffel_bot.NEUE_EINSTIEGE) is False
    assert alle["gold-grossbox"]["konto"] == grossbox_bot.KONTO
    assert alle["gold-zonen"]["konto"] == zonen_bot.KONTO and alle["gold-zonen"]["konto_name"] == "Account 2"
    # Daneben handelt ab dem 11.01.2027 der US100 vor dem Börsenstart (Übungs-Bot), und die beiden Märkte sind verschieden
    u = alle["us100-vorboerse"]
    assert u["konto"] == us100_vorboerse_bot.KONTO == zonen_bot.KONTO and u["neu"] and us100_vorboerse_bot.EPIC != "GOLD"
    assert alle["gold-ausbruch4h"]["konto"] == ausbruch4h_bot.KONTO and alle["gold-ausbruch4h"]["konto_name"] == "Account 4"
    # Daneben handelt ab dem 18.01.2027 der Ausbruch aus dem 2-Std.-Band (Übungs-Bot), nie Gold
    u = alle["band-ausbruch2h"]
    assert u["konto"] == band2h_bot.KONTO == ausbruch4h_bot.KONTO and u["neu"] and "GOLD" not in band2h_bot.BOT.maerkte
    assert alle["welt-ausbruch4h"]["konto"] == welt4h_bot.KONTO and alle["welt-ausbruch4h"]["konto_name"] == "Account 7"
    # jeder Gold-Mitnutzer hat sein eigenes Konto: Zwei Gold-Bots auf einem Konto könnten sich Positionen schließen
    gold = [alle[b]["konto"] for b in ("gold-grossbox", "gold-zonen", "gold-ausbruch4h")]
    assert len(set(gold)) == 3 and gold_staffel_bot.KONTO not in gold
    assert welt4h_bot.KONTO and welt4h_bot.KONTO not in gold    # anderer Markt, aber nie auf einem Gold-Konto
    # Der Zwilling des Gold 4-Std.-Ausbruchs handelt auf Account 7 neben zwei Index-Bots (Kirons Ja vom 22.12.2026 02:43
    # UTC), aber nie neben einem anderen Gold-Bot
    vier = alle["gold-ausbruch4h-vier"]
    assert vier["konto"] == ausbruch4h_vier.KONTO == welt4h_bot.KONTO and vier["konto_name"] == "Account 7"
    assert vier["konto"] not in gold + [gold_staffel_bot.KONTO, hand_bot.KONTO] and not vier["konto"].endswith(
        konten.HAUPT_ENDUNG)
    # Der Tokio-Ausbruch handelt dort nur USD/JPY (Kirons Wahl vom 22.12.2026 18:11 UTC), das keiner der drei anderen hat
    tk = alle["tokio-usdjpy"]
    assert tk["konto"] == tokio_bot.KONTO == welt4h_bot.KONTO and tk["konto_name"] == "Account 7" and tk["neu"]
    assert not {tokio_bot.EPIC} & {*welt4h_bot.MAERKTE.values(), *williams_bot.MAERKTE.values(), "GOLD"}
    # Die Übungs-Bots handeln Gold und Krypto auf "US500", dort handelt sonst nur US-Indizes, wer noch etwas öffnet
    assert {alle[b.bot_id]["konto"] for b in uebung_bots.BOTS} == {uebung_bots.KONTO} and uebung_bots.KONTO not in gold
    assert {b for b, e in alle.items() if e["konto"] == uebung_bots.KONTO and e["neu"]} == {b.bot_id for b in uebung_bots.BOTS} | {"oel-schock"}
    assert oel_schock_bot.EPIC not in {m for b in uebung_bots.BOTS for m in b.maerkte}            # Öl handelt dort sonst niemand
    # Nachlegen beim Comeback teilt Account 1 mit den Scalpern, der Gold-Staffel und Short nach Spätmeldung
    assert alle["nachlegen"]["konto"] == nachlegen_bot.KONTO == scalper_bot.KONTO == spaetmelder_bot.KONTO and alle["nachlegen"]["neu"]
    k = alle["krypto-bollinger"]
    assert k["konto"] == krypto_bollinger_bot.KONTO and k["konto_name"] == "Account 3"
    assert krypto_bollinger_bot.KONTO not in gold + [gold_staffel_bot.KONTO, welt4h_bot.KONTO]
    m = alle["modell-indizes"]
    assert m["konto"] == modell_indizes_bot.KONTO and m["konto_name"] == "Account 6"
    # Account 6 teilt er mit der Groß-Box (Gold, andere Märkte), aber nie mit einem anderen Index-Bot
    assert modell_indizes_bot.KONTO == grossbox_bot.KONTO
    assert modell_indizes_bot.KONTO not in [gold_staffel_bot.KONTO, welt4h_bot.KONTO, krypto_bollinger_bot.KONTO]
    v = alle["vix-sprung"]
    assert v["konto"] == vix_sprung_bot.KONTO and v["konto_name"] == "Account 5"
    # Account 5 teilt er mit pine-k5 (Gold) und dem Dow-Rücksetzer (US30), aber nie mit einem Bot auf seinen Märkten
    assert vix_sprung_bot.KONTO == hand_bot.KONTO == alle["pine-k5"]["konto"]
    assert vix_sprung_bot.KONTO not in [scalper_bot.KONTO, welt4h_bot.KONTO, krypto_bollinger_bot.KONTO,
                                        modell_indizes_bot.KONTO]
    wi = alle["williams-us"]
    assert wi["konto"] == williams_bot.KONTO and wi["konto_name"] == "Account 7"
    # Account 7 teilt er mit dem 4-Std.-Ausbruch DAX, FTSE, Nikkei und Noise USD/JPY, aber nie mit einem anderen Bot
    # auf US500 oder US100 (Vorhersage-Modell Account 6, VIX-Sprung Account 5, Rücksetzer auf eigenen Konten)
    assert williams_bot.KONTO == welt4h_bot.KONTO
    echt = json.loads((ROOT / "journal" / "konten.json").read_text(encoding="utf-8"))
    zuordnung = echt["zuordnung"]
    us = _unter_pruefung(echt, "us500-ruecksetzer", "r5-ruecksetzer-us100", "r7-nasdaq-noise-long")
    assert williams_bot.KONTO not in [modell_indizes_bot.KONTO, vix_sprung_bot.KONTO, scalper_bot.KONTO, *us]
    k4 = alle["krypto-ausbruch4h"]
    assert k4["konto"] == krypto4h_bot.KONTO and k4["konto_name"] == "Account 5"
    # Account 5 teilt er mit pine-k5, dem Dow-Rücksetzer und dem VIX-Sprung: kein Kern-Bot und nie der Bollinger-Bot
    # auf Bitcoin und Ether (Account 3)
    assert krypto4h_bot.KONTO == vix_sprung_bot.KONTO != krypto_bollinger_bot.KONTO
    # Hält der Dow-Rücksetzer sein Konto noch, dann genau dieses. Nach einer Ablösung steht es frei
    assert set(_unter_pruefung(echt, "r5-ruecksetzer-us30")) <= {krypto4h_bot.KONTO}
    kern = ("us500-ruecksetzer", "r5-ruecksetzer-us100", "r7-nasdaq-noise-long", "r6-vortag-eurusd", "r6-vortag-gbpusd",
            "r6-vortag-gbpjpy")
    # Ohne Konto darf nur ein beendeter Kern-Bot sein (Vortag GBP/JPY seit 22.11.2026, Vortag EUR/USD und GBP/USD seit
    # dem 12.12.2026) oder einer, den die Prüfung abgelöst hat. Jeder laufende braucht eines
    assert krypto4h_bot.KONTO not in _unter_pruefung(echt, *kern)
    bu = alle["buendel9"]
    # Das Bündel kopiert die Trades von 9 Bots auf "Vortag USDJPY". Das Konto teilt es mit dem ruhenden pine-hand und
    # bis zum 12.12.2026 mit Vortag GBP/USD (GBPUSD, dort kopiert es nie, seit Kirons Wort vom 12.12.2026 beendet). Hält
    # Vortag GBP/USD sein Konto noch, bis eine offene Position zu ist, dann genau dieses. Nie teilt es ein Mitglied.
    assert bu["konto"] == buendel_bot.KONTO and bu["konto_name"] == "Vortag USDJPY"
    assert str(zuordnung.get("r6-vortag-gbpusd", buendel_bot.KONTO)) == buendel_bot.KONTO
    assert buendel_bot.KONTO not in [scalper_bot.KONTO, zonen_bot.KONTO, ausbruch4h_bot.KONTO, welt4h_bot.KONTO, *us]
    # Das Gold-Bündel (seit 26.11.2026) teilt dasselbe Konto mit buendel9, nie mit einem Gold-Bot, den es kopiert
    gb = alle["gold-buendel"]
    assert gb["konto"] == bu["konto"] and gb["konto_name"] == "Vortag USDJPY" and gb["neu"] is True
    assert gb["konto"] not in [zonen_bot.KONTO, ausbruch4h_bot.KONTO, grossbox_bot.KONTO, gold_staffel_bot.KONTO]
    # V1 mit wachsendem Einsatz (seit 26.11.2026) und V1 mit regelmäßigen Bots (seit 25.12.2026) teilen "Account 3" nur mit dem
    # Bollinger-Bot Krypto und dem Verbund-Bot, nie mit einem Bot, den sie kopieren, und nie mit den beiden Bündeln
    v1 = alle["v1-wachsend"]
    assert v1["konto"] == buendel_bot.V1_KONTO == krypto_bollinger_bot.KONTO and v1["konto_name"] == "Account 3"
    assert v1["neu"] is True and v1["konto"] != bu["konto"]
    assert v1["konto"] not in [scalper_bot.KONTO, zonen_bot.KONTO, ausbruch4h_bot.KONTO, welt4h_bot.KONTO,
                               str(konten.load()["haupt"]), *us]
    assert {b["bot"] for b in mn.bots() if b["konto"] == v1["konto"]} == {"krypto-bollinger", "v1-wachsend", "v1-regelmaessig", "verbund",
                                                                              "gold-karte", "wochenplan", "mit-nachricht"}
    assert v1["konto"] not in [vix_sprung_bot.KONTO, modell_indizes_bot.KONTO]
    assert alle["gold-hand"]["neu"] is bool(hand_bot.NEUE_EINSTIEGE)
    assert {b["bot"] for b in mn.aktive()} == {k for k, b in alle.items() if b["neu"]}
    haupt = konten.HAUPT_ENDUNG
    assert not any(k.endswith(haupt) for k in mn.konten()), "Mitnutzer handeln nie auf dem Hauptkonto des Gold-Bots"
    # Die Prüfung vergleicht volle Konto-IDs. Eine gekürzte (…1234) schützt kein Konto, und der Bot fände es beim
    # Broker nicht (Befund vom 20.11.2026).
    kurz = [b["bot"] for b in mn.bots() if not (b["konto"].isdigit() and len(b["konto"]) > 5)]
    assert not kurz, f"Mitnutzer ohne volle Konto-ID: {kurz}"


def test_jeder_bot_aus_dem_5_minuten_lauf_steht_in_der_liste():
    """Ein neuer Bot im 5-Minuten-Lauf hat ein festes Konto. Fehlt er in suche/mitnutzer.py, könnte sein Konto vergeben
    werden. Der Test liest die Module aus dem Workflow und verlangt, dass jedes dort als Quelle vorkommt."""
    wf = (ROOT / ".github" / "workflows" / "pine5m.yml").read_text(encoding="utf-8")
    module = set(re.findall(r"python -m ((?:gold|suche)\.\w+_bot)\b", wf))
    assert module, "im 5-Minuten-Lauf wurde kein Bot gefunden"
    quellen = {b["quelle"] for b in mn.bots()}
    for m in module:
        assert m.replace(".", "/") + ".py" in quellen, f"{m} fehlt in suche/mitnutzer.py"


def test_heute_ist_account_1_frei_gemeldet_und_bleibt_bei_scalpern_und_staffel():
    kont = konten.load(ROOT / "journal")
    mit = dp.mitnutzer_konten(kont)
    from gold import ausbruch4h_bot, grossbox_bot, zonen_bot
    from suche import buendel_bot, krypto4h_bot, krypto_bollinger_bot, modell_indizes_bot, welt4h_bot
    tp3 = {b["bot"]: b["konto"] for b in mn.bots()}["pine-tp3"]
    for aid in kont.get("frei") or []:
        if str(aid) == str(krypto_bollinger_bot.KONTO):
            # Account 3 ist frei, seit Vortag GBP/JPY beendet ist (Kirons Wort vom 22.11.2026). Dort handeln der
            # Bollinger-Krypto-Bot, seit dem 26.11.2026 V1 mit wachsendem Einsatz, der Verbund-Bot und seit dem 25.12.2026 V1
            # mit regelmäßigen Bots, und die Prüfung vergibt das Konto darum nie.
            assert mit[str(aid)] == ["gold-karte", krypto_bollinger_bot.BOT_ID, "mit-nachricht", "v1-regelmaessig", "v1-wachsend", "verbund", "wochenplan"]
        elif str(aid) == welt4h_bot.konto_id(kont):
            # Account 7 ist frei, seit die Prüfung Noise USD/JPY am 30.11.2026 nach 15 Trades abgelöst hat. Dort handeln
            # der 4-Std.-Ausbruch DAX, FTSE, Nikkei, Williams %R und seit Dezember 2026 der Zwilling des Gold
            # 4-Std.-Ausbruchs und der Tokio-Ausbruch USD/JPY, und die Prüfung vergibt das Konto darum nie.
            assert sorted(mit[str(aid)]) == ["gold-ausbruch4h-vier", "tokio-usdjpy", welt4h_bot.BOT_ID, "williams-us"]
        elif str(aid) == str(ausbruch4h_bot.KONTO):
            # Account 4 ist frei, seit Vortag EUR/USD beendet ist (Kirons Wort vom 12.12.2026). Dort handelt Gold
            # 4-Std.-Ausbruch, und die Prüfung vergibt das Konto darum nie.
            assert sorted(mit[str(aid)]) == ["band-ausbruch2h", ausbruch4h_bot.BOT_ID]
        elif str(aid) == str(zonen_bot.KONTO):
            # Account 2 ist frei, seit der Mess-Bot Vortag EUR/USD 1-ATR beendet ist (Kirons Wort vom 12.12.2026). Dort
            # handeln Gold-Zonen und ab dem 11.01.2027 der US100 vor dem Börsenstart.
            assert sorted(mit[str(aid)]) == [zonen_bot.BOT_ID, "us100-vorboerse"]
        elif str(aid) == str(buendel_bot.KONTO):
            # "Vortag USDJPY" ist frei, seit Vortag GBP/USD beendet ist (Kirons Wort vom 12.12.2026). Dort handeln die
            # beiden Bündel, pine-hand ruht dort.
            assert mit[str(aid)] == [buendel_bot.BOT_ID, buendel_bot.GOLD_ID, "pine-hand (ruht)"]
        elif str(aid) == str(krypto4h_bot.KONTO):
            # Account 5 wird frei, wenn die Prüfung den Dow-Rücksetzer ablöst. Dort handeln Pine-Gold K5, der VIX-Sprung und
            # der 4-Std.-Ausbruch Krypto, gold-hand ruht dort.
            assert mit[str(aid)] == ["gold-hand (ruht)", krypto4h_bot.BOT_ID, "pine-k5", "vix-sprung"]
        elif str(aid) == str(modell_indizes_bot.KONTO):
            # Account 6 wird frei, wenn die Prüfung den London-Bot ablöst. Dort handeln die Groß-Box und das
            # Vorhersage-Modell Indizes.
            assert mit[str(aid)] == [grossbox_bot.BOT_ID, modell_indizes_bot.BOT_ID]
        elif str(aid) == tp3:
            # "US500" wird frei, wenn die Prüfung den Rücksetzer US500 ablöst. Dort ruht pine-tp3, und seit Dezember 2026
            # handeln dort die fünf Übungs-Bots, die Prüfung vergibt das Konto darum nie.
            from suche import uebung_bots
            assert sorted(mit[str(aid)]) == sorted(["pine-tp3 (ruht)", *(b.bot_id for b in uebung_bots.BOTS)])
        elif str(aid) in mit:
            assert any(b.startswith("scalp-") or b == "gold-praezise" for b in mit[str(aid)])
    # kein Mitnutzer steht zugleich in der Zuordnung (dann gälte für ihn die Prüfung nach 15/40 Trades doppelt)
    assert not {b["bot"] for b in mn.bots()} & set(kont.get("zuordnung") or {})


def test_konto_nach_name_findet_nur_was_eindeutig_ist():
    """Lieber kein Konto (der Bot meldet es) als ein falsches. Alle Nummern sind erfunden."""
    from suche.mitnutzer import konto_nach_name
    gut = {"konten": [{"name": "Account X", "id": "…0011"}], "zuordnung": {"bot": "990011"}}
    assert konto_nach_name("Account X", gut) == "990011"
    assert konto_nach_name("Account X", {**gut, "zuordnung": {}, "frei": ["990011"]}) == "990011"
    assert konto_nach_name("Account X", {**gut, "zuordnung": {}, "haupt": "990011"}) == "990011"
    doppelt = {**gut, "konten": gut["konten"] * 2}                          # zwei Konten mit demselben Namen
    zwei = {**gut, "frei": ["880011"]}                                      # zwei Nummern mit denselben Endziffern
    for daten in ({}, doppelt, zwei, {**gut, "zuordnung": {}}, {**gut, "zuordnung": {"bot": "…0011"}},
                  {**gut, "zuordnung": {"bot": "0011"}}):
        assert konto_nach_name("Account X", daten) == "", daten
    assert konto_nach_name("Account Y", gut) == ""
    assert konto_nach_name("Account X", {"konten": [{"name": "Account X", "id": "990011"}]}) == "990011"     # ältere Form
    for id_, soll in (("990011", "990011"), ("0011", ""), ("99001A", ""), ("…011", ""), ("…00A1", ""), ("", "")):
        daten = {"konten": [{"name": "Account X", "id": id_}], "zuordnung": {"a": "990011", "b": "9900A1"}}
        assert konto_nach_name("Account X", daten) == soll, id_
