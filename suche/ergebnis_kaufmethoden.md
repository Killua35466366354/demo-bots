# Kaufmethoden der laufenden Bots (22.12.2026)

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

Ja, bis auf einen. Die Bots kaufen im Mittel rund zwei Minuten nach der Signalkerze. Gold-C/B kauft 11,5 Minuten später, weil sein Lauf zur
Minute 11 startet. Das kostet ihn im Rückblick nichts Messbares (+0,1 ± 4,2 R).

Nur Bollinger Krypto leidet. Mit Minutenkursen fällt sein Rückblick von +53,4 R auf +27,3 R, wenn er zwei Minuten später kauft (−26,1 ±
8,6 R, Gewinnfaktor 1,04 statt 1,07). Er wettet auf eine schnelle Umkehr, und der erste Teil davon ist in den ersten Minuten vorbei.
Dazu kommt der heute höhere Krypto-Spread (0,07 statt 0,05 R, Lehre 82), der ungefähr weitere 23 R kostet. Von seinem Vorteil bleibt damit
fast nichts übrig. Der Bot läuft bis zu seinem Urteil nach 40 Trades unverändert weiter.

## Was offen bleibt

- Die Prüfung findet sicher nur Verbesserungen ab etwa 9 bis 17 € im Monat. Hier zeigt aber keine einzige Gruppe überhaupt ein Plus.
- Nicht neu testen: andere Tiefen, andere Gruppen oder einzelne Bots, die nach dem Ergebnis gut aussehen.
- Teure Stunden zu meiden spart höchstens 1,35 € im Monat (Vorhersage-Modell nachts), bei allen anderen Bots unter 0,35 €.

Dateien im Projektordner `bot-rat/2026-12-22-kaufmethoden/`: `kaufmethoden.py`, `ergebnis.json`, `trades_kaufmethoden.csv.gz`,
`welten.jsonl`, `selbsttest.json`, `gegenprobe_grossbox.json`, `verspaetung.json`, `minuten_krypto-bollinger.json`, `kaufmethoden.png`.
