"""Öl nach einem Kriegsschock (oel-schock) auf dem Demokonto "US500". Nur Demo, nie echtes Geld.

Kirons Worte vom 25.12.2026 07:24 UTC: "manche Bots sozusagen halt direkt direkt in Verbindung mit dem Weltchecker setzen, sodass, wenn
bestimmte News kommen, das dann gekauft wird", und "auf so ein bisschen unregelmäßige Sachen oder auf so bestimmte große News". Übungs-Bot
nach Regel 14 in CLAUDE.md, kein versiegelter Test ist bestanden (suche/ergebnis_nachrichten_ereignisse.md).

Der Bot liest keine Nachrichten. Das macht der Welt-Checker jeden Werktag am Morgen nach einer eingefrorenen Lesevorschrift, bevor er einen
Kurs sieht, und legt eine kleine Datei auf den Zweig welt/schock (Zeit, Stufe, Ort). Gemeldet wird nur, was es mit derselben Stufe am selben
Ort in den 30 Tagen davor nicht gab. Der Workflow holt nur diese eine Datei nach .welt/schock.json, nie Code.
- Einstieg: Steht dort ein neues Ereignis vom Morgen dieses Tages, kauft er Öl zur Eröffnung der New Yorker Börse um 9:30 Uhr.
- Stop zwei normale Tagesspannen (ATR 14) unter dem Einstieg, beim Broker. Kein Ziel.
- Ausstieg zum Börsenschluss des fünften Handelstags. Solange ein Trade offen ist, zählen neue Meldungen nicht.
- Bei minus 4 R seit Start ist für immer Schluss, und ab dem 01.12.2028 öffnet er nichts mehr.

Order, Schluss, Buchen und Abgleich sind die geprüften Teile aus suche/uebung_bots.py und suche/krypto4h_bot.py, der Kalender der New Yorker
Börse kommt aus suche/spaetmelder_bot.py. Regeln suche/VORAB_oel_schock_tagesseite.yaml, ohne passende Prüfsumme öffnet er nichts. Er schreibt nur
journal/oel-schock/ und journal/oel-schock.json. Er meldet sich nur bei Capital.com an, wenn es etwas zu tun gibt.

    python -m suche.oel_schock_bot [--dry-run]
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import re
import sys
from datetime import datetime, time, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from suche import krypto4h_bot as kb
from suche import spaetmelder_bot as boerse
from suche import uebung_bots as ub
from suche import uebung_regeln as ur

ROOT = ub.ROOT
KONTO_NAME = ub.KONTO_NAME                 # geteilt mit den fünf Übungs-Bots und den Index-Bots, Öl handelt dort sonst niemand
EPIC = "OIL_CRUDE"                         # US Crude Oil Spot
# Zweite Fassung: ab dem 11.01.2027 liest der Welt-Checker die Tageschronik, die Trades zählen ab da neu. VORAB_oel_schock.yaml war die erste.
BOT = ub.Bot("oel-schock", "Öl nach einem Kriegsschock", "kriegsschock", (EPIC,), fassung="tagesseite")
BOT_ID, VORAB, KEY = BOT.bot_id, BOT.vorab, BOT.key
QUELLE = ROOT / ".welt" / "schock.json"
AUF = time(9, 30)                          # Eröffnung der New Yorker Börse
TAGE = 40                                  # Kalendertage Stundenkerzen für die Tagesspanne
STUMM_TEXT = "Meldungen des Welt-Checkers nicht lesbar"      # diese beiden Wortlaute kennt suche/wache.py
VERPASST = "Kriegsschock verpasst"
STUFEN = ("ANGRIFF", "SEEWEG", "ANLAGE", "TANKER")


# --------------------------------------------------------------------------------------------------------------------
# Zeit und Meldungen (ohne Netz)

def eroeffnung(now: pd.Timestamp) -> pd.Timestamp | None:
    """Die Eröffnung von heute als UTC, wenn heute Börse ist und sie schon war. Hinter dem Ende des Kalenders nie."""
    tag = boerse.ny_von(now).date()
    if tag.year > boerse.KALENDER_BIS or not boerse.handelstag(tag):
        return None
    t = boerse.utc_von(tag, AUF)
    return t if now >= t else None


def ausstieg(t_g: pd.Timestamp, tage: int) -> pd.Timestamp:
    """Börsenschluss des letzten Haltetags, der Einstiegstag ist Tag 1."""
    tag = boerse.tag_nr(boerse.ny_von(t_g).date(), tage)
    return boerse.utc_von(tag, boerse.schluss_uhr(tag))


def lies_meldungen(pfad: Path = QUELLE) -> dict | None:
    """Die Datei des Welt-Checkers als {"gelesen": Zeit, "zeilen": [...]}. None, wenn sie fehlt oder nicht passt. Eine kaputte Zeile
    fällt weg, denn sie darf nie einen Trade auslösen. Der Inhalt kommt von außen, darum fängt er jeden Fehler ab."""
    try:
        d = json.loads(pfad.read_text(encoding="utf-8"))
        gelesen, zeilen = kb._jetzt(pd.Timestamp(d["gelesen"])), []
        for z in d["zeilen"]:
            with contextlib.suppress(Exception):
                if z["stufe"] in STUFEN and re.fullmatch(r"[A-Z_-]{2,20}", z["ort"]):
                    zeilen.append({"nr": int(z["nr"]), "zeit": kb._jetzt(pd.Timestamp(z["geschrieben"])), "stufe": z["stufe"], "ort": z["ort"]})
        return None if pd.isna(gelesen) else {"gelesen": gelesen, "zeilen": [z for z in zeilen if not pd.isna(z["zeit"])]}
    except Exception:                       # noqa: BLE001
        return None


def passende(meldungen: dict | None, t_g: pd.Timestamp, w: dict) -> list[dict]:
    """Neue Ereignisse, die zu dieser Eröffnung gehören: am selben Tag und spätestens zu ihr geschrieben. Der Welt-Checker schreibt einmal
    am Morgen, so gehört jede Meldung zu genau einer Eröffnung und gilt danach nie wieder."""
    von = max(t_g.normalize(), pd.Timestamp(w["ab_utc"]))
    return [z for z in (meldungen or {}).get("zeilen", []) if von <= z["zeit"] <= t_g and z["stufe"] in w["stufen"]]


def zu_spaet(meldungen: dict | None, t_g: pd.Timestamp, w: dict) -> list[dict]:
    """Neue Ereignisse von heute, die erst nach der Eröffnung geschrieben wurden. Sie lösen nie etwas aus, der Status nennt sie aber."""
    bis = t_g.normalize() + pd.Timedelta(days=1)
    return [z for z in (meldungen or {}).get("zeilen", []) if t_g < z["zeit"] < bis and z["stufe"] in w["stufen"]]


def vorbei(t_g: pd.Timestamp, w: dict) -> bool:
    return t_g >= pd.Timestamp(w["ende_utc"])


def schluss_erreicht(st: dict, w: dict) -> bool:
    return bool(st.get("pausiert")) or float(st.get("summe_r") or 0) <= w["schluss_ab_r"]


def faellig(st: dict, meldungen: dict | None, now: pd.Timestamp, r: dict | None) -> bool:
    """Muss der Bot in diesem Lauf zu Capital.com? Nur mit offenem Trade oder mit einer Meldung, über die noch nicht entschieden ist."""
    m = (st.get("maerkte") or {}).get(EPIC) or {}
    if m.get("trade") or m.get("ungeklaert"):
        return True
    t_g = eroeffnung(now)
    return bool(r and not schluss_erreicht(st, r["werte"]) and t_g is not None and m.get("letzte_grenze") != str(t_g) and not vorbei(t_g, r["werte"])
                and now - t_g <= pd.Timedelta(minutes=r["werte"]["frist_min"]) and passende(meldungen, t_g, r["werte"]))


def ohne_broker(st: dict, meldungen: dict | None, now: pd.Timestamp, r: dict | None) -> dict:
    """Der Stand nach einem Lauf ohne Anmeldung: einmal je Handelstag steht da, was der Welt-Checker gemeldet hat. Fehlt seine Datei von
    heute, bleibt der Tag bis zum Ende der Frist offen, denn ein einzelner Lauf ohne Netz darf keine Meldung kosten."""
    st = copy.deepcopy(st or {})
    for k, v in (("format", 1), ("start", now.isoformat(timespec="seconds")), ("summe_r", 0.0), ("trades", 0), ("maerkte", {})):
        st.setdefault(k, v)
    m = st["maerkte"].setdefault(EPIC, {"trade": None})
    t_g = eroeffnung(now)
    if r is None or t_g is None or m.get("letzte_grenze") == str(t_g):
        return st
    w = r["werte"]
    if t_g < pd.Timestamp(w["ab_utc"]):
        text = f"wartet auf den Start am {pd.Timestamp(w['ab_utc']):%d.%m.%Y}"
    elif vorbei(t_g, w):
        text = "Ende der Zählung, öffnet nichts mehr"
    elif schluss_erreicht(st, w):
        text = "Schluss für immer, öffnet nichts mehr"
    else:
        frisch = meldungen is not None and meldungen["gelesen"] >= t_g.normalize()
        if not frisch and now - t_g <= pd.Timedelta(minutes=w["frist_min"]):
            return st
        if passende(meldungen, t_g, w) or m.get("wartet"):
            text = f"{VERPASST}, in der Frist kam kein Lauf zum Zug" + (f" ({m['wartet']})" if m.get("wartet") else "")
        elif spaet := zu_spaet(meldungen, t_g, w):
            text = f"{VERPASST}, die Meldung kam erst um {spaet[0]['zeit']:%H:%M} UTC, nach der Eröffnung"
        elif not frisch:
            text = STUMM_TEXT + ("" if meldungen is None else f", zuletzt gelesen {meldungen['gelesen']:%d.%m. %H:%M} UTC")
        else:
            text = "kein Kriegsschock gemeldet"
    m.update(letzte_grenze=str(t_g), letzte_pruefung={"grenze": str(t_g), "ergebnis": text})
    m.pop("wartet", None)
    return st


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Lauf(ub.Lauf):
    def __init__(self, konto: ub.Konto, state: dict, r: dict | None, meldungen: dict | None):
        super().__init__(BOT, konto, state, r)
        self.meldungen = meldungen
        if r is not None:
            self.risiko = float(r["risiko_eur"])

    def uebernehmen(self, p: dict, plan: dict, opened_utc: str) -> None:
        super().uebernehmen(p, plan, opened_utc)
        self.mst["trade"]["meldungen"] = plan["meldungen"]

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        super().abschluss(tr, level, grund, wann, meldungen=tr.get("meldungen"), **mehr)
        self.schluss()

    def schluss(self) -> None:
        if self.r and not self.st.get("pausiert") and schluss_erreicht(self.st, self.r["werte"]):
            self.st["pausiert"] = {"seit": self.stamp, "grund": f"Summe R seit Start {self.st['summe_r']} (Grenze "
                                                                f"{self.r['werte']['schluss_ab_r']}), Schluss für immer"}
            self.ev("Pause", grund=self.st["pausiert"]["grund"])

    def pruefen(self) -> None:
        """Einmal je Eröffnung: Hat der Welt-Checker einen Schock gemeldet, und darf der Bot kaufen?"""
        w, self.t_g = self.r["werte"], eroeffnung(self.now)
        self.schluss()                                       # auch wenn der Trade ohne lesbare Regeldatei zuging
        if self.st.get("pausiert") or self.t_g is None or self.mst.get("letzte_grenze") == str(self.t_g) or vorbei(self.t_g, w):
            return
        treffer = passende(self.meldungen, self.t_g, w)
        if not treffer or self.now - self.t_g > pd.Timedelta(minutes=w["frist_min"]):
            return                                           # den Grund schreibt ohne_broker
        nummern = [f"{z['stufe']} {z['ort']}" for z in treffer]
        if self.mst.get("trade") or self.mst.get("ungeklaert"):
            return self.fertig("Kriegsschock gemeldet, aber ein Trade ist offen, höchstens einer", meldungen=nummern)
        if self.konto.positionen(self.epic):                 # Öl handelt hier sonst niemand, also ging das Journal verloren
            return self.fertig(f"{VERPASST}, auf dem Konto liegt schon Öl, das nicht im Journal steht", meldungen=nummern)
        if not self.q.tradeable:
            self.mst["wartet"] = "Markt zu"
            return self.warte("Markt zu")
        try:
            atr = self.spanne(w["atr_tage"])
        except ub.Warte as err:
            self.mst["wartet"] = str(err)
            return self.warte(str(err))
        satz = max(float(self.r["nacht_pro_jahr"]["kauf"]), self.satz_broker())
        self.einstieg(1, w["stop_atr"] * atr, 0.0, {"atr": round(atr, 3)}, satz_nacht=satz, meldungen=nummern)

    def bis(self) -> pd.Timestamp:
        return ausstieg(self.t_g, self.r["werte"]["halte_tage"])

    def spanne(self, tage: int) -> float:
        """Die übliche Tagesspanne (ATR) am Ende des letzten Handelstags vor heute, aus Stundenkerzen."""
        try:
            st = kb.stundenkerzen(self.client, self.epic, self.now - pd.Timedelta(days=TAGE), self.now)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            raise ub.Warte("Stundenkerzen nicht lesbar") from err
        if not len(st) or st.index[-1] < self.now - pd.Timedelta(hours=3):
            raise ub.Warte("die letzte Stundenkerze fehlt noch")
        atr = float(ur.vom_vortag(ur.tage(st, False), [self.t_g])[0][0]) if tage == 14 else np.nan      # uebung_regeln kennt nur 14 Tage
        if not (np.isfinite(atr) and atr > 0):
            raise ub.Warte("Stundenkerzen nicht lesbar (zu wenig Tage)")
        return atr

    def satz_broker(self) -> float:
        """Was der Broker für einen Kauf je Jahr nimmt, falls er es nennt (Prozent je Nacht, Kosten sind negativ). Sonst 0."""
        try:
            satz = float(((self.client.market(self.epic).get("instrument") or {}).get("overnightFee") or {}).get("longRate"))
        except Exception:                   # noqa: BLE001 - dann gilt der Satz aus der Regeldatei
            return 0.0
        return max(-satz / 100 * 365, 0.0) if np.isfinite(satz) and abs(satz) < 1 else 0.0


def run(client, state: dict, now: datetime, send_orders: bool = True, meldungen: dict | None = None) -> Lauf:
    """Ein Lauf auf dem Konto "US500". Danach ist wieder das Konto von vorher aktiv."""
    if not ub.KONTO or ub.KONTO.endswith(kb.HAUPT_ENDUNG):
        raise RuntimeError(f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt")
    da = next((a for a in client.accounts() if str(a.get("accountId")) == ub.KONTO), None)
    if da is None:
        raise RuntimeError(f"{KONTO_NAME} nicht gefunden, nichts gehandelt")
    vorher = client.account_id
    client.switch_account(ub.KONTO)
    try:
        konto = ub.Konto(client, now, send_orders, kb._num((da.get("balance") or {}).get("available")), ub.Tageswerte())
        lauf = Lauf(konto, state, ub.regeln(BOT), meldungen)
        try:
            lauf.laufen()
        except Exception as err:            # noqa: BLE001 - was der Lauf bis hierhin tat, muss ins Journal
            lauf.ev("Fehler", fehler=f"{type(err).__name__}: {str(err)[:200]}")
        return lauf
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != ub.KONTO:
                client.switch_account(vorher)


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    journal = ROOT / "journal"
    st, meldungen, now = ub._lies(journal / BOT_ID / "state.json"), lies_meldungen(), datetime.now(timezone.utc)
    r = ub.regeln(BOT)
    if not faellig(st, meldungen, kb._jetzt(now), r):
        neu = ohne_broker(st, meldungen, kb._jetzt(now), r)
        print(f"{BOT.name}: {ub.status(BOT, neu, r)}")
        if not args.dry_run:
            ub.schreiben(BOT, neu, [], [], {}, journal)
        return 0
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print(f"Keine Capital.com-Zugangsdaten, {BOT.name} übersprungen")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    try:
        lauf = run(client, st, now, send_orders=not args.dry_run, meldungen=meldungen)
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    print(json.dumps({"bot": BOT_ID, "ereignisse": lauf.log, "fertig": lauf.fertige, "status": ub.status(BOT, lauf.st, lauf.r),
                      "blick": lauf.blick}, ensure_ascii=False, default=str))
    if not args.dry_run:
        ub.schreiben(BOT, lauf.st, lauf.log, lauf.fertige, lauf.blick, journal)
    return 1 if any(e["event"] == "Fehler" for e in lauf.log) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
