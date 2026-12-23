"""Aussteige-Buch: Kirons Hand, der Bot allein und der Live-Checker nebeneinander (suche/VORAB_aussteige_buch.yaml).

Nur eine Zählung. Sendet nichts an den Broker und ändert kein Journal. Der Ordner liegt im Projekt, nicht im Repo.

python -m suche.aussteige_buch <ordner> --kurse              5-Minuten-Kerzen holen und anhängen
python -m suche.aussteige_buch <ordner> --naechster [<weltstand>]   den nächsten offenen Blick zeigen
python -m suche.aussteige_buch <ordner> --antwort <zeit> <weiter|dreht> <bleiben|raus> "<ein Satz>" [--gesehen]
python -m suche.aussteige_buch <ordner> --stand              die drei Spalten in R und Euro
"""
from __future__ import annotations

import json
import pathlib
import sys
import urllib.request
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

from suche import vergleich as vg
from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_aussteige_buch.yaml"
KEY = "VORAB_aussteige_buch sha256 "
CFG = yaml.safe_load(VORAB.read_text(encoding="utf-8"))["aussteige_buch"]
BOT = ROOT / "journal" / "pine-k5"
SYMBOLE = {"gold": "GC=F", "sp500": "ES=F", "dollar": "DX-Y.NYB"}
SCHRITT_R = 0.05                                    # kleinere Schritte schickt der Bot nicht (gold/pine5m_bot.py)
KERZE, STUNDE = pd.Timedelta(minutes=5), pd.Timedelta(hours=1)


def zeilen(p: pathlib.Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def lade(ordner: pathlib.Path, name: str) -> pd.DataFrame:
    p = ordner / f"kurse_{name}.csv"
    if not p.exists():
        return pd.DataFrame(columns=["open", "high", "low", "close"], index=pd.DatetimeIndex([], name="utc"), dtype=float)
    return pd.read_csv(p, parse_dates=["utc"], index_col="utc")


def verbinde(alt: pd.DataFrame, neu: pd.DataFrame) -> pd.DataFrame:
    """Neue Kerzen kommen dazu, alte bleiben, wie sie einmal gespeichert wurden."""
    d = pd.concat([alt, neu]) if len(alt) else neu
    return d[~d.index.duplicated(keep="first")].sort_index()


def hole(ordner: pathlib.Path) -> None:
    for name, sym in SYMBOLE.items():
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=5m&range=1mo"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as a:
            r = json.load(a)["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")},
                         index=pd.DatetimeIndex(pd.to_datetime(r["timestamp"], unit="s"), name="utc")).dropna()
        d = d[(d.index.minute % 5 == 0) & (d.index.second == 0) & (d.index + KERZE <= pd.Timestamp.now("UTC").tz_localize(None))]
        alles = verbinde(lade(ordner, name), d)
        alles.to_csv(ordner / f"kurse_{name}.csv")
        print(name, len(alles), "Kerzen bis", alles.index[-1])


def zu(k: pd.DataFrame, t: pd.Timestamp) -> float:
    """Letzter bekannter Schlusskurs zum Zeitpunkt t (nur fertige Kerzen)."""
    n = k.index.searchsorted(t - KERZE, side="right")
    return float(k["close"].iloc[n - 1]) if n else float("nan")


def wert(x: dict, kurs: float) -> float:
    return (x["d"] * (kurs + x["schub"] - x["entry"]) - CFG["spanne"]) / x["dist"]


def abfaenger(x: dict, g: pd.DataFrame) -> tuple[pd.Timestamp | None, float | None]:
    """Der Bot allein: ab der 4. Stunde ein Stop 0,5 R hinter dem besten Schlusskurs (5-Minuten-Kerzen)."""
    best = stop = None
    ab = x["ein"] + 4 * STUNDE
    for t, k in g[g.index >= ab.floor("5min")].iterrows():
        o, w = k["open"] + x["schub"], (k["low"] if x["d"] == 1 else k["high"]) + x["schub"]
        if stop is not None and x["d"] * ((o if x["d"] * (o - stop) <= 0 else w) - stop) <= 0:
            kurs = o if x["d"] * (o - stop) <= 0 else stop
            return t + KERZE, (x["d"] * (kurs - x["entry"]) - CFG["spanne"]) / x["dist"]
        c = k["close"] + x["schub"]
        best = c if best is None or x["d"] * (c - best) > 0 else best
        neu = best - x["d"] * 0.5 * x["dist"]
        stop = neu if stop is None or x["d"] * (neu - stop) >= SCHRITT_R * x["dist"] else stop
    return None, None


