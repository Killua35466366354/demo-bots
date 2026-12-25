# Nach einem Verlust nur im passenden Moment umdrehen, länger drinbleiben, nachlegen (25.12.2026)

Kirons Aufträge vom 25.12.2026, 17:28 UTC: das Umdrehen nach einem Verlust "ein bisschen spezifischer machen, sodass du dann nicht immer direkt
umdrehst, sondern eventuell abschätzt, wann du immer umdrehen solltest", dazu "länger drin bleiben als 1 Stunde, wenn es im Minus ist, und
gucken, ob das was bringt", so früh wie möglich im Plus raus, schlechte Einstiege lassen oder umdrehen.

**Ergebnis: Den passenden Moment zum Umdrehen kann man nicht abschätzen, beide Regeln sind durchgefallen. Bestanden hat Nachlegen: Kommt ein Trade
nach einem halben R Minus zurück ins Plus, lohnt ein zweiter Einsatz. Kein laufender Bot ändert sich.**

Regel in `suche/VORAB_umdrehen_wahl.yaml` (Siegel im Protokoll), Programm `suche/umdrehen_wahl.py`, Trades und Gegenrechnung im Projektordner
`verbesserung/umdrehen-2026-12-25/`. Beispiele in Euro mit 5 € Risiko je Trade (1 R).

## Das Urteil 01/2024 bis 10/2026

| Regel | Trades | Summe | Gewinnfaktor | 2024, 2025, 2026 | p | Urteil |
|---|---|---|---|---|---|---|
| U1, nur in den 20-Tage-Trend umdrehen, wenn kein Bot dagegen steht | 155 | −9,3 R (−46 €) | 0,91 | +9,9, +2,2, −21,4 | 0,65 | durchgefallen |
| U2, gelernte Schätzung aus 31 Merkmalen, die besten 30 von 100 | 372 | −14,1 R (−70 €) | 0,94 | +2,6, −17,3, +0,6 | 0,65 | durchgefallen |
| nach jedem Verlust umdrehen (Auskunft) | 950 | −21,5 R (−107 €) | 0,97 | | | |
| Z1, nachlegen nach dem Comeback | 695 | +149,6 R (+748 €) | 1,61 | +82,0, +51,2, +16,4 | 0,005, nach Holm 0,016 | bestanden |

U1 und U2 wählten nicht besser aus als der Zufall (p 0,51 und 0,47), obwohl beide in den Lernjahren klar im Plus lagen. U1 ohne die Groß-Box:
111 Trades, −1,3 R.

## Was an Z1 echt ist und was nicht

- Ein zweites Programm (`gegenrechnung.py`) kommt auf dieselben 695 Trades und dieselbe Summe. Auf Gold mit Minuten-Kerzen 460 Trades, +108,0 R,
  Gewinnfaktor 1,63.
- **Ein einziger Trade bringt 31,3 R** (`scalp-us100`, 19.01.2024). Dort war der Kurs nach dem Signal schon wieder kurz vor dem Stop, der zweite
  Einsatz wurde dadurch riesig. Darauf darf man nicht bauen. Ohne ihn sind es **+118,3 R (rund +592 €, 17 € im Monat)**, Gewinnfaktor 1,49, 2024 bis
  2026 +50,6, +51,2 und +16,4. Ein Bot braucht eine Grenze: kein zweiter Einsatz, wenn der Kurs wieder schlechter steht als beim ersten Einstieg.
  Damit wären es 655 Trades, +135,5 R, Gewinnfaktor 1,62, größter Trade 8,4 R (nachträglich gerechnet, darum nur Auskunft).
- **Ein Teil ist einfach mehr Einsatz.** Hätten alle Bots überall 16 % mehr Einsatz gehabt (gleich viel zusätzliches Risiko), wären es +81 R gewesen.
  Nachlegen bringt je Einsatz 0,17 R statt 0,12 R, der eigene Beitrag ist also rund 37 R (rund 187 €).
