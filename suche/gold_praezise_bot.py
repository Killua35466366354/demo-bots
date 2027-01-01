"""Gold-Staffel mit genaueren Einstiegen (gold-praezise) auf dem Demokonto "Account 1". Nur Demo, nie echtes Geld.

Kirons Worte vom 25.12.2026 07:28 UTC zur Gold-Staffel: "die Gewinne können gerne früher mitgenommen werden, aber dann versuche auch
eventuell mehr Gewinne zu erzielen, indem du mehr Entries machst. Aber wähle natürlich deine Entries sehr präzise aus. Und mach es auch
nicht so oft, also lass dich da auch vom Weltchecker ein bisschen führen. Und dann tu es einfach so mal probieren". Übungs-Bot nach
Regel 14 in CLAUDE.md, kein versiegelter Test bestanden. Die alte Gold-Staffel (suche/gold_staffel_bot.py) öffnet seither nichts mehr.

Der Bot erfindet kein Signal. Er schaut nach jedem Lauf der Groß-Box in journal/gold-grossbox/state.json:
- Einstieg: Hat die Groß-Box einen neuen Trade, macht er ihn nach, wenn er in Richtung des Tagestrends geht, kein großer US-Termin
  (Fed, Inflation, Arbeitsmarkt) in der nächsten Stunde liegt oder gerade war und er selbst keinen Trade offen hat.
- Der Stop liegt beim Broker auf dem ersten Stop-Kurs der Groß-Box. 1 R ist der Abstand vom eigenen Einstieg bis dorthin, 5 € Risiko.
- Alles geht bei 1,5 R raus (Ziel beim Broker) oder sobald der Trade der Groß-Box zu ist.

Order, Schluss, Buchen und Abgleich sind die geprüften Teile aus suche/uebung_bots.py und suche/krypto4h_bot.py. Regeln
suche/VORAB_gold_praezise.yaml, ohne passende Prüfsumme öffnet er nichts. Er schreibt nur journal/gold-praezise/ und
journal/gold-praezise.json. Auf Account 1 handeln sonst die Scalper (DAX, Nasdaq, Nikkei), Short nach Spätmeldung und
Nachlegen beim Comeback, das auch Gold kopiert. Fehlt einer eigenen Order die Bestätigung, nimmt der Bot darum nie eine Position, die im Buch
eines anderen Bots steht.

    python -m suche.gold_praezise_bot [--dry-run]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from gold import grossbox_bot
from gold.v2 import termine as us_termine
from suche import abgleich
from suche import gold_staffel_bot as alt
from suche import krypto4h_bot as kb
from suche import uebung_bots as ub

ROOT = ub.ROOT
KONTO, KONTO_NAME = alt.KONTO, alt.KONTO_NAME      # dasselbe Konto wie die alte Gold-Staffel, die nichts mehr öffnet
BOT = ub.Bot("gold-praezise", "Gold-Staffel, genauere Einstiege", "grossbox", ("GOLD",), KONTO_NAME)
BOT_ID, VORAB, KEY = BOT.bot_id, BOT.vorab, BOT.key
QUELLE = grossbox_bot.JDIR / "state.json"
FRIST = ub.FRIST                       # so alt darf ein Trade der Groß-Box höchstens sein
TAGE = 300                             # Kalendertage Stundenkerzen für den Tagestrend
TAG_ENDE = pd.Timedelta(hours=22)      # der Handelstag endet um 22 Uhr UTC, wie im Rückblick
MINDEST_TAGE = 150
MERKEN = pd.Timedelta(days=5)


def tagestrend(stunden: pd.DataFrame, now: pd.Timestamp, spanne: int = 50) -> tuple[int, str]:
    """1, wenn der letzte fertige Tagesschluss über seinem EMA 50 liegt und der EMA 50 gestiegen ist, -1 gespiegelt, sonst 0. Dazu der
    Tag, aus dem das kommt. Dieselbe Rechnung wie im Rückblick (Projektordner bot-rat/2026-12-25-staffel/rechne.py)."""
    s = stunden["close"].astype(float)
    tage = s.groupby((s.index + pd.Timedelta(hours=24) - TAG_ENDE).floor("D")).last()
    tage = tage[(tage.index.weekday < 5) & (tage.index + TAG_ENDE <= now - pd.Timedelta(minutes=1))]
    if len(tage) < MINDEST_TAGE or tage.index[-1] + TAG_ENDE < now - pd.Timedelta(days=5):
        raise ub.Warte("Stundenkerzen nicht lesbar (zu wenig Tage)")
    ema = tage.ewm(span=spanne, adjust=False).mean()
    schluss, jetzt, davor = tage.iloc[-1], ema.iloc[-1], ema.iloc[-2]
    d = 1 if schluss > jetzt > davor else -1 if schluss < jetzt < davor else 0
    return d, str(tage.index[-1].date())


def termin_nah(now: pd.Timestamp, werte: dict, events: pd.DataFrame | None = None) -> str | None:
    """Der US-Termin, wegen dem jetzt kein Einstieg erlaubt ist. Reicht der Kalender nicht weit genug, ist auch keiner erlaubt."""
    ev = us_termine.load() if events is None else events
    if any((us_termine.last_date(ev, a) or pd.Timestamp(0)) < now for a in us_termine.ARTEN):
        return "US-Termine in gold/v2/termine.yaml sind abgelaufen"
    nah = ev[(ev["utc"] >= now - pd.Timedelta(minutes=werte["termin_nach_min"]))
             & (ev["utc"] <= now + pd.Timedelta(minutes=werte["termin_vor_min"]))]
    return None if nah.empty else f"US-Termin um {nah['utc'].iloc[0]:%d.%m. %H:%M} UTC ({nah['art'].iloc[0]})"


def quelle_lesen(pfad: Path = QUELLE) -> dict[str, dict] | None:
    """Die offenen Trades der Groß-Box, Schlüssel ist die Deal-ID ihres ersten Teils. None, wenn die Datei nicht lesbar ist. Liegt beim
    Broker kein Teil mehr und fehlt nur noch ein Schlusskurs (weg_seit), ist die Groß-Box raus."""
    try:
        out = {}
        for t in json.loads(pfad.read_text(encoding="utf-8"))["offen"]:
            if not any(x["offen"] and not x.get("weg_seit") for x in t["teile"]):
                continue
            d, teil = int(t["richtung"]), t["teile"][0]
            out[str(teil["dealId"])] = {"id": t["id"], "richtung": d, "zeit": pd.Timestamp(t["opened_utc"]),
                                        "stop": round(float(teil["entry"]) - d * float(t["dist"]), 2)}
        return out
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def neue(quelle: dict[str, dict] | None, st: dict) -> list[tuple[str, dict]]:
    """Trades der Groß-Box, über die noch nicht entschieden ist, die älteste zuerst. Nur was nach dem Start dieses Bots kam."""
    start, da = st.get("start"), st.get("gesehen") or {}
    if not start:
        return []
    return sorted(((k, x) for k, x in (quelle or {}).items() if k not in da and x["zeit"] >= pd.Timestamp(start)),
                  key=lambda kx: kx[1]["zeit"])


def faellig(st: dict, quelle: dict[str, dict] | None, now: pd.Timestamp) -> bool:
    """Muss der Bot in diesem Lauf zu Capital.com? Ohne offenen Trade und ohne neuen Trade der Groß-Box nicht."""
    if ub.gold_zu(now):
        return False
    m = (st.get("maerkte") or {}).get("GOLD") or {}
    return bool(not st.get("start") or m.get("trade") or m.get("ungeklaert") or neue(quelle, st))


class Lauf(ub.Lauf):
    def __init__(self, konto: ub.Konto, state: dict, r: dict | None, quelle: dict[str, dict] | None):
        super().__init__(BOT, konto, state, r)
        self.quelle, self.neu = quelle, None
        alt_ = {k: t for k, t in (self.st.get("gesehen") or {}).items() if self.now - pd.Timestamp(t) < MERKEN or k in (quelle or {})}
        self.st["gesehen"] = alt_

    def nur_mein_konto(self) -> None:
        if not KONTO or str(self.client.account_id) != KONTO:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    # ---- offener Trade ----

    def uebernehmen(self, p: dict, plan: dict, opened_utc: str) -> None:
        super().uebernehmen(p, plan, opened_utc)
        self.mst["trade"].update({k: plan.get(k) for k in ("quelle", "trend")})

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        super().abschluss(tr, level, grund, wann, quelle=tr.get("quelle"), trend=tr.get("trend"), ziel=tr.get("ziel"), **mehr)

    def fuehren(self) -> None:
        """Ist der Trade der Groß-Box zu, geht dieser auch raus. Ist ihre Datei nicht lesbar, bleibt er liegen, Stop und Ziel liegen beim
        Broker."""
        tr = self.mst.get("trade")
        if tr and not tr.get("weg_seit") and self.quelle is not None and tr.get("quelle") not in self.quelle:
            if not self.q.tradeable:
                return self.warte("Groß-Box ist raus, Markt zu")
            self.schliesse(tr, "groß-box zu")
            return None
        return super().fuehren()

    # ---- neuer Trade ----

    def fertig(self, ergebnis: str, **kw) -> None:
        super().fertig(ergebnis, **kw)
        self.st["gesehen"][self.neu] = self.stamp

    def pruefen(self) -> None:
        """Für jeden neuen Trade der Groß-Box genau einmal: Passt er, und darf der Bot ihn nehmen?"""
        if self.quelle is None:
            return self.warte("Trades der Groß-Box nicht lesbar")
        for self.neu, x in neue(self.quelle, self.st):
            self.t_g = x["zeit"]
            if self.now - self.t_g > FRIST:
                wartet = self.mst.get("wartet")
                self.fertig(ub.VERFALLEN + (f" ({wartet})" if wartet else ""))
            elif self.mst.get("trade") or self.mst.get("ungeklaert"):
                self.fertig("ein Trade ist offen, höchstens einer")
            elif not self.q.tradeable:
                self.fertig("Markt zu")
            else:
                try:
                    self.eine(x)
                except ub.Warte as err:
                    self.mst["wartet"] = str(err)
                    self.warte(str(err))
        return None

    def eine(self, x: dict) -> None:
        w, d, q = self.r["werte"], x["richtung"], self.q
        termin = termin_nah(self.now, w)
        if termin:
            return self.fertig(f"kein Einstieg, {termin}")
        trend, tag = self.trend(w["trend_ema"])
        info = {"trend": trend, "trend_tag": tag}
        if trend != d:
            return self.fertig("gegen den Tagestrend" if trend else "kein klarer Tagestrend", **info)
        ein = q.offer if d > 0 else q.bid
        r1 = d * (ein - x["stop"])                           # 1 R, vom eigenen Einstieg bis zum Stop der Groß-Box
        if r1 < w["mindest_spreads"] * (q.offer - q.bid) or r1 <= 0:
            return self.fertig("Stop der Groß-Box zu nah am Kurs", **info)
        ziel = ein + d * w["ziel_r"] * r1
        return self.einstieg(d, d * (q.bid - x["stop"]), d * (ziel - q.bid), info, mass=r1, quelle=self.neu, trend=trend)

    def trend(self, spanne: int) -> tuple[int, str]:
        try:
            st = kb.stundenkerzen(self.client, self.epic, self.now - pd.Timedelta(days=TAGE), self.now)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            raise ub.Warte("Stundenkerzen nicht lesbar") from err
        if not len(st) or not np.isfinite(st["close"].astype(float)).all():
            raise ub.Warte("Stundenkerzen nicht lesbar")
        return tagestrend(st, self.now, spanne)


def buecher(journal: Path) -> dict[str, str]:
    """Nummer der Position -> Bot, für alle offenen Trades aller Bots. Ist ein Buch nicht lesbar, ist die Liste leer."""
    with contextlib.suppress(Exception):
        return {d: x["bot"] for d, x in abgleich.buch(journal).items()}
    return {}


def run(client, state: dict, now: datetime, send_orders: bool = True, quelle: dict[str, dict] | None = None,
        deals: dict[str, str] | None = None) -> Lauf:
    """Ein Lauf auf Account 1. Danach ist wieder das Konto von vorher aktiv. deals sind die offenen Trades aller Bots (buecher)."""
    if not KONTO or KONTO.endswith(grossbox_bot.HAUPT_ENDUNG):
        raise RuntimeError(f"{KONTO_NAME} ist falsch eingetragen, nichts gehandelt")
    da = next((a for a in client.accounts() if str(a.get("accountId")) == KONTO), None)
    if da is None:
        raise RuntimeError(f"{KONTO_NAME} nicht gefunden, nichts gehandelt")
    vorher = client.account_id
    client.switch_account(KONTO)
    try:
        konto = ub.Konto(client, now, send_orders, kb._num((da.get("balance") or {}).get("available")), ub.Tageswerte())
        konto.deals = dict(deals or {})
        lauf = Lauf(konto, state, ub.regeln(BOT), quelle)
        try:
            lauf.laufen()
        except Exception as err:            # noqa: BLE001 - was der Lauf bis hierhin tat, muss ins Journal
            lauf.ev("Fehler", fehler=f"{type(err).__name__}: {str(err)[:200]}")
        return lauf
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != KONTO:
                client.switch_account(vorher)


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print(f"Keine Capital.com-Zugangsdaten, {BOT.name} übersprungen")
        return 0
    journal = ROOT / "journal"
    st, quelle, now = ub._lies(journal / BOT_ID / "state.json"), quelle_lesen(), datetime.now(timezone.utc)
    if not args.dry_run and not faellig(st, quelle, kb._jetzt(now)):
        print(f"{BOT.name}: nichts zu tun")
        return 0
    client = CapitalClient(*creds, environment="demo")
    client.login()
    try:
        lauf = run(client, st, now, send_orders=not args.dry_run, quelle=quelle, deals=buecher(journal))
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
