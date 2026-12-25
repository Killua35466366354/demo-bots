# US100 vor dem Börsenstart

- `suche/us100_vorboerse_bot.py`, Regeln `suche/VORAB_us100_vorboerse.yaml`, Journal `journal/us100-vorboerse/`. Eigener Schritt weit vorn im
  15-Minuten-Lauf, erster Handelstag 11.01.2027. Kirons Worte vom 25.12.2026: nur noch Märkte mit kleinen Handelskosten, und mit denen
  weiterarbeiten. Der US100 ist der billigste.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi, rückt nie als Ersatz nach
  und steigt nur allein auf (100 Trades, Gewinnfaktor 1,3).
- **Trade:** Um 9:16 Uhr New York (in Berlin meist 15:16 Uhr) legt er zwei Stop-Orders an das höchste Hoch und das tiefste Tief seit 8:30 Uhr. Der
  erste Ausbruch zählt, der Stop liegt am anderen Ende, kein Ziel, Schluss um 16 Uhr. 5 € Risiko, nur an ganzen Börsentagen.
- **Nur ein Lauf am Tag kann die Orders legen** (Fenster 9:15 bis 9:29 Uhr). Lehnt der Broker ab, versucht derselbe Lauf es einmal neu mit mehr
  Abstand. Danach läuft der Bot dem Kurs nie hinterher, denn fünf Minuten nach dem Börsenstart ist der Vorteil weg. Im Status steht dann
  "verpasst, kein Lauf konnte ...", und die Wache meldet es.
- **Zweite Order:** Löst sie zwischen zwei Läufen auch aus, schließt der Bot diese Position im nächsten Lauf (Grund "zweite Order"). Account 2 hat
  kein Hedging, darum kann der Broker mit ihr auch die erste Position schließen (Grund "Gegenorder"). Beides sind volle Verluste nach der
  Regel und nie ein Schluss von Hand.
- **Wozu er da ist:** Er misst, wie viele Punkte schlechter der Broker ausführt als bestellt (`rutschen_ein` und `rutschen_stop` je Trade,
  `rutschen_punkte` in der Karte). Im Rückblick ist das mit einem Punkt nur geschätzt. Bei drei Punkten bleibt gut die Hälfte des Vorteils, bei rund
  sechs nichts. Über vier Punkten im Mittel nach 30 Trades macht der Bot von selbst Pause.
- **Rückblick** (der ganze Bot gegen einen nachgestellten Broker, `python -m suche.us100_vorboerse_probe 2024-01-01 2026-11-01`): 2024 bis 10/2026
  760 Trades, Gewinnfaktor 1,18, plus 475 € bei 5 € Risiko, jedes der drei Jahre im Plus. 2022/23 plus 264 €, 2015 bis 2018 plus 471 €. Erwartet
  wird die Hälfte, rund 7 € im Monat.
- **Schwächen:** Bester von 21 Märkten nach rund 1.100 Fassungen je Markt. Um ganze Wochen verschoben ist jeder sechste Zufallslauf mindestens so gut.
  Ohne die zehn besten Trades sind es minus 63 €. Der größte Rückgang waren 194 €. Nur drei von zehn Trades gewinnen.
- **Urteil:** erst das Rutschen nach 30 Trades, dann nach 40 Trades nur ein grober Check (Gewinnfaktor unter 0,6) und nach 100 Trades Gewinnfaktor
  ab 1,0. Weil er selten und dann viel gewinnt, sagen 40 Trades bei ihm fast nichts.
- **Konto:** Account 2 neben `gold-zonen`, das nur Gold handelt.
- **Prüfen:** `tests/test_us100_vorboerse_bot.py`. Alle Zahlen und das Rechenprogramm liegen im Projektordner `bot-rat/2026-12-25-us100-vorboerse/`.
