# Kaufmethoden der laufenden Bots (22.12.2026)

**Nachtrag 23.12.2026: Eine Zahl unter der Rechnung passt nicht zum Bot von heute.** Der Gold-Bot C/B steht in dieser Rechnung mit seiner
alten Grenze (nur Signale mit Stop bis 22,34 $): 188 Trades und +50,1 R seit 2024. Seit dem 11.11.2026 handelt er auch die anderen Signale
mit kleinerer Größe, das wären 209 Trades und +39,5 R. Die Summe aller zwölf Bots bei "sofort kaufen" wäre damit rund 306 R statt 316,7 R.
Die sechs Vergleiche sind nicht neu gerechnet. Ihr Abstand (−47 bis −172 R) ist viel größer als dieser Unterschied, das Urteil (0 von 6)
bleibt. Quelle: Projektordner `verbesserung/schwarm-2026-12-23/`, B12. Ab hier folgt der alte Text.

**Ergebnis: 0 von 6 bestanden. Sofort kaufen, so wie die Bots es heute tun, bringt am meisten.** Auftrag von Kiron am 22.12.2026
16:58 UTC ("Überleg dir da, was so die schlausten Kaufmethoden sind"). Versiegelt um 17:20 UTC (`suche/VORAB_kaufmethoden.yaml`,
sha256 417f0f47…), danach einmal gerechnet.

## Was gerechnet wurde

Zwölf Regel-Bots, 5.979 Signale von Januar 2024 bis Oktober 2026. Signal, Stop, Ziel, Ausstiegszeit und Stückzahl bleiben gleich, nur
der Kauf ändert sich. Ein Signal ohne Kauf zählt null. Wie weit eine Methode wartet, stand je Bot vorher fest, allein aus Kursen vor
2024.

| alle zwölf Bots zusammen, 34 Monate | Summe | bei 5 € je R im Monat |
|---|---|---|
| sofort kaufen, wie heute | +316,7 R | 46,6 € |
| erst kaufen, wenn der Kurs die Richtung bestätigt | +190,4 R | 28,0 € |
| etwas günstiger kaufen (Limit, höchstens 0,25 R) | +91,7 R | 13,5 € |
| in der Mitte kaufen (Limit, höchstens 0,5 R) | −14,3 R | −2,1 € |

| Gruppe und Methode | Unterschied | je Monat | Gewinnfaktor vorher und nachher | p | Bots besser |
|---|---|---|---|---|---|
| Trend, etwas günstiger | −92,8 R | −13,65 € | 1,18 und 1,11 | 0,99 | 1 von 6 |
| Trend, in der Mitte | −159,0 R | −23,38 € | 1,18 und 1,03 | 0,99 | 0 von 6 |
| Trend, erst bestätigen | −78,8 R | −11,58 € | 1,18 und 1,12 | 1,00 | 1 von 6 |
| Rücksetzer, etwas günstiger | −132,2 R | −19,44 € | 1,15 und 1,02 | 1,00 | 1 von 6 |
| Rücksetzer, in der Mitte | −172,0 R | −25,30 € | 1,15 und 0,94 | 1,00 | 0 von 6 |
| Rücksetzer, erst bestätigen | −47,5 R | −6,99 € | 1,15 und 1,12 | 0,97 | 0 von 6 |

Halb sofort und halb per Limit ist genau der halbe Verlust der Limit-Methode, also auch schlechter. Die Summen selbst sind zu schön,
weil mehrere Bots in diesem Zeitraum ausgesucht wurden. Für den Vergleich der Methoden ist das fair, als Erwartung für morgen nicht.

## Warum günstiger kaufen verliert

Die besten Trades laufen sofort los. Bei "etwas günstiger" werden 23 von 100 Signalen nie gefüllt, und 96 von 100 dieser verpassten
Trades waren Gewinner, im Schnitt +0,72 R oder 3,60 €. Gefüllt werden dafür alle Verlierer, denn wer in den Stop läuft, kommt immer am
günstigeren Preis vorbei. Der Rabatt ist kleiner als dieser Schaden.

"Erst bestätigen" lässt 22 von 100 Signalen aus, und das sind wirklich meist Verlierer (im Schnitt −0,59 R). Alle anderen Trades
zahlen aber einen schlechteren Preis, und das kostet mehr, als die gesparten Verlierer bringen.

## Je Bot (nur Auskunft, Unterschied seit 2024 in R)

| Bot | etwas günstiger | in der Mitte | erst bestätigen |
|---|---|---|---|
| Gold 4-Std.-Ausbruch | −11,8 | −15,2 | −5,4 |
| Gold-C/B | +0,1 | −29,0 | −13,7 |
| Groß-Box | −59,1 | −78,9 | −50,2 |
| 4-Std.-Ausbruch Krypto | −7,4 | −14,6 | +0,8 |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei | −13,3 | −19,6 | −8,8 |
| Noise Nasdaq | −1,3 | −1,6 | −1,5 |
| Rücksetzer US500 | −2,7 | −4,9 | −4,7 |
| Rücksetzer US100 | −2,1 | −2,4 | −4,2 |
| Williams %R | −3,7 | −8,4 | −6,8 |
| Bollinger Krypto | −105,2 | −121,1 | −17,4 |
| Vorhersage-Modell Indizes | −19,1 | −29,7 | −12,0 |
| VIX-Sprung | +0,5 | −5,6 | −2,4 |

