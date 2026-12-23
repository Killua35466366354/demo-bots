# Pine-K5-Komitee vom 10.12.2026: Ergebnis

**Nachtrag 23.12.2026: Die Trades dieser Prüfung standen im Sommer auf der falschen Uhr.** Die Kerzen standen im europäischen Sommer eine
Stunde zu spät, der Test handelte dort also zu falschen Stunden. Pine-K5 ohne Eingriff hat von Januar 2024 bis Oktober 2026 mit richtiger
Uhr 3.174 Trades, Gewinnfaktor 1,03 und +45,5 R statt 3.297, 1,01 und +24,6 R. Die zwei Prüfungen selbst (p 0,033 und 0,968) sind nicht neu
gerechnet. Das Urteil (0 von 2) bleibt darum so stehen, e1 lag aber nah an der Grenze und ist mit richtiger Uhr nicht geprüft. Quelle:
Projektordner `verbesserung/schwarm-2026-12-23/`, B14. Ab hier folgt der alte Text.

Versiegelt 22:10 UTC im Projektordner `bot-rat/2026-12-10-pine-komitee/` (VORAB_pine_komitee.yaml sha256 d69a1ac47f16…,
komitee.py e8dc98ec…, protokoll.md). Gegenprobe
in Ordnung (13.124 Trades gleich dem Export, Einzel-Trade gleich Markt.trade). Bild pine_komitee.png.

**Ergebnis: 0 von 2 bestanden.** Pines Einstieg zeigt in 2024 bis 10/2026 kein gesichertes Wissen über die Richtung,
umgedreht auch nicht. Laut Siegel empfiehlt das Komitee darum, Pine-K5 als Regel-Bot zu verwerfen und nur auf Kirons
Wunsch als Hand-Bot weiterlaufen zu lassen.

| Prüfung | Zahl 2024 bis 2026 | p | Holm-Grenze | Urteil |
|---|---|---|---|---|
| e1 Einstieg weiß die Richtung (4 Std., ohne Drift) | +0,075 R je Trade, +246 R über 3.297 Trades | 0,033 | 0,025 | knapp durchgefallen |
| e3 umgedreht (Kurs läuft gegen Pine) | wie oben | 0,968 | 0,05 | durchgefallen |

Auskunft (nicht im Urteil):
- Hälften +0,045 R (p 0,22) und +0,099 R (p 0,049), 2026 +0,079 R (p 0,15), 2015 bis 2023 +0,016 R (p 0,26).
- Pine-K5 2024 bis 2026 nach Kosten +24,6 R (123 € bei 5 € je R, 0,36 % im Monat auf 1.000 €), vor Kosten +259 R.
  Einstiege 1 bis 5 Handelstage später zur selben Uhrzeit mit demselben Ausstieg: im Mittel -125 R nach Kosten,
  +116 R vor Kosten. 2015 bis 2023 Pine -1.433 R, später verschoben -1.598 R. Der Befund des Umbauers "Zufall schneidet
  besser ab" kam vom Verschieben in die Vergangenheit (Selbsttest, Lehre "Zufallsvergleich nie in die Vergangenheit
  schieben").
- Spread je Trade (fester Test-Spread 0,50 $): 0,18 bis 0,22 R 2015 bis 2019, 0,10 bis 0,13 R 2020 bis 2023, 0,10 R
  2024, 0,05 R 2025, 0,03 R 2026. Der Gewinn ab 2025 kommt vor allem aus kleineren Kosten je R, nicht aus einem
  besseren Einstieg.
- Umgedreht mit dem Ausstieg der Gegenseite: Gewinnfaktor 0,78, -466 R (-2.328 €).
- Nicht geprüft: Seiten-Sperre bei -1 R (engere Form von P4, schon durchgefallen), Gegensignal stellt glatt (in der
  Erkundung 6 von 9 Jahren schlechter).

## Kirons Antwort

Kiron am 10.12.2026 um 22:19 UTC, bevor die Karte kam: Die Hand-Strategie zählt nicht zu den Bots. Ist sie profitabel,
wird sie nicht ignoriert, sonst kommt sie auf die Liste der Strategien, die noch besser werden müssen (Einstieg, Take
Profit, Verlauf). Darum gibt es keine Karte. Pine-K5 läuft auf Account 5 unverändert weiter, zählt seit
`suche/VORAB_aufstieg_regel.yaml` nicht in Gruppe und Kombi und steht im Bot-Rat als eigene Zeile "Kirons
Hand-Strategie". Live bis 10.12.2026 22:19 UTC: 89 Trades +17,6 R, davon 20 Hand-Ausstiege +27,8 R und 69 Ausstiege
des Bots −10,2 R. Archiv: `pine-k5-einstieg-weiss-richtung`, `pine-k5-umgedreht`. Keine Nachrechnung mit anderen
Zeitfenstern, Drift-Definitionen oder Haltezeiten.
