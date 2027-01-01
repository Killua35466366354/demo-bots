# Gold 4-Std.-Ausbruch

- `gold/ausbruch4h_bot.py`, Regeln `suche/VORAB_gold_ausbruch4h_bot.yaml` (versiegelt am 11.11.2026). Der nächste
  Kandidat der Gold-Matrix (`ausbruch.4h.trend_hoch.swing_4h.zeit_4h`) auf Account 4. Der Kern-Bot Vortag
  EUR/USD, der das Konto mitnutzte, ist seit dem 12.12.2026 beendet. Seit dem 28.12.2026 handelt dort auch `band-ausbruch2h`. Der Test ist knapp nicht bestanden (`suche/ergebnis_gold_matrix.md`). Der Bot läuft als Vorwärtstest
  auf Kirons Wahl vom 11.11.2026, Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt nur +0,15 R.
- Signal, Tagestrend, Sperre und Stop-Abstand rechnen die Funktionen des Tests (`suche/gold_matrix.py`). Alle Zahlen
  der Regel kommen aus den versiegelten Dateien der Gold-Matrix. `tests/test_ausbruch4h_bot.py` und
  `python -m suche.gold_ausbruch4h_gegenprobe <Datenordner>` prüfen, dass Bot und Test dieselben Einstiege, Stops und
  Ausstiege sehen.
- Höchstens ein Trade. Jede 4-Std.-Kerze bekommt höchstens eine Order, eine gescheiterte Order wird nie wiederholt.
- Startzeit der Kerzen (22.12.2026, `suche/ergebnis_angehensweisen.md`): Die Regel hätte 2024 bis 2026 auch mit Kerzen ab
  19, 20 und 21 Uhr New York verdient (Gewinnfaktor 1,91 bis 2,30). Vor 2024 verlor sie mit allen vier zusammen (0,86).
  Vier Startzeiten nebeneinander bringen im Rückblick nicht mehr als die heutige. Kiron lässt sie seit Dezember 2026 als
  Zwilling daneben laufen ([gold-ausbruch4h-vier](gold-ausbruch4h-vier.md)).
- Der Zwilling läuft mit der Anmeldung dieses Bots (`--zwilling-danach`), nachdem das Journal geschrieben ist. Ohne den
  Schalter läuft der Bot wie bisher.
