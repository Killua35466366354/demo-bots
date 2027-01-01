# Ideen und Strategien im Demo-Labor

Kirons Wunsch vom 05.11.2026, 10:17 UTC: Das öffentliche Repo testet alle Demo-Bots und Strategien. Was profitabel ist,
allein oder mehrere zusammen, kommt später ins private Repo und mit echtem Geld auf ein Konto. Alte Vorschläge von Kiron
und neue Ideen werden hier gesammelt, damit nichts verloren geht und nichts doppelt getestet wird.

So wird die Liste gepflegt:

- Jede neue Idee kommt unter "Offene Ideen". Gerechnet wird erst, wenn die Regel vorab in einer `suche/VORAB_*.yaml`
  steht und ihre Prüfsumme im Protokoll `journal/strategie-suche-protokoll.md`.
- Große Rechnungen laufen einmal als Workflow in diesem Repo oder lokal, nie täglich und nie als lange Claude-Sitzung.
- Das Ergebnis kommt in die Tabelle, auch wenn die Idee durchfällt. Gleiche Einträge in maschinenlesbarer Form stehen in
  den Projektdateien: `demo-check/ideen.jsonl` (alle Strategien) und `gold-bot/lernjournal/ideen.jsonl` (Gold).
- Kein Bot ändert seine Regeln selbst. Änderungen nur per PR, den Kiron merged.

Stand: 05.11.2026.

## 1. Was gerade live auf den Demokonten läuft

**Veraltet (Stand 05.11.2026), nur noch als Beleg.** Was heute läuft, steht in `journal/vergleich.md`, `python -m
suche.mitnutzer` und `docs/bots/README.md`.

| Strategie | Konto | Gruppe | Bewertung 2025-2026 (Gewinnfaktor, Euro mit 1.000 € bei 1 %) |
|---|---|---|---|
| Vortag EUR/USD | Account 4 | behalten | 1,67, +426 € |
| Vortag GBP/USD | "Vortag USDJPY" | behalten | 1,22, +165 € |
| Trend-Rücksetzer US500 | "US500" (Top 3 auf einem Konto) | behalten | 5,82, +55 € |
| Nasdaq Noise Long | "US500" (Top 3) | behalten | 3,54, +23 € |
| Trend-Rücksetzer US100 | "US500" (Top 3) | behalten | 1,91, +23 € |
| Gold C/B mit 1-ATR-Stop | Hauptkonto | verbessern | 1,17, +298 € (2026 allein 0,95) |
| Gold-Bot 2.0 | kein Konto, nur Schatten | | |
| TikTok-Box (stream_box), box_175, gross_klein_3, große Box (gross_box_kerze) und Gesamt-Linie alle_sieben | kein Konto, nur Schatten (`gold/tiktok_schatten.py`) | Schatten | alle ohne bestandenen Test, stream_box 11/2024-10/2026 0,96, box_175 (genauerer Nachbau, Faktor 1,75) 0,96, gross_klein_3 1,41 aber erst nach dem Ansehen gewählt, gross_box_kerze 1,21 (knapp durchgefallen, Kontrolle 2022-2024 0,96), alle_sieben (alle sieben Boxen zugleich, gross_box, box_1h und box_laufen nur als Teile) 1,03; Urteil nach 40 Schatten-Trades, bei alle_sieben frühestens nach 4 Wochen und 200 Trades (portfolio-manager `suche/VORAB_runde12b.yaml` bis `VORAB_runde12e.yaml`) |
| Brent-Öl | Account 1 | Labor | 1,49, +289 € (2025 allein -177 €) |
| Trend-Rücksetzer Dow | Account 5 | Labor | 1,48, +19 € |
| London-Stunde GBP/USD | Account 6 | Labor | 1,45, +59 € |
| Noise-Band USD/JPY | Account 7 | Labor | 1,39, +49 € |
| Vortag GBP/JPY | Account 3 | behalten | 1,45, +190 € (Test vom 05.11.2026, 2026 allein +0,5 €) |
| Vortag EUR/USD mit 1 x ATR | Account 2 | Mess-Bot | kein eigener Test: misst gegen Vortag EUR/USD, ob der breitere Stop das Rutschen besser verkraftet |
| Gold nur Long (Teil C) | Hauptkonto, nur gezählt | Mess-Zeile | die C-Trades des Gold-Bots, Urteil mit dem Gold-Bot Ende Januar 2027 |

Labor heißt: Vorwärtstest auf sonst leeren Demokonten nach Kirons Entscheidung vom 05.11.2026
(`suche/VORAB_labor.yaml`), getrennt vom Kern, nicht in der Kombi. Die Konten bekommen sie beim ersten Lauf nach dem
Merge. Account 3 bekam am 05.11. Vortag GBP/JPY, Account 2 bekommt der Mess-Bot (`suche/VORAB_messbots.yaml`, Kirons
Ja vom 05.11.2026 17:07 UTC). Für alle gilt seit 05.11. zusätzlich eine feste Frist von 6 Monaten
(`suche/VORAB_frist.yaml`), für die Vortag-Bots die Rutsch-Regel (`suche/VORAB_rutschen.yaml`). Der Vergleich aller
Bots steht nach jedem Lauf in `journal/vergleich.md`.

## 2. Kirons Vorschläge und was daraus wurde

### Gold

| Vorschlag | Stand | Quelle |
|---|---|---|
| Stop bei 1 x ATR | live seit 03.11.2026 | Gold-Lernjournal Idee 1 |
| Länger halten, Hebel/CFD, Markt- und News-Checker, Confluence-Stop, tägliches Selbstlernen | gerechnet bzw. umgesetzt | Gold-Lernjournal |
| Bei +50 raus, Teilgewinn, Break-even, weiter Stop mit Geduld, Nachkauf | durchgefallen | Gold-Lernjournal |
| Phasen, Wende, Megatrend-Schalter, immer im Markt (Flip) und umgekehrt, Verlierer umdrehen, Halten mit Take-Profit | durchgefallen | Gold-Lernjournal bis Idee 62, PR #156 |
| Tagesrichtung aus Vorhersagen (Welt-Lagebild) | durchgefallen, 0 von 6 | PR #140 |
| Signal-Box der TikTok-Live-Streams und TradingTop-Videos nachbauen, nur die letzten 2 Jahre testen, Vorhersage live mitlaufen lassen | Runde 12 und 12b durchgefallen, läuft als Schatten seit dem Merge | portfolio-manager Runde 12/12b, PR #196 |
| Stream-Box mit dem verbessern, was Fotos und Videos nutzen (Faktor 1,75, Rest laufen lassen, 4-Std.-Trend, nur London/New York, 1 Std., Kombi, FVG-Rücklauf, Docht-Kerze am Level) | Runde 12c, alle 8 durchgefallen (beste box_1h 1,13), box_175 läuft im Schatten mit | portfolio-manager Runde 12c, PR #199 |
| Große Box aus box_175, gross_klein_3 und Box auf 1 Std. (1 Std. und 4-Std.-Bruch gleich, Einstiege auf 15 Min., halten bis zur neuen Box, starke Signalkerze) | Runde 12d, PF 1,21 knapp durchgefallen, gross_box_kerze läuft im Schatten mit | portfolio-manager Runde 12d |
| Alle sieben Gold-Boxen zugleich in einem Konto (alle_sieben mit Hedging, alle_ein_konto ohne Gegenrichtung) | Runde 12e, alle_sieben PF 1,03, alle_ein_konto 1,16 (robust 1,11, Kontrolle 2022-2024 0,94), beide durchgefallen, alle_sieben läuft im Schatten mit | portfolio-manager `suche/VORAB_runde12e.yaml`, `suche/PROTOKOLL.md` Runde 12e |
| Kleines Konto mit 50 € und alle 2 Monate 50 € dazu | gerechnet | Gold-Thread |
| Sicherheitsschalter | nur vorwärts beobachtet | Gold-Lernjournal Idee 34 |
| Gold-Matrix: Einstiege, Stops und Ausstiege quer über 1 Min. bis 4 Std. (13 Einstiege mit runden Marken, Pivots, Dollar, Silber und Aktien, 5 Filter mit Tagestrend, Realzins und News-Richtung, 9 Stops, 24 Ausstiege, 54.375 Varianten) | keiner der 12 Finalisten bestanden, 3 Kandidaten (zählen als nicht bestanden). Am nächsten der 4-Std.-Ausbruch mit Tagestrend (GF 2,35, alle Verschiebungen geschlagen, z 2,93 statt 3,0). Schnelle Strategien auf 1 Min. und 5 Min. halten in der zweiten Hälfte nicht. Der 4-Std.-Ausbruch läuft seit Kirons Wahl vom 11.11.2026 19:59 UTC als Vorwärtstest auf Account 4 (`gold-ausbruch4h`, `suche/VORAB_gold_ausbruch4h_bot.yaml`, Urteil nach 40 Trades) | Kirons Wunsch vom 11.11.2026, `suche/VORAB_gold_matrix.yaml`, `suche/ergebnis_gold_matrix.md`, PR #42 |
| Verlierer umdrehen, zweiter Anlauf mit der Gold-Matrix: die 8 Varianten, die in der ersten Hälfte am deutlichsten schlechter waren als ihre Zwillinge, in der Gegenrichtung handeln (Kirons Frage vom 19.11.2026) | durchgefallen, 0 von 8. In der zweiten Hälfte verlieren 7 von 8 auch umgedreht, zusammen -677 R gegen -796 R der Originale. In der ersten Hälfte waren rund 97 % der Verluste aller 28.923 Verlierer Kosten, und es gab nicht mehr auffällige Verlierer (52), als der Zufall liefert (54). Nicht wiederholen | `suche/VORAB_gold_matrix_umkehr.yaml`, `suche/ergebnis_gold_matrix_umkehr.md` |

### Neue Strategien und Märkte

| Vorschlag | Stand | Quelle |
|---|---|---|
| Alle Märkte nach Gewinnfaktor über 1,2 bzw. 1,5 durchsuchen, die besten 5 auf Demo | gemacht (Runde 3); alle sechs Runde-3-Bots verloren 2025, abgelöst am 04.11.2026 | `VORAB_runde3.yaml`, `auswahl.yaml` |
| Aktien über Capital.com | 0 von 324 bestanden | Strategie-Suche |
| Scalping, 1 Minute, viele Trades | durchgefallen | Strategie-Suche |
| Ideen aus TikTok, YouTube, Reddit und dem Internet | London-Breakout und Asien-ORB durchgefallen (2015-2025 Gewinnfaktor 0,93 und 0,77); Trend-Rücksetzer US500 bestanden und live | `VORAB_us500.yaml`, `VORAB_langzeit.yaml` |
| Nur die letzten 3 bis 4 Wochen anschauen | kein dauerhafter Vorteil | Vier-Wochen-Check |
| Phasen-Erkenner, je Marktphase eine andere Strategie | durchgefallen | Runde 8 |
| Neue Familien für die 6 freien Konten | 11 Familien, keine bestanden | Runde 9 und 9b, PR #153 |
| Kreuzkurs-Wende | durchgefallen (2025-2026 Gewinnfaktor 0,58) | Runde 9c, PR #158 |
| Index über Nacht, Gotobi | verworfen | Runde 9, Nachanalyse |
| Opens aus dem TikTok von montyfinance (Tages-, Wochen-, Monats-, Quartals- und Jahres-Eröffnungskurs als Linien) als Filter für 7 laufende Bots und als eigene Rücklauf-Strategie auf 21 Märkten | durchgefallen, kein Filter und keine Regel bestanden; knapp: Vortag GBP/USD nur mit dem Wochen-Open PF 1,29 auf 1,42 (+3,9 R), aber Zufall p 0,125; Gold Rücklauf zum Tages-Open PF 1,37, Kontrolle 1,35, aber 2026 allein 0,85 | `VORAB_opens.yaml`, `ergebnis_opens.md`, Kirons Video vom 10.11.2026 |

### Risiko, Stops und Ablauf

