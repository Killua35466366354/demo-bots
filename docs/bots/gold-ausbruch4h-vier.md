# Gold 4-Std.-Ausbruch, vier Startzeiten (Zwilling)

- `gold/ausbruch4h_vier.py`, Regeln `suche/VORAB_gold_ausbruch4h_vier.yaml`, Eintrag in `suche/zwillinge.yaml`. Kirons
  Wahl vom 22.12.2026 ("Zweiten Bot daneben testen"). Das Original [gold-ausbruch4h](gold-ausbruch4h.md) bleibt
  unverändert.
- Dieselbe Regel viermal nebeneinander, mit 4-Std.-Kerzen ab 18, 19, 20 und 21 Uhr New York. Jede Startzeit handelt ein
  Stück mit 1,25 € Risiko. Bei weitem Stop ist die kleinste Größe des Brokers mehr als das, darum gibt es eine feste
  Grenze: Eine Runde und alle offenen Stücke riskieren zusammen nie mehr als 5 €. Sonst fällt das Stück aus.
- Der Test ist bestanden (`suche/ergebnis_angehensweisen.md`, `raster_gold`), brachte im Rückblick aber nicht mehr Geld als
  das Original (211 € statt 232 € bei 10 € Risiko), nur ein flacheres Tal (12 statt 16 €). Vor 2024 verlor die Regel.
- **Konto:** Account 7, geteilt mit `welt-ausbruch4h`, `williams-us` und `tokio-usdjpy` (alle ohne Gold). `suche/VORAB_zwilling.yaml`
  verbietet einem Zwilling ein besetztes Konto. Kirons "Ja, Account 7 teilen" vom 22.12.2026 02:43 UTC ersetzt diesen Satz
  nur für diesen Zwilling. `suche/zwilling.py` erlaubt ein geteiltes Konto nur mit `geteilt_mit` und `geteilt_ja` im
  Eintrag.
- **Zählung:** Eine Runde ist ein Trade. Sie nimmt Stücke auf, solange eines offen ist, jede Startzeit höchstens einmal.
  R der Runde ist die Summe der Stücke geteilt durch vier. `trades.jsonl` hat eine Zeile je Runde, `stuecke.jsonl` eine
  je Stück. Im Rückblick waren es 1,37 Runden je Woche, 40 Runden dauern also etwa 29 Wochen.
- **Schlusskurs:** Der Schritt "Schlusskurse nachprüfen" (`suche/schluss_pruefen.py`) sieht für jedes selbst geschlossene
  Stück in der Kontoaktivität nach, sobald seine Runde fertig ist. Er berichtigt `stuecke.jsonl` und zählt die Runde in
  `trades.jsonl` neu, ihr erstes Ergebnis bleibt als `r_confirm` stehen. Die Summe für die Pause im Zustand bleibt.
- **Urteil:** nach 40 Runden, je Runde und je Stück (`suche/zwilling.py`). Um das Original zu ersetzen, braucht er mehr R
  als das Original im selben Zeitraum. Nie echtes Geld, nie in Kombi, Gruppe oder Bündeln.
- **Lauf:** Er nimmt die Anmeldung des Originals mit (`gold/ausbruch4h_bot.py --zwilling-danach`), nachdem dessen Journal
  geschrieben ist. Rote Tests oder ein Fehler des Zwillings halten das Original nie auf. Die Wache zählt ihn als eigenen
  Schritt `ausbruch4h_vier`.
- `python -m suche.gold_ausbruch4h_vier_gegenprobe <Arbeitsordner>` prüft, dass Bot und Test auf allen vier Startzeiten
  dieselben Einstiege, Stops und Ausstiege sehen (825 Einstiege, 631 Trades, keine Abweichung).
