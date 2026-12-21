# Runde Angehensweisen, Ergebnis vom 22.12.2026

Von neun verschiedenen Wegen, die Bots besser zu machen, besteht einer. Der Gold-Bot "4-Std.-Ausbruch" verdient auch dann,
wenn seine Kerzen eine, zwei oder drei Stunden später beginnen. Dieselbe Prüfung zeigt beim Bot für DAX, FTSE und Nikkei
das Gegenteil: Sein guter Test hing an der Startzeit und war wohl zum großen Teil Glück. Acht Wege sind durchgefallen.

Auftrag von Kiron am 21.12.2026 23:06 UTC: "versuche die Strategien halt auch auf vielleicht ganz vielen anderen logischen
Angehensweisen zu verbessern". Regeldatei `suche/VORAB_angehensweisen.yaml`, Rechnung `suche/angehensweisen.py`, versiegelt
im Protokoll und als Commit `3e85796` hochgeladen, bevor eine Zahl gerechnet wurde. Einmal gerechnet, Holm über alle neun.

## Ergebnis 01.01.2024 bis 30.10.2026

Der Gewinnfaktor ist die Summe der Gewinne geteilt durch die Summe der Verluste. p ist die Wahrscheinlichkeit, so ein
Ergebnis allein durch Zufall zu sehen.

| Weg | Urteil | Trades | Kennzahl | Hälften | 2026 | p | Woran er scheitert |
|---|---|---|---|---|---|---|---|
| Gold, 4-Std.-Kerzen mit vier Startzeiten | **bestanden** | 631 | Gewinnfaktor 2,15 | 1,81 / 2,60 | 2,49 | 0,0015 | |
| Bitcoin und Ether, vier Startzeiten | durchgefallen | 1.262 | Gewinnfaktor 1,29 | 1,50 / 1,08 | 0,79 | 0,003 | 2026, z 2,84 statt 3 |
| DAX, FTSE, Nikkei, vier Startzeiten | durchgefallen | 1.589 | Gewinnfaktor 1,08 | 1,08 / 1,08 | 1,13 | 0,13 | Gewinnfaktor, Zufall, nur eine von vier Startzeiten gut |
| Einsatz nach Schwankung je Bot | durchgefallen | 7.555 | Sharpe 3,06 statt 2,87 | schlechter / besser | besser | 0,36 | Hälften, Zufall, weniger Euro |
| Budget je Wette (Gold, Index, Devisen, Krypto) | durchgefallen | 7.555 | Sharpe 3,29 statt 2,87 | gleich / besser | besser | 0,07 | Hälfte 1 knapp, Zufall 92,5 % |
| Gelernte Zweitmeinung | durchgefallen | 1.893 ausgelassen | Ausgelassene verdienten +143 R | +65 / +79 R | +27 R | 0,26 | lässt Gewinn liegen |
| US-Indizes nach Anleihe-Auktionen | durchgefallen | 323 | Gewinnfaktor 1,36 | 1,63 / 1,06 | 0,89 | 0,06 | 2026, Zufall |
| Währungen nach Schwung | durchgefallen | 102 | Gewinnfaktor 0,65 | 0,59 / 0,71 | 0,53 | 0,82 | fast alles |
| Währungen nach Profi-Positionen | durchgefallen | 102 | Gewinnfaktor 0,81 | 0,95 / 0,69 | 0,86 | 0,45 | fast alles |

Die Sharpe-Zahl misst den Gewinn im Verhältnis zum Auf und Ab der Wochen. Werte um 3 sind hier zu schön, weil die Bots an
denselben Jahren ausgesucht wurden. Vergleichbar ist nur neu gegen heute.

## Der bestandene Weg, ehrlich angegriffen

Heute beginnen die 4-Std.-Kerzen des Gold-Bots um 18 Uhr New York. Geprüft wurde, ob er auch mit Start um 19, 20 und 21 Uhr
verdient, und wie alle vier zusammen laufen, jeder mit einem Viertel des Einsatzes.

| Start (New York) | Trades | Gewinnfaktor | Summe R | tiefstes Tal R |
|---|---|---|---|---|
| 18 Uhr (heute) | 153 | 2,37 | +23,2 | 1,6 |
| 19 Uhr | 158 | 2,30 | +22,4 | 1,7 |
| 20 Uhr | 166 | 1,91 | +19,0 | 3,5 |
| 21 Uhr | 154 | 2,10 | +19,9 | 1,5 |
| alle vier, je ein Viertel | 631 | 2,15 | +21,1 | 1,2 |

- **Was das beweist:** Der Vorteil auf Gold hing 2024 bis 2026 nicht an der Uhrzeit 18 Uhr. Bisher hatte der Bot seine
  Prüfung knapp verfehlt (z 2,93 statt 3). Drei nie gerechnete Startzeiten zeigen jetzt dasselbe Bild.
- **Was es nicht beweist:** dass vier Startzeiten besser sind als eine. Die Sharpe-Zahl steigt von 2,29 auf 2,48. Eine
  Nachrechnung nach dem Ergebnis gibt dafür p 0,25, das kann Zufall sein. Die Hürde in der Regeldatei verlangte nur
  "höher", das war zu weich.
