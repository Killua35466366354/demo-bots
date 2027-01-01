"""Kursdateien und Trade-Listen richtig laden (VK-50 des Verbesserungs-Komitees, 23.12.2026).

Warum: Die Spalte `utc` der Dateien *_5min.csv.gz steht im europäischen Sommer eine Stunde zu spät (LIESMICH_zeit.md). Das
stand seit dem 11.11.2026 als Satz da, trotzdem rechneten danach 14 Programme auf der falschen Uhr. Diese Datei rechnet
immer um und prüft das Ergebnis an der Börse selbst. Fehlt seit 2024 ein ganzer Handelstag, bricht sie ab (Komitee vom
24.12.2026), ebenso bei fünf halben Tagen in zwei Wochen (01.01.2027). Jede neue Rechnung lädt Kerzen und Listen hierüber:

    from suche import kurse
    gold = kurse.lade("XAUUSD", "2024-01-01", "2026-10-30")       # Index in echtem UTC, ohne Zeitzone
    trades = kurse.lade_liste("/pfad/zur/liste.csv")               # bricht ab, wenn die Liste nicht stimmen kann

Auf der Kommandozeile prüft `python3 kurse.py <liste.csv>` eine Liste und `python3 kurse.py` alle Kursdateien.
Das Original liegt im Repo demo-bots (`suche/kurse.py`). Im Projektordner liegt eine gleiche Kopie neben den Kursdateien, für
Programme ohne das Repo. Versiegelte alte Programme bleiben, wie sie sind (`tests/test_kurse.py`). Diese Datei liest nur.
"""
from __future__ import annotations

import hashlib
import pathlib
import sys
import warnings

import numpy as np
import pandas as pd

ORDNER = pathlib.Path("/mnt/project-files/strategie-suche/daten")
NY = "America/New_York"
INDIZES = {"SPXUSD", "NSXUSD", "GRXEUR", "UKXGBP", "JPXJPY"}
# Die Woche beginnt sonntags in New York: Devisen 17 Uhr, Indizes, Metalle und Öl 18 Uhr
AB_18_UHR = INDIZES | {"XAUUSD", "XAGUSD", "WTIUSD"}
# In dieser Zeit steht in der DAX-Datei ein anderer Index (Schluss 12.002, nächste Eröffnung 3.065)
DAX_FALSCH = (pd.Timestamp("2020-06-15"), pd.Timestamp("2023-12-04"))
GOLD = {"GOLD", "XAUUSD"}
OHNE_PAUSE = {"BTCUSD", "ETHUSD", "BTC", "ETH", "SOLUSD", "XRPUSD", "LTCUSD"}   # Krypto handelt auch am Wochenende
KARFREITAG = {"2024-03-29", "2025-04-18", "2026-04-03", "2027-03-26", "2028-04-14", "2029-03-30", "2030-04-19"}
# Löcher, die schon bekannt sind: Tag der letzten Kerze davor (UTC) -> Märkte, None heißt alle. Hier fehlt also etwas
BEKANNTE_LOECHER = {
    "2024-07-19": {"JPXJPY"},                # Freitag ab 05:05 UTC
    "2024-09-13": {"JPXJPY"},                # die Nacht auf Montag, 16.09.
    "2024-12-31": {"UKXGBP"},                # der 02.01.2025
    "2026-03-23": {"EURJPY"},                # der 24.03.2026
    "2026-09-24": None,                      # der 25.09.2026, für Gold steht er in XAUUSD_1min_utc.csv.gz
}
# Vom 20.02. bis 28.07.2023 fehlt in allen Kursdateien tagsüber jede zweite Stunde (New York, gefunden am 01.01.2027), auch in
# XAUUSD_1min_utc.csv.gz. Ein Ergebnis ab 2022 steht darum auch ohne diese Monate da, `ohne_halbe_tage` nimmt sie heraus
HALBE_TAGE = (pd.Timestamp("2023-02-20"), pd.Timestamp("2023-07-29"))
# Listen, die sich als falsch herausgestellt haben (falsche Uhr, alte Regeln). Prüfsumme -> Name
FALSCHE_LISTEN = {
    "f77cabede4a49abd320cead38dc1daa72633fd012d34e187a9c5d2d75ffcc9f0": "alle_margin.csv",
    "d84868e5a08ced75581aa532370725d03ac864356e6ccbf8a02a2e7bebc555e1": "alle_margin_2026-12-22.csv",
    "6edec3676255bf5528790c07724ec4655859eda227ca6caa83f5a04101a2239e": "alle.csv",
    "80afe2f5c6db2eb9c6b2ba58429315e2c4642204b1a233d7bae312a8aa65b357": "ohne_vortag.csv",
}
ERSATZ = "verbesserung/schwarm-2026-12-23/liste/alle_trades_2026-12-23.csv"


