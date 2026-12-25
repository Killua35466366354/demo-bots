"""Lohnt es sich, wenn zwei Bots auf demselben Markt nicht gegeneinander handeln? (VORAB_gegeneinander.yaml, 25.12.2026)

Kirons Auftrag vom 25.12.2026, 16:52 UTC: schauen, "ob eventuell Minusse auf irgendeine Art und Weise noch anders in Profite
verwandelt können werden". Regel A lässt einen Trade weg, der gegen die offene Position eines anderen Bots läuft. Regel B
schließt eine Position, sobald der Stop eines anderen Bots fällt, der in die Gegenrichtung stand. Kein Bot, keine Order.

    python3 -m suche.gegeneinander lernen     # 2015 bis 2018 und 2022 bis 2023, daran wurden die Regeln gefunden
    python3 -m suche.gegeneinander probe      # sieht eine Entscheidung in die Zukunft?
    python3 -m suche.gegeneinander urteil     # 01/2024 bis 10/2026, nur einmal und erst nach dem Siegel
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

from suche import kurse

LISTE = pathlib.Path("/mnt/project-files/verbesserung/minus-2026-12-25/trades_14_bots.csv.gz")
SYM = {"GOLD": "XAUUSD", "DE40": "GRXEUR", "UK100": "UKXGBP", "J225": "JPXJPY", "US500": "SPXUSD", "US100": "NSXUSD"}
LERNEN = (("2015-01-01", "2019-01-01"), ("2022-01-01", "2024-01-01"))
URTEIL = (("2024-01-01", "2026-10-31"),)
HALB = pd.Timestamp("2025-06-01")
LAEUFE, SAAT = 4000, 20261225
NIE = np.datetime64("NaT", "ns")
VERZUG = (15, 60)            # Auskunft: Regel B erst nach so vielen Minuten


def gruppe(markt: str) -> str:
    return "Gold" if markt == "GOLD" else "Indizes"


def trades(zeit) -> pd.DataFrame:
    t = pd.read_csv(LISTE, parse_dates=["ein", "aus"])
    drin = np.zeros(len(t), bool)
    for a, b in zeit:
        drin |= ((t.ein >= a) & (t.ein < b)).to_numpy()
    t = t[drin & t.markt.isin(SYM)].copy()
    t["g"] = t.markt.map(gruppe)
    return t.sort_values(["ein", "bot", "markt"], kind="stable").reset_index(drop=True)


def kerzen() -> dict:
    k = {m: kurse.lade(s, "2014-12-01", "2026-11-01") for m, s in SYM.items()}
    return {m: (x.index.to_numpy(), *(x[c].to_numpy(float) for c in ("open", "high", "low"))) for m, x in k.items()}


def stopzeit(t: pd.DataFrame, K: dict) -> np.ndarray:
    """Beginn der Kerze nach der ersten Berührung des Stops. NaT, wenn der Trade nicht durch seinen ersten Stop endete.

    Die Ausstiegszeiten der Listen liegen bei Scalpern und Groß-Box um eine bis zwei Kerzen daneben, darum wird die Kerze gesucht."""
    zeit = np.full(len(t), NIE, "datetime64[ns]")
    for j, y in enumerate(t.itertuples()):
        if y.r > -0.8:
            continue
        T, _, h, l = K[y.markt]
        i, z = T.searchsorted(np.datetime64(y.ein), "right") - 1, T.searchsorted(np.datetime64(y.aus), "right") + 3
        i = max(i, 0)
        stop = y.e - y.d * y.sd
        trifft = np.flatnonzero(l[i:z] <= stop if y.d > 0 else h[i:z] + y.kost * y.sd >= stop)
        if len(trifft) and i + trifft[0] + 1 < len(T):
            zeit[j] = T[i + trifft[0] + 1]
    return zeit


def regel_a(t: pd.DataFrame) -> np.ndarray:
    """True für jeden Trade, der wegfällt: beim Einstieg steht ein anderer Bot dagegen und keiner in derselben Richtung."""
    weg = np.zeros(len(t), bool)
    ein, aus, d, bot = t.ein.to_numpy(), t.aus.to_numpy(), t.d.to_numpy(), t.bot.to_numpy()
    for _, q in t.groupby("g"):
        offen: list[int] = []
        for j in q.index:
            offen = [k for k in offen if aus[k] > ein[j]]
            andere = [k for k in offen if bot[k] != bot[j] and ein[k] < ein[j]]
            if any(d[k] != d[j] for k in andere) and not any(d[k] == d[j] for k in andere):
                weg[j] = True              # der weggelassene Trade zählt danach auch nicht als offen
            else:
                offen.append(j)
    return weg


def regel_b(t: pd.DataFrame, stop: np.ndarray, K: dict, minuten: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Neues R und Zeit des Schlusses für Positionen, die beim Stop eines anderen Bots in der Gegenrichtung standen."""
    neu, wann = t.r.to_numpy(float).copy(), np.full(len(t), NIE, "datetime64[ns]")
    ein, aus, d, bot = t.ein.to_numpy(), t.aus.to_numpy().copy(), t.d.to_numpy(), t.bot.to_numpy()
    e, sd, kost, markt = t.e.to_numpy(), t.sd.to_numpy(), t.kost.to_numpy(), t.markt.to_numpy()
    for _, q in t.groupby("g"):
        ix = q.index.to_numpy()
        for j in sorted((k for k in ix if not np.isnat(stop[k])), key=lambda k: stop[k]):
            z = stop[j]
            if not np.isnat(wann[j]) and wann[j] < z:
                continue                   # der Gegner war selbst schon geschlossen, sein Stop fällt nicht mehr
            for k in ix[(ein[ix] < z) & (aus[ix] > z) & (d[ix] != d[j]) & (bot[ix] != bot[j])]:
                if not np.isnat(wann[k]) or (not np.isnat(stop[k]) and stop[k] <= z):
                    continue
                T, o, _, _ = K[markt[k]]
                i = T.searchsorted(z + np.timedelta64(minuten, "m"))
                if i >= len(T) or T[i] >= aus[k]:
                    continue
                neu[k] = d[k] * (o[i] - e[k]) / sd[k] - kost[k]
                wann[k] = T[i]
    return neu, wann


