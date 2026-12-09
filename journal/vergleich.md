# Demo-Vergleich, Stand 2026-12-09

Nur Demokonten. Verglichen wird in R (1 R = Risiko bis zum Stop). Soll = Schnitt der Bewertung 2025-2026 im selben Zeitraum.

| # | Strategie | Gruppe | Demo-Trades | Summe R | Gewinnfaktor | Demo-€ | Soll bisher | Aufstieg |
|---|---|---|---|---|---|---|---|---|
| 1 | Gold-Bot C/B | verbessern | 8 | +10,85 | 3,16 | +190,64 | 7,4 Trades, +1,59 R | 8 von 100 Demo-Trades, 36 von 61 Tagen |
| 2 | Gold nur Long (Teil C) | messung | 3 | +1,56 | 1,78 | +36,90 | – | Mess-Zeile: C allein gegen C und B, Urteil mit dem Gold-Bot Ende Januar 2027 (verpasst C-Signale, solange B offen ist) |
| 3 | Trend-Rücksetzer US100 | behalten | 1 | +0,25 | – | +0,58 | 1,2 Trades, +0,12 R | 1 von 100 Demo-Trades, 35 von 61 Tagen |
| 4 | Trend-Rücksetzer US500 | behalten | 1 | +0,13 | – | +0,54 | 1,3 Trades, +0,29 R | 1 von 100 Demo-Trades, 35 von 61 Tagen |
| 5 | Nasdaq Noise Long | behalten | 0 | +0,00 | – | +0,00 | 1,0 Trades, +0,12 R | 0 von 100 Demo-Trades, 35 von 61 Tagen |
| 6 | London GBP/USD | labor | 0 | +0,00 | – | +0,00 | 2,7 Trades, +0,30 R | 0 von 100 Demo-Trades, 34 von 61 Tagen |
| 7 | Trend-Rücksetzer Dow | labor | 2 | -1,00 | 0,00 | -2,11 | 1,2 Trades, +0,10 R | 2 von 100 Demo-Trades, 34 von 61 Tagen |
| 8 | Gold Groß-Box, Stop 1,25-fach (Schatten) | zwilling | 19 | -2,12 | 0,77 | +0,00 | – | Zwilling: 19 von 40 Trades |
| 9 | Vortag EUR/USD 1 x ATR (Mess-Bot) (Standby) | messung | 3 | -3,00 | 0,00 | -22,11 | – | Mess-Bot: Vergleich mit Vortag EUR/USD, kein Aufstieg |
| 10 | Vortag EUR/USD (Standby) | behalten | 3 | -3,08 | 0,00 | -12,13 | 6,9 Trades, +2,20 R | 3 von 100 Demo-Trades, 35 von 61 Tagen |
| 11 | Vortag GBP/USD (Standby) | behalten | 4 | -4,04 | 0,00 | -13,77 | 6,7 Trades, +0,85 R | 4 von 100 Demo-Trades, 35 von 61 Tagen |
| 12 | Noise USD/JPY | labor | 15 | -0,21 | 0,42 | -1,86 | – | – |
| 13 | Vortag GBP/JPY | behalten | 4 | -4,08 | 0,00 | -18,09 | – | – |

**Kombi (6 Kern-Strategien auf einem Konto):** 13 Trades, -10,81 R, Gewinnfaktor 0,03, Soll bisher 17,1 Trades und +3,58 R. Aufstieg: 13 von 100 Demo-Trades, 35 von 61 Tagen.

| Monat | Kombi-Trades | Summe R | mit 1.000 € bei 1 % |
|---|---|---|---|
| 2026-11 | 8 | -8,12 | -81 € |
| 2026-12 | 5 | -2,70 | -27 € |

**Gruppe aller Bots (19 feste Mitglieder, davon 1 herausgefallen, suche/VORAB_aufstieg_alle.yaml):** 177 Trades, +16,10 R, Gewinnfaktor 1,16. Aufstieg: 177 von 100 Demo-Trades, 36 von 61 Tagen.
Aus der Gruppe gefallen: pine-tp3 (Gewinnfaktor 0.52 nach 49 Trades).

## Auf Kirons Wunsch, außerhalb der Prüfung nach 15 und 40 Trades

Diese Bots haben ein festes Konto (suche/mitnutzer.py). Sie stehen nicht in der Rangliste und nicht in der Kombi. Ihr Urteil nach 40 Trades steht in ihrer eigenen Regeldatei. Den Weg zu echtem Geld regelt suche/VORAB_aufstieg_alle.yaml (Spalte Aufstieg).

