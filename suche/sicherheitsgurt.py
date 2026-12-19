"""Sicherheitsgurt vom 19.12.2026: Einsatz wächst mit dem Konto, wird aber im Rückgang kleiner.

Regeln: suche/VORAB_sicherheitsgurt.yaml, versiegelt im Protokoll, bevor gerechnet wurde. Gerechnet wird auf den
Rückblick-Trades der neun Bots von V1 (wie suche/VORAB_v1_rueckgang.yaml) ein Konto mit 1.000 €, 2 % vom Kontostand je
Trade und jedem Trade 0,1 R schlechter. Der Gurt nimmt weniger Prozent, solange der Kontostand ein Stück unter seinem
bisherigen Hoch liegt. Verglichen wird mit einem festen kleineren Einsatz, der genauso tief fällt (fairer Vergleich),
dazu ein Zufallsvergleich mit gemischter Reihenfolge der Ergebnisse.

    python -m suche.sicherheitsgurt --festlegen           schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.sicherheitsgurt probelauf <Projekt>   Zufallsvergleich auf gemischten Reihenfolgen, kein Ergebnis
    python -m suche.sicherheitsgurt rechnen <Projekt>     die Rechnung (nur mit passender Prüfsumme, nur einmal)

Spricht mit keinem Broker und ändert keinen Bot.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche.buendel_max import margin_auffuellen
from suche.rueckblick import njit
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_sicherheitsgurt.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_sicherheitsgurt"
KEY = "VORAB_sicherheitsgurt sha256 "


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["sicherheitsgurt"]


def lade_trades(projekt: pathlib.Path, cfg: dict) -> pd.DataFrame:
    datei = projekt / cfg["trades"]["datei"]
    if hashlib.sha256(datei.read_bytes()).hexdigest() != cfg["trades"]["sha256"]:
        raise SystemExit(f"Trade-Datei {datei} passt nicht zur Regel.")
    t = margin_auffuellen(pd.read_csv(datei, parse_dates=["ein", "aus"]))
    return t[t.id.isin(cfg["trades"]["bots"])].sort_values(["ein", "id"]).reset_index(drop=True)


def ereignisse(t: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Feste Reihenfolge: je Minute zuerst die Schlüsse, dann die Eröffnungen. Ein Trade, der in derselben Minute
    schließt, in der er eröffnet, schließt nach seiner Eröffnung (wie suche/v1_rueckgang.py)."""
    ein = t.ein.to_numpy(dtype="datetime64[m]").astype(np.int64)
    aus = t.aus.to_numpy(dtype="datetime64[m]").astype(np.int64)
    ev = [(int(ein[j]), 1, j) for j in range(len(t))]
    ev += [(int(aus[j]), 2 if aus[j] == ein[j] else 0, j) for j in range(len(t))]
    ev.sort(key=lambda e: (e[0], e[1]))
    return np.array([e[2] for e in ev], np.int64), np.array([1 if e[1] == 1 else 0 for e in ev], np.int64)


@njit(cache=True)
def lauf(ev_j, ev_auf, r, mj, dd_ab, anteil, abzug, start):
    """Ein Konto. Einsatz je Trade = anteil[k] mal Kontostand, k die höchste Stufe mit Rückgang (vom Hoch des
    Kontostands aus geschlossenen Trades) mindestens dd_ab[k]. dd_ab[0] ist 0. Der Broker lässt einen Trade aus, wenn
    die offene Margin mit ihm über dem Kontostand läge. Gibt (Ende, tiefster Rückgang in %, ausgelassen) zurück."""
    n = r.shape[0]
    stake = np.zeros(n)
    marg = np.zeros(n)
    offen = np.zeros(n, np.bool_)
    stand = start
    spitze = start
    offen_m = 0.0
    tief = 0.0
    aus_broker = 0
    leer = False
    for q in range(ev_j.shape[0]):
        j = ev_j[q]
        if ev_auf[q] == 1:
            if leer:
                continue
            rueck = (spitze - stand) / spitze
            a = anteil[0]
            for k in range(dd_ab.shape[0]):
                if rueck >= dd_ab[k]:
                    a = anteil[k]
            s = a * stand
            m = mj[j] * s
            if offen_m + m > stand:
                aus_broker += 1
                continue
            offen[j] = True
            stake[j] = s
            marg[j] = m
            offen_m += m
        else:
            if not offen[j]:
                continue
            offen[j] = False
            offen_m -= marg[j]
            if abs(offen_m) < 1e-9:
                offen_m = 0.0
            stand += (r[j] - abzug) * stake[j]
            if stand > spitze:
                spitze = stand
            rueck = (spitze - stand) / spitze
            if rueck > tief:
                tief = rueck
            if stand <= 0:
                leer = True
    return stand, tief, aus_broker


