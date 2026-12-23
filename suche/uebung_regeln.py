"""Die fünf Regeln der Übungs-Bots (suche/uebung_bots.py) auf Stundenkerzen.

Kirons Auftrag vom 23.12.2026 22:39 und 22:42 UTC: Fünf Ideen, die in der Durchsicht der alten Tests knapp gescheitert
waren, sollen auf Demo handeln, sobald ihre Lage wieder vorkommt. Hier stehen nur die Regeln, ohne Konto und ohne Order.
Bot und Rückblick (suche/uebung_rueckblick.py) rufen dieselben Funktionen auf, so kann keiner etwas anderes rechnen.

Kerzen sind überall Stundenkerzen (Bid) mit den Spalten open, high, low, close. Der Index ist der Beginn der Stunde in UTC
ohne Zone. `T` ist immer der Schluss der letzten Kerze, die eine Regel kennt, gekauft wird danach.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

STUNDE = pd.Timedelta(hours=1)
NY, ATHEN = "America/New_York", "Europe/Athens"
MIN_STUNDEN = 5                        # so viele Stundenkerzen braucht ein gültiger Handelstag
HOCH_TAGE, MIN_STUNDEN_BROKER = 15, 9  # 15-Tage-Hoch, so viele Stundenkerzen braucht ein Broker-Tag
VORLAUF_TAGE = 100                     # so viele gültige Tage davor braucht der Tagestrend (EMA 50)


def _ort(t, zone: str) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(t).tz_localize("UTC").tz_convert(zone).tz_localize(None)


def handelstag(t) -> pd.DatetimeIndex:
    """Der Handelstag beginnt um 17 Uhr New York und heißt wie der Kalendertag, an dem er endet."""
    return (_ort(t, NY) + pd.Timedelta(hours=7)).normalize()


def tage(st: pd.DataFrame, krypto: bool) -> pd.DataFrame:
    """Je gültigem Handelstag ATR 14 und Tagestrend am Ende dieses Tages. Trend wie in den versiegelten Runden: plus 1, wenn
    der Schluss über dem EMA 50 liegt und der EMA über seinem Wert von vor fünf Tagen, minus 1 gespiegelt, sonst 0. Hoch und
    Tief ohne die Stunde 17 bis 18 Uhr New York. Krypto hat sieben Handelstage, Gold fünf."""
    pause = _ort(st.index, NY).hour == 17
    d = pd.DataFrame({"h": st["high"].where(~pause), "l": st["low"].where(~pause), "c": st["close"]}).groupby(
        handelstag(st.index)).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
    d = d[(d["n"] >= MIN_STUNDEN) & (krypto | (d.index.weekday < 5))]
    vor = d["c"].shift(1)
    tr = np.fmax(d["h"] - d["l"], np.fmax((d["h"] - vor).abs(), (d["l"] - vor).abs()))
    ema = d["c"].ewm(span=50, adjust=False).mean()
    warm = np.arange(len(d)) >= VORLAUF_TAGE
    hoch, tief = (d["c"] > ema) & (ema > ema.shift(5)) & warm, (d["c"] < ema) & (ema < ema.shift(5)) & warm
    return pd.DataFrame({"atr": tr.rolling(14).mean(), "trend": hoch.astype(int) - tief.astype(int)}, index=d.index)


def vom_vortag(tg: pd.DataFrame, t) -> tuple[np.ndarray, np.ndarray]:
    """ATR und Trend am Ende des letzten gültigen Tages vor dem Handelstag von t."""
    i = np.searchsorted(tg.index.values, handelstag(t).values, side="left") - 1
    ok, j = i >= 0, np.maximum(i, 0)
    return np.where(ok, tg["atr"].to_numpy()[j], np.nan), np.where(ok, tg["trend"].to_numpy()[j], 0)


def _aus(t, d, sd, ok) -> pd.DataFrame:
    ok = np.asarray(ok) & np.isfinite(sd) & (np.asarray(d) != 0)
    return pd.DataFrame({"d": np.asarray(d, int)[ok], "sd": np.asarray(sd, float)[ok]}, index=pd.DatetimeIndex(t)[ok])


# ---- 1. Gold über dem Hoch von 15 Tagen ----

def broker_tage(st: pd.DataFrame, vor: pd.Timestamp | None = None) -> pd.DataFrame:
    """Hoch und Tief je Broker-Tag (Mitternacht Athen), nur Tage mit genug Kerzen. Mit `vor` nur die 15 Tage davor."""
    d = st.groupby(_ort(st.index, ATHEN).normalize()).agg(h=("high", "max"), l=("low", "min"), n=("high", "size"))
    d = d[d["n"] >= MIN_STUNDEN_BROKER]
    return d if vor is None else d[d.index < vor].iloc[-HOCH_TAGE:]


def marken(st: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Je Broker-Tag die Kauf- und die Verkaufsmarke aus den 15 Tagen davor."""
    d = broker_tage(st)
    return pd.DataFrame({"kauf": d["h"].rolling(HOCH_TAGE).max().shift(1) * (1 + p["puffer"]),
                         "verkauf": d["l"].rolling(HOCH_TAGE).min().shift(1) * (1 - p["puffer"])})


