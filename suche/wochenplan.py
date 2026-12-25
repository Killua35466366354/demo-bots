"""Wochenplan: der News-Checker sagt einmal in der Woche, welche Strategien stärker und welche schwächer laufen. Nur Capital.com-DEMO.

Kirons Auftrag vom 25.12.2026 13:01 und 13:05 UTC: Der News-Checker soll die Strategien in Wochenabständen an neue Nachrichten und den Markt anpassen und
alle ein bis zwei Tage prüfen. Starkes so weit wie möglich mitnehmen, Verluste klein halten, feste Prozente im Monat gibt es nicht mehr.

Der Bot wochenplan ist ein Kopierer (suche/buendel_bot.py, --regel suche/VORAB_wochenplan_bot.yaml). Er kopiert 15 Demo-Bots. Der Plan liegt als kleine Datei auf
dem Zweig welt/woche und nennt nur Gruppe (Gold, US-Aktien, Europa und Asien, Yen), Seite (Kauf, Verkauf), Stufe (0,5 oder 1,5) und die Arten der Gründe. Was
nicht darin steht, läuft mit vollem Einsatz.

Der Bot glaubt der Datei nichts:
- Er prüft jede Zeile gegen die versiegelte Regeldatei. Ein Fehler, und der ganze Plan zählt nicht.
- Er merkt sich, wann er einen Plan zum ersten Mal sah. Ein Trade bekommt den Plan, der da war, als die QUELLE eröffnete. Nachträglich wirkt nichts.
- In derselben Woche darf eine Entscheidung nur wegfallen oder neu dazukommen, nie sich ändern und nie zurückkommen, höchstens vier in der Woche.
- Ohne neuen Plan oder Kontrolle endet alles nach 96 Stunden, am Freitagabend sowieso. Dann gilt für alles wieder der volle Einsatz.

Gezählt wird jeder Trade der 15 Bots, auch wenn keine Kopie zustande kam, mit dem Ergebnis der Quelle (bilanz). Die Hauptzahl ist, was die Verteilung gebracht hat
gegen denselben Einsatz gleichmäßig verteilt. So sieht eine gute Woche für Gold nie wie ein guter Plan aus. Kein Netz in dieser Datei."""
from __future__ import annotations

import contextlib
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOT_ID = "wochenplan"
QUELLE = ROOT / ".welt" / "woche.json"
SEITEN = {"BUY": 1, "SELL": -1}
MERKEN = 40                             # so viele Fassungen des Plans merkt sich der Bot, das reicht für die längsten Trades
FMT = "%Y-%m-%dT%H:%M:%S"


def _zeit(x) -> pd.Timestamp:
    t = pd.Timestamp(str(x))
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t


# --------------------------------------------------------------------------------------------------------------------
# Der Plan (ohne Netz)

def montag(t: pd.Timestamp) -> pd.Timestamp:
    """Der Montag der Handelswoche von t. Ab Sonntag 17 Uhr UTC zählt die neue Woche."""
    t = (pd.Timestamp(t) + pd.Timedelta(hours=7)).normalize()
    return t - pd.Timedelta(days=t.weekday())


def wochenende(mo: pd.Timestamp) -> pd.Timestamp:
    """Freitag 22 Uhr UTC, da endet jeder Plan."""
    return mo + pd.Timedelta(days=4, hours=22)