def zufall(t: pd.DataFrame, betroffen: np.ndarray, wert: np.ndarray, rng) -> np.ndarray:
    """Summen, wenn statt der betroffenen gleich viele zufällige Trades desselben Bots am selben Wochentag gewählt werden.

    Ein Trade ohne Wert (NaN) steht nicht zur Wahl. Reichen die übrigen nicht, wird mit Zurücklegen gezogen."""
    tag = t.ein.dt.dayofweek.to_numpy()
    summe = np.zeros(LAEUFE)
    for _, q in t.groupby(["bot", pd.Series(tag, index=t.index)]):
        ix = q.index.to_numpy()
        n, wahl = int(betroffen[ix].sum()), wert[ix][np.isfinite(wert[ix])]
        if n and len(wahl):
            for lauf in range(LAEUFE):
                summe[lauf] += rng.choice(wahl, n, replace=n > len(wahl)).sum()
    return summe


def p_wochen(t: pd.DataFrame, gewinn: np.ndarray, rng) -> float:
    """Anteil der Ziehungen ganzer Wochen, in denen die Regel nichts bringt (einseitig, um null verschoben)."""
    w = pd.Series(gewinn).groupby(t.ein.dt.to_period("W").to_numpy()).sum().to_numpy()
    mitte = w - w.mean()
    zieh = rng.choice(mitte, (20000, len(w))).sum(axis=1)
    return float((1 + (zieh >= w.sum()).sum()) / 20001)


def bericht(t: pd.DataFrame, gewinn: np.ndarray, betroffen: np.ndarray, rng, vergleich: np.ndarray | None) -> dict:
    s = lambda m: round(float(gewinn[m].sum()), 1)
    j, bot, g = t.ein.dt.year.to_numpy(), t.bot.to_numpy(), t.g.to_numpy()
    d = {"trades": len(t), "betroffen": int(betroffen.sum()), "gewinn_r": s(slice(None)), "vorher_r": round(float(t.r.sum()), 1),
         "p": round(p_wochen(t, gewinn, rng), 4), "je_jahr": {int(x): s(j == x) for x in np.unique(j)},
         "je_gruppe": {x: [int((betroffen & (g == x)).sum()), s(g == x)] for x in np.unique(g)},
         "je_bot": {x: [int((betroffen & (bot == x)).sum()), s(bot == x)] for x in np.unique(bot) if (betroffen & (bot == x)).any()},
         "haelften": [s((t.ein < HALB).to_numpy()), s((t.ein >= HALB).to_numpy())]}
    if vergleich is not None:
        d["p_gleicher_wochentag"] = round(float((1 + (vergleich >= gewinn.sum()).sum()) / (1 + len(vergleich))), 4)
        d["zufall_mittel_r"] = round(float(vergleich.mean()), 1)
    return d


