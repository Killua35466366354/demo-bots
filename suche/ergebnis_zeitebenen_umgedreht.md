# Zeitebenen-Runde umgedreht und mit früheren Zielen, Ergebnis vom 22.12.2026

Umdrehen spart viel Verlust, bringt aber keinen Gewinn, und frühere Gewinnziele bleiben im Minus. Von 24 Fassungen ist keine bestanden.
Darum gibt es dafür keinen Demo-Bot.

Auftrag von Kiron am 22.12.2026 17:49 UTC, wörtlich "kann man die trades nicht reversen also stoploss, und take profit drehen,..." und
"oder bessere take profits, früher,...". Regeldatei `suche/VORAB_zeitebenen_umgedreht.yaml`, Rechnung `suche/zeitebenen_umgedreht.py`,
versiegelt und committet, bevor eine Fassung mit echten Kursen gerechnet war. Einmal gerechnet. Einstiege, neun Märkte, Kosten und
Zufallsvergleich kommen aus der Zeitebenen-Runde (`suche/ergebnis_zeitebenen.md`). Weil deren Ergebnis schon bekannt war, konnte hier jede
Fassung höchstens Kandidat werden.

## Umgedreht

Derselbe Zeitpunkt, die andere Richtung. Der alte Stop ist das Ziel, das alte Ziel der Stop. Aus "abwarten" wird "am Ziel laufen lassen, Stop
auf Einstand", aus "früh sichern" wird "früh die Hälfte mit Verlust schließen".

| Kaufmethode | aus Ausstieg | Trades | im Plus | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | ohne Kosten (Auskunft) | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ausbruch | festes Ziel | 1.240 | 64 % | 0,92 | 0,90 | 0,90 / 0,95 | 1,03 | −32 | −1 | 71 % | 0,86 |
| Ausbruch | früh sichern | 1.310 | 49 % | 0,89 | 0,86 | 0,87 / 0,92 | 1,00 | −37 | −10 | 60 % | 0,83 |
| Ausbruch | abwarten | 997 | 21 % | 0,82 | 0,80 | 0,81 / 0,84 | 0,89 | −64 | −21 | 35 % | 0,87 |
| Rücklauf | festes Ziel | 566 | 64 % | 1,01 | 0,99 | 1,05 / 0,98 | 0,98 | 2 | 14 | 90 % | 0,98 |
| Rücklauf | früh sichern | 582 | 51 % | 0,98 | 0,95 | 1,01 / 0,94 | 0,98 | −4 | 6 | 86 % | 0,92 |
| Rücklauf | abwarten | 483 | 24 % | 0,99 | 0,96 | 1,05 / 0,94 | 1,07 | −1 | 18 | 85 % | 0,85 |
| Mitte | festes Ziel | 636 | 47 % | 0,99 | 0,98 | 1,06 / 0,94 | 0,90 | −2 | 31 | 76 % | 0,94 |
| Mitte | früh sichern | 693 | 33 % | 1,05 | 1,01 | 1,01 / 1,10 | 0,99 | 14 | 39 | 93 % | 0,91 |
| Mitte | abwarten | 517 | 20 % | 0,98 | 0,98 | 0,96 / 0,99 | 0,88 | −7 | 38 | 65 % | 0,94 |
| Fehlausbruch | festes Ziel | 342 | 68 % | 1,00 | 0,98 | 0,95 / 1,05 | 1,22 | 0 | 7 | 81 % | 0,91 |
| Fehlausbruch | früh sichern | 355 | 54 % | 1,04 | 1,01 | 0,96 / 1,14 | 1,28 | 3 | 10 | 91 % | 0,89 |
| Fehlausbruch | abwarten | 327 | 26 % | 1,06 | 1,04 | 0,90 / 1,25 | 1,44 | 7 | 20 | 88 % | 0,98 |

- 5 von 12 Fassungen liegen bei null oder knapp darüber, die beste (Mitte, aus früh sichern) bei +13,6 R. Mit 10 € Risiko je Trade sind das
  136 € in 34 Monaten, also 4 € im Monat. 2026 (0,99) und vor 2024 (0,91) verlor auch sie.
- Vor den Kosten ist ein kleiner Rest da. Die vier umgedrehten Fassungen mit festem Ziel machen ohne Kosten zusammen +51 R und mit Kosten
  −33 R bei 2.784 Trades. Den Unterschied nehmen Spread, Rutschen und Gebühren, denn die zahlt auch die Gegenrichtung.
- Keine schlägt 95 von 100 verschobenen Läufen (höchstens 93). Selbst ohne Holm wäre nichts übrig.

## Früheres Ziel

Dieselben Käufe und Stops wie "festes Ziel", nur das Ziel liegt näher.

