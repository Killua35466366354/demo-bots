"""Die Gold-Staffel mit genaueren Einstiegen (suche/gold_praezise_bot.py): Auswahl der Groß-Box-Trades, Order, Ausstieg, Journal. Ohne
Netz gegen den nachgestellten Broker der Übungs-Bots."""
from __future__ import annotations

import json
from datetime import timezone

import numpy as np
import pandas as pd
import pytest
import yaml

from gold.v2 import termine
from suche import gold_praezise_bot as gp
from suche import gold_staffel_bot as alt
from suche import uebung_bots as ub
from tests.test_uebung_bots import HAUPT, KONTO, Boerse, _reihe, _stunden

REGELN = yaml.safe_load(gp.VORAB.read_text(encoding="utf-8"))
ZEIT = pd.Timestamp("2026-10-13 10:03")                      # ein Dienstag ohne US-Termin
MIN = pd.Timedelta(minutes=1)


@pytest.fixture(autouse=True)
def _umgebung(monkeypatch):
    monkeypatch.setattr(gp, "KONTO", KONTO)
    monkeypatch.setattr(ub, "regeln", lambda bot: REGELN["bot"])


@pytest.fixture(scope="module")
def kurse():
    """Gold steigt über 330 Tage deutlich, der Tagestrend zeigt am Ende nach oben."""
    return {"GOLD": _reihe("GOLD", 3000, 0.0003, 330, 1, trend=6e-6)}


@pytest.fixture(scope="module")
def fallend():
    return {"GOLD": _reihe("GOLD", 4000, 0.0003, 330, 1, trend=-6e-6)}


class Spiel:
    """Läufe hintereinander, der Stand geht wie im Journal einmal durch JSON. `box` sind die offenen Trades der Groß-Box."""

    def __init__(self, k, start=ZEIT - 60 * MIN, **kw):
        self.b, self.st, self.box, self.log, self.trades, self.nr = Boerse(k, start, **kw), {}, {}, [], [], 0
        self.deals = {}
        self.lauf(start)                                     # der erste Lauf merkt sich nur den Start

    def lauf(self, t, send=True, box=True):
        self.b.lauf_bis(t)
        now = self.b.now.to_pydatetime().replace(tzinfo=timezone.utc)
        x = gp.run(self.b, self.st, now, send, self.box if box else None, self.deals)
        assert self.b.account_id == HAUPT                    # das Konto wird immer zurückgestellt
        self.st = json.loads(json.dumps(x.st, default=str))
        self.log += x.log
        self.trades += x.fertige
        self.letzter = x
        return x

    def neu(self, d=1, abstand=30.0, zeit=None):
        """Die Groß-Box öffnet einen Trade mit diesem Abstand zum Stop. Rückgabe: sein Schlüssel."""
        self.nr += 1
        bid = self.b.bid("GOLD")[0]
        self.box[f"G{self.nr}"] = {"id": f"T{self.nr}", "richtung": d, "zeit": self.b.now if zeit is None else pd.Timestamp(zeit),
                                   "stop": round(bid - d * abstand, 2)}
        return f"G{self.nr}"

    @property
    def markt(self):
        return self.st["maerkte"]["GOLD"]

    @property
    def ergebnis(self):
        return self.markt["letzte_pruefung"]["ergebnis"]


def _start(k, t=ZEIT, **kw):
    s = Spiel(k, **kw)
    s.b.lauf_bis(t)
    return s


# ---- Regel ----

