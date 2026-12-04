# Kombinierer, Stand 2026-12-04

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +202 € nach 140 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 60 davon genommen und −7 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 48 Trades und +102 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 140 von 140 | – | +202 € | −302 € | +101 € (10,1 %) | 3.519 € |
| Regeln eines echten Kontos | 60 von 140 | schon genug offen 3, Markt schon belegt 74, Tagesstopp 3 | −7 € | −131 € | −3 € (−0,3 %) | 2.549 € |
| weitere Kontoregeln (nur Vergleich) | 83 von 140 | Markt schon belegt 50, Tagesstopp 7 | −22 € | −142 € | −11 € (−1,1 %) | 3.262 € |
| Kontoregeln mit Margin-Ampel 30 % | 48 von 140 | Markt schon belegt 76, zu wenig Margin frei 14, Tagesstopp 2 | +102 € | −70 € | +51 € (5,1 %) | 260 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 49 von 140 | Markt schon belegt 76, zu wenig Margin frei 13, Tagesstopp 2 | +105 € | −70 € | +53 € (5,3 %) | 306 € |

Bei 2 von 140 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Regeln eines echten Kontos | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |
| mit Margin-Ampel 50 % (nur Vergleich) | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 28 Trades und 9 Tagen bei −164 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −270 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 28 | – | 2 | −164 € | 836 € | −270 € | 740 € | 0,54 | 9 von 61 | sammelt |

Stand des Urteils. 28 von 100 Trades, 9 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 14 | +82 € | 8,2 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −230 €. Verkäufe brachten −85 € aus 19 Trades, Käufe −79 € aus 9 Trades. Gold-Bot C/B brachte −93 € aus 2 Trades. Pine-K5 brachte −71 € aus 26 Trades.

