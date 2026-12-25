"""Gold-Karte: sagt bei jedem neuen Trade der vier Gold-Bots, ob seine Lage bisher klar schlecht war. Nur Capital.com-DEMO.

Kirons Auftrag vom 25.12.2026 10:03 und 10:05 UTC: Muster in den Strategien suchen, spezifischer werden, und eine Strategie soll "sich immer
mit der Zeit [...] anpassen". Der Bot gold-karte ist ein Kopierer (suche/buendel_bot.py, --regel suche/VORAB_gold_karte_bot.yaml). Er kopiert
alle Trades von Groß-Box, Gold-Bot C/B, Gold-Zonen und Gold 4-Std.-Ausbruch, klar schlechte aber nur mit halbem Einsatz. So vorsichtig, weil
Kiron um 11:00 UTC schrieb, der Filter solle "ganz vorsichtig" sein und die Profite "am besten nicht so krass affecten".

So rechnet die Karte:
- Jeder Trade bekommt 22 Lagen, die beim Einstieg schon feststehen (Uhrzeit, Trends, Unruhe, Stop, andere offene Gold-Trades, Dollar ...).
- Am Monatsersten lernt sie neu aus allen Trades, die vorher geschlossen waren: aus der festen Tabelle suche/gold_karte_trades.csv.gz (Rückblick
  seit 2015 und die Demo-Trades bis zum Start) und aus allen Trades der vier Bots danach, mit dem Ergebnis der Quelle. Neue Trades zählen mehr, nach
  zwei Jahren noch halb.
- Je Lage lernt sie einen Wert für alle vier Bots und eine kleine Abweichung je Bot, beide stark zur Null gezogen (Ridge).
- Erwartet sie weniger als -0,15 R, ist der Trade klar schlecht und bekommt den halben Einsatz, sonst den vollen.

Alle Funktionen rechnen den Rückblick und den laufenden Bot gleich. Kein Netz außer in Karte.kerzen."""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOT_ID = "gold-karte"
BOTS = ("gold-ausbruch4h", "gold-cb", "gold-grossbox", "gold-zonen")
MERKMALE = ("Uhr", "Tag", "Tagestrend", "4-Std.-Trend", "Zone", "Vortag", "Unruhe", "24 Std.", "Seite", "Jahrestrend", "200 Tage", "3 Monate",
            "Monatsunruhe", "Vortagskerze", "Vortag gross", "Stop", "Andere Bots", "Letzter Trade", "Richtung", "Schon offen", "Dollar",
            "US-Aktien")
TAG, STUNDE = pd.Timedelta(days=1), pd.Timedelta(hours=1)
VERSATZ = {"GOLD": pd.Timedelta(hours=2), "EURUSD": pd.Timedelta(0), "US500": pd.Timedelta(0)}      # der Goldtag endet um 22 Uhr UTC


# --------------------------------------------------------------------------------------------------------------------
# Lagen (ohne Netz)

def tage(k: pd.DataFrame, versatz: pd.Timedelta = VERSATZ["GOLD"], mindestens: int = 1) -> pd.DataFrame:
    """Tageskerzen (h, l, c) aus kleineren Kerzen. Ein Tag mit weniger Kerzen als `mindestens` zählt nicht (Feiertag)."""
    g = k.groupby((k.index + versatz).floor("D")).agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))
    return g.loc[g.n >= mindestens, ["h", "l", "c"]]


def tageswerte(g: pd.DataFrame) -> pd.DataFrame:
    """Was am Ende eines Tages feststeht: ATR, Trend, 20-Tage-Spanne, lange Trends und der Rang der Unruhe."""
    vc = g.c.shift()
    u = np.log(g.c).diff().rolling(20).std()
    return pd.DataFrame({
        "h": g.h, "l": g.l,
        "atr": np.maximum(g.h - g.l, np.maximum((g.h - vc).abs(), (g.l - vc).abs())).rolling(14).mean(),
        "trend": np.sign(g.c - g.c.ewm(span=50, adjust=False, min_periods=50).mean()),
        "h20": g.h.rolling(20).max(), "l20": g.l.rolling(20).min(), "spanne20": (g.h - g.l).rolling(20).mean(),
        "jahr": g.c / g.c.shift(250) - 1, "linie200": g.c / g.c.rolling(200).mean() - 1, "monate3": g.c / g.c.shift(60) - 1,
        "unruhe": u.rolling(500, min_periods=200).rank(pct=True), "vortag": np.sign(g.c - vc),
        "vorspanne": (g.h - g.l) / (g.h - g.l).rolling(20).mean()})


