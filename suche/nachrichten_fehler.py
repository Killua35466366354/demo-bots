"""Fehler-Suche in den Nachrichten-Trades (Kirons Auftrag vom 25.12.2026, 15:41 UTC): Was ging bei den schlechten Vorhersagen
zu einzelnen Nachrichten schief, und ließ sich das vorher erkennen?

Regeln: suche/VORAB_nachrichten_fehler.yaml, versiegelt, bevor die Trades ab dem 01.07.2025 nach diesen Merkmalen geteilt wurden.
Die Trades selbst stammen aus suche/nachrichten_ereignisse.py (T01 und T07) und liegen mit Kursen im Projektordner.

Aufruf:
    python -m suche.nachrichten_fehler --festlegen          schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.nachrichten_fehler rechnen <Ordner>     die Rechnung (nur mit passenden Prüfsummen)
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche.beweiskraft import holm
from suche.nachrichten_ereignisse import VORAB as VORAB_TRADES
from suche.nachrichten_ereignisse import Kurse, gerundet, nacheinander, pf, reihe_von, tagestrade
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_nachrichten_fehler.yaml"
KEY = "VORAB_nachrichten_fehler sha256 "
TESTS = {"T01_alle_grossen": "Schlagzeile", "T07_trump_beitrag": "Trump"}
STUNDE = np.timedelta64(60, "m")


def fehler_art(brutto_r: float, weg_vor: float) -> str:
    """Die erste passende Art gilt. Wege in üblichen Tagesspannen, der Stop liegt zwei Spannen weg."""
    if brutto_r >= 0:
        return "nur Kosten"
    if weg_vor >= 0.5:
        return "zu spät"
    if weg_vor <= -0.5:
        return "anders verstanden"
    return "keine Wirkung" if abs(2 * brutto_r) < 0.5 else "drehte danach"


def weglassen(t: pd.DataFrame) -> pd.DataFrame:
    """Die vier Weglass-Regeln. Alles davon ist beim Einstieg schon bekannt."""
    return pd.DataFrame(dict(zoll_leerverkauf=(t["klasse"] == "C") & (t["richtung"] < 0), schon_gelaufen=t["weg_vor_atr"] >= 3,
                             einzelne_firma=t["art"] == "firma", gegen_trend=t["trend_s"] < 0))


# ---------------------------------------------------------------- Trades und Merkmale

def trades_laden(ordner: pathlib.Path, kurse: Kurse, regel_trades: dict) -> pd.DataFrame:
    """Beide Listen ab 2023, dazu die Nachrichten vom Dezember 2026. Derselbe Trade in beiden Listen zählt einmal, als Schlagzeile."""
    t = pd.read_csv(ordner / "ergebnis_trades.csv", parse_dates=["ein", "aus"])
    neu = []
    for e in pd.read_csv(ordner / "dezember.csv").to_dict("records"):
        reihe, dreh = reihe_von(e["markt"])
        x = tagestrade(kurse, reihe, pd.Timestamp(e["tag"]), e["richtung"] * dreh, 2, "markt", regel_trades)
        if x:
            neu.append(x | dict(klasse=e["klasse"], staerke=e["staerke"], news=e["news"], art="markt", test="T01_alle_grossen"))
    t = pd.concat([t[t["test"].isin(TESTS) & (t["ein"] >= "2023-01-01")], pd.DataFrame(nacheinander(neu))], ignore_index=True)
    t["quelle"], t["tag"] = t["test"].map(TESTS), pd.to_datetime(t["ein"]).dt.normalize()
    t = t.sort_values(["quelle", "ein"], kind="stable").drop_duplicates(["reihe", "richtung", "tag"])
    return t.sort_values(["ein", "reihe"], kind="stable").reset_index(drop=True)


def weg_vor_beitrag(kurse: Kurse, x, wann: np.datetime64, atr: float) -> float:
    """Vom letzten Stundenschluss vor dem Beitrag bis zum Einstieg, in üblichen Tagesspannen."""
    s = kurse.feld("stunde", x.reihe)
    i = int(np.searchsorted(s["zeit"], np.datetime64(x.ein, "ns")))
    vor = max(int(np.searchsorted(s["zeit"] + STUNDE, wann, side="right")) - 1, 0)
    return x.richtung * (s["open"][i] / s["close"][vor] - 1) / atr


def merkmale(t: pd.DataFrame, kurse: Kurse, ordner: pathlib.Path) -> pd.DataFrame:
    beitrag = {}
    for e in pd.read_csv(ordner / "kennzeichen_posts.csv").to_dict("records"):
        if paar := reihe_von(e["markt"]):
            beitrag.setdefault((e["news"], paar[0]), pd.Timestamp(e["zeit"]).tz_convert("UTC").tz_localize(None).to_datetime64())
    aus = []
    for x in t.itertuples():
        d = kurse.feld("tag", x.reihe)
        i = int(np.searchsorted(d["zeit"], x.tag.to_datetime64()))
        spanne, vorher = d["atr"][i - 1], d["close"][max(0, i - 51):i - 1]
        weg = x.weg_vor_atr if x.quelle == "Schlagzeile" else weg_vor_beitrag(kurse, x, beitrag[(x.news, x.reihe)], spanne)
        danach = x.richtung * (d["close"][i:i + 10] / d["open"][i] - 1) / spanne
        aus.append(dict(weg_vor_atr=weg, trend_s=x.richtung * (vorher[-1] / vorher.mean() - 1) / spanne, art_fehler=fehler_art(x.brutto_r, weg),
                        ausgestoppt=x.brutto_r <= -0.999, spaeter_richtig=bool(danach.max() >= 1)))
    return t.drop(columns="weg_vor_atr").join(pd.DataFrame(aus))


# ---------------------------------------------------------------- Urteil

def p_schlechter(r: np.ndarray, weg: np.ndarray, woche: np.ndarray, laeufe: int, saat: int) -> float:
    """Wochen mit Zurücklegen gezogen: wie oft sind die weggelassenen Trades im Schnitt nicht schlechter als der Rest?"""
    _, w = np.unique(woche, return_inverse=True)
    n = w.max() + 1
    teile = np.stack([np.bincount(w, weights=g, minlength=n) for g in (r * weg, weg.astype(float), r * ~weg, (~weg).astype(float))])
    zug = np.random.default_rng(saat).multinomial(n, np.full(n, 1 / n), size=laeufe) @ teile.T
    gut = (zug[:, 1] > 0) & (zug[:, 3] > 0)
    unterschied = zug[gut, 0] / zug[gut, 1] - zug[gut, 2] / zug[gut, 3]
    return float((1 + (unterschied >= 0).sum()) / (1 + gut.sum()))


def rechnen(ordner: pathlib.Path) -> tuple[pd.DataFrame, dict]:
    regel, regel_trades = yaml.safe_load(VORAB.read_text(encoding="utf-8")), yaml.safe_load(VORAB_TRADES.read_text(encoding="utf-8"))
    kurse = Kurse(ordner)
    t = merkmale(trades_laden(ordner, kurse, regel_trades), kurse, ordner)
    regeln, u = weglassen(t), regel["urteil"]
    spaet = (t["ein"] >= pd.Timestamp(u["pruefung_ab"])).to_numpy()
    r, woche = t["r"].to_numpy(), t["ein"].dt.to_period("W").astype(str).to_numpy()
    aus: dict = {"regeln": {}}
    for name in regeln:
        w = regeln[name].to_numpy()
        teil = {f: dict(weg=int((w & m).sum()), weg_je=10 * r[w & m].mean(), rest=int((~w & m).sum()), rest_je=10 * r[~w & m].mean())
                for f, m in (("suche", ~spaet), ("pruefung", spaet))}
        aus["regeln"][name] = teil | dict(p=p_schlechter(r[spaet], w[spaet], woche[spaet], u["laeufe"], u["saat"]))
    for name, h in holm({n: e["p"] for n, e in aus["regeln"].items()}, alpha=u["p"]).items():
        aus["regeln"][name] |= dict(p_holm=h["p_holm"], hilft=h["bestanden"] and aus["regeln"][name]["pruefung"]["weg"] >= u["weg_mindestens"])
    for f, m in (("suche", ~spaet), ("pruefung", spaet)):
        rest = t[m & ~regeln.any(axis=1).to_numpy()].sort_values("ein")
        x, halb = rest["r"].to_numpy(), len(rest) // 2
        aus[f] = dict(alle=int(m.sum()), alle_euro=10 * r[m].sum(), alle_pf=pf(r[m]), rest=len(x), rest_euro=10 * x.sum(), rest_pf=pf(x), haelften=[pf(x[:halb]), pf(x[halb:])],
                      pf_15=pf((rest["brutto_r"] - 1.5 * rest["kosten_r"]).to_numpy()), pf_2026=pf(x[(rest["ein"] >= "2026-01-01").to_numpy()]))
    e, b = aus["pruefung"], u["rest_bestanden"]
    aus["rest_bestanden"] = bool(e["rest"] >= b["trades"] and e["rest_pf"] >= b["gewinnfaktor"] and e["pf_15"] >= b["mit_eineinhalb_kosten"]
                                 and min(*e["haelften"], e["pf_2026"]) > b["haelften_und_2026"])
    return t.join(regeln.add_prefix("weg_")), aus


def main(argv: list[str]) -> int:
    stand = sha256_text(VORAB.read_text(encoding="utf-8"))
    if argv == ["--festlegen"]:
        journal_add(KEY + stand)
        return 0
    if len(argv) != 2 or argv[0] != "rechnen":
        print(__doc__)
        return 2
    ordner = pathlib.Path(argv[1])
    if last_value(journal_lines(), KEY) != stand:
        raise SystemExit("Die Regeldatei passt nicht zum Protokoll.")
    for name, summe in yaml.safe_load(VORAB.read_text(encoding="utf-8"))["dateien"].items():
        if sha256_text((ordner / name).read_text(encoding="utf-8")) != summe:
            raise SystemExit(f"{name} ist nicht die festgelegte Fassung.")
    t, ergebnis = rechnen(ordner)
    t.to_csv(ordner / "fehler_trades.csv", index=False)
    print(json.dumps(gerundet(ergebnis), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