def test_regeldatei_passt_zum_code_und_ist_versiegelt(monkeypatch):
    from suche.runde1 import journal_lines, last_value, sha256_text
    text, r, w = gp.VORAB.read_text(encoding="utf-8"), REGELN["bot"], REGELN["bot"]["werte"]
    assert last_value(journal_lines(), gp.KEY) == sha256_text(text)
    assert (r["id"], r["name"], tuple(r["maerkte"])) == (gp.BOT_ID, gp.BOT.name, gp.BOT.maerkte) and r["risiko_eur"] == ub.kb.RISIKO_EUR == 5.0
    assert (w["trend_ema"], w["termin_vor_min"], w["termin_nach_min"], w["ziel_r"], w["mindest_spreads"]) == (50, 60, 30, 1.5, 4)
    assert REGELN["konto"]["name"] == gp.KONTO_NAME == alt.KONTO_NAME == "Account 1"
    assert REGELN["ausfuehrung"]["frist_min"] == gp.FRIST.total_seconds() / 60
    assert "KEIN versiegelter Test bestanden" in text and "Kein versiegelter Test" in r["rueckblick"]
    assert REGELN["rueckblick"]["gewinnfaktor"] == REGELN["rueckblick"]["streng_gelesen"]


def test_konto_ist_das_der_alten_staffel_und_nie_das_hauptkonto(monkeypatch):
    monkeypatch.undo()
    from gold import grossbox_bot
    from gold.bot import konten
    assert gp.KONTO == alt.KONTO != grossbox_bot.KONTO and not gp.KONTO.endswith(konten.HAUPT_ENDUNG)
    assert alt.NEUE_EINSTIEGE is False                       # sonst handelten zwei Gold-Bots auf demselben Konto


def test_tagestrend_wie_im_rueckblick_und_ohne_blick_in_die_zukunft(kurse, fallend):
    wechselnd, gesehen = {"GOLD": _reihe("GOLD", 3500, 0.0005, 330, 10)}, set()
    for k in (kurse, fallend, wechselnd):
        g = _stunden(k["GOLD"])
        tag = g["close"].groupby((g.index + pd.Timedelta(hours=2)).floor("D")).last()
        tag = tag[tag.index.weekday < 5]
        ema = tag.ewm(span=50, adjust=False).mean()
        soll = pd.Series(np.where((tag > ema) & (ema > ema.shift()), 1, np.where((tag < ema) & (ema < ema.shift()), -1, 0)),
                         index=tag.index + pd.Timedelta(hours=22))
        for t in pd.date_range("2026-08-20 09:07", "2026-10-19", freq="7h"):
            if t.weekday() >= 5:
                continue
            ab = g[(g.index >= t - pd.Timedelta(days=gp.TAGE)) & (g.index + pd.Timedelta(hours=1) <= t)]
            d, _ = gp.tagestrend(ab, t)
            assert d == soll.asof(t - MIN), t
            gesehen.add(d)
    assert gesehen == {1, -1}                                # sonst prüft der Vergleich nichts
    with pytest.raises(ub.Warte):
        gp.tagestrend(_stunden(kurse["GOLD"]).iloc[-24 * 60:], pd.Timestamp("2026-10-19 10:00"))


def test_termin_sperre_und_abgelaufener_kalender():
    w = REGELN["bot"]["werte"]
    ev = pd.DataFrame({"utc": pd.to_datetime(["2026-10-14 12:30", "2027-01-01 13:30", "2027-01-01 13:30", "2027-01-01 13:30"]),
                       "art": ["cpi", "fomc", "cpi", "nfp"]})
    zu = [m for m in range(-90, 91, 5) if gp.termin_nah(pd.Timestamp("2026-10-14 12:30") + m * MIN, w, ev)]
    assert zu == list(range(-60, 31, 5))
    assert "abgelaufen" in gp.termin_nah(pd.Timestamp("2027-02-01"), w, ev)
    assert gp.termin_nah(ZEIT, w) is None                    # der echte Kalender reicht und ist an diesem Tag leer
    assert termine.last_date(termine.load(), "nfp") > pd.Timestamp("2027-06-01")


