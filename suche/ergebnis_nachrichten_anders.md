# Nachrichten anders lesen: nicht gut oder schlecht, sondern was für ein Sprung

Kirons Auftrag vom 25.12.2026, 15:28 und 15:31 UTC. Regeln `suche/VORAB_nachrichten_anders.yaml` und `suche/VORAB_neue_aufnahmen.yaml`, beide versiegelt,
bevor ein Gewinn gerechnet wurde. Programme `suche/nachrichten_anders.py`, `suche/neue_aufnahmen.py`. Recherche von neun Helfern, Daten und alle Trades liegen
im Projektordner `strategie-suche/nachrichten-anders/`.

## Kurz

- **Kein neuer Bot.** 17 von 18 Fassungen sind durchgefallen. Eine hat alle Hürden genommen (Coin nach einer neuen Aufnahme leer verkaufen), ist aber in
  der versiegelten Gegenprobe an zwei anderen Börsen gescheitert. Mit echten Kursen von Capital.com hat sie dort verloren.
- **Wie schnell eine Nachricht im Kurs steckt, hängt am Markt.** Bei Inflation und Jobs ist Gold nach einer Minute zu rund neun Zehnteln dort, wo es
  nach fünf Minuten steht, bei der Fed zu zwei Dritteln. Bei einem Coin, den Binance hinauswirft, sind es nach einer Minute −0,4 %, nach fünf Minuten −4,7 % und nach sieben Tagen −37,5 %.
- **Als Lesehilfe brauchbar:** Ob ein Sprung hält, lässt sich vorher ungefähr sagen, und das blieb von 2015 bis 2026 fast gleich.

## Die 18 Fassungen (ab 2024, 10 € Risiko je Trade)

Der Gewinnfaktor ist die Summe der Gewinne geteilt durch die Summe der Verluste. p sagt, wie oft reines Glück mindestens so gut wäre. Nach Holm ist es für alle
18 Versuche berichtigt.

| Fassung | Trades | Gewinnfaktor | mit 1,5-fachen Kosten | Summe | p | p nach Holm | scheitert an |
|---|---|---|---|---|---|---|---|
| Aktie springt ab 20 % ohne Meldung, short 5 Tage | 207 | 0,75 | 0,67 | −156 € | 0,937 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, 2026, Zufall, Holm |
| Aktie springt ab 20 % mit Meldung, long 20 Tage | 566 | 0,91 | 0,84 | −429 € | 0,727 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, Zufall, Holm |
| Firma verkauft in den Sprung neue Aktien, short 20 Tage | 41 | 1,25 | 1,08 | +31 € | 0,322 | 1,00 | zu wenige Trades, Holm |
| Sprung-Leser, 5 Tage | 2468 | 1,09 | 0,95 | +1.032 € | 0,244 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Holm |
| Sprung-Leser, 20 Tage | 2870 | 1,16 | 1,02 | +3.866 € | 0,187 | 1,00 | Gewinnfaktor, Holm |
| Gute Zahlen, Kurs fällt, short 20 Tage | 732 | 0,95 | 0,87 | −183 € | 0,631 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, 2026, Holm |
| Schlechte Zahlen, Kurs steigt, long 20 Tage | 179 | 1,04 | 0,98 | +41 € | 0,432 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, Zufall, Holm |
| Interne Kontrolle nicht wirksam, short 120 Tage | 94 | 0,72 | 0,65 | −452 € | 0,764 | 1,00 | zu wenige Trades, Gewinnfaktor, 1,5-fache Kosten, Hälften, Zufall, Holm |
| Quartalszahlen bleiben aus, short bis 60 Tage | 318 | 1,27 | 1,19 | +381 € | 0,076 | 1,00 | Holm |
| Aktien zusammengelegt, short 60 Tage | 16 | 1,44 | 0,99 | +54 € | 1,000 | 1,00 | zu wenige Trades, 1,5-fache Kosten, Hälften, 2026, Zufall, Holm |
| Aus dem S&P-Index geworfen, long 20 Tage | 79 | 1,11 | 1,05 | +37 € | 0,400 | 1,00 | zu wenige Trades, Gewinnfaktor, Hälften, Holm |
| Binance wirft Coin raus, short 7 Tage | 110 | 1,77 | 1,52 | +405 € | 0,042 | 0,71 | Holm |
| Binance gibt Warnschild, short 7 Tage | 137 | 1,58 | 1,23 | +230 € | 0,128 | 1,00 | Holm |
| Binance oder Upbit nimmt Coin auf, short 7 Tage | 144 | 1,94 | 1,71 | +332 € | 0,001 | 0,02 | nichts, bestanden |
| Coin steigt ab 30 % am Tag, short 5 Tage | 481 | 0,87 | 0,78 | −271 € | 0,897 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, Holm |
| US500 springt allein, 60 Minuten dagegen | 145 | 0,99 | 0,94 | −5 € | 0,527 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, Zufall, Holm |
| US100 springt allein, 60 Minuten dagegen | 145 | 1,00 | 0,97 | +1 € | 0,492 | 1,00 | Gewinnfaktor, 1,5-fache Kosten, Hälften, 2026, Zufall, Holm |
| US-Zahl wird bis zum Abend umgedreht, 3 Tage mit | 23 | 0,58 | 0,54 | −76 € | 0,834 | 1,00 | zu wenige Trades, Gewinnfaktor, 1,5-fache Kosten, Hälften, 2026, Zufall, Holm |

