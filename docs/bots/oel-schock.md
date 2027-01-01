# Öl nach einem Kriegsschock

- `suche/oel_schock_bot.py`, Regeln `suche/VORAB_oel_schock_tagesseite.yaml`, Journal `journal/oel-schock/`. Eigener Schritt im 15-Minuten-Lauf
  nach den fünf Übungs-Bots. Kirons Worte vom 25.12.2026 07:24 UTC: Bots direkt mit dem Welt-Checker verbinden, "sodass, wenn bestimmte News
  kommen, das dann gekauft wird", nur bei seltenen, großen Nachrichten und mit Geduld.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi, rückt nie als Ersatz
  nach und steigt nur allein auf. Mit rund 12 Trades im Jahr dauern 40 Trades für ein Urteil über drei Jahre, und er endet vorher. Er ist zum
  Lernen da und kommt nicht zu echtem Geld.
- **Zweite Fassung ab dem 11.01.2027** (versiegelt am 01.01.2027, vor dem ersten Trade): Die Nachrichten-Dateien der ersten Fassung
  (`suche/VORAB_oel_schock.yaml`) enden am 10.01.2027. Gelesen wird ab dann die Tageschronik der englischen Wikipedia, dieselbe Quelle wie im
  Rückblick. Der Trade selbst ist gleich geblieben. Die Zählung beginnt am 11.01. neu (`fassung_ab` in der Karte), nur die Verlustgrenze von
  minus 4 R zählt Trades der ersten Fassung mit. Die Chronik ist dünner als eine Suche, dafür kommt jeden Tag ein Eintrag.
- **Wer die Nachrichten liest:** nicht der Bot, sondern der Welt-Checker, jeden Werktag gegen 8:17 Uhr Berlin, bevor er Kurse sieht. Er
  nennt nur, was geschah und wo. Ein Angriff mit einem großen Ölland, ein gesperrter Seeweg, eine getroffene Ölanlage oder getroffene
  Tanker. Das Programm im Projektordner `welt-schock/` rechnet aus seinem Buch, ob es dasselbe am selben Ort 30 Tage lang nicht gab. Ein
  neues Ereignis braucht zwei geöffnete Quellen. Die Lesevorschrift ist eingefroren, ihre Prüfsumme steht in der Regeldatei.
- **Der Weg zum Bot:** eine kleine Datei `schock.json` auf dem Zweig `welt/schock` dieses Repos, nur Zeit, Stufe und Ort. Der Workflow liest
  sie mit `git show`, er führt nichts daraus aus. Fehlt sie, kauft der Bot nichts.
- **Trade:** Kauf von US-Öl zur Eröffnung der New Yorker Börse am selben Tag (9:30 Uhr dort), Stop zwei übliche Tagesspannen darunter, kein
  Ziel, raus zum Schluss des fünften Handelstags. 10 € Risiko, wegen der kleinsten Größe des Brokers höchstens 20 €. Höchstens ein Trade.
- **Schluss für immer** bei minus 4 R (rund 40 €), nach 20 Trades ohne Vorteil gegen einfaches Öl-Kaufen, oder am 01.12.2028.
- **Konto "US500"**, geteilt mit den Übungs-Bots und den Index-Bots. Öl handelt dort sonst niemand.
- **Rückblick 2024 bis 2026** (einmal gerechnet, `suche/VORAB_oel_schock_rueckblick.yaml`): 36 Trades, Gewinnfaktor 1,25, plus 33 € bei 10 €
  Risiko. 2024 minus 18, 2025 plus 12, 2026 plus 39 €. 2018 bis 2023 kamen 29 Trades auf plus 75 €.
- **Schwächen:** Der Vorteil der Nachricht selbst ist fast null. Öl an den 20 Tagen davor und danach zu kaufen brachte fast dasselbe,
  der Überschuss sind 4 €. Ohne die zwei besten Trades sind es minus 12 €. 23 der 36 Trades liegen im Kriegsjahr 2026. Es ist die 19.
  gerechnete Fassung zu großen Nachrichten, und eine erste Lesevorschrift war nicht wiederholbar und wurde verworfen
  (`suche/ergebnis_nachrichten_ereignisse.md`).
- **Alarm:** Kommt der Bot trotz Meldung nicht zum Kauf, steht "Kriegsschock verpasst" im Status, die Wache meldet es nach drei Stunden. Fehlt
  die Datei des Welt-Checkers länger als einen Tag, meldet sie es auch.
- **Prüfen:** `tests/test_oel_schock_bot.py`, `tests/test_oel_schock_rueckblick.py`, für die Seite des Welt-Checkers `welt-schock/test_schock.py`
  im Projektordner.
