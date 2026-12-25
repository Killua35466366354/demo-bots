"""Mit der Nachricht (mit-nachricht): kopiert nur Trades, die nach einer großen US-Zahl in ihre Richtung gehen. Nur Capital.com-DEMO.

Kirons Worte vom 25.12.2026 19:14 UTC: "versuche das Glück mitzunehmen und versuche vielleicht auch das Glück auf irgendeine Art und Weise zu
verstehen". Übungs-Bot nach Regel 14 in CLAUDE.md. Er ist ein Kopierer (suche/buendel_bot.py, --regel suche/VORAB_mit_nachricht_bot.yaml).

So entscheidet er:
- Die Termine sind Fed-Entscheid, Inflation (CPI) und Arbeitsmarkt (NFP) aus gold/v2/termine.yaml.
- Die Richtung ist der Kurs eine Stunde nach dem Termin gegen den Kurs kurz davor, gemessen im Markt des Trades.
- Kopiert wird ein Trade, den die Quelle 65 Minuten bis 24 Stunden nach dem letzten Termin öffnet und der in diese Richtung geht. Alles andere nicht.

Größe, Stop, Ziel, Ausstieg und Buchen sind die geprüften Teile des Kopierers. Kein Netz außer in Richtung.kerzen."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd

from gold.v2 import termine
from suche import gold_karte

BOT_ID = "mit-nachricht"
FELD = "nachricht"                          # so heißt der Abschnitt in der Regeldatei und das Feld an jeder Kopie
KERZE = pd.Timedelta(minutes=5)
FMT = "%Y-%m-%dT%H:%M:%S"


@lru_cache(maxsize=1)
def kalender() -> pd.DataFrame:
    """Spalten utc und art, sortiert."""
    return termine.load()


def letzter_termin(t: pd.Timestamp, kal: pd.DataFrame, ab_minuten: int, bis_stunden: float) -> tuple[pd.Timestamp, str] | None:
    """Der letzte Termin, der zur Zeit t mindestens ab_minuten her ist. None, wenn es keinen gibt oder er länger als bis_stunden her ist."""
    i = int(kal.utc.searchsorted(t - pd.Timedelta(minutes=ab_minuten), side="right")) - 1
    if i < 0 or t - kal.utc.iloc[i] > pd.Timedelta(hours=bis_stunden):
        return None
    return kal.utc.iloc[i], str(kal.art.iloc[i])


def richtung(k: pd.DataFrame, z: pd.Timestamp, minuten: int, alt_minuten: int) -> int:
    """1 oder -1: Schluss der letzten 5-Minuten-Kerze vor z + minuten gegen die Eröffnung der letzten Kerze vor z. 0, wenn der Markt da nicht handelte
    oder sich nichts bewegte. k: fertige Kerzen (open, close), Index ist der Beginn der Kerze in UTC."""
    v, n = int(k.index.searchsorted(z)) - 1, int(k.index.searchsorted(z + pd.Timedelta(minutes=minuten))) - 1
    if v < 0 or n <= v or z - k.index[v] > pd.Timedelta(minutes=alt_minuten):
        return 0
    return int(np.sign(k.close.iloc[n] - k.open.iloc[v]))


class Richtung:
    """Ein Lauf des Kopierers mit-nachricht. `lauf` ist suche.buendel_bot.Lauf. Liest Kerzen nur, wenn nach einem Termin ein neuer Trade da ist."""

    def __init__(self, lauf):
        self.lauf = lauf
        self.regel = lauf.regel[FELD]
        self.maerkte = {bot: set(m["maerkte"]) for bot, m in lauf.regel["mitglieder"].items()}

    def kerzen(self, epic: str, ab: pd.Timestamp) -> pd.DataFrame:
        from gold.bot.rules import bars_from_prices
        zahl = min(1000, math.ceil((self.lauf.now - ab) / KERZE) + 3)
        k, _ = bars_from_prices(self.lauf.client.prices(epic, "MINUTE_5", zahl), self.lauf.now.to_pydatetime(), "5min")
        if k.empty:
            raise ValueError("keine Kerzen")
        return k

    def seite(self, epic: str, z: pd.Timestamp) -> int:
        """Die Richtung des Marktes nach dem Termin z, je Markt und Termin nur einmal gerechnet und im Zustand gemerkt."""
        merk = self.lauf.st.setdefault("richtungen", {})
        name = f"{z.strftime(FMT)} {epic}"
        if name not in merk:
            r = self.regel["richtung"]
            alt = int(r["kerze_davor_hoechstens_minuten"])
            merk[name] = richtung(self.kerzen(epic, z - pd.Timedelta(minutes=alt)), z, int(r["minuten"]), alt)
            grenze = (self.lauf.now - pd.Timedelta(days=30)).strftime(FMT)
            self.lauf.st["richtungen"] = {k: v for k, v in merk.items() if k >= grenze}
            self.lauf.ev("Richtung nach Termin", termin=z.strftime(FMT), epic=epic, richtung=merk[name])
        return merk[name]

    def pause(self) -> str | None:
        """Ab pause_ab_eur seit dem Start öffnet er nichts Neues mehr, zurück nur mit Kirons Wort. Offene Kopien laufen zu Ende."""
        st, grenze = self.lauf.st, float(self.regel["pause_ab_eur"])
        if not st.get("pausiert") and float(st.get("summe_eur") or 0) <= grenze:
            st["pausiert"] = {"seit": self.lauf.stamp, "grund": f"{float(st['summe_eur']):.2f} € seit dem Start, Grenze {grenze:.0f} €"}
            self.lauf.ev("Pause", **st["pausiert"])
        return f"Pause: {st['pausiert']['grund']}" if st.get("pausiert") else None

    def einsatz(self, d: dict, epic: str, seite: int, t: pd.Timestamp, margin_je_euro: float, frei: float | None, raus: dict) -> dict:
        """Voller Einsatz oder ein Grund, warum es keine Kopie gibt. Gleiche Form wie suche.verbund.Einsatz.einsatz."""
        plan = {"trade": str(d.get("trade") or d["dealId"])}
        ab, r = pd.Timestamp(self.regel["ab_utc"]), self.regel["fenster"]
        if t < ab:
            return {**plan, "grund": f"zählt erst ab dem {ab:%d.%m.%Y}"}
        if epic not in self.maerkte.get(d["bot"], ()):
            return {**plan, "grund": f"Markt {epic} gehört nicht dazu"}
        pause = self.pause()
        if pause:
            return {**plan, "grund": pause}
        termin = letzter_termin(t, kalender(), int(r["ab_minuten"]), float(r["bis_stunden"]))
        if termin is None:
            return {**plan, "grund": f"kein großer US-Termin in den {r['bis_stunden']} Stunden davor"}
        z, art = termin
        plan.update(termin=z.strftime(FMT), art=art)
        try:
            markt = self.seite(epic, z)
        except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder, bis die Frist um ist
            self.lauf.ev("Kerzen nicht lesbar", epic=epic, fehler=f"{type(err).__name__}: {str(err)[:200]}")
            return {**plan, "warten": True}
        if markt != seite:
            return {**plan, "grund": "gegen die Richtung nach dem Termin" if markt else "nach dem Termin keine Richtung"}
        offen = gold_karte.offene_trades(self.lauf.st, FELD)
        if plan["trade"] not in offen and len(offen) >= int(self.regel["hoechstens"]):
            return {**plan, "grund": f"schon {self.regel['hoechstens']} Trades offen"}
        return {**plan, "einsatz": 1.0, "ziel_eur": round(self.lauf.risiko_jetzt() * float(d.get("anteil") or 1.0), 4)}

    def stand(self) -> dict:
        """Was gerade gilt, für die Karte im Journal: bis wann die Liste der Termine reicht und die letzten Richtungen."""
        ende = kalender().groupby("art").utc.max().min()
        naechster = kalender().utc[kalender().utc > self.lauf.now]
        return {"naechster_termin": naechster.iloc[0].strftime(FMT) if len(naechster) else None, "termine_bis": ende.strftime("%Y-%m-%d"),
                "richtungen": dict(sorted((self.lauf.st.get("richtungen") or {}).items())[-6:])}
