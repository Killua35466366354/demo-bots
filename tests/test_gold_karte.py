"""Gold-Karte (suche/gold_karte.py und der Kopierer gold-karte in suche/buendel_bot.py, Regeln suche/VORAB_gold_karte_bot.yaml): Lagen ohne
Blick in die Zukunft, Lernen, voller oder halber Einsatz und die Stücke der Groß-Box. Nur erfundene Kontonummern, Kurse und ein erfundener Broker."""
import copy
import gzip
import hashlib
import json
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from suche import buendel_bot as bb
from suche import gold_karte as gk
from tests.test_buendel_bot import BUENDEL, HAUPT, JETZT, QUELLE, BrokerV1, umgebung, v1_konto  # noqa: F401 - umgebung wirkt von selbst

REGEL = bb.lade_regel(bb.VORAB_KARTE)
LERNEN = REGEL["karte"]["lernen"]
ENDE = pd.Timestamp(JETZT.replace(tzinfo=None))


@pytest.fixture(scope="module")
def kurse():
    """5-Minuten-Kerzen für Gold, Euro und US500 seit 2024, ohne Wochenenden, bis eine Stunde nach JETZT."""
    zeit = pd.date_range("2024-06-03", ENDE + pd.Timedelta(hours=1), freq="5min")
    zeit = zeit[(zeit + pd.Timedelta(hours=2)).weekday < 5]                    # von Sonntag 22 Uhr bis Freitag 22 Uhr UTC wie beim Broker
    out = {}
    for nr, (epic, kurs) in enumerate((("GOLD", 4000.0), ("EURUSD", 1.08), ("US500", 6500.0))):
        weg = np.random.default_rng(nr).normal(0, 3e-4, len(zeit)).cumsum()
        c = kurs * np.exp(weg - weg[-1])
        o = np.r_[c[0], c[:-1]]
        out[epic] = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0001, "low": np.minimum(o, c) * 0.9999, "close": c}, index=zeit)
    return out


def blick(k: dict) -> gk.Blick:
    t = {e: gk.tage(x, gk.VERSATZ[e]) for e, x in k.items()}
    return gk.Blick(k["GOLD"], t["GOLD"], gk.trend4(k["GOLD"]), k["EURUSD"], t["EURUSD"], k["US500"], t["US500"])


def tabelle(n: int = 160, gut: str = "Kauf") -> pd.DataFrame:
    """Trades vor November 2026, in denen nur eine Seite verdient. Alle anderen Lagen sind Zufall."""
    rng = np.random.default_rng(5)
    zeilen = []
    for bot in gk.BOTS:
        for i in range(n):
            ein = pd.Timestamp("2026-10-30") - pd.Timedelta(hours=11 * i)
            d = int(rng.choice([1, -1]))
            lage = {m: str(rng.choice(["mit", "gegen"])) for m in gk.MERKMALE} | {"Seite": "Kauf" if d > 0 else "Verkauf"}
            zeilen.append({"bot": bot, "ein": ein, "aus": ein + pd.Timedelta(hours=3), "d": d,
                           "r": (1.0 if lage["Seite"] == gut else -1.0) + rng.normal(0, 0.3), "q": round(float(rng.uniform(0.2, 0.6)), 4), **lage})
    return pd.DataFrame(zeilen).sort_values("ein", ignore_index=True)


# ---------- die Regeldatei ----------

