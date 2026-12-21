# Chart-Muster-Runde, Ergebnis vom 21.12.2026

Klassische Chart-Muster und Programme, die Chart-Bilder ansehen, bringen auf 20 Märkten keinen verlässlichen Vorteil.
Von elf Fassungen ist keine bestanden, zehn sind durchgefallen und verlieren Geld. Eine ist Kandidat, das Dreieck auf
Tageskerzen. Sie war 2024 bis 2026 im Plus, in den neun Jahren davor aber klar im Minus. Darum gibt es dafür keinen
Demo-Bot.

Auftrag von Kiron am 21.12.2026 20:32 UTC: "probiere auch logisches vissuells chart traden". Regeldatei
`suche/VORAB_chart_muster.yaml`, Rechnung `suche/chart_muster.py`, versiegelt am 21.12.2026 um 22:13 UTC im Protokoll und
committet, bevor mit Kursen ab 2024 gerechnet wurde. Einmal gerechnet.

## Was gerechnet wurde

- **Logisch:** acht Fassungen klassischer Muster als feste Regel, Doppeltop und Doppelboden, Kopf-Schulter, Dreiecke,
  Fahnen und Umkehrkerzen an einer alten Marke, auf 4-Std.- und Tageskerzen. Einstieg nach dem Schluss jenseits der
  Linie, Stop hinter dem Muster, Ziel die Höhe des Musters, spätestens nach 20 Kerzen raus (Umkehrkerzen 10).
- **Visuell:** drei Modelle, die Bilder der letzten 20 Tageskerzen ansehen (64 mal 60 Punkte, schwarz-weiß) und mit
  27.160 Bildern aus 2015 bis 2022 gelernt haben, ob der Kurs fünf Tage später höher steht. Eines wiegt die Bildpunkte,
  eines sucht die 100 ähnlichsten alten Bilder, eines ist ein kleines neuronales Netz nach Jiang, Kelly und Xiu (Journal
  of Finance 2023). Danach lernen sie nicht mehr nach.
- 20 Märkte zusammen: fünf Aktien-Indizes, Gold, Silber und 13 Währungspaare. Kosten sind der Spread von Capital.com je
  Viertelstunde, die Übernacht-Gebühr und beim robusten Lauf das 1,5-fache des Spreads. Holm über elf.

## Ergebnis 01.01.2024 bis 30.10.2026

| Fassung | Trades | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | Zufall geschlagen | vor 2024 (Auskunft) |
|---|---|---|---|---|---|---|---|---|
| Doppeltop/-boden, 4 Std. | 1.307 | 0,88 | 0,82 | 0,89 / 0,86 | 0,85 | −48 | 66 % | 0,82 |
| Doppeltop/-boden, Tag | 206 | 0,70 | 0,67 | 0,63 / 0,77 | 0,96 | −21 | 17 % | 0,75 |
| Kopf-Schulter, 4 Std. | 224 | 0,88 | 0,81 | 1,16 / 0,66 | 0,49 | −10 | 58 % | 0,76 |
| Dreieck, 4 Std. | 1.202 | 0,91 | 0,84 | 0,84 / 0,99 | 0,90 | −48 | 92 % | 0,82 |
| Dreieck, Tag (Kandidat) | 191 | 1,27 | 1,21 | 1,20 / 1,34 | 1,72 | +18 | 99 % | 0,79 |
| Fahne, 4 Std. | 162 | 0,74 | 0,71 | 0,79 / 0,69 | 0,82 | −15 | 36 % | 0,87 |
| Umkehrkerze, 4 Std. | 2.772 | 0,76 | 0,64 | 0,72 / 0,80 | 0,78 | −400 | 47 % | 0,77 |
| Umkehrkerze, Tag | 447 | 0,79 | 0,73 | 0,68 / 0,91 | 1,03 | −51 | 50 % | 0,93 |
| Bild, Punkte gewichtet | 2.185 | 0,82 | 0,78 | 0,80 / 0,84 | 0,79 | −122 | 30 % | 0,96 (nur 2023) |
| Bild, ähnliche Bilder | 2.390 | 0,92 | 0,86 | 0,89 / 0,95 | 1,01 | −61 | 93 % | 1,06 (nur 2023) |
| Bild, neuronales Netz | 2.325 | 0,86 | 0,82 | 0,81 / 0,93 | 0,86 | −100 | 50 % | 0,86 (nur 2023) |

