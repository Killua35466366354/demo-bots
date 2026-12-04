"""Monats-Wechsel vorwärts: Zählung auf dem Papier ab Januar 2027 (suche/VORAB_wechsler_vorwaerts.yaml).

Kirons Wahl vom 04.12.2026 13:11 UTC auf der Karte "Soll der Monats-Wechsel ab Januar ohne Geld mitgezählt werden?":
"Ja, mit 10 Jahren als Erklärung". Für jeden Monat M ab 2027-01 zählen auf dem Papier nur die drei Bots mit der höchsten
Summe R im Vormonat. Kein Bot ändert sich, keine Order, kein Geld. Gemessen wird je Platz gegen den Durchschnitts-Bot und
gegen drei zufällige Bots.

Gelesen wird nur aus der Git-Geschichte von main (erster Elternteil): Stand B(M) ist der letzte Commit vor dem 1. Tag
von M um 00:00 UTC. Die Wahl für M kommt aus B(M), das Ergebnis für M aus B(M+1). Dafür braucht der Klon die volle
Geschichte (git fetch --unshallow).

    python -m suche.wechsler_vorwaerts --wahl 2027-01        Kandidaten und die drei Gewählten eines Monats
    python -m suche.wechsler_vorwaerts --zwischenstand       Monate bis jetzt, ohne Urteil
    python -m suche.wechsler_vorwaerts --urteil              Urteil, frühestens am 05.07.2027

Die Funktionen kandidaten, waehle, bewerte und urteil sind reine Rechnung und dienen auch der Auskunft über 2015 bis 2024.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from suche.runde1 import journal_lines, last_value, sha256_text

ROOT = Path(__file__).resolve().parents[1]
VORAB = ROOT / "suche" / "VORAB_wechsler_vorwaerts.yaml"
KEY = "VORAB_wechsler_vorwaerts sha256 "
START = "2027-01"
SAAT = 20270101
LAEUFE = 2000
PLAETZE = 3
# Bilden nur Trades anderer Bots nach (VORAB, kandidaten): Kopierer und die Mess-Zeile mit einem Teil von gold-cb
NACHBILDER = frozenset({"buendel9", "gold-buendel", "v1-wachsend", "gold-cb-long"})
ERSTER_BLICK = {"bis": "2027-06", "frueheste_rechnung": "2027-07-05", "monate": 6, "besser_min": 4}
ZWEITER_BLICK = {"bis": "2027-12", "frueheste_rechnung": "2028-01-05", "monate": 12, "besser_min": 8}
P_MAX = 0.025
P_WEITER = 0.20


def check_vorab() -> dict:
    text = VORAB.read_text(encoding="utf-8")
    if last_value(journal_lines(), KEY) != sha256_text(text):
        raise SystemExit("suche/VORAB_wechsler_vorwaerts.yaml steht so nicht im Protokoll. Nichts wird gerechnet.")
    return yaml.safe_load(text)["wechsler_vorwaerts"]


# --- Monate ---------------------------------------------------------------------------------------------------------

def monat_plus(m: str, n: int) -> str:
    j, mo = int(m[:4]), int(m[5:7]) - 1 + n
    return f"{j + mo // 12:04d}-{mo % 12 + 1:02d}"


def monate(von: str, bis: str) -> list[str]:
    out, m = [], von
    while m <= bis:
        out.append(m)
        m = monat_plus(m, 1)
    return out


# --- Daten aus der Git-Geschichte --------------------------------------------------------------------------------------

def _git(args: list[str], repo: Path) -> str | None:
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def stand(monat: str, repo: Path = ROOT, ref: str = "origin/main") -> str | None:
    """B(monat): letzter Commit von ref (erster Elternteil) vor dem 1. Tag des Monats um 00:00 UTC."""
    if (_git(["rev-parse", "--is-shallow-repository"], repo) or "").strip() == "true":
        raise SystemExit("Der Klon ist flach. Erst git fetch --unshallow, sonst fehlt die Geschichte.")
    sha = (_git(["rev-list", "-1", "--first-parent", f"--before={monat}-01T00:00:00Z", ref], repo) or "").strip()
    return sha or None


def _datei(commit: str, pfad: str, repo: Path) -> str | None:
    return _git(["show", f"{commit}:{pfad}"], repo)


def monatswerte(commit: str, repo: Path = ROOT) -> dict[str, dict]:
    """Je Bot: Monatssummen in R und Trades, Standby, abgeschaltet, Einheit. Wie suche/vergleich.py zählt: Rangliste aus
    dem Feld monate, Bots mit festem Konto aus journal/<bot>/trades.jsonl (nur Trades mit r, Monat aus closed_utc)."""
    roh = _datei(commit, "journal/vergleich.json", repo)
    if roh is None:
        raise SystemExit(f"journal/vergleich.json fehlt im Stand {commit[:10]}.")
    v = json.loads(roh)
    out: dict[str, dict] = {}
    for z in v.get("rangliste") or []:
        mon = {m: {"summe_r": float(e.get("summe_r") or 0.0), "trades": int(e.get("trades") or 0)}
               for m, e in (z.get("monate") or {}).items()}
        out[z["id"]] = {"monate": mon, "standby": bool(z.get("standby")), "aktiv": z.get("aktiv") is not False,
                        "einheit": "R"}
    for z in v.get("wunsch") or []:
        bid = z["id"]
        if bid in out:
            continue
        einheit = "%" if z.get("einheit") == "%" else "R"
        mon: dict[str, dict] = {}
        if einheit == "R":
            for zeile in (_datei(commit, f"journal/{bid}/trades.jsonl", repo) or "").splitlines():
                try:
                    t = json.loads(zeile)
                except ValueError:
                    continue
                m = str(t.get("closed_utc") or "")[:7]
                if len(m) == 7 and t.get("r") is not None:
                    e = mon.setdefault(m, {"summe_r": 0.0, "trades": 0})
                    e["summe_r"] = round(e["summe_r"] + float(t["r"]), 6)
                    e["trades"] += 1
        out[bid] = {"monate": mon, "standby": bool(z.get("standby")), "aktiv": True, "einheit": einheit}
    return out


# --- Reine Rechnung ----------------------------------------------------------------------------------------------------

def zaehlt(bid: str, w: dict) -> bool:
    return bid not in NACHBILDER and w.get("einheit", "R") == "R"


def kandidaten(werte: dict[str, dict], vormonat: str) -> list[dict]:
    """Bots mit mindestens einem Trade mit R im Vormonat, nicht im Standby, nicht abgeschaltet, kein Nachbilder."""
    out = []
    for bid, w in sorted(werte.items()):
        e = (w.get("monate") or {}).get(vormonat)
        if not zaehlt(bid, w) or w.get("standby") or not w.get("aktiv", True) or not e or e["trades"] < 1:
            continue
        out.append({"bot": bid, "summe_r": round(float(e["summe_r"]), 6), "trades": int(e["trades"])})
    return out


def waehle(kand: list[dict], plaetze: int = PLAETZE) -> list[str]:
    """Die drei mit der höchsten Summe R, bei Gleichstand mehr Trades, dann der Name nach dem Alphabet."""
    return [k["bot"] for k in sorted(kand, key=lambda k: (-k["summe_r"], -k["trades"], k["bot"]))[:plaetze]]


def kontrolle(kand: list[dict], plaetze: int = PLAETZE) -> list[str]:
    """Nur Auskunft: die drei mit den meisten Trades im Vormonat (dann höhere Summe, dann Name)."""
    return [k["bot"] for k in sorted(kand, key=lambda k: (-k["trades"], -k["summe_r"], k["bot"]))[:plaetze]]


def ergebnis(werte: dict[str, dict], monat: str) -> dict[str, float]:
    """Summe R je Bot im Monat, für alle zählenden Bots mit mindestens einem Trade (auch im Standby)."""
    out = {}
    for bid, w in werte.items():
        e = (w.get("monate") or {}).get(monat)
        if zaehlt(bid, w) and e and e["trades"] >= 1:
            out[bid] = float(e["summe_r"])
    return out


def platz(gewaehlt: list[str], erg: dict[str, float], plaetze: int = PLAETZE) -> float:
    return sum(erg.get(b, 0.0) for b in gewaehlt) / plaetze


def durchschnitt(erg: dict[str, float]) -> float:
    return sum(erg.values()) / len(erg) if erg else 0.0


def bewerte(zeilen: list[dict], laeufe: int = LAEUFE, saat: int = SAAT, plaetze: int = PLAETZE) -> dict:
    """zeilen: je Monat {"monat", "kandidaten" (Liste aus kandidaten()), "ergebnis" (dict aus ergebnis())}.
    Rechnet S, A, die Kontrolle und den Zufallsvergleich (je Lauf jeder Monat der Reihe nach, Kandidaten nach Namen
    sortiert, numpy default_rng(saat).choice ohne Zurücklegen)."""
    monate_out, s_sum, a_sum = [], 0.0, 0.0
    for z in zeilen:
        g = waehle(z["kandidaten"], plaetze)
        k = kontrolle(z["kandidaten"], plaetze)
        s, a, kt = platz(g, z["ergebnis"], plaetze), durchschnitt(z["ergebnis"]), platz(k, z["ergebnis"], plaetze)
        monate_out.append({"monat": z["monat"], "gewaehlt": g, "kontrolle": k, "kandidaten": len(z["kandidaten"]),
                           "bots_mit_trades": len(z["ergebnis"]), "S": round(s, 4), "A": round(a, 4),
                           "kontrolle_S": round(kt, 4), "S_besser": s > a})
        s_sum += s
        a_sum += a
    rng = np.random.default_rng(saat)
    namen = [sorted(k["bot"] for k in z["kandidaten"]) for z in zeilen]
    zufall = np.zeros(laeufe)
    for i in range(laeufe):
        tot = 0.0
        for nm, z in zip(namen, zeilen):
            if not nm:
                continue
            idx = rng.choice(len(nm), size=min(plaetze, len(nm)), replace=False)
            tot += sum(z["ergebnis"].get(nm[j], 0.0) for j in idx) / plaetze
        zufall[i] = tot
    p = (1 + int((zufall >= s_sum - 1e-12).sum())) / (laeufe + 1)
    return {"monate": monate_out, "summe_S": round(s_sum, 4), "summe_A": round(a_sum, 4),
            "summe_kontrolle": round(sum(m["kontrolle_S"] for m in monate_out), 4),
            "besser": sum(m["S_besser"] for m in monate_out), "zahl_monate": len(monate_out),
            "zufall_median": round(float(np.median(zufall)), 4) if laeufe else None, "p": round(p, 4)}


def urteil(b: dict, blick: dict) -> dict:
    """Bestanden, wenn Summe S > Summe A, S > A in mindestens blick['besser_min'] Monaten und p <= 0,025."""
    teile = {"summe_S_ueber_A": b["summe_S"] > b["summe_A"], "besser": b["besser"] >= blick["besser_min"],
             "p": b["p"] <= P_MAX, "monate_voll": b["zahl_monate"] == blick["monate"]}
    return {"bestanden": all(teile.values()), "teile": teile, "weiter_zaehlen": not all(teile.values())
            and blick is ERSTER_BLICK and b["p"] <= P_WEITER}


# --- Vorwärts aus der Git-Geschichte ---------------------------------------------------------------------------------

def zeile(monat: str, repo: Path = ROOT, ref: str = "origin/main") -> dict:
    b_m, b_n = stand(monat, repo, ref), stand(monat_plus(monat, 1), repo, ref)
    if b_m is None or b_n is None:
        raise SystemExit(f"Für {monat} fehlt ein Stand in der Git-Geschichte.")
    kand = kandidaten(monatswerte(b_m, repo), monat_plus(monat, -1))
    return {"monat": monat, "stand_wahl": b_m, "stand_ergebnis": b_n, "kandidaten": kand,
            "ergebnis": ergebnis(monatswerte(b_n, repo), monat)}


def main(argv: list[str]) -> int:
    check_vorab()
    jetzt = datetime.now(timezone.utc)
    if argv[:1] == ["--wahl"] and len(argv) > 1:
        b = stand(argv[1])
        if b is None:
            raise SystemExit("Kein Stand vor diesem Monat.")
        kand = kandidaten(monatswerte(b), monat_plus(argv[1], -1))
        print(json.dumps({"monat": argv[1], "stand": b, "gewaehlt": waehle(kand), "kandidaten": kand},
                         ensure_ascii=False, indent=1))
        return 0
    letzter = monat_plus(jetzt.strftime("%Y-%m"), -1)
    if argv[:1] == ["--zwischenstand"]:
        if letzter < START:
            print("Noch kein voller Monat ab 2027-01.")
            return 0
        b = bewerte([zeile(m) for m in monate(START, min(letzter, ZWEITER_BLICK["bis"]))])
        print(json.dumps({"hinweis": "Zwischenstand, kein Urteil", **b}, ensure_ascii=False, indent=1))
        return 0
    if argv[:1] == ["--urteil"]:
        if jetzt.strftime("%Y-%m-%d") < ERSTER_BLICK["frueheste_rechnung"]:
            raise SystemExit("Das Urteil gibt es frühestens am 05.07.2027.")
        b1 = bewerte([zeile(m) for m in monate(START, ERSTER_BLICK["bis"])])
        u1 = urteil(b1, ERSTER_BLICK)
        out = {"erster_blick": {**b1, **u1}}
        if u1["weiter_zaehlen"] and jetzt.strftime("%Y-%m-%d") >= ZWEITER_BLICK["frueheste_rechnung"]:
            b2 = bewerte([zeile(m) for m in monate(START, ZWEITER_BLICK["bis"])])
            out["zweiter_blick"] = {**b2, **urteil(b2, ZWEITER_BLICK)}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
