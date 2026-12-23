# Ergebnis: Pine-K5 schließt offene Trades vor US-Daten

**Nachtrag 23.12.2026: Der Vergleichswert "heute" ist mit richtiger Uhr ein anderer.** Die Kerzen standen im europäischen Sommer eine Stunde
zu spät, der Test handelte dort also zu falschen Stunden. Pine-K5 ohne Eingriff hat von Januar 2024 bis Oktober 2026 mit richtiger Uhr 3.174
Trades, Gewinnfaktor 1,03 und +45,5 R statt 3.297, 1,01 und +24,6 R. Die drei Fassungen selbst sind nicht neu gerechnet, auch nicht, welche
Trades vor den Terminen offen waren. Das Urteil (0 von 3) bleibt darum so stehen, ist aber mit richtiger Uhr nicht geprüft. Quelle:
Projektordner `verbesserung/schwarm-2026-12-23/`, B14. Ab hier folgt der alte Text.

Regel `VORAB_pine_flach_vor_daten.yaml` im Projektordner `bot-rat/2026-12-10-gold-termine/`, versiegelt am 10.12.2026
um 16:47 UTC (Verweis im Protokoll, sha256 `1dd857a3…`, Rechner `pine_flach.py` sha256 `25c1030b…`), gerechnet am
10.12.2026 um 16:49 UTC. Alle Zahlen stehen dort in `ergebnis.json`. Nur Auswertung, kein Bot, keine Order. Pine-K5
bleibt, wie er ist.

## Urteil

**Keine der 3 Fassungen hat bestanden.** Offene Pine-K5-Trades vor den US-Arbeitsmarktzahlen (NFP), den
Inflationszahlen (CPI) und dem Fed-Entscheid zu schließen hätte 2024 bis Oktober 2026 weniger gebracht als heute. Der
größte Einzelverlust wird kleiner, die Summe aber auch. Zufällig gewählte Wochentage schneiden genauso ab.

Hauptfenster 01.01.2024 bis 30.10.2026, 89 Termine (33 NFP, 33 CPI, 23 Fed), Regel `abfang4h` wie live, einfacher
Spread, Gewinnfaktor in R. 5 € je R wie auf Account 5.

| Fassung | Trades | Gewinnfaktor | Summe R | in € | Rückgang R | größter Verlust R | Änderung R | 1. Hälfte | 2. Hälfte | p Zufall | Holm | Urteil |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| heute | 3.297 | 1,01 | +24,6 | 123 | 155,0 | −9,1 | | 0,90 | 1,16 | | | |
| F1 30 Min. vorher | 3.297 | 1,01 | +21,3 | 107 | 140,9 | −7,7 | −3,3 | 0,89 | 1,18 | 0,48 | nein | durchgefallen |
| F2 5 Min. vorher | 3.297 | 1,01 | +19,9 | 99 | 142,2 | −7,7 | −4,8 | 0,89 | 1,18 | 0,58 | nein | durchgefallen |
| F3 30 Min. vorher, nur ohne Stop | 3.297 | 1,01 | +19,4 | 97 | 141,7 | −7,7 | −5,2 | 0,89 | 1,18 | 0,51 | nein | durchgefallen |

Mit 1,5-fachem Spread liegen alle Fassungen bei 0,95 (heute 0,96). 2023 ist nur Auskunft und zeigt dasselbe (−3,6 bis
−5,4 R).

## Was die geschlossenen Trades zeigen

F1 schließt 110 Trades. Ohne Eingriff hätten sie −44,6 R gebracht, geschlossen −48,0 R.

| Termin | Trades | ohne Eingriff R | geschlossen R |
|---|---|---|---|
| NFP | 36 | −41,6 | −21,1 |
| CPI | 45 | −4,6 | −18,0 |
| Fed | 29 | +1,5 | −8,9 |

Vor NFP half das Schließen, vor CPI und Fed schadete es. Diese Aufteilung ist erst nach dem Ergebnis gesehen und zählt
nicht als Befund. Eine Regel nur für NFP wäre nach dem Ergebnis nachgebessert.

## Was daraus folgt

- Eingetragen im Archiv als `pine-k5-flach-vor-us-daten` und als Lehre 52 in `suche/VERWORFEN.md`.
- Die Warnung vor US-Terminen, die Pine-K5 heute schon schickt, bleibt eine Auskunft. Kiron entscheidet von Hand.
