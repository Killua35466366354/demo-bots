"""Mit der Nachricht (suche/mit_nachricht.py und der Kopierer mit-nachricht in suche/buendel_bot.py, Regeln suche/VORAB_mit_nachricht_bot.yaml): Termine,
Richtung der ersten Stunde, Auswahl der Trades, Pause und Karte. Nur erfundene Konten, Termine und Kurse."""
import copy
import json
from datetime import timedelta

import pandas as pd
import pytest

from suche import buendel_bot as bb
from suche import gold_karte
from suche import mit_nachricht as mn
from tests.test_buendel_bot import BUENDEL, HAUPT, JETZT, QUELLE, BrokerV1, umgebung, v1_konto  # noqa: F401 - umgebung wirkt von selbst

REGEL = bb.lade_regel(bb.VORAB_NACHRICHT)
N = REGEL["nachricht"]
T = pd.Timestamp
TERMIN = T("2026-11-23T10:00:00")                        # JETZT ist fünf Stunden später


def kerzen(z, davor=4000.0, danach=4010.0, luecke=0):
    """5-Minuten-Kerzen von einer Stunde vor bis zwei Stunden nach z. `luecke`: so viele Minuten vor z fehlen."""
    zeit = pd.date_range(z - pd.Timedelta(hours=1), z + pd.Timedelta(hours=2), freq="5min")
    zeit = zeit[(zeit < z - pd.Timedelta(minutes=luecke)) | (zeit >= z)]
    k = pd.DataFrame({"open": davor, "close": davor}, index=zeit)
    k.loc[k.index >= z, ["open", "close"]] = danach
    return k


class Broker(BrokerV1):
    """Dazu 5-Minuten-Kerzen: davor 4000, nach dem Termin der Kurs `danach`."""
    danach, zu = 4010.0, False

    def prices(self, epic, aufloesung, zahl):
        assert aufloesung == "MINUTE_5"
        self.calls.append(("prices", epic, zahl))
        if self.zu:
            raise RuntimeError("Zeitüberschreitung")
        k = kerzen(TERMIN, danach=self.danach)
        zeile = lambda o, c: {"openPrice": {"bid": o, "ask": o + 0.3}, "highPrice": {"bid": max(o, c), "ask": 0}, "lowPrice": {"bid": min(o, c), "ask": 0},  # noqa: E731
                              "closePrice": {"bid": c, "ask": c + 0.3}}
        return [{"snapshotTimeUTC": t.strftime("%Y-%m-%dT%H:%M:%S"), **zeile(x.open, x.close)} for t, x in k.iterrows()][-zahl:]


@pytest.fixture
def regel(monkeypatch, v1_konto):                                                   # noqa: F811
    monkeypatch.setattr(mn, "kalender", lambda: pd.DataFrame({"utc": [T("2026-11-10T13:30:00"), TERMIN], "art": ["cpi", "fomc"]}))
    r = copy.deepcopy(REGEL)
    r["nachricht"]["ab_utc"] = "2026-11-16T00:00:00"
    return r


