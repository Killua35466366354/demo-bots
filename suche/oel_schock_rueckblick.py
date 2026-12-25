"""Rückblick zur Lesevorschrift des Übungs-Bots "Öl nach einem Kriegsschock" (oel-schock).

Die erste Lesevorschrift hielt nicht: Zwei frische Leser sagten an 135 alten Tagen viel öfter Ja als der Rückblick, auf dem der Bot beruhte.
Darum gibt es zählbare Stufen (ANGRIFF, SEEWEG, ANLAGE, TANKER), und dieses Programm entscheidet, was neu ist. Zwei Leser gehen alle alten Tage
der Reihe nach durch, danach wird einmal gerechnet. Regeln suche/VORAB_oel_schock_rueckblick.yaml, versiegelt, bevor gelesen wurde.

    python -m suche.oel_schock_rueckblick --texte <pakete/> <schluessel.csv> <ziel.txt>      # Lesestoff bauen (keine Kurse)
    python -m suche.oel_schock_rueckblick --festlegen
    python -m suche.oel_schock_rueckblick <ordner>                                            # einmal rechnen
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
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

VORAB = pathlib.Path(__file__).with_name("VORAB_oel_schock_rueckblick.yaml")
KEY = "VORAB_oel_schock_rueckblick sha256 "
STUFEN = ("ANGRIFF", "SEEWEG", "ANLAGE", "TANKER")
RUHE = pd.Timedelta(days=30)

# Welche Zeilen der alten Tage ein Leser sieht. Nur Wörter, kein Blick auf Kurse oder frühere Einstufungen.
LAND = re.compile(r"Iran|Tehran|Saudi|Riyadh|Aramco|Emirat|UAE|Abu Dhabi|Dubai|Fujairah|Kuwait|Iraq|Baghdad|Kirkuk|Basra|Qatar|Doha|Russia|"
                  r"Venezuel|Caracas|Hormuz|Persian Gulf|Gulf of Oman|Red Sea|Bab.el|Suez|Houthi")
TAT = re.compile(r"attack|strik|struck|missile|rocket|drone|invad|invasion|bomb|kill|assassin|explo|mine[sd]?\b|mining|blockad|clos|shut|seiz|"
                 r"sink|sank|sunk|troops|offensive|ablaze|fire|hit\b|shell|raid|sabotag", re.I)
OEL = re.compile(r"\boil\b|tanker|refiner|pipeline|crude|Strait|blockade", re.I)
KRIEG_UKRAINE = re.compile(r"invasion of Ukraine|full-scale|declares war|recogni|Iran|Saudi|Hormuz")


def zeile_passt(z: str) -> bool:
    if OEL.search(z) and TAT.search(z):
        return True
    return bool(LAND.search(z) and TAT.search(z) and not ("Ukrain" in z and not KRIEG_UKRAINE.search(z)))


def lesestoff(pakete: pathlib.Path, schluessel: pathlib.Path) -> tuple[str, pd.DataFrame]:
    """Alle Tage der Reihe nach, ohne Datum, nur mit den passenden Zeilen."""
    texte = {}
    for f in sorted(pakete.glob("L*.txt")):
        for block in re.split(r"^### ", f.read_text(encoding="utf-8"), flags=re.M)[1:]:
            pid, _, t = block.partition("\n")
            texte[pid.strip()] = [z for z in t.split("\n") if z.strip() and zeile_passt(z)]
    s = pd.read_csv(schluessel).sort_values("tag")
    s = s[[bool(texte.get(p)) for p in s["pid"]]].reset_index(drop=True)
    s["nr"] = np.arange(1, len(s) + 1)
    return "".join(f"### {n}\n" + "\n".join(texte[p]) + "\n\n" for n, p in zip(s["nr"], s["pid"])), s[["nr", "pid", "tag"]]


def ort(stufe: str, roh: str) -> str:
    """Beim Angriff zählt das Paar, egal wer angriff."""
    o = str(roh).strip().upper()
    return "-".join(sorted(o.split("-"))) if stufe == "ANGRIFF" else o


def lade_leser(pfad: pathlib.Path, tage: pd.DataFrame) -> pd.DataFrame:
    d = pd.read_csv(pfad).merge(tage, on="nr", validate="many_to_one")
    d["stufe"] = d["stufe"].str.strip().str.upper()
    fremd = set(d["stufe"]) - set(STUFEN)
    if fremd:
        sys.exit(f"{pfad.name} kennt fremde Stufen: {sorted(fremd)}")
    d["ort"] = [ort(s, o) for s, o in zip(d["stufe"], d["ort"])]
    d["tag"] = pd.to_datetime(d["tag"])
    return d.drop_duplicates(["tag", "stufe", "ort"])[["tag", "stufe", "ort"]]


def neue_tage(signale: pd.DataFrame, gedaechtnis: pd.DataFrame, ab: str) -> pd.DataFrame:
    """Die Ereignisse aus `signale`, zu denen im Gedächtnis an den 30 Kalendertagen davor nichts mit gleicher Stufe und gleichem Ort steht."""
    aus = []
    for (stufe, o), g in signale.groupby(["stufe", "ort"]):
        alt = gedaechtnis[(gedaechtnis["stufe"] == stufe) & (gedaechtnis["ort"] == o)]["tag"]
        if stufe == "ANGRIFF" and o == "RUS-UKR":
            g = g[g["tag"] <= pd.Timestamp("2022-02-24")]
        aus += [dict(tag=t, stufe=stufe, ort=o) for t in g["tag"] if t >= pd.Timestamp(ab) and not ((alt < t) & (alt >= t - RUHE)).any()]
    return pd.DataFrame(aus, columns=["tag", "stufe", "ort"]).sort_values(["tag", "stufe", "ort"]).reset_index(drop=True)


def trades(tage: pd.DataFrame, kurse: ne.Kurse, regel: dict, versatz: int = 0) -> list[dict]:
    """Öl kaufen zur Eröffnung am Tag nach der Nachricht, immer nur ein Trade zur Zeit."""
    liste = []
    for tag, g in tage.groupby("tag"):
        t = ne.tagestrade(kurse, regel["reihe"], tag, 1, regel["halten"], "markt", regel["trade"], versatz)
        if t:
            liste.append({**t, "tag": tag, "was": " + ".join(g["stufe"] + " " + g["ort"])})
    return ne.nacheinander(liste)


def ueberschuss(tr: list[dict], kurse: ne.Kurse, regel: dict) -> list[float]:
    """Je Trade sein R minus das Mittel desselben Trades an den 20 Handelstagen davor und danach."""
    aus = []
    for t in tr:
        n = [ne.tagestrade(kurse, regel["reihe"], t["tag"], 1, regel["halten"], "markt", regel["trade"], v)
             for v in range(-regel["nachbartage"], regel["nachbartage"] + 1) if v]
        aus.append(t["r"] - float(np.mean([x["r"] for x in n if x])))
    return aus


def rechne(ordner: pathlib.Path, regel: dict) -> dict:
    tage = pd.read_csv(ordner / "oel_tage.csv")
    leser = {n: lade_leser(ordner / f"oel_leser_{n}.csv", tage) for n in ("A", "B")}
    beide = leser["A"].merge(leser["B"], on=["tag", "stufe", "ort"])
    alles = pd.concat(leser.values()).drop_duplicates()
    faelle = {"beide": neue_tage(beide, alles, regel["ab"]), **{f"leser_{n}": neue_tage(d, d, regel["ab"]) for n, d in leser.items()}}
    regel["trade"] = {**ne.lade_regel(None, True), "stop_atr": regel["stop_atr"]}
    kurse, f, euro = ne.Kurse(ordner), regel["fenster"], regel["euro_je_r"]
    aus: dict = {"ereignisse": {n: len(d) for n, d in leser.items()} | {"beide": len(beide)}}
    for name, d in faelle.items():
        alle = trades(d, kurse, regel)
        haupt = ne.fenster(alle, f["von"], f["bis"])
        k = ne.kennzahlen(haupt, euro)
        if haupt:
            ue = ueberschuss(haupt, kurse, regel)
            k["euro_15"] = euro * sum(t["brutto_r"] - 1.5 * t["kosten_r"] for t in haupt)
            k["ueberschuss_euro"] = euro * float(np.sum(ue))
            k["ohne_die_2_besten"] = euro * float(np.sort([t["r"] for t in haupt])[:-2].sum())
            k["p_zeichen"] = ne.p_zeichen(haupt, "W", regel["laeufe"], regel["saat"])
            k["je_jahr"] = {int(j): [len(g), euro * float(g.sum())] for j, g in
                            pd.Series([t["r"] for t in haupt]).groupby([pd.Timestamp(t["ein"]).year for t in haupt])}
        k["neue_ereignisse"] = int(d["tag"].nunique())
        k["neue_je_jahr"] = {int(j): int(n) for j, n in d.drop_duplicates("tag")["tag"].dt.year.value_counts().sort_index().items()}
        k["frueher"] = ne.kennzahlen(ne.fenster(alle, regel["ab"], f["von"]), euro)
        k["nach_wissensstand"] = ne.kennzahlen(ne.fenster(alle, f["wissen_bis"], f["bis"]), euro)
        k["liste"] = [dict(tag=str(t["tag"].date()), ein=str(t["ein"])[:10], aus=str(t["aus"])[:10], euro=round(euro * t["r"], 2), was=t["was"])
                      for t in alle]
        aus[name] = k
    h = aus["beide"]
    gruende = {"mindestens 8 Trades": h["n"] >= regel["bauen"]["trades"],
               "Summe nach Kosten über 0": h["n"] > 0 and h["euro"] > 0,
               "Summe mit 1,5-fachen Kosten über 0": h["n"] > 0 and h["euro_15"] > 0,
               "Überschuss gegen die Nachbartage über 0": h["n"] > 0 and h["ueberschuss_euro"] > 0,
               "Leser A allein über 0": aus["leser_A"]["n"] > 0 and aus["leser_A"]["euro"] > 0,
               "Leser B allein über 0": aus["leser_B"]["n"] > 0 and aus["leser_B"]["euro"] > 0}
    return {"bauen": all(gruende.values()), "gruende": gruende, **aus}


def main(argv: list[str]) -> None:
    if argv[:1] == ["--texte"]:
        text, tage = lesestoff(pathlib.Path(argv[1]), pathlib.Path(argv[2]))
        ziel = pathlib.Path(argv[3])
        ziel.write_text(text, encoding="utf-8")
        tage.to_csv(ziel.with_name("oel_tage.csv"), index=False)
        print(len(tage), "Tage", len(text), "Zeichen")
        return
    text = VORAB.read_text(encoding="utf-8")
    if argv[:1] == ["--festlegen"]:
        journal_add(KEY + sha256_text(text))
        return
    if last_value(journal_lines(), KEY) != sha256_text(text):
        sys.exit("Die Regeldatei passt nicht zum Protokoll.")
    regel, ordner = yaml.safe_load(text), pathlib.Path(argv[0])
    for name, soll in regel["dateien"].items():
        if ne.sha_datei(ordner / name) != soll:
            sys.exit(f"{name} passt nicht zur Regeldatei.")
    erg = ne.gerundet(rechne(ordner, regel))
    (ordner / "oel_ergebnis.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps(erg, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
