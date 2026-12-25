"""Eine Idee als Text: welche Regel, auf welchen Märkten, wann genau und warum. Die KI schreibt Ideen, das Programm rechnet sie.

Eine Idee ist eine YAML-Datei in werkstatt/ideen/. Sie kann nur, was hier steht, darum braucht eine neue Idee keinen neuen Code
und keine Idee kann in die Zukunft schauen. Felder:

    name, grund, falsch_wenn, herkunft     Text. Der Grund sagt, wer das Geld verliert und warum er es immer wieder tut
    maerkte                                Kürzel aus baukasten.MAERKTE
    regel                                  eine Fassung ohne Markt, zum Beispiel "ausbruch20.k240.trend.s3.lauf"
    termin                                 statt Kerzen: {arten: [fomc], warte_min: 60, richtung: mit, halten_min: 1440, stop: 1.0, ziel: 0}
    seite                                  beide, kauf oder verkauf
    wenn                                   Bedingungen, alle müssen vor dem Einstieg stimmen (siehe BEDINGUNGEN)
"""
from __future__ import annotations

import dataclasses
import pathlib

import numpy as np
import pandas as pd
import yaml

from werkstatt import baukasten as bk

ORDNER = pathlib.Path(__file__).resolve().parent / "ideen"
TERMINE = pathlib.Path(__file__).resolve().parents[1] / "gold" / "v2" / "termine.yaml"
PFLICHT = ("name", "grund", "falsch_wenn", "herkunft", "maerkte", "seite")
BEDINGUNGEN = {
    "trend": "Richtung gegen den Tagestrend von gestern: {art: mit oder gegen}",
    "ruhe": "übliche Tagesspanne geteilt durch ihr Mittel der letzten 100 Tage: {unter: x} oder {ueber: x}",
    "uhr": "New Yorker Stunde beim Einstieg: {von: 8, bis: 12}, bis gehört nicht mehr dazu",
    "wochentag": "Handelstag, Montag ist 0: {tage: [0, 1]}",
    "schub": "eigene Bewegung der letzten Stunden in Richtung des Trades in üblichen Tagesspannen: {stunden: 24, ueber: x}",
    "lage": "Ort in der Spanne der letzten Tage, 1 ist das Ende in Richtung des Trades: {tage: 20, ueber: x}",
    "andere": "andere Märkte liefen in dieselbe Richtung: {maerkte: [...], stunden: 24, ueber: x, mindestens: 2, art: mit oder gegen}",
    "termin": "nahe an einem großen Termin: {arten: [fomc, cpi, nfp], vorher_h: 24, nachher_h: 0, ist: ja oder nein}",
}


def lade_termine() -> dict[str, np.ndarray]:
    """Große Termine in UTC-Minuten, je Art."""
    roh = yaml.safe_load(TERMINE.read_text(encoding="utf-8"))
    aus = {}
    for art, x in roh.items():
        if isinstance(x, dict) and "tage" in x:
            z = pd.DatetimeIndex([f"{t} {x['uhrzeit']}" for t in x["tage"]]).tz_localize(bk.NY).tz_convert("UTC").tz_localize(None)
            aus[art] = np.sort(z.values.astype("datetime64[m]").astype(np.int64))
    return aus


def pruefe_form(i: dict) -> list[str]:
    """Was an einer Idee nicht stimmt. Leere Liste heißt, sie ist rechenbar."""
    f = [f"Feld {x} fehlt" for x in PFLICHT if not i.get(x)]
    f += [f"unbekannter Markt {m}" for m in i.get("maerkte", []) if m not in bk.MAERKTE]
    if bool(i.get("regel")) == bool(i.get("termin")):
        f.append("genau eins von regel und termin")
    if i.get("regel"):
        try:
            x = bk.aus_id("XAUUSD." + i["regel"])
            if x.id != "XAUUSD." + i["regel"]:
                f.append(f"Regel {i['regel']} heißt richtig {x.id[7:]}")
        except (ValueError, StopIteration, IndexError):
            f.append(f"Regel {i['regel']} nicht lesbar")
    if i.get("seite") not in ("beide", "kauf", "verkauf"):
        f.append("seite ist beide, kauf oder verkauf")
    f += [f"unbekannte Bedingung {b.get('was')}" for b in i.get("wenn") or [] if b.get("was") not in BEDINGUNGEN]
    if "\u2014" in str(i.get("grund", "")) or len(str(i.get("grund", ""))) < 40:
        f.append("der Grund braucht mindestens einen ganzen Satz")
    return f


