# Williams %R US500 und US100

- `suche/williams_bot.py`, Regeln `suche/VORAB_williams_bot.yaml` (versiegelt am 20.11.2026). Die Fassung
  `williams_us` der YouTube-Runde (`suche/VORAB_youtube_runde.yaml`) unverändert auf Account 7, den er mit dem
  4-Std.-Ausbruch DAX, FTSE, Nikkei, `tokio-usdjpy` und `gold-ausbruch4h-vier` teilt. Der Labor-Bot Noise USD/JPY handelte dort bis zum 30.11.2026, dann löste
  die Prüfung ihn nach 15 Trades ab. Seitdem steht das Konto frei und bleibt bei den vier Mitnutzern. Die
  Kontonummer liest er nach dem Namen aus `journal/konten.json`. Der Test ist nicht bestanden
  (`suche/ergebnis_youtube_runde.md`, 77 Trades, Gewinnfaktor 2,66, Holm erfüllt, aber unter 100 Trades und z 2,35 statt 3, vor 2024 1,51). Das Plus kam vor allem 2024. Bei 47
  von 77 Trades kaufte auch der US500-Rücksetzer. Der Bot läuft als Vorwärtstest auf Kirons Wunsch vom 20.11.2026
  ("baue danach aber weiter aus"), Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt +0,17 R. Das
  Schatten-Labor zählt dieselbe Fassung unverändert weiter.
- Schließt Williams %R(2) der Sitzung 9:30 bis 16:00 New York unter -90, kauft er im ersten Lauf ab 16:00 New York
  (höchstens 20 Minuten danach). Ausstieg ebenso um 16:00 New York, wenn der Schluss über dem Vortageshoch liegt oder
  %R über -30 schließt, spätestens nach 10 Sitzungen. Stop 3 ATR beim Broker, kein Ziel. Nur Käufe, höchstens ein
  Trade je Markt, an der Kerze des Ausstiegs kein neuer Kauf, eine gescheiterte Order wird nie wiederholt. Liegt eine
  fremde Position auf seinem Markt, öffnet er dort nichts. Fällt jeder Lauf der Frist aus, zählt er den Tag als
  `verpasst` und holt einen fälligen Ausstieg im nächsten Lauf um 16:00 nach.
- Die Kerzen: die jüngsten 1.000 5-Minuten-Kerzen von Capital.com (darin heute und die Sitzung davor) und davor
  Stundenkerzen. Sitzung, %R und Ausstieg rechnet `williams_bot.sitzungen` Zeile für Zeile wie
  `suche/youtube_runde.regel_williams`, ATR und Tageskerzen `suche/rueckblick.Markt`. `tests/test_williams_bot.py` und
  `python -m suche.williams_gegenprobe <Datenordner>` prüfen, dass Bot und Test dieselben Einstiege, Stops und
  Ausstiege sehen.
