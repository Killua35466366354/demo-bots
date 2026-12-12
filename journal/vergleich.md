# Demo-Vergleich, Stand 2026-12-12

Nur Demokonten. Verglichen wird in R (1 R = Risiko bis zum Stop). Soll = Schnitt der Bewertung 2025-2026 im selben Zeitraum.

| # | Strategie | Gruppe | Demo-Trades | Summe R | Gewinnfaktor | Demo-€ | Soll bisher | Aufstieg |
|---|---|---|---|---|---|---|---|---|
| 1 | Gold-Bot C/B | verbessern | 8 | +10,85 | 3,16 | +190,64 | 8,0 Trades, +1,73 R | 8 von 100 Demo-Trades, 39 von 61 Tagen |
| 2 | Gold nur Long (Teil C) | messung | 3 | +1,56 | 1,78 | +36,90 | – | Mess-Zeile: C allein gegen C und B, Urteil mit dem Gold-Bot Ende Januar 2027 (verpasst C-Signale, solange B offen ist) |
| 3 | Trend-Rücksetzer US100 | behalten | 1 | +0,25 | – | +0,58 | 1,3 Trades, +0,13 R | 1 von 100 Demo-Trades, 38 von 61 Tagen |
| 4 | Trend-Rücksetzer US500 | behalten | 1 | +0,13 | – | +0,54 | 1,4 Trades, +0,31 R | 1 von 100 Demo-Trades, 38 von 61 Tagen |
| 5 | Nasdaq Noise Long | behalten | 0 | +0,00 | – | +0,00 | 1,1 Trades, +0,13 R | 0 von 100 Demo-Trades, 38 von 61 Tagen |
| 6 | London GBP/USD | labor | 0 | +0,00 | – | +0,00 | 2,9 Trades, +0,32 R | 0 von 100 Demo-Trades, 37 von 61 Tagen |
| 7 | Trend-Rücksetzer Dow | labor | 2 | -1,00 | 0,00 | -2,11 | 1,3 Trades, +0,10 R | 2 von 100 Demo-Trades, 37 von 61 Tagen |
| 8 | Vortag EUR/USD 1 x ATR (Mess-Bot) (Standby) | messung | 3 | -3,00 | 0,00 | -22,11 | – | Mess-Bot: Vergleich mit Vortag EUR/USD, kein Aufstieg |
| 9 | Vortag EUR/USD (Standby) | behalten | 3 | -3,08 | 0,00 | -12,13 | 7,5 Trades, +2,40 R | 3 von 100 Demo-Trades, 38 von 61 Tagen |
| 10 | Vortag GBP/USD (Standby) | behalten | 4 | -4,04 | 0,00 | -13,77 | 7,3 Trades, +0,93 R | 4 von 100 Demo-Trades, 38 von 61 Tagen |
| 11 | Noise USD/JPY | labor | 15 | -0,21 | 0,42 | -1,86 | – | – |
| 12 | Vortag GBP/JPY | behalten | 4 | -4,08 | 0,00 | -18,09 | – | – |
| 13 | Gold Groß-Box, Stop 1,25-fach (Schatten) | zwilling | 26 | -5,06 | 0,61 | +0,00 | – | beendet am 2026-12-11: früh beendet nach VORAB_zwilling (Gewinnfaktor 0,60 nach 25 Trades, -5,2 R; Original im selben Zeitraum 1,49 und +6,9 R) |

**Kombi (6 Kern-Strategien auf einem Konto):** 13 Trades, -10,81 R, Gewinnfaktor 0,03, Soll bisher 18,6 Trades und +3,90 R. Aufstieg: 13 von 100 Demo-Trades, 38 von 61 Tagen.

| Monat | Kombi-Trades | Summe R | mit 1.000 € bei 1 % |
|---|---|---|---|
| 2026-11 | 8 | -8,12 | -81 € |
| 2026-12 | 5 | -2,70 | -27 € |

**Gruppe aller Bots (19 feste Mitglieder, davon 1 herausgefallen, suche/VORAB_aufstieg_alle.yaml):** 192 Trades, +16,36 R, Gewinnfaktor 1,14. Aufstieg: 192 von 100 Demo-Trades, 39 von 61 Tagen.
Ohne Hand-Bots und Hand-Ausstiege (suche/VORAB_aufstieg_regel.yaml, 18 feste Mitglieder): 102 Trades, -0,89 R, Gewinnfaktor 0,98.
Aus der Gruppe gefallen: pine-tp3 (Gewinnfaktor 0.52 nach 49 Trades).

## Auf Kirons Wunsch, außerhalb der Prüfung nach 15 und 40 Trades

Diese Bots haben ein festes Konto (suche/mitnutzer.py). Sie stehen nicht in der Rangliste und nicht in der Kombi. Ihr Urteil nach 40 Trades steht in ihrer eigenen Regeldatei. Den Weg zu echtem Geld regelt suche/VORAB_aufstieg_alle.yaml (Spalte Aufstieg).

