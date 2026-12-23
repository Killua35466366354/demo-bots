# 4-Std.-Ausbruch DAX, FTSE, Nikkei

- `suche/welt4h_bot.py`, Regeln `suche/VORAB_welt_ausbruch4h_bot.yaml` (versiegelt am 19.11.2026). Der Kandidat der
  Runde "Kirons Notizen" (Fassung `ausbruch4h_welt_ziel_1r`) auf Account 7, den er mit `williams-us`,
  `tokio-usdjpy` und `gold-ausbruch4h-vier` teilt. Die Kontonummer liest er nach dem Namen aus `journal/konten.json`. Der Test ist nicht bestanden
  (`suche/ergebnis_notizen_runde.md`, z 2,26 statt 3). Der Bot läuft als Vorwärtstest auf Kirons Wahl vom 19.11.2026
  12:23 UTC, Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt nur +0,044 R.
- Die Vorwärts-Zählung ohne Bot (`suche/VORAB_notizen_vorwaerts.yaml`) läuft daneben unverändert weiter.
- Signal, Tagestrend, Sperre, Stop und Ziel rechnet die Funktion des Tests (`suche/notizen_runde.signale`) auf
  Stundenkerzen des Brokers. `tests/test_welt4h_bot.py` und `python -m suche.welt4h_gegenprobe <Datenordner>` prüfen,
  dass Bot und Test dieselben Einstiege, Stops, Ziele und Ausstiege sehen.
- Höchstens ein Trade je Markt. Jede 4-Std.-Kerze bekommt je Markt höchstens eine Order, eine gescheiterte Order wird
  nie wiederholt. Liegt eine fremde Position auf seinem Markt, öffnet er dort nichts.
- Warnung zur Startzeit der Kerzen (22.12.2026, `suche/ergebnis_angehensweisen.md`): Der gute Test (Gewinnfaktor 1,30) hängt
  am Start um 18 Uhr New York. Mit Start um 19, 20 und 21 Uhr sind es 1,03, 0,96 und 1,06, vor allem wegen des DAX. Der FTSE
  verliert mit allen vier, der Nikkei verdient mit allen vier. Darum keinen Markt hinterher aussuchen.
