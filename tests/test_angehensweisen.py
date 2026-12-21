"""Tests für suche/angehensweisen.py (suche/VORAB_angehensweisen.yaml). Nur erfundene Trades und Kurse, kein Projektordner."""
import numpy as np
import pandas as pd
import pytest

from suche import angehensweisen as aw
from suche import rueckblick as rb
from suche.runde1 import journal_lines, last_value, sha256_text

CFG = aw.lade_vorab(pruefen=False)


def erfundene_trades(n=3000, saat=1):
    rng = np.random.default_rng(saat)
    bots = ["gold-cb", "vix-sprung", "r6-noise-usdjpy", "krypto-bollinger"]
    familie = {b: f for f, bs in CFG["familien"].items() for b in bs}
    b = rng.choice(bots, n)
    ein = np.sort(np.datetime64("2020-01-01", "ns") + (rng.random(n) * 2400 * 86400e9).astype("timedelta64[ns]"))
    t = pd.DataFrame({"bot": b, "ein": ein, "aus": ein + np.timedelta64(8, "h")})
    streu = pd.Series({"gold-cb": 2.5, "vix-sprung": 0.3, "r6-noise-usdjpy": 0.6, "krypto-bollinger": 1.4})
    t["r"] = rng.normal(0.05, 1, n) * t["bot"].map(streu)
    t["familie"] = t["bot"].map(familie)
    return t


def test_regeldatei_versiegelt_und_neun_wege():
    assert last_value(journal_lines(), aw.KEY) == sha256_text(aw.VORAB.read_text(encoding="utf-8"))
    assert len(CFG["alle_neun"]) == 9
    assert set(CFG["varianten"]) < set(CFG["alle_neun"])
    bots = [b for bs in CFG["familien"].values() for b in bs]
    assert len(bots) == len(set(bots)) == 21
    assert set(CFG["zweitmeinung"]["markt"]) == set(bots)
    assert "pine-k5" not in bots


@pytest.mark.parametrize("budget", [False, True])
def test_gewichte_kennen_die_zukunft_nicht(budget):
    t = erfundene_trades()
    monate = np.arange(np.datetime64("2023-01"), np.datetime64("2026-01"))
    vorher = aw.gewichte(t, CFG["einsatz"], monate, budget)
    grenze = pd.Timestamp("2024-06-01")
    t2 = t.copy()
    t2.loc[t2["aus"] >= grenze, "r"] *= 50.0
    nachher = aw.gewichte(t2, CFG["einsatz"], monate, budget)
    frueh = vorher.index <= np.datetime64("2024-06", "M")
    assert np.allclose(vorher[frueh], nachher[frueh])
    assert not np.allclose(vorher[~frueh], nachher[~frueh])


def test_gewichte_kleiner_bei_grosser_schwankung_und_in_den_grenzen():
    g = aw.gewichte(erfundene_trades(), CFG["einsatz"], np.array([np.datetime64("2025-01")]), False).iloc[0]
    assert g["gold-cb"] < g["krypto-bollinger"] < g["r6-noise-usdjpy"] < g["vix-sprung"]
    assert g.min() >= CFG["einsatz"]["grenzen"][0] - 1e-9 and g.max() <= CFG["einsatz"]["grenzen"][1] + 1e-9


def test_budget_bremst_die_familie_mit_den_meisten_trades():
    t = erfundene_trades()
    gold = t[t["bot"] == "gold-cb"]
    t = pd.concat([t] + [gold.assign(bot=b) for b in ("gold-zonen", "gold-staffel", "gold-grossbox")], ignore_index=True)
    mo = np.array([np.datetime64("2025-01")])
    faktor = (aw.gewichte(t, CFG["einsatz"], mo, True) / aw.gewichte(t, CFG["einsatz"], mo, False)).iloc[0]
    assert faktor["gold-cb"] == faktor["gold-zonen"] < 0.8
    assert faktor["vix-sprung"] > faktor["gold-cb"]


def test_wochen_p_erkennt_nur_schlechte_wochen():
    t = erfundene_trades(1500).sort_values("ein").reset_index(drop=True)
    rng = np.random.default_rng(4)
    maske = rng.random(len(t)) < 0.3
    assert aw.wochen_p(t, maske, 6, 500, rng) > 0.02
    t.loc[maske, "r"] -= 1.5
    assert aw.wochen_p(t, maske, 6, 500, rng) < 0.01


