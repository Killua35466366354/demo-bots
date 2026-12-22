# Chart-Muster-Runde, Nachprüfung vom 22.12.2026

Der Fehler ändert das Urteil nicht. Auch mit berichtigten Wendepunkten besteht keines der acht Chart-Muster, das Dreieck auf Tageskerzen
bleibt der einzige Kandidat und bleibt aus denselben Gründen kein Beleg.

**Der Fehler:** In `suche/chart_muster.py` konnte eine einzige breite Kerze Tief und Hoch zugleich als Wendepunkt setzen, obwohl niemand
weiß, was in ihr zuerst kam. Gezählt bis Ende 2023 (US100, Gold, EUR/USD, USD/JPY) betraf das 12 bis 22 % der Wendepunkte auf
4-Std.-Kerzen und 2 bis 23 % auf Tageskerzen. Aufgefallen ist es beim Ansehen eines Einstiegs der Zeitebenen-Runde im Chart.

**Die Nachprüfung:** Alles wie in der versiegelten `suche/VORAB_chart_muster.yaml`, nur mit den berichtigten Wendepunkten aus
`suche/zeitebenen.py`. Regeldatei `suche/VORAB_chart_muster_nachpruefung.yaml`, vorher versiegelt und committet, einmal gerechnet. Holm
über beide Blicke (19). Die drei Bild-Modelle benutzen keine Wendepunkte.

| Muster | Trades alt | Gewinnfaktor alt | Trades neu | Gewinnfaktor neu | 1,5-fache Kosten | Hälften | Zufall geschlagen | vor 2024 (Auskunft) | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| Doppeltop/-boden, 4 Std. | 1.307 | 0,88 | 1.341 | 0,89 | 0,83 | 0,88 / 0,89 | 72 % | 0,81 | durchgefallen |
| Doppeltop/-boden, Tag | 206 | 0,70 | 214 | 0,73 | 0,71 | 0,67 / 0,79 | 26 % | 0,75 | durchgefallen |
| Kopf-Schulter, 4 Std. | 224 | 0,88 | 244 | 0,88 | 0,82 | 1,11 / 0,69 | 60 % | 0,75 | durchgefallen |
| Dreieck, 4 Std. | 1.202 | 0,91 | 1.220 | 0,96 | 0,88 | 0,89 / 1,03 | 98 % | 0,82 | durchgefallen |
| Dreieck, Tag | 191 | 1,27 | 195 | 1,26 | 1,20 | 1,26 / 1,26 | 99 % | 0,77 | Kandidat |
| Fahne, 4 Std. | 162 | 0,74 | 180 | 0,79 | 0,76 | 0,77 / 0,82 | 46 % | 0,85 | durchgefallen |
| Umkehrkerze, 4 Std. | 2.772 | 0,76 | 2.818 | 0,75 | 0,63 | 0,72 / 0,78 | 37 % | 0,78 | durchgefallen |
| Umkehrkerze, Tag | 447 | 0,79 | 450 | 0,80 | 0,74 | 0,66 / 0,94 | 52 % | 0,92 | durchgefallen |

**Warum das Dreieck auf Tageskerzen weiter kein Beleg ist:** p 0,015 bei nötigen 0,003, z 2,38 statt 3. 2015 bis 2023 verlor dieselbe Regel
60 R (Gewinnfaktor 0,77). Aller Gewinn kommt aus Käufen (3,01), Verkäufe verloren (0,54). Ohne die fünf besten Trades bleiben 1,08.

Kein dritter Lauf mit anderen Wendepunkten.
