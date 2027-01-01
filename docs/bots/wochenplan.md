# Wochenplan

- Kirons Auftrag vom 25.12.2026. 13:01 UTC: der News-Checker soll die Strategien "immer in Wochen Abständen" anpassen, mit Prüfungen "in Tages- oder halt ein, 2
  Tage Abständen". 13:05 UTC: "wenn etwas Starkes kommt, dass man das dann so stark wie möglich mitnehmen kann und alle anderen Verluste einfach nur minimiert
  werden". Derselbe Code wie die anderen Kopierer (`suche/buendel_bot.py`), Stufen und Zählung in `suche/wochenplan.py`, Regeln
  `suche/VORAB_wochenplan_bot.yaml`. Erste Kopie ab Sonntag, 03.01.2027, 18 Uhr Berliner Zeit.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi und steigt nur allein auf.
- **Was er macht:** Er kopiert 15 Demo-Bots mit 1 % vom eigenen gedachten Kontostand (Start 500 €, also 5 € je Trade). Der Plan der Woche sagt je Gruppe (Gold,
  US-Aktien, Europa und Asien, Yen) und je Richtung, ob ein Trade den halben, vollen oder 1,5-fachen Einsatz bekommt. Stop, Ziel und Ausstieg wie die Quelle. Die 15
  Bots selbst handeln unverändert weiter.
- **Wer den Plan macht:** Claude als News-Checker, jeden Sonntagabend, mit Kontrolle am Dienstag und Donnerstag früh. Das Programm liegt im Projektordner `wochen-system/`,
  die Vorschrift `LESEVORSCHRIFT.md` ist eingefroren, ihre Prüfsumme steht in der Regeldatei. Claude ändert damit jede Woche den Einsatz von Spielgeld, aber nur
  im Rahmen der Regeldatei, die Kiron gemergt hat.
- **Gründe, die zusammenpassen müssen:** eine geprüfte Nachricht (Pflicht), der Trend, das Umfeld (verwandte Märkte) und die Unruhe. Drei von vier, für den 1,5-fachen
  Einsatz muss der Trend dabei sein. Dazu müssen zwei von drei Lesern, die einander nicht sehen, dasselbe sagen. Alles außer der Nachricht rechnet das Programm selbst.
- **Der Weg zum Bot:** eine kleine Datei `woche.json` auf dem Zweig `welt/woche` dieses Repos, nur Nummer, Gruppe, Seite, Stufe, Arten der Gründe und Zahl der Leser. Der
  Workflow liest sie mit `git show`, er führt nichts daraus aus. Der Bot prüft jede Zeile gegen die Regeldatei. Ein Fehler, und die ganze Fassung zählt nicht.
- **Grenzen:** höchstens vier Entscheidungen je Woche (zwei stark, zwei schwach), höchstens vier volle Einsätze offen je Gruppe und Richtung (am Anfang 20 €). Eine
  Fassung gilt 96 Stunden und nie über Freitagabend hinaus. Ohne Plan läuft alles mit vollem Einsatz. Null Einsatz gibt es nicht, und ein Plan schließt nie einen offenen
  Trade. Liegt der Plan 12 R (rund 60 €) hinter dem vollen Einsatz, gilt für immer der volle Einsatz.
- **Nichts rückwirkend:** Ein Trade bekommt die Fassung, die der Bot kannte, als die Quelle eröffnete. In einer Woche darf eine Entscheidung nur enden oder neu dazukommen, nie
  sich ändern. Jede Fassung steht mit Uhrzeit und Prüfsumme in `journal/wochenplan/log.jsonl` (`Plan gesehen`, `Plan abgelehnt`).
- **Zählung:** jeder Trade der 15 Bots mit dem R der Quelle, auch ohne Kopie (Ereignis `gezählt`). Die Hauptzahl `verteilung_r` in `journal/wochenplan.json` unter `plan` misst nur,
  ob das Mehr an der richtigen Stelle saß. Wer überall mehr einsetzt, bekommt dafür nichts gutgeschrieben.
- **Urteil:** nur zwei feste Blicke, nach 26 Wochen (05.07.2027) und nach 52 Wochen (03.01.2028). Davor sind alle Zahlen Zwischenstände.
- **Was zu erwarten ist:** Liegt der Plan in 60 von 100 Fällen richtig, bringt er rund 24 € im Monat bei 5 € je Trade, bei 50 von 100 nichts. Ob er das kann, zeigt kein Rückblick,
  denn das Modell kennt alte Nachrichten schon. Kein öffentliches System hat bisher live bewiesen, dass so etwas nach Kosten Geld verdient.
- **Neue Strategien je Woche** wählt der News-Checker nur auf dem Papier, aus dem Baukasten `suche/wochen_regeln.py`. 12 Fassungen im Rückblick waren alle im Minus
  (`suche/IDEEN.md`). Gehandelt wird so etwas erst mit eigener Regeldatei und Kirons Merge.
- **Konto "Account 3"**, geteilt mit `v1-regelmaessig`, `verbund`, `gold-karte`, `mit-nachricht` und `krypto-bollinger`. Er läuft im Schritt `buendel`.
