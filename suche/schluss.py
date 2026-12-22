"""Belegt den Schluss einer Position zum Markt, bevor ein Bot ihn bucht.

Am 27.11.2026 um 20:46 UTC schloss das Vorhersage-Modell seinen US500-Kauf zur Ausstiegszeit. Capital.com bestätigte den
Schluss ohne "REJECTED" und mit dem Kurs 0,24, die Position lag aber weiter offen. Der Bot buchte -19,69 R statt etwa
+0,2 R, hielt die Position im nächsten Lauf für fremd und führte sie nicht mehr. Dieselbe Buchung ohne Prüfung hatten
der Tag nach einem VIX-Sprung, Williams %R, der 4-Std.-Ausbruch auf DAX, FTSE, Nikkei und auf Bitcoin, Ether, Bollinger
Krypto und die drei Kopierer in suche/buendel_bot.py.

Darum gilt ein Schluss erst als belegt, wenn die Position nicht mehr in der Liste des Kontos steht und der bestätigte Kurs
höchstens einen Stop-Abstand vom Kurs des Laufs entfernt liegt. Sonst bucht der Bot nichts. Liegt die Position noch da,
schließt er sie im nächsten Lauf wieder nach seinen Regeln. Ist sie weg, liest er den Schlusskurs wie nach einem Stop aus
der Kontoaktivität. Dieser Teil sendet nichts an den Broker, er liest nur die Positionen.

Seit dem 22.12.2026 muss der bestätigte Kurs näher am Kurs des Laufs liegen, höchstens ein Viertel Stop-Abstand
(KURS_ANTEIL). Ein ganzer Stop-Abstand ließ zwei falsche Bestätigungen durch: Am 19.12.2026 um 22:16 UTC bestätigte
Capital.com den Zeitausstieg von Bollinger Krypto bei Ether mit 1.525,74, auf den Cent dem Einstiegskurs, der Markt
stand bei rund 1.557 (gebucht -0,03 R, richtig etwa +0,97 R). Am 08.12.2026 um 07:02 UTC bekam das Bündel ohne Gold für
seine Nikkei-Kopie 58.993,6, die Quelle 25 Sekunden davor 59.890,3 und V1 mit wachsendem Einsatz 2 Sekunden danach
59.902,8. Beim Gold-Bot fiel derselbe Fehler schon am 18.11.2026 auf (gold/bot/runner.py, bot_close_level). Liegt der
bestätigte Kurs weiter weg und ist die Position nachweislich weg, zählt der Kurs des Laufs. Die Kontoaktivität ist in
dem Moment meist noch leer (gold-cb am 25.11. und 09.12.2026). Den sicheren Kurs liest suche/schluss_pruefen.py ein paar
Minuten später dort nach und berichtigt die Zeile."""

from __future__ import annotations

import pandas as pd

ANDERER_KURS = "Schluss mit dem Kurs des Laufs gebucht"      # Ereignis im Log, dazu beide Kurse
KURS_ANTEIL = 0.25      # so viel vom Stop-Abstand darf der bestätigte Kurs höchstens vom Kurs des Laufs abweichen
ANLAUF = pd.Timedelta(minutes=5)      # so lange nach der Startzeit des Laufs kann in der Kontoaktivität noch die Eröffnung kommen


