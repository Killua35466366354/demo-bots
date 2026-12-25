"""Nachschau zu "Nachrichten anders lesen" (suche/VORAB_nachrichten_anders.yaml), NACH dem Ergebnis geschrieben. Sie ändert kein
Urteil. Sie versucht, die Coin-Regeln kaputt zu rechnen: einzelne Wochen, der Coin-Markt selbst, nur Coins, die Capital.com
führt, andere Stunden und Tage.

Aufruf: python -m suche.nachrichten_anders_nachschau <Ordner>
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

from suche import nachrichten_anders as na


def kurz(r, gruppen) -> dict:
    r = np.asarray(r, float)
    return {"trades": len(r), "pf": round(na.pf(r), 2), "mittel_r": round(float(r.mean()), 3), "summe_r": round(float(r.sum()), 1),
            "p": round(na.t_gruppen(r, np.asarray(gruppen)), 4)} if len(r) > 1 else {"trades": len(r)}


def main(argv: list[str]) -> int:
    ordner = pathlib.Path(argv[0])
    regel, _ = na.lade_regel()
    lauf = na.Lauf(ordner, regel)
    lauf.lade_coins()
    c = regel["coins"]
    capital = set(json.loads((ordner / "capital_spreads.json").read_text()))
    # Der Coin-Markt: Median der Stundenerträge aller Kontrakte, als Kette
    zeit = np.arange(int(na.URTEIL.timestamp()) - 90 * 86400, int(pd.Timestamp("2026-12-01").timestamp()), 86400)
    tafel = {}
    for n, r in lauf.co.reihe.items():
        i = np.searchsorted(r["t"], zeit)
        ok = (i < len(r["t"])) & (i > 0)
        v = np.full(len(zeit), np.nan)
        v[ok] = r["o"][i[ok]]
        ok2 = ok.copy()
        ok2[ok] = np.abs(r["t"][i[ok]] - zeit[ok]) < 7200
        v[~ok2] = np.nan
        tafel[n] = v
    q = pd.DataFrame(tafel, index=zeit).pct_change(fill_method=None)
    markt = (1 + q.median(axis=1).fillna(0)).cumprod()
    btc = pd.Series(tafel["BTCUSDT"], index=zeit)

    def zug(reihe, a, b):
        return float(np.interp(b, reihe.index, reihe) / np.interp(a, reihe.index, reihe) - 1)

    erg = {}
    for name in ("coin_aufnahme", "coin_rauswurf", "coin_warnschild"):
        t, _ = lauf.fassung(name)
        t = t[t.ein >= na.URTEIL].reset_index(drop=True)
        stop, tage = (c["aufnahme"] if name == "coin_aufnahme" else c["meldung"])["stop"], 7
        basis = t.was.map(lambda x: na.basis_von(x) if x.endswith("USDT") else x)
        t["capital"] = basis.isin(capital)
        t["markt"] = [zug(markt, s, s + tage * 86400) for s in t.sek]
        t["btc"] = [zug(btc, s, s + tage * 86400) for s in t.sek]
        e = {"alle": kurz(t.r, t.gruppe), "nur Coins, die Capital.com heute führt": kurz(t.r[t.capital], t.gruppe[t.capital]),
             "gegen den Coin-Markt (Median aller Coins)": kurz(t.r + t.markt / stop, t.gruppe), "gegen Bitcoin": kurz(t.r + t.btc / stop, t.gruppe),
             "Coin-Markt in denselben 7 Tagen, Mittel Prozent": round(float(t.markt.mean()) * 100, 2)}
        g = t.groupby("gruppe").r.sum().sort_values(ascending=False)
        e["Gruppen"] = int(len(g))
        e["beste drei Gruppen"] = {str(k): round(float(v), 1) for k, v in g.head(3).items()}
        e["ohne die besten drei Gruppen"] = kurz(t.r[~t.gruppe.isin(g.index[:3])], t.gruppe[~t.gruppe.isin(g.index[:3])])
        e["Markt fiel"] = kurz(t.r[t.markt < 0], t.gruppe[t.markt < 0])
        e["Markt stieg"] = kurz(t.r[t.markt >= 0], t.gruppe[t.markt >= 0])
        e["Quartale"] = {str(k): [int(len(x)), round(float(x.sum()), 1)] for k, x in t.groupby(t.ein.dt.to_period("Q")).r}
        if name == "coin_aufnahme":
            ev = lauf.ev["coin_aufnahme"]
            art = dict(zip(ev.kontrakt + "|" + (ev.zeit + 86400).astype(str), ev.art))
            t["art"] = [art[f"{w}|{s}"] for w, s in zip(t.was, t.sek)]
            alter = [(s - 86400 - lauf.co.reihe[w]["t"][0]) / 86400 for w, s in zip(t.was, t.sek)]
            t["alter"] = alter
            for a, x in t.groupby("art"):
                e[f"Börse {a}"] = kurz(x.r, x.gruppe)
                e[f"Börse {a}, bei Capital.com"] = kurz(x.r[x.capital], x.gruppe[x.capital])
            for von, bis in ((0, 30), (30, 180), (180, 9999)):
                x = t[(t.alter >= von) & (t.alter < bis)]
                e[f"Kontrakt {von} bis {bis} Tage alt"] = kurz(x.r, x.gruppe)
            anders = {}
            for std in (1, 6, 12, 24, 48, 72, 168):
                for n in (1, 3, 7, 14, 30):
                    w = [na.coin_trade(*(lauf.co.reihe[k][f] for f in "tohlc"), s - 86400 + std * 3600, s - 86400 + std * 3600 + n * 86400, -1, stop, sp)
                         for k, s, sp in zip(t.was, t.sek, t.spread)]
                    anders[f"{std} Std. danach, {n} Tage"] = [round(na.pf([x[0] for x in w if x]), 2), round(float(np.mean([x[0] for x in w if x])), 3)]
            e["andere Zeiten (PF, R je Trade)"] = anders
        t.assign(fassung=name).to_csv(ordner.parent / f"nachschau_{name}.csv", index=False)
        erg[name] = e
    ziel = na.ROOT / "suche" / "ergebnis_nachrichten_anders_nachschau.json"
    ziel.write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(erg, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
