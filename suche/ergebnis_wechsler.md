# Komitee-Wechsler: Bots je nach Marktlage abwechseln (04.12.2026)

**Nachtrag 23.12.2026: Der Vorsprung der Vormonats-Sieger ist kleiner als unten steht und nicht mehr sicher von Zufall zu trennen.** Die
Trade-Liste enthielt falsche Trades, vor allem Gewinne der Vortag-Bots, die es so nicht gab. Je Platz über 23 Monate:

| Bots | Sieger-Platz | Durchschnitts-Bot | besser in | p |
|---|---|---|---|---|
| veröffentlicht, 24 Bots | 79,6 R | 23,8 R | 16 von 23 Monaten | 0,003 |
| richtige Liste, alle 24 | 39,1 R | 4,2 R | 12 von 23 | 0,026 |
| richtige Liste, 19 laufende | 46,1 R | 28,7 R | 12 von 23 | 0,125 |

- Als Summe sind es 117,2 gegen 90,8 R (alle) und 138,4 gegen 477,2 R (laufende) statt 238,8 gegen 512,6 R.
- Die Kontrolle "die drei mit den meisten Trades" bringt bei den laufenden Bots 59,6 R je Platz statt 3,9 R und liegt damit vor den Siegern.
- Wechsel-Karte: Alle Bots zusammen kommen auf +147 R statt +590 R, die laufenden allein auf +533 R. Die Devisen liegen bei −245 R statt
  +207 R. Das ist die strengste Lesart, die Wahrheit liegt dazwischen.
- Pine-K5 ohne Bremse hat mit richtiger Uhr 3.174 Trades, +45,5 R und Gewinnfaktor 1,03 statt 3.297, +24,6 R und 1,01. Die Kostenbremse ist
  nicht neu gerechnet.

Die vier Urteile (alle durchgefallen) hängen nicht an der Vormonats-Auskunft und bleiben. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V03 und B14. Ab hier folgt der alte Text.

Regeldatei `suche/VORAB_wechsler.yaml`, versiegelt 04.12.2026 12:22 UTC (sha256 103685369c4f…, Commit 94be46c), Rechnung
`suche/wechsler.py`, Zahlen in `/mnt/project-files/komitee-wechsler-2026-12-04/ergebnis.json`. Urteil nur im Fenster
01.01.2024 bis 30.10.2026 (34 Monate), 10 € je R, also 1 R = 1 % eines Kontos mit 1.000 €. Die Jahre 2015 bis 2023
sind nur Erklärung (Kirons Wahl vom 04.12.2026 12:01 UTC). Kirons Auftrag vom 04.12.2026 12:03 UTC: Bots pro Monat
abwechseln, Gold auch in ruhigen Zeiten handeln, die Weltvorhersage dazunehmen. Protokoll der Sitzung in
portfolio-manager `board/komitee/sitzungen/2026-12-04-wechsler.md`.

