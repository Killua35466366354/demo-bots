# Prüfer für den Pine-Gold-TP-Bot (Gold 5 Min.)

**Nachtrag 23.12.2026: Das Urteil (keine Fassung hat bestanden) bleibt, die Zahlen sind mit richtiger Uhr leicht anders.** Die Kerzen
standen im europäischen Sommer eine Stunde zu spät, der Test handelte dort also zu falschen Stunden. Die gewählte Fassung `pruefer_3_1` hat
richtig 3.168 Trades, Gewinnfaktor 0,90 und −140,7 R statt 3.251, 0,90 und −143,3 R. Die übrigen Zeilen sind nicht neu gerechnet. Quelle:
Projektordner `verbesserung/schwarm-2026-12-23/`, B14. Ab hier folgt der alte Text.

Regeln suche/VORAB_pine5m_pruefer.yaml. Variante pruefer_W_S: W Std. Wartezeit, Stop S R. Ziel +0,6 R = 3 €.

**Gewählt: pruefer_3_1**, keine Variante hat bestanden.

| Variante | Trades | je Woche | PF | Summe R | Rückgang R | Verlierer % | größter Verlust R | PF ×1,5 | H1 | H2 | 2026 | Kontrolle | Summe R Kontrolle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tp3 | 94 | 0.9 | 0.04 | -1174.7 | 2459.5 | 9.6 | -330.81 | 0.04 | 0.04 | 0.0 | 0.0 | 0.01 | -1679.3 |
| pruefer_1_1 | 3646 | 35.01 | 0.87 | -169.6 | 195.5 | 28.4 | -4.67 | 0.81 | 0.87 | 0.86 | 0.86 | 0.65 | -522.3 |
| pruefer_1_2 | 3475 | 33.37 | 0.89 | -136.0 | 159.8 | 20.3 | -4.67 | 0.81 | 0.86 | 0.91 | 0.92 | 0.67 | -457.2 |
| pruefer_3_1 | 3251 | 31.22 | 0.9 | -143.3 | 186.8 | 27.0 | -6.49 | 0.85 | 0.8 | 1.01 | 1.02 | 0.7 | -498.4 |
| pruefer_3_2 | 3191 | 30.64 | 0.89 | -148.2 | 178.8 | 23.3 | -6.49 | 0.84 | 0.8 | 1.0 | 1.01 | 0.72 | -439.4 |
| pruefer_6_1 | 2971 | 28.53 | 0.85 | -217.3 | 250.8 | 26.3 | -9.29 | 0.8 | 0.8 | 0.91 | 0.86 | 0.77 | -361.0 |
| pruefer_6_2 | 2953 | 28.36 | 0.82 | -279.7 | 306.9 | 25.7 | -9.29 | 0.78 | 0.79 | 0.84 | 0.83 | 0.76 | -381.1 |