def marken_heute(spannen: dict, p: dict) -> tuple[float, float]:
    """Dieselben Marken aus den gemerkten Spannen der letzten 15 Tage ({Tag: [Hoch, Tief]})."""
    if len(spannen) < HOCH_TAGE:
        return float("nan"), float("nan")
    return max(h for h, _ in spannen.values()) * (1 + p["puffer"]), min(t for _, t in spannen.values()) * (1 - p["puffer"])


def ausbruch(kurs: float, tief: float, hoch: float, kauf: float, verkauf: float) -> int:
    """plus 1, wenn der Kurs über der Kaufmarke steht und in der letzten Stunde noch darunter war (tief), minus 1 gespiegelt."""
    return 1 if tief < kauf <= kurs else -1 if hoch > verkauf >= kurs else 0


def im_fenster(t, p: dict) -> np.ndarray:
    ort = _ort(t, ATHEN)
    return np.asarray((ort.hour >= p["von_std"]) & (ort.hour < p["bis_std"]) & (ort.weekday < 5))


# ---- 2. Krypto gegen den US100 ----

def lauf_24h(vorbild: pd.Series, t: pd.DatetimeIndex, p: dict) -> np.ndarray:
    """Bewegung des Vorbilds (Logarithmus) in den 24 Stunden vor t. `vorbild` sind Schlusskurse, der Index ist ihr Ende. Ist
    der letzte Kurs älter als p["frisch_min"] Minuten, gibt es keinen Wert."""
    zeit, c = vorbild.index.values, vorbild.to_numpy(float)
    a = np.searchsorted(zeit, t.values, side="right") - 1
    b = np.searchsorted(zeit, (t - pd.Timedelta(hours=24)).values, side="right") - 1
    ja = np.maximum(a, 0)
    frisch = (t.values - zeit[ja]) <= np.timedelta64(int(p["frisch_min"]), "m")
    return np.where((b >= 0) & frisch, np.log(c[ja] / c[np.maximum(b, 0)]), np.nan)


def gegen_vorbild(vorbild: pd.Series, tg: pd.DataFrame, t: pd.DatetimeIndex, p: dict) -> pd.DataFrame:
    """Ein Wert je Kalendertag zur festen Uhrzeit (t). Lief das Vorbild mehr als p["schwelle"] Streuungen, dann gegen diese
    Richtung, aber nur mit dem Tagestrend des Coins."""
    lauf = lauf_24h(vorbild, t, p)
    streu = pd.Series(lauf).rolling(p["streuung_tage"], min_periods=p["streuung_min"]).std().shift(1).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        z = lauf / streu
    d = np.where(z > p["schwelle"], -1, np.where(z < -p["schwelle"], 1, 0))
    atr, trend = vom_vortag(tg, t)
    return _aus(t, d, p["stop_atr"] * atr, trend == d)


# ---- 3. Krypto-Ausbruch aus dem Band auf 4-Stunden-Kerzen ----

