"""Vergleicht jede Stunde, was auf den Demokonten wirklich liegt, mit dem, was die Bots in ihr Buch geschrieben haben.

Anlass (Projekt-Durchsicht vom 22.12.2026, Vorschlag VK-39): 44 Fehler im Handel und in der Buchung blieben im Schnitt
gut fünf Tage unbemerkt. Viele davon hätte man am Konto sofort gesehen: Bündel, die ihre Kopien als geschlossen buchten,
obwohl sie noch lagen (26.11.2026), Positionen nach einer Order ohne Bestätigung (13. bis 18.11.2026), ein Schluss, der
nie ausgeführt wurde (27.11.2026).

1. Positionen, jede Stunde. Gemeldet wird nur, was zwei Lesungen nacheinander mit derselben Nummer der Position zeigen.
   Der 5-Minuten-Lauf handelt nebenher und sichert sein Journal erst danach, eine einzelne Lesung kann darum danebenliegen.
   - `fehlt beim Broker`: Ein Bot führt die Position als offen, auf keinem Konto liegt sie.
   - `als zu gebucht`: Der Trade steht als geschlossen im Buch, die Position liegt noch.
   - `vergessen`: Ein Bot hat sie eröffnet (sie steht in seinem Log), führt sie aber nicht mehr.
   - `ohne Antwort`: Niemand kennt sie, aber ein Bot auf diesem Konto schrieb zur selben Zeit eine Order ohne klare Antwort.
   - `anders`: Größe oder Richtung passen nicht zum Buch.
   - `unbekannt`: Niemand kennt sie, vielleicht hat Kiron sie selbst eröffnet.
   Die letzten beiden können von Kirons eigener Hand kommen, darum melden sie sich nur einen Tag lang.
   Wartende Orders sind keine Positionen und zählen nicht.
   Auf dem Demokonto, auf dem das Bot-Konto aus dem privaten Repo geprobt wird, liegen Positionen, die hier kein Bot kennt.
   Solange die Kopierer dort im Standby stehen (`RUHEN_ZUR_PROBE`), melden sich `unbekannt` von diesem Konto nicht. Sie stehen
   weiter in state.json, und alles andere meldet sich auch dort.
2. Geld, einmal am Tag. Um wie viel Euro hat sich der Kontostand ohne die offenen Gewinne bewegt, und um wie viel die
   Summe der gebuchten Trades? Der Rest sind Nachtgebühren, Umrechnung oder ein Fehler. Das wird erst einmal nur
   mitgeschrieben (geld.jsonl). Eine Grenze für einen Alarm kommt mit einem eigenen PR, wenn man die Reste kennt.

Es meldet nur. Kein Bot liest das Ergebnis, übernimmt, schließt oder sperrt deswegen etwas. Es sendet keine Order. Es
läuft im Schritt "Schlusskurse nachprüfen" (suche/schluss_pruefen.py) mit dessen Anmeldung. Capital.com sperrt nach zu
vielen Anmeldungen und Kontowechseln für Minuten, das trifft dann andere Bots. Darum nimmt es die Positionen, die ein Bot
im selben Lauf schon gelesen hat (gold/bot/capital.py, POSITIONEN_ORDNER), und fragt nur die übrigen Konten selbst. So eine
Lesung ist ein paar Minuten älter als das Buch, auch dafür sind die zwei Lesungen da. Den Alarm (Prüfung "abgleich" bei healthchecks.io) schickt die Wache (suche/wache.py), in den ersten
PROBE Tagen nach der ersten Lesung noch nicht. Konten heißen hier nur nach ihrem Namen, denn das Repo ist öffentlich.

    journal/abgleich/state.json    letzte Lesung, offene Befunde, Texte für den Alarm
    journal/abgleich/geld.jsonl    eine Zeile je Konto und Tag
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

import pandas as pd

from suche import standby
from suche.schluss_pruefen import ALTE, _zahl, _zeilen, _zeit, datei

GOLD_CB = "gold-cb"                    # Dateien ohne eigenen Ordner: gold-state.json, gold-trades.jsonl
TAKT = pd.Timedelta(minutes=55)        # die Läufe kommen alle 15 Minuten, jeder vierte vergleicht
PROBE = pd.Timedelta(days=7)           # so lange nach der ersten Lesung schreibt es nur mit, ohne Alarm
VON_HAND = ("unbekannt", "anders")     # kann Kiron selbst gewesen sein
RUHEN_ZUR_PROBE = frozenset({"buendel9", "gold-buendel"})      # machen ihr Konto frei für die Probe des Bot-Kontos
VON_HAND_BIS = pd.Timedelta(hours=24)  # so lange meldet sich so ein Befund, danach steht er nur noch im Stand
BESTAETIGT = 2                         # so viele Lesungen nacheinander
BLIND = pd.Timedelta(hours=3)          # so lange darf ein Konto unlesbar sein, solange fällt dort und bei "fehlt" nichts auf
PAUSE = 1.2                            # Sekunden nach einem Kontowechsel
FRISCH = pd.Timedelta(minutes=15)      # so alt darf die Lesung eines Bots sein, sonst fragt es selbst
JUNG = pd.Timedelta(minutes=20)        # so lange nach der Eröffnung gilt eine Position nie als fehlend (vergleiche)
VOR, NACH = pd.Timedelta(minutes=5), pd.Timedelta(minutes=20)      # Fenster um die Eröffnung für `ohne Antwort`
UNKLAR = re.compile(r"fehlgeschlagen|ohne Deal-ID|ohne Antwort|ohne Bestätigung", re.IGNORECASE)
TEXT = {"fehlt beim Broker": "steht bei {bot} als offen im Buch, liegt aber auf keinem Konto",
        "als zu gebucht": "ist bei {bot} als geschlossen gebucht, liegt aber noch auf {konto}",
        "vergessen": "hat {bot} eröffnet und führt sie nicht mehr, sie liegt noch auf {konto}",
        "ohne Antwort": "liegt auf {konto} und gehört keinem Bot, {bot} hatte da gerade eine Order ohne klare Antwort",
        "anders": "liegt auf {konto} mit anderer Größe oder Richtung als im Buch von {bot}",
        "unbekannt": "liegt auf {konto} und gehört keinem Bot. Hast du sie selbst eröffnet, ist alles gut"}


def faellig(journal: Path, jetzt) -> bool:
    stand = _zeit(lies(journal).get("stand"))
    return stand is None or _zeit(jetzt) - stand >= TAKT


def lies(journal: Path) -> dict:
    pfad = journal / "abgleich" / "state.json"
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}


# ---------- Buch ----------

def offene(st) -> list[dict]:
    """Alle Positionen, die ein Bot in seinem Zustand als offen führt, mit dealId, size, richtung (1, -1 oder None)
    und der Zeit der Eröffnung.
    Die Bots schreiben sie an verschiedene Stellen: `trade` (4-Std.-Ausbrüche, Zonen, je Markt oder Startzeit),
    `open_trade` (Gold-Bot), `open` (Rücksetzer, London, Noise), `offen` (Pine, Hand, Scalper, Staffel, Groß-Box mit Teilen), `kopien` (Bündel)
    und `paare` (Short nach Spätmeldung). Schatten ohne Nummer beim Broker zählen nicht."""
    if not isinstance(st, dict):
        return []
    roh = [st.get("trade"), st.get("open_trade"), st.get("open"), *(st.get("kopien") or {}).values()]
    offen = st.get("offen")
    for tr in offen if isinstance(offen, list) else [offen]:
        if isinstance(tr, dict) and "teile" in tr:
            roh += [{**t, "richtung": tr.get("richtung"), "opened_utc": tr.get("opened_utc")}
                    for t in tr["teile"] if t.get("offen")]
        else:
            roh.append(tr)
    for p in st.get("paare") or []:
        roh += [{**p[bein], "richtung": r, "opened_utc": p.get("opened_utc")} for bein, r in (("aktie", -1), ("us500", 1))
                if p.get(bein) and p[bein].get("exit") is None]
    out = [{"dealId": str(p["dealId"]), "size": _zahl(p.get("size")), "richtung": _richtung(p), "epic": p.get("epic"),
            "auf": p.get("opened_utc")}
           for p in roh if isinstance(p, dict) and p.get("dealId")]
    for feld in ("maerkte", "stuecke", "bots"):
        werte = st.get(feld)
        for v in werte.values() if isinstance(werte, dict) else []:
            out += offene(v)
    return out


def _richtung(p: dict) -> int | None:
    for feld in ("richtung", "side", "direction"):
        wert = str(p.get(feld) or "").lower()
        if wert in ("1", "1.0", "long", "buy"):
            return 1
        if wert in ("-1", "-1.0", "short", "sell"):
            return -1
    return None


def buch(journal: Path) -> dict[str, dict]:
    """Nummer der Position -> was der Bot über sie führt, für alle Bots. Ist ein Zustand nicht lesbar, wirft es: Dann
    gibt es keine Lesung, statt dass alle Positionen dieses Bots als unbekannt gelten."""
    pfade = [(p.parent.name, p) for p in sorted(journal.glob("*/state.json")) if p.parent.name != "abgleich"]
    pfade.append((GOLD_CB, journal / "gold-state.json"))
    return {p["dealId"]: {**p, "bot": bot} for bot, pfad in pfade if pfad.exists()
            for p in offene(json.loads(pfad.read_text(encoding="utf-8")))}


def wer_kennt(journal: Path, deal: str) -> tuple[str, str] | None:
    """(Art, Bot) zu einer Position, die kein Bot als offen führt: steht sie in einer Trade-Datei oder nur in einem Log?
    Die Nummern der Vorlagen in den Büchern der Bündel (quelle_deal, gold_deal) zählen nicht."""
    muster = re.compile(r'dealId": "' + re.escape(deal) + '"')
    # das Log des Gold-Bots heißt gold-decisions.jsonl
    for art, namen in (("als zu gebucht", ("trades", "stuecke", "abgebrochen")), ("vergessen", ("log", "decisions"))):
        for name in namen:
            for pfad in [*sorted(journal.glob(f"*/{name}.jsonl")), journal / f"gold-{name}.jsonl"]:
                if pfad.exists() and muster.search(pfad.read_text(encoding="utf-8")):
                    return art, GOLD_CB if pfad.parent == journal else pfad.parent.name
    return None


def ohne_antwort(journal: Path, bots: list[str], da: dict) -> str | None:
    """Der Bot auf diesem Konto, der um die Eröffnung herum eine Order ohne klare Antwort ins Log schrieb. So bucht es
    zum Beispiel ein Bündel: "nicht kopiert", Grund "Order fehlgeschlagen", und niemand sucht die Position danach."""
    auf = _zeit(da["auf"])
    ordner = [b for b in bots if (journal / b).is_dir()]
    if len(ordner) < len(bots):                 # Bots unter der Prüfung schreiben in die Ordner aus `ALTE`
        ordner += [o for o in ALTE if o not in ordner]
    for bot in ordner if auf is not None else []:
        for zeile in _zeilen(journal / bot / "log.jsonl"):
            if UNKLAR.search(zeile):
                t = json.loads(zeile)
                zeit = _zeit(t.get("time"))
                if zeit is not None and auf - VOR <= zeit <= auf + NACH and t.get("epic") in (None, da["epic"]):
                    return t.get("bot") or bot
    return None


# ---------- Vergleich ----------

def vergleiche(journal: Path, fuehrt: dict[str, dict], liegt: dict[str, dict], bots: dict[str, list[str]],
               vollstaendig: bool, stand: pd.Timestamp) -> list[dict]:
    """Die Unterschiede einer Lesung. `liegt`: Nummer -> Position beim Broker mit dem Namen des Kontos. `bots`: Name des
    Kontos -> Bots dort. Ließ sich ein Konto nicht lesen (`vollstaendig` False), kann eine Position dort liegen, dann
    gilt keine als fehlend. Auch eine gerade eröffnete nicht: Die Lesung eines Bots kann älter sein als seine Order. Schlösse
    sie dann kurz vor der nächsten Lesung, stünde sie zweimal nacheinander falsch da."""
    out = []
    for deal, p in fuehrt.items():
        da = liegt.get(deal)
        if da is None:
            auf = _zeit(p["auf"])
            if vollstaendig and (auf is None or stand - auf >= JUNG):
                out.append({"art": "fehlt beim Broker", "dealId": deal, "bot": p["bot"], "konto": None, "markt": p["epic"]})
        elif ((p["richtung"] and p["richtung"] != da["richtung"])
              or (p["size"] is not None and da["size"] is not None and abs(p["size"] - da["size"]) > 1e-6)):
            out.append({"art": "anders", "dealId": deal, "bot": p["bot"], "konto": da["konto"], "markt": da["epic"]})
    for deal, da in liegt.items():
        if deal in fuehrt:
            continue
        art, bot = wer_kennt(journal, deal) or ("ohne Antwort", ohne_antwort(journal, bots.get(da["konto"], []), da))
        out.append({"art": art if bot else "unbekannt", "dealId": deal, "bot": bot, "konto": da["konto"],
                    "markt": da["epic"]})
    return out


def befunde_neu(alt: list[dict], jetzt_da: list[dict], stand: pd.Timestamp, unlesbar: set[str],
                vollstaendig: bool) -> list[dict]:
    """Zählt je Position und Art mit, in wie vielen Lesungen nacheinander sie auffiel. Was diesmal nicht zu prüfen war
    (Konto nicht lesbar), bleibt unverändert stehen, alles andere fällt heraus, sobald es wieder stimmt."""
    def schluessel(b):
        return b["dealId"], b["art"]
    vorher = {schluessel(b): b for b in alt}
    out = []
    for b in jetzt_da:
        a = vorher.pop(schluessel(b), {})
        mal = min(int(a.get("mal") or 0) + 1, BESTAETIGT)
        neu = {**b, "seit": a.get("seit") or stand.isoformat(), "mal": mal}
        if mal >= BESTAETIGT:
            neu["bestaetigt"] = a.get("bestaetigt") or stand.isoformat()
        out.append(neu)
    return out + [a for a in vorher.values() if a["konto"] in unlesbar or (a["konto"] is None and not vollstaendig)]


def probe_konten(bots: dict[str, list[str]]) -> set[str]:
    """Das Konto der Kopierer, solange beide im Standby stehen. Ist die Liste nicht lesbar, gibt es keine Ausnahme."""
    try:
        ruht = set(standby.liste())
    except Exception:                       # noqa: BLE001 - lieber ein Alarm zu viel
        return set()
    return {name for name, b in bots.items() if RUHEN_ZUR_PROBE <= set(b) & ruht}


def alarmtexte(befunde: list[dict], stand: pd.Timestamp, probe: set[str] = frozenset()) -> list[str]:
    return [f"{b.get('markt') or 'Eine Position'} {TEXT[b['art']].format(bot=b['bot'], konto=b['konto'])} "
            f"(seit {_zeit(b['seit']):%d.%m. %H:%M} UTC)"
            for b in befunde if b.get("bestaetigt") and not (b["art"] == "unbekannt" and b["konto"] in probe)
            and (b["art"] not in VON_HAND or stand - _zeit(b["bestaetigt"]) < VON_HAND_BIS)]


# ---------- Geld ----------

def gebucht(journal: Path, konten: dict[str, str]) -> dict[str, float]:
    """Konto -> Summe aller gebuchten Trades in Euro. In den Dateien aus `ALTE` steht das Konto gekürzt je Zeile."""
    summe: dict[str, float] = {}
    pfade = {bot: datei(journal, bot) for bot in {*konten, *ALTE} if not bot.startswith("…")}
    pfade[GOLD_CB] = journal / "gold-trades.jsonl"
    for bot, pfad in pfade.items():
        for zeile in _zeilen(pfad):
            t = json.loads(zeile) if zeile.strip() else {}
            konto = konten.get(str(t.get("konto") or "") if bot in ALTE else bot)
            eur = _zahl(t.get("pnl_eur", t.get("eur")))
            if konto and eur is not None:
                summe[konto] = summe.get(konto, 0.0) + eur
    return summe


def geld_zeilen(alt: dict, neu: dict, tag: str) -> list[dict]:
    """Je Konto die Bewegung seit der letzten Zeile. Wechselte ein Bot das Konto, beginnt es dort neu."""
    out = []
    for name, n in sorted(neu.items()):
        a = alt.get(name)
        if a and a["bots"] == n["bots"]:
            bar, buch_ = n["bar"] - a["bar"], n["gebucht"] - a["gebucht"]
            out.append({"tag": tag, "konto": name, "bar": round(bar, 2), "gebucht": round(buch_, 2),
                        "rest": round(bar - buch_, 2), "offen": n["offen"]})
    return out


# ---------- Lesung ----------

def konten_der_bots() -> dict[str, str]:
    """Bot -> volle Konto-ID: Bots mit festem Konto, Bots unter der Prüfung und der Gold-Bot auf dem Hauptkonto, dazu die
    gekürzten Nummern (…1234) für `ALTE`. Die vollen Nummern werden nie ausgegeben."""
    from gold.bot import konten
    from suche.schluss_pruefen import alle_konten
    k = konten.load()
    return {**alle_konten(), **{b: str(v) for b, v in (k.get("zuordnung") or {}).items()},
            GOLD_CB: str(k.get("haupt") or "")}


def vom_bot_gelesen(konto: str, stand: pd.Timestamp) -> list[dict] | None:
    """Die Positionen, die ein Bot in diesem Lauf auf dem Konto gelesen hat, None ohne frische Lesung."""
    pfad = Path(os.environ.get("POSITIONEN_ORDNER") or "-") / f"{konto}.json"
    try:
        d = json.loads(pfad.read_text(encoding="utf-8"))
        frisch = abs(stand - pd.Timestamp(d["zeit"], unit="s", tz="UTC")) <= FRISCH
        return d["positionen"] if frisch and isinstance(d["positionen"], list) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def lesung(client, konten: dict[str, str], journal: Path, jetzt, schlafen=time.sleep) -> dict:
    """Liest alle Konten mit Bots, vergleicht und schreibt journal/abgleich/. `konten` kommt aus konten_der_bots().
    Rückgabe: der neue Stand."""
    stand = _zeit(jetzt).floor("s")
    alt = lies(journal)
    fuehrt = buch(journal)
    je_konto: dict[str, list[str]] = {}
    for bot, konto in konten.items():
        if konto and not bot.startswith("…"):
            je_konto.setdefault(konto, []).append(bot)
    liegt, unlesbar, geld, bots, selbst = {}, set(), {}, {}, 0
    summe = gebucht(journal, konten)
    for a in sorted(client.accounts(), key=lambda a: str(a.get("accountId"))):
        konto = str(a.get("accountId"))
        if konto not in je_konto:
            continue                                                # ein Konto ohne Bots geht dieses Programm nichts an
        name = re.sub(r"\d{6,}", "***", str(a.get("accountName") or "ohne Namen"))
        bots[name] = sorted(je_konto[konto])
        try:
            positionen = vom_bot_gelesen(konto, stand)
            if positionen is None:
                selbst += 1
                client.switch_account(konto)
                schlafen(PAUSE)
                positionen = client.positions()
        except Exception as err:                # noqa: BLE001 - ein Konto hält die anderen nie auf
            print(f"Abgleich: {name} nicht lesbar ({type(err).__name__})")
            unlesbar.add(name)
            continue
        for p in positionen:
            pos, markt = p.get("position") or {}, p.get("market") or {}
            liegt[str(pos.get("dealId"))] = {"konto": name, "epic": markt.get("epic"), "size": _zahl(pos.get("size")),
                                             "richtung": _richtung(pos), "auf": pos.get("createdDateUTC")}
        bar = _zahl((a.get("balance") or {}).get("deposit"))
        if bar is not None:
            geld[name] = {"bar": bar, "gebucht": round(summe.get(konto, 0.0), 2), "bots": bots[name],
                          "offen": len(positionen)}
    vollstaendig = not unlesbar
    befunde = befunde_neu(alt.get("befunde") or [], vergleiche(journal, fuehrt, liegt, bots, vollstaendig, stand),
                          stand, unlesbar, vollstaendig)
    start = alt.get("start") or stand.isoformat()
    vorher = alt.get("nicht_lesbar") or {}
    blind = {name: vorher.get(name) or stand.isoformat() for name in sorted(unlesbar)}
    texte = alarmtexte(befunde, stand, probe_konten(bots)) + [
        f"{name} ist seit {_zeit(seit):%d.%m. %H:%M} UTC nicht lesbar, so lange fällt eine fehlende Position nicht auf"
        for name, seit in blind.items() if stand - _zeit(seit) >= BLIND]
    neu = {"format": 1, "start": start, "stand": stand.isoformat(), "konten": len(bots), "nicht_lesbar": blind,
           "beim_broker": len(liegt), "im_buch": len(fuehrt), "befunde": befunde,
           "alarm": texte if stand - _zeit(start) >= PROBE else [], "geld": alt.get("geld") or {},
           "geld_tag": alt.get("geld_tag")}
    zeilen = []
    if neu["geld_tag"] != str(stand.date()):
        zeilen = geld_zeilen(neu["geld"], geld, str(stand.date()))
        neu.update(geld={**neu["geld"], **geld}, geld_tag=str(stand.date()))
    ordner = journal / "abgleich"
    ordner.mkdir(exist_ok=True)
    (ordner / "state.json").write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if zeilen:
        with open(ordner / "geld.jsonl", "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(z, ensure_ascii=False) + "\n" for z in zeilen)
    print(f"Abgleich: {len(bots)} Konten ({selbst} selbst gefragt), {len(liegt)} Positionen beim Broker, {len(fuehrt)} im Buch, "
          f"{len(befunde)} Unterschiede")
    for b in befunde:
        print("  " + json.dumps(b, ensure_ascii=False))
    return neu
