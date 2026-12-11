# Weiß das Vorhersage-Modell Indizes mehr als "jeden Tag kaufen"? Ergebnis (11.12.2026)

Versiegelt 08:13 UTC im Projektordner `bot-rat/2026-12-11-modell/` (VORAB_modell_wissen.yaml sha256 696135ab4e0f…,
modell_wissen.py 5537cdd73875… nach zwei Nachträgen vor jedem Ergebnis, protokoll.md). Bild modell_wissen.png liegt dort.

Ja, seit 2024. An den Tagen, an denen das Modell kauft, lief Kaufen klar besser als an allen anderen Tagen (p 0,0011).
In den Jahren 2018 bis 2023 war das nicht so (p 0,45).

Mit 5 € Risiko je Trade auf 1.000 € von Januar 2024 bis Oktober 2026:

| Kaufen ... | Trades | Gewinnfaktor | Summe R | Euro auf 1.000 € |
|---|---|---|---|---|
| an den Tagen des Modells | 1.858 | 1,21 | +46,4 | 1.232 € |
| an allen anderen Tagen | 1.795 | 0,94 | -13,1 | 935 € |
| an jedem Tag | 3.653 | 1,07 | +33,3 | 1.167 € (0,49 % pro Monat) |
| die Trades des Modells wie der Bot | 1.874 | 1,21 | +45,7 | 1.229 € (0,67 % pro Monat) |

Bild: modell_wissen.png in diesem Ordner. In allen fünf Märkten waren die Tage des Modells besser (US100 +15,2 R gegen
-5,4 R, FTSE +13,2 gegen -1,4, US500 +10,0 gegen -1,5, Nikkei +5,6 gegen -5,8, DAX +2,4 gegen +1,0).

## Was geprüft wurde

Regel versiegelt am 11.12.2026 um 08:13 UTC (VORAB_modell_wissen.yaml, sha256 696135ab…, Rechner modell_wissen.py,
letzte Prüfsumme in protokoll.md). Je Markt und Handelstag ein Kauf mit Einstieg, Stop und Ausstieg wie das Modell.
Verglichen wurde das mittlere R an den Kauf-Tagen des Modells mit dem an allen anderen Tagen. Zufall: Labels innerhalb
von Markt und Jahr vertauscht, 10.000 Läufe. Die Gegenprobe traf alle 1.874 Trades der großen Runde einzeln. Zwei
Rechenfehler hielten den Lauf vorher an der Gegenprobe an. Beide sind in protokoll.md beschrieben, bevor eine Prüfgröße
zu sehen war.

## Was das heißt

- Das Modell hat seit 2024 echtes Wissen über gute Kauftage, aber wenig. Ein Trade bringt im Schnitt +0,024 R. Mit
  5 € je R sind das 0,67 % pro Monat. Für Kirons Hoffnungslinie von 10 bis 20 % im Monat ist das ein kleiner Baustein.
- Vor 2024 wusste es nichts (Auskunft 2018 bis 2023: Kauf-Tage des Modells -23,8 R, andere Tage -2,4 R).
- Folge laut Regeldatei: Die Gewichte für 2027 werden im Januar gebaut (neue Regeldatei, PR). Ohne sie öffnet der Bot ab
  01.01.2027 nichts mehr. Wie sie gebaut werden, sagt die zweite Prüfung (bot-rat/2026-12-11-modell-vorvortag/).
