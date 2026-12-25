"""Trades andersherum handeln und nach einer oder vier Stunden raus (VORAB_umdrehen_stunde.yaml).

Kirons Auftrag vom 25.12.2026, 17:56 UTC. Zwei Wege: gleich beim Einstieg das Gegenteil handeln (E), oder erst nach einer Stunde, wenn der Trade dann
im Minus steht (H). Kein Bot, keine Order.

    python3 -m suche.umdrehen_stunde probe      # sieht eine Entscheidung in die Zukunft?
    python3 -m suche.umdrehen_stunde rechnen    # Lernjahre als Auskunft, 01/2024 bis 10/2026 als Urteil, nur einmal und erst nach dem Siegel
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from suche import beweiskraft
from suche.umdrehen_wahl import ENDE, HALB, LERNJAHRE, SATZ, START, ZIEL, Markt, lade, p_wochen, pf

STUNDE = np.timedelta64(1, "h")
FENSTER = 50                                    # vier Stunden sind höchstens 48 Kerzen
AUSSTIEGE = ("1h", "4h", "1h_oder_4h")          # nach 1 Stunde, nach 4 Stunden, nach 1 Stunde nur im Plus und sonst nach 4
WARTEN = {"E": 0, "H": 2}                       # E: erste Kerze nach dem Einstieg, H: rund zehn Minuten nach der vollen Stunde


def laeufe(M: Markt, i: np.ndarray, f: np.ndarray, sd: np.ndarray, faktor: float = 1.0) -> np.ndarray:
    """R der umgedrehten Trades ab Eröffnung der Kerzen i, eine Spalte je Ausstieg. Stop ein Stop-Abstand, er gilt schon in der Einstiegskerze."""
    i = np.minimum(i, len(M.T) - FENSTER - 1)
    e, reihe = M.o[i], np.arange(len(i))
    W = i[:, None] + np.arange(FENSTER)
    schlecht = np.where(f[:, None] > 0, M.l[W], -M.h[W])
    stop = f * e - sd
    trifft = schlecht <= stop[:, None]
    fiel = np.where(trifft.any(axis=1), trifft.argmax(axis=1), FENSTER)
    satz = np.where(f > 0, *SATZ.get(M.name, (6.5, 2.0))) / 100 / 365 * e * faktor
    aus = []
    for h in (1, 4):
        k = np.clip(np.searchsorted(M.T, M.T[i] + h * STUNDE) - i, 1, FENSTER - 1)
        am_stop = fiel < k
        q = np.where(am_stop, np.minimum(fiel, FENSTER - 1), k)
        offen = f * M.o[i + q]
        kurs = np.where(am_stop, np.where(q > 0, np.minimum(stop, offen), stop), offen)
        aus.append((kurs - f * e - M.spanne(1.0) * (e if M.name == "GOLD" else 1.0) * faktor - satz * (M.tag[i + q] - M.tag[i])) / sd)
    eins, vier = aus
    return np.column_stack([eins, vier, np.where(eins > 0, eins, vier)])[reihe]


def anlaesse(t: pd.DataFrame, K: dict[str, Markt]) -> pd.DataFrame:
    """Je Trade die Kerze für E und, wenn er nach einer Stunde noch offen und im Minus ist, die Kerze für H. stand ist R nach einer Stunde."""
    t = t.assign(iE=-1, iH=-1, stand=np.nan)
    for m, x in t.groupby("markt"):
        M, ein = K[m], x.ein.to_numpy("datetime64[ns]")
        a = np.searchsorted(M.T, ein, "right")
        j = np.searchsorted(M.T, ein + STUNDE)                                       # erste Kerze nach der vollen Stunde
        gut = (j > a) & (j + WARTEN["H"] + FENSTER + 1 < len(M.T))
        stand, offen = np.full(len(x), np.nan), np.zeros(len(x), bool)
        for n, (d, sd, e, aus) in enumerate(zip(x.d, x.sd, x.e, x.aus.to_numpy("datetime64[ns]"))):
            if not gut[n]:
                continue
            tief = d * ((M.l if d > 0 else M.h)[a[n]:j[n]] - e).min() if d > 0 else -(M.h[a[n]:j[n]] - e).max() - M.spanne(e)
            stand[n] = (d * (M.c[j[n] - 1] - e) - M.spanne(e)) / sd
            offen[n] = aus > M.T[j[n] - 1] and tief > -sd
        t.loc[x.index, "iE"] = np.where(a + FENSTER + 1 < len(M.T), a, -1)
        t.loc[x.index, "iH"] = np.where(offen & (stand < 0), j, -1)
        t.loc[x.index, "stand"] = stand
    return t


def umgedreht(t: pd.DataFrame, K: dict[str, Markt], weg: str, warten: int | None = None, faktor: float = 1.0) -> pd.DataFrame:
    x = t[t["i" + weg] >= 0]
    teile = []
    for m, y in x.groupby("markt"):
        M, i = K[m], y["i" + weg].to_numpy() + (WARTEN[weg] if warten is None else warten)
        r = laeufe(M, i, -y.d.to_numpy(), y.sd.to_numpy(), faktor)
        teile.append(y.assign(zeit=M.T[np.minimum(i, len(M.T) - 1)], i=i, **{a: r[:, n] for n, a in enumerate(AUSSTIEGE)}))
    return pd.concat(teile).sort_index()


def p_wochentag(q: pd.DataFrame, K: dict[str, Markt], von, bis) -> dict[str, dict]:
    """Derselbe umgedrehte Trade um ganze Wochen verschoben: gleicher Markt, Wochentag, Uhrzeit, Richtung und relativer Stop-Abstand."""
    n = (np.datetime64(bis, "D") - np.datetime64(von, "D")).astype(int) // 7 - 2
    summen, anzahl = np.zeros((3, n)), np.zeros(n)
    for m, x in q.groupby("markt"):
        M = K[m]
        tage = np.unique(M.T[(M.T >= np.datetime64(von)) & (M.T < np.datetime64(bis))].astype("datetime64[D]"))
        z = x.zeit.to_numpy("datetime64[ns]")
        tag, f, sdp = z.astype("datetime64[D]"), -x.d.to_numpy(), (x.sd / x.e).to_numpy()
        platz, merk = np.searchsorted(tage, tag), {}

        def summe(spalte):
            def s(wahl, k):
                if k not in merk:
                    i = M.T.searchsorted(z + (tage[(platz + k) % len(tage)] - tag).astype("timedelta64[ns]"))
                    i = np.minimum(i, len(M.T) - FENSTER - 2)
                    merk[k] = laeufe(M, i, f, sdp * M.o[i])
                return float(merk[k][wahl, spalte].sum())
            return s
        for a in range(3):
            w, b = beweiskraft.wochen_summen(tage, tag, summe(a))
            summen[a] += w[:n]
        anzahl += b[:n]
    return {a: beweiskraft.p_gleicher_wochentag(float(q[a].sum()), len(q), summen[j], anzahl) for j, a in enumerate(AUSSTIEGE)}


def rechnen() -> dict:
    t, K = lade()
    t = anlaesse(t, K)
    aus = {}
    for zeit, tt in {"lernjahre": t[t.ein.dt.year.isin(LERNJAHRE)], "urteil": t[(t.ein >= START) & (t.ein < ENDE)]}.items():
        aus[zeit] = {"trades": len(tt), "summe_bots": round(float(tt.r.sum()), 1), "nach_1h_im_minus": int((tt.iH >= 0).sum())}
        for weg in ("E", "H"):
            q, ohne, teuer = (umgedreht(tt, K, weg, faktor=k) for k in (1.0, 0.0, 1.5))
            spaet = {5 * n: umgedreht(tt, K, weg, warten=n) for n in (0, 1, 2, 3, 6, 12)}
            tag = p_wochentag(q, K, START, ENDE) if zeit == "urteil" else {}
            for a in AUSSTIEGE:
                r, z = q[a], pd.DatetimeIndex(q.zeit)
                y = {"trades": len(q), "summe_r": round(float(r.sum()), 1), "je_trade": round(float(r.mean()), 3), "gewinnfaktor": pf(r), "treffer": round(float((r > 0).mean()), 2),
                     "ohne_kosten_r": round(float(ohne[a].sum()), 1), "pf_kosten_1_5": pf(teuer[a]), "je_jahr": {int(j): round(float(v), 1) for j, v in r.groupby(z.year).sum().items()},
                     "je_bot": {b: [len(v), round(float(v.sum()), 1)] for b, v in r.groupby(q.bot)}, "verspaetung_r": {n: round(float(s[a].sum()), 1) for n, s in spaet.items()},
                     "p": p_wochen(q.assign(r=r))}
                if zeit == "urteil":
                    h = r[z < HALB], r[z >= HALB], r[z.year == 2026]
                    y["haelften_und_2026"], y["gleicher_wochentag"] = [[len(i), round(float(i.sum()), 1), pf(i)] for i in h], tag[a]
                aus[zeit][f"{weg}_{a}"] = y
            q.drop(columns=["i"]).to_csv(ZIEL / f"stunde_{zeit}_{weg}.csv.gz", index=False)
    u = aus["urteil"]
    namen = [f"{w}_{a}" for w in ("E", "H") for a in AUSSTIEGE]
    for n, h in beweiskraft.holm({n: u[n]["p"] for n in namen}).items():
        y = u[n]
        y["holm"] = h
        y["bestanden"] = bool(y["trades"] >= 100 and y["gewinnfaktor"] >= 1.2 and y["pf_kosten_1_5"] >= 1.0 and min(x[2] for x in y["haelften_und_2026"]) > 1.0
                              and h["bestanden"] and y["gleicher_wochentag"]["p"] <= 0.05)
    return aus


def probe() -> int:
    """Kurse nach einem Stichtag werden durch andere ersetzt. Entscheidungen und fertige Trades davor müssen gleich bleiben."""
    t, K = lade()
    t = t[t.ein.dt.year.isin(LERNJAHRE)]
    alt, anders, rng = anlaesse(t, K), 0, np.random.default_rng(5)
    fertig = {w: umgedreht(alt, K, w) for w in ("E", "H")}
    for tag in (pd.Timestamp(x) for x in ("2015-09-16 13:05", "2016-11-09 04:35", "2018-02-06 15:20", "2022-06-15 18:10", "2023-03-13 08:55", "2023-11-14 13:40")):
        K2 = {}
        for m, M in K.items():
            n = M.T.searchsorted(np.datetime64(tag))
            k = pd.DataFrame({"open": M.o, "high": M.h, "low": M.l, "close": M.c}, index=pd.DatetimeIndex(M.T))
            k.iloc[n:] = k.iloc[n:].to_numpy() * (1 + 0.03 * np.cumsum(rng.normal(size=(len(k) - n, 1)), axis=0) / 50)
            K2[m] = Markt(m, k)
        neu = anlaesse(t, K2)
        frueh = t.ein < tag - pd.Timedelta(hours=1, minutes=5)
        anders += int((neu.iH[frueh] != alt.iH[frueh]).sum())
        for w in ("E", "H"):
            q, r = umgedreht(neu, K2, w), fertig[w]
            g = r.index[r.zeit < tag - pd.Timedelta(hours=80)].intersection(q.index)
            anders += int((~np.isclose(q.loc[g, list(AUSSTIEGE)], r.loc[g, list(AUSSTIEGE)])).sum())
    print("Werte, die sich durch spätere Kurse ändern:", anders)
    return anders


def main(was: str) -> None:
    if was == "probe":
        sys.exit(1 if probe() else 0)
    aus = rechnen()
    (ZIEL / "stunde.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8")
    for zeit, x in aus.items():
        print(zeit, {k: v for k, v in x.items() if not isinstance(v, dict)})
        for n, y in x.items():
            if isinstance(y, dict):
                print(" ", n, {k: v for k, v in y.items() if k not in ("je_bot",)})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "probe")
