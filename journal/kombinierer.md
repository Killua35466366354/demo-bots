# Kombinierer, Stand 2026-12-29

Die Demo-Bots der Gruppe zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei +248 € nach 259 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 93 davon genommen und −16 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 85 Trades und +51 € gewesen. Nicht dabei ist pine-tp3, weil dort die Verluste zu groß waren. Zählt man auch diese Trades mit, sind es ohne Grenzen +102 € nach 308 Trades und mit den Regeln eines echten Kontos −114 €.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Seit dem 22.12.2026 zählt dafür der erste Stop eines Trades, nicht der nachgezogene (suche/VORAB_kombinierer_margin_stop.yaml). Nur Demokonten, nur Auskunft, kein Bot liest diese Datei. Es zählen nur geschlossene Trades mit Stop. Schließt ein Trade, der noch offen ist, kann sich nachträglich ändern, welche anderen das Konto genommen hätte.

## Gruppe aller Bots (wie im Demo-Vergleich), ohne pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 259 von 259 | – | +248 € | −347 € | +124 € (12,4 %) | 3.039 € |
| Regeln eines echten Kontos | 93 von 259 | schon genug offen 54, Markt schon belegt 110, Tagesstopp 2 | −16 € | −93 € | −8 € (−0,8 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 105 von 259 | Gesamtbremse 69, Markt schon belegt 75, Tagesstopp 10 | −150 € | −214 € | −75 € (−7,5 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 85 von 259 | schon genug offen 51, Markt schon belegt 111, zu wenig Margin frei 10, Tagesstopp 2 | +51 € | −93 € | +26 € (2,6 %) | 307 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 86 von 259 | schon genug offen 51, Markt schon belegt 112, zu wenig Margin frei 8, Tagesstopp 2 | +55 € | −93 € | +27 € (2,7 %) | 372 € |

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
| ohne Grenzen | 308 von 308 | – | +102 € | −347 € | +51 € (5,1 %) | 3.243 € |
| Regeln eines echten Kontos | 96 von 308 | schon genug offen 59, Markt schon belegt 145, Tagesstopp 8 | −114 € | −142 € | −57 € (−5,7 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 93 von 308 | Gesamtbremse 107, Markt schon belegt 91, Tagesstopp 17 | −202 € | −210 € | −101 € (−10,1 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 87 von 308 | schon genug offen 54, Markt schon belegt 150, zu wenig Margin frei 12, Tagesstopp 5 | −36 € | −101 € | −18 € (−1,8 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 89 von 308 | schon genug offen 54, Markt schon belegt 152, zu wenig Margin frei 8, Tagesstopp 5 | −43 € | −112 € | −21 € (−2,1 %) | 372 € |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 34 Trades und 34 Tagen bei −187 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 34 | Bremse 59 | 0 | −187 € | 813 € | −344 € | 740 € | 0,65 | 34 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 20 | +59 € | 5,9 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −396 €. Verkäufe brachten −221 € aus 23 Trades, Käufe +33 € aus 11 Trades. Gold-Bot C/B brachte +19 € aus 4 Trades. Pine-K5 brachte −207 € aus 30 Trades.

