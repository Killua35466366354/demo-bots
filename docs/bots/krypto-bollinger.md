# Bollinger Krypto umgedreht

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
- Möglicher Nachfolger (22.12.2026): dieselbe Idee auf 4-Stunden-Kerzen ohne Ziel (`krypto_band4h` in `suche/VORAB_neubau.yaml`).
  2024 bis 2026 Gewinnfaktor 1,40, alle drei Jahre im Plus, aber nach Holm knapp nicht besser als Zufall (6,5 statt höchstens
  5 %), also nicht bestanden (`suche/ergebnis_neubau.md`). Kein Bot. Beim Urteil nach 40 Trades liest Kiron auch das.
