# Nachrichten-Ketten, Ergebnis vom 25.12.2026

Schlagzeilen über die Zeit miteinander zu verbinden bringt kein Geld. Null von 13 versiegelten Prüfungen bestanden. Eine Nachricht kündigt die nächste ein
wenig an, aber der Kurs weiß es dann schon. Auch wie stark ein Markt schwankt, sagen die Nachrichten nicht besser voraus als der VIX und die letzten Tage.

Auftrag von Kiron am 25.12.2026, 13:51 UTC: "Es müssen ja nicht direkte News-Schlagzeilen sein, es könnten ja auch andere Schlagzeilen verbunden über die
Zeit mit bestimmten anderen Schlagzeilen dann noch sein. Also mach da ein bisschen komplexeres System raus". Regeln `VORAB_nachrichten_ketten.yaml`,
versiegelt um 14:26 UTC, bevor Nachrichten und Kurse zusammen angesehen wurden.

## Was gerechnet wurde

- **Nachrichten:** GDELT, eine freie Zählung weltweiter Online-Nachrichten, jeden Tag seit 2014. Daraus 264 Signale (45 Länderpaare je Gespräch, Drohung und
  Tat, 27 Schritte wie Ultimatum, Sanktion oder Waffenruhe, dazu Themen und Ton), für die Ketten zu 32 Geschichten gebündelt. Kein Mensch und kein
  Sprachmodell hat etwas gelesen, darum kann niemand das Ende einer Geschichte gekannt haben.
- **Märkte:** 88 Fonds, Rohstoffe, Währungen und Coins mit Tageskerzen, gehandelt nur die 29 mit kleinem Spread, beim Länder-Verfahren alle Länderfonds.
- **Fünf Verfahren und ihr Mittel**, alle lernen jedes halbe Jahr neu und nur aus der Vergangenheit. 2020 und 2021 lernt und zählt niemand.
- **Zufallsvergleich:** 300 Läufe, in denen dieselben Nachrichten um Monate bis Jahre gegen die Kurse verschoben sind.

## Trades, 01.01.2024 bis 23.12.2026, 10 € Risiko je Trade, nach Kosten

| Verfahren | Trades | Gewinnfaktor | mit 1,5-fachem Spread | Hälften | 2026 | ohne beste Woche | Euro | p allein | p über alle | 2018 bis 2023 ohne Corona |
|---|---|---|---|---|---|---|---|---|---|---|
| Kette, erst A, dann B, 5 Tage | 160 | 0,91 | 0,88 | 1,03 / 0,79 | 0,61 | 0,84 | −55 € | 0,24 | 0,91 | 0,85 |
| jede Schlagzeile mit jeder, 5 Tage | 115 | 0,56 | 0,54 | 0,18 / 0,87 | 0,82 | 0,50 | −213 € | 0,75 | 0,97 | 1,09 |
| erst die nächste Schlagzeile vorhersagen, 5 Tage | 136 | 0,53 | 0,52 | 0,54 / 0,53 | 0,55 | 0,50 | −269 € | 0,86 | 0,97 | 0,85 |
| ähnlichste Tage von früher, 5 Tage | 160 | 0,82 | 0,79 | 0,68 / 0,98 | 1,04 | 0,76 | −97 € | 0,35 | 0,93 | 0,97 |
| Mittel der ersten vier, 5 Tage | 168 | 0,57 | 0,55 | 0,53 / 0,63 | 0,68 | 0,55 | −312 € | 0,93 | 0,97 | 0,87 |
| Kette, erst A, dann B, 20 Tage | 135 | 1,00 | 0,99 | 1,12 / 0,90 | 0,64 | 0,93 | +3 € | 0,07 | 0,45 | 0,64 |
| jede Schlagzeile mit jeder, 20 Tage | 80 | 0,59 | 0,58 | 0,40 / 0,74 | 0,74 | 0,43 | −266 € | 0,66 | 0,97 | 0,91 |
| erst die nächste Schlagzeile vorhersagen, 20 Tage | 102 | 0,93 | 0,91 | 1,06 / 0,89 | 1,07 | 0,75 | −49 € | 0,25 | 0,91 | 0,86 |
| ähnlichste Tage von früher, 20 Tage | 80 | 0,75 | 0,72 | 0,61 / 0,96 | 0,97 | 0,62 | −151 € | 0,58 | 0,97 | 0,74 |
| eigene Nachrichten je Land, 20 Tage | 65 | 0,43 | 0,39 | 0,37 / 0,50 | 0,24 | 0,37 | −360 € | 0,67 | 0,97 | 0,78 |
| Mittel der ersten vier, 20 Tage | 116 | 1,12 | 1,09 | 0,94 / 1,33 | 1,23 | 0,99 | +91 € | 0,04 | 0,33 | 0,67 |

- Verlangt waren 100 Trades, Gewinnfaktor 1,2, alle Teile über 1,0 und p höchstens 0,05 über alle.
- Alle elf Fassungen zusammen: 1.317 Trades, −1.679 €. Ohne Kosten wären es +517 €.
- **Das beste Verfahren brachte 91 € in drei Jahren, und die kommen aus einem einzigen Trade.** Am 17.02.2026 kaufte es Brent-Öl, als der Streit zwischen den USA
  und Iran seit Wochen von allen 32 Geschichten am weitesten über dem Üblichen lag. Elf Tage später begann der Krieg, der Trade brachte 100 €. Ohne ihn stünde es bei −9 €.
  In den Jahren davor verlor dasselbe Verfahren 334 € (140 Trades, 0,67).
