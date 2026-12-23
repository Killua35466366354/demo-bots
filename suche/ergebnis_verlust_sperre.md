# Verlust-Sperre: Aus Verlust-Trades lernen (04.12.2026)

**Nachtrag 23.12.2026: Das Urteil (0 von 3) bleibt und wird deutlicher, die Zahlen unten sind falsch.** Die Trade-Liste enthielt falsche
Trades. Berichtigt sind elf Bots und Pine-K5, zehn Bots stehen noch mit den alten Zeilen darin.

| Sperre | veröffentlicht: Summe der gesperrten Trades, p | berichtigt |
|---|---|---|
| nach zwei eigenen Verlusten | +229,2 R, 0,22 | +325,1 R, 0,83 |
| 24 Std. nach einem vollen Stop | +159,7 R, 0,021 | +271,7 R, 0,36 |
| gelernte schlechte Tageszeit | +4,6 R, 0,34 | +13,8 R, 0,60 |

Die Pause nach zwei Verlusten hätte also rund 3.250 € statt 2.290 € gekostet (2.132 statt 2.397 gesperrte Trades). Der Gewinnfaktor wäre
dabei von 1,24 auf 1,20 gefallen und nicht gestiegen. Die 24-Stunden-Sperre lag nicht "knapp darüber", sondern weit weg von der Grenze. 2015
bis 2024 ist nicht neu gerechnet. Quelle: Projektordner `verbesserung/schwarm-2026-12-23/`, V02. Ab hier folgt der alte Text.

Keine der drei Sperren besteht. Wer nach Verlusten aussetzt, verpasst vor allem Gewinner. Die Trades, die ein Bot direkt
nach zwei eigenen Verlusten in Folge nahm, brachten in den zwei Jahren 11/2024 bis 10/2026 zusammen +229 R. Bei 10 € je R
sind das rund 2.290 €, die eine solche Sperre gekostet hätte.

- Regel: `suche/VORAB_verlust_sperre.yaml`, versiegelt am 04.12.2026 um 14:44 UTC (15:44 Uhr Berliner Zeit), sha256
  `066c8128ed0d300ca8c0c06fddeba88d48771f169a3bbe62041f385c15d68f9c`, Commit 96adb72. Erst danach wurde eine Zahl dieser
  Sperren gerechnet.
- Anlass: Kirons Nachricht vom 04.12.2026 14:38 UTC, aus Verlust-Trades zu lernen, damit derselbe Verlust nicht zwei- oder
  dreimal passiert. Gesehen hatte er einen Trade mit −20 € (Gold-Staffel, Kauf, 14:23 UTC, ein normaler Stop von 1 R).
- Rechnung: `suche/verlust_sperre.py` (rechnet nur einmal), Tests `tests/test_verlust_sperre.py`. Zahlen, Bild und
  Bild-Programm in `/mnt/project-files/komitee-wechsler-2026-12-04/verlust-sperre/` (`ergebnis.json`,
  `verlust-sperre.png`, `bild.py`).
- Daten: 7.740 Rückblick-Trades von 22 laufenden Bots (dieselben wie in `suche/wechsler.py`, ohne die zwei seit 23.11.2026
  abgeschalteten). Ein gesperrter Trade fällt einfach weg.
- Kein Bot, kein Konto, keine Order, kein Geld.

## Die drei Sperren

| Sperre | gesperrt | Summe R der gesperrten Trades | in Euro (10 € je R) | p | Gewinnfaktor vorher → nachher | Urteil |
|---|---:|---:|---:|---:|---:|---|
| Nach zwei eigenen Verlusten aussetzen | 2.397 von 7.740 | +229,2 | +2.292 € entgangen | 0,22 | 1,23 → 1,24 | durchgefallen |
| 24 Std. nach einem vollen Stop auf demselben Markt warten | 3.062 von 7.740 | +159,7 | +1.597 € entgangen | 0,021 | 1,23 → 1,37 | durchgefallen |
| Gelernte schlechte Tageszeit auslassen (Urteil nur 2026) | 235 von 3.142 | +4,6 | +46 € entgangen | 0,34 | 1,22 → 1,23 | durchgefallen |

