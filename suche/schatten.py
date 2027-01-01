"""Schatten-Labor: alle 52 Fassungen der sechs versiegelten Runden vorwärts zählen, ohne Bot und ohne Order. Seit
20.11.2026 zählt modell_breit aus der Runde "Kirons Trade-Notizen" als 53. Fassung mit (Kirons Wahl,
suche/VORAB_schatten_modell_breit.yaml, Holm dann über 53). Seit dem 22.12.2026 wird Kandidat nur, wer auch den geeichten
Glücksvergleich besteht (suche/VORAB_schatten_eichung.yaml, Vorschlag VK-28). Das macht die Hürde nur strenger.

Kirons Wunsch vom 20.11.2026: alle Strategien die ganze Zeit im Schatten testen. Regeln: suche/VORAB_schatten.yaml.
Jede Fassung rechnet mit genau den Funktionen, Zahlen und Kosten ihres Tests (suche/rueckblick.py und die Runden, die
darauf aufbauen), auf Kerzen, die es beim Siegel noch nicht gab. Gezählt werden nur geschlossene Trades ab dem
Zählbeginn. Das Labor meldet nur: Frühzeichen (Auskunft) und Kandidat (dann eine Karte an Kiron). Es ändert nie einen
Bot. Kein KI-Modell, nur festes Rechnen.

Aufruf:
    python -m suche.schatten --festlegen [reihen]             Prüfsumme der Regeldatei ins Protokoll
    python -m suche.schatten nachladen <Kursordner> <JJJJ-MM>   neuen HistData- und Krypto-Monat als neue Dateien holen
    python -m suche.schatten daten <Kursordner> <Arbeit>        Arbeitsordner (npz) aus Grunddateien und Monaten bauen
    python -m suche.schatten zaehlen <Arbeit>                   vorwärts zählen, schreibt suche/ergebnis_schatten.*
    python -m suche.schatten probelauf <Arbeit> <von> <bis>     dieselbe Zählung auf alten Kerzen, nur um das Programm
                                                                zu prüfen (kein Ergebnis, schreibt nichts ins Repo)

Monatsdateien: <Kursordner>/monate/<SYMBOL>_5min_<JJJJ-MM>.csv.gz (HistData), <Kursordner>/krypto/roh/ (Binance) und seit
23.12.2026 die fremden Reihen: <Kursordner>/monate/<REIHE>_<JJJJ-MM>.csv (US-Zinsen vom US-Finanzministerium, DIX von
squeezemetrics, der neueste Stand gilt) und <Kursordner>/monate/<COIN>-fundingRate-<JJJJ-MM>.zip (Binance).
VIX und VIX3M liest "daten" jedes Mal frisch bei Cboe und legt sie nur in den Arbeitsordner, nie in den Kursordner. Quellen
und Abgleich stehen in suche/VORAB_schatten_reihen.yaml (seit 31.12.2026, vorher FRED, das keine Abrufe durch Programme will).
Die Grunddateien <Kursordner>/<SYMBOL>_5min.csv.gz, fred/ und krypto/funding/ werden nie überschrieben, ihre Prüfsummen
stehen in versiegelten Regeldateien. Endet eine fremde Reihe zu früh, bricht "zaehlen" ab, statt still zu wenig zu zählen.
"""
from __future__ import annotations

import contextlib
import gzip
import hashlib
import io
import json
import pathlib
import sys
import tempfile

import numpy as np
import pandas as pd
import yaml

from suche import beweiskraft as bk
from suche import rueckblick as rb
from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_schatten.yaml"
KEY = "VORAB_schatten sha256 "
ERGEBNIS = ROOT / "suche" / "ergebnis_schatten"
BINANCE = "https://data.binance.vision/data/spot/monthly/klines/{s}/5m/{s}-5m-{m}.zip"
FUNDING = "https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"
DIX_URL = "https://squeezemetrics.com/monitor/static/DIX.csv"
VOL_REIHEN = ("VIXCLS", "VXVCLS")                                 # Cboe, immer frisch gelesen und nie aufgehoben
ZINS_REIHEN = ("DGS10", "DGS2", "DFII10")                         # US-Finanzministerium
GRUND_REIHEN = VOL_REIHEN + ZINS_REIHEN                           # alle mit versiegelter Grunddatei in fred/
# Reihe -> (erste Spalte, Spalte mit dem Wert), alle, die eine gezählte Fassung liest
REIHEN = {**{n: ("observation_date", n) for n in GRUND_REIHEN}, "DIX": ("date", "dix")}
LUECKE_REIHE = pd.Timedelta(days=5)                      # ein Feiertag neben dem Wochenende sind 4 Tage ohne neuen Wert
LUECKE_FUNDING = pd.Timedelta(days=1)                    # Binance rechnet alle 8 Stunden ab
ZUSATZ = ROOT / "suche" / "VORAB_schatten_modell_breit.yaml"
KEY_Z = "VORAB_schatten_modell_breit sha256 "
EICHUNG = ROOT / "suche" / "VORAB_schatten_eichung.yaml"
KEY_E = "VORAB_schatten_eichung sha256 "
QUELLEN = ROOT / "suche" / "VORAB_schatten_reihen.yaml"
KEY_Q = "VORAB_schatten_reihen sha256 "


