# Gold-Zonen und News: Ergebnis

**Nachtrag vom 23.12.2026, die Zahlen unten haben im Sommer die falsche Uhr.** Die Kerzen standen im europäischen Sommer eine Stunde zu
spät (Projektordner `strategie-suche/daten/LIESMICH_zeit.md`), darum waren die 4-Std.-Kerzen dort falsch geschnitten. Mit der richtigen Uhr
bleibt es bei 0 von 6, aber die Zahlen sind andere. Bei `A_aussen_hintergrund` schlägt der Zufallsvergleich mit 96,2 % die 95 %, Holm über
alle 6 (p 0,038 gegen 0,0083) hält er nicht.

| Variante, richtige Uhr | Trades | Gewinnfaktor | Summe R | 1,5x Kosten | Hälfte 1 | Hälfte 2 | 2026 | Zufall | 2024, 2025, 2026 in R |
|---|---|---|---|---|---|---|---|---|---|
| A_aussen_alle | 348 | 1,13 | 36,0 | 0,94 | 0,90 | 1,35 | 1,93 | 93,3 % | -24,2, -8,1, 68,3 |
| A_aussen_hintergrund | 172 | 1,84 | 108,0 | 1,49 | 1,31 | 2,31 | 3,50 | 96,2 % | -4,7, 16,4, 96,3 |
| A_innen_alle | 264 | 0,84 | -30,9 | 0,81 | 1,01 | 0,69 | 1,04 | 31,0 % | 7,0, -40,0, 2,1 |
| A_innen_hintergrund | 161 | 1,19 | 20,6 | 1,15 | 1,37 | 1,00 | 1,29 | 34,2 % | 13,4, -2,3, 9,5 |
| B_news | 32 | 2,60 | 32,3 | 2,53 | 1,28 | 5,35 | 6,59 | 86,1 % | -3,0, 18,3, 17,0 |
| B_alle (läuft als Gold-Zonen-Bot) | 183 | 1,26 | 34,2 | 1,15 | 0,98 | 1,58 | 1,98 | 47,0 % | -16,0, 19,6, 30,5 |

Bei `B_alle` war der letzte Trade am Ende der Daten noch offen und zählt mit +6,3 R. Er endete am 04.11.2026 bei -0,05 R. Mit dem echten Ende
sind es +27,8 R und Gewinnfaktor 1,21, 2026 +24,1 R.

Der Bot auf Demo hängt an echten Capital.com-Kerzen, ihn betrifft der Fehler nicht. 2015 bis 2023 ist nicht neu gerechnet. Ab hier folgt der
Bericht, wie er am Tag der Rechnung war.

Regeln: suche/VORAB_gold_zonen.yaml (Prüfsumme 1975a3ed im Protokoll, festgelegt vor der Rechnung). Daten: XAUUSD 5 Min. (HistData), Spread 0,50 USD, Übernachtgebühr eingerechnet.
Zonen im ganzen Zeitraum: 2313. Hauptfenster: Einstieg 01.01.2024 bis 30.10.2026.

| Variante | Trades | je Woche | Gewinnfaktor | Summe R | Treffer | 1,5x Kosten | Hälfte 1 | Hälfte 2 | 2026 | Zufall | Holm | bestanden |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_aussen_alle | 352 | 2,38 | 1,16 | 44,3 | 5 % | 0,97 | 0,92 (178) | 1,39 (174) | 2,02 (95) | 93,8 % | nein | nein |
| A_aussen_hintergrund | 173 | 1,17 | 1,70 | 89,4 | 7 % | 1,36 | 1,21 (87) | 2,16 (86) | 3,40 (49) | 92,1 % | nein | nein |
| A_innen_alle | 284 | 1,92 | 0,95 | -11,3 | 12 % | 0,88 | 1,10 (145) | 0,80 (139) | 0,98 (84) | 58,0 % | nein | nein |
| A_innen_hintergrund | 167 | 1,13 | 1,48 | 56,6 | 17 % | 1,38 | 1,63 (87) | 1,33 (80) | 1,47 (49) | 69,5 % | nein | nein |
| B_news | 31 | 0,21 | 2,25 | 25,9 | 16 % | 2,19 | 1,20 (20) | 4,76 (11) | 3,30 (4) | 76,2 % | nein | nein |
| B_alle | 182 | 1,23 | 1,51 | 68,0 | 15 % | 1,46 | 1,58 (92) | 1,45 (90) | 1,63 (50) | 78,2 % | nein | nein |

