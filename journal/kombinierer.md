# Kombinierer, Stand 2026-11-30

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +178 € nach 109 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 47 davon genommen und +8 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 39 Trades und +76 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 109 von 109 | – | +178 € | −256 € | +178 € (17,8 %) | 3.519 € |
| Regeln eines echten Kontos | 47 von 109 | schon genug offen 3, Markt schon belegt 57, Tagesstopp 2 | +8 € | −87 € | +8 € (0,8 %) | 1.868 € |
| weitere Kontoregeln (nur Vergleich) | 67 von 109 | Markt schon belegt 36, Tagesstopp 6 | +13 € | −105 € | +13 € (1,3 %) | 3.262 € |
| Kontoregeln mit Margin-Ampel 30 % | 39 von 109 | Markt schon belegt 59, zu wenig Margin frei 9, Tagesstopp 2 | +76 € | −57 € | +76 € (7,6 %) | 260 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 40 von 109 | Markt schon belegt 59, zu wenig Margin frei 8, Tagesstopp 2 | +79 € | −57 € | +79 € (7,9 %) | 306 € |

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 8 von 8 | – | −81 € | −81 € | −81 € (−8,1 %) | 2.466 € |
| Regeln eines echten Kontos | 8 von 8 | – | −81 € | −81 € | −81 € (−8,1 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 8 von 8 | – | −81 € | −81 € | −81 € (−8,1 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 0 von 8 | zu wenig Margin frei 8 | 0 € | 0 € | 0 € (0,0 %) | – |
| mit Margin-Ampel 50 % (nur Vergleich) | 0 von 8 | zu wenig Margin frei 8 | 0 € | 0 € | 0 € (0,0 %) | – |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 14 Trades und 5 Tagen bei −246 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −270 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 14 | – | 0 | −246 € | 754 € | −270 € | 740 € | 0,09 | 5 von 61 | sammelt |

Stand des Urteils. 14 von 100 Trades, 5 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −141 €. Verkäufe brachten −175 € aus 10 Trades, Käufe −71 € aus 4 Trades. Gold-Bot C/B brachte −93 € aus 2 Trades. Pine-K5 brachte −153 € aus 12 Trades.

