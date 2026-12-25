# Große Nachrichten als Startschuss, Ergebnis vom 25.12.2026

Nach einer großen Nachricht zur nächsten Eröffnung zu kaufen oder zu verkaufen bringt kein Geld, auch nicht mit genaueren Mustern. Null von 22
versiegelten Regeln bestanden. Zu drei Vierteln stimmte die Richtung, die ein Leser erwartete, aber der Kurs war schon gelaufen, bevor man handeln
konnte. Danach war es ein Münzwurf minus Kosten. Übrig bleibt nur eine schwache Spur, Öl nach einem neuen Kriegsschock, die als Übungs-Bot
mit Spielgeld läuft.

Auftrag von Kiron am 25.12.2026. 07:24 UTC: "wenn bestimmte News kommen, das dann gekauft wird", 07:34 UTC: "wo irgendwelche News rausgekommen sind
und dann innerhalb von einem Tag oder 2 Tagen ... um mehrere Prozente gestiegen", 10:03 UTC: "so spezifischer generell", 10:04 UTC: "wirklich
den Hintergrund zu verstehen ... so richtig, wenn das, dann das". Alles mit 10 € Risiko je Trade, nach Kosten, Stop zwei übliche Tagesspannen.

| Runde | Regeldatei | versiegelt (UTC) | Ergebnis |
|---|---|---|---|
| 13 Regeln auf Tagesnachrichten, Trump-Beiträge und Berichte von Leerverkäufern | `VORAB_nachrichten_ereignisse.yaml` | 25.12.2026 | 0 von 13 |
| 4 schnelle Regeln mit Stundenkerzen gleich nach dem Beitrag | `VORAB_nachrichten_sofort.yaml` | 25.12.2026 | 0 von 4 |
| 5 genauere Muster, ausgesucht auf frühen Jahren | `VORAB_nachrichten_muster.yaml` | 25.12.2026 10:27 | 0 von 5, auch keine Spur |
| Öl nach einem Kriegsschock, Rückblick mit eigener Lesevorschrift | `VORAB_oel_schock_rueckblick.yaml` | 25.12.2026 10:03 | im Plus, kein Test |

## Woher die Nachrichten kommen

- Alle Tage der Tageschronik von Wikipedia vom 01.01.2018 bis 02.12.2026 und alle Beiträge von Präsident Trump seit dem 06.11.2024. Sprachmodelle
  ordneten sie ohne Datum und ohne Kurse ein (Art, Markt, erwartete Richtung, Stärke). So zählen auch Nachrichten, nach denen nichts geschah.
- Dazu 2.220 große Bewegungen auf 145 Märkten seit 2018, zu 650 davon wurde die Nachricht gesucht, und 262 Berichte von Leerverkäufern.

## Runde 1, 01.01.2024 bis 24.12.2026

| Regel | Trades | Gewinnfaktor | mit 1,5-fachen Kosten | Hälften | Euro |
|---|---|---|---|---|---|
| T01 jeder großen Nachricht zwei Tage folgen | 336 | 0,62 | 0,54 | 0,51 / 0,77 | −336 |
| T02 nur kleine, exotische Märkte | 207 | 0,50 | 0,40 | 0,43 / 0,59 | −298 |
| T03 nur, wenn der Kurs schon mitgeht | 238 | 0,62 | 0,55 | 0,54 / 0,73 | −244 |
| T04 gegen eine übertriebene Bewegung | 84 | 0,84 | 0,76 | 0,82 / 0,85 | −65 |
| T05 im Schreck die Börse kaufen | 47 | 0,98 | 0,83 | 1,03 / 0,90 | −3 |
| T06 nur sehr seltene Schocks, fünf Tage | 72 | 1,05 | 0,97 | 1,09 / 1,02 | +13 |
| T07 großen Trump-Beiträgen folgen | 201 | 0,43 | 0,37 | 0,21 / 0,75 | −350 |
| T08 Trump nennt eine Firma | 52 | 0,54 | 0,48 | 0,24 / 1,32 | −55 |
| T09 nach einer Zolldrohung kaufen | 35 | 1,58 | 1,33 | 2,92 / 0,74 | +62 |
| T10 nach einem Bericht von Leerverkäufern leerverkaufen | 158 | 0,75 | 0,72 | 0,66 / 0,88 | −368 |
| T11 nur bei Betrugsvorwurf | 70 | 1,00 | 0,95 | 0,72 / 1,39 | −3 |
| T12 Sprung mit Nachricht folgen | 107 | 0,70 | 0,60 | 0,93 / 0,52 | −129 |
| T13 gegen einen Sprung ohne Nachricht | 44 | 0,48 | 0,40 | 0,48 / 0,49 | −103 |
| S1 Trump-Beitrag sofort folgen, selber Tag | 32 | 0,63 | 0,60 | 0,80 / 0,45 | −41 |
| S2 dasselbe zwei Tage | 35 | 1,01 | 0,93 | 1,05 / 0,98 | +1 |
| S3 sofort dagegen, zwei Tage | 36 | 0,70 | 0,64 | 0,67 / 0,73 | −27 |
| S4 nur am Text entschieden | 41 | 0,72 | 0,67 | 0,51 / 0,94 | −28 |

