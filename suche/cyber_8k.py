"""Short nach einem gemeldeten Hackerangriff (8-K mit Cyber-Vorfall), Prüfung vom 17.12.2026.

Anlass: Kirons TikTok von Neal K. Shah (17.12.2026) über Hackerangriffe auf US-Finanzfirmen. Beispiel Principal
Financial: Angriff ab 02.12.2026, Aktie vom 09. bis 11.12.2026 rund 17 % tiefer. Die Frage: Fallen US-Aktien in den
Wochen NACH der Pflichtmeldung eines Hackerangriffs bei der SEC weiter, gemessen gegen den Markt (SPY)?

Regeln: suche/VORAB_cyber_8k.yaml, versiegelt im Protokoll, bevor ein Kurs nach einer dieser Meldungen angesehen wurde.
Die Liste der Meldungen (suche/cyber_8k_ereignisse.json) entsteht ohne Kurse und steht mit Prüfsumme in der Regeldatei.
Die Rechnung folgt dem Test "Short nach Spätmeldung" (portfolio-manager welt/VORAB_forensik_spaetmeldung.yaml), aus dem
der Demo-Bot spaetmelder-short wurde.

Aufruf:
    python -m suche.cyber_8k ereignisse            baut die Liste der Meldungen aus der SEC-Volltextsuche (ohne Kurse)
    python -m suche.cyber_8k --festlegen           schreibt die Prüfsumme der Regeldatei ins Protokoll
    python -m suche.cyber_8k probelauf <Saat>      ganze Rechnung auf erfundenen Kursen ohne Vorteil (Programmprüfung)
    python -m suche.cyber_8k rechnen <Arbeit>      die Rechnung (nur mit passender Prüfsumme), Kurse von Yahoo
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import sys
import time
import urllib.parse
import urllib.request
import zlib

import numpy as np
import yaml

from suche.runde1 import journal_add, journal_lines, last_value, sha256_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_cyber_8k.yaml"
EREIGNISSE = ROOT / "suche" / "cyber_8k_ereignisse.json"
ERGEBNIS = ROOT / "suche" / "ergebnis_cyber_8k"
KEY = "VORAB_cyber_8k sha256 "
UA = {"User-Agent": "demo-bots research script admin@example.org"}
EFTS = "https://efts.sec.gov/LATEST/search-index?"
TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"
BOERSEN = {"Nasdaq", "NYSE", "NYSE American", "CBOE"}
ERLAUBT = {"1.05", "7.01", "8.01", "9.01"}


# ---------------------------------------------------------------------------------------------------------------------
# Meldungen (ohne Kurse)

def _hole_json(url: str, versuche: int = 5) -> dict:
    for k in range(versuche):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as fehler:                                   # noqa: BLE001
            if k == versuche - 1:
                raise
            print(f"  nochmal ({fehler})", file=sys.stderr)
            time.sleep(3 * (k + 1))
    raise RuntimeError("unerreichbar")


def suche_volltext(phrase: str, von: str, bis: str) -> list[dict]:
    """Alle Treffer der SEC-Volltextsuche für 8-K in [von, bis], Jahr für Jahr (die Suche liefert höchstens 10.000)."""
    treffer: list[dict] = []
    for jahr in range(int(von[:4]), int(bis[:4]) + 1):
        a, b = max(von, f"{jahr}-01-01"), min(bis, f"{jahr}-12-31")
        start = 0
        while True:
            p = {"q": f'"{phrase}"', "forms": "8-K", "dateRange": "custom", "startdt": a, "enddt": b, "from": start}
            d = _hole_json(EFTS + urllib.parse.urlencode(p))
            h = d["hits"]["hits"]
            treffer += [x["_source"] for x in h]
            start += len(h)
            if not h or start >= d["hits"]["total"]["value"]:
                break
            time.sleep(0.3)
    return treffer


def waehle_meldungen(treffer: list[dict], regel: dict) -> list[dict]:
    """Regel der Datei: Erstmeldung (8-K, nicht 8-K/A), Punkte nur aus ERLAUBT, mit 1.05 oder (8.01, Fundstelle im
    Hauptdokument). Je Firma zählt die erste Meldung in 365 Kalendertagen."""
    je_meldung: dict[str, dict] = {}
    for s in treffer:
        if s.get("form") != "8-K":
            continue
        punkte = set(s.get("items") or [])
        if not punkte or not punkte <= ERLAUBT:
            continue
        mit_105 = "1.05" in punkte
        mit_801 = "8.01" in punkte and s.get("file_type") == "8-K"
        if not (mit_105 or mit_801):
            continue
        alt = je_meldung.get(s["adsh"])
        eintrag = {"adsh": s["adsh"], "cik": int(s["ciks"][0]), "tag_d": s["file_date"], "punkte": sorted(punkte),
                   "name": s["display_names"][0], "gruppe_105": mit_105}
        if alt is None or (mit_105 and not alt["gruppe_105"]):
            je_meldung[s["adsh"]] = eintrag
    folge = sorted(je_meldung.values(), key=lambda e: (e["tag_d"], e["adsh"]))
    zuletzt: dict[int, dt.date] = {}
    aus: list[dict] = []
    for e in folge:
        tag = dt.date.fromisoformat(e["tag_d"])
        if e["cik"] in zuletzt and (tag - zuletzt[e["cik"]]).days < regel["doppelte_tage"]:
            continue
        zuletzt[e["cik"]] = tag
        aus.append(e)
    return aus


def baue_ereignisse() -> None:
    cfg = yaml.safe_load(VORAB.read_text(encoding="utf-8"))["cyber_8k"]
    q = cfg["meldungen"]
    treffer: list[dict] = []
    for phrase in q["phrasen"]:
        h = suche_volltext(phrase, q["von"], q["bis"])
        print(f"{phrase}: {len(h)} Treffer")
        treffer += h
    liste = waehle_meldungen(treffer, q)
    firmen = _hole_json(TICKERS)
    felder = firmen["fields"]
    ticker: dict[int, str] = {}
    for zeile in firmen["data"]:
        z = dict(zip(felder, zeile))
        if z["exchange"] in BOERSEN and z["cik"] not in ticker:
            ticker[int(z["cik"])] = str(z["ticker"]).replace(".", "-")
    for e in liste:
        e["ticker"] = ticker.get(e["cik"])
    EREIGNISSE.write_text(json.dumps({"stand": dt.date.today().isoformat(), "quelle": "SEC efts + "
                                      "company_tickers_exchange.json", "meldungen": liste}, ensure_ascii=False,
                                     indent=1) + "\n", encoding="utf-8")
    print(f"{len(liste)} Meldungen, {sum(1 for e in liste if e['ticker'])} mit Ticker -> {EREIGNISSE.name}")


# ---------------------------------------------------------------------------------------------------------------------
# Kurse

def yahoo_tage(symbol: str, von: dt.date, bis: dt.date, cache: pathlib.Path) -> dict | None:
    """Tageskerzen: Tage, Eröffnung und Schluss (beide bereinigt mit adjclose/close), Umsatz in Dollar (unbereinigt)."""
    datei = cache / f"{symbol}.json"
    if datei.exists():
        roh = json.loads(datei.read_text())
    else:
        p1 = int(dt.datetime(von.year, von.month, von.day, tzinfo=dt.timezone.utc).timestamp())
        p2 = int(dt.datetime(bis.year, bis.month, bis.day, tzinfo=dt.timezone.utc).timestamp())
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?period1={p1}"
               f"&period2={p2}&interval=1d&events=div%2Csplit")
        try:
            roh = _hole_json(url, versuche=4)
        except Exception:                                             # noqa: BLE001
            roh = {"fehlt": True}
        datei.write_text(json.dumps(roh))
        time.sleep(0.5)
    try:
        r = roh["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        adj = r["indicators"]["adjclose"][0]["adjclose"]
    except (KeyError, TypeError, IndexError):
        return None
    tage, auf, zu, preis, umsatz = [], [], [], [], []
    for t, o, c, a, v in zip(r["timestamp"], q["open"], q["close"], adj, q["volume"]):
        if None in (o, c, a, v) or c <= 0:
            continue
        f = a / c
        tage.append(dt.datetime.fromtimestamp(t, dt.timezone.utc).date())
        auf.append(o * f)
        zu.append(a)
        preis.append(c)
        umsatz.append(c * v)
    if not tage:
        return None
    return {"tage": tage, "idx": {t: k for k, t in enumerate(tage)}, "auf": np.array(auf), "zu": np.array(zu),
            "preis": np.array(preis), "umsatz": np.array(umsatz)}


# ---------------------------------------------------------------------------------------------------------------------
# Rechnung

def fenster(kurse: dict, tag_d: dt.date, n: int) -> tuple[int, int] | None:
    """Index des Einstiegs (erster Handelstag nach D) und des Ausstiegs (n-ter Handelstag ab Einstieg)."""
    tage = kurse["tage"]
    i = next((k for k, t in enumerate(tage) if t > tag_d), None)
    if i is None or i + n - 1 >= len(tage):
        return None
    return i, i + n - 1


def short_ertrag(aktie: dict, spy: dict, i: int, j: int, n: int, kosten: dict, faktor: float = 1.0) -> float | None:
    a_tage = aktie["tage"]
    si, sj = spy["idx"].get(a_tage[i]), spy["idx"].get(a_tage[j])
    if si is None or sj is None:
        return None
    r_aktie = aktie["zu"][j] / aktie["auf"][i] - 1
    r_spy = spy["zu"][sj] / spy["auf"][si] - 1
    k = faktor * (kosten["hin_und_zurueck_prozent"] + kosten["leihe_prozent_je_5_handelstage"] * n / 5) / 100
    return -(r_aktie - r_spy) - k


def filter_ok(aktie: dict, tag_d: dt.date, f: dict) -> str | None:
    tage = aktie["tage"]
    bis = [k for k, t in enumerate(tage) if t <= tag_d]
    if len(bis) < f["tage_umsatz"]:
        return "zu_wenig_kurse"
    if aktie["preis"][bis[-1]] < f["preis_min_usd"]:
        return "preis"
    median = float(np.median(aktie["umsatz"][bis[-f["tage_umsatz"]:]]))
    if median < f["umsatz_median_min_usd"]:
        return "umsatz"
    return None


def _beta_cf(a: float, b: float, x: float) -> float:
    """Kettenbruch der unvollständigen Betafunktion (Numerical Recipes, betacf)."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1.0 + aa / 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1.0 + aa / 1e-300
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return h


