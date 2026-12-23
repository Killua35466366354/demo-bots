# Tag nach einem VIX-Sprung

- `suche/vix_sprung_bot.py`, Regeln `suche/VORAB_vix_sprung_spaet.yaml` (Einstieg ab 22:30 New York, ersetzt
  `suche/VORAB_vix_sprung_bot.yaml` vom 20.11.2026 mit Einstieg ab 18:00). Die Fassungen
  `vix_sprung_us` (`suche/VORAB_grosse_runde.yaml`, US500 und US100) und `vix_sprung_welt`
  (`suche/VORAB_grosse_runde2.yaml`, DAX, FTSE 100 und Nikkei 225) unverändert auf Account 5, den er mit `pine-k5`
  und dem Dow-Rücksetzer teilt. Die Kontonummer liest er nach dem Namen aus `journal/konten.json`. US nicht
  bestanden, Kandidat (Gewinnfaktor 1,93, z 2,17, vor 2024 1,13), Welt durchgefallen (1,41, vor 2024 0,85). Zusammen
  340 Trades an nur 68 Tagen, 2024 verloren. Der Bot läuft als Vorwärtstest auf Kirons Wunsch vom 20.11.2026
  ("baue danach aber weiter aus"), Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt nur +0,044 R (Einstieg
  22:30, mit dem alten Einstieg 0,049 R). Das
  Schatten-Labor zählt beide Fassungen unverändert weiter.
- Ist der VIX-Schluss vom letzten Handelstag mindestens 10 % über dem davor, kauft er ab 22:30 New York alle fünf
  Märkte. Stop 3 ATR beim Broker, kein Ziel, Ausstieg im ersten Lauf ab 15:40 New York. Nur Käufe, höchstens ein Trade
  je Markt, eine gescheiterte Order wird nie wiederholt. Liegt eine fremde Position auf seinem Markt, öffnet er dort
  nichts.
- Den VIX holt er von Cboe, der Quelle der FRED-Reihe des Tests. Ohne Sprung ist der Tag damit für alle fünf Märkte
  erledigt, ohne Kerzen vom Broker (etwa 91 % der Tage). Fehlt im letzten Lauf der Frist der Wert vom Vortag, lässt
  er den Tag aus und zählt das im Zustand unter `ausgelassen` (Grund `vix_alt`). Tage ganz ohne
  VIX-Wert stehen im Code bis Ende 2027, das sind nur Weihnachten, Neujahr und Karfreitag. An den anderen US-Feiertagen
  schreibt Cboe seit Mai 2022 einen Schluss (26.11.2026 26,80), und der Test rechnet damit. Bis zum 23.12.2026 standen
  auch diese Tage in der Liste. Der Bot hätte dort einen einen Tag alten Wert für frisch gehalten, ein Trade war nie
  betroffen. Der ATR des Stops ist der einfache Durchschnitt, nicht der nach Wilder.
- Die Rechnung des Tests (`suche/grosse_runde.richtung_reihe`, `_tagestrades`) läuft auf Stundenkerzen des Brokers.
  `tests/test_vix_sprung_bot.py` und `python -m suche.vix_sprung_gegenprobe <Datenordner>` prüfen, dass Bot und Test
  dieselben Einstiege, Stops und Ausstiege sehen.
- Warum 22:30 New York: Cboe schreibt den VIX-Schluss erst gegen 21:11 New York in die Datei (gemessen am 05.12.2026,
  Winterzeit). Mit Einstieg ab 18:00 kam der Wert nur nach einem Freitag rechtzeitig, an den anderen Tagen ließ der
  Bot aus (`vix_alt`). Die versiegelte Prüfung des Bot-Rats vom 05.12.2026 (Projektordner
  `bot-rat/2026-12-05/vix-spaeter/`) rechnete den Einstieg 270 Minuten später: US Gewinnfaktor 1,76 statt 1,93, weiter
  Kandidat, Welt 1,45 statt 1,41, an denselben 68 Tagen, zusammen +15,0 R statt +16,6 R. Die Rechnung des Tests mit
  spätem Einstieg ist `vix_sprung_bot.spaeter_einstieg()`, die Gegenprobe nutzt sie auch.
- Das Urteil nach 40 Trades zählt nur Trades mit `einstieg_regel` gleich `"22:30"`. Die 5 Trades vom 23.11.2026 (Einstieg
  ab 18:00) zeigt die Statusdatei `journal/vix-sprung.json` getrennt unter `alte_regel_18_uhr`. Der Demo-Vergleich (`suche/vergleich.py`) und der
  Aufstieg lesen weiter alle Trades des Bots.