def test_regel_ist_versiegelt_und_nennt_dieselben_lagen_und_tabellen_wie_der_code():
    from suche.runde1 import journal_lines, last_value, sha256_text
    assert last_value(journal_lines(), bb.KEY_KARTE) == sha256_text(bb.VORAB_KARTE.read_text(encoding="utf-8"))
    assert REGEL["bot_id"] == bb.KARTE_ID == "gold-karte" and REGEL["konto_name"] == bb.V1_KONTO_NAME == "Account 3"
    assert tuple(REGEL["karte"]["lagen"]) == gk.MERKMALE and tuple(sorted(REGEL["mitglieder"])) == gk.BOTS
    assert (LERNEN["zug_alle"], LERNEN["zug_bot"], LERNEN["zug_grund"], LERNEN["halbwert_tage"]) == (1000, 500, 100, 730)
    assert REGEL["karte"]["einsatz"] == {"klar_schlecht_unter": -0.15, "anteil": 0.5} and REGEL["geld"]["risiko_anteil"] == 0.01
    assert REGEL["buendel_auf_konto"] == ["gold-karte"] and REGEL["waechter"]["mitglied_raus"]["gewinnfaktor_unter"] == 0
    assert "KEIN Beweis" in bb.VORAB_KARTE.read_text(encoding="utf-8")
    for d in REGEL["karte"]["dateien"].values():
        gk.saat(d["pfad"], d["sha256"])                                       # wirft, wenn die Prüfsumme nicht passt
    from suche import vergleich as vg
    regel = vg.regel_nacht()
    assert {k: REGEL["nachtgebuehr"][k] for k in regel if k in REGEL["nachtgebuehr"]} == {
        k: regel[k] for k in REGEL["nachtgebuehr"]}


def test_feste_tabellen_sind_vollstaendig():
    d = REGEL["karte"]["dateien"]
    t, g = gk.saat(**{"pfad": d["trades"]["pfad"], "pruefsumme": d["trades"]["sha256"]}), gk.saat(d["tage"]["pfad"], d["tage"]["sha256"])
    assert set(t.bot) == set(gk.BOTS) and list(t.columns) == ["bot", "ein", "aus", "d", "r", "q", *gk.MERKMALE]
    assert (t.aus >= t.ein).all() and t.ein.is_monotonic_increasing and np.isfinite(t.r).all() and (t.q > 0).all()
    assert not (t[list(gk.MERKMALE)] == "").any().any()
    assert set(g.markt) == set(gk.VERSATZ) and not g.duplicated(["markt", "tag"]).any() and (g.h >= g.l).all()
    assert all(len(x) == 800 for _, x in g.groupby("markt"))                    # 500 Tage für den Rang der Unruhe und 20 davor, mit Luft


def test_jedes_mitglied_schreibt_seine_datei_so_wie_die_karte_sie_liest():
    """Mit dem echten Journal: Alle Trades der vier Bots lassen sich lesen."""
    buch = gk.buch_lesen(bb.J)
    assert {x["bot"] for x in buch} == set(gk.BOTS)
    assert all(x["sd"] > 0 and x["d"] in (1, -1) and (x["aus"] is None or x["aus"] >= x["ein"]) for x in buch)
    assert len({x["deal"] for x in buch}) == len(buch) and sum(x["aus"] is not None for x in buch) > 60


# ---------- Lagen ----------

def test_was_nach_dem_einstieg_kommt_aendert_keine_lage(kurse):
    ein = pd.Timestamp("2026-11-19 10:35")
    vorher = blick(kurse).kurse(ein, 1)
    anders = {e: x.copy() for e, x in kurse.items()}
    for x in anders.values():
        x.loc[x.index >= ein] *= 1.5
    assert blick(anders).kurse(ein, 1) == vorher
    nur = {e: x[x.index < ein] for e, x in kurse.items()}                      # live gibt es die späteren Kerzen gar nicht
    assert blick(nur).kurse(ein, 1) == vorher


def test_kauf_und_verkauf_sehen_dieselbe_lage_von_zwei_seiten(kurse):
    ein, b = pd.Timestamp("2026-11-19 10:35"), blick(kurse)
    lang, kurz = b.kurse(ein, 1), b.kurse(ein, -1)
    for m in ("Tagestrend", "4-Std.-Trend", "Jahrestrend", "200 Tage", "3 Monate", "Vortagskerze"):
        assert {lang[m], kurz[m]} == {"mit", "gegen"}
    for m in ("Uhr", "Tag", "Unruhe", "Monatsunruhe", "Vortag gross", "Dollar", "US-Aktien", "atr"):
        assert lang[m] == kurz[m]
    assert lang["Uhr"] == "7 bis 12" and lang["Tag"] == "Do"


