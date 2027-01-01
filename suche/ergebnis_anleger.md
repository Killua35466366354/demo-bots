# Wer verkauft gerade und warum? (02.01.2027)

**0 von 4 Fassungen ganz bestanden, eine reicht zum Mitzählen auf Papier.** Steigt Gold an einem schlechten Börsentag, liefen Käufe auf
Aktien-Indizes in den fünf Tagen danach dreimal so gut wie sonst. Fällt Gold mit, brachten sie fast nichts. Kein Bot ändert sich.

Kirons Auftrag vom 01.01.2027, 22:25 UTC: erkennen, "wie die Menschenmassen sich da so, verhalten und wie die reagieren", was "Papiergold" ist und "wie würden
Leute Panik verkaufen". Regeldatei `VORAB_anleger.yaml` (sha256 9a37c026…), versiegelt und gepusht (2463984a), danach einmal gerechnet. Programm
`suche/anleger.py`, Zahlen in `ergebnis_anleger.json`. Daten: Trades der 16 Bots mit berichtigter Uhr, Wochenberichte der US-Aufsicht CFTC.

| Zeichen | mehr Einsatz, Trades und R | weniger Einsatz, Trades und R | alle anderen | Mehrgewinn im Monat, Lernjahre | Mehrgewinn im Monat ab 2024 | p | p nach Holm | p je Bot |
|---|---|---|---|---|---|---|---|---|
| Art des Verkaufs (nur Index-Käufe) | 218, +0,29 | 531, +0,03 | +0,12 | +2,1 € | **+5,7 €** | 0,028 | 0,11 | 0,014 |
| Wer steigt aus (Käufe, alle Märkte) | 685, +0,07 | 664, +0,11 | +0,13 | +4,8 € | −2,1 € | 0,72 | 1,00 | 0,69 |
| Klemme bei Gold (Verkäufe) | – | 0 | +0,12 | +1,3 € | 0,0 € | 1,00 | 1,00 | 1,00 |
| alle drei | 732, +0,18 | 1.144, +0,07 | +0,12 | +7,7 € | +4,8 € | 0,24 | 0,73 | 0,18 |

Mehrgewinn heißt auf 1.000 € mit 0,5- bis 1,5-fachem Einsatz, minus dasselbe Gesamtrisiko gleichmäßig verteilt. Der normale Gewinn lag bei 78 € im Monat.
Streng gelesen, freundlich sind es +5,8, −2,3, 0 und +4,7 €.

## Art des Verkaufs

- Mehrgewinn über null in allen Teilen: 2015 bis 2018 +54 € (davon 2018 +101 €, 2016 und 2017 im Minus), 2022/23 +106 €, 2024 +4 €, 2025 +106 €, 2026 +84 €. Ganz bestanden ist es nicht, weil vier Fassungen
  zugleich geprüft wurden und Holm dafür p höchstens 0,0125 verlangt.
- Ab 2024 gab es 15 Verkaufstage mit steigendem und 40 mit fallendem Gold. Zwei davon (01.08.2025 und 29.07.2026) brachten gut die Hälfte des Mehrgewinns. Fast alles
  kommt vom US100. Das ist wenig Stoff für ein Urteil.
- Die Kehrseite: Nach dem 08.04.2025 (Zollpause) und dem 22.10.2026 hätte der halbe Einsatz große Gewinner halbiert (−21 und −34 €).
- Gerechnet mit 0,29 R sind das 1,43 € je Trade bei 5 € Einsatz, in ruhigen Zeiten 0,46 €, nach "alles wird verkauft" 0,16 €.
- Ein zweites Programm auf eigenem Weg kam bei allen 14.897 Trades auf denselben Einsatz und auf 194 € Mehrgewinn in 34 Monaten.
- Es zählt ab dem 04.01.2027 an den echten Demo-Trades mit (`VORAB_anleger_papier.yaml`), Blicke am 05.07.2027 und 03.01.2028.

## Gold wird heute mitverkauft

Ein Verkaufstag ist ein Tag, an dem der US500 um mindestens 1,5 übliche Tagesbewegungen fällt.

| Zeit | Verkaufstage | Gold fiel mit | US500 zehn Tage nach "Gold stieg" | US500 zehn Tage nach "Gold fiel mit" |
|---|---|---|---|---|
| 2015 bis 2018 | 56 | 20 (36 %) | +1,0 % | +0,4 % |
| 2022 und 2023 | 45 | 26 (58 %) | +1,1 % | −1,0 % |
| 2024 bis 10/2026 | 55 | 40 (73 %) | +1,9 % | +0,8 % |

Gold selbst stieg ab 2022 in den zehn Tagen nach einem Verkaufstag im Mittel um 0,6 bis 0,8 %, gleich welcher Art. Eine Regel für Gold folgt daraus nicht.

## Die Wetten an der Terminbörse helfen dem Einsatz nicht

In den Lernjahren kauften die Bots besser, nachdem Anleger ausgestiegen waren, und schlechter nach bloßen Rückkäufen. Ab 2024 war es umgekehrt, vor allem bei
Dollar/Yen und in 2026. Die Klemme bei Gold kam ab 2024 kein einziges Mal vor, weil die Spekulanten nie im untersten Fünftel standen. Die Berichte taugen als
Erklärung, nicht als Grund für Einsatz.

Nicht noch einmal auf denselben Jahren rechnen: andere Grenzen für den Verkaufstag, andere Haltetage, andere Fünftel der Wetten.