- Alle drei Sperren hätten Trades mit einer Summe über 0 gesperrt, in beiden Hälften (zwei Verluste: +138,4 und +90,8 R,
  Stop auf dem Markt: +109,4 und +50,3 R, Tageszeit: +0,7 und +3,9 R).
- Holm über drei verlangt für das kleinste p höchstens 0,017. Die Markt-Sperre lag mit 0,021 knapp darüber und hätte auch
  sonst nicht bestanden, weil sie Gewinn kostet.
- Probelauf mit gemischten Ergebnissen je Bot: 6 % und 8 % der Läufe mit p höchstens 0,05 (Grenze 12 %). Der Test ist
  brauchbar.
- Die gelernte Tageszeit wählte fünf Bots: Gold-Staffel 18 bis 23 Uhr UTC, Krypto-Bollinger 6 bis 11 Uhr, Pine-K5 18 bis
  23 Uhr, Noise USD/JPY 6 bis 11 Uhr, 4-Std.-Ausbruch Welt 12 bis 17 Uhr. 2026 waren diese Zeiten zusammen leicht im Plus.

### Warum Aussetzen nach Verlusten nicht hilft

Ein Trade nach zwei Verlusten desselben Bots ist ungefähr so gut wie jeder andere. Die Ergebnisse eines Bots hängen von
Trade zu Trade kaum zusammen. Am stärksten trifft die Sperre gerade die Bots mit den großen Gewinnern. Gold-C/B gewinnt
nur 27 % seiner Trades, Gold-Zonen nur 16 %, dafür im Schnitt 4 R und 7 R. Vor einem großen Gewinner liegen bei ihnen oft
mehrere Verluste. Bei Gold-C/B hätte die Sperre 66 von 132 Trades ausgelassen, die zusammen +23,3 R brachten, also fast
die Hälfte seines Gewinns.

Die Markt-Sperre hebt den Gewinnfaktor, kostet aber Geld. Sie lässt sehr viele Trades aus, bei Gold 2.614 von 3.712
(70 %), bei Pine-K5 1.627 von 2.272. Diese Trades waren etwas schlechter als der Durchschnitt, aber immer noch im Plus
(Gold zusammen +108,7 R). Weniger Trades mit etwas besserer Qualität heben den Gewinnfaktor, die Summe sinkt.

### Gold-Bots allein (Auskunft, kein eigenes Urteil)

| Sperre | gesperrt von 3.712 | Summe R der gesperrten | Gewinnfaktor vorher → nachher |
|---|---:|---:|---:|
| Nach zwei eigenen Verlusten | 995 | +49,2 | 1,16 → 1,19 |
| 24 Std. nach einem Stop auf Gold | 2.614 | +108,7 | 1,16 → 1,37 |
| Gelernte Tageszeit (nur 2026, 1.500 Trades) | 94 | +2,2 | 1,21 → 1,22 |

## Erklärung mit zehn alten Jahren (05/2015 bis 10/2024)

Nur Erklärung, lässt nichts bestehen oder durchfallen (Kirons Karte vom 04.12.2026 12:01 UTC). 29.130 Trades von 20 Bots
aus der Auskunft zum Monats-Wechsel. Fehlt die Ausstiegszeit, galt das Ergebnis erst am übernächsten Tag als bekannt.

| Sperre | gesperrt | Summe R der gesperrten | p | Gewinnfaktor vorher → nachher |
|---|---:|---:|---:|---:|
| Nach zwei eigenen Verlusten | 10.793 von 29.130 | −222,8 | 0,17 | 0,95 → 0,95 |
| 24 Std. nach einem Stop auf Gold (nur Gold-Bots) | 14.050 von 17.878 | −1.503,0 | 0,002 | 0,86 → 0,98 |
| Gelernte Tageszeit (gelernt 2015 bis 2019, angesehen 2020 bis 10/2024) | 6.669 von 16.991 | −97,1 | 0,96 | 0,98 → 0,99 |

