# Angst-Aufschlag beim VIX, zweite Runde Bündel-Schwarm (22.12.2026)

Kirons Wunsch vom 22.12.2026, 02:45 UTC: mehr gute Strategien finden, die einzeln auch nur 1,15 bis 1,2 haben dürfen. Runde 1
hat gezeigt, dass Chart-Regeln vor Kosten bei null liegen. Diese Runde prüft darum eine Prämie mit Grund. Anleger zahlen für
Schutz vor einem Börsensturz, und wer den Schutz verkauft, bekommt meistens den Aufschlag. Regel aus Simon und Campasano,
Journal of Derivatives 2014 (Daten 2007 bis 2011), auf dem VIX-CFD von Capital.com. Regeln, Code und Kurse liegen im
Projektordner `buendel-schwarm/runde2/` (`VORAB_vix_kurve.yaml`, versiegelt 08:25 UTC, `code/vix_kurve.py`). Nur Rückblick,
kein Bot, kein Geld. Runde 1 steht in `suche/ergebnis_buendel_schwarm.md`.

**Ergebnis: 0 von 2 bestanden, und zwar klar.**

| Weg, 01/2024 bis 18.12.2026 | Trades | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Zufall p | Urteil |
|---|---|---|---|---|---|---|---|
| V1 mit Gegengewicht im US500 (wie die Studie) | 101 | 0,44 | 0,36 | 0,29 / 0,59 | 0,50 | 0,57 | durchgefallen |
| V2 nur der VIX-CFD | 101 | 0,77 | 0,68 | 0,70 / 0,85 | 0,78 | 0,48 | durchgefallen |

- **In Euro:** Mit 100 € im VIX je Trade gingen in drei Jahren 81 € verloren (V2), mit Gegengewicht 163 € (V1).
- **2016 bis 2023 (Auskunft, 271 Trades):** 0,52 und 0,86. Die Regel hat also nach der Veröffentlichung nie getragen.
- **Die Kurve sagt nichts über den richtigen Tag.** Blindes Verkaufen an jedem Tag war fast gleich (0,38 und 0,78).
- **Auch ganz ohne Kosten** wäre V2 seit 2024 nur bei 1,02 (2016 bis 2023 1,15), V1 bei 0,74 (nachträglich gerechnet, Auskunft).
  Der Spread von 0,14 Punkten kostet je Trade rund 0,8 %, die Prämie bringt in fünf Tagen weniger.
- **Schlimmster Trade:** minus 30 % in drei Tagen (Verkauf 16.12.2024, Notstop am Tag nach dem Fed-Entscheid).
- **Zusammen mit Williams %R und VIX-Sprung** (Auskunft, jeder Teil gleich schwer, bis 10/2026): Gewinnfaktor je Trade fällt
  von 2,28 auf 1,50 (V2) oder 1,17 (V1), der größte Rückgang wird mehr als dreimal so groß. Der Gleichlauf der Monate war zwar null
  (-0,10 und 0,04), aber ein Teil ohne Vorteil hilft einem Bündel auch dann nicht.

**Gegenprobe der Daten:** Der gerechnete Korb verliert 2017 73 %, 2019 69 % und 2021 73 % und gewinnt 2018 67 %. Das ist das
bekannte Bild der VIX-Fonds. Ein unabhängiger Gutachter hat die Buchung vor dem Siegel mit einem zweiten Programm auf
erfundenen Kursen nachgerechnet.

## Was die zwei guten Teile allein schaffen (Auskunft)

Williams %R und der Tag nach einem VIX-Sprung (US500 und US100) laufen schon als Demo-Bots. Zusammen 3 bis 4 Einstiegstage im
Monat. Fester Anteil vom Konto, so groß, dass der Rückgang in 9 von 10 simulierten Zweijahres-Verläufen unter 20 % bleibt.

| Gerechnet mit den Trades aus | Gewinnfaktor je Tag | Wachstum im Monat | aus 1.000 € nach zwei Jahren |
|---|---|---|---|
| 2024 bis 2026 | 2,32 | 2,6 % | rund 1.840 € |
| 2015 bis 2026 | 1,52 | 1,0 % | rund 1.260 € |
| 2015 bis 2023 | 1,34 | 0,6 % | rund 1.140 € |

Diese zwei wurden ausgewählt, weil sie gut liefen. Die oberste Zeile ist darum zu schön. Mehr geht nur mit mehr Teilen, die
einen echten Vorteil haben, nicht mit mehr Einsatz.
