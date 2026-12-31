# Marken zum Verworfen-Archiv

Von 571 Einträgen in `suche/VERWORFEN.md` lassen sich 241 mit Trades und Gewinnfaktor einordnen. 141 davon sind klar
schlecht, 89 hatten zu wenig Daten für ein sicheres Nein.

- **Klar schlecht:** Selbst mit viel Pech im Test liegt der wahre Vorteil unter 0,15 R je Trade. Nicht wieder testen.
- **Zu wenig Daten:** Der Test hatte unter etwa 620 Trades und konnte einen kleinen Vorteil nicht sicher erkennen. Das
  heißt nicht vielversprechend. Viele davon kaufen US-Aktienindizes in Jahren, in denen die Börse stieg. Neu geprüft wird
  nur auf neuen Kursen (vorwärts), nie noch einmal auf denselben.
- **Genug Daten, andere Hürde:** Der Test war groß genug, die Regel fiel an etwas anderem, etwa an 2026 oder am Zufall.

Gerechnet mit `suche/beweiskraft.py` (Funktion `marke`), grobe Umrechnung mit 1,5 R Streuung je Trade. Für Regeln mit sehr
vielen kleinen Gewinnen (Geduld-Familie) passt sie nicht gut. Einträge, die nur einen laufenden Bot verändern
(69), Tests in Prozent (15) und Einträge ohne beide Zahlen (246) bekommen keine Marke. Diese Datei baut
`strategie-katalog/marken_bauen.py` im Projektordner, nie von Hand ändern.

## Zu wenig Daten

