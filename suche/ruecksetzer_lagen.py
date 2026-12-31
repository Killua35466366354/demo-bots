"""Bessere Zeiten für die zwei Rücksetzer (US500, US100) und Noise Nasdaq long: drei Zeichen und ein Einsatz nach Lage.

Regeln: suche/VORAB_ruecksetzer_lagen.yaml, versiegelt vor dem Rechnen. Kirons Frage vom 26.12.2026, 08:23 UTC. Nur Rückblick
auf vorhandene Trades, kein Bot, keine Order. Aufruf:

    python -m suche.ruecksetzer_lagen --probe    # erfundene Ergebnisse, prüft nur, ob das Programm läuft
    python -m suche.ruecksetzer_lagen            # rechnet einmal, nur mit gültigem Siegel
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import kurse

HIER = pathlib.Path(__file__).parent
VORAB = HIER / "VORAB_ruecksetzer_lagen.yaml"
PROTOKOLL = HIER.parent / "journal" / "strategie-suche-protokoll.md"
ORDNER = pathlib.Path("/mnt/project-files")
MARKT = {"US100": "NSXUSD", "US500": "SPXUSD"}
NY = "America/New_York"
RUECK, NOISE = ("r5-ruecksetzer-us100", "r5-ruecksetzer-us500"), ("r7-nasdaq-noise-long",)
# Die Aufteilungen, die am 26.12.2026 angesehen wurden. Der Zufall darf sich aus allen die beste aussuchen
KANTEN = {"ruhe": (.7, .8, .9, 1.1), "abst": (0., .03, .06, .09), "vix": (13, 16, 20, 25), "m20": (-.03, 0., .03, .06),
          "f5": (-.03, -.01, 0., .02), "tief": (-.1, -.05, -.03, -.01)}


def sha(pfad) -> str:
    return hashlib.sha256(pathlib.Path(pfad).read_bytes()).hexdigest()


def siegel_ok() -> bool:
    zeilen = [z for z in PROTOKOLL.read_text(encoding="utf-8").splitlines() if "VORAB_ruecksetzer_lagen sha256 " in z]
    return bool(zeilen) and zeilen[-1].split("VORAB_ruecksetzer_lagen sha256 ")[1].split()[0] == sha(VORAB)


def tageskerzen(symbol: str) -> pd.DataFrame:
    """Handelstage bis 15 Uhr New York, wie die Tageskerze der Rücksetzer."""
    k = kurse.lade(symbol, "2015-01-01", "2026-10-30")
    k.columns = [c.lower() for c in k.columns]
    tag = (k.index.tz_localize("UTC").tz_convert(NY) + pd.Timedelta(hours=9)).tz_localize(None).normalize()
    d = k.groupby(tag).agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))
    d = d[(d.index.day_of_week < 5) & (d.n > 60)]
    vor = d.c.shift()
    spanne = pd.concat([d.h - d.l, (d.h - vor).abs(), (d.l - vor).abs()], axis=1).max(axis=1)
    return pd.DataFrame({"ruhe": spanne.rolling(14).mean() / spanne.rolling(100).mean(), "abst": d.c / d.c.rolling(200).mean() - 1,
                         "m20": d.c / d.c.shift(20) - 1, "f5": d.c / d.c.shift(5) - 1, "tief": d.c / d.h.rolling(60).max() - 1})


def trades() -> pd.DataFrame:
    regel = yaml.safe_load(VORAB.read_text(encoding="utf-8"))["ruecksetzer_lagen"]
    alle, kosten = ORDNER / regel["trades"]["alle"], ORDNER / regel["trades"]["kosten"]
    if sha(alle) != regel["trades"]["alle_sha256"] or sha(kosten) != regel["trades"]["kosten_sha256"]:
        raise SystemExit("Die Trade-Listen sind nicht die festgelegten.")
    t = pd.read_csv(alle, parse_dates=["ein", "aus"]).rename(columns={"id": "bot"})
    t = t[t.bot.isin(RUECK + NOISE)].copy()
    k = pd.read_csv(kosten, parse_dates=["ein", "aus"])[["bot", "ein", "d", "e", "sd", "kost"]]
    k = k[k.bot.isin(RUECK + NOISE)]
    t = t.merge(k, on=["bot", "ein"], how="left", validate="one_to_one")
    lage = {m: tageskerzen(s) for m, s in MARKT.items()}
    tag = (t.ein.dt.tz_localize("UTC").dt.tz_convert(NY) + pd.Timedelta(hours=9)).dt.tz_localize(None).dt.normalize()
    zeilen = [lage[m][lage[m].index < x].iloc[-1] for m, x in zip(t.markt, tag)]      # nur fertige Tage vor dem Kauf
    t = pd.concat([t.reset_index(drop=True), pd.DataFrame(zeilen).reset_index(drop=True)], axis=1)
    v = pd.read_csv(ORDNER / "strategie-suche/daten/fred/VIXCLS.csv")
    v = pd.Series(pd.to_numeric(v.iloc[:, 1], errors="coerce").values, index=pd.to_datetime(v.iloc[:, 0])).dropna()
    t["vix"] = [v[v.index < x.normalize()].iloc[-1] for x in t.ein]
    richtung = np.where(t.bot.isin(NOISE) | (t.abst > 0), 1, -1)
    if (t.d.notna() & (t.d != richtung)).any():
        raise SystemExit("Die Richtung aus dem 200-Tage-Schnitt passt nicht zur Liste.")
    t["d"] = richtung
    naechte = (t.aus - t.ein).dt.total_seconds() / 86400
    t["r_teuer"] = t.r - .5 * (t.kost + naechte * regel["gebuehr_je_nacht"] * t.e / t.sd)
    t["jahr"] = t.ein.dt.year
    return t.sort_values("ein").reset_index(drop=True)


def zeichen(t: pd.DataFrame) -> dict[str, np.ndarray]:
    """True heißt gute Lage. Verkäufe der Rücksetzer bleiben immer an."""
    return {"abstand": ((t.abst > .03) | (t.d < 0)).to_numpy(), "rueckgang": ((t.f5 >= -.03) | (t.d < 0)).to_numpy(),
            "nahe_hoch": ((t.tief > -.05) & (t.tief < -.01)).to_numpy()}


def pf(r) -> float:
    r = np.asarray(r, float); minus = -r[r < 0].sum()
    return float(r[r > 0].sum() / minus) if minus else 99.


def rueckgang(r) -> float:
    s = np.concatenate([[0.], np.cumsum(np.asarray(r, float))])
    return float((np.maximum.accumulate(s) - s).max())


def fenster(t: pd.DataFrame) -> dict[str, np.ndarray]:
    j = t.jahr
    return {"ab2022": (j >= 2022).to_numpy(), "vergleich": j.between(2015, 2018).to_numpy(),
            "ungesehen": j.isin([2019, 2021]).to_numpy(), "corona2020": (j == 2020).to_numpy()}


def faelle(t: pd.DataFrame) -> pd.DataFrame:
    """Käufe, die höchstens 7 Tage nach dem vorigen kommen, sind ein Fall. Die Lage ist die des ersten Trades."""
    nr = (t.ein.diff() > pd.Timedelta(days=7)).cumsum()
    g = t.groupby(nr.to_numpy())
    f = g[list(KANTEN)].first(); f["r"] = g.r.mean(); f["ein"] = g.ein.first()
    return f


def schnitte(f: pd.DataFrame, mind: int) -> np.ndarray:
    """Alle angesehenen Aufteilungen als Ja-Nein-Zeilen: jede Spanne zwischen zwei Kanten und ihr Gegenteil, Monat, Wochentag."""
    z = []
    for name, kanten in KANTEN.items():
        k = (-np.inf, *kanten, np.inf); x = f[name].to_numpy()
        for i in range(len(k)):
            for j in range(i + 1, len(k)):
                z.append((x > k[i]) & (x <= k[j]))
    z += [f.ein.dt.month.to_numpy() == m for m in range(1, 13)] + [f.ein.dt.day_of_week.to_numpy() == w for w in range(5)]
    stunde = f.ein.dt.tz_localize("UTC").dt.tz_convert(NY).dt.hour.to_numpy()
    z += [stunde == h for h in range(9, 16)]
    z = np.array(z); z = np.vstack([z, ~z]); n = z.sum(1)
    return z[(n >= mind) & (n <= z.shape[1] - mind)]


def staerke(m: np.ndarray, r: np.ndarray) -> np.ndarray:
    """Unterschied gut minus schlecht, geteilt durch seine Streuung. m: Aufteilungen x Fälle, r: (Läufe x) Fälle."""
    n = m.sum(1); k = m.shape[1]; r = np.atleast_2d(r); s = r @ m.T.astype(float); ganz = r.sum(1, keepdims=True)
    return (s / n - (ganz - s) / (k - n)) / (r.std(axis=1, keepdims=True) * np.sqrt(1 / n + 1 / (k - n)))


def einsatz(t: pd.DataFrame, gut: np.ndarray, viel: float, wenig: float) -> np.ndarray:
    return np.where(t.d < 0, 1., np.where(gut, viel, wenig))


def bilanz(t: pd.DataFrame, r=None) -> dict:
    r = t.r if r is None else r
    return dict(trades=int(len(t)), summe_r=round(float(np.sum(r)), 3), je_trade_r=round(float(np.mean(r)), 4) if len(t) else None,
                pf=round(pf(r), 3), rueckgang_r=round(rueckgang(pd.Series(np.asarray(r), index=t.aus).sort_index()), 3))


def rechne(t: pd.DataFrame, regel: dict) -> dict:
    rng = np.random.default_rng(regel["zufall"]["saat"]); laeufe, mind = regel["zufall"]["laeufe"], regel["zufall"]["mindestens_faelle"]
    F = fenster(t); Z = zeichen(t); R, N = t.bot.isin(RUECK).to_numpy(), t.bot.isin(NOISE).to_numpy(); kauf = (t.d > 0).to_numpy()
    gesehen = F["ab2022"] | F["vergleich"]; aus = {}; hoechste = {}; faktor = {}
    for name, g, liste in (("rueck", R & kauf, ("abstand", "rueckgang")), ("noise", N, ("nahe_hoch",))):
        f = faelle(t[g & gesehen]); m = schnitte(f, mind); r = f.r.to_numpy()
        misch = np.array([rng.permutation(r) for _ in range(laeufe)]); best = staerke(m, misch); hoechste[name] = best.max(1); faktor[name] = (f, m, misch, best)
        eigene = {"abstand": f.abst > .03, "rueckgang": f.f5 >= -.03, "nahe_hoch": (f.tief > -.05) & (f.tief < -.01)}
        for z in liste:
            q = eigene[z].to_numpy()[None, :]; wert = float(staerke(q, r)[0, 0]); allein = staerke(q, misch)[:, 0]
            aus[z] = dict(faelle=len(f), aufteilungen=len(m), staerke=round(wert, 3), p_allein=float((1 + (allein >= wert).sum()) / (1 + laeufe)),
                          p=float((1 + (hoechste[name] >= wert - 1e-9).sum()) / (1 + laeufe)))
            # wie groß müsste ein echter Unterschied sein, damit dieser Test ihn meist findet?
            grenze = np.quantile(hoechste[name], .95)
            aus[z]["fund_je_100"] = {str(u): int(round(100 * float((staerke(q, misch[:4000] + u * q[0])[:, 0] >= grenze).mean()))) for u in (.1, .2, .3, .4)}
    for z, g in (("abstand", R), ("rueckgang", R), ("nahe_hoch", N)):
        a = aus[z]
        for w, m in F.items():
            x = t[g & m]; q = Z[z][g & m]; k = (x.d > 0).to_numpy()
            a[w] = dict(ohne=bilanz(x), mit=bilanz(x[q]), kauf_gut=bilanz(x[q & k]), kauf_schlecht=bilanz(x[~q & k]))
        x = t[g & F["ab2022"] & Z[z]].sort_values("aus"); h = len(x) // 2; u = a["ungesehen"]
        unterschied = (u["kauf_gut"]["je_trade_r"] or 0) - (u["kauf_schlecht"]["je_trade_r"] or 0)
        a["huerden"] = {"trades_100": len(x) >= 100, "pf_1_2": pf(x.r) >= 1.2, "kosten_1_5": pf(x.r_teuer) >= 1.0, "haelfte_1": pf(x.r[:h]) > 1,
                        "haelfte_2": pf(x.r[h:]) > 1, "2026": pf(x.r[x.jahr == 2026]) > 1, "summe_nicht_kleiner": a["ab2022"]["mit"]["summe_r"] >= a["ab2022"]["ohne"]["summe_r"],
                        "ungesehen_gleiche_richtung": u["kauf_schlecht"]["trades"] > 0 and unterschied > 0}
        a["pf_kosten_1_5"] = round(pf(x.r_teuer), 3)
    # Einsatz nach Lage über alle drei Bots
    e = regel["einsatz"]; gut = np.where(R, Z["abstand"], Z["nahe_hoch"]); w = einsatz(t, gut, e["gut"], e["schlecht"]); a = {}
    for n, m in F.items():
        x = t[m]; fest, lage = bilanz(x), bilanz(x, x.r * w[m]); mittel = float(w[m].mean())
        gleich = lage["summe_r"] * fest["rueckgang_r"] / lage["rueckgang_r"] if lage["rueckgang_r"] else None
        a[n] = dict(fest=fest, nach_lage=lage, einsatz_im_mittel=round(mittel, 3), mehr_als_gleich_viel_einsatz_r=round(float((x.r * (w[m] - mittel)).sum()), 3),
                    summe_r_bei_gleichem_rueckgang=round(gleich, 3) if gleich is not None else None)
    def gewinn(f, m, r):                                     # wie viel R je Fall das Verschieben des Einsatzes bringt
        g = np.where(m, e["gut"], e["schlecht"]); return ((g - g.mean(-1, keepdims=True)) * r).sum(-1)
    echt, zufall = 0., np.zeros(laeufe)
    for name, z in (("rueck", "abstand"), ("noise", "nahe_hoch")):
        f, m, misch, best = faktor[name]; q = ((f.abst > .03) if z == "abstand" else ((f.tief > -.05) & (f.tief < -.01))).to_numpy()
        echt += float(gewinn(f, q, f.r.to_numpy())); wahl = m[best.argmax(1)]; zufall += gewinn(f, wahl, misch)
    a["p"] = float((1 + (zufall >= echt - 1e-9).sum()) / (1 + laeufe))
    a["huerden"] = {"mehr_bei_gleichem_rueckgang_ab2022": (a["ab2022"]["summe_r_bei_gleichem_rueckgang"] or 0) >= e["mindestens_mal"] * a["ab2022"]["fest"]["summe_r"],
                    "vergleich_nicht_schlechter": a["vergleich"]["mehr_als_gleich_viel_einsatz_r"] > 0, "ungesehen_gleiche_richtung": a["ungesehen"]["mehr_als_gleich_viel_einsatz_r"] > 0}
    aus["einsatz_nach_lage"] = a
    ps = {k: v["p"] for k, v in aus.items()}; ordnung = sorted(ps, key=ps.get); weiter = True
    for i, k in enumerate(ordnung):
        weiter = weiter and ps[k] <= .05 / (len(ordnung) - i); v = aus[k]; v["holm"] = weiter; v["holm_noetig"] = round(.05 / (len(ordnung) - i), 4)
        v["bestanden"] = bool(weiter and all(v["huerden"].values()))
        v["kandidat"] = bool(not v["bestanden"] and weiter and all(h for n, h in v["huerden"].items() if n != "trades_100"))
    return aus


def main(argv) -> int:
    regel = yaml.safe_load(VORAB.read_text(encoding="utf-8"))["ruecksetzer_lagen"]; probe = "--probe" in argv
    t = trades()
    if probe:                                               # Ergebnisse durch erfundene ersetzt, nichts Echtes wird gezeigt
        rng = np.random.default_rng(0); t["r"] = rng.normal(.05, .4, len(t)); t["r_teuer"] = t.r - .01
        regel["zufall"]["laeufe"] = 500
    elif not siegel_ok() or regel["programm_sha256"] != sha(__file__):
        raise SystemExit("Kein gültiges Siegel, es wird nichts gerechnet.")
    aus = json.loads(json.dumps(rechne(t, regel), default=lambda x: x.item() if hasattr(x, "item") else str(x)))
    text = json.dumps(aus, ensure_ascii=False, indent=1)
    if not probe:
        (HIER / "ergebnis_ruecksetzer_lagen.json").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
