# Unsere Strategien auf anderen Märkten, Ergebnis vom 11.12.2026

Keine unserer fünf Bot-Regeln trägt ihren Vorteil auf einen anderen Markt. Die zwei Paare, die nach den alten Jahren
ausgewählt wurden, sind 2024 bis 2026 durchgefallen. Darum gibt es kein neues Bündel. Die Bots auf ihrem eigenen
Markt bleiben die besten.

Auftrag von Kiron am 11.12.2026 09:06 UTC, dazu 09:11 UTC ("alles über 1,15 zeigen, auch die schlechtesten") und
09:16 UTC (Ideen vom externen Recherche-Helfer, die kommen als eigene zweite Runde). Regeldatei `VORAB_maerkte.yaml`
im Projektordner `bot-rat/2026-12-11-maerkte-buendel/`, versiegelt 09:44 UTC, Prüfsummen dort in `protokoll.md` und im
Protokoll dieses Repos.

## Was gerechnet wurde

- Fünf Regeln. W ist Williams %R mit dem Handelstag 18 Uhr bis 16 Uhr New York. A ist der 4-Std.-Ausbruch. D ist der
  4-Std.-Ausbruch mit Ausstieg am Gegenkanal (Donchian 10). G ist die Groß-Box. Z ist Gold-Zonen B_alle, wie der Bot
  heute handelt.
- 22 Märkte von Capital.com, also US100, US500, DAX, FTSE, Nikkei, Gold, Silber, Bitcoin, Ether und 13 Devisenpaare.
  Das sind 85 Paare aus Regel und Markt, die ausgewählt werden durften.
- Ausgesucht wurde nur mit den Jahren 2015 bis 2023 (Krypto 2020 bis 2023). Hürde zum Aussuchen waren mindestens 100
  Trades, Gewinnfaktor ab 1,15, mit 1,5-fachen Kosten ab 1,0 und 2 von 3 Jahren im Plus.
- Das Urteil kam danach einmal mit 01.01.2024 bis 30.10.2026, mit den Hürden aus `VORAB_bewertung_2024_26` und Holm
  über die ausgewählten Paare.
- Kosten sind der Spread von Capital.com, die Übernacht-Gebühr und beim robusten Lauf das 1,5-fache davon.

## Handelbarkeit

Alle 22 Märkte passen auf ein Konto mit 400 €. Bei 4 € Risiko je Trade und einem Stop von einer Viertel Tagesschwankung
braucht kein Markt mehr als 320 € Marge. Der Unterschied liegt in den Kosten. Ein Trade kostet bei US100, DAX und US500
etwa 0,5 % der Tagesschwankung, bei Gold etwa 1 %, bei EUR/CHF 3,8 %, bei Silber 5,1 % und bei EUR/GBP 5,9 %. Regeln
mit vielen kleinen Trades sterben auf den teuren Devisen an den Kosten. Im Schnitt kostete ein Trade bei der Groß-Box
0,16 R, bei Gold-Zonen 0,13 R, beim Kanal-Ausbruch 0,07 R, beim 4-Std.-Ausbruch 0,04 R und bei Williams 0,02 R.
Einzelheiten in `handelbarkeit/handelbarkeit.json`.

## Urteil

| Paar | Alte Jahre | 2024 bis 10/2026 | Urteil |
|---|---|---|---|
| Williams %R auf EUR/GBP | 162 Trades, 1,20 | 60 Trades, 0,83, -1,9 R | durchgefallen (Trades, Gewinnfaktor, Kosten, Hälften, Zufall 78 %, Holm) |
| Gold-Zonen auf GBP/JPY | 681 Trades, 1,19 | 218 Trades, 0,56, -72,8 R | durchgefallen (jedes Jahr Minus, Zufall nur 4,9 %) |

Auf einem Konto mit 400 € und 1 % Einsatz je Trade hätte Gold-Zonen auf GBP/JPY in den 34 Monaten 291 € verloren.

## Alles über 1,15 in 2024 bis 2026 (nur Auskunft)

Diese Paare standen nicht in der Auswahl. Sie sehen ab 2024 gut aus, aber 13 der 14 mit alten Daten lagen 2015 bis
2023 unter 1,0. Wer sie heute nimmt, nimmt das Glück eines Fensters (Lehre 59).

