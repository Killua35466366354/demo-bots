"""Der Auswähler. Er sieht nur, was am Tag der Entscheidung bekannt war, und wählt zwölf Fassungen für das Jahr danach.

`Tafel` fasst alle Trades je Fassung, Jahr und Woche zusammen, `merkmale` rechnet daraus, was am 1. Januar über jede
Fassung bekannt ist, `ARTEN` sind acht einfache Arten auszusuchen, `gelernt` ist die neunte: Ein Modell lernt aus
früheren Entscheidungen, welche Merkmale im Jahr danach Gewinn brachten. Geprüft nach
strategie-ki/aussuchen/VORHER.md im Projektordner, das Urteil steht in docs/bots/strategie-werkstatt.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from werkstatt import baukasten as bk

OHNE_JAHRE = (2020, 2021)                       # Kiron, 25.12.2026: Corona herausschneiden
ERSTES_JAHR = 2015
LERNJAHRE = 3
MIND_TRADES, MIND_LETZTES, MIND_JAHRE, HOECHSTE_KOSTENZAHL = 40, 8, 2, 1.0
ZAHL, JE_ZELLE, JE_MARKT, JE_EINSTIEG = 12, 1, 3, 3
WOCHEN = 58                                     # Wochen je Jahr samt Überhang der letzten Trades
TAG = 1440
EINSTIEGSARTEN = (*bk.EINSTIEGE, "uhrmit", "uhrgegen", "spanne")


def tag0(jahr: int) -> int:
    return int((np.datetime64(f"{jahr}-01-01") - np.datetime64("1970-01-01")).astype(int))


def montag(jahr: int) -> int:
    """Tag (seit 1970) des Montags der Woche, in der der 1. Januar liegt."""
    t = tag0(jahr)
    return t - (t + 3) % 7


def volle_wochen(jahr: int) -> int:
    """So viele Wochen des Jahres waren an seinem Ende vorbei. Spätere Ausstiege kennt der Auswähler noch nicht."""
    return (tag0(jahr + 1) - montag(jahr)) // 7


def lernjahre(jahr: int, zahl: int = LERNJAHRE) -> list[int]:
    """Die letzten drei Jahre davor, 2020 und 2021 werden übersprungen."""
    return [j for j in range(ERSTES_JAHR, jahr) if j not in OHNE_JAHRE][-zahl:]


class Tafel:
    """Trades je Fassung, Einstiegsjahr und Woche des Ausstiegs. `z` heißt: im selben Jahr auch geschlossen."""

    def __init__(self, trades: dict, fassungen: list, jahre=range(ERSTES_JAHR, 2027)):
        self.fassungen, self.jahre = list(fassungen), list(jahre)
        nf, nj = len(self.fassungen), len(self.jahre)
        nr, r = trades["nr"].astype(np.int64), trades["r"].astype(np.float64)
        ein_tag, aus_tag = trades["ein"].astype(np.int64) // TAG, trades["aus"].astype(np.int64) // TAG
        grenzen = np.array([tag0(j) for j in self.jahre] + [tag0(self.jahre[-1] + 1)])
        j = np.searchsorted(grenzen, ein_tag, side="right") - 1
        ok = (j >= 0) & (j < nj)
        nr, r, j, ein, aus = nr[ok], r[ok], j[ok], trades["ein"][ok].astype(np.int64), trades["aus"][ok].astype(np.int64)
        aus_tag = aus_tag[ok]
        kosten, kauf = trades["kosten"][ok].astype(np.float64), (trades["d"][ok] > 0).astype(np.float64)
        zu = aus_tag < grenzen[j + 1]
        zelle = nr * nj + j

        def summe(w, maske=None):
            z, w = (zelle, w) if maske is None else (zelle[maske], w[maske])
            return np.bincount(z, w, nf * nj).reshape(nf, nj)

        eins = np.ones(len(r))
        self.n, self.nz = summe(eins), summe(eins, zu)
        self.s, self.sz = summe(r), summe(r, zu)
        self.q, self.qz = summe(r * r), summe(r * r, zu)
        self.plus, self.plusz = summe(np.maximum(r, 0)), summe(np.maximum(r, 0), zu)
        self.kosten = summe(kosten)
        self.kauf = summe(kauf)
        self.dauer = summe((aus - ein) / 60.0)
        montage = np.array([montag(x) for x in self.jahre])
        w = np.minimum((aus_tag - montage[j]) // 7, WOCHEN - 1)
        self.wochen = np.bincount(zelle * WOCHEN + w, r, nf * nj * WOCHEN).reshape(nf, nj, WOCHEN).astype(np.float32)
        self.zelle = _nummern([f.zelle for f in self.fassungen])
        self.markt = _nummern([f.markt for f in self.fassungen])
        self.einstieg = _nummern([f.einstieg for f in self.fassungen])
        self.regel = _nummern([f.id.split(".", 1)[1] for f in self.fassungen])

    def j(self, jahr: int) -> int:
        return self.jahre.index(jahr)


def _nummern(werte: list) -> np.ndarray:
    d: dict = {}
    return np.array([d.setdefault(w, len(d)) for w in werte])


def t_wert(n, s, q) -> np.ndarray:
    """Mittel je Trade geteilt durch seinen Fehler, 0 bei weniger als zwei Trades."""
    n = np.asarray(n, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        m = s / n
        v = (q / n - m * m) * n / (n - 1)
        t = m / np.sqrt(v / n)
    return np.where((n >= 2) & np.isfinite(t), t, 0.0)


def _mittel_ohne(gruppe: np.ndarray, x: np.ndarray, gut: np.ndarray, selbst: bool) -> np.ndarray:
    """Mittel von x je Gruppe über alle mit gut, selbst=False lässt die Fassung selbst weg. Ohne Nachbarn 0."""
    n = np.bincount(gruppe, gut.astype(float), gruppe.max() + 1)[gruppe]
    s = np.bincount(gruppe, np.where(gut, x, 0.0), gruppe.max() + 1)[gruppe]
    if not selbst:
        n, s = n - gut, s - np.where(gut, x, 0.0)
    return np.where(n > 0, s / np.maximum(n, 1), 0.0)


def merkmale(tafel: Tafel, jahr: int, lern: list[int] | None = None) -> pd.DataFrame:
    """Was am 1. Januar `jahr` über jede Fassung bekannt ist. Trades, die dann noch offen sind, fehlen."""
    lern = lern or lernjahre(jahr)
    letztes = lern[-1]

    def hole(alle, zu):
        spalten = [(zu if j + 1 >= jahr else alle)[:, tafel.j(j)] for j in lern]
        return np.stack(spalten, 1)

    n, s, q, plus = hole(tafel.n, tafel.nz), hole(tafel.s, tafel.sz), hole(tafel.q, tafel.qz), hole(tafel.plus, tafel.plusz)
    N, S, Q, P = n.sum(1), s.sum(1), q.sum(1), plus.sum(1)
    alle_n = np.maximum(sum(tafel.n[:, tafel.j(j)] for j in lern), 1)
    kosten = sum(tafel.kosten[:, tafel.j(j)] for j in lern) / alle_n
    m = S / np.maximum(N, 1)
    streuung = np.sqrt(np.maximum(Q / np.maximum(N, 1) - m * m, 1e-9))
    je_jahr = N / len(lern)
    kostenzahl = kosten / streuung * np.sqrt(je_jahr)
    waehlbar = ((N >= MIND_TRADES) & (n[:, -1] >= MIND_LETZTES) & ((n > 0).sum(1) >= MIND_JAHRE)
                & (kostenzahl <= HOECHSTE_KOSTENZAHL))
    t = t_wert(N, S, Q)
    je_t = t_wert(n, s, q)
    genug = N >= 10
    woche = np.concatenate([tafel.wochen[:, tafel.j(j), :volle_wochen(j)] for j in lern], 1)
    f = tafel.fassungen
    return pd.DataFrame({
        "waehlbar": waehlbar, "n": N, "mittel": m, "summe": S, "gewinnfaktor": P / np.maximum(P - S, 1e-9),
        "t": t, "t_schlechtestes": je_t.min(1), "t_letztes": je_t[:, -1],
        "t_zelle": _mittel_ohne(tafel.zelle, t, genug, True), "t_andere": _mittel_ohne(tafel.regel, t, genug, False),
        "kostenzahl": kostenzahl, "je_jahr": je_jahr,
        "dauer": sum(tafel.dauer[:, tafel.j(j)] for j in lern) / alle_n,
        "kaeufe": sum(tafel.kauf[:, tafel.j(j)] for j in lern) / alle_n,
        "woche": np.maximum(woche.std(1), 1e-6),
        "minuten": [x.kerze for x in f], "stop": [x.stop for x in f], "filter": [x.filter for x in f],
        "ausstieg": [x.ausstieg for x in f], "einstieg": [x.einstieg for x in f], "letztes": letztes})


def note(m: pd.DataFrame, art: str) -> np.ndarray:
    """Je höher, desto lieber. Nicht wählbare Fassungen bekommen -inf."""
    if art == "nachbarn":
        x = m["t_zelle"] - 1e-4 * (m["t"] - m["t_zelle"]).abs()
    elif art == "billig":
        x = (-m["kostenzahl"]).where(m["t"] > 0, -np.inf)
    else:
        x = m[{"gewinnfaktor": "gewinnfaktor", "summe": "summe", "sicherheit": "t", "jedes_jahr": "t_schlechtestes",
               "ueberall": "t_andere", "frisch": "t_letztes"}[art]]
    return np.where(m["waehlbar"], x, -np.inf).astype(float)


ARTEN = ("gewinnfaktor", "summe", "sicherheit", "jedes_jahr", "nachbarn", "ueberall", "frisch", "billig")


def waehle(tafel: Tafel, reihenfolge: np.ndarray, zahl: int = ZAHL) -> list[int]:
    """Nimmt der Reihe nach von oben, höchstens eine je Zelle, drei je Markt und drei je Einstieg."""
    zellen, markt, einstieg, raus = set(), {}, {}, []
    for i in reihenfolge:
        z, m, e = tafel.zelle[i], tafel.markt[i], tafel.einstieg[i]
        if z in zellen or markt.get(m, 0) >= JE_MARKT or einstieg.get(e, 0) >= JE_EINSTIEG:
            continue
        zellen.add(z)
        markt[m], einstieg[e] = markt.get(m, 0) + 1, einstieg.get(e, 0) + 1
        raus.append(int(i))
        if len(raus) == zahl:
            break
    return raus


def nach_note(tafel: Tafel, noten: np.ndarray, zahl: int = ZAHL) -> list[int]:
    reihe = np.argsort(-noten, kind="stable")
    return waehle(tafel, reihe[np.isfinite(noten[reihe])], zahl)


def konto(tafel: Tafel, m: pd.DataFrame, wahl: list[int], jahr: int, lern: list[int] | None = None) -> dict:
    """Wochen des Jahres in Einheiten einer üblichen Woche des Kontos aus den Lernjahren, dazu die Lernjahre selbst."""
    lern = lern or lernjahre(jahr)
    g = 1.0 / m["woche"].to_numpy()[wahl] / len(wahl)
    frueher = np.concatenate([(tafel.wochen[wahl, tafel.j(j), :volle_wochen(j)] * g[:, None]).sum(0) for j in lern])
    ueblich = max(float(frueher.std()), 1e-9)
    return {"wochen": (tafel.wochen[wahl, tafel.j(jahr)] * g[:, None]).sum(0) / ueblich, "frueher": frueher / ueblich,
            "einsatz": g / ueblich, "r": float(tafel.s[wahl, tafel.j(jahr)].sum()), "n": int(tafel.n[wahl, tafel.j(jahr)].sum())}


# ---- das Tor mit mehreren Belegen ----------------------------------------------------------------------------------

def tor(tafel: Tafel, jahr: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Zehnte Art (VORHER2.md): alle brauchbaren Jahre davor, beide Hälften, letztes Jahr, andere Märkte, Nachbarn, Kosten."""
    lern = lernjahre(jahr, 99)
    m = merkmale(tafel, jahr, lern)
    n = np.stack([(tafel.nz if j + 1 >= jahr else tafel.n)[:, tafel.j(j)] for j in lern], 1)
    s = np.stack([(tafel.sz if j + 1 >= jahr else tafel.s)[:, tafel.j(j)] for j in lern], 1)
    alt = len(lern) // 2
    plus = m["mittel"].to_numpy() > 0
    genug = m["n"].to_numpy() >= 30
    ja = (plus & genug).astype(float)
    andere = np.bincount(tafel.regel, ja)[tafel.regel] - ja
    nachbarn = np.bincount(tafel.zelle, plus.astype(float))[tafel.zelle] / np.bincount(tafel.zelle)[tafel.zelle]
    m["andere_plus"], m["nachbarn_plus"] = andere, nachbarn
    m["haelften"] = (s[:, :alt].sum(1) > 0) & (s[:, alt:].sum(1) > 0) & (s[:, -1] > 0)
    m["tor"] = ((m["n"] >= 100) & (m["kostenzahl"] <= HOECHSTE_KOSTENZAHL) & (n[:, -1] >= MIND_LETZTES) & m["haelften"]
                & (andere >= 3) & (nachbarn >= 2 / 3))
    return m, np.where(m["tor"], m["t_andere"], -np.inf).astype(float)


