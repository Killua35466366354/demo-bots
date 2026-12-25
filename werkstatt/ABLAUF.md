# Was die KI jeden Monat tut

Am 5. des Monats, einen Tag nach der Zählung des Schatten-Labors. Dann liegen die neuen Kerzen in `strategie-suche/daten/monate/`. Der Lauf
rechnet nur. Er sendet keine Order, ändert keinen laufenden Bot und merged nichts. Regeln: `suche/VORAB_werkstatt.yaml`.

1. **Repo holen**, dann `python -m werkstatt.speicher --kerzen <Ordner der neuen Capital-Kerzen>`. Der Ordner ist das Artefakt `schatten-kerzen` aus
   dem privaten Repo, entpackt. Die großen Ereignisse des Monats in höchstens zehn Zeilen nach `strategie-ki/live/nachrichten/<Monat>.md` schreiben
   (aus Weltblatt und Wochenplan, keine eigene Suche). Danach nur `strategie-ki/live/lage.md` lesen, nie die Rohdaten.
2. **Zählen**: `python -m werkstatt.monat <letzter Tag des Vormonats>`. Der Bericht liegt in `strategie-ki/berichte/`.
3. **Anpassen**, nur wenn der Bericht "anpassen oder aus" sagt und die Idee noch eine Runde hat: `python -m werkstatt.pruefstand <Idee> --anpassen`,
   eine Änderung wählen, mit einem Satz warum ins Buch (`anpassung`), neu einfrieren. Sonst `aus` und ein Eintrag im Verworfen-Archiv.
4. **Höchstens drei neue Ideen.** Quellen, in dieser Reihenfolge: ein neues Ereignis aus der Lage, eine Schwäche der laufenden Bots, eine Lehre aus dem
   Archiv, eine Frage von Kiron. Vor jeder Idee das Archiv (`strategie-katalog/verworfen/verworfen.json`) und das Buch nach demselben Gedanken
   durchsuchen. Idee als YAML nach `strategie-ki/ideen/`, ins Buch mit Prüfsumme, dann erst `python -m werkstatt.pruefstand`.
5. **Stufe 2** für jede Idee, die weiterkommt: die fünf Fragen aus der Regeldatei beantworten, in zehn Zeilen, ins Buch (`verstaendnis`).
6. **Stufe 3**: Ist eine Idee so weit und in der Woche noch kein neuer Übungs-Bot dran, mit dem Bot-Rat den Platz klären und einen Pull Request mit eigener
   Regeldatei öffnen. Höchstens einer im Monat.
7. **Kiron** bekommt nur eine Nachricht, wenn er etwas mergen soll oder wenn ein Urteil fiel. Sonst bleibt der Bericht im Ordner.

Einmal im Jahr, Ende Dezember: neuen Jahrgang wählen und einfrieren (`python -m werkstatt.jahrgang waehlen`), den alten auswerten.
