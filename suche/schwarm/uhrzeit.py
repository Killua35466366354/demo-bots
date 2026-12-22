"""Uhrzeit und Teilnehmer: Nur ein Bruch in der Heimatzeit zählt (Helfer "uhrzeit" der Schwarm-Suche vom 22.12.2026).

Regel: Altes Hoch und altes Tief sind Hoch und Tief der letzten 20 fertigen Handelstage. Es zählt das erste Überqueren des Handelstags (eine
Fünf-Minuten-Kerze schließt dahinter, die davor noch nicht). Liegt es in der Heimatzeit des Markts, wird zur nächsten Kerze in Richtung des
Bruchs gehandelt, sonst an diesem Tag in dieser Richtung nicht. Heimatzeit in Ortszeit: US-Indizes 9:30 bis 16:00 New York, FTSE 8:00 bis
16:30 London, Nikkei 9:00 bis 15:00 Tokio, Gold und Silber 8:00 London bis 13:30 New York. Stop 1 Tages-ATR, kein Ziel. Raus zum Ende der
ersten Heimatzeit (auch am Einstiegstag), in der der Kurs wieder innerhalb der alten Marke schließt, sonst am fünften Wochentag danach.
Grund: Große Anleger handeln in der Hauptzeit ihres Markts und verteilen Aufträge über Tage. Nachts steht hinter dem Bruch niemand.
Bekannt vor 2024: Gewinnfaktor 1,28 (2016 bis 2020) und 0,91 (2021 bis 2023)."""
import numpy as np, pandas as pd

MAERKTE = ["SPXUSD", "NSXUSD", "UKXGBP", "JPXJPY", "XAUUSD", "XAGUSD"]
NY, LON, TOK = "America/New_York", "Europe/London", "Asia/Tokyo"
# Beginn (Ort, Minute) und Ende (Ort, Minute) der Heimatzeit
HEIMAT = {"SPXUSD": ((NY, 570), (NY, 960)), "NSXUSD": ((NY, 570), (NY, 960)), "UKXGBP": ((LON, 480), (LON, 990)),
          "JPXJPY": ((TOK, 540), (TOK, 900)), "XAUUSD": ((LON, 480), (NY, 810)), "XAGUSD": ((LON, 480), (NY, 810))}
TAGE_ALT, STOP_ATR, TAGE_MAX = 20, 1.0, 5


def ortszeit(m, ort):
    """Minute des Tages und Kalendertag am Ort, je Fünf-Minuten-Kerze (Beginn der Kerze)."""
    std, inv = np.unique(m.t.astype("datetime64[h]"), return_inverse=True)
    lokal = pd.DatetimeIndex(std).tz_localize("UTC").tz_convert(ort).tz_localize(None).values.astype("datetime64[m]")
    versatz = (lokal - std.astype("datetime64[m]")).astype(np.int64)
    x = m.t.astype("datetime64[m]").astype(np.int64) + versatz[inv]
    return x % 1440, x // 1440


def heimat_ende(sym, tag, plus):
    """Ende der Heimatzeit plus Wochentage nach dem Ortstag, in UTC. Steht im Kalender, braucht keine Kurse."""
    ort, minute = HEIMAT[sym][1]
    d = np.busday_offset(np.datetime64(int(tag), "D"), plus, roll="forward")
    return (pd.Timestamp(d) + pd.Timedelta(minutes=minute)).tz_localize(ort).tz_convert("UTC").tz_localize(None).to_datetime64().astype("datetime64[ns]")


def signale(sym, lade):
    m = lade(sym); g = m.gpos[m.tix]; aus = []
    (ort_a, von), (ort_b, bis) = HEIMAT[sym]
    (xa, _), (xb, tag_b) = ortszeit(m, ort_a), ortszeit(m, ort_b)
    daheim = (xa >= von) & (xb < bis)
    if ort_a != ort_b: daheim &= xb >= 120                      # Gold, Silber: nicht der Abend in New York
    gleich = np.r_[False, g[1:] == g[:-1]]
    for d in (1, -1):
        alt = pd.Series(d * (m.gh if d > 0 else m.gl)).rolling(TAGE_ALT).max().to_numpy()
        marke = np.where(g >= 1, alt[np.maximum(g - 1, 0)], np.nan)  # nur Tage bis zum Vortag
        C = d * m.c
        with np.errstate(invalid="ignore"): drueber = C > marke
        neu = np.flatnonzero(drueber & ~np.r_[False, drueber[:-1]] & gleich & (g >= 1))
        _, q = np.unique(g[neu], return_index=True)               # erster Bruch des Handelstags, egal wann
        for i in neu[q]:
            if not daheim[i] or i >= m.n - 1: continue
            atr = m.atr_vor[g[i]]
            if not atr > 0: continue
            raus = heimat_ende(sym, tag_b[i], TAGE_MAX)
            for n in range(TAGE_MAX):
                u = heimat_ende(sym, tag_b[i], n); j = int(np.searchsorted(m.t, u)) - 1     # letzte Kerze vor diesem Ende
                if i < j < m.n - 1 and C[j] < marke[i]:
                    raus = u; break
            aus.append({"i0": int(i) + 1, "d": d, "sd": STOP_ATR * float(atr), "zd": 0.0, "t_max": raus})
    return aus
