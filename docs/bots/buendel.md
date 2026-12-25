# Bündel ohne Gold und Gold-Bündel

- `suche/buendel_bot.py`, ein Code für zwei Bündel auf dem Konto "Vortag USDJPY", das sie mit dem ruhenden
  pine-hand teilen (der Kern-Bot Vortag GBP/USD dort ist seit dem 12.12.2026 beendet). Welches Bündel ein Lauf führt, sagt `--regel`. Die Kontonummer liest er
  nach dem Namen aus `journal/konten.json`.
  - `buendel9`: Kirons Wahl vom 20.11.2026 16:20 UTC "Ein Konto mit 9 Bots", erste Regel `suche/VORAB_buendel9_bot.yaml`
    (versiegelt am 20.11.2026, bleibt unverändert). Seit Kirons Wahl vom 26.11.2026 09:59 UTC "Zwei Bündel auf einem
    Konto" gilt `suche/VORAB_buendel9_ohne_gold.yaml`: Er kopiert nur noch die Rücksetzer US500 und US100, das
    Noise-Band Nasdaq, `scalp-de40`, `scalp-us100` und `welt-ausbruch4h`. Die drei Gold-Bots stehen dort unter
    `auslaufend`: Ihre offenen Kopien laufen zu Ende, neue bekommen sie nicht. Kontostand und Zählung laufen weiter,
    der Wechsel steht im Zustand unter `regeln` und `regel_seit`.
  - `gold-buendel`: Kirons Wunsch vom 26.11.2026 09:53 UTC, die Gold-Bots als eigenes Bündel zu trennen, Regeln
    `suche/VORAB_gold_buendel_bot.yaml` (versiegelt am 26.11.2026). Er kopiert `gold-cb`, `gold-zonen` und
    `gold-ausbruch4h` mit eigenen gedachten 700 €. Mit Groß-Box, `pine-k5` und Gold-Staffel bremste der Backtest bei
    30 % Rückgang, darum nur diese drei.
- Kein Bündel erfindet ein Signal. Die Deal-ID liest es aus der Datei des Mitglieds, Stop und Ziel beim Broker auf
  dessen Konto. Kauf oder Verkauf, Stop und Ziel wie die Quelle, eine eigene Richtungsregel gibt es nicht. 7 € Risiko
  auf ein gedachtes Konto von 700 €. Zieht die Quelle ihren Stop nach, gleicht es die Kopie an. Schließt die Quelle,
  schließt es die Kopie zum Markt.
- Nur Trades, die die Quelle vor höchstens 30 Minuten eröffnet hat. Jeder Trade bekommt höchstens eine Kopie auf dem
  Konto, auch über beide Bündel. Eine gescheiterte Order wird nie wiederholt. Jedes Bündel fasst nur seine eigenen
  Kopien an ihrer Deal-ID an, nie GBPUSD und nie eine Kopie des anderen Bündels (`fremde_kopien` aus dessen
  `state.json`).
- Konto-Wächter je Bündel: Margin aller Kopien höchstens 50 % des gedachten Kontostands, beim Broker bleiben danach
  mindestens 250 € frei (für Vortag GBP/USD). Liegt der gedachte Kontostand 30 % unter seinem Höchststand, kopiert es
  nichts Neues mehr, bis Kiron mit einer neuen Regeldatei entscheidet. Es schaltet den Hedging-Modus des Kontos ein,
  ohne Hedging höchstens eine Kopie je Markt, die Kopien des anderen Bündels zählen mit. Ein Mitglied mit 40
  Demo-Trades und Gewinnfaktor unter 1,2 (`journal/vergleich.json`) bekommt keine neuen Kopien mehr.
- Urteil wie jeder andere Bot nach `suche/VORAB_aufstieg_alle.yaml` (einzeln, in R der Kopien, alle Kopien in
  `journal/<bot>/trades.jsonl` seit dem Start). Keins steht in der festen Gruppe aller Bots, damit kein Trade doppelt
  zählt. Backtest (Auskunft, an denselben Monaten ausgesucht, 2026 mit eigenen 700 €): Bündel aus 9 Bots 9,2 %
  Rendite pro Monat, ohne Gold 5,5 % (84 % des Gewinns über zwei Jahre von den Scalpern, deren Test durchgefallen ist),
  Gold-Bündel 3,6 % (5 von 10 Monaten im Minus, 198 Käufe +109 R, 159 Verkäufe +9 R).
- Beim Gold-Bündel waren zwei Trade-Listen falsch (`gold-cb` ließ Trades mit großem Stop weg, `gold-zonen` hatte im Sommer die
  falsche Uhr). Mit der berichtigten Liste vom 23.12.2026 sind es 380 Trades, 30 € im Monat (4,3 % von 700 €) und 2026 17 € im
  Monat (2,5 %), 218 Käufe +94 R und 162 Verkäufe +8 R. 2026 verdiente `gold-cb` darin nichts mehr. Rechnet man die Kopien so
  spät wie live, bleibt 2026 kaum etwas übrig, diese Zahl ist aber wacklig.