Kein p-Wert lag nach Holm unter 1,0. T09 verlor 2026 (Gewinnfaktor 0,20). Der Kurs ging vom letzten Schluss vor der Nachricht bis zum Einstieg in 74
von 100 Fällen in die erwartete Richtung, danach noch in 47.

**T01 nach Art der Nachricht (Auskunft):** Zölle weg oder Handelsvertrag 24 Trades +10 €, Gericht und Behörde 12, +2 €, Firma 23, −23 €, Ausfall eines
Rohstoffs 19, −26 €, Waffenruhe 36, −32 €, plötzliche Politik 28, −42 €, Krieg 101, −46 €, Wahl 20, −73 €, neue Zölle und Sanktionen 53, −90 €, alle übrigen 20,
−16 €.

## Runde 2, genauere Muster

1.297 Fälle wurden feiner eingeordnet (Absender, Schritt, Thema, Überraschung, umkehrbar, Dauer, neu, indirekter Gewinner). Vier Helfer beschrieben die
Hintergründe zu Zöllen, Gerichten, Rohstoffen und zur Denkweise "wenn das, dann das". Daraus wurden 18 Muster gebaut und nur auf frühen Jahren
probiert. Die besten vier und Kirons eigenes Beispiel (Trump über Iran) wurden festgelegt und einmal auf die späteren Jahre gerechnet.

| Muster | frühe Jahre, zum Aussuchen | spätere Jahre, das Urteil |
|---|---|---|
| Zoll oder Sanktion vom Amt, fünf Tage dagegen | 29 Trades, 3,77, +129 € | 19 Trades, 1,28, +14 € |
| Handelsabkommen, zehn Tage dagegen | 16, 2,43, +68 € | 24, 0,05, −201 € |
| Gerichtsurteil, fünf Tage folgen | 21, 1,94, +55 € | 21, 1,35, +17 € |
| Ausfall eines Rohstoffs, zehn Tage dagegen | 22, 1,43, +35 € | 16, 0,68, −32 € |
| Trump über Iran, fünf Tage mit Öl folgen | 19, 0,77, −15 € | 4, 0,41, −12 € |

- Urteil und Amt blieben in beiden Zeiträumen leicht im Plus. An beliebigen anderen Tagen gelang dasselbe in 15 und 25 von 100 Fällen, verlangt waren
  höchstens 10. Beim Urteil verlor auch die erste Hälfte. Beide sind darum verworfen.
- Handelsabkommen: 22 von 24 Trades verloren. Andersherum, also nach dem Abkommen kaufen, ist es trotzdem kein Geschäft (nachgerechnet als Auskunft: 23 Trades,
  0,82, −23 €, und 2018 bis 2023 16 Trades, 0,08, −123 €). Der Kurs schwankt nach einem Abkommen so stark, dass oft beide Seiten ausgestoppt werden.