| Bot | Konto | seit | Demo-Trades | Summe | Gewinnfaktor | Demo-€ | Urteil laut Bot | Regeldatei | Aufstieg |
|---|---|---|---|---|---|---|---|---|---|
| Nasdaq Eröffnungskerze | Account 1 | 2026-11-10 | 1 | -1,01 R | 0,00 | -5,05 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 1 von 100 Demo-Trades, 32 von 61 Tagen |
| DAX Eröffnungskerze | Account 1 | 2026-11-10 | 7 | -1,25 R | 0,75 | -6,43 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 7 von 100 Demo-Trades, 32 von 61 Tagen |
| Nikkei letzte halbe Stunde | Account 1 | 2026-11-10 | 8 | -0,30 % | 0,52 | -0,08 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 8 von 100 Demo-Trades, 32 von 61 Tagen |
| Gold-Staffel | Account 1 | 2026-11-10 | 8 | +0,19 R | 1,06 | +9,25 | Demo-Vorwärtstest, Vergleich mit dem Gold-Bot nach 40 Trades | suche/VORAB_gold_staffel.yaml | 8 von 100 Demo-Trades, 32 von 61 Tagen |
| Gold Groß-Box | Account 6 | 2026-11-10 | 34 | +6,90 R | 1,49 | +28,35 | läuft (34 von 40 Trades) | suche/VORAB_gold_grossbox.yaml | 34 von 100 Demo-Trades, 32 von 61 Tagen |
| Gold-Zonen Bruch | Account 2 | 2026-11-11 | 8 | -6,03 R | 0,00 | -29,14 | läuft (8 von 40 Trades) | suche/VORAB_gold_zonen_bot.yaml | 8 von 100 Demo-Trades, 31 von 61 Tagen |
| Gold 4-Std.-Ausbruch mit Tagestrend | Account 4 | 2026-11-12 | 6 | +1,48 R | 2,83 | +6,67 | läuft (6 von 40 Trades) | suche/VORAB_gold_ausbruch4h_bot.yaml | 6 von 100 Demo-Trades, 30 von 61 Tagen |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei | Account 7 | 2026-11-19 | 6 | -0,79 R | 0,42 | -4,00 | läuft (6 von 40 Trades) | suche/VORAB_welt_ausbruch4h_bot.yaml | 6 von 100 Demo-Trades, 23 von 61 Tagen |
| Bollinger Krypto umgedreht | Account 3 | 2026-11-20 | 22 | +3,24 R | 1,24 | +16,46 | läuft (22 von 40 Trades) | suche/VORAB_krypto_bollinger_bot.yaml | 22 von 100 Demo-Trades, 22 von 61 Tagen |
| Vorhersage-Modell Indizes | Account 6 | 2026-11-20 | 20 | +3,93 R | 5,97 | +16,09 | läuft (20 von 40 Trades) | suche/VORAB_modell_indizes_bot.yaml | 20 von 100 Demo-Trades, 22 von 61 Tagen |
| Tag nach einem VIX-Sprung | Account 5 | 2026-11-20 | 15 | +1,95 R | 4,93 | +9,55 | läuft (10 von 40 Trades) | suche/VORAB_vix_sprung_spaet.yaml | 15 von 100 Demo-Trades, 22 von 61 Tagen |
| Williams %R | Account 7 | 2026-11-20 | 2 | +1,14 R | – | +4,37 | läuft (2 von 40 Trades) | suche/VORAB_williams_bot.yaml | 2 von 100 Demo-Trades, 22 von 61 Tagen |
| 4-Std.-Ausbruch Bitcoin, Ether (Standby) | Account 5 | 2026-11-20 | 7 | -2,27 R | 0,27 | -11,18 | läuft (7 von 40 Trades) | suche/VORAB_krypto_ausbruch4h_bot.yaml | 7 von 100 Demo-Trades, 22 von 61 Tagen |
| Bündel ohne Gold | Vortag USDJPY | 2026-11-20 | 17 | -1,40 R | 0,82 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_buendel9_ohne_gold.yaml | 17 von 100 Demo-Trades, 22 von 61 Tagen |
| Gold-Bündel aus 3 Bots | Vortag USDJPY | 2026-11-26 | 8 | -0,82 R | 0,81 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_gold_buendel_bot.yaml | 8 von 100 Demo-Trades, 16 von 61 Tagen |
| V1 mit wachsendem Einsatz | Account 3 | 2026-11-26 | 17 | +0,83 R | 1,13 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_v1_wachsend_bot.yaml | 17 von 100 Demo-Trades, 16 von 61 Tagen |
| Short nach Spätmeldung | Account 1 | 2026-12-06 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_spaetmelder_short_bot.yaml | 0 von 100 Demo-Trades, 6 von 61 Tagen |
| Pine-Gold Hand auf Account 5 | Account 5 | 2026-11-10 | 90 | +17,24 R | 1,26 | +85,84 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_pine5m_abfang4h.yaml | 90 von 100 Demo-Trades, 32 von 61 Tagen. Hand-Bot, Regel-Ausstiege 75 Trades -10,17 R, Hand-Ausstiege 15 Trades +27,41 R |

Der Gold-Bot zählt hier ab 2026-11-03 09:05 UTC (seit dem Stop 1 x ATR). Der Wochenbericht zählt alle seine Demo-Trades seit dem 31.10.2026, darum kann dort ein Trade mehr stehen.
