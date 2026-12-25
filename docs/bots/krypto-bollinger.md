# Bollinger Krypto umgedreht

- **Verworfen am 25.12.2026** (Kirons Wort 09:10 UTC, `suche/standby.yaml`). Er öffnet nichts Neues, offene Trades laufen nach ihren
  Regeln zu Ende. Stand 35 Demo-Trades, Gewinnfaktor 0,82, -21 €. Der kleine Vorteil im Rückblick ist so groß wie Spread, Gebühr und Verzug
  zusammen (-0,027 R je Trade). Umgedreht und mit neuem Stop verliert er noch mehr (Projektordner `bot-rat/2026-12-25-muster/`). Auf 1,2
  nach 40 Trades wäre er nur noch in etwa einem von 1.000 Fällen gekommen, darum wartet das Urteil nicht mehr.
- `suche/krypto_bollinger_bot.py`, Regeln `suche/VORAB_krypto_bollinger_bot.yaml` (versiegelt am 20.11.2026). Die
  Fassung `bollinger_umkehr_krypto_weit` der Runde "Kirons Notizen" auf Bitcoin und Ether (Epics BTCUSD, ETHUSD) auf
  Account 3, den er seit dem 26.11.2026 mit `v1-wachsend` (seit dem 25.12.2026 im Standby, Nachfolger `v1-regelmaessig`) und seit Dezember 2026 mit `verbund` teilt (Vortag GBP/JPY ist beendet). Die Kontonummer liest
  er nach dem Namen aus `journal/konten.json`. Der Test ist durchgefallen (`suche/ergebnis_notizen_runde.md`, Gewinnfaktor 1,07, neuere
  Hälfte 0,98). Der Bot läuft als Vorwärtstest auf Kirons Wahl vom 20.11.2026 11:53 UTC, Urteil nach 40 Trades. Im
  Test brachte ein Trade im Schnitt nur +0,046 R. Das Schatten-Labor zählt dieselbe Fassung unverändert weiter.
- Signal, Stop und Ziel rechnet die Funktion des Tests (`suche/notizen_runde.signale`) auf Stundenkerzen des Brokers.
  `tests/test_krypto_bollinger_bot.py` und `python -m suche.krypto_bollinger_gegenprobe <Datenordner>` prüfen, dass
  Bot und Test dieselben Einstiege, Stops, Ziele und Ausstiege sehen.
- Höchstens ein Trade je Markt. Jede Stundenkerze bekommt je Markt höchstens eine Order, eine gescheiterte Order wird
  nie wiederholt. Liegt eine fremde Position auf seinem Markt, öffnet er dort nichts. Krypto hat bei Capital.com für
  Privatkunden nur Hebel 2, darum darf eine Order bis 40 % des freien Gelds als Margin binden (andere Bots 20 %).
- Kein Nachfolger auf diesem Platz (Komitee vom 24.12.2026). Dieselbe Idee auf 4-Stunden-Kerzen läuft seit dem 24.12.2026 schon als
  Übungs-Bot `uebung-krypto-band4h` ([uebung.md](uebung.md)), auch sie hat keinen Test bestanden.
