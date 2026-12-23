# Sicherheitsgurt, Ergebnis vom 19.12.2026

**Nachtrag vom 23.12.2026.** Diese Rechnung steht auf einer Trade-Liste, in der die Gold-Trades zum Teil falsch waren und die Scalper-Kopien
pünktlich kauften. Mit der richtigen Liste wird aus 2.309 € (Januar bis Oktober 2026) rund 1.200 € und aus 11.112 € (ab November 2024) rund
2.150 € mit einem Rückgang von 60 % (Projektordner `bot-rat/2026-12-23-buendel-neue-liste/`). Das Urteil ist inzwischen neu
gerechnet und bleibt durchgefallen, die Euro-Zahlen unten sind zu gut. Sie sind keine Vorlage für ein echtes Konto.

**Neu gerechnet, der Gurt war nie besser, auch nicht im ganzen Rückblick.** Zu den Gold-Trades kam ein zweiter Fehler: Die Scalper hatten
eine feste Margin. Mit dem echten Stop braucht ein Trade oft viel mehr, und der Broker lehnt bei 2 % Einsatz 51 statt 5 Trades ab. Beide
Gurte fallen weiter durch, deutlicher als unten. Die zwei Tabellen hier rechnen die Scalper-Kopien noch pünktlich. Mit später Kopie bleiben
die 2.150 € mit 60 % Tal von oben (ab Januar 2026 1.211 € mit 30 %).

| Gurt | Vorteil gegen festen Einsatz mit gleichem Tal, ganz | p | Hälfte 1 | Hälfte 2 | 2026 |
|---|---|---|---|---|---|
| halb | −35 % statt +39 % (2.427 € gegen 3.761 €) | 0,91 statt 0,16 | −25 % | −17 % | +0,6 % |
| Stufen | −37 % statt +4 % (2.306 € gegen 3.645 €) | 0,87 statt 0,41 | −8 % | −24 % | −25 % |

| Einsatz je Trade | veröffentlicht: Ende, tiefstes Tal | richtig | vom Broker ausgelassen |
|---|---|---|---|
| 1 % | 3.967 €, −28 % | 2.972 €, −27 % | 5 statt 0 |
| 2 % | 11.112 €, −50 % | 3.230 €, −55 % | 51 statt 5 |
| 3 % | 26.358 €, −63 % | 876 €, −78 % | 133 statt 90 |
| 4 % | 16.334 €, −77 % | 1.055 €, −79 % | 220 statt 204 |
| 5 % | 10.574 €, −87 % | 6.027 €, −75 % | 317 statt 287 |

Der Satz unten, dass mehr Einsatz bis etwa 3 % mehr Geld bringt, stimmt also nicht. Die 6.027 € bei 5 % sind Zufall des Wegs. Sicher ist
nur: Mehr als 2 % bringt nicht verlässlich mehr, und 1 % kommt fast genauso weit mit einem halb so tiefen Tal. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, V03. Ab hier folgt der alte Text.

Ein Gurt, der den Einsatz im Rückgang kleiner macht, hilft nicht verlässlich. Er war im ganzen Rückblick besser als ein
fester kleinerer Einsatz mit gleich tiefem Rückgang, aber 2026 und in der zweiten Hälfte schlechter, und er schlägt den
Zufall nicht. Beide Gurte sind durchgefallen. V1 mit wachsendem Einsatz bleibt bei 2 % vom Kontostand ohne Gurt.

