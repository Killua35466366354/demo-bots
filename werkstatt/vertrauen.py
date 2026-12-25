"""Wie viel Vertrauen verdient eine Strategie? Rückblick und Demo zählen zusammen, keiner entscheidet allein.

Gemessen am 25.12.2026 (Projektordner strategie-ki/rueckblick-als-helfer). Verglichen wurde der Rückblick aus drei Jahren mit dem Jahr danach:
- Bei 338 Regeln des Projekts, die vor dem Rechnen feststanden, kamen von 1 R im Rückblick 0,45 R an, in jedem der fünf Jahre 0,38 bis 0,57.
- Bei Fassungen, die als beste aus vielen gewählt sind, kamen 0,2 an.
- Vom Gewinn, den das Anpassen im Rückblick bringt, kam ein Zehntel an.
- Dazu fehlen jeder Strategie 0,02 R je Trade.
Die wahren Vorteile liegen eng beieinander (Streuung 0,042 R). Darum wiegen erst rund 570 neue Trades so viel wie dieses Vorwissen.

Alle Zahlen hier sind Vorteile: Mittel je Trade geteilt durch die Streuung je Trade. So sind weite und enge Stops vergleichbar.
"""
from __future__ import annotations

import math

ABZUG = -0.02
REST = {"vorher_festgelegt": 0.45, "gesucht": 0.2, "angepasst": 0.1}
HOECHSTENS = 0.3                       # größere Vorteile im Rückblick kamen in der Messung kaum vor, mehr wird nicht geglaubt
BREITE = 0.042
AUS_UNTER, HIELT_AB = 0.20, 0.90
DEMO_PLUS, DEMO_MINUS = 1.65, -1.5     # die neuen Trades allein, in Fehlerbreiten. Ohne klares Plus auf Demo gibt es kein Ja
PRUEFPUNKTE = (100, 200, 400)
HOECHSTENS_ANPASSUNGEN = 2


def vorwissen(rueckblick: float, weg: str = "gesucht", angepasst: float | None = None) -> float:
    """Der Vorteil, der vor dem ersten neuen Trade zu erwarten ist. `angepasst` ist der Rückblick der angepassten Fassung."""
    e = ABZUG + REST[weg] * min(rueckblick, HOECHSTENS)
    return e if angepasst is None else e + REST["angepasst"] * (min(angepasst, HOECHSTENS) - min(rueckblick, HOECHSTENS))


def vertrauen(vorher: float, trades: int = 0, neu: float = 0.0, gewicht: float = 1 / BREITE ** 2) -> dict:
    """Vorwissen und neue Trades zusammen: erwarteter Vorteil, wie sicher er über null liegt und wie viel die neuen Trades wiegen.

    `gewicht` sagt, wie viele neue Trades so viel wiegen wie das Vorwissen, ohne Angabe rund 570.
    """
    alt = gewicht
    m = (vorher * alt + neu * trades) / (alt + trades)
    return {"erwartet": m, "sicher": 0.5 * (1 + math.erf(m * math.sqrt((alt + trades) / 2))), "gewicht_neu": trades / (alt + trades)}


def urteil(vorher: float, trades: int, neu: float, anpassungen: int = 0) -> str:
    """Was an einem Prüfpunkt gilt. Dazwischen gibt es kein Urteil, damit niemand auf einen guten Tag wartet."""
    if trades < PRUEFPUNKTE[0]:
        return "zählen"
    s, allein = vertrauen(vorher, trades, neu)["sicher"], neu * math.sqrt(trades)
    if s >= HIELT_AB and allein >= DEMO_PLUS:
        return "hielt"
    if s < AUS_UNTER or allein <= DEMO_MINUS:
        return "aus" if anpassungen >= HOECHSTENS_ANPASSUNGEN else "anpassen oder aus"
    return "weiter zählen"
