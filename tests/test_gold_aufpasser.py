"""Gold-Aufpasser (suche/gold_aufpasser.py, Regeln suche/VORAB_gold_aufpasser.yaml): nur Papier. Kein Blick in die Zukunft, Lernen je Woche, Zählung
in Euro, und er sendet nie eine Order. Nur erfundene Kurse und Trades."""
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from suche import gold_aufpasser as ga
from suche import gold_karte as gk

REGEL = ga.lade_regel()
JETZT = pd.Timestamp("2027-01-13 10:07")


@pytest.fixture(scope="module")
def stunden():
    """1.000 Stundenkerzen bis kurz vor JETZT, 23 am Tag, ohne Wochenende, wie beim Broker."""
    z = pd.date_range("2026-10-20", JETZT.floor("h") - pd.Timedelta(hours=1), freq="h")
    z = z[((z + pd.Timedelta(hours=2)).weekday < 5) & (z.hour != 22)][-1000:]
    c = 3600 * np.exp(np.random.default_rng(3).normal(0, 2e-3, len(z)).cumsum())
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0005, "low": np.minimum(o, c) * 0.9995, "close": c}, index=z)


def vix():
    t = pd.bdate_range("2023-06-01", JETZT)
    return pd.Series(18 + 4 * np.sin(np.arange(len(t)) / 30), index=t)


def lage(d=1):
    s = ga.gk.saat(REGEL["dateien"]["trades"]["pfad"], REGEL["dateien"]["trades"]["sha256"])
    x = s[s.bot == "gold-grossbox"].iloc[-1]
    return {m: x[m] for m in gk.MERKMALE} | {"Seite": "Kauf" if d > 0 else "Verkauf"}


def journal(tmp_path, trades):
    """Schreibt das Journal der Groß-Box und die Antworten der Gold-Karte. trades: (deal, ein, aus oder None, r)."""
    ordner, karte = tmp_path / "gold-grossbox", tmp_path / gk.BOT_ID
    ordner.mkdir(exist_ok=True)
    karte.mkdir(exist_ok=True)
    zu = [{"dealId": n, "richtung": 1, "dist": 10.0, "opened_utc": str(a), "closed_utc": str(b), "r": r} for n, a, b, r in trades if b is not None]
    auf = [{"dealId": n, "richtung": 1, "dist": 10.0, "opened_utc": str(a)} for n, a, b, r in trades if b is None]
    (ordner / "trades.jsonl").write_text("".join(json.dumps(x) + "\n" for x in zu), encoding="utf-8")
    (ordner / "state.json").write_text(json.dumps({"offen": auf}), encoding="utf-8")
    (karte / "log.jsonl").write_text("".join(json.dumps({"event": "Karte", "deal": n, **lage()}) + "\n" for n, *_ in trades), encoding="utf-8")


def lauf(tmp_path, stunden, st=None, jetzt=JETZT, siegel=True, kerzen=None, v=vix):
    return ga.Aufpasser({"start": "2027-01-10T00:00:00"} if st is None else st, jetzt, REGEL, siegel, kerzen or (lambda: stunden), v, tmp_path).lauf()


# ---------- die Regeldatei ----------

def test_regel_ist_versiegelt_und_passt_zum_code():
    assert ga.versiegelt()
    assert tuple(REGEL["lagen"]) == gk.MERKMALE and tuple(REGEL["zustand"]) == ga.ZUSTAND and tuple(REGEL["bots"]) == gk.BOTS
    assert REGEL["warnung_unter_r"] == 0 and REGEL["bei_warnung"] == 0.5 and REGEL["eur_je_r"] == 5
    assert [b["gewarnt"] for b in REGEL["urteil"]["blicke"]] == [80, 160]
    text = ga.VORAB.read_text(encoding="utf-8")
    assert "KNAPP NICHT BESTANDEN" in text and "NUR PAPIER" in text


def test_feste_tabellen_sind_vollstaendig_und_ohne_corona():
    t, g = (gk.saat(d["pfad"], d["sha256"]) for d in (REGEL["dateien"][n] for n in ("trades", "tage")))
    assert list(t.columns) == ["bot", "ein", "aus", "r", *ga.LAGEN] and set(t.bot) == set(gk.BOTS)
    assert not t.ein.dt.year.isin((2020, 2021)).any() and np.isfinite(t.r).all() and (t.aus >= t.ein).all()
    assert (t[t.bot == "gold-grossbox"].Tagestrend == "mit").all()
    assert list(g.columns) == ["tag", "e5", "e1", "lauf", "rendite"] and g.tag.is_monotonic_increasing and np.isfinite(g.drop(columns="tag")).all().all()


# ---------- messen ----------

def test_richtung_ist_eins_wenn_es_geradeaus_geht_und_klein_beim_hin_und_her(stunden):
    n = len(stunden)
    for c, unten, oben in ((np.linspace(3600, 3900, n), 0.999, 1.001), (3600 + 5.0 * (np.arange(n) % 2), 0, 0.02)):
        k = stunden.assign(close=c, high=c + 1, low=c - 1)
        m = ga.messen(k)
        assert unten <= m.e5.iloc[-1] <= oben and unten <= m.e1.iloc[-1] <= max(oben, 0.05)


