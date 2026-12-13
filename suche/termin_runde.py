"""Ruhiger Termin-Bot vom 13.12.2026: der Tag vor einem Börsenfeiertag auf fünf Indizes und der Tag vor dem
EZB-Entscheid auf dem DAX, als eine Regel.

Regeln: suche/VORAB_termin_runde.yaml, versiegelt im Protokoll, bevor mit Kursen ab 2024 gerechnet wurde. Die Rechnung
(Kosten, höchstens ein Trade je Markt, Zwillinge, Hürden, Holm) ist die von suche/rueckblick.py über
suche/grosse_runde.py. Neu ist hier nur, woher die Tage kommen:

- Börsenfeiertage je Börse (NYSE, London, Xetra, Tokio) und die Tage der EZB-Entscheide aus suche/termin_kalender.yaml.
  Die Datei ist vor dem Siegel festgeschrieben (Prüfsumme in der Regeldatei), damit die Rechnung ohne fremdes Paket
  läuft und niemand die Tage nachträglich ändert.
- Gekauft wird zur Schlusszeit der eigenen Börse am vorletzten Börsentag vor dem Termin und verkauft zur Schlusszeit
  am letzten Börsentag davor (Schlusszeiten wie suche/rueckblick.SCHLUSS).

Aufruf:
    python -m suche.termin_runde --festlegen                 schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.termin_runde tage                        zeigt die Termin-Tage je Markt (ohne Kurse)
    python -m suche.termin_runde entwicklung <Arbeit>        nur Kurse bis Ende 2023, prüft das Programm, kein Ergebnis
    python -m suche.termin_runde probelauf <Arbeit> <Saat>   ganze Rechnung auf erfundenen Märkten ohne Vorteil
    python -m suche.termin_runde rechnen <Arbeit>            die Rechnung (nur mit passender Prüfsumme)

Die Kursdateien baut python -m suche.rueckblick_daten <Arbeit> SPXUSD NSXUSD GRXEUR UKXGBP JPXJPY.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche import youtube_runde as yr
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_termin_runde.yaml"
KALENDER = ROOT / "suche" / "termin_kalender.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_termin_runde"
KEY = "VORAB_termin_runde sha256 "
TAG = "datetime64[D]"


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    cfg = yaml.safe_load(text)["termin_runde"]
    soll = cfg["daten"]["kalender_sha256"]
    if pruefen and sha256_text(KALENDER.read_text(encoding="utf-8")) != soll:
        raise SystemExit(f"{KALENDER.name} passt nicht zur Prüfsumme in der Regeldatei.")
    return cfg


def kalender(pfad: pathlib.Path = KALENDER) -> dict:
    """{"feiertage": {Börse: Tage}, "ezb": Tage}, alle als datetime64[D], sortiert."""
    roh = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    tage = lambda xs: np.array(sorted(set(xs)), dtype=TAG)        # noqa: E731
    return {"feiertage": {k: tage(v) for k, v in roh["feiertage"].items()}, "ezb": tage(roh["ezb"])}


def boersentage(feiertage: np.ndarray, von: str = "2014-01-01", bis: str = "2027-01-31") -> np.ndarray:
    """Montag bis Freitag ohne die Feiertage der Börse."""
    alle = np.arange(np.datetime64(von, "D"), np.datetime64(bis, "D") + np.timedelta64(1, "D"))
    werktag = ((alle.astype(np.int64) + 3) % 7) < 5                 # 0 ist Montag (der 01.01.1970 war ein Donnerstag)
    return alle[werktag & ~np.isin(alle, np.asarray(feiertage, dtype=TAG))]


def vor_terminen(termine: np.ndarray, feiertage: np.ndarray) -> list[tuple[np.datetime64, np.datetime64]]:
    """Je Termin (Kalendertag) das Paar (vorletzter, letzter Börsentag strikt davor). Mehrere Termine mit demselben
    letzten Börsentag davor (Karfreitag und Ostermontag, Golden Week) geben ein Paar."""
    bt = boersentage(feiertage)
    paare = {}
    for t in np.asarray(termine, dtype=TAG):
        k = int(np.searchsorted(bt, t)) - 1                          # letzter Börsentag strikt vor t
        if k < 1:
            continue
        paare[bt[k]] = (bt[k - 1], bt[k])
    return [paare[d] for d in sorted(paare)]


def vor_feiertagen(feiertage: np.ndarray) -> list[tuple[np.datetime64, np.datetime64]]:
    """Jeder Börsenfeiertag (Montag bis Freitag) ist ein Termin."""
    return vor_terminen(feiertage, feiertage)


def kerze_zum_schluss(m, tag: np.datetime64, minute: int, zone: str, toleranz_min: int) -> int:
    """Die erste Kerze ab der Schlusszeit am Kalendertag tag (Ortszeit zone), wenn sie binnen toleranz_min kommt und zum
    Handelstag tag gehört. Sonst die letzte Kerze des Handelstags tag vor der Schlusszeit (verkürzte Tage wie Heiligabend).
    -1, wenn der Handelstag in den Kursen fehlt."""
    tag = np.datetime64(tag, "D")
    t = gr._ort_utc(np.array([tag], dtype=TAG), minute, zone)[0]
    i = int(yr._erste_ab(m, np.array([t]), toleranz_min)[0])
    if i >= 0 and m.tage[m.tix[i]] == tag:
        return i
    k = int(np.searchsorted(m.tage, tag))
    if k >= len(m.tage) or m.tage[k] != tag:
        return -1
    a, b = int(m.first[k]), int(m.first[k + 1]) if k + 1 < len(m.first) else int(m.n)
    j = int(np.searchsorted(m.t[a:b], t, side="right")) - 1
    return a + j if j >= 0 else -1


def termin_paare(sym: str, p: dict, kal: dict) -> list[tuple[np.datetime64, np.datetime64, str]]:
    """(Einstiegstag, Ausstiegstag, Teil) für einen Markt, nach Einstiegstag sortiert."""
    q = p["ort"][sym]
    fei = kal["feiertage"][q["boerse"]]
    out = [(a, b, "feiertag") for a, b in vor_feiertagen(fei)]
    if q.get("ezb"):
        out += [(a, b, "ezb") for a, b in vor_terminen(kal["ezb"], fei)]
    return zusammenlegen(out)


def zusammenlegen(paare: list) -> list:
    """Beginnt ein Paar an dem Tag, an dem ein anderes endet (oder ist es dasselbe Paar), wird durchgehalten: ein Trade
    vom früheren Einstieg bis zum späteren Ausstieg, Teil zum Beispiel "ezb+feiertag"."""
    out = []
    for a, b, t in sorted(paare, key=lambda x: (x[0], x[1], x[2])):
        if out and a <= out[-1][1]:
            a0, b0, t0 = out[-1]
            out[-1] = (a0, max(b0, b), "+".join(sorted(set(t0.split("+")) | {t})))
        else:
            out.append((a, b, t))
    return out


def regel_termin(m, cfg: dict, p: dict, kal: dict | None = None) -> list[dict]:
    """Kauf zur Schlusszeit am vorletzten Börsentag vor dem Termin, Verkauf zur Schlusszeit am letzten Börsentag davor.
    Beide Tage müssen gültige Handelstage in den Kursen sein. Notstop stop_atr mal ATR 14 bis zum Vortag des Einstiegs."""
    kal = kal or kalender()
    q = p["ort"][m.sym]
    zone, minute, tol = q["zone"], int(q["schluss_min"]), int(p["toleranz_min"])
    gueltig = set(np.asarray(m.gtag, dtype=TAG).tolist())
    sig = []
    for ein_tag, aus_tag, teil in termin_paare(m.sym, p, kal):
        if ein_tag.tolist() not in gueltig or aus_tag.tolist() not in gueltig:
            continue
        i0 = kerze_zum_schluss(m, ein_tag, minute, zone, tol)
        ie = kerze_zum_schluss(m, aus_tag, minute, zone, tol)
        if i0 < 0 or ie <= i0:
            continue
        g = int(m.gpos[m.tix[i0]])
        if g < 1 or not np.isfinite(m.atr_vor[g]):
            continue
        sig.append({"i0": i0, "d": 1, "sd": float(p["stop_atr"] * m.atr_vor[g]), "zd": 0.0,
                    "t_max": m.t[ie], "teil": teil})
    return sig


def signale(regel: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    p = cfg["regeln"][regel]
    if p["art"] == "termin":
        return regel_termin(m, cfg, p)
    raise SystemExit(f"unbekannte Art {p['art']} in Regel {regel}")


_GR_ECHTE_TRADES = gr.echte_trades
_TEILE: dict = {}                                                   # (Markt, Einstieg UTC) -> Teil


def echte_trades(m, sig: list[dict], cfg: dict) -> pd.DataFrame:
    """Wie grosse_runde.echte_trades. Merkt sich je Trade den Teil (feiertag oder ezb) für die Auskunft je Teil."""
    tr = _GR_ECHTE_TRADES(m, sig, cfg)
    teil = {int(s["i0"]): s.get("teil", "") for s in sig}
    for i0, t in zip(tr.get("i0", []), tr.get("ein_utc", [])):
        _TEILE[(m.sym, pd.Timestamp(t))] = teil.get(int(i0), "")
    return tr


def rechne(arbeit: pathlib.Path, cfg: dict, bis, fenster, mitte, saat=None):
    alt = gr.signale, gr.echte_trades
    gr.signale, gr.echte_trades = signale, echte_trades
    try:
        return gr.rechne(arbeit, cfg, bis, fenster, mitte, saat=saat)
    finally:
        gr.signale, gr.echte_trades = alt


def zeige_tage(cfg: dict) -> None:
    kal, f = kalender(), cfg["fenster"]
    p = cfg["regeln"]["termin_ruhig"]
    for sym in cfg["varianten"]["termin_ruhig"]["maerkte"]:
        paare = termin_paare(sym, p, kal)
        im = [x for x in paare if np.datetime64(f["von"]) <= x[0] <= np.datetime64(f["bis"])]
        teile = pd.Series([x[2] for x in im]).value_counts().to_dict()
        print(f"{sym}: {len(im)} Paare im Hauptfenster {teile}, {len(paare) - len(im)} außerhalb")


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if argv and argv[0] == "tage":
        zeige_tage(lade_vorab(pruefen=False))
        return 0
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    if modus == "entwicklung":
        cfg = lade_vorab(pruefen=False)
        erg, tr = rechne(arbeit, cfg, "2023-12-31T23:59", ("2019-01-01", "2023-12-29"), "2021-06-01")
        ziel, kopf = arbeit / "entwicklung_termin", {"modus": "entwicklung, nur Kurse bis Ende 2023, kein Ergebnis"}
    elif modus == "probelauf":
        cfg = lade_vorab(pruefen=False)
        saat = int(argv[2])
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"], saat=saat)
        ziel, kopf = arbeit / f"probelauf_termin_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
    elif modus == "rechnen":
        cfg = lade_vorab(pruefen=True)
        f = cfg["fenster"]
        erg, tr = rechne(arbeit, cfg, None, (f["von"], f["bis"]), f["mitte"])
        ziel = ERGEBNIS
        kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")),
                "kalender_sha256": sha256_text(KALENDER.read_text(encoding="utf-8")), "fenster": f}
    else:
        raise SystemExit(__doc__)
    gr.zusatz(tr, erg)
    if len(tr):                                        # die Trades hier sind schon nur die des Hauptfensters
        tr = tr.assign(teil=[_TEILE.get((s, pd.Timestamp(t)), "") for s, t in zip(tr["markt"], tr["ein_utc"])])
        for name, e in erg.items():
            w = tr[tr["variante"] == name]
            e["je_teil"] = {t: {"trades": int(len(x)), "gewinnfaktor": rb._rund(rb.pf(x["R"].to_numpy(float))),
                                "summe_R": rb._rund(x["R"].sum())} for t, x in w.groupby("teil")}
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    if modus == "rechnen":
        rb.schreibe(erg, tr, cfg, arbeit / "ergebnis_termin_runde", kopf)
    for n, e in erg.items():
        z, x = e.get("zufall", {}), e.get("zusatz", {})
        print(f"{n:16s} {e.get('trades', 0):5d} T  GF {e.get('gewinnfaktor')}  rob {e.get('gewinnfaktor_robust')}  "
              f"Summe {e.get('summe_R')}  Treffer {e.get('trefferquote')}  H {e.get('haelfte_1', {}).get('gewinnfaktor')}/"
              f"{e.get('haelfte_2', {}).get('gewinnfaktor')}  2026 {e.get('jahr_2026', {}).get('gewinnfaktor')}  "
              f"Zufall {z.get('geschlagen_pct')} %  z {z.get('z')}  größter Verlust {x.get('groesster_verlust_R')}  "
              f"je Markt {e.get('je_markt')}  je Teil {e.get('je_teil')}  -> {e.get('urteil')} {e.get('durchgefallen_bei', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
