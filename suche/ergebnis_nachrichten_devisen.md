# Nachrichten und Währungen (25.12.2026)

Kirons Auftrag vom 25.12.2026, 16:03 und 16:04 UTC. Regeln in `VORAB_nachrichten_devisen.yaml`, Programm im Projektordner `strategie-suche/nachrichten-devisen/`.
10 € Risiko je Trade, nach Kosten, 01/2024 bis 10/2026.

**Ergebnis: Keine der vier Regeln besteht. Zwei sind aber die ersten Nachrichten-Regeln, die alles schaffen außer der Korrektur für vier Versuche.**

| Regel | Trades | Gewinnfaktor | mit 1,5-fachen Kosten | Hälften | 2026 | Euro | p | p nach Holm | p gleicher Wochentag |
|---|---|---|---|---|---|---|---|---|---|
| Zinssprung folgen, acht Paare | 188 | 1,30 | 1,27 | 1,30 / 1,30 | 1,42 | +134 | 0,029 | 0,10 | 0,027 |
| nur ohne geplante große Zahl | 118 | 1,40 | 1,37 | 1,45 / 1,34 | 1,56 | +117 | 0,026 | 0,10 | 0,027 |
| nur wenn der Kurs schon mitging | 101 | 1,21 | 1,19 | 1,70 / 0,91 | 1,05 | +47 | 0,16 | 0,33 | 0,16 |
| Inflation steigt gegen Inflation fällt, monatlich | 102 | 0,80 | 0,79 | 1,07 / 0,60 | 0,67 | −60 | 0,39 | 0,39 | entfällt |

Ohne die beste Woche 1,20 und 1,28 bei den ersten beiden. Jahre der ersten Regel: 2024 +127 €, 2025 −65 €, 2026 +72 €. Im April 2025, als die Zölle hin und her gingen, verlor sie 76 €, ohne diesen
Monat wäre 2025 knapp im Plus. Kosten 0,04 R je Trade. Mit 6, 12 oder 18 Stunden späterem Kauf 1,36 bis 1,43.
Ein zweites Programm ohne eine gemeinsame Zeile kommt auf dieselben 188 Trades und dieselben 134 €. Mit Tageskursen der EZB statt der Kerzen und ohne Kosten sind es +265 €.

**Was dagegen spricht.** Die Lernjahre 2015 bis 2023 brachten nur Gewinnfaktor 1,07 und zwischendurch 293 € Rückstand, das Plus kam fast ganz aus März 2020 und 2022. Die Trades eines Tages hängen
zusammen, es sind nur 114 verschiedene Tage. Über die Tage gerechnet liegt t bei 1,2. Die Renditen für Großbritannien und Australien kommen frei erst mit einer Woche Verspätung, ein Bot könnte nur
EUR/USD, USD/JPY, USD/CAD und EUR/JPY handeln. Diese vier brachten ab 2024 in 101 Trades +133 € (1,60) und 2015 bis 2023 in 388 Trades +267 € (1,23), das wurde erst nach dem Ergebnis angesehen. Ohne 2019 bis 2021 blieben ohne USD/JPY in den
Lernjahren nur 1,04, die Trades verdienten vor Kosten das 1,4-fache der Kosten (gerechnet vom Thread Bot-Rat). Bei drei Trades im Monat dauern 100 Demo-Trades rund 33 Monate.

**Wie Nachrichten in die Währung kommen (bis 2023 gemessen, Auskunft)**
- Geplante Zahlen: Die 207 größten Überraschungen bewegten die Währung in fünf Minuten um 42 Prozent einer üblichen Tagesbewegung. Nach einer Stunde waren es 39, nach einem Tag 45, nach fünf Tagen 38.
  Wer nach fünf Minuten einstieg, verdiente nichts (t zwischen −2,0 und +0,6). In der Regeldatei steht noch 38 statt 42, danach wurden fehlende Uhrzeiten ergänzt.
