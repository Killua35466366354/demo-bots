# Alle Tages-Bots neu durchdacht (Zusammenfassung, 11.12.2026)

**Nachtrag 23.12.2026: Die Schlüsse bleiben, einige Zahlen sind falsch.**

- "Etwa 9 % im Monat" aus dem Super-Bündel-Test ist richtig 7,8 % für das Bündel aus 9 Bots, weil die Margin der Scalper zu klein angesetzt
  war (`suche/ergebnis_buendel_max.md`).
- Die Scalper standen in den alten Jahren (2015 bis Oktober 2022) im Sommer auf der falschen Uhr. Richtig hat der Nasdaq 541 Trades mit
  Gewinnfaktor 0,88 und 6 von 8 Jahren im Minus (damals gerechnet 489 mit 0,76 und 7 von 8), der Nikkei 585 mit 0,58 und 8 von 8 (damals 572
  mit 0,48).
- Die Groß-Box und die Gold-Zonen haben mit richtiger Uhr andere Zahlen (`suche/ergebnis_grossbox_spaet.md`,
  `suche/ergebnis_goldzonen_neu.md`). Bei Gold-Zonen brachten die gestrichenen Trades +9 R und +33 R statt +41 R und +37 R.

Quelle: Projektordner `verbesserung/schwarm-2026-12-23/`, B11, B15 und V03. Ab hier folgt der alte Text.

Kirons Auftrag vom 10.12.2026 18:13 UTC: jede tägliche Bot-Strategie von Grund auf neu denken, nur versiegelte Tests.
Plan und Stand je Bot: `bot-rat/2026-12-10-tagesbots/plan.md`.

## Ergebnis in einem Satz

Kein Umbau hat bestanden, es gibt einen Kandidaten (Krypto 4 Std. mit Ausstieg am Gegenkanal) und eine Bau-Änderung
für Januar (Vorhersage-Modell mit dem VIX vom Vorvortag), und nur Williams %R verdient in den alten und in den neuen
Jahren deutlich.

## Bild

`alt_gegen_neu.png` im Projektordner `bot-rat/2026-12-11-zusammenfassung/` zeigt für jeden Bot den Gewinnfaktor in den alten Jahren (grau, nur Auskunft) und von Januar 2024
bis Oktober 2026 (blau, zählt). Der Gewinnfaktor ist Gewinne geteilt durch Verluste. Unter 1,0 verliert ein Bot Geld,
die Hürde für "bestanden" liegt bei 1,2.

## Je Bot

| Bot | Was geprüft wurde | Ergebnis |
|---|---|---|
| Groß-Box Gold | 2 versiegelte Umbauten | 0 von 2, bleibt. Auf 1.000 € wären es 306 € und 65 € statt 325 € gewesen |
| Gold-Zonen | 2 versiegelte Umbauten | 0 von 2, bleibt. Die gestrichenen Trades brachten ab 2024 +41 R und +37 R |
| Gold 4 Std. | nichts Neues zu prüfen (Gold-Matrix, Lehre 57) | bleibt |
| Vorhersage-Modell Indizes | "Modell weiß mehr" und VIX vom Vorvortag | VIX vom Vorvortag hält (+243 € statt +207 € auf 1.000 €). Bau der Gewichte 2027 im Januar per Karte |
| VIX-Sprung | Befund 2015 bis 2023 | nichts mit Aussicht, jeder Filter ließe unter 100 Trades. Bleibt |
| Williams %R | Befund 2015 bis 2023 | hält auch alt (1,49). Lockerere Schwelle, Europa und Haltedauer helfen nicht. Bleibt |
| Krypto 4 Std. | 2 versiegelte Ausstiege | eine Woche halten durchgefallen, Ausstieg am Gegenkanal Kandidat (1.119 € statt 1.070 € auf 1.000 €) |
| Krypto-Bollinger | keine eigene Prüfung | Vorteil vor Kosten, die Kosten fressen ihn. Bleibt |
| 4-Std.-Ausbruch FTSE/Nikkei | Befund 2015 bis 2023 | in 7 von 9 alten Jahren im Minus, kein Ausstieg rettet ihn. Bleibt im Vorwärtstest |
| Scalper US100 und Nikkei | Befund 2015 bis 2022 mit denselben Regeln | in fast jedem alten Jahr im Minus. Die guten Zahlen stammen aus dem Fenster, in dem sie ausgesucht wurden (Lehre 59) |

## Was daraus folgt

1. Die Scalper zählen in Bündel-Rechnungen und auf dem Weg zu echtem Geld nur mit ihren Demo-Trades, nicht mit den
   Zahlen aus dem Auswahl-Fenster.
2. Gold-Zonen, Welt-4h und das Vorhersage-Modell verdienen erst ab 2024. Ihr Demo-Urteil nach 40 Trades bleibt die
   Probe. Wenn sich die Märkte drehen, können sie wieder ins Minus laufen.
3. Für die Hoffnungslinie von 10 bis 20 % im Monat reicht keiner dieser Bots, auch nicht zusammen. Der Super-Bündel-Test
   vom 24.11. zeigte etwa 9 % im Monat als Obergrenze.
4. Karten in der Warteschlange (immer nur eine offen): erst die offene Karte V6, dann Carry, dann "Krypto 4 Std. mit
   Ausstieg am Gegenkanal als Vorwärtstest statt des pausierten Originals". Im Januar die Karte zu den Gewichten 2027
   des Vorhersage-Modells.

Neue Lehren im Archiv: 58 (beim Trendfolgen zählt die Art des Ausstiegs, nicht die Haltezeit) und 59 (das Beste aus
vielen Varianten in zwei Jahren hält außerhalb des Auswahl-Fensters nicht).