class FalscheDaten(RuntimeError):
    """Die Daten können so nicht stimmen. Nicht umgehen, sondern die Ursache suchen."""


def echtes_utc(zeiten) -> pd.DatetimeIndex:
    """Dateizeit in echtes UTC. Dateizeit plus 2 Stunden ist Ortszeit Athen."""
    ort = (pd.DatetimeIndex(zeiten) + pd.Timedelta(hours=2)).tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
    return ort.tz_convert("UTC").tz_localize(None)


def pruefe_uhr(zeiten, symbol: str) -> None:
    """Beginnt die Handelswoche im Sommer und im Winter zur richtigen Uhrzeit? Sonst stimmt die Uhr nicht."""
    z = pd.Series(pd.DatetimeIndex(zeiten))
    z = z[z >= pd.Timestamp("2024-01-01")]                    # davor hatten DAX und FTSE andere Handelszeiten
    ny = z[z.diff() > pd.Timedelta(hours=40)].dt.tz_localize("UTC").dt.tz_convert(NY)
    soll = 18 * 60 if symbol in AB_18_UHR else 17 * 60
    minute, sommer = ny.dt.hour * 60 + ny.dt.minute, ny.map(lambda t: bool(t.dst()))
    for name, teil in (("Sommer", minute[sommer]), ("Winter", minute[~sommer])):
        if len(teil) >= 4 and abs(teil.median() - soll) > 20:
            ist = int(teil.median())
            raise FalscheDaten(f"{symbol}: Die Woche beginnt im {name} um {ist // 60:02d}:{ist % 60:02d} New York statt um "
                               f"{soll // 60}:00. Die Uhr der Daten stimmt nicht.")


def loecher(zeiten, wochenende: bool = True) -> list[tuple[pd.Timestamp, pd.Timestamp, float]]:
    """Wo fehlt ein Handelstag? Letzte Kerze davor, erste danach und die Stunden dazwischen. Die längste normale Pause ist im
    Winter wie im Sommer rund 50 Stunden am Wochenende (56 nach einem frühen Freitagsschluss) und 5 Stunden sonst. Erlaubt sind
    60 und 20 Stunden, dazu 24 für Karfreitag, Weihnachten und Neujahr. Halbe Tage findet das nicht. Nicht für Indizes, die nur
    zu Börsenzeiten Kurse haben. wochenende=False für Krypto."""
    t = pd.DatetimeIndex(zeiten)
    ny, aus = t.tz_localize("UTC").tz_convert(NY).tz_localize(None), []
    for i in np.flatnonzero(np.diff(t.values) > np.timedelta64(20, "h")):
        mittag = pd.date_range(ny[i].normalize(), ny[i + 1]) + pd.Timedelta(hours=12)
        tage = [x for x in mittag if ny[i] < x < ny[i + 1]]                  # nur Tage, deren Mittag fehlt
        frei = sum(x.weekday() < 5 and ((x.month, x.day) in ((12, 25), (1, 1)) or f"{x:%Y-%m-%d}" in KARFREITAG) for x in tage)
        stunden = (t[i + 1] - t[i]) / pd.Timedelta(hours=1)
        if stunden > (60 if wochenende and any(x.weekday() == 5 for x in tage) else 20) + 24 * frei:
            aus.append((t[i], t[i + 1], stunden))
    return aus


