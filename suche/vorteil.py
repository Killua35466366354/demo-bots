"""Vorteils-Wächter: merkt, wenn ein Bot auf Demo die Trades nicht mehr so gewinnt wie im Rückblick. NUR ANZEIGE, keine Order.

Kirons Worte vom 26.12.2026 08:36 UTC: "eine Art von System dann auch einrichten, das [...] darauf achtet, wenn irgendwelche Strategien aber auch
anfangen zu zufällig zu werden und ihre Profitabilität oder ihre Wahrscheinlichkeit verlieren. [...] wenn sie unter 1,0 gehen, dann musst du
irgendwie eine Art von Sicherheit haben, wenn du sie nochmal verwenden wollen würdest, dass sie wieder hoch auf 1,0 gehen oder dass es irgendeine
bestimmte Zeit gibt". Regeln und Linien: suche/VORAB_vorteil.yaml (versiegelt). Er liest nur das Journal über suche/vergleich.py, sendet nichts,
und kein Bot richtet sich nach ihm.

So zählt er je Bot: Fehlsumme = min(0, Fehlsumme + R des Trades - k). k ist das halbe Mittel aus dem Rückblick, denn halb so gut ist das, was wir
erwarten. Läuft ein Bot so weiter, bleibt die Fehlsumme klein. Fällt sie bis zur Linie h, bekommt er die Marke "lässt nach". Die Linie liegt so,
dass ein Bot, der halb so gut ist wie im Rückblick, sie im ersten Jahr nur in 10 von 100 Fällen trifft. Dasselbe rechnet er für alle Bots
zusammen, dort fällt ein verlorener Vorteil viel schneller auf als bei einem einzelnen.

Dazu zeigt er, wie lange ein Bot schon nichts mehr gehandelt hat. Ist das länger als jede Pause im Rückblick (suche/vorteil_pausen.json), steht
"handelt nicht" im Bericht. So fällt auch ein Fehler auf, für den noch niemand eine Meldung geschrieben hat (`suche/wache.py` kennt nur
bekannte Gründe). Auch das ist nur Anzeige und keine Regel.

    python -m suche.vorteil                      # Stand anzeigen
    python -m suche.vorteil --schreiben          # dazu journal/vorteil.json und journal/vorteil.md
    python -m suche.vorteil linie <trades.csv>   # Linie für neue Bots aus Rückblick-Trades (Spalten bot, ein, r)"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
J = ROOT / "journal"
VORAB = ROOT / "suche" / "VORAB_vorteil.yaml"
KEY = "VORAB_vorteil sha256 "
PAUSEN = ROOT / "suche" / "vorteil_pausen.json"


# ---------------------------------------------------------------------------------------------------------------------
# Zählen

def verlauf(werte: list[tuple], k: float, h: float, zurueck: dict, jetzt: pd.Timestamp | None = None) -> dict:
    """Fehlsumme und Marke nach allen Trades. werte: (Schlusszeit, R) in der Reihenfolge der Schlüsse. Ist die Marke gesetzt, zählt der Bot ab da
    neu: zurück, wenn er seitdem mindestens `trades` Trades hat und `anteil` der Linie wieder aufgeholt hat. Verliert er seitdem noch einmal eine
    ganze Linie oder dauert es länger als `monate`, steht die Karte "beenden?" an."""
    s, marke, frueher = 0.0, None, []
    for zeit, r in werte:
        if marke is None:
            s = min(0.0, s + r - k)
            if s <= -h:
                marke = {"seit": zeit, "trades": 0, "summe_r": 0.0, "karte": None}
            continue
        marke["trades"] += 1
        marke["summe_r"] += r
        if marke["trades"] >= zurueck["trades"] and marke["summe_r"] >= zurueck["anteil"] * h:
            frueher.append({"seit": marke["seit"], "bis": zeit, "trades": marke["trades"]})
            s, marke = 0.0, None
        elif marke["summe_r"] <= -h and marke["karte"] is None:
            marke["karte"] = "noch eine Linie verloren"
    if marke and marke["karte"] is None and jetzt is not None and jetzt >= marke["seit"] + pd.DateOffset(months=zurueck["monate"]):
        marke["karte"] = f"seit {zurueck['monate']} Monaten nicht zurück"
    return {"fehlsumme": None if marke else s, "marke": marke, "frueher": frueher}


def _zeit(x) -> pd.Timestamp:
    t = pd.Timestamp(str(x).replace("Z", ""))
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t


def _paare(trades: list[dict]) -> list[tuple]:
    return sorted(((_zeit(t["closed_utc"]), float(t["r"])) for t in trades if t.get("r") is not None and t.get("closed_utc")), key=lambda x: x[0])


def bot_stand(trades: list[dict], z: dict, zurueck: dict, jetzt: pd.Timestamp) -> dict:
    w = _paare(trades)
    r = np.array([x[1] for x in w])
    plus, minus = r[r > 0].sum(), -r[r <= 0].sum()
    v = verlauf(w, z["k"], z["h"], zurueck, jetzt)
    n = len(r)
    status = "karte" if v["marke"] and v["marke"]["karte"] else "marke" if v["marke"] else "wartet" if not n else "ok"
    return {"status": status, "trades": n, "treffer_pct": None if not n else round(100 * float((r > 0).mean()), 1),
            "treffer_rueckblick_pct": round(100 * z["quote"], 1), "treffer_null_pct": round(100 * z["quote_null"], 1),
            "summe_r": round(float(r.sum()), 2), "pf": None if minus <= 0 else round(float(plus / minus), 2),
            "fehlsumme": None if v["fehlsumme"] is None else round(v["fehlsumme"], 2), "linie": -z["h"],
            "verbraucht_pct": 100 if v["marke"] else round(100 * -v["fehlsumme"] / z["h"]), "marke": v["marke"], "frueher": v["frueher"]}


def gruppe_stand(trades: dict[str, list[dict]], linien: dict, g: dict, jetzt: pd.Timestamp) -> dict:
    """Alle Bots mit Linie zusammen, je fertiger Kalenderwoche. Jeder Trade zählt (R - k) geteilt durch die Streuung seines Bots."""
    woche: dict = {}
    n: dict = {}
    for bid, z in linien.items():
        for zeit, r in _paare(trades.get(bid, [])):
            ende = zeit.normalize() + pd.Timedelta(days=7 - zeit.dayofweek)          # Montag 0 Uhr danach
            if ende <= jetzt:
                woche[ende] = woche.get(ende, 0.0) + (r - z["k"]) / z["streuung"]
                n[ende] = n.get(ende, 0) + 1
    s, marke, seit_trades = 0.0, None, 0
    for ende in sorted(woche):
        if marke is None:
            s = min(0.0, s + woche[ende])
            if s <= -g["h"]:
                marke, seit_trades, summe = {"seit": ende}, 0, 0.0
        else:
            seit_trades, summe = seit_trades + n[ende], summe + woche[ende]
            if seit_trades >= g["zurueck_trades"] and summe >= g["zurueck_anteil"] * g["h"]:
                s, marke = 0.0, None
    return {"status": "marke" if marke else "ok", "wochen": len(woche), "trades": sum(n.values()), "fehlsumme": None if marke else round(s, 2),
            "linie": -g["h"], "verbraucht_pct": 100 if marke else round(100 * -s / g["h"]), "marke": marke}


# ---------------------------------------------------------------------------------------------------------------------
# Eine Linie rechnen (für VORAB_vorteil.yaml und für jeden neuen Bot)

def _wochen(ein: pd.Series) -> np.ndarray:
    return ((ein - ein.min().normalize() + pd.Timedelta(days=int(ein.min().dayofweek))).dt.days // 7).to_numpy()


def _tausch(r: np.ndarray, ziel: float) -> float:
    """Mit dieser Wahrscheinlichkeit wird ein Gewinner durch einen zufälligen Verlierer ersetzt, damit das Mittel auf `ziel` fällt."""
    return float((r.mean() - ziel) / ((r > 0).mean() * (r[r > 0].mean() - r[r <= 0].mean())))


def _gezogen(r: np.ndarray, w: np.ndarray, zug: np.ndarray, rng, p: float) -> tuple[np.ndarray, np.ndarray]:
    """Trades der gezogenen Wochen aneinandergehängt, Gewinner mit Wahrscheinlichkeit p gegen Verlierer getauscht. (R, Platz der Woche)"""
    von, bis = np.searchsorted(w, zug), np.searchsorted(w, zug, "right")
    n = bis - von
    ix = np.repeat(von - np.concatenate([[0], np.cumsum(n)[:-1]]), n) + np.arange(n.sum())
    x = r[ix]
    weg = (x > 0) & (rng.random(len(x)) < p)
    x[weg] = rng.choice(r[r <= 0], int(weg.sum()))
    return x, np.repeat(np.arange(len(zug)), n)


def linie(trades: pd.DataFrame, saat: int = 20261231, laeufe: int = 2000, wochen: int = 52, fehlalarm: float = 0.10) -> dict:
    """k und h eines Bots aus seinen Rückblick-Trades (Spalten ein, r). h so, dass der Bot mit halbem Vorteil die Linie in `wochen` Wochen nur in
    `fehlalarm` der Läufe trifft. Gezogen werden ganze Kalenderwochen, auch leere."""
    t = trades.sort_values("ein")
    r, w = t.r.to_numpy(float), _wochen(t.ein)
    k, p, rng = r.mean() / 2, _tausch(r, r.mean() / 2), np.random.default_rng(saat)
    tief = np.empty(laeufe)
    for i in range(laeufe):
        c = np.concatenate([[0.0], np.cumsum(_gezogen(r, w, rng.integers(0, w[-1] + 1, wochen), rng, p)[0] - k)])
        tief[i] = (c - np.maximum.accumulate(c)).min()                                  # dasselbe wie der tiefste Stand der Fehlsumme
    q = float((r > 0).mean())
    return {"trades": len(r), "mittel": round(float(r.mean()), 4), "streuung": round(float(r.std()), 4), "quote": round(q, 4),
            "quote_null": round(q * (1 - _tausch(r, 0.0)), 4), "k": round(float(k), 4), "h": round(float(-np.quantile(tief, fehlalarm)), 1)}


def linie_gruppe(trades: pd.DataFrame, saat: int = 20261231, laeufe: int = 2000, wochen: int = 52, fehlalarm: float = 0.10) -> float:
    """h für alle Bots zusammen: dieselben Wochen für jeden Bot, damit gemeinsame schlechte Wochen gemeinsam bleiben."""
    t = trades.assign(w=_wochen(trades.ein)).sort_values(["w", "ein"])
    b = {n: (x.r.to_numpy(float), x.w.to_numpy(), x.r.mean() / 2, x.r.std(ddof=0), _tausch(x.r.to_numpy(float), x.r.mean() / 2))
         for n, x in t.groupby("bot")}
    rng, tief = np.random.default_rng(saat), np.empty(laeufe)
    for i in range(laeufe):
        zug, s = rng.integers(0, t.w.max() + 1, wochen), np.zeros(wochen)
        for r, w, k, sd, p in b.values():
            x, platz = _gezogen(r, w, zug, rng, p)
            s += np.bincount(platz, (x - k) / sd, wochen)
        c = np.concatenate([[0.0], np.cumsum(s)])
        tief[i] = (c - np.maximum.accumulate(c)).min()
    return round(float(-np.quantile(tief, fehlalarm)), 1)


def laengste_pause(ein: pd.Series) -> float:
    """Die längste Zeit in Kalendertagen zwischen zwei Einstiegen im Rückblick."""
    return round(float(ein.sort_values().diff().max() / pd.Timedelta(days=1)), 1)


# ---------------------------------------------------------------------------------------------------------------------
# Stand und Bericht

def regel() -> dict | None:
    """Die versiegelte Regel. Linien neuer Bots kommen aus eigenen versiegelten Dateien suche/VORAB_vorteil_<name>.yaml dazu (`linien`, `gruppe`)."""
    from suche.vergleich import _versiegelt
    rg = _versiegelt(VORAB, KEY, "vorteil")
    for datei in sorted(VORAB.parent.glob("VORAB_vorteil_*.yaml")) if rg else []:
        x = _versiegelt(datei, f"{datei.stem} sha256 ", "vorteil") or {}
        rg["linien"].update(x.get("linien") or {})
        rg["gruppe"].update(x.get("gruppe") or {})
    return rg


def demo_trades() -> tuple[dict[str, list[dict]], dict[str, str], dict[str, str]]:
    """(Trades je Bot, Name je Bot, der noch handelt, sein Start) aus suche/vergleich.py. Hat ein Bot eine neue Fassung (`fassung_ab`), zählt er ab da."""
    from suche import vergleich as vg
    from suche import wochenbericht as wb
    sammeln: dict = {}
    v = vg.vergleich(sammeln=sammeln)
    alle = {bid: vg.seit_fassung(ts, (wb._read(J / f"{bid}.json", {}) or {}).get("fassung_ab")) for bid, ts in sammeln["alle"].items()}
    aktiv = [b for b in v["rangliste"] + v["wunsch"] if b.get("aktiv", True) and not b.get("standby")]
    return alle, {b["id"]: b["name"] for b in aktiv}, {b["id"]: b.get("start") or b.get("seit") for b in aktiv}


def mit_position() -> set[str]:
    """Bots, die gerade einen Trade halten. Ist ein Zustand nicht lesbar, gilt keiner als offen, dann wirkt eine Pause höchstens zu lang."""
    from suche import abgleich
    try:
        return {p["bot"] for p in abgleich.buch(J).values()}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return set()


def pause(trades: list[dict], start, offen: bool, grenze: float | None, jetzt: pd.Timestamp) -> dict:
    """Volle Kalendertage seit dem letzten Schluss (ohne Trade seit dem Start), 0 mit offenem Trade. `still`: länger als jede Pause im Rückblick.
    Ganze Tage, damit sich journal/vorteil.json nicht bei jedem Lauf ändert."""
    w = _paare(trades)
    zuletzt = w[-1][0] if w else None if start is None else _zeit(start)
    tage = 0 if offen else None if zuletzt is None else max(0, (jetzt.normalize() - zuletzt.normalize()).days)
    return {"pause_tage": tage, "pause_rueckblick_tage": grenze, "still": bool(tage is not None and grenze is not None and tage > grenze)}


def stand(rg: dict, trades: dict[str, list[dict]], namen: dict[str, str], starts: dict[str, str], jetzt: pd.Timestamp) -> dict:
    grenzen, offen = json.loads(PAUSEN.read_text(encoding="utf-8"))["laengste_pause_tage"], mit_position()
    bots = {bid: {"name": namen[bid], **bot_stand(trades.get(bid, []), z, rg["zurueck"], jetzt),
                  **pause(trades.get(bid, []), starts.get(bid), bid in offen, grenzen.get(bid), jetzt)}
            for bid, z in rg["linien"].items() if bid in namen}
    letzter = max((t[0] for ts in trades.values() for t in _paare(ts)), default=None)
    return {"letzter_trade_utc": letzter, "gruppe": gruppe_stand(trades, rg["linien"], rg["gruppe"], jetzt), "bots": bots,
            "ohne_linie": sorted(b for b, ts in trades.items() if b not in rg["linien"] and ts and b in namen)}


def _de(x, stellen: int = 0) -> str:
    return "–" if x is None else f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


STATUS = {"ok": "in Ordnung", "wartet": "noch kein Trade", "marke": "LÄSST NACH", "karte": "LÄSST NACH, Karte für Kiron"}


def bericht(s: dict) -> str:
    g = s["gruppe"]
    marken = [b for b in s["bots"].values() if b["marke"]]
    still = [b for b in s["bots"].values() if b["still"]]
    kopf = ("Kein Bot hat eine Marke." if not marken else
            f"{len(marken)} Bot{'s' if len(marken) > 1 else ''} mit Marke: " + ", ".join(b["name"] for b in marken) + ".")
    z = ["# Vorteils-Wächter", "", kopf + (" Alle Bots zusammen liegen unter ihrer Linie." if g["marke"] else
                                         f" Alle Bots zusammen haben {g['verbraucht_pct']} % ihrer Linie verbraucht."),
         "Kein Bot steht ungewöhnlich lange still." if not still else
         "**Handelt nicht, bitte das Programm prüfen:** " + ", ".join(f"{b['name']} ({_de(b['pause_tage'])} Tage)" for b in still) + ".", "",
         "Verglichen wird jeder Demo-Trade mit dem halben Vorteil aus dem Rückblick, denn halb so gut ist das, was wir erwarten. Bei 100 % bekommt ein Bot die "
         "Marke. Auch ein Bot, der so gut ist wie erwartet, trifft seine Linie im ersten Jahr in 10 von 100 Fällen. Regeln in `suche/VORAB_vorteil.yaml`. "
         "Die Pause sind die Tage seit dem letzten Trade, daneben steht die längste Pause seit 2022 im Rückblick.", "",
         "| Bot | Stand | Trades | Treffer | im Rückblick | ohne Gewinn unter | Gewinnfaktor | Linie verbraucht | Pause |", "|---|---|---|---|---|---|---|---|---|"]
    for b in sorted(s["bots"].values(), key=lambda b: (-b["verbraucht_pct"], b["name"])):
        z.append(f"| {b['name']} | {STATUS[b['status']]} | {b['trades']} | {_de(b['treffer_pct'])} % | {_de(b['treffer_rueckblick_pct'])} % | "
                 f"{_de(b['treffer_null_pct'])} % | {_de(b['pf'], 2)} | {b['verbraucht_pct']} % | {_de(b['pause_tage'])} von {_de(b['pause_rueckblick_tage'])} |".replace("– %", "–"))
    for b in marken:
        m = b["marke"]
        z += ["", f"**{b['name']}** hat seine Marke seit {m['seit']:%d.%m.%Y}. Seitdem {m['trades']} Trades mit {_de(m['summe_r'], 1)} R."
              + (f" Karte: {m['karte']}." if m["karte"] else "")]
    if s["ohne_linie"]:
        z += ["", "Ohne Linie, weil eine geprüfte Trade-Liste fehlt oder der Bot andere kopiert: " + ", ".join(s["ohne_linie"]) + "."]
    return "\n".join(z) + "\n"


def main(argv: list[str]) -> int:
    if argv == ["--festlegen"]:
        from suche.runde1 import journal_add
        from suche.runde3 import sha256_text
        journal_add(KEY + sha256_text(VORAB.read_text(encoding="utf-8")))
        return 0
    if len(argv) == 2 and argv[0] == "linie":
        t = pd.read_csv(argv[1], parse_dates=["ein"])
        print(json.dumps({"linien": {b: linie(x) for b, x in t.groupby("bot")}, "gruppe_h": linie_gruppe(t),
                          "laengste_pause_tage": {b: laengste_pause(x.ein) for b, x in t.groupby("bot")}}, ensure_ascii=False, indent=1))
        return 0
    rg = regel()
    if rg is None:
        print("Prüfsumme von VORAB_vorteil.yaml fehlt im Protokoll, der Vorteils-Wächter rechnet nicht.")
        return 0
    s = stand(rg, *demo_trades(), pd.Timestamp(datetime.now(timezone.utc)).tz_localize(None))
    if "--schreiben" in argv:
        (J / "vorteil.json").write_text(json.dumps(s, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
        (J / "vorteil.md").write_text(bericht(s), encoding="utf-8")
    print(bericht(s))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