class Konto:
    def __init__(self, t: pd.DataFrame, cfg: dict):
        self.t = t
        self.ev_j, self.ev_auf = ereignisse(t)
        self.r = t.r.to_numpy(float)
        self.mj = t.margin_je_r.to_numpy(float)
        k = cfg["konto"]
        self.abzug, self.start = float(k["abzug_R"]), float(k["start"])

    def mit(self, dd_ab, anteil, r=None) -> tuple[float, float, int]:
        rr = self.r if r is None else np.asarray(r, float)
        return lauf(self.ev_j, self.ev_auf, rr, self.mj, np.asarray(dd_ab, float), np.asarray(anteil, float),
                    self.abzug, self.start)

    def fest(self, anteil: float, r=None) -> tuple[float, float, int]:
        return self.mit([0.0], [anteil], r)

    def gleich_tief(self, ziel_tief: float, unten: float, oben: float, schritte: int, r=None) -> float:
        """Fester Einsatz mit demselben tiefsten Rückgang (Halbierung des Bereichs, schritte Mal)."""
        if self.fest(oben, r)[1] <= ziel_tief:
            return oben
        if self.fest(unten, r)[1] >= ziel_tief:
            return unten
        a, b = unten, oben
        for _ in range(schritte):
            c = 0.5 * (a + b)
            if self.fest(c, r)[1] <= ziel_tief:
                a = c
            else:
                b = c
        return a


def vergleich(k: Konto, gurt: dict, cfg: dict, r=None) -> dict:
    """Gurt gegen festen Einsatz mit gleich tiefem Rückgang. vorteil = Ende Gurt / Ende fest minus 1."""
    s = cfg["vergleich"]
    ende_g, tief_g, broker_g = k.mit(gurt["ab_rueckgang"], gurt["anteil"], r)
    c = k.gleich_tief(tief_g, float(s["fest_unten"]), float(s["fest_oben"]), int(s["schritte"]), r)
    ende_c, tief_c, broker_c = k.fest(c, r)
    ende_2, tief_2, _ = k.fest(float(cfg["konto"]["anteil"]), r)
    return {"ende_gurt": ende_g, "tief_gurt": tief_g, "broker_gurt": broker_g, "fest_gleich_tief": c,
            "ende_fest": ende_c, "tief_fest": tief_c, "broker_fest": broker_c, "ende_2pct": ende_2, "tief_2pct": tief_2,
            "vorteil": ende_g / ende_c - 1.0 if ende_c > 0 else float("nan")}


def teil(t: pd.DataFrame, von: str, bis: str) -> pd.DataFrame:
    ende = pd.Timestamp(bis) + pd.Timedelta(days=1)
    return t[(t.ein >= pd.Timestamp(von)) & (t.ein < ende)].reset_index(drop=True)