Der Sprung-Leser sieht mit +3.866 € groß aus. Er macht rund 1.000 Trades im Jahr, einzelne verlieren bis zu 26-mal den Einsatz an Risiko, und über die Monate
gerechnet wäre jeder fünfte Glücksversuch so gut.

## Die eine, die bestanden hatte

Binance (Spot) oder Upbit nimmt einen Coin auf, der schon einen Kontrakt hat. 24 Stunden später leer verkaufen, 7 Tage halten, Stop 25 % darüber.

| | Trades | Gewinnfaktor | Summe bei 10 € Risiko | p |
|---|---|---|---|---|
| Binance und Upbit, Kurse von Binance, versiegelt | 144 | 1,94 | +332 € | 0,001 |
| dieselben mit echten Kursen von Capital.com, wo es den Coin schon gab | 69 | 3,34 | +211 € | 0,0001 |
| **Gegenprobe Bithumb und Coinbase, versiegelt** | 130 | 1,35 | +108 € | 0,118 |
| **dieselben mit echten Kursen von Capital.com** | 75 | 0,86 | −30 € | 0,69 |

- Die Gegenprobe scheitert an 2026 (Gewinnfaktor 0,94) und am p-Wert. Vorab stand fest, was dann gilt: kein Bot.
- Gegen andere Coins zur selben Stunde lief der neu aufgenommene Coin beide Male schlechter (p 0,0001 und 0,008). Der Unterschied reicht aber nicht für Kosten
  und Stop, wenn der Coin-Markt nicht ohnehin fällt.
- Nur Upbit für sich sieht mit echten Kursen stark aus (59 Trades, Gewinnfaktor 3,93). Das ist nachträglich herausgepickt und zählt nicht als Beleg.
- Nach sieben Tagen stand der Coin in 72 von 100 Fällen tiefer (Binance und Upbit, mittlerer Fall −11 %) und in 62 von 100 bei Bithumb und Coinbase (−4 %). Wer Coins von
  Hand kauft, wartet nach einer neuen Aufnahme besser acht Tage.
- Rauswurf und Warnschild bei Binance waren auch im Plus (Gewinnfaktor 1,77 und 1,58), scheitern aber an Holm. Capital.com führt nur 20 von 110 hinausgeworfenen Coins, und beim
  Warnschild kommt der ganze Gewinn aus drei Ankündigungen.

## Welche Sprünge halten (Auskunft, 29.053 Sprünge ab 10 Prozent in gut handelbaren US-Aktien)

Gehalten heißt, nach so vielen Handelstagen steht gegen den US500 noch mindestens die Hälfte des Sprungs. In Klammern 2015 bis 2023.

| Sprung | Fälle ab 2024 | hält 5 Tage | hält 20 Tage | nach 20 Tagen ganz zurück | nach 60 Tagen ganz zurück |
|---|---|---|---|---|---|
| runter mit Quartalszahlen | 1.731 | 90 % (92) | 82 % (83) | 8 % (10) | 19 % (22) |
| runter ohne Meldung bei der SEC | 2.764 | 74 % (76) | 68 % (68) | 24 % (31) | 36 % (46) |
| hoch mit Quartalszahlen | 1.789 | 83 % (87) | 71 % (76) | 13 % (12) | 23 % (24) |
| hoch ohne Meldung bei der SEC | 4.017 | 70 % (71) | 57 % (60) | 30 % (25) | 41 % (32) |

Der Leser mit 23 Merkmalen teilt die Sprünge noch feiner auf. Im schwächsten Fünftel sagte er 62 % voraus und es wurden 60 %, im stärksten 91 % und es wurden 87 %
(nach oben, 5 Tage). Geld lässt sich damit trotzdem nicht sicher verdienen, weil die Sprünge, die weiterlaufen, und die, die umdrehen, sich ungefähr aufheben.

## Ehrlich dazu

- Es fehlen Aktien, die heute nicht mehr gelistet sind. Bei Leerverkäufen macht das die Zahlen eher zu schlecht, bei Käufen eher zu gut.
- "Ohne Meldung" heißt ohne Meldung bei der SEC. Presse, Gerüchte und Analysten sieht das Programm nicht.
- Die echten Kurse von Capital.com stammen aus den Diagrammen der öffentlichen Seite (Geld und Brief je Stunde). Ob der Leerverkauf damals bei jedem Coin erlaubt war, ist nicht
  bekannt.
- Zwei Vorgaben für neue Regeldateien, die am selben Nachmittag auf `main` kamen, fehlen in beiden Dateien: der Vergleich mit gleichem Wochentag und die
  strenge zweite Zahl. Streng gelesen ändert sich nichts, weil der Stop schon in der Einstiegskerze zählt. Der Wochentag-Vergleich ist nicht gerechnet. Er wäre
  eine Hürde mehr und kann aus einem Nein kein Ja machen. Wer die Coin-Regel mit neuen Ereignissen noch einmal prüft, braucht ihn.
- Die Nachschau (`suche/nachrichten_anders_nachschau.py`) entstand nach dem Ergebnis und ändert kein Urteil.

## Nicht wieder rechnen

Dieselben Ideen mit anderer Schwelle, Haltezeit, anderem Stop oder anderer Börse auf denselben Jahren. Neue Ereignisse ab 2027 dürfen zählen.