Hürden (suche/VORAB_bewertung_2024_26.yaml): mindestens 100 Trades, Gewinnfaktor ab 1,2, mit 1,5-fachen Kosten ab 1,0,
beide Hälften und 2026 über 1,0, mindestens 95 % der verschobenen Läufe geschlagen, Holm und z ab 3.

**Warum das Dreieck auf Tageskerzen trotzdem kein Beleg ist:**

- Es verfehlt Holm (p 0,015, nötig wäre 0,0045) und z (2,27 statt 3). Bei elf Versuchen landet auch ohne jeden Vorteil
  in etwa jedem siebten Fall einer so weit vorn.
- 2015 bis 2023 verlor dieselbe Regel mit 561 Trades 55 R (Gewinnfaktor 0,79).
- Aller Gewinn kommt aus Käufen (Gewinnfaktor 2,99), Verkäufe verloren (0,53). Das passt zu den steigenden Märkten, nicht
  zum Muster.
- Ohne die fünf besten Trades bleibt ein Gewinnfaktor von 1,08.
- Die 191 Trades wurden aus den rohen Kerzen mit einem zweiten, eigenen Programm nachgerechnet. Die Summe stimmt
  (18,05 gegen 18,08 R). Der Rechenweg ist also richtig, der Gewinn war sehr wahrscheinlich Glück.

**Was die Bild-Modelle gelernt haben:** Auf den Lern-Bildern traf das Netz 65 % der Richtungen, auf zurückgelegten
Monaten derselben Jahre nur noch 51 %. Es merkt sich alte Bilder, erkennt daraus aber nicht den nächsten Kurs. Das
passt zu Nachbauten der Studie: Der Vorteil lag vor allem bei kleinen US-Aktien vor 2005, bei ETFs und großen Aktien
war er weg.

**Wohin das Geld geht:** Die Umkehrkerzen auf 4 Std. zahlen rund 0,19 R Spread je Trade, weil ihr Stop so nah liegt. Bei
den anderen Fassungen kosten Spread und Übernacht-Gebühr zusammen etwa 0,05 bis 0,14 R je Trade. Ohne Kosten lägen die
meisten Fassungen nahe null (geschätzt aus dem robusten Lauf).

**Beispiel in Euro:** Auf einem Konto mit 1.000 € und 10 € Risiko je Trade hätte das Doppeltop auf 4 Std. in 34 Monaten
476 € verloren, das neuronale Netz 996 € und die Umkehrkerze auf 4 Std. rechnerisch 4.003 €, das Konto wäre also leer
gewesen. Das Dreieck auf Tageskerzen hätte 181 € gewonnen, etwa 5 € im Monat (0,5 %), in den neun Jahren davor aber 547 €
verloren.

## Prüfung vor dem Siegel (kein Ergebnis)

- Ein zweiter, unabhängiger Durchgang durch das Programm fand keinen Blick in die Zukunft (96 Vergleiche mit
  abgeschnittenen Kursen, 0 Unterschiede). Gefundene Fehler wurden vor dem Siegel behoben, zum Beispiel fielen
  Freitags-Signale auf Tageskerzen weg.
- 8 Probeläufe auf erfundenen Märkten ohne Vorteil (88 Rechnungen, die Bild-Modelle lernten dort neu): z im Mittel
  −0,14, Streuung 1,07, kein Kandidat, keiner bestanden.

## Grenzen

- Der Einstieg kommt erst nach dem Schluss der Kerze, die die Linie bricht. Nach einem großen Bruch ist das Ziel dann
  oft schon nah und der Stop weit weg. Wer mit einer Stop-Order an der Linie einsteigt, handelt andere Trades. Das wurde
  hier nicht geprüft.
- Umsatz (Volumen) gibt es in den Kursdaten nicht. Lehrbücher verlangen beim Bruch oft hohen Umsatz.
- Ein KI-Sprachmodell, das Chart-Bilder liest, kann man nicht ehrlich zurückrechnen, weil es die Kurse bis 2026 kennt.
  Das ginge nur nach vorn, Tag für Tag.

## Was daraus folgt

- Kein Demo-Bot. Einträge im Archiv `suche/VERWORFEN.md` (chart-muster-*) und Lehren 68 und 69.
- Nicht noch einmal mit anderer Zickzack-Größe, anderem Stop, anderem Ziel, nur Käufen oder ausgesuchten Märkten
  nachrechnen.
- Für das Dreieck auf Tageskerzen erlaubt die Regel höchstens ein Vorwärtszählen ohne Geld ab 2027, wenn Kiron es will.
  Bei 1,3 Trades je Woche dauert es bis 100 Trades rund anderthalb Jahre.
