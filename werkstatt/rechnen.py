"""Rechnet den ganzen Baukasten auf Kursen und legt je Fassung, Jahr und Woche ab, was sie gebracht hat.

    python -m werkstatt.rechnen <Ziel.npz> [--saat N] [--bis 2026-10-31] [--maerkte NSXUSD,SPXUSD]

Mit --saat auf einem erfundenen Markt ohne Vorteil. Kerzen und Spread kommen aus dem Projektordner (suche/kurse.py, suche/rueckblick_daten.py).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import os
import pathlib
import tempfile

import numpy as np
import pandas as pd

from suche import kurse
from suche.rueckblick_daten import spread_profil
from werkstatt import baukasten as bk
from werkstatt.speicher import kosten_faktor

VON, BIS = "2015-01-01", "2026-10-31"
DAX_LOCH = (pd.Timestamp("2020-06-15"), pd.Timestamp("2024-01-15"))      # falsche Datei und Anlauf danach
MONTAG0 = np.datetime64("2014-12-29T00:00", "m").astype(np.int64)
WOCHE = 7 * 1440


def _mit_monaten(sym: str) -> str | None:
    """Hängt neue Monatsdateien (vom Schatten-Labor am 4. des Monats) an die Grunddatei, in einem eigenen Ordner."""
    monate = sorted((kurse.ORDNER / "monate").glob(f"{sym}_5min_20??-??.csv.gz"))
    if not monate:
        return None
    ziel = pathlib.Path(tempfile.gettempdir()) / "werkstatt-kurse" / monate[-1].name.split("_")[-1].split(".")[0]
    datei = ziel / f"{sym}_5min.csv.gz"
    if not datei.exists():
        ziel.mkdir(parents=True, exist_ok=True)
        teile = [pd.read_csv(x, index_col=0, parse_dates=True) for x in (kurse.ORDNER / datei.name, *monate)]
        d = pd.concat(teile)
        neu = datei.with_name(f"{sym}.{os.getpid()}.csv.gz")
        d[~d.index.duplicated(keep="first")].sort_index().to_csv(neu, index_label="utc", compression={"method": "gzip", "compresslevel": 1})
        neu.replace(datei)
    return str(ziel)


def lade_markt(sym: str, bis: str = BIS, saat: int | None = None, live_kosten: bool = True) -> bk.Markt:
    """Ein Markt mit Kerzen ab 2015. Mit `live_kosten` gelten die echten Spannen der letzten fünf Monate, wenn sie größer sind."""
    d = kurse.lade(sym, VON, bis, ordner=_mit_monaten(sym) if bis > BIS else None)
    heute = float(d["close"][d.index >= d.index[-1] - pd.Timedelta(days=330)].median())
    profil = spread_profil(bk.MAERKTE[sym])
    if live_kosten:
        profil = profil * kosten_faktor(bk.MAERKTE[sym], float(np.median(profil)) / heute * 100)
    return bk.Markt(sym, d, profil, heute, saat)


def ein_markt(sym: str, bis: str, saat: int | None, live_kosten: bool = False) -> dict:
    m = lade_markt(sym, bis, saat, live_kosten)
    teile = {k: [] for k in ("nr", "ein", "aus", "d", "r", "kosten")}
    loch = [int(np.datetime64(x, "m").astype(np.int64)) for x in DAX_LOCH]
    for i, f in enumerate(bk.alle_fassungen((sym,))):
        x = bk.trades(m, f)
        ok = np.ones(len(x["r"]), bool)
        if sym == "GRXEUR":
            ok = (x["aus"] < loch[0]) | (x["ein"] >= loch[1])
        ok &= x["aus"] < m.t[-1]                          # was am Ende der Kurse noch offen ist, zählt nicht
        teile["nr"].append(np.full(int(ok.sum()), i, np.int32))
        teile["ein"].append((x["ein"][ok]).astype(np.int32))
        teile["aus"].append((x["aus"][ok]).astype(np.int32))
        teile["d"].append(x["d"][ok])
        teile["r"].append(x["r"][ok].astype(np.float32))
        teile["kosten"].append(x["kosten"][ok].astype(np.float32))
    return {k: np.concatenate(v) for k, v in teile.items()}


def alles(bis: str = BIS, saat: int | None = None, maerkte=tuple(bk.MAERKTE), kerne: int = 3, live_kosten: bool = False) -> dict:
    """Alle Trades aller Fassungen. `nr` ist die Stelle in alle_fassungen(maerkte)."""
    with cf.ProcessPoolExecutor(kerne) as ex:
        teile = list(ex.map(ein_markt, maerkte, [bis] * len(maerkte), [saat] * len(maerkte), [live_kosten] * len(maerkte)))
    ab = 0
    for sym, t in zip(maerkte, teile):
        t["nr"] = t["nr"] + ab
        ab += len(bk.alle_fassungen((sym,)))
    return {k: np.concatenate([t[k] for t in teile]) for k in teile[0]}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("ziel")
    p.add_argument("--saat", type=int)
    p.add_argument("--bis", default=BIS)
    p.add_argument("--maerkte", default=",".join(bk.MAERKTE))
    p.add_argument("--live-kosten", action="store_true")
    a = p.parse_args()
    maerkte = tuple(a.maerkte.split(","))
    t = alles(a.bis, a.saat, maerkte, live_kosten=a.live_kosten)
    pathlib.Path(a.ziel).parent.mkdir(parents=True, exist_ok=True)
    np.savez(a.ziel, maerkte=np.array(maerkte), **t)
    print(f"{len(t['r'])} Trades, {len(np.unique(t['nr']))} Fassungen, {a.ziel}", flush=True)


if __name__ == "__main__":
    main()
