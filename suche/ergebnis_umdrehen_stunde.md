# Trades andersherum handeln und nach einer oder vier Stunden raus (25.12.2026)

Kirons Auftrag vom 25.12.2026, 17:56 UTC: dort, "wo der Kauf oder Verkauf wäre, einen neuen anderen Trade platzieren, der sozusagen das Gegenteil
macht" und "nach einer Stunde oder nach 4 Stunden rausgeht".

**Ergebnis: Alle sechs Fassungen durchgefallen, in jedem Jahr ab 2024 im Minus. Kein Bot ändert sich.**

Regel in `suche/VORAB_umdrehen_stunde.yaml` (Siegel im Protokoll), Programm `suche/umdrehen_stunde.py`, Gegenrechnung `stunde_gegenrechnung.py` im
Projektordner `verbesserung/umdrehen-2026-12-25/` (gleiche Zahlen bis auf die Gebühr über Nacht, die dort fehlt). 14 Bots, 01/2024 bis 10/2026, 5 € je R.

| Fassung | Ausstieg | Trades | Summe | Gewinnfaktor | ohne Kosten | Lernjahre |
|---|---|---|---|---|---|---|
| E, beim Einstieg alles umdrehen | 1 Stunde | 4.474 | −173,0 R (−865 €) | 0,78 | −71,4 R | −312,0 R |
| E | 4 Stunden | 4.474 | −246,0 R (−1.230 €) | 0,81 | −137,1 R | −462,8 R |
| E | 1 Stunde im Plus, sonst 4 | 4.474 | −203,0 R (−1.015 €) | 0,81 | −91,6 R | −382,7 R |
| H, nach 1 Stunde im Minus umdrehen | 1 Stunde | 2.091 | −45,3 R (−227 €) | 0,81 | −4,1 R | −176,5 R |
| H | 4 Stunden | 2.091 | −51,9 R (−260 €) | 0,89 | −7,1 R | −191,9 R |
| H | 1 Stunde im Plus, sonst 4 | 2.091 | −44,7 R (−224 €) | 0,88 | −3,9 R | −218,0 R |

- Bei H kommt noch dazu, was das frühe Schließen kostet (rund −175 R, `suche/ergebnis_umdrehen_wahl.md`). Von den 2.091 Trades, die nach einer Stunde im
  Minus standen, endeten 886 beim Bot im Plus.
- H ist gegen denselben Trade in anderen Wochen genau Durchschnitt (p 0,51 bis 0,55). Nach einer Stunde im Minus ist die Richtung ein Münzwurf, übrig bleiben die Kosten.
- E ist schlechter als der Zufall (p 0,95 bis 0,97), weil die Signale der Bots stimmen und man sie umdreht.
- 0 bis 60 Minuten Verspätung ändern nichts, alle Summen bleiben im Minus.
- Mit Wissen von danach, nur die 2.406 Trades umgedreht, die nach einer Stunde im Minus oder schon am Stop waren: +462,5 R bei einer Stunde. Die anderen verlieren
  umgedreht −631,1 R. Darum klingt die Idee gut, und darum geht sie nicht.

Nicht wiederholen auf denselben Jahren: andere Stunden, andere Minus-Marken oder eine Auswahl fürs Umdrehen.