def test_quelle_lesen_kennt_das_journal_der_grossbox(tmp_path):
    p = tmp_path / "state.json"
    assert gp.quelle_lesen(p) is None
    teile = [{"dealId": "A", "entry": 4000.0, "offen": False}, {"dealId": "B", "entry": 4000.0, "offen": True}]
    p.write_text(json.dumps({"offen": [{"id": "x", "richtung": -1, "opened_utc": "2026-10-13T10:01:02", "dist": 20.0, "teile": teile}]}))
    assert gp.quelle_lesen(p) == {"A": {"id": "x", "richtung": -1, "zeit": pd.Timestamp("2026-10-13 10:01:02"), "stop": 4020.0}}
    teile[0].update(offen=True, weg_seit="2026-10-13 11:00:00")      # Teil 1 wartet auf seinen Schlusskurs, der Rest liegt noch
    trade = {"id": "x", "richtung": -1, "opened_utc": "2026-10-13T10:01:02", "dist": 20.0, "teile": teile}
    p.write_text(json.dumps({"offen": [trade]}))
    assert list(gp.quelle_lesen(p)) == ["A"]
    teile[1]["offen"] = False                                # neue Box: beim Broker liegt nichts mehr, nur der Kurs von Teil 1 fehlt
    p.write_text(json.dumps({"offen": [trade]}))
    assert gp.quelle_lesen(p) == {}
    p.write_text(json.dumps({"offen": [{"id": "x"}]}))
    assert gp.quelle_lesen(p) is None                        # lieber warten als falsch schließen
    echt = gp.quelle_lesen()
    assert isinstance(echt, dict)                            # die echte Datei hat diese Form


# ---- Einstieg ----

@pytest.mark.parametrize("d", [1, -1])
def test_order_in_trendrichtung_mit_stop_der_grossbox_und_ziel_bei_anderthalb_r(kurse, fallend, d):
    s = _start(kurse if d > 0 else fallend)
    key = s.neu(d)
    s.lauf(ZEIT)
    (p,) = s.b.pos.values()
    m = s.b.market("GOLD")["snapshot"]
    ein, stop = (m["offer"] if d > 0 else m["bid"]), s.box[key]["stop"]
    r1 = d * (ein - stop)
    assert p["direction"] == ("BUY" if d > 0 else "SELL") and p["stopLevel"] == pytest.approx(stop, abs=0.011)
    assert p["profitLevel"] == pytest.approx(ein + d * 1.5 * r1, abs=0.011)
    assert p["size"] * r1 / 1.1 == pytest.approx(5, abs=0.35)                 # 5 Euro bis zum Stop
    tr = s.markt["trade"]
    assert tr["quelle"] == key and tr["dist"] == pytest.approx(r1, abs=0.011) and tr["trend"] == d and s.st["gesehen"][key]
    s.lauf(ZEIT)                                                              # derselbe Lauf noch einmal
    s.lauf(ZEIT + 15 * MIN)
    assert s.b.nr == 1


def test_gegen_den_trend_oder_ohne_trend_kein_einstieg(kurse, monkeypatch):
    s = _start(kurse)
    s.neu(-1)
    s.lauf(ZEIT)
    assert s.b.nr == 0 and s.ergebnis == "gegen den Tagestrend"
    monkeypatch.setattr(gp, "tagestrend", lambda *a: (0, "x"))
    s.neu(1)
    s.lauf(ZEIT + 15 * MIN)
    assert s.b.nr == 0 and s.ergebnis == "kein klarer Tagestrend"


def test_kein_einstieg_um_einen_us_termin(kurse, monkeypatch):
    s = _start(kurse)
    s.neu(1)
    monkeypatch.setattr(gp, "termin_nah", lambda *a, **k: "US-Termin um 13.10. 10:30 UTC (cpi)")
    s.lauf(ZEIT)
    assert s.b.nr == 0 and s.ergebnis.startswith("kein Einstieg, US-Termin")
    monkeypatch.undo()
    monkeypatch.setattr(gp, "KONTO", KONTO)
    monkeypatch.setattr(ub, "regeln", lambda bot: REGELN["bot"])
    s.lauf(ZEIT + 15 * MIN)
    assert s.b.nr == 0                                       # einmal entschieden bleibt entschieden