Die Scalper zählen nicht mit (Lehre 59). Auch dort war Warten meist schlechter (Nasdaq −11,9, −8,4 und +1,9 R, DAX −40,1, −81,6 und
−13,8 R).

## Ein Fehler, den ich nach der Rechnung gefunden habe

Der Weg der Groß-Box wurde mit dem heutigen Spread in Dollar gerechnet, ihr eigener Code nimmt aber einen Anteil vom Preis. In den Jahren
vor 2024 ist das viel zu teuer, darum sind ihre Zahlen vor 2024 in `ergebnis.json` nicht brauchbar. Mit ihrem eigenen Spread sind alle
drei Methoden seit 2024 immer noch schlechter (−50,1, −59,3 und −21,8 R). Alle zwölf Bots zusammen kämen dann auf 14,8 €, 0,8 € und 32,2 €
im Monat statt 46,6 €. Das Urteil bleibt gleich.

## Kaufen die Demo-Bots schnell genug? (nur Auskunft, kein Test)

Berichtigt am 23.12.2026. Die erste Fassung vom 22.12.2026 war falsch gerechnet. Sie verschob nur den Kaufkurs und ließ Stop, Ziel und
Ausstieg beim alten Trade stehen. Mehrere Bots messen den Stop aber vom späteren Kaufkurs. Dazu fielen bei den Scalpern Trades heraus, die
schon in der ersten Viertelstunde am Stop endeten. Gefunden hat es die große Prüfung vom 23.12.2026 (Projektordner
`verbesserung/schwarm-2026-12-23/`, V04, B04 und B12). Für Bollinger und die Scalper wurde es hier ein zweites Mal nachgerechnet.

Die Antwort ist jetzt: Bei den meisten Bots ja. Bei Gold-C/B, Bollinger Krypto und dem DAX-Scalper kostet das Warten wahrscheinlich Geld, bewiesen ist
es bei keinem. Alle Zahlen ab 2024, "±" ist ein Standardfehler, erst ab etwa zwei davon ist ein Unterschied mehr als Zufall.

| Bot | pünktlich | Unterschied durch das Warten |
|---|---|---|
| Gold-C/B (kauft 11,5 Minuten später) | +39,8 R | Minute 11 −37,6 ± 18,6 R, Minute 12 −22,4 ± 12,2 R |
| Bollinger Krypto | +53,4 R | 1 bis 5 Minuten −47,9, −60,2, −15,5, −10,3 und −22,4 R, im Mittel −31,2 ± 19,8 R |
| DAX-Scalper | +75,3 R | 5 Minuten −45,5 ± 16,0 R, im Mittel über 1 bis 5 Minuten −27,7 ± 11,0 R |
| Nasdaq-Scalper | | im Mittel über 1 bis 5 Minuten +7,0 ± 13,0 R |
| Groß-Box | | 5 Minuten +2,4 ± 16,6 R |
| 4-Std.-Ausbrüche, Vorhersage-Modell, VIX-Sprung, Williams %R | | 5 Minuten höchstens etwa 4 R |

- Gold-C/B: Der Schaden hängt an wenigen großen Gewinnern und springt von Minute zu Minute. Vorher stand hier +0,1 ± 4,2 R.
- Bollinger Krypto: Wie viel er verliert, ist offen. Von November 2024 bis Oktober 2026 steht sein Rückblick schon ohne Warten bei −0,3 R. Von
  seinem Vorteil bleibt also so oder so fast nichts übrig. Er wettet auf das Weiterlaufen, nicht auf eine Umkehr, wie hier vorher stand. Auch die
  "weiteren 23 R" für den höheren Spread gibt es nicht. Der Rückblick zahlt schon 0,065 R je Trade, live sind es 0,063 R. Der Bot läuft bis
  zu seinem Urteil nach 40 Trades unverändert weiter.
- DAX-Scalper: Der Schaden wächst mit jeder Minute (−8,5, −21,2, −28,2, −34,8 und −45,5 R). Die Bots des 5-Minuten-Laufs kaufen rund 3,6 Minuten
  nach der Kerze.

Das versiegelte Urteil oben (0 von 6) hängt nicht daran. Es rechnet mit einem anderen Programm.

## Was offen bleibt

- Die Prüfung findet sicher nur Verbesserungen ab etwa 9 bis 17 € im Monat. Hier zeigt aber keine einzige Gruppe überhaupt ein Plus.
- Nicht neu testen: andere Tiefen, andere Gruppen oder einzelne Bots, die nach dem Ergebnis gut aussehen.
- Teure Stunden zu meiden spart höchstens 1,35 € im Monat (Vorhersage-Modell nachts), bei allen anderen Bots unter 0,35 €.

Dateien im Projektordner `bot-rat/2026-12-22-kaufmethoden/`: `kaufmethoden.py`, `ergebnis.json`, `trades_kaufmethoden.csv.gz`,
`welten.jsonl`, `selbsttest.json`, `gegenprobe_grossbox.json`, `kaufmethoden.png`. Nicht mehr benutzen: `verspaetung.json` und
`minuten_krypto-bollinger.json` (falsch gerechnet, siehe oben). Die Nachrechnung liegt in `bot-rat/2026-12-23-verspaetung-berichtigt/`.
