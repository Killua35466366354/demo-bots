# Runde Angehensweisen, Ergebnis vom 22.12.2026

Neun verschiedene Wege, die Bots besser zu machen, wurden im Rückblick geprüft. Acht sind durchgefallen. Einer besteht nach
der festgelegten Regel, der Gold-Bot "4-Std.-Ausbruch" mit vier Startzeiten. Er bringt aber kaum neues Wissen und nicht mehr
Geld als der heutige Bot. Kein Bot wird geändert.

Auftrag von Kiron am 21.12.2026 23:06 UTC: "versuche die Strategien halt auch auf vielleicht ganz vielen anderen logischen
Angehensweisen zu verbessern". Regeldatei `suche/VORAB_angehensweisen.yaml`, Rechnung `suche/angehensweisen.py`. Die Regeln
standen mit Prüfsumme im Protokoll und als Commit `3e85796` im Repo, bevor gerechnet wurde (versiegelt). Einmal gerechnet.

**Wörter:** 1 R ist der Betrag, den ein Trade riskiert, bei den Demo-Bots 10 €. +2 R heißt also 20 € Gewinn. Der
Gewinnfaktor ist die Summe der Gewinne geteilt durch die Summe der Verluste, unter 1 verliert man. Das Tal ist der größte
Rückgang vom letzten Höchststand. p sagt, wie oft ein mindestens so gutes Ergebnis allein durch Zufall käme. z sagt, wie
viele übliche Schwankungen das Ergebnis über dem Zufall liegt, verlangt sind 3. Weil neun Wege neun Versuche sind, verlangt
die Holm-Regel für den besten ein p unter 0,0056.

## Ergebnis 01.01.2024 bis 30.10.2026

Hälfte 1 geht bis 31.05.2025, Hälfte 2 beginnt danach. Diese sechs Wege handeln selbst, die Zahlen sind Gewinnfaktoren.

| Weg | Urteil | Trades | gesamt | Hälfte 1 | Hälfte 2 | 2026 | p | Woran er scheitert |
|---|---|---|---|---|---|---|---|---|
| Gold-Ausbruch mit vier Startzeiten | **bestanden** | 631 | 2,15 | 1,81 | 2,60 | 2,49 | 0,0015 | |
| Bitcoin und Ether, vier Startzeiten | durchgefallen | 1.262 | 1,29 | 1,50 | 1,08 | 0,79 | 0,003 | 2026, z 2,84 |
| DAX, FTSE, Nikkei, vier Startzeiten | durchgefallen | 1.589 | 1,08 | 1,08 | 1,08 | 1,13 | 0,13 | Gewinnfaktor, Zufall |
| US-Indizes nach Anleihe-Auktionen | durchgefallen | 323 | 1,36 | 1,63 | 1,06 | 0,89 | 0,06 | 2026, Zufall |
| Währungen nach Schwung | durchgefallen | 102 | 0,65 | 0,59 | 0,71 | 0,53 | 0,82 | fast alles |
| Währungen nach Profi-Positionen | durchgefallen | 102 | 0,81 | 0,95 | 0,69 | 0,86 | 0,45 | fast alles |

Diese drei ändern nur, wie viel und welche Trades der Bots laufen. Gemessen auf 7.555 Rückblick-Trades von 21 Bots.

| Weg | Urteil | Was herauskam | p | Woran er scheitert |
|---|---|---|---|---|
| Einsatz je Bot nach seiner Schwankung | durchgefallen | ruhigere Wochen (Sharpe 3,06 statt 2,87), aber bei gleichem Tal 3.029 € statt 3.120 € | 0,36 | Hälfte 1, Zufall, weniger Euro |
| Budget je Wette (Gold, Index, Devisen, Krypto) | durchgefallen | ruhigere Wochen (Sharpe 3,29 statt 2,87), bei gleichem Tal 3.311 € statt 3.120 € | 0,07 | Hälfte 1 knapp schlechter, Zufall |
| Gelernte Zweitmeinung | durchgefallen | ließ 1.893 Trades aus, die zusammen +143 R verdienten | 0,26 | lässt Gewinn liegen |

Die Sharpe-Zahl misst den Gewinn im Verhältnis zum Auf und Ab der Wochen. Werte um 3 sind viel zu schön, weil die Bots an
denselben Jahren ausgesucht wurden. Vergleichbar ist nur neu gegen heute.

## Der bestandene Weg, ehrlich angegriffen

