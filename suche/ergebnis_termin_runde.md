# Ruhiger Termin-Bot, Ergebnis vom 13.12.2026

Der ruhige Termin-Bot ist durchgefallen. Der Tag vor einem Börsenfeiertag und der Tag vor dem EZB-Entscheid bringen auf
den fünf Indizes nicht mehr als beliebige andere Tage mit derselben Haltedauer. Darum gibt es keinen Termin-Bot für das
Bündel.

Auftrag von Kiron am 11.12.2026 (ein Bündel aus einem Dauer-Bot und einem ruhigen Bot, der nur zu bestimmten Terminen
handelt, Ideen vom externen Recherche-Helfer). Dessen Antwort wurde am 13.12.2026 Quelle für Quelle geprüft. Zwei Zeilen
hatten eine Wirkung auf einen Test, genau diese zwei stehen in der Regel. Regeldatei `suche/VORAB_termin_runde.yaml`,
Termine `suche/termin_kalender.yaml`, Rechnung `suche/termin_runde.py`, versiegelt am 13.12.2026 um 08:47 UTC im
Protokoll und im Zweig gepusht, bevor mit Kursen ab 2024 gerechnet wurde. Einmal gerechnet.

## Was gerechnet wurde

- Vor-Feiertag. Kauf zur Schlusszeit der eigenen Börse zwei Börsentage vor einem Börsenfeiertag, Verkauf zur Schlusszeit
  am letzten Börsentag davor. US500 und US100 mit den Feiertagen der NYSE, DAX mit Xetra, FTSE mit London, Nikkei mit
  Tokio. Quellen Ariel 1990, Lakonishok und Smidt 1988, Kim und Park 1994, Be The Puck.
- Vor-EZB auf dem DAX. Kauf zum Schluss zwei Börsentage vor dem EZB-Entscheid, Verkauf zum Schluss am Tag davor.
  Quelle Quantpedia (22.04.2025). Die Tage der Entscheide stammen aus der Liste der EZB-Pressekonferenzen.
- Eine Regel, eine Variante, damit sie über 100 Trades kommt. Notstop 3 ATR, kein Ziel, nur Kauf.
- Kosten sind der Spread von Capital.com, die Übernacht-Gebühr und beim robusten Lauf das 1,5-fache davon.

## Ergebnis 01.01.2024 bis 30.10.2026

| Zahl | Wert | Hürde |
|---|---|---|
| Trades | 140 (0,95 je Woche) | mindestens 100, erfüllt |
| Gewinnfaktor | 1,33 | ab 1,2, erfüllt |
| mit 1,5-fachen Kosten | 1,31 | ab 1,0, erfüllt |
| Hälften | 1,69 und 1,04 | beide über 1,0, erfüllt |
| 2026 allein | 0,90 bei 36 Trades | über 1,0, **verfehlt** |
| Zufallsvergleich | besser als 74 % von 669 verschobenen Läufen, p 0,26, z 0,69 | 95 %, **verfehlt** |
| Summe | +3,07 R, ohne die 5 besten Trades +0,65 R (Gewinnfaktor 1,07) | |
| Trefferquote | 57 % | |
| größter Verlust | −0,62 R, tiefstes Tal −1,28 R | |

Je Markt: US500 28 Trades 1,61 (+0,83 R), US100 28 Trades 1,37 (+0,62 R), DAX 31 Trades 1,31 (+0,77 R), FTSE 16 Trades
2,72 (+0,70 R), Nikkei 37 Trades 1,05 (+0,16 R).

Je Teil: Vor-Feiertag 117 Trades 1,28 (+2,09 R), Vor-EZB 21 Trades 1,46 (+0,81 R), zweimal beides hintereinander
(EZB am Tag vor Karfreitag und vor dem 1. Mai) +0,17 R.

Je Jahr: 2024 51 Trades +1,44 R, 2025 53 Trades +1,91 R, 2026 36 Trades −0,28 R.

**Warum der Gewinnfaktor trotzdem nichts heißt:** Die Indizes stiegen 2024 bis 2026 kräftig, fast jeder Kauf über Nacht verdient da etwas. Die
verschobenen Läufe halten dieselbe Zeit an anderen Tagen und brachten im Mittel +0,75 R bei einer Streuung von 3,38 R.
Die echten Termin-Tage liegen mit +3,07 R nur 0,69 Streuungen darüber. Für ein Bestehen hätte es etwa +10,9 R gebraucht.

**Beispiel in Euro:** Auf einem Konto mit 400 € und 1 % Risiko je Trade (4 €) hätte der Bot in 34 Monaten etwa +12 €
verdient, also rund 0,1 % im Monat. In den Jahren 2015 bis 2023 (nur Auskunft) waren es 324 Trades mit Gewinnfaktor
0,93 und −1,61 R, also etwa −6 €.

## Prüfung vor dem Siegel (kein Ergebnis)

- Entwicklung mit Kursen 2019 bis 2023: 183 Trades, Gewinnfaktor 1,25, besser als 81 % der verschobenen Läufe.
- 40 Probeläufe auf erfundenen Märkten ohne Vorteil: z im Mittel 0,07, Streuung 1,13, 4 von 40 Kandidat, keiner
  bestanden (größtes z 2,35).

## Was daraus folgt

- Kein Termin-Bot und kein Vorwärtszählen. Archiv-Eintrag `termin-ruhig-feiertag-ezb` und Lehre 62.
- Nicht noch einmal mit anderer Uhrzeit, anderem Stop oder nur einem Teil zurückrechnen. Der Tag vor der Fed (Archiv
  Nr. 53) und dieser Test zeigen dasselbe Bild. Bekannte Tage vor Terminen sind auf den Indizes heute nur die normale
  Aufwärtsdrift.
- Für den ruhigen Bot im Bündel bleiben die schon laufenden seltenen Bots (VIX-Sprung, Williams %R) die Kandidaten.