- Die 13 Muster, die nicht ins Urteil kamen, stehen mit ihren Zahlen der frühen Jahre in der Regeldatei. Am schlechtesten waren einem Urteil 20 Tage folgen
  (−176 €), eine Ware kaufen, die dauerhaft fehlt (−131 €), und nach einer Zoll-Entspannung kaufen (−122 €).
- Hintergrund-Prüfung der Denkweise: Von 47 geprüften Aussagen des Geschichts-Kanals trafen 30 ganz oder eher zu, bei Schritten in Kriegen 14 von 17. Die
  Richtung von Kursen traf er in 5 von 15 Fällen. Die Methode hilft beim Verstehen der Politik, nicht beim Handeln.

## Öl nach einem Kriegsschock

Aus Runde 1 fiel ein Ausschnitt auf (Krieg, stärkste Stufe, Öl kaufen, 16 Trades, 2,16, +52 €), gefunden nach dem Blick auf die Zahlen. Die erste Lesevorschrift
dazu war nicht wiederholbar. Zwei frische Leser meldeten auch 21 von 55 zu schwachen Tagen. Sie wurde verworfen, bevor ihre Trades gerechnet waren. Die
zweite fragt nur, was geschah und wo, und ein Programm rechnet, ob es 30 Tage lang neu ist. Zwei Leser lasen damit 1.314 Tage und nannten zusammen
351 Ereignisse gleich (366 und 358 insgesamt).

- 2024 bis 2026: 36 Trades, Gewinnfaktor 1,25, +33 €, Hälften 1,17 und 1,34, tiefster Rückgang 41 €. Ohne die zwei besten −12 €.
- 2018 bis 2023: 29 Trades, 2,85, +75 €.
- **Öl an den 20 Tagen davor und danach brachte fast dasselbe, der Überschuss sind 4 €.** Mit gewürfelter Richtung gelingt es in 26 von 100 Fällen.
- Die vier Trades nach dem Wissensstand der Leser verloren 11 €.

Die vorab festgelegten Bedingungen zum Bauen waren erfüllt. Es ist kein bestandener Test, nur die Erlaubnis zum Üben mit Spielgeld (Regel 14), und die 19. Fassung zu großen
Nachrichten. Beschreibung in `docs/bots/oel-schock.md`.

## Was die Zahlen einschränkt

- Die Leser sind Sprachmodelle und kennen viele Ereignisse und ihren Ausgang. Ein gutes Ergebnis ist darum zu schön, ein schlechtes glaubwürdig.
- Der Urteils-Zeitraum von Runde 2 war aus Runde 1 nach Arten schon bekannt, "dagegen" bei Zöllen ist nicht blind gewählt.
- Ein zweiter Leser stimmte bei den feinen Kennzeichen je nach Feld in 75 bis 98 von 100 Fällen überein, beim indirekten Gewinner nur in 58.
- Kleine Fehler in Runde 1, keiner ändert ein Urteil: Vom 30.01. bis 02.02.2026 fehlen Stundenkerzen (ein Trade in T09 0,24 R zu gut), an halben Börsentagen
  zählten Kerzen nach Börsenschluss (ein Trade in T07 0,40 R zu gut), Stunden-Tests rechnen ohne Dividenden, und bei T10 stand "mittlerer Umsatz" in der Regel, gerechnet
  wurde der Median. Bei europäischen Gas-Ausfällen nannten die Leser 17-mal den US-Gasfonds, den falschen Markt.

## Was daraus folgt

- Kein Bot, der großen Nachrichten folgt oder dagegen wettet, auch nicht für Zölle, Abkommen, Gerichte, Rohstoff-Ausfälle oder Trump-Beiträge. Nicht mit
  anderen Haltezeiten, Stops, Themen oder Märkten auf denselben Jahren neu rechnen. Entscheiden können nur neue Nachrichten.
- Der Übungs-Bot `oel-schock` läuft ab dem 04.01.2027, wenn Kiron den PR merged.
- Daten, Einordnungen und alle Trades liegen im Projektordner `strategie-suche/nachrichten-ereignisse/`.
