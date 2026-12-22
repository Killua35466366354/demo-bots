"""Chart-Blick vom 22.12.2026: Ein KI-Sprachmodell sieht anonyme Chart-Bilder an und sagt steigt, fällt oder nichts.

Regeln: suche/VORAB_chart_blick.yaml, versiegelt im Protokoll, bevor ein Bild ab 2024 gelesen wurde. Die Rechnung
(Kosten, Zwillinge, Hürden, Holm) ist die von suche/rueckblick.py über suche/grosse_runde.py, Einstieg, Stop und
Ausstieg sind die der Bild-Modelle aus suche/chart_muster.py.

So bleibt der Blick ehrlich, obwohl das Sprachmodell die Kurse der letzten Jahre aus seinem Training kennen könnte:
- Kein Name, kein Datum, keine Zahl auf dem Bild. Jeder Chart füllt seine Kachel, die Skala ist weg.
- Jeder Chart kommt zweimal vor, einmal echt und einmal auf den Kopf gestellt (1 durch Kurs), bei zwei verschiedenen
  Lesern. Wer nur "steigt" sagt, weil Märkte meistens steigen, liegt beim gespiegelten Bild genau falsch.
- Ein Leser sieht nie einen Chart, der die nächsten Tage eines anderen seiner Charts zeigt, auch nicht auf einem
  anderen Markt.
- Die Antworten werden committet, bevor gerechnet wird.

Aufruf:
    python -m suche.chart_blick bilder <Arbeit> <Ordner>            Bilder der Runde (erst nach dem Siegel)
    python -m suche.chart_blick probebilder <Arbeit> <Ordner>       Bilder aus den Jahren vor 2024 für die Probe
    python -m suche.chart_blick einsammeln <Ordner>                 prüft die Antworten und schreibt sie ins Repo
    python -m suche.chart_blick erkennungsbilder <Arbeit> <Ordner>  48 echte Charts, zu denen Markt und Monat geraten werden
    python -m suche.chart_blick zufall <Arbeit> <Anzahl> [<erste>]  Fehlalarm-Probe mit gewürfelten Antworten vor 2024
    python -m suche.chart_blick --festlegen                         schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.chart_blick rechnen <Arbeit>                    die Rechnung (nur mit passender Prüfsumme)
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import chart_muster as cm
from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_chart_blick.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_chart_blick"
ANTWORTEN = ROOT / "suche" / "chart_blick_antworten.csv"
ERKENNUNG = ROOT / "suche" / "chart_blick_erkennung.csv"
KEY = "VORAB_chart_blick sha256 "


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["chart_blick"]


# ---------------------------------------------------------------------------------------------------------------------
# Plan: welcher Chart auf welchem Bild steht

def chart_tage(tage_je_markt: list[np.ndarray], von: str, bis: str, anzahl: int, abstand_min: int) -> np.ndarray:
    """Gleichmäßig verteilte Handelstage, die in jedem Markt gültig sind."""
    alle = tage_je_markt[0]
    for t in tage_je_markt[1:]:
        alle = np.intersect1d(alle, t)
    alle = alle[(alle >= np.datetime64(von)) & (alle <= np.datetime64(bis))]
    tage = alle[np.rint(np.linspace(0, len(alle) - 1, anzahl)).astype(int)]
    for t in tage_je_markt:
        stelle = np.searchsorted(t, tage)
        if np.diff(stelle).min() < abstand_min:
            raise SystemExit("Die Chart-Tage liegen zu dicht beieinander")
    return tage


def plan(tage: np.ndarray, p: dict, gruppen: list[list[str]] | None = None) -> list[dict]:
    """Alle Kacheln. Chart-Tag Nummer s zeigt die Märkte der Gruppe s mod 2. Der echte Chart geht an Leser s mod 10,
    der gespiegelte an Leser (s + 5) mod 10. Je Leser ist die Reihenfolge gemischt."""
    gruppen = gruppen or p["gruppen"]
    leser, felder = int(p["leser"]), int(p["felder"])
    rng = np.random.default_rng(int(p["saat"]))
    je_leser: list[list[dict]] = [[] for _ in range(leser)]
    for s, tag in enumerate(tage):
        for markt in gruppen[s % len(gruppen)]:
            je_leser[s % leser].append({"markt": markt, "tag": str(tag), "gespiegelt": 0})
            je_leser[(s + leser // 2) % leser].append({"markt": markt, "tag": str(tag), "gespiegelt": 1})
    out = []
    for l, kacheln in enumerate(je_leser):
        for n, i in enumerate(rng.permutation(len(kacheln))):
            out.append({"leser": l + 1, "bild": n // felder + 1, "feld": n % felder + 1, **kacheln[i]})
    return out


def plan_erkennung(kacheln: list[dict], p: dict) -> list[dict]:
    """48 echte Charts der Runde für die Erkennungsprobe, neu gemischt auf vier Bildern."""
    echte = sorted((k for k in kacheln if not k["gespiegelt"]), key=lambda k: (k["tag"], k["markt"]))
    wahl = np.random.default_rng(int(p["saat"]) + 7).permutation(len(echte))[:int(p["erkennung"]["charts"])]
    felder = int(p["felder"])
    return [{**echte[i], "leser": 99, "bild": n // felder + 1, "feld": n % felder + 1} for n, i in enumerate(wahl)]


def erkannt(kacheln: list[dict], datei: pathlib.Path) -> dict:
    """Zählt, bei wie vielen Charts der geratene Markt, der Monat (auf einen Monat genau) und beides stimmt."""
    with open(datei, encoding="utf-8", newline="") as f:
        a = {(int(z["bild"]), int(z["feld"])): z for z in csv.DictReader(f)}
    if set(a) != {(k["bild"], k["feld"]) for k in kacheln}:
        raise SystemExit("Die Erkennungsprobe ist nicht vollständig")
    markt = monat = beides = 0
    for k in kacheln:
        z = a[(k["bild"], k["feld"])]
        m1 = z["markt"].strip() == k["markt"]
        ab = np.datetime64(z["monat"].strip(), "M") - np.datetime64(k["tag"], "M")
        m2 = abs(int(ab / np.timedelta64(1, "M"))) <= 1
        markt, monat, beides = markt + m1, monat + m2, beides + (m1 and m2)
    return {"charts": len(kacheln), "markt": markt, "monat": monat, "beides": beides}


def chart(tk: dict, tag: str, tage: int, linie: int, gespiegelt: bool) -> dict:
    """Die letzten Tageskerzen bis zum Tag, als Logarithmus, ohne Skala. Gespiegelt heißt 1 durch Kurs."""
    g = int(np.searchsorted(tk["tag"], np.datetime64(tag)))
    if tk["tag"][g] != np.datetime64(tag):
        raise SystemExit(f"{tag} ist kein Handelstag")
    if g - tage + 1 < 0:
        raise SystemExit(f"zu wenig Kurse vor dem {tag}")
    ma = pd.Series(tk["C"]).rolling(linie).mean().to_numpy()
    x = {n: np.log(tk[n][g - tage + 1:g + 1]) for n in "OHLC"}
    x["M"] = np.log(ma[g - tage + 1:g + 1])
    if not all(np.isfinite(x[n]).all() for n in "OHLC"):
        raise SystemExit(f"Lücke in den Tageskerzen vor dem {tag}")
    if gespiegelt:
        x = {"O": -x["O"], "H": -x["L"], "L": -x["H"], "C": -x["C"], "M": -x["M"]}
    unten, oben = np.nanmin(np.r_[x["L"], x["M"]]), np.nanmax(np.r_[x["H"], x["M"]])
    return {n: (v - unten) / (oben - unten) for n, v in x.items()}


def zeichne(kacheln: list[dict], tk: dict, p: dict, ziel: pathlib.Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    fig, achsen = plt.subplots(3, 4, figsize=(15.4, 11.4), facecolor="white")
    for ax in achsen.ravel():
        ax.set_xticks([]), ax.set_yticks([])
        ax.set_visible(False)
    for k in kacheln:
        ax = achsen.ravel()[k["feld"] - 1]
        ax.set_visible(True)
        c = chart(tk[k["markt"]], k["tag"], int(p["tage"]), int(p["linie_tage"]), bool(k["gespiegelt"]))
        i = np.arange(len(c["C"]))
        farbe = np.where(c["C"] >= c["O"], "#1a8f3c", "#d63a3a")
        ax.add_collection(LineCollection([[(a, u), (a, o)] for a, u, o in zip(i, c["L"], c["H"])], colors=farbe, lw=1.0))
        koerper = [[(a, min(o, s) - .002), (a, max(o, s) + .002)] for a, o, s in zip(i, c["O"], c["C"])]
        ax.add_collection(LineCollection(koerper, colors=farbe, lw=3.8, capstyle="butt"))
        ax.plot(i, c["M"], color="#3b6fd4", lw=1.2)
        ax.set_xlim(-1.5, len(i) + 1.5), ax.set_ylim(-.04, 1.04)
        ax.set_title(f"Feld {k['feld']}", loc="left", fontsize=13)
    fig.subplots_adjust(left=.01, right=.99, top=.965, bottom=.01, wspace=.04, hspace=.12)
    fig.savefig(ziel, dpi=100)
    plt.close(fig)


def male_alle(kacheln: list[dict], tk: dict, p: dict, ordner: pathlib.Path) -> int:
    n = 0
    for l in sorted({k["leser"] for k in kacheln}):
        (ordner / f"leser{l:02d}").mkdir(parents=True, exist_ok=True)
        for b in sorted({k["bild"] for k in kacheln if k["leser"] == l}):
            zeichne([k for k in kacheln if k["leser"] == l and k["bild"] == b], tk, p,
                    ordner / f"leser{l:02d}" / f"bild{b:02d}.png")
            n += 1
    return n


# ---------------------------------------------------------------------------------------------------------------------
# Antworten

def lies_antworten(datei: pathlib.Path) -> dict:
    """Je (Leser, Bild, Feld) Richtung (1, -1, 0), Sicherheit (1 bis 3) und Muster. Doppelte oder kaputte Zeilen
    brechen ab."""
    out: dict = {}
    with open(datei, encoding="utf-8", newline="") as f:
        for z in csv.DictReader(f):
            k = (int(z["leser"]), int(z["bild"]), int(z["feld"]))
            r, s = int(z["richtung"]), int(z["sicherheit"])
            if k in out or r not in (-1, 0, 1) or s not in (1, 2, 3):
                raise SystemExit(f"Antwort {k} doppelt oder ungültig")
            out[k] = {"richtung": r, "sicherheit": s, "muster": z["muster"].strip()}
    return out


def einsammeln(ordner: pathlib.Path, kacheln: list[dict], ziel: pathlib.Path) -> dict:
    """Setzt die Dateien antwort_leserNN.csv zusammen. Es muss für jede Kachel genau eine Antwort geben."""
    zeilen = []
    for l in sorted({k["leser"] for k in kacheln}):
        with open(ordner / f"antwort_leser{l:02d}.csv", encoding="utf-8", newline="") as f:
            for z in csv.DictReader(f):
                zeilen.append({"leser": l, **{x: z[x].strip() for x in ("bild", "feld", "richtung", "sicherheit", "muster")}})
    with open(ziel, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["leser", "bild", "feld", "richtung", "sicherheit", "muster"], lineterminator="\n")
        w.writeheader()
        w.writerows(zeilen)
    a = lies_antworten(ziel)
    soll = {(k["leser"], k["bild"], k["feld"]) for k in kacheln}
    if set(a) != soll:
        raise SystemExit(f"{len(soll - set(a))} Antworten fehlen, {len(set(a) - soll)} sind zu viel")
    return a


def blicke(kacheln: list[dict], antworten: dict) -> dict:
    """Je (Markt, Tag) die Antwort zum echten und zum gespiegelten Chart. Die gespiegelte Richtung ist schon
    zurückgedreht (fällt auf dem Kopf heißt steigt)."""
    out: dict = {}
    for k in kacheln:
        a = antworten[(k["leser"], k["bild"], k["feld"])]
        e = out.setdefault((k["markt"], k["tag"]), {})
        if k["gespiegelt"]:
            e["spiegel"] = -a["richtung"]
            e["spiegel_sicher"] = a["sicherheit"]
        else:
            e["echt"], e["echt_sicher"] = a["richtung"], a["sicherheit"]
    return out


def richtung(e: dict, p: dict) -> int:
    """Die Richtung eines Charts nach der Lesart der Variante."""
    if p["lesart"] == "echt":
        return e["echt"] if e["echt_sicher"] >= int(p["sicher_ab"]) else 0
    if p["lesart"] == "einig":
        return e["echt"] if e["echt"] == e["spiegel"] else 0
    if p["lesart"] == "spiegel":
        return e["spiegel"]
    raise SystemExit(f"unbekannte Lesart {p['lesart']}")


# ---------------------------------------------------------------------------------------------------------------------
# Rechnung

_BLICKE: dict = {}


def signale(regel: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    """Ein Trade je Chart mit Richtung, Einstieg, Stop und Ausstieg wie regel_bild in suche/chart_muster.py."""
    p = {**cfg["gemeinsam"]["handel"], **cfg["regeln"][regel]}
    h, sig = int(p["horizont_tage"]), []
    for (markt, tag), e in sorted(_BLICKE.items()):
        d = richtung(e, p) if markt == m.sym else 0
        if d == 0:
            continue
        g = int(np.searchsorted(m.gtag, np.datetime64(tag)))
        if g + h >= len(m.gtag) or m.gtag[g] != np.datetime64(tag) or not np.isfinite(m.atr_vor[g + 1]):
            continue
        i_ab = int(np.searchsorted(m.t, m.t0[m.gi[g + 1]] + np.timedelta64(int(cfg["daten"]["pause_min"]), "m")))
        if i_ab >= m.n - 1 or m.tix[i_ab] != m.gi[g + 1]:
            continue
        i0 = cm.einstieg(m, i_ab, p, termine)
        if i0 < 0 or m.tix[i0] != m.gi[g + 1]:
            continue
        sig.append({"i0": int(i0), "d": int(d), "sd": float(p["stop_atr"]) * float(m.atr_vor[g + 1]), "zd": 0.0,
                    "t_max": cm.rb_ny(m.gtag[g + h], int(p["aus_min"]))})
    return sig


def rechne(arbeit: pathlib.Path, cfg: dict, blick: dict, bis, fenster, mitte):
    alt = gr.signale
    gr.signale = signale
    _BLICKE.clear()
    _BLICKE.update(blick)
    try:
        return gr.rechne(arbeit, cfg, bis, fenster, mitte)
    finally:
        gr.signale = alt
        _BLICKE.clear()


def lade_kerzen(arbeit: pathlib.Path, cfg: dict, maerkte: list[str], bis=None) -> dict:
    return {s: cm.tageskerzen(gr.Markt(s, arbeit, cfg, bis)) for s in maerkte}


def runde(arbeit: pathlib.Path, cfg: dict, probe: bool) -> tuple[list[dict], dict]:
    """Plan und Tageskerzen der Runde oder der Probe (nur Kurse bis Ende 2023, ohne DAX)."""
    p = cfg["bilder"]
    a = p["probe"] if probe else p["runde"]
    gruppen = [[s for s in g if not (probe and s == "GRXEUR")] for g in p["gruppen"]]
    tk = lade_kerzen(arbeit, cfg, sum(gruppen, []), "2023-12-31T23:59" if probe else None)
    tage = chart_tage([t["tag"] for t in tk.values()], a["von"], a["bis"], int(p["chart_tage"]), int(p["abstand_min"]))
    return plan(tage, {**p, "saat": int(p["saat"]) + int(probe)}, gruppen), tk


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus = argv[0]
    if modus in ("bilder", "probebilder", "erkennungsbilder"):
        cfg = lade_vorab(pruefen=modus != "probebilder")
        kacheln, tk = runde(pathlib.Path(argv[1]), cfg, modus == "probebilder")
        if modus == "erkennungsbilder":
            kacheln = plan_erkennung(kacheln, cfg["bilder"])
        print(male_alle(kacheln, tk, cfg["bilder"], pathlib.Path(argv[2])), "Bilder,", len(kacheln), "Charts")
        return 0
    if modus == "einsammeln":
        cfg = lade_vorab()
        if ANTWORTEN.exists():
            raise SystemExit("Die Antworten stehen schon im Repo. Ein zweites Lesen ist nicht vorgesehen.")
        p = cfg["bilder"]
        n = int(p["chart_tage"]) * len(p["gruppen"][0]) * 2 // int(p["leser"])
        felder = [{"leser": l + 1, "bild": i // int(p["felder"]) + 1, "feld": i % int(p["felder"]) + 1}
                  for l in range(int(p["leser"])) for i in range(n)]
        print(len(einsammeln(pathlib.Path(argv[1]), felder, ANTWORTEN)), "Antworten")
        return 0
    arbeit = pathlib.Path(argv[1])
    if modus == "zufall":
        cfg = lade_vorab(pruefen=False)
        kacheln, _ = runde(arbeit, cfg, True)
        f = cfg["bilder"]["probe"]
        cfg["varianten"] = {n: {**v, "maerkte": [s for s in v["maerkte"] if s != "GRXEUR"]} for n, v in cfg["varianten"].items()}
        erste = int(argv[3]) if len(argv) > 3 else 0
        for saat in range(erste, erste + int(argv[2])):
            rng = np.random.default_rng(1000 + saat)
            a = {(k["leser"], k["bild"], k["feld"]): {"richtung": int(rng.choice([-1, 0, 1], p=[.4, .2, .4])),
                                                      "sicherheit": int(rng.integers(1, 4)), "muster": ""} for k in kacheln}
            erg, _t = rechne(arbeit, cfg, blicke(kacheln, a), "2023-12-31T23:59", (f["fenster_von"], f["fenster_bis"]), f["mitte"])
            for n, e in erg.items():
                print(json.dumps({"saat": saat, "variante": n, "trades": e["trades"], "gf": e["gewinnfaktor"],
                                  "z": e["zufall"]["z"], "pct": e["zufall"]["geschlagen_pct"], "urteil": e["urteil"]},
                                 ensure_ascii=False), flush=True)
        return 0
    if modus != "rechnen":
        raise SystemExit(__doc__)
    cfg = lade_vorab()
    if pathlib.Path(str(ERGEBNIS) + ".json").exists():
        raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
    kacheln, tk = runde(arbeit, cfg, False)
    probe = erkannt(plan_erkennung(kacheln, cfg["bilder"]), ERKENNUNG)
    blick = blicke(kacheln, lies_antworten(ANTWORTEN))
    f = cfg["fenster"]
    erg, tr = rechne(arbeit, cfg, blick, None, (f["von"], f["bis"]), f["mitte"])
    gr.zusatz(tr, erg)
    kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": f,
            "antworten_sha256": sha256_text(ANTWORTEN.read_text(encoding="utf-8")),
            "erkennung": {**probe, "gueltig": probe["beides"] < int(cfg["bilder"]["erkennung"]["ungueltig_ab"])},
            "treffer": treffer(blick, tk, int(cfg["gemeinsam"]["handel"]["horizont_tage"]))}
    rb.schreibe(erg, tr, cfg, ERGEBNIS, kopf)
    print(json.dumps({x: kopf[x] for x in ("erkennung", "treffer")}, ensure_ascii=False, indent=1))
    for n, e in erg.items():
        z = e.get("zufall", {})
        print(f"{n:14s} {e.get('trades', 0):4d} T  GF {e.get('gewinnfaktor')}  rob {e.get('gewinnfaktor_robust')}  Summe "
              f"{e.get('summe_R')}  H {e.get('haelfte_1', {}).get('gewinnfaktor')}/{e.get('haelfte_2', {}).get('gewinnfaktor')}  "
              f"2026 {e.get('jahr_2026', {}).get('gewinnfaktor')}  Zufall {z.get('geschlagen_pct')} %  z {z.get('z')}  "
              f"-> {e.get('urteil')} {e.get('durchgefallen_bei', '')}")
    return 0


def treffer(blick: dict, tk: dict, h: int) -> dict:
    """Auskunft: Wie oft stimmte die Richtung nach h Handelstagen, echt, gespiegelt und zusammen, und wie oft waren
    sich die beiden Leser desselben Charts einig."""
    zeilen = []
    for (markt, tag), e in blick.items():
        k = tk[markt]
        g = int(np.searchsorted(k["tag"], np.datetime64(tag)))
        if g + h < len(k["C"]):
            zeilen.append((e["echt"], e["spiegel"], 1 if k["C"][g + h] > k["C"][g] else -1))
    a = np.array(zeilen)
    echt, spiegel, y = a[:, 0], a[:, 1], a[:, 2]
    beide = (echt != 0) & (spiegel != 0)

    def quote(x):
        w = x != 0
        return {"antworten": int(w.sum()), "treffer_pct": round(100 * float((x[w] == y[w]).mean()), 1) if w.any() else None,
                "anteil_steigt_pct": round(100 * float((x[w] > 0).mean()), 1) if w.any() else None}
    return {"charts": len(a), "steigt_wirklich_pct": round(100 * float((y > 0).mean()), 1), "echt": quote(echt),
            "spiegel_zurueckgedreht": quote(spiegel), "beide_mit_richtung": int(beide.sum()),
            "davon_einig_pct": round(100 * float((echt[beide] == spiegel[beide]).mean()), 1) if beide.any() else None}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
