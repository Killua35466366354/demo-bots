# Pine-Gold-Hand-Bot auf Account 5 (Gold 5 Min.)

**Nachtrag 23.12.2026: Das Urteil (nicht bestanden) und die Wahl der Fassung bleiben, die Zahlen sind mit richtiger Uhr andere.** Die Kerzen
standen im europäischen Sommer eine Stunde zu spät, der Test handelte dort also zu falschen Stunden. Die gewählte Fassung
`k5_hedge_termin_hg` hat richtig 2.282 Trades, Gewinnfaktor 1,08 und +65,2 R statt 2.381, 1,09 und +76,2 R. Die Fassung `abfaenger` hat
3.114 Trades, 1,04 und +52,3 R statt 3.199, 1,05 und +66,4 R. Die übrigen Zeilen sind nicht neu gerechnet. Quelle: Projektordner
`verbesserung/schwarm-2026-12-23/`, B14. Ab hier folgt der alte Text.

Regeln suche/VORAB_pine5m_konto5.yaml. Alle Varianten mit dem Abfänger aus VORAB_pine5m.

**Live: k5_hedge_termin_hg** (Hintergrund drin), nicht bestanden: Gewinnfaktor 1.09; Kontrolle 2022-24 0.76.

| Variante | Trades | je Woche | PF | Summe R | Rückgang R | Long R | Short R | gegen offene Seite | größter Verlust R | PF ×1,5 | H1 | H2 | 2026 | Kontrolle | Summe R Kontrolle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| abfaenger | 3199 | 30.72 | 1.05 | 66.4 | 73.5 | 21.1 | 45.3 | 0 | -6.49 | 0.97 | 0.97 | 1.14 | 1.15 | 0.72 | -401.1 |
| k5_hedge | 3844 | 36.91 | 1.02 | 23.8 | 96.9 | 8.6 | 15.2 | 803 | -6.49 | 0.94 | 0.96 | 1.08 | 1.1 | 0.7 | -523.6 |
| k5_hedge_termin | 3796 | 36.45 | 1.04 | 54.2 | 92.5 | 14.9 | 39.4 | 792 | -6.49 | 0.96 | 0.95 | 1.12 | 1.14 | 0.71 | -504.8 |
| k5_hedge_termin_hg | 2381 | 22.86 | 1.09 | 76.2 | 48.2 | 35.8 | 40.4 | 227 | -6.49 | 1.0 | 1.04 | 1.13 | 1.13 | 0.76 | -247.0 |
