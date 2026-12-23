# Ergebnis Wochen-Pause (23.12.2026)

**Durchgefallen, 0 von 2.** Nach einer schwachen Wochenhälfte bis Montag auszusetzen hätte Gewinn gekostet. Die Trades, die in
die Pause gefallen wären, lagen zusammen im Plus.

**Beispiel mit 10 € je R:** Ohne Pause machen die elf Bots in den 104 Wochen +3.982 €. Setzt jeder Bot nach einem Wochen-Minus bis
Montag aus, bleiben +2.943 €, also 1.039 € weniger. Setzt die ganze Gruppe ab −5 R (−50 €) aus, bleiben +3.561 €, also 421 € weniger.
Das sind nachgerechnete Trades, kein echtes Geld.

Regel `suche/VORAB_wochen_pause.yaml`, versiegelt am 23.12.2026 um 10:29 UTC (sha256 `57edbc465e52…`), vor jeder Rechnung. Einmal
gerechnet mit `suche/wochen_pause.py`: Tests, Probelauf, Urteil in dieser Reihenfolge. Trade-Liste vom 23.12.2026 (sha256
`09084547effa…`), 2.765 Trades der elf Bots des geplanten echten Kontos, Einstieg 03.11.2024 bis 30.10.2026.

## Urteil je Fassung

R ist der Einsatz eines Trades. S ist die Summe der gesperrten Trades. Die Pause hilft nur, wenn S unter 0 liegt. T ist dieselbe Summe,
aber jeder Trade am Durchschnitt seines Bots gemessen.

| | jeder Bot für sich (`bot_woche`) | ganze Gruppe ab −5 R (`gruppe_woche`) | Hürde |
|---|---|---|---|
| gesperrte Trades | 1.017 | 425 | ab 100, erfüllt |
| Wochen mit Pause | 104 (481 Pausen) | 37 | ab 15, erfüllt |
| **S, Summe der gesperrten** | **+103,9 R** | **+42,1 R** | unter 0, **nein** |
| Hälfte 1, Hälfte 2 | +71,1 R, +32,8 R | +40,0 R, +2,1 R | beide unter 0, nein |
| Einstiege ab 01.01.2026 | +43,3 R | +0,2 R | unter 0, nein |
| T | −43,2 R | −21,5 R | |
| p gegen zufällig gelegte Pausen | 0,247 | 0,318 | |
| Holm über neun | nein (Grenze 0,0083) | nein (Grenze 0,0100) | nein |
| Probelauf brauchbar | ja | ja | erfüllt |

Die gesperrten Trades waren schwächer als der Durchschnitt (+0,10 R je Trade statt +0,14 R), aber nicht deutlicher, als es zufällig
gelegte Pausen auch schaffen. Und sie verdienten immer noch Geld.

**Was das Nein wert ist.** Verlören die Trades nach Pausenbeginn wirklich 0,15 R mehr, hätte der Zufallsvergleich das nur in 20,5 % (jeder
Bot für sich) und 7,5 % (Gruppe) der 200 Probeläufe streng genug erkannt (p höchstens 0,0056). Einen kleinen Nachteil schließt der Test
also nicht aus. Das Nein stützt sich vor allem auf S: In diesen zwei Jahren hätte die Pause Geld gekostet.

**Probelauf ohne Vorteil:** p lag in 0,5 % (jeder Bot) und 6,5 % (Gruppe) der 200 Läufe bei höchstens 0,05, erlaubt sind 10 %. Die 0,5 %
sind ungewöhnlich wenig. Mit fünf anderen Startwerten kamen 4 bis 7 % heraus (zusätzliche Kontrolle, nur mit gemischten R). Es war also
Zufall dieses Startwerts, kein Rechenfehler.

## Auskunft: der Weg des Kontos (kein Urteil)

| | ohne Pause | jeder Bot für sich | ganze Gruppe |
|---|---|---|---|
| Trades | 2.765 | 1.748 | 2.340 |
| Summe | +398,2 R | +294,3 R | +356,1 R |
| tiefstes Tal | −76,1 R | −18,5 R | −70,6 R |
| fester kleinerer Einsatz mit gleich tiefem Tal | | 24 % Einsatz: +96,8 R | 93 % Einsatz: +369,5 R |
| schlechteste Woche | −17,6 R | −8,6 R | −8,2 R |
| schlechtester Monat | −17,1 R (08/2025) | −8,2 R (06/2025) | −21,1 R (06/2025) |

**Eine Zahl spricht für die Pause je Bot:** Das tiefste Tal wäre viel flacher gewesen (−185 € statt −761 €), und ein fester kleinerer Einsatz
mit gleich flachem Tal hätte viel weniger verdient. Das ändert das Urteil nicht, so steht es vorab in der Regel. Es ist auch kein
Beweis: Es geht um ein einziges Tal (22.04. bis 28.08.2025), das zum größten Teil von der Groß-Box kam (−66,8 R). Ob zufällig gelegte Pausen
das Tal genauso verkleinern, wurde nicht gerechnet. Die Gruppen-Pause ist auch hier schlechter als ein fester kleinerer Einsatz.

