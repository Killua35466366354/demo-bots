# Ergebnis: Vortag-Stop auf 1-Minuten-Kerzen

Regel `suche/VORAB_vortag_stop_1min.yaml`, versiegelt am 06.12.2026 um 15:58 UTC (Protokoll, sha256 `6ac9ce0a…`),
Programm `suche/vortag_stop_1min.py` vor dem Rechnen committet, gerechnet am 06.12.2026 um 16:03 UTC mit
`python -m suche.vortag_stop_1min rechnen`. Alle Zahlen stehen in `suche/ergebnis_vortag_stop_1min.json`, alle Zeilen
und die Trades im Projektordner `strategie-suche/vortag-stop-1min/`. Nur Auswertung, kein Bot, keine Order. Der Standby
der Vortag-Bots ist unverändert.

## Urteil

**Keiner der 8 Tests hat bestanden.** Mit der strengen Lesart der Einstiegsminute, die laut Regeldatei zählt, liegt
jede Stop-Weite auf EUR/USD und GBP/USD unter einem Gewinnfaktor von 1, auch ohne Rutschen (beste Zeile 0,88). Keine
Variante schlägt den Zufallsvergleich nach Holm. GBP/USD hat auch freundlich gelesen keinen Vorteil (0,92 bis 1,00).
Nur EUR/USD zeigt freundlich gelesen einen Gewinnfaktor von 1,10 bis 1,25. Ob dieser Vorteil echt ist, hängt daran, was
in der ersten Minute nach dem Einstieg passiert, und das zeigen auch Minutenkerzen nicht.

Hauptfenster 01.01.2024 bis 30.10.2026, 0,5 Pip Rutschen (GBP/JPY 1 Pip), einfacher Spread (EUR/USD 0,7, GBP/USD 1,3,
GBP/JPY 2,8 Pip). Gewinnfaktor in R. Weiten: S10 = 10 % der Vortagesspanne (bis 04.11.2026), A05 = 0,5 x ATR (live),
A10 = 1 x ATR (Mess-Bot), A20 = 2 x ATR.

| Paar | Weite | Trades | streng | freundlich | ab nächster Minute | Erwartung streng (R) | streng in der Einstiegsminute gestoppt | p Zufall | bestanden |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | S10 | 210 | 0,72 | 1,23 | 1,26 | -0,23 | 18 % | 0,0345 | nein |
| EURUSD | A05 | 210 | 0,31 | 1,25 | 1,29 | -0,84 | 49 % | 0,6782 | nein |
| EURUSD | A10 | 210 | 0,68 | 1,20 | 1,25 | -0,27 | 20 % | 0,1669 | nein |
| EURUSD | A20 | 210 | 0,73 | 1,10 | 1,14 | -0,17 | 13 % | 0,2574 | nein |
| GBPUSD | S10 | 198 | 0,63 | 0,93 | 0,94 | -0,29 | 17 % | 0,1879 | nein |
| GBPUSD | A05 | 198 | 0,42 | 0,96 | 0,95 | -0,63 | 49 % | 0,1779 | nein |
| GBPUSD | A10 | 198 | 0,69 | 1,00 | 1,00 | -0,25 | 17 % | 0,1404 | nein |
| GBPUSD | A20 | 198 | 0,74 | 0,92 | 0,94 | -0,16 | 10 % | 0,2294 | nein |
| GBPJPY | S10 | 142 | 0,57 | 0,68 | 0,69 | -0,35 | 8 % | 0,2759 | Auskunft |
| GBPJPY | A05 | 142 | 0,32 | 0,45 | 0,47 | -0,76 | 23 % | 0,3853 | Auskunft |
| GBPJPY | A10 | 142 | 0,59 | 0,74 | 0,75 | -0,34 | 8 % | 0,2034 | Auskunft |
| GBPJPY | A20 | 142 | 0,67 | 0,76 | 0,78 | -0,19 | 4 % | 0,6967 | Auskunft |

