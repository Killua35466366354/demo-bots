"""Wer verkauft gerade und warum? Drei Zeichen für den Einsatz der nächsten Tage (VORAB_anleger.yaml).

Kirons Auftrag vom 01.01.2027, 22:25 UTC: erkennen, "wie die Menschenmassen sich da so, verhalten und wie die reagieren" und
"wie würden Leute Panik verkaufen". Gefunden an 2015 bis 2018 und 2022 bis 2023, gemessen an den Trades der 16 Bots, immer
gegen dasselbe Gesamtrisiko, gleichmäßig auf alle Trades verteilt. Kein Bot, keine Order.

    python3 -m suche.anleger --festlegen     # Prüfsumme der Regeldatei ins Protokoll
    python3 -m suche.anleger lernen          # die Lernjahre
    python3 -m suche.anleger probe           # sieht ein Zeichen in die Zukunft?
    python3 -m suche.anleger urteil          # 01/2024 bis 10/2026, nur einmal und erst nach dem Siegel
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml
from pandas.tseries.holiday import USFederalHolidayCalendar

from suche import beweiskraft, kurse
from suche import hoher_einsatz as H
from suche.runde1 import journal_add, journal_lines, last_value
from suche.umdrehen_wahl import SYM

HIER = pathlib.Path(__file__).parent
REGEL = HIER / "VORAB_anleger.yaml"
KEY = "VORAB_anleger sha256 "
ORDNER = H.PROJEKT / "strategie-suche/anleger"
DATEIEN = {"gold": ORDNER / "roh/cftc_gold.csv", "us500": ORDNER / "roh/cftc_us500.csv", "us100": ORDNER / "roh/cftc_us100.csv",
           "yen": ORDNER / "roh/cftc_yen.csv", "trades": H.PROJEKT / "bot-rat/2026-12-25-alles-zusammen/daten/alle_bausteine_uhr.csv.gz",
           "liste": H.DATEIEN["liste"], "konto": H.DATEIEN["konto"]}
BERICHT = {"GOLD": "gold", "USDJPY": "yen", "US500": "us500", "US100": "us100", "DE40": "us500", "J225": "us500", "UK100": "us500"}
INDEX = ("US100", "US500", "DE40", "J225", "UK100")
LERNEN, START, HALB, JAHR26, ENDE = H.LERNEN, H.START, H.HALB, H.JAHR26, H.ENDE
MEHR, WENIGER = 1.5, 0.5                # die Stufen des Wochenplans
SCHWELLE, TAGE = -1.5, 5                # Verkaufstag ab 1,5 üblichen Tagesbewegungen im Minus, gilt 5 Handelstage
TAG = pd.Timedelta("1D")


# ---------------------------------------------------------------- Zeichen, alle vor dem Einstieg bekannt

def tagesschluss(kerzen: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Schlusskurse der Handelstage (Ende 17 Uhr New York)."""
    aus = {}
    for name, k in kerzen.items():
        g = k.groupby(H.handelstag(k.index)).close
        t = pd.DataFrame({"c": g.last(), "n": g.size()})
        aus[name] = t.c[(t.index.dayofweek < 5) & (t.n >= 60)]
    return pd.concat(aus, axis=1, sort=True)


def verkaufstage(c: pd.DataFrame) -> pd.DataFrame:
    """Je Handelstag, ob in den 5 Handelstagen davor ein Verkaufstag an der US-Börse war, und ob Gold am letzten davon stieg."""
    r = np.log(c[["US500", "GOLD"]].dropna()).diff()
    z = r.US500 / r.US500.rolling(60, min_periods=40).std().shift()
    art = pd.Series(np.where(z > SCHWELLE, 0, np.where(r.GOLD >= 0, 1, -1)), r.index).astype(float)      # 1 Flucht ins Gold, -1 alles raus
    art[z.isna()] = np.nan
    return art.where(art != 0).ffill(limit=TAGE - 1).fillna(0)                                          # der jüngste Verkaufstag zählt


