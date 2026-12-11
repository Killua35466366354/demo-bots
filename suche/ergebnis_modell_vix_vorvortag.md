# Vorhersage-Modell Indizes mit dem VIX vom Vorvortag: Ergebnis (11.12.2026)

Versiegelt 08:22 UTC im Projektordner `bot-rat/2026-12-11-modell-vorvortag/` (VORAB_modell_vix_vorvortag.yaml sha256
21c1199f3f43…, vorvortag.py ce4a6263b6fb…, protokoll.md). Bild modell_vorvortag.png liegt dort.

Die Fassung hält. Mit dem VIX vom Vorvortag ist das Modell so gut wie das Original (Kandidat), und der Bot könnte damit
an jedem Tag mit Signal handeln statt nur an etwa 3 von 10.

Mit 5 € Risiko je Trade auf 1.000 € von Januar 2024 bis Oktober 2026:

| Fassung | Trades | Gewinnfaktor | Summe R | Euro auf 1.000 € | Rendite pro Monat |
|---|---|---|---|---|---|
| Modell wie im Test (VIX vom Vortag) | 1.874 | 1,21 | +45,7 | 1.229 € | 0,67 % |
| Modell wie der Bot heute (nur Tage mit fertigem VIX) | 562 | 1,87 | +41,3 | 1.207 € | 0,61 % |
| Modell mit VIX vom Vorvortag (jeden Tag möglich) | 1.901 | 1,22 | +48,7 | 1.243 € | 0,72 % |

Bild: modell_vorvortag.png in diesem Ordner.

## Was geprüft wurde

Regel versiegelt am 11.12.2026 um 08:22 UTC (VORAB_modell_vix_vorvortag.yaml, sha256 21c1199f…, Rechner vorvortag.py
sha256 ce4a6263…, beides in protokoll.md). Nur die drei VIX-Merkmale sind eine Beobachtung älter, alles andere wie in
der großen Runde. Die Gegenprobe ohne Versatz traf genau (1.874 Trades, +45,74 R, 1,21, Kandidat).

| | Original | VIX vom Vorvortag |
|---|---|---|
| Gewinnfaktor, mit 1,5-fachen Kosten | 1,21, 1,16 | 1,22, 1,17 |
| Hälfte 1 und 2 | 1,09 und 1,34 | 1,12 und 1,34 |
| 2026 | 1,27 | 1,20 |
| Zwillinge geschlagen, z | 97,5 %, 1,89 | 97,0 %, 1,94 |
| Urteil | Kandidat (Holm, z unter 3) | Kandidat (Holm, z unter 3) |
| 2018 bis 2023 (Auskunft) | 3.441 Trades, 0,94, -28,9 R | 3.375 Trades, 0,93, -34,7 R |

1.739 Trades liegen bei beiden auf demselben Markt und Tag in derselben Richtung. Der VIX vom Vortag ändert also nur
wenige Entscheidungen (135 Trades nur im Original, 162 nur mit Versatz).

## Was das heißt

- Heute steht der VIX, den das Modell braucht, beim Einstieg um 18:00 New York nur an 20,8 % der Tage schon bei Cboe
  (Sonntagabend und nach Feiertagen). Darum ließ der Bot seit 20.11. je Markt 9 Tage aus.
- Mit dem VIX vom Vorvortag stünde der Wert an jedem Tag bereit. Der Bot würde etwa dreimal so oft handeln. Sein
  40-Trade-Urteil käme schneller.
- Ehrlich dazu: Fast der ganze Gewinn kommt im Prüffenster aus den Trades für Montag (Einstieg Sonntagabend, +43,4 R von
  +48,7 R). Dienstag bis Freitag zusammen nur +5,3 R aus 1.327 Trades. Genau die Montags-Trades macht der Bot heute
  schon. Mehr Trades bringen also vor allem ein schnelleres Urteil und kaum mehr Geld (+243 € statt +207 €). Das
  Montags-Muster gab es 2018 bis 2024 nicht (Prüfung vom 05.12.), darauf allein baut man nichts.
- Folge laut Regeldatei: Vorschlag an Kiron, die Gewichte für 2027 im Januar mit dem VIX vom Vorvortag zu bauen (neue
  Bot-Regeldatei, der Bot liest den vorletzten Cboe-Wert, PR). Die Karte kommt im Januar mit dem Bau der Gewichte.
