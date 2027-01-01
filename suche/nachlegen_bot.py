"""Nachlegen beim Comeback (nachlegen) auf dem Demokonto "Account 1". Nur Demo, nie echtes Geld.

Kirons Worte vom 25.12.2026 17:28 UTC: "nicht immer direkt umdrehst, sondern eventuell abschätzt, wann [...] so, dass es eventuell noch mehr
Profit macht". Um 18:03 UTC: früher starten, vorher viel Prüfung, auf Demo dann "direkt im vollen Ausmaß". Übungs-Bot nach Regel 14 in CLAUDE.md.

Der Bot erfindet kein Signal. Er schaut den Trades von sieben anderen Demo-Bots zu:
- War ein Trade mindestens einen halben Stop-Abstand im Minus und schließt danach eine 5-Minuten-Kerze einen viertel Stop-Abstand im Plus, setzt er
  mit eigenem Geld ein zweites Mal auf denselben Trade. Gemessen wird am Kaufkurs und am ersten Stop der Quelle.
- 5 € Risiko bis zum ersten Stop der Quelle. Stop, Ziel und Ausstieg wie die Quelle. Nie zu einem schlechteren Kurs als ihr erster Kauf, höchstens
  einmal je Trade, höchstens vier Trades zugleich.
- Die Groß-Box hält ihren Trade in zwei Stücken. Jedes Stück bekommt eine Kopie mit seinem Anteil, gezählt wird ein Trade.

Order, Führen, Schließen und Buchen einer Kopie sind die geprüften Teile aus suche/buendel_bot.py, dort ändert dieser Bot nichts. Regeln
suche/VORAB_nachlegen_bot.yaml, ohne passende Prüfsumme kopiert er nichts Neues. Er schreibt nur journal/nachlegen/ und journal/nachlegen.json.

Auf "Account 1" handeln auch die Scalper, die Gold-Staffel mit genaueren Einstiegen und Short nach Spätmeldung. Ein Scalper öffnet nichts, solange
eine fremde Position auf seinem Markt liegt. Darum kopiert der Bot dort nur den eigenen Trade des Scalpers, den er höchstens einmal am Tag macht, und
nie Index-Trades anderer Bots.

    python -m suche.nachlegen_bot [--dry-run]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from suche import abgleich, gold_karte
from suche import buendel_bot as bb
from suche.mitnutzer import konto_nach_name

ROOT = bb.ROOT
J = bb.J
BOT_ID = "nachlegen"
NAME = "Nachlegen beim Comeback"
KONTO_NAME = "Account 1"
KONTO = konto_nach_name(KONTO_NAME)        # nach dem Namen aus journal/konten.json, nie abgetippt und nie ausgegeben
VORAB = ROOT / "suche" / "VORAB_nachlegen_bot.yaml"
KEY = "VORAB_nachlegen_bot sha256 "
KERZE = pd.Timedelta(minutes=5)
FELD = "plan"                              # unter diesem Namen steht am Trade, zu welchem Trade der Quelle eine Kopie gehört (gold_karte.je_trade)


# --------------------------------------------------------------------------------------------------------------------
# Das Signal (ohne Netz)

def pruefe(b: dict, kerzen: pd.DataFrame, spread: pd.Series, minus_r: float, plus_r: float) -> None:
    """Geht die neuen fertigen 5-Minuten-Kerzen (Bid) durch und merkt sich in `b`, wann der Trade zum ersten Mal minus_r im Minus war (`tief_ab`)
    und wann danach die erste Kerze plus_r im Plus schloss (`signal_ab`, Ende der Kerze). Die Kerze des Einstiegs zählt nicht, und die Kerze des
    Tiefs ist nie zugleich das Comeback. Gerechnet wird mit dem Kurs, zu dem die Quelle jetzt schließen könnte: Kauf am Bid, Verkauf am Ask."""
    d, einstieg, dist = int(b["richtung"]), float(b["entry"]), float(b["dist"])
    neu = kerzen[kerzen.index > pd.Timestamp(b["bis"])]
    for zeit, k in neu.iterrows():
        sp = float(spread[zeit])
        schlecht = (k["low"] - einstieg) / dist if d > 0 else (einstieg - k["high"] - sp) / dist
        schluss = (k["close"] - einstieg) / dist if d > 0 else (einstieg - k["close"] - sp) / dist
        b["bis"] = zeit.strftime(bb.FMT)
        if not b.get("tief_ab"):
            if schlecht <= -minus_r:
                b["tief_ab"] = zeit.strftime(bb.FMT)
        elif schluss >= plus_r:
            b["signal_ab"] = (zeit + KERZE).strftime(bb.FMT)
            return


def trade_von(d: dict) -> str:
    """Der Trade der Quelle, zu dem eine Position gehört: bei der Groß-Box die Nummer ihres ersten Stücks, sonst die eigene."""
    return str(d.get("trade") or d["dealId"])


class Einsatz:
    """Sagt bb.Lauf.neue(), wie viel Euro eine Kopie riskiert. Den Plan je Position schreibt Lauf.nachlegen()."""

    def __init__(self):
        self.plaene: dict[str, dict] = {}

    def einsatz(self, d: dict, *_) -> dict:
        return dict(self.plaene[d["dealId"]])


# --------------------------------------------------------------------------------------------------------------------
# Ein Lauf

class Lauf(bb.Lauf):
    """Wie ein Kopierer, aber eine Kopie entsteht erst beim Comeback und nicht beim Einstieg der Quelle."""

    def __init__(self, client, state: dict, now: datetime, regel: dict, send_orders: bool = True, siegel: bool = True):
        super().__init__(client, state, now, regel, send_orders, siegel)
        self.konto = KONTO
        self.signal = regel["signal"]
        self.plan_feld, self.einsatz = FELD, Einsatz()
        self.frist = pd.Timedelta(days=3650)     # der Trade der Quelle darf alt sein, frisch sein muss das Comeback
        self.st.setdefault("beobachtet", {})

    def beobachte(self, deals: list[dict], gelesen: set[str], quell_pos: dict) -> None:
        """Merkt sich jeden neuen Trade der Mitglieder mit Kaufkurs und erstem Stop. Wer beim ersten Blick schon zu alt ist, dessen Stop kann sich
        bewegt haben, den lässt er aus."""
        merk, m = self.st["beobachtet"], self.regel["mitglieder"]
        for d in deals:
            qd, trade, p = d["dealId"], trade_von(d), quell_pos.get(d["dealId"])
            if trade in merk or qd in self.st["kopien"] or qd in self.st["gesehen"] or p is None:
                continue
            pos, mk = p.get("position") or {}, p.get("market") or {}
            epic = str(mk.get("epic") or pos.get("epic") or "")
            seite = 1 if str(pos.get("direction")).upper() == "BUY" else -1
            auf = bb._zeit(pos.get("createdDateUTC") or pos.get("createdDate"))
            level, stop = bb._num(pos.get("level")), bb._num(pos.get("stopLevel"))
            minuten = int(self.signal["sehen_minuten"])
            if epic not in m[d["bot"]]["maerkte"]:
                self.merke(qd, d["bot"], f"Markt {epic or '?'} gehört nicht dazu")
            elif auf is None or self.now - auf > pd.Timedelta(minutes=minuten):
                self.merke(qd, d["bot"], f"beim ersten Blick älter als {minuten} Minuten")
            elif level is None or stop is None or seite * (level - stop) <= 0:
                self.merke(qd, d["bot"], "Quelle ohne Stop")
            else:
                merk[trade] = {"quelle": d["bot"], "epic": epic, "richtung": seite, "entry": level, "stop": stop,
                               "dist": round(seite * (level - stop), 8), "opened_utc": auf.strftime(bb.FMT),
                               "bis": auf.floor("5min").strftime(bb.FMT)}
        offen = {trade_von(d) for d in deals}
        self.st["beobachtet"] = {k: b for k, b in merk.items() if k in offen or b["quelle"] not in gelesen}

    def signale(self) -> None:
        """Liest je Markt die 5-Minuten-Kerzen seit dem letzten Blick. Fehlt eine, sieht der nächste Lauf sie."""
        from gold.bot.rules import bars_from_prices
        offen = [b for b in self.st["beobachtet"].values() if not b.get("signal_ab") and not b.get("erledigt")]
        self.st["ohne_kerzen"] = []
        for epic in sorted({b["epic"] for b in offen}):
            hier = [b for b in offen if b["epic"] == epic]
            zahl = min(1000, math.ceil((self.now - min(pd.Timestamp(b["bis"]) for b in hier)) / KERZE) + 3)
            try:
                kerzen, spread = bars_from_prices(self.client.prices(epic, "MINUTE_5", zahl), self.now.to_pydatetime(), "5min")
            except Exception as err:            # noqa: BLE001 - der nächste Lauf holt sie nach
                self.ev("Kerzen nicht lesbar", epic=epic, fehler=str(err)[:200])
                self.st["ohne_kerzen"].append(epic)
                continue
            for b in hier:
                pruefe(b, kerzen, spread, float(self.signal["minus_r"]), float(self.signal["plus_r"]))

    def offene_trades(self) -> set[str]:
        return gold_karte.offene_trades(self.st, FELD)

    def absage(self, b: dict, q, kurs: float, gegen: bool) -> str | None:
        """Warum es beim Comeback keine Kopie gibt. None heißt, sie darf kommen. Was Größe, Margin und Siegel angeht, prüft danach neue()."""
        alt = self.now - pd.Timestamp(b["signal_ab"])
        if alt > pd.Timedelta(minutes=int(self.signal["alter_minuten"])):
            return f"Comeback schon {int(alt.total_seconds() // 60)} Minuten her"
        if self.st.get("pausiert"):
            return "Pause"
        if len(self.offene_trades()) >= int(self.signal["hoechstens"]):
            return f"schon {self.signal['hoechstens']} Trades offen"
        if not q.tradeable:
            return "Markt zu"
        if int(b["richtung"]) * (kurs - float(b["entry"])) < 0:
            return "Kurs schlechter als beim ersten Kauf"
        if gegen and not self.hedging_an():
            return "ohne Hedging würde die Order eine andere Position schließen"
        return None

    def nachlegen(self, deals: list[dict], quell_pos: dict, konten_ok: set[str], available: float | None, eigene: dict) -> None:
        """Für jeden Trade mit einem frischen Comeback genau eine Entscheidung. Danach ist er erledigt, auch wenn die Order scheitert."""
        gruppen: dict[str, list[dict]] = {}
        for d in deals:
            b = self.st["beobachtet"].get(trade_von(d))
            if b and b.get("signal_ab") and not b.get("erledigt") and d["dealId"] in quell_pos and d["dealId"] not in self.warten:
                gruppen.setdefault(trade_von(d), []).append(d)
        for trade, stuecke in gruppen.items():
            b = self.st["beobachtet"][trade]
            d = int(b["richtung"])
            try:
                q = self.quote(b["epic"])
            except Exception as err:            # noqa: BLE001 - der nächste Lauf versucht es wieder, solange das Comeback frisch ist
                self.ev("Markt nicht lesbar", epic=b["epic"], fehler=str(err)[:200])
                continue
            kurs = q.offer if d > 0 else q.bid
            gegen = any(str((p.get("market") or {}).get("epic")) == b["epic"]
                        and str((p.get("position") or {}).get("direction")).upper() == ("SELL" if d > 0 else "BUY") for p in eigene.values())
            grund = self.absage(b, q, kurs, gegen)
            b["erledigt"] = self.stamp
            if grund:
                for x in stuecke:
                    self.merke(x["dealId"], x["bot"], grund, tief_ab=b["tief_ab"], signal_ab=b["signal_ab"])
                continue
            je = d * (kurs - float(b["stop"]))             # Abstand zum ersten Stop der Quelle: Daran hängt die Größe, und das ist 1 R der Kopie
            teile = {x["dealId"]: float(x.get("anteil") or 1.0) for x in stuecke}
            for x in stuecke:
                stop = bb._num((quell_pos[x["dealId"]].get("position") or {}).get("stopLevel"))
                anteil = teile[x["dealId"]]
                self.einsatz.plaene[x["dealId"]] = {
                    "trade": trade, "einsatz": round(min(sum(teile.values()), 1.0), 6), "anteil": anteil, "quelle_entry": b["entry"],
                    "erster_stop": b["stop"], "tief_ab": b["tief_ab"], "signal_ab": b["signal_ab"],
                    "stand_r": round(d * (kurs - float(b["entry"])) / float(b["dist"]), 3),
                    "ziel_eur": self.risiko_jetzt() * anteil * (1.0 if stop is None else d * (kurs - stop) / je)}
            vorher = set(self.st["kopien"])
            self.neue(stuecke, quell_pos, konten_ok, {}, available, True)       # True: Eine Gegenposition ohne Hedging ist oben schon ausgeschlossen
            for qd in set(self.st["kopien"]) - vorher:
                k = self.st["kopien"][qd]
                self.erster_stop(k)
                if available is not None:
                    available -= float(k["margin_eur"])

    def erster_stop(self, k: dict) -> None:
        """1 R der Kopie ist der Abstand zum ersten Stop der Quelle, auch wenn die Order schon den nachgezogenen trägt."""
        k["stop_start"] = k[FELD]["erster_stop"]
        k["risiko_eur"] = round(k["size"] * abs(k["entry"] - k["stop_start"]) * (k["lot"] or 1) / (k["eur_rate"] or 1), 2)

    def unklare(self, eigene: dict) -> None:
        vorher = set(self.st["kopien"])
        super().unklare(eigene)
        for qd in set(self.st["kopien"]) - vorher:
            self.erster_stop(self.st["kopien"][qd])

    def uebernehmen(self, deals: list[dict], quell_pos: dict, eigene: dict) -> None:
        """Wie bei den Kopierern, aber nur für Trades mit Comeback. So entsteht nach einem verlorenen Stand keine zweite Kopie, und die erste
        schließt mit ihrer Quelle."""
        b_von = {d["dealId"]: self.st["beobachtet"].get(trade_von(d)) or {} for d in deals}
        vorher = set(self.st["kopien"])
        super().uebernehmen([d for d in deals if b_von[d["dealId"]].get("signal_ab")], quell_pos, eigene)
        for d in deals:
            k, b = self.st["kopien"].get(d["dealId"]), b_von[d["dealId"]]
            if k is None or d["dealId"] in vorher:
                continue
            b["erledigt"] = b.get("erledigt") or self.stamp
            k[FELD] = {"trade": trade_von(d), "anteil": float(d.get("anteil") or 1.0), "quelle_entry": b["entry"], "erster_stop": b["stop"],
                       "tief_ab": b["tief_ab"], "signal_ab": b["signal_ab"]}
            self.erster_stop(k)

    def pause(self, alle: list[dict]) -> None:
        """Ab pause_ab_r seit dem Start öffnet er nichts Neues mehr, zurück nur mit Kirons Wort. Offene Kopien laufen zu Ende."""
        grenze = float(self.regel["waechter"]["pause_ab_r"])
        summe = round(sum(float(t["r"]) for t in je_trade(alle, self.st)), 3)
        if not self.st.get("pausiert") and summe <= grenze:
            self.st["pausiert"] = {"seit": self.stamp, "grund": f"{summe} R seit dem Start, Grenze {grenze:.0f} R"}
            self.ev("Pause", **self.st["pausiert"])


def je_trade(kopien: list[dict], st: dict) -> list[dict]:
    """Die fertigen Kopien, die zwei Stücke eines Groß-Box-Trades als ein Trade."""
    return gold_karte.je_trade(kopien, gold_karte.offene_trades(st, FELD), FELD)


def fremde_positionen(eigene: dict, kopien: dict, jdir: Path) -> list[dict]:
    """Positionen auf dem Konto, die im Buch eines anderen Bots stehen. Die fasst dieser Bot nie an, auch nicht, wenn er eine eigene Kopie nach
    Markt, Größe und Zeit wiederfinden muss. Ist ein Buch nicht lesbar, gilt alles außer den eigenen Kopien als fremd."""
    meine = {str(k["dealId"]) for k in kopien.values()}
    try:
        andere = {did for did, x in abgleich.buch(jdir).items() if x.get("bot") != BOT_ID}
    except Exception:                           # noqa: BLE001
        andere = set(eigene)
    return [{"dealId": did, "epic": str((p.get("market") or {}).get("epic") or "")} for did, p in eigene.items() if did in andere and did not in meine]


def run(client, state: dict, now: datetime, send_orders: bool = True, jdir: Path = J, konten_daten: dict | None = None,
        regel: dict | None = None) -> Lauf:
    """Ein Lauf auf "Account 1". Danach ist wieder das Konto von vorher aktiv."""
    regel = regel or bb.lade_regel(VORAB)
    lauf = Lauf(client, state, now, regel, send_orders, siegel=bb.vorab_ok(VORAB))
    st = lauf.st
    st["vorab"], st["stand"] = VORAB.name, lauf.stamp
    st.setdefault("versuche", {})
    konten = client.accounts()
    lauf.kontenliste = {str(a["accountId"]) for a in konten if a.get("accountId")}
    da = next((a for a in konten if str(a.get("accountId")) == lauf.konto), None) if lauf.konto else None
    if da is None or lauf.konto.endswith(bb.HAUPT_ENDUNG) or bb._norm(da.get("accountName") or KONTO_NAME) != bb._norm(KONTO_NAME) \
            or str(da.get("currency") or "EUR").upper() != regel["waehrung"]:
        lauf.ev("kein Konto", konto=KONTO_NAME)
        return lauf
    available = bb._num((da.get("balance") or {}).get("available"))
    deals, gelesen, fehler = bb.quell_deals(regel, jdir, konten_daten)
    for f in fehler:
        lauf.ev("Mitglied nicht lesbar", fehler=f)
    vorher = client.account_id
    quell_pos, konten_ok = {}, set()
    try:
        for qk in sorted({d["konto"] for d in deals}):
            try:
                client.switch_account(qk)
                quell_pos.update(bb.quell_positionen(client, {d["dealId"] for d in deals if d["konto"] == qk} & set(st["kopien"])))
                konten_ok.add(qk)
            except Exception as err:            # noqa: BLE001 - dann bleibt alles dieses Kontos, wie es ist
                lauf.ev("Quellkonto nicht lesbar", fehler=str(err)[:200])
        quell_pos = {d["dealId"]: quell_pos[d["dealId"]] for d in deals if d["dealId"] in quell_pos}
        client.switch_account(lauf.konto)
        eigene = {str((p.get("position") or {}).get("dealId")): p for p in client.positions()}
        lauf.nachbar = fremde_positionen(eigene, st["kopien"], jdir)
        gebucht = bb._lies_jsonl(jdir / BOT_ID / "trades.jsonl")
        lauf.unklare(eigene)
        lauf.nachpruefen(gebucht, eigene, deals)
        lauf.fuehren(deals, gelesen, quell_pos, konten_ok, eigene)
        lauf.pause([t for t in gebucht if t.get("quelle_deal") not in st["kopien"]] + lauf.fertige)
        ruht = lauf.standby()
        lauf.beobachte(deals, gelesen, quell_pos)
        if ruht:                                             # Trades, die eine Quelle jetzt offen hat, bekommen auch danach keine Kopie
            for b in st["beobachtet"].values():
                b.setdefault("erledigt", lauf.stamp)
        else:
            if not st.get("hedging") and not eigene:         # umschalten geht beim Broker nur, solange nichts offen ist
                lauf.hedging_an()
            lauf.signale()
        if not ruht:
            lauf.uebernehmen(deals, quell_pos, eigene)
            lauf.nachlegen(deals, quell_pos, konten_ok, available, eigene)
        lauf.aufraeumen({d["dealId"] for d in deals})
        return lauf
    except Exception as err:
        lauf.ev("Lauf abgebrochen", fehler=f"{type(err).__name__}: {str(err)[:200]}")
        raise bb.Abgebrochen(lauf, err) from err
    finally:
        with contextlib.suppress(Exception):
            if vorher and vorher != client.account_id:
                client.switch_account(vorher)


# --------------------------------------------------------------------------------------------------------------------
# Journal

def status(st: dict, regel: dict) -> str:
    if not KONTO:
        return f"{KONTO_NAME} steht nicht in journal/konten.json, nichts gehandelt"
    if st.get("pausiert"):
        return f"Pause seit {str(st['pausiert']['seit'])[:16]} UTC ({st['pausiert']['grund']}), zurück nur mit Kirons Wort"
    if st.get("standby"):
        return bb.status(st, regel["geld"]["kapital_eur"])
    warten = sum(not b.get("erledigt") for b in (st.get("beobachtet") or {}).values())
    tief = sum(bool(b.get("tief_ab")) and not b.get("erledigt") for b in (st.get("beobachtet") or {}).values())
    blind = f". 5-Minuten-Kerzen nicht lesbar: {', '.join(st['ohne_kerzen'])}" if st.get("ohne_kerzen") else ""
    return f"{bb.status(st, regel['geld']['kapital_eur'])}. Beobachtet {warten} Trades, {tief} davon waren schon im Minus{blind}"


def karte(st: dict, kopien: list[dict], regel: dict) -> dict:
    """journal/nachlegen.json für den Vergleich. Die zwei Stücke der Groß-Box stehen dort als ein Trade."""
    k = bb.cockpit(st, je_trade(kopien, st), regel, VORAB)
    return {**k, "status": status(st, regel), "uebung": True, "pausiert": st.get("pausiert")}


def schreiben(st: dict, log: list[dict], fertige: list[dict], regel: dict, journal: Path = J) -> bool:
    """Schreibt nur journal/nachlegen/ und journal/nachlegen.json. Hat sich außer der Uhrzeit nichts geändert, schreibt der Lauf nichts."""
    ordner = journal / BOT_ID
    pfad = ordner / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else None
    if alt is not None and not log and not fertige and (journal / f"{BOT_ID}.json").exists() \
            and {k: v for k, v in alt.items() if k != "stand"} == {k: v for k, v in st.items() if k != "stand"}:
        return False
    ordner.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(st, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    bb.stornieren(st, ordner)
    for name, zeilen in (("log.jsonl", log), ("trades.jsonl", fertige)):
        if zeilen:
            with open(ordner / name, "a", encoding="utf-8") as fh:
                fh.writelines(json.dumps(z, ensure_ascii=False, default=str) + "\n" for z in zeilen)
    k = karte(st, bb._lies_jsonl(ordner / "trades.jsonl"), regel)
    (journal / f"{BOT_ID}.json").write_text(json.dumps(k, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return True


def main(argv: list[str]) -> int:
    from gold.bot.capital import CapitalClient
    from gold.bot.runner import CRED_KEYS, clean_credentials

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="nur rechnen, keine Order")
    args = ap.parse_args(argv)
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print(f"Keine Capital.com-Zugangsdaten, {NAME} übersprungen")
        return 0
    pfad = J / BOT_ID / "state.json"
    alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
    regel = bb.lade_regel(VORAB)
    client = CapitalClient(*creds, environment="demo")
    client.login()
    try:
        lauf = run(client, alt, datetime.now(timezone.utc), send_orders=not args.dry_run, regel=regel)
    except bb.Abgebrochen as err:           # was bis dahin beim Broker geschah, gehört ins Buch, der Lauf gilt trotzdem als gescheitert
        if not args.dry_run:
            schreiben(*err.ergebnis, regel)
        raise
    finally:
        with contextlib.suppress(Exception):
            client.logout()
    print(json.dumps({"bot": BOT_ID, "ereignisse": lauf.log, "fertig": lauf.fertige, "status": status(lauf.st, regel)}, ensure_ascii=False, default=str))
    if not args.dry_run:
        schreiben(lauf.st, lauf.log, lauf.fertige, regel)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
