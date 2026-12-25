"""Zweite Runde zu großen Nachrichten: genauere Muster nach der Denkweise "wenn das, dann das".

Kirons Worte vom 25.12.2026 10:03 UTC: "Es wäre eher, wenn Trump zum Beispiel etwas über Iran postet ... so spezifischer generell", und 10:04
UTC: "bei Zölle wegen Handelsverträgen oder Gerichten und Behörden ... auch bei Ausfall bei Rohstoffen versucht da wirklich spezifischer in die
News reinzugucken und wirklich den Hintergrund zu verstehen". Leser haben jede Nachricht nach Absender, Schritt, Thema, Überraschung, Dauer,
Umkehrbarkeit und indirektem Gewinner eingeordnet, ohne Datum und ohne Kurse. Ein Muster ist eine feste Verbindung dieser Kennzeichen mit einem
Markt, einer Richtung und einer Haltezeit. Ausprobiert wird auf frühen Jahren, geurteilt auf späten.

    python -m suche.nachrichten_muster <ordner> --probe           # frühe Jahre, zum Aussuchen
    python -m suche.nachrichten_muster --festlegen
    python -m suche.nachrichten_muster <ordner>                   # späte Jahre, einmal, nur die festgelegten Muster
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import numpy as np
import pandas as pd
import yaml

from suche import nachrichten_ereignisse as ne
from suche.beweiskraft import holm
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

VORAB = pathlib.Path(__file__).with_name("VORAB_nachrichten_muster.yaml")
KEY = "VORAB_nachrichten_muster sha256 "
ZOLL = ("ZOLL_CHINA", "ZOLL_EU", "ZOLL_NAFTA", "ZOLL_ANDERE", "ZOLL_WARE")
LAENDER = set("EWZ TUR ARGT EWY EWT INDA FXI EWW EWC EZA EIS EPOL EWG EWI EWP EWQ EWU EWJ VNM EWH GREK ECH EPU KSA EIDO EWM THD EWA EWL NORW EWD "
              "COLO EZU VGK".split())
WARE = {"USO", "UNG", "WEAT", "CORN", "SOYB", "CPER", "SLV", "PALL", "PPLT", "CANE", "GLD", "UGA", "BNO"}
MACHT = re.compile(r"resign|steps? down|stepping down|ousted|ousts|removed|sworn|new (?:prime minister|president|government|leader|chancellor)|"
                   r"quits|becomes (?:prime minister|president)|flees|fired|dismiss", re.I)
UNRUHE = re.compile(r"protest|riot|unrest|clash|uprising|curfew|state of emergency|martial law|strike", re.I)


def faelle(ordner: pathlib.Path) -> pd.DataFrame:
    d = pd.read_json(ordner / "muster_faelle.json", dtype=False).merge(
        pd.read_csv(ordner / "muster_kennzeichen.csv", dtype=str, keep_default_na=False), on="nr", validate="one_to_one")
    d["post"] = d["nr"].str.startswith("P")
    d["zeit"] = pd.to_datetime(d["tag"], utc=True, format="mixed")
    ny = d["zeit"].dt.tz_convert(ne.NEW_YORK)
    # Ein Beitrag vor 9:30 New York kann noch am selben Tag gehandelt werden, dafür zählt der Tag davor als Nachrichtentag.
    frueh = d["post"] & (ny.dt.hour * 60 + ny.dt.minute < 565)
    tag = ny.dt.normalize().dt.tz_localize(None) - pd.to_timedelta(frueh.astype(int), unit="D")
    d["tag"] = tag.where(d["post"], d["zeit"].dt.normalize().dt.tz_localize(None))
    for s in ("ueberraschung", "umkehrbar", "neu", "richtung"):
        d[s] = pd.to_numeric(d[s])
    for s in ("direkt", "nutzniesser"):
        d[s] = d[s].str.strip().str.replace(".", "-", regex=False)
    return d.sort_values(["tag", "nr"]).reset_index(drop=True)


def treffer(d: pd.DataFrame, muster: str, kriegstage: pd.DataFrame) -> list[tuple]:
    """Je Fall (Tag, Markt, Richtung, Gegenstück oder None, Text)."""
    neu, us = d["neu"] == 1, d["absender"].isin(["TRUMP", "USREG"])
    zoll, schritt = d["thema"].isin(ZOLL), d["schritt"]
    land = d["direkt"].isin(LAENDER)
    if muster == "china_schritt":
        x = d[neu & us & (d["thema"] == "ZOLL_CHINA") & schritt.isin(["TERMIN", "INKRAFT"]) & (d["richtung"] < 0)]
        aus, letzte = [], pd.Timestamp("2000-01-01")
        for t in x.itertuples():
            if t.tag > letzte + pd.Timedelta(days=30):
                aus.append((t.tag, "SMH", -1, "SPY", t.news))
            letzte = t.tag
        return aus
    if muster == "kleiner_partner":
        x = d[neu & us & land & d["thema"].isin(["ZOLL_NAFTA", "ZOLL_ANDERE"]) & schritt.isin(["DROHUNG", "TERMIN"]) & (d["richtung"] < 0)]
        return [(t.tag, t.direkt, 1, None, t.news) for t in x.itertuples()]
    if muster == "zoll_entspannung":
        x = d[neu & land & zoll & schritt.isin(["PAUSE", "ENDE"]) & (d["richtung"] > 0)]
        return [(t.tag, t.direkt, 1, None, t.news) for t in x.itertuples()]
    if muster == "ersatz_lieferant":
        x = d[neu & (d["nutzniesser"] != "") & (d["dauer"] == "DAUER") & (d["ueberraschung"] >= 2)
              & schritt.isin(["AUSFALL", "INKRAFT", "TERMIN", "URTEIL"])]
        return [(t.tag, t.nutzniesser, 1, "SPY", t.news) for t in x.itertuples()]
    if muster == "urteil_folgen":
        x = d[neu & d["absender"].isin(["GERICHT", "BEHOERDE"]) & (schritt == "URTEIL") & (d["ueberraschung"] >= 2) & (d["direkt"] != "")]
        return [(t.tag, t.direkt, t.richtung, "SPY", t.news) for t in x.itertuples()]
    if muster in ("ware_schreck", "ware_fehlt"):
        x = d[neu & d["direkt"].isin(WARE) & (schritt.isin(["AUSFALL", "INKRAFT", "TERMIN"])) & (d["klasse"].isin(["J", "C", "H"]))]
        x = x[(x["umkehrbar"] == 1)] if muster == "ware_schreck" else x[(x["umkehrbar"] == 0) | (x["dauer"] == "DAUER")]
        return [(t.tag, t.direkt, -t.richtung if muster == "ware_schreck" else t.richtung, None, t.news) for t in x.itertuples()]
    if muster == "macht_entschieden":
        x = d[neu & land & d["thema"].isin(["REGIERUNG", "WAHL"]) & d["news"].str.contains(MACHT)]
        return [(t.tag, t.direkt, 1, "SPY", t.news) for t in x.itertuples()]
    if muster == "unruhe":
        x = d[neu & land & (d["absender"].isin(["VOLK", "ANDEREREG"])) & d["klasse"].isin(["H", "A"]) & d["news"].str.contains(UNRUHE)
              & (d["richtung"] < 0)]
        return [(t.tag, t.direkt, -1, "EEM", t.news) for t in x.itertuples()]
    if muster == "zweite_runde":                       # Schlag im Ölland, nicht neu, und an dem Tag fehlt kein Öl
        return [(t.tag, "USO", -1, None, t.was) for t in kriegstage.itertuples()]
    iran = (d["thema"] == "IRAN") & (d["absender"] == "TRUMP") & neu
    if muster == "trump_iran_worte_frieden":           # Entspannung nur mit Worten, der Ölpreis fällt zu weit
        x = d[iran & (d["klasse"] == "B")]
        return [(t.tag, "USO", 1, None, t.news) for t in x.drop_duplicates("tag").itertuples()]
    if muster == "trump_iran_drohung":                 # Drohung ohne Tat, der Ölpreis steigt zu weit
        x = d[iran & (schritt.isin(["DROHUNG", "TERMIN"])) & (d["klasse"] != "B")]
        return [(t.tag, "USO", -1, None, t.news) for t in x.drop_duplicates("tag").itertuples()]
    if muster == "iran_worte_folgen":                  # in einem laufenden Krieg kündigt der Beitrag den nächsten Schritt an
        droht = schritt.isin(["DROHUNG", "TERMIN"]) & (d["klasse"] != "B")
        x = d[iran & (droht | (d["klasse"] == "B"))].drop_duplicates("tag")
        return [(t.tag, "USO", -1 if t.klasse == "B" else 1, None, t.news) for t in x.itertuples()]
    if muster in ("zoll_einigung_dagegen", "ministerium_dagegen", "gericht_folgen", "ausfall_dagegen", "iran_drohung_dagegen"):
        wahl = {"zoll_einigung_dagegen": zoll & (schritt == "ENDE"),                    # Abkommen oder Rücknahme, die Freude ist schon bezahlt
                "ministerium_dagegen": (d["absender"] == "USREG") & (d["klasse"] == "C"),   # Zoll oder Sanktion vom Amt, lange angekündigt
                "gericht_folgen": (d["absender"] == "GERICHT") & (d["klasse"] == "L"),      # ein Urteil nimmt niemand mit einem Satz zurück
                "ausfall_dagegen": d["thema"].isin(["OEL", "GAS", "AGRAR", "METALL"]) & (schritt == "AUSFALL"),  # der Schreck ist größer als die Lücke
                "iran_drohung_dagegen": (d["thema"] == "IRAN") & (schritt == "DROHUNG")}[muster]             # Worte ohne Tat
        dreh = 1 if muster == "gericht_folgen" else -1
        x = d[neu & wahl & (d["direkt"] != "")].drop_duplicates(["tag", "direkt"])
        return [(t.tag, t.direkt, dreh * t.richtung, None, t.news) for t in x.itertuples()]
    raise KeyError(muster)


def kriegstage(ordner: pathlib.Path) -> pd.DataFrame:
    """Tage, an denen beide Leser einen Angriff nannten, den es zwischen denselben Seiten in den 30 Tagen davor schon gab, ohne Ausfall,
    Sperre oder getroffene Tanker an diesem Tag."""
    from suche import oel_schock_rueckblick as osr
    tage = pd.read_csv(ordner / "oel_tage.csv")
    a, b = (osr.lade_leser(ordner / f"oel_leser_{n}.csv", tage) for n in "AB")
    beide, alles = a.merge(b, on=["tag", "stufe", "ort"]), pd.concat([a, b]).drop_duplicates()
    neu = set(map(tuple, osr.neue_tage(beide, alles, "2018-02-01").to_numpy()))
    aus = []
    for tag, g in beide.groupby("tag"):
        fehlt = (alles[alles["tag"] == tag]["stufe"] != "ANGRIFF").any()
        if not fehlt and not any(tuple(z) in neu for z in g.to_numpy()):
            aus.append(dict(tag=tag, was=" + ".join(g["ort"])))
    return pd.DataFrame(aus)


def paar(kurse: ne.Kurse, markt: str, tag, richtung: int, halten: int, gegen: str | None, regel: dict, m: dict, versatz: int = 0) -> dict | None:
    """Ein Trade zur nächsten Eröffnung. Mit Gegenstück zählt nur, was der Markt besser oder schlechter lief als dieses."""
    art = "markt" if markt in LAENDER | WARE or markt in regel["fonds"] else "firma"
    t = ne.tagestrade(kurse, markt, tag, richtung, halten, art, regel["trade"], versatz)
    if t is None or m.get("luecke") and not versatz and richtung * (-t["weg_vor"]) < m["luecke"]:
        return None                                    # Schreck nur, wenn der Fonds schon weit gelaufen aufmacht
    if gegen:
        f = kurse.feld("tag", gegen)
        i, j = (int(np.searchsorted(f["zeit"], t[k])) for k in ("ein", "aus"))
        if j >= len(f["zeit"]) or f["zeit"][i] != t["ein"] or f["zeit"][j] != t["aus"]:
            return None
        anteil = t["prozent"] / 100 / t["brutto_r"] if t["brutto_r"] else None
        if not anteil:
            return None
        g = -richtung * (f["close"][j] / f["open"][i] - 1)
        k = ne.kosten(gegen, int((t["aus"] - t["ein"]) / ne.TAG), "markt", regel["trade"])
        t = {**t, "brutto_r": t["brutto_r"] + g / anteil, "kosten_r": t["kosten_r"] + k / anteil, "r": t["r"] + (g - k) / anteil}
    return t


def trades(liste: list[tuple], kurse: ne.Kurse, regel: dict, m: dict, versatz: int = 0) -> list[dict]:
    aus = []
    for tag, markt, richtung, gegen, text in liste:
        t = paar(kurse, markt, tag, int(richtung), m["halten"], gegen, regel, m, versatz)
        if t:
            aus.append({**t, "news": text, "tag": tag})
    return ne.nacheinander(aus)


def werte(liste: list[tuple], kurse: ne.Kurse, regel: dict, m: dict, von: str, bis: str) -> dict:
    tr = ne.fenster(trades(liste, kurse, regel, m), von, bis)
    k = ne.kennzahlen(tr, regel["euro_je_r"])
    if len(tr) < 5:
        return k | {"liste": tr}
    mittel, z = float(np.mean([t["r"] for t in tr])), regel["zufall"]
    ohne_luecke = {**m, "luecke": None}
    basis = [(t["tag"], t["reihe"], t["richtung"], next(x[3] for x in liste if x[0] == t["tag"] and x[1] == t["reihe"]), "") for t in tr]
    schub = []
    for v in [*range(-z["tage"], -z["abstand"] + 1), *range(z["abstand"], z["tage"] + 1)]:
        x = [paar(kurse, b[1], b[0], b[2], m["halten"], b[3], regel, ohne_luecke, v) for b in basis]
        x = [t["r"] for t in x if t]
        if len(x) >= 5:
            schub.append(float(np.mean(x)))
    k["p_zeichen"] = ne.p_zeichen(tr, "W" if m["halten"] <= 5 else "M", z["laeufe"], z["saat"])
    k["p_schub"] = (1 + sum(s >= mittel for s in schub)) / (1 + len(schub))
    k["zufall_euro_je"] = regel["euro_je_r"] * float(np.mean(schub))
    k["ohne_die_2_besten"] = regel["euro_je_r"] * float(np.sort([t["r"] for t in tr])[:-2].sum())
    return k | {"liste": tr}


def main(argv: list[str]) -> None:
    text = VORAB.read_text(encoding="utf-8")
    regel = yaml.safe_load(text)
    if argv == ["--festlegen"]:
        journal_add(KEY + sha256_text(text))
        return
    ordner, probe = pathlib.Path(argv[0]), "--probe" in argv
    if not probe:
        if last_value(journal_lines(), KEY) != sha256_text(text):
            sys.exit("Die Regeldatei passt nicht zum Protokoll.")
        for name, soll in regel["dateien"].items():
            if ne.sha_datei(ordner / name) != soll:
                sys.exit(f"{name} passt nicht zur Regeldatei.")
        for zeile in (ordner / "muster_kurse_stand.txt").read_text().splitlines():
            soll, name = zeile.split("  ")
            if ne.sha_datei(ordner / name) != soll:
                sys.exit(f"Kursdatei {name} hat sich geändert.")
    regel["trade"] = {**ne.lade_regel(None, True), "stop_atr": regel["stop_atr"]}
    regel["fonds"] = set(regel["fonds"])
    d, kr, kurse, aus = faelle(ordner), kriegstage(ordner), ne.Kurse(ordner), {}
    for name, m in regel["muster"].items():
        if not probe and not m["festgelegt"]:
            continue
        von, bis = m["probe"] if probe else m["urteil"]
        aus[name] = werte(treffer(d, name, kr), kurse, regel, m, von, bis)
    if not probe:
        ps = {n: max(k["p_zeichen"], k["p_schub"]) for n, k in aus.items() if "p_schub" in k}
        h, b = holm(ps, 0.05, anzahl=len(aus)), regel["bestanden"]
        for n, k in aus.items():
            k["p_holm"] = h[n]["p_holm"] if n in h else None
            k["bestanden"] = bool(n in h and h[n]["bestanden"] and k["n"] >= b["trades"] and k["pf"] >= b["pf"] and k["pf_15"] >= b["pf_15"]
                                  and min(k["pf_h1"], k["pf_h2"]) > 1)
            s = regel["spur"]
            k["spur"] = bool(k["n"] >= s["trades"] and k["pf"] >= s["pf"] and k["pf_15"] >= s["pf_15"] and min(k["pf_h1"], k["pf_h2"]) > 1
                             and k["p_schub"] <= s["p_schub"])
    for n, k in aus.items():
        print(f"{n:26s} n {k['n']:4d}", {s: round(k[s], 2) for s in ("pf", "pf_15", "euro", "euro_je", "treffer", "pf_h1", "pf_h2", "p_zeichen",
              "p_schub", "p_holm", "zufall_euro_je", "ohne_die_2_besten", "schlimmster") if k.get(s) is not None}, *(f"{s} {k[s]}" for s in ("bestanden", "spur") if s in k))
    liste = [dict(muster=n, tag=str(t["tag"])[:10], ein=str(t["ein"])[:10], aus=str(t["aus"])[:10], markt=t["reihe"], richtung=t["richtung"],
                  euro=round(regel["euro_je_r"] * t["r"], 2), news=t["news"]) for n, k in aus.items() for t in k.pop("liste", [])]
    art = "probe" if probe else "urteil"
    pd.DataFrame(liste).to_csv(ordner / f"muster_{art}_trades.csv", index=False)
    (ordner / f"muster_{art}.json").write_text(json.dumps(ne.gerundet(aus), ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
