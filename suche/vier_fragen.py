"""Kirons vier Fragen als Ausstieg für Pine-K5 (suche/VORAB_vier_fragen.yaml). Nur Rechnung, kein Bot.

python -m suche.vier_fragen --trocken              Selbsttests auf erfundenen Kursen
python -m suche.vier_fragen --welten <zahl> <saat> <datei>   erfundene Goldwelten ohne Vorteil
python -m suche.vier_fragen --rechnen <ordner>     einmal mit echten Kursen, nur nach dem Siegel im Protokoll
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft as bk
from suche import pine5m as p5
from suche import pine5m_abfang4h as ab
from suche import pine5m_konto5 as k5
from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = p5.ROOT
VORAB = ROOT / "suche" / "VORAB_vier_fragen.yaml"
KEY = "VORAB_vier_fragen sha256 "
KEY_WELTEN = "vier_fragen_welten.jsonl sha256 "
STUNDE = 12                                        # 5-Minuten-Kerzen je Stunde
CFG = yaml.safe_load(VORAB.read_text(encoding="utf-8"))["vier_fragen"]
Z, F, VAR = CFG["zahlen"], CFG["fenster"], tuple(CFG["varianten"])


def echtes_utc(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Dateizeit der HistData-Kerzen in echtes UTC (strategie-suche/daten/LIESMICH_zeit.md)."""
    x = (idx + pd.Timedelta(hours=2)).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
    x = x.tz_convert("UTC").tz_localize(None)
    return pd.DatetimeIndex(pd.Series(x).ffill().bfill())


def alle_termine() -> np.ndarray:
    from gold.v2 import termine
    a = list(termine.load()["utc"].to_numpy("datetime64[ns]"))
    b = [pd.Timestamp(f"{d} 14:00", tz="America/New_York").tz_convert("UTC").tz_localize(None).to_datetime64()
         for d in CFG["fed_protokoll"]]
    return np.sort(np.array(a + b, dtype="datetime64[ns]"))


class Markt(ab.Markt):
    """Pine-K5 ohne Kiron: Einstiege wie live, Ausstieg nur über den Abfänger ab der 4. Stunde."""

    def __init__(self, spec, df):
        super().__init__(spec, df)
        schluss = echtes_utc(self.t) + pd.Timedelta(minutes=5)
        b = schluss.tz_localize("UTC").tz_convert("Europe/Berlin")
        self.blick = np.asarray((b.minute == 0) & (b.hour >= Z["von_uhr"]) & (b.hour <= Z["bis_uhr"]) & (b.weekday < 5))
        ev, s = alle_termine(), schluss.to_numpy("datetime64[ns]")
        j = np.searchsorted(ev, s, side="right")
        nxt = np.where(j < len(ev), ev[np.minimum(j, len(ev) - 1)], np.datetime64("2262-01-01"))
        self.news = (nxt <= s + np.timedelta64(Z["termin_std"], "h")) | np.asarray((b.weekday == 4) & (b.hour >= Z["freitag_ab"]))

    def trade(self, i, d, variante, faktor=1.0):
        if variante != "ohne_kiron":
            return super().trade(i, d, variante, faktor)
        sp, i0, r = self.spec["spread"] * faktor, i + 1, self.r_dist(i)
        entry = self.o[i0] + sp if d == 1 else self.o[i0]
        a, k, res, grund, lang = i0 + ab.WARTEN_KERZEN, self.n - 1, None, "offen", 1024
        while a < self.n:                          # derselbe Nachzug wie ab.nachziehen, nur in Blöcken gerechnet
            b = min(a + lang, self.n)
            s = slice(a, b)
            if d == 1:
                o, f, w = (self.o[s] - entry) / r, (self.h[s] - entry) / r, (self.l[s] - entry) / r
            else:
                o, f, w = (entry - self.o[s] - sp) / r, (entry - self.l[s] - sp) / r, (entry - self.h[s] - sp) / r
            stop = np.maximum.accumulate(np.r_[o[0], f[:-1]]) - ab.NACHZIEH_R
            hit = (o <= stop) | (w <= stop)
            if hit.any():
                j = int(np.argmax(hit))
                k, res, grund = a + j, float(o[j] if o[j] <= stop[j] else stop[j]), "abfang4h"
                break
            if b == self.n:
                break
            lang *= 4
        if res is None:
            res = self.wert(d, entry, r, sp, self.c[k])
        return self.fertig({"i": i, "i0": i0, "d": d, "r_dist": r, "entry": entry, "sp": sp}, k, res, grund)

    @staticmethod
    def wert(d, entry, r, sp, kurs):
        return float((kurs - entry) / r if d == 1 else (entry - kurs - sp) / r)

    def stand(self, t, x):
        return self.wert(x["d"], x["entry"], x["r_dist"], x["sp"], self.c[t])

    def fertig(self, t, ie, res, grund):
        swap = int(self.tag_nr[ie] - self.tag_nr[t["i0"]]) * p5.SWAP_JAHR / 365 * t["entry"] / t["r_dist"]
        return {**t, "ie": int(ie), "r": float(res - swap), "grund": grund, "kerzen": int(ie - t["i0"]), "swap_r": float(swap)}


