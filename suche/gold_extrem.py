"""Gold-Extrem-Runde vom 23.12.2026: Kirons Frage, ob ein Trade lohnt, wenn Gold auf einmal besonders tief oder hoch
steht, und ob sich die Richtung für den Tag und die Nacht aus alten Zahlen vorhersagen lässt.

Regeln: suche/VORAB_gold_extrem.yaml, versiegelt im Protokoll, bevor mit Kursen ab 2024 gerechnet wurde. Die Rechnung
(Kosten, höchstens ein Trade, Zwillinge, Hürden, Holm) ist die von suche/rueckblick.py über suche/grosse_runde.py. Neu
sind hier nur die Einstiege:

- Zu jeder vollen Stunde wird gemessen, wie weit Gold in den letzten 276 Fünf-Minuten-Kerzen (ein Handelstag) gelaufen
  ist und wie weit es vom Schnitt der letzten 20 Tagesschlüsse weg ist, beides in ATR 14 der Tage bis zum Vortag.
- Bedingung "Grund": Der Dollar-Korb lief in derselben Zeit gegen Gold (mindestens 0,5 Streuungen), oder in den letzten
  24 Stunden war Fed, US-Inflation oder US-Arbeitsmarkt.
- Zwei Modelle schätzen aus Zahlen, die vorher feststehen, ob Gold am Tag (9 bis 21 Uhr Berlin) oder in der Nacht (21
  bis 9 Uhr Berlin) steigt. Gelernt wird jedes Jahr neu, nur aus den Jahren davor.

Aufruf:
    python -m suche.gold_extrem --festlegen                 schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.gold_extrem entwicklung <Arbeit>        nur Kurse bis Ende 2023, prüft das Programm, kein Ergebnis
    python -m suche.gold_extrem probelauf <Arbeit> <Saat>   ganze Rechnung auf erfundenen Märkten ohne Vorteil
    python -m suche.gold_extrem rechnen <Arbeit>            die Rechnung (nur mit passender Prüfsumme)

Die Kursdateien baut python -m suche.rueckblick_daten <Arbeit> XAUUSD XAGUSD EURUSD USDJPY GBPUSD USDCAD USDCHF SPXUSD.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import grosse_runde as gr
from suche import rueckblick as rb
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_gold_extrem.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_gold_extrem"
KEY = "VORAB_gold_extrem sha256 "
MIN = rb.MIN
BERLIN = "Europe/Berlin"


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["gold_extrem"]


# ---------------------------------------------------------------------------------------------------------------------
# Andere Märkte zu einem Zeitpunkt

def log_kurs(m, zeit: np.ndarray, max_alter_min: int) -> np.ndarray:
    """Logarithmus des Schlusses der letzten Kerze, die zur Zeit schon fertig war. Ist sie älter als max_alter_min
    Minuten, gibt es keinen Wert. Wochenenden zählen als Lücke, darum geht das Alter gegen die Eröffnungszeit."""
    i = np.searchsorted(m.t + 5 * MIN, zeit, side="right") - 1
    ic = np.maximum(i, 0)
    alt = (zeit - (m.t[ic] + 5 * MIN)) / MIN
    return np.where((i >= 0) & (alt <= max_alter_min), np.log(m.c[ic]), np.nan)


def dollar_weg(m, von: np.ndarray, bis: np.ndarray, p: dict) -> np.ndarray:
    """Bewegung des Dollar-Korbs (Logarithmus, plus heißt Dollar stärker) zwischen zwei Zeitpunkten."""
    summe = np.zeros(len(von))
    for sym, gewicht in p["korb"].items():
        pm = gr.partner(m, sym)
        summe += gewicht * (log_kurs(pm, bis, p["max_alter_min"]) - log_kurs(pm, von, p["max_alter_min"]))
    return summe


# ---------------------------------------------------------------------------------------------------------------------
# Extreme

def messpunkte(m, p: dict) -> dict:
    """Alle vollen Stunden mit einer 5-Minuten-Kerze: Weg der letzten p["kerzen"] Kerzen und Abstand vom Tagesschnitt."""
    n = int(p["kerzen"])
    voll = m.t.astype("datetime64[m]").astype(np.int64) % 60 == 0
    g = m.gpos[m.tix]
    i = np.flatnonzero(voll & (g >= 1))
    i = i[i > n]
    gi = g[i]
    sma = pd.Series(m.gc).rolling(int(p["schnitt_tage"])).mean().to_numpy()
    sma_vor = np.r_[np.nan, sma[:-1]]
    atr = m.atr_vor[gi]
    kurs = m.c[i - 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        weg = (kurs - m.c[i - 1 - n]) / atr
        abstand = (kurs - sma_vor[gi]) / atr
    return {"i": i, "g": gi, "atr": atr, "weg": weg, "abstand": abstand, "trend": m.trend_vor[gi]}


def frisch(x: np.ndarray, schwelle: float) -> np.ndarray:
    """plus 1, wenn x die Schwelle nach oben erreicht und am Messpunkt davor noch nicht, minus 1 spiegelbildlich."""
    hoch, tief = x >= schwelle, x <= -schwelle
    neu_hoch, neu_tief = hoch & ~np.r_[False, hoch[:-1]], tief & ~np.r_[False, tief[:-1]]
    return neu_hoch.astype(np.int64) - neu_tief.astype(np.int64)


def grund(m, mp: dict, seite: np.ndarray, p: dict, termine: np.ndarray) -> np.ndarray:
    """Hatte die Bewegung einen sichtbaren Grund? Dollar-Korb lief gegen Gold oder ein großer US-Termin war in den
    letzten 24 Stunden. Die Streuung des Korbs kommt nur aus den Messpunkten davor. Ohne Dollar-Wert kein Grund."""
    n = int(p["kerzen"])
    jetzt = m.t[mp["i"]]
    weg = dollar_weg(m, m.t[mp["i"] - 1 - n] + 5 * MIN, jetzt, p)
    streu = pd.Series(weg).rolling(int(p["streuung_punkte"]), min_periods=int(p["streuung_punkte"]) // 2).std().shift(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        dollar = np.nan_to_num(-seite * weg / streu.to_numpy(), nan=0.0) >= float(p["dollar_streuungen"])
    k = np.searchsorted(termine, jetzt, side="right") - 1
    termin = np.zeros(len(jetzt), bool)
    if len(termine):
        termin = (k >= 0) & ((jetzt - termine[np.maximum(k, 0)]) <= np.timedelta64(int(p["termin_stunden"]), "h"))
    return dollar | termin


def regel_extrem(m, cfg: dict, p: dict, termine: np.ndarray) -> list[dict]:
    p = {**cfg["messung"], **p}
    mp = messpunkte(m, p)
    seite = frisch(mp[p["mass"]], float(p["schwelle"]))
    ok = seite != 0
    if p.get("bedingung") in ("mit_grund", "ohne_grund"):
        g = grund(m, mp, seite, p, termine)
        ok &= g if p["bedingung"] == "mit_grund" else ~g
    elif p.get("bedingung") == "gegen_trend":
        ok &= mp["trend"] == -seite
    elif p.get("bedingung"):
        raise SystemExit(f"unbekannte Bedingung {p['bedingung']}")
    richtung = seite if p["handel"] == "weiter" else -seite
    a, b = p["sperre_utc"]
    sig = []
    for q in np.flatnonzero(ok):
        i0 = int(mp["i"][q])
        utc_min = int((m.t[i0] - m.t[i0].astype("datetime64[D]")) / MIN)
        if a <= utc_min <= b or m.ms17[i0] < cfg["daten"]["pause_min"] or not np.isfinite(mp["atr"][q]):
            continue
        t_max = m.t[i0] + np.timedelta64(int(p["halte_stunden"]), "h")
        if np.asarray(pd.DatetimeIndex([t_max]).weekday)[0] >= 5:         # Freitag: das Wochenende zählt nicht mit
            t_max = t_max + np.timedelta64(48, "h")
        sig.append({"i0": i0, "d": int(richtung[q]), "sd": float(p["stop_atr"] * mp["atr"][q]), "zd": 0.0, "t_max": t_max})
    return sig


# ---------------------------------------------------------------------------------------------------------------------
# Tag und Nacht

def fenster_zeiten(gtag: np.ndarray, fenster: str) -> tuple[np.ndarray, np.ndarray]:
    """Beginn und Ende je Handelstag in UTC. TAG ist 9 bis 21 Uhr Berlin, NACHT 21 Uhr bis 9 Uhr des nächsten
    Handelstags (freitags bis Montag). Der letzte Tag hat keine Nacht (NaT)."""
    def berlin(tage, stunde):
        d = pd.DatetimeIndex(tage) + pd.Timedelta(hours=stunde)
        return d.tz_localize(BERLIN).tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    neun, abend = berlin(gtag, 9), berlin(gtag, 21)
    if fenster == "TAG":
        return neun, abend
    if fenster == "NACHT":
        return abend, np.r_[neun[1:], np.datetime64("NaT", "ns")]
    raise SystemExit(f"unbekanntes Fenster {fenster}")


def merkmale(m, cfg: dict, p: dict, termine: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[str]]:
    """Je Handelstag: Einstiegskerze (minus 1 ohne), Ausstiegszeit, Merkmale aus Werten vor dem Einstieg und das
    Ergebnis (1 = Kurs am Ende höher als am Anfang, nan ohne Fenster)."""
    von, bis = fenster_zeiten(m.gtag, p["fenster"])
    i = np.searchsorted(m.t, von)
    ic = np.minimum(i, m.n - 1)
    ok = (i < m.n - 1) & ((m.t[ic] - von) <= np.timedelta64(int(p["toleranz_min"]), "m")) & (m.tix[ic] == m.gi)
    ok &= np.isfinite(m.atr_vor) & ~np.isnat(bis) & (ic > max(p["wege_kerzen"]))
    j = np.minimum(np.searchsorted(m.t, np.where(np.isnat(bis), m.t[-1], bis)), m.n - 1)
    y = np.where(ok & (j > ic), (m.o[j] > m.o[ic]).astype(float), np.nan)
    atr, kurs = m.atr_vor, m.c[np.maximum(ic - 1, 0)]
    sp, namen = [], []
    for n in p["wege_kerzen"]:
        sp.append((kurs - m.c[np.maximum(ic - 1 - n, 0)]) / (atr * np.sqrt(n / 276.0)))
        namen.append(f"gold_{n}")
    for n in p["schnitt_tage"]:
        sma = np.r_[np.nan, pd.Series(m.gc).rolling(n).mean().to_numpy()[:-1]]
        sp.append((kurs - sma) / (atr * np.sqrt(n)))
        namen.append(f"abstand_{n}")
    sp.append(m.trend_vor.astype(float))
    namen.append("trend")
    alter = cfg["messung"]
    for n in p["fremde_kerzen"]:
        a = m.t[np.maximum(ic - 1 - n, 0)] + 5 * MIN
        sp.append(dollar_weg(m, a, von, alter))
        namen.append(f"dollar_{n}")
        for sym in p["fremde"]:
            pm = gr.partner(m, sym)
            sp.append(log_kurs(pm, von, p["fremde_alter_min"]) - log_kurs(pm, a, p["fremde_alter_min"]))
            namen.append(f"{sym}_{n}")
    for reihe in p["reihen"]:
        w0, _ = gr.vor(reihe, m.gtag, 0, 1)                                # lag 1: Werte erscheinen am Tag danach
        w5, _ = gr.vor(reihe, m.gtag, 5, 1)
        sp += [w0, w0 - w5]
        namen += [reihe, f"{reihe}_5"]
    im_fenster = np.array([bool(len(termine)) and bool(((termine >= a) & (termine < b)).any()) if not np.isnat(b) else False
                           for a, b in zip(von, bis)])
    sp.append(im_fenster.astype(float))
    namen.append("termin_im_fenster")
    wt = np.asarray(pd.DatetimeIndex(m.gtag).weekday)
    for w in range(4):
        sp.append((wt == w).astype(float))
        namen.append(f"wochentag_{w}")
    return np.where(ok, ic, -1), bis, np.column_stack(sp), y, namen


def schaetzung(m, cfg: dict, p: dict, termine: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    i, bis, X, y, _ = merkmale(m, cfg, p, termine)
    return i, bis, gr.vorhersagen(m.gtag, X, y, p), y


def regel_modell(m, cfg: dict, p: dict, termine: np.ndarray) -> list[dict]:
    i, bis, q, _ = schaetzung(m, cfg, p, termine)
    sig = []
    for g in np.flatnonzero((i >= 0) & np.isfinite(q)):
        d = 1 if q[g] >= 0.5 + p["abstand"] else (-1 if q[g] <= 0.5 - p["abstand"] else 0)
        if d:
            sig.append({"i0": int(i[g]), "d": d, "sd": float(p["stop_atr"] * m.atr_vor[g]), "zd": 0.0, "t_max": bis[g]})
    return sig


def trefferquote(arbeit: pathlib.Path, cfg: dict, bis, fenster, saat=None) -> dict:
    """Nur Auskunft: Wie oft lag das Modell richtig, wenn es jeden Tag eine Richtung nennen müsste, und wie oft wäre
    "Gold steigt immer" richtig gewesen?"""
    term, aus = rb.termine_utc(), {}
    for name, v in cfg["varianten"].items():
        p = cfg["regeln"][v["regel"]]
        if p["art"] != "modell":
            continue
        m = gr.partner(gr.Markt("XAUUSD", arbeit, cfg, bis, saat), "XAUUSD")
        i, _, q, y = schaetzung(m, cfg, p, term)
        ok = (i >= 0) & np.isfinite(q) & np.isfinite(y)
        ok &= (m.gtag >= np.datetime64(fenster[0])) & (m.gtag <= np.datetime64(fenster[1]))
        aus[name] = {"faelle": int(ok.sum()), "modell_pct": rb._rund(100 * ((q[ok] >= 0.5) == (y[ok] == 1)).mean(), 1),
                     "steigt_immer_pct": rb._rund(100 * (y[ok] == 1).mean(), 1),
                     "brier": rb._rund(((q[ok] - y[ok]) ** 2).mean(), 4)}
    return aus


# ---------------------------------------------------------------------------------------------------------------------

def signale(regel: str, m, cfg: dict, termine: np.ndarray) -> list[dict]:
    p = cfg["regeln"][regel]
    if p["art"] == "extrem":
        return regel_extrem(m, cfg, p, termine)
    if p["art"] == "modell":
        return regel_modell(m, cfg, p, termine)
    raise SystemExit(f"unbekannte Art {p['art']} in Regel {regel}")


def rechne(arbeit: pathlib.Path, cfg: dict, bis, fenster, mitte, saat=None):
    alt = gr.signale
    gr.signale = signale
    try:
        return gr.rechne(arbeit, cfg, bis, fenster, mitte, saat=saat)
    finally:
        gr.signale = alt


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        zeile = KEY + sha256_text(VORAB.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) < 2:
        raise SystemExit(__doc__)
    modus, arbeit = argv[0], pathlib.Path(argv[1])
    cfg, bis, saat = lade_vorab(pruefen=modus == "rechnen"), None, None
    fenster, mitte = (cfg["fenster"]["von"], cfg["fenster"]["bis"]), cfg["fenster"]["mitte"]
    if modus == "entwicklung":
        bis, fenster, mitte = "2023-12-31T23:59", ("2021-03-01", "2023-12-29"), "2022-08-01"
        ziel, kopf = arbeit / "entwicklung_extrem", {"modus": "entwicklung, nur Kurse bis Ende 2023, kein Ergebnis"}
    elif modus == "probelauf":
        saat = int(argv[2])
        ziel, kopf = arbeit / f"probelauf_extrem_{saat}", {"modus": "erfundener Markt ohne Vorteil", "saat": saat}
    elif modus == "rechnen":
        if pathlib.Path(str(ERGEBNIS) + ".json").exists():
            raise SystemExit("Die Rechnung lief schon. Ein zweiter Lauf ist nicht vorgesehen (keine Nachbesserung).")
        ziel = ERGEBNIS
        kopf = {"modus": "Rechnung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "fenster": cfg["fenster"]}
    else:
        raise SystemExit(__doc__)
    erg, tr = rechne(arbeit, cfg, bis, fenster, mitte, saat=saat)
    gr.zusatz(tr, erg)
    kopf["trefferquote_modelle"] = trefferquote(arbeit, cfg, bis, fenster, saat)
    rb.schreibe(erg, tr, cfg, ziel, kopf)
    for n, e in erg.items():
        z, x = e.get("zufall", {}), e.get("zusatz", {})
        print(f"{n:20s} {e.get('trades', 0):4d} T  GF {e.get('gewinnfaktor')}  rob {e.get('gewinnfaktor_robust')}  "
              f"Summe {e.get('summe_R')}  Treffer {e.get('trefferquote')}  H {e.get('haelfte_1', {}).get('gewinnfaktor')}/"
              f"{e.get('haelfte_2', {}).get('gewinnfaktor')}  2026 {e.get('jahr_2026', {}).get('gewinnfaktor')}  "
              f"Zufall {z.get('geschlagen_pct')} %  z {z.get('z')}  Verlust {x.get('groesster_verlust_R')}  "
              f"-> {e.get('urteil')} {e.get('durchgefallen_bei', '')}")
    print(kopf["trefferquote_modelle"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
