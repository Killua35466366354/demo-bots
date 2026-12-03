# Kombinierer, Stand 2026-12-03

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +153 € nach 130 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 59 davon genommen und −42 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 48 Trades und +68 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 130 von 130 | – | +153 € | −302 € | +76 € (7,6 %) | 3.519 € |
| Regeln eines echten Kontos | 59 von 130 | schon genug offen 3, Markt schon belegt 65, Tagesstopp 3 | −42 € | −131 € | −21 € (−2,1 %) | 2.549 € |
| weitere Kontoregeln (nur Vergleich) | 81 von 130 | Markt schon belegt 42, Tagesstopp 7 | −56 € | −142 € | −28 € (−2,8 %) | 3.262 € |
| Kontoregeln mit Margin-Ampel 30 % | 48 von 130 | Markt schon belegt 67, zu wenig Margin frei 13, Tagesstopp 2 | +68 € | −70 € | +34 € (3,4 %) | 260 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 49 von 130 | Markt schon belegt 67, zu wenig Margin frei 12, Tagesstopp 2 | +71 € | −70 € | +36 € (3,6 %) | 306 € |

Bei 1 von 130 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Regeln eines echten Kontos | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 11 von 11 | – | −112 € | −112 € | −56 € (−5,6 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |
| mit Margin-Ampel 50 % (nur Vergleich) | 0 von 11 | zu wenig Margin frei 11 | 0 € | 0 € | 0 € (0,0 %) | – |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 22 Trades und 8 Tagen bei −195 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −270 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 22 | – | 2 | −195 € | 805 € | −270 € | 740 € | 0,42 | 8 von 61 | sammelt |

Stand des Urteils. 22 von 100 Trades, 8 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 8 | +51 € | 5,1 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −260 €. Verkäufe brachten −86 € aus 16 Trades, Käufe −108 € aus 6 Trades. Gold-Bot C/B brachte −93 € aus 2 Trades. Pine-K5 brachte −102 € aus 20 Trades.