def antworten(m: Markt, t: int, offen: list[dict]) -> dict:
    """Die vier Fragen am Schluss der Kerze t, nur mit dem, was dann bekannt ist."""
    w = [m.stand(t, x) for x in offen]
    s = sum(w)
    if s < Z["genug_r"] or t < STUNDE:
        return {"genug": False}
    seite = sum(x["d"] for x, y in zip(offen, w) if y > 0)
    seite = np.sign(seite) if seite else offen[int(np.argmax(w))]["d"]
    lauf = seite * (m.c[t] / m.c[t - STUNDE] - 1) * 100
    kurz = seite * (m.c[t] / m.c[t - STUNDE // 4] - 1) * 100
    alt = sum(m.stand(t - STUNDE, x) for x in offen if x["i0"] <= t - STUNDE)
    return {"genug": True, "news": bool(m.news[t]), "richtung": bool(lauf >= Z["lauf_pct"] and kurz <= Z["pause_pct"]),
            "sicher": bool(s - alt >= Z["anstieg_r"])}


def raus(variante: str, a: dict) -> bool:
    if not a["genug"]:
        return False
    if variante == "f1_termin":
        return a["news"]
    if variante == "f2_schub_vorbei":
        return a["richtung"]
    return a["news"] + a["richtung"] + a["sicher"] >= 2


def laufe(m, variante, liste=None, kand=None, faktor=1.0, spaeter=0):
    """Mit liste: jeder Trade der Basis wird nur früher geschlossen. Mit kand: echter Ablauf mit allen Kontoregeln."""
    fertig, offen = [], []                         # offen: [Platz in der Liste, Trade]
    aus = [None] * (len(liste) if liste is not None else 0)
    ein = [(x["i0"], n) for n, x in enumerate(liste)] if liste is not None else [(i + 1, (i, d)) for i, d in kand]
    blicke = np.flatnonzero(m.blick)
    q = 0

    def weg(p, x):
        if liste is not None:
            aus[p] = x
        else:
            fertig.append(x)

    def bis(t_neu):                                # alle Blicke vor t_neu, Kerze t zeigt nur Trades mit i0 <= t < ie
        nonlocal q, offen
        while q < len(blicke) and blicke[q] < t_neu:
            t = int(blicke[q])
            q += 1
            for p, x in [y for y in offen if y[1]["ie"] <= t]:
                weg(p, x)
            offen = [y for y in offen if y[1]["ie"] > t]
            if not offen or t + 1 + spaeter >= m.n:
                continue
            tr = [x for _, x in offen]
            if not raus(variante, antworten(m, t, tr)):
                continue
            rest = []
            for p, x in offen:
                k = t + 1 + spaeter
                if m.stand(t, x) > 0 and x["ie"] >= k:
                    weg(p, m.fertig(x, k, m.wert(x["d"], x["entry"], x["r_dist"], x["sp"], m.o[k]), "vier_fragen"))
                else:
                    rest.append((p, x))
            offen = rest

    if len(ein):
        q = int(np.searchsorted(blicke, ein[0][0]))
    for i0, w in ein:
        bis(i0)
        if liste is not None:
            offen.append((w, liste[w]))
            continue
        i, d = w
        da = [y for y in offen + [(None, x) for x in fertig[-8:]] if y[1]["ie"] > i0
              or (y[1]["ie"] == i0 and y[1]["grund"] != "vier_fragen")]   # in dieser Kerze erst nach der Eröffnung zu
        if d == 0:
            seiten = {x["d"] for _, x in da}
            if len(seiten) != 1:
                continue
            d = seiten.pop()
        if len(da) >= p5.MAX_OFFEN or m.sperre[i] or m.hg[i] == -d:
            continue
        offen.append((None, m.trade(i, d, "ohne_kiron", faktor)))
    bis(m.n)
    for p, x in offen:
        weg(p, x)
    return aus if liste is not None else sorted(fertig, key=lambda y: (y["i0"], y["i"]))


def vorzeichen_p(tage, delta, rng, laeufe):
    s = pd.Series(delta).groupby(np.asarray(tage)).sum().to_numpy()
    s = s[s != 0]
    if not len(s):
        return 1.0, 0.0
    sim = rng.choice(np.array([-1.0, 1.0]), size=(laeufe, len(s))) @ s
    return float((1 + (sim >= s.sum() - 1e-12).sum()) / (laeufe + 1)), float(s.sum())


def pf(r):
    v = -r[r < 0].sum()
    return float(r[r > 0].sum() / v) if v > 0 else 99.0


def rueckgang(r, ie):
    k = np.r_[0.0, np.cumsum(r[np.argsort(ie, kind="stable")])]
    return float((np.maximum.accumulate(k) - k).max())


def spec():
    return next(s for s in p5.maerkte() if s["symbol"] == k5.SYMBOL)


def rechne(ordner: pathlib.Path) -> dict:
    prot = journal_lines()
    if last_value(prot, KEY) != sha256_text(VORAB.read_text(encoding="utf-8")):
        raise SystemExit("VORAB_vier_fragen.yaml passt nicht zur Prüfsumme im Protokoll.")
    welten = (ROOT / "suche" / "vier_fragen_welten.jsonl").read_text(encoding="utf-8")
    if last_value(prot, KEY_WELTEN) != sha256_text(welten):
        raise SystemExit("vier_fragen_welten.jsonl passt nicht zur Prüfsumme im Protokoll.")
    W = [json.loads(x) for x in welten.splitlines()]
    if len(W) != CFG["welten"]:
        raise SystemExit("Es fehlen erfundene Welten.")
    ziel = ROOT / "suche" / "ergebnis_vier_fragen.json"
    if ziel.exists():
        raise SystemExit("schon gerechnet")
    ab.check_vorab()
    df = pd.read_csv(p5.DATEN / f"{k5.SYMBOL}_5min.csv.gz", parse_dates=["utc"], index_col="utc")
    df = df[df.index >= pd.Timestamp(CFG["vorlauf"])]
    m = Markt(spec(), df[~df.index.duplicated()].sort_index())
    bis = F["bis"] + " 23:59"
    basis, rob = (m.simuliere(CFG["start"], bis, "ohne_kiron", f) for f in (1.0, p5.ROBUST))
    kand = m.kandidaten(F["von"], bis)
    teile = {"haupt": (F["von"], F["bis"]), "haelfte_1": (F["von"], F["mitte_bis"]), "haelfte_2": (F["mitte"], F["bis"]),
             "jahr_2024": ("2024-01-01", "2024-12-31"), "jahr_2025": ("2025-01-01", "2025-12-31"),
             "jahr_2026": ("2026-01-01", F["bis"]), "frueher": (CFG["start"], "2023-12-31")}

    def masken(tr):
        e = pd.DatetimeIndex([m.t[x["i0"]] for x in tr])
        return {k: np.asarray((e >= pd.Timestamp(a)) & (e <= pd.Timestamp(b + " 23:59"))) for k, (a, b) in teile.items()}

    def block(tr, M):
        r, ie = np.array([x["r"] for x in tr]), np.array([x["ie"] for x in tr])
        return {k: {"trades": int(x.sum()), "gewinnfaktor": round(pf(r[x]), 3), "summe_R": round(float(r[x].sum()), 1),
                    "treffer_pct": round(100 * float((r[x] > 0).mean()), 1), "groesster_verlust_R": round(float(r[x].min()), 2),
                    "rueckgang_R": round(rueckgang(r[x], ie[x]), 1)} for k, x in M.items()}

    M, Mr = masken(basis), masken(rob)
    rb, rr = (np.array([x["r"] for x in tr]) for tr in (basis, rob))
    ablauf0 = float(np.sum([x["r"] for x in m.simuliere(F["von"], bis, "ohne_kiron")]))
    tage = pd.DatetimeIndex([m.t[x["i0"]] for x in basis]).floor("D")
    erg = {"vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "ohne_kiron": block(basis, M),
           "ohne_kiron_robust": round(pf(rr[Mr["haupt"]]), 3), "ohne_kiron_ablauf_R": round(ablauf0, 1), "varianten": {}}
    rng, ps, D = np.random.default_rng(CFG["saat"]), {}, {}
    for n in VAR:
        neu, neu_r, neu_s = laufe(m, n, basis), laufe(m, n, rob), laufe(m, n, basis, spaeter=1)
        r = np.array([x["r"] for x in neu])
        d, dr = r - rb, np.array([x["r"] for x in neu_r]) - rr
        p, _ = vorzeichen_p(tage[M["haupt"]], d[M["haupt"]], rng, CFG["vorzeichen_laeufe"])
        geeicht = (1 + sum(x[n][0] <= p for x in W)) / (len(W) + 1)
        gross = M["haupt"] & (rb >= np.quantile(rb[M["haupt"]], 0.95))
        w = laufe(m, n, kand=kand)
        a = block(neu, M)
        a |= {"robust": round(pf(np.array([x["r"] for x in neu_r])[Mr["haupt"]]), 3),
              "delta_R": {k: round(float(d[x].sum()), 1) for k, x in M.items()}
              | {"robust": round(float(dr[Mr["haupt"]].sum()), 1),
                 "eine_kerze_spaeter": round(float((np.array([x["r"] for x in neu_s]) - rb)[M["haupt"]].sum()), 1),
                 "beste_5_pct": round(float(d[gross].sum()), 1), "alle_anderen": round(float(d[M["haupt"] & ~gross].sum()), 1)},
              "ausstiege": int(sum(x["grund"] == "vier_fragen" for x, y in zip(neu, M["haupt"]) if y)),
              "ablauf": {"trades": len(w), "summe_R": round(float(sum(x["r"] for x in w)), 1),
                         "gewinnfaktor": round(pf(np.array([x["r"] for x in w])), 3)},
              "zufall": {"p_vorzeichen": round(p, 5), "p": round(max(p, geeicht), 5)}}
        ps[n], D[n] = max(p, geeicht), d
        erg["varianten"][n] = a
    h = bk.holm(ps, anzahl=CFG["urteil"]["holm_anzahl"])
    for n, a in erg["varianten"].items():
        d = a["delta_R"]
        a["holm"] = h[n]
        a["nicht_besser_bei"] = [k for k, x in (("Unterschied", d["haupt"] > 0), ("Hälfte 1", d["haelfte_1"] >= 0),
                                                ("Hälfte 2", d["haelfte_2"] >= 0), ("1,5-fache Kosten", d["robust"] > 0),
                                                ("echter Ablauf", a["ablauf"]["summe_R"] > ablauf0)) if not x]
        a["huerden_verfehlt"] = [k for k, x in (
            ("Trades", a["haupt"]["trades"] >= 100), ("Gewinnfaktor", a["haupt"]["gewinnfaktor"] >= 1.2),
            ("Kosten", a["robust"] >= 1.0), ("2026", a["jahr_2026"]["gewinnfaktor"] > 1.0),
            ("Hälften", min(a["haelfte_1"]["gewinnfaktor"], a["haelfte_2"]["gewinnfaktor"]) > 1.0)) if not x]
        a["urteil"] = ("durchgefallen" if a["nicht_besser_bei"] or not h[n]["bestanden"] else
                       "hilft, Bot bleibt unter der Hürde" if a["huerden_verfehlt"] else "bestanden")
    ziel.write_text(json.dumps(erg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ordner.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"ein": [m.t[x["i0"]] for x in basis], "aus": [m.t[x["ie"]] for x in basis], "richtung": [x["d"] for x in basis],
                  "r_ohne_kiron": rb, **{f"delta_{n}": x for n, x in D.items()}}).to_csv(ordner / "vier_fragen_trades.csv.gz", index=False)
    return erg


def welt(saat, tage=700):
    """Erfundene Goldkurse als Zufallsweg ohne Vorteil, Montag bis Freitag (wie in VORAB_kiron_blick)."""
    r = np.random.default_rng(saat)
    tg = pd.bdate_range("2024-01-01", periods=tage)
    t = (tg.to_numpy("datetime64[ns]")[:, None] + (np.arange(288) * np.timedelta64(5, "m"))[None, :]).ravel()
    ret = r.normal(0, 0.0006, len(t)) * np.repeat(np.exp(r.normal(0, 0.35, tage)), 288)
    c = 2000 * np.exp(np.cumsum(ret))
    o = np.r_[2000.0, c[:-1]]
    z = np.abs(r.normal(0, 0.0003, (2, len(t))))
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * np.exp(z[0]), "low": np.minimum(o, c) * np.exp(-z[1]),
                         "close": c}, index=pd.DatetimeIndex(t, name="utc"))


def welten(zahl: int, saat: int, datei: pathlib.Path) -> None:
    s = spec()
    with open(datei, "a", encoding="utf-8") as f:
        for w in range(saat, saat + zahl):
            m = Markt(s, welt(w))
            basis = m.simuliere("2024-04-01", str(m.t[-1] - pd.Timedelta(days=10)), "ohne_kiron")
            rb, tage = np.array([x["r"] for x in basis]), pd.DatetimeIndex([m.t[x["i0"]] for x in basis]).floor("D")
            z = {"welt": w, "trades": len(basis)}
            for n in VAR:
                d = np.array([x["r"] for x in laufe(m, n, basis)]) - rb
                p, x = vorzeichen_p(tage, d, np.random.default_rng(w), 2000)
                z[n] = [round(p, 4), round(x, 1)]
            f.write(json.dumps(z) + "\n")
            f.flush()


def main(argv: list[str]) -> int:
    if argv[:1] == ["--welten"]:
        welten(int(argv[1]), int(argv[2]), pathlib.Path(argv[3]))
    elif argv[:1] == ["--rechnen"]:
        e = rechne(pathlib.Path(argv[1]))
        print(json.dumps(e, ensure_ascii=False, indent=1))
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
