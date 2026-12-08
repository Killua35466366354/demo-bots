# Kombinierer, Stand 2026-12-08

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +140 € nach 167 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 62 davon genommen und +70 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 52 Trades und +15 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 167 von 167 | – | +140 € | −344 € | +70 € (7,0 %) | – |
| Regeln eines echten Kontos | 62 von 167 | schon genug offen 35, Markt schon belegt 68, Tagesstopp 2 | +70 € | −87 € | +35 € (3,5 %) | – |
| weitere Kontoregeln (nur Vergleich) | 94 von 167 | Markt schon belegt 63, Tagesstopp 10 | −106 € | −179 € | −53 € (−5,3 %) | – |
| Kontoregeln mit Margin-Ampel 30 % | 52 von 167 | schon genug offen 20, Markt schon belegt 75, zu wenig Margin frei 15, Margin unbekannt 1, Tagesstopp 4 | +15 € | −110 € | +7 € (0,7 %) | 283 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 54 von 167 | schon genug offen 20, Markt schon belegt 75, zu wenig Margin frei 13, Margin unbekannt 1, Tagesstopp 4 | +20 € | −110 € | +10 € (1,0 %) | 479 € |

Bei 5 von 167 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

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

Das Gold-Duo mit doppeltem Einsatz steht nach 33 Trades und 13 Tagen bei −344 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 33 | Bremse 13 | 1 | −344 € | 656 € | −344 € | 740 € | 0,36 | 13 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 19 | −98 € | −9,8 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −409 €. Verkäufe brachten −221 € aus 23 Trades, Käufe −123 € aus 10 Trades. Gold-Bot C/B brachte −137 € aus 3 Trades. Pine-K5 brachte −207 € aus 30 Trades.