Auftrag von Kiron am 19.12.2026 11:17 UTC (Sprachtext): den Einsatz mit dem Wert des Kontos erhöhen ("wenn man bei
1.000 € gestartet hat und man bei 1.100 ist, dass dann auch der Einsatz jeweilig erhöht wird") und mit einem
Live-Checker darauf achten, dass dabei wenig Minus entsteht. Regeldatei `suche/VORAB_sicherheitsgurt.yaml`, Rechnung
`suche/sicherheitsgurt.py`, versiegelt am 19.12.2026 im Protokoll und committet, bevor gerechnet wurde. Einmal gerechnet.

## Was es schon gibt

Der Einsatz wächst schon mit dem Konto. Der Demo-Bot v1-wachsend (seit 26.11.2026, Account 3) setzt 2 % vom eigenen
gedachten Kontostand. Am 18.12.2026 stand er nach 21 fertigen Trades bei 1.012,32 € und setzte beim nächsten Trade
20,25 €. Ein Prüfer, der schlechte Trades vorher erkennt, war in 28 versiegelten Tests nie besser als Zufall (Lehren
39, 42 und 65). Darum fragt dieser Test nur, ob ein Gurt mehr übrig lässt als ein kleinerer fester Einsatz.

## Was gerechnet wurde

- Die 996 Rückblick-Trades der neun Bots von V1, 01.11.2024 bis 30.10.2026, Konto mit 1.000 €, 2 % vom Kontostand je
  Trade, jeder Trade 0,1 R schlechter, Margin-Grenze des Brokers.
- Gurt "halb": 1 % statt 2 %, solange das Konto mindestens 10 % unter seinem Hoch liegt.
- Gurt "Stufen": 1,5 % ab 10 % unter dem Hoch, 1 % ab 20 %, 0,5 % ab 30 %.
- Fairer Vergleich: der feste Einsatz, mit dem dasselbe Konto genauso tief fällt wie mit dem Gurt.
- Zufall: 2.000-mal dieselben Ergebnisse in zufälliger Reihenfolge, Holm über beide Gurte.

## Ergebnis

| Gurt | Teil | mit Gurt | fester Einsatz gleicher Tiefe | 2 % ohne Gurt | Vorteil |
|---|---|---|---|---|---|
| halb | ganz | 7.937 €, Tal −35,8 % | 1,33 %: 5.709 € | 11.112 €, Tal −50,3 % | +39 % |
| halb | Hälfte 1 (11/2024–10/2025) | 4.230 € | 1,33 %: 3.162 € | 4.946 € | +34 % |
| halb | Hälfte 2 (11/2025–10/2026) | 1.606 €, Tal −25,4 % | 1,52 %: 1.920 € | 2.248 €, Tal −33,0 % | −16 % |
| halb | 2026 allein | 1.750 € | 1,52 %: 1.943 € | 2.309 € | −10 % |
| Stufen | ganz | 5.596 €, Tal −34,4 % | 1,27 %: 5.354 € | 11.112 € | +4 % |
| Stufen | Hälfte 1 | 4.360 € | 1,27 %: 3.028 € | 4.946 € | +44 % |
| Stufen | Hälfte 2 | 1.560 €, Tal −27,9 % | 1,67 %: 2.087 € | 2.248 € | −25 % |
| Stufen | 2026 allein | 1.733 € | 1,67 %: 2.121 € | 2.309 € | −18 % |

Zufallsvergleich (ganzes Fenster): Gurt "halb" besser als 84 % der gemischten Reihenfolgen (p 0,16), Gurt "Stufen"
besser als 59 % (p 0,41). Verlangt waren 95 %.

**Warum:** Der Gurt half im tiefen Rückgang 2025, den fast ganz ein Bot verursacht hat (Gold-Zonen, siehe
`suche/ergebnis_v1_rueckgang.md`). 2026 kam nach jedem Rückgang schnell die Erholung, und der Gurt saß dann mit halbem
Einsatz daneben. Ob ein Rückgang lang wird, sieht man vorher nicht.

## Auskunft: wie viel Einsatz ist sinnvoll

Dasselbe Konto mit festem Anteil vom Kontostand, ganzes Fenster, Start 1.000 €:

| Einsatz je Trade | Ende | tiefstes Tal | vom Broker ausgelassen |
|---|---|---|---|
| 1 % | 3.967 € | −28 % | 0 |
| 2 % (heute) | 11.112 € | −50 % | 5 |
| 3 % | 26.358 € | −63 % | 90 |
| 4 % | 16.334 € | −77 % | 204 |
| 5 % | 10.574 € | −87 % | 287 |

Mehr Einsatz bringt bis etwa 3 % mehr Geld, darüber wieder weniger, weil die Täler zu tief werden und der Broker immer
mehr Trades mangels Margin auslässt. Ab 3 % fällt das Konto zwischendurch um fast zwei Drittel. Das ist ein Rückblick
auf denselben Monaten, an denen die Bots ausgesucht wurden, und kein Versprechen. Live hat V1 mit 2 % in drei Wochen
1,2 % gewonnen.

## Probelauf vor dem Siegel (kein Ergebnis)

100 gemischte Reihenfolgen als "echt": Gurt "halb" 4 %, Gurt "Stufen" 7 % unter p 0,05. Brauchbar (Grenze 10 %).

## Was daraus folgt

- Kein Zwilling "V1 mit Gurt". v1-wachsend bleibt unverändert.
- Einträge im Archiv `suche/VERWORFEN.md` (sicherheitsgurt-*) und Lehre 67.
- Andere Stufen nur auf neuen Monaten ab 11/2026 mit eigener Regeldatei. Mehr als 2 % Einsatz ist eine Regeländerung für
  v1-wachsend und braucht Kirons Wahl und einen eigenen Test auf neuen Monaten.
