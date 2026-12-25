# Was bei den schlechten Nachrichten-Trades falsch lief (25.12.2026)

Kirons Auftrag vom 25.12.2026, 15:41 UTC. Regeln in `VORAB_nachrichten_fehler.yaml`, Programm `nachrichten_fehler.py`. Trades aus T01 (jeder großen
Schlagzeile zwei Tage folgen) und T07 (großen Beiträgen des US-Präsidenten folgen), Einstieg 01.01.2023 bis 21.12.2026, dazu 13 neue Trades aus dem Dezember 2026,
eingeordnet vor dem Blick auf die Kurse. 10 € Risiko je Trade.

**Ergebnis: Keine der vier Weglass-Regeln besteht. Der Rest bleibt auch mit allen vier zusammen im Minus.**

543 Trades, 325 Verluste, −553 € (−204 € vor Kosten).

| Fehler-Art | Verluste | Euro |
|---|---|---|
| zu spät, der Kurs war vor dem Einstieg schon mindestens 0,5 Tagesspannen gelaufen | 156 | −865 |
| drehte danach | 54 | −300 |
| anders verstanden, der Kurs lief vorher schon in die Gegenrichtung | 41 | −183 |
| keine Wirkung | 39 | −68 |
| nur Kosten | 35 | −19 |

Schon gelaufen war der Kurs bei 54 von 100 Verlierern und bei 50 von 100 Gewinnern. Das trennt also kaum.

| Weglass-Regel | bis 30.06.2025, € je Trade weg / Rest | ab 01.07.2025, € je Trade weg / Rest | p | p nach Holm |
|---|---|---|---|---|
| Leerverkauf nach neuen Zöllen | 48 Trades, −2,62 / −1,27 | 32 Trades, −1,41 / −0,48 | 0,13 | 0,26 |
| schon drei Tagesspannen gelaufen | 17, −7,96 / −1,06 | 18, −2,37 / −0,47 | 0,06 | 0,25 |
| gegen den Trend von 50 Tagen | 113, −1,77 / −1,34 | 132, −1,07 / −0,18 | 0,07 | 0,25 |
| einzelne Aktie | 41, −2,53 / −1,34 | 31, −0,60 / −0,58 | 0,46 | 0,46 |

Was nach allen vier übrig bleibt, ab Juli 2025: 130 Trades, Gewinnfaktor 0,93, −22 € (alle 294 Trades 0,75, −171 €). Hälften 1,01 und 0,84, mit 1,5-fachen Kosten 0,81,
2026 0,89. Alle vier zeigen in dieselbe Richtung wie vorher, aber keine ist belegt, und ein Plus wird es nicht.

**Die 72 größten Verluste (ab 7 €) von Hand gelesen**, mit den Schlagzeilen der Tage danach: Die Lage drehte sich binnen zwei Tagen (Zoll verschoben, Waffenruhe, Angriff
abgesagt) 30 Trades −288 €. Der Kurs war schon gelaufen 22, −215 €. Wirkung falsch eingeschätzt 10, −99 €. Ergebnis erwartet oder schwächer als erhofft 5, −92 €. Etwas Größeres
überdeckte die Nachricht 5, −54 €. Diese Einteilung kennt das Ende und ist darum nur eine Erklärung und kein Signal. Das Gegenstück (nach einer Zolldrohung kaufen, T09) war schon durchgefallen.

**Ketten** (`ergebnis_nachrichten_ketten.md`, Einstieg ab 2023, gleiche Trades einmal): 1.264 Trades, 754 Verluste, −1.688 €, vor Kosten +299 €. Schon gelaufen war der Kurs bei
28 von 100 Verlierern und 27 von 100 Gewinnern.

**Gegenrechnung** mit einem zweiten Programm nur aus Rohkursen: 389 Schlagzeilen-Trades, Ergebnis je Trade Korrelation 0,998, Vorzeichen immer gleich. Die p-Werte mit einem anderen Verfahren
(Etiketten verschoben) 0,17, 0,06, 0,07 und 0,46. Der erste Aufruf brach vor jeder Zahl an einem Datumsformat ab, sonst einmal gerechnet.

**Nicht noch einmal testen:** andere Grenzen, Trend-Längen oder Kombinationen dieser vier auf denselben Jahren. Alle Einzelheiten je Trade liegen im Projektordner
`strategie-suche/nachrichten-fehler/`.