def test_zu_kurze_kerzen_geben_keine_lage(kurse):
    ein = pd.Timestamp("2026-11-19 10:35")
    kurz = {**kurse, "GOLD": kurse["GOLD"][kurse["GOLD"].index >= ein - pd.Timedelta(days=30)]}
    with pytest.raises(ValueError, match="fehlt"):
        blick(kurz).kurse(ein, 1)
    b = blick(kurse)
    b.t, b.o, b.h, b.l, b.c = (x[-150:] for x in (b.t, b.o, b.h, b.l, b.c))      # beginnt erst Montag früh
    with pytest.raises(ValueError, match="24 Stunden"):
        b.kurse(b.t[100], 1)


def test_lage_aus_den_anderen_trades():
    t = lambda h: pd.Timestamp("2026-11-19") + pd.Timedelta(hours=h)        # noqa: E731
    buch = [{"bot": "gold-cb", "ein": t(1), "aus": t(2), "d": 1, "r": -1.0}, {"bot": "gold-cb", "ein": t(3), "aus": None, "d": -1, "r": None},
            {"bot": "gold-zonen", "ein": t(2), "aus": t(9), "d": 1, "r": 2.0}, {"bot": "gold-grossbox", "ein": t(5), "aus": None, "d": 1, "r": None}]
    x = gk.lage_im_buch("gold-cb", t(5), 1, buch)                            # die Groß-Box beginnt zur selben Zeit und zählt nicht
    assert x == {"Andere Bots": "einig", "Letzter Trade": "Verlust", "Richtung": "gedreht", "Schon offen": "ja"}
    assert gk.lage_im_buch("gold-ausbruch4h", t(6), 1, buch) == {"Andere Bots": "einig", "Letzter Trade": "-", "Richtung": "-",
                                                                  "Schon offen": "nein"}
    assert gk.lage_im_buch("gold-ausbruch4h", t(4), 1, buch)["Andere Bots"] == "gemischt"
    assert gk.lage_im_buch("gold-grossbox", t(4), -1, buch[1:3])["Andere Bots"] == "gemischt"


def test_stop_im_vergleich_mit_den_letzten_200():
    assert gk.stop_lage(0.5, [0.1] * 10) == "mittel"                          # zu wenige zum Vergleichen
    assert gk.stop_lage(0.5, [0.1] * 50) == "weit" and gk.stop_lage(0.05, [0.1] * 50) == "eng"
    assert gk.stop_lage(0.5, [0.9] * 300 + [0.1] * 199) == "weit"             # ältere zählen nicht


# ---------- Lernen ----------

def test_lernt_welche_seite_verdient_und_nur_aus_fertigen_trades():
    t = tabelle()
    stichtag = pd.Timestamp("2026-11-01")
    k = gk.lernen(t, stichtag, LERNEN)
    lage = {m: "mit" for m in gk.MERKMALE}
    for bot in gk.BOTS:
        assert gk.erwartung(k, bot, {**lage, "Seite": "Kauf"}) > 0 > gk.erwartung(k, bot, {**lage, "Seite": "Verkauf"})
        b = gk.beitraege(k, bot, {**lage, "Seite": "Kauf"})
        assert max(b, key=b.get) == "Seite"
    spaet = t.tail(40).assign(aus=stichtag + pd.Timedelta(hours=1), r=-50.0)       # am Stichtag noch offen
    k2 = gk.lernen(pd.concat([t, spaet]), stichtag, LERNEN)
    assert k2 == k and k["trades"] == len(t)
    assert gk.erwartung(k, "ein-anderer-bot", lage) == 0.0


def test_unbekannte_lage_zaehlt_null():
    k = gk.lernen(tabelle(), pd.Timestamp("2026-11-01"), LERNEN)
    b = gk.beitraege(k, "gold-cb", {m: "gibt es nicht" for m in gk.MERKMALE})
    assert set(b.values()) == {0.0}


