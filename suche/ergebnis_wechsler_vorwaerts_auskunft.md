# Monats-Wechsel vorwärts: Regel versiegelt, 10 Jahre als Erklärung (04.12.2026)

**Nachtrag 23.12.2026: Zwei Dinge sind zu berichtigen, die Zählung ab Januar 2027 läuft unverändert.**

1. Punkt 4 unter "Was ab Januar gezählt wird" ist verdreht. Richtig ist: Höchstens 2,5 % der Zufallsläufe dürfen **gleich gut oder besser**
   sein als S. Die versiegelte Regel und das Programm machen es richtig, nur der Satz unten war falsch.
2. Der Hinweis aus 12/2024 bis 10/2026, der zu dieser Regel führte (79,6 R je Sieger-Platz gegen 23,8 R, besser in 16 von 23 Monaten, siehe
   `suche/ergebnis_wechsler.md`), stand auf falschen Trades. Mit der richtigen Liste sind es bei den laufenden Bots 46,1 gegen 28,7 R,
   besser in 12 von 23 Monaten, p 0,125. Das ist von Zufall nicht sicher zu trennen.

Die zehn alten Jahre unten sind nicht neu gerechnet. Ein Urteil gibt es noch nicht, es kommt frühestens am 05.07.2027. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, M09 und V03. Ab hier folgt der alte Text.

Ab Januar 2027 zählen jeden Monat auf dem Papier die drei Bots mit der höchsten Summe R im Vormonat. Das Urteil kommt
frühestens am 05.07.2027. In den zehn alten Jahren 05/2015 bis 10/2024 brachte ein Sieger-Platz +26 R, ein
Durchschnitts-Bot −47 R. Das Plus kam aber ganz von den beiden Vortag-Bots, die an genau diesen Jahren gefunden wurden.
Das ist nur Erklärung und lässt nichts bestehen oder durchfallen.

- Regel: `suche/VORAB_wechsler_vorwaerts.yaml`, versiegelt am 04.12.2026 um 13:18 UTC (14:18 Uhr Berliner Zeit),
  sha256 `f571c7075407afe9be29719502325968082ff4eb95b7c865f0e8fd22d0c1f44b`, Commit 391171d. Erst danach wurde eine
  Zahl dieser Regel gerechnet.
- Anlass: Kirons Wahl vom 04.12.2026 13:11 UTC auf der Karte "Soll der Monats-Wechsel ab Januar ohne Geld mitgezählt
  werden?": "Ja, mit 10 Jahren als Erklärung".
- Rechnung vorwärts: `suche/wechsler_vorwaerts.py` mit Tests `tests/test_wechsler_vorwaerts.py`. Rechnung der
  Erklärung: `/mnt/project-files/komitee-wechsler-2026-12-04/zehn-jahre/` (`ausfuhr.py`, `rechnen.py`,
  `ergebnis_zehn_jahre.json`, `trades/`).
- Kein Bot, kein Konto, keine Order, kein Geld.

## Was ab Januar gezählt wird

1. Vor jedem Monat M ab 2027-01 stehen die drei Gewählten fest. Es sind die drei Bots mit der höchsten Summe R im
   Vormonat, bei Gleichstand der mit mehr Trades, dann der Name. Gelesen wird der Stand von `journal/vergleich.json`
   und den Trade-Dateien im letzten Commit auf main vor dem 1. Tag des Monats. So kann niemand nachträglich wählen.
2. Nicht mit dabei sind Bots im Standby, abgeschaltete Bots, der Nikkei-Scalper (misst nur in Prozent) und Bots, die
   nur Trades anderer Bots nachbilden (buendel9, gold-buendel, v1-wachsend, gold-cb-long).
3. Gemessen wird je Platz. S ist die Summe R der drei Gewählten geteilt durch 3. A ist ein Durchschnitts-Bot. Dazu
   kommen 2.000 Läufe mit drei zufälligen Bots aus denselben Kandidaten.
4. Bestanden nach sechs Monaten, wenn S über A liegt, S in mindestens 4 von 6 Monaten besser ist und S höchstens 2,5 %
   der Zufallsläufe unter sich hat (p höchstens 0,025). Bei p zwischen 0,025 und 0,20 zählt dieselbe Regel bis Dezember
   2027 weiter, mit 8 von 12 Monaten. Sonst verworfen.
