# Monat für Monat und die Unruhe-Sperre, Ergebnis vom 11.12.2026

Schlechte Monate lassen sich vorher nicht erkennen, und die neue Unruhe-Sperre wirkt nicht auf alle Strategien
(versiegelt, 49 Paare, p 0,43, durchgefallen). Bei Gold sieht sie in beiden Zeiten gut aus, das war aber vor dem Siegel
schon gesehen und kann nur noch nach vorn gezählt werden. Darum gibt es kein neues Bündel.

Auftrag von Kiron am 11.12.2026 13:07 UTC im Bot-Rat-Thread. Monatszahlen im Projektordner
`bot-rat/2026-12-11-maerkte-buendel/monate/` (`monate.py`, `monate.json`, Bild `monate_top10.png`). Die Prüfung liegt im
Projektordner `bot-rat/2026-12-11-unruhe/` (`VORAB_unruhe.yaml`, gesiegelt 13:14 UTC, `protokoll.md`, `unruhe.py`,
`ergebnis.json`).

## Monat für Monat, die 10 Paare mit der größten Summe R

Gewinnfaktor über alles und Median der Monate mit mindestens 5 Trades. Ein Monat ohne Gewinner hat Gewinnfaktor 0,
darum liegt der Median bei Bots mit wenigen großen Gewinnern niedrig.

| Paar | Summe R | Plus / Minus-Monate | Schlechtester Monat | Bester Monat | Gewinnfaktor gesamt | Median der Monate |
|---|---|---|---|---|---|---|
| Groß-Box, Nikkei | +94,3 | 20 / 14 | 10/2024 -32,8 | 07/2024 +38,3 | 1,13 | 1,11 |
| Groß-Box, Gold (läuft) | +91,2 | 17 / 17 | 08/2025 -26,9 | 09/2025 +40,8 | 1,14 | 0,98 |
| Groß-Box, US100 | +65,8 | 21 / 13 | 10/2024 -24,0 | 04/2026 +22,0 | 1,10 | 1,17 |
| Groß-Box, DAX | +60,4 | 20 / 14 | 06/2026 -24,9 | 08/2024 +27,1 | 1,09 | 1,24 |
| Gold-Zonen, Gold (läuft) | +34,2 | 17 / 17 | 07/2025 -9,4 | 01/2026 +14,0 | 1,26 | 0,00 |
| Zonen-Regel, Nikkei | +32,5 | 14 / 20 | 09/2026 -10,1 | 10/2025 +24,7 | 1,21 | 0,62 |
| 4 Std. + Kanal, Gold | +27,7 | 16 / 17 | 04/2024 -2,6 | 08/2025 +8,3 | 2,48 | zu wenige |
| 4-Std.-Ausbruch, Gold | +23,2 | 22 / 11 | 04/2024 -1,5 | 03/2024 +3,5 | 2,37 | 3,76 |
| Zonen-Regel, Silber | +22,0 | 16 / 17 | 02/2024 -11,1 | 01/2026 +19,1 | 1,15 | 0,91 |
| 4 Std. + Kanal, Ether (Kandidat) | +13,5 | 12 / 21 | 12/2025 -4,1 | 08/2026 +16,3 | 1,33 | zu wenige |

Nur Groß-Box Gold, Gold-Zonen Gold und Ether sind Bots auf ihrem eigenen Markt. Die anderen sind Übertragungen aus der
Prüfung von heute Vormittag und nur Auskunft (13 von 14 Übertragungen über 1,15 lagen 2015 bis 2023 unter 1,0).

Am wenigsten hatten die Groß-Box auf Devisen. AUD/NZD -1.246 R mit 34 Minus-Monaten von 34, EUR/GBP -935 R mit 33,
EUR/CHF -754 R mit 29, GBP/NZD -515 R mit 31, USD/CHF -453 R mit 30.

## Warum die schlechten Monate schlecht sind

Fast immer lief der Markt seitwärts oder viel ruhiger als sonst.

- Groß-Box Nikkei und US100 im Oktober 2024. Nikkei -0,2 %, US100 -0,4 % im ganzen Monat, beide endeten fast dort, wo
  sie anfingen (Trend 0,02 und 0,08, 1 wäre ein Lauf in eine Richtung). 51 und 45 Trades, nur 22 % und 27 % Treffer.
- Groß-Box Gold im August 2025. Gold schwankte im Monat nur 5,3 %, sonst 8,8 %. 62 Trades, 34 % Treffer, der größte
  Gewinn nur +1,9 R. Im September kam der große Lauf (+12 %), die Groß-Box machte +40,8 R.
- Gold-Zonen im Juli 2025. Gold -0,7 %, Schwankung 5,2 %, 11 Trades und kein einziger Gewinner.
- Groß-Box DAX im Juni 2026. DAX -0,3 %, Trend 0,06, 48 Trades, 19 % Treffer.