def bericht_lesen(pfad, gold: bool) -> pd.DataFrame:
    """Netto-Wette der Masse und Zahl aller offenen Wetten je Dienstag. Gold: Managed Money, Yen: schnelle Fonds, Aktien: Fondsmanager."""
    x = pd.read_csv(pfad, low_memory=False)
    x.index = pd.to_datetime(x.report_date_as_yyyy_mm_dd.str[:10])
    x = x.sort_index()
    x = x[~x.index.duplicated(keep="last")]
    name = "m_money_positions" if gold else ("lev_money_positions" if "yen" in str(pfad) else "asset_mgr_positions")
    lang, kurz = (x[name + e].astype(float) for e in (("_long_all", "_short_all") if gold else ("_long", "_short")))
    offen = x.open_interest_all.astype(float)
    zeichen = -1.0 if "yen" in str(pfad) else 1.0                       # Yen-Wetten gedreht, damit plus Dollar gegen Yen heißt
    return pd.DataFrame({"netto": zeichen * (lang - kurz), "anteil": zeichen * (lang - kurz) / offen, "offen": offen})


def bekannt_am_montag(tage: pd.DatetimeIndex) -> np.ndarray:
    """Der Bericht vom Dienstag erscheint am Freitag. Liegt von Mittwoch bis Freitag ein US-Feiertag, gilt er als verspätet.
    Berichte aus den Haushaltsstillständen (24.12.2018 bis 20.02.2019, 30.09. bis 30.12.2025) gelten als unbekannt."""
    frei = USFederalHolidayCalendar().holidays(tage.min(), tage.max() + 7 * TAG)
    spaet = np.array([any((d + i * TAG) in frei for i in (1, 2, 3)) for d in tage])
    still = ((tage >= "2018-12-24") & (tage <= "2019-02-20")) | ((tage >= "2025-09-30") & (tage <= "2025-12-30"))
    return ~(spaet | still)


def wochen_zeichen(b: pd.DataFrame, schluss: pd.Series) -> pd.DataFrame:
    """Je Montag das Zeichen aus dem jüngsten bekannten Bericht, höchstens 10 Tage alt."""
    k = schluss.dropna()
    preis = np.log(k.reindex(b.index, method="ffill")).diff()
    rang = b.anteil.rolling(156, min_periods=100).rank(pct=True).shift()          # Stand der Masse im Bericht davor
    z = pd.DataFrame({"aussteiger": (preis < 0) & (b.offen.diff() < 0), "eindecker": (preis > 0) & (b.offen.diff() < 0),
                      "klemme": (rang <= 0.2) & (b.netto.diff() > 0) & (preis > 0)}, b.index)
    z = z[bekannt_am_montag(b.index) & preis.notna().to_numpy()]
    montage = pd.date_range("2014-12-29", "2027-12-27", freq="W-MON")
    j = z.index.searchsorted(montage - 5 * TAG, "right") - 1
    gut = (j >= 0) & (z.index.to_numpy()[np.maximum(j, 0)] >= (montage - 10 * TAG).to_numpy())
    aus = z.iloc[np.maximum(j, 0)].set_axis(montage)
    aus.loc[~gut] = False
    return aus


def montag(ein) -> pd.DatetimeIndex:
    """Montag der Handelswoche, der Sonntagabend gehört schon dazu."""
    h = pd.DatetimeIndex(H.handelstag(ein))
    return h - pd.to_timedelta(h.dayofweek, "D")


def zeichen(c: pd.DataFrame, berichte: dict[str, pd.DataFrame]) -> tuple:
    """Alle Zeichen fertig gerechnet: Art des letzten Verkaufstags je Handelstag und je Markt die Zeichen jeder Woche."""
    w = {m: wochen_zeichen(berichte[q], c[m if m in ("GOLD", "USDJPY", "US100") else "US500"]) for m, q in BERICHT.items()}
    return verkaufstage(c), w


