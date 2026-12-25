"""Baukasten der Strategie-Werkstatt: alle Fassungen, die sich aus wenigen festen Bausteinen bauen lassen, auf den sechs billigen Märkten.

Kirons Auftrag vom 25.12.2026 19:02 UTC: Ein System soll verstehen, wie Regeln ausgesucht werden, und für das nächste Jahr selbst Strategien
aussuchen, anpassen und neu entwickeln. Damit man das Aussuchen prüfen kann, braucht es eine Menge von Strategien, die niemand vorher nach dem
Ergebnis gesiebt hat. Das ist dieser Baukasten: jede Kombination wird gerechnet, auch die schlechten.

Eine Fassung ist ein Text wie `NSXUSD.ausbruch20.k240.trend.s3.lauf`:
Markt, Einstieg mit Zahl, Kerzenlänge in Minuten, Filter, Stop in üblichen Kerzenspannen (ATR 14), Ausstieg.

Ohne Konto, ohne Order, ohne Netz. Gekauft wird zur Eröffnung der ersten 5-Minuten-Kerze nach dem Signal. Bid-Kerzen, Kauf zahlt den Spread beim
Einstieg, Verkauf beim Ausstieg. Am Stop ein halber Spread schlechter. Berührt eine Kerze Stop und Ziel, zählt der Stop. Je Fassung höchstens
ein Trade gleichzeitig.
"""
from __future__ import annotations

import dataclasses
import itertools

import numpy as np
import pandas as pd

try:
    from numba import njit
except ImportError:                                      # ohne numba langsamer, gleiche Rechnung (so laufen die Tests bei GitHub)

    def njit(*args, **kwargs):
        if len(args) == 1 and callable(args[0]) and not kwargs:
            return args[0]
        return lambda f: f

NY = "America/New_York"
MAERKTE = {"NSXUSD": "US100", "SPXUSD": "US500", "GRXEUR": "DE40", "JPXJPY": "J225", "XAUUSD": "GOLD", "USDJPY": "USDJPY"}
KLASSE = {"NSXUSD": "index", "SPXUSD": "index", "GRXEUR": "index", "JPXJPY": "index", "XAUUSD": "metall", "USDJPY": "fx"}
NACHT = {"index": (0.081, 0.02), "metall": (0.065, 0.02), "fx": (0.02, 0.02)}          # Gebühr im Jahr für Kauf und Verkauf
BOERSE = {"NSXUSD": (NY, 570), "SPXUSD": (NY, 570), "GRXEUR": ("Europe/Berlin", 540), "JPXJPY": ("Asia/Tokyo", 540),
          "XAUUSD": ("Europe/London", 480), "USDJPY": ("Asia/Tokyo", 540)}              # Beginn des Haupthandels, Ortszeit in Minuten
RUTSCHEN = 0.5                                           # Anteil des Spreads, den ein Stop zusätzlich kostet
HOECHSTENS_TAGE = 21                                     # länger hält keine Fassung
FRISCH_MIN = 60                                          # älter darf ein Signal beim Einstieg nicht sein

KERZEN = (30, 60, 120, 240, 1440)
FILTER = ("ohne", "trend")
STOPS = (1.5, 3.0)
AUSSTIEGE = {"ziel2": (2.0, 40, False), "zeit": (0.0, 10, False), "lauf": (0.0, 60, True)}    # Ziel in R, höchstens Kerzen, Stop zieht nach
EINSTIEGE = {"ausbruch": (10, 20, 40), "fehlausbruch": (10, 20, 40), "band": (1.5, 2.0, 2.5), "bandgegen": (1.5, 2.0, 2.5),
             "ruecksetzer": (5, 10, 20), "schub": (1.0, 1.5, 2.0), "kreuz": (10, 20, 50), "eng": (4, 7, 10)}
