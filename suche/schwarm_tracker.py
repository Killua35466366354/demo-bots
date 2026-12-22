"""Zwei Runden vom 22.12.2026 zu Kirons Chart-Idee.

schwarm   sieben Wege, die zehn Helfer auf Kursen bis Ende 2023 gefunden haben (suche/schwarm/), jeder auch mit Tracker
          (Kiron 18:12 UTC: "swarme mal diese Idee mit irgendwie 10 Agenten und probiere eine andere Angehensweise")
tracker   die vier Einstiege der Zeitebenen-Runde und ihre Umkehrung mit Tracker (Kiron 18:38 UTC: "wenn sie einmal schon weiter
          oben waren, dass wenn sie dann wieder runtergehen, noch ins Take-Profit gehen, bevor sie ins Stop-Loss kommen")

Der Tracker merkt sich den besten Gewinn eines Trades. War der Trade weit genug im Plus, gibt er höchstens die Hälfte davon
zurück. Regeln: suche/VORAB_schwarm_wege.yaml und suche/VORAB_tracker.yaml. Kosten, Fenster und Zufallsvergleich kommen
unverändert aus suche/zeitebenen.py und der versiegelten Vorlage suche/VORAB_zeitebenen.yaml.

    python -m suche.schwarm_tracker <Runde> probelauf <Arbeit> <Saat>   Lauf auf erfundenen Märkten ohne Vorteil
    python -m suche.schwarm_tracker <Runde> --festlegen                 schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.schwarm_tracker <Runde> rechnen <Arbeit>            die Rechnung (nur mit passender Prüfsumme, nur einmal)
    python -m suche.schwarm_tracker <Runde> auskunft <Arbeit>           danach ohne Kosten und eine Fünf-Minuten-Kerze später
"""
from __future__ import annotations

import contextlib
import copy
import importlib
import json
import pathlib
import sys
import zlib

import numpy as np
import pandas as pd
import yaml

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche import zeitebenen as ze
from suche.rueckblick import njit
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNDEN = {"schwarm": "schwarm_wege", "tracker": "tracker"}
TRACKER = 5                                               # Nummer des Ausstiegs, 0 bis 2 stehen in zeitebenen._trade_art
ZURUECK = 0.5                                             # so viel vom besten Gewinn darf der Trade höchstens zurückgeben
KEIN_ZIEL = 1000.0                                        # Ziel in R für Regeln ohne Ziel, wird nie erreicht


def vorab(runde: str) -> pathlib.Path:
    return ROOT / "suche" / f"VORAB_{RUNDEN[runde]}.yaml"


def ergebnis(runde: str) -> pathlib.Path:
    return ROOT / "suche" / f"ergebnis_{RUNDEN[runde]}"


def schluessel(runde: str) -> str:
    return f"VORAB_{RUNDEN[runde]} sha256 "


