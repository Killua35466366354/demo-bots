"""Wie viel beweist ein Test? Gemeinsame Rechenhilfen für neue Regeldateien und Karten (VK-05, VK-07, VK-15).

Nur Auskunft. Diese Datei ändert keine Hürde, keinen Bot und kein altes Urteil. Die rund zehn Holm-Funktionen in
suche/ gehören zu versiegelten Rechnungen und bleiben, neue Rechnungen nehmen holm() von hier.

- holm: strengere Grenze, wenn mehrere Fassungen geprüft werden. Kennt eine feste Anzahl und p-Werte aus früheren Runden.
- romano_wolf: dasselbe, nutzt aber, dass ähnliche Fassungen gemeinsam Glück haben. Braucht je Zufallslauf eine Zeile
  mit den Werten aller Fassungen aus derselben Ziehung.
- deflated_sharpe: wie sicher das beste Ergebnis noch ist, wenn man die Zahl aller Versuche abzieht
  (Bailey und López de Prado, 2014).
- noetige_trades, trennschaerfe: wie viele Trades ein Test braucht, um einen kleinen Vorteil zu sehen.
- chance: wie oft ein Bot mit einem angenommenen Vorteil die Hürde für echtes Geld schafft. Mit vorteil=0 dieselbe Zahl
  wie die Glücks-Rechnung (suche/vergleich.py glueck, VORAB_gluecksrechnung.yaml).
- chance_beim_nachsehen: dasselbe, wenn die Hürde mehrmals geprüft wird. Jeder Blick ist eine neue Chance für das Glück.
  Beide ziehen mit tage ganze Handelstage statt einzelner Trades. Trades vom selben Tag gewinnen und verlieren oft
  gemeinsam, einzeln gezogen sieht Glück darum seltener aus, als es ist (VK-28).
- p_geeicht: wie oft eine Fassung ohne Vorteil so viel verdient wie gezählt, gemessen an ihren eigenen alten Trades.
- wochen_summen, p_gleicher_wochentag: Zufallsvergleich, bei dem jeder Trade seinen Wochentag behält. Der übliche Vergleich
  schiebt alle Trades um 1, 2, 3 Handelstage weiter und mischt damit die Wochentage. Eine Regel, die nur gern montags kauft,
  sieht dort nach Können aus (Komitee vom 24.12.2026: Das Vorhersage-Modell schlug so 97 % der Läufe, mit gleichem
  Wochentag 69 %).
- marke: ordnet einen alten Test ein, "klar schlecht" oder "zu wenig Daten".
- kosten_zahl: wie stark die Kosten eine Fassung schon vor dem Test belasten (VK-37). Braucht kein Ergebnis.
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

NORMAL = NormalDist()
KOSTEN_GRENZE = 1.0           # kosten_zahl, ab der sich ein Test nicht lohnt
KLEINER_VORTEIL = 0.15        # R je Trade, die Größe aus der Prüfung vom 10.12.2026
STREUUNG = 1.5                # R je Trade, übliche Streuung einer Regel mit Stop bei 1 R
VORTEIL_JE_STREUUNG = 0.1     # derselbe kleine Vorteil als Anteil der Streuung, für Bots mit weitem oder engem Stop


# ---------------------------------------------------------------- mehrere Fassungen

def holm(ps: dict[str, float], alpha: float = 0.05, anzahl: int | None = None,
         alte: dict[str, float] | None = None) -> dict[str, dict]:
    """Holm der Reihe nach. ps sind die neuen p-Werte. alte sind p-Werte früherer Fassungen, sie zählen mit und
    bekommen selbst kein Urteil. anzahl ist die feste Gesamtzahl aller Fassungen (mit den alten), auch wenn eine nicht
    gerechnet wurde. Ergebnis je neuer Fassung: grenze, p_holm (auf die Anzahl hochgerechnet) und bestanden."""
    alte = alte or {}
    if set(ps) & set(alte):
        raise ValueError("Eine Fassung steht in den neuen und den alten p-Werten.")
    alle = {**{("neu", k): p for k, p in ps.items()}, **{("alt", k): p for k, p in alte.items()}}
    if any(p is None or not 0 <= p <= 1 for p in alle.values()):
        raise ValueError("Ein p-Wert liegt nicht zwischen 0 und 1.")
    m = len(alle) if anzahl is None else int(anzahl)
    if m < len(alle):
        raise ValueError("anzahl ist kleiner als die Zahl der p-Werte.")
    aus, weiter, hoechst = {}, True, 0.0
    for i, (k, p) in enumerate(sorted(alle.items(), key=lambda kv: (kv[1], kv[0]))):
        grenze = alpha / (m - i)
        weiter = weiter and p <= grenze
        hoechst = max(hoechst, min(1.0, p * (m - i)))
        if k[0] == "neu":
            aus[k[1]] = {"p": p, "grenze": grenze, "p_holm": hoechst, "bestanden": bool(weiter)}
    return aus


def romano_wolf(echt: dict[str, float], zufall: np.ndarray, namen: list[str]) -> dict[str, float]:
    """Angepasste p-Werte nach Romano und Wolf (einseitig, größer ist besser). zufall hat eine Zeile je Zufallslauf und
    eine Spalte je Fassung in der Reihenfolge namen. Jede Zeile muss aus einer gemeinsamen Ziehung stammen, sonst ist das
    Ergebnis falsch. Jede Fassung wird an Mittel und Streuung ihrer eigenen Zufallswerte gemessen."""
    z = np.asarray(zufall, dtype=float)
    if z.ndim != 2 or z.shape[1] != len(namen) or set(namen) != set(echt) or len(z) < 2:
        raise ValueError("zufall braucht eine Zeile je Lauf und eine Spalte je Fassung.")
    mitte, breite = z.mean(axis=0), z.std(axis=0, ddof=1)
    if (breite <= 0).any() or not np.isfinite(z).all():
        raise ValueError("Eine Fassung hat keine brauchbaren Zufallswerte.")
    t = (np.array([echt[n] for n in namen]) - mitte) / breite
    tz = (z - mitte) / breite
    reihe = np.argsort(-t, kind="stable")
    aus, hoechst = {}, 0.0
    for i, k in enumerate(reihe):
        groesste = tz[:, reihe[i:]].max(axis=1)
        hoechst = max(hoechst, float((1 + (groesste >= t[k]).sum()) / (len(z) + 1)))
        aus[namen[k]] = hoechst
    return aus


def deflated_sharpe(r, versuche: int, streuung_der_versuche: float) -> dict:
    """Wahrscheinlichkeit, dass der wahre Vorteil je Trade über dem liegt, was das beste von so vielen Versuchen ohne
    Vorteil zeigt. streuung_der_versuche ist die Standardabweichung der Sharpe-Zahlen je Trade über alle Versuche."""
    x = np.asarray(r, dtype=float)
    if len(x) < 3 or versuche < 1 or streuung_der_versuche < 0 or x.std(ddof=1) == 0:
        raise ValueError("Zu wenige Werte oder falsche Angaben zu den Versuchen.")
    sr = float(x.mean() / x.std(ddof=1))
    d = x - x.mean()
    s = math.sqrt(float((d ** 2).mean()))
    return _dsr(sr, len(x), float((d ** 3).mean()) / s ** 3, float((d ** 4).mean()) / s ** 4, versuche,
                streuung_der_versuche)


def _dsr(sr: float, n: int, schiefe: float, woelbung: float, versuche: int, streuung: float) -> dict:
    gamma = 0.5772156649015329
    bestes = 0.0 if versuche == 1 else streuung * (
        (1 - gamma) * NORMAL.inv_cdf(1 - 1 / versuche) + gamma * NORMAL.inv_cdf(1 - 1 / (versuche * math.e)))
    nenner = math.sqrt(1 - schiefe * sr + (woelbung - 1) / 4 * sr ** 2)
    return {"sharpe_je_trade": sr, "bestes_ohne_vorteil": bestes,
            "sicherheit": NORMAL.cdf((sr - bestes) * math.sqrt(n - 1) / nenner)}


# ---------------------------------------------------------------- wie viele Trades

def noetige_trades(vorteil: float = KLEINER_VORTEIL, streuung: float = STREUUNG, alpha: float = 0.05,
                   sicht: float = 0.8, fassungen: int = 1) -> int:
    """Trades, bis ein echter Vorteil in sicht (80 von 100) der Fälle auffällt. Mit mehreren Fassungen gilt die
    strengste Holm-Grenze alpha / fassungen."""
    if vorteil <= 0 or streuung <= 0:
        raise ValueError("vorteil und streuung müssen über 0 liegen.")
    return math.ceil(((NORMAL.inv_cdf(1 - alpha / fassungen) + NORMAL.inv_cdf(sicht)) * streuung / vorteil) ** 2)


def trennschaerfe(trades: int, vorteil: float = KLEINER_VORTEIL, streuung: float = STREUUNG, alpha: float = 0.05,
                  fassungen: int = 1) -> float:
    """Anteil der Fälle, in denen ein Test mit so vielen Trades einen echten Vorteil dieser Größe erkennt."""
    return NORMAL.cdf(vorteil * math.sqrt(trades) / streuung - NORMAL.inv_cdf(1 - alpha / fassungen))


def kosten_zahl(kosten_r: float, trades_je_jahr: float, ziel_r: float | None = None, streuung: float | None = None) -> float:
    """Kosten eines Jahres, gemessen an der üblichen Schwankung eines Jahres: Kosten je Trade in R durch die Streuung je
    Trade, mal Wurzel aus der Zahl der Trades im Jahr. So groß müsste die Sharpe-Zahl vor Kosten sein, nur um bei null zu
    landen. Über KOSTEN_GRENZE hatten von 13.781 Fassungen der Gold-Matrix nur 39 einen Gewinnfaktor ab 1,2, unter 0,25
    waren es 30 von 100 (VK-37, 22.12.2026).

    kosten_r ist Spread und Gebühr geteilt durch den Stop-Abstand. Die Streuung ist bei festem Ziel ohne Vorteil die Wurzel
    aus ziel_r, sonst gilt der übergebene Wert oder STREUUNG. Mit engem Ausstieg oder weitem Stop ist die Streuung viel
    kleiner (Gold 4 Std. 0,47), dann gehört der eigene Wert hinein, sonst kommt die Zahl zu klein heraus. Als Sieb in der
    Regeldatei festlegen und anwenden, bevor Gewinne gerechnet sind. Weggelassene Fassungen zählen auch bei Holm nicht mit."""
    if streuung is None:
        streuung = STREUUNG if ziel_r is None else math.sqrt(ziel_r) if ziel_r > 0 else 0.0
    if kosten_r < 0 or trades_je_jahr < 0 or streuung <= 0:
        raise ValueError("Kosten und Trades dürfen nicht unter 0 liegen, Ziel und Streuung müssen darüber liegen.")
    return kosten_r / streuung * math.sqrt(trades_je_jahr)


def streng_gelesen(r, hoch, tief, stop_kurs, richtung) -> np.ndarray:
    """R je Trade, wenn die Einstiegskerze gegen uns gelesen wird: Berührt sie den Stop, zählt der Trade höchstens -1 R.
    hoch und tief gehören zu der Kerze, auf der gerechnet wird, beim Verkauf mit Spread (dort löst der Briefkurs aus).
    Die Kerze sagt nicht, ob der Stop vor oder nach dem Kauf berührt wurde. Darum zählt für eine Hürde dieses R, und
    liegt es weit unter dem freundlichen, braucht es feinere Kerzen (Lehre 10, Vortag: freundlich 1,10 bis 1,25, streng
    0,31 bis 0,73)."""
    r, hoch, tief, stop, d = (np.asarray(x, float) for x in (r, hoch, tief, stop_kurs, richtung))
    if not len(r) or len({len(x) for x in (r, hoch, tief, stop, d)}) != 1 or not np.isfinite([r, hoch, tief, stop]).all() \
            or not np.isin(d, (1, -1)).all():
        raise ValueError("Zu jedem Trade gehören R, eine Einstiegskerze, ein Stop-Kurs und die Richtung 1 oder -1.")
    return np.where(np.where(d > 0, tief <= stop, hoch >= stop), np.minimum(r, -1.0), r)


def marke(trades: int | None, gewinnfaktor: float | None) -> str:
    """Einordnung eines alten Tests (Labor 21.12.2026, 1.7). Mittleres R grob als halber Abstand des Gewinnfaktors von 1.
    Klar schlecht heißt: selbst die obere 95-%-Grenze liegt unter dem kleinen Vorteil von 0,15 R. Zu wenig Daten heißt
    nicht vielversprechend, nur nicht entschieden."""
    if not trades or gewinnfaktor is None:
        return "nicht einzuordnen"
    if 0.5 * (gewinnfaktor - 1) + NORMAL.inv_cdf(0.95) * STREUUNG / math.sqrt(trades) < KLEINER_VORTEIL:
        return "klar schlecht"
    return "zu wenig Daten" if trades < noetige_trades() else "genug Daten, andere Hürde"


# ---------------------------------------------------------------- ganze Handelstage ziehen

def ziehe_tage(werte: np.ndarray, tage: list, laeufe: int, n: int, rng: np.random.Generator) -> np.ndarray:
    """laeufe Zeilen mit je n Werten. Gezogen werden ganze Tage mit Zurücklegen, jeder Tag mit allen seinen Werten in ihrer
    Reihenfolge. Die gezogenen Tage bilden eine lange Kette, sie wird in Stücke zu n Werten geschnitten. tage nennt je Wert
    seinen Tag."""
    w = np.asarray(werte, dtype=float)
    if len(tage) != len(w) or not len(w):
        raise ValueError("tage braucht je Wert genau einen Tag.")
    _, nummer = np.unique(np.asarray([str(t) for t in tage]), return_inverse=True)
    w, laenge = w[np.argsort(nummer, kind="stable")], np.bincount(nummer)
    anfang = np.concatenate([[0], np.cumsum(laenge)[:-1]])
    teile, fehlt = [], laeufe * n
    while fehlt > 0:
        zug = rng.integers(len(laenge), size=int(fehlt / laenge.mean() * 1.02) + 10)
        lg = laenge[zug]
        platz = np.repeat(anfang[zug] - np.concatenate([[0], np.cumsum(lg)[:-1]]), lg) + np.arange(int(lg.sum()))
        teile.append(w[platz])
        fehlt -= len(platz)
    return np.concatenate(teile)[:laeufe * n].reshape(laeufe, n)


def p_geeicht(summe: float, trades: int, alte: list[float], alte_tage: list, welten: int, saat: int) -> float:
    """Einseitig: Anteil der erfundenen Welten ohne Vorteil, deren Summe über so viele Trades mindestens summe erreicht. Die
    Welten bestehen aus den alten Trades der Fassung, um ihr Mittel verschoben und in ganzen Tagen gezogen. Damit stimmen
    Form und Gleichlauf, was ein zufälliges Vorzeichen je Trade nicht leistet."""
    r = np.asarray(alte, dtype=float)
    if trades < 1 or not len(r):
        return 1.0
    r, rng = r - r.mean(), np.random.default_rng(saat)
    groesser, block = 0, max(1, 2_000_000 // trades)
    for ab in range(0, welten, block):
        x = ziehe_tage(r, alte_tage, min(block, welten - ab), trades, rng)
        groesser += int((x.sum(axis=1) >= summe - 1e-9).sum())
    return (1 + groesser) / (welten + 1)


# ---------------------------------------------------------------- Zufallsvergleich mit gleichem Wochentag

def wochen_summen(handelstage, trade_tage, summe) -> tuple[np.ndarray, np.ndarray]:
    """Je Verschiebung um 1, 2, 3 ... ganze Kalenderwochen (im Kreis über das Fenster) die Summe in R und die Zahl der Trades.
    handelstage sind alle Handelstage des Markts im Fenster, trade_tage nennt je Trade seinen Tag. summe(wahl, k) gibt die
    Summe der Trades wahl (Maske), wenn sie k Handelstage später einsteigen, im Kreis. Mit suche/rueckblick.py ist das

        lambda wahl, k: rueckblick.zwillings_summen(m, tr[wahl], g_a, g_b, [k], cfg)[0]

    Fällt der Zieltag auf einen Feiertag, zählt der Trade in dieser Verschiebung nicht mit. Bei mehreren Märkten mit demselben
    Fenster werden die Ergebnisse addiert, damit jede Verschiebung alle Märkte gleich weit bewegt."""
    tage = np.asarray(handelstage, dtype="datetime64[D]").astype(np.int64)
    trade = np.asarray(trade_tage, dtype="datetime64[D]").astype(np.int64)
    platz = np.searchsorted(tage, trade)
    if (np.diff(tage) <= 0).any() or not len(trade) or (tage[np.minimum(platz, len(tage) - 1)] != trade).any():
        raise ValueError("handelstage müssen aufsteigen und jeden Tag aus trade_tage enthalten.")
    montag = tage[0] - (tage[0] + 3) % 7                             # Tag 0 (01.01.1970) war ein Donnerstag
    wochen = int((tage[-1] - montag) // 7 + 1)
    woche, wochentag = (trade - montag) // 7, (trade - montag) % 7
    summen, anzahl = np.zeros(wochen - 1), np.zeros(wochen - 1, dtype=int)
    for w in range(1, wochen):
        ziel = montag + 7 * ((woche + w) % wochen) + wochentag
        neu = np.minimum(np.searchsorted(tage, ziel), len(tage) - 1)
        offen = tage[neu] == ziel
        schritt = (neu - platz) % len(tage)
        summen[w - 1] = sum(float(summe(offen & (schritt == k), int(k))) for k in np.unique(schritt[offen]))
        anzahl[w - 1] = int(offen.sum())
    return summen, anzahl


def p_gleicher_wochentag(summe: float, trades: int, summen: np.ndarray, anzahl: np.ndarray) -> dict:
    """Vergleicht das Mittel je Trade mit wochen_summen(), denn an Feiertagen fallen dort Trades weg. p ist einseitig. Gehört in
    neuen Regeldateien neben den üblichen Vergleich, für 2024 bis 2026 als Hürde und für ältere Jahre als Auskunft. Ist der
    Wochentag selbst die Idee, steht das vorher in der Regeldatei, dann sagt dieser Vergleich nichts."""
    gut = np.asarray(anzahl) > 0
    if trades < 1 or gut.sum() < 20:
        raise ValueError("Für diesen Vergleich braucht es Trades und mindestens 20 Wochen.")
    zufall, echt = np.asarray(summen)[gut] / np.asarray(anzahl)[gut], summe / trades
    streuung = float(zufall.std(ddof=1))
    return {"laeufe": int(gut.sum()), "p": (1 + int((zufall >= echt - 1e-12).sum())) / (int(gut.sum()) + 1),
            "geschlagen_pct": round(100 * float((zufall < echt - 1e-12).mean()), 1), "mittel_je_trade": float(zufall.mean()),
            "z": round((float(echt) - float(zufall.mean())) / streuung, 2) if streuung > 0 else 0.0}


# ---------------------------------------------------------------- Hürde für echtes Geld

def chance(werte: list[float], huerde: float, regel: dict, pool: list[float] | None = None,
           vorteil: float | None = None, trades: int | None = None, tage: list | None = None) -> float | None:
    """Anteil der Läufe, in denen ein Bot mit diesem Vorteil je Trade (in R) die Hürde schafft. Rechnet wie
    suche/vergleich.py glueck() nach VORAB_gluecksrechnung.yaml (regel): die Werte auf das Mittel vorteil verschoben, mit
    Zurücklegen gezogen, Gewinnfaktor ab huerde, Summe über 0, neuere Hälfte ab 1,0. Ohne vorteil gilt ein Zehntel der
    Streuung des Bots. Fest 0,15 R wären bei einem Bot mit weitem Stop (Streuung 0,4 R) kein kleiner Vorteil, sondern ein
    riesiger. trades setzt eine andere Zahl Trades je Lauf, sonst so viele wie gezählt, mindestens 100. Mit tage (je
    Wert sein Tag) werden ganze Tage gezogen, bei zu wenigen eigenen Werten bleibt es beim Pool und einzelnen Trades. None,
    wenn es keine Werte gibt."""
    eigene = len(werte) >= int(regel["wenige_werte"])
    w = np.asarray(werte if eigene else (pool or []), dtype=float)
    tage = tage if eigene else None
    if w.size == 0:
        return None
    w = w - w.mean() + (VORTEIL_JE_STREUUNG * float(w.std()) if vorteil is None else vorteil)
    n = int(trades) if trades else max(len(werte), 100)
    laeufe = int(regel["laeufe"])
    rng = np.random.default_rng(int(regel["saat"]))

    def pf_ab(x: np.ndarray, mindestens: float) -> np.ndarray:
        g = np.where(x > 0, x, 0.0).sum(axis=1)
        v = -np.where(x < 0, x, 0.0).sum(axis=1)
        return (v == 0) | (g / np.where(v == 0, 1.0, v) >= mindestens - 1e-9)     # ohne Runden wie in pruefe()

    ok, block = 0, max(1, 2_000_000 // n)
    for ab in range(0, laeufe, block):
        m = min(block, laeufe - ab)
        x = rng.choice(w, size=(m, n), replace=True) if tage is None else ziehe_tage(w, tage, m, n, rng)
        ok += int((pf_ab(x, huerde) & (np.round(x.sum(axis=1), 2) > 0) & pf_ab(x[:, n // 2:], 1.0)).sum())
    return round(ok / laeufe, 3)


def chance_beim_nachsehen(werte: list[float], huerde: float, regel: dict, blicke: list[int],
                          vorteil: float | None = None, tage: list | None = None) -> dict:
    """Wie chance(), aber mit mehreren Blicken auf dieselbe Reihe Trades. blicke sind die Trade-Zahlen, bei denen
    geprüft wird, zum Beispiel range(100, 201) für jeden Trade oder [100, 200, 400] für feste Punkte. einmal ist der
    Anteil, der irgendwann besteht, jedes_mal der Anteil, der an jedem Punkt besteht. Wer oft nachsieht, findet öfter
    Glück: chance() allein ist darum zu freundlich, wenn eine Hürde nach jedem Trade neu geprüft wird. tage wie bei
    chance()."""
    blicke = sorted({int(b) for b in blicke})
    if not blicke or blicke[0] < 2:
        raise ValueError("blicke braucht Trade-Zahlen ab 2.")
    w = np.asarray(werte, dtype=float)
    w = w - w.mean() + (VORTEIL_JE_STREUUNG * float(w.std()) if vorteil is None else vorteil)
    laeufe, block = int(regel["laeufe"]), max(1, 2_000_000 // blicke[-1])
    rng = np.random.default_rng(int(regel["saat"]))
    einmal = jedes = 0

    def pf_ab(g: np.ndarray, v: np.ndarray, mindestens: float) -> np.ndarray:
        return (v < 1e-9) | (g / np.where(v < 1e-9, 1.0, v) >= mindestens - 1e-9)

    for ab in range(0, laeufe, block):
        m = min(block, laeufe - ab)
        x = (rng.choice(w, size=(m, blicke[-1]), replace=True) if tage is None
             else ziehe_tage(w, tage, m, blicke[-1], rng))
        g, v = np.cumsum(np.where(x > 0, x, 0.0), axis=1), np.cumsum(np.where(x < 0, -x, 0.0), axis=1)
        ok = np.stack([pf_ab(g[:, n - 1], v[:, n - 1], huerde) & (np.round(g[:, n - 1] - v[:, n - 1], 2) > 0)
                       & pf_ab(g[:, n - 1] - g[:, n // 2 - 1], v[:, n - 1] - v[:, n // 2 - 1], 1.0) for n in blicke])
        einmal, jedes = einmal + int(ok.any(axis=0).sum()), jedes + int(ok.all(axis=0).sum())
    return {"einmal": round(einmal / laeufe, 3), "jedes_mal": round(jedes / laeufe, 3)}


def beleg(chance_ohne: float, chance_mit: float, anteil_echt: float = 0.1) -> dict:
    """Was ein Bestehen beweist. mal: wie viel häufiger besteht ein Bot mit Vorteil. echt: Anteil der bestandenen Bots mit
    echtem Vorteil, wenn vorher anteil_echt aller Bots einen hatten (Annahme, kein Messwert)."""
    gut, schlecht = anteil_echt * chance_mit, (1 - anteil_echt) * chance_ohne
    return {"mal": None if chance_ohne == 0 else round(chance_mit / chance_ohne, 1),
            "echt": None if gut + schlecht == 0 else round(gut / (gut + schlecht), 2)}
