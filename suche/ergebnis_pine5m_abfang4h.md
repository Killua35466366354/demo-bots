# Pine-Gold Account 5: Abfänger erst nach 4 Stunden (Gold 5 Min.)

**Nachtrag 23.12.2026: Das Urteil (nicht bestanden) bleibt, die Zahlen sind mit richtiger Uhr andere.** Die Kerzen standen im europäischen
Sommer eine Stunde zu spät, der Test handelte dort also zu falschen Stunden. `abfang4h`, die Fassung von Pine-K5, hat richtig 2.195 Trades,
Gewinnfaktor 1,10 und +112,5 R statt 2.272, 1,08 und +91,5 R (1. Hälfte 1,03, Kontrolle 2022 bis 2024 0,83, steht so auch in
`suche/ergebnis_pine_k5_zonenziel.md`). Die Zeile "heute" hat 2.282 Trades, 1,08 und +65,2 R statt 2.381, 1,09 und +76,2 R. Es scheitert
weiter am Gewinnfaktor und an der Kontrolle. Quelle: Projektordner `verbesserung/schwarm-2026-12-23/`, B14. Ab hier folgt der alte Text.

Regeln suche/VORAB_pine5m_abfang4h.yaml. Alle Varianten mit Hedging, Termin-Pause und Hintergrund wie der Bot heute. Kirons eigener Ausstieg steht im Test für das Pine-Ausstiegssignal.

**abfang4h: nicht bestanden:** Gewinnfaktor 1.08; 1. Hälfte 0.97; Kontrolle 2022-24 0.84. Geht auf Kirons Wunsch trotzdem live (Demo).

| Variante | Trades | je Woche | PF | Summe R | Rückgang R | größter Verlust R | Haltedauer Std. (Median) | vom Abfänger geschlossen | PF ×1,5 | H1 | H2 | 2026 | Kontrolle | Summe R Kontrolle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| heute | 2381 | 22.86 | 1.09 | 76.2 | 48.2 | -6.49 | 1.2 | 64.4 % | 1.0 | 1.04 | 1.13 | 1.13 | 0.76 | -247.0 |
| abfang4h | 2272 | 21.82 | 1.08 | 91.5 | 97.3 | -9.12 | 4.0 | 41.7 % | 1.03 | 0.97 | 1.2 | 1.18 | 0.84 | -232.1 |
| ohne_abfang | 2047 | 19.66 | 1.08 | 110.7 | 203.3 | -14.75 | 4.2 | 0.0 % | 1.04 | 0.88 | 1.37 | 1.4 | 0.86 | -238.9 |
