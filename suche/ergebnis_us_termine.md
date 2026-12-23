# Laufende Bots rund um US-Termine (22.12.2026)

**Nachtrag 23.12.2026: Eine Zahl unter der Rechnung passt nicht zum Bot von heute.** Der Gold-Bot C/B steht in dieser Rechnung mit seiner
alten Grenze (nur Signale mit Stop bis 22,34 $): 188 Trades und +50,1 R seit 2024. Seit dem 11.11.2026 handelt er auch die anderen Signale
mit kleinerer Größe, das wären 209 Trades und +39,5 R. Die Summe aller zwölf Bots "wie heute" wäre damit rund 45 € im Monat statt 46,6 €.
Die drei Methoden sind nicht neu gerechnet, das Urteil (0 von 3) bleibt so stehen. Quelle: Projektordner `verbesserung/schwarm-2026-12-23/`,
B12. Ab hier folgt der alte Text.

**Ergebnis: 0 von 3 bestanden.** Es ist nicht bewiesen, dass die Bots mehr verdienen, wenn sie rund um Fed, US-Inflation und
US-Arbeitsmarkt weniger handeln. Am nächsten kam "am Tag davor nicht kaufen" mit 6,23 € mehr im Monat, aber das kann Glück sein, und
2026 hätte es Geld gekostet. Auftrag von Kiron am 22.12.2026 16:58 und 17:02 UTC. Versiegelt um 17:34 UTC
(`suche/VORAB_us_termine.yaml`, sha256 b73377db…), danach einmal gerechnet.

## Was gerechnet wurde

Dieselben zwölf Bots und 5.979 Trades wie bei den Kaufmethoden, Januar 2024 bis Oktober 2026, 89 Termine, 5 € je R.

| Methode | betroffene Trades | Unterschied | im Monat | Gewinnfaktor | 2026 | p Vorzeichen | p falsche Kalender |
|---|---|---|---|---|---|---|---|
| wie heute | | | 46,6 € | 1,163 | | | |
| 5 Minuten vorher schließen | 468 | −7,2 R | −1,06 € | 1,164 | −4,4 R | 0,64 | 0,20 |
| am Tag davor nicht kaufen | 653 | +42,3 R | +6,23 € | 1,209 | −6,5 R | 0,11 | 0,0005 |
| danach nicht kaufen, solange es unruhig ist | 187 | −6,6 R | −0,98 € | 1,164 | −12,1 R | 0,69 | 0,81 |

Es zählt der größte p-Wert, und er müsste für den besten der drei unter 0,017 liegen. Halber Einsatz statt gar kein Trade ist genau
der halbe Unterschied.

- **Vorher schließen** bringt nichts, weil die Nachricht mal für und mal gegen den Trade läuft. Das passt zur Messung, dass die
  Richtung nach einem Termin ein Münzwurf ist.
- **Danach warten** kostet leicht. Die Trades in der unruhigen Zeit waren im Mittel sogar gut.
- **Am Tag davor nicht kaufen** traf 653 Trades, die zusammen 42,3 R verloren. Beide Hälften waren im Plus (+24,1 und +18,2 R), 7 von 9
  Bots besser, das tiefste Tal kleiner (52,6 statt 62,9 R). Durchgefallen ist es am Zufallsvergleich und an 2026.

## Gegenprobe auf alten Jahren (nur Auskunft)

Weil der Tag davor auffiel, habe ich dieselbe Regel unverändert auf April 2015 bis Dezember 2023 gerechnet, nur mit Fed und
Arbeitsmarkt, weil die alten Inflations-Tage nicht abrufbar sind. Vorher stand fest, dass nur ein Platz unter den besten 5 von 100
falschen Kalendern zählt. Es wurden 11 von 100. Der Unterschied war +65,6 R, aber fast alles kommt aus der Groß-Box (+93,8 R), und Bollinger
Krypto (−27,4 R) und der Krypto-Ausbruch (−10,8 R) wurden schlechter. Ein Hinweis bleibt es, ein Beweis ist es nicht. Es wird darum
auch nicht vorwärts gezählt.

## Je Bot (nur Auskunft, Unterschied seit 2024 in R)

Nur Bots mit mindestens 5 betroffenen Trades.

| Bot | vorher schließen | Tag davor nicht kaufen | danach nicht kaufen |
|---|---|---|---|
| Gold 4-Std.-Ausbruch | −0,1 | +0,2 | |
| Gold-C/B | +1,7 | +1,0 | +3,7 |
| Groß-Box | −16,7 | +18,9 | +3,1 |
| 4-Std.-Ausbruch Krypto | +0,7 | +1,8 | |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei | −3,0 | −6,0 | −1,2 |
| Noise Nasdaq | −1,4 | | |
| Rücksetzer US500 | −2,0 | | |
| Rücksetzer US100 | −2,8 | | |
| Williams %R | −2,9 | −1,8 | −3,6 |
| Bollinger Krypto | +12,0 | +13,6 | −6,8 |
| Vorhersage-Modell Indizes | +7,2 | +11,9 | +0,2 |
| VIX-Sprung | +0,2 | +4,3 | −2,1 |

## Was offen bleibt

- Die Prüfung findet sicher nur Verbesserungen ab etwa 4 bis 8 € im Monat.
- Nicht neu testen: andere Stunden vor oder nach dem Termin, einzelne Termin-Arten oder einzelne Bots, die nach dem Ergebnis gut
  aussehen.
- Kein Bot ändert sich. Das tägliche Weltblatt nennt die Termine weiter als Warnung vor größeren Bewegungen.

Dateien im Projektordner `bot-rat/2026-12-22-us-termine/`: `us_termine.py`, `ergebnis.json`, `trades_us_termine.csv.gz`, `welten.jsonl`,
`selbsttest.json`, `gegenprobe_alte_jahre.py`, `gegenprobe_alte_jahre.json`, `us_termine.png`.
