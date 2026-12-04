# Kombinierer, Stand 2026-12-04

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +89 € nach 149 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 59 davon genommen und +67 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 50 Trades und +32 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 149 von 149 | – | +89 € | −344 € | +44 € (4,4 %) | – |
| Regeln eines echten Kontos | 59 von 149 | schon genug offen 31, Markt schon belegt 57, Tagesstopp 2 | +67 € | −87 € | +33 € (3,3 %) | – |
| weitere Kontoregeln (nur Vergleich) | 88 von 149 | Markt schon belegt 53, Tagesstopp 8 | −93 € | −188 € | −47 € (−4,7 %) | – |
| Kontoregeln mit Margin-Ampel 30 % | 50 von 149 | schon genug offen 18, Markt schon belegt 66, zu wenig Margin frei 12, Margin unbekannt 1, Tagesstopp 2 | +32 € | −96 € | +16 € (1,6 %) | 283 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 51 von 149 | schon genug offen 18, Markt schon belegt 66, zu wenig Margin frei 11, Margin unbekannt 1, Tagesstopp 2 | +35 € | −96 € | +17 € (1,8 %) | 306 € |

Bei 5 von 149 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 13 von 13 | – | −108 € | −112 € | −54 € (−5,4 %) | – |
| Regeln eines echten Kontos | 13 von 13 | – | −108 € | −112 € | −54 € (−5,4 %) | – |
| weitere Kontoregeln (nur Vergleich) | 13 von 13 | – | −108 € | −112 € | −54 € (−5,4 %) | – |
| Kontoregeln mit Margin-Ampel 30 % | 1 von 13 | zu wenig Margin frei 11, Margin unbekannt 1 | +2 € | 0 € | +2 € (0,2 %) | 50 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 1 von 13 | zu wenig Margin frei 11, Margin unbekannt 1 | +2 € | 0 € | +2 € (0,2 %) | 50 € |

Bei 2 von 13 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 32 Trades und 9 Tagen bei −323 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −323 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 32 | – | 2 | −323 € | 677 € | −323 € | 740 € | 0,37 | 9 von 61 | sammelt |

Stand des Urteils. 32 von 100 Trades, 9 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 18 | −77 € | −7,7 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −388 €. Verkäufe brachten −200 € aus 22 Trades, Käufe −123 € aus 10 Trades. Gold-Bot C/B brachte −137 € aus 3 Trades. Pine-K5 brachte −186 € aus 29 Trades.

