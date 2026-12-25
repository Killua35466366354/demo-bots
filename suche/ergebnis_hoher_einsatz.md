# Muster für besonders hohen Einsatz (25.12.2026)

**0 von 5 Mustern bestanden. Vor dem Kauf ist nicht zu erkennen, welcher Trade viel mehr Einsatz verdient.** Kein Bot ändert
sich. Wie der Einsatz des ganzen Kontos wächst, hat Kiron am selben Abend getrennt davon entschieden (Monatsschritt statt Wochentreppe, 19:06 UTC).

Kirons Auftrag vom 25.12.2026, 18:58 UTC: "ein bestimmtes Muster in verschiedenen Strategien und Trades zu sehen, um einen bestimmten Trade
oder eine bestimmte Trade-Phase mit besonders hohem Einsatz in Prozenten zu machen". Regeldatei `VORAB_hoher_einsatz.yaml` (sha256 e8a3397a…),
versiegelt und committet um 19:10 UTC (970ef4b3), danach einmal gerechnet. Programm `suche/hoher_einsatz.py`, Zahlen in
`ergebnis_hoher_einsatz.json`, Hilfsrechnungen und Bild im Projektordner `strategie-suche/hoher-einsatz-2026-12-25/`.

## So wurde gemessen

16 Bots auf 1.000 €, die vier Gold-Bots mit halbem Einsatz. Beim Muster dreifacher Einsatz, höchstens 3 Prozent des Kontos in einem Trade.
Mehrgewinn ist das Ergebnis minus dasselbe Gesamtrisiko gleichmäßig auf alle Trades verteilt. Gesucht in 9.516 Trades aus 2015 bis 2018 und
2022 bis 2023, geprüft an 5.378 Trades von 01/2024 bis 10/2026. Jede Zahl streng gelesen, die freundliche in Klammern.

| Muster | Trades ab 2024 | R je Trade | alle anderen | Gewinnfaktor | mit 1,5-fachen Kosten | Mehrgewinn im Monat, Lernjahre | Mehrgewinn im Monat ab 2024 | p nach Holm | p gleicher Wochentag |
|---|---|---|---|---|---|---|---|---|---|
| erwacht, 5-Tage-Spanne ab dem 1,5-Fachen von 50 Tagen | 413 | 0,08 (0,09) | 0,14 | 1,22 | 1,18 | +17,0 € | −6,9 € (−7,1) | 1,00 | 0,71 |
| frisch aus der Ruhe, wach, noch nicht gelaufen, enger Stop | 311 | −0,02 (0,02) | 0,14 | 0,98 | 0,93 | +14,8 € | −15,6 € (−13,0) | 1,00 | 0,96 |
| Angst lässt nach, VIX am Vortag um 5 % gefallen | 947 | 0,10 (0,10) | 0,14 | 1,23 | 1,16 | +25,7 € | −4,6 € (−4,7) | 1,00 | 0,59 |
| Strategien einig, mindestens zwei Ideen mehr dafür als dagegen | 868 | 0,15 (0,16) | 0,13 | 1,40 | 1,32 | +10,3 € | +3,0 € (+5,0) | 1,00 | 0,33 |
| drei von fünf Punkten | 782 | 0,06 (0,07) | 0,15 | 1,11 | 1,06 | +25,5 € | −13,2 € (−10,7) | 1,00 | 0,80 |

Der normale Gewinn lag bei 86 € im Monat. Auch zum Üben auf Demo reicht keins, denn bei jedem liegt mindestens eine Hälfte unter null.
"Strategien einig" verlor von 01/2024 bis 05/2025 220 € und gewann danach 316 €.

Enger Stop allein (unter 0,2 Tagesspannen) fiel vor dem Siegel heraus. Seine Kosten-Zahl war 1,3 (Grenze 1), und streng gelesen blieb in den
Lernjahren die Hälfte übrig (0,08 statt 0,15 R).

## Was dahinter steckt

