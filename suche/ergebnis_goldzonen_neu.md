# Gold-Zonen neu gedacht: Ergebnis (11.12.2026)

**Nachtrag vom 23.12.2026, die Zahlen unten haben im Sommer die falsche Uhr** (siehe `suche/ergebnis_gold_zonen.md`). Mit der richtigen Uhr hat
Gold-Zonen von Januar 2024 bis Oktober 2026 183 Trades, Gewinnfaktor 1,26 und +34,2 R. Ohne junge Zonen (z1) sind es 133 Trades, 1,27 und
+25,2 R, ohne den US-Vormittag (z2) 132 Trades, 1,02 und +1,6 R. Beide Regeln bringen weiter weniger als der Bot selbst, es bleibt bei 0 von 2.
Aus 1.000 € wären mit 5 € Risiko je Trade 1.171 € geworden statt der 1.340 € unten. 2015 bis 2023 ist nicht neu gerechnet.

Versiegelt 08:04 UTC im Projektordner `bot-rat/2026-12-11-goldzonen/` (VORAB_goldzonen_neu.yaml sha256 b4f906773e9a…,
zonen_neu.py 0bc2ec2fbf9b…, protokoll.md). Bild goldzonen_neu.png liegt dort.

Beide Regeln sind durchgefallen, 0 von 2. Gold-Zonen bleibt, wie sie ist.

Mit 5 € Risiko je Trade auf 1.000 € hätte Gold-Zonen von Januar 2024 bis Oktober 2026 so verdient:

| Fassung | Trades | Gewinnfaktor | Summe R | Euro auf 1.000 € | Rendite pro Monat |
|---|---|---|---|---|---|
| Gold-Zonen heute (B_alle) | 182 | 1,51 | +68,0 | 1.340 € | 1,0 % |
| ohne Brüche junger Zonen (z1) | 135 | 1,23 | +23,3 | 1.116 € | 0,34 % |
| ohne Füllungen am US-Vormittag (z2) | 134 | 1,26 | +27,2 | 1.136 € | 0,40 % |

Bild: goldzonen_neu.png in diesem Ordner.

## Was geprüft wurde

Regeln versiegelt am 11.12.2026 um 08:04 UTC (VORAB_goldzonen_neu.yaml, sha256 b4f90677…, Rechner zonen_neu.py
sha256 0bc2ec2f…, beides in protokoll.md), bevor mit Kursen ab 2024 gerechnet wurde. Die Gegenprobe traf die alte
Rechnung genau (182 Trades, 1,51, +68,0 R).

- z1: Bricht eine Zone weniger als 9 fertige 4-Std.-Kerzen (36 Std.) nach ihrer Bestätigung, gibt es keinen Trade.
- z2: Keine Füllung zwischen 8 und 12 Uhr New York (US-Zahlen um 8:30, Börse um 9:30). Die Zone ist dann verbraucht.

Grund war der Befund 2015 bis 2023 (Ordner bot-rat/2026-12-10-tagesbots/gold-zonen/). Dort verloren beide Gruppen in 8
von 9 Jahren, auch vor Kosten (junge Zonen -95,4 R, US-Vormittag -55,8 R).

## Was herauskam

| | z1 junge Zonen | z2 US-Vormittag |
|---|---|---|
| weggefallene Trades ab 2024 | 65 | 69 |
| was sie brachten | +41,2 R (Gewinnfaktor 1,93) | +36,6 R (1,77) |
| Teilmengen-Test p (Holm-Grenze) | 0,80 (0,05) | 0,71 (0,025) |
| Hälfte 1 und 2 | -12,8 R und -28,4 R | -38,6 R und +2,0 R |
| mit 1,5-fachen Kosten | -36,2 R | -35,1 R |
| ohne Kosten (Auskunft) | -65,0 R | -49,7 R |
| Zufallsvergleich echter Ablauf | 55,8 % geschlagen | 65,2 % geschlagen |
| 2015 bis 2023 (Auskunft) | +95,4 R | +55,8 R |

Beide Regeln nehmen ab 2024 gerade die guten Trades weg. Im starken Goldanstieg liefen die schnellen Brüche frischer
Zonen und die Füllungen am US-Vormittag weiter. In den ruhigeren Jahren davor verloren sie.

## Was das heißt

- Gold-Zonen selbst bleibt unter der Hürde: Gewinnfaktor 1,51, aber nur 78,2 % der Zufallsläufe geschlagen (nötig 95 %).
  Zufällige Einstiege im selben Monat mit demselben Stop und Ziel schaffen im Median +41,6 R. Der Gewinn kommt vor
  allem aus dem Goldanstieg. 2015 bis 2023 lag die Regel bei -47,4 R, vor Kosten +29,0 R. Spread (77 R) und
  Übernachtgebühr (39 R) fraßen alles.
- Live: 8 Trades, -6,0 R. Urteil nach 40 Trades wie vorgesehen.
- Lehre 57 im Archiv: Zweimal an einem Tag (Groß-Box und Gold-Zonen) kippte ein Gold-Befund aus 2015 bis 2023 ab 2024.
  Gold-Bots, die vom Trend leben, sind mit Filtern, die Trades streichen, aus dem alten Fenster nicht zu verbessern.
- Archiv: goldzonen-junge-zone und goldzonen-ohne-us-vormittag (233 Einträge, 57 Lehren).

Keine Nachbesserung: keine andere Kerzenzahl, keine andere Uhrzeit, kein anderes Fenster.