- Der Rückblick der ersten Regel mit 9 Bots war ebenfalls zu gut. Richtig sind 64 € im Monat (9,1 % von 700 €) statt 76,50 €, und
  2026 57 € (8,1 %). Die alte Liste kannte bei den Scalpern den Stop-Abstand der einzelnen Trades nicht und schätzte ihre Margin.
  Mit dem echten Abstand lehnt der Wächter 6 von 1.025 Trades ab, weil ein sehr enger Stop viel Margin braucht. Darunter sind
  drei der besten Trades des DAX-Scalpers mit je +10 R. Das Bündel ohne Gold kommt damit über zwei Jahre auf 35 statt 42 € im
  Monat. Mit so späten Kopien der Scalper wie live sind es bei 9 Bots 47 € und ohne Gold 18 € im Monat (Projektordner
  `bot-rat/2026-12-23-buendel-neue-liste/`).
- Die 5,5 % sind zu gut (Messung des Verbesserungs-Komitees vom 22.12.2026, Projektordner
  `verbesserung/stopkosten/ERGEBNIS.md`). Der Rückblick ließ die Kopie zum Kurs der Quelle einsteigen. Live kommt die
  Kopie eines Scalpers rund 17 Minuten nach dem Plan. Nachgerechnet wird aus +121 R für die Scalper-Kopien +56 R (264
  Trades, 11/2024 bis 10/2026), für 2026 bleiben grob 20 € statt 38 € im Monat (knapp 3 % Rendite pro Monat). Bei den
  Gold-Kopien war gegen ihre Quelle kein Unterschied messbar. Der Satz steht auch im Vergleich (`NACHTRAG` in `suche/vergleich.py`). Neue
  Rückblicke mit Kopien rechnen die Verspätung mit.
- Beide laufen im 15-Minuten-Lauf nach den anderen Bots, erst `buendel9`, dann `gold-buendel`, danach `v1-wachsend`, `v1-regelmaessig`
  und `verbund`, alle im Schritt `buendel` mit einer Anmeldung (`main` mit mehreren `--regel`). Drei Anmeldungen kurz
  hintereinander rissen am 26.11.2026 14:19 UTC das Limit von Capital.com für `/session`. Ein Fehler in einem Kopierer
  hält die anderen nicht auf. Kopien der Scalper und der Gold-Zonen (5-Minuten-Lauf) kommen bis zu 15 Minuten später
  als die Quelle. Jedes schreibt nur `journal/<bot>/` und `journal/<bot>.json`.
- Bis zum 26.11.2026 merkte sich `buendel9` die Deal-ID der Order statt der Position (`deal_aus_bestaetigung`). Er fand
  keine seiner 7 Kopien unter seinen Positionen und buchte jede nach gut einer Stunde mit -1 R als "beim Broker zu",
  auch die noch offenen. Seitdem sucht er eine fehlende Kopie erst nach Markt, Richtung, Größe und Eröffnungszeit
  (`passende_position`). Eine als geschätzt gebuchte Kopie, die noch offen liegt, führt er wieder. Ihre falsche Buchung
  steht danach in `journal/buendel9/storniert.jsonl`. Im ersten Lauf danach (26.11.2026 10:03 UTC) waren es 4 Kopien.
- Der Schritt "Schlusskurse nachprüfen" (`suche/schluss_pruefen.py`) berichtigt einen falsch bestätigten Schlusskurs in
  `trades.jsonl`. Die Summen im Zustand (`summe_eur`, `summe_r`) rechnet er nicht um. Daran hängen die Bremse und der
  Einsatz von `v1-wachsend`, der Unterschied ist je Trade kleiner als ein Stop. Schließt ein Kopierer selbst und fehlt der
  Beleg, bucht er im nächsten Lauf weiter seinen eigenen Grund ("Quelle zu") und nicht USER, sonst zählte der Aufstieg
  den Trade als Ausstieg von Hand.
- Seit dem 24.12.2026 stehen `buendel9` und `gold-buendel` im Standby (`suche/standby.yaml`, Kirons Karte vom 23.12.2026, "Ja, ab 4.
  Januar"). Ihr Konto ist für die Probe des Bot-Kontos aus dem privaten Repo frei, sobald ihre letzten Kopien zu Ende sind. Im Standby
  kopieren sie nichts Neues, führen offene Kopien zu Ende und rühren auch den Hedging-Modus des Kontos nicht an. Trades aus dieser Zeit
  holen sie danach nicht nach. Beide bleiben auch nach der Probe im Standby (Kirons Worte vom 25.12.2026, `buendel9` 07:28 UTC,
  `gold-buendel` 09:10 UTC). Das Programm für das eine Bot-Konto kopiert dieselben Bots, zwei Bündel daneben zeigen nichts Neues. Der stündliche Abgleich meldet fremde
  Positionen auf diesem Konto so lange nicht (`RUHEN_ZUR_PROBE` in `suche/abgleich.py`).