def halbe_tage(zeiten) -> pd.DatetimeIndex:
    """Werktage, an denen zwischen 3 und 16 Uhr New York mindestens drei von 13 Stunden ganz fehlen. Feiertage zählen mit."""
    ny = pd.DatetimeIndex(zeiten).tz_localize("UTC").tz_convert(NY).tz_localize(None).floor("h").unique()
    ny = ny[(ny.hour >= 3) & (ny.hour < 16) & (ny.day_of_week < 5)]
    je_tag = pd.Series(1, index=ny).groupby(ny.normalize()).size()
    return pd.DatetimeIndex(je_tag.index[je_tag <= 10])


def ohne_halbe_tage(trades: pd.DataFrame, spalte: str = "ein") -> pd.DataFrame:
    """Dieselben Trades ohne die Monate, in denen jede zweite Stunde fehlt. `spalte` ist die Zeit des Einstiegs."""
    t = pd.to_datetime(trades[spalte])
    return trades[(t < HALBE_TAGE[0]) | (t >= HALBE_TAGE[1])]


def pruefe_luecken(zeiten, symbol: str) -> None:
    """Bricht ab, wenn seit 2024 ein Handelstag fehlt, den niemand kennt. Am 26.11.2026 fehlten den Terminkontrakten von Yahoo
    33 Stunden, und der Rückblick der Groß-Box lag darum um 6,7 R falsch, ohne dass es jemand sah."""
    z = pd.DatetimeIndex(zeiten)
    for a, b, h in loecher(z[z >= pd.Timestamp("2024-01-01")], symbol not in OHNE_PAUSE):      # davor andere Handelszeiten
        tag = f"{a:%Y-%m-%d}"
        if tag in BEKANNTE_LOECHER and (BEKANNTE_LOECHER[tag] is None or symbol in BEKANNTE_LOECHER[tag]):
            continue
        raise FalscheDaten(f"{symbol}: Zwischen {a:%d.%m.%Y %H:%M} und {b:%d.%m.%Y %H:%M} UTC fehlen {h:.0f} Stunden Kerzen. "
                           "Bitte nachladen. Gibt es sie nirgends, kommt der Tag mit Grund in BEKANNTE_LOECHER.")
    # Feiertage und kurze Ausfälle machen höchstens drei halbe Tage in zehn Werktagen, der Schaden von 2023 zehn von zehn
    halb = halbe_tage(z[z >= pd.Timestamp("2024-01-01")])
    for tag in halb:
        n = ((halb > tag - pd.Timedelta(days=14)) & (halb <= tag)).sum()
        if n >= 5:
            raise FalscheDaten(f"{symbol}: In den zwei Wochen bis {tag:%d.%m.%Y} fehlen an {n} Tagen mindestens drei Stunden. "
                               "Bitte nachladen.")


def lade(symbol: str, von=None, bis=None, ordner=None, dax_luecke: bool = True) -> pd.DataFrame:
    """5-Minuten-Kerzen (Bid) in echtem UTC. `bis` gehört nicht mehr dazu, ein reines Datum meint 0 Uhr UTC."""
    d = pd.read_csv(pathlib.Path(ordner or ORDNER) / f"{symbol}_5min.csv.gz", index_col=0, parse_dates=True)
    d.index = echtes_utc(d.index)
    d = d[~d.index.isna()].sort_index(kind="stable")
    d = d[~d.index.duplicated(keep="last")]
    d.index.name = "utc"
    pruefe_uhr(d.index, symbol)
    pruefe_luecken(d.index, symbol)
    if symbol == "GRXEUR" and dax_luecke:
        d = d[(d.index < DAX_FALSCH[0]) | (d.index >= DAX_FALSCH[1])]
    if von is not None:
        d = d[d.index >= pd.Timestamp(von)]
    if bis is not None:
        d = d[d.index < pd.Timestamp(bis)]
    if ((d.index >= HALBE_TAGE[0]) & (d.index < HALBE_TAGE[1])).any():
        warnings.warn(f"{symbol}: Von Februar bis Juli 2023 fehlt jede zweite Stunde. Das Ergebnis auch ohne diese Monate nennen "
                      "(kurse.ohne_halbe_tage).", stacklevel=2)
    return d


