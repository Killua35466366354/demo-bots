"""Rückblick für die fünf Übungs-Bots: dieselben Funktionen wie im Bot (suche/uebung_regeln.py) auf alten Kursen, gerechnet
mit den Kosten und der Trade-Rechnung der versiegelten Runden (suche/rueckblick.py).

Das ist kein versiegelter Test. Die Jahre 2024 bis 2026 waren für alle fünf Ideen schon angeschaut. Es zeigt nur, ob die
Fassung des Bots (Stundenkerzen, Kauf zum Markt einige Minuten später) ungefähr dasselbe verdient hätte wie die alte.

    python -m suche.uebung_rueckblick <Arbeit> [<Ziel.json>]

<Arbeit> ist der Ordner mit den Kursdateien aus suche/rueckblick_daten.py und suche/youtube_runde.py (baue_krypto).
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import neubau
from suche import rueckblick as rb
from suche import uebung_regeln as ur

COINBASE = pathlib.Path("/mnt/project-files/strategie-suche/daten/krypto/coinbase")
PRODUKT = {"BTCUSD": "BTC-USD", "ETHUSD": "ETH-USD"}
VON, BIS = "2024-01-01", "2026-10-30"
SPAET = (5, 15, 20)                    # Minuten nach dem Signal, die erste zählt, die anderen sind Auskunft
SPAET_HOCH15 = (5, 0, 10)              # diese Regel sieht alle 15 Minuten nach, darum zählt nur die Minute im Raster
KOSTEN = {"kosten": {"fester_spread": {"BTCUSD": 50.0, "ETHUSD": 1.75}}}


def stunden(m) -> pd.DataFrame:
    f = pd.DataFrame({"open": m.o, "high": m.h, "low": m.l, "close": m.c}, index=pd.DatetimeIndex(m.t))
    return f.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def als_signale(m, s: pd.DataFrame, p: dict, spaet: int) -> list[dict]:
    """Aus der Tabelle einer Regel die Signale der Rechnung: Einstieg in der ersten Kerze ab T plus `spaet` Minuten."""
    ab = s.index.values + np.timedelta64(spaet, "m")
    i = np.searchsorted(m.t, ab)
    ok = i < m.n - 1
    ok &= (m.t[np.minimum(i, m.n - 1)] - ab) <= np.timedelta64(30, "m")
    return [{"i0": int(a), "d": int(d), "sd": float(sd), "zd": 0.0, "t_max": np.datetime64(ur.ausstieg(t, p), "ns")}
            for a, d, sd, t in zip(i[ok], s["d"].to_numpy()[ok], s["sd"].to_numpy()[ok], s.index[ok])]


def hoch15(m, p: dict, spaet: int) -> list[dict]:
    """Jede Viertelstunde von p["von_std"] bis p["bis_std"] wie der Bot: Kurs jetzt gegen die Marke, Tief und Hoch der letzten Stunde."""
    st = stunden(m)
    mk = ur.marken(st, p)
    atr, trend = ur.vom_vortag(ur.tage(st, False), m.t)
    viertel = (m.t - np.timedelta64(spaet, "m")).astype("datetime64[m]").astype(np.int64) % 15 == 0
    tag = ur._ort(m.t, ur.ATHEN).normalize()
    kauf, verkauf = mk["kauf"].reindex(tag).to_numpy(), mk["verkauf"].reindex(tag).to_numpy()
    tief = pd.Series(m.l, index=pd.DatetimeIndex(m.t)).rolling("60min").min().shift(1).to_numpy()
    hoch = pd.Series(m.h, index=pd.DatetimeIndex(m.t)).rolling("60min").max().shift(1).to_numpy()
    d = np.where((tief < kauf) & (m.o >= kauf), 1, np.where((hoch > verkauf) & (m.o <= verkauf), -1, 0))
    ok = viertel & (d != 0) & ur.im_fenster(m.t, p) & ((trend == d) | (not p["trend"]))
    return [{"i0": int(i), "d": int(d[i]), "sd": p["stop_anteil"] * m.o[i], "zd": p["ziel_anteil"] * m.o[i],
             "t_max": np.datetime64(ur.ausstieg(pd.Timestamp(m.t[i]), p), "ns")} for i in np.flatnonzero(ok)]


def reihe(sym: str, arbeit: pathlib.Path) -> tuple[pd.Series, pd.Series]:
    """Schlusskurse je Stunde von Coinbase und Binance. Die Binance-Kerzen sind die Kursdatei selbst."""
    z = np.load(arbeit / f"{sym}.npz")
    b = pd.Series(z["c"].astype(float), index=pd.DatetimeIndex(z["t"])).resample("1h").last().dropna()
    d = pd.read_csv(COINBASE / f"{PRODUKT[sym]}-1h.csv.gz")
    return pd.Series(d["close"].to_numpy(float), index=pd.to_datetime(d["zeit_utc_s"], unit="s")), b


def signale(regel: str, sym: str, m, p: dict, arbeit: pathlib.Path, spaet: int) -> list[dict]:
    if regel == "hoch15":
        return hoch15(m, p, spaet)
    st = stunden(m)
    tg = ur.tage(st, sym != "XAUUSD")
    if regel == "schub":
        s = ur.schub(st, tg, p)
    elif regel == "band":
        s = ur.band(st, tg, p)
    elif regel == "aufschlag":
        s = ur.aufschlag(ur.aufschlag_z(*reihe(sym, arbeit), p), tg, p)
    elif regel == "vorbild":
        z = np.load(arbeit / "NSXUSD.npz")
        halb = pd.Series(z["c"].astype(float), index=pd.DatetimeIndex(z["t"])).resample("30min").last().dropna()
        halb.index += pd.Timedelta(minutes=30)
        t = pd.date_range(st.index[0].normalize(), st.index[-1].normalize(), freq="D") + pd.Timedelta(minutes=p["uhr_utc_min"])
        s = ur.gegen_vorbild(halb, tg, t, p)
    else:
        raise SystemExit(f"unbekannte Regel {regel}")
    return als_signale(m, s, p, spaet)


def rechne(b: dict, arbeit: pathlib.Path, spaet: int, maerkte: dict, c: dict) -> pd.DataFrame:
    teile = []
    for sym in b["maerkte"]:
        if sym not in maerkte:
            maerkte[sym] = neubau.markt(sym, arbeit, c, f"{BIS}T23:59")
        teile.append(rb.echte_trades(maerkte[sym], signale(b["regel"], sym, maerkte[sym], b["werte"], arbeit, spaet), c))
    return pd.concat(teile, ignore_index=True).sort_values("ein_utc").reset_index(drop=True)


def zahlen(w: pd.DataFrame, von: str = VON) -> dict:
    alt, w = w[w["tag"] < np.datetime64(von)], w[w["tag"] >= np.datetime64(von)]
    r, jahr = w["R"], pd.DatetimeIndex(w["tag"]).year

    def kurz(x):
        return [int(len(x)), None if not len(x) else round(float(rb.pf(x.to_numpy()) or 0), 2), round(float(x.sum()), 1)]
    return {"alle": kurz(r), "kosten_1_5": kurz(w["R_robust"]), "jahre": {int(j): kurz(r[jahr == j]) for j in sorted(set(jahr))},
            "kauf": kurz(r[w["richtung"] > 0]), "verkauf": kurz(r[w["richtung"] < 0]),
            "je_markt": {s: kurz(x["R"]) for s, x in w.groupby("markt")},
            "ohne_5_beste": kurz(r.sort_values()[:-5]), "laengste_minus": round(float((r.cumsum() - r.cumsum().cummax()).min()), 1),
            "vor_2024": kurz(alt["R"])}


def main(argv: list[str]) -> int:
    from suche import uebung_bots
    arbeit, c, maerkte, aus = pathlib.Path(argv[0]), neubau.cfg_kurse(KOSTEN), {}, {}
    for bot in uebung_bots.BOTS:
        b = yaml.safe_load(bot.vorab.read_text(encoding="utf-8"))["bot"]
        b["maerkte"] = ["XAUUSD" if s == "GOLD" else s for s in b["maerkte"]]
        aus[bot.bot_id] = {f"{s}_min": zahlen(rechne(b, arbeit, s, maerkte, c))
                           for s in (SPAET_HOCH15 if bot.regel == "hoch15" else SPAET)}
        print(bot.bot_id, json.dumps(aus[bot.bot_id], ensure_ascii=False), flush=True)
    if len(argv) > 1:
        pathlib.Path(argv[1]).write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