- Der tiefste Rückgang aller 14 Bots wächst von 47,0 auf 57,3 R (von 235 auf 287 €), mit 16 % mehr Einsatz überall wären es 54,3 R.
- 44 von 100 zweiten Einsätzen gewinnen. In 260 Fällen verlieren beide Einsätze.
- Der Vorteil ist 2026 deutlich kleiner. Am meisten kommt von `gold-grossbox` (323 Trades), `gold-cb` (79) und `gold-zonen` (53). Ohne die Groß-Box, die
  jetzt nur noch mit dem Tagestrend handelt, +109,0 R in 372 Trades.
- Die Marken sind nicht herausgepickt: Mit 0, 0,25, 0,5 und 1,0 R als Rückkehr liegt der Gewinnfaktor ab 2024 bei 1,42 bis 1,60, in den Lernjahren bei
  1,38 bis 1,48. Trades, die nie tief im Minus waren, bringen beim Nachlegen viel weniger (Lernjahre 1,01 bis 1,05, ab 2024 1,14 bis 1,26).
- Mit 0 bis 60 Minuten Verspätung +119 bis +147 R.
- Echte Demo-Trades seit dem 02.11.2026: 66 Fälle, +6,8 R, Gewinnfaktor 1,26. Ohne die beiden Pine-Bots 39 Fälle, +2,1 R. Fast alles stammt von zwei
  Trades von `gold-cb`. Das ist zu wenig für ein Urteil.
- Nachrichten (nur Auskunft): Beim Nachlegen 24 Stunden nach einem großen US-Termin 72 Trades, +21,5 R, in den 24 Stunden davor 76 Trades, +1,4 R. Ein
  Zusammenhang mit lauten Nachrichtentagen ist weder bei U1 noch bei Z1 erkennbar.

## Länger drinbleiben oder früher raus (nur Auskunft)

4.477 Trades von 01/2024 bis 10/2026, Änderung gegenüber dem, was die Bots selbst machen:

| Steht der Trade so lange im Minus, dann raus | Änderung | Lernjahre |
|---|---|---|
| nach 1 Stunde | −175 R (−876 €) | −177 R |
| nach 4 Stunden | −145 R (−723 €) | −72 R |
| nach 8 Stunden | −78 R (−391 €) | −93 R |
| nach 12 Stunden | −36 R (−182 €) | −32 R |
| nach 1 Tag | −7 R (−36 €) | −25 R |
| nach 3 Tagen | −4 R (−22 €) | +1 R |

- War der Trade im Minus und kommt zurück, dann gleich raus: alle 12 Fassungen im Minus, −124 bis −362 R. Nach X Stunden im Minus die erste Gelegenheit
  im Plus nehmen: alle 15 Fassungen im Minus, −6 bis −162 R.
- Länger drinbleiben als der Bot selbst (`erkunden/laenger.py`): 765 Trades, die ein Bot im Minus schloss, ohne dass der Stop fiel. 1 Stunde bis 5 Tage
  länger bringt zwischen −3,5 und +25,1 R, in den Lernjahren −13,5 bis −49,3 R. Nichts davon ist mehr als Zufall.
- Einstiege klar gegen den 20-Tage-Trend: ab 2024 875 Trades, +56 R. Weglassen kostet also, umdrehen auch (−96 R). Nur bei der Groß-Box sind sie
  schlecht (−26 R), dort fallen sie seit dem 25.12.2026 weg.

## Was man daraus lernt

Ein Trade, der aus dem Minus zurückkommt, verdient danach am meisten. Genau dort auszusteigen, weil man erleichtert ist, kostet am meisten. Die Bots
machen es mit ihren eigenen Ausstiegen schon richtig.

Nicht wiederholen auf denselben Jahren: Umdrehen nach einem Verlust mit irgendeiner Auswahl, frühe Ausstiege aus dem Minus oder beim Comeback,
länger drinbleiben als der Bot, andere Marken fürs Nachlegen. Weiter geht es mit Z1 nur als Übungs-Bot nach Regel 14, nach Absprache mit dem Bot-Rat.
