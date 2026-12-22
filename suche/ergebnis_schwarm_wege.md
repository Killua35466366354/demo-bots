# Sieben andere Wege aus der Suche mit zehn Helfern, Ergebnis vom 22.12.2026

Keiner der sieben Wege hat bestanden, auch nicht mit Tracker. Von 21 Fassungen ist keine bestanden und keine ein Kandidat. Darum gibt es dafür
keinen Demo-Bot, und Chart-Trading mit festen Regeln an alten Hochs und Tiefs gilt hier als beantwortet.

Auftrag von Kiron am 22.12.2026 18:12 UTC, wörtlich "Versucht vielleicht eine andere Angehensweise und swarme mal diese Idee mit irgendwie
10 Agenten" und "wenn es gar nicht funktioniert, dann merkt ihr einfach, dass sowas nicht funktioniert". Regeldatei
`suche/VORAB_schwarm_wege.yaml`, Rechnung `suche/schwarm_tracker.py`, die Regeln stehen in `suche/schwarm/`. Versiegelt und committet, bevor ein
Weg mit Kursen ab 2024 gerechnet war. Einmal gerechnet.

## Wie gesucht wurde

Neun Helfer bekamen je eine eigene Sichtweise und nur Kurse bis Ende 2023. Gesucht haben sie auf 2016 bis 2020, geprüft auf 2021 bis 2023. Ein
zehnter las jede Regel Zeile für Zeile und fand in keiner einen Blick in die Zukunft. Sieben Helfer brachten eine feste Regel mit.

| Weg | in einem Satz | Gewinnfaktor Suche 2016 bis 2020 | Probe 2021 bis 2023 |
|---|---|---|---|
| oft getestete Marke | eine schon mehrmals berührte Marke wird wieder berührt, gehandelt wird in Richtung des Durchbruchs | 1,24 | 1,14 |
| Fehlausbruch der Nachbarn | verwandte Märkte brechen gemeinsam aus und fallen zurück | 1,07 | 1,02 |
| nur in der Heimatzeit | Bruch des 20-Tage-Hochs oder -Tiefs, nur in der Haupthandelszeit des Marktes | 1,28 | 0,91 |
| Ausbruch aus der Ruhe | Ausbruch aus einer ruhigen Zone mit Platz bis zum alten Hoch | 1,23 | 0,77 |
| Landkarte der Lagen | das beste von 54 Fächern aus Lage, Trend und Unruhe | 1,13 | 0,82 |
| Falle am Halbjahres-Extrem | Währungen drehen nach einem kurzen Bruch des Halbjahres-Hochs oder -Tiefs | 1,11 | 0,90 |
| lernende Punkte | alle früheren Einstiege bekommen Punkte aus der Vergangenheit, gehandelt werden nur die besten | 0,96 | 1,00 |

Zwei Helfer brachten keine Regel mit.

- **Bilder ansehen.** Gewinner und Verlierer ließen sich am Bild vor dem Kauf nicht unterscheiden. Von 96 Bildern waren 38 richtig geraten, mit
  einer Münze wären es etwa 48.
- **Rangliste.** Der klarste von 19 Märkten bringt vor Kosten weniger, als der Spread kostet.

## Ergebnis Januar 2024 bis Oktober 2026

"früh" und "halb" ist Kirons Tracker (`suche/ergebnis_tracker.md`), scharf nach einem Viertel oder nach der Hälfte des Wegs.

