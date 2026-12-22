# Was 100 Demo-Trades beweisen

Rechnung vom 22.12.2026, nur Auskunft. Sie ändert keine Hürde und keinen Bot. Anlass war Vorschlag VK-05 des
Verbesserungs-Komitees: Auf der Karte für echtes Geld soll stehen, wie viel das Bestehen beweist.

**Ergebnis in einem Satz:** Ein Bot ganz ohne Vorteil schafft die Hürde bei genau 100 Trades in etwa 17 von 100 Fällen,
und wenn nach jedem weiteren Trade neu geprüft wird, bis 200 Trades in etwa 32 von 100.

## So gerechnet

Aus den Rückblick-Trades der 21 Bots (`suche/VORAB_angehensweisen.yaml`, alle Jahre, 23.864 Trades, Streuung 1,48 R)
werden 10.000 Mal zufällige Reihen gezogen. Vorher wird der Durchschnitt aller Trades auf null geschoben, das ist der Bot
ohne Vorteil. Der Bot mit kleinem Vorteil bekommt ein Zehntel der Streuung dazu, also 0,15 R je Trade oder 1,50 € bei 10 €
Risiko. Sein Gewinnfaktor liegt auf lange Sicht bei 1,40. Bestanden heißt wie in `suche/VORAB_gluecksrechnung.yaml`:
Gewinnfaktor ab 1,3, Summe über null und die neuere Hälfte ohne Verlust.

| Wann wird geprüft | Bot ohne Vorteil besteht | Bot mit kleinem Vorteil besteht |
|---|---|---|
| einmal nach 100 Trades | 17 von 100 | 53 von 100 |
| einmal nach 200 Trades | 10 von 100 | 60 von 100 |
| einmal nach 400 Trades | 5 von 100 | 68 von 100 |
| nach jedem Trade von 100 bis 200 | 32 von 100 | 81 von 100 |
| nach jedem Trade von 100 bis 400 | 36 von 100 | 90 von 100 |
| nur nach 100, 200 und 400 Trades | 23 von 100 | 82 von 100 |

Heute prüft `suche/vergleich.py` bei jedem Lauf neu, das ist fast "nach jedem Trade". Die Glücks-Zeile auf der Karte rechnet
aber mit einem einzigen Blick und ist darum zu freundlich. Bis 300 Trades nannte die Rechnung vom 10.12.2026 etwa 29 von
100, hier sind es 35, weil die Trades andere Formen haben.

**Was das für einen bestandenen Bot heißt.** Hätte vorher nur jeder zehnte Bot einen kleinen echten Vorteil, wären von
den bestandenen Bots nach 100 Trades etwa 26 von 100 echt und nach einem einzigen Blick bei 400 Trades etwa 61. Wird
ständig nachgesehen, bleiben es etwa 22, egal wie lange man wartet. Hätte vorher fast jeder dritte Bot einen Vorteil, wären
es 58 und 86. Wie viele Bots wirklich einen Vorteil haben, weiß niemand. Der Anteil ist eine Annahme.

## Grenzen

- Gezogene Trades haben keine Zeit. Die 61 Tage und die Grenze für den Rückgang zählen hier nicht. Die Chance für Glück ist
  darum eher etwas zu hoch.
- Verluste kommen in Wirklichkeit oft gemeinsam, in der Rechnung einzeln.
- Die Form der Trades stammt aus dem Rückblick, nicht vom Demokonto.

## Nachrechnen

`suche.beweiskraft.chance`, `chance_beim_nachsehen` und `beleg`, geprüft in `tests/test_beweiskraft.py`. Ein zweites,
eigenes Programm im Projektordner (`verbesserung/beweiskraft/hinschauen.py`) kommt auf dieselben Zahlen, höchstens einen
Punkt daneben.
