# Tracker für frühere Ausstiege, Ergebnis vom 22.12.2026

Der Tracker rettet viele Verlierer, nimmt aber den Gewinnern fast genauso viel weg. Von 24 Fassungen ist keine bestanden und keine ein Kandidat.
Darum gibt es dafür keinen Demo-Bot.

Auftrag von Kiron am 22.12.2026 18:38 UTC, wörtlich in Auszügen "früher rausgehst oder statt Longs Short nimmst" und "eventuell einen Tracker
machen könntest, sodass du früher aus den Trades rausgehst, ... wenn sie einmal schon weiter oben waren, dass wenn sie dann wieder runtergehen,
noch ins Take-Profit gehen, bevor sie ins Stop-Loss kommen". Regeldatei `suche/VORAB_tracker.yaml`, Rechnung `suche/schwarm_tracker.py`,
versiegelt und committet, bevor eine Fassung mit echten Kursen gerechnet war. Einmal gerechnet. Einstiege, neun Märkte, Kosten und
Zufallsvergleich kommen aus der Zeitebenen-Runde (`suche/ergebnis_zeitebenen.md`). Weil deren Ergebnis bekannt war, konnte hier jede Fassung
höchstens Kandidat werden.

## Was der Tracker tut

Er merkt sich den besten Gewinn eines Trades. War der Trade weit genug im Plus, liegt der Stop bei der Hälfte dieses besten Gewinns. Er steigt mit
und fällt nie.

- **früh** ist scharf nach einem Viertel des Wegs zum Ziel.
- **halb** ist scharf nach der Hälfte des Wegs.
- **offen** ist wie halb, aber ohne Ziel, damit gute Trades weiterlaufen dürfen.

## Was er tauscht

Alle vier Kaufmethoden zusammen, nur Trades, die es mit und ohne Tracker gibt.

| Tracker | Verlierer besser | dadurch | Gewinner schlechter | dadurch | Summe aller Trades | ohne Tracker |
|---|---|---|---|---|---|---|
| früh | 825 von 1.721 | +1.085 R | 874 von 1.069 | −980 R | −126 R | −232 R |
| halb | 387 von 1.722 | +588 R | 592 von 1.067 | −535 R | −176 R | −232 R |
| offen | 385 von 1.710 | +585 R | 865 von 1.066 | −544 R | −181 R | −232 R |

Mit 10 € Risiko je Trade rettet der frühe Tracker 10.847 € bei den Verlierern und nimmt den Gewinnern 9.802 €. Aus 2.320 € Verlust werden 1.262 €
Verlust. Er macht eine schlechte Regel also kleiner und ruhiger, aber nicht gut.

Umgedreht, also Short statt Long und Long statt Short, macht der Tracker das Ergebnis schlechter.

| Tracker | Verlierer besser | dadurch | Gewinner schlechter | dadurch | Summe aller Trades | ohne Tracker |
|---|---|---|---|---|---|---|
| früh | 635 von 1.091 | +664 R | 1.474 von 1.687 | −698 R | −74 R | −33 R |
| halb | 358 von 1.093 | +395 R | 1.047 von 1.688 | −404 R | −55 R | −33 R |
| offen | 350 von 1.074 | +388 R | 1.430 von 1.659 | −389 R | −42 R | −33 R |

## Ergebnis in Kirons Richtung

| Kaufmethode | Tracker | Trades | im Plus | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | ohne Kosten (Auskunft) | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ausbruch | früh | 1.383 | 65 % | 0,93 | 0,88 | 0,95 / 0,91 | 0,85 | −37 | 26 | 64 % | 0,94 |
| Ausbruch | halb | 1.331 | 49 % | 0,93 | 0,90 | 1,00 / 0,86 | 0,80 | −52 | 18 | 47 % | 0,94 |
| Ausbruch | offen | 1.321 | 49 % | 0,90 | 0,87 | 0,99 / 0,81 | 0,78 | −70 | 9 | 36 % | 0,95 |
| Ausbruch | ohne (Kontrolle) | 1.245 | 34 % | 0,90 | 0,87 | 0,94 / 0,86 | 0,79 | −87 | −9 | 32 % | 0,92 |
| Rücklauf | früh | 605 | 65 % | 0,94 | 0,89 | 0,79 / 1,09 | 0,97 | −14 | 9 | 60 % | 0,90 |
| Rücklauf | halb | 587 | 48 % | 0,89 | 0,88 | 0,86 / 0,92 | 0,89 | −33 | −3 | 34 % | 0,87 |
| Rücklauf | offen | 586 | 48 % | 0,86 | 0,85 | 0,89 / 0,83 | 0,85 | −43 | −10 | 24 % | 0,93 |
| Rücklauf | ohne (Kontrolle) | 566 | 35 % | 0,83 | 0,81 | 0,80 / 0,86 | 0,85 | −65 | −28 | 13 % | 0,81 |
| Mitte | früh | 718 | 75 % | 0,64 | 0,59 | 0,78 / 0,54 | 0,62 | −59 | −34 | 1 % | 0,76 |
| Mitte | halb | 693 | 66 % | 0,77 | 0,74 | 0,80 / 0,75 | 0,83 | −51 | −30 | 12 % | 0,79 |
| Mitte | offen | 691 | 66 % | 0,82 | 0,79 | 0,81 / 0,84 | 0,96 | −39 | −19 | 25 % | 0,84 |
| Mitte | ohne (Kontrolle) | 637 | 52 % | 0,86 | 0,84 | 0,78 / 0,94 | 0,98 | −40 | −18 | 39 % | 0,84 |
| Fehlausbruch | früh | 366 | 66 % | 0,87 | 0,83 | 0,91 / 0,83 | 0,76 | −17 | −6 | 48 % | 0,90 |
| Fehlausbruch | halb | 357 | 46 % | 0,81 | 0,77 | 0,86 / 0,75 | 0,71 | −39 | −18 | 15 % | 0,88 |
| Fehlausbruch | offen | 356 | 46 % | 0,86 | 0,81 | 0,93 / 0,79 | 0,66 | −28 | −8 | 31 % | 0,90 |
| Fehlausbruch | ohne (Kontrolle) | 343 | 32 % | 0,84 | 0,81 | 0,87 / 0,80 | 0,70 | −40 | −17 | 23 % | 0,86 |

