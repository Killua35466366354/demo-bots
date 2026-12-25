# Kombinierer, Stand 2026-12-25

Die Demo-Bots der Gruppe zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +239 € nach 246 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 85 davon genommen und +8 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 77 Trades und +76 € gewesen. Nicht dabei ist pine-tp3, weil dort die Verluste zu groß waren. Zählt man auch diese Trades mit, sind es ohne Grenzen +92 € nach 295 Trades und mit den Regeln eines echten Kontos −90 €.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Seit dem 22.12.2026 zählt dafür der erste Stop eines Trades, nicht der nachgezogene (suche/VORAB_kombinierer_margin_stop.yaml). Nur Demokonten, nur Auskunft, kein Bot liest diese Datei. Es zählen nur geschlossene Trades mit Stop. Schließt ein Trade, der noch offen ist, kann sich nachträglich ändern, welche anderen das Konto genommen hätte.

## Gruppe aller Bots (wie im Demo-Vergleich), ohne pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 246 von 246 | – | +239 € | −347 € | +119 € (11,9 %) | 3.039 € |
| Regeln eines echten Kontos | 85 von 246 | schon genug offen 36, Markt schon belegt 123, Tagesstopp 2 | +8 € | −89 € | +4 € (0,4 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 105 von 246 | Gesamtbremse 56, Markt schon belegt 75, Tagesstopp 10 | −150 € | −214 € | −75 € (−7,5 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 77 von 246 | schon genug offen 33, Markt schon belegt 124, zu wenig Margin frei 10, Tagesstopp 2 | +76 € | −69 € | +38 € (3,8 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 78 von 246 | schon genug offen 33, Markt schon belegt 125, zu wenig Margin frei 8, Tagesstopp 2 | +79 € | −69 € | +39 € (3,9 %) | 372 € |

## Kern-Kombi

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 13 von 13 | – | −108 € | −112 € | −54 € (−5,4 %) | 2.466 € |
| Regeln eines echten Kontos | 13 von 13 | – | −108 € | −112 € | −54 € (−5,4 %) | 2.466 € |
| weitere Kontoregeln (nur Vergleich) | 13 von 13 | – | −108 € | −112 € | −54 € (−5,4 %) | 2.466 € |
| Kontoregeln mit Margin-Ampel 30 % | 2 von 13 | zu wenig Margin frei 11 | +4 € | 0 € | +4 € (0,4 %) | 14 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 2 von 13 | zu wenig Margin frei 11 | +4 € | 0 € | +4 € (0,4 %) | 14 € |

## Zum Vergleich die Gruppe mit pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 295 von 295 | – | +92 € | −347 € | +46 € (4,6 %) | 3.243 € |
| Regeln eines echten Kontos | 88 von 295 | schon genug offen 41, Markt schon belegt 158, Tagesstopp 8 | −90 € | −131 € | −45 € (−4,5 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 93 von 295 | Gesamtbremse 94, Markt schon belegt 91, Tagesstopp 17 | −202 € | −210 € | −101 € (−10,1 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 80 von 295 | schon genug offen 36, Markt schon belegt 163, zu wenig Margin frei 11, Tagesstopp 5 | −22 € | −100 € | −11 € (−1,1 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 81 von 295 | schon genug offen 36, Markt schon belegt 165, zu wenig Margin frei 8, Tagesstopp 5 | −19 € | −100 € | −9 € (−0,9 %) | 372 € |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 34 Trades und 30 Tagen bei −187 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 34 | Bremse 55 | 0 | −187 € | 813 € | −344 € | 740 € | 0,65 | 30 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 20 | +59 € | 5,9 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −396 €. Verkäufe brachten −221 € aus 23 Trades, Käufe +33 € aus 11 Trades. Gold-Bot C/B brachte +19 € aus 4 Trades. Pine-K5 brachte −207 € aus 30 Trades.

