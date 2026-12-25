"""Strategie-Werkstatt (werkstatt/): kein Blick in die Zukunft, ehrliche Kosten, feste Grenzen. Nur erfundene Kurse, kein Netz."""
import datetime as dt
import hashlib
import json
import pathlib

import numpy as np
import pandas as pd
import pytest
import yaml

from werkstatt import auswahl as aw
from werkstatt import baukasten as bk
from werkstatt import bots, buch, ideen, monat, speicher, vertrauen

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = yaml.safe_load((ROOT / "suche" / "VORAB_werkstatt.yaml").read_text(encoding="utf-8"))
PROFIL = np.full(96, 2.0)


def kerzen(tage: int = 170, saat: int = 1, kurs: float = 20000.0) -> pd.DataFrame:
    t = pd.date_range("2024-01-01 23:00", periods=tage * 288, freq="5min")
    ny = t.tz_localize("UTC").tz_convert(bk.NY)
    offen = ~((ny.hour == 17) | (ny.weekday == 5) | ((ny.weekday == 4) & (ny.hour >= 17)) | ((ny.weekday == 6) & (ny.hour < 18)))
    t = t[offen]
    rng = np.random.default_rng(saat)
    c = kurs * np.exp(np.cumsum(rng.normal(0, 0.0006, len(t))))
    o = np.r_[kurs, c[:-1]]
    h, tief = np.maximum(o, c) * (1 + rng.random(len(t)) * 0.0004), np.minimum(o, c) * (1 - rng.random(len(t)) * 0.0004)
    return pd.DataFrame({"open": o, "high": h, "low": tief, "close": c}, index=t)


def markt(sym: str = "NSXUSD", **k) -> bk.Markt:
    return bk.Markt(sym, kerzen(**k), PROFIL, 20000.0)


MUSTER = ["ausbruch20.k60.ohne.s1.5.ziel2", "band2.k30.trend.s3.lauf", "ruecksetzer10.k60.ohne.s1.5.zeit", "schub1.k240.ohne.s3.lauf",
          "eng4.k120.ohne.s1.5.lauf", "kreuz10.k30.ohne.s3.zeit", "fehlausbruch10.k60.ohne.s1.5.ziel2", "bandgegen2.k60.ohne.s3.zeit",
          "uhrmit9.k480.ohne.s1.zeit", "spanne30.k0.ohne.s1.tag"]


def idee(**k) -> dict:
    return {"name": "probe", "grund": "Ein ganzer Satz, warum jemand hier immer wieder Geld verliert.", "falsch_wenn": "nie", "herkunft": "Test",
            "maerkte": ["NSXUSD"], "seite": "beide", "regel": "ausbruch20.k60.ohne.s1.5.ziel2", **k}


def test_namen_sind_eindeutig_und_lesbar():
    f = bk.alle_fassungen()
    assert len({x.id for x in f}) == len(f) == 9864
    assert all(bk.aus_id(x.id) == x for x in f[::7])


BEDINGUNGEN = [{"was": "trend", "art": "mit"}, {"was": "ruhe", "unter": 1.0}, {"was": "uhr", "von": 8, "bis": 14}, {"was": "wochentag", "tage": [1, 2, 3]},
               {"was": "schub", "stunden": 24, "ueber": 0.2}, {"was": "lage", "tage": 10, "ueber": 0.5},
               {"was": "andere", "maerkte": ["SPXUSD"], "stunden": 12, "ueber": 0.0}, {"was": "termin", "arten": ["cpi", "nfp"], "vorher_h": 48}]


def test_niemand_schaut_in_die_zukunft():
    """Alles nach einem Tag wird durch andere Kurse ersetzt. Kein Trade, der vorher zu war, darf sich ändern."""
    a, b = kerzen(saat=1), kerzen(saat=2)
    schnitt = a.index[int(len(a) * 0.7)]
    c = a.copy()
    faktor = a.loc[:schnitt, "close"].iloc[-1] / b.loc[schnitt:, "open"].iloc[0]
    c.loc[schnitt:] = b.loc[schnitt:] * faktor
    ma, mc = (bk.Markt("NSXUSD", x, PROFIL, 20000.0) for x in (a, c))
    sa, sc = (bk.Markt("SPXUSD", x, PROFIL / 4, 20000.0) for x in (a, c))
    grenze = int(np.datetime64(schnitt, "m").astype(np.int64))

    def gleich(x, y):
        x, y = ({k: v[z["aus"] < grenze] for k, v in z.items()} for z in (x, y))
        assert np.array_equal(x["ein"], y["ein"]) and np.allclose(x["r"], y["r"])
        return len(x["r"])

    assert sum(gleich(bk.trades(ma, bk.aus_id("NSXUSD." + r)), bk.trades(mc, bk.aus_id("NSXUSD." + r))) for r in MUSTER) > 300
    for b_ in BEDINGUNGEN:
        i = idee(wenn=[b_])
        gleich(ideen.rechne(i, "NSXUSD", {"NSXUSD": ma, "SPXUSD": sa}), ideen.rechne(i, "NSXUSD", {"NSXUSD": mc, "SPXUSD": sc}))
    t = idee(regel=None, termin={"arten": ["cpi"], "warte_min": 30, "richtung": "mit", "halten_min": 600, "stop": 1.0})
    assert gleich(ideen.rechne(t, "NSXUSD", {"NSXUSD": ma}), ideen.rechne(t, "NSXUSD", {"NSXUSD": mc})) >= 2


