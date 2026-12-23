# Kirons Blick aufs Konto als Ausstieg für Pine-K5 (22.12.2026)

**Nachtrag 23.12.2026: Die Kerzen standen im europäischen Sommer eine Stunde zu spät.** Mit richtiger Uhr macht Pine-K5 allein
3.055 Trades und +64,1 R (Gewinnfaktor 1,03) statt 3.166 und +73,2 R (1,04), 2026 sind es +36,6 statt +48,6 R. Mit Kirons Blick
(k1) bleiben +41,7 R, er kostet also rund 22 R. Das Nein bleibt. Die Fassungen k2 und k3 sind nicht neu gerechnet. Quelle:
Projektordner `verbesserung/schwarm-2026-12-23/funde/V15.md`, Fund 4. Ab hier folgt der alte Text.

**Ergebnis: 0 von 3 bestanden.** Kein Nachbau von Kirons Hand-Ausstiegen verdiente 2024 bis 2026 mehr als der Bot allein.
Auftrag von Kiron am 22.12.2026 08:51 UTC. Versiegelt um 09:19 UTC (`VORAB_kiron_blick.yaml`, sha256 80a5f3ee…), einmal
gerechnet um 09:24 UTC.

## Was gerechnet wurde

Die Regel schaut zu zufälligen Zeiten auf den offenen Gewinn aller Pine-K5-Trades zusammen. Ist er im Plus und groß oder
in 60 Minuten schnell gestiegen, schließt sie alle Trades im Plus. Sonst wartet sie. Verlierer bleiben beim Abfänger, dem
Stop, den der Bot ab der 4. Stunde nachzieht. Die Zahlen kommen aus Kirons 15 Hand-Ausstiegen im November und Dezember
2026, also aus der Zeit nach dem Prüffenster.

| 01/2024 bis 10/2026, 3.166 Trades | Summe | bei 5 € je R | Gewinnfaktor | Trefferquote | größter Rückgang | größter Verlust | p (geeicht) |
|---|---|---|---|---|---|---|---|
| Bot allein, ohne Hand | +73,2 R | +366 € | 1,04 | 50,3 % | 141 R | −9,1 R | |
| k1 so selten und so streng wie Kiron | +52,2 R | +261 € | 1,03 | 51,8 % | 137 R | −9,1 R | 0,94 |
| k2 jede Stunde, passt sich an | +3,6 R | +18 € | 1,00 | 56,9 % | 130 R | −9,1 R | 0,93 |
| k3 wie k2 mit Verlustgrenze −4 R fürs Konto | −0,4 R | −2 € | 1,00 | 54,4 % | 102 R | −6,0 R | 0,84 |

Alle drei sind in beiden Hälften, mit 1,5-fachem Spread und im echten Ablauf schlechter als der Bot allein. Im echten
Ablauf kamen +46,1 R, +4,2 R und −32,0 R heraus. 2015 bis 2023 (nur Auskunft) machten alle drei den Bot ebenfalls
schlechter, um 17, 48 und 214 R. Der Bot allein verlor dort 1.356 R.

## Warum es nicht trägt

Die Regel gewinnt öfter und verdient weniger. Bei k2 stieg die Trefferquote von 50 auf 57 %. Auf den 158 besten Trades des
Bots (5 %) kostete sie 294 R, auf allen anderen brachte sie 225 R. Der Bot lebt von wenigen langen Wellen, und wer bei viel
Gewinn aussteigt, schneidet genau diese ab.

Auch live gab es keinen Hinweis auf das Gegenteil. Kirons 15 Hand-Ausstiege brachten +27,4 R. Der Abfänger allein hätte aus
denselben 15 Trades etwa +33,6 R gemacht (nach Stundenkerzen geschätzt). Sieben Entscheidungen sind zu wenige für ein Urteil
über Kirons Hand.

## Was offen bleibt

- Die Verlustgrenze senkte den größten Verlust und den Rückgang, brachte aber kein Geld und kostete 2015 bis 2023 am
  meisten. Das ist eine Beobachtung nach dem Ergebnis und kein neuer Test.
- Der übliche Glücksvergleich mit zufälligem Vorzeichen je Tag ist für frühes Gewinnmitnehmen zu freundlich. Auf 1.000
  erfundenen Goldverläufen ohne Vorteil fiel p bis 0,05 in rund 7 von 100 statt in 5 und p bis 0,0083 doppelt so oft wie
  erwartet. Darum ist p hier geeicht (`selbsttest_welten.jsonl`).
- Nicht neu testen: andere Grenzen, anderer Takt, andere Verlustgrenze auf demselben Zeitraum.

Dateien im Projektordner `bot-rat/2026-12-22-kiron-blick/`: `VORAB_kiron_blick.yaml`, `kiron_blick.py`, `ergebnis.json`, `trades.csv.gz`, `kiron_blick.png`, `protokoll.md`, dazu `konto.py` und
`stand.jsonl` mit den Kontoständen aus der Live-Zeit.
