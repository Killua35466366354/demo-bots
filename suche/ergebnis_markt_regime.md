# Ergebnis: Trend oder Seitwärts

**Nachtrag 23.12.2026: Das Urteil (0 von 14) bleibt, einzelne Zeilen der Tabelle sind falsch.** Die Trade-Liste enthielt falsche Gold- und
Vortag-Trades. Mit der richtigen Liste bestehen 0 von 14 Filtern, bei den laufenden Bots 0 von 10. Das kleinste p ist 0,089 statt 0,100.
Zwei Zeilen ändern sich deutlich:

- Gold-Zonen bekäme den Filter "Seitwärts" statt "Trend" (Wahl-Zeit: Trend 18 Trades mit 1,33, Seitwärts 56 Trades mit 1,60).
- Der Gold-Bot C/B hat 2026 in seiner gewählten Phase einen Gewinnfaktor von 0,91 statt 1,29.

Bei der Groß-Box bleibt der Unterschied der Wahl-Zeit (Trend 2,10, Seitwärts 0,92). Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V03. Ab hier folgt der alte Text.

Regeln: `suche/VORAB_markt_regime.yaml`, versiegelt vor dem Rechnen. Rechnung: `python -m suche.markt_regime <Projektordner>`.

**0 von 14 Filtern bestanden.** Kein Bot handelt im Urteil 2026 in seiner gewählten Phase klar besser.

## Je Bot

Gewählt an November 2024 bis Dezember 2025, Urteil an Januar bis Oktober 2026. GF heißt Gewinnfaktor.

| Bot | Markt | Wahl Trend (n, GF) | Wahl Seitwärts (n, GF) | gewählt | 2026 gewählt (n, GF) | 2026 andere GF | p | bestanden |
|---|---|---|---|---|---|---|---|---|
| gold-ausbruch4h | GOLD | 40, 1,51 | 28, 9,09 | Seitwärts | 26, 1,77 | 3,56 | 0,613 | nein |
| gold-cb | GOLD | 28, 2,73 | 55, 1,20 | Trend | 15, 1,29 | 1,18 | 0,444 | nein |
| gold-grossbox | GOLD | 187, 2,40 | 382, 0,76 | Trend | 106, 1,60 | 1,12 | 0,129 | nein |
| gold-staffel | GOLD | 28, 2,55 | 55, 1,01 | Trend | 15, 0,49 | 0,78 | 0,653 | nein |
| gold-zonen | GOLD | 16, 2,73 | 58, 1,20 | Trend | 11, 3,84 | 1,33 | 0,213 | nein |
| pine-k5 | GOLD | 373, 1,04 | 962, 1,00 | Trend | 259, 1,03 | 1,24 | 0,807 | nein |
| pine-tp3 | GOLD | 671, 0,70 | 1244, 0,90 | Seitwärts | 888, 1,05 | 0,97 | 0,322 | nein |
| r5-ruecksetzer-us100 | US100 | 1, – | 15, 2,01 | kein Filter | –, – | – | – | – |
| r5-ruecksetzer-us500 | US500 | 5, 0,38 | 13, 5,03 | kein Filter | –, – | – | – | – |
| r6-london-gbpusd | GBPUSD | 10, 1,50 | 11, 1,52 | kein Filter | –, – | – | – | – |
| r6-noise-usdjpy | USDJPY | 30, 0,55 | 123, 0,82 | Seitwärts | 61, 3,27 | 1,42 | 0,244 | nein |
| r6-vortag-eurusd | EURUSD | 25, 1,34 | 66, 2,82 | Seitwärts | 32, 2,53 | 1,15 | 0,137 | nein |
| r6-vortag-gbpjpy | GBPJPY | 14, 0,20 | 43, 1,64 | kein Filter | –, – | – | – | – |
| r6-vortag-gbpusd | GBPUSD | 22, 1,12 | 48, 2,74 | Seitwärts | 47, 1,12 | 0,22 | 0,100 | nein |
| r7-nasdaq-noise-long | US100 | 5, 5,76 | 11, 11,38 | kein Filter | –, – | – | – | – |
| scalp-de40 | DE40 | 37, 1,82 | 42, 2,23 | Seitwärts | 40, 1,80 | 0,44 | 0,102 | nein |
| scalp-j225 | J225 | 25, 0,96 | 71, 0,79 | Trend | 28, 1,45 | 1,35 | 0,468 | nein |
| scalp-us100 | US100 | 30, 1,97 | 68, 1,28 | Trend | 17, 1,24 | 3,92 | 0,930 | nein |
| welt-ausbruch4h | DE40,J225,UK100 | 67, 1,05 | 116, 1,16 | Seitwärts | 73, 1,62 | 1,71 | 0,668 | nein |

