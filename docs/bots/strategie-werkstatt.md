# Strategie-Werkstatt

Kirons Auftrag vom 25.12.2026 (19:02 bis 19:29 UTC): ein KI-System, das versteht, wie Regeln ausgesucht wurden, selbst Strategien für das nächste
Jahr sucht, weiterführt und anpasst, mit dem Wissen des ganzen Projekts. Der Rückblick hilft beim Finden und Verstehen, er ist nicht der Richter.
Die Werkstatt ist kein Bot. Sie sendet nie eine Order und ändert keinen laufenden Bot. Regeln: `suche/VORAB_werkstatt.yaml` (versiegelt).

## Drei Stufen

1. **Rückblick, gibt es die Strategie oder war es Glück?** Er schließt nur aus, was zu selten handelt, zu teuer ist oder seit 2022 oder 2024 im Minus
   liegt. Zwei Proben fragen nach Glück, Märkte ohne Vorteil und zufällige Einstiege.
2. **Verständnis.** Woher der Gewinn kommt, welche Nachrichten halfen oder schadeten, welchem laufenden Bot sie gleicht, echte Kosten der letzten
   fünf Monate, wie sie live laufen muss.
3. **Demo entscheidet**, nach 100, 200 und 400 neuen Trades, zusammen mit dem Vorwissen (`werkstatt/vertrauen.py`). Auf Demo kommt eine Idee nur über
   Regel 14 der CLAUDE.md, mit eigener Regeldatei und Kirons Merge. Ohne Platz auf Demo zählt sie ohne Geld.

## Warum so

Gemessen am 25.12.2026, alles im Projektordner `strategie-ki/` (`ERGEBNIS.md`):

- Zehn Arten, aus 9.864 mechanischen Fassungen die besten für das nächste Jahr zu wählen, je Jahr nur mit dem Wissen von damals. Keine bestand.
- Wer im Rückblick klar verlor, war im Jahr danach in 26 bis 39 von 100 Fällen im Plus. Wer bestand, in 53, wer knapp durchfiel, in 46 bis 48.
- Vom Gewinn durch Anpassen kam ein Zehntel an. Darum höchstens zwei Anpassungen je Idee, danach zählen nur neue Trades.
- Nach 100 Demo-Trades schafft auch eine Strategie ohne Vorteil in 23 von 100 Fällen einen Gewinnfaktor von 1,2. Darum zählen Rückblick und Demo zusammen.

## Teile

| Datei | Was |
|---|---|
| `werkstatt/ABLAUF.md` | was die KI jeden Monat tut, am 5. |
| `werkstatt/ideen.py`, `werkstatt/ideen/` | eine Idee als Text: Grund, Gegenzeichen, Markt, Regel, Bedingungen. Sie kann nicht in die Zukunft schauen |
| `werkstatt/pruefstand.py` | Stufe 1 und die Zahlen für Stufe 2, dazu `--anpassen` |
| `werkstatt/vertrauen.py` | Vorwissen und neue Trades zusammen, Urteil an den Prüfpunkten |
| `werkstatt/speicher.py` | Live-Speicher: Demo-Trades, echte Spannen, Stimmung. Fünf Monate genau, ältere je eine Zeile, gelöscht wird nichts |
| `werkstatt/bots.py` | dieselbe Rechnung für die laufenden Bots, nur Auskunft |
| `werkstatt/buch.py` | jede Idee und jede Rechnung, nur angehängt (`strategie-ki/buch.jsonl` im Projektordner) |
| `werkstatt/jahrgang.py`, `jahrgang_2027.json` | am 25.12.2026 eingefrorene Auswahl für 2027 nach vier Arten neben 200 Zufallswahlen, wird nur gezählt |
| `werkstatt/baukasten.py`, `rechnen.py` | rechnet Trades auf 5-Minuten-Kerzen mit allen Kosten |
| `werkstatt/auswahl.py`, `studie.py`, `studie_tor.py` | die Untersuchung der zehn Arten |

Numba macht die Rechnung schneller, sie läuft auch ohne. Nur die Art "gelernt" braucht scikit-learn, das nicht in `requirements.txt` steht, weil kein
Workflow die Werkstatt startet.

## Erste drei Ideen (25.12.2026)

| Idee | Ergebnis |
|---|---|
| `gemeinsam-los`, Schub auf mehreren Börsen am selben Tag | ausgeschlossen, ab 2024 Gewinnfaktor 0,71 bei 406 Trades |
| `yen-fuehrt`, Ausbruch bei Aktien, wenn der Yen mitmacht | ausgeschlossen, ab 2024 0,91 bei 369 Trades |
| `gold-gegen-dollar`, Goldausbruch, wenn der Dollar andersherum läuft | darf weiter, ab 2022 1,34 bei 142 Trades, Glück unklar. Der Grund hat sich nicht bestätigt, geht der Dollar mit, war es genauso gut. Zählt ohne Geld, bei rund 30 Trades im Jahr kommt der erste Prüfpunkt erst in gut drei Jahren |
