# Coinbase-Aufschlag auf Bitcoin und Ether, Ergebnis vom 22.12.2026

**0 von 2 bestanden.** Die Regel kauft Bitcoin oder Ether für 24 Stunden, wenn die Kurse auf Coinbase (viele US-Käufer) deutlich
weiter über Binance liegen als in den 30 Tagen davor. Regeln und Programm liegen im Projektordner
`bot-rat/2026-12-22-coinbase/` (`VORAB_coinbase_aufschlag.yaml`, `coinbase_aufschlag.py`), versiegelt am 22.12.2026 um 08:23 UTC,
danach einmal gerechnet. Kurse 01/2024 bis 30.10.2026, Kosten von Capital.com.

| Fassung | Trades | Gewinnfaktor | mit 1,5-fachen Kosten | Hälfte 1 / 2 | 2026 | Summe | besser als Zufall | Urteil |
|---|---|---|---|---|---|---|---|---|
| a1, Aufschlag über 2,0 Streuungen | 93 | 1,96 | 1,89 | 1,95 / 1,99 | 3,65 (18 Trades) | +8,4 R | 97,2 % (p 0,029, z 1,96) | durchgefallen (zu wenige Trades, Holm, z) |
| a2, Aufschlag über 1,5 Streuungen | 217 | 1,28 | 1,23 | 2,29 / 0,73 | 1,21 | +7,3 R | 89,7 % (p 0,10, z 1,30) | durchgefallen (zweite Hälfte, Zufall, Holm, z) |

- **a1 hat alle Gewinn-Hürden geschafft, aber nicht die 100 Trades und nicht den strengen Zufallsvergleich** (Holm über drei, weil
  die Finanzierungsrate vom November mitzählt, Grenze 0,017).
- **Der Vorteil je Trade schrumpfte** von 0,15 R (bis 2023) auf 0,09 R. Bis 2023 waren 14 Fassungen angesehen worden.
- **In Euro klein.** 5 € Risiko je Trade auf 1.000 € brachten +42 € in 34 Monaten, also rund 0,1 % im Monat.
- **Ein Beweis dauert zu lang.** Mit 0,09 R je Trade bräuchte es rund 200 Trades, bei 2,7 Trades im Monat gut sechs Jahre.
  Darum gibt es auch keine Vorwärts-Zählung.
- Auskunft: Eine Stunde später eingestiegen war a1 gleich gut (1,92), nach 3 Stunden 1,56, nach 6 Stunden 1,43. Auf dem Dollar-Kurs von
  Coinbase 1,92, der Gewinn kommt also nicht daher, dass Binance nur aufschließt. Ohne die 5 besten Trades blieben +2,3 R.
- Die Finanzierungsrate (Familie 4) bekam keine neue Fassung. Bis 2023 war "kaufen bei tiefer Rate" nicht besser als Zufall
  (p 0,22 und 0,25). Umgedrehte Regeln und Verkäufe bei niedrigem Aufschlag zeigten bis 2023 nichts.

Nicht nachbessern, auch nicht mit anderer Schwelle oder Haltezeit. Siegel und Protokoll im Projektordner
`bot-rat/2026-12-22-coinbase/protokoll.md`.
