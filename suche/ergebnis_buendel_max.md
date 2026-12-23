# Ergebnis Super-Bündel für 1.000 €

**Nachtrag 23.12.2026: Keine Stufe war machbar, auch nicht die mit 0,5 % Einsatz.** Die Rechnung gab den zwei Scalpern eine feste Margin
(das Geld, das der Broker als Sicherheit festhält). Mit dem echten Stop jedes Trades ist sie oft viel höher. Ein Nasdaq-Trade vom 08.11.2024
braucht schon bei 0,5 % Einsatz 835 € Margin auf 1.000 €. Dazu waren die Gold- und Vortag-Trades zum Teil falsch.

| Januar bis Oktober 2026 | veröffentlicht | richtig |
|---|---|---|
| gewählte Stufe 2,5 % mit 4 Bots | 138 € im Monat, Margin 104 % | 97 € im Monat, Rückgang 34 %, Margin 201 % |
| machbar mit 6 Bots | bis 1,5 % | nur 0,5 % (19 € im Monat, Margin 57 %). 1,5 % braucht 140 % |
| Bündel aus 9 Bots mit 1 % | 91 € im Monat (9,1 %), Margin 59 % | 78 € im Monat (7,8 %), Margin 94 % |
| alle 19 Bots | 264 € im Monat | 69 € im Monat, nur die 14 laufenden 174 € |

Das Urteil bleibt: nicht bestanden. Der Grund ist ein anderer, weil schon in der Wahl-Zeit keine Stufe passt. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V03. Ab hier folgt der alte Text.

Regeln: `suche/VORAB_buendel_max.yaml` (versiegelt vor dem Rechnen). Rechnung: `suche/buendel_max.py`.

**Nicht bestanden.** Gründe: 2026 nicht machbar (Margin oder Rückgang zu hoch).

## Wahl: November 2024 bis Dezember 2025

Gestrichen, weil unter 2 € im Monat mit 10 € je R: r5-ruecksetzer-us100, r5-ruecksetzer-us500, r6-noise-usdjpy, scalp-j225.
Beendet und nicht dabei: pine-tp3, r6-vortag-gbpjpy.

| Bot | € im Monat mit 10 € je R | € je Euro Margin je Tag |
|---|---:|---:|
| r6-vortag-eurusd | 65,9 | 0,0260 |
| r6-vortag-gbpusd | 43,5 | 0,0245 |
| gold-grossbox | 36,6 | 0,0154 |
| scalp-de40 | 36,4 | 0,0715 |
| gold-cb | 28,9 | 0,0626 |
| gold-zonen | 20,5 | 0,0163 |
| scalp-us100 | 20,5 | 0,0624 |
| gold-staffel | 9,5 | 0,0114 |
| gold-ausbruch4h | 7,1 | 0,0819 |
| pine-k5 | 4,1 | 0,0018 |
| welt-ausbruch4h | 2,3 | 0,0052 |
| r7-nasdaq-noise-long | 2,1 | 0,0350 |
| r6-london-gbpusd | 2,1 | 0,0271 |
| r5-ruecksetzer-us100 | 1,5 |  |
| r5-ruecksetzer-us500 | 1,1 |  |
| scalp-j225 | -0,8 |  |
| r6-noise-usdjpy | -1,2 |  |