5. Auch ein Bestehen bewegt kein Geld. Es folgt nur eine Karte an Kiron.

`python -m suche.wechsler_vorwaerts --wahl 2027-01` zeigt ab dem 01.01.2027 die drei Gewählten eines Monats. Dafür braucht
der Klon die volle Geschichte (`git fetch --unshallow`).

## Erklärung mit zehn alten Jahren

Dieselbe Regel auf 114 Monaten von 05/2015 bis 10/2024, mit 20 Bots aus der 10-Jahre-Auskunft des Bot-Rats. Je Monat
waren 11 bis 19 Bots Kandidaten. Die Trades kommen aus demselben Rechen-Code wie dort. Für jeden der 20 Bots stimmen
Trades und Summe R je Jahr mit `bot-rat/2026-12-04/zehn-jahre/zehn_jahre.json` überein. Der Monat ist der Monat des
Ausstiegs, für die Vortag-, London-, Rücksetzer-, Noise- und Eröffnungs-Bots der Monat des Einstiegs, weil ihre Rechnung
keine Ausstiegszeit liefert. Diese Bots schließen meist am selben oder nächsten Tag. Der Nikkei-Scalper fehlt, weil er
nur in Prozent misst. Der DAX-Scalper zählt nur bis 14.06.2020, weil die DAX-Kerzen danach bis 12/2023 fehlerhaft sind.

| | Summe R je Platz | in Euro bei 10 € je R |
|---|---:|---:|
| Sieger-Platz (die Regel) | +26,2 | +262 € |
| Durchschnitts-Bot | −47,4 | −474 € |
| 3 zufällige Bots (Mitte der 2.000 Läufe) | −47,1 | −471 € |
| 3 Bots mit den meisten Trades im Vormonat | −403,0 | −4.030 € |

Der Sieger-Platz war in 67 von 114 Monaten besser als der Durchschnitts-Bot. Er lag über 94,5 % der Zufallsläufe
(p 0,055). Mit der Hürde, die ab Januar gilt (p höchstens 0,025), hätte das nicht gereicht.

Rendite pro Monat für drei Plätze mit je 10 € je R auf ein Konto mit 1.000 €: etwa +0,7 % mit der Regel, etwa −1,2 %
mit drei Durchschnitts-Bots. Das ist weit unter Kirons Ziel von 10 bis 15 % je Bot.

### Je Jahr

| Jahr | Monate | Sieger-Platz R | Durchschnitts-Bot R | fleißigste 3 R | Monate besser | p |
|---|---:|---:|---:|---:|---:|---:|
| 2015 (ab Mai) | 8 | +10,1 | −1,3 | −14,8 | 5 | 0,20 |
| 2016 | 12 | −6,3 | +9,7 | +23,5 | 6 | 0,84 |
| 2017 | 12 | +42,6 | −2,4 | −24,7 | 11 | 0,0005 |
| 2018 | 12 | +0,2 | −15,5 | −118,3 | 9 | 0,19 |
| 2019 | 12 | +5,8 | −26,8 | −138,4 | 10 | 0,046 |
| 2020 | 12 | −13,0 | −1,7 | −2,2 | 5 | 0,79 |
| 2021 | 12 | −12,4 | −0,3 | −2,7 | 4 | 0,88 |
| 2022 | 12 | −19,6 | −14,4 | −71,0 | 5 | 0,67 |
| 2023 | 12 | +6,7 | −1,5 | −29,4 | 6 | 0,31 |
| 2024 (bis Okt.) | 10 | +12,0 | +6,8 | −25,0 | 6 | 0,37 |

Besser als der Durchschnitts-Bot in 6 von 10 Jahren (2015, 2017, 2018, 2019, 2023, 2024), schlechter 2016 und 2020 bis
2022.

### Woher das Plus kommt

Beitrag der gewählten Bots zur Summe des Sieger-Platzes (R je Platz, wie oft gewählt):

