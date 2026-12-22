"""Zeitebenen-Runde umgedreht und mit früheren Gewinnzielen (Kirons Fragen vom 22.12.2026 17:49 UTC).

Regeln stehen in suche/VORAB_zeitebenen_umgedreht.yaml und werden hier nur ausgeführt. Einstiege, Märkte, Kosten und
Zufallsvergleich kommen unverändert aus suche/zeitebenen.py und der versiegelten Vorlage suche/VORAB_zeitebenen.yaml.

    python -m suche.zeitebenen_umgedreht probelauf <Arbeit> <Saat>   Lauf auf erfundenen Märkten ohne Vorteil
    python -m suche.zeitebenen_umgedreht --festlegen                 schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.zeitebenen_umgedreht rechnen <Arbeit>            die Rechnung (nur mit passender Prüfsumme, nur einmal)
    python -m suche.zeitebenen_umgedreht auskunft <Arbeit>           danach ohne Kosten, 5 Minuten später und andere Startzeiten
"""
from __future__ import annotations

import contextlib
import json
import pathlib
import sys

import numpy as np
import yaml

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche import zeitebenen as ze
from suche.rueckblick import njit
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_zeitebenen_umgedreht.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_zeitebenen_umgedreht"
KEY = "VORAB_zeitebenen_umgedreht sha256 "
LAUFEN, HALBIEREN = 3, 4                                  # Spiegel von "abwarten" und von "sichern"
SPIEGEL_ART = {ze.AUSSTIEG["fest"]: ze.AUSSTIEG["fest"], ze.AUSSTIEG["abwarten"]: LAUFEN, ze.AUSSTIEG["sichern"]: HALBIEREN}


def lade_vorab(pruefen: bool = True) -> dict:
    """Die Vorlage mit den Regeln, Fassungen, Vergleichen und Hürden dieser Runde."""
    text = VORAB.read_text(encoding="utf-8")
    eigene = yaml.safe_load(text)["zeitebenen_umgedreht"]
    vorlage = ze.VORAB.read_text(encoding="utf-8")
    if sha256_text(vorlage) != eigene["vorlage"]["sha256"]:
        raise SystemExit(f"{ze.VORAB.name} ist nicht die Fassung, auf der {VORAB.name} aufbaut.")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    cfg = ze.lade_vorab(pruefen)
    maerkte = cfg["varianten"]["ausbruch_fest"]["maerkte"]
    return {**cfg, "vorlage_regeln": cfg["regeln"], "regeln": eigene["regeln"],
            "varianten": {n: {"regel": n, "maerkte": maerkte} for n in eigene["regeln"]},
            "vergleiche": eigene["vergleiche"], "huerden": eigene["huerden"], "auskunft": eigene["auskunft"]}


# ---------------------------------------------------------------------------------------------------------------------
# Die beiden neuen Ausstiege

_trade_alt = ze._trade_art                                # fest gebunden, weil _diese_runde den Namen in ze austauscht


@njit(cache=True)
def _trade_neu(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch):
    """Wie zeitebenen._trade_art (Arten 0 bis 2), dazu die Spiegel von "abwarten" und "sichern".
    Art 3 (laufen): Am Ziel wird nicht verkauft. Ab der nächsten Kerze liegt der Stop auf dem Einstiegskurs, das neue Ziel
    beim not_r-fachen Ziel-Abstand.
    Art 4 (halbieren): Auf halbem Weg zum Stop wird die Hälfte mit Verlust geschlossen. Ab der nächsten Kerze ist das
    Ziel des Rests der Einstiegskurs, der Stop bleibt.
    Berührt eine Kerze Stop und Ziel, zählt der Stop."""
    if art < 3:
        return _trade_alt(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch)
    n = o.shape[0]
    s0 = sp[i0] * kf
    if imax <= i0:
        imax = i0 + 1
    ref = o[i0]
    lang = d > 0
    e = ref + s0 if lang else ref
    null = s0 if lang else 0.0
    halb = -0.5 * sd
    zustand, fertig, anteil = 0, 0.0, 1.0
    j = i0
    while True:
        if j >= n:
            v = c[n - 1] - ref if lang else ref - (c[n - 1] + sp[n - 1] * kf)
            return n - 1, fertig + anteil * (v - null), e, zustand
        sj = sp[j] * kf
        if lang:
            vo, gut, schlecht = o[j] - ref, h[j] - ref, l[j] - ref
        else:
            vo, gut, schlecht = ref - (o[j] + sj), ref - (l[j] + sj), ref - (h[j] + sj)
        rs = rutsch * sj
        stop = null if (art == 3 and zustand == 1) else -sd
        if art == 3:
            ziel = not_r * zd
        else:
            ziel = null if zustand == 1 else zd
        if j > i0:
            if j >= imax:
                return j, fertig + anteil * (vo - null), e, zustand
            if vo <= stop:
                return j, fertig + anteil * (vo - rs - null), e, zustand
        if art == 4 and zustand == 0 and schlecht <= halb:
            marke = min(vo, halb) if j > i0 else halb     # springt die Eröffnung über die Marke, zählt die Eröffnung
            fertig, anteil, zustand = 0.5 * (marke - rs - null), 0.5, 1
            if schlecht <= stop:
                return j, fertig + anteil * (stop - rs - null), e, zustand
            j += 1
            continue
        if schlecht <= stop:
            return j, fertig + anteil * (stop - rs - null), e, zustand
        if gut >= ziel:
            return j, fertig + anteil * (ziel - null), e, zustand
        if art == 3 and zustand == 0 and gut >= zd:
            zustand = 1
        j += 1


