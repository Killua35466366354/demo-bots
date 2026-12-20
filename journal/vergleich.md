# Demo-Vergleich, Stand 2026-12-20

Nur Demokonten. Verglichen wird in R (1 R = Risiko bis zum Stop). Soll = Schnitt der Bewertung 2025-2026 im selben Zeitraum.

| # | Strategie | Gruppe | Demo-Trades | Summe R | Gewinnfaktor | Demo-€ | Soll bisher | Aufstieg |
|---|---|---|---|---|---|---|---|---|
| 1 | Gold-Bot C/B | verbessern | 11 | +7,83 | 1,97 | +143,04 | 9,7 Trades, +2,08 R | 11 von 100 Demo-Trades, 47 von 61 Tagen |
| 2 | Gold nur Long (Teil C) | messung | 3 | +1,56 | 1,78 | +36,90 | – | Mess-Zeile: C allein gegen C und B, Urteil mit dem Gold-Bot Ende Januar 2027 (verpasst C-Signale, solange B offen ist) |
| 3 | Trend-Rücksetzer US100 | behalten | 1 | +0,25 | – | +0,58 | 1,6 Trades, +0,16 R | 1 von 100 Demo-Trades, 46 von 61 Tagen |
| 4 | Trend-Rücksetzer US500 | behalten | 1 | +0,13 | – | +0,54 | 1,7 Trades, +0,38 R | 1 von 100 Demo-Trades, 46 von 61 Tagen |
| 5 | Nasdaq Noise Long | behalten | 0 | +0,00 | – | +0,00 | 1,4 Trades, +0,16 R | 0 von 100 Demo-Trades, 46 von 61 Tagen |
| 6 | London GBP/USD | labor | 0 | +0,00 | – | +0,00 | 3,5 Trades, +0,39 R | 0 von 100 Demo-Trades, 45 von 61 Tagen |
| 7 | Trend-Rücksetzer Dow | labor | 2 | -1,00 | 0,00 | -2,11 | 1,5 Trades, +0,13 R | 2 von 100 Demo-Trades, 45 von 61 Tagen |
| 8 | Noise USD/JPY | labor | 15 | -0,21 | 0,42 | -1,86 | – | – |
| 9 | Vortag EUR/USD 1 x ATR (Mess-Bot) | messung | 3 | -3,00 | 0,00 | -22,11 | – | – |
| 10 | Vortag EUR/USD | behalten | 3 | -3,08 | 0,00 | -12,13 | – | – |
| 11 | Vortag GBP/USD | behalten | 4 | -4,04 | 0,00 | -13,77 | – | – |
| 12 | Vortag GBP/JPY | behalten | 4 | -4,08 | 0,00 | -18,09 | – | – |
| 13 | Gold Groß-Box, Stop 1,25-fach (Schatten) | zwilling | 26 | -5,06 | 0,61 | +0,00 | – | beendet am 2026-12-11: früh beendet nach VORAB_zwilling (Gewinnfaktor 0,60 nach 25 Trades, -5,2 R; Original im selben Zeitraum 1,49 und +6,9 R) |

**Kombi (6 Kern-Strategien auf einem Konto):** 13 Trades, -10,81 R, Gewinnfaktor 0,03, Soll bisher 4,7 Trades und +0,70 R. Aufstieg: 13 von 100 Demo-Trades, 46 von 61 Tagen.

| Monat | Kombi-Trades | Summe R | mit 1.000 € bei 1 % |
|---|---|---|---|
| 2026-11 | 8 | -8,12 | -81 € |
| 2026-12 | 5 | -2,70 | -27 € |

**Gruppe aller Bots (19 feste Mitglieder, davon 1 herausgefallen, suche/VORAB_aufstieg_alle.yaml):** 223 Trades, +27,82 R, Gewinnfaktor 1,22. Aufstieg: 223 von 100 Demo-Trades, 47 von 61 Tagen.
Ohne Hand-Bots und Hand-Ausstiege (suche/VORAB_aufstieg_regel.yaml, 18 feste Mitglieder): 116 Trades, +0,48 R, Gewinnfaktor 1,01.
Aus der Gruppe gefallen: pine-tp3 (Gewinnfaktor 0.52 nach 49 Trades).

## Auf Kirons Wunsch, außerhalb der Prüfung nach 15 und 40 Trades

Diese Bots haben ein festes Konto (suche/mitnutzer.py). Sie stehen nicht in der Rangliste und nicht in der Kombi. Ihr Urteil nach 40 Trades steht in ihrer eigenen Regeldatei. Den Weg zu echtem Geld regelt suche/VORAB_aufstieg_alle.yaml (Spalte Aufstieg).

