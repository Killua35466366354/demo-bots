"""Fenster-Sperre (suche/VORAB_fenster_sperre.yaml, versiegelt 18.12.2026).

Prüft vier Sperren auf den Rückblick-Trades der laufenden Bots 11/2024 bis 10/2026 (dieselben Trades wie die
Verlust-Sperre): Ein Bot handelt nur, wenn seine eigenen letzten Trades gut liefen.
- kiron_15_von_20: mindestens 15 der letzten 20 Trades im Plus (Kirons Wortlaut),
- summe_20, summe_10, summe_40: die letzten 20, 10 oder 40 Trades zusammen über 0.
Gemessen gegen zufälliges Auslassen gleich vieler Trades je Bot (Streich-Vergleich), Holm über sieben (mit den drei
Verlust-Sperren vom 04.12.2026), mit Probelauf. Die zehn Jahre 2015 bis 2024 sind nur Erklärung.
Kein Bot, kein Konto, keine Order, kein Geld.

Aufruf: python -m suche.fenster_sperre rechnen   (rechnet nur einmal, das Ergebnis liegt dann im Projektordner)
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from suche import verlust_sperre as vs
from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_fenster_sperre.yaml"
KEY = "VORAB_fenster_sperre sha256 "
ARBEIT = vs.PROJEKT / "bot-rat" / "2026-12-18-fenster-sperre"
VERLUST = vs.ARBEIT / "ergebnis.json"

# Variante: (Fenster, Art, Grenze). "plus": gesperrt, wenn weniger als Grenze Trades im Plus. "summe": gesperrt, wenn
# die Summe R höchstens 0 ist.
VARIANTEN = {"kiron_15_von_20": (20, "plus", 15), "summe_20": (20, "summe", 0), "summe_10": (10, "summe", 0),
             "summe_40": (40, "summe", 0)}
VERLUST_P = {"bot_zwei_verluste": 0.2249, "markt_stop_24h": 0.0205, "gelernte_stunde": 0.3368}
SAAT, LAEUFE = 20261218, 2000
SAAT_PROBE, PROBE_LAEUFE, PROBE_STREICH = 20261219, 100, 500
EURO_JE_R = 10
EPS = 1e-9


def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("suche/VORAB_fenster_sperre.yaml steht so nicht im Protokoll. Nichts wird gerechnet.")
    return yaml.safe_load(text)["fenster_sperre"]


def verlust_cfg() -> dict:
    """Die Trades kommen aus der versiegelten Verlust-Sperre (gleiche Quellen und Prüfsummen)."""
    return vs.check_vorab()


def sperre_fenster(t: pd.DataFrame, n: int, art: str, grenze: int, bekannt: str = "aus") -> np.ndarray:
    """True, wenn der Trade gesperrt wird. Fenster = die n letzten Trades desselben Bots mit Ausstieg strikt vor dem
    Einstieg (nach Ausstieg, dann Einstieg geordnet), gesperrte zählen mit. Weniger als n solche Trades: frei."""
    maske = np.zeros(len(t), dtype=bool)
    for _, g in t.groupby("bot", sort=True):
        g2 = g.sort_values([bekannt, "ein"], kind="mergesort")
        zeit = g2[bekannt].to_numpy()
        r = g2["r"].to_numpy(dtype=float)
        k = np.searchsorted(zeit, g["ein"].to_numpy(), side="left")
        voll = k >= n
        lo = np.where(voll, k - n, 0)
        if art == "summe":
            cs = np.concatenate([[0.0], np.cumsum(r)])
            gesperrt = voll & (cs[k] - cs[lo] <= EPS)
        elif art == "plus":
            cw = np.concatenate([[0], np.cumsum(r > 0)])
            gesperrt = voll & (cw[k] - cw[lo] < grenze)
        else:
            raise ValueError(art)
        maske[g.index.to_numpy()] = gesperrt
    return maske


def masken(t: pd.DataFrame, bekannt: str = "aus") -> dict:
    return {v: sperre_fenster(t, n, art, g, bekannt) for v, (n, art, g) in VARIANTEN.items()}


def holm7(neu: dict) -> dict:
    """Holm über die vier neuen und die drei festen p-Werte der Verlust-Sperre. Urteil nur für die neuen."""
    alle = vs.holm({**neu, **{f"verlust:{k}": p for k, p in VERLUST_P.items()}})
    return {v: alle[v] for v in neu}


def probelauf(t: pd.DataFrame, zeitraum) -> dict:
    """R je Bot mischen, dann alle vier Sperren und Streich-Vergleich neu. Ein Generator (Startwert 20261219)."""
    rng = np.random.default_rng(SAAT_PROBE)
    treffer = {v: 0 for v in VARIANTEN}
    for _ in range(PROBE_LAEUFE):
        m = t.copy()
        for bot in sorted(m["bot"].unique()):
            sel = (m["bot"] == bot).to_numpy()
            m.loc[sel, "r"] = rng.permutation(m.loc[sel, "r"].to_numpy())
        mk = masken(m)
        w = vs.im_zeitraum(m, zeitraum)
        mw = m[w].reset_index(drop=True)
        for v in VARIANTEN:
            _, p = vs.streich_p(mw, mk[v][w], PROBE_STREICH, rng)
            treffer[v] += p <= 0.05
    anteil = {v: n / PROBE_LAEUFE for v, n in treffer.items()}
    return {"laeufe": PROBE_LAEUFE, "anteil_p_hoechstens_005": anteil, "brauchbar": all(a <= 0.12 for a in anteil.values())}


def zehn_jahre() -> dict:
    t = vs.zehn_jahre_laden()
    rng = np.random.default_rng(SAAT)
    z = ("2015-05-01", "2024-10-31")
    w = vs.im_zeitraum(t, z)
    tw = t[w].reset_index(drop=True)
    aus = {"bots": sorted(t["bot"].unique()), "trades": int(w.sum()), "zeitraum": z}
    for v, m in masken(t).items():
        mw = m[w]
        s, p = vs.streich_p(tw, mw, LAEUFE, rng)
        jahre = {}
        for j in range(2015, 2025):
            jj = (tw["ein"].dt.year == j).to_numpy()
            jahre[j] = {"trades": int(jj.sum()), "gesperrt": int((jj & mw).sum()),
                        "summe_r_gesperrt": round(float(tw.loc[jj & mw, "r"].sum()), 2),
                        "summe_r_vorher": round(float(tw.loc[jj, "r"].sum()), 2)}
        je_bot = {b: {"trades": len(g), "gesperrt": int(mw[g.index.to_numpy()].sum()),
                      "summe_r_vorher": round(float(g["r"].sum()), 2),
                      "summe_r_gesperrt": round(float(g.loc[mw[g.index.to_numpy()], "r"].sum()), 2)}
                  for b, g in tw.groupby("bot", sort=True)}
        aus[v] = {"gesperrt": int(mw.sum()), "S": round(s, 2), "p": round(p, 4),
                  "summe_r_vorher": round(float(tw["r"].sum()), 2),
                  "summe_r_nachher": round(float(tw.loc[~mw, "r"].sum()), 2),
                  "gf_vorher": round(vs.gf(tw["r"]), 3), "gf_nachher": round(vs.gf(tw.loc[~mw, "r"]), 3),
                  "jahre": jahre, "je_bot": je_bot}
    return aus


def rechnen() -> dict:
    cfg = check_vorab()
    ziel = ARBEIT / "ergebnis.json"
    if ziel.exists():
        raise SystemExit(f"{ziel} gibt es schon. Die Rechnung läuft nur einmal.")
    vcfg = verlust_cfg()
    t = vs.laden(vcfg)
    u = cfg["urteil"]
    probe = probelauf(t, u["zeitraum"])
    mk = masken(t)
    rng = np.random.default_rng(SAAT)
    erg = {v: vs.auswerten(t, mk[v], u["zeitraum"], u["haelften"], rng) for v in VARIANTEN}
    h = holm7({v: erg[v]["p"] for v in VARIANTEN})
    for v in VARIANTEN:
        erg[v]["holm"] = h[v]
        erg[v]["urteil"] = vs.bestanden(erg[v], h[v])
        if not probe["brauchbar"]:
            erg[v]["urteil"]["bestanden"] = False
    out = {"regel": "suche/VORAB_fenster_sperre.yaml", "sha256": sha256_text(VORAB.read_text(encoding="utf-8")),
           "gerechnet_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "trades": int(len(t)),
           "bots": sorted(t["bot"].unique()), "verlust_sperre_p": VERLUST_P, "probelauf": probe, "varianten": erg,
           "zehn_jahre": zehn_jahre()}
    ARBEIT.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["rechnen"]:
        raise SystemExit("Aufruf: python -m suche.fenster_sperre rechnen")
    o = rechnen()
    print(json.dumps({v: {k: o["varianten"][v][k] for k in ("gesperrt", "S", "p", "holm", "gf_vorher", "gf_nachher",
                                                             "summe_r_vorher", "summe_r_nachher")}
                      | {"bestanden": o["varianten"][v]["urteil"]["bestanden"]} for v in VARIANTEN}, indent=1))
    print("Probelauf", o["probelauf"])
