# Gold-Karte

- Kirons Auftrag vom 25.12.2026 10:03 und 10:05 UTC: Muster in Nachrichten und Strategien suchen, "so spezifischer generell", und die Strategie "soll
  sich immer mit der Zeit und mit den News und allem drum und dran anpassen". Um 11:00 UTC dazu: den Goldfilter "ganz vorsichtig machen", er soll "die Profite am
  besten nicht so krass affecten". Derselbe Code wie die anderen Kopierer (`suche/buendel_bot.py`), Regeln `suche/VORAB_gold_karte_bot.yaml`, als
  im Schritt `buendel` des 15-Minuten-Laufs, mit derselben Anmeldung.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi und steigt nur allein auf
  (100 Trades, 61 Tage, Gewinnfaktor 1,3 an den Prüftagen, dazu alle anderen Hürden).
- **Was er macht:** Er kopiert alle Trades von Groß-Box, Gold-Bot C/B, Gold-Zonen und Gold 4-Std.-Ausbruch. Klar schlechte Trades bekommen nur den halben
  Einsatz. Stop, Ziel und Ausstieg wie die Quelle. Die vier Bots selbst handeln unverändert weiter.
- **Die Karte** (`suche/gold_karte.py`) sieht je Trade 22 Lagen, zum Beispiel Uhrzeit, Tagestrend, 4-Std.-Trend, Unruhe, Stop-Abstand, andere offene
  Gold-Trades und den Dollar. Am Monatsersten lernt sie neu aus allen Trades, die davor zu waren (Ridge, ein zwei Jahre alter Trade zählt halb).
  Klar schlecht heißt, sie erwartet weniger als −0,15 R nach Kosten. Im Rückblick war das rund jeder fünfte Trade.
- **Feste Tabellen:** `suche/gold_karte_trades.csv.gz` (Rückblick 2015 bis 10/2026 und die Demo-Trades bis zum Start) und
  `suche/gold_karte_tage.csv.gz` (Tageskerzen Gold, Euro, US500). Ihre Prüfsummen stehen in der Regeldatei, passt eine nicht, kopiert der Bot nichts. Danach
  kommen neue Trades aus `journal/gold-karte/log.jsonl` (Ereignis `Karte`) und neue Tage aus `karte_tage` in seiner `state.json` dazu.
- **Kurse beim Broker** liest er nur, wenn eine Quelle einen neuen Trade hat, dann sechs Abfragen. Fehlen Kerzen, steht `Karte nicht lesbar` im
  Log, die Wache meldet das, und der nächste Lauf fragt wieder, bis der Trade älter als 30 Minuten ist.
- **Einsatz:** 1 % des eigenen gedachten Kontostands je Trade, Start 500 €, also zuerst 5 €, bei klar schlechten 2,50 €. Im Rückblick standen bis zu 6 % zugleich
  im Risiko, also rund 30 €. Die Gebühr über Nacht bucht er selbst.
- **Zählung:** Beide Stücke der Groß-Box zählen als ein Trade, und ein Trade mit halbem Einsatz zählt mit der Hälfte seiner R (`gold_karte.je_trade`). In
  `trades.jsonl` steht das volle R je Kopie.
- **Rückblick 01/2024 bis 10/2026 (Auskunft):** 1.917 Trades, davon 395 halb, +229 statt +209 R, Gewinnfaktor 1,27 statt 1,22, tiefster Rückgang 74 statt 87 R. Aus
  500 € werden 2.703 € statt 2.015 €. In den 14 besten Wochen bleiben 93 % des Gewinns, in den 14 schlechtesten sinkt das Minus um 13 %.
- **Schwächen:** 2026 allein war er mit Karte schlechter (740 € statt 789 €), da verdienten die klar schlechten sogar. Er fällt in schlechten Zeiten fast so tief wie
  die vier Bots selbst, im Rückblick zwischendurch 54 %. Siebzehn Fassungen wurden gerechnet, und nur Gold zu nehmen wurde nach dem Ergebnis entschieden. Geplant sind
  rund 15 € im Monat. Die Rechnung liegt in den Projektordnern `bot-rat/2026-12-25-profil/` und `bot-rat/gold-karte/`.
- **Die strenge Fassung** ließ jeden Trade mit erwartetem Verlust weg. Sie sparte mehr Rückgang (37 statt 87 R), verlor aber ein Viertel der besten Wochen und fiel
  2026 weit zurück (+29 statt +68 R). Verworfen nach Kirons Wort.
- **Nachrichten sind nicht drin.** Nachrichten-Fassungen für Gold sind am 25.12.2026 durchgefallen. Den Gold-Stillstand erkennt die Karte auch nicht.
- **Konto "Account 3"**, geteilt mit `v1-regelmaessig`, `verbund`, `wochenplan`, `mit-nachricht`, `krypto-bollinger` und den letzten Kopien von `v1-wachsend`. Zwei Kopierer können dort denselben
  Trade kopieren, `nachbar_kopien` nennt jede fremde Kopie.
- **Urteil:** Zwischencheck ab 15 Trades (unter 0,6), Urteil nach 40 (ab 1,2 und im Plus). Dazu der eigentliche Vergleich: Sind 40 klar schlechte Trades zu und brachten sie
  der Quelle je Trade mindestens so viel wie die anderen, bringt die Karte nichts, und der Bot-Rat schlägt Kiron vor, den Bot zu stoppen. Die Zahlen stehen in
  `journal/gold-karte.json` unter `karte`.