def pruefe(text: str, p: dict) -> dict:
    """Der Plan als {"woche", "stand", "entscheidungen"}. Wirft ValueError, wenn irgendetwas nicht zur Regeldatei passt. Der Text kommt von einem
    Zweig, den Kiron nicht mergt, darum gilt nur, was hier ausdrücklich erlaubt ist."""
    try:
        d = json.loads(text)
        woche, stand, zeilen = pd.Timestamp(d["woche"]), d["stand"], d["entscheidungen"]
    except (ValueError, KeyError, TypeError) as err:
        raise ValueError(f"nicht lesbar ({type(err).__name__})") from err
    if pd.isna(woche) or woche.tzinfo is not None or woche != woche.normalize() or woche.weekday() != 0:
        raise ValueError("woche ist kein Montag")
    if type(stand) is not int or stand < 1 or not isinstance(zeilen, list):
        raise ValueError("stand oder entscheidungen fehlt")
    out = []
    for z in zeilen:
        if not isinstance(z, dict) or set(z) != {"nr", "gruppe", "seite", "faktor", "gruende", "leser"}:
            raise ValueError("eine Entscheidung hat andere Felder")
        g = z["gruende"]
        if type(z["nr"]) is not int or z["nr"] < 1 or z["gruppe"] not in p["gruppen"] or z["seite"] not in SEITEN:
            raise ValueError(f"Entscheidung {str(z['nr'])[:12]}: Gruppe oder Seite gibt es nicht")
        art = {float(v): k for k, v in p["stufen"].items()}.get(float(z["faktor"]) if type(z["faktor"]) in (int, float) else None)
        if art is None:
            raise ValueError(f"Entscheidung {z['nr']}: Stufe nicht erlaubt")
        if not isinstance(g, list) or not all(isinstance(x, str) and x in p["gruende"] for x in g) or len(set(g)) != len(g):
            raise ValueError(f"Entscheidung {z['nr']}: unbekannter Grund")
        if len(g) < int(p["mindestens_gruende"]) or not set(p["pflicht"][art]) <= set(g):
            raise ValueError(f"Entscheidung {z['nr']}: zu wenig Gründe")
        if type(z["leser"]) is not int or not int(p["leser"]["mindestens"]) <= z["leser"] <= int(p["leser"]["von"]):
            raise ValueError(f"Entscheidung {z['nr']}: zu wenig Leser einig")
        out.append({"nr": z["nr"], "gruppe": z["gruppe"], "seite": z["seite"], "faktor": float(z["faktor"]), "gruende": sorted(g)})
    if len({z["nr"] for z in out}) != len(out) or len({(z["gruppe"], z["seite"]) for z in out}) != len(out):
        raise ValueError("eine Nummer oder eine Gruppe mit Seite steht zweimal da")
    return {"woche": woche.strftime("%Y-%m-%d"), "stand": stand, "entscheidungen": sorted(out, key=lambda z: z["nr"])}


def passt_dazu(plan: dict, alte: list[dict], p: dict) -> None:
    """Passt eine neue Fassung zu denen, die der Bot schon kennt? Wirft ValueError, wenn sie etwas rückwirkend ändert oder mehr will als erlaubt."""
    if alte and plan["stand"] <= max(a["stand"] for a in alte):
        raise ValueError("stand ist nicht neuer als der letzte")
    gesamt: dict[int, dict] = {}
    for a in alte:
        gesamt.update({z["nr"]: {**z, "woche": a["woche"]} for z in a["entscheidungen"]})
    vorige = {z["nr"] for z in alte[-1]["entscheidungen"]} if alte and alte[-1]["woche"] == plan["woche"] else set()
    for z in plan["entscheidungen"]:
        alt = gesamt.get(z["nr"])
        if alt is None:
            if gesamt and z["nr"] <= max(gesamt):
                raise ValueError(f"Entscheidung {z['nr']}: die Nummer ist nicht neu")
        elif alt["woche"] != plan["woche"] or any(alt[k] != z[k] for k in ("gruppe", "seite", "faktor")):
            raise ValueError(f"Entscheidung {z['nr']} wurde geändert")
        elif z["nr"] not in vorige:
            raise ValueError(f"Entscheidung {z['nr']} war schon beendet")
    diese = {nr: z for nr, z in gesamt.items() if z["woche"] == plan["woche"]} | {z["nr"]: z for z in plan["entscheidungen"]}
    if len(diese) > int(p["hoechstens_je_woche"]["alle"]):
        raise ValueError("zu viele Entscheidungen in dieser Woche")
    for art in p["stufen"]:
        if sum(z["faktor"] == float(p["stufen"][art]) for z in diese.values()) > int(p["hoechstens_je_woche"][art]):
            raise ValueError(f"zu viele Entscheidungen der Stufe {art} in dieser Woche")


def faktor(plaene: list[dict], gruppe: str, seite: int, t: pd.Timestamp, p: dict) -> tuple[float, int | None]:
    """(Stufe, Nummer der Entscheidung) für einen Trade, den die Quelle zur Zeit t eröffnet hat. Es zählt die letzte Fassung, die der Bot davor gesehen hatte."""
    davor = [a for a in plaene if _zeit(a["gesehen"]) <= t]
    if not davor:
        return 1.0, None
    a = davor[-1]
    if montag(t) != pd.Timestamp(a["woche"]) or t >= wochenende(pd.Timestamp(a["woche"])) or t - _zeit(a["gesehen"]) > pd.Timedelta(hours=float(p["gilt_std"])):
        return 1.0, None
    return next(((z["faktor"], z["nr"]) for z in a["entscheidungen"] if z["gruppe"] == gruppe and SEITEN[z["seite"]] == seite), (1.0, None))


# --------------------------------------------------------------------------------------------------------------------
# Die Trades der 15 Bots und die Bilanz (ohne Netz)

