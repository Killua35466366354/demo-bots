"""Baukasten für Wochen-Ideen auf Stundenkerzen, nur auf dem Papier: ohne Konto, ohne Order, ohne Netz. Kein Bot handelt danach.

Kirons Auftrag vom 25.12.2026 13:01 und 13:05 UTC: Der News-Checker soll jede Woche neue, kurze Strategien zu neuen Nachrichten anlegen und
wieder abnehmen. Starkes so weit wie möglich mitnehmen, alles andere klein halten. Damit dabei nichts erfunden wird, was niemand prüfen kann,
wählt er nur aus einem festen Baukasten: Markt, Richtung und eine von zwei Einstiegsarten. Alles andere steht hier fest. Rückblick und die
wöchentliche Gegenrechnung aller Kombinationen (Projektordner wochen-system, woche.py) rufen dieselben Funktionen auf.

Rückblick vom 25.12.2026: 12 Fassungen auf zehn Märkten, alle im Minus (suche/IDEEN.md). Darum wählt der News-Checker hier nur zum Zählen.

Kerzen sind Stundenkerzen (Bid) mit open, high, low, close. Der Index ist der Beginn der Stunde in UTC ohne Zone. `T` ist der Schluss der
letzten Kerze, die eine Regel kennt, gekauft wird danach.

Eine Idee gilt eine Handelswoche:
- Einstieg ausbruch: eine Stunde schließt über dem Hoch der 24 Stundenkerzen davor (Verkauf: unter dem Tief).
- Einstieg ruecksetzer: Der Kurs ist vom Hoch der letzten 48 Kerzen mindestens 0,75 übliche Tagesspannen zurückgekommen, dann schließt eine
  Stunde über dem Hoch der Stunde davor (Verkauf gespiegelt).
- Nur das erste Signal der Woche zwischen Montag 7 Uhr und Donnerstag 20 Uhr UTC.
- Stop 1,5 übliche Tagesspannen (ATR 14 der fertigen Handelstage davor).
- Ausstieg am Freitag 20 Uhr UTC. Liegt der Trade dann mindestens 1 R im Plus, läuft er weiter, der Stop folgt dem besten Stundenschluss im
  selben Abstand, höchstens bis zum vierten Freitag danach (Ausstieg "laufen"). "freitag" und "ziel" gibt es nur im Rückblick.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from suche import uebung_regeln as ur

STUNDE = pd.Timedelta(hours=1)
FELDER = ("open", "high", "low", "close")
EINSTIEGE = ("ausbruch", "ruecksetzer")
WERTE = {"kanal_std": 24, "rueck_std": 48, "rueck_atr": 0.75, "stop_atr": 1.5, "von_wochentag": 0, "von_std": 7, "bis_wochentag": 3,
         "bis_std": 20, "schluss_wochentag": 4, "schluss_std": 20, "weiter_ab_r": 1.0, "hoechstens_wochen": 4, "ziel_r": 2.0}


def montag(t: pd.Timestamp) -> pd.Timestamp:
    """Der Montag (0 Uhr UTC) der Handelswoche von t. Sonntag gehört schon zur neuen Woche."""
    t = pd.Timestamp(t).normalize()
    return t + pd.Timedelta(days=1) if t.weekday() == 6 else t - pd.Timedelta(days=t.weekday())


def im_fenster(t, w: dict = WERTE) -> np.ndarray:
    """Darf zu dieser Zeit (Schluss einer Stundenkerze, UTC) eingestiegen werden?"""
    t = pd.DatetimeIndex(t)
    n = t.weekday * 24 + t.hour
    return np.asarray((n >= w["von_wochentag"] * 24 + w["von_std"]) & (n <= w["bis_wochentag"] * 24 + w["bis_std"]))


def freitag(t: pd.Timestamp, w: dict = WERTE) -> pd.Timestamp:
    """Der Ausstieg am Ende der Handelswoche von t."""
    return montag(t) + pd.Timedelta(days=w["schluss_wochentag"], hours=w["schluss_std"])


def signale(st: pd.DataFrame, atr: np.ndarray, w: dict = WERTE) -> dict[tuple[str, int], np.ndarray]:
    """Je Einstieg und Richtung: Gibt die Stundenkerze i (mit ihrem Schluss) ein Signal? `atr` je Kerze, bekannt zu ihrem Schluss."""
    h, l, c = (st[x] for x in ("high", "low", "close"))
    k, r = int(w["kanal_std"]), int(w["rueck_std"])
    hoch, tief = h.rolling(k).max().shift(1), l.rolling(k).min().shift(1)
    out = {("ausbruch", 1): (c > hoch).to_numpy(), ("ausbruch", -1): (c < tief).to_numpy()}
    H, L, weit = h.to_numpy(float), l.to_numpy(float), float(w["rueck_atr"]) * np.asarray(atr, float)
    n = len(st)
    kauf, verkauf = np.zeros(n, bool), np.zeros(n, bool)
    dreh_auf, dreh_ab = (c > h.shift(1)).to_numpy(), (c < l.shift(1)).to_numpy()
    for i in np.flatnonzero((dreh_auf | dreh_ab) & np.isfinite(weit)):
        a = i - r + 1
        if a < 0:
            continue
        if dreh_auf[i]:
            j = a + int(np.argmax(H[a:i + 1]))
            kauf[i] = H[j] - L[j:i + 1].min() >= weit[i]
        if dreh_ab[i]:
            j = a + int(np.argmin(L[a:i + 1]))
            verkauf[i] = H[j:i + 1].max() - L[j] >= weit[i]
    return {**out, ("ruecksetzer", 1): kauf, ("ruecksetzer", -1): verkauf}


def folge_stop(stop: float, d: int, bester_schluss: float, dist: float) -> float:
    """Der Stop eines Trades, der über den Freitag läuft: im festen Abstand hinter dem besten Stundenschluss, nie zurück."""
    neu = bester_schluss - d * dist
    return max(stop, neu) if d > 0 else min(stop, neu)


def bleibt(d: int, ein: float, kurs: float, dist: float, w: dict = WERTE) -> bool:
    """Läuft der Trade am Freitag weiter? Nur, wenn er mindestens weiter_ab_r im Plus liegt."""
    return d * (kurs - ein) / dist >= float(w["weiter_ab_r"])


def simuliere(st: pd.DataFrame, i: int, d: int, dist: float, w: dict = WERTE, ausstieg: str = "laufen") -> dict | None:
    """Ein Trade mit Einstieg zur Eröffnung der Kerze i, alles am Bid und ohne Kosten. None, wenn die Kerzen vor dem Ausstieg enden.
    Liegen Stop und Ziel in derselben Kerze, zählt der Stop."""
    o, h, l, c = (st[x].to_numpy(float) for x in FELDER)
    t = st.index
    ein, stop = o[i], o[i] - d * dist
    ziel = ein + d * w["ziel_r"] * dist if ausstieg == "ziel" else None
    zu = freitag(t[i], w)
    ende, laeuft, best = zu + pd.Timedelta(weeks=int(w["hoechstens_wochen"])), False, -np.inf
    letzte = i
    for j in range(i, len(st)):
        if t[j] >= (ende if laeuft else zu):                 # zur ersten Kerze ab dem Ausstieg, auch nach einem Feiertag
            if laeuft or ausstieg != "laufen" or not bleibt(d, ein, o[j], dist, w):
                return _ergebnis(t, i, j, d, ein, o[j], dist, "zeit", stop)
            laeuft = True
        if laeuft:
            stop = folge_stop(stop, d, d * best, dist)
        if (o[j] - stop) * d <= 0 and j > i:
            return _ergebnis(t, i, j, d, ein, o[j], dist, "stop", stop)
        if (d > 0 and l[j] <= stop) or (d < 0 and h[j] >= stop):
            return _ergebnis(t, i, j, d, ein, stop, dist, "stop", stop)
        if ziel is not None and ((d > 0 and h[j] >= ziel) or (d < 0 and l[j] <= ziel)):
            return _ergebnis(t, i, j, d, ein, ziel, dist, "ziel", stop)
        best = max(best, d * c[j])
        letzte = j
    return {"offen": True, "ein": t[i], "kurs": c[letzte], "stop": stop, "laeuft": laeuft, "r_roh": d * (c[letzte] - ein) / dist, "j": letzte}


def _ergebnis(t, i, j, d, ein, aus, dist, grund, stop) -> dict:
    return {"offen": False, "ein": t[i], "aus": t[j], "kurs_ein": float(ein), "kurs_aus": float(aus), "grund": grund, "stop": float(stop),
            "r_roh": float(d * (aus - ein) / dist), "i": i, "j": j}


def tage_und_atr(st: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Tageswerte und je Stundenkerze ATR und Tagestrend, wie sie zu ihrem Schluss bekannt waren (Stand des Vortags)."""
    tg = ur.tage(st, False)
    atr, trend = ur.vom_vortag(tg, st.index)
    return tg, atr, trend


def woche(st: pd.DataFrame, atr: np.ndarray, trend: np.ndarray, sig: dict, mo: pd.Timestamp, einstieg: str, d: int,
          w: dict = WERTE, mit_trend: bool = True) -> int | None:
    """Die Kerze, zu deren Eröffnung die Idee in der Woche ab `mo` einsteigt, oder None. Nur das erste Signal zählt."""
    a, b = st.index.searchsorted(mo - pd.Timedelta(days=1)), st.index.searchsorted(mo + pd.Timedelta(days=5))
    zeiten = st.index[a:b] + STUNDE
    ok = sig[einstieg, d][a:b] & im_fenster(zeiten, w) & np.isfinite(atr[a:b]) & (~np.asarray(mit_trend) | (trend[a:b] == d))
    treffer = np.flatnonzero(ok)
    if not len(treffer):
        return None
    i = a + int(treffer[0]) + 1
    if i >= len(st) or st.index[i] - st.index[i - 1] > pd.Timedelta(hours=3):        # Lücke nach dem Signal: verfällt
        return None
    return i