| Eintrag | Trades | Gewinnfaktor |
|---|---|---|
| Bitcoin short nach einem Schocktag | 6 | 4,16 |
| Gold-Zonen nur bei Ruhe, 200-Tage-Linie und 4-Std.-Trend | 99 | 3,63 |
| Chancenfenster auf Coins durchgesiebt: nur wenn viele Coins mitziehen und die Bewegung zwei Tage alt ist | 166 | 2,92 |
| Gold im ruhigen Aufwärtstrend eine Woche kaufen | 48 | 2,17 |
| Trades der Bots nur in Richtung der ersten Stunde nach Fed, Inflation und Arbeitsmarkt | 218 | 2,00 |
| Coinbase-Aufschlag über 2,0 Streuungen kaufen | 93 | 1,96 |
| Binance wirft einen Coin raus oder gibt ihm ein Warnschild | 110 | 1,77 |
| Gold über dem Hoch der letzten 15 Tage kaufen, kurzer Stop | 128 | 1,73 |
| Gold-Zonen nur auf Märkten, die gerade gleichmäßig wachsen | 162 | 1,65 |
| Andere Ausstiege für US100-Rücksetzer, Nasdaq Noise Long und DAX-Scalper | 423 | 1,64 |
| Chancenfenster auf zehn Coins | 435 | 1,60 |
| Nach einer Zolldrohung von Trump kaufen | 35 | 1,58 |
| Geduld mit sinkendem Ziel | 463 | 1,53 |
| gold-cb Idee 81: weitere Bestätigungen zum 15-Minuten-Einstieg (Idee 18) | 62 | 1,52 |
| Gold nach einem plötzlichen Sprung mit der Bewegung gehen | 212 | 1,48 |
| Kupfer gegen seine letzten vier Wochen, nur wenn Gold still ist | 103 | 1,45 |
| Gold-Sprung mit sichtbarem Grund, mit der Bewegung gehen | 140 | 1,44 |
| Firma legt ihre Aktien zusammen | 16 | 1,44 |
| VIX-Sprung, zwei Tage halten | 124 | 1,42 |
| VIX-Sprung auf DAX, FTSE, Nikkei | 204 | 1,41 |
| Geduld praktisch ohne Stop | 337 | 1,40 |
| Krypto-Band 4 Stunden, mit dem Ausbruch | 156 | 1,40 |
| Zinssprung nur an Tagen ohne geplante große Zahl | 118 | 1,40 |
| VIX-Sprung ab 7,5 % | 190 | 1,36 |
| US-Indizes nach starken und schwachen Anleihe-Auktionen | 323 | 1,36 |
| Einem Gerichtsurteil fünf Tage folgen | 21 | 1,35 |
| Coin fällt nach einer neuen Aufnahme an einer großen Börse | 144 | 1,35 |
| Geduld mit Notstop | 419 | 1,34 |
| Dem Zwei-Stunden-Stoß bei Bitcoin und Ether 21 Stunden folgen | 570 | 1,34 |
| 4-Std.-Ausbruch auf Silber | 139 | 1,33 |
| VIX-Sprung mit Geduld-Ausstieg | 124 | 1,33 |
| Ruhiger Termin-Bot: Tag vor einem Börsenfeiertag und Tag vor dem EZB-Entscheid | 140 | 1,33 |
| Scalping-Runde 2: Tokio-Fix, Londoner Fix, Eröffnungskerze, letzte halbe Stunde, US-Zahlen | 143 | 1,33 |
| Gold weit weg vom 20-Tage-Schnitt, mit der Bewegung (Umkehr von weit-weg-zurück) | 90 | 1,32 |
| Gold-Ausbruch nach dreimal hoch und runter im Handelstag | 206 | 1,31 |
| 4-Std.-Ausbruch mit Ziel 1 R | 393 | 1,30 |
| Vorhersage-Modell mit mehr Merkmalen, strenger | 601 | 1,30 |
| Krypto gegen den US100 | 360 | 1,30 |
| Aussteigen nach gelernter Tabelle aus Stand, bestem Stand und Zeit | 87 | 1,30 |
| Einem Sprung der zweijährigen Zinsen in der Währung folgen | 188 | 1,30 |
| Dark-Pool-Käufe (DIX) | 133 | 1,29 |
| Coinbase-Aufschlag über 1,5 Streuungen kaufen | 217 | 1,28 |
| Gegen Zölle und Sanktionen vom Amt | 19 | 1,28 |
| Ausbruch aus einem Dreieck, Tag | 191 | 1,27 |
| Bruch des 20-Tage-Hochs nur in der Heimatzeit | 337 | 1,27 |
| Quartalszahlen bleiben zwei Wochen länger aus als im Vorjahr | 318 | 1,27 |
| Acht Chart-Muster mit berichtigten Wendepunkten | 195 | 1,26 |
| Schwung nach der Fed | 89 | 1,25 |
| Firma verkauft in den Kurssprung neue Aktien | 41 | 1,25 |
| 4-Std.-Ausbruch auf Krypto | 319 | 1,23 |
| Dreifacher Einsatz, wenn der Markt plötzlich aufwacht | 413 | 1,22 |
| Gold-Ausbruch aus der Spanne von 3 bis 6 Uhr Broker-Zeit | 554 | 1,21 |
| Zinssprung nur, wenn der Kurs schon mitging | 101 | 1,21 |
| Schwung nach der Fed, mit richtiger Uhr nachgerechnet | 105 | 1,20 |
| VIX-Sprung auf Yen-Paaren | 204 | 1,16 |
| Fed-Zyklus, Wochen 2, 4, 6 | 552 | 1,14 |
| Dienstag-Regel DAX, FTSE, Nikkei | 188 | 1,13 |
| Mittel aus vier Nachrichten-Verfahren | 168 | 1,12 |
| Umschichtung zum Monatsende | 274 | 1,11 |
| Aus dem S&P 500, 400 oder 600 geworfen, dann kaufen | 79 | 1,11 |
| Trend-Rücksetzer des US500-Bots auf Einzelaktien | 411 | 1,10 |
| Rechenmodell für die Gold-Richtung in der Nacht (21 bis 9 Uhr) | 500 | 1,08 |
| Bollinger Krypto mit einem Trade je Signal, auf Tageskerzen oder mit Ausstieg im Band | 50 | 1,08 |
| 4-Std.-Ausbruch nur auf Märkten, die gerade gleichmäßig wachsen | 91 | 1,08 |
| Nur sehr seltenen Schocks fünf Tage folgen | 72 | 1,05 |
| Zahlentage | 130 | 1,01 |
| Trump-Beitrag in Minuten handeln | 144 | 1,01 |
| Gold-Staffel andersherum mit neuem Stop oder nach Lage | 94 | 1,00 |
| Leerverkauf nur bei Betrugsvorwurf | 70 | 1,00 |
| Nachrichten-Ketten, erst Geschichte A, dann B | 160 | 1,00 |
| Der Index springt allein, Gold und Dollar nicht | 145 | 1,00 |
| Dienstag-Regel US-Indizes | 87 | 0,99 |
| Gold plötzlich gegen den Tagestrend, auf die Rückkehr in den Trend wetten | 133 | 0,99 |
| Die Börse im Schreck nach Krieg oder Zöllen kaufen | 47 | 0,98 |
| Supertrend des S&P 500, USD/JPY in Gegenrichtung | 67 | 0,97 |
| Die nächste Schlagzeile vorhersagen und danach handeln | 136 | 0,93 |
| Schlechte Nachrichten-Trades vorher weglassen (vier Regeln) | 130 | 0,93 |
| US100 Kanal, nur Käufe | 163 | 0,92 |
| Nach einem Verlust umdrehen, nur in den Trend | 155 | 0,91 |
| Krypto short nach eigenem Schocktag | 29 | 0,84 |
| Gegen eine übertriebene Bewegung nach einer Nachricht | 84 | 0,84 |
| Williams %R (Tag bis 16 Uhr New York) auf EUR/GBP | 60 | 0,83 |
| Nasdaq-Scalper nur in ruhigen Zeiten mit weitem Stop | 39 | 0,78 |
| Gold läuft ohne Dollar, Yen und Silber davon, dagegen wetten | 55 | 0,74 |
| Gegen den Schreck beim Ausfall eines Rohstoffs | 16 | 0,68 |
| Trump schreibt über Iran, mit Öl folgen | 23 | 0,68 |
| Dollar kaufen, wenn Aktien und Gold zugleich fallen | 9 | 0,65 |
| US-Zahl wird bis zum Abend umgedreht | 23 | 0,58 |
| Gold/Silber-Paar täglich (Verhältnis kehrt zum Schnitt zurück) | 18 | 0,53 |

