# Chart-Blick, Ergebnis vom 22.12.2026

Eine KI, die Charts mit bloßem Auge liest, trifft die Richtung der nächsten fünf Tage so oft wie ein Münzwurf. Alle drei
Fassungen verlieren Geld. Dazu ist die Runde nach ihrer eigenen Regel **ungültig**, weil die KI mehr als die Hälfte der
Charts trotz fehlender Namen, Daten und Preise wiedererkannt hat. Es gibt keinen Demo-Bot.

Auftrag von Kiron am 21.12.2026 20:32 UTC: "probiere auch logisches vissuells chart traden". Regeldatei
`suche/VORAB_chart_blick.yaml`, Rechnung `suche/chart_blick.py`, versiegelt am 22.12.2026 um 08:13 UTC, bevor ein Chart ab
2024 gelesen wurde. Die Antworten (`suche/chart_blick_antworten.csv`) und die Erkennungsprobe
(`suche/chart_blick_erkennung.csv`) waren committet, bevor gerechnet wurde. Einmal gerechnet.

## Was gerechnet wurde

- 600 Charts von März 2024 bis Oktober 2026 auf 20 Märkten, je 50 Tageskerzen mit der 20-Tage-Linie, ohne Namen, Datum und
  Preise. Jeder Chart kam ein zweites Mal auf den Kopf gestellt vor, bei einem anderen Leser.
- Zehn frische Läufe eines KI-Sprachmodells sahen je 120 Bilder an und sagten steigt, fällt oder kein Vorteil, dazu wie
  sicher sie sind (1 bis 3).
- Einstieg am nächsten Tag, Stop 2 ATR (zwei übliche Tagesspannen), Ausstieg nach fünf Handelstagen, Kosten wie bei
  Capital.com. Holm über drei.
- Eine Erkennungsprobe fragte zu 48 Charts, welcher Markt und welcher Monat es ist. Ab drei Charts mit richtigem Markt und
  richtigem Monat (einer daneben zählt noch) gilt die Runde als ungültig.

## Ergebnis

| Fassung | Trades | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | Zufall geschlagen | z |
|---|---|---|---|---|---|---|---|---|
| Jede Antwort | 577 | 0,96 | 0,92 | 1,11 / 0,85 | 0,94 | −6,6 | 75 % | 0,68 |
| Nur sichere Antworten (ab 2) | 254 | 0,76 | 0,72 | 0,89 / 0,66 | 0,51 | −18,8 | 21 % | −0,80 |
| Echt und gespiegelt einig | 485 | 0,90 | 0,86 | 0,99 / 0,83 | 0,87 | −14,8 | 57 % | 0,19 |

Alle drei sind durchgefallen, auch wenn man die Erkennungsprobe weglässt. Mit 10 € Risiko je Trade wären es in rund 31
Monaten 66 €, 188 € und 148 € Verlust gewesen.

**Was die KI im Chart sieht:**

- Bei echten Charts lag sie in 49,6 % der 577 Antworten richtig, bei gespiegelten in 48,0 % von 573.
- Sie liest gleichmäßig. In 86,5 % der Fälle sagten die beiden Leser zum echten und zum gespiegelten Chart dasselbe. Sie
  sieht also wirklich etwas, es sagt nur den Kurs nicht voraus.
- Je sicherer sie sich war, desto schlechter lief es (Gewinnfaktor 0,76 statt 0,96).
- Käufe lagen bei 1,16, Verkäufe bei 0,70. Das passt zu den steigenden Märkten dieser Jahre.

**Erkennungsprobe:** 28 von 48 Märkten richtig, 29 von 48 Monaten, beides zusammen bei 26 von 48 Charts. Erlaubt waren
zwei. Die Form von 50 Tageskerzen reicht einem Sprachmodell offenbar, um einen bekannten Markt und Monat zu finden, auch
ohne Beschriftung. Der Leser der Probe hatte dafür mehr Zeit als die Leser, die handeln sollten, und wurde ausdrücklich
danach gefragt. Ob die anderen Leser Charts erkannten, weiß man nicht. Ihre Treffer zeigen keinen Nutzen daraus.

## Was daraus folgt

- **Ein Sprachmodell lässt sich auf alten Charts nicht ehrlich zurückrechnen**, auch nicht mit entfernten Namen und Preisen.
  Wäre hier ein Gewinn herausgekommen, wäre er wertlos gewesen. Das gilt auch für fremde Studien und Videos, die mit
  anonymen Charts werben.
- Ehrlich ist nur das Zählen nach vorn, mit neuen Charts, die beim Training noch nicht da waren. Nach diesem Ergebnis gibt
  es keinen Grund, einen Gewinn zu erwarten.
- Diese Runde wird nicht mit anderen Fragen, mehr Kerzen oder einem anderen Modell auf denselben Jahren wiederholt.

## Grenzen

- 577 Trades finden nur einen deutlichen Vorteil. Ein sehr kleiner bliebe unentdeckt.
- Geprüft sind Tageskerzen und fünf Tage Haltedauer, keine 5-Minuten-Charts und kein Stop hinter einer selbst gewählten
  Marke.
- Geprüft ist ein Sprachmodell in einem Lauf je Satz, nicht jedes.
