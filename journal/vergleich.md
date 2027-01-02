# Demo-Vergleich, Stand 2027-01-02

Nur Demokonten. Verglichen wird in R (1 R = Risiko bis zum Stop). Soll = Schnitt der Bewertung 2025-2026 im selben Zeitraum.

| # | Strategie | Gruppe | Demo-Trades | Summe R | Gewinnfaktor | Demo-€ | Soll bisher | Aufstieg |
|---|---|---|---|---|---|---|---|---|
| 1 | Gold-Bot C/B | verbessern | 15 | +8,53 | 1,76 | +147,94 | 12,4 Trades, +2,66 R | 15 von 100 Demo-Trades, 60 von 61 Tagen |
| 2 | Gold nur Long (Teil C) | messung | 3 | +1,29 | 1,60 | +36,90 | – | Mess-Zeile: C allein gegen C und B, Urteil mit dem Gold-Bot Ende Januar 2027 (verpasst C-Signale, solange B offen ist) |
| 3 | Trend-Rücksetzer US100 | behalten | 2 | +0,02 | 1,10 | +0,10 | 2,0 Trades, +0,20 R | 2 von 100 Demo-Trades, 59 von 61 Tagen |
| 4 | Nasdaq Noise Long | behalten | 0 | +0,00 | – | +0,00 | 1,8 Trades, +0,20 R | 0 von 100 Demo-Trades, 59 von 61 Tagen |
| 5 | London GBP/USD (Standby) | labor | 0 | +0,00 | – | +0,00 | 4,6 Trades, +0,51 R | 0 von 100 Demo-Trades, 58 von 61 Tagen |
| 6 | Trend-Rücksetzer US500 | behalten | 2 | -0,15 | 0,46 | -0,55 | 2,2 Trades, +0,49 R | 2 von 100 Demo-Trades, 59 von 61 Tagen |
| 7 | Gold 4-Std.-Ausbruch, vier Startzeiten | zwilling | 2 | -0,34 | 0,00 | -1,30 | – | Zwilling: 2 von 40 Trades |
| 8 | Trend-Rücksetzer Dow | labor | 3 | -1,30 | 0,00 | -2,75 | 2,0 Trades, +0,16 R | 3 von 100 Demo-Trades, 58 von 61 Tagen |
| 9 | Noise USD/JPY | labor | 15 | -0,21 | 0,42 | -1,86 | – | – |
| 10 | Gold-Hand-Bot | abgeschaltet | 2 | -2,03 | 0,00 | -9,94 | – | – |
| 11 | Gold-Staffel | abgeschaltet | 13 | -2,63 | 0,62 | -29,63 | – | – |
| 12 | Vortag EUR/USD 1 x ATR (Mess-Bot) | messung | 3 | -3,00 | 0,00 | -22,11 | – | – |
| 13 | Vortag EUR/USD | behalten | 3 | -3,08 | 0,00 | -12,13 | – | – |
| 14 | Vortag GBP/USD | behalten | 4 | -4,04 | 0,00 | -13,77 | – | – |
| 15 | Vortag GBP/JPY | behalten | 4 | -4,08 | 0,00 | -18,09 | – | – |
| 16 | Gold Groß-Box, Stop 1,25-fach (Schatten) | zwilling | 26 | -5,06 | 0,61 | +0,00 | – | beendet am 2026-12-11: früh beendet nach VORAB_zwilling (Gewinnfaktor 0,60 nach 25 Trades, -5,2 R; Original im selben Zeitraum 1,49 und +6,9 R) |
| 17 | Pine-Gold TP 3 € | abgeschaltet | 49 | -14,63 | 0,52 | -71,99 | – | – |

**Kombi (6 Kern-Strategien auf einem Konto):** 15 Trades, -11,33 R, Gewinnfaktor 0,03, Soll bisher 23,1 Trades und +4,69 R. Aufstieg: 15 von 100 Demo-Trades, 59 von 61 Tagen.

| Monat | Kombi-Trades | Summe R | mit 1.000 € bei 1 % |
|---|---|---|---|
| 2026-11 | 8 | -8,12 | -81 € |
| 2026-12 | 7 | -3,21 | -32 € |

**Gruppe aller Bots (19 feste Mitglieder, davon 1 herausgefallen, suche/VORAB_aufstieg_alle.yaml):** 279 Trades, +28,27 R, Gewinnfaktor 1,19. Aufstieg: ohne Hand-Bots und Hand-Ausstiege: 153 von 100 Demo-Trades, 60 von 61 Tagen.
Ohne Hand-Bots und Hand-Ausstiege (suche/VORAB_aufstieg_regel.yaml, 18 feste Mitglieder): 153 Trades, -1,09 R, Gewinnfaktor 0,98.
Ist die Gruppe am 10.03.2027 nicht reif, endet sie als Weg zu echtem Geld (suche/VORAB_prueftage.yaml).
Aus der Gruppe gefallen: pine-tp3 (Gewinnfaktor 0.52 nach 49 Trades).

## Auf Kirons Wunsch, außerhalb der Prüfung nach 15 und 40 Trades

