# Tag nach einem VIX-Sprung

- `suche/vix_sprung_bot.py`, Regeln `suche/VORAB_vix_sprung_bot.yaml` (versiegelt am 20.11.2026). Die Fassungen
  `vix_sprung_us` (`suche/VORAB_grosse_runde.yaml`, US500 und US100) und `vix_sprung_welt`
  (`suche/VORAB_grosse_runde2.yaml`, DAX, FTSE 100 und Nikkei 225) unverändert auf Account 5, den er mit `pine-k5`
  und dem Dow-Rücksetzer teilt. Die Kontonummer liest er nach dem Namen aus `journal/konten.json`. US nicht
  bestanden, Kandidat (Gewinnfaktor 1,93, z 2,17, vor 2024 1,13), Welt durchgefallen (1,41, vor 2024 0,85). Zusammen
  340 Trades an nur 68 Tagen, 2024 verloren. Der Bot läuft als Vorwärtstest auf Kirons Wunsch vom 20.11.2026
  ("baue danach aber weiter aus"), Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt nur +0,049 R. Das
  Schatten-Labor zählt beide Fassungen unverändert weiter.
- Ist der VIX-Schluss vom letzten Handelstag mindestens 10 % über dem davor, kauft er ab 18:00 New York alle fünf
  Märkte. Stop 3 ATR beim Broker, kein Ziel, Ausstieg im ersten Lauf ab 15:40 New York. Nur Käufe, höchstens ein Trade
  je Markt, eine gescheiterte Order wird nie wiederholt. Liegt eine fremde Position auf seinem Markt, öffnet er dort
  nichts.
- Den VIX holt er von Cboe, der Quelle der FRED-Reihe des Tests. Ohne Sprung ist der Tag damit für alle fünf Märkte
  erledigt, ohne Kerzen vom Broker (etwa 91 % der Tage). Fehlt im letzten Lauf der Frist der Wert vom Vortag, lässt
  er den Tag aus und zählt das im Zustand unter `ausgelassen` (Grund `vix_alt`). Die Feiertage der Börse New York
  stehen im Code bis Ende 2027.
- Die Rechnung des Tests (`suche/grosse_runde.richtung_reihe`, `_tagestrades`) läuft auf Stundenkerzen des Brokers.
  `tests/test_vix_sprung_bot.py` und `python -m suche.vix_sprung_gegenprobe <Datenordner>` prüfen, dass Bot und Test
  dieselben Einstiege, Stops und Ausstiege sehen.