# ---------- der laufende Bot ----------

class Broker(BrokerV1):
    """"Account 3" mit Kerzen. `fehler`: die Kerzen sind gerade nicht lesbar."""

    def __init__(self, kurse, **kw):
        super().__init__(**{"frei": 2000.0, **kw})
        self.k, self.gelesen, self.fehler = kurse, [], False

    def prices(self, epic, resolution, max_bars):
        self.gelesen.append((epic, resolution))
        if self.fehler:
            raise RuntimeError("Störung")
        x = self.k[epic]
        x = x[x.index <= pd.Timestamp(self.uhr.replace(tzinfo=None))]
        if resolution == "HOUR":
            x = x.tail(12 * max_bars).groupby(lambda t: t.floor("h")).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
        x = x.tail(max_bars)
        seite = lambda v: {"bid": float(v), "ask": float(v) * 1.0001}                              # noqa: E731
        return [{"snapshotTimeUTC": t.strftime("%Y-%m-%dT%H:%M:%S"), "openPrice": seite(o), "highPrice": seite(h), "lowPrice": seite(lo),
                 "closePrice": seite(c)} for t, o, h, lo, c in zip(x.index, x.open, x.high, x.low, x.close)]


@pytest.fixture
def regel(tmp_path, monkeypatch, kurse, v1_konto):                                     # noqa: F811
    """Die echte Regel mit kleinen erfundenen Tabellen, die am 30.10.2026 enden."""
    tage = pd.concat([gk.tage(x[x.index < "2026-10-31"], gk.VERSATZ[e]).rename_axis("tag").reset_index().assign(markt=e) for e, x in kurse.items()])
    r = copy.deepcopy(REGEL)
    for name, d in (("trades", tabelle()), ("tage", tage[["markt", "tag", "h", "l", "c"]])):
        p = tmp_path / f"{name}.csv.gz"
        p.write_bytes(gzip.compress(d.to_csv(index=False).encode(), mtime=0))
        r["karte"]["dateien"][name] = {"pfad": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    monkeypatch.setattr(gk, "ROOT", tmp_path)
    return r


def journal(tmp_path, gross=None, vier=None, gross_zu=(), cb_zu=()):
    j = tmp_path / "journal"
    for bot in gk.BOTS:
        (j / bot).mkdir(parents=True, exist_ok=True)
    (j / "gold-grossbox/state.json").write_text(json.dumps({"offen": gross or []}), encoding="utf-8")
    (j / "gold-ausbruch4h/state.json").write_text(json.dumps({"trade": vier}), encoding="utf-8")
    (j / "gold-zonen/state.json").write_text(json.dumps({"trade": None}), encoding="utf-8")
    (j / "gold-state.json").write_text(json.dumps({"open_trade": None}), encoding="utf-8")
    (j / "gold-grossbox/trades.jsonl").write_text("".join(json.dumps(t) + "\n" for t in gross_zu), encoding="utf-8")
    (j / "gold-trades.jsonl").write_text("".join(json.dumps(t) + "\n" for t in cb_zu), encoding="utf-8")
    return j


def vier(deal, d=1, minuten=5, stop=40.0):
    return {"dealId": deal, "richtung": d, "dist": stop, "opened_utc": (JETZT - timedelta(minutes=minuten)).strftime(bb.FMT), "entry": 4000.0}


def karte_lauf(b, j, regel, state=None, now=JETZT):
    st, log, fertig = bb.run(b, state or {}, now, send_orders=True, jdir=j, konten_daten={"haupt": HAUPT}, regel=regel, vorab=bb.VORAB_KARTE)
    st = json.loads(json.dumps(st))                                                      # wie nach dem Schreiben
    (j / "gold-karte").mkdir(exist_ok=True)
    for name, zeilen in (("log.jsonl", log), ("trades.jsonl", fertig)):
        with open(j / "gold-karte" / name, "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(z, default=str) + "\n" for z in zeilen)
    return st, log, fertig


def test_klar_schlechte_trades_bekommen_den_halben_einsatz(tmp_path, regel, kurse):
    b = Broker(kurse)
    b.quelle("V1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, log, _ = karte_lauf(b, journal(tmp_path, vier=vier("V1")), regel)
    (post,) = b.posts()
    assert post[2]["epic"] == "GOLD" and post[2]["direction"] == "BUY" and post[2]["size"] == 0.13          # 5 € * 1,08 / 40,3
    k = st["kopien"]["V1"]
    assert k["karte"]["trade"] == "V1" and k["karte"]["erwartet"] > 0 and "Seite: Kauf" in k["karte"]["gruende"]
    (z,) = [x for x in log if x["event"] == "Karte"]
    assert z["einsatz"] == 1.0 and set(gk.MERKMALE) <= set(z) and z["karte"] == "2026-11-01"
    assert st["karte"]["stichtag"] == "2026-11-01" and st["karte"]["voll"]["trades"] == 0

    b = Broker(kurse)
    b.quelle("V2", epic="GOLD", richtung="SELL", level=4000.0, stop=4040.0, ziel=None)
    st, log, _ = karte_lauf(b, journal(tmp_path / "2", vier=vier("V2", -1)), regel)
    (post,) = b.posts()
    assert post[2]["direction"] == "SELL" and post[2]["size"] == 0.06                                       # 2,50 € * 1,08 / 40
    k = st["kopien"]["V2"]["karte"]
    assert k["einsatz"] == 0.5 and k["erwartet"] < -0.15 and "Seite: Verkauf" in k["gruende"]


def test_nur_klar_schlechte_trades_werden_kleiner(tmp_path, regel, kurse):
    """Ein kleiner erwarteter Verlust ändert nichts. Kiron will den Filter "ganz vorsichtig", die Gewinne sollen bleiben."""
    regel["karte"]["einsatz"]["klar_schlecht_unter"] = -50.0
    b = Broker(kurse)
    b.quelle("V2", epic="GOLD", richtung="SELL", level=4000.0, stop=4040.0, ziel=None)
    st, _, _ = karte_lauf(b, journal(tmp_path, vier=vier("V2", -1)), regel)
    assert b.posts()[0][2]["size"] == 0.13 and st["kopien"]["V2"]["karte"]["einsatz"] == 1.0 and st["kopien"]["V2"]["karte"]["erwartet"] < 0


def test_ein_trade_mit_halbem_einsatz_zaehlt_halb():
    k = {"quelle_deal": "A", "karte": {"trade": "A", "einsatz": 0.5}, "r": -1.0, "gebuehr_r": 0.1, "eur": -2.5, "risiko_eur": 2.5,
         "opened_utc": "2026-12-28T10:00:00", "closed_utc": "2026-12-28T12:00:00"}
    voll = {**k, "quelle_deal": "B", "karte": {"trade": "B", "einsatz": 1.0}, "eur": -5.0, "risiko_eur": 5.0, "closed_utc": "2026-12-28T13:00:00"}
    halb, ganz = gk.je_trade([k, voll])
    assert (halb["r"], halb["gebuehr_r"], ganz["r"]) == (-0.5, 0.05, -1.0) and k["r"] == -1.0


def test_ohne_neuen_trade_liest_er_keine_kurse(tmp_path, regel, kurse):
    b = Broker(kurse)
    karte_lauf(b, journal(tmp_path), regel)
    assert b.gelesen == []
    b.quelle("V1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, _, _ = karte_lauf(b, journal(tmp_path, vier=vier("V1")), regel)
    n = len(b.gelesen)
    st, _, _ = karte_lauf(b, journal(tmp_path, vier=vier("V1")), regel, st, now=JETZT + timedelta(minutes=15))
    assert n == len(b.gelesen) == 6 and len(b.posts()) == 1                                 # je Markt zweimal, danach nie wieder


def test_fehlen_die_kerzen_wartet_er_und_kopiert_im_naechsten_lauf(tmp_path, regel, kurse):
    b = Broker(kurse)
    b.fehler = True
    b.quelle("V1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    j = journal(tmp_path, vier=vier("V1"))
    st, log, _ = karte_lauf(b, j, regel)
    assert not b.posts() and st["gesehen"] == {} and [x["event"] for x in log if "Karte" in x["event"]] == ["Karte nicht lesbar"]
    from suche import wache
    assert wache.STUMM_EREIGNIS.search("Karte nicht lesbar") and not wache.STUMM_EREIGNIS.search("Karte")
    b.fehler = False
    st, _, _ = karte_lauf(b, j, regel, st, now=JETZT + timedelta(minutes=15))
    assert len(b.posts()) == 1 and "V1" in st["kopien"]


def test_nach_der_frist_wird_ohne_antwort_nichts_mehr_kopiert(tmp_path, regel, kurse):
    b = Broker(kurse)
    b.quelle("V1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None, alter_min=40)
    st, log, _ = karte_lauf(b, journal(tmp_path, vier=vier("V1", minuten=40)), regel)
    assert not b.posts() and st["gesehen"]["V1"]["grund"] == "älter als 30 Minuten"
    assert sum(x["event"] == "Karte" for x in log) == 1                                      # gelernt wird trotzdem aus ihm


def test_falsche_tabelle_heisst_keine_kopie(tmp_path, regel, kurse):
    regel["karte"]["dateien"]["trades"]["sha256"] = "0" * 64
    b = Broker(kurse)
    b.quelle("V1", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, log, _ = karte_lauf(b, journal(tmp_path, vier=vier("V1")), regel)
    assert not b.posts() and any("passt nicht zur Regeldatei" in str(x.get("fehler")) for x in log)


def test_ein_schnell_verlorener_trade_wird_nachgetragen_und_zaehlt_beim_lernen(tmp_path, regel, kurse):
    """Sonst lernte die Karte nur aus Trades, die länger als eine Viertelstunde offen waren."""
    zu = {"dealId": "C1", "side": "short", "size": 1.0, "entry": 4000.0, "stop": 4012.0, "r": -1.0, "pnl_usd": -12.0,
          "opened_utc": "2026-11-23T14:41:00.5", "closed_utc": "2026-11-23T14:49:00+00:00"}
    b = Broker(kurse)
    j = journal(tmp_path, cb_zu=[zu])
    st, log, _ = karte_lauf(b, j, regel)
    (z,) = [x for x in log if x["event"] == "Karte"]
    assert z["deal"] == "C1" and z["einsatz"] == 0.5 and st["karte"]["klar_schlecht"] == {"trades": 1, "summe_r": -1.0} and not b.posts()
    lauf = bb.Lauf(b, st, JETZT + timedelta(days=9), regel)
    lauf.einsatz.antworten = {"C1": z}
    t = lauf.einsatz.tabelle(gk.buch_lesen(j))
    assert len(t) == len(tabelle()) + 1 and t.iloc[-1].r == -1.0 and t.iloc[-1].Seite == "Verkauf" and not t[list(gk.MERKMALE)].isna().any().any()
    assert gk.lernen(t, pd.Timestamp("2026-12-01"), LERNEN)["trades"] == len(t)


def test_tage_werden_weitergefuehrt_und_luecken_fallen_auf(tmp_path, regel, kurse):
    b = Broker(kurse)
    lauf = bb.Lauf(b, {}, JETZT, regel)
    k = lauf.einsatz.kerzen("GOLD", "HOUR")
    t = lauf.einsatz.tage("GOLD", k)
    echt = gk.tage(kurse["GOLD"][kurse["GOLD"].index < ENDE])
    assert t.index[-1] == pd.Timestamp("2026-11-20") and np.allclose(t.tail(250), echt[echt.index <= t.index[-1]].tail(250))
    assert set(lauf.st["karte_tage"]["GOLD"]["tage"]) == {str(x.date()) for x in t.index if x > pd.Timestamp("2026-10-30")}
    spaeter = k[k.index >= "2026-11-10"]
    assert len(lauf.einsatz.tage("GOLD", spaeter)) == len(t)                                  # die Tage davor weiß er noch
    frisch = bb.Lauf(b, {}, JETZT, regel)
    with pytest.raises(ValueError, match="fehlen Tage"):
        frisch.einsatz.tage("GOLD", spaeter)
    with pytest.raises(ValueError, match="auseinander"):
        frisch.einsatz.tage("GOLD", k * 1.05)


def test_beide_stuecke_der_gross_box_und_ein_trade_in_der_zaehlung(tmp_path, regel, kurse):
    b = Broker(kurse)
    auf = {"richtung": 1, "dist": 40.0, "size_geplant": 0.3, "opened_utc": (JETZT - timedelta(minutes=5)).strftime(bb.FMT),
           "teile": [{"dealId": "B1", "size": 0.1, "offen": True}, {"dealId": "B2", "size": 0.2, "offen": True}]}
    b.quelle("B1", epic="GOLD", level=4000.3, stop=3960.0, ziel=4040.0)
    b.quelle("B2", epic="GOLD", level=4000.3, stop=3960.0, ziel=None)
    st, log, _ = karte_lauf(b, journal(tmp_path, gross=[auf]), regel)
    assert [p[2]["size"] for p in b.posts()] == [0.04, 0.08] and sum(x["event"] == "Karte" for x in log) == 1       # eine Antwort für beide
    assert {k["karte"]["trade"] for k in st["kopien"].values()} == {"B1"} == gk.offene_trades(st)

    b.kurs["GOLD"] = 4040.6                                                              # das erste Stück ist am Ziel, das zweite läuft weiter
    b.pos[QUELLE].pop("B1")
    auf["teile"][0]["offen"] = False
    st, _, eins = karte_lauf(b, journal(tmp_path, gross=[auf]), regel, st, now=JETZT + timedelta(minutes=15))
    assert len(eins) == 1 and gk.je_trade(eins, gk.offene_trades(st)) == []
    b.kurs["GOLD"] = 4000.3
    b.pos[QUELLE].pop("B2")
    st, _, zwei = karte_lauf(b, journal(tmp_path), regel, st, now=JETZT + timedelta(minutes=30))
    (t,) = gk.je_trade([*eins, *zwei], gk.offene_trades(st))
    assert t["stuecke"] == 2 and t["r"] == pytest.approx(1 / 3, abs=0.01) and t["eur"] == pytest.approx(sum(x["eur"] for x in [*eins, *zwei]))
    karte = bb.cockpit(st, [*eins, *zwei], regel, bb.VORAB_KARTE)
    assert karte["zusammenfassung"]["trades"] == 1 and karte["karte"] == st["karte"]


def test_seite_beim_broker_muss_zum_journal_passen(tmp_path, regel, kurse):
    b = Broker(kurse)
    b.quelle("V1", epic="GOLD", richtung="SELL", level=4000.0, stop=4040.0, ziel=None)
    st, _, _ = karte_lauf(b, journal(tmp_path, vier=vier("V1", 1)), regel)
    assert not b.posts() and "passt nicht" in st["gesehen"]["V1"]["grund"]


def test_startkarte_im_journal():
    """Die Karte liegt vor dem ersten Lauf da, sonst fehlt der Bot im Vergleich."""
    karte = json.loads((bb.J / "gold-karte.json").read_text(encoding="utf-8"))
    assert karte["bot"] == "gold-karte" and karte["vorab"] == "suche/VORAB_gold_karte_bot.yaml" and karte["vorab_ok"]
    assert karte["mitglieder"] == list(REGEL["mitglieder"]) and karte["konto"] == "Account 3" and BUENDEL not in json.dumps(karte)