| Stufe | Bots | € im Monat | Rendite pro Monat | Rückgang | höchste Margin | Monate im Minus | machbar | gestrichen |
|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0,50 % | 6 | 49 | 4,9 % | 5,4 % (65 €) | 17,8 % (226 €) | 2 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd |
| 0,75 % | 6 | 73 | 7,3 % | 7,5 % (98 €) | 24,9 % (340 €) | 2 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd |
| 1,00 % | 6 | 97 | 9,7 % | 9,3 % (131 €) | 33,1 % (453 €) | 2 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd |
| 1,25 % | 6 | 121 | 12,1 % | 10,9 % (163 €) | 41,2 % (566 €) | 2 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd |
| 1,50 % | 6 | 146 | 14,6 % | 12,2 % (196 €) | 49,3 % (679 €) | 2 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd |
| 2,00 % | 6 | 194 | 19,4 % | 14,5 % (262 €) | 65,2 % (906 €) | 2 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd |
| 2,50 % | 4 | 232 | 23,2 % | 16,8 % (333 €) | 79,2 % (1.132 €) | 3 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd, r6-london-gbpusd, r7-nasdaq-noise-long |
| 3,00 % | 2 | 130 | 13,0 % | 10,1 % (199 €) | 52,2 % (554 €) | 6 von 14 | ja | pine-k5, welt-ausbruch4h, gold-staffel, gold-grossbox, gold-zonen, r6-vortag-gbpusd, r6-vortag-eurusd, r6-london-gbpusd, r7-nasdaq-noise-long, scalp-us100, gold-cb |

Zum Vergleich mit 1 %: alle 19 Bots 179 € im Monat (Margin bis 461,0 %, Rückgang 40,2 %), das heutige Bündel aus 9 Bots 120 € (Margin bis 36,6 %, Rückgang 8,8 %).

Gewählt: Stufe 2,50 % mit gold-ausbruch4h, gold-cb, scalp-de40, scalp-us100.

## Urteil: Januar bis Oktober 2026

| Stufe | Bots | € im Monat | Rendite pro Monat | Rückgang | höchste Margin | Monate im Minus | machbar |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0,50 % | 6 | 28 | 2,8 % | 6,2 % (63 €) | 22,2 % (230 €) | 2 von 10 | ja |
| 0,75 % | 6 | 41 | 4,1 % | 9,3 % (95 €) | 33,8 % (345 €) | 2 von 10 | ja |
| 1,00 % | 6 | 55 | 5,5 % | 12,3 % (126 €) | 45,5 % (460 €) | 2 von 10 | ja |
| 1,25 % | 6 | 69 | 6,9 % | 15,3 % (158 €) | 57,6 % (575 €) | 2 von 10 | ja |
| 1,50 % | 6 | 83 | 8,3 % | 18,2 % (190 €) | 69,9 % (690 €) | 2 von 10 | ja |
| 2,00 % | 6 | 111 | 11,1 % | 24,0 % (253 €) | 95,5 % (921 €) | 2 von 10 | nein |
| 2,50 % (gewählt) | 4 | 138 | 13,8 % | 25,7 % (275 €) | 104,0 % (1.132 €) | 2 von 10 | nein |
| 3,00 % | 2 | 64 | 6,4 % | 30,5 % (317 €) | 68,5 % (554 €) | 4 von 10 | nein |

Heutiges Bündel aus 9 Bots mit 1 %: 91 € im Monat (9,1 %), Rückgang 7,6 %, Margin bis 59,0 %, 3 Monate im Minus.
Alle 19 Bots mit 1 % (Auskunft): 264 € im Monat (26,4 %), Rückgang 25,0 %, Margin bis 379,2 %.

## Ganzer Zeitraum November 2024 bis Oktober 2026 (Auskunft)

Gewählte Fassung: 193 € im Monat (19,3 %), Rückgang 16,8 % (333 €), Margin bis 79,2 %, 5 Monate im Minus.
Heutiges Bündel aus 9 Bots mit 1 %: 108 € im Monat (10,8 %), Rückgang 8,8 %.

## Ehrlich

Die Bots selbst wurden an denselben Jahren gefunden. Auch das Urteil an 2026 ist darum kein sauberer Test der Bots, nur der Auswahl und des Einsatzes. Live wird es weniger.

Der Kontostand zählt nur geschlossene Trades. Ein offener Verlust kann darum die 20 % Luft über der Margin aufbrauchen, das sieht diese Rechnung nicht. Kosten und Spread sind in den Trades enthalten, Zinsen über Nacht nicht.