def lade_vorab(runde: str, pruefen: bool = True) -> dict:
    """Die Vorlage mit den Regeln, Vergleichen und Hürden dieser Runde."""
    text = vorab(runde).read_text(encoding="utf-8")
    eigene = yaml.safe_load(text)[RUNDEN[runde]]
    if sha256_text(ze.VORAB.read_text(encoding="utf-8")) != eigene["vorlage"]["sha256"]:
        raise SystemExit(f"{ze.VORAB.name} ist nicht die Fassung, auf der {vorab(runde).name} aufbaut.")
    if pruefen and last_value(journal_lines(), schluessel(runde)) != sha256_text(text):
        raise SystemExit(f"{vorab(runde).name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    cfg = ze.lade_vorab(pruefen)
    neun = cfg["varianten"]["ausbruch_fest"]["maerkte"]
    maerkte = {n: modul(r["weg"]).MAERKTE if "weg" in r else neun for n, r in eigene["regeln"].items()}
    return {**cfg, "vorlage_regeln": cfg["regeln"], "regeln": eigene["regeln"], "tracker": eigene["tracker"],
            "varianten": {n: {"regel": n, "maerkte": maerkte[n]} for n in eigene["regeln"]},
            "vergleiche": eigene["vergleiche"], "huerden": eigene["huerden"]}


def modul(weg: str):
    return importlib.import_module(f"suche.schwarm.{weg}")


# ---------------------------------------------------------------------------------------------------------------------
# Der Ausstieg

_trade_alt = ze._trade_art                                # fest gebunden, weil _diese_runde den Namen in ze austauscht


@njit(cache=True)
def _trade_tracker(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch):
    """Wie zeitebenen._trade_art (Arten 0 bis 2), dazu der Tracker (Art 5). Gewinn heißt hier: vor der Übernachtgebühr, nach
    dem Spread. Hat der beste Gewinn bis zum Ende der vorigen Kerze not_r mal den Stop-Abstand erreicht, liegt der Stop bei der
    Hälfte dieses Gewinns. Er wird nur nach oben gezogen, das Ziel bleibt. Berührt eine Kerze Stop und Ziel, zählt der Stop,
    springt die Eröffnung über den Stop, zählt die Eröffnung. Zustand 1 heißt: der Tracker war scharf."""
    if art != TRACKER:
        return _trade_alt(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch)
    n = o.shape[0]
    s0 = sp[i0] * kf
    if imax <= i0:
        imax = i0 + 1
    ref = o[i0]
    lang = d > 0
    e = ref + s0 if lang else ref
    null = s0 if lang else 0.0
    stop, bester, zustand = -sd, 0.0, 0
    j = i0
    while True:
        if j >= n:
            v = c[n - 1] - ref if lang else ref - (c[n - 1] + sp[n - 1] * kf)
            return n - 1, v - null, e, zustand
        sj = sp[j] * kf
        if lang:
            vo, gut, schlecht = o[j] - ref, h[j] - ref, l[j] - ref
        else:
            vo, gut, schlecht = ref - (o[j] + sj), ref - (l[j] + sj), ref - (h[j] + sj)
        rs = rutsch * sj
        if j > i0:
            if j >= imax:
                return j, vo - null, e, zustand
            if vo <= stop:
                return j, vo - rs - null, e, zustand
        if schlecht <= stop:
            return j, stop - rs - null, e, zustand
        if gut >= zd:
            return j, zd - null, e, zustand
        if gut - null > bester:
            bester = gut - null
        if bester >= not_r * sd:
            zustand = 1
            stop = max(stop, null + (1.0 - ZURUECK) * bester)
        j += 1


@njit(cache=True)
def _viele_tracker(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch):
    m = i0.shape[0]
    ex, pnl, ein = np.empty(m, np.int64), np.empty(m), np.empty(m)
    for q in range(m):
        ex[q], pnl[q], ein[q], _ = _trade_tracker(o, h, l, c, sp, i0[q], d[q], sd[q], zd[q], art[q], not_r[q], imax[q],
                                                  kf[q], rutsch)
    return ex, pnl, ein


# ---------------------------------------------------------------------------------------------------------------------
# Märkte und Fassungen

class Markt(rb.Markt):
    """Wie rueckblick.Markt. Nur auf erfundenen Kursen bekommt jeder Markt seine eigenen Vorzeichen (dort hängen sie an der
    Buchstabensumme, und die ist zum Beispiel bei EURJPY und USDJPY gleich)."""

    def _ohne_vorteil(self, saat: int) -> None:
        super()._ohne_vorteil(1000 * saat + zlib.crc32(self.sym.encode()) % 1000)


def spread_wie_2026(m) -> np.ndarray:
    """Spread in Prozent des Kurses wie 2026, so wie ihn die Helfer bei ihrer Suche hatten. Nur für die Signale der lernenden
    Punkte, gerechnet wird jeder Trade mit dem Spread der Vorlage."""
    jetzt = m.t >= np.datetime64("2026-01-01")
    return m.sp * m.c / np.median(m.c[jetzt] if jetzt.any() else m.c)


class Kurse:
    """Jeder Markt und jede Signal-Liste nur einmal."""

    def __init__(self, arbeit: pathlib.Path, cfg: dict, saat=None):
        self.arbeit, self.cfg, self.saat = arbeit, cfg, saat
        self.maerkte, self.angepasst, self.signale = {}, {}, {}

    def lade(self, sym: str):
        if sym not in self.maerkte:
            self.maerkte[sym] = Markt(sym, self.arbeit, self.cfg, None, self.saat)
        return self.maerkte[sym]

    def lade_angepasst(self, sym: str):
        if sym not in self.angepasst:
            m = copy.copy(self.lade(sym))
            m.sp = spread_wie_2026(m)
            self.angepasst[sym] = m
        return self.angepasst[sym]

    def ohne_kosten(self, sym: str):
        m = copy.copy(self.lade(sym))
        m.sp = np.zeros_like(m.sp)
        return m

    def grund(self, r: dict, sym: str, termine: np.ndarray) -> list[dict]:
        """Einstiege ohne Tracker und ohne Umdrehen."""
        name = (r.get("weg") or r["vorlage"], sym)
        if name not in self.signale:
            if "weg" in r:
                sig = modul(r["weg"]).signale(sym, self.lade_angepasst if r["weg"] == "punkte" else self.lade)
            else:
                cfg = self.cfg
                sig = ze.regel(self.lade(sym), cfg, {**cfg["gemeinsam"], **cfg["vorlage_regeln"][r["vorlage"]]}, termine)
            self.signale[name] = sig
        return self.signale[name]


def ausstieg(s: dict, r: dict, tracker: dict) -> dict:
    """Ein Signal mit dem Ausstieg der Fassung. Der Weg ist der Abstand zum Ziel, bei Regeln ohne Ziel weg_ohne_ziel_R mal der
    Stop-Abstand. Umgedreht heißt andere Richtung, der alte Stop ist das Ziel und das alte Ziel der Stop."""
    d, sd, zd = s["d"], s["sd"], s.get("zd", 0.0)
    if r.get("spiegel"):
        d, sd, zd = -d, zd, sd
    weg = zd if zd > 0 else float(tracker["weg_ohne_ziel_R"]) * sd
    art, scharf = 0, 0.0
    if r.get("tracker"):
        art, scharf = TRACKER, float(tracker["scharf_ab"][r["tracker"]]) * weg / sd
    if r.get("ohne_ziel") or not zd > 0:
        zd = KEIN_ZIEL * sd
    return {**s, "d": d, "sd": sd, "zd": zd, "art": art, "not_r": scharf}


@contextlib.contextmanager
def _diese_runde(kurse: Kurse, ohne_kosten: bool, spaeter: int):
    def signale(name, m, cfg, termine):
        r = cfg["regeln"][name]
        return [{**ausstieg(s, r, cfg["tracker"]), "i0": s["i0"] + spaeter} for s in kurse.grund(r, m.sym, termine)
                if s["i0"] + spaeter < m.n - 1]

    def markt(sym, *_):
        return kurse.ohne_kosten(sym) if ohne_kosten else kurse.lade(sym)

    alt = (ze.signale, ze._trade_art, ze._viele_art, rb.Markt)
    ze.signale, ze._trade_art, ze._viele_art, rb.Markt = signale, _trade_tracker, _viele_tracker, markt
    try:
        yield
    finally:
        ze.signale, ze._trade_art, ze._viele_art, rb.Markt = alt


def rechne(kurse: Kurse, cfg: dict, mit_zwillingen=True, ohne_kosten=False, spaeter=0):
    f = cfg["fenster"]
    if ohne_kosten:
        nacht = {k: {"long": 0.0, "short": 0.0} for k in cfg["kosten"]["nacht_pro_jahr"]}
        cfg = {**cfg, "kosten": {**cfg["kosten"], "rutschen_spread": 0.0, "nacht_pro_jahr": nacht}}
    with _diese_runde(kurse, ohne_kosten, spaeter):
        erg, tr = ze.rechne(kurse.arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], mit_zwillingen=mit_zwillingen)
    for n, e in erg.items():
        if e.get("urteil") == "bestanden" and cfg["regeln"][n].get("hoechstens_kandidat"):
            e["urteil"], e["hinweis"] = "Kandidat", "lag 2021 bis 2023 unter 1,0, darum höchstens Kandidat"
    return erg, tr


