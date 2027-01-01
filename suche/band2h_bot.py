"""Ausbruch aus dem 2-Stunden-Band (band-ausbruch2h) auf dem Demokonto "Account 4". Nur Demo, nie echtes Geld.

Übungs-Bot nach Regel 14 in CLAUDE.md, kein versiegelter Test ist bestanden. Kirons Worte vom 25.12.2026 14:33 UTC (gekürzt): für jeden Markt
eine eigene Strategie, und 16:13 UTC: Märkte heraus, "wo die Gebühren so hoch sind". Übrig blieben die billigen Märkte, hier US100, US500 und
Dollar/Yen.

Schließt eine 2-Stunden-Kerze außerhalb des Bollinger-Bands (20 Kerzen, 2 Streuungen) und steht der RSI 14 über 70 oder unter 30, geht der Bot zum
Markt mit der Bewegung.

| Markt | Seite | Tagestrend | Stop | Ziel | Ausstieg |
|---|---|---|---|---|---|
| US100 | nur Kauf | egal | 1 ATR | 1 Stop-Abstand | nach 8 Stunden |
| US500 | nur Kauf | nur mit ihm | 1 ATR | 3 Stop-Abstände | nach 24 Stunden |
| Dollar/Yen | beide | nur mit ihm | 2 ATR | keins | nach 8 Stunden |

Die Kerzen beginnen um 18 Uhr New York, alle zwei Stunden endet eine. ATR 14 kommt aus denselben Kerzen. Je Markt höchstens ein Trade. Order,
Schluss, Buchen und Abgleich sind die geprüften Teile aus suche/uebung_bots.py und suche/krypto4h_bot.py. Der Rückblick (suche/band2h_rueckblick.py)
ruft dieselbe Regel auf. Regeln suche/VORAB_band_ausbruch2h.yaml, ohne passende Prüfsumme öffnet er nichts. Er schreibt nur
journal/band-ausbruch2h/ und journal/band-ausbruch2h.json und meldet sich nur bei Capital.com an, wenn es etwas zu tun gibt.

    python -m suche.band2h_bot [--dry-run]
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from suche import krypto4h_bot as kb
from suche import uebung_bots as ub
from suche import uebung_regeln as ur

ROOT = ub.ROOT
KONTO_NAME = "Account 4"                   # geteilt mit gold-ausbruch4h, das nur Gold handelt
BOT = ub.Bot("band-ausbruch2h", "Ausbruch aus dem 2-Std.-Band", "band2h", ("US100", "US500", "USDJPY"), KONTO_NAME)
BOT_ID, VORAB, KEY = BOT.bot_id, BOT.vorab, BOT.key
KERZE = pd.Timedelta(hours=2)
BEGINN = 18                                # Uhr New York, hier beginnt die erste Kerze des Handelstags
# Zwischen 17 und 18 Uhr New York fehlt bei US100 und US500 manchmal die Stundenkerze. In den Kursen des Rückblicks ist dort immer Pause, Capital.com
# handelt an fast allen Tagen durch (Dezember 2025 bis November 2026 von Montag bis Donnerstag an 184 von 186 Tagen).
MIT_PAUSE = ("US100", "US500")
TAGE_BAND, TAGE_TREND = 39, 300            # Kalendertage Stundenkerzen für Band, RSI und ATR und für den Tagestrend


def konto_id(konten_daten: dict | None = None) -> str:
    """Die volle Kontonummer von Account 4 aus journal/konten.json, gesucht nach dem Namen. Nie abgetippt, nie ausgegeben."""
    from suche.mitnutzer import konto_nach_name
    return konto_nach_name(KONTO_NAME, konten_daten)


KONTO = konto_id()


# --------------------------------------------------------------------------------------------------------------------
# Regel (ohne Netz)

def grenze(now: pd.Timestamp) -> pd.Timestamp:
    """Das Ende der letzten fertigen 2-Stunden-Kerze als UTC. In New York sind das immer die geraden Stunden."""
    voll = pd.Timestamp(now).floor("1h")
    return voll - pd.Timedelta(hours=int(ur._ort([voll], ur.NY)[0].hour) % 2)


def ohne_kerze(sym: str, t_g: pd.Timestamp) -> bool:
    """Sonntag 18 Uhr New York ging bei den Indizes keine Kerze zu Ende, die Woche beginnt gerade erst."""
    ny = ur._ort([t_g], ur.NY)[0]
    return sym in MIT_PAUSE and ny.weekday() == 6 and ny.hour == BEGINN


def kerzen(st: pd.DataFrame) -> pd.DataFrame:
    """2-Stunden-Kerzen ab 18 Uhr New York aus Stundenkerzen. Der Index ist ihr Ende in UTC. Kerzen ohne Kurse gibt es nicht."""
    ende = st.index + ur.STUNDE * np.where(ur._ort(st.index, ur.NY).hour % 2 == 0, 2, 1)
    return st.groupby(ende).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))


def signale(st: pd.DataFrame, m: dict, w: dict) -> pd.DataFrame:
    """Alle Ausbrüche eines Markts ohne den Tagestrend: Richtung d, Stop-Abstand sd und Ziel-Abstand zd (0 heißt keins)."""
    k = kerzen(st)
    c = k["close"]
    mitte, streu, dc, vor = c.rolling(w["band_n"]).mean(), c.rolling(w["band_n"]).std(ddof=0), c.diff(), c.shift(1)
    auf, ab = ur._wilder(dc.clip(lower=0), 14), ur._wilder((-dc).clip(lower=0), 14)
    rsi = np.where(ab == 0, 100.0, 100 - 100 / (1 + auf / ab.where(ab > 0)))
    atr = ur._wilder(np.fmax(k["high"] - k["low"], np.fmax((k["high"] - vor).abs(), (k["low"] - vor).abs())), 14)
    d = np.where((c > mitte + w["band_breite"] * streu) & (rsi > w["rsi"]), 1,
                 np.where((c < mitte - w["band_breite"] * streu) & (rsi < 100 - w["rsi"]), -1, 0))
    if m["seite"] == "Kauf":
        d = np.maximum(d, 0)
    aus = ur._aus(k.index, d, m["stop_atr"] * atr.to_numpy(), np.arange(len(k)) > w["vorlauf_kerzen"])
    return aus.assign(zd=m["ziel_stops"] * aus["sd"])


def tagestrend(st: pd.DataFrame, t) -> np.ndarray:
    """Tagestrend am Ende des letzten Handelstags vor t, wie bei den anderen Bots (Schluss gegen EMA 50, EMA gegen vor fünf Tagen)."""
    return ur.vom_vortag(ur.tage(st, False), t)[1]


# --------------------------------------------------------------------------------------------------------------------
# Wann er zu Capital.com muss

def gestartet(t_g: pd.Timestamp, r: dict) -> bool:
    return t_g >= pd.Timestamp(r["werte"]["ab_utc"])


def faellig(st: dict, now: pd.Timestamp, r: dict | None) -> bool:
    """Nur mit offenem Trade oder nach dem Ende einer Kerze, über die noch nicht entschieden ist. Am Wochenende nie."""
    if ub.gold_zu(now):                    # Indizes und Währungen haben dieselbe Woche wie Gold
        return False
    m = st.get("maerkte") or {}
    if any(x.get("trade") or x.get("ungeklaert") for x in m.values()):
        return True
    t_g = grenze(now)
    return bool(r) and gestartet(t_g, r) and any((m.get(s) or {}).get("letzte_grenze") != str(t_g) for s in BOT.maerkte)


def leer(st: dict, now: pd.Timestamp) -> dict:
    """Der erste Stand vor dem Start, damit die Übersicht den Bot schon zeigt."""
    st = copy.deepcopy(st or {})
    for k, v in (("format", 1), ("start", now.isoformat(timespec="seconds")), ("summe_r", 0.0), ("trades", 0), ("maerkte", {})):
        st.setdefault(k, v)
    for s in BOT.maerkte:
        st["maerkte"].setdefault(s, {"trade": None})
    return st


def status(st: dict, r: dict | None, now: pd.Timestamp) -> str:
    text = ub.status(BOT, st, r)
    if r is not None and not gestartet(grenze(now), r) and text.startswith("kein Trade offen"):
        return f"wartet auf den Start am {pd.Timestamp(r['werte']['ab_utc']):%d.%m.%Y}"
    return text


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Lauf(ub.Lauf):
    def __init__(self, konto: ub.Konto, state: dict, r: dict | None):
        super().__init__(BOT, konto, state, r)
        self.eben_zu: set[str] = set()       # Märkte, deren Trade dieser Lauf nach der Uhr geschlossen hat
        if r is not None:
            self.risiko = float(r["risiko_eur"])

    def nur_mein_konto(self) -> None:
        if not KONTO or str(self.client.account_id) != KONTO:
            raise RuntimeError(f"aktives Konto ist nicht {KONTO_NAME}, nichts gesendet")

    def abschluss(self, tr: dict, level: float, grund: str, wann: pd.Timestamp, **mehr) -> None:
        super().abschluss(tr, level, grund, wann, **mehr)
        if grund == "zeit":
            self.eben_zu.add(self.sym)

    def zeitpunkt(self) -> pd.Timestamp:
        return grenze(self.now)

    def pruefen(self) -> None:
        if not gestartet(self.zeitpunkt(), self.r):
            return
        self.t_g = self.zeitpunkt()
        if self.sym in self.eben_zu and self.mst.get("letzte_grenze") != str(self.t_g):
            return self.fertig("Trade ging eben zu, die nächste Kerze zählt wieder")      # so rechnet auch der Rückblick
        if ohne_kerze(self.sym, self.t_g):
            return self.fertig("die Woche beginnt, die erste Kerze läuft noch")
        super().pruefen()

    def lage_band2h(self, w: dict):
        m = w["maerkte"][self.sym]
        st = self.stunden_bis_grenze(TAGE_BAND)
        s = signale(st, m, w)
        if self.t_g not in s.index:
            return None, {}
        z = s.loc[self.t_g]
        d, info = int(z["d"]), {}
        if m["trend"]:                       # der Tagestrend braucht viele Kerzen, darum fragt der Bot ihn nur bei einem Ausbruch ab
            t = int(self.trend())
            info = {"trend": t}
            if t != d:
                return None, {"grund": f"Ausbruch gegen den Tagestrend ({ub.SEITE[d]})", **info}
        return (d, float(z["sd"]), float(z["zd"])), info

    def stunden_bis_grenze(self, tage: int) -> pd.DataFrame:
        """Stundenkerzen bis zum Ende der Signalkerze. Fehlt die letzte noch, wartet der Bot auf den nächsten Lauf."""
        try:
            st = kb.stundenkerzen(self.client, self.epic, self.now - pd.Timedelta(days=tage), self.now)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder
            raise ub.Warte("Stundenkerzen nicht lesbar") from err
        st = st[st.index < self.t_g]
        kurz = self.sym in MIT_PAUSE and ur._ort([self.t_g], ur.NY)[0].hour == BEGINN
        if not len(st) or st.index[-1] not in [self.t_g - ur.STUNDE * n for n in ((1, 2) if kurz else (1,))]:
            raise ub.Warte("die letzte Stundenkerze fehlt noch")
        return st

    def trend(self) -> int:
        st = self.stunden_bis_grenze(TAGE_TREND)
        if len(ur.tage(st, False)) < ur.VORLAUF_TAGE + 15:
            raise ub.Warte("Stundenkerzen nicht lesbar (zu wenig Tage)")
        return int(tagestrend(st, [self.t_g])[0])

    def einstieg(self, d: int, dist: float, zd: float, info: dict, **mehr) -> None:
        if self.konto.positionen(self.epic):          # diesen Markt handelt auf dem Konto sonst niemand
            return self.fertig("Lage da, aber auf dem Konto liegt schon eine Position in diesem Markt, die nicht im Journal steht", **info)
        satz = self.r["werte"]["maerkte"][self.sym]["nacht_pro_jahr"][ub.SEITE[d].lower()]
        super().einstieg(d, dist, zd, info, satz_nacht=float(satz), **mehr)

    def bis(self) -> pd.Timestamp:
        """Nach der Haltezeit. Fällt das ins Wochenende, schließt der erste Lauf, sobald der Markt wieder offen ist."""
        return self.t_g + pd.Timedelta(hours=self.r["werte"]["maerkte"][self.sym]["halte_std"])


def run(client, state: dict, now: datetime, send_orders: bool = True) -> Lauf:
    """Ein Lauf auf Account 4. Danach ist wieder das Konto von vorher aktiv."""
    if not KONTO or KONTO.endswith(kb.HAUPT_ENDUNG):
        raise RuntimeError(f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt")
    da = next((a for a in client.accounts() if str(a.get("accountId")) == KONTO), None)
    if da is None:
        raise RuntimeError(f"{KONTO_NAME} nicht gefunden, nichts gehandelt")
    vorher = client.account_id
    client.switch_account(KONTO)
    try:
        konto = ub.Konto(client, now, send_orders, kb._num((da.get("balance") or {}).get("available")), ub.Tageswerte())
        lauf = Lauf(konto, state, ub.regeln(BOT))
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
    journal = ROOT / "journal"
    st, now, r = ub._lies(journal / BOT_ID / "state.json"), datetime.now(timezone.utc), ub.regeln(BOT)
    jetzt = kb._jetzt(now)
    if not faellig(st, jetzt, r):
        neu = leer(st, jetzt)
        print(f"{BOT.name}: nichts zu tun, {status(neu, r, jetzt)}")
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
        lauf = run(client, st, now, send_orders=not args.dry_run)
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    print(json.dumps({"bot": BOT_ID, "ereignisse": lauf.log, "fertig": lauf.fertige, "status": status(lauf.st, lauf.r, jetzt), "blick": lauf.blick},
                     ensure_ascii=False, default=str))
    if not args.dry_run:
        ub.schreiben(BOT, lauf.st, lauf.log, lauf.fertige, lauf.blick, journal)
    return 1 if any(e["event"] == "Fehler" for e in lauf.log) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