UHREN = (0, 3, 6, 9, 12, 15, 18, 21)                     # New Yorker Uhr
UHR_HALTEN = (4, 8, 24)                                  # Stunden
UHR_STOPS = (0.5, 1.0)                                   # in üblichen Tagesspannen
SPANNEN = (30, 60, 120)                                  # Minuten nach Börsenbeginn


@dataclasses.dataclass(frozen=True)
class Fassung:
    markt: str
    einstieg: str
    zahl: float
    kerze: int                                           # bei uhr die Haltezeit in Stunden mal 60, bei spanne 0
    filter: str
    stop: float
    ausstieg: str

    @property
    def id(self) -> str:
        return f"{self.markt}.{self.einstieg}{self.zahl:g}.k{self.kerze}.{self.filter}.s{self.stop:g}.{self.ausstieg}"

    @property
    def zelle(self) -> tuple:
        """Fassungen derselben Zelle sind dieselbe Idee mit anderen Zahlen."""
        return self.markt, self.einstieg, self.kerze


def aus_id(text: str) -> Fassung:
    """Der Text einer Fassung zurück in ihre Teile."""
    kopf, rest = text.split(".", 1)
    einstieg = next(e for e in sorted((*EINSTIEGE, "uhrmit", "uhrgegen", "spanne"), key=len, reverse=True) if rest.startswith(e))
    zahl, nach = rest[len(einstieg):].split(".k", 1)
    kerze, filt, nach = nach.split(".", 2)
    stop, ausstieg = nach[1:].rsplit(".", 1)
    return Fassung(kopf, einstieg, float(zahl), int(kerze), filt, float(stop), ausstieg)


def alle_fassungen(maerkte=tuple(MAERKTE)) -> list[Fassung]:
    """Der ganze Baukasten. Die Reihenfolge ist fest."""
    out = []
    for m in maerkte:
        for e, zahlen in EINSTIEGE.items():
            out += [Fassung(m, e, z, k, f, s, a) for z, k, f, s, a in itertools.product(zahlen, KERZEN, FILTER, STOPS, AUSSTIEGE)]
        for e in ("uhrmit", "uhrgegen"):
            out += [Fassung(m, e, u, h * 60, f, s, "zeit") for u, h, f, s in itertools.product(UHREN, UHR_HALTEN, FILTER, UHR_STOPS)]
        out += [Fassung(m, "spanne", x, 0, f, 1.0, a) for x, f, a in itertools.product(SPANNEN, FILTER, ("tag", "ziel2"))]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Markt