| Kaufmethode | Ziel | Trades | im Plus | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | ohne Kosten (Auskunft) | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ausbruch | drei Viertel | 1.291 | 41 % | 0,92 | 0,90 | 0,99 / 0,87 | 0,78 | −61 | 10 | 52 % | 0,92 |
| Ausbruch | Hälfte | 1.349 | 50 % | 0,91 | 0,88 | 0,97 / 0,85 | 0,79 | −64 | −6 | 44 % | 0,92 |
| Ausbruch | ein Viertel | 1.390 | 66 % | 0,89 | 0,85 | 0,91 / 0,87 | 0,82 | −54 | −9 | 51 % | 0,93 |
| Ausbruch | wie bisher (Kontrolle) | 1.245 | 34 % | 0,90 | 0,87 | 0,94 / 0,86 | 0,79 | −87 | −9 | 32 % | 0,92 |
| Rücklauf | drei Viertel | 579 | 40 % | 0,87 | 0,85 | 0,87 / 0,87 | 0,90 | −46 | −18 | 25 % | 0,88 |
| Rücklauf | Hälfte | 594 | 49 % | 0,88 | 0,86 | 0,87 / 0,89 | 0,85 | −38 | −10 | 30 % | 0,85 |
| Rücklauf | ein Viertel | 606 | 66 % | 0,88 | 0,86 | 0,79 / 0,98 | 0,83 | −25 | −3 | 42 % | 0,87 |
| Rücklauf | wie bisher (Kontrolle) | 566 | 35 % | 0,83 | 0,81 | 0,80 / 0,86 | 0,85 | −65 | −28 | 13 % | 0,81 |
| Mitte | drei Viertel | 664 | 58 % | 0,81 | 0,80 | 0,78 / 0,84 | 0,87 | −51 | −30 | 19 % | 0,81 |
| Mitte | Hälfte | 694 | 66 % | 0,78 | 0,76 | 0,82 / 0,74 | 0,84 | −49 | −32 | 12 % | 0,80 |
| Mitte | ein Viertel | 718 | 78 % | 0,69 | 0,66 | 0,89 / 0,56 | 0,64 | −47 | −31 | 3 % | 0,76 |
| Mitte | wie bisher (Kontrolle) | 637 | 52 % | 0,86 | 0,84 | 0,78 / 0,94 | 0,98 | −40 | −18 | 39 % | 0,84 |
| Fehlausbruch | drei Viertel | 350 | 38 % | 0,85 | 0,80 | 0,88 / 0,82 | 0,78 | −34 | −16 | 28 % | 0,85 |
| Fehlausbruch | Hälfte | 360 | 46 % | 0,78 | 0,75 | 0,82 / 0,74 | 0,70 | −44 | −29 | 11 % | 0,83 |
| Fehlausbruch | ein Viertel | 366 | 66 % | 0,91 | 0,88 | 0,90 / 0,92 | 0,90 | −12 | −1 | 61 % | 0,84 |
| Fehlausbruch | wie bisher (Kontrolle) | 343 | 32 % | 0,84 | 0,81 | 0,87 / 0,80 | 0,70 | −40 | −17 | 23 % | 0,86 |

- Die Trefferquote steigt bis auf 78 %, die Gewinne werden aber im selben Maß kleiner. Alle zwölf bleiben im Minus, zwischen −12 und −64 R.
- Beim Ausbruch und beim Rücklauf war der Verlust mit jedem früheren Ziel kleiner, in der Mitte mit jedem größer, beim Fehlausbruch mal so
  und mal so. Kein Unterschied ist belegt (z höchstens 1,20 bei nötigen 2,87).

## Auskunft

- Eine Fünf-Minuten-Kerze später gekauft ändert das Bild nicht (umgedreht 0,85 bis 1,03, früheres Ziel 0,71 bis 0,95).
- 4-Std.-Kerzen, die 1, 2 oder 3 Stunden später beginnen, auch nicht (umgedreht 0,86 bis 1,04). Die beste Fassung fällt dort von 1,05 auf
  0,97 bis 0,99.
- Umgedrehte Käufe lagen bei 1,09 bis 1,56, umgedrehte Verkäufe bei 0,64 bis 0,99. Umgedrehte Käufe steigen in einem Abwärtstrend ein, und die
  meisten dieser Märkte stiegen seit 2024. Nur die Käufe auszuwählen wäre eine Auswahl nach dem Ergebnis.

## Grenzen

- R ist bei den umgedrehten Fassungen der alte Ziel-Abstand, der meist doppelt so groß ist. Mit gleichem Risiko in Euro ist ein umgedrehter Trade
  darum halb so groß wie das Original. Auch deshalb sehen die Verluste kleiner aus. Der Gewinnfaktor hängt davon nicht ab.
- Alle Zahlen kommen von denselben Kursen wie die erste Runde.

Nicht mit anderen Zielen, Stops, Märkten oder nur einer Richtung neu rechnen.
