"""Woran erkennt man vor dem Kauf einen Trade oder eine Phase, die viel mehr Einsatz verdient? (VORAB_hoher_einsatz.yaml)

Kirons Auftrag vom 25.12.2026, 18:58 UTC: "ein bestimmtes Muster in verschiedenen Strategien und Trades zu sehen, um einen
bestimmten Trade oder eine bestimmte Trade-Phase mit besonders hohem Einsatz in Prozenten zu machen". Fünf Muster, gefunden
an 2015 bis 2018 und 2022 bis 2023. Gemessen wird immer gegen dasselbe Mehr-Risiko, gleichmäßig auf alle Trades verteilt.
Kein Bot, keine Order.

    python3 -m suche.hoher_einsatz --festlegen     # Prüfsumme der Regeldatei ins Protokoll
    python3 -m suche.hoher_einsatz lernen          # die Lernjahre
    python3 -m suche.hoher_einsatz probe           # sieht ein Merkmal in die Zukunft?
    python3 -m suche.hoher_einsatz urteil          # 01/2024 bis 10/2026, nur einmal und erst nach dem Siegel
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft, kurse
from suche.runde1 import journal_add, journal_lines, last_value
from suche.umdrehen_wahl import SATZ, SYM, Markt

HIER = pathlib.Path(__file__).parent
REGEL = HIER / "VORAB_hoher_einsatz.yaml"
KEY = "VORAB_hoher_einsatz sha256 "
PROJEKT = pathlib.Path("/mnt/project-files")
ZIEL = PROJEKT / "strategie-suche/hoher-einsatz-2026-12-25"
DATEIEN = {
    "trades": PROJEKT / "bot-rat/2026-12-25-alles-zusammen/daten/alle_bausteine.csv.gz",
    "liste": PROJEKT / "bot-rat/2026-12-25-alles-zusammen/rechnen.py",
    "konto": PROJEKT / "bot-rat/2026-12-25-mitwachsen/rechnen.py",
    "bibliothek": PROJEKT / "buendel-schwarm/daten/bibliothek.pkl",
    "vix": PROJEKT / "strategie-suche/daten/fred/VIXCLS.csv",
}
GOLD_BOTS = ("gold-cb", "gold-grossbox", "gold-zonen", "gold-ausbruch4h")
LERNEN = (pd.Timestamp("2015-01-01"), pd.Timestamp("2024-01-01"))
START, HALB, JAHR26, ENDE = (pd.Timestamp(x) for x in ("2024-01-01", "2025-06-01", "2026-01-01", "2026-10-31"))
FAKTOR, DECKEL = 3.0, 0.03      # dreifacher Einsatz, höchstens 3 Prozent des Kontos in einem Trade
KONTO, LAEUFE, SAAT = 1000.0, 5000, 20261225
TAG, STD = np.timedelta64(24, "h"), np.timedelta64(1, "h")


# ---------------------------------------------------------------- Merkmale, alles vor dem Einstieg bekannt

def handelstag(zeiten) -> np.ndarray:
    """Der Handelstag endet um 17 Uhr in New York."""
    ny = pd.DatetimeIndex(zeiten).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    return ny.normalize().to_numpy("datetime64[ns]")


def markt_merkmale(k: pd.DataFrame, ein, d, kurs, stop) -> pd.DataFrame:
    """wach: übliche Tagesspanne der letzten 5 fertigen Handelstage durch die der letzten 50. weg24: Weg der letzten 24 Stunden
    in Richtung des Trades, stop: Stop-Abstand, beide gemessen an der üblichen Tagesspanne (14 Tage)."""
    tag = pd.Series(handelstag(k.index), k.index)
    g = k.groupby(tag.to_numpy())
    t = pd.DataFrame({"h": g.high.max(), "l": g.low.min(), "c": g.close.last(), "n": g.size()})
    t = t[(t.index.dayofweek < 5) & (t.n >= 60)]
    v = t.c.shift()
    spanne = pd.concat([t.h - t.l, (t.h - v).abs(), (t.l - v).abs()], axis=1).max(axis=1)
    atr, wach = spanne.rolling(14).mean().to_numpy(), (spanne.rolling(5).mean() / spanne.rolling(50).mean()).to_numpy()
    j = t.index.searchsorted(handelstag(ein)) - 1                       # letzter fertiger Handelstag vor dem Tag des Einstiegs
    ok, j = j >= 260, np.maximum(j, 0)
    T = k.index.to_numpy("datetime64[ns]")
    vor24 = k.open.to_numpy()[np.maximum(np.searchsorted(T, ein - TAG), 0)]
    return pd.DataFrame({"wach": np.where(ok, wach[j], np.nan), "weg24": np.where(ok, d * (kurs - vor24) / atr[j], np.nan),
                         "stop": np.where(ok, stop / atr[j], np.nan)})


def vix_sprung(v: pd.Series, ein) -> np.ndarray:
    """Änderung des VIX am letzten Tag vor dem Handelstag des Einstiegs (Schluss 16:15 Uhr New York)."""
    j = v.index.searchsorted(handelstag(ein)) - 1
    return np.where(j >= 1, (v / v.shift() - 1).to_numpy()[np.maximum(j, 0)], np.nan)


def stimmen(ein, d, b_ein, b_d, b_familie) -> np.ndarray:
    """Wie viele verschiedene Ideen der Bibliothek in den 24 Stunden vor dem Einstieg im selben Markt in dieselbe Richtung
    eingestiegen sind, minus die in die Gegenrichtung. b_ein ist sortiert."""
    a, z = np.searchsorted(b_ein, ein - TAG), np.searchsorted(b_ein, ein)
    return np.array([len(set(b_familie[i:k][b_d[i:k] == r])) - len(set(b_familie[i:k][b_d[i:k] != r])) for i, k, r in zip(a, z, d)], float)


def muster(m: pd.DataFrame) -> dict[str, np.ndarray]:
    """Die fünf Muster aus der Regeldatei. Fehlt ein Merkmal, bleibt der Einsatz normal."""
    punkte = (m.wach >= 1.1).astype(int) + (m.weg24 <= 0.1) + (m.stop < 0.25) + (m.stimmen >= 2) + (m.vix <= -0.05)
    return {"erwacht": (m.wach >= 1.5).to_numpy(),
            "frisch_aus_der_ruhe": ((m.wach >= 1.0) & (m.weg24 <= 0.1) & (m.stop < 0.25)).to_numpy(),
            "angst_laesst_nach": (m.vix <= -0.05).to_numpy(),
            "strategien_einig": (m.stimmen >= 2).to_numpy(),
            "drei_von_fuenf": (punkte >= 3).to_numpy()}


# ---------------------------------------------------------------- Laden

def modul(name: str, pfad: pathlib.Path):
    alt, sys.argv = sys.argv, ["x"]
    try:
        s = importlib.util.spec_from_file_location(name, pfad)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
    finally:
        sys.argv = alt
    return m


def lade(kerzen=None):
    """Trades mit Merkmalen und dazu das Konto-Programm. anteil ist der normale Einsatz als Anteil des Kontos, Gold halb."""
    K = modul("mitwachsen", DATEIEN["konto"])
    t = K.t.copy()                                                     # Reihenfolge des Konto-Programms bleibt
    t["ein"], t["aus"] = t.ein.astype("datetime64[ns]"), t.aus.astype("datetime64[ns]")
    B = pd.read_pickle(DATEIEN["bibliothek"])
    B = B[B.familie != "nachher"].sort_values("ein", kind="stable")
    v = pd.read_csv(DATEIEN["vix"])
    v = pd.Series(pd.to_numeric(v.iloc[:, 1], errors="coerce").to_numpy(), pd.to_datetime(v.iloc[:, 0])).dropna()
    m = pd.DataFrame(index=t.index, columns=["wach", "weg24", "stop", "vix", "stimmen", "streng", "kosten"], dtype=float)
    kk = t.bot.map(K.R.KK).to_numpy(float)
    enge = (t.sd / t.e).to_numpy()
    kk = kk * (pd.Series(enge, t.index).groupby(t.bot).transform("median") / enge).to_numpy()      # enger Stop, höhere Kosten in R
    for name, x in t.groupby("markt"):
        k = kurse.lade(SYM[name], "2013-06-01", "2026-11-01") if kerzen is None else kerzen[name]
        ein, d, kurs, sd = x.ein.to_numpy("datetime64[ns]"), x.d.to_numpy(float), x.e.to_numpy(float), x.sd.to_numpy(float)
        q = markt_merkmale(k, ein, d, kurs, sd).set_index(x.index)
        b = B[B.markt == SYM[name]]
        q["stimmen"] = stimmen(ein, d, b.ein.to_numpy("datetime64[ns]"), b.d.to_numpy(), b.familie.to_numpy())
        i = np.maximum(np.searchsorted(k.index.to_numpy("datetime64[ns]"), ein, "right") - 1, 0)   # Einstiegskerze
        spanne = kurs * 0.5 / 4000 if name == "GOLD" else np.full(len(x), Markt.spanne(_Name(name), 0.0))
        hoch = k.high.to_numpy()[i] + np.where(d < 0, spanne, 0.0)
        q["streng"] = beweiskraft.streng_gelesen(x.r, hoch, k.low.to_numpy()[i], kurs - d * sd, d)
        naechte = (handelstag(x.aus) - handelstag(x.ein)) / np.timedelta64(1, "D")
        kauf, verkauf = SATZ.get(name, (6.5, 2.0))
        q["kosten"] = spanne / sd + kurs / sd * np.where(d > 0, kauf, verkauf) / 100 * naechte / 365 + kk[x.index]
        m.loc[x.index, ["wach", "weg24", "stop", "stimmen", "streng", "kosten"]] = q[["wach", "weg24", "stop", "stimmen", "streng", "kosten"]]
    m["vix"] = vix_sprung(v, t.ein)
    t["anteil"] = t.risk / KONTO * np.where(t.bot.isin(GOLD_BOTS), 0.5, 1.0)
    return t, m, K


class _Name:                    # Markt.spanne braucht nur den Namen
    def __init__(self, name): self.name = name


# ---------------------------------------------------------------- Messen

def faktor(wahl, anteil) -> np.ndarray:
    return np.where(wahl, np.maximum(1.0, np.minimum(FAKTOR, DECKEL / np.asarray(anteil, float))), 1.0)


def mehrgewinn(wahl, anteil, r) -> np.ndarray:
    """Euro je Trade auf 1.000 Euro: gezielt erhöhter Einsatz minus dasselbe Gesamtrisiko gleichmäßig auf alle Trades."""
    f = faktor(wahl, anteil)
    return KONTO * (f - (f * anteil).sum() / anteil.sum()) * anteil * r


def pf(r) -> float:
    r = np.asarray(r, float)
    return float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9))


def p_verschoben(wahl, anteil, r, gruppen, laeufe=LAEUFE, saat=SAAT) -> float:
    """Einseitig: Anteil der Läufe, in denen dieselben Fähnchen, je Gruppe im Kreis um denselben Anteil der Zeit verschoben,
    mindestens so viel Mehrgewinn bringen. Jeder Bot behält die Zahl seiner Fähnchen und ihre Klumpen."""
    echt, treffer = mehrgewinn(wahl, anteil, r).sum(), 0
    for u in np.random.default_rng(saat).random(laeufe):
        s = np.zeros(len(wahl), bool)
        for i in gruppen:
            s[i] = np.roll(wahl[i], int(u * len(i)))
        treffer += mehrgewinn(s, anteil, r).sum() >= echt - 1e-9
    return (1 + treffer) / (laeufe + 1)


def holm(p: dict[str, float]) -> dict[str, float]:
    aus, hoch = {}, 0.0
    for i, (n, x) in enumerate(sorted(p.items(), key=lambda z: z[1])):
        hoch = max(hoch, min(1.0, x * (len(p) - i)))
        aus[n] = hoch
    return aus


def konto_vergleich(K, t, wahl, i, vorteil=1.0, r=None, art="fest", wochen=52) -> dict:
    """4.000 gezogene Jahre aus Vier-Wochen-Stücken mit den Grenzen des echten Kontos, gezielt und gleichmäßig."""
    K.R.vorteil(vorteil)
    r = (t.r if r is None else r).to_numpy(float) - (K.R.ROH - K.R.t.r).to_numpy(float)
    f = faktor(wahl, t.anteil.to_numpy())
    a = t.anteil.to_numpy()
    gleich = np.full(len(t), (f * a)[i].sum() / a[i].sum())
    w = K.WO[i]
    w0, w1 = int(w.min()), int(w.max()) + 1
    off, rel = np.searchsorted(w, np.arange(w0, w1 + 1)), w * K.W
    zug = K.R.ziehung(w1 - w0, wochen, N=4000, blk=4, seed=7)
    aus = {}
    for n, x in (("normal", np.ones(len(t))), ("gezielt", f), ("gleich", gleich)):
        o = K.viele(zug, off, K.EIN[i] - rel, K.AUS[i] - rel, (a * x)[i], K.MP[i], r[i], K.RJE[i], K.KL[i], K.SC[i], K.ART[art], wochen)
        e = o[:, 0]
        aus[n] = {"schlecht": np.quantile(e, .1), "mitte": np.median(e), "gut": np.quantile(e, .9), "gewinn": e.mean() - KONTO, "rueckgang": np.median(o[:, 1]),
                  "rueckgang_pct": 100 * np.median(o[:, 2]), "minus_pct": 100 * (e < KONTO).mean(), "bremse_pct": 100 * o[:, 4].mean(), "trades": o[:, 7].mean()}
        aus[n]["je_rueckgang"] = aus[n]["gewinn"] / max(aus[n]["rueckgang"], 1e-9)
    K.R.vorteil(1.0)
    return aus


def ablauf(K, t, x, i, r, art="prozent") -> dict:
    """Der echte Ablauf aus 1.000 Euro."""
    o, _ = K.konto(K.EIN[i], K.AUS[i], (t.anteil.to_numpy() * x)[i], K.MP[i], r[i], K.RJE[i], K.KL[i], K.SC[i], K.ART[art], K.minuten(t.ein.iloc[i[-1]]) + 1e5, None, None)
    return dict(zip(K.NAMEN, (float(z) for z in o)))


def pruefe(t, m, K, von, bis, teile: dict) -> dict:
    """Alle Zahlen eines Fensters. teile nennt je Teilzeit Anfang und Ende."""
    fenster = ((t.ein >= von) & (t.ein < bis)).to_numpy()
    i = np.flatnonzero(fenster)
    a, streng, teurer = t.anteil.to_numpy()[i], m.streng.to_numpy()[i], (m.streng - 0.5 * m.kosten).to_numpy()[i]
    ein, bot, tag = t.ein.iloc[i], t.bot.to_numpy()[i], t.ein.dt.dayofweek.to_numpy()[i]
    je_bot = [np.flatnonzero(bot == b) for b in np.unique(bot)]
    je_tag = [np.flatnonzero((bot == b) & (tag == w)) for b in np.unique(bot) for w in range(7)]
    je_tag = [g for g in je_tag if len(g)]
    aus = {}
    for n, w in muster(m).items():
        wahl = w[i]
        e = mehrgewinn(wahl, a, streng)
        monate = (bis - von).days / 30.44 if von >= START else 72
        bb = pd.DataFrame({"b": bot[wahl], "r": streng[wahl]}).groupby("b").r.agg(["size", "mean"])
        alle = pd.DataFrame({"b": bot, "r": streng}).groupby("b").r.mean()
        q = {"trades": int(wahl.sum()), "anteil_pct": round(100 * wahl.mean(), 1), "r_streng": streng[wahl].mean(), "r_freundlich": t.r.to_numpy()[i][wahl].mean(), "r_uebrige": streng[~wahl].mean(),
             "pf": pf(streng[wahl]), "pf_freundlich": pf(t.r.to_numpy()[i][wahl]), "pf_kosten_1_5": pf(teurer[wahl]), "faktor_gleichmaessig": (faktor(wahl, a) * a).sum() / a.sum(),
             "gewinn_normal_monat": KONTO * (a * streng).sum() / monate, "mehr_monat": e.sum() / monate, "mehr_monat_freundlich": mehrgewinn(wahl, a, t.r.to_numpy()[i]).sum() / monate,
             "mehr_monat_kosten_1_5": mehrgewinn(wahl, a, teurer).sum() / monate,
             "teile": {k: mehrgewinn(wahl[z], a[z], streng[z]).sum() for k, (x, y) in teile.items() if (z := ((ein >= x) & (ein < y)).to_numpy()).any()},
             "p": p_verschoben(wahl, a, streng, je_bot), "p_wochentag": p_verschoben(wahl, a, streng, je_tag),
             "bots_besser": f"{int((bb['mean'] > alle[bb.index])[bb['size'] >= 15].sum())} von {int((bb['size'] >= 15).sum())}",
             "kosten_zahl": beweiskraft.kosten_zahl(float(m.kosten.to_numpy()[i][wahl].mean()), wahl.sum() / monate * 12, streuung=float(streng[wahl].std()))}
        kv = konto_vergleich(K, t, w, i, r=m.streng)
        q["konto_fest"] = kv
        aus[n] = q
    for n, x in holm({n: q["p"] for n, q in aus.items()}).items():
        aus[n]["p_holm"] = x
    return aus


def urteile(aus: dict) -> dict:
    for q in aus.values():
        kv, tl = q["konto_fest"], q["teile"]
        grund = {"trades": q["trades"] >= 100, "pf": q["pf"] >= 1.2, "pf_kosten": q["pf_kosten_1_5"] >= 1.0, "mehr": q["mehr_monat"] > 0, "mehr_kosten": q["mehr_monat_kosten_1_5"] > 0,
                 "teile": all(x > 0 for x in tl.values()), "konto": kv["gezielt"]["je_rueckgang"] >= kv["gleich"]["je_rueckgang"]}
        q["huerden"] = grund | {"holm": q["p_holm"] <= 0.05, "wochentag": q["p_wochentag"] <= 0.05}
        q["bestanden"] = all(q["huerden"].values())
        q["reicht_zum_ueben"] = all(v for k, v in grund.items() if k != "trades") and q["trades"] >= 60 and q["p"] <= 0.10 and q["p_wochentag"] <= 0.10
    return aus


def runden(x):
    if isinstance(x, dict):
        return {k: runden(v) for k, v in x.items()}
    return bool(x) if isinstance(x, (bool, np.bool_)) else round(float(x), 4) if isinstance(x, (float, np.floating)) else x


def tafel(aus: dict) -> str:
    kopf = ["trades", "anteil_pct", "r_streng", "r_freundlich", "r_uebrige", "pf", "pf_kosten_1_5", "faktor_gleichmaessig", "gewinn_normal_monat", "mehr_monat", "mehr_monat_freundlich", "mehr_monat_kosten_1_5", "p", "p_holm", "p_wochentag", "bots_besser", "kosten_zahl"]
    z = pd.DataFrame({n: {k: q[k] for k in kopf} | {k: v for k, v in q["teile"].items()} | {f"{s} {g}": q["konto_fest"][s][g] for s in ("gezielt", "gleich") for g in ("gewinn", "rueckgang", "je_rueckgang")} | {k: q.get(k) for k in ("bestanden", "reicht_zum_ueben")} for n, q in aus.items()})
    return z.to_string(float_format=lambda v: f"{v:.3f}")


# ---------------------------------------------------------------- Befehle

def summe(pfad) -> str:
    return hashlib.sha256(pathlib.Path(pfad).read_bytes()).hexdigest()


def probe() -> int:
    """Ersetzt alles nach einem Stichtag durch erfundene Kurse, Ideen und VIX-Werte. Die Merkmale davor dürfen sich nicht ändern."""
    global DATEIEN
    t, m, _ = lade()
    rng, fehler = np.random.default_rng(3), 0
    for stich in pd.to_datetime(["2016-05-11 13:20", "2018-02-06 15:35", "2022-09-13 12:40", "2023-03-10 14:05"]):
        kerzen = {}
        for name, s in SYM.items():
            k = kurse.lade(s, "2013-06-01", "2026-11-01")
            nach = k.index > stich
            k = k.copy()
            k.loc[nach, ["open", "high", "low", "close"]] = k.loc[nach, ["open", "high", "low", "close"]].to_numpy() * np.exp(np.cumsum(rng.normal(0, .003, nach.sum())))[:, None]
            kerzen[name] = k
        B = pd.read_pickle(DATEIEN["bibliothek"])
        nach = (B.ein > stich).to_numpy()
        B.loc[nach, "d"] = -B.loc[nach, "d"]
        v = pd.read_csv(DATEIEN["vix"])
        spaet = pd.to_datetime(v.iloc[:, 0]) >= stich.normalize()
        v.iloc[:, 1] = pd.to_numeric(v.iloc[:, 1], errors="coerce")
        v.loc[spaet, v.columns[1]] = rng.uniform(10, 80, int(spaet.sum()))
        alt = DATEIEN
        ordner = pathlib.Path("/tmp/hoher_einsatz_probe")
        ordner.mkdir(exist_ok=True)
        B.to_pickle(ordner / "b.pkl")
        v.to_csv(ordner / "v.csv", index=False)
        DATEIEN = alt | {"bibliothek": ordner / "b.pkl", "vix": ordner / "v.csv"}
        _, neu, _ = lade(kerzen)
        DATEIEN = alt
        vor = (t.ein <= stich).to_numpy()
        sp = ["wach", "weg24", "stop", "vix", "stimmen"]
        x, y = m.loc[vor, sp].to_numpy(), neu.loc[vor, sp].to_numpy()
        anders = int((~np.isclose(x, y, equal_nan=True)).any(axis=1).sum())
        spaeter = int((~np.isclose(m.loc[~vor, sp].to_numpy(), neu.loc[~vor, sp].to_numpy(), equal_nan=True)).any(axis=1).sum())
        print(f"{stich}  Trades davor {vor.sum()}, davon verändert {anders}. Danach verändert {spaeter} von {(~vor).sum()}.")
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
        t, m, K = lade()
        nur = (t.ein < START).to_numpy()
        t.loc[~nur, "r"] = np.nan                                       # kein Blick nach 2023
        m.loc[~nur, "streng"] = np.nan
        aus = pruefe(t, m, K, *LERNEN, {"15-18": (LERNEN[0], pd.Timestamp("2019-01-01")), "22-23": (pd.Timestamp("2022-01-01"), START)})
        print(tafel(urteile(aus)))
        return 0
    if argv == ["urteil"]:
        if last_value(journal_lines(), KEY) != summe(REGEL):
            raise SystemExit("Die Regeldatei ist nicht versiegelt oder wurde danach geändert.")
        regel = yaml.safe_load(REGEL.read_text())["hoher_einsatz"]
        for n, soll in regel["pruefsummen"].items():
            if summe(HIER / "hoher_einsatz.py" if n == "programm" else DATEIEN[n]) != soll:
                raise SystemExit(f"{n} passt nicht zur Prüfsumme in der Regeldatei.")
        t, m, K = lade()
        aus = urteile(pruefe(t, m, K, START, ENDE, {"01/2024 bis 05/2025": (START, HALB), "06/2025 bis 10/2026": (HALB, ENDE), "2026": (JAHR26, ENDE)}))
        ZIEL.mkdir(exist_ok=True)
        (HIER / "ergebnis_hoher_einsatz.json").write_text(json.dumps(runden(aus), ensure_ascii=False, indent=1) + "\n")
        pd.concat([t, m.drop(columns="stop").assign(stop_atr=m.stop), pd.DataFrame(muster(m), index=t.index)], axis=1).to_pickle(ZIEL / "trades_mit_mustern.pkl")
        print(tafel(aus))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
