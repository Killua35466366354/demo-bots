# Gold-Bot C/B

- Grenzen in `config/limits.yaml` unter `gold`. Sie ändern sich nur per PR.
- `size` ist die Obergrenze. Würde der Stop mehr als `risk_per_trade_pct` des Kontos kosten, nimmt der Bot die größte
  Größe, die darunter bleibt (`gold/bot/rules.py` `trade_size`, Kirons Wahl vom 11.11.2026). Erst wenn selbst die
  kleinste Größe des Brokers zu teuer wäre, fällt das Signal aus.
- Feldnamen in `journal/gold-trades.jsonl` und im Zustand nicht umbenennen. Der Vergleich und die Prüfungen lesen sie.