def buch(trades: list[dict], hand: list[dict], g: pd.DataFrame, grenze: pd.Timestamp) -> tuple[list[dict], pd.Timestamp]:
    """Alle gezählten Trades in der Welt "Bot allein" und der Moment, bis zu dem sie feststehen."""
    ids, aus = {t["dealId"] for t in hand}, []
    for t in sorted(trades, key=lambda t: t["opened_utc"]):
        ein = pd.Timestamp(t["opened_utc"])
        if t["opened_utc"] < CFG["start"] or t.get("r") is None:
            continue
        x = {"id": t["dealId"], "d": int(t["richtung"]), "entry": float(t["entry"]), "dist": float(t["dist"]), "ein": ein,
             "schub": float(t["entry"]) - zu(g, ein), "r_kiron": float(t["r"]), "hand": t["dealId"] in ids,
             "euro_je_r": float(t["pnl_eur"]) / float(t["r"]) if t["r"] else 0.0}
        if x["hand"]:
            x["ende"], x["r_bot"] = abfaenger(x, g)
            if x["ende"] is None:                      # der Abfänger wäre noch offen, der Trade wartet
                grenze = min(grenze, ein)
                continue
        else:
            x["ende"], x["r_bot"] = pd.Timestamp(t["closed_utc"]), float(t["r"])
        aus.append(x)
    return [x for x in aus if x["ein"] < grenze], grenze


def blicke(g: pd.DataFrame, grenze: pd.Timestamp) -> pd.DatetimeIndex:
    b = pd.date_range(pd.Timestamp(CFG["start"]).ceil("h"), grenze, freq="h", inclusive="left").tz_localize("UTC")
    b = b.tz_convert("Europe/Berlin")
    b = b[(b.hour >= 8) & (b.hour <= 22) & (b.weekday < 5)].tz_convert("UTC").tz_localize(None)
    n = g.index.searchsorted(b - KERZE, side="right")   # nur wenn der Markt offen ist (letzte Kerze höchstens 15 Min. alt)
    alt = [g.index[j - 1] >= t - 4 * KERZE if j else False for t, j in zip(b, n)]
    return b[np.array(alt, dtype=bool)]


def spiele(tr: list[dict], g: pd.DataFrame, grenze: pd.Timestamp, antworten: dict[str, dict]) -> tuple[list[dict], dict | None]:
    """Geht alle Blicke der Reihe nach durch. Gibt die beantworteten und den ersten ohne Antwort zurück."""
    for x in tr:
        x["r_checker"], x["zu_checker"] = x["r_bot"], x["ende"]
    fertig = []
    for t in blicke(g, grenze):
        da = [x for x in tr if x["ein"] <= t < x["zu_checker"]]
        kurs = zu(g, t)
        w = [wert(x, kurs) for x in da]
        if not da or sum(w) < CFG["genug_r"]:
            continue
        alt = sum(wert(x, zu(g, t - STUNDE)) for x in da if x["ein"] <= t - STUNDE)
        b = {"zeit": t.strftime("%Y-%m-%dT%H:%M"), "summe_r": round(sum(w), 2), "sicher": bool(sum(w) - alt >= CFG["anstieg_r"]),
             "vor_60_min_r": round(alt, 2), "trades": [{"seite": "Kauf" if x["d"] == 1 else "Verkauf", "r": round(y, 2),
                                                         "stunden": round((t - x["ein"]) / STUNDE, 1)} for x, y in zip(da, w)]}
        a = antworten.get(b["zeit"])
        if a is None:
            return fertig, b
        raus = b["sicher"] + (a["richtung"] == "dreht") + (a["news"] == "raus") >= 2
        k = g.index.searchsorted(t)
        if raus and k < len(g):
            for x, y in zip(da, w):
                if y > 0 and x["zu_checker"] > g.index[k]:
                    x["r_checker"], x["zu_checker"] = wert(x, float(g["open"].iloc[k])), g.index[k]
        fertig.append({**b, **a, "raus": bool(raus)})
    return fertig, None


def phasen(fertig: list[dict]) -> int:
    z = pd.Series(pd.to_datetime([b["zeit"] for b in fertig]))
    return int(((z.diff() > 3 * STUNDE) | (z.dt.date != z.shift().dt.date)).sum()) if len(z) else 0


def lagebild(b: dict, ordner: pathlib.Path, weltstand: pathlib.Path | None) -> dict:
    t, aus = pd.Timestamp(b["zeit"]), dict(b)
    aus["berlin"] = t.tz_localize("UTC").tz_convert("Europe/Berlin").strftime("%a %d.%m. %H:%M")
    for name in SYMBOLE:
        k = lade(ordner, name)
        jetzt = zu(k, t)
        aus[name] = {"kurs": round(jetzt, 2), **{f"{n}_pct": round((jetzt / zu(k, t - pd.Timedelta(minutes=m)) - 1) * 100, 2)
                                                 for n, m in (("15_min", 15), ("1_std", 60), ("4_std", 240), ("24_std", 1440))}}
    g = lade(ordner, "gold")
    aus["gold_je_stunde"] = [round(zu(g, t - i * STUNDE), 1) for i in range(12, -1, -1)]
    if weltstand:
        da = []
        for p in weltstand.glob("20*.json"):           # nur Ausgaben, die zu diesem Zeitpunkt schon fertig waren
            d = json.loads(p.read_text(encoding="utf-8"))
            z = pd.Timestamp(d["zeit"]).tz_convert("UTC").tz_localize(None)
            if z <= t:
                da.append((z, d))
        if da:
            z, d = max(da, key=lambda y: y[0])
            ev = [(pd.Timestamp(e["utc"]).tz_convert("UTC").tz_localize(None), e) for e in d["termine"]]
            aus["weltblatt"] = {"alter_std": round((t - z) / STUNDE, 1), "neu": d["teile"]["Gold"]["neu"],
                                "schwellen": d["teile"]["Gold"]["schwellen"],
                                "termine_24_std": [f"in {(z2 - t) / STUNDE:.1f} Std. {e['land']} {e['titel']}" for z2, e in ev
                                                   if t < z2 <= t + 24 * STUNDE]}
    return aus


