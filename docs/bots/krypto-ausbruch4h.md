# 4-Std.-Ausbruch Bitcoin und Ether

- **Seit dem 03.12.2026 im Standby** (`suche/standby.yaml`). Er öffnet nichts Neues und steht bei 7 Trades. Das Urteil
  nach 40 Trades kommt so nicht. Am 25.12.2026 verworfen (Kirons Wort 09:10 UTC), im Rückblick bleiben nach Kosten nur +0,016 R je Trade
  bei einem Fehler von 0,04 R.
- `suche/krypto4h_bot.py`, Regeln `suche/VORAB_krypto_ausbruch4h_bot.yaml` (versiegelt am 20.11.2026). Die Fassung
  `ausbruch4h_krypto` der YouTube-Runde (`suche/VORAB_youtube_runde.yaml`) unverändert auf Bitcoin und Ether (Epics
  BTCUSD, ETHUSD) auf Account 5, den er mit `pine-k5`, dem Labor-Bot Dow-Rücksetzer und dem VIX-Sprung teilt (kein
  Kern-Bot). Bitcoin und Ether des Bollinger-Bots liegen auf Account 3, so sperren sich die beiden nie. Die Kontonummer
  liest er nach dem Namen aus `journal/konten.json`. Der Test ist nicht bestanden (`suche/ergebnis_youtube_runde.md`,
  319 Trades, Gewinnfaktor 1,23, aber 2026 0,91 und z 2,35 statt 3, vor 2024 1,10). Das Plus kam vor allem aus 2024, aus
  Bitcoin und aus Käufen, ohne die 5 besten Trades 0,98. Der Bot läuft als Vorwärtstest auf Kirons Wunsch vom 20.11.2026
  ("baue danach aber weiter aus"), Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt +0,044 R. Das
  Schatten-Labor zählt dieselbe Fassung unverändert weiter.
- Wie der 4-Std.-Ausbruch DAX, FTSE, Nikkei, aber alle sieben Tage, ohne Ziel und mit Hebel 2: Schluss einer
  4-Std.-Kerze über dem Hoch der 20 Kerzen davor mit dem Tagestrend (EMA 50), Stop hinter dem Tief der letzten 10
  Kerzen beim Broker, Ausstieg nach 4 fertigen 4-Std.-Kerzen (16 Stunden). Verkauf spiegelbildlich. Höchstens ein Trade
  je Markt, an der Kerze des Ausstiegs kein neuer Einstieg, eine gescheiterte Order wird nie wiederholt. Liegt eine
  fremde Position auf seinem Markt, öffnet er dort nichts. Eine Order darf bis 40 % des freien Gelds als Margin binden,
  Orders aus demselben Lauf zählen mit.
- Signal, Tagestrend, Sperre und Stop rechnet die Funktion des Tests (`suche/youtube_runde.signale`, Regel
  `ausbruch4h`) auf Stundenkerzen des Brokers und dem Markt des Tests mit sieben Handelstagen. Der Bot schreibt seine
  Dateien nach jedem Schluss einer 4-Std.-Kerze, also mindestens alle 4 Stunden, auch am Wochenende.
  `tests/test_krypto4h_bot.py` und `python -m suche.krypto4h_gegenprobe <Datenordner>` prüfen, dass Bot und Test
  dieselben Einstiege, Stops und Ausstiege sehen.
