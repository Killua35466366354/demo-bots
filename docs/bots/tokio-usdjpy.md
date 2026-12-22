# Tokio-Ausbruch USD/JPY

- `suche/tokio_bot.py`, Regeln `suche/VORAB_tokio_usdjpy_bot.yaml`. Kirons Auftrag vom 22.12.2026 17:58 UTC (die Regel mit
  1,17 verbessern) und seine Wahl um 18:11 UTC "Auf Demo testen". Account 7, geteilt mit `welt-ausbruch4h`, `williams-us`
  und `gold-ausbruch4h-vier`, die andere Märkte handeln. Die Kontonummer liest er nach dem Namen aus `journal/konten.json`.
- **Regel (Broker-Zeit Athen, eine Stunde vor Berlin):** Spanne von 2 bis 6 Uhr, höchstens 0,85 % breit. Ab 6 Uhr liegen
  zwei Stop-Orders, Kauf am Hoch und Verkauf am Tief, gültig bis 19 Uhr. Der Stop liegt am anderen Ende, kein Ziel. Nur der
  erste Ausbruch zählt, um 20 Uhr ist jeder Trade zu. 5 € Risiko.
- **Herkunft:** abgelesen aus den Trades eines öffentlichen Kontos (10/2024 bis 12/2025), verbessert nur mit Kursen bis 2023
  (nur der erste Ausbruch des Tages), dann einmal auf 2024 bis 2026 gerechnet. Regeldateien, Protokoll und Programme liegen
  im Projektordner `oeffentliche-trades/`.
- **Test bestanden:** 01/2024 bis 10/2026 703 Trades, Gewinnfaktor 1,25, mit doppelten Kosten 1,12, 2026 allein 1,03. 2015
  bis 2023 1,11. Auf zehn anderen Währungspaaren verliert dieselbe Regel, es kann also Glück gewesen sein. Ohne die zehn
  besten Trades bleibt 1,02. Erwartet werden etwa 6 € im Monat (Rückblick halbiert).
- **Zwei Trades an einem Tag** gibt es nur, wenn beide Orders zwischen zwei Läufen auslösen, denn die zweite wird erst im
  nächsten Lauf gelöscht. Im Rückblick waren das vier von 703 Tagen, alle im Minus. Beide Trades stehen im Journal.
- **Nummern:** Die Bestätigung einer Stop-Order nennt die Nummer der Order. Löst sie aus, bekommt die Position eine neue. Der
  Bot erkennt seine Position darum an Richtung, Größe und Stop und merkt sich danach ihre Nummer.
- **Anmeldung:** Bei Capital.com meldet er sich nur an, wenn etwas offen ist oder der Tag ab 6 Uhr noch keinen Eintrag hat.
- **Prüfen:** `tests/test_tokio_bot.py` spielt ganze Tage mit erfundenen Kursen gegen einen nachgestellten Broker. `python -m
  suche.tokio_gegenprobe <USDJPY_5min.csv.gz> 2024-01-01 2026-10-30 <Trades des Tests>` macht dasselbe mit den Kursen des
  Tests (703 von 703 Trades gefunden, vier dazu, Gewinnfaktor 1,23).
- **Urteil:** Zwischencheck ab 15 Trades (unter 0,6), Urteil nach 40 Trades (ab 1,2), rund zwei Monate. Für echtes Geld
  gelten dieselben Hürden wie für jeden Bot außerhalb des Kerns (100 Trades, 61 Tage, Gewinnfaktor 1,3).
