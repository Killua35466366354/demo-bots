# Vorhersage-Modell Indizes

- `suche/modell_indizes_bot.py`, Regeln `suche/VORAB_modell_indizes_2027.yaml` (versiegelt am 22.12.2026). Sie setzt
  `suche/VORAB_modell_indizes_bot.yaml` vom 20.11.2026 fort, die Regel ist dieselbe, neu sind nur die Zahlen für 2027. Die Fassung
  `modell_indizes` der großen Runde (`suche/VORAB_grosse_runde.yaml`) auf US500, US100, DAX, FTSE 100 und Nikkei 225
  (Epics US500, US100, DE40, UK100, J225) auf Account 6, den er mit der Groß-Box und dem London-Bot teilt. Die
  Kontonummer liest er nach dem Namen aus `journal/konten.json`. Der Test ist nicht bestanden, Kandidat
  (`suche/ergebnis_grosse_runde.md`, Gewinnfaktor 1,21, z 1,89, vor 2024 0,94, fast nur Käufe). Der Bot läuft als
  Vorwärtstest auf Kirons Wahl vom 20.11.2026 12:25 UTC, Urteil nach 40 Trades. Im Test brachte ein Trade im Schnitt
  nur +0,024 R. Das Schatten-Labor zählt dieselbe Fassung unverändert weiter.
- Das Modell lernt im Test jedes Jahr neu. Live nimmt der Bot die Zahlen, die der Test im Jahr benutzt
  (`suche/modell_indizes_gewichte_2027.json`, Prüfsumme in der Regeldatei, gebaut mit
  `python -m suche.modell_indizes_2027 gewichte <Datenordner>`). Für 2027 lernte es aus 2015 bis 29.10.2026 (Kirons Wahl vom
  22.12.2026 "Ja, mit Kursen bis Oktober", der 30.10. fehlt, weil das Programm am letzten Tag schon um 00:00 UTC
  abschneidet. Das ändert fast nichts, und die versiegelten Zahlen bleiben. Beim Bau für 2028 den letzten Tag einschließen). Die Zahlen für 2024 bis 2026 sind Zeichen für Zeichen die alten. Für 2028 gibt es
  noch keine. Dann öffnet er nichts, bis neue Gewichte mit einer neuen Regeldatei per PR kommen, gebaut Mitte Dezember 2027.
- Öfter lernen bringt nichts. Jeden Tag neu gelernt kamen 2024 bis Oktober 2026 221 € statt 229 € heraus, nur aus den letzten vier
  Monaten 51 € (`suche/ergebnis_modell_lernt.md`, 22.12.2026).
- VIX und VIX3M holt er von Cboe, die Renditen 10 und 2 Jahre vom US-Finanzministerium. Das sind die Quellen der
  FRED-Reihen des Tests, FRED selbst kommt einen Tag zu spät. Feiertage stehen bis Ende 2027 im Code (`FEIERTAGE`).
  Die Liste ist hier länger als beim VIX-Sprung und bleibt so, denn VIX3M und Renditen haben an US-Feiertagen keinen Wert, und die
  versiegelte Regeldatei legt sie für alle vier Reihen fest. An rund sieben Tagen im Jahr nimmt der Bot darum den VIX vom Tag vor
  dem Feiertag, auch wenn Cboe schon einen neueren hat. Fehlt im letzten Lauf der Frist der Wert vom Vortag,
  lässt er den Tag aus und zählt das im Zustand unter `ausgelassen`.
- Merkmale, Stop und Ausstiegszeit rechnen die Funktionen des Tests (`suche/grosse_runde.merkmale`, `_tagestrades`)
  auf Stundenkerzen des Brokers. `tests/test_modell_indizes_bot.py` und
  `python -m suche.modell_indizes_gegenprobe pruefen <Datenordner>` prüfen, dass Bot und Test dieselben Einstiege,
  Stops und Ausstiege sehen.
- Einstieg ab 18:00 New York höchstens 20 Minuten nach dem ersten Kurs des Brokers, Stop 2 ATR beim Broker, kein Ziel,
  Ausstieg im ersten Lauf ab 15:40 New York. Höchstens ein Trade je Markt, eine gescheiterte Order wird nie
  wiederholt. Liegt eine fremde Position auf seinem Markt, öffnet er dort nichts.
- Am 27.11.2026 20:46 UTC bestätigte Capital.com den Zeitausstieg von US500 mit dem Kurs 0,24, die Position blieb
  offen. Der Bot buchte -19,69 R und hielt sie danach für fremd. Seitdem führt er eine gebuchte Position, die noch offen
  liegt, wieder als seinen Trade (`wieder_fuehren`) und schließt sie im ersten Lauf mit offenem Markt. Die falsche
  Buchung steht danach in `journal/modell-indizes/storniert.jsonl`.