Der Gold-Bot schaut auf Kerzen, die je vier Stunden zusammenfassen. Heute beginnt die erste um 18 Uhr New York. Geprüft
wurde, ob die Regel auch mit Start um 19, 20 und 21 Uhr verdient hätte, und wie alle vier zusammen laufen, jeder mit einem
Viertel des Einsatzes.

| Start (New York) | Trades | Gewinnfaktor | Summe in R | tiefstes Tal in R |
|---|---|---|---|---|
| 18 Uhr (heute) | 153 | 2,37 | +23,2 | 1,6 |
| 19 Uhr | 158 | 2,30 | +22,4 | 1,7 |
| 20 Uhr | 166 | 1,91 | +19,0 | 3,5 |
| 21 Uhr | 154 | 2,10 | +19,9 | 1,5 |
| alle vier, je ein Viertel | 631 | 2,15 | +21,1 | 1,2 |

- **In Euro:** Der heutige Bot hätte 232 € in 34 Monaten gebracht bei höchstens 16 € Tal, die vier Startzeiten zusammen
  211 € bei höchstens 12 € Tal. Also etwas weniger Gewinn und ein flacheres Tal.
- **Kein Beweis, dass vier besser sind als eine:** Die Sharpe-Zahl steigt von 2,29 auf 2,48. Dafür ist p 0,25, das kann
  Zufall sein. Die festgelegte Hürde verlangte nur "höher", das war zu weich.
- **Wenig neues Wissen:** Die heutige Regel war als eine der besten aus 54.375 Fassungen der Gold-Matrix ausgesucht, auf
  denselben Jahren. Die anderen Startzeiten handeln denselben Markt an denselben Tagen, ihre Ergebnisse laufen zu etwa 0,65
  bis 0,8 mit dem heutigen Start mit. Wäre der heutige Start reines Glück, sähen die drei anderen deshalb auch gut aus.
  Rechnet man das heraus, bleibt für die drei neuen p 0,13 (nach dem Ergebnis gerechnet). Das stützt die Regel ein wenig
  und beweist sie nicht.
- **Fast nur Käufe:** 86 % der Trades sind Käufe. 2024 und 2025 kam der ganze Gewinn aus Käufen, während Gold um 27 % und
  65 % stieg. 2026 verdienten beide Richtungen, obwohl Gold bis Ende Oktober 10 % fiel.
- **Die Jahre davor:** 2015 bis 2023 hätte dieselbe Regel mit 1.607 Trades verloren (Gewinnfaktor 0,86), in sechs von neun
  Jahren. Klar verdient hat sie dort nur 2016 und 2020. Endet die starke Bewegung bei Gold, kann der Bot wieder verlieren.
- **Demo bisher:** 6 Trades seit dem 12.11.2026, +1,5 R. Das ist zu wenig für ein Urteil.
- **Rechenweg geprüft:** Ein zweites, eigenes Programm aus den rohen Kerzen findet dieselben 631 Trades und dieselbe Summe.
  Es liegt mit der Nachrechnung im Projektordner `verbesserung/angehensweisen/`.

## Warnung zum Bot für DAX, FTSE und Nikkei

Der Test, mit dem der Bot auf Demo ging, hatte einen Gewinnfaktor von 1,30. Mit Start um 19, 20 und 21 Uhr sind es 1,03, 0,96
und 1,06. Sein gutes Ergebnis hing also an der Startzeit, vor allem beim DAX.

| Markt | 18 Uhr (heute) | 19 Uhr | 20 Uhr | 21 Uhr |
|---|---|---|---|---|
| DAX | 2,13 | 1,61 | 0,83 | 1,09 |
| FTSE | 0,74 | 0,59 | 0,78 | 0,72 |
| Nikkei | 1,45 | 1,19 | 1,34 | 1,45 |

Der FTSE verliert mit jeder Startzeit, auch mit der heutigen. Der Nikkei verdient mit jeder. Jetzt nur den Nikkei zu
behalten wäre aber genau der Fehler, einen Markt hinterher auszusuchen. Auf Demo steht der Bot bei 6 Trades und −0,8 R. Er
läuft nach seinen Regeln weiter bis zum Urteil nach 40 Trades. Für echtes Geld ist er damit ein schwacher Kandidat.

## Was die anderen Wege zeigen

- **Einsatz:** Weniger Einsatz bei wilden Bots und ein festes Budget je Wette machen die Wochen ruhiger. Dürfen beide
  Fassungen auf 1.000 € höchstens 200 € zurückfallen, bringt das Budget 6 % mehr. Der Vorsprung kommt nur aus der zweiten
  Hälfte. Verteilt man die Einsätze zufällig auf die Bots, ist jede dreizehnte Verteilung genauso gut. Kein Beleg.