- In den alten Jahren hätte Aussetzen öfter geholfen, aber nur, weil die Bots damals verloren. Die meisten Bots wurden an
  2023 bis 2026 gefunden. Wer von einem verlierenden Bot weniger Trades nimmt, verliert weniger.
- Die Sperre nach zwei Verlusten half 2018 bis 2022 (zusammen −497 R gesperrt) und schadete 2015 bis 2017, 2023 und 2024.
  Gespart hätte sie fast nur bei Pine-K5 (−408 R) und Gold-C/B (−132 R). Bei den Vortag-Bots hätte sie +133 R und +180 R
  gekostet.
- Die Markt-Sperre auf Gold ließ vier von fünf Gold-Trades aus. Sie sparte 9 von 10 Jahren, vor allem bei Pine-K5
  (−1.274 R), und der Gewinnfaktor blieb trotzdem unter 1. Als Gold ab 2024 lief, kostete dieselbe Sperre +108,7 R. Sie
  erkennt also keine schlechten Trades, sie handelt nur weniger. Ob man ruhige Gold-Zeiten vorher erkennt, prüften heute
  schon die Kostenbremse für Pine-K5 und das Gold/Silber-Paar (`suche/ergebnis_wechsler.md`), beide ohne Erfolg.

## Starke Gold-Trades und 30 % im Monat (Auskunft, kein Test)

Kirons Bild: wenige Verlust-Trades, jeden Tag ein paar kleine Gewinne und zwei oder drei sehr starke Gold-Trades im
Monat, zusammen etwa 30 %. Gerechnet mit den 3.712 Rückblick-Trades der sechs Gold-Bots 11/2024 bis 10/2026.

- 30 % von 1.000 € sind 300 € im Monat. Bei 10 € Risiko je Trade sind das 30 R. Zwei oder drei Trades müssten je 10 bis
  15 R bringen.
- In 24 Monaten gab es über alle sechs Gold-Bots nur 2 Trades mit 10 R oder mehr und keinen mit 15 R. Trades mit 5 R oder
  mehr gab es 42, im Schnitt 1,75 im Monat.
- Die drei größten Gold-Trades jedes Monats brachten zusammen im Schnitt 16,9 R (169 €), im besten Monat 26,6 R (266 €).
  300 € kamen so in keinem Monat zusammen, noch bevor die Verluste abgezogen sind.
- Alle sechs Gold-Bots zusammen machten im Schnitt 12,8 R im Monat (128 €), ohne Grenze für die Margin und mit einem
  schlechtesten Monat von −54,8 R (−548 €).
- Viele kleine Gewinne und seltene große Gewinner schließen sich aus. Pine-K5 gewinnt 60 % seiner Trades, aber im Schnitt
  nur 1 R. Gold-Zonen gewinnt 16 %, dann im Schnitt 7 R. Die 37 größten Trades (1 % aller Gold-Trades) brachten 271 der
  306 R Gewinn. Die Gold-Bots leben also schon heute von wenigen starken Trades, und davor stehen viele kleine Verluste.

## Verlierer umdrehen (Kirons Reverse-Trade)

Nicht noch einmal gerechnet. Es ist dreimal durchgefallen (Gold-Matrix-Umkehr 0 von 8, Spiegel beim Scalping mit
Vorhersage 0 von 8, Bollinger umgedreht). Der Grund ist immer derselbe: Kosten zahlt man in beide Richtungen. Bei der
Gold-Matrix waren von 100 € Verlust 97 € Kosten. Umgedreht bleiben davon etwa 94 € Minus.

## Was daraus folgt

1. Nichts ändert sich an einem Bot. Es gibt keinen Zwilling mit Sperre.
2. Ins Archiv der verworfenen Ideen kommen die drei Sperren mit einer neuen Lehre: Nach Verlusten aussetzen verpasst die
   Gewinner.
3. Angepasst wird weiter nur über feste, vorher versiegelte Wege: die Prüfung nach 15 und 40 Trades, den Standby für
   Verlierer, den Monats-Wechsel ab Januar 2027 auf dem Papier und den Tipp der Weltvorhersage je Bot-Gruppe.