def test_zu_wenig_trades_heisst_faktor_eins():
    t = erfundene_trades(60)
    g = aw.gewichte(t, CFG["einsatz"], np.array([np.datetime64("2020-02")]), False).iloc[0]
    assert (g == 1.0).all()


def test_tal_und_wochen_summen():
    assert aw.tal(np.array([1.0, -2.0, 0.5, -1.0, 3.0])) == 2.5
    assert aw.tal(np.array([-1.0, 2.0])) == 1.0
    t = pd.DataFrame({"aus": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-16"]), "r": [1.0, 2.0, -1.0]})
    s = aw.wochen_summen(t, np.array([1.0, 0.5, 2.0]), "2024-01-01", "2024-01-20")
    assert s.sum() == 0.0 and s.max() == 2.0 and (s == 0).any()


def test_block_p_sieht_keinen_unterschied_bei_gleichen_reihen():
    rng = np.random.default_rng(3)
    y = rng.normal(0.1, 1, 150)
    assert aw.block_p(3 * y, y, 6, 500, rng)["p"] > 0.4
    assert aw.block_p(y + 1.0, y, 6, 500, rng)["p"] < 0.01


def test_offene_trades_zaehlt_nur_frueher_begonnene():
    ein = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-05"]).to_numpy("datetime64[ns]")
    aus = pd.to_datetime(["2024-01-03", "2024-01-04", "2024-01-06"]).to_numpy("datetime64[ns]")
    assert list(aw._offene(ein, aus)) == [0, 1, 0]


def test_verspaeteter_cot_bericht_zaehlt_erst_ab_veroeffentlichung():
    s = pd.Series(pd.to_datetime(["2025-09-23", "2025-10-21", "2026-01-06"]))
    assert list(aw.cot_bekannt(s, CFG).dt.strftime("%Y-%m-%d")) == ["2025-09-29", "2025-12-02", "2026-01-12"]


def test_auktion_guete_vergleicht_nur_mit_frueheren(tmp_path):
    n = 9
    d = pd.date_range("2024-01-10", periods=n, freq="28D").strftime("%Y-%m-%dT00:00:00")
    a = pd.DataFrame({"cusip": [f"c{i}" for i in range(n)], "inflationProtected": "No", "floatingRate": "No",
                      "originalSecurityTerm": "10-Year", "competitiveAuctionCloseDate": d,
                      "competitiveAuctionCloseTime": "01:00 PM", "bidToCoverRatio": [2.5] * 6 + [2.2, 2.8, 2.5],
                      "primaryDealersCompetitiveParAwarded": [10.0] * 6 + [20.0, 5.0, 10.0],
                      "directBiddersCompetitiveParAwarded": 20.0, "indirectBiddersCompetitiveParAwarded": 70.0})
    a.to_csv(tmp_path / "a.csv", index=False)
    s = aw.auktions_signale(str(tmp_path / "a.csv"), 6, ("10-Year",))
    assert list(s["guete"])[:8] == [0, 0, 0, 0, 0, 0, -1, 1]
    assert str(s["utc"].iloc[0]) == "2024-01-10 18:00:00"            # 13:00 New York im Winter


def test_schwung_signal_nimmt_nur_vormonate():
    idx = pd.period_range("2022-01", "2024-12", freq="M")
    rng = np.random.default_rng(5)
    k = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.02, (len(idx), 8)), axis=0)), index=idx, columns=CFG["waehrungen"]["liste"])
    s = aw.schwung_signal(k, CFG)
    k2 = k.copy()
    k2.loc["2024-06":] *= rng.random(8) + 0.5
    s2 = aw.schwung_signal(k2, CFG)
    assert np.allclose(s.loc[:"2024-06"], s2.loc[:"2024-06"])
    assert s.index[0] == pd.Period("2023-02", "M")