def test_nur_frische_trades_nach_dem_start_und_hoechstens_einer(kurse):
    s = _start(kurse)
    vor_start = s.neu(1, zeit=ZEIT - 90 * MIN)
    alt_ = s.neu(1, zeit=ZEIT - 26 * MIN)
    s.lauf(ZEIT)
    assert s.b.nr == 0 and vor_start not in s.st["gesehen"] and s.st["gesehen"][alt_] and s.ergebnis.startswith("verfallen")
    a, b = s.neu(1), s.neu(1, 35.0)
    s.lauf(ZEIT + MIN)
    assert s.b.nr == 1 and s.markt["trade"]["quelle"] == a and s.st["gesehen"][b]
    assert s.ergebnis == "ein Trade ist offen, höchstens einer"
    s.b.schluss(s.markt["trade"]["dealId"], s.markt["trade"]["ziel"], "TP", s.b.now)
    s.lauf(ZEIT + 5 * MIN)
    assert s.trades[0]["grund"] == "ziel" and s.b.nr == 1    # der zweite Trade der Groß-Box wird nicht nachgeholt


def test_stop_zu_nah_oder_schon_durch(kurse):
    s = _start(kurse)
    s.neu(1, 1.0)
    s.lauf(ZEIT)
    s.neu(1, -5.0)
    s.lauf(ZEIT + MIN)
    assert s.b.nr == 0 and s.ergebnis == "Stop der Groß-Box zu nah am Kurs"


def test_ohne_kerzen_wartet_er_bis_zur_frist(kurse, monkeypatch):
    s = _start(kurse)
    s.neu(1)

    def kaputt(*a):
        raise RuntimeError("Zeitüberschreitung")
    monkeypatch.setattr(gp.kb, "stundenkerzen", kaputt)
    x = s.lauf(ZEIT)
    assert s.b.nr == 0 and x.blick["GOLD"]["wartet"] == "Stundenkerzen nicht lesbar" and not s.st["gesehen"]
    s.lauf(ZEIT + 15 * MIN)
    s.lauf(ZEIT + 30 * MIN)
    assert s.b.nr == 0 and s.ergebnis == ub.VERFALLEN + " (Stundenkerzen nicht lesbar)"


def test_probelauf_sendet_nichts(kurse):
    s = _start(kurse)
    s.neu(1)
    x = s.lauf(ZEIT, send=False)
    assert s.b.nr == 0 and x.log[-1]["event"] == "würde kaufen"


def test_ohne_siegel_kein_neuer_trade_aber_der_offene_wird_gefuehrt(kurse, monkeypatch):
    s = _start(kurse)
    key = s.neu(1)
    s.lauf(ZEIT)
    monkeypatch.setattr(ub, "regeln", lambda bot: None)
    s.neu(1)
    del s.box[key]
    s.lauf(ZEIT + 15 * MIN)
    assert s.b.nr == 1 and not s.b.pos and s.trades[0]["grund"] == "groß-box zu"


def test_order_ohne_bestaetigung_wird_im_naechsten_lauf_gefunden(kurse):
    s = _start(kurse)
    key = s.neu(1)
    s.b.order_fehler = True
    s.lauf(ZEIT)
    s.b.order_fehler = False
    s.lauf(ZEIT + 15 * MIN)
    assert s.b.nr == 1 and s.markt["trade"]["quelle"] == key and s.markt["trade"]["dealId"] in s.b.pos