def vorzeichen_p(tage: list, delta: list[float]) -> float:
    s = pd.Series(delta).groupby(pd.Index(tage)).sum().to_numpy() if delta else np.array([])
    s, u = s[s != 0], CFG["urteil"]
    if not len(s):
        return 1.0
    sim = np.random.default_rng(u["saat"]).choice(np.array([-1.0, 1.0]), size=(u["laeufe"], len(s))) @ s
    return float((1 + (sim >= s.sum() - 1e-12).sum()) / (u["laeufe"] + 1))


def stand(tr: list[dict], fertig: list[dict]) -> dict:
    u, gesehen = CFG["urteil"], {b["zeit"][:10] for b in fertig if b.get("gesehen")}
    n = phasen([b for b in fertig if b["zeit"][:10] not in gesehen])
    aus = {"trades": len(tr), "blicke": len(fertig), "phasen": n, "urteil_ab_phasen": u["phasen"],
           "checker_raus": sum(b["raus"] for b in fertig), "kirons_hand": sum(x["hand"] for x in tr)}
    for s in ("kiron", "bot", "checker"):
        aus[s] = {"r": round(float(sum(x[f"r_{s}"] for x in tr)), 2),
                  "euro": round(float(sum(x[f"r_{s}"] * x["euro_je_r"] for x in tr)), 2)}
    if n >= u["phasen"]:                               # vorher gibt es keine Wahrscheinlichkeit, nur den Zwischenstand
        y = [x for x in tr if x["zu_checker"].strftime("%Y-%m-%d") not in gesehen]
        for s in ("checker", "kiron"):
            aus[f"p_{s}_gegen_bot"] = round(vorzeichen_p([x["zu_checker" if s == "checker" else "ein"].date() for x in y],
                                                         [x[f"r_{s}"] - x["r_bot"] for x in y]), 4)
    return aus


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 0
    if last_value(journal_lines(), KEY) != sha256_text(VORAB.read_text(encoding="utf-8")):
        raise SystemExit("VORAB_aussteige_buch.yaml passt nicht zur Prüfsumme im Protokoll.")
    ordner, was = pathlib.Path(argv[0]), argv[1]
    if was == "--kurse":
        hole(ordner)
        return 0
    g, datei = lade(ordner, "gold"), ordner / "antworten.jsonl"
    if g.empty:
        raise SystemExit("Erst die Kurse holen (--kurse).")
    rh = vg.regel_hand()
    if rh is None:
        raise SystemExit("Die Regel für Hand-Ausstiege ist nicht versiegelt lesbar.")
    trades = zeilen(BOT / "trades.jsonl")
    _, hand = vg.ohne_hand(trades, rh, BOT / "log.jsonl")
    st = json.loads((BOT / "state.json").read_text(encoding="utf-8"))
    ende = min([g.index[-1], pd.Timestamp(st["stand"]), *[pd.Timestamp(x["opened_utc"]) for x in st["offen"]]])
    tr, grenze = buch(trades, hand, g, ende)
    antworten = {a["zeit"]: a for a in zeilen(datei)}
    fertig, offen = spiele(tr, g, grenze, antworten)
    if was == "--naechster":
        ws = pathlib.Path(argv[2]) if len(argv) > 2 else None
        print(json.dumps(lagebild(offen, ordner, ws), ensure_ascii=False, indent=1) if offen else "Kein offener Blick.")
    elif was == "--antwort":
        zeit, richtung, news, satz = argv[2:6]
        if offen is None or zeit != offen["zeit"]:
            raise SystemExit("Diese Antwort passt nicht zum nächsten offenen Blick.")
        if richtung not in ("weiter", "dreht") or news not in ("bleiben", "raus"):
            raise SystemExit("Erlaubt sind weiter oder dreht und bleiben oder raus.")
        a = {"zeit": zeit, "richtung": richtung, "news": news, "satz": satz, "gesehen": "--gesehen" in argv,
             "gespeichert": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        with open(datei, "a", encoding="utf-8") as f:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
        print("gespeichert", zeit)
    elif was == "--stand":
        if offen is not None:
            raise SystemExit("Es gibt noch einen offenen Blick. Erst antworten, dann den Stand ansehen.")
        print(json.dumps(stand(tr, fertig), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