| Weg | Tracker | Trades | im Plus | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | ohne Kosten (Auskunft) | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| oft getestete Marke | ohne | 743 | 48 % | 0,99 | 0,96 | 1,02 / 0,97 | 0,97 | −1 | 22 | 88 % | 1,11 |
| oft getestete Marke | früh | 747 | 56 % | 0,92 | 0,87 | 0,90 / 0,94 | 0,91 | −16 | 13 | 70 % | 1,05 |
| oft getestete Marke | halb | 743 | 49 % | 0,99 | 0,95 | 1,01 / 0,97 | 0,97 | −2 | 23 | 88 % | 1,09 |
| Fehlausbruch der Nachbarn | ohne | 705 | 44 % | 1,05 | 1,01 | 1,02 / 1,09 | 1,08 | 18 | 58 | 98 % | 1,01 |
| Fehlausbruch der Nachbarn | früh | 850 | 66 % | 0,99 | 0,89 | 1,00 / 0,98 | 1,08 | −3 | 37 | 95 % | 0,93 |
| Fehlausbruch der Nachbarn | halb | 745 | 49 % | 0,93 | 0,89 | 0,97 / 0,90 | 0,93 | −24 | 29 | 75 % | 0,99 |
| nur in der Heimatzeit | ohne | 337 | 26 % | 1,27 | 1,25 | 1,35 / 1,21 | 0,95 | 31 | 48 | 95 % | 1,03 |
| nur in der Heimatzeit | früh | 415 | 47 % | 1,20 | 1,15 | 1,29 / 1,12 | 0,95 | 18 | 32 | 92 % | 1,03 |
| nur in der Heimatzeit | halb | 369 | 35 % | 1,13 | 1,09 | 1,34 / 0,95 | 0,93 | 13 | 31 | 80 % | 1,04 |
| Ausbruch aus der Ruhe | ohne | 734 | 45 % | 0,87 | 0,78 | 0,89 / 0,86 | 0,86 | −41 | 17 | 66 % | 1,02 |
| Ausbruch aus der Ruhe | früh | 769 | 59 % | 0,82 | 0,73 | 0,81 / 0,82 | 0,72 | −51 | 13 | 67 % | 0,93 |
| Ausbruch aus der Ruhe | halb | 739 | 49 % | 0,86 | 0,76 | 0,95 / 0,79 | 0,76 | −45 | 17 | 68 % | 0,97 |
| Landkarte der Lagen | ohne | 934 | 51 % | 0,92 | 0,83 | 0,90 / 0,93 | 1,05 | −41 | 21 | 90 % | 0,96 |
| Landkarte der Lagen | früh | 1.134 | 77 % | 0,83 | 0,70 | 0,76 / 0,92 | 1,01 | −43 | 33 | 96 % | 0,82 |
| Landkarte der Lagen | halb | 1.003 | 66 % | 0,86 | 0,76 | 0,86 / 0,87 | 0,95 | −50 | 27 | 90 % | 0,88 |
| Falle am Halbjahres-Extrem | ohne | 200 | 14 % | 0,65 | 0,57 | 0,62 / 0,68 | 1,01 | −70 | −20 | 58 % | 1,01 |
| Falle am Halbjahres-Extrem | früh | 216 | 60 % | 0,60 | 0,50 | 0,70 / 0,53 | 0,56 | −36 | 4 | 66 % | 0,72 |
| Falle am Halbjahres-Extrem | halb | 216 | 45 % | 0,59 | 0,43 | 0,60 / 0,58 | 0,64 | −53 | −2 | 52 % | 0,85 |
| lernende Punkte | ohne | 1.254 | 45 % | 0,96 | 0,93 | 1,03 / 0,89 | 0,92 | −29 | 23 | 87 % | 0,94 |
| lernende Punkte | früh | 1.742 | 74 % | 1,00 | 0,95 | 1,07 / 0,93 | 0,96 | −1 | 50 | 96 % | 0,84 |
| lernende Punkte | halb | 1.511 | 60 % | 0,98 | 0,95 | 1,05 / 0,90 | 0,93 | −14 | 34 | 91 % | 0,91 |

- **Der beste Weg handelt nur in der Heimatzeit** und machte ohne Tracker +31 R. Mit 10 € Risiko je Trade sind das 308 € in 34 Monaten, also 9 €
  im Monat. Er scheitert an 2026 (0,95), schlägt 94,8 statt 95 von 100 verschobenen Läufen (z 1,55 bei nötigen 3) und lag schon 2021 bis 2023
  unter 1. Ohne die fünf besten Trades bleibt ein Gewinnfaktor von 1,04. Fast der ganze Gewinn kommt aus Gold (+22 R) und Silber (+15 R), Käufe
  lagen bei 1,67 und Verkäufe bei 0,47. Das ist vor allem der Anstieg von Gold und Silber.
- Der Fehlausbruch der Nachbarn schlägt 97,8 von 100 verschobenen Läufen. Bei 21 Fassungen ist das kein Beleg (z 1,75), und der Gewinnfaktor
  von 1,05 bleibt weit unter der Hürde von 1,2.
- Der Tracker half keinem Weg belegt. Von 14 Vergleichen liegt keiner über z 1,01, nötig wären 2,91.

## Auskunft

- Ohne jede Kosten liegen 19 von 21 Fassungen im Plus. Ein kleiner Rest ist also da, aber Spread, Rutschen und Übernachtgebühr sind größer.
- Eine Fünf-Minuten-Kerze später gekauft ändert das Bild nicht (0,67 bis 1,30).
- **Gibt es sichere Trades?** Die Lagen mit der höchsten Trefferquote trafen vor 2024 in 94 von 100 Fällen, mit kleinem Ziel und weitem Stop.
  Genau 94 von 100 braucht man dort aber nur, um bei null zu landen. Mit gleich weitem Stop und Ziel trafen die Lagen 48,6 von 100, nötig wären
  52,5.
- **Was gut aussah, hielt nicht.** Vier der sieben Wege lagen 2016 bis 2020 über 1,1 und schon 2021 bis 2023 unter 1.

## Grenzen

- Der Zufallsvergleich ist für diese Wege etwas zu freundlich, weil viele Märkte gemeinsam laufen (z streute auf erfundenen, gemeinsam laufenden
  Kursen 1,26 statt 1). Das hilft den Wegen, und trotzdem besteht keiner.
- Geprüft sind feste Regeln, die ein Programm eindeutig rechnen kann. Ob ein Mensch mit viel Erfahrung mehr sieht, sagt das nicht.

Nicht mit anderen Märkten, Stops, Zeiten, Trackern oder nur einer Richtung neu rechnen.
