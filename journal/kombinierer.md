# Kombinierer, Stand 2026-12-22

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +293 € nach 233 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 81 davon genommen und +73 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 71 Trades und +40 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 233 von 233 | – | +293 € | −344 € | +147 € (14,7 %) | – |
| Regeln eines echten Kontos | 81 von 233 | schon genug offen 36, Markt schon belegt 114, Tagesstopp 2 | +73 € | −87 € | +36 € (3,6 %) | – |
| weitere Kontoregeln (nur Vergleich) | 107 von 233 | Gesamtbremse 41, Markt schon belegt 75, Tagesstopp 10 | −152 € | −226 € | −76 € (−7,6 %) | – |
| Kontoregeln mit Margin-Ampel 30 % | 71 von 233 | schon genug offen 21, Markt schon belegt 119, zu wenig Margin frei 17, Margin unbekannt 1, Tagesstopp 4 | +40 € | −149 € | +20 € (2,0 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 73 von 233 | schon genug offen 21, Markt schon belegt 119, zu wenig Margin frei 15, Margin unbekannt 1, Tagesstopp 4 | +46 € | −146 € | +23 € (2,3 %) | 479 € |

Bei 5 von 233 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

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

Das Gold-Duo mit doppeltem Einsatz steht nach 34 Trades und 27 Tagen bei −187 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 34 | Bremse 49 | 0 | −187 € | 813 € | −344 € | 740 € | 0,65 | 27 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 20 | +59 € | 5,9 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −396 €. Verkäufe brachten −221 € aus 23 Trades, Käufe +33 € aus 11 Trades. Gold-Bot C/B brachte +19 € aus 4 Trades. Pine-K5 brachte −207 € aus 30 Trades.