def _wilder(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def vierer(st: pd.DataFrame, versatz: int) -> pd.DataFrame:
    """4-Stunden-Kerzen aus vier Stundenkerzen, Beginn um `versatz` Stunden verschoben. Der Index ist ihr Ende."""
    std = st.index.values.astype("datetime64[h]").astype(np.int64)
    k = st.groupby((std - versatz) // 4).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                             close=("close", "last"), n=("close", "size"))
    k.index = pd.DatetimeIndex(((k.index.to_numpy() + 1) * 4 + versatz).astype("datetime64[h]").astype("datetime64[ns]"))
    return k


def band(st: pd.DataFrame, tg: pd.DataFrame, p: dict, versaetze=range(4)) -> pd.DataFrame:
    """Zu jeder vollen Stunde die 4-Stunden-Kerze, die gerade endet: Schluss außerhalb des Bollinger-Bands, RSI und
    Tagestrend in derselben Richtung, dann mit dem Ausbruch. Kerzen mit Versatz v enden zu den Stunden v, v + 4 und so weiter."""
    teile = []
    for versatz in versaetze:
        k = vierer(st, versatz)
        c = k["close"]
        mitte, streu, dc = c.rolling(p["band_n"]).mean(), c.rolling(p["band_n"]).std(ddof=0), c.diff()
        auf, ab = _wilder(dc.clip(lower=0).fillna(0.0), 14), _wilder((-dc).clip(lower=0).fillna(0.0), 14)
        rsi = np.where(ab == 0, 100.0, 100 - 100 / (1 + auf / ab.where(ab > 0)))
        vor = c.shift(1)
        atr = _wilder(np.fmax(k["high"] - k["low"], np.fmax((k["high"] - vor).abs(), (k["low"] - vor).abs())), 14)
        d = np.where((c > mitte + p["band_breite"] * streu) & (rsi > p["rsi"]), 1,
                     np.where((c < mitte - p["band_breite"] * streu) & (rsi < 100 - p["rsi"]), -1, 0))
        ok = (k["n"] == 4).to_numpy() & (np.arange(len(k)) > p["vorlauf_kerzen"]) & (vom_vortag(tg, k.index)[1] == d)
        teile.append(_aus(k.index, d, p["stop_atr"] * atr.to_numpy(), ok))
    return pd.concat(teile).sort_index()


# ---- 4. Gold läuft auf einmal weit ----

def schub(st: pd.DataFrame, tg: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Zu jeder vollen Stunde der Weg der letzten p["stunden"] Handelsstunden in ATR 14. Erreicht er die Schwelle und tat es
    eine Stunde davor noch nicht, dann mit der Bewegung. Mit p["trend"] nur in Richtung des Tagestrends."""
    t = st.index + STUNDE
    atr, trend = vom_vortag(tg, t)
    with np.errstate(invalid="ignore", divide="ignore"):
        weg = ((st["close"] - st["close"].shift(p["stunden"])).to_numpy()) / atr
    seite = np.where(weg >= p["schwelle"], 1, np.where(weg <= -p["schwelle"], -1, 0))
    d = np.where(seite != np.r_[0, seite[:-1]], seite, 0)
    minute = t.hour * 60 + t.minute
    frei = ~((minute >= p["sperre_utc"][0]) & (minute <= p["sperre_utc"][1])) & (_ort(t, NY).hour != 17)
    return _aus(t, d, p["stop_atr"] * atr, frei & ((trend == d) | (not p["trend"])))


# ---- 5. Aufschlag auf Coinbase ----

def aufschlag_z(coinbase: pd.Series, binance: pd.Series, p: dict) -> pd.Series:
    """Wie weit der Aufschlag von Coinbase gegen Binance im Mittel von 24 Stunden über seinem Mittel der letzten 30 Tage
    liegt, in Streuungen. Beide Reihen sind Schlusskurse je Stunde, der Index ist der Beginn der Stunde."""
    m = (coinbase.reindex(binance.index) / binance - 1).rolling(p["mittel_std"], min_periods=p["mittel_min"]).mean()
    lang = m.rolling(p["fenster_std"], min_periods=p["fenster_min"])
    return (m - lang.mean()) / lang.std()


def aufschlag(z: pd.Series, tg: pd.DataFrame, p: dict) -> pd.DataFrame:
    t = z.index + STUNDE
    return _aus(t, np.where(z.to_numpy() > p["z_ueber"], 1, 0), p["stop_atr"] * vom_vortag(tg, t)[0], True)


def ausstieg(t: pd.Timestamp, p: dict) -> pd.Timestamp:
    """Spätester Ausstieg. Endet er bei Gold (p["ohne_wochenende"]) am Samstag oder Sonntag, zählt das Wochenende nicht mit."""
    zu = pd.Timestamp(t) + pd.Timedelta(minutes=p["halte_min"])
    return zu + pd.Timedelta(hours=48) if p.get("ohne_wochenende") and zu.weekday() >= 5 else zu