## Auskunft: Welche Märkte laufen am längsten in eine Richtung

Anteil der Handelstage 2024 bis Oktober 2026 mit Effizienz-Verhältnis ab 0,30 (Trendphase), getrennt nach Richtung. Kein Urteil.

| Markt | Tage | Trendtage | davon steigend | davon fallend | Effizienz im Schnitt |
|---|---|---|---|---|---|
| AUDNZD | 740 | 36 % | 27 % | 9 % | 0,25 |
| Gold | 732 | 34 % | 29 % | 5 % | 0,24 |
| Silber | 732 | 34 % | 25 % | 9 % | 0,23 |
| USDJPY | 740 | 34 % | 22 % | 11 % | 0,24 |
| S&P 500 | 732 | 32 % | 28 % | 4 % | 0,24 |
| USDCAD | 740 | 32 % | 19 % | 13 % | 0,24 |
| NZDUSD | 740 | 32 % | 13 % | 18 % | 0,23 |
| EURUSD | 740 | 30 % | 16 % | 14 % | 0,24 |
| GBPUSD | 740 | 30 % | 17 % | 13 % | 0,22 |
| Nasdaq 100 | 732 | 30 % | 25 % | 4 % | 0,23 |
| USDCHF | 740 | 30 % | 15 % | 15 % | 0,22 |
| Nikkei 225 | 732 | 29 % | 23 % | 6 % | 0,21 |
| EURJPY | 740 | 29 % | 19 % | 9 % | 0,22 |
| DAX | 737 | 28 % | 23 % | 5 % | 0,23 |
| EURGBP | 740 | 27 % | 9 % | 18 % | 0,22 |
| AUDUSD | 740 | 27 % | 14 % | 14 % | 0,21 |
| FTSE 100 | 733 | 26 % | 23 % | 4 % | 0,21 |
| EURCHF | 740 | 25 % | 13 % | 13 % | 0,21 |
| GBPNZD | 738 | 25 % | 19 % | 6 % | 0,21 |
| GBPJPY | 740 | 24 % | 16 % | 7 % | 0,21 |

## Auskunft: ganzer Zeitraum je Bot und Phase

| Bot | Trend (n, GF, Summe R) | Seitwärts (n, GF, Summe R) |
|---|---|---|
| gold-ausbruch4h | 53, 1,80, 5,2 | 54, 3,01, 10,4 |
| gold-cb | 43, 2,18, 34,8 | 89, 1,20, 13,7 |
| gold-grossbox | 293, 2,09, 127,4 | 652, 0,90, -34,0 |
| gold-staffel | 43, 1,63, 9,6 | 89, 0,92, -3,6 |
| gold-zonen | 27, 3,03, 32,6 | 97, 1,25, 18,7 |
| pine-k5 | 632, 1,04, 13,2 | 1640, 1,09, 78,3 |
| pine-tp3 | 1119, 0,79, -107,9 | 2132, 0,96, -35,4 |
| r5-ruecksetzer-us100 | 3, 0,55, -0,1 | 23, 2,69, 3,2 |
| r5-ruecksetzer-us500 | 8, 0,36, -1,5 | 19, 6,74, 4,0 |
| r6-london-gbpusd | 17, 0,89, -0,6 | 33, 1,20, 2,1 |
| r6-noise-usdjpy | 81, 0,95, -0,2 | 184, 1,60, 4,1 |
| r6-vortag-eurusd | 44, 1,26, 9,6 | 98, 2,72, 121,5 |
| r6-vortag-gbpjpy | 20, 0,83, -3,3 | 78, 1,26, 21,0 |
| r6-vortag-gbpusd | 38, 0,71, -11,2 | 95, 1,82, 63,9 |
| r7-nasdaq-noise-long | 8, 4,79, 1,3 | 14, 12,72, 3,3 |
| scalp-de40 | 47, 1,48, 15,3 | 82, 2,02, 51,2 |
| scalp-j225 | 53, 1,21, 0,8 | 117, 1,03, 0,3 |
| scalp-us100 | 47, 1,75, 19,2 | 88, 1,73, 35,3 |
| welt-ausbruch4h | 105, 1,27, 4,8 | 189, 1,32, 7,9 |

Ehrlich dazu: Die Trades sind Rückblick-Trades. Die Bots wurden an denselben Monaten fürs Bündel ausgesucht. Darum zählt nur das Urteil an 2026.