| Paar | Trades | Gewinnfaktor 2024 bis 2026 | Summe R | Alte Jahre |
|---|---|---|---|---|
| Williams %R, GBP/USD | 48 | 3,05 | +5,6 | 0,70 |
| 4 Std. + Kanal, Gold | 65 | 2,48 | +27,7 | 0,96 |
| 4-Std.-Ausbruch, Gold | 153 | 2,37 | +23,2 | 0,78 |
| Williams %R, EUR/USD | 54 | 2,02 | +4,3 | 0,77 |
| Williams %R, AUD/NZD | 48 | 1,59 | +3,3 | 0,74 |
| Williams %R, DAX | 37 | 1,30 | +1,6 | keine Daten |
| 4 Std. + Kanal, Silber | 71 | 1,29 | +8,5 | 0,71 |
| Williams %R, EUR/JPY | 31 | 1,27 | +1,0 | 0,77 |
| Williams %R, EUR/CHF | 53 | 1,22 | +1,4 | 0,91 |
| 4 Std. + Kanal, Nikkei | 69 | 1,22 | +5,3 | 0,94 |
| Gold-Zonen, Nikkei | 217 | 1,21 | +32,5 | 0,63 |
| Williams %R, Bitcoin | 62 | 1,20 | +1,7 | 1,05 |
| Williams %R, Nikkei | 39 | 1,19 | +1,1 | 0,90 |
| Williams %R, GBP/NZD | 50 | 1,16 | +1,0 | 0,91 |
| Gold-Zonen, Silber | 206 | 1,15 | +22,0 | 0,44 |

Zum Vergleich die Regeln auf ihrem eigenen Markt. Groß-Box Gold 1,06 alt und 1,14 neu (1.385 Trades, +91 R), Gold-Zonen
Gold 1,01 und 1,26, Williams US500 1,30 und 4,21, 4-Std.-Ausbruch Bitcoin 1,13 und 1,42, Kanal-Ausbruch Bitcoin 1,49 und
1,29. Sie halten in beiden Zeiten, die Übertragungen nicht.

## Die schlechtesten

Die zehn schlechtesten nach Summe R sind alle die Groß-Box auf Devisen. AUD/NZD -1.246 R (Gewinnfaktor 0,23), EUR/GBP
-935 R, EUR/CHF -754 R, GBP/NZD -515 R, USD/CHF -453 R, USD/CAD -416 R, NZD/USD -377 R, GBP/USD -348 R, EUR/USD -295 R,
EUR/JPY -276 R. Die Groß-Box macht dort rund 1.600 Trades in 34 Monaten, und jeder kostet im Schnitt 0,16 R.

Starke Verlierer (unter 0,85 in beiden Zeiten, je ab 100 Trades) gibt es 25. Bei 16 liegt es an Kosten und Richtung
zugleich, bei 8 an der Richtung, bei 1 nur an den Kosten (Gold-Zonen EUR/GBP). Umdrehen hilft nicht, weil der
umgedrehte Trade dieselben Kosten zahlt. Umgedreht wären 24 von 25 in den alten Jahren auch im Minus. Nur Gold-Zonen auf
AUD/USD wäre umgedreht in beiden Zeiten im Plus (+38 R und +42 R). Das ist ein reines Umdrehen, das dreimal
durchgefallen ist, und beide Zeiten sind schon gesehen. Ehrlich prüfen ginge es nur noch als Zählung nach vorn.

## Was die Weltvorhersage dazu sagt (nur gelesen, Baustopp)

- Britisches Pfund. Der Welt-Checker zeigt "Währungskrise bei dünnen Reserven" (Musterquote 32 % gegen normal 20 %,
  unsere Zahl 6 %, schwach) und "Starker Dollar trifft Defizitländer" (33 % gegen 20 %). Das passt zu den schwachen
  Pfund-Paaren, ist aber keine Regel.
- Yen. Das Radar beobachtet "Japan und der Yen geraten unter Druck". USD/JPY steht bei etwa 161, der Auslöser
  "Dollar unter 140 Yen" ist nicht aktiv.
- Gold. Das Prognose-Buch gibt "Gold über 5.000 bis Ende Dezember" 4 bis 5 %. Der Welt-Checker zeigt
  "Goldminen-Blase nach Verdopplung" (42 % gegen 21 %).

## Bündel

Die Regeldatei erlaubt ein Bündel nur aus bestandenen Paaren oder Kandidaten. Es gibt keines. Ein Bündel aus der
Auskunftsliste wäre genau das Aussuchen nach dem Ergebnis, das die Regeln verbieten.

## Wie es weitergeht

- Der externe Recherche-Helfer wurde am 11.12. nach Ideen gefragt (Auftrag im Projektordner). Die Antwort kommt Montag oder Dienstag. Was daraus
  geprüft wird, bekommt eine eigene Regeldatei und läuft als zweite Runde, mit Grund je Markt statt als Matrix.
- Neu im Archiv sind drei Einträge (`maerkte-williams-eurgbp`, `maerkte-zonen-gbpjpy`, `maerkte-uebertragung-85-paare`)
  und Lehre 60.

## Dateien

Im Projektordner `bot-rat/2026-12-11-maerkte-buendel/` liegen `VORAB_maerkte.yaml`, `protokoll.md`, `maerkte.py`,
`maerkte_g.py`, `alt.json`, `probelauf.json`, `ergebnis.json`, `trades_auswahl_haupt.csv.gz`, `trades_alle.csv.gz`, `bild.py`, `maerkte_alt_gegen_neu.png`.
