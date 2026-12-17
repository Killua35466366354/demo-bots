# Short nach gemeldetem Hackerangriff: durchgefallen (17.12.2026)

**Ergebnis in einem Satz:** Nach der Pflichtmeldung eines Hackerangriffs bei der SEC fielen die Aktien 2024 bis 2026
nicht weiter, sie liefen in den 20 Handelstagen danach im Mittel sogar 0,8 % besser als der Markt. Ein Short verliert.

**Beispiel in Euro:** Wer bei jeder der 44 Meldungen 100 Euro short gegangen wäre (mit SPY als Gegengewicht), hätte nach
20 Handelstagen im Mittel 0,77 Euro je Fall verloren, zusammen etwa 34 Euro. Nach 60 Handelstagen 1,85 Euro je Fall.

Regeln: `suche/VORAB_cyber_8k.yaml`, versiegelt im Protokoll am 17.12.2026 09:06 UTC, bevor ein Kurs nach einer der
Meldungen angesehen wurde. Liste der Meldungen `suche/cyber_8k_ereignisse.json` (SEC-Volltextsuche, 162 Meldungen
2015 bis 2026, ohne Kurse gebaut). Rechnung `suche/cyber_8k.py rechnen`, Zahlen je Fall in `suche/ergebnis_cyber_8k.json`.
Kurse Yahoo bis 16.12.2026. 22 Kursabrufe wurden von Yahoo zuerst abgewiesen (zu viele Anfragen) und vor dem ersten
Blick auf das Ergebnis neu geladen, danach fehlte keine Aktie.

## Urteil 2024-01 bis 2026-11 (Short-Ertrag gegen SPY nach Kosten)

| | Fälle | Mittel | Median | im Plus | Gewinnfaktor | mit 1,5-fachen Kosten | 1. Hälfte | 2. Hälfte | 2026 | nötig (Zufall 95 %) | Holm-p | Urteil |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 alle, 20 Tage | 44 | -0,77 % | +0,12 % | 52 % | 0,79 | 0,71 | +0,06 % | -1,60 % | -2,36 % (14) | +1,37 % | 1,0 | durchgefallen |
| H2 alle, 60 Tage | 43 | -1,85 % | -0,16 % | 49 % | 0,72 | 0,63 | -2,18 % | -1,54 % | +1,39 % (13) | +1,62 % | 1,0 | durchgefallen |
| H3 nur 1.05, 20 Tage | 20 | -1,10 % | -0,10 % | 45 % | 0,73 | 0,66 | -0,12 % | -2,09 % | -2,16 % (5) | +3,10 % | 1,0 | zu wenig Daten |
| H4 nur 1.05, 60 Tage | 20 | -2,71 % | -0,46 % | 50 % | 0,63 | 0,55 | +3,24 % | -8,67 % | -0,56 % (5) | +4,50 % | 1,0 | zu wenig Daten |

"Gewinnfaktor" heißt hier Gewinne geteilt durch Verluste. "Nötig" ist der Wert, den der Short im Mittel hätte schlagen
müssen: Dieselben Firmen an 200 zufälligen früheren Tagen brachten dem Short in 95 % der Läufe weniger als diesen Wert.

Nicht gezählt (beide Zeiträume zusammen): 28 Meldungen ohne Börsenkürzel, 46 Aktien mit weniger als 20 Mio. Dollar
Umsatz am Tag, 13 Aktien unter 5 Dollar.

## Auskunft 2015 bis 2023 (nur Punkt 8.01, kein Urteil)

25 Fälle. Short nach 20 Handelstagen im Mittel +1,64 % (Gewinnfaktor 1,67), nach 60 Handelstagen +2,20 % (1,58). Damals
gab es die Pflicht zur Cyber-Meldung noch nicht, gemeldet haben nur wenige Firmen. Seit 2024 ist das Bild umgekehrt.

## Warum es nicht klappt

Ein Hackerangriff ist meist schon vor der Meldung bekannt, durch Ausfälle, Kundenbeschwerden und Presse. Bei Principal
Financial (Anlass des Videos) begann der Angriff am 02.12.2026, die Aktie fiel am 10. und 11.12.2026 um rund 17 %, die
Meldung an die SEC kam erst am 15.12.2026. Die Meldung verrät dann nichts Neues mehr. Anders bei der Spätmeldung
(NT 10-Q), die selbst die Nachricht ist und 2024 bis 2026 bestand (Bot spaetmelder-short).

## Folgen

- Kein Bot, keine Regeländerung, kein Kauf-Veto für die Jagd.
- Eintrag im Verworfen-Archiv (`cyber-8k-short`) und Lehre 63 "Die Pflichtmeldung kommt nach der Nachricht".
- Nicht mit anderer Haltezeit oder anderem Filter auf denselben Meldungen wiederholen.
