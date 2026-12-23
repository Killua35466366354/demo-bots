# Ergebnis Fenster-Sperre (18.12.2026)

**Nachtrag 23.12.2026: Das Urteil (0 von 4) bleibt, die Zahlen für 11/2024 bis 10/2026 sind andere.** Die Trade-Liste enthielt falsche
Trades. Mit der richtigen Liste bringen die laufenden Bots ohne Sperre 6.295 Trades, +533 R und Gewinnfaktor 1,20 statt 7.740 Trades, +715,4
R und 1,23.

| Summe der gesperrten Trades | veröffentlicht | richtig, laufende Bots | richtig, auch die beendeten (strengste Lesart) |
|---|---|---|---|
| 15 der letzten 20 im Plus | +490,5 R | +363 R | +213 R |
| letzte 20 zusammen im Plus | +167,6 R | +153 R | +9 R |
| letzte 10 zusammen im Plus | +275,4 R | +246 R | +91 R |
| letzte 40 zusammen im Plus | +172,4 R | +133 R | −2 R |

Bei den laufenden Bots kostet weiter jede der vier Sperren Gewinn. 2015 bis 2024 ist nicht neu gerechnet. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V03. Ab hier folgt der alte Text.

Regel `suche/VORAB_fenster_sperre.yaml`, versiegelt am 18.12.2026 um 09:24 UTC (sha256 `b3a8efae159e…`), bevor eine
Zahl dieser Varianten gerechnet wurde. Einmal gerechnet mit `python -m suche.fenster_sperre rechnen`, volles Ergebnis
im Projektordner `bot-rat/2026-12-18-fenster-sperre/ergebnis.json`, Bild `fenster-sperre.png` dort.

**Durchgefallen, 0 von 4.** Jede Sperre hätte 2024 bis 2026 Gewinn gekostet. Die Trades nach einer schwachen Strecke
waren so gut wie die anderen.

Anlass waren Kirons Nachrichten vom 17.12.2026 (21:03 bis 21:08 UTC). Er wollte eine Strategie nur nutzen, wenn ihre
letzten Trades profitabel waren, etwa 15 von 20 im Plus, und ließ Grenze und Fenster frei wählen.

## Urteil 11/2024 bis 10/2026

Gleiche 7.740 Rückblick-Trades der 22 laufenden Bots wie die Verlust-Sperre. Ohne Sperre +715,4 R, Gewinnfaktor 1,23.
In Euro bei 10 € je R.

| Variante | gesperrt | Summe der gesperrten | mit Sperre | Gewinnfaktor | p | Holm | Hälften (gesperrt) |
|---|---|---|---|---|---|---|---|
| 15 der letzten 20 im Plus (Kirons Wortlaut) | 6.472 | +490,5 R (4.905 €) | +224,9 R (2.249 €) | 1,23 auf 1,58 | 0,013 | nein | +197,5 R, +293,1 R |
| letzte 20 zusammen im Plus | 2.881 | +167,6 R (1.676 €) | +547,8 R (5.478 €) | 1,23 auf 1,29 | 0,48 | nein | −7,0 R, +174,6 R |
| letzte 10 zusammen im Plus | 3.254 | +275,4 R (2.754 €) | +439,9 R (4.399 €) | 1,23 auf 1,24 | 0,75 | nein | +106,5 R, +168,9 R |
| letzte 40 zusammen im Plus | 2.528 | +172,4 R (1.724 €) | +543,0 R (5.430 €) | 1,23 auf 1,27 | 0,78 | nein | +49,1 R, +123,3 R |

Eine Sperre hilft nur, wenn die gesperrten Trades zusammen im Minus liegen. Bei allen vier lagen sie im Plus. Der
Gewinnfaktor steigt jedes Mal, weil weniger gehandelt wird, aber die Summe sinkt. Holm über sieben p-Werte (die vier
neuen und die drei der Verlust-Sperre vom 04.12.2026). Probelauf brauchbar (Anteil p höchstens 0,05 bei gemischten
Trades 1 bis 4 %).

Kirons 15 von 20 sperrt fast alles, weil die meisten Bots nur 16 bis 64 % ihrer Trades gewinnen (vor dem Siegel
angesehen und in der Regeldatei genannt). Gold-C/B gewinnt jeden vierten Trade und lebt von seltenen großen Gewinnen.
Ein kleines p heißt hier nur, dass die gesperrten Trades etwas schwächer waren als zufällig gesperrte. Sie waren aber
immer noch +490,5 R wert.

Gold-Bots zusammen (Auskunft, 3.712 Trades): 15 von 20 sperrte 3.105 Trades mit +224,0 R, letzte 20 sperrte 1.466 mit
+69,6 R, letzte 10 sperrte 1.600 mit +105,1 R, letzte 40 sperrte 1.386 mit +102,7 R.

## Zehn Jahre 05/2015 bis 10/2024 (nur Erklärung)

29.130 Trades, zusammen −711,3 R. Hier sparten alle vier Sperren Verluste (15 von 20 −667,8 R gesperrt, letzte 20
−791,3 R, letzte 10 −885,7 R, letzte 40 −1.004,7 R), aber nicht deutlich mehr als zufälliges Auslassen gleich vieler
Trades (p 0,14, 0,40, 0,029 und 0,14). Der Grund ist derselbe wie bei der Verlust-Sperre. Die Bots verloren damals
insgesamt, und wer bei einem Verlierer weniger handelt, verliert weniger. Wenn ein Bot verdient, kostet dieselbe
Sperre Geld.

## Folge

Nichts ändert sich an einem Bot. Vier Einträge im Verworfen-Archiv (`fenster-15-von-20`, `fenster-summe-20`,
`fenster-summe-10`, `fenster-summe-40`) und Lehre 65 "Die letzten Trades sagen den nächsten nicht voraus".
Keine andere Fensterlänge oder Grenze nachrechnen.
