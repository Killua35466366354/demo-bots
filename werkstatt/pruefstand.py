"""Der Prüfstand rechnet eine Idee im Rückblick durch. Er hilft beim Verstehen und Anpassen, das Urteil fällt erst vorwärts.

    python -m werkstatt.pruefstand <Idee.yaml> [weitere] [--welten 20] [--json Ziel.json]
    python -m werkstatt.pruefstand <Idee.yaml> --anpassen         zeigt, was andere Zahlen im Rückblick brächten und was davon ankommt

Kirons Frage vom 25.12.2026 (19:23 UTC) war, ob man den Rückblick nutzen kann, ohne ihn zum Richter zu machen. Die Rechnung dazu: Was im
Rückblick klar verlor, verlor meist weiter. Was bestand, war danach nur in 53 von 100 Fällen im Plus, was knapp durchfiel in 48. Darum
schließt der Rückblick nur aus, was im Minus liegt, zu teuer ist oder zu selten handelt. Alles andere bekommt eine Chance vorwärts. Die sieben
Belege bestimmen nur die Reihenfolge (suche/VORAB_werkstatt.yaml).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import pathlib

import numpy as np
import pandas as pd
import yaml

from suche.beweiskraft import kosten_zahl
from werkstatt import baukasten as bk
from werkstatt import ideen
from werkstatt.rechnen import DAX_LOCH, lade_markt
from werkstatt.vertrauen import PRUEFPUNKTE, vertrauen, vorwissen

VORAB = pathlib.Path(__file__).resolve().parents[1] / "suche" / "VORAB_werkstatt.yaml"
BOT_TRADES = pathlib.Path("/mnt/project-files/bot-rat/2026-12-25-alles-zusammen/daten/alle_bausteine.csv.gz")
GLUECK = ("wohl Glück", "unklar", "wohl kein Glück")                  # so viele der zwei Glücksproben geschafft
BLOECKE = {"2015-19": (2015, 2019), "2022-23": (2022, 2023), "ab 2024": (2024, 2100)}


def regeln() -> dict:
    return yaml.safe_load(VORAB.read_text(encoding="utf-8"))


def _jahr(t: np.ndarray) -> np.ndarray:
    return t.astype("datetime64[m]").astype("datetime64[Y]").astype(int) + 1970


def putze(x: dict, sym: str, ende: int) -> dict:
    """Ohne Corona, ohne das Loch der DAX-Datei und ohne Trades, die am Ende der Kurse noch offen sind."""
    j = _jahr(x["ein"])
    ok = ~np.isin(j, (2020, 2021)) & (x["aus"] < ende)
    if sym == "GRXEUR":
        a, b = (int(np.datetime64(z, "m").astype(np.int64)) for z in DAX_LOCH)
        ok &= (x["aus"] < a) | (x["ein"] >= b)
    return {k: v[ok] for k, v in x.items()}


def sammle(i: dict, maerkte: dict, syms, termine: dict, **wie) -> dict:
    teile = {s: putze(ideen.rechne(i, s, maerkte, termine, **wie), s, maerkte[s].t[-1]) for s in syms}
    aus = {k: np.concatenate([teile[s][k] for s in syms]) for k in ("ein", "aus", "d", "r", "kosten")}
    aus["sym"] = np.concatenate([np.full(len(teile[s]["r"]), s) for s in syms])
    return aus


def pf(r: np.ndarray) -> float:
    return float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9)) if len(r) else 0.0


def bloecke(x: dict) -> dict:
    j = _jahr(x["ein"])
    aus = {}
    for name, (a, b) in BLOECKE.items():
        r = x["r"][(j >= a) & (j <= b)]
        aus[name] = {"trades": len(r), "mittel": float(r.mean()) if len(r) else 0.0, "gewinnfaktor": round(pf(r), 3), "summe": round(float(r.sum()), 1)}
    return aus


def _kurz(r: np.ndarray) -> dict:
    return {"trades": len(r), "mittel": round(float(r.mean()), 3) if len(r) else 0.0}


def als_tabelle(x: dict) -> pd.DataFrame:
    """Die Trades mit Zeiten in UTC, zum Beispiel für die Nachrichten-Tabelle im Projektordner."""
    return pd.DataFrame({"markt": x["sym"], **{k: x[k].astype("datetime64[m]").astype("datetime64[ns]") for k in ("ein", "aus")}, "d": x["d"],
                         "r": x["r"].round(4)}).sort_values("ein", kind="stable")


def staerke(x: dict) -> float:
    """Der schwächste der drei Zeiträume, gemessen als Mittel je Trade."""
    return min(b["mittel"] if b["trades"] >= 10 else -9.0 for b in bloecke(x).values())


def zufall(i: dict, maerkte: dict, x: dict, zuege: int, rng: np.random.Generator) -> float:
    """Anteil zufälliger Einstiege, die mindestens so viel brachten. Wochentag, Stunde, Richtung, Stop und Ausstieg bleiben gleich."""
    mittel, zahl = np.zeros(zuege), np.zeros(zuege)
    for s in dict.fromkeys(x["sym"]):
        m, w = maerkte[s], x["sym"] == s
        a, b = np.searchsorted(m.t, x["ein"][w]), np.searchsorted(m.t, x["aus"][w] - 5)
        gueltig = np.isfinite(m.tag_atr) & ~np.isin(_jahr(m.t), (2020, 2021))
        fach = (m.tag + 3) % 7 * 24 + m.nymin // 60
        orte = {f: np.flatnonzero(gueltig & (fach == f)) for f in np.unique(fach[a])}
        d, sd = x["d"][w].astype(np.int64), None
        roh = ideen.rechne(i, s, maerkte)
        sd = dict(zip(roh["ein"], roh["stop"]))
        rel = np.array([sd[e] for e in x["ein"][w]]) / m.tag_atr[a]
        dauer = m.t[np.minimum(b, m.n - 1)] - m.t[a] + 5
        zug, ziel, ende = False, 0.0, np.zeros(m.n, bool)
        if i.get("regel"):
            f = bk.aus_id(f"{s}.{i['regel']}")
            if f.einstieg in bk.EINSTIEGE:
                faktor, kerzen, zug = bk.AUSSTIEGE[f.ausstieg]
                ziel, dauer = faktor, np.full(len(a), kerzen * f.kerze)
                ende = m.kerzen(f.kerze)["ende"] if zug else ende
            else:
                ziel, dauer = (2.0 if f.ausstieg == "ziel2" else 0.0), np.full(len(a), f.kerze or 480)
        else:
            ziel, dauer = float(i["termin"].get("ziel", 0)), np.full(len(a), int(i["termin"]["halten_min"]))
        for z in range(zuege):
            j = np.array([rng.choice(orte[f]) for f in fach[a]])
            q = np.argsort(j, kind="stable")
            j, stop = j[q], (rel * m.tag_atr[j])[q]
            y = bk.ablauf(m, j, d[q], stop, ziel * stop, m.t[j] + dauer[q], zug, ende)
            mittel[z] += y["r"].sum()
            zahl[z] += len(y["r"])
    return float((1 + (mittel / np.maximum(zahl, 1) >= x["r"].mean()).sum()) / (1 + zuege))


def _welt(args) -> list[float]:
    """Dieselben Ideen in einer erfundenen Welt ohne Vorteil."""
    alle, saat, bis = args
    noetig = sorted({s for i in alle for s in _maerkte(i)})
    maerkte = {s: lade_markt(s, bis, saat) for s in noetig}
    t = ideen.lade_termine()
    return [staerke(sammle(i, maerkte, i["maerkte"], t)) for i in alle]


def _maerkte(i: dict) -> set:
    return set(i["maerkte"]) | {s for b in i.get("wenn") or [] for s in b.get("maerkte", [])}


def pruefe(alle: list[dict], maerkte: dict, bis: str, welten: int | None = None, kerne: int = 3, saat: int = 5) -> list[dict]:
    """Rechnet jede Idee einmal und sagt je Beleg ja oder nein. Belege bestimmen die Reihenfolge, nur `nein_weil` schließt aus."""
    v, t = regeln()["belege"], ideen.lade_termine()
    soll = v["erfundene_maerkte"]["welten"]                  # mit weniger Welten gilt der Beleg nie als geschafft
    welten = soll if welten is None else welten
    with cf.ProcessPoolExecutor(kerne) as ex:
        erfunden = np.array(list(ex.map(_welt, [(alle, 100 + w, bis) for w in range(welten)]))).reshape(welten, len(alle))
    aus = []
    for nr, i in enumerate(alle):
        rng = np.random.default_rng([saat, nr])
        x = sammle(i, maerkte, i["maerkte"], t)
        b = bloecke(x)
        jahre = max(len(np.unique(_jahr(x["ein"]))), 1)
        streuung = float(x["r"].std()) if len(x["r"]) > 1 else 1.0
        kz = kosten_zahl(float(x["kosten"].mean()) if len(x["r"]) else 1.0, len(x["r"]) / jahre, streuung=streuung)
        ab22 = b["2022-23"]["trades"] + b["ab 2024"]["trades"]
        jahre22 = max((maerkte[i["maerkte"][0]].t[-1] - int(np.datetime64("2022-01-01", "m").astype(np.int64))) / 525960, 0.1)
        andere = {s: sammle(i, maerkte, [s], t)["r"] for s in bk.MAERKTE if s not in i["maerkte"]} if len(i["maerkte"]) < 5 else \
            {s: x["r"][x["sym"] == s] for s in i["maerkte"]}
        anders = {s: round(float(r.mean()), 3) if len(r) >= 20 else None for s, r in andere.items()}
        gut = sum(1 for r in anders.values() if r is not None and r > 0)
        nb = [float(sammle(n, maerkte, i["maerkte"], t)["r"].mean()) for n in ideen.nachbarn(i)]
        ohne = sammle(i, maerkte, i["maerkte"], t, ohne_wenn=True)["r"] if i.get("wenn") else None
        treffer = int((erfunden[:, nr] >= staerke(x)).sum())
        p = zufall(i, maerkte, x, v["zufaellige_einstiege"]["zuege"], rng) if len(x["r"]) >= 20 else 1.0
        belege = {
            "genug_trades": ab22 >= v["genug_trades"]["ab_2022"] and kz <= v["genug_trades"]["kostenzahl_hoechstens"],
            "drei_zeitraeume": all(z["mittel"] > 0 for z in b.values()) and b["ab 2024"]["gewinnfaktor"] >= v["drei_zeitraeume"]["gewinnfaktor_ab_2024"],
            "andere_maerkte": gut >= v["andere_maerkte"]["mindestens"],
            "nachbarn": np.mean(np.array(nb) > 0) >= v["nachbarn"]["anteil"],
            "erfundene_maerkte": welten >= soll and treffer <= v["erfundene_maerkte"]["hoechstens"] * welten / soll,
            "zufaellige_einstiege": p <= v["zufaellige_einstiege"]["p_hoechstens"],
            "bedingung_hilft": ohne is None or float(x["r"].mean() if len(x["r"]) else -9) > float(ohne.mean()),
        }
        j = _jahr(x["ein"])
        r22, r24 = x["r"][j >= 2022], x["r"][j >= 2024]
        nein = [grund for grund, gilt in (("unter 100 Trades seit 2022", ab22 < v["genug_trades"]["ab_2022"]),
                                          ("Kosten zu hoch", kz > v["genug_trades"]["kostenzahl_hoechstens"]),
                                          ("seit 2022 im Minus", len(r22) == 0 or r22.sum() <= 0),
                                          ("seit 2024 im Minus", len(r24) == 0 or r24.sum() <= 0)) if gilt]
        vor = vorwissen(float(r22.mean()) / streuung if len(r22) else 0.0, "vorher_festgelegt")
        spaet = sammle(i, maerkte, i["maerkte"], t, spaet=1)["r"]
        kerze = bk.aus_id("XAUUSD." + i["regel"]).kerze if i.get("regel") else 0
        versetzt = [round(float(sammle(i, maerkte, i["maerkte"], t, versatz=int(kerze * a))["r"].mean()), 3) for a in (0.25, 0.5, 0.75)] \
            if kerze in (60, 120, 240) and bk.aus_id("XAUUSD." + i["regel"]).einstieg in bk.EINSTIEGE else []
        bester = np.sort(x["r"])[:-5]
        aus.append({"name": i["name"], "darf_vorwaerts": not nein, "nein_weil": nein, "glueck": GLUECK[int(belege["erfundene_maerkte"]) + int(belege["zufaellige_einstiege"])],
                    "gleichlauf_mit_bots": gleichlauf(x), "belege": {k: bool(z) for k, z in belege.items()},
                    "belege_zahl": sum(bool(z) for z in belege.values()), "vorwissen": round(vor, 4), "vertrauen": round(vertrauen(vor)["sicher"], 3),
                    "zeitraeume": b, "trades": len(x["r"]), "mittel": round(float(x["r"].mean()), 4) if len(x["r"]) else 0.0,
                    "gewinnfaktor": round(pf(x["r"]), 3), "kosten_je_trade": round(float(x["kosten"].mean()), 3) if len(x["r"]) else 0.0,
                    "kostenzahl": round(float(kz), 2), "andere_maerkte": anders, "nachbarn_plus": f"{int((np.array(nb) > 0).sum())} von {len(nb)}",
                    "erfundene_maerkte": f"{treffer} von {welten}", "p_zufaellige_einstiege": round(p, 4),
                    "ohne_bedingung": round(float(ohne.mean()), 4) if ohne is not None else None,
                    "woher": {"kaeufe": _kurz(x["r"][x["d"] > 0]), "verkaeufe": _kurz(x["r"][x["d"] < 0]),
                              **{s: _kurz(x["r"][x["sym"] == s]) for s in i["maerkte"]}},
                    "auskunft": {"trades_je_jahr_ab_2022": round(ab22 / jahre22, 1),
                                 "jahre_bis_zum_ersten_urteil": round(PRUEFPUNKTE[0] / max(ab22 / jahre22, 0.1), 1),
                                 "fuenf_minuten_spaeter": round(float(spaet.mean()), 4) if len(spaet) else 0.0, "kerzen_verschoben": versetzt,
                                 "ohne_die_fuenf_besten": round(float(bester.mean()), 4) if len(bester) else 0.0}})
    return aus


def gleichlauf(x: dict) -> dict:
    """Wie sehr die Idee ab 2022 Woche für Woche mit den laufenden Bots schwankt, die drei ähnlichsten. Ab 0,5 bringt sie wenig Neues."""
    if not BOT_TRADES.exists():
        return {}
    b = pd.read_csv(BOT_TRADES, usecols=["bot", "aus", "r"], parse_dates=["aus"])
    woche = lambda t: (pd.DatetimeIndex(t) - pd.Timestamp("2022-01-03")).days // 7                                   # noqa: E731
    b["w"] = woche(b.aus)
    ende = int(b.w.max()) + 1
    w = woche(x["aus"].astype("datetime64[m]"))
    ok = (w >= 0) & (w < ende)
    ich = np.bincount(w[ok], x["r"][ok], ende)
    b = b[(b.w >= 0) & (b.w < ende)]
    aus = {n: round(float(np.corrcoef(ich, np.bincount(t.w, t.r, ende))[0, 1]), 2) for n, t in b.groupby("bot") if len(t) >= 30}
    return dict(sorted(aus.items(), key=lambda k: -abs(k[1]))[:3])


def anpassen(i: dict, maerkte: dict) -> list[dict]:
    """Eine Runde Anpassen: jede Nachbarfassung im Rückblick ab 2022, daneben, was nach der Messung davon ankommt."""
    t, aus = ideen.lade_termine(), []

    def vorteil(x: dict) -> tuple[float, int]:
        r = x["r"][_jahr(x["ein"]) >= 2022]
        return (float(r.mean() / r.std()) if len(r) > 5 else -1.0), len(r)

    alt, zahl = vorteil(sammle(i, maerkte, i["maerkte"], t))
    aus.append({"fassung": "unverändert", "trades": zahl, "rueckblick": round(alt, 3), "zu_erwarten": round(vorwissen(alt, "vorher_festgelegt"), 3)})
    for n in ideen.nachbarn(i):
        neu, zahl = vorteil(sammle(n, maerkte, i["maerkte"], t))
        anders = {k: n[k] for k in ("regel", "termin", "wenn") if n.get(k) != i.get(k)}
        aus.append({"fassung": anders, "trades": zahl, "rueckblick": round(neu, 3), "zu_erwarten": round(vorwissen(alt, "vorher_festgelegt", neu), 3)})
    return aus


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("ideen", nargs="+")
    p.add_argument("--bis", default="2026-10-31")
    p.add_argument("--welten", type=int)
    p.add_argument("--json")
    p.add_argument("--anpassen", action="store_true")
    p.add_argument("--trades", help="Ordner, in den die Trades jeder Idee als CSV kommen")
    a = p.parse_args()
    alle = [ideen.lade(x) for x in a.ideen]
    with cf.ThreadPoolExecutor(3) as ex:
        maerkte = dict(zip(bk.MAERKTE, ex.map(lambda s: lade_markt(s, a.bis), bk.MAERKTE)))
    e = [{i["name"]: anpassen(i, maerkte)} for i in alle] if a.anpassen else pruefe(alle, maerkte, a.bis, a.welten)
    print(json.dumps(e, ensure_ascii=False, indent=1))
    if a.trades:
        pathlib.Path(a.trades).mkdir(parents=True, exist_ok=True)
        for i in alle:
            als_tabelle(sammle(i, maerkte, i["maerkte"], ideen.lade_termine())).to_csv(pathlib.Path(a.trades) / f"{i['name']}.csv", index=False)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