def lade(datei) -> dict:
    i = yaml.safe_load(pathlib.Path(datei).read_text(encoding="utf-8"))
    fehler = pruefe_form(i)
    if fehler:
        raise ValueError(f"{pathlib.Path(datei).name}: " + ", ".join(fehler))
    return i


# ---- Bedingungen ----------------------------------------------------------------------------------------------------

def _zwischen(x: np.ndarray, b: dict) -> np.ndarray:
    ok = np.isfinite(x)
    if "ueber" in b:
        ok &= np.where(np.isfinite(x), x, -np.inf) > b["ueber"]
    if "unter" in b:
        ok &= np.where(np.isfinite(x), x, np.inf) < b["unter"]
    return ok


def _bewegung(m: bk.Markt, zeit: np.ndarray, stunden: float) -> np.ndarray:
    """Bewegung bis zum letzten Schluss vor `zeit` in üblichen Tagesspannen. Ohne frischen Kurs nan."""
    b = np.searchsorted(m.t, zeit, side="left") - 1                       # letzte fertige Kerze vor dem Einstieg
    a = np.searchsorted(m.t, zeit - int(stunden * 60), side="left") - 1
    gut = (a >= 0) & (b >= 0)
    a, b = np.maximum(a, 0), np.maximum(b, 0)
    gut &= (zeit - m.t[b] <= 4 * 1440) & (m.tag_atr[b] > 0)
    return np.where(gut, (m.c[b] - m.c[a]) / np.where(m.tag_atr[b] > 0, m.tag_atr[b], 1.0), np.nan)


def _je_tag(m: bk.Markt) -> dict:
    a = np.flatnonzero(np.r_[True, m.tag[1:] != m.tag[:-1]])
    H, L = np.maximum.reduceat(m.h, a), np.minimum.reduceat(m.l, a)
    atr = m.tag_atr[a]
    return {"tag": m.tag[a], "H": pd.Series(H), "L": pd.Series(L), "ruhe": atr / pd.Series(atr).rolling(100, min_periods=60).mean().to_numpy()}


def bedingung(m: bk.Markt, maerkte: dict, b: dict, termine: dict):
    """Macht aus einer Bedingung ein Sieb für Signale: Stelle des Einstiegs und Richtung hinein, ja oder nein heraus."""
    was = b["was"]
    if was == "trend":
        return lambda j, d: m.trend[j] == (d if b["art"] == "mit" else -d)
    if was == "uhr":
        h = m.nymin / 60.0
        von, bis = b["von"], b["bis"]
        return lambda j, d: ((h[j] >= von) & (h[j] < bis)) if von < bis else ((h[j] >= von) | (h[j] < bis))
    if was == "wochentag":
        return lambda j, d: np.isin((m.tag[j] + 3) % 7, b["tage"])
    if was == "ruhe":
        x = _je_tag(m)
        return lambda j, d: _zwischen(x["ruhe"][np.searchsorted(x["tag"], m.tag[j])], b)
    if was == "lage":
        x = _je_tag(m)
        hoch = x["H"].rolling(int(b["tage"])).max().shift(1).to_numpy()
        tief = x["L"].rolling(int(b["tage"])).min().shift(1).to_numpy()

        def lage(j, d):
            q = np.searchsorted(x["tag"], m.tag[j])
            ort = (m.c[np.maximum(j - 1, 0)] - tief[q]) / (hoch[q] - tief[q])
            return _zwischen(np.where(d > 0, ort, 1 - ort), b)
        return lage
    if was == "schub":
        return lambda j, d: _zwischen(d * _bewegung(m, m.t[j], b["stunden"]), b)
    if was == "andere":
        def andere(j, d):
            zahl = np.zeros(len(j), int)
            for s in b["maerkte"]:
                if s != m.sym:
                    zahl += _zwischen((d if b.get("art", "mit") == "mit" else -d) * _bewegung(maerkte[s], m.t[j], b["stunden"]), b)
            return zahl >= b.get("mindestens", 1)
        return andere
    if was == "termin":
        z = np.sort(np.concatenate([termine[a] for a in b["arten"]]))

        def nah(j, d):
            zeit = m.t[j]
            q = np.searchsorted(z, zeit)
            vor = np.where(q < len(z), z[np.minimum(q, len(z) - 1)] - zeit, 10 ** 9) <= b.get("vorher_h", 0) * 60
            nach = np.where(q > 0, zeit - z[np.maximum(q - 1, 0)], 10 ** 9) <= b.get("nachher_h", 0) * 60
            return (vor | nach) == (b.get("ist", "ja") in ("ja", True))
        return nah
    raise ValueError(f"unbekannte Bedingung {was}")


