# Gold-Zonen-Bot

- `gold/zonen_bot.py`, Regeln `suche/VORAB_gold_zonen_bot.yaml` (versiegelt am 11.11.2026). Bruch mit Rollenwechsel an
  Zonen des 4-Std.-Charts auf Account 2 (der Mess-Bot dort ist seit dem 12.12.2026 beendet, seit dem 28.12.2026 handelt dort auch `us100-vorboerse`, nur US100). Der Test ist durchgefallen
  (`suche/ergebnis_gold_zonen.md`). Der Bot läuft als Vorwärtstest auf Kirons Wahl vom 11.11.2026, Urteil nach 40 Trades.
- Es liegt höchstens eine Limit-Order beim Broker. Account 2 hat kein Hedging, eine Order der Gegenrichtung könnte einen
  offenen Trade schließen. Das nie lockern.
- Die Rechnung (Zonen, wartende Orders, Ziel) kommt aus `suche/gold_zonen.py`, denselben Funktionen wie im Test.
  `tests/test_gold_zonen.py` prüft, dass Bot und Test dieselbe Order sehen.
- Ab dem 13.12.2026 zählt `suche/unruhe_gold_vorwaerts.py` auf seinen Trades und denen der Groß-Box nur mit, ob die
  Unruhe-Sperre (q über 1,25) sie verboten hätte (`suche/VORAB_unruhe_gold_vorwaerts.yaml`, Kirons "ja" vom
  12.12.2026). Der Bot ändert sich dadurch nicht. Erster Blick frühestens am 05.07.2027.
- Seit dem 21.12.2026 meldet sich der Bot im 5-Minuten-Lauf mit der Gold-Staffel zusammen an (`suche/gold_staffel_bot.py
  --zonen-danach`). Direkt nach dem 15-Minuten-Lauf nahm Capital.com einige Minuten keine neue Anmeldung an, und
  Gold-Zonen war dort die vierte. Er scheiterte seit dem 14.12.2026 in jedem dritten Lauf, gerade im ersten Lauf nach
  dem Schluss einer 4-Std.-Kerze. Läuft der Zonen-Bot im Staffel-Schritt nicht mit, meldet sich sein eigener Schritt
  wie bisher selbst an.
- Seit dem 22.12.2026 bucht er einen Schluss zum Markt nur mit Beleg (`suche/schluss.py`), wie die Groß-Box. Fehlt der
  Beleg, merkt er sich den Grund (`schliessen_versucht`). Der nächste Lauf schließt wieder oder liest den Schlusskurs aus
  der Kontoaktivität. Der Broker nennt solche Schlüsse USER, trotzdem zählt der Grund des Bots.
- Seit dem 01.01.2027 wartet er, wenn seine Order beim Broker weg ist, der Kurs an der Linie war und die Kontoaktivität
  noch keinen Schluss zeigt (`weg_seit` in `state.json`). Der Broker zeigt einen Schluss manchmal erst nach Minuten. Der
  Bot sucht bis zu einer Stunde weiter und legt so lange keine neue Order. Findet er nur die Füllung, zählt nach der
  Stunde der Stop (`exit_geschaetzt`). Vorher hätte er einen solchen Trade nie gebucht.
  Vorgekommen ist das bis dahin nicht.
