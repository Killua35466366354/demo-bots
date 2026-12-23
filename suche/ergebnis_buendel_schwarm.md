# Viele schwache Strategien zu einem starken Bündel, Ergebnis vom 22.12.2026

**Nachtrag 23.12.2026: Der Satz zum Live-Tracker im letzten Abschnitt ("8 von 8 Mal besser") gilt nicht mehr.** Zwei der acht Vergleiche
lasen eine alte Trade-Liste mit falschen Trades. Bei 20 % Grenze wurde aus 1.000 €:

| Trades | fester kleiner Einsatz | Live-Tracker |
|---|---|---|
| veröffentlicht, alle 19 Bots | 2.073 € | 1.522 € |
| richtige Liste, alle 19 Bots | 1.067 € | 921 € |
| richtige Liste, nur die 14 laufenden Bots | 1.958 € | 2.488 € |

Bei 15 % Grenze sind es für die 14 laufenden Bots 1.576 € und 1.999 €. Mit ihnen war der feste Einsatz also nur noch 6 von 8 Mal besser. Ein
Beleg für den Tracker ist das nicht. Es sind zwei Vergleiche an Monaten, die schon bekannt waren, die Margin fehlt darin, und der verwandte
Sicherheitsgurt schnitt klar schlechter ab (`suche/ergebnis_sicherheitsgurt.md`). Ein neuer Versuch folgt daraus nicht.

Die drei Wege A, B und D stehen nicht auf dieser Liste, ihr Urteil bleibt. In Weg B stecken 532 Trades des Vorhersage-Modells, die live
nicht möglich sind, weil der VIX-Schluss beim Kauf noch fehlt. Ohne sie wären es 1,17 statt 1,15. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V03. Ab hier folgt der alte Text.

Kirons Idee vom 22.12.2026 02:45 UTC: Strategien mit Gewinnfaktor 1,15 oder 1,2 sammeln und zu einem Bündel verbinden,
das zusammen 1,3 erreicht ("Vielleicht ist es auch Schwachsinn"). Regeldatei `VORAB_buendel_schwarm.yaml` im Projektordner
`buendel-schwarm/`, versiegelt 03:28 UTC, Prüfsummen dort in `protokoll.md` und im Protokoll dieses Repos. Rechner und
Trades liegen im selben Ordner. Nur Rückblick, kein Bot, kein Konto, kein Geld. Nicht mit anderer Schwelle, anderem
Rückblick oder anderer Schrumpfung nachbessern.

**Ergebnis: 0 von 2 bestanden.** Der Gedanke ist richtig gerechnet, aber die Teile verdienen nicht wirklich 1,15.

| Weg | Trades | je Trade | 1,5-fache Kosten | je Monat | Hälften | 2026 | Zufall p | Urteil |
|---|---|---|---|---|---|---|---|---|
| A alles ab 1,15 im Rückblick, gleicher Einsatz | 2.285 | 0,94 | 0,91 | 0,72 | 0,86 / 1,09 | 1,13 | 0,51 | durchgefallen |
| B Ideen nach geschrumpfter Stärke gewichtet | 4.076 | 1,15 | 1,12 | 2,31 | 1,10 / 1,20 | 1,09 | 0,105 | durchgefallen (nur der Zufallsvergleich fehlt) |
| D Rücksetzer-Regeln auf fünf Indizes | 1.087 | 1,78 | 1,75 | 5,96 | 1,45 / 2,36 | 1,75 | 0,003 | nur Auskunft, Auswahl kannte die Jahre ab 2024 |

- **Bibliothek:** 31 Ideen, 338 Paare aus Regel und Markt, 325.183 Trades 2015 bis 10/2026, auch alle schlechten.
- **Je Trade gibt es keinen Bündel-Gewinn.** Der Gewinnfaktor je Trade ist ein Mittel der Teile. Auf Monatssummen steigt
  er, wenn die Teile unabhängig sind. In erfundenen Welten mit 0,05 R echtem Vorteil in jeder dritten Idee kommt Weg A
  auf 1,11 je Trade und 4,2 je Monat.
- **Der Rückblick hält nicht.** Paare mit 1,15 bis 1,3 in allen Trades davor hatten im Monat danach 0,99 (2019 bis 2023)
  und 0,97 (2024 bis 2026). Ab 1,3 waren es 1,03 und 1,01.
- **Vor Kosten null.** 238.795 Trades bis 2023 brachten vor Kosten +279 R, die Kosten waren 29.481 R. Ab 2024 waren es
  +926 R vor und -6.376 R nach Kosten (86.333 Trades).
- **Nur eine von 31 Ideen** lag vor 2024 und ab 2024 über 1,15, Williams %R auf US500 und US100 (1,51 und 2,66). Der Tag
  nach einem VIX-Sprung lag bei 1,13 und 1,93. Beide zusammen 1,33 (2015 bis 2023, p 0,03) und 2,26 (ab 2024, p 0,004).
  Beide laufen schon als Demo-Bots. Die vier Rücksetzer-Regeln (RSI2, IBS, Double 7, RSI2 bei Unruhe) lagen vor 2024 bei
  0,98 und außerhalb der USA auch danach nicht über Zufall (D ohne US-Märkte 1,20, p 0,33). Verlustjahre von D: 2018, 2022, 2023.
- **Netto-Buch** (eine Position je Markt) spart nur 2 bis 9 % vom Spread. Nicht weiter verfolgt.

## Wachstum mit höchstens 15 bis 20 % Rückgang (Auskunft)

Fester Anteil vom Konto, in 9 von 10 simulierten Zweijahres-Verläufen bleibt der Rückgang unter 20 %. Alle Trades
unabhängig, das ist freundlich gerechnet (`code/wachstum.py`, `wachstum.json`).

| Gewinnfaktor je Trade | 30 Trades im Monat | 80 Trades im Monat |
|---|---|---|
| 1,0 | 0 % | 0 % |
| 1,15 | 1,5 % | 3,0 % |
| 1,2 | 2,2 % | 4,8 % |
| 1,3 | 4,3 % | 9,1 % |
| 1,5 | 8,3 % | 21,4 % |

**Live-Tracker** (Einsatz sinkt mit dem Abstand zur Grenze, `code/tracker_echt.py`): Im Modell mit unabhängigen Trades
wächst das Konto damit schneller. Auf vier echten Trade-Folgen und zwei Grenzen war der feste kleine Einsatz 8 von 8 Mal
besser, zum Beispiel alle 19 Bots im Rückblick bei 20 % Grenze 2.073 € statt 1.522 € aus 1.000 €. Der feste Einsatz wurde
dabei im Nachhinein passend gewählt, das hilft ihm. In 2 von 8 Fällen riss auch der Tracker die Grenze (20,5 und 27,4 %),
weil mehrere Trades zugleich offen waren.