def trend4(k: pd.DataFrame) -> pd.Series:
    """Schluss jeder 4-Stunden-Kerze (ab 22 Uhr UTC gezählt) über (1) oder unter (-1) ihrem 50er Durchschnitt."""
    v = k.close.groupby((k.index + VERSATZ["GOLD"]).floor("4h")).last()
    return np.sign(v - v.ewm(span=50, adjust=False, min_periods=50).mean())


class Blick:
    """Alle Kurse, die für die Lagen nötig sind. gold5, dollar5, aktien5: 5-Minuten-Kerzen. *_tage: Tageskerzen (h, l, c). vier: trend4."""

    def __init__(self, gold5: pd.DataFrame, gold_tage: pd.DataFrame, vier: pd.Series, dollar5: pd.DataFrame, dollar_tage: pd.DataFrame,
                 aktien5: pd.DataFrame, aktien_tage: pd.DataFrame):
        self.t = gold5.index
        self.o, self.h, self.l, self.c = (gold5[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        self.tag = tageswerte(gold_tage)
        self.vier = vier
        self.neben = {}
        for name, k, g, zeichen in (("Dollar", dollar5, dollar_tage, -1), ("US-Aktien", aktien5, aktien_tage, 1)):
            r = np.log(g.c).diff().rolling(60).std()
            self.neben[name] = (k.index, np.log(k.close.to_numpy(float)), r.index, r.to_numpy(float), zeichen)

    def kurse(self, ein: pd.Timestamp, seite: int) -> dict:
        """Die Lagen aus den Kursen für einen Einstieg zur Zeit `ein` (auf fünf Minuten abgerundet). Benutzt nur Kerzen, die davor fertig
        waren. Fehlt eine Zahl, bricht sie ab, dann gibt es keine Antwort der Karte."""
        i = int(self.t.searchsorted(ein))
        j = int(self.tag.index.searchsorted((ein + VERSATZ["GOLD"]).floor("D"))) - 1
        v = int(self.vier.index.searchsorted((ein + VERSATZ["GOLD"]).floor("4h"))) - 1
        if i < 1 or j < 0 or v < 0:
            raise ValueError("zu wenig Kerzen")
        T, p, ld = self.tag.iloc[j], self.c[i - 1], ein.tz_localize("UTC").tz_convert("Europe/London")
        ab = int(self.t.searchsorted(self.t[i - 1] - TAG, side="right"))
        if self.t[0] > ein - TAG:
            raise ValueError("die 5-Minuten-Kerzen reichen keine 24 Stunden zurück")
        h24, l24, c24 = self.h[ab:i].max(), self.l[ab:i].min(), self.o[min(int(self.t.searchsorted(ein - TAG)), i - 1)]
        zahlen = [T[x] for x in T.index] + [self.vier.iloc[v], p, h24, l24, c24]
        if not np.isfinite(np.asarray(zahlen, float)).all():
            raise ValueError("eine Zahl für die Lage fehlt")
        z = (p - T.l20) / (T.h20 - T.l20)
        z = z if seite > 0 else 1 - z
        vor = (T.h - p if seite > 0 else p - T.l) / T.atr
        u, w = (h24 - l24) / T.spanne20, seite * (p - c24) / T.atr
        mit = lambda x: "mit" if x * seite > 0 else "gegen"                                    # noqa: E731
        f = {"Uhr": "0 bis 7" if ld.hour < 7 else "7 bis 12" if ld.hour < 12 else "12 bis 16" if ld.hour < 16 else "16 bis 24",
             "Tag": ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")[ld.weekday()],
             "Tagestrend": mit(T.trend), "4-Std.-Trend": mit(self.vier.iloc[v]),
             "Zone": "unten" if z < 1 / 3 else "Mitte" if z < 2 / 3 else "oben",
             "Vortag": "dicht davor" if 0 < vor < 0.25 else "gerade durch" if -0.25 < vor <= 0 else "weit weg",
             "Unruhe": "ruhig" if u < 0.8 else "wild" if u > 1.2 else "normal",
             "24 Std.": "mit" if w > 0.5 else "gegen" if w < -0.5 else "klein",
             "Seite": "Kauf" if seite > 0 else "Verkauf",
             "Jahrestrend": mit(T.jahr), "200 Tage": mit(T.linie200), "3 Monate": mit(T.monate3),
             "Monatsunruhe": "ruhig" if T.unruhe < 1 / 3 else "unruhig" if T.unruhe > 2 / 3 else "normal",
             "Vortagskerze": mit(T.vortag),
             "Vortag gross": "klein" if T.vorspanne < 0.7 else "gross" if T.vorspanne > 1.3 else "normal"}
        for name, (t, c, tg, s, zeichen) in self.neben.items():
            a, b, q = int(t.searchsorted(ein)) - 1, int(t.searchsorted(ein - TAG)) - 1, int(tg.searchsorted(ein.floor("D"))) - 1
            if a < 0 or b < 0 or q < 0 or not s[q] > 0:
                raise ValueError(f"{name}: zu wenig Kerzen")
            x = zeichen * (c[a] - c[b]) / s[q]
            f[name] = "steigt" if x > 0.5 else "faellt" if x < -0.5 else "ruhig"
        return {**f, "atr": float(T.atr), "rang_unruhe": round(float(T.unruhe), 3)}


def abgerundet(t) -> pd.Timestamp:
    return pd.Timestamp(t).floor("5min")


def lage_im_buch(bot: str, ein: pd.Timestamp, seite: int, buch: list[dict]) -> dict:
    """Lagen aus den anderen Trades der vier Bots: `buch` ist eine Liste mit bot, ein, aus (None: offen), d (1 oder -1) und r. Zeiten auf
    fünf Minuten abgerundet. Trades, die erst mit oder nach `ein` begannen, zählen nicht."""
    andere = [x for x in buch if x["bot"] != bot and x["ein"] < ein and (x["aus"] is None or x["aus"] > ein)]
    summe = sum(int(x["d"]) for x in andere) * seite
    eigene = [x for x in buch if x["bot"] == bot and x["ein"] < ein]
    zu = [x for x in eigene if x["aus"] is not None and x["aus"] <= ein and x["r"] is not None]
    return {"Andere Bots": "allein" if not andere else "einig" if summe > 0 else "uneinig" if summe < 0 else "gemischt",
            "Letzter Trade": "-" if not zu else "Gewinn" if max(zu, key=lambda x: x["aus"])["r"] > 0 else "Verlust",
            "Richtung": "-" if not eigene else "gleich" if max(eigene, key=lambda x: x["ein"])["d"] == seite else "gedreht",
            "Schon offen": "ja" if any(x["aus"] is None or x["aus"] > ein for x in eigene) else "nein"}


def stop_lage(q: float, davor: list[float]) -> str:
    """Stop-Abstand in Tages-ATR (`q`), verglichen mit den letzten 199 Trades desselben Bots und ihm selbst."""
    x = np.asarray([*davor[-199:], q], float)
    if len(x) < 30:
        return "mittel"
    rang = ((x < q).sum() + (np.isclose(x, q).sum() + 1) / 2) / len(x)
    return "eng" if rang < 1 / 3 else "weit" if rang > 2 / 3 else "mittel"


# --------------------------------------------------------------------------------------------------------------------
# Lernen (ohne Netz)

def lernen(tabelle: pd.DataFrame, stichtag: pd.Timestamp, z: dict) -> dict:
    """Die Karte für alle Einstiege ab `stichtag`, gelernt nur aus Trades mit Schluss davor. tabelle: bot, ein, aus, r und die 22 Lagen."""
    t = tabelle[(tabelle.aus < stichtag) & tabelle.r.notna()].reset_index(drop=True)
    unten, oben = (float(x) for x in z["r_grenzen"])
    y = t.r.clip(unten, oben)
    streuung = y.groupby(t.bot).std()
    bots = sorted(streuung.index)
    X = pd.get_dummies(t[list(MERKMALE)].astype(str), prefix_sep="=").astype(float)
    B = np.column_stack([(t.bot == b).to_numpy(float) for b in bots])
    A = np.hstack([X.to_numpy()] + [X.to_numpy() * B[:, [i]] for i in range(len(bots))] + [B])
    n = X.shape[1]
    zug = np.r_[np.full(n, float(z["zug_alle"])), np.full(n * len(bots), float(z["zug_bot"])), np.full(len(bots), float(z["zug_grund"]))]
    w = 0.5 ** ((stichtag - t.ein).dt.days.to_numpy() / float(z["halbwert_tage"]))
    k = np.linalg.solve((A * w[:, None]).T @ A + np.diag(zug), (A * w[:, None]).T @ (y / t.bot.map(streuung)).to_numpy())
    namen = list(X.columns)
    return {"stichtag": stichtag.strftime("%Y-%m-%d"), "trades": len(t), "streuung": {b: float(streuung[b]) for b in bots},
            "alle": dict(zip(namen, k[:n].tolist())), "grund": dict(zip(bots, k[-len(bots):].tolist())),
            "bot": {b: dict(zip(namen, k[n * (i + 1):n * (i + 2)].tolist())) for i, b in enumerate(bots)}}


def beitraege(karte: dict, bot: str, lage: dict) -> dict[str, float]:
    """Wie viel R jede Lage zur Erwartung beiträgt. Eine Lage, die die Karte nicht kennt, zählt 0."""
    s = karte["streuung"][bot]
    return {m: s * (karte["alle"].get(f"{m}={lage[m]}", 0.0) + karte["bot"][bot].get(f"{m}={lage[m]}", 0.0)) for m in MERKMALE}


def erwartung(karte: dict, bot: str, lage: dict) -> float:
    """Erwarteter Gewinn in R. Ein Bot, den die Karte nicht kennt, bekommt 0 und damit keine Kopie."""
    if bot not in karte["streuung"]:
        return 0.0
    return sum(beitraege(karte, bot, lage).values()) + karte["streuung"][bot] * karte["grund"][bot]


# --------------------------------------------------------------------------------------------------------------------
# Tabellen und die Bücher der vier Bots (ohne Netz)

@lru_cache(maxsize=4)
def saat(pfad: str, pruefsumme: str) -> pd.DataFrame:
    """Eine der beiden festen Tabellen. Passt die Prüfsumme nicht zur versiegelten Regeldatei, gibt es keine Karte."""
    datei = ROOT / pfad
    if hashlib.sha256(datei.read_bytes()).hexdigest() != pruefsumme:
        raise ValueError(f"{pfad} passt nicht zur Regeldatei")
    zeit = ["ein", "aus"] if "ein" in pd.read_csv(datei, nrows=0).columns else ["tag"]
    return pd.read_csv(datei, parse_dates=zeit, keep_default_na=False)


def _zeit(x) -> pd.Timestamp:
    t = pd.Timestamp(str(x))
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t


def _json(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}


def _zeilen(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()] if pfad.exists() else []


def _trade(bot: str, t: dict, offen: bool) -> dict:
    """Ein Trade aus dem Journal eines der vier Bots in einer Form: deal, ein, aus, d, r und sd (Stop-Abstand in Dollar)."""
    if bot == "gold-cb":
        d = 1 if t["side"] == "long" else -1
        sd = abs(float(t["entry"]) - float(t["stop"]))
        if not offen and t.get("r") and t.get("pnl_usd"):          # der Stop kann gewandert sein, R rechnet mit dem ersten
            sd = abs(float(t["pnl_usd"]) / float(t["size"]) / float(t["r"]))
    else:
        d, sd = int(t["richtung"]), float(t["r_usd"] if bot == "gold-zonen" else t["dist"])
    deal = t["teile"][0]["dealId"] if t.get("teile") else t["dealId"]
    return {"deal": str(deal), "bot": bot, "ein": abgerundet(_zeit(t["opened_utc"])), "aus": None if offen else abgerundet(_zeit(t["closed_utc"])),
            "d": d, "r": None if offen or t.get("r") is None else float(t["r"]), "sd": sd}


def buch_lesen(jdir: Path) -> list[dict]:
    """Alle Trades der vier Gold-Bots, geschlossen und offen, nach der Zeit des Einstiegs."""
    out = []
    for bot in BOTS:
        cb = bot == "gold-cb"
        zu = _zeilen(jdir / "gold-trades.jsonl" if cb else jdir / bot / "trades.jsonl")
        st = _json(jdir / "gold-state.json" if cb else jdir / bot / "state.json")
        auf = st.get("open_trade") if cb else st.get("offen") if bot == "gold-grossbox" else st.get("trade")
        out += [_trade(bot, t, False) for t in zu if t.get("dealId") or t.get("teile")]
        out += [_trade(bot, t, True) for t in (auf if isinstance(auf, list) else [auf]) if t and (t.get("dealId") or t.get("teile"))]
    return sorted({x["deal"]: x for x in reversed(out)}.values(), key=lambda x: (x["ein"], x["bot"]))      # zu geht vor offen


def bilanz(zeilen: list[dict], buch: list[dict]) -> dict:
    """Was die Trades mit vollem und mit kleinerem Einsatz bei der Quelle gebracht haben. Das ist der eigentliche Vergleich: Bringen die klar
    schlechten je Trade so viel wie die anderen, nützt die Karte nichts."""
    r = {x["deal"]: x["r"] for x in buch if x["r"] is not None}
    aus = {}
    for name, voll in (("voll", True), ("klar_schlecht", False)):
        w = [r[z["deal"]] for z in zeilen if (z["einsatz"] >= 1) is voll and z["deal"] in r]
        aus[name] = {"trades": len(w), "summe_r": round(sum(w), 2)}
    return aus


def je_trade(kopien: list[dict], offen: set[str] = frozenset(), feld: str = "karte") -> list[dict]:
    """Die Groß-Box hält einen Trade in zwei Stücken, jedes hat seine eigene Kopie. Gezählt wird ein Trade, sobald alle Stücke zu sind,
    mit R nach dem Risiko gewichtet. Ein Trade mit halbem Einsatz zählt halb, denn R meint hier den vollen Einsatz. Sonst sähe man der Zählung
    nicht an, was die Karte bringt. `offen`: Trades, von denen noch eine Kopie läuft. `feld`: wo Trade und Einsatz stehen, beim Wochenplan "plan"."""
    gruppen: dict[str, list[dict]] = {}
    for k in kopien:
        gruppen.setdefault(str((k.get(feld) or {}).get("trade") or k.get("quelle_deal")), []).append(k)
    out = []
    for trade, g in gruppen.items():
        if trade in offen:
            continue
        letzte = max(g, key=lambda k: str(k["closed_utc"]))
        risiko = sum(float(k["risiko_eur"]) for k in g)
        teil = float((letzte.get(feld) or {}).get("einsatz") or 1.0)
        w = {f: round(teil * sum(float(k.get(f) or 0) * float(k["risiko_eur"]) for k in g) / risiko, 4) for f in ("r", "gebuehr_r")}
        out.append({**letzte, **w, "opened_utc": min(str(k["opened_utc"]) for k in g), "eur": round(sum(float(k["eur"]) for k in g), 2),
                    "risiko_eur": round(risiko, 2), "stuecke": len(g)})
    return sorted(out, key=lambda k: str(k["closed_utc"]))


def offene_trades(st: dict, feld: str = "karte") -> set[str]:
    return {str((k.get(feld) or {}).get("trade")) for k in (st.get("kopien") or {}).values()}


# --------------------------------------------------------------------------------------------------------------------
# Der laufende Bot

class Karte:
    """Ein Lauf des Kopierers gold-karte. `lauf` ist suche.buendel_bot.Lauf. Liest Kurse nur, wenn ein neuer Trade da ist."""

    def __init__(self, lauf):
        self.lauf = lauf
        self.regel = lauf.regel["karte"]
        self.antworten: dict[str, dict] = {}

    def saat(self, name: str) -> pd.DataFrame:
        d = self.regel["dateien"][name]
        return saat(d["pfad"], d["sha256"])

    def kerzen(self, epic: str, art: str) -> pd.DataFrame:
        from gold.bot.rules import bars_from_prices
        minuten = {"MINUTE_5": "5min", "HOUR": "60min"}[art]
        k, _ = bars_from_prices(self.lauf.client.prices(epic, art, 1000), self.lauf.now.to_pydatetime(), minuten)
        if k.empty:
            raise ValueError(f"{epic}: keine Kerzen")
        return k

    def tage(self, epic: str, stunden: pd.DataFrame) -> pd.DataFrame:
        """Die Tageskerzen: die feste Tabelle bis zum Start, danach aus den Stundenkerzen des Brokers. Fertige Tage merkt sich der Bot, denn
        die Stundenkerzen reichen nur rund 40 Tage zurück. Die Tabelle kommt aus einer anderen Quelle, darum wird sie einmal auf die Höhe der
        Broker-Kurse gebracht."""
        s = self.saat("tage")
        alt = s[s.markt == epic].set_index("tag")[["h", "l", "c"]].astype(float)
        merk = self.lauf.st.setdefault("karte_tage", {}).setdefault(epic, {"tage": {}})
        g = pd.DataFrame.from_dict(merk["tage"], orient="index", columns=["h", "l", "c"], dtype=float)
        g.index = pd.to_datetime(g.index)
        neu = tage(stunden, VERSATZ[epic], int(self.regel["stunden_je_tag"]) if epic == "GOLD" else 1)
        erster = (stunden.index[0] + VERSATZ[epic]).floor("D")          # vielleicht nur ein halber Tag
        neu = neu[(neu.index > erster) & (neu.index < (self.lauf.now + VERSATZ[epic]).floor("D"))]
        if erster > max(alt.index[-1], g.index[-1] if len(g) else alt.index[-1]):
            raise ValueError(f"{epic}: zwischen Tabelle und Stundenkerzen fehlen Tage")
        if "faktor" not in merk:
            beide = alt.index.intersection(neu.index)
            f = float((neu.c[beide] / alt.c[beide]).median()) if len(beide) else 1.0
            if abs(f - 1) > float(self.regel["kurs_abweichung"]):
                raise ValueError(f"{epic}: Kurse und Tabelle liegen {abs(f - 1):.1%} auseinander".replace("%", " %"))
            merk["faktor"] = round(f, 6)
        merk["tage"].update({t.strftime("%Y-%m-%d"): [float(x) for x in w] for t, w in zip(neu.index, neu.to_numpy()) if t > alt.index[-1]})
        alles = pd.concat([alt * merk["faktor"], g, neu])
        return alles[~alles.index.duplicated(keep="last")].sort_index()

    def blick(self) -> Blick:
        k = {e: (self.kerzen(e, "MINUTE_5"), self.kerzen(e, "HOUR")) for e in VERSATZ}
        t = {e: self.tage(e, k[e][1]) for e in VERSATZ}
        return Blick(k["GOLD"][0], t["GOLD"], trend4(k["GOLD"][1]), k["EURUSD"][0], t["EURUSD"], k["US500"][0], t["US500"])

    def tabelle(self, buch: list[dict]) -> pd.DataFrame:
        """Alles, woraus gelernt wird: die feste Tabelle und die Trades danach, deren Lage der Bot aufgeschrieben hat."""
        b = {x["deal"]: x for x in buch if x["r"] is not None}
        neu = [{**z, "ein": pd.Timestamp(z["ein"]), "aus": b[z["deal"]]["aus"], "r": b[z["deal"]]["r"]} for z in self.antworten.values()
               if z["deal"] in b]
        s = self.saat("trades")
        return pd.concat([s, pd.DataFrame(neu)[[c for c in s.columns if c in neu[0]]]], ignore_index=True) if neu else s

    def vorbereiten(self, jdir: Path) -> None:
        """Vor dem Kopieren: jeder neue Trade der vier Bots bekommt seine Lage und die Antwort der Karte, auch wenn er schon wieder zu ist.
        Sonst lernte sie später nur aus Trades, die lange genug offen waren. Klappt das Lesen nicht, versucht es der nächste Lauf wieder."""
        lauf = self.lauf
        self.antworten = {z["deal"]: z for z in _zeilen(jdir / BOT_ID / "log.jsonl") if z.get("event") == "Karte"}
        fehlt = lauf.st.setdefault("karte_fehlt", {})
        try:
            buch, alt = buch_lesen(jdir), self.saat("trades")
            ab = max(alt.ein.max(), lauf.now - pd.Timedelta(days=float(self.regel["nachtragen_tage"])))
            neu = [x for x in buch if x["ein"] > ab and x["deal"] not in self.antworten and x["deal"] not in fehlt]
            if neu:
                blick, alles = self.blick(), self.tabelle(buch)
                karten: dict = {}
                for x in neu:
                    monat = x["ein"].to_period("M").start_time
                    if monat not in karten:
                        karten[monat] = lernen(alles, monat, self.regel["lernen"])
                    self.antworten[x["deal"]] = self.antwort(x, buch, blick, karten[monat], alt)
                lauf.st["karte"] = {k: karten[max(karten)][k] for k in ("stichtag", "trades")}
        except Exception as err:            # noqa: BLE001 - ohne Karte keine Kopie, der nächste Lauf versucht es wieder
            lauf.ev("Karte nicht lesbar", fehler=f"{type(err).__name__}: {str(err)[:200]}")
            return
        if lauf.st.get("karte"):
            lauf.st["karte"] |= bilanz([z for z in self.antworten.values() if "einsatz" in z], buch)

    def antwort(self, x: dict, buch: list[dict], blick: Blick, karte: dict, alt: pd.DataFrame) -> dict:
        try:
            f = {**blick.kurse(x["ein"], x["d"]), **lage_im_buch(x["bot"], x["ein"], x["d"], buch)}
        except ValueError as err:
            if self.lauf.now - x["ein"] > self.lauf.frist:            # zu alt für die Kerzen, den fragt niemand mehr
                self.lauf.st["karte_fehlt"][x["deal"]] = self.lauf.stamp
            self.lauf.ev("Karte ohne Antwort", quelle=x["bot"], quelle_deal=x["deal"], fehler=str(err))
            return {"deal": x["deal"], "warten": True}
        davor = [*alt.q[alt.bot == x["bot"]], *(z["q"] for z in sorted(self.antworten.values(), key=lambda z: str(z.get("ein")))
                                                if z.get("bot") == x["bot"] and str(z["ein"]) < str(x["ein"]))]
        q = x["sd"] / f.pop("atr")
        f["Stop"] = stop_lage(q, davor)
        b = beitraege(karte, x["bot"], f)
        e, s = erwartung(karte, x["bot"], f), self.regel["einsatz"]
        z = {"deal": x["deal"], "bot": x["bot"], "ein": str(x["ein"]), "d": x["d"], "q": round(q, 5), **f, "erwartet": round(e, 4),
             "einsatz": float(s["anteil"]) if e < float(s["klar_schlecht_unter"]) else 1.0,
             "gruende": {f"{m}: {f[m]}": round(b[m], 3) for m in sorted(b, key=lambda m: -abs(b[m]))[:3]}, "karte": karte["stichtag"]}
        self.lauf.ev("Karte", **z)
        return z

    def einsatz(self, d: dict, epic: str, seite: int, t: pd.Timestamp, margin_je_euro: float, frei: float | None, raus: dict) -> dict:
        """Die Antwort für eine neue Kopie, gleiche Form wie suche.verbund.Einsatz.einsatz. "warten": noch keine Antwort, nächster Lauf."""
        trade = str(d.get("trade") or d["dealId"])
        z = self.antworten.get(trade) or {}
        if "einsatz" not in z:
            return {"trade": trade, "warten": True}
        plan = {"trade": trade, "einsatz": z["einsatz"], "erwartet": z["erwartet"], "gruende": z["gruende"], "karte": z["karte"]}
        if epic != "GOLD" or seite != int(z["d"]):
            return {**plan, "grund": "Trade beim Broker passt nicht zum Journal der Quelle"}
        return {**plan, "ziel_eur": round(self.lauf.risiko_jetzt() * z["einsatz"] * float(d.get("anteil") or 1.0), 4)}
