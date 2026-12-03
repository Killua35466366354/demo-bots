"""Pine-K5: Ziel an der nächsten Zone des 4-Std.-Charts (nur Rechnung, kein Bot, keine Order).

Regeln suche/VORAB_pine_k5_zonenziel.yaml, versiegelt im Protokoll, bevor gerechnet wurde. Kirons Wunsch vom
01.12.2026, frühe "sichere" Take-Profits für Gold zu prüfen. Einstiege, Filter, Kosten und R kommen aus
suche/pine5m_abfang4h.py (Variante abfang4h), die Zonen aus suche/gold_zonen.py. Die Kerzen kommen aus
XAUUSD_1min_utc.csv.gz (echtes UTC, strategie-suche/daten/LIESMICH_zeit.md), zu 5-Min.-Kerzen zusammengefasst;
die 1-Min.-Kerzen entscheiden, ob Stop oder Ziel in derselben 5-Min.-Kerze zuerst kam (unklar: der Stop).

    python -m suche.pine_k5_zonenziel --festlegen "Grund"   # Prüfsumme ins Protokoll, BEVOR gerechnet wird
    python -m suche.pine_k5_zonenziel [Datenordner]         # rechnet, schreibt suche/ergebnis_pine_k5_zonenziel.*
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import gold_zonen as gz
from suche import pine5m as p5
from suche import pine5m_abfang4h as a4
from suche import pine5m_konto5 as k5
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = p5.ROOT
VORAB = ROOT / "suche" / "VORAB_pine_k5_zonenziel.yaml"
KEY = "VORAB_pine_k5_zonenziel sha256 "
DATEI = "XAUUSD_1min_utc.csv.gz"
MIN_ZIEL_R = 1.0                                   # Mindestabstand des Ziels in Pine-R (VORAB: ziel.setzen)
VARIANTEN = ("abfang4h", "zonenziel", "zonenziel_abfang")
HAUPT = "zonenziel"


def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("VORAB_pine_k5_zonenziel.yaml passt nicht zur Prüfsumme im Journal. Erst versiegeln.")
    if not gz.vorab_ok():
        raise SystemExit("VORAB_gold_zonen.yaml passt nicht zum Journal, die Zonen-Rechnung ist nicht belegt.")
    return yaml.safe_load(text)["pine_k5_zonenziel"]


def lade_utc(ordner: pathlib.Path = p5.DATEN) -> tuple[pd.DataFrame, pd.DataFrame]:
    """5-Min.-Kerzen aus der UTC-1-Min.-Datei (leere Kerzen fallen weg), dazu die 1-Min.-Kerzen selbst."""
    df1 = pd.read_csv(ordner / DATEI, parse_dates=["utc"], index_col="utc")
    df1 = df1[df1.index >= pd.Timestamp(p5.KONTROLLE[0]) - p5.VORLAUF]
    df1 = df1[~df1.index.duplicated()].sort_index()
    df5 = pd.DataFrame({"open": df1["open"].resample("5min").first(),
                        "high": df1["high"].resample("5min").max(),
                        "low": df1["low"].resample("5min").min(),
                        "close": df1["close"].resample("5min").last()}).dropna()
    return df5, df1


class Markt(a4.Markt):
    """Wie der Abfänger-Test (Einstiege, Hedging, Termin-Pause, Hintergrund), dazu Zonen und 1-Min.-Kerzen."""

    def __init__(self, spec: dict, df5: pd.DataFrame, df1: pd.DataFrame):
        super().__init__(spec, df5)
        self.gzm = gz.markt(df5)
        self.zz = gz.zonen(self.gzm.o4, self.gzm.h4, self.gzm.l4, self.gzm.c4, self.gzm.atr4)
        self.z_best = np.array([z.k_best for z in self.zz], dtype=np.int64)
        self.h1 = df1["high"].to_numpy(float)
        self.l1 = df1["low"].to_numpy(float)
        self.grenze = np.searchsorted(df1.index.values.astype("datetime64[ns]"),
                                      self.t.values.astype("datetime64[ns]"))

    def ziel(self, i0: int, d: int, entry: float, sp: float, r: float) -> tuple[float, float] | None:
        """Ziellinie und Ziel in R beim Einstieg (Eröffnung der Kerze i0), None ohne gültige Zone.

        Gültig sind nur Zonen der Gegenseite, die am Schluss einer vor i0 fertigen 4-Std.-Kerze bestätigt und bis
        dahin weder gebrochen noch abgelaufen sind. Es gewinnt die nächstgelegene mit mindestens MIN_ZIEL_R."""
        k4 = int(np.searchsorted(self.gzm.k_bis, i0, side="left")) - 1
        if k4 < 0:
            return None
        a = int(np.searchsorted(self.z_best, k4 - gz.ABLAUF_KERZEN, side="left"))
        b = int(np.searchsorted(self.z_best, k4, side="right"))
        bestes = None
        for z in self.zz[a:b]:
            if z.typ != -d or (0 <= z.k_bruch <= k4) or z.k_best + gz.ABLAUF_KERZEN < k4:
                continue
            zr = (d * (z.innen - entry) - (sp if d < 0 else 0.0)) / r
            if zr >= MIN_ZIEL_R and (bestes is None or zr < bestes[1]):
                bestes = (float(z.innen), float(zr))
        return bestes

    def _zuerst(self, j_abs: int, d: int, entry: float, sp: float, r: float, stop_r: float, ziel_r: float) -> str:
        """Was kam in der 5-Min.-Kerze j_abs zuerst, "stop" oder "ziel"? Unklar (dieselbe 1-Min.-Kerze oder keine
        1-Min.-Kerze): der Stop, nie das Ziel (VORAB: lesart)."""
        a = int(self.grenze[j_abs])
        b = int(self.grenze[j_abs + 1]) if j_abs + 1 < len(self.grenze) else len(self.h1)
        if d == 1:
            lv_stop, lv_ziel = entry + stop_r * r, entry + ziel_r * r
            for k in range(a, b):
                if self.l1[k] <= lv_stop:
                    return "stop"
                if self.h1[k] >= lv_ziel:
                    return "ziel"
        else:
            lv_stop, lv_ziel = entry - sp - stop_r * r, entry - sp - ziel_r * r
            for k in range(a, b):
                if self.h1[k] >= lv_stop:
                    return "stop"
                if self.l1[k] <= lv_ziel:
                    return "ziel"
        return "stop"

    def trade(self, i: int, d: int, variante: str, faktor: float = 1.0) -> dict:
        if variante not in ("zonenziel", "zonenziel_abfang"):
            return super().trade(i, d, variante, faktor)
        tr = super().trade(i, d, "pine", faktor)           # Pine-Ausstieg (Kirons Ausstieg) oder offen bis Datenende
        sp = self.spec["spread"] * faktor
        i0, r, entry = tr["i0"], tr["r_dist"], tr["entry"]
        z = self.ziel(i0, d, entry, sp, r)
        zr = z[1] if z is not None else None
        opn, fav, adv, _ = self._profit(i0, d, sp, entry, r)
        ende = tr["ie"] - i0 - (1 if tr["grund"] == "pine" else 0)
        if variante == "zonenziel":
            hit = ziel_treffer(opn, fav, ende, zr)
            hit = (*hit, "zone") if hit is not None else None
        else:
            hit = ziel_und_stop(opn, fav, adv, ende, zr,
                                lambda j, stop: self._zuerst(i0 + j, d, entry, sp, r, stop, zr))
        if hit is None:
            return {**tr, "ziel_r": zr}
        k, res, grund = hit
        ie = i0 + k
        naechte = int(self.tag_nr[ie] - self.tag_nr[i0])
        swap = naechte * p5.SWAP_JAHR / 365 * entry / r
        return {**tr, "ie": ie, "r": float(res - swap), "grund": grund, "kerzen": int(k),
                "swap_r": float(swap), "ziel_r": zr}


def ziel_treffer(opn: np.ndarray, fav: np.ndarray, ende: int, zr: float | None) -> tuple[int, float] | None:
    """Erste Kerze bis `ende`, in der das Ziel füllt: (Kerze, Ergebnis in R) oder None. Eröffnet eine Kerze jenseits
    des Ziels, zählt die Eröffnung (VORAB: ziel.fuellung)."""
    if zr is None or ende < 0:
        return None
    w = slice(0, ende + 1)
    mask = (opn[w] >= zr) | (fav[w] >= zr)
    if not mask.any():
        return None
    j = int(np.argmax(mask))
    return j, float(opn[j]) if opn[j] >= zr else float(zr)


def ziel_und_stop(opn: np.ndarray, fav: np.ndarray, adv: np.ndarray, ende: int, zr: float | None,
                  zuerst) -> tuple[int, float, str] | None:
    """Ziel und nachgezogener Stop zusammen (Variante zonenziel_abfang): erst nur das Ziel, ab Kerze WARTEN_KERZEN
    dazu der Stop 0,5 R hinter dem besten Kurs wie in suche/pine5m_abfang4h.py. Kommen beide in derselben Kerze in
    Frage, entscheidet `zuerst(Kerze, Stop)` mit "stop" oder "ziel" (VORAB: lesart). Je Kerze zählt erst der Stop
    aus den Kerzen davor, dann rückt der beste Kurs mit dieser Kerze nach. (Kerze, Ergebnis in R, Grund) oder None."""
    best = None
    for j in range(0, ende + 1):
        if best is None and j >= a4.WARTEN_KERZEN:
            best = float(opn[j])
        stop = best - a4.NACHZIEH_R if best is not None else None
        if stop is not None and opn[j] <= stop:
            return j, float(opn[j]), "abfang4h"
        if zr is not None and opn[j] >= zr:
            return j, float(opn[j]), "zone"
        s_hit = stop is not None and adv[j] <= stop
        z_hit = zr is not None and fav[j] >= zr
        if s_hit and z_hit:
            return (j, float(zr), "zone") if zuerst(j, stop) == "ziel" else (j, float(stop), "abfang4h")
        if s_hit:
            return j, float(stop), "abfang4h"
        if z_hit:
            return j, float(zr), "zone"
        if best is not None:
            best = max(best, float(fav[j]))
    return None


def _anteile(trades: list[dict]) -> dict:
    mit = [t for t in trades if t.get("ziel_r") is not None]
    return {"anteil_mit_ziel_pct": round(100 * len(mit) / max(1, len(trades)), 1) if trades else None,
            "anteil_ziel_schliesst_pct": round(100 * sum(1 for t in trades if t["grund"] == "zone")
                                               / max(1, len(trades)), 1) if trades else None}


def rechne(ordner: pathlib.Path = p5.DATEN) -> dict:
    spec = next(s for s in p5.maerkte() if s["symbol"] == k5.SYMBOL)
    df5, df1 = lade_utc(ordner)
    m = Markt(spec, df5, df1)
    out = {}
    for name in VARIANTEN:
        tr = m.simuliere(*p5.ZEITRAUM, name)
        tr_k = m.simuliere(*p5.KONTROLLE, name)
        out[name] = {
            "zeitraum": p5.kennzahlen(m, tr, *p5.ZEITRAUM),
            "robust": p5.kennzahlen(m, m.simuliere(*p5.ZEITRAUM, name, p5.ROBUST), *p5.ZEITRAUM),
            "haelfte_1": p5.kennzahlen(m, p5.teil(tr, m, *p5.HAELFTEN[0]), *p5.HAELFTEN[0]),
            "haelfte_2": p5.kennzahlen(m, p5.teil(tr, m, *p5.HAELFTEN[1]), *p5.HAELFTEN[1]),
            "jahr_2026": p5.kennzahlen(m, p5.teil(tr, m, *p5.JAHR_2026), *p5.JAHR_2026),
            "kontrolle": p5.kennzahlen(m, tr_k, *p5.KONTROLLE),
            "groesster_verlust_r": k5.extra(tr)["groesster_verlust_r"],
            **_anteile(tr)}
        z = out[name]["zeitraum"]
        print(name, z["trades"], z["pf_r"], z["summe_r"], out[name]["kontrolle"]["pf_r"], flush=True)
    return out


def urteil(res: dict) -> dict:
    ok, fehl = p5.bestanden(res[HAUPT])
    vgl = {z: {"zonenziel": {"pf_r": res[HAUPT][z]["pf_r"], "summe_r": res[HAUPT][z]["summe_r"]},
               "abfang4h": {"pf_r": res["abfang4h"][z]["pf_r"], "summe_r": res["abfang4h"][z]["summe_r"]}}
           for z in ("zeitraum", "kontrolle")}
    return {"haupt": HAUPT, "bestanden": ok, "verfehlt": fehl, "vergleich": vgl}


def bericht(res: dict, u: dict) -> str:
    z = ["# Pine-K5: Ziel an der nächsten Zone des 4-Std.-Charts (Gold 5 Min., echtes UTC)", "",
         "Regeln suche/VORAB_pine_k5_zonenziel.yaml. Einstiege und Filter wie die Variante abfang4h aus "
         "VORAB_pine5m_abfang4h.yaml, Kerzen aus XAUUSD_1min_utc.csv.gz. Ziel beim Einstieg an der inneren Linie "
         "der nächsten gültigen Gegenzone ab 1 Pine-R, nie geändert. Nur Rechnung, kein Bot.", "",
         "**" + HAUPT + ": " + ("bestanden.**" if u["bestanden"] else "nicht bestanden:** "
                                + "; ".join(u["verfehlt"]) + "."), "",
         "| Variante | Trades | je Woche | PF | Summe R | Rückgang R | größter Verlust R | Haltedauer Std. (Median) | "
         "mit Ziel | Ziel schließt | PF ×1,5 | H1 | H2 | 2026 | Kontrolle | Summe R Kontrolle |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, a in res.items():
        zz = a["zeitraum"]
        mz = f"{a['anteil_mit_ziel_pct']} %" if a["anteil_mit_ziel_pct"] is not None else "-"
        zs = f"{a['anteil_ziel_schliesst_pct']} %" if a["anteil_ziel_schliesst_pct"] is not None else "-"
        z.append(f"| {name} | {zz['trades']} | {zz['je_woche']} | {zz['pf_r']} | {zz['summe_r']} | "
                 f"{zz['max_rueckgang_r']} | {a['groesster_verlust_r']} | {zz['haltedauer_std_median']} | "
                 f"{mz} | {zs} | {a['robust']['pf_r']} | {a['haelfte_1']['pf_r']} | {a['haelfte_2']['pf_r']} | "
                 f"{a['jahr_2026']['pf_r']} | {a['kontrolle']['pf_r']} | {a['kontrolle']['summe_r']} |")
    return "\n".join(z) + "\n"


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        grund = argv[1] if len(argv) > 1 else ""
        sha = sha256_text(VORAB.read_text(encoding="utf-8"))
        if last_value(journal_lines(), KEY) == sha:
            print("Schon versiegelt.")
            return 0
        journal_add(f"Pine-K5 Ziel an der nächsten Zone festgelegt (suche/VORAB_pine_k5_zonenziel.yaml, Rechnung "
                    f"suche/pine_k5_zonenziel.py), vor dem Rechnen. {grund} {KEY}{sha}".replace("  ", " "))
        print(KEY + sha)
        return 0
    check_vorab()
    a4.check_vorab()
    k5.check_vorab()
    p5.check_vorab()
    ordner = pathlib.Path(argv[0]) if argv else p5.DATEN
    res = rechne(ordner)
    u = urteil(res)
    erg = {"vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")), "urteil": u, "varianten": res}
    (ROOT / "suche" / "ergebnis_pine_k5_zonenziel.json").write_text(
        json.dumps(erg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "suche" / "ergebnis_pine_k5_zonenziel.md").write_text(bericht(res, u), encoding="utf-8")
    print(bericht(res, u))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
