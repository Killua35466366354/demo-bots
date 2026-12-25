"""Zehnte Art auszusuchen, das Tor mit mehreren Belegen. Rechnung nach strategie-ki/aussuchen/VORHER2.md.

    python -m werkstatt.studie_tor <Trades.npz> [--zufall 2000]
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from werkstatt import auswahl as aw
from werkstatt import studie as st


def rechne(tafel: aw.Tafel, zufall: int = 2000, saat: int = 11) -> dict:
    rng = np.random.default_rng(saat)
    echt, zuf, zeilen = {}, {}, {}
    for j in st.JAHRE:
        m3 = aw.merkmale(tafel, j)
        m, noten = aw.tor(tafel, j)
        w = aw.nach_note(tafel, noten)
        k, drin, alle = tafel.j(j), m["tor"].to_numpy(), m3["waehlbar"].to_numpy()
        lern = aw.lernjahre(j, 99)
        if len(w) >= 4:
            echt[j] = aw.konto(tafel, m, w, j, lern)["wochen"]
        else:
            echt[j] = np.zeros(aw.WOCHEN)
        zuf[j] = st.konten(tafel, m3, st.zufallswahl(tafel, m3, zufall, rng), j)
        n = max(tafel.n[w, k].sum(), 1) if w else 1
        zeilen[j] = {"im_tor": int(drin.sum()), "gewaehlt": len(w), "r_tor": float(tafel.s[drin, k].sum() / max(tafel.n[drin, k].sum(), 1)),
                     "r_alle": float(tafel.s[alle, k].sum() / tafel.n[alle, k].sum()), "r_gewaehlt": float(tafel.s[w, k].sum() / n) if w else 0.0,
                     "trades": int(n), "euro": float(echt[j].sum() * st.WOCHE_EURO), "wahl": [tafel.fassungen[i].id for i in w]}
    x, zg = st.reihe(echt), st.guete(st.reihe(zuf))
    g = float(st.guete(x))
    return {"guete": g, "p": float((1 + (zg >= g).sum()) / (1 + len(zg))), "summe": float(x.sum() * st.WOCHE_EURO),
            "jahre_plus": sum(zeilen[j]["euro"] > 0 for j in st.URTEIL), "jahre": zeilen}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("trades")
    p.add_argument("--zufall", type=int, default=2000)
    p.add_argument("--json")
    a = p.parse_args()
    e = rechne(st.lade(a.trades), a.zufall)
    print(f"Güte {e['guete']:.2f} p {e['p']:.4f} Summe {e['summe']:.0f} € Jahre im Plus {e['jahre_plus']} von 5")
    for j, z in e["jahre"].items():
        print(j, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in z.items() if k != "wahl"})
    if a.json:
        with open(a.json, "w") as f:
            json.dump(e, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
