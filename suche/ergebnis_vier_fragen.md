# Kirons vier Fragen als Ausstieg für Pine-K5, Ergebnis vom 23.12.2026

Keine der drei Fassungen hat bestanden. Aussteigen vor einem großen Termin war im Rückblick minimal besser als der Bot allein, das kann aber
Zufall sein. Aussteigen, wenn der Schub vorbei ist, und die Mischung aus allen vier Fragen waren schlechter als der Bot allein.

Auftrag von Kiron am 22.12.2026 23:45 UTC, wörtlich "kannst du versuchen zu verstehen, wie die 100 34 € oder 35 € da zusammengekommen sind.
Und dass du solche Trades auch nachmachen kannst, beziehungsweise diese Exits auch nachmachen kannst." Regeldatei
`suche/VORAB_vier_fragen.yaml`, Rechnung `suche/vier_fragen.py`. Versiegelt, committet und gepusht, bevor eine Fassung mit echten Kursen
gerechnet war. Einmal gerechnet. Ein zweites, getrennt geschriebenes Programm kommt auf dieselben Ausstiege und Summen.

## Was bei Kirons 7 Entscheidungen los war (Auskunft, 15 Trades, 12.11. bis 10.12.2026)

| Ausstieg (Berlin) | geschlossen | Kiron | Bot allein, geschätzt | was gerade war |
|---|---|---|---|---|
| Do 12.11. 15:18 | 2 Verkäufe | 50,93 € | 77 € | Der Nvidia-Chef trat 25 Minuten vorher zurück, Gold fiel 0,8 % in einer Stunde |
| Mo 16.11. 17:33 | 2 Verkäufe | 8,69 € | 6 € | Rede des Fed-Chefs in 27 Minuten, der Bot hatte davor gewarnt |
| Mi 18.11. 12:38 | 3 Verkäufe | 9,36 € | 8 € | Fed-Protokoll am Abend |
| Mi 18.11. 16:28 | 3 Verkäufe | 18,90 € | 35 € | Fed-Protokoll in dreieinhalb Stunden, Gold fiel 0,6 % in einer Stunde |
| Fr 20.11. 19:53 | 1 Verkauf | 11,35 € | 7 € | Börsen stürzten ab, drei Stunden bis zum Wochenende |
| Mi 09.12. 17:33 | 1 Kauf, 1 Verkauf | 8,32 € | 18 € | Zinsentscheid der Fed in zweieinhalb Stunden |
| Do 10.12. 17:03 | 2 Verkäufe | 27,67 € | 23 € | Gold fiel 0,8 % in einer Stunde, zwei Verlierer blieben offen |
| zusammen | 15 Trades | **135 €** | **rund 175 €** | |

- **Woher das Geld kam.** 14 der 15 Trades waren Verkäufe, elf davon im Abwärtsrutsch von Gold zwischen dem 12. und dem 20.11. Zwei
  Entscheidungen (12.11. und 10.12.) brachten 58 % der Summe. Die Einstiege kamen alle vom Bot.
- **Hand gegen Bot.** In 4 von 7 Fällen war Kirons Ausstieg besser, zusammen um rund 13 €. In 3 Fällen war der Bot besser, zusammen um rund
  52 €, weil Gold danach weiterlief. Die Spalte "Bot allein" ist auf 5-Minuten-Kerzen geschätzt und liegt je Trade im Mittel 0,45 R (rund 2 €)
  daneben.
- **Was die sieben gemeinsam haben.** Vor 5 von 7 Ausstiegen lag ein großer Termin oder das Wochenende in den nächsten acht Stunden. In 6 von 7
  Fällen war Gold in der Stunde davor kräftig in seine Richtung gelaufen. Der Gewinn selbst war nicht größer als in 140 anderen Momenten, in
  denen er nicht ausstieg. Sieben Fälle beweisen nichts, darum der Test auf Kursen davor.

## Test Januar 2024 bis Oktober 2026

Basis ist Pine-K5 ohne Hand mit 3.166 Trades, Gewinnfaktor 1,04 und +73,2 R. Zu jeder vollen Stunde von 8 bis 22 Uhr schaut die Regel aufs
Konto. "Genug" heißt mindestens 1,6 R offener Gewinn. Dazu kommt ein Grund.

| Fassung | Ausstiege | Gewinnfaktor | Unterschied zum Bot | Hälften | 2026 | 1,5-fache Kosten | echter Ablauf | p | Urteil |
|---|---|---|---|---|---|---|---|---|---|
| Termin oder Wochenende in 8 Stunden | 230 | 1,05 | +18,5 R | +13,6 / +4,9 | −0,8 | +17,5 | 108,5 statt 73,2 R | 0,28 | durchgefallen |
| Schub vorbei | 458 | 1,01 | −56,6 R | −58,6 / +2,0 | +15,1 | −47,7 | 20,3 R | 0,94 | durchgefallen |
| zwei von drei Gründen (Termin, Schub vorbei, schnell gestiegen) | 426 | 1,00 | −66,0 R | −38,8 / −27,2 | −11,6 | −57,0 | 24,8 R | 0,94 | durchgefallen |

- **In Euro.** Mit 5 € Risiko je Trade, wie der Bot handelt, verdiente er allein rund 366 € in 34 Monaten. Mit dem Ausstieg vor Terminen wären
  es rund 459 € gewesen, also knapp 3 € im Monat mehr. Mit allen vier Fragen zusammen blieben 36 €.
- **Warum es nicht reicht.** Alle drei Fassungen machen viele kleine Trades besser (zusammen +58 bis +71 R) und schneiden die besten 5 % der
  Trades ab (−51 bis −137 R). Genau das passierte auch bei Kirons größten Ausstiegen am 12.11. und 18.11.
- **Der Ausstieg vor Terminen** ist in beiden Hälften nicht schlechter als der Bot, 2026 bringt er nichts. In 28 von 100 erfundenen Goldwelten
  ohne jeden Vorteil sieht es genauso gut aus. Von 2015 bis 2023 wäre er 38,7 R schlechter gewesen (dort fehlen allerdings viele Termine).
- **Auskunft.** Eine Kerze später ausgestiegen ändert sich wenig (+23,2, −62,0 und −65,1 R). Die Kosten-Zahl von Pine-K5 ist 1,14, die Kosten sind
  also für sich schon hoch (VK-37).

Nicht noch einmal mit anderen Grenzen, Stunden oder Terminlisten rechnen. Was offen bleibt, ist der Teil, den alte Kurse nicht zeigen können,
Bauchgefühl und unerwartete Nachrichten. Den zählt ab dem 23.12.2026 das Aussteige-Buch vorwärts mit (`suche/VORAB_aussteige_buch.yaml`,
`suche/aussteige_buch.py`), ohne Order und ohne Eingriff in den Bot. Urteil nach 40 Phasen, etwa Ende März 2027.