def buch_lesen(jdir: Path, mitglieder: dict, p: dict) -> list[dict]:
    """Alle fertigen Trades der Mitglieder: deal, bot, gruppe, seite, auf, zu und r nach der Gebühr über Nacht (wie suche/vergleich.py)."""
    from suche.vergleich import mit_gebuehr, regel_nacht
    gruppe = {e: g for g, x in p["gruppen"].items() for e in x["maerkte"]}
    rn, out = regel_nacht(), []
    for bot, m in mitglieder.items():
        ordner = jdir / m["datei"]
        pfad = jdir / "gold-trades.jsonl" if ordner.parent == jdir else ordner.parent / "trades.jsonl"
        zeilen = []
        for z in pfad.read_text(encoding="utf-8").splitlines() if pfad.exists() else []:
            with contextlib.suppress(ValueError):
                zeilen.append(json.loads(z))
        for t in mit_gebuehr(bot, zeilen, rn):
            seite = {"long": 1, "short": -1}.get(str(t.get("side")), t.get("richtung"))
            epic = t.get("epic") or (m["maerkte"][0] if len(m["maerkte"]) == 1 else None)
            if t.get("r") is None or seite not in (1, -1) or epic not in gruppe or not t.get("opened_utc") or not t.get("closed_utc"):
                continue
            deal = ((t.get("teile") or [{}])[0] or {}).get("dealId") or t.get("dealId") or f"{bot} {t['opened_utc']}"
            out.append({"deal": str(deal), "bot": bot, "gruppe": gruppe[epic], "seite": int(seite), "auf": _zeit(t["opened_utc"]), "zu": _zeit(t["closed_utc"]),
                        "r": float(t["r"])})
    return sorted(out, key=lambda x: (x["zu"], x["deal"]))


def bilanz(zeilen: list[dict], buch: list[dict]) -> dict:
    """Was der Plan gebracht hat, in R der Quellen (1 R ist der volle Einsatz). `zeilen` nennt je Trade die Stufe, die beim Einstieg galt.

    verteilung ist die Hauptzahl: Summe aus (Stufe minus mittlere Stufe) mal R. Sie ist null, wenn der Plan nur insgesamt mehr oder weniger einsetzt, und
    positiv, wenn die Trades mit mehr Einsatz besser waren als die mit weniger."""
    r = {x["deal"]: x["r"] for x in buch}
    w = [(float(z["faktor"]), r[z["deal"]], z.get("nr")) for z in zeilen if z["deal"] in r]
    if not w:
        return {"trades": 0}
    mittel = sum(f for f, _, _ in w) / len(w)
    je: dict[str, dict] = {}
    for f, x, nr in w:
        s = je.setdefault(f"{f:g}", {"trades": 0, "summe_r": 0.0})
        s["trades"], s["summe_r"] = s["trades"] + 1, round(s["summe_r"] + x, 3)
    nummern = sorted({nr for _, _, nr in w if nr is not None})
    return {"trades": len(w), "mittlere_stufe": round(mittel, 4), "mit_plan_r": round(sum(f * x for f, x, _ in w), 2), "ohne_plan_r": round(sum(x for _, x, _ in w), 2),
            "verteilung_r": round(sum((f - mittel) * x for f, x, _ in w), 2), "je_stufe": je,
            "je_entscheidung": {str(n): {"trades": sum(nr == n for _, _, nr in w), "mehr_als_ohne_plan_r": round(sum((f - 1) * x for f, x, nr in w if nr == n), 2)}
                                for n in nummern}}


# --------------------------------------------------------------------------------------------------------------------
# Der laufende Bot