def test_drei_kreuze_beste_gegen_schlechteste():
    m = pd.Period("2024-02", "M")
    w = CFG["waehrungen"]["liste"]
    kurs = pd.DataFrame([[1.0] * 8, [1.0, 1.1, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9]], index=[m - 1, m], columns=w)
    zins = pd.DataFrame([[0.0] * 8] * 2, index=[m - 1, m], columns=w)
    sig = pd.DataFrame([[4, 8, 7, 6, 5, 3, 2, 1]], index=[m], columns=w)
    t = aw.kreuz_trades(kurs, zins, sig, [m], CFG)
    assert list(t["kauf"]) == ["EUR", "GBP", "JPY"] and list(t["verkauf"]) == ["CAD", "NZD", "AUD"]
    kosten = 0.00006 + 0.00015 + 2.0 / 1200
    assert np.isclose(t["r"].iloc[0], 1.1 / 0.9 - 1 - kosten)


class ErfundenerMarkt:
    """Gerade so viel Markt, wie regel_ausbruch4h braucht. Fünf-Minuten-Kerzen ohne Lücke, New York = UTC - 5 h."""

    def __init__(self, tage=120, saat=2):
        rng = np.random.default_rng(saat)
        self.n = tage * 288
        self.t = np.datetime64("2024-01-08T22:00", "ns") + np.arange(self.n) * np.timedelta64(5, "m")
        self.c = 100 * np.exp(np.cumsum(rng.normal(0, 0.001, self.n)))
        self.o = np.r_[100.0, self.c[:-1]]
        self.h, self.l = np.maximum(self.o, self.c) * 1.0002, np.minimum(self.o, self.c) * 0.9998
        self.nymin = (17 * 60 + 5 * np.arange(self.n)) % 1440
        self.tix = np.arange(self.n) // 288
        self.gpos = np.arange(tage)
        self.trend_vor = rng.choice([-1, 1], tage)
        self.sym, self.versatz = "X", 0


def test_raster_null_ist_die_alte_regel_und_verschoben_beginnt_spaeter():
    m = ErfundenerMarkt()
    term = np.array([], "datetime64[ns]")
    p = CFG["regeln"]["ausbruch4h_ohne_ziel"]
    alt = rb.regel_ausbruch4h(m, {"regeln": {"ausbruch4h": p}}, term)
    neu = aw.signale("ausbruch4h_ohne_ziel", m, CFG, term)
    assert alt and [(s["i0"], s["d"], s["sd"], s["zd"]) for s in alt] == [(s["i0"], s["d"], s["sd"], s["zd"]) for s in neu]
    for v in (0, 60, 120, 180):
        m.versatz = v
        s = aw.signale("ausbruch4h_ziel_1r", m, CFG, term)
        assert s and all((int(m.nymin[x["i0"]]) - 18 * 60 - v) % 240 == 0 for x in s)
        assert all(np.isclose(x["zd"], x["sd"]) for x in s)


def test_urteil_zaehlt_holm_ueber_alle_neun():
    gut = {"Trades": True, "Gewinnfaktor": True}
    erg = {n: {"p": 0.5, "huerden": dict(gut)} for n in CFG["alle_neun"]}
    erg["raster_gold"]["p"] = 0.005                                  # unter 0,05 / 9
    erg["auktion_us"]["p"] = 0.02                                    # allein gut, nach Holm nicht
    erg["raster_welt"]["huerden"]["Gewinnfaktor"] = False
    aw.urteile(erg, CFG)
    assert erg["raster_gold"]["urteil"] == "bestanden"
    assert erg["auktion_us"]["urteil"] == "Kandidat"
    assert erg["raster_welt"]["urteil"] == "durchgefallen"
    with pytest.raises(SystemExit):
        aw.urteile({"raster_gold": erg["raster_gold"]}, CFG)


def test_ergebnis_passt_zur_regeldatei_und_zum_urteil():
    import json
    d = json.loads(aw.pathlib.Path(str(aw.ERGEBNIS) + ".json").read_text(encoding="utf-8"))
    assert d["kopf"]["vorab_sha256"] == sha256_text(aw.VORAB.read_text(encoding="utf-8"))
    assert sorted(d["varianten"]) == sorted(CFG["alle_neun"])
    assert [n for n, e in d["varianten"].items() if e["urteil"] == "bestanden"] == ["raster_gold"]
