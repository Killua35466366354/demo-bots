# Kombinierer, Stand 2026-12-30

Die Demo-Bots der Gruppe zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +325 € nach 269 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 97 davon genommen und +17 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 87 Trades und +76 € gewesen. Nicht dabei ist pine-tp3, weil dort die Verluste zu groß waren. Zählt man auch diese Trades mit, sind es ohne Grenzen +179 € nach 318 Trades und mit den Regeln eines echten Kontos −81 €.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Seit dem 22.12.2026 zählt dafür der erste Stop eines Trades, nicht der nachgezogene (suche/VORAB_kombinierer_margin_stop.yaml). Nur Demokonten, nur Auskunft, kein Bot liest diese Datei. Es zählen nur geschlossene Trades mit Stop. Schließt ein Trade, der noch offen ist, kann sich nachträglich ändern, welche anderen das Konto genommen hätte.

## Gruppe aller Bots (wie im Demo-Vergleich), ohne pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 269 von 269 | – | +325 € | −347 € | +162 € (16,2 %) | 3.039 € |
| Regeln eines echten Kontos | 97 von 269 | schon genug offen 55, Markt schon belegt 115, Tagesstopp 2 | +17 € | −93 € | +8 € (0,8 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 105 von 269 | Gesamtbremse 79, Markt schon belegt 75, Tagesstopp 10 | −150 € | −214 € | −75 € (−7,5 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 87 von 269 | schon genug offen 52, Markt schon belegt 113, zu wenig Margin frei 15, Tagesstopp 2 | +76 € | −93 € | +38 € (3,8 %) | 307 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 90 von 269 | schon genug offen 52, Markt schon belegt 117, zu wenig Margin frei 8, Tagesstopp 2 | +88 € | −93 € | +44 € (4,4 %) | 415 € |

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 15 von 15 | – | −113 € | −113 € | −57 € (−5,7 %) | 2.466 € |
| Regeln eines echten Kontos | 15 von 15 | – | −113 € | −113 € | −57 € (−5,7 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 15 von 15 | – | −113 € | −113 € | −57 € (−5,7 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 4 von 15 | zu wenig Margin frei 11 | −1 € | −5 € | −1 € (−0,1 %) | 14 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 4 von 15 | zu wenig Margin frei 11 | −1 € | −5 € | −1 € (−0,1 %) | 14 € |

## Zum Vergleich die Gruppe mit pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 318 von 318 | – | +179 € | −347 € | +89 € (8,9 %) | 3.243 € |
| Regeln eines echten Kontos | 100 von 318 | schon genug offen 60, Markt schon belegt 150, Tagesstopp 8 | −81 € | −142 € | −40 € (−4,0 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 93 von 318 | Gesamtbremse 117, Markt schon belegt 91, Tagesstopp 17 | −202 € | −210 € | −101 € (−10,1 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 90 von 318 | schon genug offen 55, Markt schon belegt 155, zu wenig Margin frei 13, Tagesstopp 5 | −19 € | −101 € | −9 € (−0,9 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 93 von 318 | schon genug offen 55, Markt schon belegt 157, zu wenig Margin frei 8, Tagesstopp 5 | −10 € | −112 € | −5 € (−0,5 %) | 415 € |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 34 Trades und 35 Tagen bei −187 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 34 | Bremse 63 | 0 | −187 € | 813 € | −344 € | 740 € | 0,65 | 35 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 20 | +59 € | 5,9 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −396 €. Verkäufe brachten −221 € aus 23 Trades, Käufe +33 € aus 11 Trades. Gold-Bot C/B brachte +19 € aus 4 Trades. Pine-K5 brachte −207 € aus 30 Trades.