# ---- das gelernte Modell --------------------------------------------------------------------------------------------

ZAHLEN = ["t", "t_schlechtestes", "t_letztes", "t_zelle", "t_andere", "kostenzahl", "je_jahr", "dauer", "kaeufe", "minuten", "stop"]


def tabelle(m: pd.DataFrame) -> pd.DataFrame:
    x = m[ZAHLEN].astype(float).copy()
    for s in ("je_jahr", "dauer", "minuten"):
        x[s] = np.log1p(x[s])
    x["trend"] = (m["filter"] == "trend").astype(float)
    for a in ("lauf", "zeit", "ziel2", "tag"):
        x["ausstieg_" + a] = (m["ausstieg"] == a).astype(float)
    for e in EINSTIEGSARTEN:
        x["einstieg_" + e] = (m["einstieg"] == e).astype(float)
    return x


def lernbeispiele(tafel: Tafel, jahr: int, erstes_ziel: int = 2017) -> tuple[pd.DataFrame, np.ndarray]:
    """Alle früheren Entscheidungen, deren Jahr am 1. Januar `jahr` schon vorbei war. Ziel ist t im Jahr danach."""
    xs, ys = [], []
    for z in range(erstes_ziel, jahr):
        if z in OHNE_JAHRE:
            continue
        m = merkmale(tafel, z)
        k = tafel.j(z)
        n, s, q = tafel.nz[:, k], tafel.sz[:, k], tafel.qz[:, k]
        gut = m["waehlbar"].to_numpy() & (n >= MIND_LETZTES)
        xs.append(tabelle(m)[gut])
        ys.append(t_wert(n, s, q)[gut])
    return pd.concat(xs, ignore_index=True), np.concatenate(ys)


def rang(x: np.ndarray) -> np.ndarray:
    return pd.Series(x).rank(pct=True).to_numpy()


def gelernt(tafel: Tafel, jahr: int, m: pd.DataFrame | None = None) -> tuple[np.ndarray, dict]:
    """Note je Fassung aus dem Mittel der Ränge von linearer Schätzung und Bäumen, dazu was die lineare gelernt hat."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge
    m = merkmale(tafel, jahr) if m is None else m
    x, y = lernbeispiele(tafel, jahr)
    mitte, breite = x.mean(), x.std().replace(0, 1.0)
    w = m["waehlbar"].to_numpy()
    neu = tabelle(m)[w]
    linear = Ridge(alpha=100.0).fit((x - mitte) / breite, y)
    baum = HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=200,
                                         l2_regularization=10.0, random_state=1, early_stopping=False).fit(x.to_numpy(), y)
    noten = np.full(len(m), -np.inf)
    noten[w] = (rang(linear.predict((neu - mitte) / breite)) + rang(baum.predict(neu.to_numpy()))) / 2
    return noten, {"beispiele": len(y), "gewichte": dict(zip(x.columns, np.round(linear.coef_, 4)))}