**Ergebnis: Alle vier Prüfungen sind durchgefallen.** Kein Schalter und kein neuer Gold-Handel hat im Urteilsfenster
etwas Sicheres gebracht. Kein Bot ändert sich. Gemessen wurden −0,4 bis +1,1 % Rendite pro Monat auf 1.000 €. Kirons
Ziel von 10 bis 15 % pro Monat je Bot (Kiron am 21.11.2026 im Demo-Strategien-Thread: "ganz viele Strategien und Bots
machen, die 10, 15% plus machen") und die 10 % der Komitee-Ordnung zeigt keine der vier Prüfungen.

## Die vier Prüfungen

| Prüfung | Trades | Gewinnfaktor | Summe R | Euro | Rendite pro Monat | 1. Hälfte | 2. Hälfte | 2026 | 1,5-fache Kosten | p | Holm | Urteil |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pine-K5 ohne Bremse (Vergleich) | 3297 | 1,013 | +24,6 | +246 € | +0,7 % | 0,90 | 1,16 | 1,18 | 0,96 | | | |
| Kostenbremse Pine-K5 | 2720 | 1,027 | +38,2 | +382 € | +1,1 % | 0,87 | 1,15 | 1,18 | 0,98 | 0,29 | nein | durchgefallen |
| US-Kauf-Bots ohne Schalter (Vergleich) | 317 | 2,52 | +37,8 | +378 € | +1,1 % | 1,89 | 4,20 | 2,61 | | | | |
| US-Trendschalter (W1) | 295 | 2,82 | +37,0 | +370 € | +1,1 % | 2,13 | 4,20 | 2,61 | | 0,13 | nein | durchgefallen |
| Gold/Silber-Paar täglich | 18 | 0,53 | −6,6 | −66 € | −0,2 % | 0,44 | 0,59 | 1,56 | 0,51 | 0,77 | nein | durchgefallen |
| Gold/Silber-Paar 4 Std. | 45 | 0,43 | −13,1 | −131 € | −0,4 % | 0,59 | 0,34 | 0,58 | 0,40 | 0,93 | nein | durchgefallen |

Holm über alle vier (Stufen 0,0125, 0,0167, 0,025, 0,05): keine besteht. Das kleinste p ist 0,13.

Gegenproben: Der eigene Pine-Lauf mit Faktor 1 gibt dieselben Zahlen wie die Bot-Rat-Ausfuhr (3297 Trades, +24,64 R).
Die fünf US-Bots aus der Ausfuhr stimmen mit den gespeicherten Testdateien in Zahl der Trades, Gewinnfaktor und
Summe R überein.

### 1. Kostenbremse Pine-K5 (Gold in ruhigen Zeiten nicht handeln)

Pine-K5 lässt einen Trade aus, wenn der Spread beim Einstieg mehr als 10 % von 1 R ausmacht. Das passiert, wenn Gold
ruhig ist.

- Im Urteilsfenster fielen 577 Trades weg (17,5 %), zusammen −13,6 R. Ein zufälliges Streichen von 577 Trades bringt
  im Mittel +20,2 R. Der Unterschied ist zu klein (p 0,29). 2026 griff die Bremse nie, 2025 bei 6 % der Trades.
- An der Untergrenze von 4 Spreads (Spread = 25 % von 1 R) lagen im Urteilsfenster nur 11 Trades (0,3 %), 2015 bis
  2019 dagegen 20 bis 47 % je Jahr.
- Mit 1,5-fachen Kosten verliert Pine-K5 auch mit Bremse (0,98).
- **Warum und wann (2015 bis 2023, nur Erklärung):** In den ruhigen Gold-Jahren 2015 bis 2019 (mittlere Tagesspanne
  11 bis 17 $) verlor Pine-K5 ohne Bremse 1.067 R, das wären etwa 10.670 € bei 10 € je R. Die Bremse hätte dort 90 bis
  99 % der Trades ausgelassen und nur 34 R verloren. Über 2015 bis 2023 wären es −188 R statt −1.433 R gewesen. Die
  Bremse wäre also ein Schutz für ruhige Jahre, kein Gewinnbringer. Die Schwelle von 10 % war dabei nicht blind, die
  schlechten Jahre 2015 bis 2019 waren vor dem Siegel bekannt (Seite "Alle Bots in 2 Jahren"). Die Trades, die sie durchlässt, verlieren in den
  Jahren 2020, 2022 und 2023 trotzdem.
- Der Zwilling, der die Bremse vor dem Öffnen prüft und den frei werdenden Platz nutzt, käme im Urteilsfenster auf
  2744 Trades, Gewinnfaktor 1,034, +48 R (nur Auskunft). Kirons Hand-Ausstiege live sind im Rückblick nicht enthalten.
- Beitrag zum Ziel: keiner, solange Gold so stark schwankt wie 2026. Nächstes Urteil: keins, die Idee steht im Archiv.
  Als Beobachtung bleibt der Kostenanteil je R auf der Seite der Bots sinnvoll.

### 2. US-Trendschalter mit der Kursregel W1 aus dem Markt-Wetter

Williams %R, VIX-Sprung US, die zwei Rücksetzer US500/US100 und Nasdaq Noise long pausieren einen Monat, wenn der
S&P 500 am Ende des Vormonats unter dem Schnitt seiner letzten 10 Monatsschlüsse lag (W1 aus `journal/marktwetter.json`
im Repo portfolio-manager). W1 ist eine reine Kursregel des Markt-Wetters, keine Vorhersage des Prognose-Buchs.

- Im Urteilsfenster warnte W1 nur vor April 2025, Mai 2025 und April 2026. Die 22 dort gestrichenen Trades brachten
  zusammen +0,84 R. Der Schalter hat also Gewinn gestrichen. p 0,13 im Vergleich mit allen 5.984 möglichen
  Monatsauswahlen.
- **Warum und wann (2015 bis 2023):** W1 warnte in 22 Monaten. Ohne Schalter brachten die US-Bots in diesen Jahren
  +37,2 R, mit Schalter nur +22,1 R. 2020 kostete der Schalter 5 R, 2022 3 R. Diese Bots kaufen Rücksetzer, und nach
  einem Einbruch erholen sich die Kurse oft schnell. Ein Trendsignal, das nach dem Fall warnt, kommt für sie zu spät.
- Richtung: Williams %R und VIX-Sprung US haben in der Ausfuhr 909 Käufe und keinen Verkauf. Die Ausfuhr der
  Rücksetzer- und Noise-Trades (423 Trades) hat kein Richtungsfeld. Laut ihrer Regel (`suche/VORAB_runde5.yaml`,
  trend_ruecksetzer) dürfen die Rücksetzer unter dem 200-Tage-Schnitt auch verkaufen, wie oft, zeigt die Ausfuhr nicht.
  Alle Trades blieben drin. Der erste Lauf um 12:24 UTC schrieb `verkaeufe: 137`, das waren die Verlust-Trades dieser
  drei Bots (Vorzeichen der Rendite statt Richtung). Behoben in `wechsler.py`, neu gerechnet, sonst blieb jede Zahl
  gleich (alter Lauf in `ergebnis_lauf1_1224utc.json`). Das Urteil hängt nicht daran.
- Ende November 2026 warnte W1. Weil der Schalter durchgefallen ist, folgt daraus für Dezember nichts.
- Beitrag zum Ziel: negativ. W1 hilft diesen Bots nicht. Nächstes Urteil: keins.

### 3. und 4. Gold/Silber-Paar (Gold handeln, wenn es nicht läuft)

Kauf des billigeren und Verkauf des teureren Metalls, wenn das Verhältnis Gold zu Silber zwei Standardabweichungen vom
Schnitt abweicht. Ausstieg bei Rückkehr zum Schnitt, bei 3,5 Standardabweichungen oder nach der Haltezeit.

- Täglich 18 Trades, 4 Std. 45 Trades im Urteilsfenster, beide klar im Minus und schlechter als zufällige Einstiege
  im ganzen Fenster (z −0,7 und −1,45).
- Das Verhältnis kam selten zum Schnitt zurück. Beim täglichen Paar endeten 11 von 18 Trades erst nach der Haltezeit,
  nur 3 am Ziel. Beim 4-Std.-Paar endeten 28 von 45 Trades am Stopp, das Verhältnis lief also weiter.
- **Warum und wann (2015 bis 2023):** Auch dort fast jedes Jahr im Minus (täglich 2016 bis 2021, 4 Std. 2016 bis 2022).
  Gold und Silber kehren als Paar bei uns nicht verlässlich zusammen.
- Beitrag zum Ziel: keiner. Nächstes Urteil: keins.

## Auskunft, kein Test

### Wechsel-Karte 11/2024 bis 10/2026 (Summe R je Monat und Gruppe, 10 € je R)

| Gruppe | Summe R | Monate im Plus | schlechtester Monat | bester Monat |
|---|---|---|---|---|
| Devisen | +207 | 18 von 24 | −16,8 | +38,0 |
| Indizes und Scalper | +183 | 22 von 24 | −0,5 | +29,6 |
| Gold | +163 | 16 von 24 | −78,5 | +57,1 |
| US-Kauf | +34 | 19 von 24 | −4,1 | +4,8 |
| Krypto | +3 | 10 von 24 | −15,4 | +22,4 |

Alle Bots zusammen waren in 17 von 24 Monaten im Plus, zusammen +590 R (etwa 5.900 € bei 10 € je R und Bot). Auf ein
Konto mit 1.000 € passen nicht alle Bots zugleich, das Bündel aus 9 Bots kam auf der Seite "Alle Bots in 2 Jahren" im
Rückblick auf etwa 108 € im Monat. Ob ein Wechsel mehr bringt als alle Bots zusammen, ist damit nicht gemessen, denn
die versiegelte Auskunft vergleicht 3 Bots mit allen Bots, also ungleich viel Einsatz. Die mittlere Tagesspanne von Gold im Monat hängt kaum mit dem Ergebnis der Gold-Gruppe im selben
Monat zusammen (Korrelation 0,17, nach dem Ergebnis gerechnet) und gar nicht mit dem des Folgemonats (0,0). In diesen
zwei Jahren war Gold fast immer unruhig, darum lässt sich hier nicht lernen, wann man Gold abschaltet.

### Vormonats-Sieger (Kirons Wechsel-Idee, `ab-4wochen` im Archiv)

In jedem Monat ab 12/2024 handeln nur die drei Bots mit der höchsten Summe R im Vormonat.

- Wie versiegelt (Summen): Die drei Sieger brachten zusammen 238,8 R, alle Bots zusammen 512,6 R, die drei im
  Nachhinein besten 913,6 R. Die drei Sieger waren in 8 von 23 Monaten besser als alle Bots zusammen.
- Nach dem Ergebnis gerechnet, nur zur Erklärung, je Platz mit gleichem Einsatz: Ein Sieger-Platz brachte 79,6 R, ein
  durchschnittlicher Bot 23,8 R. "Durchschnittlicher Bot" teilt die Summe durch die Bots mit Trades im Monat (19 bis
  24), nicht durch 24. Als Kontrolle, ebenfalls erst nach dem Ergebnis gewählt, brachte ein Platz der drei Bots mit den
  meisten Trades im Vormonat nur 3,9 R. Der Sieger-Platz war in 16 von 23 Monaten besser als der Durchschnitt und
  hatte 7 Verlustmonate wie der Durchschnitt. Am häufigsten gewählt: Pine-K5 (12 Mal), Vortag EUR/USD (10), Groß-Box
  (9), Gold-Bot C/B (7). Rechnung `komitee-wechsler-2026-12-04/seite/daten_bauen.py`.
- Vorsicht: Viele dieser Bots wurden an genau diesen Jahren gefunden und ausgewählt. Im Verworfen-Archiv steht die
  Idee seit 19.11.2026 als "von Kiron verworfen" (ab-4wochen, Grund "Ein guter Monat sagt den nächsten nicht
  voraus"). Einen versiegelten Test dazu habe ich nicht gefunden. Das ist ein Hinweis, kein Beweis. Prüfen lässt er sich
  sauber nur mit einer eigenen versiegelten Regel vor dem 01.01.2027, an alten Jahren als Erklärung und an neuen
  Monaten ab Januar 2027 als Urteil.

## Vorschlag für vorwärts (kein Teil des Tests)

Ab Januar 2027 vor jedem Monat ohne Geld festschreiben: die drei Vormonats-Sieger (nach einer eigenen versiegelten
Regel, vor dem 01.01.2027) und je Bot-Gruppe eine Wahrscheinlichkeit "Gruppe im Plus" der Weltvorhersage mit
Grundquote. Ein Wechsel darf erst Geld bewegen, wenn alle drei Bedingungen der Komitee-Ordnung Regel 1 erfüllt sind:
mindestens 30 aufgelöste Vorhersagen in `board/komitee/bilanz.md` sind besser als die Grundquote, ein vorab versiegelter
Bremsen-Test hat bestanden, und Kiron hat auf einer Karte Ja gesagt. Ob das Mitzählen kommt, entscheidet Kiron.

## Ins Archiv

`kostenbremse-pine-k5`, `us-trendschalter-w1`, `gold-silber-paar-tag`, `gold-silber-paar-4std` in
`/mnt/project-files/strategie-katalog/verworfen/verworfen.json`, dazu Zeilen in `suche/VERWORFEN.md`. Keine
Nachbesserung: keine andere Schwelle, kein anderes Fenster, kein anderer Bot, keine weitere Variante.
