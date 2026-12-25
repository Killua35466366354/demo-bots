"""Rückblick für den Ausbruch aus dem 2-Std.-Band (suche/band2h_bot.py): dieselbe Regel wie im Bot auf alten Kursen, mit den Kosten und der
Trade-Rechnung der versiegelten Runden (suche/rueckblick.py). Der Spread wächst mit dem Kurs mit, sonst wären alte Jahre zu teuer.

Das ist kein versiegelter Test. Die Einstellungen je Markt stammen aus 2015 bis 2018 und 2022/23, die Art der Regel und die drei Märkte wurden nach
dem Blick auf 2024 bis 2026 ausgesucht. Der Zufallsvergleich verschiebt alle Trades um ganze Wochen, gleicher Wochentag und gleiche Uhrzeit.

    python -m suche.band2h_rueckblick <Arbeit> [<Ziel.csv>]

<Arbeit> ist der Ordner mit den Kursdateien aus suche/rueckblick_daten.py."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import band2h_bot as bb
from suche import beweiskraft as bk
from suche import rueckblick as rb
from suche.uebung_rueckblick import als_signale, stunden

SYM = {"US100": "NSXUSD", "US500": "SPXUSD", "USDJPY": "USDJPY"}
BIS = "2026-10-30T23:59"
ZEITRAEUME = {"2024 bis 10/2026": ("2024-01-01", "2026-11-01"), "2022/23": ("2022-01-01", "2024-01-01"),
              "06/2015 bis 2018": ("2015-06-01", "2019-01-01")}
SPAET = 0                              # Minuten nach dem Ende der Kerze. Der Bot kauft rund zwei Minuten danach


def markt(epic: str, arbeit: pathlib.Path, c: dict) -> rb.Markt:
    m = rb.Markt(SYM[epic], arbeit, c, BIS)
    m.sp = m.sp / float(np.median(m.c[m.t >= np.datetime64("2025-12-01")])) * m.o       # Spread von heute als Anteil am Kurs
    return m


def signale(epic: str, m: rb.Markt, w: dict, spaet: int = SPAET) -> list[dict]:
    """Die Signale des Bots als Einstiege der Rechnung, mit Tagestrend, Ziel und spätestem Ausstieg."""
    regel, st = w["maerkte"][epic], stunden(m)
    s = bb.signale(st, regel, w)
    if regel["trend"]:
        s = s[bb.tagestrend(st, s.index) == s["d"].to_numpy()]
    aus = als_signale(m, s, {"halte_min": regel["halte_std"] * 60}, spaet)
    return [{**x, "zd": regel["ziel_stops"] * x["sd"]} for x in aus]


def rechne(w: dict, maerkte: dict, c: dict, spaet: int = SPAET) -> pd.DataFrame:
    teile = [rb.echte_trades(m, signale(e, m, w, spaet), c).assign(markt=e) for e, m in maerkte.items()]
    return pd.concat(teile, ignore_index=True).sort_values("ein_utc", ignore_index=True)


def zufall(t: pd.DataFrame, maerkte: dict, c: dict, von: str, bis: str) -> dict:
    """Dieselben Trades um 1, 2, 3 ... Wochen verschoben (suche/beweiskraft.py), alle drei Märkte gleich weit."""
    summe = zahl = None
    for e, m in maerkte.items():
        x = t[t["markt"] == e]
        g = np.flatnonzero((m.tage[m.gi] >= np.datetime64(von)) & (m.tage[m.gi] < np.datetime64(bis)))
        a, b = int(g[0]), int(g[-1])
        s, n = bk.wochen_summen(m.tage[m.gi[a:b + 1]], m.tage[m.gi[x["g"].to_numpy()]],
                                lambda wahl, k, m=m, x=x, a=a, b=b: rb.zwillings_summen(m, x[wahl], a, b, np.array([k]), c)[0])
        summe, zahl = (s, n) if summe is None else (summe[:len(s)] + s[:len(summe)], zahl[:len(n)] + n[:len(zahl)])
    return bk.p_gleicher_wochentag(float(t["R"].sum()), len(t), summe, zahl)


def zahlen(t: pd.DataFrame, euro: float = 5.0) -> dict:
    r = t["R"].to_numpy()
    jahr = pd.DatetimeIndex(t["ein_utc"]).year
    mitte = len(r) // 2
    return {"trades": len(r), "gewinnfaktor": round(rb.pf(r), 2), "euro": round(r.sum() * euro), "kosten_1_5": round(rb.pf(t["R_robust"].to_numpy()), 2),
            "treffer": round(float((r > 0).mean()), 2), "haelften": [round(rb.pf(r[:mitte]), 2), round(rb.pf(r[mitte:]), 2)],
            "je_jahr": {int(j): round(r[jahr == j].sum() * euro) for j in sorted(set(jahr))},
            "je_markt": {e: [len(x), round(rb.pf(x["R"].to_numpy()), 2), round(x["R"].sum() * euro)] for e, x in t.groupby("markt")},
            "ohne_die_10_besten": round(np.sort(r)[:-10].sum() * euro),
            "rueckgang_r": round(float((np.maximum.accumulate(np.r_[0, r.cumsum()]) - np.r_[0, r.cumsum()]).max()), 1)}


def main(argv: list[str]) -> int:
    arbeit, c = pathlib.Path(argv[0]), rb.lade_vorab(pruefen=False)
    w = yaml.safe_load(bb.VORAB.read_text(encoding="utf-8"))["bot"]["werte"]
    maerkte = {e: markt(e, arbeit, c) for e in bb.BOT.maerkte}
    alle = {s: rechne(w, maerkte, c, s) for s in (0, 5, 15)}
    for name, (von, bis) in ZEITRAEUME.items():
        for spaet, t in alle.items():
            f = t[(t["ein_utc"] >= von) & (t["ein_utc"] < bis)]
            print(name, f"{spaet} Min. später", zahlen(f), flush=True)
            if spaet:
                continue
            kosten = float((f["R"] - f["R_robust"]).mean() * 2 + f["gebuehr_R"].mean())         # Spread und Rutschen, dazu die Gebühr über Nacht
            jahre = (pd.Timestamp(bis) - pd.Timestamp(von)).days / 365.25
            print("   Kosten je Trade", round(kosten, 3), "R, verdient", round((f["R"].mean() + kosten) / kosten, 1), "fach, Kosten-Zahl",
                  round(bk.kosten_zahl(kosten, len(f) / jahre, streuung=float(f["R"].std(ddof=1))), 2), "| Zufall", zufall(f, maerkte, c, von, bis))
    t = alle[0]
    if len(argv) > 1:
        t.to_csv(argv[1], index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