- **Zweitmeinung:** Ein Modell, das aus allen alten Trades lernt, erkennt die schwächeren Trades ein wenig (im Mittel 0,08 R
  statt 0,12 R). Aber auch die verdienen noch. Wer sie auslässt, hebt den Gewinnfaktor von 1,29 auf 1,35 und verzichtet auf
  1.435 € von 8.008 €.
- **Auktionen:** Die USA leihen sich Geld, indem sie Anleihen versteigern. Nach starker Nachfrage zu kaufen brachte Gewinn
  (1,89), nach schwacher zu verkaufen nicht (0,96). Das passt zu steigenden Börsen, nicht zur Auktion. 2026 im Minus.
- **Währungen:** Beide Wege verloren auch in den Jahren vor 2024 (0,67 und 0,70). Schon eine zufällige Auswahl verliert im
  Mittel 17 %, weil die Übernachtgebühr mit zwei Prozent im Jahr angesetzt ist. Der Schwung verlor mit 35 % noch mehr.

## Nachtgebühr, nur Kosten (Auskunft, kein Test)

Wer eine Position über Nacht mit geliehenem Geld hält, zahlt eine Gebühr. Laut Webseite von Capital.com fällt sie weg, wenn
man die ganze Position selbst bezahlt (Hebel 1:1). Auf Kirons Konto ist das nicht geprüft. Bei sieben Bots, die auch über
Nacht halten können, wären es im Rückblick mit den Sätzen der Webseite etwa 6 € im Monat gewesen, bei 10 € Risiko je Trade.
Unsere Tests rechneten mit 9 €, also eher zu streng. Ohne Hebel bindet ein Trade auf Index oder Gold aber im Mittel 220 bis
600 € statt 11 bis 30 €. Auf 1.000 € passen dann nur ein bis vier Trades gleichzeitig. Das lohnt sich erst mit mehr Geld.

## Prüfung vor dem Siegel (kein Ergebnis)

Über 1.000 erfundene Welten, mit und ohne eingebauten Vorteil. Die Zahlen stehen in der Regeldatei unter `vor_dem_siegel`.
Dort fehlen zwei Angaben. Ein erster Lauf der Zweitmeinung mit 40 Welten ohne Vorteil hatte p bis 0,05 in 10 % (vier Fälle),
der größere mit 140 Welten in 6 %. Und die 80 Welten mit gemeinsamen Verlust-Wochen liefen ohne die beiden Merkmale zu den
letzten Ergebnissen des Bots, weil die sonst die gemeinsame Woche verraten.

## Grenzen

- Die Trades der 21 Bots sind Rückblick-Trades, und die Bots wurden an 11/2024 bis 10/2026 ausgesucht. Unter den 21 sind
  Vortag EUR/USD und Vortag GBP/USD, die seit dem 12.12.2026 beendet sind. Sie liefern 260 der 801 R, und ihr Rückblick
  hielt der Prüfung auf 1-Minuten-Kerzen nicht stand. Alle Euro-Zahlen zu Einsatz und Zweitmeinung sind darum zu hoch.
- Der Test für den Einsatz findet einen echten kleinen Vorteil nach Holm nur in 28 bis 40 % der Fälle. Durchgefallen heißt
  dort: nicht bewiesen, nicht widerlegt.
- In der Regeldatei steht an zwei Stellen, der Zins-Carry vom 10.12.2026 sei durchgefallen. Das stimmt nur für zwei seiner
  drei Fassungen, die mit drei Kreuzen hat knapp bestanden (`suche/ergebnis_carry.md`). Die Rechnung hängt nicht daran.
  Die versiegelte Datei bleibt, wie sie ist.
- Die Wochen laufen im Programm von Donnerstag bis Mittwoch. Mit Wochen ab Montag fallen beide Einsatz-Wege genauso durch,
  Hälfte 1 sogar deutlicher (nach dem Ergebnis geprüft).

## Was daraus folgt

- Der Gold-Bot läuft unverändert weiter. Vier Startzeiten nebeneinander wären ein Zwilling (`suche/VORAB_zwilling.yaml`). Der
  müsste mehr R bringen als das Original, im Rückblick bringt er etwas weniger. Empfehlung: nicht bauen.
- Acht Einträge im Archiv `suche/VERWORFEN.md` (aw-*) und Lehren 70 bis 73.
- Neue Regel mit langen Kerzen: vor dem Start auf Demo auch mit verschobener Startzeit rechnen.
