# Kombinierer, Stand 2026-12-04

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +182 € nach 142 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 61 davon genommen und −17 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 49 Trades und +92 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 142 von 142 | – | +182 € | −302 € | +91 € (9,1 %) | 3.519 € |
| Regeln eines echten Kontos | 61 von 142 | schon genug offen 3, Markt schon belegt 75, Tagesstopp 3 | −17 € | −131 € | −8 € (−0,8 %) | 2.549 € |
| weitere Kontoregeln (nur Vergleich) | 85 von 142 | Markt schon belegt 50, Tagesstopp 7 | −42 € | −142 € | −21 € (−2,1 %) | 3.262 € |
| Kontoregeln mit Margin-Ampel 30 % | 49 von 142 | Markt schon belegt 77, zu wenig Margin frei 14, Tagesstopp 2 | +92 € | −70 € | +46 € (4,6 %) | 260 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 50 von 142 | Markt schon belegt 77, zu wenig Margin frei 13, Tagesstopp 2 | +95 € | −70 € | +48 € (4,8 %) | 306 € |

Bei 2 von 142 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Regeln eines echten Kontos | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |
| mit Margin-Ampel 50 % (nur Vergleich) | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 29 Trades und 9 Tagen bei −208 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −270 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 29 | – | 5 | −208 € | 792 € | −270 € | 740 € | 0,48 | 9 von 61 | sammelt |

Stand des Urteils. 29 von 100 Trades, 9 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 15 | +38 € | 3,8 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −273 €. Verkäufe brachten −85 € aus 19 Trades, Käufe −123 € aus 10 Trades. Gold-Bot C/B brachte −137 € aus 3 Trades. Pine-K5 brachte −71 € aus 26 Trades.