- Vortag EUR/USD +69,7 R (50 Mal) und Vortag GBP/USD +53,8 R (51 Mal), zusammen +123,5 R.
- Krypto-Bollinger +11,2 R (28 Mal), die übrigen elf Bots je zwischen −3 und +2 R.
- Pine-Gold K5 −78,2 R (31 Mal), die Gold-Bots C/B, Staffel, Zonen und Groß-Box zusammen −27,3 R.

Ohne die Beiträge der beiden Vortag-Bots stünde der Sieger-Platz bei etwa −97 R. Die Regeln der beiden Vortag-Bots
wurden an diesen alten Jahren gefunden (Feld suchjahre der 10-Jahre-Auskunft, bei EUR/USD an 2015 bis 2020). 2017 bis
2019 gewannen sie in 27 und 28 von 36 Monaten, darum standen sie oft oben und blieben dort. Das ist kein Beleg für den
Wechsel, sondern für die Jahre, an denen sie gesucht wurden. Live lagen beide bei −2 R oder schlechter und stehen seit
dem 03.12.2026 im Standby. Ab Januar zählen sie darum nicht mit, solange sie im Standby sind.

Der Durchschnitts-Bot ist vor allem wegen Pine-Gold K5 im Minus. Pine-K5 verlor in den ruhigen Gold-Jahren viel (siehe
`suche/ergebnis_wechsler.md`) und zieht den Durchschnitt um etwa −91 R nach unten. Die Regel wählte Pine-K5 31 Mal nach
einem guten Monat. In 19 dieser 31 Monate verlor er, zusammen −235 R. Bots mit sehr vielen Trades schwanken stark von Monat zu
Monat. Nach einem Glücksmonat landen sie oben und fallen danach zurück.

### Warum die schlechten Jahre schlecht waren

Die schlechtesten Monate des Sieger-Platzes waren 02/2018 (−20,9 R), 06/2020 (−18,6 R), 07/2016 (−14,8 R), 07/2023
(−13,6 R), 09/2016 (−12,3 R), 10/2022 (−11,6 R), 09/2021 (−11,5 R) und 03/2020 (−10,5 R). In sieben dieser acht Monate war
Pine-K5 unter den Gewählten, in drei die Groß-Box. Es sind Monate, in denen der Markt drehte, etwa der Kurssturz im
Februar 2018, der Corona-Absturz im März 2020 und der Monat nach dem Brexit-Votum im Juli 2016. Wer im Vormonat vom
Trend lebte, verlor dann im nächsten. Die Regel schaut nur einen Monat zurück und kann eine Wende nicht erkennen.

Die guten Jahre 2017 bis 2019 waren die Jahre, in denen die Vortag-Bots fast jeden Monat gewannen und darum Monat für
Monat vorn blieben. 2023 und 2024 kamen die Gold-Bots dazu, als Gold zu steigen begann.

## Zum Vergleich: die Auskunft 11/2024 bis 10/2026

In `suche/ergebnis_wechsler.md` steht dieselbe Idee auf den zwei jüngsten Jahren. Versiegelt war dort nur die Summe:
die drei Sieger 238,8 R gegen 512,6 R aller Bots zusammen, besser in 8 von 23 Monaten. Erst nach dem Ergebnis gerechnet:
je Platz 79,6 R gegen 23,8 R, besser in 16 von 23 Monaten. Auch diese Jahre waren für viele Bots Suchjahre. In den
zehn alten Jahren war der Vorsprung je Monat etwa ein Viertel so groß (0,6 R statt 2,4 R je Monat und Platz).

## Was daraus folgt

1. Nichts ändert sich an einem Bot. Die Zählung ab Januar läuft auf dem Papier.
2. Die zehn alten Jahre machen den Wechsel weder besser noch schlechter. Sie zeigen, dass er an Wendepunkten verliert und
   dass sein Plus dort vor allem von Bots in ihren Suchjahren kam.
3. Der Tipp der Weltvorhersage je Bot-Gruppe ist getrennt davon und bewegt kein Geld, bevor die Komitee-Ordnung Regel 1
   erfüllt ist (30 aufgelöste Vorhersagen besser als die Grundquote, ein versiegelter Bremstest, Kirons Ja auf einer
   Karte). Er wird mit dem Zukunfts-Radar und dem Prognose-Buch abgesprochen.