## Ergebnis umgedreht

| Kaufmethode | Tracker | Trades | im Plus | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | ohne Kosten (Auskunft) | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ausbruch | früh | 1.367 | 84 % | 0,78 | 0,75 | 0,81 / 0,76 | 0,84 | −41 | −14 | 26 % | 0,65 |
| Ausbruch | halb | 1.332 | 76 % | 0,83 | 0,80 | 0,84 / 0,82 | 0,89 | −52 | −22 | 24 % | 0,76 |
| Ausbruch | offen | 1.299 | 76 % | 0,84 | 0,81 | 0,87 / 0,81 | 0,88 | −47 | −12 | 30 % | 0,79 |
| Ausbruch | ohne (Kontrolle) | 1.240 | 64 % | 0,92 | 0,90 | 0,90 / 0,95 | 1,03 | −32 | −1 | 71 % | 0,86 |
| Rücklauf | früh | 599 | 83 % | 0,71 | 0,67 | 0,82 / 0,63 | 0,56 | −24 | −11 | 12 % | 0,71 |
| Rücklauf | halb | 590 | 77 % | 0,92 | 0,89 | 1,01 / 0,85 | 0,87 | −9 | 1 | 67 % | 0,90 |
| Rücklauf | offen | 580 | 76 % | 0,93 | 0,89 | 1,10 / 0,78 | 0,82 | −9 | 4 | 65 % | 0,88 |
| Rücklauf | ohne (Kontrolle) | 566 | 64 % | 1,01 | 0,99 | 1,05 / 0,98 | 0,98 | 2 | 14 | 90 % | 0,98 |
| Mitte | früh | 714 | 75 % | 1,02 | 0,99 | 1,03 / 1,01 | 0,94 | 4 | 30 | 90 % | 0,96 |
| Mitte | halb | 675 | 61 % | 1,05 | 1,02 | 0,97 / 1,12 | 1,05 | 13 | 40 | 92 % | 0,95 |
| Mitte | offen | 673 | 61 % | 1,04 | 0,99 | 0,95 / 1,13 | 1,02 | 11 | 41 | 87 % | 0,91 |
| Mitte | ohne (Kontrolle) | 636 | 47 % | 0,99 | 0,98 | 1,06 / 0,94 | 0,90 | −2 | 31 | 76 % | 0,94 |
| Fehlausbruch | früh | 363 | 84 % | 0,77 | 0,69 | 0,69 / 0,88 | 1,28 | −13 | −7 | 25 % | 0,68 |
| Fehlausbruch | halb | 358 | 79 % | 0,92 | 0,88 | 0,81 / 1,08 | 1,37 | −6 | 0 | 63 % | 0,81 |
| Fehlausbruch | offen | 357 | 79 % | 1,03 | 0,99 | 0,98 / 1,10 | 1,50 | 2 | 10 | 83 % | 0,86 |
| Fehlausbruch | ohne (Kontrolle) | 342 | 68 % | 1,00 | 0,98 | 0,95 / 1,05 | 1,22 | 0 | 7 | 81 % | 0,91 |

- Die beste Fassung (Mitte umgedreht, halb) machte +12,9 R. Mit 10 € Risiko je Trade sind das 129 € in 34 Monaten, also 4 € im Monat. Vor 2024
  verlor auch sie (0,95).
- Keine Fassung schlägt 95 von 100 verschobenen Läufen (höchstens 92).
- Die Trefferquote steigt stark, beim Ausbruch von 34 auf 65 %. Der Gewinnfaktor bleibt trotzdem unter 1, weil die Gewinne kleiner werden.
- Kein Unterschied zwischen mit und ohne Tracker ist belegt (z höchstens 1,43 bei nötigen 3,08).

## Auskunft

- **Short statt Long.** In 31 von 32 Fassungen, die Kontrollen mitgezählt, lagen die Verkäufe unter 1, und in allen 32 waren sie schlechter als die
  Käufe. Die meisten dieser Märkte stiegen seit 2024. Nur die Käufe auszuwählen wäre eine Auswahl nach dem Ergebnis.
- Eine Fünf-Minuten-Kerze später gekauft ändert das Bild nicht (0,66 bis 1,05).

## Grenzen

- R ist bei den umgedrehten Fassungen der alte Ziel-Abstand, der meist doppelt so groß ist. Darum sehen ihre Verluste kleiner aus.
- Gerechnet ist der Tracker für diese Einstiege. Für laufende Bots gibt es eigene Prüfungen mit demselben Bild, zum Beispiel Gold C/B (höchstens
  einen Teil des besten Gewinns zurückgeben, vier Fassungen, alle schlechter), Pine-K5 (Stop auf Einstand, +47 R statt +92 R) und die Rettung am
  Einstand bei sechs anderen Bots (`suche/VERWORFEN.md`).
- Die Regeldatei hat zwei Siegel-Zeilen. Beim ersten Siegel fehlten zwei Texte, sie wurden ergänzt, bevor gerechnet oder committet war. Die Regeln
  blieben gleich.

Nicht mit anderer Grenze, anderem Anteil, anderen Märkten oder nur einer Richtung neu rechnen.
