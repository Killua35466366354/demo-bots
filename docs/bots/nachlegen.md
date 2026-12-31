# Nachlegen beim Comeback

- Kirons Worte vom 25.12.2026. 17:28 UTC: nach einem Minus "nicht immer direkt umdrehst, sondern eventuell abschätzt, wann". 18:03 UTC: früher starten, vorher
  "erstmal ganz viel Demo-Research", auf Demo dann "direkt im vollen Ausmaß". Code `suche/nachlegen_bot.py`, Regeln `suche/VORAB_nachlegen_bot.yaml`.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`.** Die Regel dahinter (Z1) hat ihren versiegelten Test auf 14 Bots bestanden (`suche/ergebnis_umdrehen_wahl.md`). Dieser Bot
  ist eine engere Fassung davon und selbst nicht versiegelt getestet. Er zählt nie in Gruppe oder Kombi und steigt nur allein auf.
- **Was er macht:** Er schaut den Trades von sieben Demo-Bots zu (`gold-grossbox`, `gold-cb`, `gold-zonen`, `gold-ausbruch4h`, `tokio-usdjpy`, `scalp-de40`,
  `scalp-us100`). War ein Trade mindestens einen halben Stop-Abstand im Minus und schließt danach eine 5-Minuten-Kerze einen viertel Stop-Abstand im Plus, setzt er
  ein zweites Mal auf denselben Trade. Stop, Ziel und Ausstieg wie die Quelle. Die Quellen handeln unverändert weiter.
- **Einsatz:** 5 € vom eigenen Kaufkurs bis zum ersten Stop der Quelle, fest. Höchstens vier Trades zugleich, die zwei Stücke der Groß-Box zählen als einer.
- **Er legt nur nach, solange der erste Trade nicht wieder im Minus ist.** Bei einem Kauf liegt sein Kurs also über dem ersten Einstieg, bei einem Verkauf darunter. Der Satz
  "nie zu einem schlechteren Kurs als ihr erster Kauf" in der Regeldatei meint genau das.
- **Eine Entscheidung je Trade.** Ist das Comeback älter als 30 Minuten, der erste Trade schon wieder im Minus, der Markt zu oder schon vier offen, gibt es für
  diesen Trade keine Kopie mehr. Der Grund steht in `journal/nachlegen/log.jsonl` (`nicht kopiert`).
- **Konto "Account 1"**, geteilt mit den Scalpern, `gold-praezise` und `spaetmelder-short`. Ein Scalper öffnet nichts, solange auf seinem Markt eine fremde Position
  liegt. Darum kopiert der Bot dort nur den eigenen Trade des Scalpers und nie Index-Trades anderer Bots. `Account 4` ging nicht, dort wartet `gold-ausbruch4h`,
  solange fremdes Gold liegt.
- **Rückblick:** Das fertige Programm hat Januar 2024 bis Oktober 2026 gegen einen erfundenen Broker nachgehandelt: 491 Trades, +133 R nach Kosten und Gebühr über Nacht,
  Gewinnfaktor 1,73, größter Rückgang 18,6 R. 2022 und 2023 Gewinnfaktor 1,70, 2015 bis 2018 nur 1,17, dort war 2018 im Minus. Programme und Listen im Projektordner
  `verbesserung/nachlegen-bot-2026-12-25/`.
- **Was davon sein eigener Anteil ist:** Mit gleich viel mehr Einsatz auf alle Trades derselben Quellen wären es auch rund +100 R gewesen. Sein eigener Anteil ist rund
  33 R, das ist noch kein Beweis. Er kommt nur vom Gold (+54 R bei 299 Trades, 2022/23 +51 R, 2015 bis 2018 +54 R). Dollar/Yen, DAX und Nasdaq liegen zusammen 21 R unter
  ihren Quellen. Sie bleiben trotzdem dabei, Streichen nach dem Ergebnis wäre Nachbessern. An jedem Prüftag rechnet das Verbesserungs-Komitee den Vergleich mit den
  Demo-Trades nach, Gold und Rest getrennt.
- **Was die Demo zeigen kann:** Ausführung und Kosten. Den eigenen Anteil nicht, nach 100 Trades sind rund 7 R zu erwarten, und der Zufall streut um 15 R.
- **Start:** mit Kirons Merge, ohne festen Tag.
- **Pause:** Ab −25 R seit dem Start (125 €) öffnet er nichts Neues mehr, zurück nur mit Kirons Wort. Offene Trades laufen zu Ende. Er kennt auch den Standby.
- **Was zu erwarten ist:** rund 14 Trades und rund 10 € im Monat, das ist die Hälfte des Rückblicks. Bis zu 100 Trades dauert es gut sieben Monate.
- **Nicht noch einmal testen** auf denselben Jahren: andere Marken fürs Nachlegen, Umdrehen nach einem Verlust, früher aussteigen im Minus (`suche/VERWORFEN.md`).