@njit(cache=True)
def _viele_neu(o, h, l, c, sp, i0, d, sd, zd, art, not_r, imax, kf, rutsch):
    m = i0.shape[0]
    ex, pnl, ein = np.empty(m, np.int64), np.empty(m), np.empty(m)
    for q in range(m):
        ex[q], pnl[q], ein[q], _ = _trade_neu(o, h, l, c, sp, i0[q], d[q], sd[q], zd[q], art[q], not_r[q], imax[q],
                                              kf[q], rutsch)
    return ex, pnl, ein


# ---------------------------------------------------------------------------------------------------------------------
# Fassungen

def umdrehen(s: dict) -> dict:
    """Derselbe Einstieg in die andere Richtung, der alte Stop ist das Ziel und das alte Ziel der Stop."""
    return {**s, "d": -s["d"], "sd": s["zd"], "zd": s["sd"], "art": SPIEGEL_ART[s["art"]]}


def signale(name: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    r = cfg["regeln"][name]
    sig = ze.regel(m, cfg, {**cfg["gemeinsam"], **cfg["vorlage_regeln"][r["vorlage"]]}, termine)
    if r.get("spiegel"):
        sig = [umdrehen(s) for s in sig]
    if "ziel_anteil" in r:
        sig = [{**s, "zd": s["zd"] * float(r["ziel_anteil"])} for s in sig]
    k = int(cfg.get("spaeter_kerzen", 0))                  # nur für die Auskunft mit Verspätung
    return [{**s, "i0": s["i0"] + k} for s in sig if s["i0"] + k < m.n - 1] if k else sig


class _MarktOhneKosten(rb.Markt):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.sp = np.zeros_like(self.sp)


@contextlib.contextmanager
def _diese_runde(ohne_kosten: bool = False):
    alt = (ze.signale, ze._trade_art, ze._viele_art, rb.Markt)
    ze.signale, ze._trade_art, ze._viele_art = signale, _trade_neu, _viele_neu
    if ohne_kosten:
        rb.Markt = _MarktOhneKosten
    try:
        yield
    finally:
        ze.signale, ze._trade_art, ze._viele_art, rb.Markt = alt


def rechne(arbeit: pathlib.Path, cfg: dict, saat=None, mit_zwillingen=True, ohne_kosten=False):
    f = cfg["fenster"]
    if ohne_kosten:
        nacht = {k: {"long": 0.0, "short": 0.0} for k in cfg["kosten"]["nacht_pro_jahr"]}
        cfg = {**cfg, "kosten": {**cfg["kosten"], "rutschen_spread": 0.0, "nacht_pro_jahr": nacht}}
    with _diese_runde(ohne_kosten):
        return ze.rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat, mit_zwillingen=mit_zwillingen)


def auskunft(arbeit: pathlib.Path, cfg: dict) -> dict:
    """Nur Auskunft, ohne Zufallsvergleich und ohne Urteil: ohne alle Kosten, eine Fünf-Minuten-Kerze später gekauft und
    mit 4-Std.-Kerzen, die später beginnen."""
    laeufe = {"ohne_kosten": (cfg, True), "fuenf_minuten_spaeter": ({**cfg, "spaeter_kerzen": 1}, False)}
    for v in cfg["auskunft"]["startzeiten_min"]:
        laeufe[f"startzeit_{v}"] = ({**cfg, "gemeinsam": {**cfg["gemeinsam"], "versatz_min": int(v)}}, False)
    aus = {}
    for name, (c, ohne) in laeufe.items():
        erg, _ = rechne(arbeit, c, mit_zwillingen=False, ohne_kosten=ohne)
        aus[name] = {n: {x: e.get(x) for x in ("trades", "gewinnfaktor", "summe_R")} for n, e in erg.items()}
    return aus


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    fertig = pathlib.Path(str(ERGEBNIS) + ".json").exists()
    if modus == "probelauf":
        cfg, saat = lade_vorab(pruefen=False), int(argv[2])
        erg, tr = rechne(arbeit, cfg, saat=saat)
        ziel, kopf = arbeit / f"probelauf_umgedreht_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
    elif modus == "rechnen":
        cfg = lade_vorab(pruefen=True)
        if fertig:
            raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
        erg, tr = rechne(arbeit, cfg)
        ziel = ERGEBNIS
        kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": cfg["fenster"]}
    elif modus == "auskunft":
        cfg = lade_vorab(pruefen=True)
        if not fertig:
            raise SystemExit("Erst die Rechnung, dann die Auskunft.")
        aus = auskunft(arbeit, cfg)
        pathlib.Path(str(ERGEBNIS) + "_auskunft.json").write_text(json.dumps(aus, indent=1, ensure_ascii=False) + "\n",
                                                                  encoding="utf-8")
        for v, e in aus.items():
            print(v, {n: (x["trades"], x["gewinnfaktor"], x["summe_R"]) for n, x in e.items()})
        return 0
    else:
        raise SystemExit(__doc__)
    gr.zusatz(tr, erg)
    kopf["vergleiche"] = ze.vergleiche(tr, cfg)
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    print("\n".join(ze.schreibe_zeile(n, e) for n, e in erg.items()))
    print("\n".join(f"{n}: {v}" for n, v in kopf["vergleiche"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