def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("VORAB_schatten.yaml passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)


def lade_zusatz(pruefen: bool = True) -> dict:
    """suche/VORAB_schatten_modell_breit.yaml: die 53. Fassung (Kirons Wahl vom 20.11.2026)."""
    text = ZUSATZ.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY_Z) != sha256_text(text):
        raise SystemExit(f"{ZUSATZ.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)


def lade_eichung(pruefen: bool = True) -> dict:
    """suche/VORAB_schatten_eichung.yaml: Kandidat wird nur, wer auch den geeichten Glücksvergleich besteht."""
    text = EICHUNG.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY_E) != sha256_text(text):
        raise SystemExit(f"{EICHUNG.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    return yaml.safe_load(text)["schatten_eichung"]


def lade_quellen(pruefen: bool = True) -> dict:
    """suche/VORAB_schatten_reihen.yaml: woher VIX, VIX3M und US-Zinsen kommen und wie sie zur Grunddatei passen müssen."""
    text = QUELLEN.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY_Q) != sha256_text(text):
        raise SystemExit(f"{QUELLEN.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann laden.")
    return yaml.safe_load(text)["schatten_reihen"]


# ---------------------------------------------------------------------------------------------------------------------
# Die Runden: je Runde ihre versiegelte Datei (Siegel wird geprüft) und ihre Rechnung

def runde(name: str):
    """(lade_vorab(pruefen) -> cfg, rechne) der Runde."""
    if name == "rueckblick":
        return rb.lade_vorab, rb.rechne
    if name == "youtube_runde":
        from suche import youtube_runde as m
        return m.lade_vorab, m.rechne
    if name == "youtube_runde2":
        from suche import youtube_runde2 as m
        return m.lade_vorab, m.rechne
    if name == "notizen_runde":
        from suche import notizen_runde as m
        return m.lade_vorab, m.rechne
    if name in ("grosse_runde", "grosse_runde2", "trade_notizen"):
        from suche import grosse_runde as m
        nr = {"grosse_runde": 1, "grosse_runde2": 2, "trade_notizen": 3}[name]
        return (lambda pruefen=True: m.lade_vorab(nr, pruefen)), m.rechne
    raise KeyError(name)


def fassungen(v: dict, pruefen: bool = True) -> dict[str, dict]:
    """Alle Fassungen aller Runden: "<runde>:<fassung>" -> {runde, fassung, regel, maerkte}."""
    out = {}
    for r in v["schatten"]["runden"]:
        cfg = runde(r)[0](pruefen)
        for n, x in cfg["varianten"].items():
            out[f"{r}:{n}"] = {"runde": r, "fassung": n, "regel": x["regel"], "maerkte": list(x["maerkte"])}
    return out


def zusatz_cfg(z: dict, pruefen: bool = True) -> dict:
    """Die versiegelte Datei der Zusatz-Runde, nur mit den Fassungen aus z (heute modell_breit)."""
    cfg = runde(z["zusatz"]["runde"])[0](pruefen)
    return {**cfg, "varianten": {n: cfg["varianten"][n] for n in z["zusatz"]["fassungen"]}}


def fassungen_zusatz(z: dict, pruefen: bool = True) -> dict[str, dict]:
    r = z["zusatz"]["runde"]
    return {f"{r}:{n}": {"runde": r, "fassung": n, "regel": x["regel"], "maerkte": list(x["maerkte"]), "zusatz": True}
            for n, x in zusatz_cfg(z, pruefen)["varianten"].items()}


def termine_jahre() -> set[int]:
    """Kalenderjahre, für die gold/v2/termine.yaml Termine aller drei Arten (Fed, Inflation, Arbeitsmarkt) hat."""
    from suche import grosse_runde as gr
    kal = gr.kalender()
    jahre = [set(pd.DatetimeIndex(t.astype("datetime64[ns]")).year) for t in kal.values()]
    return set.intersection(*jahre) if jahre else set()


# ---------------------------------------------------------------------------------------------------------------------
# Kennzahlen, Vorteil-Test, Holm, Stufe

def _pf(r: np.ndarray) -> float | None:
    g, v = float(r[r > 0].sum()), float(-r[r < 0].sum())
    return None if v == 0 else g / v


def _ab(pf: float | None, mindestens: float) -> bool:
    return pf is None or pf >= mindestens          # ohne Verlust-Trade gilt der Gewinnfaktor als hoch


def p_vorzeichen(r: np.ndarray, laeufe: int, saat: int) -> float:
    """Einseitig: Anteil der Läufe mit zufälligem Vorzeichen je Trade, deren Summe mindestens so groß ist wie die echte."""
    r = np.asarray(r, float)
    if len(r) == 0:
        return 1.0
    rng = np.random.default_rng(saat)
    echt = float(r.sum())
    groesser = 0
    for k in range(0, laeufe, 1000):
        n = min(1000, laeufe - k)
        s = rng.choice(np.array([-1.0, 1.0]), size=(n, len(r)))
        groesser += int(((s * np.abs(r)).sum(axis=1) >= echt - 1e-12).sum())
    return (1 + groesser) / (laeufe + 1)


def holm(p: dict[str, float], alpha: float) -> set[str]:
    """Holm über alle Fassungen: die kleinsten p der Reihe nach gegen alpha / (m - i), bis eine scheitert."""
    m, ok = len(p), set()
    for i, (n, x) in enumerate(sorted(p.items(), key=lambda kv: (kv[1], kv[0]))):
        if x > alpha / (m - i):
            break
        ok.add(n)
    return ok


