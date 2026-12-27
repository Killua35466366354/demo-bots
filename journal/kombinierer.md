# Kombinierer, Stand 2026-12-27

Die Demo-Bots der Gruppe zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +234 € nach 247 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 86 davon genommen und +3 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 78 Trades und +71 € gewesen. Nicht dabei ist pine-tp3, weil dort die Verluste zu groß waren. Zählt man auch diese Trades mit, sind es ohne Grenzen +87 € nach 296 Trades und mit den Regeln eines echten Kontos −95 €.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Seit dem 22.12.2026 zählt dafür der erste Stop eines Trades, nicht der nachgezogene (suche/VORAB_kombinierer_margin_stop.yaml). Nur Demokonten, nur Auskunft, kein Bot liest diese Datei. Es zählen nur geschlossene Trades mit Stop. Schließt ein Trade, der noch offen ist, kann sich nachträglich ändern, welche anderen das Konto genommen hätte.

## Gruppe aller Bots (wie im Demo-Vergleich), ohne pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 247 von 247 | – | +234 € | −347 € | +117 € (11,7 %) | 3.039 € |
| Regeln eines echten Kontos | 86 von 247 | schon genug offen 36, Markt schon belegt 123, Tagesstopp 2 | +3 € | −89 € | +1 € (0,1 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 105 von 247 | Gesamtbremse 57, Markt schon belegt 75, Tagesstopp 10 | −150 € | −214 € | −75 € (−7,5 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 78 von 247 | schon genug offen 33, Markt schon belegt 124, zu wenig Margin frei 10, Tagesstopp 2 | +71 € | −74 € | +35 € (3,5 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 79 von 247 | schon genug offen 33, Markt schon belegt 125, zu wenig Margin frei 8, Tagesstopp 2 | +74 € | −74 € | +37 € (3,7 %) | 372 € |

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
| ohne Grenzen | 296 von 296 | – | +87 € | −347 € | +44 € (4,4 %) | 3.243 € |
| Regeln eines echten Kontos | 89 von 296 | schon genug offen 41, Markt schon belegt 158, Tagesstopp 8 | −95 € | −131 € | −47 € (−4,7 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 93 von 296 | Gesamtbremse 95, Markt schon belegt 91, Tagesstopp 17 | −202 € | −210 € | −101 € (−10,1 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 81 von 296 | schon genug offen 36, Markt schon belegt 163, zu wenig Margin frei 11, Tagesstopp 5 | −27 € | −100 € | −13 € (−1,4 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 82 von 296 | schon genug offen 36, Markt schon belegt 165, zu wenig Margin frei 8, Tagesstopp 5 | −24 € | −100 € | −12 € (−1,2 %) | 372 € |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 34 Trades und 32 Tagen bei −187 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 34 | Bremse 56 | 0 | −187 € | 813 € | −344 € | 740 € | 0,65 | 32 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 20 | +59 € | 5,9 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −396 €. Verkäufe brachten −221 € aus 23 Trades, Käufe +33 € aus 11 Trades. Gold-Bot C/B brachte +19 € aus 4 Trades. Pine-K5 brachte −207 € aus 30 Trades.

