# Gold-Aufpasser (nur Papier)

- Kirons Auftrag vom 25.12.2026 19:14 UTC: erkennen, "wann der Goldmarkt sozusagen, nicht so viel sich bewegt" und "wann es halt unprofitabel wäre", mit einem
  Aufpasser, "'nen richtig guten, der verschiedene Strategien auch überprüft". Um 19:15 UTC dazu, die Phasen auch in Wochen anzusehen, wenn es etwas bringt.
- **Kein Bot.** Er sendet keine Order, hat kein Konto, und kein Bot liest, was er schreibt. Code `suche/gold_aufpasser.py`, Regeln
  `suche/VORAB_gold_aufpasser.yaml` (versiegelt), eigener Schritt im 15-Minuten-Lauf nach den Kopierern.
- **Was er macht:** Er bewertet jeden neuen Trade von Groß-Box, Gold-Bot C/B, Gold-Zonen und Gold 4-Std.-Ausbruch, bevor das Ergebnis feststeht. Erwartet er
  weniger als 0 R, warnt er. Danach zählt er mit 5 € Risiko je Trade, was die vier Bots gebracht haben, voll, halb bei Warnung, ganz aus bei Warnung und mit einem
  festen Einsatz mit gleichem Durchschnitt. Der letzte Vergleich ist der faire, denn weniger Gold senkt immer den Rückgang.
- **Woher das Urteil kommt:** 22 Lagen aus `journal/gold-karte/log.jsonl` (die Gold-Karte rechnet sie, hier werden sie nur gelesen) und fünf Zustände von Gold beim
  Einstieg. Richtung über 5 Tage und über 24 Stunden, eine Mitlauf-Strategie auf dem Papier, der Gold-VIX gegen die echte Schwankung und das Ergebnis der vier Bots in
  den letzten sieben Tagen. Alles wird auf die Einstiegszeit abgeschnitten, auch wenn der Lauf erst eine Viertelstunde später kommt. Jeden Sonntag um 22 Uhr UTC lernt
  er neu aus allen Trades, die davor zu waren.
- **Rückblick (Auskunft, ganzes Konto mit 16 Bots, 1.000 €, 01/2024 bis 10/2026):** 104 statt 103 € im Monat, üblicher Rückgang 245 statt 298 €, tiefster 271 statt
  326 €. Die 907 erlaubten Trades brachten 1.377 €, die 508 gewarnten kosteten 159 €.
- **Kein bestandener Test.** Die Fassung im versiegelten Urteil (jeden Monat gelernt, mit Nachlegen) kam auf p 0,031, nach Holm über drei 0,093. 2024 bis 2026 waren für
  die Gold-Karte schon gesehen. 2026 allein lag er falsch, da brachten die gewarnten Trades 165 € und die erlaubten 148 €.
- **Was nicht geht:** Einfache Ampeln aus Bewegung und Richtung waren in einem der alten Blöcke falsch herum. Feste Schritte von einer, zwei oder vier Wochen fielen
  durch, bei Gold und auf den anderen Märkten.
- **Unterschied zu `gold-karte`:** Die Gold-Karte ist ein handelnder Übungs-Bot, lernt jeden Monat und halbiert nur unter −0,15 R. Der Aufpasser nutzt dieselben
  Lagen, schaut dazu auf den Zustand von Gold, warnt öfter (rund jeder dritte Trade) und handelt nicht.
- **Dateien:** `journal/gold-aufpasser/stand.json` (Zustand in einem Satz, Zählung, Tageswerte) und `journal/gold-aufpasser/log.jsonl` (jede Bewertung mit Gründen).
  Feste Tabellen `suche/gold_aufpasser_trades.csv.gz` und `suche/gold_aufpasser_tage.csv.gz`, Prüfsummen in der Regeldatei.
- **Prüfblicke:** ab dem 17.07.2027 mit 80 gewarnten Trades und ab dem 15.01.2028 mit 160, das Programm rechnet sie selbst. Bestanden heißt nur ein Vorschlag an Kiron.
