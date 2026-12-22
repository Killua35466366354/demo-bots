# Index-Bot Tag für Tag nachspielen und öfter lernen lassen (22.12.2026)

**Ergebnis: 0 von 2 bestanden.** Wer den Index-Bot jeden Tag neu lernen lässt, verdient 2024 bis Oktober 2026 nicht mehr als mit
dem Lernen einmal im Jahr. Auftrag von Kiron am 22.12.2026 10:29 UTC. Versiegelt um 10:39 UTC (`VORAB_modell_lernt.yaml`,
sha256 98591a93…), danach einmal gerechnet.

## Was gerechnet wurde

Das Vorhersage-Modell geht jeden Handelstag einzeln durch, als wäre er neu. Am Vorabend schätzt es nur aus fertigen Tagen, am
nächsten Tag sieht es den Ausgang und lernt daraus. Regel, Stop, Ausstieg und Kosten sind die des laufenden Bots.

| 01/2024 bis 10/2026 | Trades | Summe | bei 5 € je R | Gewinnfaktor | mit 1,5-fachen Kosten | Hälften | p (geeicht) |
|---|---|---|---|---|---|---|---|
| einmal im Jahr, wie heute | 1.874 | +45,7 R | 229 € | 1,21 | 1,16 | 1,09 und 1,34 | |
| jeden Tag aus allen Tagen davor | 1.869 | +44,1 R | 221 € | 1,20 | 1,15 | 1,08 und 1,35 | 0,81 |
| jeden Tag nur aus den letzten 120 Tagen | 2.855 | +10,2 R | 51 € | 1,03 | 0,99 | 0,92 und 1,16 | 0,86 |

Der echte Bot kann nur an rund 21 von 100 Tagen handeln, weil der VIX vom Vortag sonst zu spät kommt. Auf diesen Tagen lagen das
jährliche und das tägliche Lernen gleichauf (+41,3 R und +41,5 R), die vier Monate bei +11,6 R.

## Warum es nichts bringt

Ein einzelner Tag ändert bei über 12.000 gelernten Zeilen fast nichts. Tägliches und jährliches Lernen entschieden von
September bis 21.12.2026 nur an 24 von 340 Markt-Tagen verschieden. Wer dagegen nur vier Monate kennt, hält
Zufall für ein Muster, handelt anderthalbmal so oft und zahlt mehr Spread.

## Nachspiel September bis 21. Dezember 2026 (nur Auskunft)

- Mit Kursen von HistData bis 13.11. und danach von Yahoo (nur US500, US100 und Nikkei) kamen beim jährlichen Lernen 178 Trades
  und −5,5 R heraus, an den Tagen wie live 49 Trades und +8,2 R.
- 15 echte Trades des Bots liegen auf Tagen mit Kursen. Bei allen 15 traf das Nachspiel dieselbe Entscheidung, die Summe war
  +0,96 R statt echten +1,05 R.
- Die Zahlen für 2027 (gelernt bis 30.10.2026) brachten auf den Tagen seit 02.11., die sie nicht kennen, 82 Trades und
  +2,5 R. Die Zahlen von 2026 brachten dort 88 Trades und +1,6 R. Das sind zu wenige Trades für ein Urteil.

## Was offen bleibt

- In 100 erfundenen Welten ohne Vorteil war der übliche Glücksvergleich fürs tägliche Lernen zu freundlich, weil es
  seltener handelt und Spread spart. Darum ist p hier geeicht.
- Nicht neu testen: eine andere Zahl von Tagen, eine andere Strafe oder eine andere Schwelle auf demselben Zeitraum.

Dateien im Projektordner `bot-rat/2026-12-22-modell-lernt/`: `VORAB_modell_lernt.yaml`, `nachspiel.py`, `daten_bauen.py`,
`ergebnis.json`, `nachspiel_index_bot.jsonl`, `selbsttest_welten.jsonl`, `protokoll.md`. Die Tage zum Lesen mit Erklärung liegen in
`bot-rat/nachspiel-2026-12/`.