def _num(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def noch_offen(client, deal_id: str) -> bool | None:
    """Steht die Position noch in der Liste des aktiven Kontos? None, wenn die Liste nicht lesbar ist."""
    try:
        alle = client.positions()
    except Exception as err:                # noqa: BLE001 - dann zählt nur der Kurs
        print(f"Positionen nach dem Schluss nicht lesbar: {err}")
        return None
    return any(str((x.get("position") or {}).get("dealId")) == str(deal_id) for x in alle or [])


def belegt(client, conf: dict | None, deal_id: str, kurs: float | None,
           abstand: float | None) -> tuple[float | None, dict]:
    """(Schlusskurs, {}) für einen belegten Schluss, sonst (None, Angaben fürs Log). `kurs` ist der Kurs des Laufs, zu
    dem die Position zum Markt schließt (Kauf am Bid, Verkauf am Ask), `abstand` der Stop-Abstand des Trades. Ohne Kurs
    in der Bestätigung gilt `kurs`. Ohne `kurs` zählt nur, ob die Position weg ist.

    Weicht der bestätigte Kurs mehr als KURS_ANTEIL vom Stop-Abstand ab, aber höchstens einen ganzen, und ist die
    Position weg, gibt es (kurs, Angaben): Gebucht wird der Kurs des Laufs. Ist die Liste der Positionen dann nicht
    lesbar, ist der Schluss nicht belegt."""
    level, kurs, abstand = _num((conf or {}).get("level")), _num(kurs), _num(abstand)
    offen = noch_offen(client, deal_id)
    abweichung = abs(level - kurs) if None not in (level, kurs, abstand) else 0.0
    weit = abstand is not None and abweichung > abs(abstand)
    fraglich = abstand is not None and abweichung > KURS_ANTEIL * abs(abstand)
    schluss = kurs if level is None else level
    angaben = {"kurs_bestaetigt": level, "kurs_lauf": kurs, "noch_offen": offen}
    if offen or weit or schluss is None or (fraglich and offen is None):
        return None, angaben
    if fraglich:
        print(f"Schluss {deal_id}: Der bestätigte Kurs {level} passt nicht zum Kurs des Laufs {kurs}, gebucht wird der "
              f"Kurs des Laufs")
        return kurs, angaben
    return schluss, {}


def schluss_zeile(zeilen: list[dict], opened_utc, entry, eindeutig: tuple = ("SL", "TP", "CLOSE_OUT")) -> dict | None:
    """Die Zeile der Kontoaktivität, mit der die Position schloss, sonst None. `zeilen` gehören zu dieser Position (type
    POSITION, angenommen), je mit dateUTC, source, level und actions.

    Zuerst zählt ein eindeutiger Schluss (Quelle in `eindeutig` oder POSITION_CLOSED). Sonst ein USER: So bucht der Broker
    einen Schluss von Hand oder über die Schnittstelle, aber auch die Eröffnung durch den Bot. Darum zählt er erst
    ANLAUF nach `opened_utc`, nie zum Einstiegskurs und nur, wenn der Broker keine actions nennt: Schiebt der Bot seinen
    Stop, steht das dort auch als USER mit einem Kurs (STOP_LIMIT_AMENDED). Ohne diese zweite Suche fände ein Bot einen
    Schluss von Hand nicht, wenn der Broker keine actions mitschickt, und buchte nach einer Stunde geschätzt den Stop."""
    zeilen = sorted((z for z in zeilen if z.get("level") is not None), key=lambda z: str(z.get("dateUTC") or ""))
    klar = [z for z in zeilen if z.get("source") in eindeutig or "POSITION_CLOSED" in (z.get("actions") or [])]
    if klar:
        return klar[-1]
    ab = pd.Timestamp(opened_utc)
    ab = (ab.tz_convert("UTC").tz_localize(None) if ab.tzinfo else ab) + ANLAUF
    for z in reversed(zeilen):
        wann = pd.to_datetime(z.get("dateUTC") or None, errors="coerce")
        if z.get("source") == "USER" and not z.get("actions") and wann is not None and not pd.isna(wann):
            wann = wann.tz_convert("UTC").tz_localize(None) if wann.tzinfo else wann
            if wann >= ab and abs(float(z["level"]) - float(entry)) > 1e-9:
                return z
    return None


def merken(op: dict, grund: str, kurs: float | None) -> None:
    """Schreibt in den offenen Trade, dass der Bot ihn schon schließen wollte: Grund und Kurs des Laufs."""
    op["schliessen_versucht"], op["schliessen_kurs"] = grund, _num(kurs)


def nach_versuch(op: dict, level: float | None, quelle: str) -> tuple[float | None, str, bool]:
    """(Schlusskurs, Grund, geschätzt) für eine Position, die beim Broker weg ist. `level` und `quelle` kommen aus der
    Kontoaktivität. Hat der Bot sie vorher selbst geschlossen, ohne dass der Schluss belegt war, zählt sein Grund: Die
    Kontoaktivität nennt einen Schluss über die Schnittstelle wie einen von Hand USER. Steht dort noch kein Kurs, gilt der
    Kurs des Laufs, in dem er schloss, und nicht der Stop."""
    grund = op.get("schliessen_versucht")
    if not grund or quelle in ("SL", "TP", "CLOSE_OUT"):
        return level, quelle or "SL", level is None
    return (op.get("schliessen_kurs") if level is None else level), grund, level is None
