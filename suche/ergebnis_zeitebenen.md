# Zeitebenen-Runde, Ergebnis vom 22.12.2026

4 Stunden, 30, 15 und 5 Minuten zusammen zu lesen und an alten Hochs und Tiefs zu handeln bringt auf neun Märkten keinen Gewinn. Von
zwölf Fassungen ist keine bestanden, alle zwölf verlieren Geld. Darum gibt es dafür keinen Demo-Bot.

Auftrag von Kiron am 22.12.2026 16:58 UTC (mehrere Zeitebenen, alte Hochs, falsche Trades aussortieren, Gewinne früh sichern, manchmal
abwarten, in der Mitte kaufen, "Überleg dir da, was so die schlausten Kaufmethoden sind"). Regeldatei `suche/VORAB_zeitebenen.yaml`,
Rechnung `suche/zeitebenen.py`, versiegelt und committet, bevor ein Trade ausgewertet wurde. Einmal gerechnet.

## Was gerechnet wurde

- Die 4-Std.-Kerzen geben die Richtung und die alten Hochs und Tiefs. 30 und 15 Minuten müssen zustimmen. 5 Minuten geben den
  Zeitpunkt. Verkäufe sind das Spiegelbild.
- **Vier Kaufmethoden:** Ausbruch über das alte Hoch, Rücklauf an das gebrochene Hoch, Mitte der Spanne im Aufwärtstrend und
  Fehlausbruch unter das alte Tief.
- **Drei Ausstiege:** festes Ziel und Stop, früh die Hälfte sichern und den Rest auf Einstand, und am Stop nicht verkaufen, sondern auf
  den Einstiegskurs warten (Notstop beim dreifachen Abstand, höchstens 20 Handelstage).
- US500, US100, DAX, FTSE, Nikkei, Gold, EUR/USD, GBP/USD und USD/JPY zusammen, mit Spread, Rutschen und Übernacht-Gebühr. Holm über
  zwölf. Dazu vier Kontrollen ohne den Blick auf 30 und 15 Minuten.

## Ergebnis 01.01.2024 bis 30.10.2026

| Kaufmethode | Ausstieg | Trades | im Plus | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|---|---|
| Ausbruch | festes Ziel | 1.245 | 34 % | 0,90 | 0,87 | 0,94 / 0,86 | 0,79 | −87 | 32 % | 0,92 |
| Ausbruch | früh sichern | 1.311 | 50 % | 0,91 | 0,88 | 0,95 / 0,88 | 0,82 | −61 | 52 % | 0,91 |
| Ausbruch | abwarten | 999 | 34 % | 0,91 | 0,89 | 0,97 / 0,85 | 0,81 | −61 | 63 % | 0,85 |
| Rücklauf | festes Ziel | 566 | 35 % | 0,83 | 0,81 | 0,80 / 0,86 | 0,85 | −65 | 13 % | 0,81 |
| Rücklauf | früh sichern | 581 | 49 % | 0,84 | 0,82 | 0,83 / 0,86 | 0,83 | −47 | 24 % | 0,83 |
| Rücklauf | abwarten | 482 | 31 % | 0,77 | 0,76 | 0,73 / 0,82 | 0,72 | −83 | 19 % | 0,83 |
| Mitte | festes Ziel | 637 | 52 % | 0,86 | 0,84 | 0,78 / 0,94 | 0,98 | −40 | 39 % | 0,84 |
| Mitte | früh sichern | 691 | 66 % | 0,77 | 0,76 | 0,79 / 0,76 | 0,83 | −50 | 14 % | 0,80 |
| Mitte | abwarten | 517 | 55 % | 0,80 | 0,79 | 0,74 / 0,85 | 1,02 | −55 | 41 % | 0,77 |
| Fehlausbruch | festes Ziel | 343 | 32 % | 0,84 | 0,81 | 0,87 / 0,80 | 0,70 | −40 | 23 % | 0,86 |
| Fehlausbruch | früh sichern | 355 | 45 % | 0,78 | 0,75 | 0,82 / 0,74 | 0,66 | −44 | 14 % | 0,85 |
| Fehlausbruch | abwarten | 327 | 31 % | 0,73 | 0,72 | 0,80 / 0,66 | 0,59 | −72 | 15 % | 0,78 |
| Ausbruch, Kontrolle ohne 30 und 15 Min. | festes Ziel | 1.287 | 34 % | 0,89 | 0,86 | 0,92 / 0,85 | 0,80 | −101 | 27 % | 0,93 |
| Rücklauf, Kontrolle ohne 30 und 15 Min. | festes Ziel | 857 | 37 % | 0,94 | 0,92 | 0,95 / 0,92 | 0,88 | −35 | 60 % | 0,85 |
| Mitte, Kontrolle ohne 30 und 15 Min. | festes Ziel | 1.161 | 51 % | 0,85 | 0,84 | 0,86 / 0,84 | 0,96 | −75 | 28 % | 0,84 |
| Fehlausbruch, Kontrolle ohne 30 und 15 Min. | festes Ziel | 427 | 33 % | 0,86 | 0,83 | 0,88 / 0,85 | 0,77 | −40 | 31 % | 0,88 |