Jede der 8 Varianten verfehlt alle Bedingungen außer der Zahl der Trades: Gewinnfaktor 1,2, 1,5-facher Spread, beide
Hälften, 2026 allein, Holm und die Erwartung bei 1 Pip Rutschen. Ohne Rutschen streng: EUR/USD 0,44 bis 0,88, GBP/USD
0,55 bis 0,82. Mit 1 Pip Rutschen: EUR/USD 0,24 bis 0,64, GBP/USD 0,34 bis 0,67.

In Euro: Mit 10 € Risiko je Trade hätte EUR/USD mit der Live-Weite (A05) von Januar 2024 bis Oktober 2026 streng
gelesen etwa 1.760 € verloren (210 Trades, -176 R) und freundlich gelesen etwa 500 € gewonnen (+50 R). GBP/USD
verliert in beiden Lesarten (streng -1.250 €, freundlich -70 €).

## Was die Lesart ausmacht

- Streng zählt jeder Kurs der Einstiegsminute jenseits des Stops als Stop, auch wenn er vor dem Einstieg lag.
  Freundlich ordnet die Minute wie TradingView (Eröffnung, näheres Extrem, anderes Extrem, Schluss). Ab der nächsten
  Minute prüft erst nach der Einstiegsminute. Die Wahrheit liegt zwischen streng und freundlich.
- Bei der Live-Weite (A05) ist der Stop im Median 2,6 Pip (EUR/USD) und 3,3 Pip (GBP/USD) weit, die Einstiegsminute
  schwankt im Median 3,6 und 4,3 Pip. Streng gelesen ist darum fast jeder zweite Trade schon in der Einstiegsminute
  gestoppt (EUR/USD 103 von 210, GBP/USD 97 von 198), freundlich nur 5 % und 8 %.
- Bei 79 dieser 103 EUR/USD-Fälle (GBP/USD 81 von 97) eröffnete die Minute schon jenseits des Stops, der Kurs lief also
  in einer Minute durch Stop und Marke. Dort lag der Kurs jenseits des Stops sehr wahrscheinlich vor dem Einstieg
  (Beispiel 13.02.2024 13:30 UTC, US-Inflationsdaten, 63 Pip in einer Minute). Die strenge Lesart ist für schnelle
  Ausbrüche darum sehr hart. Das ändert das Urteil nicht, sie war vorab als zählende Lesart festgelegt.
- Breitere Stops nehmen den Unterschied der Lesarten fast ganz weg (A20: streng 0,73, freundlich 1,10 auf EUR/USD),
  bringen aber streng auch keinen Gewinnfaktor über 1.
- Getrennt: EUR/USD freundlich 2024 1,26 (A05) und 2026 1,15. Streng in keinem Jahr über 0,6 (A05). Auskunft 2023
  freundlich 1,42 bis 1,91, streng 0,55 bis 1,17.

## Live daneben

14 Live-Trades der Vortag-Bots seit 05.11.2026 (nach den Daten, nicht im Test), alle am Stop, 4 davon innerhalb von 20
Sekunden. Wären die Trades wie im Rückblick verteilt, käme "alle 14 am Stop" streng gelesen in etwa 10 von 100 Fällen
vor, freundlich nur in etwa 1,5 von 100. Stops bis 1 Minute nach dem Einstieg erwartet streng etwa 5, freundlich etwa 2,
live waren es 4. Die Live-Trades passen also eher zur strengen Lesart, sind aber nur 14.

## Folge (nach der Regeldatei)

Fall C, keine Variante besteht: Kiron bekommt eine Karte, Vortag EUR/USD und GBP/USD beenden oder im Standby lassen.
Kirons Regel vom 20.11.2026 lautet, schwache Bots als Demo-Bots zu behalten. Der Fall kommt mit Zahlen ins Archiv.
Die Karte legt der Thread Demo-Strategien bei der Samstagsprüfung vor. Bis dahin bleibt der Standby, wie er ist. Ein
endgültiges Urteil über die erste Minute nach dem Ausbruch geben nur Tickdaten. Sie sind kein Teil dieses Tests.