class Plan:
    """Ein Lauf des Kopierers wochenplan. `lauf` ist suche.buendel_bot.Lauf."""

    def __init__(self, lauf, quelle: Path | None = None):
        self.lauf = lauf
        self.regel = lauf.regel["plan"]
        self.quelle = QUELLE if quelle is None else quelle
        self.gruppe = {e: g for g, x in self.regel["gruppen"].items() for e in x["maerkte"]}

    def lesen(self) -> None:
        """Sieht nach, ob eine neue Fassung da ist, und merkt sie sich mit der Uhrzeit dieses Laufs. Eine Datei, die fehlt, ändert nichts: Der letzte
        gültige Plan läuft bis zu seinem Ende weiter."""
        st = self.lauf.st
        plaene = st.setdefault("plaene", [])
        try:
            text = self.quelle.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return
        sha = hashlib.sha256(text.encode()).hexdigest()
        if not text.strip() or sha == st.get("plan_datei"):
            return
        st["plan_datei"] = sha
        try:
            neu = pruefe(text, self.regel)
            passt_dazu(neu, plaene, self.regel)
        except Exception as err:                # noqa: BLE001 - der Text kommt von außen, kein Fehler darf die Kopien aufhalten
            self.lauf.ev("Plan abgelehnt", grund=str(err)[:200], sha256=sha)
            return
        plaene.append({"gesehen": self.lauf.stamp, "sha256": sha, **neu})
        st["plaene"] = plaene[-MERKEN:]
        self.lauf.ev("Plan gesehen", sha256=sha, **neu)

    def aus(self) -> bool:
        """Die Sicherung: Liegt der Plan zu weit hinter dem vollen Einsatz, gilt für immer der volle Einsatz."""
        return bool(self.lauf.st.get("plan_aus"))

    def vorbereiten(self, jdir: Path) -> None:
        """Vor dem Kopieren: neue Fassung lesen, fertige Trades der Quellen zählen, Bilanz ziehen."""
        lauf, st = self.lauf, self.lauf.st
        self.lesen()
        with contextlib.suppress(OSError):
            zeilen = [z for z in _zeilen(jdir / BOT_ID / "log.jsonl") if z.get("event") == "gezählt"]
            bekannt, ab = {z["deal"] for z in zeilen}, max(_zeit(self.regel["ab_utc"]), _zeit(st["start"]))
            buch = buch_lesen(jdir, lauf.regel["mitglieder"], self.regel)
            for x in buch:
                if x["auf"] < ab or x["deal"] in bekannt:
                    continue
                f, nr = (1.0, None) if self.aus() and x["auf"] >= _zeit(st["plan_aus"]["seit"]) else faktor(st["plaene"], x["gruppe"], x["seite"], x["auf"], self.regel)
                z = {"deal": x["deal"], "bot": x["bot"], "gruppe": x["gruppe"], "seite": x["seite"], "auf": x["auf"].strftime(FMT), "zu": x["zu"].strftime(FMT),
                     "r": round(x["r"], 4), "faktor": f, "nr": nr}
                zeilen.append(z)
                lauf.ev("gezählt", **z)
            b = bilanz(zeilen, buch)
            if b["trades"] and not self.aus() and b["mit_plan_r"] - b["ohne_plan_r"] <= float(self.regel["schluss_ab_r"]):
                st["plan_aus"] = {"seit": lauf.stamp, "grund": f"{b['mit_plan_r'] - b['ohne_plan_r']:.1f} R gegen den vollen Einsatz"}
                lauf.ev("Plan aus", **st["plan_aus"])
            st["plan"] = {**b, "jetzt": self.jetzt()}

    def jetzt(self) -> dict:
        """Was gerade gilt, für die Übersicht: je Gruppe und Seite die Stufe, wenn sie nicht 1 ist."""
        st, t = self.lauf.st, self.lauf.now
        if self.aus():
            return {"aus": st["plan_aus"]["grund"]}
        w = {f"{g} {s}": faktor(st["plaene"], g, d, t, self.regel)[0] for g in self.regel["gruppen"] for s, d in SEITEN.items()}
        letzte = st["plaene"][-1] if st["plaene"] else None
        return {"stufen": {k: f for k, f in w.items() if f != 1.0}, "letzter_plan": None if letzte is None else {k: letzte[k] for k in ("woche", "stand", "gesehen")}}

    def offen_eur(self, gruppe: str, seite: int) -> float:
        return sum(float(k.get("risiko_eur") or 0) for k in self.lauf.st["kopien"].values() if self.gruppe.get(k["epic"]) == gruppe and int(k["richtung"]) == seite)

    def einsatz(self, d: dict, epic: str, seite: int, t: pd.Timestamp, margin_je_euro: float, frei: float | None, raus: dict) -> dict:
        """Der Einsatz einer neuen Kopie, gleiche Form wie suche.verbund.Einsatz.einsatz."""
        trade, g = str(d.get("trade") or d["dealId"]), self.gruppe.get(epic)
        if self.lauf.now < _zeit(self.regel["ab_utc"]) or self.lauf.now >= _zeit(self.regel["ende_utc"]):
            return {"trade": trade, "grund": f"zählt vom {_zeit(self.regel['ab_utc']):%d.%m.%Y} bis zum {_zeit(self.regel['ende_utc']):%d.%m.%Y}"}
        if g is None:
            return {"trade": trade, "grund": f"Markt {epic} gehört zu keiner Gruppe"}
        f, nr = (1.0, None) if self.aus() else faktor(self.lauf.st["plaene"], g, seite, t, self.regel)
        voll = self.lauf.risiko_jetzt()
        soll, platz = voll * f * float(d.get("anteil") or 1.0), voll * float(self.regel["gruppe_seite_hoechstens"]) - self.offen_eur(g, seite)
        plan = {"trade": trade, "einsatz": f, "nr": nr, "gruppe": g}
        if platz < soll / 2:
            return {**plan, "grund": f"Grenze für {g} {'Kauf' if seite > 0 else 'Verkauf'} erreicht"}
        return {**plan, "ziel_eur": round(min(soll, platz), 4), "platz_eur": round(platz, 4)}


def _zeilen(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()] if pfad.exists() else []