| Vorschlag | Stand | Quelle |
|---|---|---|
| Stop am letzten Swing-Hoch/-Tief für alle Bots | gerechnet; Vortag EUR/USD und GBP/USD stoppen jetzt 0,5 x ATR | Protokoll 04.11.2026 12:55 und 13:20 UTC |
| Verlustgrenze 100 €, Pause nach Verlusten | kostet mehr als sie spart | Protokoll 04.11.2026 11:50 UTC |
| Keinen Trade verpassen, lieber zu spät einsteigen | live für Vortag (Nachholen bis 65 Minuten) | Protokoll 04.11.2026 14:00 UTC |
| Deutlich schlechtere Strategien automatisch wechseln | live (Prüfung nach 15 und 40 Trades) | `VORAB_wechsel.yaml` |

### Portfolio und Konten

| Vorschlag | Stand | Quelle |
|---|---|---|
| Alle Strategien gleich bewerten (2025-2026), dann wählen | gemacht | `VORAB_bewertung.yaml`, `journal/portfolio.json` |
| Nur die profitabelsten behalten, den Rest abschalten | gemacht am 04.11.2026 | `auswahl.yaml` |
| Die besten 3 auf einem Konto | live seit 04.11.2026 | `kombi.yaml` |
| Kombi-Konto je Monat, Woche und Tag ansehen | im Cockpit | Cockpit |
| Profite aller Demo-Bots abgleichen und bewerten | live ab diesem PR | `suche/vergleich.py`, `journal/vergleich.md` |
| Profitables zusammenführen und mit echtem Geld auf ein Konto | Regel vorab festgelegt, entscheiden wird Kiron | `VORAB_aufstieg_alle.yaml` (seit 18.11.2026, vorher `VORAB_aufstieg.yaml`) |
| Viele Strategien, die nicht gleichzeitig verlieren | gemacht, siehe N2 | `docs/bots/README.md`, `docs/bots/verbund.md` |
| Gewinnquote 30/70 und ähnliche Verlustserien | teilweise: Pause nach Verlusten kostet mehr; Verlustserien gemeinsam siehe N2 | |
| Monatsinformationen für Trades | durchgefallen, siehe N5 | `suche/VERWORFEN.md` |

## 3. Offene Ideen vom November (Stand 31.12.2026: alle sechs beantwortet)

N1 Risiko nach Schwankung verteilen war nicht besser als überall 1 % (Sharpe 0,79 statt 0,82, am 22.12.2026 noch einmal mit zwei anderen Arten, nicht
bestanden). N2 beantwortet der Bot-Rat jede Woche, die Gold-Bots verlieren oft gemeinsam. N3 und N4 haben sich mit dem Ende der Vortag-Regel erledigt. N5
Monatswechsel fiel dreimal durch (`suche/VERWORFEN.md`). N6 läuft oder ist beendet, siehe `docs/bots/README.md`. Die Tabelle bleibt als Beleg stehen.

| Nr. | Idee | Warum | Kosten |
|---|---|---|---|
| N1 | Risiko in der Kombi verteilen: je Strategie nach Gewinnfaktor oder Schwankung statt überall 1 % | Mehr Gewinn bei gleichem Rückgang, ohne neue Strategie. Lernen auf 2025, prüfen auf 2026 | klein: vorhandene Trades der Bewertung |
| N2 | Gleichlauf der Kern-Strategien: verlieren sie in denselben Wochen und Monaten? | Kirons Streuungs-Idee. Wenn zwei immer zusammen verlieren, ist das Risiko der Kombi größer, als es aussieht | klein: vorhandene Trades der Bewertung |
| N3 | Vortag-Regel auf weiteren Währungspaaren | Mehr Trades im Monat bei gleichem Risiko je Trade | mittel; macht der Wochen-Check-Thread am Samstag |
| N4 | Vortag-Regel auf Indizes, Gold und Öl | Die Regel verdient auf EUR/USD und GBP/USD; vielleicht auch woanders. Lernen bis 2024, prüfen 2025-2026 | mittel: ein Workflow-Lauf |
| N5 | Monatswechsel bei Indizes: um den Monatswechsel long US500/US100 | Bekannter Kalender-Effekt bei Aktienindizes; das Monatsende bei Devisen (Runde 9) ist durchgefallen, bei Indizes noch nie gerechnet | mittel: ein Workflow-Lauf |
| N6 | Vorwärtstest der 4 abgeschalteten, aber bestandenen Strategien auf freien Konten (Brent, Dow-Rücksetzer, London GBP/USD, Noise USD/JPY) | Nur Demo-Geld; echte Trades zeigen, ob sie mehr als Zufall sind | **Kiron hat am 05.11.2026 Ja gesagt**, läuft als Labor |

## 4. Nächste Tests in dieser Reihenfolge (Stand November, erledigt)

1. N3 am Samstag im Wochen-Check-Thread, damit nichts doppelt läuft.
2. N2 und N1 zusammen, in einer vorab festgelegten Datei, lokal auf den Trades der Bewertung.
3. N6 läuft seit Kirons Ja vom 05.11.2026 als Labor; Urteil nach 15/40 Trades wie bei allen.
4. N4 und N5 zusammen als nächste Runde, einmal als Workflow in diesem Repo.

## 5. So kommt eine Strategie zu echtem Geld

