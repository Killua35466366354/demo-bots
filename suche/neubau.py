"""Runde "Neubau" vom 22.12.2026: neue Fassungen für Bots, die nicht verdienen.

Kiron, 22.12.2026 19:37 UTC: Was nicht profitabel ist, soll nochmal gründlich in die Verbesserung. Gesucht wurde nur auf Kursen
bis 31.12.2023 (Projektordner bot-rat/2026-12-22-verbesserung). Drei Fassungen waren dort besser als die Suche auf erfundenen
Märkten. Sie stehen in suche/VORAB_neubau.yaml und werden hier genau einmal auf 01/2024 bis 10/2026 gerechnet.
Nur Auswertung. Kein Bot, kein Konto, keine Order.

Aufruf:
    python -m suche.neubau --festlegen                     schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.neubau vor2024 <Arbeit>                Zahlen bis 31.12.2023 (Vergleich mit der Suche)
    python -m suche.neubau welten <Arbeit> <von> <bis>     p-Werte in erfundenen Märkten ohne Vorteil (Eichung des Zufallsvergleichs)
    python -m suche.neubau probelauf                       wie oft besteht in diesen Märkten eine Fassung?
    python -m suche.neubau rechnen <Arbeit>                die Rechnung, nur mit passender Prüfsumme und nur einmal

Die Kursdateien bauen python -m suche.rueckblick_daten <Arbeit> und suche.youtube_runde.baue_krypto.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft as bk
from suche import rueckblick as rb
from suche import youtube_runde as yr
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_neubau.yaml"
ERGEBNIS = ROOT / "suche" / "ergebnis_neubau.json"
WELTEN = ROOT / "suche" / "neubau_welten.json"
KEY = "VORAB_neubau sha256 "
MIN = rb.MIN
M64 = "datetime64[m]"


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["neubau"]


def _minuten(t: np.ndarray) -> np.ndarray:
    return t.astype(M64).astype(np.int64)


def kerzen(m, std_min: int, versatz: int) -> dict:
    """Kerzen zu std_min Minuten ab 18 Uhr New York plus versatz. i0 ist die erste 5-Minuten-Kerze nach dem Schluss."""
    ms = (m.nymin - 18 * 60 - versatz) % 1440
    tag = (m.t - ms.astype("timedelta64[m]")).astype("datetime64[D]").astype(np.int64)
    k = rb._kerzen(m, tag * (1440 // std_min) + ms // std_min)
    t = _minuten(m.t)
    k["ende"] = t[k["b"]] + 5
    k["i0"] = np.minimum(k["b"] + 1, m.n - 1)
    k["voll"] = (k["n"] >= std_min // 10) & (t[k["i0"]] - k["ende"] <= 60) & (k["b"] + 1 < m.n - 1)
    k["atr"] = rb._wilder(k["tr"], 14)
    return k


def _trend(m, i: np.ndarray) -> np.ndarray:
    g = m.gpos[m.tix[i]]
    return np.where(g >= 0, m.trend_vor[np.maximum(g, 0)], 0)


def _sig(i0, d, sd, t_max) -> list[dict]:
    return [{"i0": int(i), "d": int(r), "sd": float(s), "zd": 0.0, "t_max": np.datetime64(int(t), "m").astype("datetime64[ns]")}
            for i, r, s, t in zip(i0, d, sd, t_max) if np.isfinite(s) and s > 0]


def regel_band(m, p: dict, versatz: int, _vorbild=None) -> list[dict]:
    """Schluss außerhalb des Bollinger-Bands, RSI passt, Tagestrend passt: in Richtung des Ausbruchs."""
    k = kerzen(m, p["kerze_min"], versatz)
    c = pd.Series(k["C"])
    mitte, streu = c.rolling(p["band_n"]).mean().to_numpy(), c.rolling(p["band_n"]).std(ddof=0).to_numpy()
    dc = np.diff(k["C"], prepend=np.nan)
    auf, ab = rb._wilder(np.where(dc > 0, dc, 0.0), 14), rb._wilder(np.where(dc < 0, -dc, 0.0), 14)
    with np.errstate(divide="ignore", invalid="ignore"):
        rsi = np.where(ab == 0, 100.0, 100 - 100 / (1 + auf / ab))
    hoch = (k["C"] > mitte + p["band_breite"] * streu) & (rsi > p["rsi"])
    tief = (k["C"] < mitte - p["band_breite"] * streu) & (rsi < 100 - p["rsi"])
    d = np.where(hoch, 1, np.where(tief, -1, 0))
    j = np.flatnonzero((d != 0) & k["voll"] & (np.arange(len(d)) > 40) & (_trend(m, k["i0"]) == d))
    i0 = k["i0"][j]
    return _sig(i0, d[j], p["stop_atr"] * k["atr"][j], _minuten(m.t[i0]) + p["halten_std"] * 60)


def regel_kanal_long(m, p: dict, versatz: int, _vorbild=None) -> list[dict]:
    """Erster Schluss über dem Hoch der letzten n Kerzen: kaufen. Raus beim Schluss unter dem Tief der letzten n/2 Kerzen."""
    k = kerzen(m, p["kerze_min"], versatz)
    n, H, L, C = p["kanal"], pd.Series(k["H"]), pd.Series(k["L"]), k["C"]
    ueber = C > H.rolling(n).max().shift(1).to_numpy()
    unter = np.flatnonzero(C < L.rolling(p["kanal_raus"]).min().shift(1).to_numpy())
    tief = L.rolling(p["stop_kerzen"]).min().to_numpy()
    j = np.flatnonzero(ueber & ~np.r_[False, ueber[:-1]] & k["voll"] & (np.arange(len(C)) > n + 16))
    i0, atr = k["i0"][j], k["atr"][j]
    sd = np.clip(m.o[i0] - (tief[j] - p["stop_puffer_atr"] * atr), p["stop_min_atr"] * atr, p["stop_max_atr"] * atr)
    q = np.searchsorted(unter, j, side="right")
    raus = np.where(q < len(unter), k["ende"][unter[np.minimum(q, len(unter) - 1)]], k["ende"][-1])
    return _sig(i0, np.ones(len(j), int), sd, np.minimum(raus, _minuten(m.t[i0]) + p["halten_tage_max"] * 1440))


def regel_vorbild(m, p: dict, versatz: int, vorbild=None) -> list[dict]:
    """Jeden Tag zur festen Uhrzeit (UTC): Lief das Vorbild in den letzten 24 Stunden deutlich gegen den Tagestrend des Marktes,
    dann in Richtung dieses Trends einsteigen. vorbild = (Minuten, Schlusskurse) der 5-Minuten-Kerzen."""
    t, uhr = _minuten(m.t), p["uhr_utc_min"] + versatz
    tagmin = t % 1440
    j = np.flatnonzero((tagmin >= uhr) & (tagmin < uhr + 15))
    j = j[np.r_[True, (t[j] // 1440)[1:] != (t[j] // 1440)[:-1]]]
    t0, (vt, vc) = t[j], vorbild
    a, b = np.searchsorted(vt, t0) - 1, np.searchsorted(vt, t0 - p["vorbild_std"] * 60) - 1   # letzte fertige Kerze vor t0
    ok = (b >= 0) & (t0 - vt[np.maximum(a, 0)] <= p["vorbild_frisch_min"])
    lauf = np.where(ok, np.log(vc[np.maximum(a, 0)] / vc[np.maximum(b, 0)]), np.nan)
    streu = pd.Series(lauf).rolling(p["streuung_tage"], min_periods=p["streuung_min"]).std().shift(1).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        z = lauf / streu
    d = np.where(z > p["schwelle"], -1, np.where(z < -p["schwelle"], 1, 0))
    g = m.gpos[m.tix[j]]
    atr = np.where(g >= 1, m.atr_vor[np.maximum(g, 0)], np.nan)
    w = (d != 0) & (_trend(m, j) == d)
    return _sig(j[w], d[w], p["stop_tagesspanne"] * atr[w], t0[w] + p["halten_min"])


REGELN = {"band": regel_band, "kanal_long": regel_kanal_long, "vorbild": regel_vorbild}


def cfg_kurse(cfg: dict) -> dict:
    """Kosten, Handelstage, Trend und Verschiebung wie in den versiegelten Runden rueckblick und youtube_runde."""
    c, k = rb.lade_vorab(pruefen=False), yr.lade_vorab(pruefen=False)
    c["daten"]["krypto_alle_tage"] = k["daten"]["krypto_alle_tage"]
    c["kosten"]["nacht_pro_jahr"]["krypto"] = k["kosten"]["nacht_pro_jahr"]["krypto"]
    c["kosten"]["fester_spread"] = cfg["kosten"]["fester_spread"]
    return c


def markt(sym: str, arbeit: pathlib.Path, c: dict, bis: str, saat: int | None = None):
    m = yr.Markt(sym, arbeit, c, bis, saat)
    fest = c["kosten"]["fester_spread"].get(sym)
    if fest:                                                       # Capital.com nimmt bei Krypto einen festen Betrag (VK-30)
        m.sp = np.maximum(m.sp, fest) if saat is None else m.sp
    return m


def vorbild_kurse(sym: str, arbeit: pathlib.Path, bis: str) -> tuple[np.ndarray, np.ndarray]:
    z = np.load(arbeit / f"{sym}.npz")
    w = z["t"] <= np.datetime64(bis)
    return _minuten(z["t"][w]), z["c"][w].astype(float)


def spaeter(sig: list[dict], kerzen_spaeter: int) -> list[dict]:
    return [{**s, "i0": s["i0"] + kerzen_spaeter} for s in sig]


def _fenster(m, von: str, bis: str) -> np.ndarray:
    return np.flatnonzero((m.gtag >= np.datetime64(von)) & (m.gtag <= np.datetime64(bis)))


def _pf(r) -> float | None:
    x = rb.pf(np.asarray(r, float))
    return None if x is None else round(min(x, 999.0), 3)


def zahlen(w: pd.DataFrame, starts: list[int], mitte: str) -> dict:
    n, r, tag = len(starts), w["R"].to_numpy(float), w["tag"].to_numpy().astype("datetime64[D]")
    alt = tag < np.datetime64(mitte)
    jahr = tag.astype("datetime64[Y]").astype(int) + 1970
    d = w["richtung"].to_numpy()
    return {"trades": round(len(r) / n, 1), "summe_R": round(float(r.sum()) / n, 2), "gewinnfaktor": _pf(r),
            "gewinnfaktor_robust": _pf(w["R_robust"]), "trefferquote": round(float((r > 0).mean()), 3) if len(r) else None,
            "haelften": [_pf(r[alt]), _pf(r[~alt])],
            "jahre": {int(y): {"trades": round(int((jahr == y).sum()) / n, 1), "gewinnfaktor": _pf(r[jahr == y]),
                               "summe_R": round(float(r[jahr == y].sum()) / n, 2)} for y in np.unique(jahr)},
            "je_start": {int(s): _pf(w.loc[w["start"] == s, "R"]) for s in starts},
            "je_markt": {s: {"gewinnfaktor": _pf(x["R"]), "summe_R": round(float(x["R"].sum()) / n, 2)} for s, x in w.groupby("markt")},
            "kaufen": [round(int((d > 0).sum()) / n, 1), _pf(r[d > 0]), round(float(r[d > 0].sum()) / n, 2)],
            "verkaufen": [round(int((d < 0).sum()) / n, 1), _pf(r[d < 0]), round(float(r[d < 0].sum()) / n, 2)],
            "ohne_5_beste": _pf(np.sort(r)[:-5 * n]) if len(r) > 5 * n else None}


def rechne(arbeit: pathlib.Path, cfg: dict, von: str, bis: str, mitte: str, saat: int | None = None, zufall: bool = True,
           namen: list[str] | None = None, aendern: dict | None = None, spaet: int = 0) -> tuple[dict, pd.DataFrame]:
    c = cfg_kurse(cfg)
    ende = f"{bis}T23:59"
    maerkte, erg, alle = {}, {}, []
    for name in namen or list(cfg["fassungen"]):
        f = {**cfg["fassungen"][name], **(aendern or {})}
        p, teile, summen = f["werte"], [], None
        vb = vorbild_kurse(f["vorbild"], arbeit, ende) if f.get("vorbild") else None
        for sym in f["maerkte"]:
            if sym not in maerkte:
                maerkte[sym] = markt(sym, arbeit, c, ende, saat)
            m = maerkte[sym]
            for s in f["starts_min"]:
                tr = rb.echte_trades(m, spaeter(REGELN[f["regel"]](m, p, s, vb), spaet), c)
                if not tr.empty:
                    teile.append(tr.assign(start=s, fassung=name))
        w = pd.concat(teile, ignore_index=True)
        tag = w["tag"].to_numpy().astype("datetime64[D]")
        w = w[(tag >= np.datetime64(von)) & (tag <= np.datetime64(bis))].sort_values(["ein_utc", "markt", "start"]).reset_index(drop=True)
        e = zahlen(w, f["starts_min"], mitte)
        kosten = (np.array([maerkte[s].sp[i] for s, i in zip(w["markt"], w["i0"])]) / w["stop_abstand"] + w["gebuehr_R"].abs()).mean()
        jahre = (np.datetime64(bis) - np.datetime64(von)).astype(int) / 365.25
        e["kosten_R"] = round(float(kosten), 3)
        e["kosten_zahl"] = round(bk.kosten_zahl(float(kosten), e["trades"] / jahre), 2)
        if zufall:
            tage = [_fenster(maerkte[s], von, bis) for s in f["maerkte"]]
            schritte = np.arange(1, min(map(len, tage)) - c["zwilling"]["sperre_davor_tage"])
            summen = np.zeros(len(schritte))
            for sym, gf in zip(f["maerkte"], tage):
                for s in f["starts_min"]:
                    summen += rb.zwillings_summen(maerkte[sym], w[(w["markt"] == sym) & (w["start"] == s)], int(gf[0]), int(gf[-1]), schritte, c)
            summen /= len(f["starts_min"])
            echt = float(w["R"].sum()) / len(f["starts_min"])
            sa = float(summen.std(ddof=1))
            e["zufall"] = {"laeufe": len(schritte), "p": (1 + int((summen >= echt).sum())) / (len(schritte) + 1),
                           "geschlagen_pct": round(100.0 * float((summen < echt).mean()), 1), "mittel_R": round(float(summen.mean()), 2),
                           "z": round((echt - float(summen.mean())) / sa, 2) if sa > 0 else 0.0}
        erg[name] = e
        alle.append(w)
    return erg, pd.concat(alle, ignore_index=True)


def welten_p(cfg: dict) -> dict[str, np.ndarray]:
    text = WELTEN.read_text(encoding="utf-8")
    if sha256_text(text) != cfg["welten_sha256"]:
        raise SystemExit(f"{WELTEN.name} passt nicht zur Regeldatei")
    z = json.loads(text)
    return {n: np.array([w[n]["p"] for w in z.values()]) for n in cfg["fassungen"]}


def urteile(erg: dict, cfg: dict, welten: dict[str, np.ndarray]) -> None:
    """Grundhürde des Projekts, Holm über alle Fassungen, dazu die Hürde je Startzeit. Es zählt der größere von zwei p-Werten:
    aus der Verschiebung und aus dem Anteil der erfundenen Märkte mit einem mindestens so kleinen Wert."""
    h = cfg["huerden"]
    for n, e in erg.items():
        z, w = e["zufall"], welten[n]
        z["p_verschiebung"], z["p_welten"] = z["p"], (1 + int((w <= z["p"]).sum())) / (len(w) + 1)
        z["p"] = max(z["p_verschiebung"], z["p_welten"])
    hm = bk.holm({n: e["zufall"]["p"] for n, e in erg.items()}, h["alpha"], h["holm_anzahl"])
    for n, e in erg.items():
        g = []
        if e["kosten_zahl"] > h["max_kosten_zahl"]:
            g.append("Kosten-Zahl")
        if e["trades"] < h["min_trades"]:
            g.append("Trades")
        if (e["gewinnfaktor"] or 0) < h["min_gewinnfaktor"]:
            g.append("Gewinnfaktor")
        if (e["gewinnfaktor_robust"] or 0) < h["min_robust"]:
            g.append("1,5-fache Kosten")
        if any((x or 0) <= 1.0 for x in e["haelften"]):
            g.append("Hälften")
        if (e["jahre"].get(2026, {}).get("gewinnfaktor") or 0) <= 1.0:
            g.append("2026")
        starts = [x or 0 for x in e["je_start"].values()]
        if min(starts) <= 1.0 or float(np.mean(starts)) < h["min_mittel_starts"]:
            g.append("Startzeiten")
        e["p_holm"] = round(hm[n]["p_holm"], 4)
        if not hm[n]["bestanden"]:
            g.append("Zufall nach Holm")
        e["durchgefallen_bei"] = g
        e["urteil"] = "durchgefallen" if g else "bestanden"


def rechnen(arbeit: pathlib.Path) -> dict:
    cfg = lade_vorab()
    if ERGEBNIS.exists():
        raise SystemExit(f"{ERGEBNIS.name} gibt es schon. Gerechnet wird nur einmal.")
    f = cfg["fenster"]
    erg, tr = rechne(arbeit, cfg, f["von"], f["bis"], f["mitte"])
    urteile(erg, cfg, welten_p(cfg))
    kurz = ("trades", "gewinnfaktor", "summe_R", "haelften")
    for name, liste in cfg["auskunft"].items():
        for text, aendern in liste.items():
            neu = {**aendern}
            if "werte" in neu:
                neu["werte"] = {**cfg["fassungen"][name]["werte"], **neu["werte"]}
            spaet = neu.pop("kerzen_spaeter", 0)
            e, _ = rechne(arbeit, cfg, f["von"], f["bis"], f["mitte"], zufall=False, namen=[name], aendern=neu, spaet=spaet)
            erg[name].setdefault("auskunft", {})[text] = {k: e[name][k] for k in kurz}
    ERGEBNIS.write_text(json.dumps(erg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tr.drop(columns=["i0", "g"]).round(6).to_csv(arbeit / "neubau_trades.csv.gz", index=False)
    return erg


def main(argv: list[str]) -> int:
    if argv[:1] == ["--festlegen"]:
        journal_add(KEY + sha256_text(VORAB.read_text(encoding="utf-8")))
        return 0
    if argv[:1] == ["probelauf"]:
        cfg = lade_vorab(pruefen=False)
        w, zahl = welten_p(cfg), dict.fromkeys(cfg["fassungen"], 0)
        roh = json.loads(WELTEN.read_text(encoding="utf-8"))
        for z in roh.values():
            e = {n: {**x, "jahre": {2026: {"gewinnfaktor": x["pf26"]}}, "zufall": {"p": x["p"]}} for n, x in z.items()}
            urteile(e, cfg, w)
            for n, x in e.items():
                zahl[n] += x["urteil"] == "bestanden"
        print(len(roh), "Märkte ohne Vorteil, bestanden:", zahl)
        return 0
    arbeit = pathlib.Path(argv[1])
    if argv[0] == "vor2024":
        cfg = lade_vorab(pruefen=False)
        for name, f in cfg["fassungen"].items():
            e, _ = rechne(arbeit, cfg, f["alt_von"], "2023-12-31", f["alt_mitte"], namen=[name])
            print(name, json.dumps(e[name], ensure_ascii=False))
    elif argv[0] == "welten":
        cfg, z = lade_vorab(pruefen=False), {}
        f = cfg["fenster"]
        for saat in range(int(argv[2]), int(argv[3])):
            e, _ = rechne(arbeit, cfg, f["von"], f["bis"], f["mitte"], saat=saat)
            z[saat] = {n: {**{k: x[k] for k in ("trades", "gewinnfaktor", "gewinnfaktor_robust", "haelften", "je_start", "kosten_zahl")},
                           "pf26": x["jahre"].get(2026, {}).get("gewinnfaktor"), "p": round(x["zufall"]["p"], 6)} for n, x in e.items()}
        (arbeit / f"welten_{argv[2]}.json").write_text(json.dumps(z), encoding="utf-8")
    elif argv[0] == "rechnen":
        print(json.dumps(rechnen(arbeit), ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
