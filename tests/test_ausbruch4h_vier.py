"""Tests für gold/ausbruch4h_vier.py, den Zwilling des Gold 4-Std.-Ausbruchs mit vier Startzeiten: Mit Versatz 0 rechnet er
genau wie das Original, mit den anderen wie der Test mit verschobenen Kerzen. Er handelt nur auf Account 7 mit einem Viertel
des Einsatzes je Stück, zählt Runden statt Stücke, fasst nichts Fremdes an und hält das Original nie auf. Alle Kurse und
Kontonummern hier sind erfunden."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from tests.test_ausbruch4h_bot import (BIS, HAUPT, MIN, VON, Antwort, Konto, _q, _welt_regeln,  # noqa: F401
                                       handelszeiten, kurs_um, utc, w)

from gold import ausbruch4h_bot as ab
from gold import ausbruch4h_vier as av
from suche import gold_matrix as gm
from suche import zwilling as zw

ROOT = Path(__file__).resolve().parents[1]
MEINS = "222222220007"
E = {"original": "gold-ausbruch4h", "start_utc": "2026-01-01T00:00:00", "konto": "Account 7"}
TAG = pd.Timestamp("2026-02-10")                 # ein Dienstag im Winter: 6, 7, 8 und 9 Uhr New York sind 11 bis 14 Uhr UTC
STD = ab.STUNDE


@pytest.fixture(autouse=True)
def _regeln(monkeypatch):
    monkeypatch.setattr(av, "KONTO", MEINS)
    monkeypatch.setattr(av, "vorab_ok", lambda: True)


class Konto7(Konto):
    """Capital.com zum Testen wie beim Original, nur mit Account 7. Auf Account 4 darf der Zwilling nie etwas tun."""

    def __init__(self, std, bid=4000.0, da=True, frei=500.0):
        super().__init__(std, bid=bid, konto4=True, frei=frei)
        self.da = da
        self.schliesst = True
        self.level = None

    def accounts(self):
        return super().accounts() + ([{"accountId": MEINS, "balance": {"available": self.frei}}] if self.da else [])

    def positions(self):
        assert self.account_id == MEINS, "der Zwilling darf nur auf Account 7 Positionen lesen"
        return [{"market": {"epic": "GOLD"}, "position": p} for p in self.pos.values()] + self.fremd

    def _request(self, method, path, json=None):
        assert self.account_id == MEINS and (method, path) == ("POST", "/positions")
        self.calls.append((method, path, json))
        self.nr += 1
        deal, d = f"D{self.nr}", 1 if json["direction"] == "BUY" else -1
        level = self.offer if d > 0 else self.bid
        self.pos[deal] = {"dealId": deal, "level": level, "size": json["size"], "direction": json["direction"],
                          "stopLevel": round(level - d * json["stopDistance"], 2)}
        self.refs[f"R{self.nr}"] = {"dealStatus": "ACCEPTED", "affectedDeals": [{"dealId": deal}], "level": level}
        if self.order_fehler:
            raise RuntimeError("Zeitüberschreitung")
        return Antwort({"dealReference": f"R{self.nr}"})

    def close_position(self, deal_id):
        assert self.account_id == MEINS
        self.calls.append(("DELETE", deal_id))
        p = self.pos.pop(deal_id) if self.schliesst else self.pos[deal_id]
        kurs = self.bid if p.get("direction") == "BUY" else self.offer
        return {"dealStatus": "ACCEPTED", "level": self.level or kurs}


def _sig(d=1, dist=60.0, **kw):
    return {"richtung": d, "trend": True, "dist": dist, "gesperrt": False, "ok": True, "warten": False,
            "ergebnis": "Ausbruch", "schluss": 1.0, "hoch_davor": 1.0, "tief_davor": 1.0, **kw}


def _nichts():
    return {**_sig(0), "ok": False, "ergebnis": "kein Ausbruch"}


def _signale(monkeypatch, plan: dict):
    """plan: Beginn der Kerze -> Richtung. Sonst gibt es keinen Ausbruch."""
    monkeypatch.setattr(av, "signal", lambda std, t_g, now, bid, versatz: _sig(plan[t_g]) if t_g in plan else _nichts())


def _lauf(k, st, t, bisher=None, original=(), e=E, send=True):
    return av.run(k, st, utc(t), send, e, bisher, list(original))


# --------------------------------------------------------------------------------------------------------------------
# Kerzen und Signale

def test_versatz_0_ist_genau_das_original(w):  # noqa: F811
    zeiten = [pd.Timestamp(x) for x in ("2026-01-07 12:10", "2026-03-08 08:10", "2026-07-01 14:01", "2026-11-01 05:30",
                                        "2026-02-10 22:30", "2026-02-15 23:30")]
    for t in zeiten:
        assert av.grenze(t, 0) == ab.grenze(t) and av.naechste_grenze(t, 0) == ab.naechste_grenze(t)
    assert av.verschoben(w.m, 0) is w.m
    for t_g in [*w.lang[:3], *w.kurz[:3], pd.Timestamp("2026-02-10 11:00")]:
        a = ab.signal(w.std, t_g, t_g + 2 * MIN, kurs_um(w, t_g))
        b = av.signal(w.std, t_g, t_g + 2 * MIN, kurs_um(w, t_g), 0)
        assert {x: b[x] for x in a if x in b} == {x: a[x] for x in a if x in b} and set(a) - set(b) <= {"gesperrt_jetzt"}
        for h in (1, 4, 9, 16, 17):
            assert av.kerzen_seit(w.std, t_g, t_g + h * STD, 0) == ab.kerzen_seit(w.std, t_g, t_g + h * STD)


@pytest.mark.parametrize("versatz, jetzt, beginn, naechste", [
    (60, "2026-01-07 12:10", "2026-01-07 12:00", "2026-01-07 16:00"),       # Winter: 7 Uhr New York ist 12 Uhr UTC
    (120, "2026-07-01 14:01", "2026-07-01 12:00", "2026-07-01 16:00"),      # Sommer: 8 Uhr New York ist 12 Uhr UTC
    (180, "2026-01-07 13:59", "2026-01-07 10:00", "2026-01-07 14:00"),      # 5 bis 9 Uhr New York
    (60, "2026-11-01 05:30", "2026-11-01 03:00", "2026-11-01 08:00"),       # Uhr zurück: diese Kerze dauert 5 Stunden
    (120, "2026-03-08 07:30", "2026-03-08 05:00", "2026-03-08 08:00"),      # Uhr vor: diese Kerze dauert 3 Stunden
])
def test_grenzen_der_verschobenen_kerzen(versatz, jetzt, beginn, naechste):
    assert av.grenze(pd.Timestamp(jetzt), versatz) == pd.Timestamp(beginn)
    assert av.naechste_grenze(pd.Timestamp(jetzt), versatz) == pd.Timestamp(naechste)


def test_zu_jeder_handelsstunde_schliesst_genau_eine_startzeit():
    """Darum gibt es je Lauf höchstens eine Order. Nur sonntags bei der Uhr-Umstellung fallen zwei zusammen, da ist der
    Markt zu."""
    for von, bis in (("2026-10-30", "2026-11-04"), ("2026-03-06", "2026-03-11")):
        stunden = handelszeiten(von, bis).floor("h").unique()
        assert len(stunden) > 50
        for t in stunden:
            assert sum(av.grenze(t, v) == t for v in av.VERSATZ) == 1, t


@pytest.mark.parametrize("versatz", [60, 120, 180])
def test_jede_startzeit_sieht_was_der_test_mit_verschobenen_kerzen_sieht(w, versatz):  # noqa: F811
    m = av.verschoben(w.m, versatz)
    k4 = m.eb["4h"]
    beginn = pd.DatetimeIndex(m.t[np.r_[0, k4.ende1[:-1] + 1]]).tz_localize("UTC").tz_convert("America/New_York")
    stunde = 18 + versatz // 60
    erlaubt = {(stunde + 4 * i) % 24 for i in range(6)}
    assert np.mean([b.hour in erlaubt and b.minute == 0 for b in beginn]) > 0.8     # der Rest beginnt nach einer Pause
    assert m.eb["1d"] is w.m.eb["1d"] and (m.gesperrt == w.m.gesperrt).all()        # Handelstag und Sperren wie immer
    f = ab.V
    e, d = gm.einstiege(m, f["einstieg"], f["ebene"])
    drin = gm.im_fenster(m, e, pd.Timestamp(VON), pd.Timestamp(BIS))
    e, d = e[drin], d[drin]
    ok = gm.filter_maske(m, f["filter"], f["ebene"], e, d)
    dist = gm.stop_abstand(m, f["stop_art"], f["stop_ebene"], e, d)
    test = {pd.Timestamp(m.t[e[i]]): (int(d[i]), float(dist[i])) for i in np.flatnonzero(ok & (dist >= gm.MIN_ABSTAND))}
    assert len(test) >= 8
    for t_g, (richtung, abstand) in test.items():
        s = av.signal(w.std[w.std.index < t_g], t_g, t_g, kurs_um(w, t_g), versatz)
        assert s["ok"] and s["richtung"] == richtung and s["dist"] == pytest.approx(abstand, abs=1e-3), t_g
    ohne = [t for t in pd.date_range("2026-02-02", "2026-02-06", freq="1h") if av.grenze(t, versatz) == t and t not in test
            and t in w.std.index and t - STD in w.std.index]
    assert ohne and not any(av.signal(w.std, t, t, kurs_um(w, t), versatz)["ok"] for t in ohne)


def test_eine_kerze_mit_nur_einer_stunde_gibt_kein_signal(w, monkeypatch):  # noqa: F811
    """Sonntags um 18 Uhr New York öffnet der Markt. Die Kerze ab 15 Uhr (Startzeit 19 Uhr) hat dann nur eine Stunde Kurse.
    Im Test ist sie zu kurz für ein Signal."""
    t_g = pd.Timestamp("2026-02-16 00:00")                      # Sonntag 19 Uhr New York
    assert av.grenze(t_g, 60) == t_g
    monkeypatch.setattr(gm, "roh_signale", lambda m, *a: (np.ones(len(m.eb["4h"].c), bool), np.zeros(len(m.eb["4h"].c), bool)))
    s = av.signal(w.std, t_g, t_g, kurs_um(w, t_g), 60)
    assert s["stunden"] == 1 and s["richtung"] == 1 and not s["ok"] and "nur 1 Stunde" in s["ergebnis"]


def test_groesse_ist_ein_viertel_und_hoechstens_das_doppelte_risiko():
    assert av.RISIKO_EUR == 1.25 and av.STUECKE == 4 and av.RISIKO_EUR * av.STUECKE == ab.RISIKO_EUR
    assert av.groesse(60.0, _q()) == (0.02, "")                 # 1,25 € * 1,08 / 60 $ = 0,0225 Unzen, abgerundet
    size, _ = av.groesse(200.0, _q())
    assert size == 0.01 and size * 200 / 1.08 <= 2 * av.RISIKO_EUR
    size, warum = av.groesse(290.0, _q())
    assert size is None and "zu grob" in warum
    assert av.groesse(2.5, _q())[0] <= av.MAX_OZ and av.groesse(60.0, _q(eur_rate=None))[0] is None


# --------------------------------------------------------------------------------------------------------------------
# Runden

def test_runden_nehmen_stuecke_auf_solange_eines_offen_ist():
    r: list[dict] = []
    av.runde_zuordnen(r, 0, "a")
    av.runde_zuordnen(r, 60, "b")
    assert len(r) == 1 and [s["id"] for s in r[0]["stuecke"]] == ["a", "b"]
    r[0]["stuecke"][0]["r"] = 0.5
    av.runde_zuordnen(r, 0, "c")                                # dieselbe Startzeit noch einmal: neue Runde
    assert len(r) == 2 and r[1]["id"] == "c"
    r[1]["stuecke"][0]["r"] = 0.1
    av.runde_zuordnen(r, 120, "d")                              # in der letzten Runde ist nichts mehr offen
    assert len(r) == 3 and r[2]["id"] == "d"


def test_eine_runde_zaehlt_in_einheiten_des_vollen_einsatzes():
    s = [{"id": str(i), "versatz": v, "r": x, "pnl_eur": 1.0, "richtung": 1, "opened_utc": f"2026-02-10T1{i}:00:00",
          "closed_utc": f"2026-02-11T0{i}:00:00"} for i, (v, x) in enumerate([(0, 0.4), (60, -0.2), (120, 1.0)])]
    z = av.runde_fertig({"id": "0", "stuecke": s})
    assert z["r"] == pytest.approx(1.2 / 4) and z["anzahl"] == 3 and z["bot"] == av.BOT_ID and z["pnl_eur"] == 3.0
    assert z["opened_utc"].startswith("2026-02-10T10") and z["closed_utc"].startswith("2026-02-11T02")


def test_vier_stuecke_ergeben_eine_runde(w, monkeypatch):  # noqa: F811
    """Vier Ausbrüche in vier Stunden, jeder mit eigenem Stück auf Account 7. Jedes Stück endet nach seinen eigenen vier
    Kerzen, die Runde zählt erst danach und nur einmal."""
    ein = [TAG + pd.Timedelta(hours=h) for h in (11, 12, 13, 14)]
    _signale(monkeypatch, dict.fromkeys(ein, 1))
    k, st = Konto7(w.std), {}
    for i, t in enumerate(ein):
        st, z, blick = _lauf(k, st, t + MIN)
        assert len(k.posts()) == i + 1 and not z["trades"] and not blick["fehler"]
        assert st["stuecke"][str(av.VERSATZ[i])]["trade"]["grenze"] == str(t)
        assert not st.get("fremd"), "eigene Stücke sind nie fremd"
    assert [p[2]["size"] for p in k.posts()] == [0.02] * 4 and k.account_id == HAUPT
    assert {c[1] for c in k.calls if c[0] == "konto"} == {MEINS, HAUPT}
    assert len(st["runden"]) == 1 and len(st["runden"][0]["stuecke"]) == 4 and "Kauf offen" in av.status(st)
    k.bid, k.offer = 4030.0, 4030.5
    stuecke, runden = [], []
    for t in [e + 16 * STD for e in ein]:                       # vier Kerzen später, eine Startzeit nach der anderen
        st, z, _ = _lauf(k, st, t - 14 * MIN)
        assert not z["stuecke"]
        st, z, _ = _lauf(k, st, t + MIN)
        assert len(z["stuecke"]) == 1 and z["stuecke"][0]["grund"] == "zeit" and z["stuecke"][0]["kerzen"] == 4
        assert z["stuecke"][0]["risiko_eur"] == pytest.approx(0.02 * 60 / 1.08, abs=1e-3)
        stuecke += z["stuecke"]
        runden += z["trades"]
    assert len(runden) == 1 and [s["versatz"] for s in stuecke] == list(av.VERSATZ) and not k.pos
    assert runden[0]["r"] == pytest.approx(sum(s["r"] for s in stuecke) / 4, abs=1e-3)
    assert runden[0]["r"] == pytest.approx(29.5 / 60, abs=0.02) and runden[0]["anzahl"] == 4
    assert st["runden"] == [] and st["trades"] == 1 and st["summe_r"] == runden[0]["r"]


def test_gleiche_startzeit_noch_einmal_beginnt_eine_neue_runde(w, monkeypatch):  # noqa: F811
    a, b, c = TAG + 11 * STD, TAG + 12 * STD, TAG + 15 * STD    # 15 Uhr ist die nächste Kerze der ersten Startzeit
    _signale(monkeypatch, {a: 1, b: 1, c: 1})
    k, st = Konto7(w.std), {}
    st, _, _ = _lauf(k, st, a + MIN)
    st, _, _ = _lauf(k, st, b + MIN)
    stop = k.pos.pop("D1")["stopLevel"]                         # das erste Stück endet am Stop
    k.acts["D1"] = [{"dateUTC": (b + 30 * MIN).strftime("%Y-%m-%dT%H:%M:%S"), "source": "SL",
                     "details": {"level": stop, "actions": []}}]
    st, z, _ = _lauf(k, st, c + MIN)
    assert z["stuecke"][0]["grund"] == "stop" and z["stuecke"][0]["r"] <= -1.0 and not z["trades"]
    assert len(st["runden"]) == 2 and st["runden"][1]["stuecke"][0]["versatz"] == 0


def test_eine_runde_riskiert_nie_mehr_als_fuenf_euro(w, monkeypatch):  # noqa: F811
    """Bei 200 $ Stop ist die kleinste Größe 0,01 Unzen schon 1,85 € Risiko. Zwei Stücke gehen, das dritte fiele über 5 €."""
    ein = [TAG + pd.Timedelta(hours=h) for h in (11, 12, 13)]
    monkeypatch.setattr(av, "signal", lambda std, t_g, now, bid, versatz: _sig(dist=200.0) if t_g in ein else _nichts())
    k, st = Konto7(w.std), {}
    for t in ein:
        st, z, _ = _lauf(k, st, t + MIN)
    assert len(k.posts()) == 2 and [s["risiko_eur"] for s in st["runden"][0]["stuecke"]] == [1.8519, 1.8519]
    assert any("zusammen 5.56 € Risiko, erlaubt sind 5.00 €" in g for g in z["log"][-1]["gruende"])
    # vier Stücke zum vollen Viertel passen immer
    voll = [{"id": "a", "stuecke": [{"id": str(v), "versatz": v, "risiko_eur": 1.25, "r": None} for v in (0, 60, 120)]}]
    assert av.risiko_mit(voll, 180, 1.25) == av.RISIKO_RUNDE == 5.0 == ab.RISIKO_EUR
    voll[0]["stuecke"][0]["r"] = -1.0                                   # ein Stück der Runde ist schon zu und zählt weiter
    assert av.risiko_mit(voll, 180, 1.25) == 5.0
    assert av.risiko_mit(voll, 60, 1.25) == 1.25 + 2 * 1.25              # neue Runde: nur was noch offen ist
    voll[0]["stuecke"][1].pop("risiko_eur")
    assert av.risiko_mit(voll, 180, 1.25) == 5.0                         # ohne bekanntes Risiko zählt das volle Viertel


# --------------------------------------------------------------------------------------------------------------------
# Was gegen einen Einstieg spricht

def _versuch(w, monkeypatch, k=None, st=None, **kw):  # noqa: F811
    t = TAG + 12 * STD
    _signale(monkeypatch, {t: 1})
    k = k or Konto7(w.std)
    st, z, _ = _lauf(k, st or {}, t + MIN, **kw)
    gruende = [g for x in z["log"] for g in x.get("gruende") or []]
    return k, st, gruende


def test_ohne_siegel_ohne_eintrag_und_vor_dem_start_oeffnet_er_nichts(w, monkeypatch):  # noqa: F811
    assert len(_versuch(w, monkeypatch)[0].posts()) == 1
    k, _, g = _versuch(w, monkeypatch, e={})
    assert not k.posts() and any("Zwilling-Regel" in x for x in g)
    k, _, g = _versuch(w, monkeypatch, e={**E, "start_utc": "2026-02-11T00:00:00"})
    assert not k.posts() and any("Start erst am" in x for x in g)
    k, _, g = _versuch(w, monkeypatch, e={**E, "ende_utc": "2026-02-01T00:00:00", "ende_grund": "x"})
    assert not k.posts() and any("beendet" in x for x in g)
    monkeypatch.setattr(av, "vorab_ok", lambda: False)
    k, _, g = _versuch(w, monkeypatch)
    assert not k.posts() and any("nicht festgelegt" in x for x in g)


def test_nach_dem_fruehen_ende_oeffnet_er_nichts_mehr(w, monkeypatch):  # noqa: F811
    schlecht = [{"bot": av.BOT_ID, "r": r, "closed_utc": f"2026-01-{i + 2:02d}T10:00:00"}
                for i, r in enumerate([-0.5] * 10 + [0.2] * 5)]
    k, st, g = _versuch(w, monkeypatch, bisher=schlecht)
    assert not k.posts() and any("Zwilling endet" in x for x in g) and st["zwilling"]["status"] == "frueh_ende"
    k, _, g = _versuch(w, monkeypatch, bisher=schlecht[:14])
    assert len(k.posts()) == 1


def test_fremdes_gold_und_gegenrichtung_sperren(w, monkeypatch):  # noqa: F811
    k = Konto7(w.std)
    k.fremd = [{"market": {"epic": "GOLD"}, "position": {"dealId": "FREMD", "level": 3990.0, "size": 1}}]
    k, st, g = _versuch(w, monkeypatch, k=k)
    assert not k.posts() and "fremde Gold-Position auf dem Konto" in g and st["fremd"] == ["FREMD"]
    assert not [c for c in k.calls if c[0] == "DELETE"]
    k = Konto7(w.std)                                            # Positionen der anderen Bots auf dem Konto stören nicht
    k.fremd = [{"market": {"epic": "DE40"}, "position": {"dealId": "WELT", "level": 1.0, "size": 1}}]
    assert len(_versuch(w, monkeypatch, k=k)[0].posts()) == 1
    a, b = TAG + 11 * STD, TAG + 12 * STD
    _signale(monkeypatch, {a: 1, b: -1})
    k = Konto7(w.std)
    st, _, _ = _lauf(k, {}, a + MIN)
    st, z, _ = _lauf(k, st, b + MIN)
    assert len(k.posts()) == 1 and any("Gegenrichtung" in x for x in z["log"][-1]["gruende"])


def test_ein_anderer_gold_bot_auf_dem_konto_die_margin_und_die_pause_sperren(w, monkeypatch):  # noqa: F811
    from gold.bot import konten
    k, _, g = _versuch(w, monkeypatch, k=Konto7(w.std, frei=15.0))
    assert not k.posts() and any("des freien Gelds" in x for x in g)
    k, _, g = _versuch(w, monkeypatch, st={"pausiert": {"seit": "x", "grund": "y"}})
    assert not k.posts() and "Pause ab -25 R" in g
    monkeypatch.setattr(konten, "load", lambda *a: {"zuordnung": {"gold2": MEINS, "r6-vortag-eurusd": MEINS}})
    k, _, g = _versuch(w, monkeypatch)
    assert not k.posts() and any("gold2" in x and "r6-vortag" not in x for x in g)


def test_nur_auf_account_7(w, monkeypatch):  # noqa: F811
    k = Konto7(w.std, da=False)
    _signale(monkeypatch, {TAG + 12 * STD: 1})
    st, z, blick = _lauf(k, {}, TAG + 12 * STD + MIN)
    assert z["log"][0]["event"] == "kein Konto" and not [c for c in k.calls if c[0] in ("POST", "konto")]
    assert "Account 7 nicht gefunden" in blick["fehler"][0], "ohne Konto gibt es auch keinen Ausstieg, die Wache soll es sehen"
    monkeypatch.setattr(av, "KONTO", "")
    assert _lauf(Konto7(w.std), {}, TAG + 12 * STD + MIN)[1]["log"][0]["event"] == "kein Konto"
    monkeypatch.setattr(av, "KONTO", "9" + ab.HAUPT_ENDUNG)
    assert _lauf(Konto7(w.std), {}, TAG + 12 * STD + MIN)[1]["log"][0]["event"] == "kein Konto"


# --------------------------------------------------------------------------------------------------------------------
# Fehler beim Broker

def test_ein_fehler_bei_einer_startzeit_verliert_kein_stueck_der_anderen(w, monkeypatch):  # noqa: F811
    a, b = TAG + 11 * STD, TAG + 12 * STD
    _signale(monkeypatch, {a: 1, b: 1})
    k = Konto7(w.std)
    st, _, _ = _lauf(k, {}, a + MIN)
    echt = av.Stueck.pruefen

    def kaputt(self, *args):
        if self.versatz == 60:
            echt(self, *args)                                    # erst eröffnen, dann stürzt der Rest ab
            raise ValueError("unerwartet")
        return echt(self, *args)

    monkeypatch.setattr(av.Stueck, "pruefen", kaputt)
    st, z, blick = _lauf(k, st, b + MIN)
    assert st["stuecke"]["0"]["trade"]["dealId"] == "D1" and st["stuecke"]["60"]["trade"]["dealId"] == "D2"
    assert len(st["runden"][0]["stuecke"]) == 2 and "unerwartet" in blick["fehler"][0]
    monkeypatch.setattr(av.Stueck, "pruefen", echt)
    st, z, blick = _lauf(k, st, b + 16 * MIN)
    assert not blick["fehler"] and not st.get("fremd") and len(k.posts()) == 2


def _faellig(w, monkeypatch):  # noqa: F811
    a = TAG + 11 * STD
    _signale(monkeypatch, {a: 1})
    k = Konto7(w.std)
    st, _, _ = _lauf(k, {}, a + MIN)
    return k, st, a + 16 * STD


def test_ein_schluss_ohne_beleg_wird_nicht_gebucht(w, monkeypatch):  # noqa: F811
    k, st, aus = _faellig(w, monkeypatch)
    k.schliesst = False                                          # der Broker sagt ja, die Position liegt aber noch da
    st, z, _ = _lauf(k, st, aus + MIN)
    assert not z["stuecke"] and st["stuecke"]["0"]["trade"] and z["log"][-1]["event"] == "Schluss nicht belegt"
    k.schliesst = True
    st, z, _ = _lauf(k, st, aus + 16 * MIN)
    assert z["stuecke"][0]["grund"] == "zeit" and len(z["trades"]) == 1
    k, st, aus = _faellig(w, monkeypatch)
    k.level = 0.24                                               # Kurs weit weg vom Markt wie am 27.11.2026
    st, z, _ = _lauf(k, st, aus + MIN)
    assert not z["stuecke"] and st["stuecke"]["0"]["trade"]["schliessen_versucht"] == "zeit"


def test_order_ohne_bestaetigung_findet_er_wieder(w, monkeypatch):  # noqa: F811
    a, b = TAG + 11 * STD, TAG + 12 * STD
    _signale(monkeypatch, {a: 1, b: 1})
    k = Konto7(w.std)
    st, _, _ = _lauf(k, {}, a + MIN)
    k.order_fehler = True
    echt, n = k.positions, {"n": 0}

    def positions():
        n["n"] += 1
        if n["n"] == 2:                                          # nach der Order ist auch die Liste nicht lesbar
            raise RuntimeError("Netz weg")
        return echt()

    k.positions = positions
    st, z, blick = _lauf(k, st, b + MIN)
    assert st["stuecke"]["60"]["trade"] is None and st["stuecke"]["60"]["ungeklaert"]["vorher"] == ["D1"]
    assert not blick["fehler"] and "Bestätigung fehlt" in av.status(st)
    k.positions, k.order_fehler = echt, False
    st, z, _ = _lauf(k, st, b + 16 * MIN)                        # gleiche Richtung und Größe wie D1, trotzdem eindeutig
    assert st["stuecke"]["60"]["trade"]["dealId"] == "D2" and len(k.posts()) == 2 and not st.get("fremd")
    assert len(st["runden"]) == 1 and len(st["runden"][0]["stuecke"]) == 2


def test_abgelehnte_order_wird_nicht_wiederholt(w, monkeypatch):  # noqa: F811
    k = Konto7(w.std)
    echt = k._request

    def ohne_position(*a, **kw):
        out = echt(*a, **kw)
        k.pos.clear()
        return out

    k._request, k.confirm = ohne_position, lambda ref: {"dealStatus": "REJECTED", "reason": "RISK_CHECK"}
    k, st, _ = _versuch(w, monkeypatch, k=k)
    assert len(k.posts()) == 1 and not st["runden"] and st["stuecke"]["60"]["trade"] is None
    st, _, _ = _lauf(k, st, TAG + 12 * STD + 16 * MIN)
    assert len(k.posts()) == 1


def test_trockenlauf_aendert_nichts(w, monkeypatch):  # noqa: F811
    k, st, aus = _faellig(w, monkeypatch)
    vorher = len(k.calls)
    st2, z, _ = _lauf(k, st, aus + MIN, send=False)
    assert not [c for c in k.calls[vorher:] if c[0] in ("POST", "DELETE")] and not z["stuecke"]
    assert st2["stuecke"]["0"]["trade"]["dealId"] == "D1" and "würde schließen" in [x["event"] for x in z["log"]]


def test_pause_ab_minus_25_r_in_runden(w, monkeypatch):  # noqa: F811
    k, st, aus = _faellig(w, monkeypatch)
    st["summe_r"] = -24.9
    k.pos.clear()
    k.acts["D1"] = [{"dateUTC": (aus - 60 * MIN).strftime("%Y-%m-%dT%H:%M:%S"), "source": "SL",
                     "details": {"level": 3940.5, "actions": []}}]
    st, z, _ = _lauf(k, st, aus + MIN)
    assert z["trades"][0]["r"] == pytest.approx(-0.25, abs=0.01) and st["summe_r"] <= -25 and st["pausiert"]
    assert "Pause" in av.status(st)


# --------------------------------------------------------------------------------------------------------------------
# Journal, Anmeldung über das Original

def test_schreibt_nur_eigene_dateien_und_nur_wenn_sich_etwas_aendert(w, monkeypatch, tmp_path):  # noqa: F811
    k, st, aus = _faellig(w, monkeypatch)
    st, z, blick = _lauf(k, st, aus + MIN)
    ziel = (tmp_path / "vier", tmp_path / "vier.json")
    assert av.schreiben(st, z, blick, *ziel) is True
    assert sorted(p.name for p in ziel[0].iterdir()) == ["log.jsonl", "state.json", "stuecke.jsonl", "trades.jsonl"]
    c = json.loads(ziel[1].read_text(encoding="utf-8"))
    assert c["bot"] == av.BOT_ID and c["zusammenfassung"]["trades"] == 1 and c["konto"] == "Account 7"
    alles = "".join(p.read_text(encoding="utf-8") for p in [ziel[1], *ziel[0].iterdir()])
    assert MEINS not in alles, "keine Kontonummer im öffentlichen Journal"
    leer = {"log": [], "stuecke": [], "trades": []}
    assert av.schreiben({**st, "stand": "später"}, leer, {}, *ziel) is False
    assert av.JDIR.name == "gold-ausbruch4h-vier" and av.JDIR != ab.JDIR and av.COCKPIT != ab.COCKPIT
    for fremd in (ab.JDIR, tmp_path / "gold-state.json"):
        with pytest.raises(RuntimeError):
            av.schreiben(st, z, blick, fremd, ziel[1])


def test_der_lauf_meldet_fehler_und_schreibt_trotzdem(monkeypatch):
    geschrieben = []
    monkeypatch.setattr(av, "schreiben", lambda *a: geschrieben.append(a))
    monkeypatch.setattr(av, "run", lambda *a, **kw: ({}, {"log": [], "stuecke": [], "trades": []}, {"fehler": ["x"]}))
    assert av.lauf(None) == 1 and len(geschrieben) == 1
    monkeypatch.setattr(av, "run", lambda *a, **kw: ({}, {"log": [], "stuecke": [], "trades": []}, {"fehler": []}))
    assert av.lauf(None) == 0 and av.lauf(None, dry_run=True) == 0 and len(geschrieben) == 2


def test_zwilling_mitlaufen_haelt_das_original_nie_auf(tmp_path, capsys):
    datei = tmp_path / "ergebnis"
    gesehen = []

    def gut(client, dry):
        gesehen.append((client, dry, datei.read_text(encoding="utf-8")))     # die "1" steht schon vor dem Start
        return 0

    assert ab.zwilling_mitlaufen("c", datei, True, gut) == 0 and gesehen == [("c", True, "1")]
    assert datei.read_text(encoding="utf-8") == "0"

    def kaputt(client, dry):
        raise ValueError("Zwilling kaputt")

    assert ab.zwilling_mitlaufen("c", datei, False, kaputt) == 1 and datei.read_text(encoding="utf-8") == "1"
    assert "Zwilling kaputt" in capsys.readouterr().err
    assert ab.zwilling_mitlaufen("c", datei, False, lambda *a: 1) == 1 and datei.read_text(encoding="utf-8") == "1"
    assert ab.zwilling_mitlaufen("c", tmp_path / "fehlt" / "x", False, gut) == 1            # Datei nicht schreibbar


def test_das_original_schreibt_erst_sein_journal_und_nimmt_seine_anmeldung_mit(monkeypatch, tmp_path):
    from gold.bot import capital, runner
    folge = []

    class Client:
        def __init__(self, *a, **kw):
            assert kw == {"environment": "demo"}

        def login(self):
            folge.append("login")

        def logout(self):
            folge.append("logout")

    monkeypatch.setattr(capital, "CapitalClient", Client)
    monkeypatch.setattr(runner, "clean_credentials", lambda d: ("a", "b", "c"))
    monkeypatch.setattr(ab, "JDIR", tmp_path)
    monkeypatch.setattr(ab, "run", lambda *a, **kw: folge.append("original") or ({}, [], [], {}))
    monkeypatch.setattr(ab, "schreiben", lambda *a: folge.append("journal"))
    monkeypatch.setattr(av, "lauf", lambda client, dry: folge.append(f"zwilling {dry}") or 1)
    assert ab.main([]) == 0 and folge == ["login", "original", "journal", "logout"]          # ohne Schalter wie bisher
    folge.clear()
    datei = tmp_path / "e"
    assert ab.main(["--zwilling-danach", str(datei)]) == 0, "ein Fehler des Zwillings ist kein Fehler des Originals"
    assert folge == ["login", "original", "journal", "zwilling False", "logout"] and datei.read_text() == "1"
    folge.clear()
    assert ab.main(["--dry-run", "--zwilling-danach", str(datei)]) == 0
    assert folge == ["login", "original", "zwilling True", "logout"]


# --------------------------------------------------------------------------------------------------------------------
# Regeldatei, Liste der Zwillinge, Ablauf

def test_regeln_sind_versiegelt_und_passen_zum_code(monkeypatch):
    monkeypatch.undo()                                                          # hier zählt das echte Siegel
    text = av.VORAB.read_text(encoding="utf-8")
    assert av.vorab_ok(), "Prüfsumme von suche/VORAB_gold_ausbruch4h_vier.yaml fehlt im Protokoll oder passt nicht"
    assert av.KONTO and av.KONTO not in text and "Ja, Account 7 teilen" in text and "Zweiten Bot daneben testen" in text
    r = yaml.safe_load(text)["gold_ausbruch4h_vier"]
    assert r["bot"] == av.BOT_ID and r["original"] == av.ORIGINAL == ab.BOT_ID and r["konto"]["name"] == av.KONTO_NAME
    assert tuple(r["startzeiten_versatz_min"]) == av.VERSATZ and r["signalkerze_min_stunden"] == av.MIN_STUNDEN
    g = r["groesse"]
    assert g["risiko_runde_eur"] == av.RISIKO_RUNDE
    assert (g["risiko_eur"], g["max_unzen"], g["margin_anteil"]) == (av.RISIKO_EUR, av.MAX_OZ, av.MARGE_ANTEIL)
    assert r["urteil"]["pause_r"] == av.PAUSE_R and r["urteil"]["ersatz_nach_runden"] == zw.regel()["ersatz"]["ab_trades"]


def test_eintrag_in_der_liste_der_zwillinge():
    e = av.eintrag()
    assert e["original"] == ab.BOT_ID and e["konto"] == av.KONTO_NAME and e["vorab_key"] == av.KEY
    assert ROOT / e["vorab"] == av.VORAB and ROOT / e["trades"] == av.JDIR / "trades.jsonl"
    r = yaml.safe_load(av.VORAB.read_text(encoding="utf-8"))["gold_ausbruch4h_vier"]["konto"]
    assert e["geteilt_mit"] == r["geteilt_mit"] and e["geteilt_ja"].startswith("2026-12-22T02:43")


def test_ablauf_im_workflow():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "demo-bots.yml").read_text(encoding="utf-8"))
    schritte = [s for j in wf["jobs"].values() for s in j["steps"]]
    ids = [s.get("id") for s in schritte]
    i, j = ids.index("ausbruch4h"), ids.index("ausbruch4h_vier")
    org, vier = schritte[i], schritte[j]
    assert j == i + 1 and vier["continue-on-error"] is True and vier["if"] == org["if"]
    assert "python -m gold.ausbruch4h_bot $ARGS" in org["run"] and "--zwilling-danach" in org["run"]
    # rote Tests des Zwillings stehen in einer Bedingung, darum läuft das Original trotzdem
    assert 'if [ "$TESTS_OK" = "true" ] || python -m pytest -q tests/test_ausbruch4h_vier.py; then' in org["run"]
    assert org["run"].index("tests/test_ausbruch4h_bot.py") < org["run"].index("tests/test_ausbruch4h_vier.py")
    assert "touch .tests-ok/gold_ausbruch4h_vier" in org["run"]
    assert org["run"].startswith('rm -f "$RUNNER_TEMP/vier-ergebnis"') and "vier-ergebnis" in vier["run"]
    assert "python -m gold.ausbruch4h_vier --dry-run" in vier["run"]


def test_mitnutzer_und_kein_zweiter_gold_bot_auf_dem_konto(monkeypatch):
    monkeypatch.undo()
    from suche import mitnutzer as mn
    alle = {b["bot"]: b for b in mn.bots()}
    assert alle[av.BOT_ID] == {"bot": av.BOT_ID, "konto": av.KONTO, "konto_name": "Account 7", "neu": True,
                               "quelle": "gold/ausbruch4h_vier.py"}
    daneben = {b["bot"] for b in mn.bots() if b["konto"] == av.KONTO} - {av.BOT_ID}
    # Kirons Ja vom 22.12.2026 02:43 UTC gilt neben den ersten beiden, um 18:11 UTC wählte er dort auch den Bot für USD/JPY
    assert daneben == {"welt-ausbruch4h", "williams-us", "tokio-usdjpy"}, "neben anderen Bots gilt Kirons Ja nicht"