Seit dem 18.11.2026 steht die Regel vorab in `suche/VORAB_aufstieg_alle.yaml` (Kirons Wahl "2 Monate und 100
Trades"). Jeder Bot allein, die Kombi der Kern-Strategien und eine feste Gruppe aller Bots brauchen 100 Demo-Trades,
mindestens 61 Tage, in den letzten 61 Tagen eine Summe über 0, die neuere Hälfte der Trades nicht im Minus und
Gewinnfaktor mindestens 1,2 (die sechs Kern-Bots und ihre Kombi) oder 1,3 (alle anderen und die Gruppe). Vorher galt
`suche/VORAB_aufstieg.yaml` mit 40 Trades und Kombi 60. Seit Kirons Wahl vom 21.11.2026 brauchen die drei Vortag-Bots
allein auch 1,3 (`suche/VORAB_aufstieg_vortag.yaml`), weil ihr Rückblick an der Reihenfolge in der Einstiegskerze hängt
und live alle 7 Trades gestoppt wurden. `journal/vergleich.md` zeigt nach jedem Lauf, wer reif ist.
Dann entscheidet Kiron, und echtes Geld gibt es nur über einen PR im privaten Repo.

Ehrlich: Auch so besteht ein Bot ohne Vorteil die Hürde mit Gewinnfaktor 1,3 noch in etwa einem von zehn Fällen. Beim
Tempo vom 18.11.2026 wäre Pine-Gold auf Account 5 im Januar 2027 so weit, die Kern-Bots als Kombi etwa im Sommer 2027.

## 6. Runde „Starker Rückblick“ (18.11.2026)

Kirons Wunsch: Strategien suchen, die im Rückblick stark sind, und sie danach live gegen den Rückblick prüfen.
Gerechnet wurden sechs vorab festgelegte Varianten (`suche/VORAB_rueckblick.yaml`): der 4-Std.-Ausbruch mit Tagestrend
(Gold-Kandidat) auf Silber, US-Indizes, DAX/FTSE/Nikkei und sieben Währungspaaren, dazu die Dienstag-Regel auf
Indizes. Ergebnis in `suche/ergebnis_rueckblick.md`: keine besteht, der 4-Std.-Ausbruch auf DAX, FTSE und Nikkei ist
Kandidat (nicht bestanden, kein Beleg), fünf sind durchgefallen.

Dort stehen auch:

- der Befund, dass die Vortag-Regel mit engem Stop auf Kerzen nicht fair zu rechnen ist (betrifft N4 und den Rückblick
  der laufenden Vortag-Bots),
- der Ideen-Vorrat R1 bis R9 aus der Recherche (Umschichtungs-Druck zum Monatsende, Nacht vor dem
  Arbeitsmarktbericht, Tag nach einem VIX-Sprung und weitere) mit Quelle und Hauptzweifel,
- ein Vorschlag, wie ein Live-Versuch Treue zum Rückblick und echten Vorteil getrennt prüft.

## 7. YouTube-Runde (19.11.2026)

Kirons Wunsch: große YouTube-Suche, alle möglichen Strategien testen und kombinieren, verschiedener werden. Gesucht
wurde mit 33 Suchen (403 Videos). Fast alles Beliebte war schon gerechnet (siehe oben). Neu gerechnet wurden vier
Regeln, vorab festgelegt in `suche/VORAB_youtube_runde.yaml`. Ergebnis in `suche/ergebnis_youtube_runde.md`: keine
besteht, kein Kandidat.

| Regel | Trades | Gewinnfaktor | Stand |
|---|---|---|---|
| Williams %R(2) auf US500/US100 (Quantified Strategies) | 77 | 2,66 | durchgefallen (unter 100 Trades, z 2,35). Meist dieselben Trades wie der Trend-Rücksetzer |
| 4-Std.-Ausbruch (Gold-Kandidat) auf Bitcoin/Ether | 319 | 1,23 | durchgefallen (2026 0,91, z 2,35), ohne die 5 besten 0,98 |
| CME-Lücke Bitcoin/Ether („schließt sich immer") | 160 | 0,77 | durchgefallen |
| Montagsbereich Bitcoin/Ether (Ausbruch) | 286 | 0,69 | durchgefallen |

Nicht neu rechnen: CME-Lücke und Montagsbereich auf Krypto. Williams %R und der Krypto-Ausbruch nur mit einer neuen
Regeldatei und Kirons Wahl, und nur als Vorwärtstest ohne Order.

## 8. Zweite YouTube-Runde (19.11.2026)

Kirons Wunsch: ganz andere Arten von Strategien und Videos. Gesucht wurde mit 24 neuen Suchen (369 Videos, 343 neu):
Indikator-Kanäle („100 Mal getestet"), Ruhe vor dem Ausbruch, Kalender, Öl-Bericht, Paare, Carry, Gitter, ICT und
Krypto-Rückkehr zum Mittel. Gerechnet wurden fünf Regeln, vorab festgelegt in `suche/VORAB_youtube_runde2.yaml`.
Ergebnis in `suche/ergebnis_youtube_runde2.md`: keine besteht, kein Kandidat.

| Regel | Trades | Gewinnfaktor | Stand |
|---|---|---|---|
| ICT Silver Bullet auf US100/US500 (TTrades) | 1.298 | 1,01 | durchgefallen, nach Kosten null |
| NR7-Ausbruch auf 11 Märkten (Crabel) | 1.018 | 0,97 | durchgefallen |
| Supertrend 4 Std. mit EMA 200 (Trade Pro) | 379 | 0,91 | durchgefallen, 2026 0,55 |
| Bollinger + RSI auf Stunden, Devisen/Gold/Indizes (TradingLab) | 4.085 | 0,86 | durchgefallen |
| Bollinger + RSI auf Stunden, Bitcoin/Ether | 1.727 | 0,69 | durchgefallen |

Nicht gerechnet: Öl-Lagerbericht (seit 24.12.2026 mit Brent von 2024 bis 10/2026 rechenbar, rund 50 Wetten im Jahr, es fehlt ein Grund für die Richtung), Optionsverfall und Feiertage (unter 100 Trades),
Gold zu Silber und Paare (zwei Beine), Carry (Zinsdaten je Tag), Gitter und Martingale (kein fester Stop). Ichimoku,
Heikin Ashi und MACD sind dieselbe Familie wie Supertrend.

## 9. Runde „Kirons Notizen“ (19.11.2026)

Kiron hat im Strategie-Katalog alle 110 Strategien bewertet und Notizen geschrieben. Seine Notizen zu den Karten 25 bis
39 wurden elf feste Fassungen, vorab festgelegt in `suche/VORAB_notizen_runde.yaml`. Ergebnis in
`suche/ergebnis_notizen_runde.md`: keine besteht, ein Kandidat.

| Fassung (Karte) | Trades | vorher | jetzt | Stand |
|---|---|---|---|---|
| 4-Std.-Ausbruch DAX/FTSE/Nikkei mit Ziel 1 R (34) | 393 | 1,24 | 1,30 | Kandidat (z 2,26, Holm fehlt), zum zweiten Mal in dieser Familie |
| Bollinger Krypto umgedreht, Stop 1,5 ATR, Ziel 2 R (29) | 1.150 | 0,69 | 1,07 | durchgefallen, schlägt den Zufall (z 3,09), verdient nach Kosten zu wenig |
| Bollinger Krypto gespiegelt (29) | 1.667 | 0,69 | 0,93 | durchgefallen |
| Montagsbereich Krypto mit Stufen-Stop (33) | 286 | 0,69 | 0,97 | durchgefallen |
| Montagsbereich Krypto mit Ziel 1 R (33) | 286 | 0,69 | 0,90 | durchgefallen |
| Supertrend S&P 500, Trade auf USD/JPY in Gegenrichtung (27) | 67 | 0,91 | 0,97 | durchgefallen, zu wenige Trades |
| Dienstag US500/US100 beide Seiten, Ziel 0,5 ATR (38) | 247 | 0,99 | 0,98 | durchgefallen |
| Dienstag DAX/FTSE/Nikkei mit Stufen-Stop (39) | 188 | 1,13 | 0,94 | durchgefallen |
| Silver Bullet ohne Ziel bis 16 Uhr (25) | 1.298 | 1,01 | 0,96 | durchgefallen |
| Bollinger Stunden gespiegelt (28) | 4.001 | 0,86 | 0,86 | durchgefallen |
| CME-Lücke mit halber Lücke als Ziel (32) | 160 | 0,77 | 0,61 | durchgefallen |

Nicht neu rechnen: alle elf auf denselben Kursen. Nur DAX und Nikkei oder nur Ether zu nehmen wäre Auswahl nach dem
Ergebnis. Der Kandidat nur vorwärts auf neuen Kerzen, mit eigener Regeldatei und Kirons Wahl. Alles, was je verworfen
wurde oder durchgefiel, steht mit Grund in `suche/VERWORFEN.md`.

Kirons Wahl vom 19.11.2026 11:08 UTC: Der Kandidat wird ohne Bot vorwärts gezählt (`suche/VORAB_notizen_vorwaerts.yaml`,
`python -m suche.notizen_vorwaerts zaehlen <Arbeit>`). Nur Einstiege ab 20.11.2026, Urteil bei 40 Trades, erwartet
etwa März 2027.

Kirons Wahl vom 19.11.2026 12:23 UTC: Der Kandidat handelt zusätzlich als Demo-Bot auf Account 7 (`suche/welt4h_bot.py`,
`suche/VORAB_welt_ausbruch4h_bot.yaml`). Dieselbe Regel, eigenes Urteil nach 40 Demo-Trades. Die Zählung ohne Bot
bleibt, wie sie ist.

## 10. Andere Ausstiege für laufende Bots (19.11.2026)

Kirons Notizen Nr. 9, 11 und 13 aus dem Strategie-Katalog, versiegelt in `suche/VORAB_ausstiege_kern.yaml`, Code
`suche/ausstiege_kern.py`, Ergebnis `suche/ergebnis_ausstiege_kern.md`. Gleiche Einstiege wie der Bot, nur der
Ausstieg ändert sich, gepaarter Test über alle Jahre mit Holm über 8 Varianten, dazu die Hürden ab 2025.

**Keine der 8 Varianten besteht, kein Bot ändert sich.** Stop auf Einstand ab +1 ATR und die Hälfte bei +1 ATR bringen
beim US100-Rücksetzer keinen Beleg (p 0,25 und 0,38). Beim Nasdaq Noise Long beendet der Stop auf Einstand gute Trades
zu früh, seit 2025 sinkt der Gewinnfaktor von 4,33 auf 3,33. Einziger Kandidat ist der DAX-Scalper mit Stop mal 0,75 und
Ziel mal 1,5 (607 Trades, Gewinnfaktor 1,26 auf 1,41, seit 2025 1,70 auf 1,84, p 0,013, Holm verlangt 0,006). Er ist
durchgefallen und wird kein Zwilling. Nr. 10 (Dow) ist nicht gerechnet, im Projekt liegen keine Dow-Kerzen. Berichtigt am 23.12.2026: 184 der 607 Trades stammen aus einem
falschen Index, auf dem echten DAX sind es 423 Trades (1,46 auf 1,64, p 0,015, Holm weiter nein).

## 11. Stop-Prüfung „Rettung“ (19.11.2026)

Kirons Frage vom 19.11.2026, ob die Stops den Verlust so klein wie möglich halten und ob man im Minus am Einstand oder
mit kleinstem Minus schnell rausgehen sollte. Versiegelt in `suche/VORAB_rettung_stops.yaml`, Code
`suche/rettung_stops.py`, Ergebnis `suche/ergebnis_rettung_stops.md`. Sechs Nicht-Gold-Bots (US500- und
US100-Rücksetzer, Nasdaq Noise-Band, Scalper Nasdaq und DAX, 4-Std.-Ausbruch DAX, FTSE, Nikkei), gleiche Einstiege wie
der Bot, gepaarter Test über alle Jahre mit Holm über 15 Fassungen, dazu das Hauptfenster 2024 bis 2026.

**Keine der 15 Fassungen besteht, es gibt keinen Kandidaten, kein Bot ändert sich.** Neu war der Ausstieg nach einem
Rücklauf ins Minus: War der Trade einen halben Stop-Abstand im Minus, liegt eine Limit-Order am Einstand oder bei einem
Viertel Stop-Abstand im Minus. Die Rettung macht einzelne Verluste kleiner, schneidet aber mehr spätere Gewinner ab, als
sie Verlierer rettet. Scalper Nasdaq im Hauptfenster von +50,3 R auf −20,6 R (208 Eingriffe, 117 davon wären Gewinner
geworden), Scalper DAX von +75,5 R auf +39,8 R. Rücksetzer und Noise-Band ohne Beleg (p 0,42 bis 0,78), 4-Std.-Ausbruch
leicht besser, aber p 0,08 und 0,10. Der halbe Stop ist bei beiden Scalpern und beim 4-Std.-Ausbruch schlechter.

Nicht gerechnet: die drei Vortag-Bots und der Mess-Bot (Stops von 2 bis 7 Pips, auf 5-Minuten-Kerzen nicht fair, gehört
zur Nachrechnung mit Minutenkerzen), Noise USD/JPY und Scalper Nikkei (kein Stop in der Regel), London GBP/USD
(Test-Programm im privaten Repo), Dow (keine Kerzen), Gold (rechnet der Gold-Thread).

## 12. Große Runde (19.11.2026)

Kirons große Recherche vom 19.11.2026: Ideen-Suchen in zehn Bereichen. Gerechnet wurde aus den ersten fünf
(Aktienindizes, Vorhersagen, Scalping, Devisen, Seltene Regeln, zusammen 244 Ideen, jede gesichtet). Die Listen liegen im
Projektordner `strategie-katalog/recherche-2026-11-19/`. Zwei Durchgänge mit je 13 Regeln, versiegelt in
`suche/VORAB_grosse_runde.yaml` und `suche/VORAB_grosse_runde2.yaml`, Code `suche/grosse_runde.py`, Ergebnisse
`suche/ergebnis_grosse_runde.md` und `suche/ergebnis_grosse_runde2.md`. Holm zählt mit 26 über beide Durchgänge.
Durchgang 2 wurde nach dem Ergebnis von Durchgang 1 zusammengestellt und konnte darum höchstens Kandidaten bringen.

**Keine der 26 Regeln besteht, es geht nichts live, kein Bot ändert sich.** Drei Kandidaten, davon zweimal dieselbe
Idee: das Vorhersage-Modell auf fünf Indizes in der strengeren Fassung (561 Trades, Gewinnfaktor 1,52, z 2,69, vor 2024
aber 0,97 und DAX 1,01), dasselbe Modell mit lockerer Schwelle (1.874 Trades, 1,21, z 1,89) und der Tag nach einem
VIX-Sprung auf US500 und US100 (136 Trades, 1,93, z 2,17). Die fünf Abwandlungen des VIX-Sprungs (zwei Tage halten,
Schwelle 7,5 %, DAX, FTSE und Nikkei, Yen-Paare, Geduld-Ausstieg) schlagen Zufallstage nicht (z 0,33 bis 1,50). Das
schwächt diesen Kandidaten.

Durchgefallen und nicht zu wiederholen: Kirons Geduld-Idee mit kleinem Ziel und weitem oder sinkendem Stop in vier
Fassungen (79 bis 96 % Treffer, aber nicht besser als Zufallstage), Fed-Zyklus in geraden Wochen, Umschichtung zum
Monatsende, Kauf an Zahlentagen, Zins-Schwung USD/JPY, Vormittag sagt Nachmittag in Tokio, Finanzierungssatz bei Krypto
als Gegenzeichen, Realzins und Gold, Vorhersage-Modell auf Devisen, Dark-Pool-Käufe (DIX), Hebel-Fonds in der letzten
halben Stunde, runde Marken bei Devisen, Bitcoin nach dem Fonds-Fenster.

Seltene Regeln mit Termin oder fester Eröffnung (Kirons Wunsch vom 19.11.2026, 20:58 Uhr): Tokio-Eröffnung nach einem
US-Schreck (Gewinnfaktor 0,72), Verfallstag-Morgen in New York (0,75), Verfalls-Abrechnung in Tokio und Frankfurt
(0,84). Alle drei sind schlechter als zufällige Tage. Eine Regel mit einem Termin im Monat kommt allein nie auf 100
Trades, darum liefen sie über mehrere Märkte. Die Hürde wurde nicht gesenkt.

Lehre für den Zufallsvergleich: Bei Regeln, die ein Schreck-Tag auslöst, und beim Fonds-Fenster ist die Verschiebung zu
freundlich (Probeläufe auf erfundenen Märkten im Kopf von `suche/VORAB_grosse_runde2.yaml`). Ein Kandidat aus dieser
Runde ist kein Beweis. Der ehrliche nächste Schritt ist Mitzählen ohne Order, und das entscheidet nur Kiron.

## 13. Runde „Kirons Trade-Notizen“ (20.11.2026)

Kiron hat im Trade-Katalog zwei gerechnete Regeln der großen Runde mit „Ändern“ bewertet und verlangt, die fünf
profitabelsten Regeln nach Märkten durchzusehen. Sechs neue Fassungen, versiegelt in `suche/VORAB_trade_notizen.yaml`,
Code `suche/grosse_runde.py` (Durchgang 3), Ergebnis `suche/ergebnis_trade_notizen.md`. Der Sache nach ist das ein
dritter Durchgang auf denselben Kursen, darum war das beste Urteil Kandidat. Holm zählt mit 32.

**Keine der sechs Fassungen besteht, es geht nichts live, kein Bot ändert sich.** Drei Kandidaten, alle dasselbe
Vorhersage-Modell auf fünf Indizes: mit mehr Merkmalen (andere Indizes vom Vortag, Termine, DIX, 1.724 Trades,
Gewinnfaktor 1,27, z 2,49, als einzige Fassung mehr Euro und höheres z als ihr Original), dieselbe strenger (601
Trades, 1,30, z 1,64, schlechter als das strengere Original) und mit lernender Markt-Auswahl (924 Trades, 1,33,
z 2,03, weniger Euro als das Original).

Durchgefallen und nicht zu wiederholen: die Geduld-Regel eine oder zwei Stundenkerzen später einsteigen (Gewinnfaktor
1,00 und 0,98, der Gewinn steckt in der ersten Stunde nach dem Signal) und die Geduld-Regel auf fünf statt zwei
Indizes (997 Trades, 1,28, aber nur 73 % der Zufallsläufe geschlagen, DAX und Nikkei bringen nichts).

Befunde: Die Verkäufe des Modells verlieren auch mit mehr Merkmalen (142 Verkäufe, Gewinnfaktor 0,73). Die lernende
Markt-Auswahl aus den zwei Jahren davor hat den schwachen DAX nicht erkannt und 2024 ganz ausgesetzt. Jeder Markt lag
in jeder der fünf besten Regeln im Plus, ein Streichen einzelner Märkte nach dem Ergebnis wurde nicht gerechnet.

Kirons Wahl vom 20.11.2026 11:53 UTC ("die paar stärksten zu erst", Schatten soll direkt Live-Demo sein): Die Fassung
`bollinger_umkehr_krypto_weit` (durchgefallen, Gewinnfaktor 1,07) handelt als Demo-Bot auf Account 3
(`suche/krypto_bollinger_bot.py`, `suche/VORAB_krypto_bollinger_bot.yaml`). Eigenes Urteil nach 40 Demo-Trades. Das
Schatten-Labor zählt sie unverändert weiter.

Kirons Wahl vom 20.11.2026 12:25 UTC ("Modell Indizes, jetzt bauen"): Die Fassung `modell_indizes` der großen Runde
(Kandidat, Gewinnfaktor 1,21, z 1,89, vor 2024 0,94) handelt als Demo-Bot auf Account 6
(`suche/modell_indizes_bot.py`, `suche/VORAB_modell_indizes_bot.yaml`). Die Gewichte je Jahr kommen aus dem Test
(`suche/modell_indizes_gewichte.json`), VIX und Renditen live von Cboe und vom US-Finanzministerium. Eigenes Urteil
nach 40 Demo-Trades, bei 12,7 Trades je Woche etwa Mitte Dezember 2026. Das Schatten-Labor zählt sie unverändert
weiter. Seit dem 22.12.2026 gilt `suche/VORAB_modell_indizes_2027.yaml` mit Zahlen für 2027, die Regel ist dieselbe.

Kirons Wunsch vom 20.11.2026 12:26 UTC ("baue danach aber weiter aus"): Die Fassungen `vix_sprung_us` (Kandidat,
Gewinnfaktor 1,93, z 2,17, vor 2024 1,13) und `vix_sprung_welt` (durchgefallen, 1,41, vor 2024 0,85) handeln als ein
Demo-Bot auf Account 5 (`suche/vix_sprung_bot.py`, `suche/VORAB_vix_sprung_bot.yaml`). Den VIX holt er von Cboe. Alle
340 Trades des Tests liegen an nur 68 Tagen, 2024 verlor die Regel. Eigenes Urteil nach 40 Demo-Trades, das sind etwa
8 Sprung-Tage, also etwa Mitte März 2027. Das Schatten-Labor zählt beide Fassungen unverändert weiter.

Dezember 2026: Cboe schreibt den VIX erst gegen 21:11 New York, der Bot kam darum nur nach Sprüngen vom Freitag zum
Zug. Die versiegelte Prüfung des Bot-Rats vom 05.12.2026 (Projektordner `bot-rat/2026-12-05/vix-spaeter/`) rechnete
den Einstieg ab 22:30 statt 18:00 New York: `vix_sprung_us` 1,76 statt 1,93 (weiter Kandidat), `vix_sprung_welt` 1,45,
dieselben 68 Tage. `modell_indizes` mit demselben späten Einstieg fiel durch (1,13), der Modell-Bot bleibt darum wie er
ist. Seitdem steigt der VIX-Sprung-Bot ab 22:30 ein (`suche/VORAB_vix_sprung_spaet.yaml`), sein Urteil zählt neu.

Derselbe Wunsch: Die Fassung `williams_us` der YouTube-Runde (nicht bestanden, 77 Trades, Gewinnfaktor 2,66, z 2,35,
vor 2024 1,51) handelt als Demo-Bot auf Account 7 (`suche/williams_bot.py`, `suche/VORAB_williams_bot.yaml`). Kauf um
16:00 New York nach Williams %R(2) unter -90, Ausstieg um 16:00 nach der Regel. Bei 47 von 77 Trades kaufte auch der
US500-Rücksetzer, also kaum neue Streuung. Eigenes Urteil nach 40 Demo-Trades, bei gut 2 Trades im Monat etwa April
2028. Das Schatten-Labor zählt die Fassung unverändert weiter.

Derselbe Wunsch: Die Fassung `ausbruch4h_krypto` der YouTube-Runde (nicht bestanden, 319 Trades, Gewinnfaktor 1,23,
2026 0,91, z 2,35, vor 2024 1,10) handelt als Demo-Bot auf Account 5 (`suche/krypto4h_bot.py`,
`suche/VORAB_krypto_ausbruch4h_bot.yaml`). Der 4-Std.-Ausbruch mit Tagestrend auf Bitcoin und Ether, alle sieben Tage,
ohne Ziel, Ausstieg nach 16 Stunden. Der Gewinn kam aus Bitcoin, aus Käufen und aus 2024, ohne die 5 besten Trades 0,98.
Eigenes Urteil nach 40 Demo-Trades, bei 2,2 Trades je Woche etwa Ende März 2027. Das Schatten-Labor zählt die Fassung
unverändert weiter.

**Scalping mit Marktvorhersage (20.11.2026, Kirons Wunsch, `suche/VORAB_vorhersage_scalp.yaml`): 0 von 6 bestanden,
kein Kandidat.** In der vorhergesagten Richtung (Vorhersage-Modell, VIX-Sprung, Tagestrend) mehrmals am Tag gegen die
Bewegung einsteigen (drei Limit-Stufen oder Bollinger-Band) und nach 0,2 oder 0,5 ATR raus, auf US500, US100, DAX, FTSE
und Nikkei. Bestes Ergebnis Modell mit 3 Stufen und Ziel 0,5 ATR, 2.438 Trades, Gewinnfaktor 1,05, +313 € auf 1.000 €
in 34 Monaten (0,9 % im Monat). Die Vorhersage schlägt 91 bis 97 % der verschobenen Vorhersagen, ohne Vorhersage
verlieren dieselben Einstiege (-525 € und -1.302 €), aber die Kosten fressen etwa die Hälfte. Mit 10 % Risiko je Trade
wäre jede Fassung pleite gewesen (VIX-Sprung am 05.08.2024). Ergebnis `suche/ergebnis_vorhersage_scalp.md`. Nicht
wiederholen. Offen nur als neue Idee mit eigenem Siegel: das Modell als Filter für einen Bot mit Vorteil.

**Bündel aus 9 Bots (20.11.2026).** Kein neues Signal. Kirons Wahl "Ein Konto mit 9 Bots": der Bot
`suche/buendel_bot.py` (`suche/VORAB_buendel9_bot.yaml`) kopiert jeden neuen Trade von 9 Demo-Bots auf "Vortag
USDJPY", 7 € Risiko auf gedachte 700 €, mit Konto-Wächter (Margin 50 %, Bremse 30 %). Backtest November 2024 bis
Oktober 2026 als Auskunft: 993 von 996 Trades passen durch den Wächter, 10,9 % Rendite pro Monat, schlimmster Rückgang
149 € (berichtigt am 23.12.2026: 1.019 von 1.025 Trades, 9,1 %, 137 €, mit so späten Scalper-Kopien wie live 6,8 %). Mit höchstens einem Trade je Markt nur 6,3 %. Auf mehrere Konten verteilt weniger (zwei Konten 5,4 %, drei
Konten 2,6 %). Ohne die beiden Scalper 5,8 %. Urteil nach 100 Demo-Trades und 61 Tagen, etwa Mitte Februar 2027.

**Spiegel der Vorhersage-Scalper (20.11.2026, Kirons Wunsch, `suche/VORAB_vorhersage_spiegel.yaml`): 0 von 8
bestanden, kein Kandidat.** Alle acht Fassungen der Runde davor gespiegelt: Gegenrichtung an denselben Marken, Stop im
alten Ziel-Abstand, Ziel am alten Stop. Alle unter Gewinnfaktor 1 (0,66 bis 0,95), der beste -1.385 € auf 1.000 € mit
10 € je Trade. Die Spiegel der Gewinner verlieren den kleinen Vorteil der Vorhersage, die Spiegel der Verlierer lagen vor
den Kosten zum Teil im Plus, aber der kleine Stop macht jeden Trade größer und die Kosten fressen alles. Ergebnis
`suche/ergebnis_vorhersage_spiegel.md`. Nicht wiederholen.

**Trend oder Seitwärts (20.11.2026).** Kirons Wunsch: Märkte suchen, die stetig steigen oder fallen, und die Bots
danach trennen. Versiegelt in `suche/VORAB_markt_regime.yaml`, gerechnet mit `python -m suche.markt_regime
<Projektordner>` auf den Rückblick-Trades der 19 Bots. Jeder Trade bekommt die Phase seines Marktes am Vortag
(Effizienz über 20 Tage, Trend ab 0,30). 0 von 14 Filtern bestanden das Urteil an 2026 (`suche/ergebnis_markt_regime.md`,
Eintrag in `suche/VERWORFEN.md`). Trendphasen gab es an 24 bis 36 % der Tage, am meisten bei AUD/NZD, Gold, Silber und
USD/JPY. Bei Gold, Silber und den Aktien-Indizes ging der Trend fast immer nach oben.

**Super-Bündel für 1.000 € (24.11.2026).** Kirons Wunsch: alle Strategien gleichzeitig auf einem Konto mit 1.000 €,
mehr Einsatz je Trade, streichen, was nichts bringt. Versiegelt in `suche/VORAB_buendel_max.yaml`, gerechnet mit
`python -m suche.buendel_max <Projektordner>` auf den Rückblick-Trades ohne die beendeten pine-tp3 und Vortag GBP/JPY.
Gewählt an November 2024 bis Dezember 2025 wurden 2,5 % Einsatz je Trade mit gold-ausbruch4h, gold-cb, scalp-de40 und
scalp-us100. 2026 brachten sie 138 € im Monat (13,8 % Rendite pro Monat, das Bündel aus 9 Bots 9,1 %), hätten aber
zeitweise 1.132 € Margin gebraucht, 104 % des Kontostands statt höchstens 80 %. Durchgefallen
(`suche/ergebnis_buendel_max.md`, Eintrag in `suche/VERWORFEN.md`). Machbar blieb 2026 nur bis 1,5 % Einsatz, das
brachte 8,3 %, weniger als das heutige Bündel. Nicht mit einer anderen Stufe oder Auswahl nachrechnen, das wäre
Auswahl danach. Berichtigt am 23.12.2026: Die Trade-Liste war zum Teil falsch, richtig
war keine Stufe machbar, auch nicht 0,5 % (Nachtrag in der Ergebnis-Datei).

**Bots je nach Marktlage abwechseln (04.12.2026).** Kirons Wunsch: Bots pro Monat abwechseln, Gold auch in ruhigen
Zeiten handeln und die Weltvorhersage dazunehmen. Versiegelt in `suche/VORAB_wechsler.yaml`, gerechnet mit `python -m
suche.wechsler rechnen <Arbeit> <out.json>`. 0 von 4 bestanden (`suche/ergebnis_wechsler.md`, Einträge im
Verworfen-Archiv): Kostenbremse Pine-K5 p 0,29 (in den ruhigen Gold-Jahren 2015 bis 2019 ein Schutz, im Urteilsfenster
ohne Wirkung), US-Trendschalter mit W1 p 0,13 und weniger Gewinn (2015 bis 2023 kostete er 15 R), Gold/Silber-Paar
täglich und 4 Std. klar im Minus. Nur Auskunft, wie versiegelt: Die drei Vormonats-Sieger brachten 12/2024 bis
10/2026 zusammen 238,8 R, alle Bots zusammen 512,6 R, besser waren sie in 8 von 23 Monaten. Erst nach dem Ergebnis je
Platz gerechnet, nur zur Erklärung: 79,6 R je Sieger-Platz gegen 23,8 R für einen durchschnittlichen Bot, an den
Suchjahren der Bots. Ohne neue versiegelte Regel nicht weiter rechnen. Berichtigt am 23.12.2026: Die Summen in R stehen auf der alten Trade-Liste
(Nachtrag in der Ergebnis-Datei).

**Monats-Wechsel vorwärts (04.12.2026, Kirons Wahl 13:11 UTC "Ja, mit 10 Jahren als Erklärung"):** Die drei Bots mit
der höchsten Summe R im Vormonat zählen ab Januar 2027 auf dem Papier, ohne Geld. Versiegelt in
`suche/VORAB_wechsler_vorwaerts.yaml` (13:18 UTC), Rechnung `suche/wechsler_vorwaerts.py`. Urteil frühestens 05.07.2027
über 6 Monate (S über A, 4 von 6 Monaten, p höchstens 0,025). Nur Erklärung, nach dem Siegel gerechnet
(`suche/ergebnis_wechsler_vorwaerts_auskunft.md`): 05/2015 bis 10/2024 brachte ein Sieger-Platz +26,2 R, ein
Durchschnitts-Bot −47,4 R, p 0,055, besser in 6 von 10 Jahren, schlechter 2016 und 2020 bis 2022. Das Plus kam ganz von
den beiden Vortag-Bots in ihren Suchjahren (+123,5 R), Pine-K5 kostete −78,2 R. Vor dem Urteil nicht neu prüfen.

**Verlust-Sperre (04.12.2026, Kirons Nachricht 14:38 UTC "solche Trades nicht 2-3 Mal"):** Versiegelt in
`suche/VORAB_verlust_sperre.yaml` (14:44 UTC), Ergebnis `suche/ergebnis_verlust_sperre.md`. Drei Sperren auf 7.740
Rückblick-Trades von 22 Bots 11/2024 bis 10/2026, 0 von 3 bestanden. Nach zwei eigenen Verlusten aussetzen: die
gesperrten 2.397 Trades brachten +229,2 R (p 0,22). 24 Std. nach einem vollen Stop auf demselben Markt warten: 3.062
Trades mit +159,7 R gesperrt, Gewinnfaktor 1,23 auf 1,37, aber Summe kleiner (p 0,021, Holm nein). Gelernte schlechte
Tageszeit: 2026 +4,6 R gesperrt (p 0,34). In den zehn alten Jahren half Aussetzen nur, weil die Bots damals verloren.
Starke Gold-Trades: in 24 Monaten nur 2 Trades ab 10 R, die drei größten Gold-Trades je Monat im Schnitt 16,9 R. Ohne
neue Daten nicht neu prüfen. Verlierer umdrehen wurde nicht noch einmal gerechnet. Berichtigt am 23.12.2026: Mit der richtigen Trade-Liste
fällt die Sperre deutlicher durch (+325 R gesperrt, p 0,83, und +272 R, p 0,36).

**Ruhiger Termin-Bot (13.12.2026, Kirons Wunsch vom 11.12. nach einem ruhigen Bot im Bündel):** Der Tag vor einem
Börsenfeiertag auf US500, US100, DAX, FTSE und Nikkei und der Tag vor dem EZB-Entscheid auf dem DAX, als eine Regel.
Versiegelt in `suche/VORAB_termin_runde.yaml` (08:47 UTC), Ergebnis `suche/ergebnis_termin_runde.md`. 140 Trades von
2024 bis 10/2026, Gewinnfaktor 1,33, aber 2026 nur 0,90 und besser als nur 74 % der verschobenen Tage (z 0,69). 2015 bis
2023 Gewinnfaktor 0,93. Durchgefallen, das Plus ist die normale Aufwärtsdrift der Indizes. Tage vor Feiertagen und vor
Notenbank-Terminen auf diesen Indizes nicht noch einmal rechnen.

**Swing-Runde (19.12.2026, Kirons Sprachtext 11:17 UTC "beim letzten Tief kaufen, beim letzten Hoch verkaufen"):** Am
letzten bestätigten Swing-Tief der Stunden- oder 4-Std.-Kerzen kaufen, am letzten Swing-Hoch verkaufen, Ziel das
gegenüberliegende Swing, raus nach 2 oder 3 Kerzen, je mit und ohne Tagestrend, auf US500, US100, DAX, FTSE, Nikkei,
Gold, EUR/USD, GBP/USD und USD/JPY. Versiegelt in `suche/VORAB_swing_runde.yaml` (11:31 UTC), Ergebnis
`suche/ergebnis_swing_runde.md`. 01/2024 bis 10/2026 0 von 8 bestanden, Gewinnfaktor 0,82 bis 0,86 bei 2.068 bis
16.815 Trades. Vor den Kosten lagen die Trades fast bei null, der Spread allein kostete auf der Stunde 0,066 R je Trade.
Longs etwas besser als Shorts, kein Markt über 1,1. Kauf am letzten Tief und Verkauf am letzten Hoch mit kurzem
Zeit-Ausstieg nicht noch einmal rechnen.

**Sicherheitsgurt für wachsenden Einsatz (19.12.2026, gleicher Sprachtext, Einsatz mit dem Konto erhöhen und dabei
wenig Minus):** Auf den 996 Rückblick-Trades der neun Bots von V1 (11/2024 bis 10/2026) bei 2 % vom Kontostand der
Einsatz halbiert, solange das Konto 10 % unter seinem Hoch liegt, oder in Stufen ab 10, 20 und 30 %. Versiegelt in
`suche/VORAB_sicherheitsgurt.yaml` (11:36 UTC), Ergebnis `suche/ergebnis_sicherheitsgurt.md`. 0 von 2 bestanden. Im
ganzen Fenster besser als ein fester kleinerer Einsatz mit gleich tiefem Tal (+39 % und +4 %), aber in der zweiten
Hälfte und 2026 schlechter (−16 % und −25 %, 2026 −10 % und −18 %), und nicht besser als zufällige Reihenfolgen (p 0,16
und 0,41). Die Höhe des Einsatzes entscheidet über das Tal: 2 % fest ließen 11.112 € bei −50 % Tal, 1 % 3.967 € bei
−28 %. Gurte nach dem Abstand vom Hoch nicht noch einmal auf diesen Trades rechnen. Berichtigt am 23.12.2026: Mit der richtigen Trade-Liste
ließen 2 % fest 3.230 € und 1 % 2.972 €, der Gurt war in keinem Zeitraum besser (p 0,91 und 0,87).

**Chart-Muster und Chart-Bilder (21.12.2026, Kirons Nachricht "probiere auch logisches vissuells chart traden"):** Acht
Fassungen klassischer Muster als feste Regel (Doppeltop, Kopf-Schulter, Dreieck, Fahne, Umkehrkerze an alter Marke, 4 Std.
und Tag) und drei Modelle, die Bilder der letzten 20 Tageskerzen ansehen (gewichtete Bildpunkte, ähnlichste alte Bilder,
kleines neuronales Netz), auf 20 Märkten. Versiegelt in `suche/VORAB_chart_muster.yaml` (22:13 UTC), Ergebnis
`suche/ergebnis_chart_muster.md`. 01/2024 bis 10/2026 0 von 11 bestanden, zehn durchgefallen (Gewinnfaktor 0,70 bis 0,92),
das Dreieck auf Tageskerzen Kandidat (1,27 bei 191 Trades, z 2,27). Dasselbe Dreieck verlor 2015 bis 2023 (0,79) und
verdiente nur mit Käufen, darum kein Beleg. Das Netz traf auf Lern-Bildern 65 %, auf zurückgelegten Monaten 51 %. Nicht
noch einmal mit anderem Stop, anderem Ziel, nur Käufen oder ausgesuchten Märkten rechnen. Nicht geprüft: Einstieg mit
Stop-Order an der Linie und Umsatz beim Ausbruch (steht nicht in den Kursdaten).

**Chart-Blick (22.12.2026, zweite Runde zu Kirons Nachricht "probiere auch logisches vissuells chart traden"):** Ein
KI-Sprachmodell liest 600 Tages-Charts ohne Namen, Datum und Preise mit bloßem Auge, jeden auch auf den Kopf gestellt.
Versiegelt in `suche/VORAB_chart_blick.yaml` (08:13 UTC), Ergebnis `suche/ergebnis_chart_blick.md`. Ungültig, weil es bei 26
von 48 Charts Markt und Monat erkannte, und trotzdem 0 von 3 bestanden (Gewinnfaktor 0,96, bei hoher Sicherheit 0,76, bei
Einigkeit beider Leser 0,90). Richtung in 49,6 % der Fälle richtig. Kein Sprachmodell mehr auf alten Charts prüfen, auch
nicht mit anderer Frage, mehr Kerzen oder einem anderen Modell. Ehrlich wäre nur das Zählen nach vorn.

**Runde Angehensweisen (22.12.2026, Kirons Nachricht "auf vielleicht ganz vielen anderen logischen Angehensweisen"):** Neun
Wege in `suche/VORAB_angehensweisen.yaml`, Ergebnis `suche/ergebnis_angehensweisen.md`, einer bestanden. Der 4-Std.-Ausbruch
auf Gold hätte 2024 bis 2026 mit Kerzen ab 18, 19, 20 und 21 Uhr New York verdient (Gewinnfaktor 1,91 bis 2,37, zusammen
2,15, z 4,05), vor 2024 verlor er (0,86). Über das bekannte Raster hinaus ist das wenig neues Wissen (p 0,13), und vier
Startzeiten bringen nicht mehr als eine. Derselbe Versuch auf DAX, FTSE und Nikkei: nur 18 Uhr ist gut (1,30 gegen 1,03,
0,96, 1,06), vor allem wegen des DAX. Auf Bitcoin und Ether 1,29, aber 2026 0,79. Durchgefallen auch: Einsatz nach Schwankung
je Bot, Budget je Wette (Sharpe 3,29 statt 2,87, p 0,07), eine gelernte Zweitmeinung (lässt 143 R Gewinn aus), US-Indizes
nach Anleihe-Auktionen (1,36, 2026 0,89), Währungen nach Schwung (0,65) und nach Spekulanten-Positionen (0,81). Nicht mit
anderen Grenzen, anderem Rückblick, nur Käufen, einzelnen Märkten oder anderen Laufzeiten auf denselben Kursen nachbessern.

**Runde Bündel-Schwarm (22.12.2026, Kirons Idee "Bündel aus Strategien mit 1,15 oder 1,2"):** Zwei Bündel aus 31 Ideen auf
22 Märkten, Ergebnis `suche/ergebnis_buendel_schwarm.md`, keines bestanden. Alles, was im Rückblick ab 1,15 lag, kam 2024 bis
2026 auf 0,94 je Trade. Nach geschrumpfter Stärke gewichtet waren es 1,15 je Trade und 2,31 je Monat, aber p 0,105 gegen
Zufall. Bündeln hebt den Gewinnfaktor je Monat nur, wenn die Teile einen echten Vorteil haben. Vor Kosten lagen alle Trades
bis 2023 zusammen bei null. In alten und neuen Jahren gut war nur Williams %R, knapp dahinter der Tag nach einem VIX-Sprung.
Ein Einsatz, der mit dem Abstand zur Rückgangsgrenze sinkt, war auf echten Trade-Folgen in 8 von 8 Vergleichen schlechter
als ein fester kleiner Einsatz. Berichtigt am 23.12.2026: Zwei der acht Vergleiche standen auf der alten Trade-Liste
(Nachtrag in der Ergebnis-Datei).

**Angst-Aufschlag beim VIX (22.12.2026, zweite Runde Bündel-Schwarm):** VIX-CFD verkaufen, wenn die Terminkontrakte teurer sind
als der VIX, und kaufen, wenn sie billiger sind (Simon und Campasano 2014, Karte gr-indizes-24). Ergebnis
`suche/ergebnis_angst_aufschlag.md`, 0 von 2 bestanden. Seit 2024 Gewinnfaktor 0,77, mit Gegengewicht im US500 0,44, ohne jede
Kosten 1,02 und 0,74. Der Spread kostet rund 0,8 % je Trade, die Prämie bringt in fünf Tagen weniger. Nicht mit anderer Schwelle
oder Haltezeit neu rechnen.

**Coinbase-Aufschlag (22.12.2026, Bot-Rat, Familien 4 und 6 der neuen Bot-Familien):** Bitcoin und Ether für 24 Stunden kaufen, wenn
US-Käufer auf Coinbase deutlich mehr zahlen als der Rest der Welt auf Binance. Ergebnis `suche/ergebnis_coinbase_aufschlag.md`,
0 von 2 bestanden. Die starke Fassung hatte Gewinnfaktor 1,96, aber nur 93 Trades und p 0,029, rund 42 € in 34 Monaten mit 5 €
je Trade. Ein Beweis bräuchte gut sechs Jahre. Die Finanzierungsrate bekam keine neue Fassung. Nicht mit anderer Schwelle oder
Haltezeit neu rechnen.

**Kirons Blick aufs Konto bei Pine-K5 (22.12.2026, Bot-Rat):** Zu zufälligen Zeiten auf den Gewinn aller Pine-K5-Trades schauen und
die Gewinner schließen, wenn viel im Plus ist oder es schnell gestiegen ist. Ergebnis `suche/ergebnis_kiron_blick.md`, 0 von 3
bestanden. Der Bot allein machte 366 €, die Nachbauten 261 €, 18 € und −2 € bei 5 € je Trade in 34 Monaten. Nicht mit anderer
Grenze, anderem Takt oder anderer Verlustgrenze neu rechnen.

**Öfter dazulernen (22.12.2026, Bot-Rat, Kirons Wunsch "Tag für Tag durchspielen und daraus lernen"):** Der Index-Bot lernt jeden Tag
statt einmal im Jahr, und der Einsatz aller 18 Bots lernt nach jedem Trade dazu. Ergebnisse `suche/ergebnis_modell_lernt.md` und
`suche/ergebnis_alle_bots_lernen.md`, 0 von 2 und 0 von 2 bestanden. Index-Bot 221 € statt 229 €, nur aus den letzten vier Monaten 51 €.
Alle Bots 2.429 € und 2.573 € statt 2.685 €, jeweils bei 5 € je Trade in 34 Monaten. Nicht mit anderer Zahl von Tagen, anderer Steigung
oder anderen Grenzen neu rechnen.

**Mehrere Zeitebenen an alten Hochs (22.12.2026, Kirons Wunsch "4 Stunden, 30, 15 und 5 Minuten"):** Ausbruch, Rücklauf, Kauf in der
Mitte und Fehlausbruch, je mit festem Ziel, früh gesichertem Gewinn und Abwarten am Stop, auf neun Märkten. Ergebnis
`suche/ergebnis_zeitebenen.md`, 0 von 12 bestanden, Gewinnfaktor 0,73 bis 0,91. Der Blick auf 30 und 15 Minuten brachte keinen
belegten Unterschied. Beim Abwarten kamen 66 von 100 Trades auf den Einstieg zurück, 34 verloren das Dreifache. Nicht mit anderen Linien,
Stops, Zielen oder Märkten neu rechnen. Dabei fiel ein Fehler in der Chart-Muster-Runde auf (eine breite Kerze zählte als Tief und Hoch
zugleich). Nachgeprüft in `suche/ergebnis_chart_muster_nachpruefung.md`, das Urteil bleibt.

**Zeitebenen umgedreht und frühere Gewinnziele (22.12.2026, Kirons Fragen "kann man die trades nicht reversen" und "bessere take profits,
früher"):** Dieselben Einstiege in die andere Richtung mit getauschtem Stop und Ziel, dazu Ziele bei einem Viertel, der Hälfte und drei
Vierteln des Wegs. Ergebnis `suche/ergebnis_zeitebenen_umgedreht.md`, 0 von 24 bestanden. Umgedreht Gewinnfaktor 0,82 bis 1,06, den kleinen
Rest vor Kosten nehmen Spread und Gebühren. Frühere Ziele 0,69 bis 0,92 bei bis zu 78 % Treffern. Nicht mit anderen Zielen, Stops, Märkten oder
nur einer Richtung neu rechnen.

**Sieben andere Wege aus einer Suche mit zehn Helfern (22.12.2026, Kirons Wunsch "swarme mal diese Idee mit irgendwie 10 Agenten"):** Oft
getestete Marken, Fehlausbruch verwandter Märkte, Ausbruch nur in der Heimatzeit, Ausbruch aus der Ruhe, Landkarte der Lagen, Falle am
Halbjahres-Extrem und lernende Punkte, gesucht nur auf Kursen bis 2023. Ergebnis `suche/ergebnis_schwarm_wege.md`, 0 von 21 bestanden.
Der beste Weg (nur in der Heimatzeit) kam auf Gewinnfaktor 1,27 und 9 € im Monat bei 10 € je Trade, verlor aber 2021 bis 2023 und 2026, und
fast alles kam aus Gold und Silber. Damit gilt Chart-Trading mit festen Regeln an alten Hochs und Tiefs hier als beantwortet, es bringt keinen
Gewinn. Nicht mit anderen Märkten, Stops, Zeiten oder nur einer Richtung neu rechnen.

**Tracker, der früher aussteigt (22.12.2026, Kirons Wunsch "wenn sie einmal schon weiter oben waren ... noch ins Take-Profit gehen, bevor sie
ins Stop-Loss kommen"):** Der Stop folgt dem besten Gewinn auf die Hälfte, scharf nach einem Viertel oder der Hälfte des Wegs, mit und ohne
Ziel, auch mit Short statt Long. Ergebnis `suche/ergebnis_tracker.md`, 0 von 24 bestanden. Der frühe Tracker rettet bei Verlierern 1.085 R und
nimmt Gewinnern 980 R, aus −232 R werden −126 R. Umgedreht macht er es schlechter. Nicht mit anderer Grenze oder anderem Anteil neu rechnen.

**Neubau für Bots ohne Gewinn (22.12.2026, Kirons Wunsch, dass alles ohne Gewinn "nochmal in Verbesserung" kommt):** Rund 2.500 Fassungen je
Markt auf Kursen bis 2023, für Krypto, Gold, Yen, Pfund, Dollar-Paare und Indizes, dazu dieselbe Suche auf 24 erfundenen Märkten. Nur drei
Fassungen waren besser als Glück und wurden ab 2024 gerechnet. Ergebnis `suche/ergebnis_neubau.md`, 0 von 3 bestanden. Das Krypto-Band
auf 4-Stunden-Kerzen kam auf Gewinnfaktor 1,40 und 12 € im Monat bei 10 € je Trade und scheiterte nur knapp an der Zufallsprobe. Nicht mit
anderen Uhrzeiten, Kerzen, Coins oder Startzeiten neu rechnen, entscheiden können nur neue Kurse.

**Gold auf einmal besonders tief oder hoch (23.12.2026, Kirons Wunsch "wenn gold aufeinmal besonders tief ist oder besonders hoch
unterbestimmten Bedingungen das mann daraus trades machen könnte"):** Sechs Fassungen nach einem Sprung um einen ganzen normalen Tag oder weit
weg vom 20-Tage-Schnitt, mit Dollar, US-Terminen und Tagestrend als Bedingung, dazu zwei Rechenmodelle für Tag und Nacht. Ergebnis
`suche/ergebnis_gold_extrem.md`, 0 von 8 bestanden. Auf die Umkehr zu wetten verlor klar (Gewinnfaktor 0,59, schlechter als fast jeder
Zufallslauf). Mit der Bewegung gehen kam auf 1,48 und 7 € im Monat bei 10 € je Trade, scheiterte knapp an der Zufallsprobe und verlor vor
2024. Es wird ab 04.01.2027 nur nach vorn mitgezählt. Nicht mit anderen Schwellen, Haltezeiten oder Bedingungen neu rechnen.

**Riesenkomitee (24.12.2026, Kirons Auftrag "Verbesserung von Strategien, Verbesserung von Backtest-Analysen"):** 32 gerechnete Fassungen an
fast allen Bots, die wichtigen von zwei Programmen. Genau eine macht die Trades auf beiden Zeiträumen klar besser, die Groß-Box nur mit dem Tagestrend
(Gewinnfaktor 1,34 statt 1,12 ab 2024, 1,18 statt 1,06 von 2015 bis 2023, tiefster Rückgang 47 statt 67 R). Auf zwölf anderen Märkten half der
Filter nicht, es ist also vor allem eine Wette auf steigendes Gold. Die übrigen stehen in `suche/VERWORFEN.md` (Einträge vom 24.12.2026).
Vier Dinge gelten bis auf Weiteres, Kirons eigene Ideen sind immer ausgenommen:

- Keine neue Regel auf Bitcoin oder Ether per CFD, bis einer der drei Übungs-Bots sein Urteil nach 40 Trades hat (wohl Ende April 2027).
- Keine neue Regel aus denselben Devisen-Kerzen ohne neuen Grund oder neue Daten.
- Von den Index-Regeln tragen nur Williams %R und der Rücksetzer auf S&P und Nasdaq auch vor 2024 (527 Trades von 2015 bis 2023,
  Gewinnfaktor 1,32). Vorhersage-Modell, VIX-Sprung und der 4-Std.-Ausbruch auf DAX, FTSE und Nikkei verloren von 2018 bis 2023.
- Nachrichten sagen, wann es wackelt, aber nicht wohin. Von den 20 schlechtesten Tagen lagen 3 auf einem angekündigten Termin, so viele
  wie bei Zufall.

**Große Nachrichten als Startschuss (25.12.2026, Kirons Wunsch "wenn bestimmte News kommen, das dann gekauft wird" und "so spezifischer generell"):**
Alle Tagesnachrichten seit 2018, alle Trump-Beiträge seit November 2024 und 262 Berichte von Leerverkäufern, erst 17 Regeln, dann fünf genauere Muster zu
Zöllen, Abkommen, Gerichten, Rohstoff-Ausfällen und Trump über Iran. Ergebnis `suche/ergebnis_nachrichten_ereignisse.md`, 0 von 22 bestanden. Jeder großen
Nachricht zu folgen kostete 336 € bei 10 € je Trade. In 74 von 100 Fällen lief der Kurs vor dem Einstieg richtig, danach nur noch in 47. Übrig blieb eine schwache Spur, Öl nach
einem neuen Kriegsschock (36 Trades, 1,25, aber kaum besser als Öl an anderen Tagen), sie läuft als Übungs-Bot `oel-schock`. Nicht mit anderen Haltezeiten,
Themen oder Märkten neu rechnen, entscheiden können nur neue Nachrichten.

**Neue Strategie je Woche (25.12.2026, Kirons Wunsch "immer neue Strategien für neue News oder neuen Market"):** Der Baukasten, aus dem ein
News-Checker wählen könnte, ohne Nachrichten gerechnet. Ausbruch über 24 Stunden oder Rücksetzer, mit oder ohne Tagestrend, Ausstieg am Freitag, mit
festem Ziel oder laufen lassen, auf zehn Märkten seit 2015, vorher aufgeschrieben (Projektordner `wochen-system/rueckblick/`). 0 von 12 im Plus,
2024 bis 10/2026 Gewinnfaktor 0,85 bis 0,95. War die Richtung der Woche richtig, brachte ein Trade im Mittel +0,47 R, sonst −0,65 R. Ein
News-Checker müsste also in rund 58 von 100 Wochen richtig liegen, nur um bei null zu landen. Er wählt darum ab dem 04.01.2027 nur auf dem Papier
(`suche/wochen_regeln.py`). Nicht mit anderen Einstiegen, Stops oder Märkten neu rechnen, entscheiden kann nur die Zählung nach vorn.

**Verlierer nach der Zeit schließen (25.12.2026, einfacher Rückblick, 0 von 2).** Neun Bots, 5.774 Trades seit 2022. Wer nach der halben üblichen
Haltezeit nie +0,25 R hatte und unter null steht, wird geschlossen: 2024 bis 10/2026 −73 R gegen den Bot (p 0,65). Eine 2022/23 gelernte
Tabelle aus Stand, bestem Stand und Zeit: −14 R (p 0,46). An jeder Marke von −0,75 bis +3 R bringt der Rest eines Trades im Schnitt noch
Gewinn, 2015 bis 2018 auch. Die besten 5 von 100 Trades machen den ganzen Gewinn. Frühere Ausstiege nicht wieder prüfen.

**Verkettete Nachrichten (25.12.2026, Kirons Wunsch "andere Schlagzeilen verbunden über die Zeit mit bestimmten anderen Schlagzeilen"):** Weltweite
Nachrichten-Zählung seit 2014 (GDELT), 264 Signale, 32 Geschichten, 88 Märkte, fünf lernende Verfahren und ihr Mittel, dazu die Frage nach der Schwankung.
Ergebnis `suche/ergebnis_nachrichten_ketten.md`, 0 von 13 bestanden. Eine Geschichte kündigt die nächste ein wenig an (Blockade vor Öl und Gas), der Kurs weiß es
dann schon. Das beste Verfahren brachte 91 € in drei Jahren, und das nur wegen eines Öl-Trades (+100 €) elf Tage vor dem Iran-Krieg. Nicht mit anderen Schwellen,
Fenstern, Paaren oder Märkten auf denselben Jahren neu rechnen.

**Fehler-Suche in den Nachrichten-Trades** (Kirons Auftrag vom 25.12.2026, 15:41 UTC). Ergebnis `suche/ergebnis_nachrichten_fehler.md`. Bei den 72 größten von 325 Verlusten
wurden Zölle, Angriffe oder Drohungen meist binnen zwei Tagen zurückgenommen, oder der Kurs war schon gelaufen. Das zweite gilt für Gewinner fast genauso oft. Vier Weglass-Regeln
aus den Jahren bis Juni 2025 halfen danach in der erwarteten Richtung, aber keine ist belegt, und der Rest bleibt im Minus.

**Nachrichten und Währungen** (Kirons Auftrag vom 25.12.2026, 16:03 und 16:04 UTC). Ergebnis `suche/ergebnis_nachrichten_devisen.md`, 0 von 4 bestanden, eine Regel ist knapp dran. Statt Schlagzeilen zu
lesen, misst sie, ob eine Nachricht den zweijährigen Zins einer Währung springen ließ, und folgt ihm fünf Tage. 188 Trades ab 2024, Gewinnfaktor 1,30, p 0,029, nach Holm 0,10. Geplante Zahlen stecken nach fünf Minuten
im Kurs, Kriege und Zölle nach einem Tag. Vor 12 von 73 Trump-Beiträgen liefen die Kurse ungewöhnlich stark (üblich sind rund 4), meist war die Nachricht schon bekannt.
Wirklich auffällig ist der 23.03.2026.

**Gold-Bots an Nachrichten anpassen** (25.12.2026, 0 von 2 bestanden). Vier von fünf Verlusten in den 14 schlechtesten Gold-Wochen kamen ohne Nachricht, Gold lief dort nur hin und her. Nach einem Verlust
auf den nächsten Ruck warten (+56 R gegen gleich viel weniger Einsatz, p 0,25) und ein monatlich lernender Einsatz (p 0,29) schlugen den Zufall nicht, auf 80 echten Demo-Trades lag die erste Regel falsch herum.
Bei der ersten Nachricht gegen den Trade schließen hätte 109 R gekostet. Nicht mit anderen Ruck-Grenzen neu rechnen.

**Gewinne in Stufen sichern** (Kirons Idee vom 25.12.2026, einfacher Rückblick, 0 von 5). 16 Strategien, 5.947 Trades von 2024 bis 10/2026. Ist +1, +2 oder +3 R erreicht,
liegt der Stop auf dieser Stufe: −408 R, Gewinnfaktor 1,08 statt 1,24, denn 296 der 298 besten Trades wären früher zu. Mit 0,5 R Luft −343 R, Stufen nach Größe je Bot
−372 R, spät und locker (+3/+5/+8 R) −54 R, je Bot die beste aus 35 bis 2023 gelernt −154 R. Stufen, Nachziehen und Stop auf Einstand nicht wieder prüfen.

**Bei +1 R nach den letzten 30 Kerzen entscheiden** (Kirons Idee vom 25.12.2026, 0 von 5). Dieselben Trades, gelernt bis 2023, Kerzen in 5 Minuten und 1 Stunde. Beim
Rückfall auf +1, +2, +3 R bringt die feste Regel −182 €, die gelernte −657 €, ähnliche Bilder −1.230 €. Direkt bei +1 R −539 und −509 €. Mit 20 Kerzen dasselbe. Nicht
wieder prüfen.

**Trade laufend führen** (Kirons Wunsch vom 25.12.2026, 0 von 7). Alle 15 Minuten Markt und Trade neu bewertet. Kürzer −484 und −776 €, länger +117 bis +186 €, immer
länger ohne Hinsehen +184 €. Früher aussteigen lohnt erst ab etwa 10 % Wissen über den Rest, gemessen wurde unter 1 %.

**Schwache Bots weglassen** (25.12.2026, Auskunft). Die fünf Bots der Echtgeld-Liste mit Minus in 2022 und 2023 weggelassen: 34 statt 54 € im Monat ab 2024 bei gleichem
Rückgang. Fünf weitere Bots dazu: 70 € und kleinerer Rückgang (285 statt 370 €). Ein Bot geht nur über seine Abschalt-Linie, nicht über einen Rückblick.

**Chance vor dem Einstieg** (Kirons Wunsch vom 25.12.2026, 0 von 11). Rund 1.100 Fassungen auf 21 Märkten, eine für alle, je Gruppe oder je Markt, angesagte Gewinnchance
für 5.947 Trades, 24 Kerzenmuster und 6 Nachrichten-Gründe als Zusatzgrund. Beste Fassung +371 € (p 0,089, Holm 0,98). Die Ansage trifft grob, aber das Fünftel mit der
kleinsten Chance verdient am meisten. Eine Spur blieb, der US100 und sein Ausbruch aus der Stunde vor dem US-Börsenstart, nur mit Orders, die vorher liegen. Sie wird ein
Übungs-Bot.

**Gewinn gegen Verlust je Markt** (Kirons Wunsch vom 25.12.2026). Sieben Strategie-Arten, 53.244 Fassungen, 21 Märkte. Die Kosten je Trade erklären das Ergebnis fast
allein (Rang −0,94). Währungen sind nicht besser als erfundene Zufallswelten, Gold, Indizes und Krypto etwas. Ein weiter Stop und längeres Halten verbessern den
Gewinnfaktor auch in Zufallswelten, sie sparen nur Kosten. Drei daraus gebaute Regeln 0 von 3 (bestes Ergebnis +391 €, p 0,30).

**Rote Märkte umdrehen** (Kirons Wunsch vom 25.12.2026, 0 von 6). Dieselben Trades auf 21 Märkten umgedreht, dreimal anders (ganz, nur die Seite, nur Stop und Ziel). Die
sieben teuersten Währungen verlieren umgedreht 13.470 statt 16.446 €, davon 14.321 € Kosten. Auf billigen Märkten wird aus Plus ein Minus. Nicht wiederholen. Seitdem gilt
die Kostenregel (`CLAUDE.md` Regel 15).

**Wöchentlicher Marktprüfer je Bot** (Kirons Wunsch vom 25.12.2026, 0 von 3). Drei Fassungen sagen vor jeder Woche voll, halb oder Pause, gelernt aus Trend, Unruhe,
Angst, Zinsen, Dollar und Nachrichten. Der tiefste Rückgang sank von 33 auf 23 R, der Gewinn aber auch von 661 auf 573 R. Es wird ab 04.01.2027 nur nach vorn mitgezählt.
Nicht mit anderen Merkmalen, Stufen oder nur für Gold neu rechnen.

**Gold steht still, erkennen oder handeln** (25.12.2026, durchgefallen). Acht Melder für die nächsten 1 oder 5 Tage, der beste mit 53 von 100 richtigen Warnungen,
verlangt waren 60. Umkehr am Rand 0 von 24, auch vor Kosten im Minus, weil Gold danach öfter ausbricht. Zum Ausbruch selbst
siehe Ruhige Goldwochen, zweite Runde, das Urteil auf 2009 bis 2014 zählt nicht.

**Kurze Chancenfenster mit einem Tor** (25.12.2026, durchgefallen). Ausbruch aus 10 Tagen nach einem Ruck, nur solange die Bewegung höchstens 3 Tage alt ist. 21 Märkte
01/2022 bis 10/2026: Gewinnfaktor 0,86 (853 Trades), nur mit vielen Nachrichten 1,02 (325). Auf zehn Coins 1,60 und formal bestanden, aber der ganze Gewinn kam aus einer
Woche im November 2024. Sechs Siebe halbierten Verluste und Gewinne zugleich.

**Nachrichten anders lesen** (Kirons Auftrag vom 25.12.2026, 15:28 und 15:31 UTC). Ergebnis `suche/ergebnis_nachrichten_anders.md`. Nicht gefragt, ob eine Meldung gut oder schlecht ist, sondern
was für ein Sprung das ist. 18 Fassungen auf 2.989 US-Aktien, 569 Coins und zwei Indizes, 1 bestanden (Coin 24 Stunden nach einer neuen Aufnahme bei Binance oder Upbit 7 Tage leer verkaufen, 144 Trades,
Gewinnfaktor 1,94). Die versiegelte Gegenprobe an Bithumb und Coinbase ist durchgefallen (1,35, mit echten Kursen von Capital.com 0,86), darum kein Bot. Als Lesehilfe bleibt: Nach einem Absturz mit
schlechten Quartalszahlen steht nach 20 Handelstagen nur jede zwölfte Aktie wieder auf dem alten Kurs. Nicht mit anderer Schwelle, Haltezeit oder Börse auf denselben Jahren neu rechnen.

**Aus Minus-Trades noch Gewinn holen** (Kirons Auftrag vom 25.12.2026, 16:52 UTC). Ergebnis `suche/ergebnis_gegeneinander.md`, durchgefallen. In den Lernjahren verlor noch einmal einsteigen immer, Umdrehen am
Stop brachte rund null. Die einzige Spur, eine Position schließen, wenn der Stop eines gegenläufigen Bots fällt (+50 R), kostete ab 2024 15 R (137 Positionen, p 0,85). Seit dem 26.12.2026 zählt der
Minus-Prüfer im Projektordner `verbesserung/minus-pruefer/` acht andere Ausgänge an den echten Demo-Trades nach vorn, mit festen Blicken bei 100, 200 und 400 Trades.

**Umdrehen nur im passenden Moment, länger drinbleiben, nachlegen** (Kirons Aufträge vom 25.12.2026, 17:28 UTC). Ergebnis `suche/ergebnis_umdrehen_wahl.md`. Umdrehen in den Trend (155 Trades, -9,3 R) und nach
einer gelernten Schätzung (372 Trades, -14,1 R) fielen ab 2024 durch. Früher aus dem Minus raus kostet umso mehr, je früher (nach 1 Stunde -175 R, nach 1 Tag -7 R), beim Comeback raus auch, länger drinbleiben als
der Bot bringt nichts. Bestanden hat Nachlegen: War ein Trade ein halbes R im Minus und schließt wieder ein Viertel R im Plus, ein zweiter Einsatz (695 Trades, Gewinnfaktor 1,61, ohne einen Ausreißer 1,49 und
+118 R). Daraus wurde der Übungs-Bot `nachlegen` (`docs/bots/nachlegen.md`): sieben Quellen auf billigen Märkten, nie teurer als der erste Kauf, höchstens vier zugleich. Das fertige Programm hat 01/2024 bis
10/2026 nachgehandelt, 491 Trades, +133 R, Gewinnfaktor 1,73, davon rund 33 R mehr als mit gleich viel mehr Einsatz auf alle Trades derselben Quellen (Gold +54 R, der Rest −21 R).

**Trades andersherum und nach 1 oder 4 Stunden raus** (Kirons Auftrag vom 25.12.2026, 17:56 UTC). Ergebnis `suche/ergebnis_umdrehen_stunde.md`, 0 von 6. Beim Einstieg alles umdrehen kostete ab 2024 -173 bis -246 R,
nach einer Stunde im Minus umdrehen -45 bis -52 R, ohne Kosten rund null. Nur mit Wissen von danach sähe es gut aus.

**Gezielter aussteigen an auffälligen Stellen** (Kirons Auftrag vom 25.12.2026, 18:01 UTC). Nur an 2015 bis 2018 und 2022 bis 2023 angesehen, dort half nichts, darum keine Regel und kein Urteil ab 2024. Was die Trades
nach dem Moment noch verdienten: 15 Minuten vor einem großen US-Termin +65,5 R (461 Trades), 60 Minuten davor +79,5 R, 30 Minuten danach +1,8 R, Tag schon eine übliche Spanne gelaufen +111,0 R (1.083), zwei Spannen -7,6 R (105),
drei Spannen vom 20-Tage-Schnitt weg +7,6 R (791), vier -4,9 R (213), Stop eines anderen Bots in derselben Richtung +17,8 R (662). Programm `erkunden/gezielt.py` im Projektordner `verbesserung/umdrehen-2026-12-25/`.

**Alle Strategien auf den billigen Märkten** (Kirons Worte vom 25.12.2026, 14:33 und 16:13 UTC). Vier Arten mit rund 1.100 Fassungen je Markt, ausgesucht mit 2015 bis 2018 und 2022/23, auf US100, US500, Gold, Nikkei und Dollar/Yen.
Übrig blieb der Ausbruch aus dem 2-Std.-Band auf US100, US500 und Dollar/Yen (ab 2024 343 Trades, Gewinnfaktor 1,52). Dazu der US100 vor dem Börsenstart (760 Trades, 1,18, Zufall nicht geschlagen, p 0,17). Beide üben seit dem
28.12.2026 auf Demo (`band-ausbruch2h`, `us100-vorboerse`). Mit denselben Kerzen nicht noch einmal nach anderen Einstellungen suchen.

**Rückgänge des ganzen Kontos zerlegen** (Kirons Auftrag vom 25.12.2026, 18:03 UTC). 16 Bots zusammen auf 1.000 €, gelernt an 2015 bis 2018 und 2022/23, Urteil 01/2024 bis 10/2026, 1 von 6 bestanden. Der tiefste Rückgang (326 €) ist so
tief wie bei zufällig gemischten Wochen (293 €), eine schlechte Woche sagt nichts über die nächste. Gold-Trades auslassen, wenn andere Gold-Trades schon weit vorn liegen, sparte in den Lernjahren 447 € und hätte danach 1.420 € gekostet.
Auch Einsatz teilen, früh dabei verdoppeln und nicht in Verlierer einsteigen fielen durch. Bestanden hat eine feste Aufteilung, vier Gold-Bots mit halbem und alle unabhängigen Bots mit 1,5-fachem Einsatz: gleicher Gewinn (103 € im Monat), üblicher
Rückgang 236 statt 298 € (Holm 0,036). Das ist eine Frage der Aufteilung auf einem gemeinsamen Konto, kein Demo-Bot ändert seinen Einsatz.

**Ruhige Goldwochen, zweite Runde** (Kirons Auftrag vom 25.12.2026, 18:01 UTC). Der Gold-VIX gegen die echte Schwankung ist als Melder nur 47 bis 63 von 100 Mal richtig. Halber Einsatz an gewarnten Tagen verfehlte die Glücks-Hürde (p 0,09)
und zählt ab dem 04.01.2027 auf Papier. Gold gegen Dollar, Yen und Silber zurückwetten fiel durch (Gewinnfaktor 0,74). Ein Kauf im ruhigen Aufwärtstrend verdient nur, weil Gold steigt. Der Ausbruch nach drei Schwüngen im Handelstag ist ab 2024
im Plus (206 Trades, Gewinnfaktor 1,31), brachte dem ganzen Konto aber nur 2 € im Monat und keinen kleineren Rückgang, darum kein weiterer Gold-Bot. Neu ansehen, wenn ein Gold-Bot sein Urteil nicht besteht. Das frühere
Urteil auf 2009 bis 2014 zählt nicht.

**Muster für besonders hohen Einsatz** (Kirons Auftrag vom 25.12.2026, 18:58 UTC). Ergebnis `suche/ergebnis_hoher_einsatz.md`. Fünf Muster vor dem Kauf (Markt wacht auf, früh dabei mit engem Stop, Angst lässt nach,
mehrere Ideen einig, drei von fünf Punkten) sahen in den Lernjahren gut aus (+10 bis +26 € im Monat auf 1.000 € gegen gleichmäßig verteiltes Mehr-Risiko). Ab 2024 waren es −16 bis +3 €, 0 von 5 bestanden. Mehr Einsatz trägt
nur beim Nachlegen auf Gold, in allen vier Zeiträumen +0,2 bis +0,3 R besser als andere Gold-Trades. Das ist kein blinder Test, der Übungs-Bot `nachlegen` zählt es. Neu ansehen, wenn er 50 Gold-Trades hat.

**Schatten-Schalter** (Kirons Auftrag vom 25.12.2026). Bots nur dann handeln lassen, wenn sie auf dem Papier gerade verdienen, mit Blick auf 1 Tag bis 26 Wochen, je Bot oder Gold als Gruppe, weiter oder gedreht. 65 Fassungen auf 2015 bis
2018 und 2022 bis 2023 gelernt, 0 von 4 im Urteil 01/2024 bis 10/2026 bestanden (Holm ab 0,62). Durchlaufen bringt 103 € im Monat auf 1.000 €, mit Schalter 61 bis 92 €. Eigene Ergebnisse erkennen ruhiges Gold nicht. Nicht erneut
auf denselben Jahren rechnen.

**Ruhige Goldwochen rückwärts zerlegt** (Kirons Auftrag vom 25.12.2026). 47 neue Zeichen vom Freitag davor auf 2015 bis 2019 und 2022 bis 2023 gesucht, fünf fielen auf (Fed-Woche, Woche ohne Termine, Zins- und Realzins-Schwankung,
Dezember), 0 von 5 hielten 01/2024 bis 10/2026. Auch wer die Schwankung der Woche schon kennt, hat nur 61 von 100 Warnungen richtig und verdient nicht mehr, weil rund die Hälfte der Wochenspanne aus der Richtung der kleinen Schritte
kommt. Keine weiteren Melder für ganze ruhige Goldwochen aus Schwankung, Kalender oder Nachbarmärkten rechnen.

**Einsatz, der mitwächst** (Kirons Aufträge vom 25.12.2026, 18:37, 18:41 und 18:55 UTC). 16 Bots zusammen auf 1.000 €, Gold-Bots halb, der Einsatz wächst mit dem Konto. Von 01/2025 bis 10/2026 werden daraus im Rückblick 5.748 € (8,3 % im
Monat), mit halb so guten Bots 2.170 € (3,6 %). Mit halb so guten Bots und drei gezogenen Jahren fällt das Konto 40 % unter seinen Höchststand in so vielen von 100 Verläufen: fester Einsatz 9, Anteil am Konto 1, dazu ein Zehntel mehr nach je
10 % Gewinn (alle vier Wochen geprüft) 6, dazu 5 % mehr nach jeder guten Woche 28. Kiron wählte den Schritt nach 10 % Gewinn (19:06 UTC). Schon bei 8 %, mit größerem Schritt, mit Pause nach guten Phasen oder mit Prüfung alle ein oder zwei
Wochen wurde es nicht besser (0 von 6). US-Termine für alle Bots zu sperren betrifft 20 von 3.503 Trades und bringt nichts. Kein Demo-Bot ändert seinen Einsatz.

**Ausstiege in anderen Jahren und Richtung der Woche aus neuen Nachrichten** (Kirons Auftrag vom 25.12.2026, 18:48 UTC). Die Momente für gezielteres Aussteigen auch für 01/2024 bis 10/2026 gerechnet, Drinbleiben war wieder besser (vor großen US-Terminen über alle Jahre
+138 R, nach einer üblichen Tagesspanne +206 R). Vier neue Quellen für die Richtung der nächsten Woche, 0 von 5: Stimmung in 24 US-Zeitungen 51 % richtig, Überraschungen der Wirtschaftszahlen 53 %, Reden der Notenbanken 55 %, Wetten der Fonds 58 %, immer die übliche
Richtung 59 %. Weglassen lohnt erst ab 74 %. Die erste Stunde nach einem großen US-Termin zeigte in allen drei Zeiträumen in die richtige Richtung (+4, +36, +19 R), schlug den Zufall aber nicht (p 0,19) und zählt ab 26.12.2026 auf Papier.

**Das Plus nach US-Terminen zerlegt** (Kirons Auftrag vom 25.12.2026, 19:14 UTC, "versuche das Glück mitzunehmen"). Rund 40 Fassungen angesehen, um zu verstehen, woher das Plus kommt. Es entsteht nur in den ersten 24 Stunden nach
Fed, Inflation und Arbeitsmarkt und nur in der Richtung der ersten Stunde. Seit 2022 bei 5 € je Trade +1,93 € je Trade (400 Trades), dagegen +0,49 €, in denselben Stunden ohne Nachricht −0,22 €. Von 100 erfundenen Kalendern war ab 2022 keiner so gut,
2015 bis 2018 waren es 38. Zehn Termine brachten 571 von 773 €. Der Kurs selbst läuft nach der ersten Stunde nicht weiter, der Vorteil braucht den Einstieg eines Bots. Als Kopierer gerechnet 2024 bis 10/2026 Gewinnfaktor 2,0, 2022/23 2,2,
2015 bis 2018 1,1. Die vorher aufgeschriebene Hürde (eigener Anteil in allen drei Zeiträumen über null) ist an 2015 bis 2018 knapp gescheitert. Der Übungs-Bot `mit-nachricht` prüft es ab dem 11.01.2027 mit Spielgeld. Nicht erneut
auf denselben Jahren rechnen.

**Wie sucht man Regeln für das nächste Jahr aus?** (Kirons Auftrag vom 25.12.2026, 19:02 UTC). Zehn Arten auf 9.864 mechanischen Fassungen, sechs Märkte, je Jahr nur mit dem Wissen von damals (2018, 2019, 2022 bis 2026), 0 von 10
bestanden. Der beste Rückblick versprach bei 20 € üblicher Woche 544 € im Jahr und brachte im Mittel −36 €. Am nächsten kam, wer mehrere Belege zugleich verlangt (p 0,0055, nötig 0,005). Der Rückblick erkennt Verlierer gut und Gewinner kaum,
vom Anpassen kommt ein Zehntel an. Daraus entstand die Strategie-Werkstatt (`docs/bots/strategie-werkstatt.md`). Mit denselben Kerzen nicht noch einmal nach einer besseren Art auszusuchen suchen.

**Wann verdienen die Rücksetzer und Noise Nasdaq?** (Kirons Frage vom 26.12.2026, 08:23 UTC). 294 Trades nach Monat, Wochentag, Uhrzeit, Ruhe, Trend und VIX zerlegt, dann drei Zeichen und ein Einsatz nach Lage versiegelt geprüft, 0 von 4
bestanden (`suche/ergebnis_ruecksetzer_lagen.md`). Monate sind Zufall. In den nie angesehenen Jahren 2019 und 2021 waren gerade die Rücksetzer-Käufe die besten, die das Zeichen gestrichen hätte. Kein Bot ändert sich. Nicht noch einmal auf 2015 bis 10/2026 rechnen.

**Merkt man, wenn eine Strategie nachlässt?** (Kirons Worte vom 26.12.2026, 08:36 UTC). Zehn Maße mit gewürfelten Trades von 16 Bots verglichen. "Gewinnfaktor der letzten 20 Trades unter 1,0" trifft im ersten Jahr 77 von 100 Bots,
die noch halb so gut sind wie im Rückblick, und 78 von 100, die nichts mehr können. Am besten war die laufende Fehlsumme gegen den halben Vorteil. Daraus entstand der Vorteils-Wächter (`docs/bots/vorteil.md`), nur Anzeige.

**Verlierer aus dem Archiv umdrehen** (Kirons Worte vom 26.12.2026, 08:36 UTC). 562 Einträge durchgesehen, fünf genau andersherum gerechnet, 0 von 5 bestanden. Am besten war Gold weit weg vom 20-Tage-Schnitt mit der Bewegung (ab 2024
Gewinnfaktor 1,32 mit 90 Trades, besser als 83 von 100 Zufallsläufen). Mitgehen war bei Gold immer besser als Dagegenhalten, reicht aber nicht über den Anstieg von Gold selbst hinaus. Nicht mit anderen Grenzen auf denselben Jahren rechnen.

**Veraltet der Stop eines Bots?** (Anlass Gold-Idee 4, deren fester Stop 2026 viel zu eng war). Bei allen 17 Bots mit Trade-Liste ist der Stop so weit wie 2022, gemessen an der üblichen Stundenbewegung. Nur `uebung-gold-hoch15` hat einen
festen Anteil vom Kurs, ein mitwachsender Stop war dort nicht besser.

**Wer verkauft gerade und warum?** (Kirons Auftrag vom 01.01.2027, 22:25 UTC). Ergebnis `suche/ergebnis_anleger.md`. Drei Zeichen für den Einsatz, 0 von 4 Fassungen ganz bestanden. Eines reicht fürs Papier. Steigt Gold an einem schlechten
Börsentag, flüchten die Leute ins Gold, und Käufe auf Aktien-Indizes brachten in den fünf Tagen danach ab 2024 +0,29 R je Trade. Fällt Gold mit, wird alles verkauft, und es waren +0,03 R (sonst +0,09). Mehrgewinn 5,7 € im Monat auf 1.000 €, p 0,028, nach
Holm 0,11. Es zählt ab 04.01.2027 an den Demo-Trades mit (`suche/VORAB_anleger_papier.yaml`), Blicke am 05.07.2027 und 03.01.2028. Ob an der Terminbörse Wetten geschlossen oder eröffnet werden, half nicht (−2,1 €). An 73 von 100
Verkaufstagen seit 2024 fiel Gold mit, 2015 bis 2018 waren es 36. Nicht noch einmal auf denselben Jahren rechnen.