def test_ohne_vorteil_bleiben_die_kosten():
    """Auf einem Zufallsmarkt verliert der ganze Baukasten im Mittel ungefähr seine Kosten."""
    m = markt()
    x = [bk.trades(m, bk.aus_id("NSXUSD." + r)) for r in MUSTER]
    r, k = np.concatenate([z["r"] for z in x]), np.concatenate([z["kosten"] for z in x])
    assert abs(r.mean() + k.mean()) < 4 * r.std() / np.sqrt(len(r))
    assert (k > 0).all()


def test_stop_schon_in_der_einstiegskerze_zaehlt_voll():
    d = kerzen(tage=60)
    m = bk.Markt("NSXUSD", d, PROFIL, 20000.0)
    i = np.array([5000])
    m.l[5000] = m.o[5000] - 1000
    x = bk.ablauf(m, i, np.array([1]), np.array([50.0]), np.array([1.0]), m.t[i] + 600, False, np.zeros(m.n, bool))
    assert x["r"][0] < -1 and x["aus"][0] == m.t[5000] + 5


def test_auswaehler_kennt_nur_die_jahre_davor():
    f = bk.alle_fassungen(("NSXUSD",))[:60] + bk.alle_fassungen(("XAUUSD",))[:60]
    rng = np.random.default_rng(3)
    n = 60000
    ein = rng.integers(aw.tag0(2015) * 1440, aw.tag0(2026) * 1440, n)
    t = {"nr": rng.integers(0, len(f), n), "ein": ein, "aus": ein + 3000, "d": rng.choice([-1, 1], n), "r": rng.normal(0, 1, n), "kosten": np.full(n, 0.01)}
    spaeter = t["aus"] >= aw.tag0(2024) * 1440
    u = {**t, "r": np.where(spaeter, t["r"] + 5, t["r"])}
    a, b = aw.merkmale(aw.Tafel(t, f), 2024), aw.merkmale(aw.Tafel(u, f), 2024)
    pd.testing.assert_frame_equal(a, b)
    ta, na = aw.tor(aw.Tafel(t, f), 2024)
    assert np.array_equal(na, aw.tor(aw.Tafel(u, f), 2024)[1])
    assert aw.lernjahre(2024) == [2019, 2022, 2023] and aw.lernjahre(2022) == [2017, 2018, 2019]


def test_auswahl_haelt_die_grenzen():
    f = bk.alle_fassungen()
    t = aw.Tafel({k: np.zeros(1, np.int64) for k in ("nr", "ein", "aus", "d", "r", "kosten")}, f)
    w = aw.waehle(t, np.random.default_rng(1).permutation(len(f)))
    assert len(w) == aw.ZAHL and len({t.zelle[i] for i in w}) == aw.ZAHL
    assert max(np.bincount(t.markt[w])) <= aw.JE_MARKT and max(np.bincount(t.einstieg[w])) <= aw.JE_EINSTIEG


def test_vertrauen_braucht_viele_neue_trades():
    v = vertrauen.vertrauen(vertrauen.vorwissen(0.15), 100, 0.15)
    assert 0.12 < v["gewicht_neu"] < 0.18
    assert vertrauen.urteil(0.0, 99, 5.0) == "zählen"
    assert vertrauen.urteil(vertrauen.vorwissen(0.15), 400, 0.15) == "hielt"
    assert vertrauen.urteil(0.3, 100, 0.0) == "weiter zählen"                       # Vorwissen allein reicht nie
    assert vertrauen.urteil(0.0, 200, -0.2) == "anpassen oder aus"
    assert vertrauen.urteil(0.0, 200, -0.2, anpassungen=2) == "aus"
    assert vertrauen.vorwissen(5.0) == vertrauen.vorwissen(vertrauen.HOECHSTENS)
    # eine Verbesserung im Rückblick wird nur zu einem Zehntel geglaubt
    assert vertrauen.vorwissen(0.0, angepasst=0.1) - vertrauen.vorwissen(0.0) == pytest.approx(0.01)