Das zeigt sich aber erst am Monatsende. Im selben Monat hängt das Ergebnis klar an der Schwankung des Markts
(Zusammenhang +0,2 bis +0,6). Vom Vormonat aus sieht man nichts. Ergebnis, Trend und Schwankung des Vormonats hängen mit
dem nächsten Monat kaum zusammen (meist zwischen -0,2 und +0,2) und drehen zwischen den alten Jahren und 2024 bis 2026
oft das Vorzeichen. Ob ein Markt im nächsten Monat seitwärts läuft, folgt nicht aus dem letzten (Zusammenhang -0,3 bis
+0,3).

Die Monate der 10 Paare hängen kaum zusammen (im Schnitt 0,07). Ein gemeinsamer schlechter Monat für alle war nur
Juli 2026 mit 9 von 10 im Minus.

## Was schon geprüft und durchgefallen ist

Pause nach Verlusten (Lehren 13 und 42), Sperre nach Gewinnen und Monatsziel (Lehre 46), Trend- oder Seitwärts-Filter
der 20 Tage davor (Lehre 24, 0 von 14), Deckel und Anteile (Lehre 51), mehr oder weniger Einsatz (Lehre 49, macht Monate
nur größer oder kleiner), Monats-Wechsel und Kalendermonate (Jahres-Bündel, Wechsler). Nichts davon wurde neu gerechnet.

## Neu, die Unruhe-Sperre

Regel. Kein Einstieg eines Ausbruchs- oder Zonen-Bots, wenn die mittlere Tagesspanne der 10 Handelstage davor mehr als
1,25-mal so groß war wie der Median der 250 Tage davor. Der Gedanke dahinter ist, dass Ausbrüche nach einer sehr
unruhigen Strecke eher scheitern, weil sich die Schwankung danach meist beruhigt.

Offenlegung. Die Einteilung wurde vor dem Siegel für 12 Paare in beiden Zeiten angesehen (`gesehen_vor_dem_siegel.txt`).
Diese 12 zählen im Urteil nicht.

Urteil auf den anderen Paaren der Familien A, D, G und Z, 2024 bis 10/2026. 49 Paare hatten genug Trades.

| Prüfung | Ergebnis | verlangt |
|---|---|---|
| Gesperrte Trades schlechter als der Schnitt (T) | -0,006 R je Trade, p 0,43 | unter 0 und p höchstens 0,05 |
| Paare, in denen die Sperre hilft | 26 von 49 (53 %) | mindestens zwei Drittel |
| Beide Hälften | -0,010 und -0,023 | beide unter 0 |
| Summe der gesperrten Trades | -1.552 R | unter 0 |

Durchgefallen. Die Summe der gesperrten Trades ist nur deshalb negativ, weil die Groß-Box auf Devisen fast jeden Trade
verliert. Je Trade waren die gesperrten nicht schlechter als zufällig gewählte. 2015 bis 2023 (Auskunft) ganz ähnlich,
T -0,010, 55 % der Paare. Bei Williams (nicht im Urteil) wären die gesperrten Trades sogar besser gewesen.

## Gold (gesehen, nur Auskunft)

| Paar | ohne Sperre | mit Sperre | Minus-Monate ohne / mit | schlechtester Monat ohne / mit |
|---|---|---|---|---|
| Groß-Box, Gold (läuft) | +91,2 R | +88,6 R | 17 / 10 | -26,9 / -26,9 |
| Gold-Zonen, Gold (läuft) | +34,2 R | +53,8 R | 17 / 13 | -9,4 / -9,4 |
| 4 Std. + Kanal, Gold | +27,7 R | +27,7 R | 17 / 9 | -2,6 / -1,5 |
| 4-Std.-Ausbruch, Gold | +23,2 R | +11,0 R | 11 / 7 | -1,5 / -1,4 |

2015 bis 2023 war es bei Gold genauso (Groß-Box Gold, gesperrte Trades -86,8 R in 934 Trades, Gold-Zonen -17,3 R in
124). Den schlechtesten Monat fängt die Sperre aber nicht ab. Weil die Zahlen vor dem Siegel gesehen wurden, sind sie
kein Beweis. Ein ehrlicher Beweis geht nur noch nach vorn, als Zählung auf den Trades der laufenden Gold-Bots ohne Geld
und ohne Änderung am Bot. Das braucht eine eigene versiegelte Regeldatei im Repo und Kirons Ja.

Auf einem Konto mit 400 € und 1 % Einsatz je Trade (4 € je R) hätte die Groß-Box Gold in 34 Monaten ohne Sperre rund
365 € gebracht und mit Sperre rund 354 €, bei 10 statt 17 Minus-Monaten.

## Bündel

Kein neues Bündel. Die Unruhe-Sperre ist kein allgemeiner Filter, und die guten Gold-Zahlen sind gesehen. Zusammen
ergeben die Bots auf ihrem eigenen Markt (Groß-Box Gold, Gold-Zonen, Williams, Krypto 4 Std.) bei gleichem Einsatz je
Trade +176 R und weiter 17 Minus-Monate, weil die Groß-Box mit rund 40 Trades im Monat das Ergebnis bestimmt.
