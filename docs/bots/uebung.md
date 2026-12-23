# Fünf Übungs-Bots auf Gold und Krypto

- `suche/uebung_bots.py` (ein Programm, ein Schritt im 15-Minuten-Lauf), Regeln in `suche/uebung_regeln.py`, je Bot eine
  versiegelte Datei `suche/VORAB_uebung_*.yaml` und ein eigenes Journal `journal/<bot>/`. Kirons Auftrag vom 23.12.2026 22:39
  UTC (die fünf Ideen als Regeln, die beim nächsten Vorkommen handeln) und 22:42 UTC (nicht noch einmal auf eine Bestätigung
  warten, schwache Stellen mit Nachrichten abgleichen und die Regel enger fassen).
- **Übungs-Bots nach Regel 14 in `CLAUDE.md`.** Keine der fünf Regeln hat einen versiegelten Test bestanden. Sie zählen nie in
  Gruppe oder Kombi, rücken nie als Ersatz nach und steigen nur allein auf (100 Trades, 61 Tage, Gewinnfaktor 1,3 an den
  Prüftagen, dazu alle anderen Hürden). Ihre reif-Karte muss sagen, dass sie nie einen versiegelten Test bestanden haben.
- **Konto "US500"**, geteilt mit `us500-ruecksetzer`, `r5-ruecksetzer-us100` und `r7-nasdaq-noise-long`, die nur US-Indizes
  handeln. 5 € Risiko je Trade, eine Order bindet höchstens 40 % des freien Gelds, 200 € bleiben frei.

| Bot | Regel | Rückblick 01/2024 bis 10/2026 |
|---|---|---|
| `uebung-gold-hoch15` | Gold über dem Hoch von 15 Tagen plus 0,09 % (Verkauf gespiegelt), nur mit dem Tagestrend. Stop 0,6 %, Ziel 2,1 %, höchstens 7 Tage | 112 Trades, 1,88, +65 R, vor 2024 1,01 |
| `uebung-krypto-us100` | Um 13:30 UTC gegen die 24-Stunden-Bewegung des US100, nur mit dem Tagestrend des Coins. Stop 0,5 ATR, ein Tag | 360 Trades, 1,36, +54 R, 2024 0,77 |
| `uebung-krypto-band4h` | Ausbruch aus dem Bollinger-Band auf 4-Stunden-Kerzen, jede Stunde geprüft, RSI und Tagestrend. Stop 1,5 ATR, 72 Stunden | 183 Trades, 1,52, +63 R, ohne die fünf besten 1,06 |
| `uebung-gold-schub` | Gold lief in 23 Handelsstunden mindestens 1 ATR, mit der Bewegung. Stop 1 ATR, 24 Stunden | 214 Trades, 1,48, +23 R, vor 2024 0,86 |
| `uebung-coinbase` | Bitcoin oder Ether auf Coinbase ungewöhnlich viel teurer als auf Binance, nur Kauf. Stop 2 ATR, 24 Stunden | 95 Trades, 1,81, +8 R |

- **Acht Fassungen gerechnet**, jede einmal, die Auswahl stand vorher fest (Projektordner `bot-rat/uebung-bots/VORHER.md`). Bei
  `uebung-krypto-us100` weicht die Wahl nach dem Blick auf die Ergebnisse davon ab, der Grund steht in der Regeldatei. Dort
  steht auch, dass die Regel zwei Stunden später am Tag verliert.
- **Erwartung:** zusammen etwa 16 € im Monat bei 5 € Risiko (Rückblick halbiert). 100 Trades sind beim Tempo des Rückblicks nach neun
  Monaten (`uebung-krypto-us100`) bis drei Jahren (`uebung-coinbase`) erreicht.
- **Gegenposition:** Wollen zwei Bots auf einem Markt in verschiedene Richtungen, braucht das Konto den Hedging-Modus. Der Bot
  schaltet ihn ein, sobald auf dem Konto nichts offen ist. Bis dahin lässt er so einen Trade aus.
- **Kurse:** Stundenkerzen von Capital.com. ATR, Tagestrend und 15-Tage-Marken holt er einmal am Tag und merkt sie sich in
  `journal/uebung/tageswerte.json`. Coinbase und Binance liest er öffentlich ohne Schlüssel.
- **Frist:** Bis 25 Minuten nach dem Signal darf er kaufen, sonst verfällt es.
- **Gold-Kompass:** Er zählt die Lage von `uebung-gold-schub` ab dem 04.01.2027 versiegelt ohne Order. Der Bot ändert daran nichts.
- **Prüfen:** `tests/test_uebung_bots.py` spielt Tage mit erfundenen Kursen gegen einen nachgestellten Broker. Mit echten Kursen vom
  01.08. bis 20.10.2026 fand der Bot dort alle 73 Trades des Rückblicks und keinen dazu
  (Projektordner `bot-rat/uebung-bots/nachspiel.py`). Den Rückblick selbst rechnet `python -m suche.uebung_rueckblick <Arbeit>`.
- **Urteil:** Zwischencheck ab 15 Trades (unter 0,6), Urteil nach 40 Trades (ab 1,2), je Bot für sich.