def test_kein_blick_in_die_zukunft(stunden):
    """Andere Kurse nach dem Einstieg ändern keinen Zustand, auch nicht die Kerze, in der der Einstieg liegt."""
    ein = stunden.index[-60] + pd.Timedelta(minutes=25)
    neu = stunden.copy()
    neu.loc[neu.index > ein - pd.Timedelta(hours=1)] *= 1.07
    alt = gk.saat(REGEL["dateien"]["tage"]["pfad"], REGEL["dateien"]["tage"]["sha256"]).set_index("tag")
    buch = [{"deal": "a", "aus": ein - pd.Timedelta(hours=1), "r": 1.0}, {"deal": "b", "aus": ein + pd.Timedelta(minutes=5), "r": -9.0},
            {"deal": "c", "aus": None, "r": None}]
    aus = []
    for k in (stunden, neu):
        m = ga.messen(k)
        t = pd.concat([alt, ga.je_tag(k, m).dropna()])
        t = t[~t.index.duplicated()]
        aus.append(ga.zustand(ein, m, t, ga.vix_abstand(vix(), t), buch))
    assert aus[0] == aus[1] and aus[0]["Papier"] == "plus" and "-" not in aus[0].values()


def test_lernwoche_beginnt_sonntag_22_uhr():
    assert ga.lernwoche(pd.Timestamp("2026-12-27 21:59")) == pd.Timestamp("2026-12-20 22:00")
    assert ga.lernwoche(pd.Timestamp("2026-12-27 22:00")) == pd.Timestamp("2026-12-27 22:00")
    assert ga.lernwoche(pd.Timestamp("2027-01-01 12:00")) == pd.Timestamp("2026-12-27 22:00")


def test_lernen_nimmt_nur_trades_die_vorher_zu_waren_und_findet_ein_muster():
    t = gk.saat(REGEL["dateien"]["trades"]["pfad"], REGEL["dateien"]["trades"]["sha256"]).copy()
    t["r"] = np.where(t["Richtung 5 Tage"] == "tief", -1.0, 1.0) + np.random.default_rng(1).normal(0, 0.2, len(t))
    a = pd.Timestamp("2026-06-07 22:00")
    k = ga.lernen(t, a, REGEL["lernen"])
    spaet = t.copy()
    spaet.loc[spaet.aus >= a, "r"] = 50.0
    assert k == ga.lernen(spaet, a, REGEL["lernen"]) and k["trades"] == int((t.aus < a).sum())
    x = {m: t[m].iloc[-1] for m in ga.LAGEN}
    assert ga.erwartung(k, "gold-cb", x | {"Richtung 5 Tage": "tief"}) < 0 < ga.erwartung(k, "gold-cb", x | {"Richtung 5 Tage": "hoch"})


# ---------- zählen ----------

def test_bilanz_rechnet_halb_aus_und_den_festen_vergleich():
    zeit = pd.Timestamp("2027-01-11")
    buch = [{"deal": str(i), "aus": zeit + pd.Timedelta(hours=i), "r": r} for i, r in enumerate((2.0, -1.0, -1.0, 1.0))]
    b = ga.bilanz([{"deal": str(i), "warnung": w} for i, w in enumerate((False, True, True, False))], [*buch, {"deal": "x", "aus": None, "r": None}], 5)
    assert b["summe_eur"] == {"voll": 5.0, "halb_bei_warnung": 10.0, "aus_bei_warnung": 15.0, "fest_gleicher_durchschnitt": 3.75}
    assert b["tiefster_rueckgang_eur"] == {"voll": 10.0, "halb_bei_warnung": 5.0, "aus_bei_warnung": 0.0, "fest_gleicher_durchschnitt": 7.5}
    assert b["vorteil_halb_eur"] == 5.0 and b["gewarnt"] == {"trades": 2, "summe_eur": -10.0, "je_trade_eur": -5.0}
    assert ga.bilanz([], buch, 5)["trades"] == 0


def test_pruefblick_erst_mit_datum_und_genug_trades():
    b = lambda w, e: {"gewarnt": {"trades": w}, "erlaubt": {"trades": e}}                   # noqa: E731
    blicke = REGEL["urteil"]["blicke"]
    assert ga.blick_faellig(b(200, 300), pd.Timestamp("2027-07-16"), blicke, 0) is None
    assert ga.blick_faellig(b(79, 300), pd.Timestamp("2027-08-01"), blicke, 0) is None
    assert ga.blick_faellig(b(80, 300), pd.Timestamp("2027-07-17"), blicke, 0) == blicke[0]
    assert ga.blick_faellig(b(80, 300), pd.Timestamp("2028-02-01"), blicke, 1) is None and ga.blick_faellig(b(999, 999), JETZT, blicke, 2) is None