Diese Bots haben ein festes Konto (suche/mitnutzer.py). Sie stehen nicht in der Rangliste und nicht in der Kombi. Ihr Urteil nach 40 Trades steht in ihrer eigenen Regeldatei. Den Weg zu echtem Geld regelt suche/VORAB_aufstieg_alle.yaml (Spalte Aufstieg). Wird einer abgeschaltet, steht er unten in der Rangliste. Seine Monatssummen in journal/vergleich.json sind dort wie im Journal gebucht, ohne Abzug der Gebühr über Nacht.

| Bot | Konto | seit | Demo-Trades | Summe | Gewinnfaktor | Demo-€ | Urteil laut Bot | Regeldatei | Aufstieg |
|---|---|---|---|---|---|---|---|---|---|
| Nasdaq Eröffnungskerze | Account 1 | 2026-11-10 | 1 | -1,01 R | 0,00 | -5,05 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 1 von 100 Demo-Trades, 53 von 61 Tagen |
| DAX Eröffnungskerze | Account 1 | 2026-11-10 | 10 | -1,69 R | 0,76 | -8,81 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 10 von 100 Demo-Trades, 53 von 61 Tagen |
| Nikkei letzte halbe Stunde (Standby) | Account 1 | 2026-11-10 | 10 | -0,49 % | 0,40 | -0,15 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_scalping_opens.yaml | 10 von 100 Demo-Trades, 53 von 61 Tagen |
| Gold-Staffel, genauere Einstiege | Account 1 | 2026-12-25 | 7 | -2,05 R | 0,45 | -10,06 | läuft (7 von 40 Trades) | suche/VORAB_gold_praezise.yaml | 7 von 100 Demo-Trades, 8 von 61 Tagen |
| Gold Groß-Box (Regel geändert am 25.12.2026, vorher 51 Trades und +10,80 R) | Account 6 | 2026-12-25 | 11 | -2,42 R | 0,51 | -10,79 | läuft (11 von 40 Trades) | suche/VORAB_gold_grossbox_trend.yaml | 11 von 100 Demo-Trades, 8 von 61 Tagen |
| Gold-Zonen Bruch | Account 2 | 2026-11-11 | 11 | -1,62 R | 0,73 | -7,31 | läuft (11 von 40 Trades) | suche/VORAB_gold_zonen_bot.yaml | 11 von 100 Demo-Trades, 52 von 61 Tagen |
| Gold 4-Std.-Ausbruch mit Tagestrend | Account 4 | 2026-11-12 | 8 | +1,77 R | 3,18 | +7,95 | läuft (8 von 40 Trades) | suche/VORAB_gold_ausbruch4h_bot.yaml | 8 von 100 Demo-Trades, 51 von 61 Tagen |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei | Account 7 | 2026-11-19 | 11 | -2,20 R | 0,21 | -9,56 | läuft (11 von 40 Trades) | suche/VORAB_welt_ausbruch4h_bot.yaml | 11 von 100 Demo-Trades, 44 von 61 Tagen |
| Bollinger Krypto umgedreht (Standby) | Account 3 | 2026-11-20 | 35 | -4,41 R | 0,82 | -21,41 | läuft (35 von 40 Trades) | suche/VORAB_krypto_bollinger_bot.yaml | 35 von 100 Demo-Trades, 43 von 61 Tagen |
| Vorhersage-Modell Indizes | Account 6 | 2026-11-20 | 34 | +3,57 R | 2,99 | +14,11 | läuft (34 von 40 Trades) | suche/VORAB_modell_indizes_2027.yaml | 34 von 100 Demo-Trades, 43 von 61 Tagen |
| Tag nach einem VIX-Sprung | Account 5 | 2026-11-20 | 15 | +1,95 R | 4,93 | +9,55 | läuft (10 von 40 Trades) | suche/VORAB_vix_sprung_spaet.yaml | 15 von 100 Demo-Trades, 43 von 61 Tagen |
| Williams %R | Account 7 | 2026-11-20 | 4 | +1,55 R | – | +6,27 | läuft (4 von 40 Trades) | suche/VORAB_williams_bot.yaml | 4 von 100 Demo-Trades, 43 von 61 Tagen |
| 4-Std.-Ausbruch Bitcoin, Ether (Standby) | Account 5 | 2026-11-20 | 7 | -2,27 R | 0,27 | -11,18 | läuft (7 von 40 Trades) | suche/VORAB_krypto_ausbruch4h_bot.yaml | 7 von 100 Demo-Trades, 43 von 61 Tagen |
| Bündel ohne Gold (Standby) | Vortag USDJPY | 2026-11-20 | 20 | -3,36 R | 0,66 | -22,32 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_buendel9_ohne_gold.yaml | 20 von 100 Demo-Trades, 43 von 61 Tagen |
| Gold-Bündel aus 3 Bots (Standby) | Vortag USDJPY | 2026-11-26 | 15 | -1,91 R | 0,77 | -12,43 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_gold_buendel_bot.yaml | 15 von 100 Demo-Trades, 37 von 61 Tagen |
| V1 mit wachsendem Einsatz (Standby) | Account 3 | 2026-11-26 | 30 | -3,46 R | 0,75 | -63,60 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_v1_wachsend_bot.yaml | 30 von 100 Demo-Trades, 37 von 61 Tagen |
| V1 mit regelmäßigen Bots | Account 3 | 2026-12-25 | 6 | +0,06 R | 1,68 | +1,34 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_v1_regelmaessig_bot.yaml | 6 von 100 Demo-Trades, 8 von 61 Tagen |
| Verbund-Bot | Account 3 | 2026-12-23 | 31 | -5,59 % | 0,48 | -27,60 | Übungs-Bot, der andere Bots kopiert. Er steigt nie von selbst zu echtem Geld auf | suche/VORAB_verbund_bot.yaml | Übungs-Bot, der andere Bots kopiert. Er steigt nie von selbst zu echtem Geld auf |
| Gold-Karte | Account 3 | 2026-12-25 | 14 | -3,56 R | 0,41 | -17,28 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_gold_karte_bot.yaml | 14 von 100 Demo-Trades, 8 von 61 Tagen |
| Wochenplan | Account 3 | 2027-01-03 | 0 | +0,00 R | – | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_wochenplan_bot.yaml | 0 von 100 Demo-Trades, 0 von 61 Tagen |
| Mit der Nachricht | Account 3 | 2027-01-11 | 0 | +0,00 R | – | +0,00 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_mit_nachricht_bot.yaml | 0 von 100 Demo-Trades, 0 von 61 Tagen |
| Short nach Spätmeldung | Account 1 | 2026-12-06 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_spaetmelder_short_bot.yaml | 0 von 100 Demo-Trades, 27 von 61 Tagen |
| Tokio-Ausbruch USD/JPY | Account 7 | 2026-12-22 | 6 | +3,10 R | 4,08 | +15,23 | läuft (6 von 40 Trades) | suche/VORAB_tokio_usdjpy_bot.yaml | 6 von 100 Demo-Trades, 11 von 61 Tagen |
| Übung: Gold über dem 15-Tage-Hoch | US500 | 2026-12-24 | 1 | -1,01 R | 0,00 | -4,77 | läuft (1 von 40 Trades) | suche/VORAB_uebung_gold_hoch15.yaml | 1 von 100 Demo-Trades, 9 von 61 Tagen |
| Übung: Krypto gegen den US100 | US500 | 2026-12-23 | 2 | -2,03 R | 0,00 | -9,96 | läuft (2 von 40 Trades) | suche/VORAB_uebung_krypto_us100.yaml | 2 von 100 Demo-Trades, 10 von 61 Tagen |
| Übung: Krypto-Ausbruch aus dem 4-Std.-Band | US500 | 2026-12-23 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_uebung_krypto_band4h.yaml | 0 von 100 Demo-Trades, 10 von 61 Tagen |
| Übung: Gold läuft auf einmal weit | US500 | 2026-12-23 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_uebung_gold_schub.yaml | 0 von 100 Demo-Trades, 10 von 61 Tagen |
| Übung: Coinbase-Aufschlag | US500 | 2026-12-23 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_uebung_coinbase.yaml | 0 von 100 Demo-Trades, 10 von 61 Tagen |
| Öl nach einem Kriegsschock | US500 | 2026-12-25 | 0 | +0,00 R | – | +0,00 | läuft (0 von 40 Trades) | suche/VORAB_oel_schock.yaml | 0 von 100 Demo-Trades, 8 von 61 Tagen |
| US100 vor dem Börsenstart | Account 2 | 2026-12-28 | 4 | +6,67 R | 3,18 | +33,51 | übt (4 von 100 Trades) | suche/VORAB_us100_vorboerse.yaml | 4 von 100 Demo-Trades, 5 von 61 Tagen |
| Ausbruch aus dem 2-Std.-Band | Account 4 | 2026-12-25 | 1 | +0,23 R | – | +1,11 | läuft (1 von 40 Trades) | suche/VORAB_band_ausbruch2h.yaml | 1 von 100 Demo-Trades, 8 von 61 Tagen |
| Nachlegen beim Comeback | Account 1 | 2026-12-25 | 3 | +0,80 R | 25,01 | +3,98 | Urteil nach VORAB_aufstieg_alle.yaml (einzeln): 100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3 | suche/VORAB_nachlegen_bot.yaml | 3 von 100 Demo-Trades, 8 von 61 Tagen |
| Pine-Gold Hand auf Account 5 | Account 5 | 2026-11-10 | 126 | +29,36 R | 1,37 | +149,60 | Demo-Vorwärtstest, Urteil nach 40 Trades | suche/VORAB_pine5m_abfang4h.yaml | 126 von 100 Demo-Trades, 53 von 61 Tagen. Hand-Bot, Regel-Ausstiege 111 Trades +1,95 R, Hand-Ausstiege 15 Trades +27,41 R |

Der Gold-Bot zählt hier ab 2026-11-03 09:05 UTC (seit dem Stop 1 x ATR). Der Wochenbericht zählt alle seine Demo-Trades seit dem 31.10.2026, darum kann dort ein Trade mehr stehen.
