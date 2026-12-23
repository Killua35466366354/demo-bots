# Ergebnis: Zins-Carry auf acht Währungen

**Nachtrag 23.12.2026: c1 brachte +194 € und nicht +213 €, und "bestanden" hing am Zufallsgenerator.**

| c1, drei Kreuze zu je 1.000 € (zusammen 3.000 € Nennwert) | veröffentlicht | richtig |
|---|---|---|
| Summe Januar 2024 bis Oktober 2026 | +213 € | +194 € |
| Gewinnfaktor, robust | 1,33 und 1,17 | 1,29 und 1,14 |
| 1. Hälfte | 1,02 | 0,99 |
| schlechtester Monat | −101 € | −107 € |
| 2015 bis 2023 | −265 € | −329 € |
| p gegen Zufall (Grenze 0,025) | 0,025 mit 2.000 Läufen | 0,0266 mit 1.000.000 Läufen |

- **Euro:** Der Gewinn fällt in der verkauften Währung an und wurde nicht in Euro umgerechnet. Mit dem echten Aufschlag von 1,5 % statt 2 %
  wären es +237 € und eine 1. Hälfte von 1,03, die beiden Fehler heben sich also etwa auf.
- **Saat:** Die Saat ist die Startzahl des Zufallsgenerators. Mit der versiegelten Saat waren 49 von 2.000 Läufen besser, genau das Höchste,
  was noch besteht. Von 30 anderen Saaten bestehen nur 11.
- **Zinsen:** Der Satz "Ohne sie wäre c1 im Minus" stimmt nicht. Ohne Zinsen und Aufschlag bleiben +10,7 %. Der Gewinn kommt auch nicht vom
  Zinsabstand seit 2022, denn 2022 und 2023 brachten zusammen −1,5 %. Er kommt vom Kursweg seit Juni 2025.

Das Urteil: bestanden nach dem Wortlaut der Regel, genau gerechnet knapp verfehlt. c2 und c3 bleiben durchgefallen. Kirons Wahl "Ruhen
lassen" vom 22.12.2026 passt dazu. Quelle: Projektordner `verbesserung/schwarm-2026-12-23/`, V01. Ab hier folgt der alte Text.

Regel `VORAB_carry.yaml` im Projektordner `bot-rat/2026-12-10-carry/`, versiegelt am 10.12.2026 um 17:10 UTC (sha256
`5b4705d2…`, Zinsdaten sha256 `ae78e12b…`), Rechner `carry.py` (nach einem Abbruch vor jeder Ausgabe um 17:11 UTC neu
versiegelt, sha256 `2d988754…`), gerechnet am 10.12.2026. Alle Zahlen stehen dort in `ergebnis.json`, die Monate der
bestandenen Fassung in `c1_monate.csv`. Nur Auswertung, kein Bot, keine Order. Familie 1 der neuen Bot-Familien, gedacht
als Nachfolger für die Devisen-Konten im Standby (Kirons Wort vom 10.12.2026 16:56 UTC).

## Urteil

**Die Fassung mit drei Kreuzen (c1) hat bestanden, knapp.** Jeden Monat werden die acht Währungen nach dem Zins des
Vormonats sortiert. Gekauft wird die höchste gegen die niedrigste, die zweithöchste gegen die zweitniedrigste und die
dritthöchste gegen die drittniedrigste, je ein Monat. Ihr Zufallsvergleich liegt mit p 0,025 genau auf der Grenze nach
Holm. Die Fassung mit vier Kreuzen ist durchgefallen, die mit Rückenwind hat zu wenige Trades.

Hauptfenster Januar 2024 bis Oktober 2026 (34 Monate), Spread je Paar und 2 % im Jahr Aufschlag auf die Zinsdifferenz.
Ein Trade ist ein Kreuz für einen Monat. Summe in Prozent vom Nennwert eines Kreuzes, Euro bei 1.000 € je Kreuz.

| Fassung | Trades | Gewinnfaktor | Summe | in € | davon Zinsen | davon Kurs | robust | 1. Hälfte | 2. Hälfte | 2026 | p Zufall | Holm | Urteil |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 drei Kreuze | 102 | 1,33 | +21,3 % | 213 | +10,6 % | +12,6 % | 1,17 | 1,02 | 1,98 | 2,00 | 0,025 | ja | bestanden |
| c2 vier Kreuze | 136 | 1,09 | +8,7 % | 87 | +6,3 % | +5,3 % | 0,96 | 0,86 | 1,48 | 1,67 | 0,076 | nein | durchgefallen |
| c3 drei Kreuze, Rückenwind | 62 | 1,65 | +20,8 % | 208 | +6,3 % | +15,6 % | 1,44 | 1,16 | 2,35 | 1,66 | 0,012 | ja | nur 62 Trades |

## Was dazugehört

- Die schlechtesten Monate von c1 waren Juli 2024 (−10,1 %, der Yen sprang nach oben) und April 2025 (−9,9 %, Zoll-Schock).
  11 von 34 Monaten lagen im Minus, 2025 als Ganzes bei −8 %. Im Schnitt +0,6 % je Monat bei 1.000 € je Kreuz.
- Die Hälfte der Summe sind Zinsen. Ohne sie wäre c1 im Minus. Kirons Bildschirmfotos aus der App vom 10.12.2026
  zeigen, dass Capital.com die Zinsdifferenz weitergibt: GBP/JPY kauft man mit +0,0036 % je Nacht (rund +1,3 % im Jahr)
  und verkauft man mit −0,012 % je Nacht (rund −4,4 % im Jahr), Aufschlag also rund 1,5 % im Jahr. Der Test rechnete mit
  2 %, war also eher vorsichtig. Ein Demo-Bot liest trotzdem vor jedem Kauf den echten Übernachtsatz des Kreuzes.
- 2015 bis 2023 nur Auskunft: c1 Gewinnfaktor 0,92 (−26,5 %). Damals lagen die Zinsen fast überall nahe null, der
  Abstand war klein, und Sprünge von Franken und Yen kosteten mehr, als die Zinsen brachten. Das Ergebnis lebt also vom
  großen Zinsabstand seit 2022.
- Häufigste Kreuze 2024 bis 2026: USD gegen CHF, GBP gegen JPY, AUD gegen EUR.

## Was daraus folgt

- c2 und c3 stehen im Archiv (`carry-vier-kreuze`, `carry-rueckenwind`). Keine Nachrechnung mit anderen Kreuzen,
  Filtern oder Kosten.
- c1 bekommt eine Karte an Kiron, ob es als Demo-Bot auf einem Devisen-Konto im Standby laufen soll (neue Regeldatei,
  PR, Woche-live-Regel, Urteil nach 40 Trades, bei 3 Trades im Monat gut ein Jahr).