def rechne(zeit) -> tuple[pd.DataFrame, dict, dict]:
    t, K, rng = trades(zeit), kerzen(), np.random.default_rng(SAAT)
    stop = stopzeit(t, K)
    r = t.r.to_numpy(float)
    weg = regel_a(t)
    neu, wann = regel_b(t, stop, K)
    zu = ~np.isnat(wann)
    # Vergleich für B: dieselbe Haltedauer bis zum Schluss, aber bei anderen Trades desselben Bots am selben Wochentag
    dauer = {b: (wann[zu & (t.bot == b).to_numpy()] - t.ein.to_numpy()[zu & (t.bot == b).to_numpy()]) for b in t.bot.unique()}
    frueh = np.full(len(t), np.nan)
    for k, y in enumerate(t.itertuples()):
        if len(dauer[y.bot]):
            T, o, _, _ = K[y.markt]
            i = T.searchsorted(np.datetime64(y.ein) + rng.choice(dauer[y.bot]))
            if i < len(T) and T[i] < np.datetime64(y.aus) and not (not np.isnat(stop[k]) and stop[k] <= T[i]):
                frueh[k] = y.d * (o[i] - y.e) / y.sd - y.kost - y.r
    a = bericht(t, np.where(weg, -r, 0.0), weg, rng, zufall(t, weg, -r, rng))
    b = bericht(t, neu - r, zu, rng, zufall(t, zu, frueh, rng))
    b["mit_verzug_r"] = {m: round(float((regel_b(t, stop, K, m)[0] - r).sum()), 1) for m in VERZUG}
    return t.assign(weg_a=weg, r_b=neu, zu_b=wann), a, b


def probe() -> int:
    """Alles nach einem Tag wird gelöscht oder offen gelassen. Entscheidungen davor müssen gleich bleiben."""
    t, K = trades(LERNEN), kerzen()
    stop = stopzeit(t, K)
    weg, (_, wann) = regel_a(t), regel_b(t, stop, K)
    anders = 0
    for tag in pd.date_range("2016-03-01", "2023-11-01", freq="97D"):
        z = np.datetime64(tag)
        k = t[t.ein < tag].copy()
        s = np.where(stop[:len(k)] <= z, stop[:len(k)], NIE)
        k.loc[k.aus > tag, "aus"] = pd.Timestamp("2100-01-01")
        w2, (_, wa2) = regel_a(k), regel_b(k, s, K)
        alt = np.where(wann[:len(k)] <= z, wann[:len(k)], NIE)
        anders += int((w2 != weg[:len(k)]).sum()) + int(((wa2 != alt) & ~(np.isnat(wa2) & np.isnat(alt))).sum())
    print("Entscheidungen, die sich durch spätere Trades ändern:", anders)
    return anders


def main(was: str) -> None:
    if was == "probe":
        probe()
        return
    t, a, b = rechne(LERNEN if was == "lernen" else URTEIL)
    if was == "urteil":
        a["bestanden"] = None                  # Regel A ist nur Auskunft, sie war schon in den Lernjahren zu schwach
        b["bestanden"] = bool(b["betroffen"] >= 60 and b["p"] <= 0.05 and min(b["haelften"]) > 0 and b["je_jahr"][2026] > 0
                              and b["p_gleicher_wochentag"] <= 0.05 and b["mit_verzug_r"][15] > 0)
        t.to_csv(LISTE.with_name("urteil_trades.csv.gz"), index=False)
        LISTE.with_name("urteil.json").write_text(json.dumps({"a": a, "b": b}, ensure_ascii=False, indent=1))
    print(json.dumps({"a": a, "b": b}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "lernen")
