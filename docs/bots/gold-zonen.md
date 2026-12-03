# Gold-Zonen-Bot

- `gold/zonen_bot.py`, Regeln `suche/VORAB_gold_zonen_bot.yaml` (versiegelt am 11.11.2026). Bruch mit Rollenwechsel an
  Zonen des 4-Std.-Charts auf Account 2, den er mit dem Mess-Bot teilt. Der Test ist durchgefallen
  (`suche/ergebnis_gold_zonen.md`). Der Bot läuft als Vorwärtstest auf Kirons Wahl vom 11.11.2026, Urteil nach 40 Trades.
- Es liegt höchstens eine Limit-Order beim Broker. Account 2 hat kein Hedging, eine Order der Gegenrichtung könnte einen
  offenen Trade schließen. Das nie lockern.
- Die Rechnung (Zonen, wartende Orders, Ziel) kommt aus `suche/gold_zonen.py`, denselben Funktionen wie im Test.
  `tests/test_gold_zonen.py` prüft, dass Bot und Test dieselbe Order sehen.