def fehler_in_liste(t: pd.DataFrame) -> list[str]:
    """Was in einer Trade-Liste nicht stimmen kann. Leere Liste heißt: nichts gefunden, nicht: alles richtig."""
    aus = []
    ein, raus = pd.to_datetime(t["ein"]), pd.to_datetime(t["aus"])
    if ein.isna().any() or raus.isna().any() or pd.to_numeric(t["r"], errors="coerce").isna().any():
        aus.append("Zeilen ohne Zeit oder ohne Ergebnis")
    if (raus < ein).any():
        aus.append(f"{int((raus < ein).sum())} Trades enden vor ihrem Einstieg")
    # derselbe Einstieg mit verschiedenem Ausstieg ist erlaubt (zwei Stücke, zwei Signale), die gleiche Zeile zweimal nicht
    gleich = t.duplicated([s for s in ("id", "markt", "ein", "aus", "r", "richtung", "stop_abstand") if s in t])
    if gleich.any():
        aus.append(f"{int(gleich.sum())} Trades stehen doppelt da")
    markt = t["markt"].astype(str)
    zu = {"Goldpause": 0, "Wochenende": 0}
    for spalte, zeit in (("ein", ein), ("aus", raus)):
        ny = zeit.dt.tz_localize("UTC").dt.tz_convert(NY)
        rand = (spalte == "aus") & (ny.dt.minute < 15)       # das Ende der letzten Kerze vor der Pause ist erlaubt
        zu["Goldpause"] += int((markt.isin(GOLD) & (ny.dt.hour == 17) & ~rand).sum())
        tag, h = ny.dt.weekday, ny.dt.hour
        geschlossen = (tag == 5) | ((tag == 4) & (h >= 17) & ~((h == 17) & rand)) | ((tag == 6) & (h < 17))
        zu["Wochenende"] += int((~markt.isin(OHNE_PAUSE) & geschlossen).sum())
    for name, n in zu.items():
        if n:
            aus.append(f"{n} Zeiten liegen in der {name}, da ist die Börse zu (falsche Uhr?)" if name == "Goldpause"
                       else f"{n} Zeiten liegen am {name}, da ist die Börse zu (falsche Uhr?)")
    if {"r_brutto", "kosten_r"} <= set(t.columns):
        falsch = (t["r_brutto"] - t["kosten_r"] - t["r"]).abs() > 1e-6
        if falsch.any():
            aus.append(f"bei {int(falsch.sum())} Trades ist r nicht r_brutto minus kosten_r (Kosten doppelt oder gar nicht)")
    return aus


def lade_liste(pfad) -> pd.DataFrame:
    """Trade-Liste mit den Spalten id, markt, ein, aus, r. Bricht ab, wenn sie bekannt falsch ist oder nicht stimmen kann."""
    roh = pathlib.Path(pfad).read_bytes()
    name = FALSCHE_LISTEN.get(hashlib.sha256(roh).hexdigest())
    if name:
        raise FalscheDaten(f"{name} ist als falsch bekannt. Ersatz: {ERSATZ} im Projektordner.")
    t = pd.read_csv(pfad, parse_dates=["ein", "aus"])
    funde = fehler_in_liste(t)
    if funde:
        raise FalscheDaten(f"{pathlib.Path(pfad).name}: " + ", ".join(funde))
    return t


if __name__ == "__main__":
    schlecht = 0
    for ziel in sys.argv[1:] or sorted(p.name[:6] for p in ORDNER.glob("*_5min.csv.gz")):
        try:
            n = len(lade_liste(ziel)) if len(sys.argv) > 1 else len(lade(ziel))
            print(f"{ziel}: in Ordnung, {n} Zeilen", flush=True)
        except FalscheDaten as e:
            schlecht += 1
            print(f"FALSCH {e}", flush=True)
    sys.exit(1 if schlecht else 0)
