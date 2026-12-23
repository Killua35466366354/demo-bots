# Neubau für Bots ohne Gewinn, Ergebnis vom 22.12.2026

**Nachtrag 23.12.2026:** Der tiefste Rückgang des Krypto-Bands ist Trade für Trade gezählt −18,0 R (180 €), nicht −16,9 R. Die
alte Zahl verglich nur Monatssummen. Am Urteil ändert sich nichts. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/funde/V07.md`, Fund 2. Ab hier folgt der alte Text.

Keine der drei neuen Fassungen hat ganz bestanden. Eine Krypto-Regel mit 4-Stunden-Kerzen verdiente in allen drei Jahren und scheiterte nur
an der strengsten Probe gegen Glück. Für alle anderen Märkte fand die Suche nichts, was besser ist als Zufall.

Auftrag von Kiron am 22.12.2026 19:37 UTC, wörtlich "Und die nicht sind, oder halt die Profitabilität eventuell verhindern könnten, dass die
halt dann alle nochmal in Verbesserung kommen und nochmal richtig krassen Verbesserungsschmarrn bekommen." Regeldatei
`suche/VORAB_neubau.yaml`, Rechnung `suche/neubau.py`. Versiegelt, committet und gepusht, bevor eine Fassung mit Kursen ab 2024 gerechnet war.
Einmal gerechnet. Ein zweites, getrennt geschriebenes Programm trifft dieselben Trades, Gewinnfaktoren und Summen.

## Wie gesucht wurde

Gesucht wurde nur auf Kursen bis Ende 2023. Die erste Suche probierte je Markt 556 bis 1.144 Fassungen aus fünf Familien (Ausbruch aus einem
Kanal, Bollinger-Band, schneller Stoß, Spanne vor oder nach der Eröffnung, Rücksetzer am Tagesschluss). Die zweite probierte je Markt 1.536
Fassungen, die zu einer festen Uhrzeit mit oder gegen die letzte Bewegung eines anderen Marktes oder des Marktes selbst handeln.

Wer so viele Fassungen probiert, findet immer eine gute. Darum lief jede Suche genauso auf 24 erfundenen Märkten, in denen es nichts zu finden
gibt (jede Kerze mit gewürfeltem Vorzeichen). Die Zahl ist die Rendite je Schwankung in der schlechteren von zwei Zeithälften.

| Markt | erste Suche | erfundene Märkte, die das schaffen | zweite Suche | erfundene Märkte, die das schaffen |
|---|---|---|---|---|
| Bitcoin und Ether | **0,81** | 0 von 24 | **0,75** | 0 von 24 |
| US100 | **0,52** | 1 von 24 | 0,42 | 8 von 24 |
| US500 | 0,34 | 3 von 24 | 0,41 | 8 von 24 |
| vier Indizes zusammen | 0,24 | 2 von 24 | 0,20 | 16 von 24 |
| Gold | 0,24 | 2 von 24 | 0,28 | 9 von 24 |
| GBP/JPY | 0,18 | 2 von 24 | 0,20 | 12 von 24 |
| GBP/USD | 0,13 | 5 von 24 | 0,19 | 13 von 24 |
| Nikkei | 0,09 | 10 von 24 | −0,07 | 24 von 24 |
| FTSE | −0,04 | nicht nötig | 0,17 | 19 von 24 |
| drei Dollar-Paare | | | 0,26 | 5 von 24 |
| drei Yen-Paare | | | 0,16 | 7 von 24 |
| Gold mit Silber | | | 0,06 | 13 von 24 |

In die Prüfung durfte nur, was höchstens einer der 24 erfundenen Märkte schafft. Das waren drei Fassungen.

## Ergebnis Januar 2024 bis Oktober 2026

| Fassung | Nachfolger für | Trades | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2024 | 2025 | 2026 | Summe R | Zufall geschlagen | p nach Holm | Urteil |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Krypto-Band 4 Stunden | `krypto-bollinger` | 156 | 1,40 | 1,37 | 1,48 / 1,34 | 1,42 | 1,34 | 1,45 | +41,8 | 97 % | 0,065 | durchgefallen |
| Krypto nach dem US100 | `krypto-ausbruch4h` | 360 | 1,30 | 1,23 | 0,90 / 1,76 | 0,77 | 1,67 | 1,72 | +44,4 | 98 % | 0,065 | durchgefallen |
| US100 Kanal, nur Käufe | `scalp-us100` | 163 | 0,92 | 0,91 | 0,91 / 0,93 | 1,10 | 0,53 | 1,31 | −6,4 | 28 % | 0,72 | durchgefallen |

- **Krypto-Band 4 Stunden.** Schließt eine 4-Stunden-Kerze außerhalb des Bollinger-Bands, ist der RSI über 70 oder unter 30 und zeigt der
  Tagestrend in dieselbe Richtung, steigt die Regel mit dem Ausbruch ein. Mit 10 € Risiko je Trade sind das 418 € in 34 Monaten, also 12 € im
  Monat. Nach der Regel "Rückblick halbieren" (VK-36) sind 6 € im Monat zu erwarten. Alle vier Startzeiten der Kerzen verdienen (1,32 bis
  1,59), beide Coins auch, Käufe 1,52 und Verkäufe 1,25. Gescheitert ist sie nur am Zufall nach Holm, 6,5 statt höchstens 5 %.
- **Ihre Schwäche.** Nur 33 von 100 Trades gewinnen. 13 von 34 Monaten waren im Plus, der beste brachte +19,7 R, der tiefste Rückgang war
  −16,9 R (169 € bei 10 € je Trade). Ohne die fünf besten Trades bleibt 0,98.
- **Krypto nach dem US100.** Fällt der US100 in 24 Stunden deutlich, kauft die Regel einen Coin im Aufwärtstrend, steigt er, verkauft sie einen
  Coin im Abwärtstrend. Sie verlor 2024 (−150 € bei 10 € je Trade) und verdiente danach. Alles kam aus den Verkäufen (1,68), Käufe
  verloren (0,84). Zu anderen Uhrzeiten lag der Gewinnfaktor zwischen 1,07 und 1,31.
- **US100 Kanal, nur Käufe.** Vor 2024 stand er bei 1,32, danach verliert er. Im US500 ist es genauso (0,84).
- **Auskunft.** Wer fünf Minuten später einsteigt, bekommt 1,38, 1,36 und 0,91. Die zwei Krypto-Regeln laufen fast unabhängig voneinander (0,17
  über die Wochen).

## Was das je Bot heißt

| Bot | Stand auf Demo am 22.12. | Ergebnis der Suche |
|---|---|---|
| `krypto-bollinger` | 32 Trades, −1,2 R | Krypto-Band 4 Stunden ist der beste gefundene Nachfolger, aber nicht bestanden |
| `krypto-ausbruch4h` | 7 Trades, −2,3 R, im Standby | Krypto nach dem US100 ist zu wechselhaft, nicht bestanden |
| `scalp-us100` | 1 Trade, −1,0 R | neue Fassung klar durchgefallen |
| `welt-ausbruch4h` | 6 Trades, −0,8 R | FTSE und Nikkei nicht besser als Zufall |
| `scalp-j225` | 9 Trades, im Minus | nicht besser als Zufall |
| `scalp-de40` | 8 Trades, −2,3 R | nicht durchsuchbar, die DAX-Kurse vor Dezember 2023 sind fehlerhaft |
| `gold-staffel`, `gold-zonen` | 11 Trades, −2,8 R und 9 Trades, −1,6 R | Gold nicht besser als Zufall |
| `r6-vortag-gbpjpy`, `r6-london-gbpusd` | 4 Trades, −4,1 R und kein Trade | nicht besser als Zufall |
| `r5-ruecksetzer-us30` | 2 Trades, −1,0 R | keine eigenen Kurse im Projektordner, die vier anderen Indizes sind nicht besser als Zufall |
| `buendel9`, `gold-buendel`, `v1-wachsend` | im Minus | folgen ihren Mitgliedern, eine eigene Regel haben sie nicht |

Der Thread für das Echtgeld-Konto hat am selben Abend nach einer eigenen, vorher festgelegten Regel aussortiert (Projektordner
`echtkonto/aussortiert-januar.md`). Schwach sind dort `gold-staffel`, `krypto-ausbruch4h`, `krypto-bollinger`, `r6-london-gbpusd` und
`r6-vortag-gbpjpy`. Alle fünf Märkte waren in dieser Suche. `gold-grossbox` verpasst die Grenze dort knapp. `williams-us`, `r7-nasdaq-noise-long` und
die Rücksetzer US500 und US100 sehen gut aus und haben nur zu wenige Trades, sie sammeln unverändert weiter.

## Was daraus folgt

1. Kein Bot wird von selbst geändert, und keine Fassung wird mit anderen Uhrzeiten, Kerzen, Coins oder Startzeiten neu gerechnet.
2. Ein Durchfallen beweist hier nicht, dass nichts dran ist. Bliebe der ganze Vorteil aus den Jahren vor 2024, hätte die Prüfung ihn beim
   Krypto-Band nur in 51 von 100 Fällen erkannt, beim halben Vorteil in 15 von 100. Mehr sagen nur neue Kurse.
3. Verwandte Ausbruch-Regeln auf Bitcoin und Ether lagen 2024 bis 2026 zwischen 1,17 und 1,34. Das Krypto-Band ist keine
   unabhängige neue Entdeckung, sondern eine weitere Fassung desselben Trends.
4. Das Urteil über `krypto-bollinger` fällt nach 40 Trades (`suche/VORAB_wechsel.yaml`). Dort liest Kiron auch dieses Ergebnis. Ein neuer Demo-Bot
   käme nur mit seiner Wahl auf einer Karte und eigener Regeldatei, und die Karte sagt, dass die Fassung nicht bestanden hat.

Dateien: `suche/ergebnis_neubau.json`, `suche/neubau_welten.json` (600 erfundene Märkte), im Projektordner
`bot-rat/2026-12-22-verbesserung/` die beiden Suchen, alle Trades und das zweite Programm `gegenprobe.py`.

## Nebenbei gefunden, die Gebühr über Nacht

Einige Bots buchen ihr Ergebnis ohne die Gebühr, die der Broker für jede Nacht nimmt. In der Rangliste und beim Aufstieg zählt sie ab jetzt mit
(`suche/VORAB_aufstieg_nachtgebuehr.yaml`). Die Groß-Box geht damit von +12,0 auf +11,5 R, Gold C/B von +6,8 auf +6,4 R, Pine-K5 von +31,6 auf
+31,0 R und die Gruppe aller Bots von +32,5 auf +30,9 R. Kein Urteil ändert sich dadurch.
