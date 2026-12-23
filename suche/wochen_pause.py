"""Wochen-Pause (suche/VORAB_wochen_pause.yaml, versiegelt 23.12.2026).

Kirons Nebengedanke: Nach einer schwachen Woche bis Montag aussetzen. Zwei Fassungen auf den Rückblick-Trades der elf
Bots des geplanten echten Kontos, 104 Handelswochen ab Sonntag 03.11.2024, 17:00 New York:
- bot_woche: Ein Bot, dessen geschlossene Trades der laufenden Woche zusammen unter 0 R liegen, öffnet bis zum
  Wochenende nichts Neues.
- gruppe_woche: Alle elf Bots öffnen nichts Neues, sobald ihre geschlossenen Trades der Woche zusammen −5 R oder tiefer
  liegen.
Gemessen gegen Pausen gleicher Lage und Länge in zufällig gewählten anderen Wochen, Holm über neun (mit den sieben
p-Werten der Verlust- und der Fenster-Sperre), mit Probelauf. Kein Bot, kein Konto, keine Order, kein Geld.

    python -m suche.wochen_pause probelauf    ohne und mit eingebautem Vorteil auf gemischten Trades, kein Ergebnis
    python -m suche.wochen_pause rechnen      das Urteil, nur nach dem Probelauf und nur einmal
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft
from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = Path(beweiskraft.__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_wochen_pause.yaml"
KEY = "VORAB_wochen_pause sha256 "
PROJEKT = Path("/mnt/project-files")
ARBEIT = PROJEKT / "verbesserung" / "schwarm-2026-12-23" / "rechnung"

FASSUNGEN = ("bot_woche", "gruppe_woche")
NEW_YORK = "America/New_York"
ERSTER_SONNTAG = pd.Timestamp("2024-11-03")
WOCHEN, HAELFTE = 104, 52
AB_2026 = pd.Timestamp("2026-01-01")          # wie die Spalte ein in UTC
GRUPPE_GRENZE = -5.0
EPS = 1e-9                                    # Rechenrest, damit ein Gleichstand bei 0 ein Gleichstand bleibt
SAAT, LAEUFE = 20261223, 10_000
SAAT_PROBE, PROBE_LAEUFE, PROBE_MISCHUNGEN, PROBE_HOECHSTENS = 20261224, 200, 500, 0.10
PROBE_VORTEIL, PROBE_P = 0.15, 0.0056
MIN_GESPERRT, MIN_WOCHEN = 100, 15
ALTE_P = {"bot_zwei_verluste": 0.2249, "markt_stop_24h": 0.0205, "gelernte_stunde": 0.3368,
          "kiron_15_von_20": 0.0125, "summe_20": 0.4778, "summe_10": 0.7471, "summe_40": 0.7846}
EURO_JE_R = 10


# --- Regel und Trades -------------------------------------------------------------------------------------------------

def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("suche/VORAB_wochen_pause.yaml steht so nicht im Protokoll. Nichts wird gerechnet.")
    return yaml.safe_load(text)["wochen_pause"]


def laden(cfg: dict) -> pd.DataFrame:
    pfad = PROJEKT / cfg["trades"]["datei"].replace("Projektordner ", "")
    if hashlib.sha256(pfad.read_bytes()).hexdigest() != cfg["trades"]["sha256"]:
        raise SystemExit(f"{pfad} hat eine andere Prüfsumme als in der Regeldatei. Nichts wird gerechnet.")
    roh = pd.read_csv(pfad)
    t = roh[roh["id"].isin(cfg["trades"]["bots"]) & (roh["live_moeglich"] == 1)]
    if set(t["id"]) != set(cfg["trades"]["bots"]) or set(t["einheit"]) != {"R"}:
        raise SystemExit("Ein Bot der Regeldatei fehlt in der Liste oder zählt nicht in R.")
    return vorbereiten(t)


def handelswoche(utc: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """Nummer der Handelswoche (0 beginnt am Sonntag 03.11.2024, 17:00 New York) und die Lage darin in Sekunden nach
    der Uhr in New York. Dieselbe Uhrzeit hat damit im Sommer und im Winter dieselbe Lage."""
    ny = pd.to_datetime(utc).dt.tz_localize("UTC").dt.tz_convert(NEW_YORK).dt.tz_localize(None)
    seit = ny - (ERSTER_SONNTAG + pd.Timedelta(hours=17))
    woche = seit // pd.Timedelta(days=7)
    lage = (seit - woche * pd.Timedelta(days=7)) // pd.Timedelta(seconds=1)
    return woche.to_numpy(dtype=np.int64), lage.to_numpy(dtype=np.int64)


def vorbereiten(t: pd.DataFrame) -> pd.DataFrame:
    """Spalten id, markt, ein, aus, r, dazu Woche und Lage. Nur Einstiege im Hauptzeitraum."""
    t = t[["id", "markt", "ein", "aus", "r"]].copy()
    t["ein"], t["aus"] = pd.to_datetime(t["ein"]), pd.to_datetime(t["aus"])
    if (t["aus"] < t["ein"]).any() or t.isna().any().any():
        raise SystemExit("Ein Trade schließt vor seinem Einstieg oder hat eine leere Angabe.")
    t["w_ein"], t["lage_ein"] = handelswoche(t["ein"])
    t["w_aus"], t["lage_aus"] = handelswoche(t["aus"])
    t = t[t["w_ein"].between(0, WOCHEN - 1)]
    return t.sort_values(["ein", "id", "markt", "aus"], kind="mergesort").reset_index(drop=True)


# --- Pause ------------------------------------------------------------------------------------------------------------

def grenze_erreicht(fassung: str, summe: float) -> bool:
    if fassung == "bot_woche":
        return summe < -EPS
    if fassung == "gruppe_woche":
        return summe <= GRUPPE_GRENZE + EPS
    raise ValueError(fassung)


class Ablauf:
    """Der feste Ablauf einer Trade-Liste. Die Zeiten bleiben, die R dürfen für den Probelauf gemischt werden."""

    def __init__(self, t: pd.DataFrame):
        self.t, self.n = t, len(t)
        self.w_ein, self.w_aus = t["w_ein"].to_numpy(), t["w_aus"].to_numpy()
        self.lage_ein, self.lage_aus = t["lage_ein"].to_numpy(), t["lage_aus"].to_numpy()
        self.r = t["r"].to_numpy(dtype=float)
        self.bots = sorted(t["id"].unique())
        self.je_bot = {b: np.flatnonzero((t["id"] == b).to_numpy()) for b in self.bots}
        self._ein, self._aus = t["ein"].tolist(), t["aus"].tolist()
        alle = np.arange(self.n)
        self.teile = {"bot_woche": [(b, i, self._gruppen(i)) for b, i in self.je_bot.items()],
                      "gruppe_woche": [("alle", alle, self._gruppen(alle))]}

    def _gruppen(self, nummern: np.ndarray) -> list[tuple[list[int], list[int]]]:
        """Je Zeitpunkt erst die Einstiege, dann die Schlüsse. So zählen für einen Einstieg nur Schlüsse strikt davor."""
        zeiten: dict = {}
        for j in nummern.tolist():
            zeiten.setdefault(self._ein[j], ([], []))[0].append(j)
            zeiten.setdefault(self._aus[j], ([], []))[1].append(j)
        return [zeiten[z] for z in sorted(zeiten)]

    def pausen(self, fassung: str, r: np.ndarray | None = None) -> tuple[np.ndarray, list[dict]]:
        """Welche Trades gesperrt sind, und jede Pause mit Bot, Woche und dem Trade, dessen Schluss sie auslöst."""
        r = self.r if r is None else r
        gesperrt, liste = np.zeros(self.n, dtype=bool), []
        for name, nummern, gruppen in self.teile[fassung]:
            beginn: dict[int, int] = {}
            woche, summe = None, 0.0
            for einstiege, schluesse in gruppen:
                for j in einstiege:
                    if int(self.w_ein[j]) in beginn:
                        gesperrt[j] = True
                gebucht = None
                for j in schluesse:
                    if gesperrt[j]:
                        continue
                    if woche != int(self.w_aus[j]):
                        woche, summe = int(self.w_aus[j]), 0.0
                    summe += r[j]
                    gebucht = j
                if gebucht is not None and woche < WOCHEN and woche not in beginn and grenze_erreicht(fassung, summe):
                    beginn[woche] = gebucht
            liste += [{"wer": name, "woche": w, "schluss": j, "nummern": nummern} for w, j in beginn.items()]
        return gesperrt, liste


# --- Messen -----------------------------------------------------------------------------------------------------------

def abstand_zum_mittel(a: Ablauf, r: np.ndarray) -> np.ndarray:
    d = np.empty(a.n)
    for i in a.je_bot.values():
        d[i] = r[i] - r[i].mean()
    return d


def verschiebe_tafel(a: Ablauf, pausen: list[dict], d: np.ndarray) -> np.ndarray:
    """Zeile w, Spalte v: Summe von d über die Trades, die alle Pausen der Woche w sperren würden, lägen sie in Woche v
    (gleiche Lage in der Woche, gleiche Bots). Auf der Diagonale stehen die echten Pausen."""
    tafel = np.zeros((WOCHEN, WOCHEN))
    for p in pausen:
        i = p["nummern"]
        i = i[a.lage_ein[i] > a.lage_aus[p["schluss"]]]
        tafel[p["woche"]] += np.bincount(a.w_ein[i], weights=d[i], minlength=WOCHEN)
    return tafel


def zufall_p(tafel: np.ndarray, laeufe: int, rng: np.random.Generator) -> tuple[float, float]:
    """Das echte T und p. Je Lauf eine Mischung der Wochen, dieselbe für alle Bots."""
    zeilen = np.arange(WOCHEN)
    echt = float(np.trace(tafel))
    kleiner = sum(float(tafel[zeilen, rng.permutation(WOCHEN)].sum()) <= echt + EPS for _ in range(laeufe))
    return echt, (1 + kleiner) / (laeufe + 1)


def mische_r(a: Ablauf, rng: np.random.Generator) -> np.ndarray:
    r = np.empty(a.n)
    for b in a.bots:
        r[a.je_bot[b]] = rng.permutation(a.r[a.je_bot[b]])
    return r


def probelauf(a: Ablauf, rng: np.random.Generator, verlust: float, laeufe: int = PROBE_LAEUFE,
              mischungen: int = PROBE_MISCHUNGEN) -> dict:
    """R je Bot mischen, Pausen neu bestimmen, p rechnen. verlust geht von jedem Trade nach Pausenbeginn zusätzlich ab.
    Diese Trades fallen weg, darum ändert der Abzug keine Pause."""
    ps, zahl = {f: [] for f in FASSUNGEN}, {f: [] for f in FASSUNGEN}
    for _ in range(laeufe):
        r = mische_r(a, rng)
        for f in FASSUNGEN:
            gesperrt, liste = a.pausen(f, r)
            d = abstand_zum_mittel(a, r - verlust * gesperrt)
            ps[f].append(zufall_p(verschiebe_tafel(a, liste, d), mischungen, rng)[1])
            zahl[f].append(int(gesperrt.sum()))
    return {f: {"laeufe": laeufe, "anteil_p_hoechstens_005": float(np.mean(np.array(ps[f]) <= 0.05)),
                "anteil_p_hoechstens_00056": float(np.mean(np.array(ps[f]) <= PROBE_P)),
                "gesperrt_mittel": float(np.mean(zahl[f]))} for f in FASSUNGEN}


# --- Auskunft ---------------------------------------------------------------------------------------------------------

def tiefstes_tal(aus: pd.Series, r: np.ndarray) -> float:
    """Größter Rückgang der Summe R vom bisherigen Hoch (Start 0), geschlossene Trades, gleiche Zeit zusammen gebucht."""
    if not len(r):
        return 0.0
    weg = pd.Series(r).groupby(pd.Series(aus).to_numpy()).sum().sort_index().cumsum().to_numpy()
    return float((np.maximum(np.maximum.accumulate(weg), 0.0) - weg).max())


def weg_zahlen(t: pd.DataFrame, bleibt: np.ndarray) -> dict:
    """Summe, Tal, schlechteste Woche und schlechtester Monat, nach dem Schluss gezählt. Monat nach Handelstagen."""
    x = t[bleibt]
    ny = x["aus"].dt.tz_localize("UTC").dt.tz_convert(NEW_YORK).dt.tz_localize(None)
    monat = (ny + pd.Timedelta(hours=7)).dt.strftime("%Y-%m")
    w, m = x["r"].groupby(x["w_aus"]).sum(), x["r"].groupby(monat).sum()
    return {"trades": len(x), "summe_r": float(x["r"].sum()), "tal": tiefstes_tal(x["aus"], x["r"].to_numpy()),
            "schlechteste_woche": float(w.min()), "schlechteste_woche_nr": int(w.idxmin()) + 1,
            "schlechtester_monat": float(m.min()), "schlechtester_monat_name": str(m.idxmin())}


def auskunft(a: Ablauf, gesperrt: np.ndarray, pausen: list[dict]) -> dict:
    ohne, mit = weg_zahlen(a.t, np.ones(a.n, dtype=bool)), weg_zahlen(a.t, ~gesperrt)
    faktor = mit["tal"] / ohne["tal"] if ohne["tal"] > 0 else 1.0
    je_bot = {}
    for b, i in a.je_bot.items():
        s, alle = float(a.r[i][gesperrt[i]].sum()), float(a.r[i].sum())
        je_bot[b] = {"trades": len(i), "gesperrt": int(gesperrt[i].sum()), "S": s, "summe_ohne": alle,
                     "summe_mit": alle - s, "wochen_mit_pause": len({p["woche"] for p in pausen if p["wer"] in (b, "alle")})}
    return {"ohne_pause": ohne, "mit_pause": mit, "je_bot": je_bot,
            "fester_einsatz_gleich_tief": {"anteil": faktor, "summe_r": faktor * ohne["summe_r"], "tal": faktor * ohne["tal"]}}


# --- Urteil -----------------------------------------------------------------------------------------------------------

def messen(a: Ablauf, fassung: str, laeufe: int, rng: np.random.Generator) -> dict:
    gesperrt, liste = a.pausen(fassung)
    d = abstand_zum_mittel(a, a.r)
    t_echt, p = zufall_p(verschiebe_tafel(a, liste, d), laeufe, rng)
    if abs(t_echt - float(d[gesperrt].sum())) > 1e-6:
        raise SystemExit("Die Tafel der Wochen passt nicht zu den gesperrten Trades. Nichts gilt.")
    g = a.t[gesperrt]
    return {"gesperrt": int(gesperrt.sum()), "pausen": len(liste), "wochen_mit_pause": len({x["woche"] for x in liste}),
            "wochen_mit_gesperrten": int(g["w_ein"].nunique()), "S": float(g["r"].sum()), "T": t_echt, "p": p,
            "S_haelfte_1": float(g.loc[g["w_ein"] < HAELFTE, "r"].sum()),
            "S_haelfte_2": float(g.loc[g["w_ein"] >= HAELFTE, "r"].sum()),
            "S_ab_2026": float(g.loc[g["ein"] >= AB_2026, "r"].sum()), "auskunft": auskunft(a, gesperrt, liste)}


def urteil(e: dict, holm: dict, probe_brauchbar: bool) -> dict:
    """Jede Hürde einzeln. Greift eine Fassung zu selten, gibt es kein Urteil."""
    if e["gesperrt"] < MIN_GESPERRT or e["wochen_mit_pause"] < MIN_WOCHEN:
        return {"wort": "greift zu selten", "bestanden": False, "huerden": {}}
    h = {"S unter 0": e["S"] < -EPS, "Holm": holm["bestanden"], "Hälfte 1 unter 0": e["S_haelfte_1"] < -EPS,
         "Hälfte 2 unter 0": e["S_haelfte_2"] < -EPS, "ab 2026 unter 0": e["S_ab_2026"] < -EPS,
         "Probelauf brauchbar": probe_brauchbar}
    ok = all(h.values())
    return {"wort": "bestanden" if ok else "durchgefallen", "bestanden": ok, "huerden": h}


def gesperrte_liste(a: Ablauf, fassung: str) -> pd.DataFrame:
    gesperrt, liste = a.pausen(fassung)
    beginn = {(p["wer"], p["woche"]): a.t["aus"].iloc[p["schluss"]] for p in liste}
    g = a.t[gesperrt][["id", "markt", "ein", "aus", "r", "w_ein"]].copy()
    g["pause_beginn"] = [beginn[(b if fassung == "bot_woche" else "alle", w)] for b, w in zip(g["id"], g["w_ein"])]
    g.insert(0, "fassung", fassung)
    g["w_ein"] += 1
    return g.rename(columns={"w_ein": "woche"})


# --- Aufruf -----------------------------------------------------------------------------------------------------------

def _stempel(cfg: dict) -> dict:
    return {"regel": "suche/VORAB_wochen_pause.yaml", "sha256": sha256_text(VORAB.read_text(encoding="utf-8")),
            "trades_sha256": cfg["trades"]["sha256"],
            "gerechnet_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")}


def _schreiben(ziel: Path, out: dict) -> None:
    ziel.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _nur_einmal(ziel: Path) -> None:
    if ziel.exists():
        raise SystemExit(f"{ziel} gibt es schon. Die Rechnung läuft nur einmal.")


def lauf_probe() -> dict:
    cfg, ziel = check_vorab(), ARBEIT / "wochen_pause_probelauf.json"
    _nur_einmal(ziel)
    a = Ablauf(laden(cfg))
    rng = np.random.default_rng(SAAT_PROBE)
    ohne = probelauf(a, rng, 0.0)
    for f in FASSUNGEN:
        ohne[f]["brauchbar"] = ohne[f]["anteil_p_hoechstens_005"] <= PROBE_HOECHSTENS
    print("ohne Vorteil", json.dumps(ohne, indent=1), flush=True)
    mit = probelauf(a, rng, PROBE_VORTEIL)
    print("mit Vorteil", json.dumps(mit, indent=1), flush=True)
    out = {**_stempel(cfg), "trades": a.n, "ohne_vorteil": ohne, "mit_vorteil": mit}
    _schreiben(ziel, out)
    return out


def lauf_urteil() -> dict:
    cfg, ziel, probe_datei = check_vorab(), ARBEIT / "wochen_pause.json", ARBEIT / "wochen_pause_probelauf.json"
    _nur_einmal(ziel)
    if not probe_datei.exists():
        raise SystemExit("Erst der Probelauf, dann das Urteil.")
    probe = json.loads(probe_datei.read_text(encoding="utf-8"))
    if (probe["sha256"], probe["trades_sha256"]) != (_stempel(cfg)["sha256"], cfg["trades"]["sha256"]):
        raise SystemExit("Der Probelauf gehört zu einer anderen Regel oder Trade-Liste.")
    a = Ablauf(laden(cfg))
    rng = np.random.default_rng(SAAT)
    erg = {f: messen(a, f, LAEUFE, rng) for f in FASSUNGEN}
    h = beweiskraft.holm({f: erg[f]["p"] for f in FASSUNGEN}, alpha=0.05, alte=ALTE_P)
    for f in FASSUNGEN:
        erg[f]["holm"] = h[f]
        erg[f]["urteil"] = urteil(erg[f], h[f], probe["ohne_vorteil"][f]["brauchbar"])
    out = {**_stempel(cfg), "trades": a.n, "alte_p": ALTE_P, "probelauf": {k: probe[k] for k in ("ohne_vorteil", "mit_vorteil")},
           "fassungen": erg}
    pd.concat([gesperrte_liste(a, f) for f in FASSUNGEN]).to_csv(ARBEIT / "wochen_pause_gesperrt.csv", index=False)
    _schreiben(ziel, out)
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["probelauf"]:
        lauf_probe()
    elif sys.argv[1:] == ["rechnen"]:
        print(json.dumps(lauf_urteil()["fassungen"], ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)
