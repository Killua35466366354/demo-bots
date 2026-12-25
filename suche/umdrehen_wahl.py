"""Nach einem Verlust nur im passenden Moment umdrehen, oder nachlegen, wenn ein Trade aus dem Minus zurückkommt (VORAB_umdrehen_wahl.yaml).

Kirons Auftrag vom 25.12.2026, 17:28 UTC: "nicht immer direkt umdrehst, sondern eventuell abschätzt, wann du immer umdrehen solltest".
Drei Regeln, gefunden an 2015 bis 2018 und 2022 bis 2023. Kein Bot, keine Order.

    python3 -m suche.umdrehen_wahl lernen     # die Lernjahre
    python3 -m suche.umdrehen_wahl probe      # sieht eine Entscheidung in die Zukunft?
    python3 -m suche.umdrehen_wahl urteil     # 01/2024 bis 10/2026, nur einmal und erst nach dem Siegel
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

from suche import beweiskraft, kurse

PROJEKT = pathlib.Path("/mnt/project-files")
LISTE = PROJEKT / "verbesserung/minus-2026-12-25/trades_14_bots.csv.gz"
TERMINE = PROJEKT / "strategie-suche/nachrichten"
ZIEL = PROJEKT / "verbesserung/umdrehen-2026-12-25"
SYM = {"GOLD": "XAUUSD", "DE40": "GRXEUR", "UK100": "UKXGBP", "J225": "JPXJPY", "US500": "SPXUSD", "US100": "NSXUSD", "USDJPY": "USDJPY"}
SPANNE = {"DE40": 1.5, "UK100": 1.0, "J225": 7.0, "US500": 0.6, "US100": 1.8, "USDJPY": 0.01}       # Gold: 0,5 Dollar je 4.000 Dollar
SATZ = {"GOLD": (6.5, 2.0), "USDJPY": (2.0, 2.0)}                                                   # Gebühr über Nacht in Prozent im Jahr, Kauf und Verkauf
LERNJAHRE = (2015, 2016, 2017, 2018, 2022, 2023)
START, ENDE, HALB = pd.Timestamp("2024-01-01"), pd.Timestamp("2026-10-31"), pd.Timestamp("2025-06-01")
WARTEN = 2                      # so viele 5-Minuten-Kerzen nach der Kerze des Stops, also rund 10 Minuten
TAGE5, ZIEHEN = 1380, 2.0       # höchstens 1.380 Kerzen (fünf Handelstage), Stop folgt zwei Stop-Abstände hinter dem besten Kurs
TREND = 0.5                     # so viele übliche Tagesspannen muss der Kurs auf der neuen Seite des 20-Tage-Schnitts liegen
TIEF, ZURUECK = -0.5, 0.25      # Nachlegen: war so weit im Minus, schließt wieder so weit im Plus
STRAFE, BESTE = 3000.0, 0.70    # gelernte Schätzung: Bremse der Rechnung, nur die besten 30 von 100
LAEUFE, SAAT = 2000, 20261225
MERKMALE = ("trend20", "trend50", "trend200", "tage5", "tage20", "gestern", "m15", "h1", "h4", "h12", "kerze", "kerze_gr", "ausbruch20", "ausbruch_vortag", "spanne_heute",
            "lage_heute", "unruhe", "sd_atr", "kosten", "dauer", "best_r", "stunde", "seit_termin", "bis_termin", "stops_gleich", "stops_gegen", "offen_mit", "offen_gegen",
            "wochentag", "ist_gold", "ist_yen")
NIE = np.datetime64("NaT", "ns")
STD = np.timedelta64(1, "h")


class Markt:
    """5-Minuten-Kerzen (Bid) und die fertigen Handelstage davor. Ein Handelstag endet um 17 Uhr in New York."""

    def __init__(self, name: str, k: pd.DataFrame):
        self.name, self.T = name, k.index.to_numpy("datetime64[ns]")
        self.o, self.h, self.l, self.c = (k[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        ny = k.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
        self.tag = ny.normalize().to_numpy("datetime64[D]").astype(np.int64)
        d = pd.DataFrame({"h": self.h, "l": self.l, "c": self.c, "t": self.tag}).groupby("t").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
        d = d[d.n >= 30]
        v = d.c.shift()
        spanne = np.maximum(d.h - d.l, np.maximum((d.h - v).abs(), (d.l - v).abs()))
        d["atr"], d["atr5"] = spanne.rolling(20, min_periods=10).mean(), spanne.rolling(5).mean()
        d["s20"], d["s50"], d["s200"] = d.c.rolling(20).mean(), d.c.rolling(50).mean(), d.c.rolling(200, min_periods=50).mean()
        d["h20"], d["l20"] = d.h.rolling(20, min_periods=10).max(), d.l.rolling(20, min_periods=10).min()
        d["c5"], d["c20"] = d.c.shift(5), d.c.shift(20)
        self.tage = d

    def spanne(self, kurs):
        return kurs * 0.5 / 4000 if self.name == "GOLD" else SPANNE[self.name]

    def gestern(self, i: np.ndarray) -> dict[str, np.ndarray]:
        """Werte des letzten fertigen Handelstags vor Kerze i."""
        j = np.searchsorted(self.tage.index.to_numpy(), self.tag[i]) - 1
        return {k: np.where(j >= 0, self.tage[k].to_numpy(float)[np.maximum(j, 0)], np.nan) for k in self.tage}


def lade() -> tuple[pd.DataFrame, dict[str, Markt]]:
    t = pd.read_csv(LISTE, parse_dates=["ein", "aus"])
    t = t.sort_values(["ein", "bot", "markt"], kind="stable").reset_index(drop=True)
    return t, {m: Markt(m, kurse.lade(s, "2014-12-01", "2026-11-01")) for m, s in SYM.items()}


def block(markt: pd.Series) -> np.ndarray:
    return markt.map(lambda m: m if m in ("GOLD", "USDJPY") else "INDEX").to_numpy()


def stopkerze(t: pd.DataFrame, K: dict[str, Markt]) -> np.ndarray:
    """Kerze, in der der erste Stop fiel, -1 sonst. Die Ausstiegszeiten der Listen liegen bis zu zwei Kerzen daneben."""
    a = np.full(len(t), -1)
    for j, y in enumerate(t.itertuples()):
        if y.r > -0.8:
            continue
        M = K[y.markt]
        i, z = max(M.T.searchsorted(np.datetime64(y.ein), "right") - 1, 0), M.T.searchsorted(np.datetime64(y.aus), "right") + 3
        stop = y.e - y.d * y.sd
        trifft = np.flatnonzero(M.l[i:z] <= stop if y.d > 0 else M.h[i:z] + M.spanne(y.e) >= stop)
        if len(trifft) and i + trifft[0] + WARTEN + 2 < len(M.T):
            a[j] = i + trifft[0]
    return a


def verluste(t: pd.DataFrame, K: dict[str, Markt]) -> pd.DataFrame:
    """Alle Verluste am Stop mit dem, was am Ende der Stopkerze bekannt war. f ist die Richtung nach dem Umdrehen."""
    sys.path.insert(0, str(TERMINE))
    import nachrichten_dabei
    termin = nachrichten_dabei.termine("geplant").zeit.to_numpy("datetime64[ns]")
    a = stopkerze(t, K)
    teile = []
    for m, x in t.assign(a=a)[a >= 0].groupby("markt"):
        M, a, d, sd, e = K[m], x.a.to_numpy(), x.d.to_numpy(), x.sd.to_numpy(), x.e.to_numpy()
        f, p, g, A = -d, M.c[a], M.gestern(a), None
        A = g["atr"]
        ein = np.maximum(np.searchsorted(M.T, x.ein.to_numpy("datetime64[ns]"), "right") - 1, 0)
        anfang = np.searchsorted(M.tag, M.tag[a])
        hoch, tief = (np.array([w(q[i:k + 1]) for i, k in zip(anfang, a)]) for w, q in ((np.max, M.h), (np.min, M.l)))
        zuvor = lambda minuten: f * (p - M.c[np.maximum(np.searchsorted(M.T, M.T[a] - np.timedelta64(minuten, "m"), "right") - 1, 0)]) / A
        ort = pd.DatetimeIndex(M.T[a]).tz_localize("UTC").tz_convert("Europe/Berlin")
        z = M.T[a + 1]
        n = np.searchsorted(termin, z)
        y = x[["bot", "markt", "ein", "d", "e", "sd", "a"]].assign(
            f=f, zeit=z, trend20=f * (p - g["s20"]) / A, trend50=f * (p - g["s50"]) / A, trend200=f * (p - g["s200"]) / A, tage5=f * (p - g["c5"]) / A,
            tage20=f * (p - g["c20"]) / A, gestern=f * (p - g["c"]) / A, m15=zuvor(15), h1=zuvor(60), h4=zuvor(240), h12=zuvor(720), kerze=f * (p - M.o[a]) / A,
            kerze_gr=(M.h[a] - M.l[a]) / A, ausbruch20=np.where(f > 0, p - g["h20"], g["l20"] - p) / A, ausbruch_vortag=np.where(f > 0, p - g["h"], g["l"] - p) / A,
            spanne_heute=(hoch - tief) / A, lage_heute=np.where(f > 0, p - tief, hoch - p) / np.maximum(hoch - tief, 1e-9), unruhe=g["atr5"] / A, sd_atr=sd / A,
            kosten=M.spanne(e) / sd, dauer=np.log1p((M.T[a] - M.T[ein]) / STD),
            best_r=[max(0.0, (M.h[i + 1:k].max() - q if s > 0 else q - M.l[i + 1:k].min()) / w) if k > i + 1 else 0.0 for i, k, q, s, w in zip(ein, a, e, d, sd)],
            stunde=ort.hour + ort.minute / 60, wochentag=ort.dayofweek, ist_gold=float(m == "GOLD"), ist_yen=float(m == "USDJPY"),
            seit_termin=np.clip(np.where(n > 0, (z - termin[np.maximum(n - 1, 0)]) / STD, 999), 0, 200), bis_termin=np.clip((termin[np.minimum(n, len(termin) - 1)] - z) / STD, 0, 200))
        teile.append(y)
    v = pd.concat(teile).sort_values(["zeit", "bot"], kind="stable")
    z, b, d, bot = v.zeit.to_numpy("datetime64[ns]"), block(v.markt), v.d.to_numpy(), v.bot.to_numpy()
    tb, te, ta, td, tn = block(t.markt), t.ein.to_numpy("datetime64[ns]"), t.aus.to_numpy("datetime64[ns]"), t.d.to_numpy(), t.bot.to_numpy()
    neu = {k: np.zeros(len(v)) for k in ("stops_gleich", "stops_gegen", "offen_mit", "offen_gegen")}
    for i in range(len(v)):
        davor = slice(np.searchsorted(z, z[i] - 24 * STD), i)
        neu["stops_gleich"][i], neu["stops_gegen"][i] = (((b[davor] == b[i]) & (d[davor] == s * d[i])).sum() for s in (1, -1))
        offen = (tb == b[i]) & (te < z[i]) & (ta > z[i]) & (tn != bot[i])
        neu["offen_mit"][i], neu["offen_gegen"][i] = ((offen & (td == s * d[i])).sum() for s in (-1, 1))
    return v.assign(**neu)


def laufe(M: Markt, i: int, f: int, sd: float, faktor: float = 1.0) -> tuple[float, int]:
    """Umgedrehter Trade ab Eröffnung der Kerze i. Stop ein Stop-Abstand, dann zwei Abstände hinter dem besten Kurs. R und Kerze des Ausstiegs."""
    z = min(i + TAGE5, len(M.T) - 1)
    e, s = M.o[i], M.spanne(M.o[i]) * faktor
    gut, schlecht = (M.h, M.l) if f > 0 else (-M.l, -M.h)
    best = np.maximum.accumulate(gut[i:z])
    stop = np.maximum(f * e - sd, np.concatenate([[-np.inf], best[:-1] - ZIEHEN * sd]))
    stop = np.maximum.accumulate(stop)
    fiel = np.flatnonzero(schlecht[i:z] <= stop)
    if len(fiel):
        k = i + fiel[0]
        aus = min(stop[fiel[0]], f * M.o[k]) if k > i else stop[0]
    else:
        k, aus = z, f * M.o[z]
    satz = SATZ.get(M.name, (6.5, 2.0))[0 if f > 0 else 1] / 100 / 365 * e * faktor
    return (aus - f * e - s - satz * (M.tag[k] - M.tag[i])) / sd, k


def umdrehen(v: pd.DataFrame, K: dict[str, Markt], warten: int = WARTEN, faktor: float = 1.0, einer: bool = True) -> pd.DataFrame:
    """R jedes umgedrehten Trades. Mit einer=True höchstens ein umgedrehter Trade je Markt zur selben Zeit."""
    r, zu, frei = np.full(len(v), np.nan), np.full(len(v), NIE, "datetime64[ns]"), {}
    for j, (m, a, f, sd) in enumerate(zip(v.markt, v.a, v.f, v.sd)):
        M, i = K[m], a + 1 + warten
        if i >= len(M.T) - 1 or (einer and i < frei.get(m, -1)):
            continue
        r[j], k = laufe(M, i, f, sd, faktor)
        zu[j], frei[m] = M.T[k], k + 1
    return v.assign(r=r, aus=zu)[np.isfinite(r)]


def lerne(v: pd.DataFrame, K: dict[str, Markt], jahre=LERNJAHRE):
    """Lineare Schätzung des R nach dem Umdrehen (Ridge), nur aus den Lernjahren. Rückgabe: Funktion, die Verluste auswählt."""
    q = umdrehen(v[pd.DatetimeIndex(v.zeit).year.isin(jahre)], K, einer=False)
    X = q[list(MERKMALE)].astype(float)
    mitte = X.median()
    X = X.fillna(mitte)
    unten, oben = X.quantile(0.01), X.quantile(0.99)
    X = X.clip(unten, oben, axis=1)
    m, s, y = X.mean(), X.std().replace(0, 1.0), q.r.clip(-1.3, 6.0)
    Z = ((X - m) / s).to_numpy()
    w = np.linalg.solve(Z.T @ Z + STRAFE * np.eye(Z.shape[1]), Z.T @ (y - y.mean()).to_numpy())
    grenze = np.quantile(Z @ w, BESTE)
    return lambda x: (((x[list(MERKMALE)].astype(float).fillna(mitte).clip(unten, oben, axis=1) - m) / s).to_numpy() @ w) > grenze


def nachlegen(t: pd.DataFrame, K: dict[str, Markt], warten: int = WARTEN, faktor: float = 1.0) -> pd.DataFrame:
    """Zweiter Einsatz im selben Trade, wenn er ein halbes R im Minus war und eine Kerze ein Viertel R im Plus schließt.

    Stop und Ausstieg wie der erste Einsatz. R bezogen auf den Abstand vom zweiten Kauf bis zum Stop."""
    zeilen = []
    for y in t.itertuples():
        M = K[y.markt]
        i, z = max(M.T.searchsorted(np.datetime64(y.ein), "right") - 1, 0), M.T.searchsorted(np.datetime64(y.aus), "right") - 1
        s = M.spanne(y.e) / y.sd
        schlecht = y.d * ((M.l if y.d > 0 else M.h)[i + 1:z] - y.e) / y.sd - s
        schluss = y.d * (M.c[i + 1:z] - y.e) / y.sd - s
        war = np.flatnonzero(schlecht <= TIEF)
        if not len(war):
            continue
        da = np.flatnonzero(schluss[war[0] + 1:] >= ZURUECK)
        if not len(da):
            continue
        k = war[0] + 1 + da[0] + 1 + warten                 # Kerze des zweiten Kaufs, gezählt ab i + 1
        if i + 1 + k >= z or schlecht[:k].min() <= -1.05:
            continue
        stand = y.d * (M.o[i + 1 + k] - y.e) / y.sd          # so weit liegt der zweite Kauf über dem ersten, ohne Spanne
        zeilen.append((y.Index, M.T[i + 1 + k], (y.r - stand - s * (faktor - 1)) / max(1 + stand, 0.3), k))
    q = pd.DataFrame(zeilen, columns=["j", "zeit", "r", "kerzen"]).set_index("j")
    q = t.drop(columns="r").join(q, how="inner").sort_values("zeit", kind="stable")
    assert ((q.zeit > q.ein) & (q.zeit <= q.aus)).all()
    return q


def p_wochen(q: pd.DataFrame) -> float:
    """Einseitig: Anteil der Ziehungen ganzer Wochen, in denen der Zufall so viel bringt."""
    w = q.groupby(pd.DatetimeIndex(q.zeit).to_period("W")).r.sum().to_numpy()
    zieh = np.random.default_rng(SAAT).choice(w - w.mean(), (20000, len(w))).sum(axis=1)
    return float((1 + (zieh >= w.sum()).sum()) / 20001)


def p_wochentag(q: pd.DataFrame, K: dict[str, Markt], von, bis) -> dict:
    """Derselbe umgedrehte Trade um ganze Wochen verschoben: gleicher Markt, Wochentag, Uhrzeit, Richtung und relativer Stop-Abstand."""
    summen, anzahl = 0.0, 0
    for m, x in q.groupby("markt"):
        M = K[m]
        tage = np.unique(M.T[(M.T >= np.datetime64(von)) & (M.T < np.datetime64(bis))].astype("datetime64[D]"))
        z = x.zeit.to_numpy("datetime64[ns]")
        tag, f, sdp = z.astype("datetime64[D]"), x.f.to_numpy(), (x.sd / x.e).to_numpy()
        platz = np.searchsorted(tage, tag)

        def summe(wahl, k):
            s = 0.0
            for j in np.flatnonzero(wahl):
                i = M.T.searchsorted(z[j] + (tage[(platz[j] + k) % len(tage)] - tag[j]).astype("timedelta64[ns]")) + WARTEN
                s += laufe(M, min(i, len(M.T) - 2), f[j], sdp[j] * M.o[min(i, len(M.T) - 2)])[0]
            return s
        a, b = beweiskraft.wochen_summen(tage, tag, summe)
        n = (np.datetime64(bis, "D") - np.datetime64(von, "D")).astype(int) // 7 - 2       # gleich viele Verschiebungen für alle Märkte
        summen, anzahl = summen + a[:n], anzahl + b[:n]
    return beweiskraft.p_gleicher_wochentag(float(q.r.sum()), len(q), summen, anzahl)


def p_auswahl(q: pd.DataFrame, alle: pd.DataFrame) -> float:
    """Sind gerade diese Momente besser als zufällig gewählte desselben Bots am selben Wochentag?"""
    rng, tag = np.random.default_rng(SAAT), lambda x: pd.DatetimeIndex(x.zeit).dayofweek
    topf = {k: x.r.to_numpy() for k, x in alle.groupby([alle.bot, tag(alle)])}
    summe = np.zeros(LAEUFE)
    for k, x in q.groupby([q.bot, tag(q)]):
        summe += rng.choice(topf[k], (LAEUFE, len(x))).sum(axis=1)
    return float((1 + (summe >= q.r.sum()).sum()) / (1 + LAEUFE))


def pf(r: pd.Series) -> float:
    return round(float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-9)), 3)


def zahlen(q: pd.DataFrame) -> dict:
    j, o = pd.DatetimeIndex(q.zeit).year, q.r.sort_values(ascending=False)
    gruppe = lambda k: {str(a): [len(x), round(float(x.sum()), 1)] for a, x in q.r.groupby(k)}
    return {"trades": len(q), "summe_r": round(float(q.r.sum()), 1), "je_trade": round(float(q.r.mean()), 3), "gewinnfaktor": pf(q.r), "treffer": round(float((q.r > 0).mean()), 2),
            "ohne_beste_5": round(float(o[5:].sum()), 1), "je_jahr": gruppe(j), "je_bot": gruppe(q.bot.to_numpy()), "je_markt": gruppe(q.markt.to_numpy()), "p": p_wochen(q)}


def rechne(jahre, urteil: bool) -> tuple[dict, dict]:
    t, K = lade()
    alle = verluste(t, K)
    klug = lerne(alle, K)
    drin = lambda x: x[pd.DatetimeIndex(x.zeit).year.isin(jahre)]
    v, tt = drin(alle), t[t.ein.dt.year.isin(jahre)]
    wahl = {"U1": ((v.trend20 > TREND) & (v.offen_gegen == 0)).to_numpy(), "U2": klug(v)}
    q = {k: umdrehen(v[w], K) for k, w in wahl.items()} | {"Z1": nachlegen(tt, K)}
    aus = {k: zahlen(x) for k, x in q.items()}
    aus["immer_umdrehen"] = zahlen(umdrehen(v, K))
    topf = umdrehen(v, K, einer=False)
    for k, w in wahl.items():
        aus[k]["pf_kosten_1_5"] = pf(umdrehen(v[w], K, faktor=1.5).r)
        aus[k]["verspaetung_r"] = {5 * n: round(float(umdrehen(v[w], K, warten=n).r.sum()), 1) for n in (0, 1, 3, 6, 12)}
        aus[k]["p_auswahl"] = p_auswahl(q[k], topf)
    aus["Z1"]["pf_kosten_1_5"] = pf(nachlegen(tt, K, faktor=1.5).r)
    aus["Z1"]["verspaetung_r"] = {5 * n: round(float(nachlegen(tt, K, warten=n).r.sum()), 1) for n in (0, 1, 3, 6, 12)}
    if urteil:
        for k in wahl:
            aus[k]["gleicher_wochentag"] = p_wochentag(q[k], K, START, ENDE)
        aus["Z1"]["gleicher_wochentag"] = {"p": p_nachlegen(q["Z1"], tt, K)}
        holm = beweiskraft.holm({k: aus[k]["p"] for k in q})
        for k, x in q.items():
            h = x.r[pd.DatetimeIndex(x.zeit) < HALB], x.r[pd.DatetimeIndex(x.zeit) >= HALB], x.r[pd.DatetimeIndex(x.zeit).year == 2026]
            y = aus[k]
            y["haelften_und_2026"], y["holm"] = [[len(i), round(float(i.sum()), 1), pf(i)] for i in h], holm[k]
            grund = y["gewinnfaktor"] >= 1.2 and y["pf_kosten_1_5"] >= 1.0 and min(pf(i) for i in h) > 1.0
            y["bestanden"] = bool(grund and y["trades"] >= 100 and holm[k]["bestanden"] and y["gleicher_wochentag"]["p"] <= 0.05)
            y["reicht_zum_ueben"] = bool(grund and y["trades"] >= 60 and y["gleicher_wochentag"]["p"] <= 0.10 and y.get("p_auswahl", 0) <= 0.10)
    return aus, q


def p_nachlegen(q: pd.DataFrame, t: pd.DataFrame, K: dict[str, Markt]) -> float:
    """Vergleich fürs Nachlegen: zweiter Einsatz nach gleich langer Zeit in zufälligen Trades desselben Bots am selben Wochentag."""
    rng, summe = np.random.default_rng(SAAT), np.zeros(LAEUFE)
    for (bot, tag), x in q.groupby(["bot", q.ein.dt.dayofweek]):
        topf = []
        for y in t[(t.bot == bot) & (t.ein.dt.dayofweek == tag)].itertuples():
            M, i = K[y.markt], 0
            i = M.T.searchsorted(np.datetime64(y.ein), "right") + int(rng.choice(x.kerzen.to_numpy()))
            if i < len(M.T) and M.T[i] < np.datetime64(y.aus):
                stand = y.d * (M.o[i] - y.e) / y.sd
                if stand > -1:
                    topf.append((y.r - stand) / max(1 + stand, 0.3))
        summe += rng.choice(topf, (LAEUFE, len(x))).sum(axis=1) if topf else 0.0
    return float((1 + (summe >= q.r.sum()).sum()) / (1 + LAEUFE))


def probe() -> int:
    """Kurse nach einem Stichtag werden durch andere ersetzt. Merkmale davor und Trades, die davor endeten, müssen gleich bleiben."""
    t, K = lade()
    v = verluste(t, K)
    v = v[pd.DatetimeIndex(v.zeit).year.isin(LERNJAHRE)]
    r, z = umdrehen(v, K, einer=False), nachlegen(t[t.ein.dt.year.isin(LERNJAHRE)], K)
    anders, rng = 0, np.random.default_rng(SAAT)
    for tag in (pd.Timestamp(x) for x in ("2015-09-16 13:05", "2016-11-09 04:35", "2018-02-06 15:20", "2022-06-15 18:10", "2023-03-13 08:55", "2023-11-14 13:40")):
        K2 = {}
        for m, M in K.items():
            n = M.T.searchsorted(np.datetime64(tag))
            k = pd.DataFrame({"open": M.o, "high": M.h, "low": M.l, "close": M.c}, index=pd.DatetimeIndex(M.T))
            k.iloc[n:] = k.iloc[n:].to_numpy() * (1 + 0.03 * np.cumsum(rng.normal(size=(len(k) - n, 1)), axis=0) / 50)
            K2[m] = Markt(m, k)
        alt = t[t.aus < tag - pd.Timedelta(hours=1)]
        v2 = verluste(alt.assign(), K2)
        gleich = v2.index[(v2.zeit < tag)].intersection(v.index)
        eigene = [x for x in MERKMALE if not x.startswith("offen")]                # offene Positionen anderer Bots fehlen hier absichtlich
        anders += int((~np.isclose(v2.loc[gleich, eigene].astype(float), v.loc[gleich, eigene].astype(float), equal_nan=True)).sum())
        fertig = r.index[r.aus < tag].intersection(gleich)
        r2 = umdrehen(v2.loc[fertig], K2, einer=False)
        anders += int((~np.isclose(r2.r, r.loc[r2.index].r)).sum())
        z2 = nachlegen(alt, K2)
        gem = z2.index.intersection(z.index)
        anders += int((~np.isclose(z2.loc[gem].r, z.loc[gem].r)).sum()) + len(z2.index[z2.ein.dt.year.isin(LERNJAHRE)].difference(z.index))
        print(tag, "verglichen", len(gleich), len(fertig), len(gem), flush=True)
    print("Werte, die sich durch spätere Kurse ändern:", anders)
    return anders


def main(was: str) -> None:
    if was == "probe":
        probe()
        return
    aus, q = rechne((2024, 2025, 2026) if was == "urteil" else LERNJAHRE, was == "urteil")
    if was == "urteil":
        ZIEL.mkdir(parents=True, exist_ok=True)
        (ZIEL / "urteil.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1))
        for k, x in q.items():
            x.to_csv(ZIEL / f"urteil_{k}.csv.gz", index=False)
    print(json.dumps(aus, ensure_ascii=False, indent=None if was == "lernen" else 1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "lernen")