- Kriege, Zölle, Entspannung (26, 22 und 13 neue Lagen seit 2018): Am ersten Tag stieg der Yen und nach Zöllen fiel der Austral-Dollar. Danach blieb nichts, was über Zufall liegt.
- Der Weg läuft über die Zinsen: Nachricht, neuer erwarteter Leitzins, Währung. Beispiel März 2026: Krieg am Golf, Öl teurer, Angst vor Inflation, britischer Zweijahreszins an einem Tag +0,28 Punkte.
- 2025 riss diese Verbindung teilweise ab. Zinsabstand und Kurs liefen beim EUR/USD je Woche nur noch mit 0,22 gleich statt 0,56 im Jahr davor.
- Inflations-Trend, Wachstum, Arbeitsmarkt und Handel als monatliche Rangliste: nur die Inflation sah 2015 bis 2023 gut aus, 2008 bis 2014 nicht, ab 2024 auch nicht.

**Schnell zurückgenommene Ankündigungen.** 27 Fälle von Januar 2025 bis August 2026, im Mittel nach 2,1 Tagen vorbei (`trump/hin_und_her.csv`). Von den 543 Nachrichten-Trades seit 2023 hingen 66 an so
einem Fall. Sie verloren 2,13 € je Trade, die übrigen Trump-Nachrichten 0,65 € und alle anderen Nachrichten 0,98 €. Das weiß man aber erst hinterher. Wer in wilden Wochen pausiert (mindestens zwei Fälle in 30 Tagen, das
weiß man vorher), macht das Nachrichten-Folgen nicht besser (0,63) und den Zinssprung mit Kurs auch nicht (1,11 statt 1,21).

**Spuren von Insidern und Eingriffe**
- 73 Beiträge des US-Präsidenten mit sekundengenauer Uhrzeit: In den 5 bis 60 Minuten davor bewegten sich die Kurse im Schnitt wie sonst auch (Rang 0,46 bis 0,52). Bei 12 Beiträgen (16 Prozent) waren sie
  vorher mindestens viermal so stark unterwegs wie üblich, zur selben Uhrzeit an anderen Tagen in 6 Prozent. Meist meldete der Beitrag etwas, das andere schon gemeldet hatten (Chinas Gegenzölle, Öffnung der Straße von
  Hormus). Wirklich auffällig ist der 23.03.2026. Um 10:50 UTC, eine Viertelstunde vor dem ersten Beitrag, hatte der S&P 500 die größte Fünf-Minuten-Spanne zu dieser Uhrzeit im ganzen Halbjahr (fast siebenmal so
  groß wie üblich). Dazu ermittelt die US-Aufsicht CFTC, ein Ergebnis gibt es nicht. Ein Medienbericht war 33 Minuten vor dem Beitrag erschienen.
- Britische und kanadische Zahlen: Bis 2018 lief der Kurs in der halben Stunde vorher messbar in die richtige Richtung (Pfund 11 bis 12 Prozent einer Tagesbewegung), seit 2019 nicht mehr. Ohne die Zahl zu kennen, brachte Mitgehen nichts.
- Auffälligen Fünf-Minuten-Kerzen folgen (14-mal so groß wie üblich): Währungen 0,86 und Indizes 0,95 ab 2024, in den Lernjahren 0,86 und 0,67.
- Japan kaufte seit 2022 an 13 Tagen Yen. In der stärksten halben Stunde fiel der Dollar um 1,5 Prozent, fünf Tage später stand er im Schnitt wieder dort, wo er nach dem Eingriff war. Zu wenige Fälle für eine Regel.

**Nicht noch einmal testen:** andere Schwellen, Haltezeiten, Stops oder Paare für den Zinssprung auf denselben Jahren, Einstieg nach geplanten Zahlen, Wirtschaftsdaten als Rangliste. Entscheiden kann beim Zinssprung nur die
Zählung nach vorn. Er ist im Plus und wäre nach Regel 14 ein Kandidat für einen Übungs-Bot (gerechnete Fassungen: vier Regeln und fünf Auskünfte, dazu die Auswahl in den Lernjahren). Empfohlen wird er nicht, denn er handelt selten,
und die Währungen verdienten ihre Kosten in den Lernjahren nicht dreifach. Kiron kann das anders entscheiden.
