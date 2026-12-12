"""Unruhe-Sperre auf den beiden Gold-Bots, nur gezählt nach vorn (suche/VORAB_unruhe_gold_vorwaerts.yaml).

Kirons "ja" vom 12.12.2026 08:51 UTC im Bot-Rat-Thread auf die Frage, ob die Unruhe-Sperre für die beiden Gold-Bots
als Zählung nach vorn vorbereitet werden soll. Kein Bot ändert sich, keine Order, kein Geld. Für jeden Trade von
gold-grossbox und gold-zonen ab dem 13.12.2026 wird nur gezählt, ob die Sperre ihn verboten hätte (q über 1,25).
Gemessen wird die Summe R der gesperrten Trades gegen 10.000 zufällige Sperren gleicher Größe.

Gelesen wird aus der Git-Geschichte von main: Trades aus journal/<bot>/trades.jsonl im Stand des Blicks, Gold-Kurse
ab dem 02.11.2026 aus den Fassungen von journal/gold-chart.json (Stundenkerzen von Capital.com, Bid), davor aus der
Tages-Tabelle im Projektordner (aus den 1-Min.-Kerzen XAUUSD_1min_utc.csv.gz). Braucht die volle Geschichte.

    python -m suche.unruhe_gold_vorwaerts --tage-histdata MIN.csv.gz ZIEL.csv   Tages-Tabelle einmal bauen
    python -m suche.unruhe_gold_vorwaerts --zwischenstand TAGE.csv              Stand bis jetzt, ohne Urteil, ohne p
    python -m suche.unruhe_gold_vorwaerts --urteil TAGE.csv                     Urteil, frühestens am 05.07.2027

Die Funktionen tag_ny, spannen, q_reihe, q_fuer, zaehlen, bewerte und urteil sind reine Rechnung. q ist dieselbe
Rechnung wie im versiegelten Lauf bot-rat/2026-12-11-unruhe/unruhe.py.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_unruhe_gold_vorwaerts.yaml"
KEY = "VORAB_unruhe_gold_vorwaerts sha256 "
BOTS = ("gold-grossbox", "gold-zonen")
START = pd.Timestamp("2026-12-13 00:00:00")
WECHSEL = pd.Timestamp("2026-11-02")        # ab diesem Handelstag Kurse aus journal/gold-chart.json
GRENZE = 1.25
KURZ, LANG, LANG_MIN = 10, 250, 120
MIN_STUNDEN = 12                            # so viele Stundenkerzen braucht ein Handelstag aus gold-chart.json
ALT_MAX_TAGE = 5                            # liegt der letzte Handelstag weiter zurück, gibt es kein q
SAAT, LAEUFE = 20261213, 10_000
P_MAX, P_WEITER = 0.025, 0.20
MIN_GESPERRT = MIN_BEHALTEN = 30
OHNE_Q_MAX = 0.10
ERSTER_BLICK = {"bis": "2027-07-01 00:00:00", "stand_vor": "2027-07-05T00:00:00Z", "frueheste_rechnung": "2027-07-05"}
ZWEITER_BLICK = {"bis": "2028-01-01 00:00:00", "stand_vor": "2028-01-05T00:00:00Z", "frueheste_rechnung": "2028-01-05"}
CHART = "journal/gold-chart.json"
SPALTEN = ["time_utc", "open", "high", "low", "close"]
HAND = {"quellen": ["USER"], "texte": ["von Hand geschlossen"]}


def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("suche/VORAB_unruhe_gold_vorwaerts.yaml steht so nicht im Protokoll. Nichts wird gerechnet.")
    return yaml.safe_load(text)["unruhe_gold_vorwaerts"]


# --- Tageskerzen ------------------------------------------------------------------------------------------------------

def tag_ny(zeiten) -> pd.DatetimeIndex:
    """Handelstag nach New York: die Uhrzeit in New York plus 7 Stunden, davon das Datum. Der Tag beginnt also um 17:00
    New York, wie die Spalte tag der Kursdateien im versiegelten Lauf."""
    t = pd.DatetimeIndex(pd.to_datetime(zeiten))
    ny = t.tz_localize("UTC").tz_convert("America/New_York")
    return (ny + pd.Timedelta(hours=7)).tz_localize(None).normalize()


def tageskerzen(df: pd.DataFrame) -> pd.DataFrame:
    """Aus Kerzen (Index Zeit in UTC, Spalten high, low, close) die Tageskerzen je Handelstag mit Zahl der Kerzen."""
    g = df.assign(tag=tag_ny(df.index)).groupby("tag")
    return g.agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))


def tage_aus_minuten(pfad: str | Path, von: str = "2024-01-01") -> pd.DataFrame:
    """Tages-Tabelle aus den 1-Min.-Kerzen (Spalten utc, open, high, low, close, echtes UTC) bis zum letzten Handelstag
    vor WECHSEL."""
    m = pd.read_csv(pfad, parse_dates=[0], index_col=0)
    m.columns = ["open", "high", "low", "close"]
    m = m[m.index >= pd.Timestamp(von) - pd.Timedelta(days=2)]
    t = tageskerzen(m)
    return t[(t.index >= pd.Timestamp(von)) & (t.index < WECHSEL)]


def datei_sha(pfad: str | Path) -> str:
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def lade_tage_histdata(pfad: str | Path, sha: str | None) -> pd.DataFrame:
    if sha is not None and datei_sha(pfad) != sha:
        raise SystemExit(f"{pfad} hat nicht die Prüfsumme aus der Regeldatei. Nichts wird gerechnet.")
    t = pd.read_csv(pfad, parse_dates=["tag"], index_col="tag")
    return t[t.index < WECHSEL]


def stundenkerzen(fassungen: list[dict]) -> pd.DataFrame:
    """Stundenkerzen aus Fassungen von journal/gold-chart.json, älteste zuerst. Die letzte Kerze jeder Fassung kann noch
    laufen und zählt nie. Steht eine Kerze in mehreren Fassungen, gilt die neueste. Fassungen mit anderem Markt, anderer
    Zeitebene, anderem Preis oder anderen Spalten zählen nicht."""
    kerzen: dict[str, list] = {}
    for f in fassungen:
        if (f.get("epic"), f.get("timeframe"), f.get("price"), f.get("columns")) != ("GOLD", "60min", "bid", SPALTEN):
            continue
        for b in (f.get("bars") or [])[:-1]:
            kerzen[str(b[0])] = b[1:5]
    if not kerzen:
        return pd.DataFrame(columns=["open", "high", "low", "close"], dtype=float)
    df = pd.DataFrame.from_dict(kerzen, orient="index", columns=["open", "high", "low", "close"]).astype(float)
    df.index = pd.to_datetime(df.index)
    return df.sort_index()


def tage_capital(stunden: pd.DataFrame) -> pd.DataFrame:
    if not len(stunden):
        return pd.DataFrame(columns=["h", "l", "c", "n"], dtype=float)
    t = tageskerzen(stunden)
    return t[(t.index >= WECHSEL) & (t.n >= MIN_STUNDEN)]


def spannen(tage: pd.DataFrame) -> pd.Series:
    """Spanne je Handelstag (Hoch minus Tief geteilt durch den Schluss), Tage mit Hoch gleich Tief fallen weg."""
    g = tage[tage.h > tage.l]
    return ((g.h - g.l) / g.c).sort_index()


def q_reihe(sp: pd.Series) -> pd.Series:
    kurz = sp.rolling(KURZ).mean().shift(1)
    lang = sp.rolling(LANG, min_periods=LANG_MIN).median().shift(1)
    return kurz / lang


def q_fuer(zeiten, q: pd.Series) -> np.ndarray:
    """q für den Kalendertag (UTC) des Einstiegs: Wert des letzten Handelstags bis zu diesem Tag. Liegt der mehr als
    ALT_MAX_TAGE Tage zurück (Kurse fehlen), gibt es kein q."""
    tage = pd.DatetimeIndex(pd.to_datetime(zeiten)).normalize()
    qq = q.dropna()
    idx = qq.index.searchsorted(tage.values, side="right") - 1
    out = np.full(len(tage), np.nan)
    for i, j in enumerate(idx):
        if j >= 0 and (tage[i] - qq.index[j]).days <= ALT_MAX_TAGE:
            out[i] = qq.values[j]
    return out


# --- Trades -----------------------------------------------------------------------------------------------------------

def von_hand(t: dict) -> bool:
    """Ein Trade endet von Hand, wenn sein Grund oder der Grund eines seiner Teile die Quelle USER nennt (die Gold-Bots
    schreiben dann "beim Broker (USER)") oder "von Hand geschlossen" sagt. Die beiden Bots schließen über die
    Schnittstelle nur mit eigenem Grund (stop, ziel, einstand, neue_box), nie mit der Quelle USER."""
    gruende = [t.get("grund"), t.get("quelle"), t.get("reason")]
    gruende += [x.get("grund") for x in t.get("teile") or [] if isinstance(x, dict)]
    for g in gruende:
        s = str(g or "")
        if any(q in s.upper().replace("(", " ").replace(")", " ").split() for q in HAND["quellen"]):
            return True
        if any(x in s for x in HAND["texte"]):
            return True
    return False


def zaehlen(trades: list[dict], bis: pd.Timestamp, start: pd.Timestamp = START) -> tuple[list[dict], dict]:
    """Die zählenden Trades eines Bots: Einstieg (opened_utc) ab start und vor bis, geschlossen mit R, kein
    Hand-Ausstieg. Dazu die Zahl der weggelassenen."""
    out, weg = [], {"vor_start_oder_danach": 0, "offen_ohne_r": 0, "von_hand": 0}
    for t in trades:
        auf = pd.Timestamp(str(t.get("opened_utc") or "")[:19]) if t.get("opened_utc") else None
        if auf is None or auf < start or auf >= bis:
            weg["vor_start_oder_danach"] += 1
        elif t.get("r") is None or not t.get("closed_utc"):
            weg["offen_ohne_r"] += 1
        elif von_hand(t):
            weg["von_hand"] += 1
        else:
            out.append({"opened_utc": auf, "closed_utc": pd.Timestamp(str(t["closed_utc"])[:19]), "r": float(t["r"]),
                        "pnl_eur": float(t["pnl_eur"]) if t.get("pnl_eur") is not None else 0.0})
    return out, weg


# --- Rechnung ---------------------------------------------------------------------------------------------------------

def _pf(r: np.ndarray) -> float | None:
    gew, ver = float(r[r > 0].sum()), float(-r[r < 0].sum())
    return round(gew / ver, 3) if ver > 0 else None


def _monate(ts: list[dict]) -> dict[str, float]:
    out: dict[str, float] = {}
    for t in ts:
        m = t["closed_utc"].strftime("%Y-%m")
        out[m] = out.get(m, 0.0) + t["r"]
    return {m: round(v, 2) for m, v in sorted(out.items())}


def bot_zahlen(ts: list[dict]) -> dict:
    """Auskunft je Bot: ohne Einfluss auf das Urteil."""
    r = np.array([t["r"] for t in ts], dtype=float)
    g = np.array([t["gesperrt"] for t in ts], dtype=bool)
    eur = np.array([t["pnl_eur"] for t in ts], dtype=float)
    alle_m, beh_m = _monate(ts), _monate([t for t in ts if not t["gesperrt"]])
    monate = sorted(alle_m)
    beh_voll = {m: beh_m.get(m, 0.0) for m in monate}
    return {
        "trades": int(len(r)), "gesperrt": int(g.sum()), "behalten": int((~g).sum()),
        "ohne_q": int(sum(1 for t in ts if t["q"] is None)),
        "summe_alle": round(float(r.sum()), 2), "summe_gesperrt": round(float(r[g].sum()), 2),
        "summe_behalten": round(float(r[~g].sum()), 2),
        "schnitt_gesperrt": round(float(r[g].mean()), 4) if g.any() else None,
        "schnitt_alle": round(float(r.mean()), 4) if len(r) else None,
        "m": round(float(r[g].mean() - r.mean()), 4) if g.any() else None,
        "pf_alle": _pf(r), "pf_behalten": _pf(r[~g]),
        "euro_alle": round(float(eur.sum()), 2), "euro_behalten": round(float(eur[~g].sum()), 2),
        "minus_monate_alle": sum(1 for v in alle_m.values() if v < 0),
        "minus_monate_behalten": sum(1 for v in beh_voll.values() if v < 0),
        "schlechtester_monat_alle": min(alle_m.values()) if alle_m else None,
        "schlechtester_monat_behalten": min(beh_voll.values()) if beh_voll else None,
        "monate_alle": alle_m, "monate_behalten": beh_voll,
    }


def markieren(ts: list[dict], q: pd.Series) -> list[dict]:
    werte = q_fuer([t["opened_utc"] for t in ts], q) if ts else np.array([])
    out = []
    for t, v in zip(ts, werte):
        qv = None if np.isnan(v) else float(v)
        out.append({**t, "q": qv, "gesperrt": qv is not None and qv > GRENZE})
    return out


def bewerte(je_bot: dict[str, list[dict]], laeufe: int = LAEUFE, saat: int = SAAT) -> dict:
    """S = Summe R aller gesperrten Trades beider Bots. Zufall: je Bot genauso viele Trades zufällig gesperrt (numpy
    default_rng(saat), choice ohne Zurücklegen, Bots nach Namen), Summe über die Bots. p = (1 + Zahl der Läufe mit
    S_zufall kleiner oder gleich S) / (laeufe + 1)."""
    namen = sorted(je_bot)
    rs = {b: np.array([t["r"] for t in je_bot[b]], dtype=float) for b in namen}
    ks = {b: int(sum(t["gesperrt"] for t in je_bot[b])) for b in namen}
    masken = {b: np.array([t["gesperrt"] for t in je_bot[b]], dtype=bool) for b in namen}
    s = float(sum(rs[b][masken[b]].sum() for b in namen if len(rs[b])))
    rng = np.random.default_rng(saat)
    zufall = np.zeros(laeufe)
    for i in range(laeufe):
        tot = 0.0
        for b in namen:
            if ks[b]:
                tot += float(rs[b][rng.choice(len(rs[b]), size=ks[b], replace=False)].sum())
        zufall[i] = tot
    gesperrt = sum(ks.values())
    behalten = sum(len(rs[b]) for b in namen) - gesperrt
    ohne_q = sum(1 for b in namen for t in je_bot[b] if t["q"] is None)
    alle = sum(len(rs[b]) for b in namen)
    return {"S": round(s, 3), "p": round(float((1 + np.sum(zufall <= s)) / (laeufe + 1)), 4),
            "S_zufall_mittel": round(float(zufall.mean()), 3), "gesperrt": gesperrt, "behalten": behalten,
            "trades": alle, "anteil_ohne_q": round(ohne_q / alle, 3) if alle else 0.0,
            "bots": {b: bot_zahlen(je_bot[b]) for b in namen}}


def urteil(b: dict) -> dict:
    if b["anteil_ohne_q"] > OHNE_Q_MAX:
        return {"urteil": "kein Urteil, Kurse fehlen", "bestanden": False, "weiter_zaehlen": True}
    if b["gesperrt"] < MIN_GESPERRT or b["behalten"] < MIN_BEHALTEN:
        return {"urteil": "zu wenig Trades", "bestanden": False, "weiter_zaehlen": True}
    ok = b["p"] <= P_MAX and b["S"] < 0
    vorschlag = [n for n, z in b["bots"].items() if z["m"] is not None and z["m"] < 0] if ok else []
    return {"urteil": "bestanden" if ok else "durchgefallen", "bestanden": ok,
            "weiter_zaehlen": (not ok) and b["p"] <= P_WEITER, "zwilling_vorschlagen_fuer": vorschlag}


# --- Git-Geschichte ---------------------------------------------------------------------------------------------------

def _git(args: list[str], repo: Path = ROOT) -> str | None:
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def stand(vor: str, repo: Path = ROOT, ref: str = "origin/main") -> str | None:
    """Letzter Commit von ref (erster Elternteil) vor dem Zeitpunkt vor (UTC)."""
    if (_git(["rev-parse", "--is-shallow-repository"], repo) or "").strip() == "true":
        raise SystemExit("Der Klon ist flach. Erst git fetch --unshallow, sonst fehlt die Geschichte.")
    sha = (_git(["rev-list", "-1", "--first-parent", f"--before={vor}", ref], repo) or "").strip()
    return sha or None


def fassungen_chart(commit: str, repo: Path = ROOT) -> list[dict]:
    """Je Kalendertag (UTC) die letzte Fassung von journal/gold-chart.json bis zum Stand commit, älteste zuerst. Ein
    Fenster von 500 Stundenkerzen reicht über drei Wochen, darum fehlt so keine fertige Kerze."""
    zeilen = (_git(["log", "--format=%H %cI", commit, "--", CHART], repo) or "").split("\n")
    je_tag: dict[str, str] = {}
    for z in zeilen:                         # neueste zuerst, also gewinnt die erste je Tag
        if z.strip():
            h, t = z.split()
            tag = pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%d")
            je_tag.setdefault(tag, h)
    out = []
    for tag in sorted(je_tag):
        text = _git(["show", f"{je_tag[tag]}:{CHART}"], repo)
        if text:
            try:
                out.append(json.loads(text))
            except json.JSONDecodeError:
                continue
    return out


def trades_im_stand(commit: str, bot: str, repo: Path = ROOT) -> list[dict]:
    text = _git(["show", f"{commit}:journal/{bot}/trades.jsonl"], repo) or ""
    out = []
    for z in text.splitlines():
        if z.strip():
            try:
                out.append(json.loads(z))
            except json.JSONDecodeError:
                continue
    return out


def rechnen(tage_csv: str, cfg: dict, bis: pd.Timestamp, commit: str, mit_p: bool) -> dict:
    alt = lade_tage_histdata(tage_csv, cfg["daten"]["tages_tabelle_sha256"])
    neu = tage_capital(stundenkerzen(fassungen_chart(commit)))
    tage = pd.concat([alt[["h", "l", "c"]], neu[["h", "l", "c"]]]).sort_index()
    q = q_reihe(spannen(tage))
    je_bot, weg = {}, {}
    for b in BOTS:
        ts, w = zaehlen(trades_im_stand(commit, b), bis)
        je_bot[b], weg[b] = markieren(ts, q), w
    erg = bewerte(je_bot) if mit_p else {"bots": {b: bot_zahlen(je_bot[b]) for b in BOTS}}
    erg.update({"stand": commit, "weggelassen": weg, "letzter_kurstag": str(tage.index[-1].date()) if len(tage) else None,
                "kurstage_capital": int(len(neu))})
    return erg


def main(argv: list[str]) -> int:
    if argv[:1] == ["--tage-histdata"] and len(argv) == 3:
        t = tage_aus_minuten(argv[1])
        t.to_csv(argv[2], index_label="tag")
        print(json.dumps({"tage": int(len(t)), "von": str(t.index[0].date()), "bis": str(t.index[-1].date()),
                          "sha256": datei_sha(argv[2]), "quelle_sha256": datei_sha(argv[1])}, indent=1))
        return 0
    cfg = check_vorab()
    jetzt = datetime.now(timezone.utc)
    if argv[:1] == ["--zwischenstand"] and len(argv) == 2:
        commit = (_git(["rev-parse", "origin/main"]) or "").strip()
        erg = rechnen(argv[1], cfg, pd.Timestamp(jetzt.replace(tzinfo=None)), commit, mit_p=False)
        print(json.dumps({"hinweis": "Zwischenstand, kein Urteil, kein p", **erg}, ensure_ascii=False, indent=1,
                         default=str))
        return 0
    if argv[:1] == ["--urteil"] and len(argv) == 2:
        if jetzt.strftime("%Y-%m-%d") < ERSTER_BLICK["frueheste_rechnung"]:
            raise SystemExit("Das Urteil gibt es frühestens am 05.07.2027.")
        b1 = stand(ERSTER_BLICK["stand_vor"])
        e1 = rechnen(argv[1], cfg, pd.Timestamp(ERSTER_BLICK["bis"]), b1, mit_p=True)
        u1 = urteil(e1)
        out = {"erster_blick": {**e1, **u1}}
        if u1["weiter_zaehlen"] and jetzt.strftime("%Y-%m-%d") >= ZWEITER_BLICK["frueheste_rechnung"]:
            b2 = stand(ZWEITER_BLICK["stand_vor"])
            e2 = rechnen(argv[1], cfg, pd.Timestamp(ZWEITER_BLICK["bis"]), b2, mit_p=True)
            u2 = urteil(e2)
            u2["weiter_zaehlen"] = False
            out["zweiter_blick"] = {**e2, **u2}
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