| Bot | Konto | seit | Demo-Trades | Summe | Gewinnfaktor | Demo-€ | Urteil laut Bot | Regeldatei | Aufstieg |
|---|---|---|---|---|---|---|---|---|---|
| Nasdaq Eröffnungskerze | Account 1 | 2026-11-10 | 1 | -1,01 R | 0,00 | -5,05 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 1 von 100 Demo-Trades, 40 von 61 Tagen |
| DAX Eröffnungskerze | Account 1 | 2026-11-10 | 7 | -1,25 R | 0,75 | -6,43 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 7 von 100 Demo-Trades, 40 von 61 Tagen |
| Nikkei letzte halbe Stunde | Account 1 | 2026-11-10 | 9 | -0,45 % | 0,42 | -0,13 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 9 von 100 Demo-Trades, 40 von 61 Tagen |
| Gold-Staffel | Account 1 | 2026-11-10 | 10 | -1,83 R | 0,63 | -13,63 | Demo-Vorwärtstest, Vergleich mit dem Gold-Bot nach 40 Trades | suche/VORAB_gold_staffel.yaml | 10 von 100 Demo-Trades, 40 von 61 Tagen |
| Gold Groß-Box | Account 6 | 2026-11-10 | 42 | +8,85 R | 1,56 | +38,25 | bestanden nach 40 Trades, Kiron entscheidet über den nächsten Schritt | suche/VORAB_gold_grossbox.yaml | 42 von 100 Demo-Trades, 40 von 61 Tagen |
| Gold-Zonen Bruch | Account 2 | 2026-11-11 | 9 | -1,58 R | 0,74 | -7,26 | läuft (9 von 40 Trades) | suche/VORAB_gold_zonen_bot.yaml | 9 von 100 Demo-Trades, 39 von 61 Tagen |
| Gold 4-Std.-Ausbruch mit Tagestrend | Account 4 | 2026-11-12 | 6 | +1,48 R | 2,83 | +6,67 | läuft (6 von 40 Trades) | suche/VORAB_gold_ausbruch4h_bot.yaml | 6 von 100 Demo-Trades, 38 von 61 Tagen |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei | Account 7 | 2026-11-19 | 6 | -0,79 R | 0,42 | -4,00 | läuft (6 von 40 Trades) | suche/VORAB_welt_ausbruch4h_bot.yaml | 6 von 100 Demo-Trades, 31 von 61 Tagen |
| Bollinger Krypto umgedreht | Account 3 | 2026-11-20 | 32 | -2,14 R | 0,90 | -10,07 | läuft (32 von 40 Trades) | suche/VORAB_krypto_bollinger_bot.yaml | 32 von 100 Demo-Trades, 30 von 61 Tagen |
| Vorhersage-Modell Indizes | Account 6 | 2026-11-20 | 25 | +3,04 R | 2,81 | +12,30 | läuft (25 von 40 Trades) | suche/VORAB_modell_indizes_bot.yaml | 25 von 100 Demo-Trades, 30 von 61 Tagen |
| Tag nach einem VIX-Sprung | Account 5 | 2026-11-20 | 15 | +1,95 R | 4,93 | +9,55 | läuft (10 von 40 Trades) | suche/VORAB_vix_sprung_spaet.yaml | 15 von 100 Demo-Trades, 30 von 61 Tagen |
| Williams %R | Account 7 | 2026-11-20 | 4 | +1,55 R | – | +6,27 | läuft (4 von 40 Trades) | suche/VORAB_williams_bot.yaml | 4 von 100 Demo-Trades, 30 von 61 Tagen |
| 4-Std.-Ausbruch Bitcoin, Ether (Standby) | Account 5 | 2026-11-20 | 7 | -2,27 R | 0,27 | -11,18 | läuft (7 von 40 Trades) | suche/VORAB_krypto_ausbruch4h_bot.yaml | 7 von 100 Demo-Trades, 30 von 61 Tagen |
| Bündel ohne Gold | Vortag USDJPY | 2026-11-20 | 17 | -1,40 R | 0,82 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_buendel9_ohne_gold.yaml | 17 von 100 Demo-Trades, 30 von 61 Tagen |
| Gold-Bündel aus 3 Bots | Vortag USDJPY | 2026-11-26 | 12 | -0,86 R | 0,88 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_gold_buendel_bot.yaml | 12 von 100 Demo-Trades, 24 von 61 Tagen |
| V1 mit wachsendem Einsatz | Account 3 | 2026-11-26 | 21 | +0,82 R | 1,09 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_v1_wachsend_bot.yaml | 21 von 100 Demo-Trades, 24 von 61 Tagen |
| Short nach Spätmeldung | Account 1 | 2026-12-06 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_spaetmelder_short_bot.yaml | 0 von 100 Demo-Trades, 14 von 61 Tagen |
| Pine-Gold Hand auf Account 5 | Account 5 | 2026-11-10 | 107 | +27,34 R | 1,39 | +135,82 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_pine5m_abfang4h.yaml | 107 von 100 Demo-Trades, 40 von 61 Tagen. Hand-Bot, Regel-Ausstiege 92 Trades -0,08 R, Hand-Ausstiege 15 Trades +27,41 R |

Der Gold-Bot zählt hier ab 2026-11-03 09:05 UTC (seit dem Stop 1 x ATR). Der Wochenbericht zählt alle seine Demo-Trades seit dem 31.10.2026, darum kann dort ein Trade mehr stehen.
