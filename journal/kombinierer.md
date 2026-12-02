# Kombinierer, Stand 2026-12-02

Alle Demo-Bots zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +161 € nach 123 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 53 davon genommen und −43 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 44 Trades und +58 € gewesen.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Nur Demokonten, nur Auskunft, kein Bot liest diese Datei.

## Gruppe aller Bots (wie im Demo-Vergleich)

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 123 von 123 | – | +161 € | −302 € | +81 € (8,1 %) | 3.519 € |
| Regeln eines echten Kontos | 53 von 123 | schon genug offen 3, Markt schon belegt 64, Tagesstopp 3 | −43 € | −120 € | −22 € (−2,2 %) | 1.868 € |
| weitere Kontoregeln (nur Vergleich) | 74 von 123 | Markt schon belegt 42, Tagesstopp 7 | −48 € | −121 € | −24 € (−2,4 %) | 3.262 € |
| Kontoregeln mit Margin-Ampel 30 % | 44 von 123 | Markt schon belegt 66, zu wenig Margin frei 11, Tagesstopp 2 | +58 € | −70 € | +29 € (2,9 %) | 287 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 45 von 123 | Markt schon belegt 66, zu wenig Margin frei 10, Tagesstopp 2 | +61 € | −70 € | +30 € (3,0 %) | 306 € |

Bei 1 von 123 Trades fehlt der Stop-Abstand im Journal, ihre Margin ist der Median desselben Bots oder Marktes.

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 10 von 10 | – | −102 € | −102 € | −51 € (−5,1 %) | 2.466 € |
| Regeln eines echten Kontos | 10 von 10 | – | −102 € | −102 € | −51 € (−5,1 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 10 von 10 | – | −102 € | −102 € | −51 € (−5,1 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 0 von 10 | zu wenig Margin frei 10 | 0 € | 0 € | 0 € (0,0 %) | – |
| mit Margin-Ampel 50 % (nur Vergleich) | 0 von 10 | zu wenig Margin frei 10 | 0 € | 0 € | 0 € (0,0 %) | – |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 19 Trades und 7 Tagen bei −182 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −270 €, das Urteil heißt sammelt.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 19 | – | 0 | −182 € | 818 € | −270 € | 740 € | 0,41 | 7 von 61 | sammelt |

Stand des Urteils. 19 von 100 Trades, 7 von 61 Tagen.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 5 | +64 € | 6,4 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −246 €. Verkäufe brachten −74 € aus 13 Trades, Käufe −108 € aus 6 Trades. Gold-Bot C/B brachte −93 € aus 2 Trades. Pine-K5 brachte −89 € aus 17 Trades.

