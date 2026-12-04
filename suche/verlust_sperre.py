"""Verlust-Sperre (suche/VORAB_verlust_sperre.yaml, versiegelt 04.12.2026 14:44 UTC).

Prüft drei Sperren auf den Rückblick-Trades der laufenden Bots 11/2024 bis 10/2026:
- bot_zwei_verluste: nach zwei eigenen Verlusten in Folge den nächsten Trade auslassen,
- markt_stop_24h: 24 Stunden nach einem vollen Stop auf demselben Markt nichts Neues,
- gelernte_stunde: die Tageszeit, zu der ein Bot im Lernzeitraum verlor, ab 2026 auslassen.
Gemessen gegen zufälliges Auslassen gleich vieler Trades je Bot (Streich-Vergleich), Holm über drei, mit Probelauf.
Die zehn Jahre 2015 bis 2024 sind nur Erklärung. Kein Bot, kein Konto, keine Order, kein Geld.

Aufruf: python -m suche.verlust_sperre rechnen   (rechnet nur einmal, das Ergebnis liegt dann im Projektordner)
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_verlust_sperre.yaml"
KEY = "VORAB_verlust_sperre sha256 "
PROJEKT = Path("/mnt/project-files")
ARBEIT = PROJEKT / "komitee-wechsler-2026-12-04" / "verlust-sperre"
ZEHN = PROJEKT / "komitee-wechsler-2026-12-04" / "zehn-jahre"
BOTRAT = PROJEKT / "bot-rat" / "2026-12-04" / "zehn-jahre"

VARIANTEN = ("bot_zwei_verluste", "markt_stop_24h", "gelernte_stunde")
SAAT, LAEUFE = 20261205, 2000
SAAT_PROBE, PROBE_LAEUFE, PROBE_STREICH = 20261206, 100, 500
STOP_R = -0.9
EURO_JE_R = 10
MAERKTE = {"SPXUSD": "US500", "NSXUSD": "US100", "GRXEUR": "DE40", "UKXGBP": "UK100", "JPXJPY": "J225"}
GOLD = ("gold-ausbruch4h", "gold-cb", "gold-grossbox", "gold-staffel", "gold-zonen", "pine-k5")


def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("suche/VORAB_verlust_sperre.yaml steht so nicht im Protokoll. Nichts wird gerechnet.")
    return yaml.safe_load(text)["verlust_sperre"]


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


# --- Trades -----------------------------------------------------------------------------------------------------------

def laden(cfg: dict) -> pd.DataFrame:
    """Alle Trades der Liste im Zeitraum, Spalten bot, markt, ein, aus, r. Prüft jede Quelle gegen ihre Prüfsumme."""
    teile = []
    for q in cfg["trades"]["quellen"]:
        pfad = (PROJEKT / q["datei"].replace("Projektordner ", "")) if q["datei"].startswith("Projektordner") \
            else ROOT / q["datei"]
        if _sha(pfad) != q["sha256"]:
            raise SystemExit(f"{pfad} hat eine andere Prüfsumme als in der Regeldatei. Nichts wird gerechnet.")
        if "varianten" not in q:
            t = pd.read_csv(pfad)
            t = t[~t["id"].isin(q["ohne"])]
            teile.append(pd.DataFrame({"bot": t["id"], "markt": t["markt"], "ein": t["ein"], "aus": t["aus"],
                                       "r": t["r"]}))
        else:
            t = pd.read_csv(pfad)
            for var, bot in q["varianten"].items():
                x = t[t["variante"] == var]
                teile.append(pd.DataFrame({"bot": bot, "markt": x["markt"].replace(MAERKTE), "ein": x["ein_utc"],
                                           "aus": x["aus_utc"], "r": x["R"]}))
    a = pd.concat(teile, ignore_index=True)
    a["ein"] = pd.to_datetime(a["ein"])
    a["aus"] = pd.to_datetime(a["aus"])
    von, bis = cfg["trades"]["zeitraum"]
    a = a[(a["ein"] >= von) & (a["ein"] <= bis)]
    if a["aus"].isna().any():
        raise SystemExit("Ein Trade hat keine Ausstiegszeit.")
    return a.sort_values(["bot", "ein", "aus"], kind="mergesort").reset_index(drop=True)


# --- Die drei Sperren -------------------------------------------------------------------------------------------------

def sperre_bot_zwei(t: pd.DataFrame, bekannt: str = "aus") -> np.ndarray:
    """True, wenn die zwei letzten vor dem Einstieg geschlossenen Trades desselben Bots beide unter 0 endeten."""
    maske = np.zeros(len(t), dtype=bool)
    for _, g in t.groupby("bot", sort=True):
        g2 = g.sort_values([bekannt, "ein"], kind="mergesort")
        zeit = g2[bekannt].to_numpy()
        r = g2["r"].to_numpy()
        if len(g2) < 2:
            continue
        k = np.searchsorted(zeit, g["ein"].to_numpy(), side="left")   # Zahl der Trades mit Ausstieg vor dem Einstieg
        ok = k >= 2
        idx = np.where(ok, k, 2)
        zwei = ok & (r[idx - 1] < 0) & (r[idx - 2] < 0)
        maske[g.index.to_numpy()] = zwei
    return maske


def sperre_markt(t: pd.DataFrame, bekannt: str = "aus", stunden: int = 24, stop_r: float = STOP_R) -> np.ndarray:
    """True, wenn auf demselben Markt in den 24 Stunden vor dem Einstieg ein Trade mit R höchstens −0,9 endete."""
    maske = np.zeros(len(t), dtype=bool)
    for _, g in t.groupby("markt", sort=True):
        stops = np.sort(g.loc[g["r"] <= stop_r, bekannt].to_numpy())
        ein = g["ein"].to_numpy()
        hi = np.searchsorted(stops, ein, side="left")
        lo = np.searchsorted(stops, ein - np.timedelta64(stunden, "h"), side="left")
        maske[g.index.to_numpy()] = hi > lo
    return maske


def block(zeit: pd.Series) -> pd.Series:
    return zeit.dt.hour // 6


def stunden_wahl(t: pd.DataFrame, lern: tuple[str, str], mindestens: int = 20) -> dict:
    """Je Bot der Block (0-5, 6-11, 12-17, 18-23 UTC) mit der kleinsten Summe R im Lernzeitraum, nur unter 0 und nur
    bei mindestens zwei Blöcken mit je mindestens 20 Trades."""
    lt = t[(t["ein"] >= lern[0]) & (t["ein"] <= f"{lern[1]} 23:59:59")]
    wahl = {}
    for bot, g in lt.groupby("bot", sort=True):
        tab = g.groupby(block(g["ein"]))["r"].agg(["sum", "size"])
        tab = tab[tab["size"] >= mindestens]
        if len(tab) < 2:
            continue
        b = tab["sum"].idxmin()
        if tab.loc[b, "sum"] < 0:
            wahl[bot] = {"block": int(b), "stunden": f"{int(b) * 6}-{int(b) * 6 + 5}", "lern_r": round(float(tab.loc[b, "sum"]), 2),
                         "lern_trades": int(tab.loc[b, "size"])}
    return wahl


def sperre_stunde(t: pd.DataFrame, wahl: dict, ab: str) -> np.ndarray:
    b = block(t["ein"]).to_numpy()
    gewaehlt = t["bot"].map(lambda x: wahl[x]["block"] if x in wahl else -1).to_numpy()
    return (t["ein"] >= ab).to_numpy() & (b == gewaehlt)


# --- Messen -----------------------------------------------------------------------------------------------------------

def gf(r) -> float:
    r = np.asarray(r, dtype=float)
    verlust = -r[r < 0].sum()
    return float(r[r > 0].sum() / verlust) if verlust > 0 else float("inf")


def streich_p(t: pd.DataFrame, maske: np.ndarray, laeufe: int, rng: np.random.Generator) -> tuple[float, float]:
    """S = Summe R der gesperrten Trades. p = (1 + Läufe mit zufällig gesperrter Summe höchstens S) / (Läufe + 1)."""
    s = float(t.loc[maske, "r"].sum())
    gruppen = []
    for bot in sorted(t["bot"].unique()):
        sel = (t["bot"] == bot).to_numpy()
        m = int((sel & maske).sum())
        if m:
            gruppen.append((t.loc[sel, "r"].to_numpy(), m))
    summen = np.zeros(laeufe)
    for i in range(laeufe):
        for r, m in gruppen:
            summen[i] += r[rng.choice(len(r), m, replace=False)].sum()
    return s, float((1 + int((summen <= s + 1e-9).sum())) / (laeufe + 1))


def holm(ps: dict, alpha: float = 0.05) -> dict:
    """Schrittweise nach Holm. True heißt: diese Variante besteht den Zufallsvergleich."""
    aus = {k: False for k in ps}
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda kv: kv[1])):
        if p <= alpha / (len(ps) - i):
            aus[k] = True
        else:
            break
    return aus


def im_zeitraum(t: pd.DataFrame, z) -> np.ndarray:
    return ((t["ein"] >= z[0]) & (t["ein"] <= f"{z[1]} 23:59:59")).to_numpy()


def auswerten(t: pd.DataFrame, maske: np.ndarray, zeitraum, haelften, rng, laeufe=LAEUFE) -> dict:
    w = im_zeitraum(t, zeitraum)
    tw, mw = t[w].reset_index(drop=True), maske[w]
    s, p = streich_p(tw, mw, laeufe, rng)
    halb = []
    for h in haelften:
        hh = im_zeitraum(t, h) & maske
        halb.append({"zeitraum": h, "gesperrt": int(hh.sum()), "summe_r": round(float(t.loc[hh, "r"].sum()), 2)})
    je_bot = {}
    for bot, g in tw.groupby("bot", sort=True):
        mg = mw[g.index.to_numpy()]
        je_bot[bot] = {"trades": len(g), "gesperrt": int(mg.sum()), "summe_r_vorher": round(float(g["r"].sum()), 2),
                       "summe_r_gesperrt": round(float(g.loc[mg, "r"].sum()) if mg.any() else 0.0, 2),
                       "gf_vorher": round(gf(g["r"]), 3), "gf_nachher": round(gf(g.loc[~mg, "r"]), 3)}
    gold = tw["bot"].isin(GOLD).to_numpy()
    return {"zeitraum": zeitraum, "trades": int(len(tw)), "gesperrt": int(mw.sum()), "S": round(s, 2), "p": round(p, 4),
            "haelften": halb, "summe_r_vorher": round(float(tw["r"].sum()), 2),
            "summe_r_nachher": round(float(tw.loc[~mw, "r"].sum()), 2),
            "gf_vorher": round(gf(tw["r"]), 3), "gf_nachher": round(gf(tw.loc[~mw, "r"]), 3),
            "euro_gesperrt": round(s * EURO_JE_R), "gold": {
                "trades": int(gold.sum()), "gesperrt": int((gold & mw).sum()),
                "summe_r_gesperrt": round(float(tw.loc[gold & mw, "r"].sum()), 2),
                "gf_vorher": round(gf(tw.loc[gold, "r"]), 3), "gf_nachher": round(gf(tw.loc[gold & ~mw, "r"]), 3)},
            "je_bot": je_bot}


def bestanden(e: dict, holm_ok: bool) -> dict:
    teile = {"mindestens_30": e["gesperrt"] >= 30, "S_unter_0": e["S"] < 0, "holm": holm_ok,
             "beide_haelften": all(h["summe_r"] < 0 for h in e["haelften"]),
             "gf_hoeher": e["gf_nachher"] > e["gf_vorher"]}
    return {"bestanden": all(teile.values()), "teile": teile}


def masken(t: pd.DataFrame, cfg: dict, bekannt: str = "aus") -> tuple[dict, dict]:
    u = cfg["urteil"]
    wahl = stunden_wahl(t, ("2024-11-01", "2025-12-31"))
    return ({"bot_zwei_verluste": sperre_bot_zwei(t, bekannt), "markt_stop_24h": sperre_markt(t, bekannt),
             "gelernte_stunde": sperre_stunde(t, wahl, u["zeitraum"]["gelernte_stunde"][0])}, wahl)


def probelauf(t: pd.DataFrame, cfg: dict) -> dict:
    """R je Bot mischen, dann Sperren und Streich-Vergleich neu. Ein Generator (Startwert 20261206) für beides."""
    rng = np.random.default_rng(SAAT_PROBE)
    u = cfg["urteil"]
    treffer = {"bot_zwei_verluste": 0, "markt_stop_24h": 0}
    for _ in range(PROBE_LAEUFE):
        m = t.copy()
        for bot in sorted(m["bot"].unique()):
            sel = (m["bot"] == bot).to_numpy()
            m.loc[sel, "r"] = rng.permutation(m.loc[sel, "r"].to_numpy())
        mk = {"bot_zwei_verluste": sperre_bot_zwei(m), "markt_stop_24h": sperre_markt(m)}
        for v in treffer:
            w = im_zeitraum(m, u["zeitraum"][v])
            _, p = streich_p(m[w].reset_index(drop=True), mk[v][w], PROBE_STREICH, rng)
            treffer[v] += p <= 0.05
    anteil = {v: n / PROBE_LAEUFE for v, n in treffer.items()}
    return {"laeufe": PROBE_LAEUFE, "anteil_p_hoechstens_005": anteil, "brauchbar": all(a <= 0.12 for a in anteil.values())}


# --- Zehn Jahre (nur Erklärung) ---------------------------------------------------------------------------------------

def zehn_jahre_laden() -> pd.DataFrame:
    teile = [pd.read_csv(f) for f in sorted((ZEHN / "trades").glob("*.csv.gz"))]
    k5 = pd.read_csv(BOTRAT / "trades" / "pine_k5_trades.csv.gz")
    teile.append(k5[["bot", "ein_utc", "aus_utc", "r"]])
    wi = pd.read_csv(BOTRAT / "trades" / "williams_us_trades.csv.gz")
    teile.append(pd.DataFrame({"bot": "williams-us", "ein_utc": wi["ein_utc"], "aus_utc": wi["aus_utc"], "r": wi["R"]}))
    us = pd.read_csv(BOTRAT / "trades" / "us_kauf_kern_trades.csv.gz")
    teile.append(pd.DataFrame({"bot": us["bot"], "ein_utc": us["einstieg"], "aus_utc": "", "r": us["r"]}))
    tr = pd.concat(teile, ignore_index=True)
    tr = tr[tr["bot"] != "scalp-j225"]
    ein = pd.to_datetime(tr["ein_utc"], errors="coerce")
    aus = pd.to_datetime(tr["aus_utc"].fillna("").astype(str).replace("", None), errors="coerce")
    bekannt = aus.where(aus.notna(), ein.dt.normalize() + pd.Timedelta(days=2))
    t = pd.DataFrame({"bot": tr["bot"], "markt": np.where(tr["bot"].isin(GOLD), "GOLD", tr["bot"]), "ein": ein,
                      "aus": bekannt, "r": tr["r"].astype(float)})
    t = t[(t["ein"] >= "2015-05-01") & (t["ein"] <= "2024-10-31 23:59:59")]
    return t.sort_values(["bot", "ein", "aus"], kind="mergesort").reset_index(drop=True)


def zehn_jahre(rng: np.random.Generator) -> dict:
    t = zehn_jahre_laden()
    aus = {"bots": sorted(t["bot"].unique()), "trades": int(len(t))}
    wahl = stunden_wahl(t, ("2015-05-01", "2019-12-31"))
    gold = t["bot"].isin(GOLD).to_numpy()
    mk = {"bot_zwei_verluste": (sperre_bot_zwei(t), np.ones(len(t), bool), ("2015-05-01", "2024-10-31")),
          "markt_stop_24h": (sperre_markt(t) & gold, gold, ("2015-05-01", "2024-10-31")),
          "gelernte_stunde": (sperre_stunde(t, wahl, "2020-01-01"), np.ones(len(t), bool), ("2020-01-01", "2024-10-31"))}
    for v, (m, teil, z) in mk.items():
        tt = t[teil].reset_index(drop=True)
        mm = m[teil]
        w = im_zeitraum(tt, z)
        s, p = streich_p(tt[w].reset_index(drop=True), mm[w], LAEUFE, rng)
        jahre = {}
        for j in range(int(z[0][:4]), 2025):
            jj = w & (tt["ein"].dt.year == j).to_numpy()
            jahre[j] = {"gesperrt": int((jj & mm).sum()), "summe_r": round(float(tt.loc[jj & mm, "r"].sum()), 2)}
        je_bot = {b: round(float(g.loc[mm[g.index.to_numpy()], "r"].sum()), 2)
                  for b, g in tt[w].groupby("bot", sort=True)}
        aus[v] = {"zeitraum": z, "trades": int(w.sum()), "gesperrt": int((w & mm).sum()), "S": round(s, 2),
                  "p": round(p, 4), "gf_vorher": round(gf(tt.loc[w, "r"]), 3),
                  "gf_nachher": round(gf(tt.loc[w & ~mm, "r"]), 3), "jahre": jahre, "je_bot_gesperrt_r": je_bot}
    aus["gelernte_stunde"]["wahl"] = wahl
    return aus


# --- Rechnen ----------------------------------------------------------------------------------------------------------

def rechnen() -> dict:
    cfg = check_vorab()
    ziel = ARBEIT / "ergebnis.json"
    if ziel.exists():
        raise SystemExit(f"{ziel} gibt es schon. Die Rechnung läuft nur einmal.")
    t = laden(cfg)
    probe = probelauf(t, cfg)
    mk, wahl = masken(t, cfg)
    rng = np.random.default_rng(SAAT)
    u = cfg["urteil"]
    erg = {v: auswerten(t, mk[v], u["zeitraum"][v], u["haelften"][v], rng) for v in VARIANTEN}
    h = holm({v: erg[v]["p"] for v in VARIANTEN})
    for v in VARIANTEN:
        erg[v]["holm"] = h[v]
        erg[v]["urteil"] = bestanden(erg[v], h[v])
        if not probe["brauchbar"]:
            erg[v]["urteil"]["bestanden"] = False
    erg["gelernte_stunde"]["wahl"] = wahl
    out = {"regel": "suche/VORAB_verlust_sperre.yaml", "sha256": sha256_text(VORAB.read_text(encoding="utf-8")),
           "gerechnet_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "trades": int(len(t)),
           "bots": sorted(t["bot"].unique()), "probelauf": probe, "varianten": erg,
           "zehn_jahre": zehn_jahre(np.random.default_rng(SAAT))}
    ARBEIT.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["rechnen"]:
        raise SystemExit("Aufruf: python -m suche.verlust_sperre rechnen")
    o = rechnen()
    print(json.dumps({v: {k: o["varianten"][v][k] for k in ("gesperrt", "S", "p", "holm", "gf_vorher", "gf_nachher")}
                      | {"bestanden": o["varianten"][v]["urteil"]["bestanden"]} for v in VARIANTEN}, indent=1))
    print("Probelauf", o["probelauf"])
