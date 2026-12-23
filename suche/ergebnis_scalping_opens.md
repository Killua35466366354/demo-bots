# Scalping mit den Open-Filtern aus Kirons Video: die 3 mit dem höchsten Gewinnfaktor

**Nachtrag 23.12.2026: Alle Zahlen unten standen im europäischen Sommer auf der falschen Uhr, eine Stunde zu spät.** Mit richtiger Uhr,
gleicher Zeitraum:

| Bot | veröffentlicht: Trades, Gewinnfaktor, 1,5-fache Kosten | richtig |
|---|---|---|
| Nasdaq Eröffnungskerze | 123, 2,06, 2,04 | 135, 1,74, 1,71 |
| DAX Eröffnungskerze | 123, 1,63, 1,36 | 129, 1,81, 1,75 |
| Nikkei letzte halbe Stunde | 174, 1,53, 1,33 | 170, 1,09, 0,95 |

- Der Nikkei-Bot hat damit keinen guten Rückblick mehr hinter sich. "Schlägt den Zufall zu 100 %" galt nur für die alte Uhr.
- Mit richtiger Uhr hätte dieselbe Regel andere drei gewählt: S&P 500 letzte halbe Stunde gegen den Tag mit Filter Woche (1,90), dasselbe
  auf dem Nasdaq (1,82) und die DAX Eröffnungskerze (1,81).

Die Wahl ist versiegelt und bleibt, die Bots laufen weiter auf Demo. Ihr Urteil hängt an den Demo-Trades. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V11 und B15. Ab hier folgt der alte Text.

Regeln: suche/VORAB_scalping_opens.yaml (versiegelt vor dem Rechnen). Runde-2b-Kombinationen auf 5 und 15 Min. mal 5 Open-Filter (Jahr, Quartal, Monat, Woche, alle), Zeitraum 01.11.2024 bis 30.10.2026, mindestens 100 Trades, Rang nach Gewinnfaktor, 3 verschiedene Märkte. Mit Stop in R, ohne Stop in Prozent. Live gehen die 3 auf Kirons Wunsch auf jeden Fall (Account 1, Demo).

**Varianten: 1285, davon mit mindestens 100 Trades: 730.**

## Die 3 gewählten

| Familie | Variante | Markt | Min. | Filter | Trades | je Woche | PF | Summe | Rückgang | 1,5x Spread | H1 | H2 | 2026 | Kontrolle 22-24 | schlägt Zufall % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eroeffnung | folgen_10r | NSXUSD | 15 | alle | 123 | 1.18 | 2.06 | 82.95 | 7.35 | 2.04 | 2.12 | 1.92 | 2.45 | 1.11 | 99.0 |
| eroeffnung | folgen_10r | GRXEUR | 15 | alle | 123 | 1.18 | 1.63 | 53.59 | 24.45 | 1.36 | 1.14 | 2.41 | 2.32 | 1.13 | 90.5 |
| halbe_stunde | gegen | JPXJPY | 5 | woche | 174 | 1.67 | 1.53 | 5.51 | 1.46 | 1.33 | 1.16 | 1.88 | 1.71 | 0.69 | 100.0 |

## Zufallsgegenprobe

Dieselbe Auswahl auf den Zufallszwillingen (Richtung je Trade per Zufall, dann derselbe Filter): Platz 3 hat dort Gewinnfaktor 1.46, bei den echten 1.53. Die echten liegen höher, aber bei so vielen Varianten bleibt Glück möglich.

| Platz | Zwilling | Trades | PF |
|---|---|---|---|
| 1 | eroeffnung folgen_10r GRXEUR 15 Min. Filter alle | 107 | 1.8 |
| 2 | eroeffnung folgen_10r NSXUSD 15 Min. Filter alle | 118 | 1.64 |
| 3 | halbe_stunde folgen SPXUSD 5 Min. Filter monat | 240 | 1.46 |

## Die 15 besten Varianten (mindestens 100 Trades, auch gleicher Markt)