- Mit Nachrichten aus der falschen Zeit war die beste von elf Fassungen in 28 von 100 Läufen genauso gut oder besser.

## Kündigt eine Schlagzeile die nächste an?

Ein wenig (nur Nachrichten, ohne Kurse). Wie laut eine Geschichte in den nächsten fünf Tagen wird, erklärt zu 34 % ihr eigener Verlauf. Alle anderen Geschichten zusammen
fügen im Mittel 0,4 Prozentpunkte hinzu, am meisten bei Streit mit Mexiko und Kanada (2,8), Kämpfen (2,7), Sanktionen (2,3) und Öl und Gas (1,9). Von 100
deutlichen Verbindungen aus 2015 bis 2023 zeigten 2024 bis 2026 noch 56 in dieselbe Richtung, und sie waren fünfmal so schwach (p 0,02). Gehalten haben zum
Beispiel Seewege und Blockade vor Öl und Gas, Militärische Drohung vor Öl und Gas, Seewege und Blockade vor Sanktionen und US-Politik vor Zoll und Handel.

## Halten gelernte Ketten zum Kurs?

Kaum. Die 300 deutlichsten Ketten bis Ende 2023 standen für 3,6 % Bewegung in 20 Tagen. Danach waren es noch 1,0 %, und das meiste davon ist die allgemein
steigende Börse. Zieht man sie ab, zeigten 55 von 100 Ketten in die gelernte Richtung, mit verschobenen Nachrichten 51 (p 0,20). Die deutlichsten Ketten sind
auch inhaltlich Unsinn, etwa Krankheit und danach Notenbank für Erdgas. Wer 992 Paare auf 88 Märkten sucht, findet immer etwas.

## Schwankung

| Vorhersage | Fehler kleiner um | mit verschobenen Nachrichten im Mittel | p allein | p über alle |
|---|---|---|---|---|
| nächster Tag | 0,09 % | 0,05 % | 0,33 | 0,93 |
| nächste fünf Tage | 0,03 % | 0,03 % | 0,46 | 0,97 |

Darum wurde der geplante Test, den Einsatz der 15 Bots danach zu richten, wie festgelegt nicht mehr gerechnet.

## Schwache Spur

Ohne Kosten hing die Vorhersage bei drei Fassungen etwas mit dem Kurs zusammen (Korrelation 0,06 bis 0,12, einzeln p 0,02, über alle 0,19 bis 0,33). Das kam nur aus 2024 und
2026 und betraf alle Märkte gemeinsam, nicht die Wahl des Marktes. 2018, 2019, 2022, 2023 und 2025 war nichts da. Zum Handeln reicht das nicht.

## Was andere fanden

- [Calomiris und Mamaysky](https://econpapers.repec.org/RePEc:nbr:nberwo:24430) fanden in 51 Ländern einen Zusammenhang zwischen Nachrichten und späteren Kursen, eher
  über ein Jahr als über einen Monat. Unser Länder-Verfahren mit 20 Tagen fand davon nichts.
- [Caldara und Iacoviello](https://www.matteoiacoviello.com/gpr_files/GPR_PAPER_DEC_2019.pdf) fanden, dass Drohungen mehr bewegen als Taten. Der eine Öl-Trade passt dazu.
- Eine Arbeit vom Dezember 2025 ([StockMem](https://arxiv.org/pdf/2512.02720)) verkettet Ereignisse je Aktie und meldet 57 % Treffer, aber nur für vier Aktien in einem einzigen
  Vierteljahr und ohne Kosten. Eine Arbeit mit [Ereignis-Netzen](https://arxiv.org/html/2504.20058) rechnet ebenfalls ohne Kosten.
- Eine ehrliche Rechnung nach Kosten zu ganzen Schlagzeilen-Ketten haben wir nicht gefunden.

## Geprüft

395 zufällig gewählte Trades mit einem zweiten Programm aus den Rohkursen nachgespielt, keine Abweichung. Die Vorhersage eines halben Jahres mit einer fremden Bibliothek nachgerechnet
(Übereinstimmung 0,9999). Ändert man alle Nachrichten und Kurse ab einem Tag, bleibt jede Vorhersage davor gleich. In der Probe mit erfundenen Kursen fand das Programm
versteckte Zusammenhänge ab einer Korrelation von rund 0,05 bis 0,1, kleinere übersieht es.

## Was daraus folgt

- Kein Bot. Das beste Verfahren liegt zwar nach Kosten im Plus, Regel 14 würde eine Übung also erlauben. Die Empfehlung ist nein, denn der Gewinn hängt an einem Trade und
  in den Jahren davor verlor dasselbe Verfahren mehr, als es seit 2024 gewann.
- Nicht mit anderen Schwellen, Haltezeiten, Fenstern, Paaren oder Märkten auf denselben Jahren neu rechnen. Entscheiden können nur neue Nachrichten.
- Verkettete Nachrichten sind auch kein Grund im Wochenplan. Öl nach einem Kriegsschock übt schon der Bot `oel-schock`.
- Zählungen, Programme, Trades und das Bild liegen im Projektordner `strategie-suche/nachrichten-ketten/`.