def test_regeldatei_und_programm_sagen_dasselbe():
    assert tuple(VORAB["stufe_3_demo"]["pruefpunkte"]) == vertrauen.PRUEFPUNKTE
    assert VORAB["anpassen"]["hoechstens"] == vertrauen.HOECHSTENS_ANPASSUNGEN
    assert VORAB["ideen"]["hoechstens_je_monat"] == buch.KI_IDEEN_JE_MONAT
    assert "90 Prozent" in VORAB["stufe_3_demo"]["hielt"] and vertrauen.HIELT_AB == 0.9
    assert "20 Prozent" in VORAB["stufe_3_demo"]["aus"] and vertrauen.AUS_UNTER == 0.2


def test_ideen_im_ordner_sind_rechenbar():
    dateien = sorted(ideen.ORDNER.glob("*.yaml"))
    assert dateien
    for d in dateien:
        i = ideen.lade(d)
        assert i["name"] == d.stem and set(i["maerkte"]) <= set(bk.MAERKTE)
        assert all(ideen.pruefe_form(n) == [] for n in ideen.nachbarn(i))


def test_falsche_ideen_werden_abgelehnt():
    assert ideen.pruefe_form(idee()) == []
    for k in ({"maerkte": ["TSLA"]}, {"regel": "zauber1.k60.ohne.s1.lauf"}, {"grund": "weil"}, {"seite": "hoch"}, {"wenn": [{"was": "morgen"}]},
              {"termin": {"arten": ["cpi"]}}):
        assert ideen.pruefe_form(idee(**k)), k


def test_buch_zaehlt_ideen_und_wird_nur_angehaengt(tmp_path):
    b = tmp_path / "buch.jsonl"
    jetzt = dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc)
    for n in "abc":
        buch.schreibe("idee", n, b, jetzt, von="KI")
    with pytest.raises(ValueError, match="schon 3 Ideen"):
        buch.schreibe("idee", "d", b, jetzt, von="KI")
    buch.schreibe("idee", "von-kiron", b, jetzt, von="Kiron")
    with pytest.raises(ValueError, match="steht schon"):
        buch.schreibe("idee", "a", b, dt.datetime(2027, 2, 5, tzinfo=dt.timezone.utc), von="KI")
    buch.schreibe("idee", "d", b, dt.datetime(2027, 2, 5, tzinfo=dt.timezone.utc), von="KI")
    buch.schreibe("anpassung", "a", b, jetzt, warum="Probe")
    assert buch.anpassungen("a", buch.lies(b)) == 1 and len(buch.lies(b)) == 6


def test_monatslauf_zaehlt_nur_nach_dem_einfrieren():
    m = markt()
    i = idee()
    alle = ideen.rechne(i, "NSXUSD", {"NSXUSD": m})
    ab = pd.Timestamp("2024-04-01")
    z = {"utc": "2024-04-01T00:00:00Z", "idee": i, "vorwissen": 0.0}
    e = monat.zaehle_idee(z, {"NSXUSD": m})
    assert e["trades"] == int(((alle["ein"] > int(np.datetime64(ab, "m").astype(np.int64))) & (alle["aus"] < m.t[-1])).sum()) > 0
    zeilen = [{"art": "eingefroren", "name": "a"}, {"art": "eingefroren", "name": "b"}, {"art": "aus", "name": "a"}]
    assert list(monat.eingefroren(zeilen)) == ["b"]


def _journal(tmp_path, monate) -> pathlib.Path:
    j = tmp_path / "journal" / "bot-a"
    j.mkdir(parents=True, exist_ok=True)
    z = [{"dealId": "00000000-geheim", "konto": "123456789012", "epic": "GOLD", "richtung": "Kauf", "opened_utc": f"{m}-03T10:00:00Z",
          "closed_utc": f"{m}-0{d}T12:00:00Z", "r": 0.5 if d % 2 else -0.4, "pnl_eur": 2.0} for m in monate for d in (4, 5, 6)]
    (j / "trades.jsonl").write_text("".join(json.dumps(x) + "\n" for x in z), encoding="utf-8")
    return j.parent