## Auskunft je Bot

Summen in R. "Wochen" sind Wochen, in denen die Pause begann, auch wenn danach kein Trade mehr kam. Bei der Gruppe sind es immer 37.

| Bot | Trades | Summe ohne Pause | je Bot: gesperrt | S | Summe mit | Wochen | Gruppe: gesperrt | S | Summe mit |
|---|---|---|---|---|---|---|---|---|---|
| `gold-ausbruch4h` | 107 | +15,6 | 11 | +0,5 | +15,0 | 22 | 8 | +4,6 | +11,0 |
| `gold-cb` | 149 | +36,1 | 57 | +9,7 | +26,4 | 59 | 24 | +16,4 | +19,8 |
| `gold-grossbox` | 944 | +105,9 | 617 | +62,4 | +43,5 | 85 | 189 | +1,6 | +104,3 |
| `gold-staffel` | 149 | −1,2 | 47 | +2,9 | −4,1 | 50 | 24 | +1,7 | −2,9 |
| `gold-zonen` | 124 | +51,1 | 40 | −3,5 | +54,6 | 58 | 25 | +2,2 | +48,9 |
| `modell-indizes` | 420 | +38,7 | 11 | +0,9 | +37,8 | 35 | 9 | +1,8 | +36,9 |
| `r6-london-gbpusd` | 50 | +1,5 | 12 | +5,6 | −4,1 | 17 | 10 | +3,1 | −1,6 |
| `scalp-de40` | 129 | +66,5 | 46 | +7,8 | +58,7 | 40 | 18 | +8,4 | +58,1 |
| `scalp-us100` | 144 | +56,0 | 38 | +6,4 | +49,7 | 42 | 26 | +0,5 | +55,6 |
| `vix-sprung` | 255 | +15,5 | 35 | +5,5 | +10,0 | 16 | 45 | −0,7 | +16,2 |
| `welt-ausbruch4h` | 294 | +12,5 | 103 | +5,7 | +6,8 | 57 | 47 | +2,6 | +9,9 |

Nur bei `gold-zonen` (je Bot) und `vix-sprung` (Gruppe) lagen die gesperrten Trades im Minus, mit 40 und 45 Trades. Das ist zu wenig
für einen Schluss, und eine Auswahl einzelner Bots schließt die Regel aus.

## Wo die Regel offen war und was genommen wurde

1. Der Probelauf mit Vorteil nennt keine Zahl der Mischungen. Genommen: 500 wie ohne Vorteil, mit demselben Generator weiter. p höchstens
   0,0056 heißt dann, dass höchstens eine von 500 Mischungen so klein war.
2. "Liegt in einer anderen Woche": Genommen ist eine freie Mischung der 104 Wochen. Im Schnitt bleibt je Lauf eine Woche auf ihrem Platz.
3. Trades vom 01.11.2024 (angebrochene Woche) zählen nirgends mit. Zählten sie für die Summe der ersten Woche, wären dieselben Trades gesperrt.
4. "Einstiege ab 01.01.2026" ist in UTC gerechnet. Mit New Yorker Zeit ändert sich nichts, in den fünf Stunden dazwischen liegt kein Einstieg.
5. Ein Einstieg genau zur Zeit des Schlusses, der die Pause auslöst, ist frei, weil nur Schlüsse strikt davor zählen. Das betrifft 2 Trades
   (−2,0 R) je Bot und 6 Trades (+4,3 R) bei der Gruppe.
6. Eine Summe von 0 gilt bis auf 0,000000001 R als Gleichstand, also keine Pause. Das kam bei der Fassung je Bot in einer Woche vor.

## Folge

An keinem Bot und an keiner Kontogrenze ändert sich etwas. Einträge `wochen-pause-bot` und `wochen-pause-gruppe` ins Archiv der verworfenen
Ideen. Keine andere Grenze und keine andere Pausenlänge nachrechnen.

**Gegenprobe:** Ein zweites Programm, getrennt nur aus dem Regeltext geschrieben, fand am 23.12.2026 dieselben 1.442 gesperrten Trades (Zeile
für Zeile verglichen) und dasselbe S. Sein p mit 2.000 Mischungen liegt bei 0,242 und 0,306. Damit gilt das Ergebnis.

Gesperrte Trades: `wochen_pause_gesperrt.csv` (1.442 Zeilen). Alle Zahlen: `wochen_pause.json` und `wochen_pause_probelauf.json`. Alles liegt im
Projektordner `verbesserung/schwarm-2026-12-23/rechnung/`.
