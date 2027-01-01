# Vorteils-Wächter (nur Anzeige)

- Kirons Worte vom 26.12.2026 08:36 UTC: ein System, das merkt, wenn Strategien "anfangen zu zufällig zu werden und ihre Profitabilität oder ihre
  Wahrscheinlichkeit verlieren", und "eine Art von Sicherheit", bevor man eine gefallene Strategie wieder nimmt. Code `suche/vorteil.py`, Regeln
  `suche/VORAB_vorteil.yaml` (versiegelt), Stand `journal/vorteil.md`. Er sendet keine Order, und kein Bot liest ihn.
- **Was er macht:** Er hält jeden Demo-Trade gegen den halben Vorteil aus dem Rückblick, denn halb so gut ist das, was wir erwarten. Was darunter bleibt, sammelt sich
  in der Fehlsumme, ein guter Lauf setzt sie höchstens auf null. Erreicht sie die Linie, steht beim Bot "lässt nach". 17 Bots haben eine Linie, dazu alle zusammen.
- **Was eine Marke bedeutet:** Der Bot handelt auf Demo weiter. Jede Karte für echtes Geld nennt die Marke, und das Verbesserungs-Komitee sucht in der nächsten Mittwochsrunde
  den Grund. Für echtes Geld gelten allein die Abschalt-Linien im privaten Repo.
- **Der Weg zurück:** mindestens 20 Trades seit der Marke, und die Hälfte der Linie ist wieder verdient. Verliert er noch einmal eine ganze Linie oder sind zwölf Monate um,
  bekommt Kiron eine Karte, ob der Bot endet.
- **Was er nicht kann:** schnell sein. Bei einem einzelnen Bot ohne Vorteil fällt es im ersten Jahr nur in rund 17 von 100 Fällen auf, nach zwei Jahren in 51. Bei allen Bots
  zusammen sind es 44 und 89 von 100. In rund 10 von 100 Fällen trifft im ersten Jahr auch ein Bot die Linie, der so gut ist wie erwartet.
- **Steht ein Bot still?** Der Bericht zeigt auch die Tage seit dem letzten Trade und daneben die längste Pause seit 2022 im Rückblick (`suche/vorteil_pausen.json`). Ist sie
  überschritten, steht oben "Handelt nicht, bitte das Programm prüfen". Der Alarm `bot-stumm` kennt nur bekannte Gründe, das hier fängt auch unbekannte. `welt-ausbruch4h` wäre
  so nach 24 Tagen aufgefallen, für seltene Bots wie Noise Long (237 Tage) ist es langsam.
- **Warum nicht "die letzten 20 Trades unter 1,0":** Das passiert im ersten Jahr 77 von 100 guten und 78 von 100 toten Bots. Und "wieder über 1,0 nach 20 Trades" schaffen
  79 von 100 guten und 78 von 100 toten. Zufall sieht in so kurzer Zeit genauso aus.
- **Neue Bots:** Wer einen Bot baut, rechnet beim Start seine Linie mit `python -m suche.vorteil linie <trades.csv>` (Spalten `bot`, `ein`, `r`, ab 2022, mindestens 40 Trades)
  und legt sie als `suche/VORAB_vorteil_<name>.yaml` mit Siegel ab. Die längste Pause aus derselben Ausgabe kommt in `suche/vorteil_pausen.json`. Kopierer brauchen beides nicht.
- **Nicht noch einmal testen:** Bots nach ihrem eigenen Ergebnis an- und ausschalten (`suche/VERWORFEN.md`, viermal durchgefallen und in Fenstern, Wochen und Monaten auch).
- Rechnung und Plan im Projektordner `verbesserung/nachlass-waechter-2026-12-31/`.
