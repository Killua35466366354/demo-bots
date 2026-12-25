"""Der Jahrgang: Strategien, die der Auswähler vor dem 1. Januar einfriert und die danach nur noch gezählt werden.

    python -m werkstatt.jahrgang waehlen <Trades.npz> 2027 <Ziel.json>       einmal im Dezember
    python -m werkstatt.jahrgang zaehlen <Jahrgang.json> <bis JJJJ-MM-TT>    jeden Monat, ohne Geld

Vier Arten auszusuchen laufen nebeneinander, dazu 200 Zufallswahlen. Erst das Jahr zeigt, ob eine davon mehr kann als Würfeln.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import pathlib
import sys

import numpy as np

from werkstatt import auswahl as aw
from werkstatt import baukasten as bk
from werkstatt import studie as st
from werkstatt.rechnen import lade_markt

ZUFALL = 200


def waehlen(trades: str, jahr: int, saat: int = 2027) -> dict:
    tafel = st.lade(trades)
    m = aw.merkmale(tafel, jahr)
    _, im_tor = aw.tor(tafel, jahr)
    arten = {"mehrere Belege": aw.nach_note(tafel, im_tor), "bester Rückblick": aw.nach_note(tafel, aw.note(m, "gewinnfaktor")),
             "überall gut": aw.nach_note(tafel, aw.note(m, "ueberall")), "gelernt": aw.nach_note(tafel, aw.gelernt(tafel, jahr, m)[0])}
    zufall = st.zufallswahl(tafel, m, ZUFALL, np.random.default_rng(saat))
    alle = sorted({int(i) for w in arten.values() for i in w} | set(zufall.ravel().tolist()))
    woche = m["woche"].to_numpy()
    return {"jahr": jahr, "lernjahre": aw.lernjahre(jahr), "waehlbar": int(m["waehlbar"].sum()), "im_tor": int(np.isfinite(im_tor).sum()),
            "arten": {a: [tafel.fassungen[i].id for i in w] for a, w in arten.items()}, "zufall": zufall.tolist(),
            "uebliche_woche_r": {str(i): round(float(woche[i]), 4) for i in alle}}


def _markt(args) -> dict:
    sym, nummern, bis, ab = args
    m, f, aus = lade_markt(sym, bis), bk.alle_fassungen(), {}
    for i in nummern:
        x = bk.trades(m, f[i])
        ok = (x["ein"] >= ab) & (x["aus"] < m.t[-1])
        aus[i] = (x["aus"][ok], x["r"][ok])
    return aus


def zaehlen(j: dict, bis: str, kerne: int = 3) -> dict:
    """Geschlossene Trades seit dem 1. Januar, je Art und für jede Zufallswahl, als Konto mit gleich großen üblichen Wochen."""
    f = bk.alle_fassungen()
    nr = {x.id: i for i, x in enumerate(f)}
    alle = [int(i) for i in j["uebliche_woche_r"]]
    ab = aw.tag0(j["jahr"]) * aw.TAG
    auftrag = [(s, [i for i in alle if f[i].markt == s], bis, ab) for s in bk.MAERKTE]
    with cf.ProcessPoolExecutor(kerne) as ex:
        trades = {k: v for teil in ex.map(_markt, auftrag) for k, v in teil.items()}
    gewicht = {i: 1 / j["uebliche_woche_r"][str(i)] for i in alle}

    def konto(wahl) -> tuple[float, int, float]:
        r = [trades[i][1] for i in wahl]
        return (sum(float(x.sum()) * gewicht[i] for i, x in zip(wahl, r)) / max(len(wahl), 1), sum(len(x) for x in r),
                float(np.concatenate(r).mean()) if sum(len(x) for x in r) else 0.0)

    zufall = np.array([konto(w)[0] for w in j["zufall"]])
    aus = {"bis": bis, "zufall_mitte": round(float(np.median(zufall)), 3), "arten": {}}
    for a, ids in j["arten"].items():
        wert, n, r = konto([nr[x] for x in ids])
        aus["arten"][a] = {"strategien": len(ids), "trades": n, "r_je_trade": round(r, 4), "uebliche_wochen": round(wert, 3),
                           "besser_als_zufall": round(float((zufall < wert).mean()), 3)}
    return aus


def main(argv: list[str]) -> int:
    if argv[0] == "waehlen":
        j = waehlen(argv[1], int(argv[2]))
        pathlib.Path(argv[3]).write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(json.dumps({k: j[k] for k in ("jahr", "lernjahre", "waehlbar", "im_tor", "arten")}, ensure_ascii=False, indent=1))
    else:
        print(json.dumps(zaehlen(json.loads(pathlib.Path(argv[1]).read_text(encoding="utf-8")), argv[2]), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