def test_speicher_fuenf_monate_genau_aelteres_kurz_nichts_geloescht(tmp_path):
    ziel = tmp_path / "live"
    monate = [f"2026-{m:02d}" for m in range(4, 13)]
    t = speicher.lies_trades(_journal(tmp_path, monate))
    assert not {"dealId", "konto"} & set(t.columns)
    speicher.lege_ab(t, "trades", t.aus.dt.strftime("%Y-%m"), ziel)
    speicher.lege_ab(t.iloc[:1], "trades", t.iloc[:1].aus.dt.strftime("%Y-%m"), ziel)      # weniger Zeilen überschreiben nichts
    assert len(list((ziel / "trades").glob("*.csv.gz"))) == 9
    assert len(pd.read_csv(ziel / "trades" / "2026-04.csv.gz")) == 3
    text = speicher.lage(ziel, dt.date(2026, 12, 25))
    genau, alt = text.split("## Ältere Monate")
    assert "2026-08" in genau and "| 2026-07 |" not in genau and "| 2026-07 |" in alt and "2026-04" in alt
    assert "123456789012" not in text and "geheim" not in text


def test_echte_spannen_machen_den_rueckblick_nur_teurer(tmp_path):
    (tmp_path / "spannen").mkdir()
    pd.DataFrame({"monat": "2026-11", "stunde": range(24), "spanne_prozent": 0.02, "markt": "GOLD"}).to_csv(tmp_path / "spannen" / "2026-11.csv", index=False)
    assert speicher.kosten_faktor("GOLD", 0.01, tmp_path) == pytest.approx(2.0)
    assert speicher.kosten_faktor("GOLD", 0.04, tmp_path) == 1.0
    assert speicher.kosten_faktor("DE40", 0.01, tmp_path) == 1.0


def test_werkstatt_sendet_nie_eine_order():
    for d in (ROOT / "werkstatt").glob("*.py"):
        text = d.read_text(encoding="utf-8")
        assert "capital" not in text.lower().replace("capital.com", "") and "requests" not in text, d.name


def test_pruefstand_schliesst_nur_aus_was_verliert_oder_zu_teuer_ist(monkeypatch):
    from werkstatt import pruefstand as ps
    monkeypatch.setattr(ps, "BOT_TRADES", pathlib.Path("/gibt/es/nicht"))
    for spanne in (2.0, 150.0):
        m = {s: bk.Markt(s, kerzen(saat=n), np.full(96, spanne), 20000.0) for n, s in enumerate(bk.MAERKTE)}
        e = ps.pruefe([idee()], m, "2024-07-01", welten=0)[0]
        assert e["darf_vorwaerts"] == (not e["nein_weil"]) and set(e["belege"]) == set(VORAB["belege"])
        assert not e["belege"]["erfundene_maerkte"] and e["glueck"] != "wohl kein Glück"      # ohne die Probe gilt sie nie als geschafft
        t = ps.als_tabelle(ps.sammle(idee(), m, ["NSXUSD"], {}))
        assert len(t) == e["trades"] and (t.aus > t.ein).all()
    assert "seit 2022 im Minus" in e["nein_weil"] and "Kosten zu hoch" in e["nein_weil"]


def test_laufende_bots_nur_auskunft_und_nur_die_heutige_regel():
    v = {"ab": {"b": "2026-12-01"}, "bots": {n: {"vorteil": 0.02, "gewicht": 600, "streuung": 1.5} for n in "ab"}}
    t = pd.DataFrame({"bot": ["a"] * 40 + ["b"] * 40, "ein": pd.to_datetime(["2026-11-20"] * 80), "r": [1.0, -0.5] * 40})
    d = bots.tabelle(t, v).set_index("bot")
    assert d.demo_trades.to_dict() == {"a": 40, "b": 0}                      # b hat eine neue Regel, die alten Trades zählen nicht
    assert d.sicher_jetzt["a"] > d.sicher_vorher["a"] and d.sicher_jetzt["b"] == d.sicher_vorher["b"]
    assert d.gewicht_demo["a"] == pytest.approx(40 / 640)
    echt = json.loads(bots.VORWISSEN.read_text(encoding="utf-8"))
    assert all(x["gewicht"] >= 1 / vertrauen.BREITE ** 2 - 1 and x["streuung"] > 0 for x in echt["bots"].values())


def test_jahrgang_2027_ist_unveraendert_und_kennt_nur_echte_fassungen():
    roh = (ROOT / "werkstatt" / "jahrgang_2027.json").read_bytes()
    assert hashlib.sha256(roh).hexdigest() in (ROOT / "journal" / "strategie-suche-protokoll.md").read_text(encoding="utf-8")
    j, namen = json.loads(roh), {x.id for x in bk.alle_fassungen()}
    assert j["jahr"] == 2027 and len(j["zufall"]) == 200 and all(set(w) <= namen for w in j["arten"].values())