def tausch(tr: pd.DataFrame, cfg: dict) -> dict:
    """Je Fassung mit Tracker gegen dieselben Einstiege ohne ihn: Wie viele Verlierer wurden besser, wie viele Gewinner
    schlechter, und was macht das zusammen in R? Verglichen werden nur Trades, die beide Fassungen haben."""
    aus, spalten = {}, ["markt", "ein_utc", "R"]
    for name, (a, b) in cfg["vergleiche"]["paare"].items():
        x = tr.loc[tr["variante"] == b, spalten].merge(tr.loc[tr["variante"] == a, spalten], on=spalten[:2], suffixes=("_ohne", "_mit"))
        ohne, mit = x["R_ohne"].to_numpy(float), x["R_mit"].to_numpy(float)
        u, verlierer = mit - ohne, ohne <= 0
        aus[name] = {"gemeinsam": len(x), "verlierer": int(verlierer.sum()), "verlierer_besser": int((verlierer & (u > 1e-9)).sum()),
                     "verlierer_gewinn_R": round(float(u[verlierer].sum()), 1), "gewinner": int((~verlierer).sum()),
                     "gewinner_schlechter": int((~verlierer & (u < -1e-9)).sum()),
                     "gewinner_verlust_R": round(float(u[~verlierer].sum()), 1), "zusammen_R": round(float(u.sum()), 1)}
    return aus


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in RUNDEN:
        raise SystemExit(__doc__)
    runde, modus = argv[0], argv[1]
    if modus == "--festlegen":
        zeile = schluessel(runde) + sha256_text(vorab(runde).read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 3 or modus not in ("probelauf", "rechnen", "auskunft"):
        raise SystemExit(__doc__)
    arbeit, ziel = pathlib.Path(argv[2]), ergebnis(runde)
    fertig = pathlib.Path(str(ziel) + ".json").exists()
    cfg = lade_vorab(runde, pruefen=modus != "probelauf")
    if modus == "auskunft":
        if not fertig:
            raise SystemExit("Erst die Rechnung, dann die Auskunft.")
        kurse, aus = Kurse(arbeit, cfg), {}
        for name, wahl in (("ohne_kosten", {"ohne_kosten": True}), ("fuenf_minuten_spaeter", {"spaeter": 1})):
            erg, _ = rechne(kurse, cfg, mit_zwillingen=False, **wahl)
            aus[name] = {n: {x: e.get(x) for x in ("trades", "gewinnfaktor", "summe_R")} for n, e in erg.items()}
            print(name, {n: tuple(x.values()) for n, x in aus[name].items()})
        pathlib.Path(str(ziel) + "_auskunft.json").write_text(json.dumps(aus, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0
    if modus == "probelauf":
        saat = int(argv[3])
        kopf, ziel = {"modus": "erfundener Markt ohne Vorteil", "saat": saat}, arbeit / f"probelauf_{RUNDEN[runde]}_{saat}"
        kurse = Kurse(arbeit, cfg, saat)
    else:
        if fertig:
            raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
        kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(vorab(runde).read_text(encoding="utf-8")), "fenster": cfg["fenster"]}
        kurse = Kurse(arbeit, cfg)
    erg, tr = rechne(kurse, cfg)
    gr.zusatz(tr, erg)
    kopf["vergleiche"], kopf["tausch"] = ze.vergleiche(tr, cfg), tausch(tr, cfg)
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    print("\n".join(ze.schreibe_zeile(n, e) for n, e in erg.items()))
    for teil in ("vergleiche", "tausch"):
        print("\n".join(f"{n}: {v}" for n, v in kopf[teil].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