- **Die großen Gewinner stecken wirklich öfter darin, die Verlierer aber auch.** "Drei von fünf" traf ab 2024 14,5 % aller Trades und 22 % der
  besten 5 %, in den Lernjahren 12 und 25 %. Das kommt vom engen Stop, er macht Gewinne und Verlustserien zugleich größer. Im Mittel bleibt nichts übrig.
- **Das Vorzeichen dreht sich.** Bis 2023 verdienten frische Bewegungen mehr als laufende. Seit 2024 verdient Gold gerade in Bewegungen, die schon
  laufen. Wer 2024 auf "früh dabei" gesetzt hätte, hätte die besten Trades klein gehalten.
- **Der echte Ablauf auf dem Konto täuscht.** Aus 1.000 € am 01.01.2025 wurden mit "drei von fünf" 8.567 € statt 7.871 € mit gleichmäßig höherem
  Einsatz. Beginnt man ein Jahr früher, liegt das Muster hinten (19.747 € statt 24.009 €), und ein Fünftel zufällig verschobener Fähnchen ist
  mindestens so gut (p 0,21). Reihenfolge und Kontogrenzen machen diesen Unterschied, nicht das Muster.
- Die Merkmale sahen nie in die Zukunft (`probe`, vier Stichtage, kein alter Trade verändert).
- Nachrichten-Tabelle für "Strategien einig": kein Zusammenhang mit lauten Tagen oder Terminen.

## Was stattdessen trägt, nur Auskunft

Nachlegen ist der eine Moment, in dem ein Trade schon etwas bewiesen hat (`ergebnis_umdrehen_wahl.md`, bestanden am selben Tag). Er war ein halbes R im Minus und
schließt wieder ein Viertel R im Plus. Bei Gold verdient dieser zweite Einsatz in jedem Zeitraum mehr als die übrigen Gold-Trades.

| Zeitraum | Nachlegen auf Gold | andere Gold-Trades | Unterschied |
|---|---|---|---|
| 2015 bis 2018 | 424 Trades, +0,15 R | −0,03 R | +0,18 (t 2,3) |
| 2022 bis 2023 | 258, +0,34 R | +0,07 R | +0,28 (t 1,7) |
| 01/2024 bis 05/2025 | 156, +0,41 R | +0,20 R | +0,21 (t 1,2) |
| 06/2025 bis 10/2026 | 159, +0,35 R | +0,14 R | +0,21 (t 1,2) |

Auf anderen Märkten ist es null (+0,01 R, t 0,3), seit 06/2025 im Minus. Ein Jahr aus 1.000 €, Bots halb so gut wie im Rückblick, gezogen aus den Wochen ab 2022,
Einsatz als Anteil am Konto:

| Zweiter Einsatz auf Gold | schlechtes Zehntel | Mitte | gutes Zehntel | üblicher tiefster Rückgang |
|---|---|---|---|---|
| wie heute | 922 € | 1.281 € | 1.981 € | 252 € |
| doppelt | 910 € | 1.321 € | 2.176 € | 291 € |
| dasselbe Risiko gleichmäßig | 910 € | 1.264 € | 1.988 € | 265 € |
| dreifach | 891 € | 1.369 € | 2.366 € | 331 € |

**Das ist kein blinder Test.** Dass es nur auf Gold klappt, war aus der Prüfung von Nachlegen bekannt, bevor diese Tabelle entstand. Der Gewinn hängt an wenigen Trades,
ohne die zehn besten bleibt in jedem Zeitraum ein Gewinnfaktor zwischen 0,96 und 1,20. Der Übungs-Bot `nachlegen` läuft seit dem 25.12.2026 und zählt Gold und Rest getrennt.
Mehr Einsatz ändert am Beweis nichts, denn gezählt wird in R. Darum bleibt sein Einsatz jetzt gleich.

## Nicht noch einmal rechnen

Unruhe der letzten 5 gegen 50 Tage, Weg der letzten 24 Stunden, Stop-Abstand, VIX-Sprung am Vortag und Zahl gleichgerichteter Ideen als Schalter für den
Einsatz, einzeln oder als Punkte. Ein gelerntes Modell aus denselben Merkmalen hatte schon zwischen 2015 bis 2018 und 2022 bis 2023 keinen Zusammenhang.