| Bot | Konto | seit | Demo-Trades | Summe | Gewinnfaktor | Demo-€ | Urteil laut Bot | Regeldatei | Aufstieg |
|---|---|---|---|---|---|---|---|---|---|
| Nasdaq Eröffnungskerze | Account 1 | 2026-11-10 | 1 | -1,01 R | 0,00 | -5,05 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 1 von 100 Demo-Trades, 29 von 61 Tagen |
| DAX Eröffnungskerze | Account 1 | 2026-11-10 | 7 | -1,25 R | 0,75 | -6,43 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 7 von 100 Demo-Trades, 29 von 61 Tagen |
| Nikkei letzte halbe Stunde | Account 1 | 2026-11-10 | 7 | -0,53 % | 0,17 | -0,16 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 7 von 100 Demo-Trades, 29 von 61 Tagen |
| Gold-Staffel | Account 1 | 2026-11-10 | 7 | +0,30 R | 1,10 | +11,62 | Demo-Vorwärtstest, Vergleich mit dem Gold-Bot nach 40 Trades | suche/VORAB_gold_staffel.yaml | 7 von 100 Demo-Trades, 29 von 61 Tagen |
| Gold Groß-Box | Account 6 | 2026-11-10 | 30 | +8,31 R | 1,68 | +34,75 | läuft (30 von 40 Trades) | suche/VORAB_gold_grossbox.yaml | 30 von 100 Demo-Trades, 29 von 61 Tagen |
| Gold-Zonen Bruch | Account 2 | 2026-11-11 | 7 | -5,03 R | 0,00 | -24,21 | läuft (7 von 40 Trades) | suche/VORAB_gold_zonen_bot.yaml | 7 von 100 Demo-Trades, 28 von 61 Tagen |
| Gold 4-Std.-Ausbruch mit Tagestrend | Account 4 | 2026-11-12 | 5 | +1,62 R | 3,44 | +7,26 | läuft (5 von 40 Trades) | suche/VORAB_gold_ausbruch4h_bot.yaml | 5 von 100 Demo-Trades, 27 von 61 Tagen |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei | Account 7 | 2026-11-19 | 4 | -0,61 R | 0,39 | -3,21 | läuft (4 von 40 Trades) | suche/VORAB_welt_ausbruch4h_bot.yaml | 4 von 100 Demo-Trades, 20 von 61 Tagen |
| Bollinger Krypto umgedreht | Account 3 | 2026-11-20 | 21 | +4,32 R | 1,35 | +21,67 | läuft (21 von 40 Trades) | suche/VORAB_krypto_bollinger_bot.yaml | 21 von 100 Demo-Trades, 19 von 61 Tagen |
| Vorhersage-Modell Indizes | Account 6 | 2026-11-20 | 20 | +3,93 R | 5,97 | +16,09 | läuft (20 von 40 Trades) | suche/VORAB_modell_indizes_bot.yaml | 20 von 100 Demo-Trades, 19 von 61 Tagen |
| Tag nach einem VIX-Sprung | Account 5 | 2026-11-20 | 10 | +1,67 R | 5,04 | +8,29 | läuft (5 von 40 Trades) | suche/VORAB_vix_sprung_spaet.yaml | 10 von 100 Demo-Trades, 19 von 61 Tagen |
| Williams %R | Account 7 | 2026-11-20 | 2 | +1,14 R | – | +4,37 | läuft (2 von 40 Trades) | suche/VORAB_williams_bot.yaml | 2 von 100 Demo-Trades, 19 von 61 Tagen |
| 4-Std.-Ausbruch Bitcoin, Ether (Standby) | Account 5 | 2026-11-20 | 7 | -2,27 R | 0,27 | -11,18 | läuft (7 von 40 Trades) | suche/VORAB_krypto_ausbruch4h_bot.yaml | 7 von 100 Demo-Trades, 19 von 61 Tagen |
| Bündel ohne Gold | Vortag USDJPY | 2026-11-20 | 15 | -1,27 R | 0,83 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_buendel9_ohne_gold.yaml | 15 von 100 Demo-Trades, 19 von 61 Tagen |
| Gold-Bündel aus 3 Bots | Vortag USDJPY | 2026-11-26 | 6 | +0,34 R | 1,11 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_gold_buendel_bot.yaml | 6 von 100 Demo-Trades, 13 von 61 Tagen |
| V1 mit wachsendem Einsatz | Account 3 | 2026-11-26 | 13 | +2,11 R | 1,44 | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_v1_wachsend_bot.yaml | 13 von 100 Demo-Trades, 13 von 61 Tagen |
| Short nach Spätmeldung | Account 1 | 2026-12-06 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_spaetmelder_short_bot.yaml | 0 von 100 Demo-Trades, 3 von 61 Tagen |
| Pine-Gold Hand auf Account 5 | Account 5 | 2026-11-10 | 82 | +14,32 R | 1,24 | +70,66 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_pine5m_abfang4h.yaml | 82 von 100 Demo-Trades, 29 von 61 Tagen |

Der Gold-Bot zählt hier ab 2026-11-03 09:05 UTC (seit dem Stop 1 x ATR). Der Wochenbericht zählt alle seine Demo-Trades seit dem 31.10.2026, darum kann dort ein Trade mehr stehen.