@pytest.mark.parametrize("bekannt", [True, False])
def test_ohne_bestaetigung_nimmt_er_nie_die_kopie_eines_anderen_bots(kurse, monkeypatch, bekannt):
    """Seine Order kam nie an, dafür liegt danach eine gleich große Gold-Position von Nachlegen auf dem Konto. Steht sie dort im Buch,
    fasst er sie nicht an. Ohne das Buch hielte er sie für seine eigene, das zeigt der zweite Fall."""
    s = _start(kurse)
    s.neu(1)

    def weg(art, pfad, **kw):
        raise RuntimeError("keine Antwort")
    with monkeypatch.context() as m:
        m.setattr(s.b, "_request", weg)
        s.lauf(ZEIT)
    offen = s.markt["ungeklaert"]
    assert s.markt["trade"] is None and not s.b.pos
    s.b.fremd = [{"dealId": "KOPIE", "epic": "GOLD", "direction": "BUY", "size": offen["size"], "level": offen["bid"], "stopLevel": offen["stop"]}]
    s.deals = {"KOPIE": "nachlegen"} if bekannt else {}
    s.lauf(ZEIT + 15 * MIN)
    assert (s.markt["trade"] is None) == bekannt and not any(c[0] == "DELETE" for c in s.b.calls)


def test_buecher_liest_die_offenen_trades_aller_bots(tmp_path):
    (tmp_path / "nachlegen").mkdir()
    (tmp_path / "nachlegen" / "state.json").write_text(json.dumps({"kopien": {"Q": {"dealId": "KOPIE", "epic": "GOLD"}}}), encoding="utf-8")
    assert gp.buecher(tmp_path) == {"KOPIE": "nachlegen"}
    (tmp_path / "nachlegen" / "state.json").write_text("{", encoding="utf-8")
    assert gp.buecher(tmp_path) == {}


# ---- Ausstieg ----

def test_schliesst_mit_der_grossbox_und_wartet_wenn_ihre_datei_fehlt(kurse):
    s = _start(kurse)
    key = s.neu(1, 60.0)
    s.lauf(ZEIT)
    s.lauf(ZEIT + 15 * MIN, box=False)
    assert s.b.pos and s.letzter.blick["GOLD"]["wartet"] == "Trades der Groß-Box nicht lesbar"
    del s.box[key]
    s.b.zu.add("GOLD")
    s.lauf(ZEIT + 30 * MIN)
    assert s.b.pos                                           # Markt zu, der nächste Lauf versucht es wieder
    s.b.zu.clear()
    s.lauf(ZEIT + 45 * MIN)
    (t,) = s.trades
    assert not s.b.pos and t["grund"] == "groß-box zu" and t["quelle"] == key and "gebuehr_r" in t and s.st["trades"] == 1


def test_ziel_stop_und_gebuehr_ueber_nacht(kurse):
    s = _start(kurse)
    s.neu(1)
    s.lauf(ZEIT)
    tr = s.markt["trade"]
    s.b.schluss(tr["dealId"], tr["ziel"], "TP", s.b.now)
    s.lauf(ZEIT + 15 * MIN)
    assert s.trades[0]["grund"] == "ziel" and s.trades[0]["r"] == pytest.approx(1.5, abs=0.01)
    s.neu(1)
    s.lauf(ZEIT + 20 * MIN)
    tr = s.markt["trade"]
    morgen = ZEIT + pd.Timedelta(days=1)
    s.b.now = morgen
    s.b.schluss(tr["dealId"], tr["stop"], "SL", morgen)
    s.lauf(morgen)
    t = s.trades[1]
    assert t["grund"] == "stop" and t["naechte"] == 1 and t["gebuehr_r"] > 0 and t["r"] == pytest.approx(-1 - t["gebuehr_r"], abs=0.01)


def test_fremde_gold_position_bleibt_liegen(kurse):
    s = _start(kurse, hedging=True)
    s.b.fremd = [{"dealId": "ALT", "epic": "GOLD", "direction": "SELL", "size": 0.5, "level": 4000.0, "stopLevel": 4100.0}]
    key = s.neu(1)
    s.lauf(ZEIT)
    del s.box[key]
    s.lauf(ZEIT + 15 * MIN)
    assert len(s.trades) == 1 and ("DELETE", "ALT", None) not in s.b.calls


