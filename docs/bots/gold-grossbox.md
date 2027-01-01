# Gold Groß-Box, nur mit dem Tagestrend

- `gold/grossbox_bot.py`, Journal `journal/gold-grossbox/` und `journal/gold-grossbox.json`, Konto "Account 6", 5 € Risiko je Trade.
  Zwei Regeldateien gelten zusammen: `suche/VORAB_gold_grossbox.yaml` (10.11.2026) für Signal, Stop, Ziel und Größe,
  `suche/VORAB_gold_grossbox_trend.yaml` (25.12.2026) für den Tagestrend und die Zählung. Fehlt ein Siegel, öffnet der Bot nichts.
- **Signal:** Die große Box (SuperTrend auf 1 Std. und Strukturbruch auf 4 Std. zeigen in dieselbe Richtung), gehandelt auf 15-Minuten-Kerzen,
  höchstens drei Trades. Ein Drittel wird bei 1 R verkauft, dann rückt der Stop auf den Einstieg, der Rest läuft bis zum Ende der Box.
- **Nur mit dem Tagestrend** (Kirons Wort vom 25.12.2026 16:38 UTC, "alles raus, was extra kostet und was zu viel kostet"): Kauf nur, wenn der
  letzte fertige Tagesschluss über dem EMA 50 liegt und dieser steigt, Verkauf gespiegelt. Dieselbe Rechnung wie bei `gold-praezise`
  (`tagestrend`), einmal je Handelstag gelesen. Nicht lesbar heißt kein neuer Trade. Jeder ausgelassene Trade steht mit Kurs und
  Stop-Abstand als `Einstieg ausgelassen` in `log.jsonl`.
- **Warum:** Mit allen Trades verdiente der Bot seine Kosten nur 1,6-fach (ab 2022) und 1,9-fach (ab 2024), zu wenig für Regel 15 in
  `CLAUDE.md`. Nur mit dem Trend sind es 2,6-fach und 3,5-fach. Ab 2024 sind es 876 Trades (5,9 je Woche) mit Gewinnfaktor 1,34 und +142 R, die 502
  Trades gegen den Trend verloren 67 R.
- **Schwächen:** Die beste von 32 gerechneten Fassungen auf schon angeschauten Jahren, kein bestandener versiegelter Test. 2015 bis 2018 half der
  Trend nicht (1,12 mit, 1,16 gegen ihn), 2022 und 2023 kaum (1,05). Der größte Rückgang ab 2024 war 54 R, also 270 €.
- **Zählung:** `fassung_ab` in der Karte und in `journal/vergleich.json` nennt den ersten Lauf mit der neuen Regel. Allein zählt der Bot ab da neu
  (15 und 40 Trades, 100 Trades und 61 Tage, Pause ab −25 R). In der festen Gruppe zählen auch die alten Trades weiter
  (`suche/VORAB_aufstieg_alle.yaml`), darum bleibt `seit` stehen.
- **Wer ihm folgt:** `gold-praezise`, `gold-karte`, `verbund` und `wochenplan` machen seine Trades nach und bekommen jetzt ebenfalls nur noch die mit
  dem Trend. Auch die Unruhe-Zählung (`suche/unruhe_gold_vorwaerts.py`) sieht ab da weniger Trades.
- **Störungen:** Kommt auf eine Order keine Antwort, sucht der Bot ihre Position bis zu einer Stunde beim Broker und führt sie dann. Fehlt ein offener Teil in der Liste des Brokers, liest er nach 1,5 Sekunden ein zweites Mal. Zeigt der Broker
  den Schluss des Teils mit Ziel noch nicht, wartet er bis zu einer Stunde darauf und schätzt erst dann den Stop. Eine Lücke bleibt: Füllt eine Order
  ohne Antwort und trifft sie vor dem nächsten Lauf schon ihren Stop, fehlen diese −1 R im Buch.
- **Prüfen:** `tests/test_grossbox_bot.py` und `test_neue_fassung_…` in `tests/test_vergleich.py`. Rechnung im Projektordner
  `bot-rat/2026-12-25-grossbox-trend/`.
