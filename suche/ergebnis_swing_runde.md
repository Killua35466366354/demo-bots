# Swing-Runde, Ergebnis vom 19.12.2026

Am letzten Tief kaufen und am letzten Hoch verkaufen bringt auf Stunden- und 4-Std.-Kerzen nichts. Alle acht
Fassungen sind durchgefallen. Vor den Kosten liegen die Trades fast genau bei null, der Spread macht daraus einen
sicheren Verlust. Darum gibt es dafür keinen Demo-Bot.

Auftrag von Kiron am 19.12.2026 11:17 UTC (Sprachtext): "beim letzten Tief im 4-Stunden-Chart oder 1-Stunden-Chart
kaufen und dann beim letzten Hoch einfach verkaufen ... und dann einfach wieder rausgehen", nach 2 oder 3 Kerzen.
Regeldatei `suche/VORAB_swing_runde.yaml`, Rechnung `suche/swing_runde.py`, versiegelt am 19.12.2026 um 11:31 UTC im
Protokoll und committet, bevor mit Kursen ab 2024 gerechnet wurde. Einmal gerechnet.

## Was gerechnet wurde

- Swing-Tief ist eine Kerze mit tieferem Tief als die zwei Kerzen davor und nicht höher als die zwei danach. Berührt der
  Kurs das letzte feste Swing-Tief wieder, wird gekauft. Am letzten Swing-Hoch wird verkauft (Short).
- Ziel ist die Gegenseite (beim Kauf das letzte Swing-Hoch), Stop ein ATR der Zeitebene, spätestens nach 2 oder 3 Kerzen
  zum Markt raus.
- Stunde und 4 Std., je 2 und 3 Kerzen, je mit und ohne Tagestrend. Acht Varianten, Holm über acht.
- Neun Märkte zusammen: US500, US100, DAX, FTSE, Nikkei, Gold, EUR/USD, GBP/USD, USD/JPY. Kosten sind der Spread von
  Capital.com je Viertelstunde, die Übernacht-Gebühr und beim robusten Lauf das 1,5-fache davon.

## Ergebnis 01.01.2024 bis 30.10.2026

| Variante | Trades je Woche | Gewinnfaktor | 1,5-fache Kosten | Hälften | 2026 | Summe R | Zufall geschlagen |
|---|---|---|---|---|---|---|---|
| 1 Std., 2 Kerzen | 114 | 0,82 | 0,75 | 0,82 / 0,83 | 0,84 | −1.329 | 57 % |
| 1 Std., 3 Kerzen | 110 | 0,86 | 0,78 | 0,84 / 0,87 | 0,89 | −1.177 | 93 % |
| 4 Std., 2 Kerzen | 31 | 0,85 | 0,81 | 0,90 / 0,81 | 0,80 | −299 | 13 % |
| 4 Std., 3 Kerzen | 30 | 0,86 | 0,82 | 0,89 / 0,82 | 0,80 | −320 | 11 % |
| 1 Std., 2 Kerzen, mit Trend | 52 | 0,82 | 0,74 | 0,78 / 0,85 | 0,83 | −659 | 24 % |
| 1 Std., 3 Kerzen, mit Trend | 52 | 0,84 | 0,76 | 0,81 / 0,87 | 0,88 | −636 | 43 % |
| 4 Std., 2 Kerzen, mit Trend | 14 | 0,83 | 0,79 | 0,88 / 0,78 | 0,71 | −162 | 5 % |
| 4 Std., 3 Kerzen, mit Trend | 14 | 0,84 | 0,81 | 0,85 / 0,83 | 0,76 | −168 | 6 % |

Hürden (suche/VORAB_bewertung_2024_26.yaml): mindestens 100 Trades, Gewinnfaktor ab 1,2, mit 1,5-fachen Kosten ab 1,0,
beide Hälften und 2026 über 1,0, mindestens 95 % der verschobenen Läufe geschlagen, Holm und z ab 3. Jede Variante
verfehlt den Gewinnfaktor, die Kosten, die Hälften und 2026.

**Wohin das Geld geht:** Je Trade kostet der Spread im Mittel 0,066 R auf der Stunde und 0,030 R auf 4 Std., die
Übernacht-Gebühr 0,003 bis 0,013 R. Die Trades verlieren im Mittel 0,065 bis 0,085 R. Ohne Kosten lägen sie also nahe
null. Der Kurs am letzten Tief oder Hoch ist ein Münzwurf, ob er abprallt oder durchbricht.

**Kauf gegen Verkauf:** Käufe am Swing-Tief waren weniger schlecht (Gewinnfaktor 0,85 bis 0,91) als Verkäufe am
Swing-Hoch (0,70 bis 0,82). Das ist der Aufwärtstrend von Indizes und Gold 2024 bis 2026, kein Vorteil der Regel.

**Je Markt:** Kein Markt liegt in einer Variante klar über 1. Am besten US500 auf 4 Std. (1,00), FTSE auf 4 Std. mit
3 Kerzen (1,01) und Nikkei auf 4 Std. mit Trend (1,09 bei 249 Trades). Einen Markt danach auszusuchen wäre Auswahl im
Nachhinein.

**Beispiel in Euro:** Auf einem Konto mit 1.000 € und 10 € Risiko je Trade verliert jede Fassung etwa 65 bis 85 € je
100 Trades. Die beste Fassung (4 Std., 2 Kerzen, mit Trend) hätte in 34 Monaten bei rund 14 Trades je Woche etwa
1.600 € verloren, das Konto wäre leer gewesen. Vor 2024 (nur Auskunft) sah es genauso aus, Gewinnfaktor 0,70 bis 0,84.

## Prüfung vor dem Siegel (kein Ergebnis)

- Entwicklung mit Kursen März 2021 bis Dezember 2023: Gewinnfaktor 0,76 bis 0,89, an einer 4-Std.-Kerze des US500 von
  Hand nachgeprüft.
- 12 Probeläufe auf erfundenen Märkten ohne Vorteil (96 Varianten): z im Mittel 0,14, Streuung 1,08, kein Kandidat,
  keiner bestanden.

## Was daraus folgt

- Kein Demo-Bot. Einträge im Archiv `suche/VERWORFEN.md` (swing-runde-*) und Lehre 66.
- Nicht noch einmal mit anderer Flanke, anderem Stop, anderer Haltedauer oder einem ausgesuchten Markt nachrechnen.
- Verwandt und schon im Archiv: Turtle Soup, Bollinger mit RSI, die Abpraller der Gold-Matrix. Was auf diesen
  Zeitebenen bestanden hat, folgt dem Trend (Gold 4-Std.-Ausbruch) oder kauft Rücksetzer auf Tageskerzen (US500).
