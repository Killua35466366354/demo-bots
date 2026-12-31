# Bessere Zeiten für die Rücksetzer und Noise Nasdaq: 0 von 4 bestanden (31.12.2026)

Kirons Frage vom 26.12.2026, 08:23 UTC. Regeln `suche/VORAB_ruecksetzer_lagen.yaml`, versiegelt vor dem Rechnen, Programm
`suche/ruecksetzer_lagen.py`, Zahlen `suche/ergebnis_ruecksetzer_lagen.json`. Alle Beträge bei 5 € Risiko je Trade, Kosten und
Gebühr über Nacht abgezogen. Ein zweites Programm mit eigenen Tageskerzen kam auf dieselben Zahlen.

Die Zeichen wurden am 26.12.2026 in 294 Trades aus 2015 bis 2018 und 2022 bis 10/2026 gefunden. Hier kommen die Jahre 2019
und 2021 dazu, die vorher niemand nach diesen Lagen angesehen hatte. 2020 bleibt wegen Corona draußen.

| Fassung | ab 2022 gut / schlecht je Kauf | 2019 und 2021 gut / schlecht je Kauf | Zufall so gut | Urteil |
|---|---|---|---|---|
| Rücksetzer nur mehr als 3 % über dem 200-Tage-Schnitt | +0,72 € / −0,88 € | +0,99 € / +2,45 € | 69 von 100 | nein |
| Rücksetzer nur nach höchstens 3 % Rückgang in 5 Tagen | +0,67 € / −0,04 € | +0,70 € / +2,70 € | 98 von 100 | nein |
| Noise Long nur 1 bis 5 % unter dem 60-Tage-Hoch | +1,28 € / +0,10 € | +0,41 € / +0,36 € | 80 von 100 | nein |
| Einsatz doppelt in guter, halb in schlechter Lage | 110 € statt 96 € bei gleichem Rückgang, nötig 119 € | 47 € statt 63 € | 83 von 100 | nein |

„Zufall so gut“ heißt: In so vielen von 100 Läufen mit gemischten Ergebnissen war die beste von 132 (Rücksetzer) oder 146
(Noise) angesehenen Aufteilungen mindestens so stark. Allein betrachtet sahen die Zeichen gut aus (3, 8 und 3 von 100).

**Warum es nicht hält.** Bei den Rücksetzern kehrt sich das Bild in den neuen Jahren um. Die Käufe, die das Zeichen gestrichen
hätte, waren 2019 und 2021 die besten (5 beim ersten und 10 beim zweiten Zeichen, fast alle Gewinner). Ein scharfer Rückgang ist mal eine Gelegenheit und mal
der Anfang eines Absturzes, und vorher sieht beides gleich aus.

**Was hält.** Die drei Bots selbst verdienten auch 2019 und 2021 (84 Trades, 63 €). Ihre Regeln bleiben, wie sie sind.

**Grenze des Tests.** Einen echten Unterschied von 1,50 € je Kauf findet er bei den Rücksetzern nur in 23 bis 30 von 100
Fällen, bei Noise in 94 von 100. Ein kleiner Vorteil kann also übersehen worden sein, belegt ist keiner.

**Nachrichten daneben (Auskunft, keine Regel).** Ab 2022 brachten die 29 Trades in den 24 Stunden nach Fed, Inflation und
Arbeitsmarkt 0,87 € je Trade, die 138 ohne Termin in der Nähe 0,39 €. Die 0,87 € liegen im Bereich des Zufalls.

Folge nach der Regeldatei: Kein Bot ändert sich, kein Zwilling, Eintrag im Archiv. Diese Zeichen, Monate, Wochentage und
Uhrzeiten auf 2015 bis 10/2026 nicht noch einmal rechnen.
