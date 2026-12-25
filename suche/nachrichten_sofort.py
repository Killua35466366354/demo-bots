"""Zweite Runde zu den Nachrichten-Ereignissen vom 25.12.2026: die schnelle Fassung. Ein Beitrag von Präsident Trump weckt
den Bot, der Kurs selbst zeigt in den ersten 15 Minuten Markt und Richtung, dann steigt der Bot ein.

Regeln: suche/VORAB_nachrichten_sofort.yaml, versiegelt im Protokoll, bevor ein Gewinn gerechnet wurde.

Aufruf:
    python -m suche.nachrichten_sofort --festlegen         schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.nachrichten_sofort zaehlen <Ordner>    zählt nur die Auslöser, kein Ergebnis
    python -m suche.nachrichten_sofort rechnen <Ordner>    die Rechnung (nur mit passenden Prüfsummen)
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import kurse
from suche.beweiskraft import holm
from suche.nachrichten_ereignisse import fuehre, gerundet, kennzahlen, p_zeichen, sha_datei
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_nachrichten_sofort.yaml"
KEY = "VORAB_nachrichten_sofort sha256 "
MIN5 = np.timedelta64(5, "m")
TAG = np.timedelta64(1, "D")


class Markt:
    """5-Minuten-Kerzen als Felder, dazu die Tagesspanne (ATR 14) aus ganzen UTC-Tagen, bekannt ab dem Folgetag."""

    def __init__(self, d: pd.DataFrame):
        d = d.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
        self.zeit = d.index.to_numpy("datetime64[ns]")
        self.f = {k: d[k].to_numpy(float) for k in ("open", "high", "low", "close")}
        self.reihe = pd.Series(self.f["close"], index=d.index)
        t = d.groupby(d.index.normalize()).agg(high=("high", "max"), low=("low", "min"), close=("close", "last"), n=("close", "size"))
        t = t[t["n"] >= 60]
        vor = t["close"].shift()
        spanne = pd.concat([t["high"] - t["low"], (t["high"] - vor).abs(), (t["low"] - vor).abs()], axis=1).max(axis=1)
        self.atr = (spanne.rolling(14).mean() / t["close"]).dropna()

    def stand(self, zeit: np.datetime64) -> int:
        """Letzte Kerze, die zu `zeit` fertig war."""
        return int(np.searchsorted(self.zeit, zeit - MIN5, side="right")) - 1

    def atr_vor(self, zeit: np.datetime64) -> float:
        i = int(self.atr.index.searchsorted(pd.Timestamp(zeit).normalize(), side="left")) - 1
        return float(self.atr.iloc[i]) if i >= 0 else float("nan")

    def ruck(self, zeit: np.datetime64, minuten: int) -> float | None:
        """Bewegung von der letzten fertigen Kerze vor `zeit` bis `minuten` später. Nichts, wenn der Markt dort Pause hatte."""
        a, b = self.stand(zeit), self.stand(zeit + np.timedelta64(minuten, "m") + MIN5)
        if a < 0 or b <= a or zeit - self.zeit[a] > 3 * MIN5 or b - a < minuten // 5 - 1:
            return None
        return float(self.f["close"][b] / self.f["close"][a] - 1)

    def ueblich(self, zeit: np.datetime64, minuten: int, tage: int) -> float | None:
        """Übliche Bewegung zur selben Uhrzeit an den Tagen davor (Streuung, mindestens zehn Werte)."""
        x = [self.ruck(zeit - k * TAG, minuten) for k in range(1, tage + 1)]
        x = [v for v in x if v is not None]
        return float(np.std(x)) if len(x) >= 10 else None


def ausloeser(maerkte: dict[str, Markt], zeit: np.datetime64, regel: dict) -> tuple[str, int] | None:
    """Der Markt mit dem stärksten Ruck in den ersten Minuten, wenn er groß genug ist. Sieht nur Kerzen bis zum Einstieg."""
    a, bester = regel["ausloeser"], None
    for name, m in maerkte.items():
        davor = zeit - np.timedelta64(a["ruhe_minuten"], "m") - MIN5
        r, vorher = m.ruck(zeit, a["minuten"]), m.ruck(davor, a["ruhe_minuten"])
        if r is None or vorher is None:
            continue
        s, sv = m.ueblich(zeit, a["minuten"], a["tage"]), m.ueblich(davor, a["ruhe_minuten"], a["tage"])
        if not s or not sv or abs(r) < a["spannen"] * s or abs(vorher) >= a["ruhe_spannen"] * sv:
            continue
        if bester is None or abs(r) / s > bester[2]:
            bester = (name, int(np.sign(r)), abs(r) / s)
    return None if bester is None else bester[:2]


def trade(m: Markt, name: str, zeit: np.datetime64, richtung: int, t: dict, regel: dict) -> dict | None:
    """Einstieg zur Eröffnung der ersten Kerze ab `zeit`. Ausstieg am Stop, am selben Tag 20:45 UTC oder nach festen Stunden."""
    i = int(np.searchsorted(m.zeit, zeit, side="left"))
    if i >= len(m.zeit) or m.zeit[i] - zeit > 12 * MIN5:
        return None
    if t["ausstieg"] == "tag":
        bis = zeit.astype("datetime64[D]").astype("datetime64[ns]") + np.timedelta64(20 * 60 + 45, "m")
        ende = m.stand(bis)
    else:
        ende = int(np.searchsorted(m.zeit, zeit + np.timedelta64(t["ausstieg"], "h"), side="left"))   # Wochenende: nächste Kerze danach
    atr = m.atr_vor(zeit)
    if ende <= i or ende >= len(m.zeit) or not atr > 0:
        return None
    r_anteil = t["stop_atr"] * atr
    aus, j = fuehre(m.f, i, ende, richtung, m.f["open"][i], r_anteil)
    anteil = richtung * (aus / m.f["open"][i] - 1)
    naechte = int((m.zeit[j].astype("datetime64[D]") - m.zeit[i].astype("datetime64[D]")) / TAG)
    k = (regel["kosten"]["mal"] * regel["kosten"]["spread_prozent"][name] + regel["kosten"]["nacht_prozent"] * naechte) / 100
    return dict(reihe=name, richtung=richtung, ein=m.zeit[i], aus=m.zeit[j], brutto_r=anteil / r_anteil, kosten_r=k / r_anteil,
                r=(anteil - k) / r_anteil, prozent=100 * anteil)


def nach_ruck(maerkte: dict, zeiten: list, t: dict, regel: dict, zuletzt_frei: bool = True) -> list[dict]:
    """Trades nach dem Ruck, eine Position zur Zeit über alle Märkte."""
    aus, frei = [], np.datetime64("1970-01-01", "ns")
    for zeit in sorted(zeiten):
        if zeit not in regel["_gemerkt"]:
            regel["_gemerkt"][zeit] = ausloeser(maerkte, zeit, regel)
        a = regel["_gemerkt"][zeit]
        einstieg = zeit + np.timedelta64(regel["ausloeser"]["minuten"], "m") + 2 * MIN5
        if a is None or zuletzt_frei and einstieg <= frei:
            continue
        x = trade(maerkte[a[0]], a[0], einstieg, -a[1] if t["gegen"] else a[1], t, regel)
        if x:
            aus.append(x)
            frei = x["aus"]
    return aus


def nach_leser(maerkte: dict, posts: pd.DataFrame, t: dict, regel: dict) -> list[dict]:
    """Richtung aus dem Text, Einstieg fünf Minuten nach dem Beitrag."""
    aus, frei = [], {}
    p = posts[(posts["staerke"] >= 2) & posts["sicher"].isin(["hoch", "mittel"]) & posts["markt"].isin(regel["zuordnung"])]
    for e in p.sort_values("zeit").to_dict("records"):
        name, dreh = regel["zuordnung"][e["markt"]]
        zeit = e["zeit"].to_datetime64().astype("datetime64[ns]") + np.timedelta64(t["minuten"], "m")
        if name in frei and zeit <= frei[name]:
            continue
        x = trade(maerkte[name], name, zeit, int(np.sign(e["richtung"])) * dreh, t, regel)
        if x:
            aus.append(x)
            frei[name] = x["aus"]
    return aus


def lade_posts(ordner: pathlib.Path) -> pd.DataFrame:
    p = pd.read_csv(ordner / "kennzeichen_posts.csv")
    p["zeit"] = pd.to_datetime(p["zeit"], format="ISO8601", utc=True).dt.tz_localize(None)
    return p


def weckzeiten(posts: pd.DataFrame, regel: dict) -> list[np.datetime64]:
    """Beiträge ab Stärke 2, ein neuer Weckruf frühestens nach einer Stunde."""
    z, aus = sorted(posts.loc[posts["staerke"] >= 2, "zeit"].unique()), []
    for t in z:
        if not aus or t - aus[-1] >= np.timedelta64(regel["ausloeser"]["abstand_minuten"], "m"):
            aus.append(np.datetime64(t, "ns"))
    f = regel["fenster"]
    return [t for t in aus if np.datetime64(f["von"]) <= t < np.datetime64(f["bis"])]


def lade_regel(ordner: pathlib.Path | None, versiegelt: bool) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    regel = yaml.safe_load(text)
    if versiegelt and last_value(journal_lines(), KEY) != sha256_text(text):
        sys.exit("Die Regeldatei passt nicht zum Protokoll. Erst --festlegen und committen.")
    if ordner is not None:
        for name, soll in regel["dateien"].items():
            pfad = ordner / name if name.startswith("kennzeichen") else kurse.ORDNER / name
            if sha_datei(pfad) != soll:
                sys.exit(f"{name} passt nicht zur Regeldatei.")
    regel["_gemerkt"] = {}
    return regel


def vergleichszeiten(wecker: list, alle_posts: np.ndarray, regel: dict) -> list:
    """Dieselbe Uhrzeit an den Tagen davor und danach, wenn zwei Stunden davor bis eine danach kein großer Beitrag kam."""
    aus = set()
    for t in wecker:
        for k in range(1, regel["zufall"]["tage"] + 1):
            for z in (t - k * TAG, t + k * TAG):
                i = int(np.searchsorted(alle_posts, z - np.timedelta64(2, "h")))
                if i >= len(alle_posts) or alle_posts[i] > z + np.timedelta64(1, "h"):
                    aus.add(z)
    return sorted(aus)


def main(argv: list[str]) -> None:
    if argv == ["--festlegen"]:
        journal_add(f"{KEY}{sha256_text(VORAB.read_text(encoding='utf-8'))}")
        return
    if len(argv) != 2 or argv[0] not in ("zaehlen", "rechnen"):
        sys.exit(__doc__)
    ordner = pathlib.Path(argv[1])
    regel = lade_regel(ordner if argv[0] == "rechnen" else None, argv[0] == "rechnen")
    maerkte = {n: Markt(kurse.lade(n, "2024-08-01")) for n in regel["maerkte"]}
    posts = lade_posts(ordner)
    wecker = weckzeiten(posts, regel)
    if argv[0] == "zaehlen":
        a = [ausloeser(maerkte, t, regel) for t in wecker]
        print(len(wecker), "Weckrufe,", sum(x is not None for x in a), "mit Ruck", pd.Series([x[0] for x in a if x]).value_counts().to_dict())
        p = posts[(posts["staerke"] >= 2) & posts["sicher"].isin(["hoch", "mittel"]) & posts["markt"].isin(regel["zuordnung"])]
        print("Richtung aus dem Text:", len(p[p["zeit"] < regel["fenster"]["bis"]]), "Zeilen")
        return
    grosse = np.sort(posts.loc[posts["staerke"] >= 2, "zeit"].to_numpy("datetime64[ns]"))
    ohne = vergleichszeiten(wecker, grosse, regel)
    rng = np.random.default_rng(regel["zufall"]["saat"])
    aus, ps, listen = {}, {}, []
    for name, t in regel["tests"].items():
        x = nach_leser(maerkte, posts[posts["zeit"] < regel["fenster"]["bis"]], t, regel) if t["quelle"] == "text" else nach_ruck(maerkte, wecker, t, regel)
        k = kennzahlen(x, regel["euro_je_r"])
        listen += [e | dict(test=name) for e in x]
        if k["n"] >= 5:
            k["p_zeichen"] = p_zeichen(x, "W", regel["zufall"]["laeufe"], regel["zufall"]["saat"])
            if t["quelle"] == "ruck":  # derselbe Ruck zur selben Uhrzeit ohne Beitrag
                v = np.array([e["r"] for e in nach_ruck(maerkte, ohne, t, regel, False)])
                mittel = np.mean([e["r"] for e in x])
                zuege = rng.choice(v, size=(regel["zufall"]["laeufe"], k["n"])).mean(axis=1)
                k |= dict(vergleich_n=len(v), vergleich_euro_je=regel["euro_je_r"] * v.mean(),
                          p_vergleich=float((1 + (zuege >= mittel).sum()) / (len(zuege) + 1)))
            ps[name] = max(k["p_zeichen"], k.get("p_vergleich", 0))
        aus[name] = k
    b = regel["bestanden"]
    urteil = holm(ps, b["alpha"], anzahl=regel["zufall"]["holm_anzahl"])
    for n, k in aus.items():
        k["p_holm"] = urteil[n]["p_holm"] if n in urteil else None
        k["bestanden"] = bool(n in urteil and k["n"] >= b["trades"] and k["pf"] >= b["pf"] and k["pf_15"] >= b["pf_15"]
                              and min(k["pf_h1"], k["pf_h2"], k["pf_2026"] or 0) > 1 and urteil[n]["bestanden"])
    aus = gerundet(aus)
    pd.DataFrame(listen).to_csv(ordner / "ergebnis_sofort_trades.csv", index=False)
    (ordner / "ergebnis_sofort.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1))
    print(json.dumps(aus, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