def journal(ort, gold=None, gross=None):
    for m in REGEL["mitglieder"].values():
        p = ort / m["datei"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    (ort / "gold-ausbruch4h/state.json").write_text(json.dumps({"trade": gold}), encoding="utf-8")
    (ort / "gold-grossbox/state.json").write_text(json.dumps({"offen": gross or []}), encoding="utf-8")
    return ort


def ein_lauf(broker, ort, regel, st=None, now=JETZT):                               # noqa: F811
    broker.uhr = now
    st, log, fertig = bb.run(broker, st or {}, now, jdir=ort, konten_daten={"haupt": HAUPT}, regel=regel, vorab=bb.VORAB_NACHRICHT)
    return json.loads(json.dumps(st, default=str)), log, fertig


def gold(b, richtung="BUY", deal="G1", ort=None, **kw):
    kauf = richtung == "BUY"
    b.quelle(deal, epic="GOLD", richtung=richtung, level=4000.3 if kauf else 4000.0, stop=3960.0 if kauf else 4040.0, ziel=None, **kw)
    return journal(ort, gold={"dealId": deal})


# ---------- die Regeldatei ----------

def test_regel_ist_versiegelt_und_der_rahmen_ist_fest():
    from suche.runde1 import journal_lines, last_value, sha256_text
    roh = bb.VORAB_NACHRICHT.read_text(encoding="utf-8")
    assert last_value(journal_lines(), bb.KEY_NACHRICHT) == sha256_text(roh) and "KEIN Beweis" in roh and "NICHT geschafft" in roh
    assert REGEL["bot_id"] == bb.NACHRICHT_ID == mn.BOT_ID == "mit-nachricht" and REGEL["konto_name"] == bb.V1_KONTO_NAME == "Account 3"
    assert N["fenster"] == {"ab_minuten": 65, "bis_stunden": 24} and N["hoechstens"] == 4 and N["pause_ab_eur"] == -100
    assert (N["richtung"]["minuten"], N["richtung"]["kerze_davor_hoechstens_minuten"], N["ab_utc"]) == (60, 30, "2027-01-11T00:00:00")
    assert REGEL["geld"] == {"kapital_eur": 500, "risiko_eur": 5, "max_risiko_faktor": 2.0} and REGEL["buendel_auf_konto"] == ["mit-nachricht"]
    assert REGEL["waechter"]["frei_danach_eur"] == 250 and REGEL["waechter"]["bremse_rueckgang"] is None and len(REGEL["mitglieder"]) == 15


def test_die_quellen_stimmen_und_kein_teurer_markt_ist_dabei():
    from suche import vergleich as vg
    verbund = {**bb.lade_regel(bb.VORAB_VERBUND)["mitglieder"], **bb.lade_regel(bb.VORAB_WOCHE)["mitglieder"]}
    for bot, m in REGEL["mitglieder"].items():
        assert set(m["maerkte"]) <= {"GOLD", "US100", "US500", "DE40", "J225", "USDJPY"}, bot                          # Regel 15 in CLAUDE.md
        if bot in verbund:
            assert {k: verbund[bot][k] for k in ("datei", "feld", "konto")} == {k: m[k] for k in ("datei", "feld", "konto")}, bot
    assert not set(REGEL["mitglieder"]) & (set(bb.ALLE_KOPIERER) | {"nachlegen", "pine-k5", "gold-ausbruch4h-vier"})
    regel = vg.regel_nacht()
    assert {k: regel[k] for k in REGEL["nachtgebuehr"] if k in regel} == {k: v for k, v in REGEL["nachtgebuehr"].items() if k in regel}


def test_jede_quelle_liegt_da_wo_der_kopierer_sie_liest():
    from importlib import import_module
    for bot, m in REGEL["mitglieder"].items():
        ordner = str(m["datei"]).split("/")[0]
        assert (bb.J / ordner).exists() or (bb.J / f"{ordner}.json").exists(), bot          # vor dem ersten Lauf hat ein Bot nur seine Startkarte
        if "." in m["konto"]:
            assert import_module(m["konto"]).KONTO, bot


# ---------- Termine und Richtung ----------

def test_der_letzte_termin_zaehlt_65_minuten_bis_24_stunden():
    kal = pd.DataFrame({"utc": [T("2026-12-09T19:00"), T("2026-12-10T13:30")], "art": ["fomc", "cpi"]})
    f = lambda t: mn.letzter_termin(T(t), kal, 65, 24)                                                               # noqa: E731
    assert f("2026-12-09T20:04") is None and f("2026-12-09T20:05") == (T("2026-12-09T19:00"), "fomc")
    assert f("2026-12-10T14:30") == (T("2026-12-09T19:00"), "fomc")                    # der neue ist noch zu jung, der alte gilt noch
    assert f("2026-12-10T14:35") == (T("2026-12-10T13:30"), "cpi") and f("2026-12-11T13:30") == (T("2026-12-10T13:30"), "cpi")
    assert f("2026-12-11T13:31") is None and f("2026-12-01T00:00") is None


def test_echte_termine_kommen_aus_der_liste_des_gold_bots():
    kal = mn.kalender()
    assert set(kal.art) == {"fomc", "cpi", "nfp"} and kal.utc.is_monotonic_increasing and (kal.utc.dt.year == 2027).sum() > 30


def test_richtung_der_ersten_stunde():
    assert mn.richtung(kerzen(TERMIN), TERMIN, 60, 30) == 1 and mn.richtung(kerzen(TERMIN, danach=3990.0), TERMIN, 60, 30) == -1
    assert mn.richtung(kerzen(TERMIN, danach=4000.0), TERMIN, 60, 30) == 0
    assert mn.richtung(kerzen(TERMIN, luecke=30), TERMIN, 60, 30) == 0                      # letzte Kerze davor 35 Minuten alt, der Markt war zu
    assert mn.richtung(kerzen(TERMIN, luecke=25), TERMIN, 60, 30) == 1
    k = kerzen(TERMIN)
    k.loc[k.index >= TERMIN + pd.Timedelta(minutes=60), "close"] = 3000.0                   # was nach der ersten Stunde kommt, zählt nicht
    assert mn.richtung(k, TERMIN, 60, 30) == 1
    k.loc[TERMIN + pd.Timedelta(minutes=55), "close"] = 3999.0                              # ihre letzte Kerze entscheidet
    assert mn.richtung(k, TERMIN, 60, 30) == -1
    assert mn.richtung(k[k.index < TERMIN], TERMIN, 60, 30) == 0 and mn.richtung(k[k.index >= TERMIN], TERMIN, 60, 30) == 0


# ---------- der laufende Bot ----------

def test_mit_der_richtung_wird_mit_5_euro_kopiert(tmp_path, regel):
    b = Broker()
    st, log, _ = ein_lauf(b, gold(b, ort=tmp_path), regel)
    (post,) = b.posts()
    assert post[2]["size"] == 0.13 and post[2]["direction"] == "BUY" and post[2]["stopLevel"] == 3960.0      # 5 € mal 1,08 durch 40,3
    n = st["kopien"]["G1"]["nachricht"]
    assert n["termin"] == "2026-11-23T10:00:00" and n["art"] == "fomc" and n["einsatz"] == 1.0 and n["trade"] == "G1"
    assert st["richtungen"] == {"2026-11-23T10:00:00 GOLD": 1} and [x["richtung"] for x in log if x["event"] == "Richtung nach Termin"] == [1]
    ein_lauf(b, tmp_path, regel, st, now=JETZT + timedelta(minutes=15))
    assert len([c for c in b.calls if c[0] == "prices"]) == 1 and len(b.posts()) == 1          # Kerzen einmal je Markt und Termin


def test_gegen_die_richtung_und_ohne_richtung_keine_kopie(tmp_path, regel):
    for name, richtung, danach, wort in (("a", "SELL", 4010.0, "gegen die Richtung"), ("b", "BUY", 3990.0, "gegen die Richtung"), ("c", "BUY", 4000.0, "keine Richtung")):
        b = Broker()
        b.danach = danach
        st, _, _ = ein_lauf(b, gold(b, richtung, ort=tmp_path / name), regel)
        assert not b.posts() and wort in st["gesehen"]["G1"]["grund"]
    b = Broker()
    b.danach = 3990.0
    ein_lauf(b, gold(b, "SELL", ort=tmp_path / "d"), regel)
    assert [p[2]["direction"] for p in b.posts()] == ["SELL"]


def test_ohne_termin_und_vor_dem_start_keine_kopie(tmp_path, regel, monkeypatch):
    b = Broker()
    frueh = {**regel, "nachricht": {**regel["nachricht"], "ab_utc": "2026-11-23T14:56:00"}}
    st, _, _ = ein_lauf(b, gold(b, ort=tmp_path / "a"), frueh)
    assert "zählt erst ab dem 23.11.2026" in st["gesehen"]["G1"]["grund"]
    monkeypatch.setattr(mn, "kalender", lambda: pd.DataFrame({"utc": [T("2026-11-22T14:00:00")], "art": ["cpi"]}))
    st, _, _ = ein_lauf(b, gold(b, ort=tmp_path / "b"), regel)
    assert "kein großer US-Termin" in st["gesehen"]["G1"]["grund"] and not b.posts() and not [c for c in b.calls if c[0] == "prices"]


def test_sind_die_kerzen_nicht_lesbar_versucht_es_der_naechste_lauf(tmp_path, regel):
    b = Broker()
    b.zu = True
    st, log, _ = ein_lauf(b, gold(b, ort=tmp_path), regel)
    assert not b.posts() and "G1" not in st["gesehen"] and [x for x in log if x["event"] == "Kerzen nicht lesbar"]
    b.zu = False
    ein_lauf(b, tmp_path, regel, st, now=JETZT + timedelta(minutes=15))
    assert len(b.posts()) == 1


def test_hoechstens_vier_trades_zugleich(regel):
    b = Broker()
    lauf = bb.Lauf(b, {}, JETZT, regel)
    e = lambda deal="X", trade=None: lauf.einsatz.einsatz({"dealId": deal, "trade": trade, "bot": "gold-cb"}, "GOLD", 1, T("2026-11-23T14:55"), 0.1, None, {})  # noqa: E731
    lauf.st["kopien"] = {str(i): {"epic": "GOLD", "richtung": 1, "nachricht": {"trade": t}} for i, t in enumerate(("A", "B", "B", "C"))}
    assert e()["ziel_eur"] == 5.0                                                       # zwei Stücke von B zählen als ein Trade
    lauf.st["kopien"]["4"] = {"epic": "GOLD", "richtung": 1, "nachricht": {"trade": "D"}}
    assert e()["grund"] == "schon 4 Trades offen" and e(trade="D")["ziel_eur"] == 5.0          # das zweite Stück eines offenen Trades darf noch
    assert "gehört nicht dazu" in lauf.einsatz.einsatz({"dealId": "Y", "bot": "gold-cb"}, "US500", 1, T("2026-11-23T14:55"), 0.1, None, {})["grund"]


def test_pause_ab_100_euro_minus_gilt_bis_kiron_etwas_sagt(tmp_path, regel):
    b = Broker()
    st, _, _ = ein_lauf(b, gold(b, ort=tmp_path), regel, {"summe_eur": -99.99})
    assert len(b.posts()) == 1 and not st.get("pausiert")
    b = Broker()
    st, log, _ = ein_lauf(b, gold(b, ort=tmp_path), regel, {"summe_eur": -100.0})
    assert not b.posts() and "Pause" in st["gesehen"]["G1"]["grund"] and [x for x in log if x["event"] == "Pause"]
    st["summe_eur"] = 50.0
    st, _, _ = ein_lauf(b, gold(b, deal="G2", ort=tmp_path), regel, st)
    assert not b.posts() and bb.status(st).startswith("Pause seit 2026-11-23")


def test_gross_box_in_zwei_stuecken_zaehlt_als_ein_trade_und_die_karte(tmp_path, regel):
    b = Broker()
    auf = {"richtung": 1, "dist": 40.0, "size_geplant": 0.3, "opened_utc": (JETZT - timedelta(minutes=5)).strftime(bb.FMT),
           "teile": [{"dealId": "B1", "size": 0.1, "offen": True}, {"dealId": "B2", "size": 0.2, "offen": True}]}
    b.quelle("B1", epic="GOLD", level=4000.3, stop=3960.0, ziel=4040.0)
    b.quelle("B2", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, _, _ = ein_lauf(b, journal(tmp_path, gross=[auf]), regel)
    assert [p[2]["size"] for p in b.posts()] == [0.04, 0.08] and gold_karte.offene_trades(st, mn.FELD) == {"B1"}
    b.kurs["GOLD"] = 4040.6
    b.pos[QUELLE].clear()
    st, _, zu = ein_lauf(b, journal(tmp_path), regel, st, now=JETZT + timedelta(minutes=15))
    assert len(zu) == 2 and all(k["nachricht"]["termin"] == "2026-11-23T10:00:00" for k in zu)
    karte = bb.cockpit(st, zu, regel, bb.VORAB_NACHRICHT)
    assert karte["zusammenfassung"]["trades"] == 1 and karte["zusammenfassung"]["summe_r"] == pytest.approx(1.0, abs=0.02)
    assert karte["nachricht"]["richtungen"] == {"2026-11-23T10:00:00 GOLD": 1} and BUENDEL not in json.dumps(karte)


# ---------- Workflow und Karte ----------

def test_er_laeuft_zuletzt_damit_die_anderen_vorrang_haben():
    w = (bb.ROOT / ".github/workflows/demo-bots.yml").read_text(encoding="utf-8")
    assert '--regel suche/VORAB_wochenplan_bot.yaml --regel suche/VORAB_mit_nachricht_bot.yaml"' in w and w.count("VORAB_mit_nachricht_bot.yaml\"") == 1


def test_die_karte_zaehlt_die_tage_erst_ab_dem_11_januar():
    assert bb.cockpit({"start": "2026-12-25T19:50:02"}, [], REGEL, bb.VORAB_NACHRICHT)["start"] == "2027-01-11T00:00:00"


def test_startkarte_im_journal():
    karte = json.loads((bb.J / "mit-nachricht.json").read_text(encoding="utf-8"))
    assert karte["bot"] == "mit-nachricht" and karte["vorab"] == "suche/VORAB_mit_nachricht_bot.yaml" and karte["vorab_ok"]
    assert karte["mitglieder"] == list(REGEL["mitglieder"]) and karte["konto"] == "Account 3" and "nachricht" in karte