def faktoren(t: pd.DataFrame, fertig: tuple, schub: int = 0) -> dict[str, np.ndarray]:
    """Einsatz-Faktor je Trade und Regel. schub verschiebt alle Zeichen um ganze Wochen im Kreis (für den Zufallsvergleich)."""
    art, w = fertig
    ht, mo = pd.DatetimeIndex(H.handelstag(t.ein)), montag(t.ein)
    kauf, idx, gold = (t.d > 0).to_numpy(), t.markt.isin(INDEX).to_numpy(), (t.markt == "GOLD").to_numpy()
    if schub:
        woche = np.asarray((mo - mo.min()).days // 7)
        versatz = pd.to_timedelta(((woche + schub) % (woche.max() + 1) - woche) * 7, "D")
        ht, mo = ht + versatz, mo + versatz
    j = art.index.searchsorted(ht) - 1                                  # letzter fertiger Handelstag vor dem Tag des Einstiegs
    a = np.where(j >= 0, art.to_numpy()[np.maximum(j, 0)], 0)
    def hole(spalte):
        aus = np.zeros(len(t), bool)
        for m in t.markt.unique():
            i = np.flatnonzero((t.markt == m).to_numpy())
            aus[i] = w[m][spalte].reindex(mo[i], fill_value=False).to_numpy(bool)
        return aus
    eins = np.ones(len(t))
    aus = {"art_des_verkaufs": np.where(idx & kauf & (a == 1), MEHR, np.where(idx & kauf & (a == -1), WENIGER, eins)),
           "wer_steigt_aus": np.where(kauf & hole("aussteiger"), MEHR, np.where(kauf & hole("eindecker"), WENIGER, eins)),
           "klemme_gold": np.where(gold & ~kauf & hole("klemme"), WENIGER, eins)}
    aus["alle_drei"] = np.clip(aus["art_des_verkaufs"] * aus["wer_steigt_aus"] * aus["klemme_gold"], WENIGER, MEHR)
    return aus


# ---------------------------------------------------------------- Laden und Messen

def lade_zeichen(kerzen=None, pfade=None):
    k = kerzen or {n: kurse.lade(SYM[n], "2013-06-01", "2026-11-01") for n in ("GOLD", "US500", "US100", "USDJPY")}
    p = pfade or DATEIEN
    return tagesschluss(k), {n: bericht_lesen(p[n], n == "gold") for n in ("gold", "us500", "us100", "yen")}


def mehrgewinn(f, anteil, r) -> np.ndarray:
    """Euro je Trade auf 1.000 Euro: verschobener Einsatz minus dasselbe Gesamtrisiko gleichmäßig auf alle Trades."""
    return H.KONTO * (f - (f * anteil).sum() / anteil.sum()) * anteil * r


def p_wochen(t, fertig, a, r) -> dict[str, float]:
    """Alle Zeichen gemeinsam um 3 bis n minus 3 ganze Wochen im Kreis verschoben. Der Wochentag bleibt dabei gleich."""
    n = int((montag(t.ein).max() - montag(t.ein).min()).days // 7) + 1
    echt = {k: mehrgewinn(f, a, r).sum() for k, f in faktoren(t, fertig).items()}
    treffer = dict.fromkeys(echt, 0)
    for s in range(3, n - 2):
        for k, f in faktoren(t, fertig, s).items():
            treffer[k] += mehrgewinn(f, a, r).sum() >= echt[k] - 1e-9
    return {k: (1 + v) / (n - 5 + 1) for k, v in treffer.items()}


def p_je_bot(f, a, r, gruppen, laeufe=H.LAEUFE, saat=20270101) -> float:
    """Die Faktoren jedes Bots bleiben auf ihrem Wochentag und werden im Kreis verschoben."""
    echt, treffer = mehrgewinn(f, a, r).sum(), 0
    for u in np.random.default_rng(saat).random(laeufe):
        s = np.ones(len(f))
        for i in gruppen:
            s[i] = np.roll(f[i], int(u * len(i)))
        treffer += mehrgewinn(s, a, r).sum() >= echt - 1e-9
    return (1 + treffer) / (laeufe + 1)


def konto(K, t, f, i, r) -> dict:
    """4.000 gezogene Jahre auf 1.000 Euro mit den Grenzen des echten Kontos, verschoben gegen gleichmäßig."""
    roh = r - (K.R.ROH - K.R.t.r).to_numpy(float)
    a = t.anteil.to_numpy()
    w = K.WO[i]
    w0, w1 = int(w.min()), int(w.max()) + 1
    off, rel = np.searchsorted(w, np.arange(w0, w1 + 1)), w * K.W
    zug = K.R.ziehung(w1 - w0, 52, N=4000, blk=4, seed=7)
    K.R.vorteil(1.0)
    aus = {}
    for n, x in (("verschoben", f), ("gleich", np.full(len(f), (f * a[i]).sum() / a[i].sum()))):
        o = K.viele(zug, off, K.EIN[i] - rel, K.AUS[i] - rel, a[i] * x, K.MP[i], roh[i], K.RJE[i], K.KL[i], K.SC[i], K.ART["fest"], 52)
        gewinn, rueck = o[:, 0].mean() - H.KONTO, float(np.median(o[:, 1]))
        aus[n] = {"gewinn": gewinn, "rueckgang": rueck, "je_rueckgang": gewinn / max(rueck, 1e-9)}
    return aus


def pruefe(t, m, K, fertig, von, bis, teile) -> dict:
    i = np.flatnonzero(((t.ein >= von) & (t.ein < bis)).to_numpy())
    x = t.iloc[i].reset_index(drop=True)
    a, r, teurer = x.anteil.to_numpy(), m.streng.to_numpy()[i], (m.streng - 0.5 * m.kosten).to_numpy()[i]
    tag = pd.DatetimeIndex(H.handelstag(x.ein)).dayofweek
    gruppen = [g for b in x.bot.unique() for w in range(5) if len(g := np.flatnonzero((x.bot == b).to_numpy() & (tag == w)))]
    monate = (bis - von).days / 30.44 if von >= START else 72
    pw, aus = p_wochen(x, fertig, a, r), {}
    for n, f in faktoren(x, fertig).items():
        e = mehrgewinn(f, a, r)
        q = {"mehr_trades": int((f > 1).sum()), "weniger_trades": int((f < 1).sum()), "r_mehr": r[f > 1].mean() if (f > 1).any() else np.nan,
             "r_weniger": r[f < 1].mean(), "r_normal": r[f == 1].mean(), "gewinn_normal_monat": H.KONTO * (a * r).sum() / monate,
             "mehr_monat": e.sum() / monate, "mehr_monat_freundlich": mehrgewinn(f, a, x.r.to_numpy()).sum() / monate,
             "mehr_monat_kosten_1_5": mehrgewinn(f, a, teurer).sum() / monate,
             "teile": {k: mehrgewinn(f[z], a[z], r[z]).sum() for k, (u, v) in teile.items() if (z := ((x.ein >= u) & (x.ein < v)).to_numpy()).any()},
             "je_markt": {k: e[(x.markt == k).to_numpy()].sum() / monate for k in sorted(x.markt.unique())},
             "p": pw[n], "p_je_bot": p_je_bot(f, a, r, gruppen), "konto": konto(K, t, f, i, m.streng.to_numpy())}
        aus[n] = q
    for n, v in H.holm({n: q["p"] for n, q in aus.items()}).items():
        aus[n]["p_holm"] = v
    for q in aus.values():
        grund = {"trades": q["mehr_trades"] + q["weniger_trades"] >= 100, "mehr": q["mehr_monat"] > 0, "kosten": q["mehr_monat_kosten_1_5"] > 0,
                 "teile": all(v > 0 for v in q["teile"].values()), "konto": q["konto"]["verschoben"]["je_rueckgang"] >= q["konto"]["gleich"]["je_rueckgang"]}
        q["huerden"] = grund | {"holm": q["p_holm"] <= 0.05, "je_bot": q["p_je_bot"] <= 0.05}
        q["bestanden"] = all(q["huerden"].values())
        q["reicht_fuers_papier"] = all(grund.values()) and q["p"] <= 0.10 and q["p_je_bot"] <= 0.10
    return aus


def tafel(aus: dict) -> str:
    z = pd.DataFrame({n: {k: v for k, v in q.items() if not isinstance(v, dict)} | q["teile"] | {"Markt " + k: v for k, v in q["je_markt"].items()}
                      | {f"{s} je Rückgang": q["konto"][s]["je_rueckgang"] for s in q["konto"]} for n, q in aus.items()})
    return z.to_string(float_format=lambda v: f"{v:.3f}")


# ---------------------------------------------------------------- Befehle

def summe(pfad) -> str:
    return hashlib.sha256(pathlib.Path(pfad).read_bytes()).hexdigest()


def probe() -> int:
    """Ersetzt alles nach einem Stichtag durch erfundene Kurse und Berichte. Die Faktoren davor dürfen sich nicht ändern."""
    K = H.modul("mitwachsen", DATEIEN["konto"])
    t = K.t.copy()
    namen = ("GOLD", "US500", "US100", "USDJPY")
    k = {n: kurse.lade(SYM[n], "2013-06-01", "2026-11-01") for n in namen}
    c, b = lade_zeichen(k)
    alt, rng, fehler = faktoren(t, zeichen(c, b)), np.random.default_rng(3), 0
    for stich in pd.to_datetime(["2016-05-11 13:20", "2018-02-06 15:35", "2022-09-16 12:40", "2023-03-13 00:05"]):
        kk = {}
        for n, x in k.items():
            x, nach = x.copy(), x.index > stich
            x.loc[nach, ["open", "high", "low", "close"]] *= np.exp(np.cumsum(rng.normal(0, .003, nach.sum())))[:, None]
            kk[n] = x
        bb = {n: x.copy() for n, x in b.items()}
        for x in bb.values():                                           # ein Bericht ist erst am Freitag 20:30 UTC bekannt
            nach = (x.index + 3 * TAG + pd.Timedelta("20h30min")) > stich
            x.loc[nach] = x.loc[nach].to_numpy() * rng.uniform(.3, 2.5, (nach.sum(), 3))
        neu = faktoren(t, zeichen(tagesschluss(kk), bb))
        vor = (t.ein <= stich).to_numpy()
        for n in alt:
            anders, spaeter = int((alt[n][vor] != neu[n][vor]).sum()), int((alt[n][~vor] != neu[n][~vor]).sum())
            print(f"{stich} {n}: davor verändert {anders} von {vor.sum()}, danach {spaeter} von {(~vor).sum()}")
            fehler += anders
    return 1 if fehler else 0


def main(argv: list[str]) -> int:
    if argv == ["--festlegen"]:
        journal_add(KEY + summe(REGEL))
        print(KEY + summe(REGEL))
        return 0
    if argv == ["probe"]:
        return probe()
    if argv == ["lernen"]:
        t, m, K = H.lade()
        nur = (t.ein < START).to_numpy()
        t.loc[~nur, "r"] = np.nan                                       # kein Blick nach 2023
        m.loc[~nur, "streng"] = np.nan
        print(tafel(pruefe(t, m, K, zeichen(*lade_zeichen()), *LERNEN, {"15-18": (LERNEN[0], pd.Timestamp("2019-01-01")), "22-23": (pd.Timestamp("2022-01-01"), START)})))
        return 0
    if argv == ["urteil"]:
        if last_value(journal_lines(), KEY) != summe(REGEL):
            raise SystemExit("Die Regeldatei ist nicht versiegelt oder wurde danach geändert.")
        for n, soll in yaml.safe_load(REGEL.read_text())["anleger"]["pruefsummen"].items():
            if summe(HIER / "anleger.py" if n == "programm" else DATEIEN[n]) != soll:
                raise SystemExit(f"{n} passt nicht zur Prüfsumme in der Regeldatei.")
        t, m, K = H.lade()
        fertig = zeichen(*lade_zeichen())
        aus = pruefe(t, m, K, fertig, START, ENDE, {"01/2024 bis 05/2025": (START, HALB), "06/2025 bis 10/2026": (HALB, ENDE), "2026": (JAHR26, ENDE)})
        (HIER / "ergebnis_anleger.json").write_text(json.dumps(H.runden(aus), ensure_ascii=False, indent=1) + "\n")
        pd.concat([t, m[["streng", "kosten"]], pd.DataFrame(faktoren(t, fertig), index=t.index)], axis=1).to_pickle(ORDNER / "trades_mit_zeichen.pkl")
        print(tafel(aus))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