Hürden (suche/VORAB_bewertung_2024_26.yaml): mindestens 100 Trades, Gewinnfaktor ab 1,2, mit 1,5-fachen Kosten ab 1,0, beide Hälften und
2026 über 1,0, mindestens 95 % der verschobenen Läufe geschlagen, Holm und z ab 3. Keine Fassung schafft auch nur den Gewinnfaktor 1,0.

Mit 10 € Risiko je Trade sind das in 34 Monaten zwischen −400 € und −872 €.

## Antworten auf Kirons Fragen

- **Welche Kaufmethode ist die schlauste?** Keine der vier schlägt den Zufall. Am wenigsten je Trade verlor der Ausbruch mit früh
  gesichertem Gewinn (−0,05 R), am meisten der Fehlausbruch mit Abwarten (−0,22 R). Bei den Bots, die schon einen Vorteil haben, ist
  sofort kaufen am besten (`suche/ergebnis_kaufmethoden.md`).
- **Hilft es, mehrere Zeitebenen zu lesen?** Nicht messbar. Je Trade waren es mit gegen ohne 30 und 15 Minuten −0,070 gegen −0,078 R beim
  Ausbruch, −0,115 gegen −0,041 R beim Rücklauf, −0,063 gegen −0,064 R in der Mitte und −0,117 gegen −0,095 R beim Fehlausbruch. Kein
  Unterschied ist belegt (z höchstens 1,04 bei nötigen 2,87). Die kleinen Ebenen sortieren Verlierer und Gewinner etwa gleich oft aus.
- **Hilft es, Gewinne früh zu sichern?** Es erhöht die Trefferquote (Ausbruch 50 statt 34 %, Mitte 66 statt 52 %), aber nicht das
  Ergebnis. Zweimal war es etwas besser, zweimal etwas schlechter, nichts davon belegt (z höchstens 0,48).
- **Hilft es, einen schlechten Trade auszusitzen?** Nein. 1.410 Trades kamen am Stop vorbei. 934 davon (66 %) kamen auf den Einstieg
  zurück, 476 (34 %) liefen in den dreifachen Verlust. Zwei von drei Verlusten sparen und dafür einen dreifachen zahlen ergibt fast genau
  dieselbe Summe. Auf erfundenen Märkten ohne Vorteil kommen ebenfalls rund 66 % zurück, das ist also reine Rechnung und kein Können.
- **In der Mitte kaufen?** Die Trefferquote ist die höchste, aber der Weg zum Ziel ist kürzer als der zum Stop. Unter dem Strich ebenfalls
  Verlust, und nicht besser als zufällige Tage.

## Was sonst auffiel (nur Auskunft)

- Käufe lagen je nach Fassung bei Gewinnfaktor 0,82 bis 1,11, Verkäufe bei 0,48 bis 0,78. Die meisten dieser Märkte
  stiegen seit 2024, das erklärt den Unterschied wahrscheinlich. Der Zufallsvergleich zählt Käufe und Verkäufe zusammen, die Käufe
  allein wurden nicht eigens geprüft.
- 4-Std.-Kerzen, die 1, 2 oder 3 Stunden später beginnen, ändern nichts (0,72 bis 0,93, `ergebnis_zeitebenen_startzeiten.json`).
- 2015 bis 2023 verlor jede Fassung auch (0,77 bis 0,92).
- Der Bot `gold-ausbruch4h` handelt Ausbrüche über alte 4-Std.-Hochs schon auf Gold, mit anderer Regel. Er bleibt davon unberührt. Hier
  kam Gold beim Ausbruch auf 0,96.

## Grenzen

- Der Test sagt etwas über diese Zahlen für Linien, Stop und Ziel, nicht über jede denkbare. Zwölf Fassungen und vier Startzeiten zeigen
  aber alle dasselbe Bild, ein großer Vorteil hätte sich gezeigt.
- Alle Käufe gehen zum Markt in die nächste Fünf-Minuten-Kerze. Es gibt keine nie gefüllten Limit-Orders, die fehlen könnten. Die Regel, bei
  kurzen Kerzen auch zwei und fünf Minuten Verspätung zu rechnen, kam erst nach dem Siegel dazu. Bei durchgefallenen Fassungen ändert sie
  nichts.
- Ein Mensch am Chart kann mehr sehen als diese Regel. Ob Kiron das kann, zeigt nur das Mitschreiben seiner eigenen Entscheidungen, wie bei
  Pine-K5.

## Ein Fehler in der Muster-Runde

Beim Bau fiel auf, dass die Wendepunkte der Chart-Muster-Runde in breiten Kerzen Tief und Hoch zugleich setzten. Die Nachprüfung steht in
`suche/ergebnis_chart_muster_nachpruefung.md`. Das Urteil bleibt gleich.

Nicht mit anderen Linien, Stops, Zielen oder Märkten neu rechnen.