def kennzahlen(w: pd.DataFrame, bis: str) -> dict:
    """w: Vorwärts-Trades einer Fassung, nach Ausstieg sortiert."""
    r, rr = w["R"].to_numpy(float), w["R_robust"].to_numpy(float)
    if not len(r):
        return {"trades": 0, "summe_R": 0.0, "gewinnfaktor": None, "gewinnfaktor_robust": None}
    aus = pd.to_datetime(w["aus_utc"])
    erst = pd.to_datetime(w["ein_utc"]).min()
    ende = pd.Timestamp(bis)
    letzte = r[aus.to_numpy() >= (ende - pd.Timedelta(days=61)).to_datetime64()]
    neu = r[len(r) // 2:]
    rund = lambda x, n=2: None if x is None else round(float(x), n)            # noqa: E731
    return {"trades": int(len(r)), "summe_R": rund(r.sum()), "R_je_trade": rund(r.mean(), 3),
            "gewinnfaktor": rund(_pf(r)), "gewinnfaktor_robust": rund(_pf(rr)), "treffer": rund((r > 0).mean()),
            "erster_trade": str(erst)[:16], "tage": int((ende - erst.normalize()).days),
            "letzte_61_tage_R": rund(letzte.sum()), "neuere_haelfte_gewinnfaktor": rund(_pf(neu))}


def stufe(e: dict, s: dict, holm_ok: bool) -> str:
    n, pf, rob = e["trades"], e.get("gewinnfaktor"), e.get("gewinnfaktor_robust")
    k, f, w = s["kandidat"], s["fruehzeichen"], s["schwach"]
    if (n >= k["trades"] and e["tage"] >= k["tage"] and _ab(pf, k["gewinnfaktor"]) and _ab(rob, k["gewinnfaktor_robust"])
            and e["letzte_61_tage_R"] > k["letzte_summe_r_ueber"]
            and _ab(e["neuere_haelfte_gewinnfaktor"], k["neuere_haelfte_gewinnfaktor"]) and holm_ok):
        return "kandidat"
    if n >= f["trades"] and _ab(pf, f["gewinnfaktor"]) and _ab(rob, f["gewinnfaktor_robust"]) and e["summe_R"] > f["summe_r_ueber"]:
        return "fruehzeichen"
    if n >= w["trades"] and pf is not None and pf < w["gewinnfaktor_unter"]:
        return "schwach"
    return "zaehlt"


def alte_trades(alle: dict[str, dict], pruefsummen: dict[str, str]) -> dict[str, pd.DataFrame]:
    """Je Fassung ihre Trades aus dem eigenen Rückblick (Spalten ein_utc und R). Die Dateien müssen zu den Prüfsummen
    passen."""
    out = {}
    for r in sorted({e["runde"] for e in alle.values()}):
        datei = ROOT / "suche" / f"ergebnis_{r}_trades.csv.gz"
        if hashlib.sha256(datei.read_bytes()).hexdigest() != pruefsummen[r]:
            raise SystemExit(f"{datei.name} passt nicht zur Prüfsumme in {EICHUNG.name}.")
        df = pd.read_csv(datei, usecols=["variante", "ein_utc", "R"])
        for n, e in alle.items():
            if e["runde"] == r:
                out[n] = df[df["variante"].astype(str) == e["fassung"]]
    return out


def eiche(erg: dict[str, dict], vorwaerts: dict[str, np.ndarray], reihe: list[tuple[int, str]], eich: dict,
          alte: dict[str, pd.DataFrame]) -> None:
    """Schreibt je Fassung p_geeicht, holm_geeicht und geeicht_ok (darf Kandidat werden). Fassungen mit seltenen großen
    Verlusten bekommen dazu die erwartete und die gesehene Zahl dieser Verluste."""
    g = eich["seltene_grosse_verluste"]
    for i, n in reihe:
        e, a = erg[n], alte[n].sort_values("ein_utc", kind="stable")
        r = a["R"].to_numpy(float)
        genug = e["trades"] >= eich["ab_trades"] and len(r) >= eich["ab_alten_trades"]
        e["p_geeicht"] = 1.0 if not genug else round(bk.p_geeicht(
            float(vorwaerts[n].sum()), e["trades"], r, list(a["ein_utc"].astype(str).str[:10]), eich["welten"],
            eich["saat"] + i), 5)
        if len(r) > 2 and float(pd.Series(r).skew()) < g["schiefe_unter"]:
            e["grosse_verluste"] = {"erwartet": round(float((r <= -g["verlust_ab_r"]).mean()) * e["trades"], 1),
                                    "gesehen": int((vorwaerts[n] <= -g["verlust_ab_r"]).sum())}
    ok = holm({n: e["p_geeicht"] for n, e in erg.items()}, eich["holm_alpha"])
    for n, e in erg.items():
        e["holm_geeicht"] = n in ok
        e["geeicht_ok"] = n in ok and "grosse_verluste" not in e


def bewerte(trades: pd.DataFrame, alle: dict[str, dict], v: dict, bis: str,
            zusatz: dict[str, dict] | None = None, eich: dict | None = None,
            alte: dict[str, pd.DataFrame] | None = None) -> dict[str, dict]:
    """Je Fassung Kennzahlen, p, Holm und Stufe. trades mit Spalte "fassung". Die Fassungen aus zusatz bekommen ihre
    Saat nach den alten (saat plus 52 und weiter), Holm läuft über alle zusammen. Mit eich (VORAB_schatten_eichung.yaml)
    und den alten Trades wird Kandidat nur, wer auch den geeichten Vergleich besteht, sonst heißt die Stufe glueck_moeglich."""
    s = v["schatten"]
    t = s["test_vorteil"]
    erg, p, r_je = {}, {}, {}
    reihe = list(enumerate(sorted(alle))) + [(len(alle) + j, n) for j, n in enumerate(sorted(zusatz or {}))]
    alle = {**alle, **(zusatz or {})}
    for i, n in reihe:
        w = trades[trades["fassung"] == n].sort_values(["aus_utc", "ein_utc"]) if len(trades) else trades
        e = {**alle[n], **kennzahlen(w, bis)}
        r_je[n] = w["R"].to_numpy(float) if len(w) else np.array([])
        p[n] = e["p"] = round(p_vorzeichen(r_je[n], t["laeufe"], t["saat"] + i), 5)
        erg[n] = e
    ok = holm(p, s["stufen"]["kandidat"]["holm_alpha"])
    if eich:
        eiche(erg, r_je, reihe, eich, alte if alte is not None else alte_trades(alle, eich["pruefsummen"]))
    for n, e in erg.items():
        e["holm"] = n in ok
        e["stufe"] = stufe(e, s["stufen"], e["holm"])
        if e["stufe"] == "kandidat" and not e.get("geeicht_ok", True):
            e["stufe"] = "glueck_moeglich"
        gv = e.get("grosse_verluste")
        if gv and e["trades"]:
            ab_r, erwartet = (f"{x:.1f}".replace(".", ",") for x in (eich["seltene_grosse_verluste"]["verlust_ab_r"], gv["erwartet"]))
            e["hinweis"] = (f"verdient meist wenig und verliert selten viel. Verluste ab {ab_r} R waren {erwartet} zu "
                            f"erwarten, gekommen sind {gv['gesehen']}. Diese Fassung bekommt keine Karte")
    return erg


# ---------------------------------------------------------------------------------------------------------------------
# Zählen

@contextlib.contextmanager
def fremde_reihen(arbeit: pathlib.Path):
    """In diesem Block lesen die Runden VIX, Zinsen, DIX und Funding aus dem Arbeitsordner (baue_arbeit), danach wieder
    aus den festen Dateien ihrer Tests. Was im Arbeitsordner fehlt, kommt weiter von dort."""
    from suche import grosse_runde as gr
    alt = gr.FRED, gr.FUNDING, dict(gr.FREMD)
    if (arbeit / "DIX.csv").exists():
        gr.FREMD["DIX"] = (arbeit / "DIX.csv", gr.FREMD["DIX"][1])
    if (arbeit / "fred").exists():
        gr.FRED = arbeit / "fred"
    if (arbeit / "funding").exists():
        gr.FUNDING = arbeit / "funding"
    gr.fred.cache_clear()
    gr.funding.cache_clear()
    try:
        yield gr
    finally:
        gr.FRED, gr.FUNDING = alt[:2]
        gr.FREMD.clear()
        gr.FREMD.update(alt[2])
        gr.fred.cache_clear()
        gr.funding.cache_clear()


def pruefe_reihen(arbeit: pathlib.Path, ab: str) -> dict[str, str]:
    """Bricht ab, wenn eine fremde Reihe vom Zählbeginn bis zur letzten Kerze eine zu große Lücke hat, auch am Ende. Ohne
    diese Prüfung zählt eine Fassung ohne Warnung null oder falsche Trades. Gibt je Reihe den letzten Tag zurück."""
    from suche import youtube_runde as yr
    kerzen = {p.stem: pd.Timestamp(np.load(p)["t"].max()) for p in arbeit.glob("*.npz")}
    if not kerzen:
        raise SystemExit(f"Keine Kerzen in {arbeit}. Erst den Arbeitsordner bauen (daten), dann zählen.")
    letzte, fehler = {}, []

    def pruefe(name: str, tage: np.ndarray, ende: pd.Timestamp, erlaubt: pd.Timedelta) -> None:
        t = pd.DatetimeIndex(tage.astype("datetime64[ns]"))
        t = t[t <= ende]
        letzte[name] = t[-1].date().isoformat() if len(t) else "nie"
        t = t[t >= pd.Timestamp(ab) - pd.Timedelta(days=10)].append(pd.DatetimeIndex([ende]))
        abstand = t[1:] - t[:-1]
        if not len(abstand) or t[0] > pd.Timestamp(ab):
            fehler.append(f"{name} hat keinen Wert vor dem {ab}, letzter Tag {letzte[name]}")
        elif abstand.max() > erlaubt:
            i = int(np.argmax(abstand))
            fehler.append(f"{name} hat keinen Wert zwischen {t[i].date()} und {t[i + 1].date()}")

    with fremde_reihen(arbeit) as gr:
        for n in REIHEN:
            if (arbeit / "DIX.csv" if n == "DIX" else arbeit / "fred" / f"{n}.csv").exists():
                pruefe(n, gr.fred(n)[0], max(kerzen.values()).normalize(), LUECKE_REIHE)
            else:
                fehler.append(f"{n} fehlt im Arbeitsordner")
        for sym, (binance, _epic) in yr.KRYPTO.items():
            if sym not in kerzen:
                continue
            if list((arbeit / "funding").glob(f"{binance}-fundingRate-*.zip")):
                pruefe(f"{binance} Funding", gr.funding(binance)[0], kerzen[sym], LUECKE_FUNDING)
            else:
                fehler.append(f"{binance} Funding fehlt im Arbeitsordner")
    if fehler:
        raise SystemExit("Nicht gezählt, fremde Reihen sind unvollständig: " + ". ".join(fehler)
                         + ". Erst nachladen und daten, dann zaehlen.")
    return letzte


def zaehle(arbeit: pathlib.Path, v: dict, ab: str, bis: str | None = None, pruefen: bool = True,
           z: dict | None = None, eich: dict | None = None) -> tuple[dict, pd.DataFrame, str]:
    """Alle Fassungen von ab bis zur letzten Kerze (oder bis). Nur Trades, die vor der letzten Kerze ihres Markts
    geschlossen sind. Mit z (suche/VORAB_schatten_modell_breit.yaml) auch die Zusatz-Fassung. Gibt (Bewertung, Trades,
    letzter Tag) zurück."""
    with fremde_reihen(arbeit):
        return _zaehle(arbeit, v, ab, bis, pruefen, z, eich)


def _zaehle(arbeit: pathlib.Path, v: dict, ab: str, bis: str | None, pruefen: bool, z: dict | None,
            eich: dict | None) -> tuple[dict, pd.DataFrame, str]:
    alle = fassungen(v, pruefen)
    soll = v["schatten"]["fassungen"]
    if len(alle) != soll:
        raise SystemExit(f"{len(alle)} Fassungen gefunden, festgelegt sind {soll}.")
    zus = fassungen_zusatz(z, pruefen) if z else {}
    if z and len(alle) + len(zus) != z["fassungen_gesamt"]:
        raise SystemExit(f"{len(alle) + len(zus)} Fassungen gefunden, festgelegt sind {z['fassungen_gesamt']}.")
    runden = [(r, None) for r in v["schatten"]["runden"]] + ([(z["zusatz"]["runde"], zusatz_cfg(z, pruefen))] if z else [])
    hinweis: dict[str, str] = {}
    teile, letzte = [], []
    for r, cfg in runden:
        lade, rechne = runde(r)
        cfg = cfg if cfg is not None else lade(pruefen)
        maerkte = sorted({m for x in cfg["varianten"].values() for m in x["maerkte"]})
        ende = {m: pd.Timestamp(np.load(arbeit / f"{m}.npz")["t"].max()) for m in maerkte}
        if bis is not None:
            ende = {m: min(e, pd.Timestamp(bis) + pd.Timedelta(hours=23, minutes=59)) for m, e in ende.items()}
        bis_r = max(ende.values()).date().isoformat()
        letzte.append(bis_r)
        if bis_r < ab:
            continue
        mitte = (pd.Timestamp(ab) + (pd.Timestamp(bis_r) - pd.Timestamp(ab)) / 2).date().isoformat()
        _, tr = rechne(arbeit, cfg, None if bis is None else f"{bis}T23:59", (ab, bis_r), mitte, mit_zwillingen=False)
        if tr.empty:
            continue
        tr = tr[pd.to_datetime(tr["ein_utc"]) >= pd.Timestamp(ab)]
        offen = pd.to_datetime(tr["aus_utc"]).to_numpy() >= tr["markt"].map(ende).to_numpy(dtype="datetime64[ns]")
        tr = tr[~offen].copy()                           # noch offen oder am Datenende geschlossen: zählt später
        tr["fassung"] = r + ":" + tr["variante"].astype(str)
        if z and r == z["zusatz"]["runde"]:              # ohne Termine für das Jahr sähe das Modell Fed-Tage als normal
            ok = pd.to_datetime(tr["ein_utc"]).dt.year.isin(termine_jahre())
            for n, k in tr[~ok]["fassung"].value_counts().items():
                hinweis[n] = f"{k} Trades nicht gezählt, gold/v2/termine.yaml hat für ihr Jahr nicht alle Termine"
            tr = tr[ok]
        teile.append(tr)
    trades = pd.concat(teile, ignore_index=True) if teile else pd.DataFrame(
        columns=["fassung", "variante", "markt", "ein_utc", "aus_utc", "richtung", "R", "R_robust"])
    bis_alle = min(letzte) if letzte else ab
    erg = bewerte(trades, alle, v, bis_alle, zus, eich)
    for n, h in hinweis.items():
        erg[n]["hinweis"] = ". ".join(x for x in (erg[n].get("hinweis"), h) if x)
    return erg, trades, bis_alle


def bericht(erg: dict, bis: str, ab: str) -> str:
    st = pd.Series([e["stufe"] for e in erg.values()]).value_counts().to_dict()
    n = sum(e["trades"] for e in erg.values())
    geeicht = (", auch mit dem geeichten Glücksvergleich (suche/VORAB_schatten_eichung.yaml)"
               if any("p_geeicht" in e for e in erg.values()) else "")
    zeilen = [f"# Schatten-Labor, Stand {bis}", "",
              f"{len(erg)} Fassungen aus den versiegelten Runden werden ohne Order vorwärts gezählt, ab {ab}. "
              f"Bisher {n} geschlossene Vorwärts-Trades. Kandidaten {st.get('kandidat', 0)}, Glück möglich "
              f"{st.get('glueck_moeglich', 0)}, Frühzeichen "
              f"{st.get('fruehzeichen', 0)}, schwach {st.get('schwach', 0)}, noch zu wenige Trades {st.get('zaehlt', 0)}.",
              "", "Kandidat heißt 100 Trades, 61 Tage, Gewinnfaktor ab 1,3 und Holm über alle Fassungen bestanden"
              + geeicht + ". Dann kommt eine Karte an Kiron. Ein Bot entsteht nur über einen PR (suche/VORAB_schatten.yaml).", "",
              "| Fassung | Regel | Trades | Summe R | Gewinnfaktor | mit 1,5-fachen Kosten | p | Stufe |",
              "|---|---|---|---|---|---|---|---|"]
    fmt = lambda x: "–" if x is None else f"{x:.2f}".replace(".", ",")         # noqa: E731
    rang = {"kandidat": 0, "glueck_moeglich": 1, "fruehzeichen": 2, "zaehlt": 3, "schwach": 4}
    wort = {"kandidat": "Kandidat", "glueck_moeglich": "Glück möglich, keine Karte", "fruehzeichen": "Frühzeichen",
            "zaehlt": "zählt weiter", "schwach": "schwach"}
    for n, e in sorted(erg.items(), key=lambda kv: (rang[kv[1]["stufe"]], -(kv[1].get("summe_R") or 0), kv[0])):
        zeilen.append(f"| {n} | {e['regel']} | {e['trades']} | {fmt(e.get('summe_R'))} | {fmt(e.get('gewinnfaktor'))} | "
                      f"{fmt(e.get('gewinnfaktor_robust'))} | {e['p']:.4f} | {wort[e['stufe']]} |".replace(f"{e['p']:.4f}", f"{e['p']:.4f}".replace(".", ",")))
    hinweise = [f"- {n}: {e['hinweis']}" for n, e in sorted(erg.items()) if e.get("hinweis")]
    if hinweise:
        zeilen += ["", "Hinweise", "", *hinweise]
    return "\n".join(zeilen) + "\n"


def schreibe(erg: dict, trades: pd.DataFrame, bis: str, ab: str, ziel: pathlib.Path, kopf: dict) -> None:
    ziel.with_suffix(".json").write_text(json.dumps({**kopf, "zaehlt_ab": ab, "bis": bis, "fassungen": erg},
                                                    ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    ziel.with_suffix(".md").write_text(bericht(erg, bis, ab), encoding="utf-8")
    spalten = [c for c in ["fassung", "markt", "ein_utc", "aus_utc", "richtung", "R", "R_robust"] if c in trades.columns]
    with gzip.open(ziel.parent / (ziel.name + "_trades.csv.gz"), "wt", encoding="utf-8") as f:
        trades[spalten].sort_values(["fassung", "ein_utc"]).to_csv(f, index=False)


# ---------------------------------------------------------------------------------------------------------------------
# Daten: neuen Monat holen (neue Dateien, nie überschreiben) und den Arbeitsordner bauen

def monat_vollstaendig(letzte: str | pd.Timestamp | None, monat: str, puffer_tage: int = 3) -> bool:
    """True, wenn die letzte Kerze höchstens puffer_tage vor dem Monatsende liegt. HistData liefert den Vormonat
    anfangs nur zum Teil (am 04.12.2026 endete der November am 13.11.), ein Teilmonat zählt nicht als geladen."""
    if letzte is None:
        return False
    ende = pd.Timestamp(monat + "-01") + pd.offsets.MonthEnd(0)
    return pd.Timestamp(letzte).normalize() >= ende - pd.Timedelta(days=puffer_tage)


def _letzte_kerze(datei: pathlib.Path) -> str | None:
    try:
        u = pd.read_csv(datei, usecols=["utc"])["utc"]
        return str(u.iloc[-1]) if len(u) else None
    except Exception:                                    # noqa: BLE001 - kaputte Datei gilt als nicht geladen
        return None


def _letzter_wert(quelle, spalte: str) -> str | None:
    """Letzter Tag einer fremden Reihe, an dem sie wirklich einen Wert hat (die Grunddateien haben Feiertage als leere Zeile)."""
    try:
        df = pd.read_csv(quelle)
        da = df[pd.to_numeric(df[spalte], errors="coerce").notna()]
        return str(da.iloc[-1, 0]) if len(da) else None
    except Exception:                                    # noqa: BLE001 - kaputte Datei gilt als nicht geladen
        return None


def _als_reihe(n: str, tage: pd.Series, werte: pd.Series) -> pd.DataFrame:
    """Im Format der Grunddateien in fred/ (observation_date als Text, NAME), nach Tag geordnet, ohne leere Werte."""
    df = pd.DataFrame({"observation_date": pd.to_datetime(tage, format="%m/%d/%Y").dt.strftime("%Y-%m-%d"),
                       n: pd.to_numeric(werte, errors="coerce")}).dropna()
    return df.drop_duplicates("observation_date", keep="last").sort_values("observation_date").reset_index(drop=True)


def hole_vol(s, n: str, q: dict) -> pd.DataFrame | None:
    """VIX oder VIX3M aus der öffentlichen Datei von Cboe. None, wenn die Seite nicht liefert, was sie soll."""
    r = s.get(q["cboe"]["adresse"].format(name=q["cboe"]["reihen"][n]), timeout=60)
    if not r.ok or not r.text.startswith("DATE,"):
        return None
    df = pd.read_csv(io.StringIO(r.text))
    return _als_reihe(n, df["DATE"], df["CLOSE"])


def hole_zins(s, n: str, q: dict, monat: str) -> pd.DataFrame | None:
    """Eine Rendite aus den Jahresdateien des US-Finanzministeriums, vom Jahr der Grunddatei bis zum Monat. Im Januar gibt
    es die Datei des neuen Jahres erst ab der ersten Veröffentlichung, dann zählt der Dezember ohne sie."""
    jahr, mon = (int(x) for x in monat.split("-"))
    datei, spalte = q["finanzministerium"]["reihen"][n]
    teile = []
    for j in range(q["finanzministerium"]["ab_jahr"], jahr + 1 + (mon == 12)):
        r = s.get(q["finanzministerium"]["adresse"].format(datei=datei, jahr=j), timeout=60)
        if r.ok and r.text.startswith("Date,"):
            teile.append(pd.read_csv(io.StringIO(r.text)))
        elif j <= jahr:                                  # ein fehlendes altes Jahr wäre eine Lücke
            return None
    df = pd.concat(teile, ignore_index=True)
    return _als_reihe(n, df["Date"], df[spalte])


def nachladen(kurs: pathlib.Path, monat: str) -> list[str]:
    import requests

    from suche import daten as hd
    from suche import rueckblick_daten as rd
    from suche import youtube_runde as yr
    q = lade_quellen(pruefen=True)
    jahr, mon = (int(x) for x in monat.split("-"))
    (kurs / "monate").mkdir(parents=True, exist_ok=True)
    s, out = requests.Session(), []
    for sym in rd.MAERKTE:
        ziel = kurs / "monate" / f"{sym}_5min_{monat}.csv.gz"
        if not (kurs / f"{sym}_5min.csv.gz").exists():
            continue
        if ziel.exists() and monat_vollstaendig(_letzte_kerze(ziel), monat):
            continue
        blob = hd.fetch(s, sym, jahr, mon)
        if blob is None:
            out.append(f"{sym} {monat}: bei HistData noch nicht da")
            continue
        bars = hd.to_bars(hd.parse_zip(blob), "5min")
        letzte = str(bars.index.max()) if len(bars) else None
        if not monat_vollstaendig(letzte, monat):          # Teilmonat nicht speichern, ein späterer Lauf holt ihn ganz
            out.append(f"{sym} {monat}: bei HistData erst bis {letzte}, nicht gespeichert")
            continue
        bars.to_csv(ziel, index_label="utc", compression="gzip")   # ersetzt höchstens einen früheren Teilmonat
        out.append(f"{sym} {monat}: geladen bis {letzte}")
    roh = kurs / "krypto" / "roh"
    for binance, _epic in yr.KRYPTO.values():
        ziel = roh / f"{binance}-5m-{monat}.zip"
        if ziel.exists() or not roh.exists():
            continue
        r = s.get(BINANCE.format(s=binance, m=monat), timeout=120)
        if r.ok and r.content[:2] == b"PK":
            ziel.write_bytes(r.content)
            out.append(f"{binance} {monat}: geladen")
        else:
            out.append(f"{binance} {monat}: bei Binance noch nicht da")
    for binance, _epic in yr.KRYPTO.values():            # Funding, neue Monate nie nach krypto/funding (Prüfsumme im Siegel)
        ziel = kurs / "monate" / f"{binance}-fundingRate-{monat}.zip"
        if ziel.exists() or not roh.exists() or (kurs / "krypto" / "funding" / ziel.name).exists():
            continue
        r = s.get(FUNDING.format(s=binance, m=monat), timeout=120)
        if r.ok and r.content[:2] == b"PK":
            ziel.write_bytes(r.content)
            out.append(f"{binance} Funding {monat}: geladen")
        else:
            out.append(f"{binance} Funding {monat}: bei Binance noch nicht da")
    for n in (*ZINS_REIHEN, "DIX"):                      # jeder neue Stand als neue Datei. VIX und VIX3M holt erst "daten"
        erste, spalte = REIHEN[n]
        ziel = kurs / "monate" / f"{n}_{monat}.csv"
        if ziel.exists() and monat_vollstaendig(_letzter_wert(ziel, spalte), monat, 0):
            continue
        if n == "DIX":
            r = s.get(DIX_URL, timeout=120)
            text = r.text if r.ok and r.text.startswith(erste + ",") else ""
        else:
            df = hole_zins(s, n, q, monat)
            text = "" if df is None else df.to_csv(index=False)
        letzter = _letzter_wert(io.StringIO(text), spalte)
        if letzter is None:
            out.append(f"{n} {monat}: nicht geladen")
        elif not monat_vollstaendig(letzter, monat, 4):
            out.append(f"{n} {monat}: erst bis {letzter}, nicht gespeichert")
        else:
            ziel.write_text(text, encoding="utf-8")
            out.append(f"{n} {monat}: geladen bis {letzter}")
    return out


def _baue_grund_reihen(kurs: pathlib.Path, arbeit: pathlib.Path) -> list[dict]:
    """VIX, VIX3M und Zinsen: Die Grunddatei gilt, wie sie versiegelt ist, dazu nur neuere Tage aus der neuen Quelle. Passt
    die neue Quelle auf den gemeinsamen Tagen nicht zur Grunddatei, bricht der Bau ab (suche/VORAB_schatten_reihen.yaml)."""
    import requests
    q, s, out = lade_quellen(pruefen=True), requests.Session(), []
    for n in GRUND_REIHEN:
        basis, ziel = kurs / "fred" / f"{n}.csv", arbeit / "fred" / f"{n}.csv"
        if not basis.exists():
            continue
        ziel.unlink(missing_ok=True)                     # nie mit dem Stand eines früheren Laufs weiterrechnen
        monate = sorted((kurs / "monate").glob(f"{n}_*.csv"))
        if n in VOL_REIHEN:
            herkunft, neu = "Cboe, frisch gelesen", hole_vol(s, n, q)
        else:
            herkunft, neu = (monate[-1].name, pd.read_csv(monate[-1])) if monate else ("", None)
        if neu is None:                                  # dann fehlt die Reihe im Arbeitsordner, und "zaehlen" bricht ab
            out.append({n: "keine neuen Werte bekommen, die Reihe fehlt im Arbeitsordner"})
            continue
        df = pd.read_csv(basis, dtype=str)               # als Text, damit jeder alte Wert Zeichen für Zeichen bleibt
        beide = df.astype({n: float}).merge(neu, on="observation_date", suffixes=("", "_neu")).dropna()
        anders = int((~np.isclose(beide[n], beide[f"{n}_neu"], atol=q["abgleich"]["gleich_bis"])).sum())
        if len(beide) < q["abgleich"]["tage_mindestens"] or anders > q["abgleich"]["anders_hoechstens"] * len(beide):
            raise SystemExit(f"{n}: die neue Quelle passt nicht zur versiegelten Grunddatei, {anders} von {len(beide)} "
                             "gemeinsamen Tagen sind anders. Nicht zählen (suche/VORAB_schatten_reihen.yaml).")
        ziel.parent.mkdir(exist_ok=True)
        pd.concat([df, neu[neu["observation_date"] > df["observation_date"].iloc[-1]]]).to_csv(ziel, index=False)
        out.append({n: herkunft, "bis": _letzter_wert(ziel, n), "gemeinsame Tage": len(beide), "davon anders": anders})
    return out


def baue_arbeit(kurs: pathlib.Path, arbeit: pathlib.Path) -> list[dict]:
    """Grunddatei plus alle Monatsdateien je Markt zusammen, dann genau dieselbe Umrechnung wie in den Tests."""
    from suche import rueckblick_daten as rd
    from suche import youtube_runde as yr
    if any(o.resolve() in (arbeit.resolve(), *arbeit.resolve().parents) for o in (kurs, ROOT)):
        raise SystemExit("Der Arbeitsordner enthält Werte von Cboe, die nicht aufgehoben werden. Er darf darum nicht im "
                         "Kursordner und nicht im Repo liegen.")
    arbeit.mkdir(parents=True, exist_ok=True)
    out = []
    alt = rd.DATEN, yr.KRYPTO_ROH
    with tempfile.TemporaryDirectory() as tmp:
        try:
            for sym in rd.MAERKTE:
                basis = kurs / f"{sym}_5min.csv.gz"
                if not basis.exists():
                    continue
                monate = sorted((kurs / "monate").glob(f"{sym}_5min_*.csv.gz"))
                rd.DATEN = kurs
                if monate:                               # nur dann zusammenfügen, die Grunddatei bleibt, wie sie ist
                    teile = [pd.read_csv(x, index_col=0, parse_dates=True) for x in [basis, *monate]]
                    df = pd.concat(teile)
                    df = df[~df.index.duplicated(keep="last")].sort_index()
                    df.to_csv(pathlib.Path(tmp) / basis.name, index_label="utc", compression="gzip")
                    rd.DATEN = pathlib.Path(tmp)
                out.append(rd.baue(sym, arbeit))
            yr.KRYPTO_ROH = kurs / "krypto" / "roh"
            if yr.KRYPTO_ROH.exists():
                for sym in yr.KRYPTO:
                    out.append(yr.baue_krypto(sym, arbeit))
        finally:
            rd.DATEN, yr.KRYPTO_ROH = alt
    out += _baue_grund_reihen(kurs, arbeit)
    zips = [*(kurs / "krypto" / "funding").glob("*.zip"), *(kurs / "monate").glob("*-fundingRate-*.zip")]
    if zips:
        (arbeit / "funding").mkdir(exist_ok=True)
        for x in zips:
            (arbeit / "funding" / x.name).write_bytes(x.read_bytes())
        out.append({"Funding": max(x.name for x in zips), "Dateien": len(zips)})
    dix = sorted((kurs / "monate").glob("DIX_*.csv"))
    if dix:                                              # der neueste Stand zählt, die Grunddatei bleibt, wie sie ist
        (arbeit / "DIX.csv").write_text(dix[-1].read_text(encoding="utf-8"), encoding="utf-8")
        out.append({"DIX": dix[-1].name})
    return out


# ---------------------------------------------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        datei, key = (QUELLEN, KEY_Q) if argv[1:] == ["reihen"] else (VORAB, KEY)
        zeile = key + sha256_text(datei.read_text(encoding="utf-8"))
        journal_add(zeile)
        print(zeile)
        return 0
    if len(argv) >= 3 and argv[0] == "nachladen":
        for z in nachladen(pathlib.Path(argv[1]), argv[2]):
            print(z, flush=True)
        return 0
    if len(argv) == 3 and argv[0] == "daten":
        for z in baue_arbeit(pathlib.Path(argv[1]), pathlib.Path(argv[2])):
            print(z, flush=True)
        return 0
    if len(argv) == 2 and argv[0] == "zaehlen":
        v = lade_vorab(pruefen=True)
        z, eich = lade_zusatz(pruefen=True), lade_eichung(pruefen=True)
        lade_quellen(pruefen=True)
        ab = v["schatten"]["zaehlt_ab"]
        reihen = pruefe_reihen(pathlib.Path(argv[1]), ab)      # nie mit stehen gebliebenen Reihen zählen
        erg, tr, bis = zaehle(pathlib.Path(argv[1]), v, ab, z=z, eich=eich)
        kopf = {"modus": "Vorwärts-Zählung", "vorab_sha256": sha256_text(VORAB.read_text(encoding="utf-8")),
                "zusatz_sha256": sha256_text(ZUSATZ.read_text(encoding="utf-8")),
                "eichung_sha256": sha256_text(EICHUNG.read_text(encoding="utf-8")),
                "reihen_sha256": sha256_text(QUELLEN.read_text(encoding="utf-8")), "fremde_reihen_bis": reihen}
        schreibe(erg, tr, bis, ab, ERGEBNIS, kopf)
        st = pd.Series([e["stufe"] for e in erg.values()]).value_counts().to_dict()
        journal_add(f"schatten zählung bis {bis}: {len(erg)} Fassungen, {len(tr)} Trades, Stufen "
                    + ", ".join(f"{k} {v}" for k, v in sorted(st.items())))
        print(bericht(erg, bis, ab))
        return 0
    if len(argv) == 4 and argv[0] == "probelauf":
        v = lade_vorab(pruefen=False)
        erg, tr, bis = zaehle(pathlib.Path(argv[1]), v, argv[2], argv[3], pruefen=False, z=lade_zusatz(pruefen=False),
                              eich=lade_eichung(pruefen=False))
        ziel = pathlib.Path(argv[1]) / "probelauf_schatten"
        schreibe(erg, tr, bis, argv[2], ziel, {"modus": "Probelauf auf alten Kerzen, kein Ergebnis"})
        print(bericht(erg, bis, argv[2]))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