def _termin_trades(m: bk.Markt, t: dict, nur, termine: dict, spaet: int) -> dict:
    zeit = np.sort(np.concatenate([termine[a] for a in t["arten"]])) + int(t.get("warte_min", 5))
    zeit = zeit[(zeit > m.t[0]) & (zeit < m.t[-1])]
    j = np.searchsorted(m.t, zeit, side="left") + spaet
    ok = (j < m.n - 2)
    j, zeit = j[ok], zeit[ok]
    ok = (m.t[j] - zeit <= 60 + 5 * spaet) & np.isfinite(m.tag_atr[j])
    j, zeit = j[ok], zeit[ok]
    if t["richtung"] in ("kauf", "verkauf"):
        d = np.full(len(j), 1 if t["richtung"] == "kauf" else -1, np.int64)
    else:                                                  # Bewegung seit der Kerze vor dem Termin
        a = np.maximum(np.searchsorted(m.t, zeit - int(t.get("warte_min", 5)), side="left") - 1, 0)
        d = np.sign(m.c[j - 1 - spaet] - m.c[a]).astype(np.int64) * (1 if t["richtung"] == "mit" else -1)
    sd = float(t.get("stop", 1.0)) * m.tag_atr[j]
    ok = d != 0
    if nur is not None and len(j):
        ok &= nur(j, d)
    j, d, sd = j[ok], d[ok], sd[ok]
    return bk.ablauf(m, j, d, sd, float(t.get("ziel", 0)) * sd, m.t[j] + int(t["halten_min"]), False, np.zeros(m.n, bool))


def rechne(i: dict, sym: str, maerkte: dict, termine: dict | None = None, ohne_wenn: bool = False, versatz: int = 0,
           spaet: int = 0) -> dict:
    """Alle Trades einer Idee auf einem Markt. `ohne_wenn` lässt die Bedingungen weg, damit man sieht, was sie wert sind."""
    m, termine = maerkte[sym], termine if termine is not None else lade_termine()
    siebe = [] if ohne_wenn else [bedingung(m, maerkte, b, termine) for b in i.get("wenn") or []]
    if i["seite"] != "beide":
        s = 1 if i["seite"] == "kauf" else -1
        siebe.append(lambda j, d: d == s)

    def nur(j, d):
        ok = np.ones(len(j), bool)
        for x in siebe:
            ok &= x(j, d)
        return ok

    if i.get("termin"):
        return _termin_trades(m, i["termin"], nur, termine, spaet)
    return bk.trades(m, bk.aus_id(f"{sym}.{i['regel']}"), nur, versatz, spaet)


def _stufe(liste, x) -> list:
    """Die Nachbarn eines Werts in einer Liste."""
    k = liste.index(x) if x in liste else None
    return [] if k is None else [liste[q] for q in (k - 1, k + 1) if 0 <= q < len(liste)]


def nachbarn(i: dict) -> list[dict]:
    """Dieselbe Idee mit je einer etwas anderen Zahl. Hält sie nur mit genau einer Zahl, war sie wohl Glück."""
    aus = []
    if i.get("regel"):
        f = bk.aus_id("XAUUSD." + i["regel"])
        zahlen = bk.EINSTIEGE.get(f.einstieg, bk.UHREN if f.einstieg.startswith("uhr") else bk.SPANNEN)
        kerzen = [h * 60 for h in bk.UHR_HALTEN] if f.einstieg.startswith("uhr") else bk.KERZEN
        anders = [{"zahl": float(z)} for z in _stufe(list(zahlen), f.zahl)] + [{"kerze": k} for k in _stufe(list(kerzen), f.kerze)]
        anders += [{"stop": round(f.stop * x, 3)} for x in (0.75, 1.33)]
        if f.einstieg in bk.EINSTIEGE:
            anders += [{"ausstieg": a} for a in bk.AUSSTIEGE if a != f.ausstieg]
        aus += [{**i, "regel": dataclasses.replace(f, **x).id.split(".", 1)[1]} for x in anders]
    else:
        t = i["termin"]
        for feld, faktoren in (("warte_min", (0.5, 2)), ("halten_min", (0.5, 2)), ("stop", (0.75, 1.33))):
            for x in faktoren:
                wert = t.get(feld, {"warte_min": 5, "stop": 1.0}.get(feld)) * x
                aus.append({**i, "termin": {**t, feld: wert if feld == "stop" else max(5, int(wert))}})
    for q, b in enumerate(i.get("wenn") or []):
        for feld in ("ueber", "unter"):
            if b.get(feld):
                aus += [{**i, "wenn": [{**c, feld: round(b[feld] * x, 4)} if k == q else c for k, c in enumerate(i["wenn"])]}
                        for x in (0.75, 1.25)]
    return aus