| Familie | Variante | Markt | Min. | Filter | Trades | je Woche | PF | Summe | Rückgang | 1,5x Spread | H1 | H2 | 2026 | Kontrolle 22-24 | schlägt Zufall % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| eroeffnung | folgen_10r | NSXUSD | 15 | alle | 123 | 1.18 | 2.06 | 82.95 | 7.35 | 2.04 | 2.12 | 1.92 | 2.45 | 1.11 | 99.0 |
| eroeffnung | folgen_10r | GRXEUR | 15 | alle | 123 | 1.18 | 1.63 | 53.59 | 24.45 | 1.36 | 1.14 | 2.41 | 2.32 | 1.13 | 90.5 |
| eroeffnung | folgen_2r | NSXUSD | 15 | alle | 123 | 1.18 | 1.58 | 36.79 | 6.0 | 1.47 | 1.82 | 1.07 | 1.21 | 0.76 |  |
| halbe_stunde | gegen | JPXJPY | 5 | woche | 174 | 1.67 | 1.53 | 5.51 | 1.46 | 1.33 | 1.16 | 1.88 | 1.71 | 0.69 | 100.0 |
| eroeffnung | folgen_10r | NSXUSD | 15 | woche | 281 | 2.7 | 1.49 | 96.84 | 26.78 | 1.46 | 1.97 | 1.07 | 1.09 | 1.09 |  |
| halbe_stunde | gegen | SPXUSD | 5 | monat | 189 | 1.81 | 1.47 | 4.6 | 1.81 | 1.37 | 1.5 | 1.43 | 1.26 | 0.99 |  |
| halbe_stunde | gegen | NSXUSD | 5 | monat | 188 | 1.81 | 1.43 | 5.59 | 2.51 | 1.36 | 1.41 | 1.45 | 1.19 | 0.98 |  |
| eroeffnung | folgen_2r | UKXGBP | 15 | alle | 134 | 1.29 | 1.41 | 29.95 | 10.0 | 1.36 | 1.32 | 1.56 | 1.77 | 0.91 |  |
| eroeffnung | folgen_10r | GRXEUR | 5 | alle | 117 | 1.12 | 1.38 | 32.79 | 39.11 | 1.34 | 0.45 | 3.33 | 2.93 | 1.2 |  |
| halbe_stunde | gegen | NSXUSD | 5 | woche | 140 | 1.34 | 1.37 | 3.81 | 2.05 | 1.31 | 1.47 | 1.23 | 0.93 | 0.81 |  |
| eroeffnung | folgen_10r | GRXEUR | 15 | monat | 260 | 2.5 | 1.36 | 69.55 | 39.28 | 1.23 | 1.01 | 1.77 | 1.73 | 1.28 |  |
| eroeffnung | folgen_10r | NSXUSD | 15 | monat | 251 | 2.41 | 1.35 | 62.95 | 20.51 | 1.32 | 1.47 | 1.24 | 1.28 | 1.12 |  |
| eroeffnung | folgen_10r | NSXUSD | 15 | jahr | 228 | 2.19 | 1.33 | 55.15 | 27.14 | 1.32 | 1.64 | 1.03 | 1.17 | 1.16 |  |
| eroeffnung | folgen_2r | GRXEUR | 15 | alle | 123 | 1.18 | 1.33 | 23.14 | 20.57 | 1.28 | 1.16 | 1.59 | 1.64 | 0.88 |  |
| eroeffnung | folgen_10r | NSXUSD | 15 | quartal | 244 | 2.34 | 1.31 | 56.87 | 28.04 | 1.3 | 1.62 | 1.04 | 1.21 | 0.99 |  |

## Je Filter

| Filter | Varianten mit 100 Trades | PF Median | PF über 1,2 |
|---|---|---|---|
| jahr | 160 | 0.63 | 2 |
| quartal | 160 | 0.66 | 4 |
| monat | 160 | 0.69 | 7 |
| woche | 160 | 0.68 | 5 |
| alle | 90 | 0.71 | 8 |