def zufall(k: Konto, gurt: dict, cfg: dict, echt: float, n: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    werte = np.empty(n)
    for q in range(n):
        werte[q] = vergleich(k, gurt, cfg, r=rng.permutation(k.r))["vorteil"]
    besser = int((werte >= echt).sum())
    return {"laeufe": n, "p": (1 + besser) / (n + 1), "geschlagen_pct": round(100.0 * float((werte < echt).mean()), 1),
            "vorteil_mittel": float(np.mean(werte)), "vorteil_streuung": float(np.std(werte, ddof=1))}


def holm(p: dict, alpha: float, anzahl: int) -> set:
    ok, noch = set(), True
    for rang, (wert, name) in enumerate(sorted((v, n) for n, v in p.items())):
        noch = noch and wert <= alpha / (anzahl - rang)
        if noch:
            ok.add(name)
    return ok


def rechne(projekt: pathlib.Path, cfg: dict) -> dict:
    t = lade_trades(projekt, cfg)
    f = cfg["fenster"]
    teile = {"ganz": (f["von"], f["bis"]), "haelfte_1": (f["von"], f["mitte_bis"]),
             "haelfte_2": (f["mitte_von"], f["bis"]), "jahr_2026": ("2026-01-01", f["bis"])}
    konten = {name: Konto(teil(t, a, b), cfg) for name, (a, b) in teile.items()}
    z = cfg["zufall"]
    erg = {"trades": {name: int(len(k.r)) for name, k in konten.items()}, "gurte": {}, "auskunft_fest": {}}
    pw = {}
    for name, gurt in cfg["gurte"].items():
        e = {teil_name: vergleich(k, gurt, cfg) for teil_name, k in konten.items()}
        e["zufall"] = zufall(konten["ganz"], gurt, cfg, e["ganz"]["vorteil"], int(z["laeufe"]), int(z["saat"]))
        pw[name] = e["zufall"]["p"]
        erg["gurte"][name] = e
    ok_holm = holm(pw, float(cfg["huerden"]["holm_alpha"]), int(cfg["huerden"]["holm_anzahl"]))
    for name, e in erg["gurte"].items():
        gruende = [x for x in ("ganz", "haelfte_1", "haelfte_2", "jahr_2026") if not e[x]["vorteil"] > 0]
        if e["ganz"]["tief_gurt"] >= e["ganz"]["tief_2pct"] - 1e-12:
            gruende.append("Gurt greift nicht")
        if e["zufall"]["geschlagen_pct"] < float(cfg["huerden"]["min_rang_pct"]):
            gruende.append("Zufall 95 %")
        if name not in ok_holm:
            gruende.append("Holm")
        e["durchgefallen_bei"] = gruende
        e["urteil"] = "bestanden" if not gruende else "durchgefallen"
    for a in cfg["auskunft_fest"]:
        ende, tief, broker = konten["ganz"].fest(float(a))
        erg["auskunft_fest"][str(a)] = {"ende": ende, "tief": tief, "broker_aus": broker}
    return erg


def probelauf(projekt: pathlib.Path, cfg: dict, n: int, n_zufall: int, seed: int) -> dict:
    """Ob der Zufallsvergleich ehrlich ist: n gemischte Reihenfolgen gelten als die echte, je mit n_zufall Läufen.
    Ohne Vorteil sollte etwa jede zwanzigste unter p 0,05 fallen."""
    t = lade_trades(projekt, cfg)
    f = cfg["fenster"]
    k = Konto(teil(t, f["von"], f["bis"]), cfg)
    rng = np.random.default_rng(seed)
    out = {}
    for name, gurt in cfg["gurte"].items():
        ps = []
        for q in range(n):
            r = rng.permutation(k.r)
            kq = Konto.__new__(Konto)
            kq.__dict__.update(k.__dict__)
            kq.r = r
            echt = vergleich(kq, gurt, cfg)["vorteil"]
            ps.append(zufall(kq, gurt, cfg, echt, n_zufall, seed + 1 + q)["p"])
        ps = np.array(ps)
        out[name] = {"laeufe": n, "anteil_p_0_05": float((ps <= 0.05).mean()), "p_mittel": float(ps.mean())}
    return out


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, projekt = argv[0], pathlib.Path(argv[1])
    if modus == "probelauf":
        cfg = lade_vorab(pruefen=False)
        p = cfg["probelauf"]
        print(json.dumps(probelauf(projekt, cfg, int(p["laeufe"]), int(p["zufall_laeufe"]), int(p["saat"])), indent=1))
        return 0
    if modus != "rechnen":
        raise SystemExit(__doc__)
    cfg = lade_vorab(pruefen=True)
    ziel = pathlib.Path(str(ERGEBNIS) + ".json")
    if ziel.exists():
        raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
    erg = rechne(projekt, cfg)
    kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8"))}
    ziel.write_text(json.dumps({"kopf": kopf, **erg}, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    print(json.dumps(erg, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
