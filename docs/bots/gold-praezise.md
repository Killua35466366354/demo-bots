# Gold-Staffel, genauere Einstiege

- `suche/gold_praezise_bot.py`, Regeln `suche/VORAB_gold_praezise.yaml`, Journal `journal/gold-praezise/`. Eigener Schritt im
  15-Minuten-Lauf direkt nach der Groß-Box. Kirons Wort vom 25.12.2026 07:28 UTC: Gewinne früher mitnehmen, mehr und genauere Einstiege,
  vom Weltcheck führen lassen, "und dann tu es einfach so mal probieren, ansonsten lass den raus".
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi, rückt nie als
  Ersatz nach und steigt nur allein auf (100 Trades, 61 Tage, Gewinnfaktor 1,3 an den Prüftagen, dazu alle anderen Hürden).
- **Er löst die alte Gold-Staffel ab** (`gold-staffel`). Sie öffnet seit demselben PR nichts Neues mehr (`NEUE_EINSTIEGE = False` in
  `suche/gold_staffel_bot.py`), ein offener Trade läuft nach seinen Regeln zu Ende. In der festen Gruppe aller Bots zählen ihre Trades weiter.
- **Signal:** Jeder neue Trade der Groß-Box (`journal/gold-grossbox/state.json`), aber nur in Richtung des Tagestrends (letzter fertiger
  Tagesschluss über dem EMA 50 und EMA 50 gestiegen, gespiegelt), nie von 60 Minuten vor bis 30 Minuten nach Fed, US-Inflation und
  US-Arbeitsmarkt (`gold/v2/termine.yaml`) und immer nur ein Trade zur gleichen Zeit. Über jeden Trade der Groß-Box wird einmal entschieden.
- **Seit die Groß-Box selbst nur noch mit dem Tagestrend handelt** (`suche/VORAB_gold_grossbox_trend.yaml`, 25.12.2026), prüft dieser Bot den Trend doppelt. Seine
  Trades ändern sich dadurch nicht. Er unterscheidet sich nur noch durch den früheren Ausstieg, die Pause um die US-Termine und einen Trade zur gleichen Zeit.
- **Ausstieg:** Stop der Groß-Box, alles raus bei 1,5 R, oder sobald die Groß-Box ganz zu ist. Stop und Ziel liegen beim Broker.
- **Konto "Account 1"**, geteilt mit den drei Scalpern, `nachlegen`, Short nach Spätmeldung und dem Rest der alten Staffel. 5 € Risiko je Trade.
- **Neun Fassungen gerechnet** (Projektordner `bot-rat/2026-12-25-staffel/`), dies ist die beste. November 2024 bis Oktober 2026
  271 Trades, Gewinnfaktor 1,24, +30 R, 17 von 24 Monaten im Plus. Die alte Staffel kam in derselben Zeit auf 0,95 und -3 R. Geplant wird mit der
  Hälfte, rund 3 € im Monat.
- **Vor November 2024 verdiente diese Fassung nichts.** Nachgerechnet mit zwei verschiedenen Nachbauten der Groß-Box: 2016 bis 2019 -9 und -17 R,
  2020 bis 2023 -26 und -17 R, Januar bis Oktober 2024 -2 und +1 R. Der Gewinn kommt also nur aus dem starken Goldmarkt seit Ende 2024 und kann
  mit ihm enden (Projektordner `grok/strategie-vorschlaege-2026-12-25/`, Auskunft nach dem Versiegeln).
- **Schwächen:** Der Vorteil kommt fast nur vom Tagestrend (ohne ihn 1,15). Er macht dieselben Einstiege wie die Groß-Box und verliert darum
  meist mit ihr. Mit 30 Minuten Verspätung bleiben 1,08.
- **Weltcheck:** Rückwärts prüfbar ist nur die Pause um die US-Termine, sie half nicht und schadete nicht. Der Gold-Kompass zählt erst ab
  dem 04.01.2027, dieser Bot liest ihn nicht.
- **Prüfen:** `tests/test_gold_praezise_bot.py`.
- **Urteil:** Zwischencheck ab 15 Trades (unter 0,6), Urteil nach 40 Trades (ab 1,2 und im Plus, sonst Vorschlag an Kiron, ihn rauszunehmen).
  Die Trades der alten Staffel zählen nicht mit.
