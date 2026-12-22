"""Gegenprobe für den Zwilling gold-ausbruch4h-vier (gold/ausbruch4h_vier.py): Sieht der Bot auf allen vier Startzeiten
dieselben Einstiege, Stops und Ausstiege wie der versiegelte Test raster_gold (suche/VORAB_angehensweisen.yaml)?

    python -m suche.gold_ausbruch4h_vier_gegenprobe <Arbeitsordner> [<Ausgabe.json>]

Im Arbeitsordner liegt XAUUSD.npz aus `python -m suche.rueckblick_daten <Arbeitsordner> XAUUSD`. Der Test rechnet mit
5-Minuten-Kerzen und Indikatoren ab 2015. Der Bot bekommt nur fertige Stundenkerzen, höchstens 400 Kalendertage, und als
aktuellen Kurs die Eröffnung der Kerze, mit der der Test einsteigt.

Sie rechnet keine neue Regel und kein neues Ergebnis in R. Sie prüft nur, ob die Umsetzung dieselben Entscheidungen trifft.
Dazu zählt sie, wie viele Runden die Trades des Tests ergeben (gold/ausbruch4h_vier.runde_zuordnen), auch ohne Ergebnis.
Was sie nicht prüfen kann, steht in suche/VORAB_gold_ausbruch4h_vier.yaml unter abweichungen_vom_test.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from gold import ausbruch4h_bot as ab
from gold import ausbruch4h_vier as av
from suche import angehensweisen as aw
from suche import rueckblick as rb

REGEL = "ausbruch4h_ohne_ziel"


def stunden(m) -> pd.DataFrame:
    """Stundenkerzen wie vom Broker aus den 5-Minuten-Kerzen des Tests, nur Stunden mit Kursen."""
    df = pd.DataFrame({"open": m.o, "high": m.h, "low": m.l, "close": m.c}, index=pd.DatetimeIndex(m.t))
    return df.groupby(df.index.floor("h")).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                               close=("close", "last"))


def eine_startzeit(arbeit: str, versatz: int, von: str, bis: str) -> dict:
    cfg = aw.lade_vorab()
    m = aw.markt(f"XAUUSD@{versatz}", pathlib.Path(arbeit), cfg)
    t = pd.DatetimeIndex(m.t)
    im = (t >= pd.Timestamp(von)) & (t < pd.Timestamp(bis) + pd.Timedelta(days=1))
    sig = {t[s["i0"]]: (int(s["d"]), float(s["sd"])) for s in aw.signale(REGEL, m, cfg, rb.termine_utc()) if im[s["i0"]]}
    tr = rb.echte_trades(m, aw.signale(REGEL, m, cfg, rb.termine_utc()), cfg)
    tr = tr[(tr["ein_utc"] >= pd.Timestamp(von)) & (tr["ein_utc"] < pd.Timestamp(bis) + pd.Timedelta(days=1))]
    std = stunden(m)
    offen = pd.Series(m.o, index=t)

    # Der Bot zu jedem Schluss einer 4-Std.-Kerze: Einstieg nur, wenn der Markt zur vollen Stunde danach Kurse hat
    bot, geprueft, wartet = {}, 0, 0
    g = av.naechste_grenze(pd.Timestamp(von) - pd.Timedelta(hours=1), versatz)
    while g < pd.Timestamp(bis) + pd.Timedelta(days=1):
        naechste = av.naechste_grenze(g, versatz)
        if g in offen.index:
            geprueft += 1
            s = av.signal(std[(std.index < g) & (std.index >= g - pd.Timedelta(days=ab.TAGE_KERZEN))], g, g,
                          float(offen[g]), versatz)
            wartet += bool(s["warten"])
            if s["ok"]:
                bot[g] = (int(s["richtung"]), float(s["dist"]))
        g = naechste
    beide = sorted(set(bot) & set(sig))
    abw = np.array([abs(bot[x][1] - sig[x][1]) for x in beide]) if beide else np.array([0.0])

    # Ausstieg: Ab wann zählt der Bot vier fertige Kerzen? Vorher endet ein Trade des Tests nur am Stop oder am letzten Kurs
    gleich = am_stop = datenende = 0
    anders = []
    for z in tr.itertuples():
        ein, aus = pd.Timestamp(z.ein_utc), pd.Timestamp(z.aus_utc)
        danach = std.index[std.index >= ein]
        faellig = next((x for x in danach if (av.kerzen_seit(
            std[(std.index >= ein - ab.VORLAUF_TRADE) & (std.index < x)], ein, x, versatz) or 0) >= ab.ZEIT_KERZEN), None)
        erste_kerze = t[min(int(np.searchsorted(m.t, np.datetime64(aus))), len(t) - 1)]
        weg = z.richtung * (z.ausstieg - z.einstieg) / z.stop_abstand
        if faellig is not None and faellig in (aus, erste_kerze):
            gleich += 1
        elif (faellig is None or aus < faellig) and weg <= -0.99:
            am_stop += 1
        elif faellig is None and aus >= t[-1]:
            datenende += 1
        else:
            anders.append({"einstieg": str(ein), "test": str(aus), "bot": str(faellig)})
    return {"versatz": versatz, "grenzen_geprueft": geprueft, "bot_wartet": wartet, "test_einstiege_erlaubt": len(sig),
            "bot_einstiege_erlaubt": len(bot), "beide": len(beide),
            "richtung_gleich": int(sum(bot[x][0] == sig[x][0] for x in beide)),
            "nur_bot": [str(x) for x in sorted(set(bot) - set(sig))],
            "nur_test": [str(x) for x in sorted(set(sig) - set(bot))],
            "stop_abstand_abweichung_usd": round(float(abw.max()), 4), "trades_im_test": int(len(tr)),
            "trades_einstieg_beim_bot": int(sum(pd.Timestamp(x) in bot for x in tr["ein_utc"])),
            "ausstieg_nach_zeit_gleich": gleich, "am_stop": am_stop, "am_letzten_kurs_des_tests": datenende,
            "ausstieg_anders": anders,
            "_trades": [[str(z.ein_utc), str(z.aus_utc), int(z.richtung)] for z in tr.itertuples()]}


def runden_zaehlen(trades: list[tuple[pd.Timestamp, pd.Timestamp, int, int]]) -> dict:
    """Zahl, Größe und Dauer der Runden. trades: Einstieg, Ausstieg, Richtung, Versatz. Kein Ergebnis."""
    runden: list[dict] = []
    alle: list[dict] = []
    gegen = 0
    for i, (ein, aus, d, v) in enumerate(sorted(trades)):
        for r in runden:
            for s in r["stuecke"]:
                if s["r"] is None and s["aus"] <= ein:
                    s["r"] = 0.0
        gegen += any(s["r"] is None and s["d"] != d for r in runden for s in r["stuecke"])
        runden = [r for r in runden if any(s["r"] is None for s in r["stuecke"])] or runden[-1:]
        n = len(runden)
        letzte = runden[-1] if runden else None
        av.runde_zuordnen(runden, v, str(i))
        if len(runden) > n or runden[-1] is not letzte:
            alle.append(runden[-1])
        runden[-1]["stuecke"][-1].update(ein=ein, aus=aus, d=d)
    groesse = [len(r["stuecke"]) for r in alle]
    dauer = [(max(s["aus"] for s in r["stuecke"]) - r["stuecke"][0]["ein"]).total_seconds() / 3600 for r in alle]
    return {"runden": len(alle), "stuecke_je_runde": {k: groesse.count(k) for k in sorted(set(groesse))},
            "dauer_stunden": {"median": round(float(np.median(dauer)), 1), "groesste": round(max(dauer), 1)},
            "einstieg_gegen_offenes_stueck": gegen}


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    t0 = time.time()
    f = aw.lade_vorab()["fenster"]
    with ProcessPoolExecutor(4) as pool:
        teile = list(pool.map(eine_startzeit, [argv[0]] * 4, av.VERSATZ, [f["von"]] * 4, [f["bis"]] * 4))
    trades = [(pd.Timestamp(a), pd.Timestamp(b), d, x["versatz"]) for x in teile for a, b, d in x.pop("_trades")]
    res = {"fenster": [f["von"], f["bis"]], "startzeiten": teile, "runden": runden_zaehlen(trades),
           "sekunden": round(time.time() - t0)}
    text = json.dumps(res, ensure_ascii=False, indent=1)
    print(text)
    if len(argv) > 1:
        pathlib.Path(argv[1]).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