- **In Euro:** Mit 10 € Risiko je Signal brachte der heutige Bot im Rückblick 232 € in 34 Monaten bei höchstens 16 € Tal,
  die vier Startzeiten zusammen 211 € bei höchstens 12 € Tal. Also etwas weniger Gewinn und ein flacheres Tal.
- **Die Jahre davor:** 2015 bis 2023 verlor dieselbe Regel mit 1.607 Trades (Gewinnfaktor 0,86), in sechs von neun Jahren.
  Verdient hat sie 2016, 2020 und seit 2024. 2026 verdiente sie auch, obwohl Gold bis Ende Oktober 10 % fiel. Hört die
  starke Bewegung bei Gold auf, kann der Bot wieder verlieren.
- **Demo bisher:** 6 Trades seit dem 12.11.2026, +1,5 R. Das ist zu wenig für ein Urteil.
- **Rechenweg geprüft:** Ein zweites, eigenes Programm aus den rohen Kerzen findet dieselben 631 Trades und dieselbe Summe
  (84,51 R, größter Unterschied 0,00001 R). Es liegt im Projektordner `verbesserung/angehensweisen/`.

## Die wichtigste Warnung

Der Bot 4-Std.-Ausbruch für DAX, FTSE und Nikkei hatte im Test einen Gewinnfaktor von 1,30. Mit Start um 19, 20 und 21 Uhr
sind es 1,03, 0,96 und 1,06. Nur der heutige Start sieht gut aus. Das spricht für Glück beim Timing, nicht für einen
Vorteil. Auf Demo steht er bei 6 Trades und −0,8 R. Er läuft nach seinen Regeln weiter bis zum Urteil nach 40 Trades. Für
echtes Geld ist er damit kein guter Kandidat, auch wenn er die Hürden einmal schaffen sollte.

## Was die anderen Wege zeigen

- **Einsatz:** Weniger Einsatz bei wilden Bots und ein Budget je Wette machen die Wochen ruhiger. Bei gleich tiefem Tal von
  200 € auf 1.000 € brachte das Budget 3.311 € statt 3.120 €, der Einsatz nach Schwankung allein 3.029 €. Der Vorsprung
  kommt nur aus der zweiten Hälfte, und zufällig verteilte Faktoren sind in 7,5 % der Fälle genauso gut. Kein Beleg.
- **Zweitmeinung:** Das Modell erkennt die schwächeren Trades ein wenig (im Mittel 0,08 R statt 0,12 R), aber auch die
  verdienen noch. Wer sie auslässt, hebt den Gewinnfaktor von 1,29 auf 1,35 und verzichtet auf 1.435 € von 8.008 €.
- **Auktionen:** Nach starken Auktionen zu kaufen brachte Gewinn (1,89), nach schwachen zu verkaufen nicht (0,96). Das passt
  zu steigenden Börsen, nicht zur Auktion. 2026 im Minus.
- **Währungen:** Beide Wege verloren auch in den Jahren vor 2024 (0,67 und 0,70). Schon eine zufällige Reihenfolge verliert
  im Mittel 17 % (drei Kreuze, 34 Monate zusammengezählt), weil die Übernachtgebühr mit zwei Prozent im Jahr über der
  Zinsdifferenz angesetzt ist.

## Nachtgebühr, nur Kosten (Auskunft, kein Test)

Capital.com nennt auf der eigenen Webseite für Hebel 1:1 keine Nachtgebühr. Auf Kirons Konto ist das nicht geprüft. Sieben
Bots mit Nacht-Trades zahlten im Rückblick mit den dort genannten Sätzen zusammen etwa 6 € im Monat bei 10 € Risiko je
Trade (unsere Tests rechneten mit 9 €). Ohne Hebel bräuchte ein Trade auf Index oder Gold im Mittel 220 bis 600 € auf dem
Konto statt 11 bis 30 €. Mit 1.000 € passen dann nur zwei bis vier Trades gleichzeitig. Das lohnt sich erst mit mehr Geld.

## Prüfung vor dem Siegel (kein Ergebnis)

Über 1.000 erfundene Welten ohne Vorteil und mit eingebautem Vorteil. Die Zahlen stehen in der Regeldatei unter
`vor_dem_siegel`. Raster 0 findet dieselben Trades wie die alten Runden, der Zins-Carry vom 10.12.2026 kommt gleich heraus.

## Grenzen

- Die Trades der Bots sind Rückblick-Trades, und die Bots wurden an 11/2024 bis 10/2026 ausgesucht.
- Der Test für den Einsatz findet einen echten kleinen Vorteil nach Holm nur in 28 bis 40 % der Fälle. Durchgefallen heißt
  dort: nicht bewiesen, nicht widerlegt.
- Beim Gold-Bot war das heutige Raster schon als gut bekannt. Neu sind nur die drei anderen Startzeiten.

## Was daraus folgt

- Der Gold-Bot läuft unverändert weiter. Vier Startzeiten nebeneinander wären ein Zwilling (`suche/VORAB_zwilling.yaml`). Der
  müsste mehr R bringen als das Original, im Rückblick bringt er etwas weniger. Ob er gebaut wird, entscheidet Kiron.
- Acht Einträge im Archiv `suche/VERWORFEN.md` (aw-*) und Lehren 70 bis 73.
- Neue Regel mit Kerzen länger als eine Stunde: vor dem Start auf Demo auch mit verschobener Startzeit rechnen.