Was fehlt, je Variante:

- A_aussen_alle: GF 1.16, 1,5x Spread 0.97, 1. Hälfte 0.92, Zufallsvergleich
- A_aussen_hintergrund: Zufallsvergleich
- A_innen_alle: GF 0.95, 1,5x Spread 0.88, 2. Hälfte 0.8, 2026 0.98, Zufallsvergleich
- A_innen_hintergrund: Zufallsvergleich
- B_news: nur 31 Trades, Zufallsvergleich
- B_alle: Zufallsvergleich

## Auskunft

| Variante | Long (Trades, GF, R) | Short (Trades, GF, R) | größter Rückgang | Ausstiege | 2024, 2025, 2026 in R | größter Gewinner | Summe ohne die 3 größten | Zufall Median | 2015 bis 2023 (Trades, GF, R) |
|---|---|---|---|---|---|---|---|---|---|
| A_aussen_alle | 162, 1,74, 88,9 | 190, 0,70, -44,6 | 52,1 R | stop 265, einstand 68, ziel 18, zeit 1 | -22,6, -7,2, 74,1 | 73,9 R | -80,3 R | -54,9 R | 1243, 0,41, -619,3 |
| A_aussen_hintergrund | 110, 2,09, 87,1 | 63, 1,05, 2,3 | 22,0 R | stop 126, einstand 35, ziel 11, zeit 1 | -11,6, 15,8, 85,2 | 73,9 R | -33,6 R | 3,9 R | 639, 0,51, -261,6 |
| A_innen_alle | 144, 1,44, 46,2 | 140, 0,45, -57,5 | 54,2 R | stop 202, einstand 48, ziel 30, zeit 4 | 11,9, -21,6, -1,5 | 17,7 R | -48,3 R | -19,0 R | 923, 0,70, -213,2 |
| A_innen_hintergrund | 111, 1,82, 63,9 | 56, 0,81, -7,3 | 15,9 R | stop 112, einstand 27, ziel 23, zeit 5 | 25,6, 13,9, 17,1 | 17,7 R | 19,4 R | 39,9 R | 603, 0,70, -141,8 |
| B_news | 15, 3,83, 27,0 | 16, 0,91, -1,1 | 10,5 R | stop 20, einstand 6, ziel 4, zeit 1 | -3,9, 22,8, 7,1 | 10,1 R | -3,4 R | 14,7 R | 18, 0,65, -5,6 |
| B_alle | 93, 2,22, 80,7 | 89, 0,81, -12,7 | 33,2 R | stop 125, einstand 29, ziel 23, zeit 4, datenende 1 | 24,0, 21,4, 22,6 | 10,1 R | 38,1 R | 41,6 R | 690, 0,90, -49,9 |

Bestanden heißt: mindestens 100 Trades im Hauptfenster, Gewinnfaktor ab 1,2, mit 1,5-fachen Kosten ab 1,0, beide Hälften und 2026 über 1,0, mindestens 95 % der Zufallsläufe geschlagen und Holm über alle 6 Varianten. Der Zufallslauf eröffnet in dieselbe Richtung zu zufälligen Zeiten im selben Monat, mit demselben Stop-Abstand, demselben Ziel und derselben Führung. "Zufall Median" ist die Summe, die so ein Zufallslauf in der Mitte schafft. Keine Nachbesserung nach dem Ergebnis.
