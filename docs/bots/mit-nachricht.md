# Mit der Nachricht

- Kirons Worte vom 25.12.2026 19:14 UTC: "versuche das Glück mitzunehmen und versuche vielleicht auch das Glück auf irgendeine Art und Weise zu verstehen". Derselbe Code wie
  die anderen Kopierer (`suche/buendel_bot.py`), die Entscheidung steht in `suche/mit_nachricht.py`, Regeln `suche/VORAB_mit_nachricht_bot.yaml`.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi und steigt nur allein auf.
- **Was er macht:** Er kopiert Trades von 15 Demo-Bots mit 5 €, aber nur, wenn die Quelle 65 Minuten bis 24 Stunden nach einem großen US-Termin (Fed-Entscheid, Inflation,
  Arbeitsmarkt) kauft oder verkauft und dabei in die Richtung geht, in die ihr Markt in der ersten Stunde nach dem Termin lief. Stop, Ziel und Ausstieg wie die Quelle.
  Die 15 Bots selbst handeln unverändert weiter.
- **Beispiel:** Die Inflation kommt um 14:30 Uhr Berliner Zeit. Um 15:30 Uhr steht Gold höher als kurz davor. Kauft die Groß-Box am Abend Gold, kopiert er den Trade.
  Verkauft sie Gold, lässt er ihn aus.
- **Grenzen:** höchstens vier Trades zugleich, die zwei Stücke der Groß-Box zählen als einer. Ab −100 € seit dem Start öffnet er nichts Neues mehr, zurück nur mit Kirons Wort.
  Er kennt auch den Standby.
- **Rückblick:** Das fertige Programm hat gegen einen erfundenen Broker nachgehandelt, eine getrennte Rechnung kommt auf etwas kleinere Zahlen. Januar 2024 bis Oktober 2026
  207 Trades, +81 R, Gewinnfaktor 2,1 (getrennt +73 R, 2,0). 2022 und 2023 +61 R, 2,4 (+57 R, 2,2), fast alles davon 2022. 2015 bis 2018 +9 R, 1,1 (+7 R, 1,1).
  Programme und Listen im Projektordner `verbesserung/nachricht-verstehen-2026-12-25/`.
- **Was dagegen spricht:** Vor der Rechnung stand eine Hürde, die strenger war als Regel 14. Der eigene Anteil sollte in allen drei Zeiträumen über null liegen, 2015 bis 2018 lag
  er bei −2 R. Die Hürde ist nicht geschafft und bleibt so stehen. Gebaut ist der Bot, weil das Urteil ab 2022 zählt, 2015 bis 2018 nur Vergleich ist und es Spielgeld ist.
  Rund 40 Fassungen wurden angesehen, und seit 2022 kamen 571 von 773 € aus zehn Terminen.
- **Warum es klappen könnte:** Dieselben Stunden ohne Nachricht brachten seit 2022 nichts, und von 100 erfundenen Kalendern war keiner so gut wie der echte. Direkt mit dem Kurs zu
  gehen bringt dagegen nichts, der Vorteil braucht den Einstieg eines Bots. 2015 bis 2018 fehlte er, wohl weil Zinsen und Inflation den Markt damals weniger bewegten.
- **Termine:** aus `gold/v2/termine.yaml`, die Liste des Gold-Bots. Läuft sie aus, kopiert er nichts mehr, `termine_bis` in seiner Karte sagt, wie weit sie reicht.
- **Konto "Account 3"**, geteilt mit `v1-regelmaessig`, `verbund`, `gold-karte`, `wochenplan` und `krypto-bollinger`. Er läuft als letzter im Schritt `buendel`, damit die anderen
  Vorrang haben. Ohne rund 2.000 € Spielgeld auf dem Konto fällt etwa jede achte Kopie weg.
- **Was zu erwarten ist:** rund sechs Trades und rund 6 € im Monat, das ist die Hälfte des Rückblicks. Bis zu 100 Trades dauert es rund 16 Monate. Dieselbe Regel zählt das
  Verbesserungs-Komitee seit dem 26.12.2026 auf den Trades der Quellen und schaut einmal nach 50.
- **Nicht noch einmal testen** auf denselben Jahren: andere Fenster, andere Mindestbewegung, mit dem Kurs gehen ohne Quelle (`suche/VERWORFEN.md`).
