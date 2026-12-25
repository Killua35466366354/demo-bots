"""Welche Art auszusuchen hätte im Jahr danach gehalten? Rechnung nach strategie-ki/aussuchen/VORHER.md.

    python -m werkstatt.studie <Trades.npz> [--zufall 2000] [--json Ziel.json] [--ohne-modell]
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from suche.beweiskraft import holm
from werkstatt import auswahl as aw
from werkstatt import baukasten as bk

JAHRE = (2018, 2019, 2022, 2023, 2024, 2025, 2026)
URTEIL = (2022, 2023, 2024, 2025, 2026)
WOCHE_EURO = 20.0                                       # übliche Woche in den Lernjahren bei 1.000 €


def lade(pfad: str) -> aw.Tafel:
    z = np.load(pfad)
    fassungen = [f for m in z["maerkte"] for f in bk.alle_fassungen((str(m),))]
    return aw.Tafel({k: z[k] for k in ("nr", "ein", "aus", "d", "r", "kosten")}, fassungen)


def reihe(teile: dict[int, np.ndarray], jahre=URTEIL) -> np.ndarray:
    """Hängt die Wochen der Jahre aneinander, Trades aus dem Dezember laufen in den Januar des nächsten Kontos hinein."""
    start = {j: aw.montag(j) // 7 for j in jahre}
    x = np.zeros((*np.shape(teile[jahre[0]])[:-1], start[jahre[-1]] + aw.WOCHEN - start[jahre[0]]))
    for j in jahre:
        a = start[j] - start[jahre[0]]
        x[..., a:a + aw.WOCHEN] += teile[j]
    letzte = (np.datetime64("2026-10-30") - np.datetime64("1970-01-01")).astype(int) // 7 if jahre[-1] == 2026 else None
    return x[..., :letzte - start[jahre[0]] + 1] if letzte else x


def guete(x: np.ndarray) -> np.ndarray:
    return x.mean(-1) / np.maximum(x.std(-1), 1e-12) * np.sqrt(52)


def zufallswahl(tafel: aw.Tafel, m, zahl: int, rng: np.random.Generator) -> np.ndarray:
    w = np.flatnonzero(m["waehlbar"].to_numpy())
    raus = np.empty((zahl, aw.ZAHL), np.int64)
    for i in range(zahl):
        raus[i] = aw.waehle(tafel, rng.permutation(w)[:400])
    return raus


def konten(tafel: aw.Tafel, m, wahl: np.ndarray, jahr: int) -> np.ndarray:
    return np.stack([aw.konto(tafel, m, list(z), jahr)["wochen"] for z in wahl])


def rechne(tafel: aw.Tafel, zufall: int = 2000, modell: bool = True, saat: int = 11) -> dict:
    rng = np.random.default_rng(saat)
    arten = aw.ARTEN + (("gelernt",) if modell else ())
    wochen, zuf, wahl, rest, gewichte, waehlbar = {a: {} for a in arten}, {}, {a: {} for a in arten}, {a: [] for a in arten}, {}, {}
    ms = {j: aw.merkmale(tafel, j) for j in JAHRE}
    for j in JAHRE:
        m = ms[j]
        waehlbar[j] = int(m["waehlbar"].sum())
        for a in arten:
            if a == "gelernt":
                noten, lehre = aw.gelernt(tafel, j, m)
                gewichte[j] = lehre
            else:
                noten = aw.note(m, a)
            w = aw.nach_note(tafel, noten)
            k = aw.konto(tafel, m, w, j)
            wochen[a][j], wahl[a][j] = k["wochen"], w
            rest[a].append((j, float(m["mittel"].to_numpy()[w].mean()), k["r"] / max(k["n"], 1), k["n"],
                            float(k["frueher"].mean() * 52), float(k["wochen"].sum())))
        zuf[j] = konten(tafel, m, zufallswahl(tafel, m, zufall, rng), j)
    z = reihe(zuf)
    zg = guete(z)
    raus = {"waehlbar": waehlbar, "zufall": {"guete": [round(float(x), 2) for x in np.percentile(zg, [5, 50, 95])],
            "euro_je_jahr": {j: round(float(np.median(zuf[j].sum(1)) * WOCHE_EURO), 0) for j in JAHRE}}, "arten": {}}
    ps = {}
    for a in arten:
        x = reihe(wochen[a])
        g = float(guete(x))
        ps[a] = float((1 + (zg >= g).sum()) / (1 + len(zg)))
        jahre = {j: round(float(wochen[a][j].sum() * WOCHE_EURO), 0) for j in JAHRE}
        tief = float((np.maximum.accumulate(np.r_[0, x.cumsum()]) - np.r_[0, x.cumsum()]).max() * WOCHE_EURO)
        behalten = {2022: wochen[a][2022]}
        for j in URTEIL[1:]:
            behalten[j] = aw.konto(tafel, ms[2022], wahl[a][2022], j)["wochen"]
        u = [r for r in rest[a] if r[0] in URTEIL]
        n = sum(r[3] for r in u)
        raus["arten"][a] = {
            "guete": round(g, 2), "p": ps[a], "euro_je_jahr": jahre, "summe": round(float(x.sum() * WOCHE_EURO), 0),
            "rueckgang": round(tief, 0), "trades": n,
            "r_vorher": round(float(np.mean([r[1] for r in u])), 4), "r_danach": round(sum(r[2] * r[3] for r in u) / max(n, 1), 4),
            "euro_vorher": round(float(np.mean([r[4] for r in u])) * WOCHE_EURO, 0),
            "behalten_guete": round(float(guete(reihe(behalten))), 2), "behalten_summe": round(float(reihe(behalten).sum() * WOCHE_EURO), 0)}
    h = holm(ps)
    for a in arten:
        d = raus["arten"][a]
        d["holm"] = round(h[a]["p_holm"], 4)
        d["jahre_plus"] = sum(d["euro_je_jahr"][j] > 0 for j in URTEIL)
    raus["gewichte"] = gewichte
    raus["wahl"] = {a: {j: [tafel.fassungen[i].id for i in w] for j, w in d.items()} for a, d in wahl.items()}
    return raus


def zeige(e: dict) -> None:
    print("wählbar", e["waehlbar"])
    print("Zufall Güte 5/50/95:", e["zufall"]["guete"], "€ je Jahr:", e["zufall"]["euro_je_jahr"])
    for a, d in e["arten"].items():
        print(f"{a:13s} Güte {d['guete']:5.2f} p {d['p']:.4f} Holm {d['holm']} | Summe {d['summe']:6.0f} € Rückgang {d['rueckgang']:5.0f} | "
              f"{list(d['euro_je_jahr'].values())} | R {d['r_vorher']:.3f} -> {d['r_danach']:.3f} ({d['trades']}) | € {d['euro_vorher']:.0f} vorher"
              f" | behalten {d['behalten_guete']:.2f} {d['behalten_summe']:.0f} €")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("trades")
    p.add_argument("--zufall", type=int, default=2000)
    p.add_argument("--json")
    p.add_argument("--ohne-modell", action="store_true")
    a = p.parse_args()
    e = rechne(lade(a.trades), a.zufall, not a.ohne_modell)
    zeige(e)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(e, f, ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
