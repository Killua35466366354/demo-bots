"""Vorteils-Wächter (suche/vorteil.py): Marke, Weg zurück, Karte, alle Bots zusammen und die Linien. Ohne Netz, ohne echtes Journal."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from suche import vorteil as vt

ROOT = Path(__file__).resolve().parents[1]
RG = yaml.safe_load((ROOT / "suche" / "VORAB_vorteil.yaml").read_text(encoding="utf-8"))["vorteil"]
Z = {"trades": 3, "anteil": 0.5, "monate": 12}
TAG = pd.Timestamp("2027-01-04 10:00")


def folge(*r):
    return [(TAG + pd.Timedelta(days=i), x) for i, x in enumerate(r)]


def trade(tag, r):
    return {"closed_utc": f"{tag}T12:00:00", "r": r}


def test_gewinne_werden_nicht_angespart():
    """Ein langer guter Lauf verdeckt keinen späteren Fall: Die Fehlsumme beginnt nach jedem Plus wieder bei null."""
    v = vt.verlauf(folge(*[2.0] * 50, -1.0, -1.0), 0.1, 3.0, Z)
    assert v["marke"] is None and v["fehlsumme"] == pytest.approx(-2.2)
    assert vt.verlauf(folge(*[2.0] * 50, -1.0, -1.0, -1.0), 0.1, 3.0, Z)["marke"]["trades"] == 0


def test_marke_faellt_erst_mit_genug_trades_und_der_halben_linie():
    tief = [-1.0] * 3
    assert vt.verlauf(folge(*tief, 1.0, 1.0), 0.1, 3.0, Z)["marke"]["summe_r"] == 2.0            # genug verdient, aber erst zwei Trades
    assert vt.verlauf(folge(*tief, 1.0, 1.0, -1.0), 0.1, 3.0, Z)["marke"]                         # drei Trades, aber erst 1,0 von 1,5 R
    v = vt.verlauf(folge(*tief, 1.0, 1.0, -0.5), 0.1, 3.0, Z)
    assert v["marke"] is None and v["fehlsumme"] == 0.0 and v["frueher"][0]["trades"] == 3


def test_karte_nach_einer_zweiten_linie_oder_nach_zwoelf_monaten():
    assert vt.verlauf(folge(*[-1.0] * 5), 0.1, 3.0, Z)["marke"]["karte"] is None
    assert vt.verlauf(folge(*[-1.0] * 6), 0.1, 3.0, Z)["marke"]["karte"] == "noch eine Linie verloren"
    w = folge(*[-1.0] * 3)
    seit = w[-1][0]
    assert vt.verlauf(w, 0.1, 3.0, Z, seit + pd.DateOffset(months=11))["marke"]["karte"] is None
    assert "12 Monaten" in vt.verlauf(w, 0.1, 3.0, Z, seit + pd.DateOffset(months=12))["marke"]["karte"]


def test_reihenfolge_nach_schluss_und_offene_trades_zaehlen_nicht():
    z = {"k": 0.0, "h": 2.0, "quote": 0.5, "quote_null": 0.4}
    t = [trade("2027-01-06", -1.0), {"r": None, "closed_utc": None}, trade("2027-01-05", 3.0), trade("2027-01-04", -1.0)]
    s = vt.bot_stand(t, z, Z, TAG)
    assert (s["trades"], s["fehlsumme"], s["verbraucht_pct"], s["pf"], s["status"]) == (3, -1.0, 50, 1.5, "ok")
    assert vt.bot_stand([], z, Z, TAG)["status"] == "wartet"


def test_gruppe_zaehlt_nur_fertige_wochen():
    linien = {"a": {"k": 0.0, "streuung": 1.0}, "b": {"k": 0.0, "streuung": 2.0}}
    g = {"h": 3.0, "zurueck_trades": 2, "zurueck_anteil": 0.5}
    t = {"a": [trade("2027-01-05", -1.0), trade("2027-01-12", -1.0)], "b": [trade("2027-01-06", -2.0)]}
    assert vt.gruppe_stand(t, linien, g, pd.Timestamp("2027-01-10 23:00"))["wochen"] == 0
    s = vt.gruppe_stand(t, linien, g, pd.Timestamp("2027-01-11"))
    assert (s["wochen"], s["trades"], s["fehlsumme"], s["marke"]) == (1, 2, -2.0, None)
    assert vt.gruppe_stand(t, linien, g, pd.Timestamp("2027-01-18"))["marke"]["seit"] == pd.Timestamp("2027-01-18")
    t["a"] += [trade("2027-01-19", 1.0), trade("2027-01-20", 1.0)]
    assert vt.gruppe_stand(t, linien, g, pd.Timestamp("2027-01-25"))["marke"] is None


def test_linien_in_der_regeldatei_passen_zusammen():
    assert len(RG["linien"]) == 17
    for bid, z in RG["linien"].items():
        assert z["trades"] >= 40 and z["k"] == pytest.approx(z["mittel"] / 2, abs=1e-4), bid
        assert 0 < z["quote_null"] < z["quote"] < 1 and z["h"] > 3 * z["streuung"], bid


def test_linie_trifft_die_zahl_der_fehlalarme():
    """Eine zweite, einfache Rechnung mit anderen Zufallszahlen: Der halb so gute Bot trifft die Linie in rund 10 von 100 Jahren."""
    rng = np.random.default_rng(1)
    t = pd.DataFrame({"ein": pd.date_range("2022-01-03", "2026-10-30", freq="3D"), "bot": "x"})
    t["r"] = np.where(rng.random(len(t)) < 0.5, 1.4, -1.0)
    z = vt.linie(t, laeufe=600)
    p, treffer = vt._tausch(t.r.to_numpy(), t.r.mean() / 2), 0
    for _ in range(1000):
        s = 0.0
        for r in rng.choice(t.r.to_numpy(), 122):
            r = -1.0 if r > 0 and rng.random() < p else r
            s = min(0.0, s + r - z["k"])
            if s <= -z["h"]:
                treffer += 1
                break
    assert 60 <= treffer <= 145
    assert vt.linie(t, laeufe=600) == z


def test_ohne_siegel_rechnet_er_nicht(monkeypatch, capsys):
    monkeypatch.setattr(vt, "KEY", "VORAB_gibt_es_nicht sha256 ")
    monkeypatch.setattr(vt, "demo_trades", lambda: pytest.fail("ohne Siegel darf er nichts lesen"))
    assert vt.main(["--schreiben"]) == 0
    assert "rechnet nicht" in capsys.readouterr().out


def test_neue_linien_nur_aus_versiegelten_dateien(tmp_path, monkeypatch):
    from suche import vergleich as vg
    dateien = {"VORAB_vorteil": {"linien": {"a": {"h": 1}}, "gruppe": {"h": 5}},
               "VORAB_vorteil_neu": {"linien": {"b": {"h": 2}}, "gruppe": {"h": 6}}, "VORAB_vorteil_offen": {"linien": {"c": {"h": 3}}}}
    for name in dateien:
        (tmp_path / f"{name}.yaml").write_text("x: 1")
    monkeypatch.setattr(vt, "VORAB", tmp_path / "VORAB_vorteil.yaml")
    monkeypatch.setattr(vg, "_versiegelt", lambda d, key, teil: dateien[d.stem] if d.stem != "VORAB_vorteil_offen" and key == f"{d.stem} sha256 " else None)
    rg = vt.regel()
    assert set(rg["linien"]) == {"a", "b"} and rg["gruppe"]["h"] == 6


def test_bericht_nennt_marke_und_karte_und_schreibt_nur_zwei_dateien(tmp_path, monkeypatch, capsys):
    h = RG["linien"]["us500-ruecksetzer"]["h"]
    t = {"us500-ruecksetzer": [trade("2027-01-05", -h - 1), trade("2027-01-06", -h)], "gold-cb": [trade("2027-01-05", 2.0)], "kopierer": [trade("2027-01-05", 1.0)]}
    monkeypatch.setattr(vt, "regel", lambda: RG)
    monkeypatch.setattr(vt, "J", tmp_path)
    monkeypatch.setattr(vt, "demo_trades", lambda: (t, {"us500-ruecksetzer": "Rücksetzer", "gold-cb": "Gold", "kopierer": "Kopierer"},
                                                    {"gold-cb": "2026-11-03"}))
    assert vt.main(["--schreiben"]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["vorteil.json", "vorteil.md"]
    text, s = (tmp_path / "vorteil.md").read_text(encoding="utf-8"), json.loads((tmp_path / "vorteil.json").read_text(encoding="utf-8"))
    assert "1 Bot mit Marke: Rücksetzer." in text and "Karte: noch eine Linie verloren." in text and "| Gold | in Ordnung | 1 | 100 % |" in text
    assert s["bots"]["us500-ruecksetzer"]["status"] == "karte" and s["ohne_linie"] == ["kopierer"] and set(s["bots"]) == {"us500-ruecksetzer", "gold-cb"}


def test_kein_bot_und_kein_broker():
    """Er liest nur. Kein anderes Programm im Repo liest sein Ergebnis, und er kennt den Broker nicht."""
    quelle = (ROOT / "suche" / "vorteil.py").read_text(encoding="utf-8")
    assert "capital" not in quelle.lower() and "requests" not in quelle
    leser = [p.name for p in (ROOT / "suche").glob("*.py") if p.name != "vorteil.py" and "vorteil.json" in p.read_text(encoding="utf-8")]
    assert not leser


def test_vergleich_liefert_jeden_bot():
    """Der Wächter braucht die Trades aller Bots, nicht nur die der Gruppe."""
    trades, namen, starts = vt.demo_trades()
    assert set(namen) == set(starts) and all(isinstance(ts, list) for ts in trades.values())
    assert "gold-cb" in trades


def test_pause_zaehlt_ab_dem_letzten_schluss_und_offene_trades_sind_keine():
    jetzt = pd.Timestamp("2027-01-31")
    t = [trade("2027-01-05", 1.0), trade("2027-01-11", -1.0)]
    assert vt.pause(t, "2026-11-01", False, 19.0, jetzt) == {"pause_tage": 20, "pause_rueckblick_tage": 19.0, "still": True}
    assert vt.pause(t, "2026-11-01", False, 19.0, jetzt + pd.Timedelta(hours=23))["pause_tage"] == 20       # derselbe Tag, dieselbe Datei
    assert not vt.pause(t, "2026-11-01", False, 25.0, jetzt)["still"]
    assert vt.pause(t, "2026-11-01", True, 5.0, jetzt)["pause_tage"] == 0
    assert vt.pause([], "2027-01-01", False, 25.0, jetzt) == {"pause_tage": 30, "pause_rueckblick_tage": 25.0, "still": True}
    assert not vt.pause([], None, False, 25.0, jetzt)["still"] and not vt.pause(t, None, False, None, jetzt)["still"]


def test_jeder_bot_mit_linie_hat_eine_laengste_pause():
    grenzen = json.loads(vt.PAUSEN.read_text(encoding="utf-8"))["laengste_pause_tage"]
    assert set(vt.regel()["linien"]) == set(grenzen) and all(5 < x < 300 for x in grenzen.values())
    assert vt.laengste_pause(pd.Series(pd.to_datetime(["2026-01-10", "2026-01-01", "2026-01-04"]))) == 6.0


def test_bericht_nennt_einen_stillen_bot(tmp_path, monkeypatch):
    monkeypatch.setattr(vt, "J", tmp_path)                                 # im echten Journal kann ein Bot gerade einen Trade halten
    t = {"gold-cb": [trade("2027-01-05", 2.0)], "gold-zonen": [trade("2027-03-01", 1.0)]}
    s = vt.stand(RG, t, {"gold-cb": "Gold", "gold-zonen": "Zonen"}, {}, pd.Timestamp("2027-03-10"))
    text = vt.bericht(s)
    assert s["bots"]["gold-cb"]["still"] and "**Handelt nicht, bitte das Programm prüfen:** Gold (" in text and "Zonen (" not in text
    (tmp_path / "gold-state.json").write_text(json.dumps({"open_trade": {"dealId": "x", "size": 1}}), encoding="utf-8")
    assert vt.stand(RG, t, {"gold-cb": "Gold"}, {}, pd.Timestamp("2027-03-10"))["bots"]["gold-cb"]["pause_tage"] == 0
    (tmp_path / "gold-state.json").write_text("kaputt", encoding="utf-8")
    assert vt.mit_position() == set()