def test_pause_nach_minus_25_r(kurse):
    s = _start(kurse)
    s.st["pausiert"] = {"seit": "x", "grund": "Summe R"}
    s.neu(1)
    s.lauf(ZEIT)
    assert s.b.nr == 0 and "Pause" in s.ergebnis


# ---- Lauf und Journal ----

def test_faellig_nur_wenn_es_etwas_zu_tun_gibt():
    t = pd.Timestamp
    neu = {"A": {"id": "x", "richtung": 1, "zeit": t("2026-10-13 10:01"), "stop": 1.0}}
    st = {"start": "2026-10-13T09:00:00", "gesehen": {}, "maerkte": {"GOLD": {"trade": None}}}
    assert gp.faellig({}, {}, ZEIT) and not gp.faellig(st, {}, ZEIT) and not gp.faellig(st, None, ZEIT)
    assert gp.faellig(st, neu, ZEIT) and not gp.faellig({**st, "gesehen": {"A": "2026-10-13T10:01:00"}}, neu, ZEIT)
    assert not gp.faellig({**st, "start": "2026-10-13T10:02:00"}, neu, ZEIT)
    offen = {**st, "maerkte": {"GOLD": {"trade": {"dealId": "D"}}}}
    assert gp.faellig(offen, {}, ZEIT) and not gp.faellig(offen, neu, t("2026-10-17 12:00"))      # am Wochenende steht Gold


def test_gesehene_trades_vergisst_er_erst_wenn_die_grossbox_sie_zu_hat(kurse):
    s = _start(kurse)
    a, b = s.neu(-1), s.neu(-1)
    s.lauf(ZEIT)
    del s.box[b]
    s.b.now = ZEIT + pd.Timedelta(days=6)
    s.lauf(ZEIT + pd.Timedelta(days=6))
    assert set(s.st["gesehen"]) == {a}


def test_falsches_konto_stoppt_vor_der_order(kurse, monkeypatch):
    s = _start(kurse)
    monkeypatch.setattr(gp, "KONTO", "9000777")
    with pytest.raises(RuntimeError, match="nicht gefunden"):
        s.lauf(ZEIT)
    monkeypatch.setattr(gp, "KONTO", "90003150")
    with pytest.raises(RuntimeError, match="falsch eingetragen"):
        s.lauf(ZEIT)


def test_karte_und_journal(kurse, tmp_path):
    s = _start(kurse)
    key = s.neu(1)
    x = s.lauf(ZEIT)
    assert ub.schreiben(gp.BOT, x.st, x.log, x.fertige, x.blick, tmp_path)
    k = json.loads((tmp_path / "gold-praezise.json").read_text(encoding="utf-8"))
    assert k["konto"] == "Account 1" and k["uebung"] and k["vorab"] == "suche/VORAB_gold_praezise.yaml" and len(k["offen"]) == 1
    assert "Kauf offen" in k["status"] and KONTO not in json.dumps(k) and key
    from suche import abgleich
    assert "gold-praezise" in {p.parent.name for p in tmp_path.glob("*/state.json")} and hasattr(abgleich, "offene")


def test_ohne_zugangsdaten_nichts(monkeypatch, capsys):
    from gold.bot.runner import CRED_KEYS
    for k in CRED_KEYS:
        monkeypatch.delenv(k, raising=False)
    assert gp.main([]) == 0 and "übersprungen" in capsys.readouterr().out


def test_startkarte_liegt_im_journal():
    """Die Karte liegt vor dem ersten Lauf da, sonst fehlt der Bot im Vergleich."""
    karte = json.loads((ub.ROOT / "journal" / "gold-praezise.json").read_text(encoding="utf-8"))
    assert karte["bot"] == gp.BOT_ID and karte["vorab"] == "suche/VORAB_gold_praezise.yaml" and karte["konto"] == "Account 1"
    assert karte["start"] is None or pd.Timestamp(karte["start"]) >= pd.Timestamp("2026-12-25")