def test_urteil_erkennt_einen_echten_unterschied_und_keinen_falschen():
    rng, t0 = np.random.default_rng(2), pd.Timestamp("2027-01-11")
    for vorteil, soll in ((1.5, True), (0.0, False)):
        w = rng.random(400) < 0.4
        r = rng.normal(0.1, 1.2, 400) + np.where(w, -vorteil, 0)
        u = [{"deal": str(i), "bot": gk.BOTS[i % 4], "ein": str(t0 + pd.Timedelta(hours=i)), "warnung": bool(w[i])} for i in range(400)]
        x = ga.urteil(u, [{"deal": str(i), "aus": t0 + pd.Timedelta(hours=i + 3), "r": float(r[i])} for i in range(400)], 5, 0.01, 1000)
        assert x["bestanden"] is soll


# ---------- der Lauf ----------

def test_ein_neuer_trade_wird_einmal_bewertet_und_danach_gezaehlt(tmp_path, stunden):
    ein = JETZT - pd.Timedelta(minutes=20)
    journal(tmp_path, [("A", ein, None, None)])
    a = lauf(tmp_path, stunden)
    u = [z for z in a.log if z["event"] == "Urteil"]
    assert len(u) == 1 and u[0]["deal"] == "A" and u[0]["warnung"] is (u[0]["erwartet"] < 0) and set(ga.ZUSTAND) <= set(u[0]) and u[0]["gelernt"] == "2027-01-10 22:00:00"
    assert ga.schreiben(a) and a.st["bilanz"]["trades"] == 0 and "Nur Papier" in a.st["status"]
    assert sorted(p.relative_to(tmp_path).as_posix() for p in (tmp_path / ga.BOT_ID).iterdir()) == ["gold-aufpasser/log.jsonl", "gold-aufpasser/stand.json"]
    journal(tmp_path, [("A", ein, JETZT + pd.Timedelta(minutes=5), 2.0)])
    st = json.loads((tmp_path / ga.BOT_ID / "stand.json").read_text(encoding="utf-8"))
    b = lauf(tmp_path, stunden, st, JETZT + pd.Timedelta(minutes=15), kerzen=lambda: pytest.fail("ohne neuen Trade keine Abfrage"))
    assert not b.log and b.st["bilanz"]["summe_eur"]["voll"] == 10.0 and ga.schreiben(b)
    st = json.loads((tmp_path / ga.BOT_ID / "stand.json").read_text(encoding="utf-8"))
    c = lauf(tmp_path, stunden, st, JETZT + pd.Timedelta(minutes=30), kerzen=lambda: pytest.fail("ohne neuen Trade keine Abfrage"))
    assert not ga.schreiben(c)


def test_alte_trades_und_trades_ohne_lagen_zaehlen_nicht(tmp_path, stunden):
    journal(tmp_path, [("vor-dem-start", pd.Timestamp("2027-01-08 10:00"), pd.Timestamp("2027-01-08 12:00"), 1.0), ("ohne", JETZT - pd.Timedelta(hours=1), None, None)])
    (tmp_path / gk.BOT_ID / "log.jsonl").write_text(json.dumps({"event": "Karte", "deal": "vor-dem-start", **lage()}) + "\n", encoding="utf-8")
    a = lauf(tmp_path, stunden)
    assert not a.log and a.st["bilanz"]["trades"] == 0 and a.st["jetzt"]["text"].startswith("Gold ")


def test_ohne_siegel_ohne_kerzen_und_ohne_gold_vix(tmp_path, stunden):
    journal(tmp_path, [("A", JETZT - pd.Timedelta(minutes=20), None, None)])
    a = lauf(tmp_path, stunden, siegel=False)
    assert not a.log and "nicht versiegelt" in a.st["status"]

    def kaputt():
        raise ConnectionError("zu")
    a = lauf(tmp_path, stunden, kerzen=kaputt)
    assert not a.log and "ConnectionError" in a.st["fehler"] and "block" not in a.st
    a = lauf(tmp_path, stunden, a.st, v=kaputt)
    assert [z["event"] for z in a.log] == ["Gold-VIX fehlt", "Urteil"] and a.log[1]["Gold-VIX"] == "-" and "fehler" not in a.st


def test_er_sendet_nie_eine_order_und_kein_bot_liest_ihn():
    code = (ga.ROOT / "suche" / "gold_aufpasser.py").read_text(encoding="utf-8")
    assert not any(x in code for x in ("open_position", "close_position", "switch_account", "client._request", ".post("))
    andere = [p for p in [*(ga.ROOT / "suche").glob("*.py"), *(ga.ROOT / "gold").rglob("*.py")] if p.name != "gold_aufpasser.py"]
    assert not [p.name for p in andere if "gold_aufpasser" in p.read_text(encoding="utf-8") or "gold-aufpasser" in p.read_text(encoding="utf-8")]


def test_zeit_mit_und_ohne_zeitzone(tmp_path, stunden):
    a = ga.Aufpasser({}, datetime(2027, 1, 13, 10, 7, tzinfo=timezone.utc), REGEL, True, lambda: stunden, vix, tmp_path)
    assert a.jetzt == JETZT and a.stamp == "2027-01-13T10:07:00"