def wilder(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().to_numpy()


def spanne_je_kerze(H, L, C) -> np.ndarray:
    vc = np.r_[np.nan, C[:-1]]
    return np.fmax(H - L, np.fmax(np.abs(H - vc), np.abs(L - vc)))


class Markt:
    """5-Minuten-Kerzen (Bid, Index in echtem UTC) mit allem, was die Bausteine brauchen. `profil` ist der Spread je Viertelstunde der New
    Yorker Uhr, `kurs_heute` der Kurs, zu dem er gemessen wurde. In alten Jahren zählt er als Anteil am Kurs."""

    def __init__(self, sym: str, kerzen: pd.DataFrame, profil: np.ndarray, kurs_heute: float, saat: int | None = None):
        self.sym = sym
        d = kerzen[["open", "high", "low", "close"]].astype(float)
        t = pd.DatetimeIndex(d.index)
        self.t = t.values.astype("datetime64[m]").astype(np.int64)
        self.o, self.h, self.l, self.c = (d[x].to_numpy(copy=True) for x in ("open", "high", "low", "close"))
        if saat is not None:
            self._ohne_vorteil(saat)
        ny = t.tz_localize("UTC").tz_convert(NY).tz_localize(None)
        self.nymin = np.asarray(ny.hour * 60 + ny.minute, dtype=np.int64)
        self.sp = np.asarray(profil, float)[self.nymin // 15] / kurs_heute * self.o
        self.tag = (ny + pd.Timedelta(hours=7)).normalize().values.astype("datetime64[D]").astype(np.int64)    # Handelstag ab 17 Uhr New York
        self.n = len(self.t)
        zone, self.beginn = BOERSE[sym]
        ort = t.tz_localize("UTC").tz_convert(zone).tz_localize(None)
        self.ortmin = np.asarray(ort.hour * 60 + ort.minute, dtype=np.int64)
        self.orttag = ort.normalize().values.astype("datetime64[D]").astype(np.int64)
        self._tage()
        self._kerzen: dict[tuple, dict] = {}

    def _ohne_vorteil(self, saat: int) -> None:
        """Erfundener Markt ohne Vorteil: Jede Kerze bekommt ein zufälliges Vorzeichen, Schwankung und Uhrzeit bleiben."""
        rng = np.random.default_rng([saat, sum(map(ord, self.sym))])
        lo, lh, ll, lc = (np.log(x) for x in (self.o, self.h, self.l, self.c))
        luecke = np.r_[0.0, lo[1:] - lc[:-1]]
        s = rng.choice(np.array([-1.0, 1.0]), size=len(lo))
        rh, rl, rc = lh - lo, ll - lo, lc - lo
        nh, nl, nc = np.where(s > 0, rh, -rl), np.where(s > 0, rl, -rh), s * rc
        neu = lo[0] + np.cumsum(s * luecke + np.r_[0.0, nc[:-1]])
        self.o, self.h, self.l, self.c = np.exp(neu), np.exp(neu + nh), np.exp(neu + nl), np.exp(neu + nc)

    def _tage(self) -> None:
        """Übliche Tagesspanne und Tagestrend, wie sie am Ende des Vortags bekannt waren, je 5-Minuten-Kerze."""
        a = np.flatnonzero(np.r_[True, self.tag[1:] != self.tag[:-1]])
        b = np.r_[a[1:], self.n] - 1
        gut = (b - a + 1) >= 60                          # halbe Feiertage zählen nicht als Tag
        ga, gb = a[gut], b[gut]
        H, L = np.maximum.reduceat(self.h, a)[gut], np.minimum.reduceat(self.l, a)[gut]
        C = self.c[gb]
        atr = pd.Series(spanne_je_kerze(H, L, C)).rolling(14).mean().to_numpy()
        ema = pd.Series(C).ewm(span=50, adjust=False).mean().to_numpy()
        e5, warm = np.r_[np.full(5, np.nan), ema[:-5]], np.arange(len(C)) >= 100
        trend = np.where((C > ema) & (ema > e5) & warm, 1, np.where((C < ema) & (ema < e5) & warm, -1, 0))
        q = np.searchsorted(self.tag[ga], self.tag, side="left") - 1          # letzter fertiger Tag vor dem heutigen
        da = q >= 0
        self.tag_atr = np.where(da, atr[np.maximum(q, 0)], np.nan)
        self.trend = np.where(da, trend[np.maximum(q, 0)], 0).astype(np.int64)

    def kerzen(self, minuten: int, versatz: int = 0) -> dict:
        """Kerzen ab 18 Uhr New York plus `versatz` Minuten (der Tag ab 17 Uhr). i0 ist die erste 5-Minuten-Kerze nach dem Schluss."""
        if (minuten, versatz) in self._kerzen:
            return self._kerzen[minuten, versatz]
        if minuten == 1440:
            schl = self.tag
        else:
            ms = (self.nymin - 18 * 60 - versatz) % 1440
            schl = (self.t - ms) + ms // minuten * minuten
        a = np.flatnonzero(np.r_[True, schl[1:] != schl[:-1]])
        b = np.r_[a[1:], self.n] - 1
        H, L, C, O = np.maximum.reduceat(self.h, a), np.minimum.reduceat(self.l, a), self.c[b], self.o[a]
        i0 = np.minimum(b + 1, self.n - 1)
        voll = (b - a + 1 >= max(2, minuten // 10 if minuten < 1440 else 60)) & (b + 1 < self.n - 1) & \
            (self.t[i0] - self.t[b] - 5 <= (4 * 1440 if minuten == 1440 else FRISCH_MIN))       # ein Tagessignal vom Freitag gilt am Sonntag
        ende = np.zeros(self.n, bool)
        ende[b] = True
        nr = np.zeros(self.n, dtype=np.int64)
        nr[a[1:]] = 1
        k = {"a": a, "b": b, "O": O, "H": H, "L": L, "C": C, "i0": i0, "voll": voll, "ende": ende, "nr": np.cumsum(nr),
             "atr": wilder(spanne_je_kerze(H, L, C), 14)}
        self._kerzen[minuten, versatz] = k
        return k


# ---------------------------------------------------------------------------------------------------------------------
# Einstiege: je Kerze +1 (kaufen), -1 (verkaufen) oder 0, bekannt zu ihrem Schluss

def _erst(x: np.ndarray) -> np.ndarray:
    """Nur die erste Kerze, in der etwas gilt."""
    return x & ~np.r_[False, x[:-1]]


def richtung(k: dict, einstieg: str, zahl: float) -> np.ndarray:
    H, L, C, O = pd.Series(k["H"]), pd.Series(k["L"]), pd.Series(k["C"]), k["O"]
    c = k["C"]
    if einstieg in ("ausbruch", "fehlausbruch"):
        n = int(zahl)
        hoch, tief = H.rolling(n).max().shift(1).to_numpy(), L.rolling(n).min().shift(1).to_numpy()
        if einstieg == "ausbruch":
            auf, ab = _erst(c > hoch), _erst(c < tief)
        else:                                            # kurz darüber, aber darunter geschlossen
            auf, ab = (k["L"] < tief) & (c > tief), (k["H"] > hoch) & (c < hoch)
    elif einstieg in ("band", "bandgegen"):
        mitte, streu = C.rolling(20).mean().to_numpy(), C.rolling(20).std(ddof=0).to_numpy()
        auf, ab = _erst(c > mitte + zahl * streu), _erst(c < mitte - zahl * streu)
        if einstieg == "bandgegen":
            auf, ab = ab, auf
    elif einstieg == "ruecksetzer":
        dc = np.diff(c, prepend=np.nan)
        g, v = wilder(np.where(dc > 0, dc, 0.0), 2), wilder(np.where(dc < 0, -dc, 0.0), 2)
        with np.errstate(divide="ignore", invalid="ignore"):
            rsi = np.where(v == 0, 100.0, 100 - 100 / (1 + g / v))
        auf, ab = _erst(rsi < zahl), _erst(rsi > 100 - zahl)
    elif einstieg == "schub":
        vor = np.r_[np.nan, k["atr"][:-1]]
        auf, ab = (c - O) > zahl * vor, (O - c) > zahl * vor
    elif einstieg == "kreuz":
        schnell, langsam = C.ewm(span=zahl, adjust=False).mean().to_numpy(), C.ewm(span=3 * zahl, adjust=False).mean().to_numpy()
        auf, ab = _erst(schnell > langsam), _erst(schnell < langsam)
    elif einstieg == "eng":                              # die engste Kerze seit langem, dann der Schluss darüber oder darunter
        sp = H - L
        eng = (sp <= sp.rolling(int(zahl)).min()).to_numpy()
        vor = np.r_[False, eng[:-1]]
        auf, ab = vor & (c > np.r_[np.nan, k["H"][:-1]]), vor & (c < np.r_[np.nan, k["L"][:-1]])
    else:
        raise ValueError(f"unbekannter Einstieg {einstieg}")
    d = np.where(auf & ~ab, 1, np.where(ab & ~auf, -1, 0))
    d[:60] = 0                                           # Anlauf der Mittelwerte
    return d


def _signale(m: Markt, f: Fassung, versatz: int = 0) -> tuple:
    """i0, Richtung, Stop-Abstand, Ziel-Abstand, letzte Minute, Nachziehen. Nach Zeit geordnet."""
    if f.einstieg in ("uhrmit", "uhrgegen"):
        uhr = int(f.zahl) * 60
        j = np.flatnonzero((m.nymin >= uhr) & (m.nymin < uhr + 30))
        j = j[np.r_[True, np.diff(m.t[j]) > 600]] if len(j) else j
        alt = np.searchsorted(m.t, m.t[j] - 1440, side="right") - 1
        ok = (alt >= 0) & (j < m.n - 1) & np.isfinite(m.tag_atr[j]) & (j > 0)
        j, alt = j[ok], alt[ok]
        d = np.sign(m.c[j - 1] - m.c[alt]).astype(np.int64) * (1 if f.einstieg == "uhrmit" else -1)
        sd = f.stop * m.tag_atr[j]
        bis, zd, zug = m.t[j] + f.kerze, np.zeros(len(j)), False
    elif f.einstieg == "spanne":
        seit = m.ortmin - m.beginn
        x = int(f.zahl)
        in_spanne, danach = (seit >= 0) & (seit < x), (seit >= x) & (seit < 360)
        sig = []
        a = np.flatnonzero(np.r_[True, m.orttag[1:] != m.orttag[:-1]])
        b = np.r_[a[1:], m.n]
        for p, q in zip(a, b):
            s = p + np.flatnonzero(in_spanne[p:q])
            w = p + np.flatnonzero(danach[p:q])
            if len(s) < x // 10 or not len(w):
                continue
            hoch, tief = m.h[s].max(), m.l[s].min()
            raus = np.flatnonzero((m.c[w] > hoch) | (m.c[w] < tief))
            if len(raus) and w[raus[0]] + 1 < m.n - 1:
                i = w[raus[0]]
                sig.append((i + 1, 1 if m.c[i] > hoch else -1, hoch - tief, m.t[p] - m.ortmin[p] + m.beginn + 480))
        if not sig:
            return (np.zeros(0, np.int64),) * 2 + (np.zeros(0),) * 2 + (np.zeros(0, np.int64), False)
        j, d, sd, bis = (np.array(z) for z in zip(*sig))
        ok = np.isfinite(m.tag_atr[j])
        j, d, sd, bis = j[ok], d[ok].astype(np.int64), sd[ok], bis[ok]
        sd = np.clip(sd, 0.25 * m.tag_atr[j], m.tag_atr[j])
        zd, zug = (2.0 * sd if f.ausstieg == "ziel2" else np.zeros(len(j))), False
    else:
        k = m.kerzen(f.kerze, versatz)
        d = richtung(k, f.einstieg, f.zahl)
        q = np.flatnonzero((d != 0) & k["voll"] & np.isfinite(k["atr"]) & (k["atr"] > 0))
        ziel, hoechstens, zug = AUSSTIEGE[f.ausstieg]
        j, d, sd = k["i0"][q], d[q].astype(np.int64), f.stop * k["atr"][q]
        zd = ziel * sd
        ende = np.minimum(q + hoechstens, len(k["b"]) - 1)
        bis = m.t[k["b"][ende]] + 5
    ok = d != 0
    if f.filter == "trend":
        ok &= m.trend[j] == d
    j, d, sd, zd, bis = j[ok], d[ok], sd[ok], zd[ok], bis[ok]
    return j.astype(np.int64), d, sd.astype(float), zd.astype(float), np.minimum(bis, m.t[j] + HOECHSTENS_TAGE * 1440).astype(np.int64), zug


@njit(cache=True)
def _laufe(t, o, h, l, c, sp, ende, tag, i0, d, sd, zd, bis, zug, rutsch, fee_kauf, fee_verkauf):
    """Alle Signale einer Fassung der Reihe nach, höchstens ein Trade gleichzeitig. Ergebnis je Trade: Signal, Ausstiegskerze, R, Kosten in R."""
    n, m = len(t), len(i0)
    q_aus, x_aus = np.empty(m, np.int64), np.empty(m, np.int64)
    r_aus, k_aus = np.empty(m), np.empty(m)
    z, frei = 0, -1
    for q in range(m):
        i = i0[q]
        if i <= frei or i >= n - 1:
            continue
        r = d[q]
        ref = o[i]
        ein = ref + sp[i] if r > 0 else ref              # Kauf zum Brief, Verkauf zum Geld
        stop = ref - r * sd[q]                           # Kauf: Marke im Geldkurs, Verkauf: Marke im Briefkurs
        ziel = ref + r * zd[q] if zd[q] > 0 else (1e300 if r > 0 else -1e300)
        best, aus, j = ref, np.nan, i
        while True:
            if j >= n - 1:
                aus = c[n - 1] if r > 0 else c[n - 1] + sp[n - 1]
                j = n - 1
                break
            s = sp[j]
            if j > i:
                if t[j] >= bis[q]:
                    aus = o[j] if r > 0 else o[j] + s
                    break
                if r > 0 and o[j] <= stop:
                    aus = o[j] - rutsch * s
                    break
                if r < 0 and o[j] + s >= stop:
                    aus = o[j] + s + rutsch * s
                    break
            if r > 0:
                if l[j] <= stop:
                    aus = stop - rutsch * s
                    break
                if h[j] >= ziel:
                    aus = ziel
                    break
            else:
                if h[j] + s >= stop:
                    aus = stop + rutsch * s
                    break
                if l[j] + s <= ziel:
                    aus = ziel
                    break
            if zug and ende[j]:
                if r > 0 and c[j] > best:
                    best = c[j]
                    stop = max(stop, best - sd[q])
                if r < 0 and c[j] < best:
                    best = c[j]
                    stop = min(stop, best + sd[q])
            j += 1
        gebuehr = ein * (fee_kauf if r > 0 else fee_verkauf) * (tag[j] - tag[i]) / 365.0
        q_aus[z], x_aus[z] = q, j
        r_aus[z] = (r * (aus - ein) - gebuehr) / sd[q]
        k_aus[z] = (sp[i] + gebuehr) / sd[q]
        z += 1
        frei = j
    return q_aus[:z], x_aus[:z], r_aus[:z], k_aus[:z]


def ablauf(m: Markt, j, d, sd, zd, bis, zug: bool, ende: np.ndarray) -> dict:
    """Spielt Signale ab: Minute von Ein- und Ausstieg (UTC), Richtung, R nach Kosten, Kosten in R, Nummer des Signals."""
    kauf, verkauf = NACHT[KLASSE[m.sym]]
    q, x, r, k = _laufe(m.t, m.o, m.h, m.l, m.c, m.sp, ende, m.tag, j, d, sd, zd, bis, zug, RUTSCHEN, kauf, verkauf)
    return {"ein": m.t[j[q]], "aus": m.t[x] + 5, "d": d[q].astype(np.int8), "r": r, "kosten": k, "stop": sd[q], "signal": q}


def trades(m: Markt, f: Fassung, nur=None, versatz: int = 0, spaet: int = 0) -> dict:
    """Alle Trades einer Fassung. `nur` siebt Signale (bekommt Stelle und Richtung), `versatz` verschiebt den Beginn der Kerzen in Minuten,
    `spaet` lässt den Einstieg so viele 5-Minuten-Kerzen später kommen. Schon die Einstiegskerze kann den Stop treffen (streng gelesen)."""
    j, d, sd, zd, bis, zug = _signale(m, f, versatz)
    if nur is not None and len(j):
        ok = nur(j, d)
        j, d, sd, zd, bis = j[ok], d[ok], sd[ok], zd[ok], bis[ok]
    if spaet:
        j = np.minimum(j + spaet, m.n - 1)
    return ablauf(m, j, d, sd, zd, bis, zug, m.kerzen(f.kerze, versatz)["ende"] if zug else np.zeros(m.n, bool))