def _beta_inc(a: float, b: float, x: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    ln = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(ln) * _beta_cf(a, b, x) / a
    return 1.0 - math.exp(ln) * _beta_cf(b, a, 1 - x) / b


def t_sf(t: float, df: int) -> float:
    """P(T > t) der Student-t-Verteilung (einseitig)."""
    halb = 0.5 * _beta_inc(df / 2.0, 0.5, df / (df + t * t))
    return halb if t > 0 else 1.0 - halb


def monats_test(werte: list[tuple[str, float]]) -> float:
    """Einseitiger t-Test auf die Monatsmittel (Monat nach Tag D), ob ihr Mittel über 0 liegt."""
    je_monat: dict[str, list[float]] = {}
    for monat, w in werte:
        je_monat.setdefault(monat, []).append(w)
    m = np.array([np.mean(v) for v in je_monat.values()])
    if len(m) < 3 or m.std(ddof=1) == 0:
        return 1.0
    t = m.mean() / (m.std(ddof=1) / math.sqrt(len(m)))
    return t_sf(float(t), len(m) - 1)


def gewinnfaktor(xs: list[float]) -> float:
    g = sum(x for x in xs if x > 0)
    v = -sum(x for x in xs if x < 0)
    return g / v if v > 0 else float("inf")


def holm(ps: dict[str, float]) -> dict[str, float]:
    reihe = sorted(ps.items(), key=lambda kv: kv[1])
    aus, hoechst = {}, 0.0
    for k, (name, p) in enumerate(reihe):
        hoechst = max(hoechst, min(1.0, p * (len(reihe) - k)))
        aus[name] = hoechst
    return aus


def rechne(cfg: dict, meldungen: list[dict], kurse_von, spy: dict, saat: int) -> dict:
    t = cfg["test"]
    kosten = cfg["kosten_short"]
    f = cfg["filter_am_tag_d"]
    u_von, u_bis = dt.date.fromisoformat(t["urteil_von"]), dt.date.fromisoformat(t["urteil_bis"])
    a_von, a_bis = dt.date.fromisoformat(t["auskunft_von"]), dt.date.fromisoformat(t["auskunft_bis"])
    rng = np.random.default_rng(saat)
    zaehler: dict[str, int] = {}
    faelle: list[dict] = []
    for e in meldungen:
        tag_d = dt.date.fromisoformat(e["tag_d"])
        zeitraum = "urteil" if u_von <= tag_d <= u_bis else ("auskunft" if a_von <= tag_d <= a_bis else None)
        if zeitraum is None:
            continue
        if not e.get("ticker"):
            zaehler["ohne_ticker"] = zaehler.get("ohne_ticker", 0) + 1
            continue
        aktie = kurse_von(e["ticker"])
        if aktie is None:
            zaehler["ohne_kurse"] = zaehler.get("ohne_kurse", 0) + 1
            continue
        grund = filter_ok(aktie, tag_d, f)
        if grund:
            zaehler[grund] = zaehler.get(grund, 0) + 1
            continue
        fall = {"ticker": e["ticker"], "tag_d": e["tag_d"], "gruppe_105": e["gruppe_105"], "zeitraum": zeitraum}
        for n in t["handelstage"]:
            w = fenster(aktie, tag_d, n)
            if w is None:
                continue
            i, j = w
            r = short_ertrag(aktie, spy, i, j, n, kosten)
            r15 = short_ertrag(aktie, spy, i, j, n, kosten, faktor=t["kosten_robust_faktor"])
            if r is None:
                continue
            fall[f"short_{n}"] = r
            fall[f"short15_{n}"] = r15
            vorher = i                                               # Handelstage bis einschließlich D
            zufall = []
            for _ in range(t["zufall"]["laeufe"]):
                lo, hi = t["zufall"]["vorher_handelstage"]
                if vorher <= hi:
                    zufall.append(None)
                    continue
                k0 = vorher - 1 - int(rng.integers(lo, hi + 1))
                k1 = k0 + n - 1
                zufall.append(short_ertrag(aktie, spy, k0, k1, n, kosten))
            fall[f"zufall_{n}"] = zufall
        faelle.append(fall)
    ergebnis = {"zaehler": zaehler, "hypothesen": {}, "auskunft": {}}
    ps = {}
    for name, h in t["hypothesen"].items():
        n = h["handelstage"]
        auswahl = [x for x in faelle if x["zeitraum"] == "urteil" and f"short_{n}" in x
                   and (not h["nur_105"] or x["gruppe_105"])]
        auswahl.sort(key=lambda x: x["tag_d"])
        xs = [x[f"short_{n}"] for x in auswahl]
        x15 = [x[f"short15_{n}"] for x in auswahl]
        if not xs:
            ergebnis["hypothesen"][name] = {"faelle": 0}
            ps[name] = 1.0
            continue
        haelfte = len(xs) // 2
        jahr26 = [x[f"short_{n}"] for x in auswahl if x["tag_d"].startswith("2026")]
        zufalls_mittel = []
        for k in range(t["zufall"]["laeufe"]):
            z = [x[f"zufall_{n}"][k] for x in auswahl if x[f"zufall_{n}"][k] is not None]
            if z:
                zufalls_mittel.append(float(np.mean(z)))
        ps[name] = monats_test([(x["tag_d"][:7], x[f"short_{n}"]) for x in auswahl])
        ergebnis["hypothesen"][name] = {
            "faelle": len(xs), "mittel_prozent": 100 * float(np.mean(xs)), "median_prozent": 100 * float(np.median(xs)),
            "im_plus_anteil": float(np.mean([x > 0 for x in xs])), "gewinnfaktor": gewinnfaktor(xs),
            "gewinnfaktor_kosten15": gewinnfaktor(x15),
            "haelfte_1_prozent": 100 * float(np.mean(xs[:haelfte])) if haelfte else None,
            "haelfte_2_prozent": 100 * float(np.mean(xs[haelfte:])),
            "jahr_2026_faelle": len(jahr26), "jahr_2026_prozent": 100 * float(np.mean(jahr26)) if jahr26 else None,
            "zufall_95_prozent": 100 * float(np.quantile(zufalls_mittel, 0.95)) if zufalls_mittel else None,
            "p": ps[name]}
    for name, p in holm(ps).items():
        h = ergebnis["hypothesen"][name]
        h["holm_p"] = p
        b = t["bestanden_wenn"]
        if h.get("faelle", 0) < b["min_faelle"]:
            h["urteil"] = "zu wenig Daten"
            continue
        ok = (p < b["holm_p_unter"] and h["gewinnfaktor"] >= b["min_gewinnfaktor"]
              and h["gewinnfaktor_kosten15"] >= b["min_gewinnfaktor_kosten15"]
              and (h["haelfte_1_prozent"] or 0) > 0 and h["haelfte_2_prozent"] > 0
              and (h["jahr_2026_prozent"] is None or h["jahr_2026_prozent"] > 0)
              and h["zufall_95_prozent"] is not None and h["mittel_prozent"] > h["zufall_95_prozent"])
        h["urteil"] = "bestanden" if ok else "durchgefallen"
    for n in t["handelstage"]:
        xs = [x[f"short_{n}"] for x in faelle if x["zeitraum"] == "auskunft" and f"short_{n}" in x]
        if xs:
            ergebnis["auskunft"][f"{n}_handelstage"] = {
                "faelle": len(xs), "mittel_prozent": 100 * float(np.mean(xs)), "gewinnfaktor": gewinnfaktor(xs)}
    ergebnis["faelle"] = [{k: v for k, v in x.items() if not k.startswith("zufall_")} for x in faelle]
    return ergebnis


# ---------------------------------------------------------------------------------------------------------------------

def lade_vorab(pruefen: bool = True) -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if pruefen and last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit(f"{VORAB.name} passt nicht zur Prüfsumme im Protokoll. Erst versiegeln, dann rechnen.")
    cfg = yaml.safe_load(text)["cyber_8k"]
    if pruefen and sha256_text(EREIGNISSE.read_text(encoding="utf-8")) != cfg["meldungen"]["liste_sha256"]:
        raise SystemExit(f"{EREIGNISSE.name} passt nicht zur Prüfsumme in der Regeldatei.")
    return cfg


def erfundene_kurse(saat: int, von: dt.date, bis: dt.date):
    """Zufallswege ohne Vorteil: jede Aktie und SPY mit gleicher Drift, unabhängig von den Meldungen."""
    tage = [von + dt.timedelta(days=k) for k in range((bis - von).days + 1)]
    tage = [t for t in tage if t.weekday() < 5]

    def weg(symbol: str) -> dict:
        r = np.random.default_rng([saat, zlib.crc32(symbol.encode())])
        zu = 50 * np.exp(np.cumsum(r.normal(0.0003, 0.02, len(tage))))
        auf = zu * np.exp(r.normal(0, 0.005, len(tage)))
        return {"tage": tage, "idx": {t: k for k, t in enumerate(tage)}, "auf": auf, "zu": zu, "preis": zu,
                "umsatz": np.full(len(tage), 5e7)}
    return weg


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--festlegen":
        text = VORAB.read_text(encoding="utf-8")
        cfg = yaml.safe_load(text)["cyber_8k"]
        if sha256_text(EREIGNISSE.read_text(encoding="utf-8")) != cfg["meldungen"]["liste_sha256"]:
            raise SystemExit("Liste der Meldungen passt nicht zur Regeldatei.")
        journal_add(cfg["protokoll_text"].strip() + f" Rechnung suche/cyber_8k.py beim Siegel sha256 "
                    f"{sha256_text((ROOT / 'suche' / 'cyber_8k.py').read_text(encoding='utf-8'))}. "
                    f"{KEY}{sha256_text(text)}")
        print("versiegelt")
        return 0
    if argv and argv[0] == "ereignisse":
        baue_ereignisse()
        return 0
    if argv and argv[0] == "probelauf":
        cfg = lade_vorab(pruefen=False)
        meld = json.loads(EREIGNISSE.read_text(encoding="utf-8"))["meldungen"]
        weg = erfundene_kurse(int(argv[1]), dt.date(2013, 1, 1), dt.date(2026, 12, 16))
        e = rechne(cfg, meld, weg, weg("SPY"), int(argv[1]))
        print(json.dumps(e["hypothesen"], indent=1), e["zaehler"])
        return 0
    if argv and argv[0] == "rechnen":
        cfg = lade_vorab()
        arbeit = pathlib.Path(argv[1])
        cache = arbeit / "yahoo"
        cache.mkdir(parents=True, exist_ok=True)
        meld = json.loads(EREIGNISSE.read_text(encoding="utf-8"))["meldungen"]
        von, bis = dt.date(2013, 6, 1), dt.date.fromisoformat(cfg["daten"]["kurse_bis"])
        spy = yahoo_tage("SPY", von, bis, cache)
        e = rechne(cfg, meld, lambda s: yahoo_tage(s, von, bis, cache), spy, cfg["test"]["zufall"]["saat"])
        ERGEBNIS.with_suffix(".json").write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(e["hypothesen"], indent=1, ensure_ascii=False))
        print(e["zaehler"], e["auskunft"])
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