## Genug Daten, andere Hürde

| Eintrag | Trades | Gewinnfaktor |
|---|---|---|
| Dreifacher Einsatz, wenn mehrere Strategien sich einig sind | 868 | 1,40 |
| Vorhersage-Modell mit lernender Markt-Auswahl | 924 | 1,33 |
| 4-Std.-Ausbruch Bitcoin, Ether mit vier Startzeiten | 1.262 | 1,29 |
| Geduld auf fünf Indizes | 997 | 1,28 |
| Trades schließen, die nach der halben Haltezeit nie im Plus waren | 3.588 | 1,27 |
| Große Box (Test) | 945 | 1,25 |
| Beim Rückfall auf +5, +10 oder +15 € nach den letzten 30 Kerzen entscheiden | 5.947 | 1,24 |
| Dreifacher Einsatz am Tag, nachdem der VIX um 5 % gefallen ist | 947 | 1,23 |
| Gold-Hand-Bot, nur ausgewählte 5-Minuten-Einstiege | 1.674 | 1,22 |
| VIX-Sprung, 3 Stufen, Ziel 0,2 ATR | 833 | 1,18 |
| Ausbruch aus der Spanne von 2 bis 6 Uhr Broker-Zeit | 955 | 1,17 |

## Klar schlecht

| Eintrag | Trades | Gewinnfaktor |
|---|---|---|
| Alle 15 Minuten den Markt prüfen und früher aussteigen | 5.947 | 1,21 |
| Erste Kerze und EMA 12 (TikTok) | 2.807 | 1,18 |
| Zwei-Stunden-Stoß bei Bitcoin und Ether, nur in Richtung des 20-Tage-Trends | 1.741 | 1,18 |
| Sprung-Leser mit 23 Merkmalen | 2.468 | 1,16 |
| Dreifacher Einsatz bei drei von fünf guten Zeichen | 782 | 1,11 |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei mit vier Startzeiten | 1.589 | 1,08 |
| Gewinne in Stufen sichern, 5, 10 und 15 € | 5.947 | 1,08 |
| Bollinger + RSI Krypto umgedreht, Stop 1,5 ATR, Ziel 2 R | 1.150 | 1,07 |
| Sechs Umbauten des Gold-Short-Bots | 492 | 1,07 |
| Vorhersage-Modell, Bollinger-Band, Ziel 0,5 ATR | 1.805 | 1,06 |
| Vorhersage-Modell, 3 Stufen, Ziel 0,5 ATR | 2.438 | 1,05 |
| Gemeinsamer Fehlausbruch verwandter Märkte | 705 | 1,05 |
| Gute Zahlen und der Kurs fällt, und umgekehrt | 732 | 1,04 |
| Chancenfenster, nur wenn die Zeitungen gerade viel über Politik oder Krieg schreiben | 325 | 1,02 |
| ICT Silver Bullet | 1.298 | 1,01 |
| Vorhersage-Modell, Bollinger-Band, Ziel 0,2 ATR | 2.659 | 1,01 |
| Geduld, eine Kerze später | 464 | 1,00 |
| Oft getestete Marken brechen | 743 | 0,99 |
| Kauf-Order am Rand der ersten Kerze nach Börsenöffnung | 2.355 | 0,99 |
| Groß-Box nur auf Märkten, die gerade gleichmäßig wachsen | 1.252 | 0,99 |
| Turnaround Tuesday beide Seiten, Ziel 0,5 ATR | 247 | 0,98 |
| Geduld, zwei Kerzen später | 428 | 0,98 |
| Vorhersage-Modell, 3 Stufen, Ziel 0,2 ATR | 3.462 | 0,98 |
| Dreifacher Einsatz, wenn man früh dabei ist und der Stop eng ist | 311 | 0,98 |
| NR7-Ausbruch | 1.018 | 0,97 |
| Montagsbereich mit Stufen-Stop 1 R | 286 | 0,97 |
| Mehrere Zeitebenen umgedreht (Stop und Ziel getauscht) | 2.784 | 0,97 |
| Am Tag nach einem ungewöhnlich großen Tag mitgehen | 1.036 | 0,97 |
| Silver Bullet ohne Ziel bis 16 Uhr New York | 1.298 | 0,96 |
| KI liest Charts mit bloßem Auge, jede Antwort | 577 | 0,96 |
| Lernende Punkte auf Einstiege an alten Hochs | 1.254 | 0,96 |
| Spiegel: Tagestrend, 3 Stufen, Stop 0,2 ATR, Ziel am alten Stop | 6.209 | 0,95 |
| Gold-Hand-Bot mit Einstiegen auf 5 Minuten | 3.115 | 0,95 |
| Jede Woche eine neue Strategie aus einem Baukasten | 4.165 | 0,95 |
| Turnaround Tuesday mit Stufen-Stop 0,5 ATR | 188 | 0,94 |
| Zins-Schwung USD/JPY | 246 | 0,94 |
| Hebel-Fonds, letzte halbe Stunde | 278 | 0,94 |
| Bündel aus allem, was im Rückblick ab 1,15 lag | 2.285 | 0,94 |
| Kirons Pine A und B auf 21 Märkten | 2.390 | 0,94 |
| Nach einem Verlust umdrehen, wenn eine gelernte Schätzung ja sagt | 372 | 0,94 |
| Bollinger + RSI Krypto umgedreht (gespiegelt) | 1.667 | 0,93 |
| Ausbruch über das Hoch oder Tief der Vorwoche | 295 | 0,93 |
| Bild-Modell, die 100 ähnlichsten alten Charts | 2.390 | 0,92 |
| Landkarte der Lagen, das beste von 54 Fächern | 934 | 0,92 |
| Währung in ihren Heimatstunden verkaufen, danach kaufen | 2.929 | 0,92 |
| Supertrend 4 Std. | 379 | 0,91 |
| Spiegel: ohne Vorhersage, 3 Stufen, Stop 0,2 ATR, Ziel am alten Stop | 7.009 | 0,91 |
| Ausbruch aus einem Dreieck, 4 Std. | 1.202 | 0,91 |
| Mehrere Zeitebenen, Ausbruch über das alte Hoch | 1.245 | 0,91 |
| Rechenmodell für die Gold-Richtung am Tag (9 bis 21 Uhr) | 439 | 0,91 |
| Aktie springt stark mit Meldung, mitgehen | 566 | 0,91 |
| Ausbruch bei Aktien, wenn der Yen mitmacht | 369 | 0,91 |
| 4-Std.-Ausbruch auf US-Indizes | 332 | 0,90 |
| Montagsbereich mit Ziel 1 R | 286 | 0,90 |
| KI liest Charts mit bloßem Auge, echt und gespiegelt einig | 485 | 0,90 |
| Nach einer Stunde im Minus umdrehen | 2.091 | 0,89 |
| Doppeltop und Doppelboden, 4 Std. | 1.307 | 0,88 |
| Kopf-Schulter und umgekehrte Kopf-Schulter, 4 Std. | 224 | 0,88 |
| Mehrere Zeitebenen mit früherem Gewinnziel | 2.884 | 0,88 |
| Tracker, früher raus wenn der Trade schon weiter oben war | 3.072 | 0,88 |
| Den schwächeren Index kaufen und den stärkeren verkaufen | 449 | 0,88 |
| Ausbruch aus einer ruhigen Zone mit Platz | 734 | 0,87 |
| Coin steigt an einem Tag um mindestens 30 %, dagegen wetten | 481 | 0,87 |
| Bollinger-Band mit RSI | 4.085 | 0,86 |
| Bollinger + RSI umgedreht (gespiegelt) | 4.001 | 0,86 |
| Spiegel: ohne Vorhersage, Bollinger, Stop 0,2 ATR, Ziel am alten Stop | 5.329 | 0,86 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, Stunde, raus nach 3 Kerzen | 16.286 | 0,86 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, 4 Std., raus nach 3 Kerzen | 4.477 | 0,86 |
| Bild-Modell, kleines neuronales Netz (nach Jiang, Kelly und Xiu 2023) | 2.325 | 0,86 |
| Mehrere Zeitebenen, Kauf in der Mitte der Spanne | 637 | 0,86 |
| Chancenfenster: Ausbruch nach einem Ruck, nur solange die Bewegung jung ist | 853 | 0,86 |
| Einer auffälligen 5-Minuten-Kerze ohne Termin folgen (Spur von Insidern) | 220 | 0,86 |
| Tagestrend, 3 Stufen, Ziel 0,2 ATR | 5.996 | 0,85 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, 4 Std., raus nach 2 Kerzen | 4.576 | 0,85 |
| Gold-Staffel andersherum | 147 | 0,85 |
| Verfalls-Abrechnung in Tokio und Frankfurt | 136 | 0,84 |
| Spiegel: Vorhersage-Modell, 3 Stufen, Stop 0,5 ATR, Ziel am alten Stop | 2.492 | 0,84 |
| Spiegel: Vorhersage-Modell, Bollinger, Stop 0,5 ATR, Ziel am alten Stop | 1.817 | 0,84 |
| Spiegel: Vorhersage-Modell, 3 Stufen, Stop 0,2 ATR, Ziel am alten Stop | 3.575 | 0,84 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, Stunde, raus nach 3 Kerzen nur mit dem Tagestrend | 7.600 | 0,84 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, 4 Std., raus nach 3 Kerzen nur mit dem Tagestrend | 2.068 | 0,84 |
| Mehrere Zeitebenen, Rücklauf an das gebrochene Hoch | 566 | 0,84 |
| Mehrere Zeitebenen, Fehlausbruch unter das alte Tief | 343 | 0,84 |
| Vormittag sagt Nachmittag in Tokio | 461 | 0,83 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, 4 Std., raus nach 2 Kerzen nur mit dem Tagestrend | 2.083 | 0,83 |
| Einem früheren Fondsmanager folgen, dessen Tagesberichte öffentlich sind (Vorzeichen seiner Prognose) | 169 | 0,83 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, Stunde, raus nach 2 Kerzen | 16.815 | 0,82 |
| Am letzten Swing-Tief kaufen, am letzten Swing-Hoch verkaufen, Stunde, raus nach 2 Kerzen nur mit dem Tagestrend | 7.707 | 0,82 |
| Bild-Modell, gewichtete Bildpunkte | 2.185 | 0,82 |
| Tage mit ähnlicher Nachrichtenlage | 160 | 0,82 |
| Spiegel: Vorhersage-Modell, Bollinger, Stop 0,2 ATR, Ziel am alten Stop | 2.741 | 0,81 |
| Alle Signale umdrehen und nach 1 oder 4 Stunden raus | 4.474 | 0,81 |
| Währungen mit steigender gegen solche mit fallender Inflation | 102 | 0,80 |
| 4-Std.-Ausbruch auf Devisen | 955 | 0,79 |
| Hammer, Sternschnuppe und Engulfing an alter Marke, Tag | 447 | 0,79 |
| Gold oben in seiner Monatsspanne verkaufen, unten kaufen | 269 | 0,78 |
| CME-Lücke bei Bitcoin | 160 | 0,77 |
| Angst-Aufschlag: nur den VIX-CFD nach der Terminkurve handeln | 101 | 0,77 |
| Runde Marken bei Devisen | 182 | 0,76 |
| Hammer, Sternschnuppe und Engulfing an alter Marke, 4 Std. | 2.772 | 0,76 |
| KI liest Charts mit bloßem Auge, nur sichere Antworten | 254 | 0,76 |
| Verfallstag-Morgen in New York | 134 | 0,75 |
| Nach einem Bericht von Leerverkäufern leerverkaufen | 158 | 0,75 |
| Aktie springt stark ohne Meldung, dagegen wetten | 207 | 0,75 |
| Fahne nach steilem Mast, 4 Std. | 162 | 0,74 |
| Gold oben in seiner Drei-Monats-Spanne verkaufen, unten kaufen | 282 | 0,73 |
| Tokio-Eröffnung nach einem US-Schreck | 115 | 0,72 |
| Firma meldet, ihre interne Kontrolle sei nicht wirksam | 94 | 0,72 |
| Schub auf mehreren Börsen am selben Tag | 406 | 0,71 |
| Doppeltop und Doppelboden, Tag | 206 | 0,70 |
| Bollinger Krypto andersherum | 1.155 | 0,70 |
| Einem Sprung mit klarer Nachricht folgen | 107 | 0,70 |
| Gold nach mehrmals hoch und runter, oben Short und unten Long | 911 | 0,70 |
| Bollinger-Band mit RSI auf Krypto | 1.727 | 0,69 |
| Montagsbereich bei Krypto | 286 | 0,69 |
| Gold-Sprung ohne sichtbaren Grund, auf die Umkehr wetten | 102 | 0,69 |
| Bitcoin nach dem Fonds-Fenster | 199 | 0,68 |
| Gold weit weg vom 20-Tage-Schnitt, auf die Rückkehr wetten | 89 | 0,68 |
| Finanzierungssatz als Gegenzeichen | 619 | 0,67 |
| V1 mit wachsendem Einsatz andersherum | 1.017 | 0,67 |
| Spiegel: VIX-Sprung, 3 Stufen, Stop 0,2 ATR, Ziel am alten Stop | 860 | 0,66 |
| Chancenfenster durchgesiebt: nicht hinterherlaufen und nur, wenn sich mehrere Märkte bewegen | 250 | 0,66 |
| Falle am Halbjahres-Hoch bei Währungen | 200 | 0,65 |
| Realzins und Gold | 184 | 0,64 |
| Jeder großen Nachricht zwei Tage folgen | 336 | 0,62 |
| Nachricht folgen, wenn der Kurs schon mitgeht | 238 | 0,62 |
| CME-Lücke mit halber Lücke als Ziel | 160 | 0,61 |
| Gold plötzlich tief kaufen, plötzlich hoch verkaufen | 210 | 0,59 |
| Jede Schlagzeile mit jeder verbunden | 115 | 0,59 |
| Vorhersage-Modell Devisen | 1.158 | 0,57 |
| Schwung nach US-Zahlen, mit richtiger Uhr nachgerechnet | 585 | 0,57 |
| Gold-Zonen (B_alle) auf GBP/JPY | 218 | 0,56 |
| Trump nennt eine Firma | 52 | 0,54 |
| Großen Nachrichten nur auf kleinen, exotischen Märkten folgen | 207 | 0,50 |
| Gegen einen Sprung, zu dem es keine Nachricht gibt | 44 | 0,48 |
| Angst-Aufschlag: VIX nach der Terminkurve handeln, mit Gegengewicht im US500 | 101 | 0,44 |
| Großen Trump-Beiträgen folgen | 201 | 0,43 |
| Länderfonds nach den eigenen Nachrichten | 65 | 0,43 |
| Gold/Silber-Paar alle 4 Stunden | 45 | 0,42 |
| Turtle Soup umgedreht (gespiegelt) | 12.445 | 0,19 |
| Nach einem Handelsabkommen verkaufen (oder kaufen) | 24 | 0,05 |
