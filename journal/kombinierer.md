# Kombinierer, Stand 2027-01-02

Die Demo-Bots der Gruppe zusammen als ein Konto mit 1.000 € und 10 € Risiko je Trade stehen bei −11 € nach 153 Trades. Mit den Regeln eines echten Kontos (höchstens 3 offene Trades, einer je Markt) hätte es 71 davon genommen und +32 € gebracht. Mit Margin-Ampel (höchstens 30 % des Kontos als Sicherheitsgeld gebunden) wären es 61 Trades und +100 € gewesen. Nicht dabei ist pine-k5, weil Kiron dort von Hand aussteigt. Mit diesen Trades sind es ohne Grenzen +283 € nach 279 Trades. Nicht dabei ist auch pine-tp3, weil dort die Verluste zu groß waren. Zählt man auch diese Trades mit, sind es ohne Grenzen +136 € nach 328 Trades und mit den Regeln eines echten Kontos −97 €.

Ein Konto, ein Topf von 1.000 €, jeder Trade riskiert 10 € (1 R). Die Regeln stehen in suche/VORAB_schatten.yaml und suche/VORAB_kombinierer_margin.yaml (Margin-Ampel). Margin ist das Sicherheitsgeld, das der Broker für offene Trades festhält. Seit dem 22.12.2026 zählt dafür der erste Stop eines Trades, nicht der nachgezogene (suche/VORAB_kombinierer_margin_stop.yaml). Nur Demokonten, nur Auskunft, kein Bot liest diese Datei. Es zählen nur geschlossene Trades mit Stop. Schließt ein Trade, der noch offen ist, kann sich nachträglich ändern, welche anderen das Konto genommen hätte.

## Gruppe aller Bots ohne Hand-Ausstiege, so zählt sie für echtes Geld

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 153 von 153 | – | −11 € | −178 € | −5 € (−0,6 %) | 2.892 € |
| Regeln eines echten Kontos | 71 von 153 | schon genug offen 37, Markt schon belegt 43, Tagesstopp 2 | +32 € | −83 € | +16 € (1,6 %) | 1.831 € |
| weitere Kontoregeln (nur Vergleich) | 114 von 153 | Markt schon belegt 34, Tagesstopp 5 | +22 € | −138 € | +11 € (1,1 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 61 von 153 | schon genug offen 36, Markt schon belegt 46, zu wenig Margin frei 10 | +100 € | −63 € | +50 € (5,0 %) | 307 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 63 von 153 | schon genug offen 36, Markt schon belegt 46, zu wenig Margin frei 8 | +95 € | −63 € | +48 € (4,8 %) | 361 € |

## Zum Vergleich die Gruppe mit Kirons Hand-Ausstiegen (wie im Demo-Vergleich), ohne pine-tp3

| Regeln | Trades genommen | verpasst | Summe | größter Rückgang | Schnitt je Monat | größte Margin |
|---|---|---|---|---|---|---|
| ohne Grenzen | 279 von 279 | – | +283 € | −347 € | +141 € (14,1 %) | 3.039 € |
| Regeln eines echten Kontos | 100 von 279 | schon genug offen 55, Markt schon belegt 122, Tagesstopp 2 | +1 € | −93 € | +0 € (0,0 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 105 von 279 | Gesamtbremse 89, Markt schon belegt 75, Tagesstopp 10 | −150 € | −214 € | −75 € (−7,5 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 90 von 279 | schon genug offen 52, Markt schon belegt 120, zu wenig Margin frei 15, Tagesstopp 2 | +60 € | −93 € | +30 € (3,0 %) | 307 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 93 von 279 | schon genug offen 52, Markt schon belegt 124, zu wenig Margin frei 8, Tagesstopp 2 | +72 € | −93 € | +36 € (3,6 %) | 415 € |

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
| ohne Grenzen | 328 von 328 | – | +136 € | −347 € | +68 € (6,8 %) | 3.243 € |
| Regeln eines echten Kontos | 103 von 328 | schon genug offen 60, Markt schon belegt 157, Tagesstopp 8 | −97 € | −142 € | −48 € (−4,8 %) | 1.870 € |
| weitere Kontoregeln (nur Vergleich) | 93 von 328 | Gesamtbremse 127, Markt schon belegt 91, Tagesstopp 17 | −202 € | −210 € | −101 € (−10,1 %) | 2.892 € |
| Kontoregeln mit Margin-Ampel 30 % | 93 von 328 | schon genug offen 55, Markt schon belegt 162, zu wenig Margin frei 13, Tagesstopp 5 | −35 € | −104 € | −17 € (−1,7 %) | 284 € |
| mit Margin-Ampel 50 % (nur Vergleich) | 96 von 328 | schon genug offen 55, Markt schon belegt 164, zu wenig Margin frei 8, Tagesstopp 5 | −26 € | −112 € | −13 € (−1,3 %) | 415 € |

## Gold-Duo doppelt (Zählung ohne Order)

Das Gold-Duo mit doppeltem Einsatz steht nach 34 Trades und 38 Tagen bei −187 € auf einem gedachten Konto mit 1.000 €. Der größte Rückgang war −344 €, das Urteil heißt durchgefallen.

Gold-Bot C/B und Pine-K5 zusammen auf einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Gezählt wird ab dem 25.11.2026 um 08.00 Uhr UTC. Ein Trade zählt nur, wenn sein Sicherheitsgeld noch auf das Konto passt. Liegt das Konto 30 % unter seinem Höchststand, ist die Zählung beendet. Die Regeln stehen in suche/VORAB_gold_duo_doppelt.yaml. Nur Demokonten, nur Auskunft, kein Bot liest diese Zahlen.

| Trades gezählt | verpasst | noch offen | Summe | Kontostand | größter Rückgang | größtes Sicherheitsgeld | Gewinnfaktor | Tage | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| 34 | Bremse 69 | 0 | −187 € | 813 € | −344 € | 740 € | 0,65 | 38 von 61 | durchgefallen |

Stand des Urteils. Bremse seit dem 7.12.2026, das gedachte Konto lag 30 % unter seinem Höchststand.

| Monat | Trades | Summe | Rendite pro Monat |
|---|---|---|---|
| 2026-11 | 14 | −246 € | −24,6 % |
| 2026-12 | 20 | +59 € | 5,9 % |

Auskunft ohne Einfluss auf das Urteil. Ohne die zwei besten Tage läge die Summe bei −396 €. Verkäufe brachten −221 € aus 23 Trades, Käufe +33 € aus 11 Trades. Gold-Bot C/B brachte +19 € aus 4 Trades. Pine-K5 brachte −207 € aus 30 Trades.

