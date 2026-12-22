# Alle Demo-Bots lernen nach jedem Trade (22.12.2026)

**Ergebnis: 0 von 2 bestanden.** Ein Einsatz, der je Bot nach jedem Trade dazulernt, verdient 2024 bis Oktober 2026 weniger als der
feste Einsatz von heute. Auftrag von Kiron am 22.12.2026 10:31 UTC ("und das bei den ganzen Strategien sozusagen"). Versiegelt um
10:39 UTC (`VORAB_alle_bots_lernen.yaml`, sha256 55f370f2…), danach einmal gerechnet.

## Was gerechnet wurde

Vor jedem Trade schaut der Lerner, was dieser Bot in seinen fertigen Trades im Schnitt verdient hat. War es gut, setzt er bis zum
1,5-fachen ein, war es schlecht, nur die Hälfte. Im Schnitt riskiert er genauso viel wie heute. Dabei waren 18 Bots, ohne den Hand-Bot
Pine-K5 und ohne die beendeten Bots.

| 01/2024 bis 10/2026, 6.887 Trades | Summe | bei 5 € je R | Gewinnfaktor | Hälften | tiefstes Tal | p (geeicht) |
|---|---|---|---|---|---|---|
| fester Einsatz, wie heute | +537,1 R | 2.685 € | 1,23 | +305 R und +232 R | 84 R | |
| lernt aus allen Trades davor | +485,7 R | 2.429 € | 1,20 | +254 R und +232 R | 79 R | 0,93 |
| lernt aus den letzten 120 Tagen | +514,6 R | 2.573 € | 1,21 | +326 R und +188 R | 60 R | 0,69 |

Die Summen sind zu schön, weil mehrere Bots in genau diesem Zeitraum ausgesucht wurden. Für den Vergleich der drei Wege ist das
fair, als Erwartung für morgen taugt es nicht.

## Warum es nichts bringt

Was ein Bot bisher verdient hat, sagt wenig darüber, was er als Nächstes verdient. Der Gold-Bot C/B und der Scalper Nasdaq hatten vor
2024 schlechte Jahre. Der Lerner gab ihnen darum rund den halben Einsatz, als sie gut liefen, und verschenkte so zusammen
61 R. Beim Lernen aus vier Monaten kosteten die Groß-Box (28 R) und Bollinger Krypto (14 R) am meisten, weil der Einsatz nach guten
Wochen stieg und danach schlechtere kamen. Der Selbsttest vor dem Siegel zeigt, dass der Lerner einen
echten Unterschied finden kann. Wären ein Drittel der Bots um 0,10 R je Trade besser und ein Drittel schlechter, hätte ihn das Lernen aus
allen Trades gefunden (p 0,002). Das Lernen aus vier Monaten hätte ihn nicht gefunden (p 0,43), vier Monate sind dafür zu kurz.

## Nachspiel September bis 21. Dezember 2026 (nur Auskunft)

September und Oktober sind nachgespielt, danach zählen die echten Demo-Trades. 558 Trades brachten bei festem Einsatz +25,6 R, also
128 € bei 5 € je Trade. Mit Lernen aus allen Trades wären es 190 €, mit Lernen aus vier Monaten 117 € gewesen. Das bessere Ergebnis der
ersten Fassung steht gegen ihren Rückstand über fast drei Jahre und ändert das Urteil nicht.

## Was offen bleibt

- Das kleinere Tal beim Lernen aus vier Monaten (60 statt 84 R) ist eine Beobachtung nach dem Ergebnis und kein neuer Test.
- Nicht neu testen: andere Steigung, andere Grenzen, anderes Vorwissen oder eine andere Zahl von Tagen auf demselben Zeitraum.
- Der Wechsel zu den besten Bots des Monats zählt unabhängig davon ab Januar 2027 vorwärts.

Dateien im Projektordner `bot-rat/2026-12-22-alle-bots-lernen/`: `VORAB_alle_bots_lernen.yaml`, `alle_bots.py`, `ergebnis.json`,
`film_roh.jsonl`, `welten.json`, `selbsttest.json`, `protokoll.md`. Alle 861 Trades mit Erklärung liegen in
`bot-rat/nachspiel-2026-12/trades_alle_bots.jsonl`.
