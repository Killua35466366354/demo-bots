# Kombinierer, Stand 2026-12-03

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +182 € nach 129 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 58 davon genommen und −13 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 47 Trades und +97 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 129 von 129 | – | +182 € | −302 € | +91 € (9,1 %) | 3.519 € |
| Regeln eines echten Kontos | 58 von 129 | schon genug offen 3, Markt schon belegt 65, Tagesstopp 3 | −13 € | −131 € | −6 € (−0,6 %) | 2.549 € |
| weitere Kontoregeln (nur Vergleich) | 80 von 129 | Markt schon belegt 42, Tagesstopp 7 | −27 € | −142 € | −13 € (−1,4 %) | 3.262 € |
| Kontoregeln mit Margin-Ampel 30 % | 47 von 129 | Markt schon belegt 67, zu wenig Margin frei 13, Tagesstopp 2 | +97 € | −70 € | +49 € (4,9 %) | 260 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 48 von 129 | Markt schon belegt 67, zu wenig Margin frei 12, Tagesstopp 2 | +101 € | −70 € | +50 € (5,0 %) | 306 € |

Bei 1 von 129 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Regeln eines echten Kontos | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |
| mit Margin-Ampel 50 % (nur Vergleich) | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 21 Trades und 8 Tagen bei −166 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −270 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 21 | – | 2 | −166 € | 834 € | −270 € | 740 € | 0,46 | 8 von 61 | sammelt |

Stand des Urteils. 21 von 100 Trades, 8 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 7 | +80 € | 8,0 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −233 €. Verkäufe brachten −58 € aus 15 Trades, Käufe −108 € aus 6 Trades. Gold-Bot C/B brachte −93 € aus 2 Trades. Pine-K5 brachte −73 € aus 19 Trades.

