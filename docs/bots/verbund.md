# Verbund-Bot

- Kirons Auftrag vom 23.12.2026, 22:42 bis 22:46 UTC: alle Strategien verbunden auf Demo, sofort und nicht erst nach der Zählung im
  Juli ("wie so einen riesen Strategien und Trading-Monster [...] was da alle möglichen Strategien dann applied und auch schon irgendwie
  logisch verbunden hat"). Der vierte Kopierer in `suche/buendel_bot.py`, Regeln `suche/VORAB_verbund_bot.yaml`, Einsatz
  `suche/verbund.py`, im Schritt `buendel` des 15-Minuten-Laufs nach `v1-regelmaessig`, mit derselben Anmeldung.
- Er erfindet kein Signal. Er kopiert 19 Bots auf Account 3, den er mit anderen Kopierern teilt (`python -m suche.mitnutzer`). Kauf oder Verkauf,
  Stop, Ziel und Ausstieg sind die der Quelle. Kein Mitglied ändert sich. Nicht dabei sind `krypto-bollinger`, `krypto-ausbruch4h`,
  `gold-ausbruch4h-vier`, `pine-k5`, `spaetmelder-short` und die drei Übungs-Bots auf Bitcoin und Ether (Gründe in der Regeldatei). Die zwei
  neuen Übungs-Bots auf Gold sind dabei, mit der halben Mitte in der Tabelle und zusammen als eine Wette.
- Einsatz: 1 % vom eigenen gedachten Kontostand (Start 500 €) mal ein Faktor von 0 bis 2. Seine Teile:
  - **zeit**, der Zeitplan. Er weiß aus alten Trades, wann ein Bot gut läuft (Uhrzeit, Wochentag, Trend oder seitwärts, ruhig oder
    unruhig, Tag vor einem großen US-Termin). 0 heißt Pause, sonst 0,5 bis 1,5. Die Tabelle steht fest in der Regeldatei.
  - **einspringen**: Pausieren andere Bots in allen ihren Märkten, bekommen die übrigen ihren Anteil, höchstens das 1,5-Fache.
  - **verstaerken**: plus 25 % je anderer Strategie derselben Gruppe, die in derselben Richtung offen ist, höchstens plus 50 %. Bots mit
    derselben `wette` zählen zusammen einmal.
  - **gegen**: Ein Trade gegen das offene Risiko seiner Gruppe bekommt mindestens den Grundeinsatz.
  - **welt**: Der Gold-Kompass des Weltchecks verschiebt um höchstens ein Viertel, nur vom 04. bis 29.01.2027 (Kirons Wahl "Vier Wochen
    zur Probe") und nur mit einer Zeile, deren Zeitraum gerade läuft. Er ist noch ungeprüft. Davor und danach steht die Richtung nur im
    Buch. Die Datei kommt vom Zweig `welt/kompass` (nur `kompass.json`, nie Code, nie `main`). Fehlt sie, rechnet der Bot ohne sie.
- Grenzen: Risiko je Gruppe 4 %, zusammen 8 %, Margin 50 % des gedachten Kontos, beim Broker bleiben 500 € frei. Halber Einsatz ab 15 %
  unter dem Höchststand, ab 40 % kopiert er nichts Neues mehr. Ein Mitglied mit 40 eigenen Trades und Gewinnfaktor unter 1,0 scheidet aus.
- V1 kopiert zum Teil dieselben Trades auf dasselbe Konto. Beide haben eigene Positionen, und keiner fasst die des anderen an
  (`nachbar_kopien`). Weil beide dasselbe freie Geld teilen, lässt V1 geschätzt 1 bis 3 Kopien im Monat mehr aus als allein.
- Seine Trades zählen in Prozent des gedachten Kontos, weil jeder anders viel einsetzt. `journal/verbund.json` zeigt unter `mit_und_ohne`
  das Ergebnis ohne jeden Teil. Das beurteilt keinen Teil, denn Pausen und an Grenzen gescheiterte Trades fehlen dort. Wer nachrechnet,
  beginnt bei den Journalen der Quellen. Auch mit und ohne Weltcheck nach dem 29.01.2027 ist kein Ergebnis (rund 57 Gold-Trades, Zufall
  ± 16 €). Pausierte Trades stehen mit der Deal-ID der Quelle in `journal/verbund/log.jsonl`.
- Übungs-Bot nach Regel 14 in `CLAUDE.md`, kein Beweis. In `journal/vergleich.json` steht er als Messung und wird nie "reif". Er zählt nicht
  in Gruppe oder Kombi und nicht in der versiegelten Zählung des Zeitplans ab dem 04.01.2027.
- Rückblick mit den 17 alten Bots (Auskunft, 5 Fassungen, an denselben Monaten ausgesucht, mit Kopier-Kosten): Mai 2025 bis Oktober 2026 werden aus 1.000 € mit
  gleichem Einsatz 2.136 €, mit Zeitplan 3.091 €, dazu Einspringen 3.393 €, dazu Verstärken 3.610 €, mit allem 3.628 €. Tiefster Rückgang
  36 %. Der Weltcheck war nicht dabei. Zwei Berichtigungen vom 24.12.2026: Mit den gemessenen statt den angenommenen Kopier-Kosten
  sind es rund 3.070 € und 39 %. Haben die Bots nur den halben Vorteil, schaltet die Notbremse im August 2025 bei rund 680 € ab (mit gleichem
  Einsatz bei 721 €), das ist kein Ergebnis nach 18 Monaten. Ohne Bremse wären es 1.471 € und 1.033 €. Der Vorsprung des Zeitplans kommt
  im Rückblick allein von der Groß-Box.
- Nach der Notbremse bleibt der Bot aus. Ein Neustart kommt nur als neue Regel mit kleinerem Einsatz und neuer Zählung.
- Nach den ersten Kopien prüfen, ob die Tageskerzen von Capital.com zur gelernten Marktlage passen (`lage` in `journal/verbund/state.json`
  gegen die Kurse im Projektordner). Zu welcher Uhrzeit sie beginnen, war vor dem Start nicht bekannt, `verbund.lage` kann 0 Uhr und 21 bis
  23 Uhr UTC.
