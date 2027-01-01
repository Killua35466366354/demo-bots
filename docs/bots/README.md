# Die Bots von demo-bots

Die Beschreibung jedes Bots steht in seiner eigenen Datei in diesem Ordner. Die Übersicht mit Links steht in
`CLAUDE.md` unter "Die Bots einzeln". Welcher Bot auf welchem Konto handelt, steht nur in
`journal/konten.json` und `python -m suche.mitnutzer`.

Gruppen (Stand 01.01.2027). Es handeln 32 Bots, darunter ein Zwilling (`gold-ausbruch4h-vier`), neun Übungs-Bots mit eigenem Einstieg (`oel-schock` ab dem 11.01.2027, `us100-vorboerse` und `band-ausbruch2h` ab dem 28.12.2026) und sechs, die nur andere
Bots kopieren (`v1-regelmaessig`, `verbund`, `gold-karte`, `wochenplan` ab dem 03.01.2027, `mit-nachricht` ab dem 11.01.2027, `nachlegen`). `spaetmelder-short` eröffnet seit dem 31.12.2026 nichts Neues, weil seine Kursquelle ruht. Sieben ruhen und kommen nicht zurück (`krypto-bollinger`, `r6-london-gbpusd`, `scalp-j225`, `krypto-ausbruch4h`, `buendel9`, `gold-buendel`, `v1-wachsend`). Die laufenden Zahlen stehen in `journal/vergleich.md`, wie gut die alten
Tests waren, in `suche/VERWORFEN.md` und `suche/VERWORFEN_MARKEN.md`.

## Wofür jeder Bot da ist (25.12.2026)

Kirons Wort vom 25.12.2026 09:10 UTC: bewerten, verwerfen oder behalten und überlegen, wie man jeden richtig verwendet. Maßstab und
Zahlen liegen im Projektordner `bot-rat/2026-12-25-auslese/`. „Plan“ ist die Hälfte des Rückblicks 11/2024 bis 10/2026 nach allen Kosten, bei
5 € Risiko je Trade. Ein Plan ist keine Zusage.

| Bot | Aufgabe | Plan im Monat |
|---|---|---|
| **Weg zu echtem Geld** | *stehen auf der Liste für das eine Bot-Konto* | |
| `gold-grossbox` | Hauptverdiener, handelt am häufigsten. Öffnet seit dem PR vom 25.12.2026 nur noch Trades mit dem Tagestrend, weil er mit allen Trades seine Kosten nur 1,6-fach (ab 2022) und 1,9-fach (ab 2024) verdiente, zu wenig für Regel 15 in `CLAUDE.md`. Mit dem Trend sind es 2,6-fach und 3,5-fach. Seine 100 Trades zählen neu, echtes Geld höchstens ab Februar | 13 € |
| `gold-zonen` | Gold an Zonen, wenige Trades mit weitem Ziel | 5 € |
| `gold-cb` | seltene große Gewinne in Gold, Urteil nach eigenem Plan Ende Januar | 2 € |
| `gold-ausbruch4h` | ruhiger Gold-Bot mit weitem Stop, die Kosten sind fast null | 2 € |
| `scalp-us100` | schneller Bot am Nasdaq zur Eröffnung, unabhängig von Gold | 6 € |
| `scalp-de40` | dasselbe am DAX. Leidet am meisten unter langsamen Käufen | 4 € |
| `modell-indizes` | sagt den nächsten Tag für fünf Indizes voraus. Muss ab dem 11.01. zeigen, dass er mehr kann als montags kaufen | 4 € |
| `vix-sprung` | kauft Indizes am Tag nach einem Angst-Sprung | 2 € |
| `welt-ausbruch4h` | DAX, FTSE und Nikkei als Gegengewicht zu Gold. Der schwächste der Liste | 1 € |
| **Reserve** | *Vorteil im Rückblick, aber zu selten oder zu jung für ein Urteil* | |
| `tokio-usdjpy` | der einzige Währungs-Bot, unabhängig von Gold und Indizes | 6 € |
| US500-, US100- und Dow-Rücksetzer | kaufen kleine Rückschläge im Aufwärtstrend | zusammen 1 € |
| `r7-nasdaq-noise-long`, `williams-us` | dasselbe mit anderem Signal, sehr selten | zusammen 1 € |
| `spaetmelder-short` | der einzige Bot, der auf fallende Aktien setzt, eröffnet seit dem 31.12.2026 nichts Neues (Kursquelle ruht) | noch keine Zahl |
| fünf `uebung-*` | neue Ideen auf Gold und Krypto, erstes Urteil nach 15 Trades | zusammen 16 € |
| `gold-praezise` | macht die Trades der Groß-Box einzeln nach, nimmt den Gewinn früher (alles bei 1,5 R) und meidet die US-Termine | 3 € |
| **Messen** | *beantworten eine Frage* | |
| `v1-regelmaessig` | zeigt, wie 1.000 € mit 2 % Einsatz wachsen, wenn nur regelmäßige Bots kopiert werden | eigenes Konto |
| `verbund` | misst, ob ein kluger Einsatz je Trade mehr bringt als ein fester | eigenes Konto |
| `gold-karte` | misst, ob eine monatlich lernende Karte die klar schlechten Gold-Trades erkennt | 15 € auf 500 € |
| `wochenplan` | misst, ob der News-Checker die Woche richtig einschätzt. Kopiert 15 Bots mit halbem, vollem oder 1,5-fachem Einsatz | die 15 Bots zusammen, der Plan selbst zählt mit 0 € |
| `nachlegen` | misst, ob ein zweiter Einsatz auf Trades, die aus dem Minus zurückkommen, mehr bringt als überall mehr Einsatz | 9 €, davon rund 2 € eigener Anteil |
| `mit-nachricht` | misst, ob Trades in die Richtung, in die der Markt nach einer großen US-Zahl lief, wirklich mehr bringen | 6 €, davon rund 3 € eigener Anteil |
| `gold-ausbruch4h-vier` | misst, ob vier Startzeiten ruhiger sind als eine | wie das Original |
| `oel-schock` | der erste Bot, den der Welt-Checker startet. Misst, ob Öl nach einem Kriegsschock mehr bringt als Öl an anderen Tagen | 1 € |
| `us100-vorboerse` | misst, wie gut der Broker Orders zum Börsenstart am billigsten Markt ausführt. Daran hängt, ob der Vorteil echt ist | 7 € |
| `band-ausbruch2h` | geht auf US100, US500 und Dollar/Yen mit einem kräftigen Ausbruch mit. Misst, ob die beste Fassung der Suche auf den billigen Märkten hält | 5 € |
| **Kirons Hand** | | |
| `pine-k5` | liefert Kiron Einstiege, er macht den Ausstieg. Zählt nie in der Bot-Summe | |

Verworfen am 25.12.2026: `krypto-bollinger`, `r6-london-gbpusd` und `scalp-j225` haben im Rückblick nach Kosten keinen Vorteil. `krypto-ausbruch4h` auch, er
ruhte schon. `gold-staffel` und `v1-wachsend` sind durch `gold-praezise` und `v1-regelmaessig` ersetzt, `buendel9` und `gold-buendel` durch das Programm
für das eine Bot-Konto. Alle vier Minus-Bots andersherum verlieren auch (`bot-rat/2026-12-25-muster/`).
Wer als Nächstes geht, entscheiden die festen Regeln nach 15 und 40 Trades, nicht ein schlechter Tag.

## Gruppen

- **Kern und Kombi** (Test bestanden): US500- und US100-Rücksetzer, Nasdaq Noise-Band, Vortag EUR/USD, GBP/USD, GBP/JPY. Vortag
  GBP/JPY ist seit dem 22.11.2026 beendet (Kirons Wort, größtes Minus, `BEENDET` in `suche/r6_bots.py`), Vortag EUR/USD
  und GBP/USD seit dem 12.12.2026 (Kirons Wahl "Beenden" nach der 1-Minuten-Prüfung mit 0 von 8). Ihre Trades zählen in
  Kombi und Gruppe weiter.
- **Labor** (knapp durchgefallen, läuft auf Kirons Wunsch): Dow-Rücksetzer, London GBP/USD (verworfen am 25.12.2026). Noise USD/JPY ist seit dem
  30.11.2026 abgelöst (Gewinnfaktor 0,42 nach 15 Demo-Trades).
- **Mess-Bot:** Vortag EUR/USD mit 1-ATR-Stop. Misst nur, wird nie verbessert. Seit dem 12.12.2026 beendet, zusammen mit
  Vortag EUR/USD und GBP/USD.
- **Gold:** `gold-cb`, Groß-Box, `gold-praezise`, `pine-k5`, `gold-zonen`, `gold-ausbruch4h`. Sechs Bots auf einem Markt,
  sie verlieren oft gemeinsam. `gold-praezise` (Übungs-Bot, Kirons Wort vom 25.12.2026) macht die Trades der Groß-Box mit dem Tagestrend nach und löst die
  Gold-Staffel ab, die nichts Neues mehr öffnet (13 Demo-Trades, Gewinnfaktor 0,62). Vor einem weiteren Gold-Bot erst diese auswerten. `pine-tp3` ist seit dem 22.11.2026
  abgeschaltet (Kirons Wort, der Bot mit dem größten Minus, 48 Demo-Trades, Gewinnfaktor 0,52). Er öffnet nichts Neues,
  ein offener Trade läuft nach seinen Regeln zu Ende. In der festen Gruppe aller Bots zählen seine Trades weiter.
  `pine-k5` ist ein Hand-Bot (`suche/VORAB_aufstieg_regel.yaml`, Kirons Wort vom 10.12.2026): Kiron macht den Ausstieg
  selbst. Er steigt nur allein auf, mit allen Trades, und zählt im strengeren Teil von Gruppe und Kombi nicht mit.
  Bis zum 11.12.2026 rechnete der Schatten-Zwilling `gold-grossbox-weiter125` mit (Groß-Box mit 1,25-fachem Stop,
  keine Order, `gold/grossbox_zwilling.py`, `suche/VORAB_gold_grossbox_weiter125.yaml`, Kirons Wahl vom 19.11.2026).
  Er endete früh nach `suche/VORAB_zwilling.yaml` (Gewinnfaktor 0,60 nach 25 Trades, `suche/zwillinge.yaml`).
  Ab dem 13.12.2026 wird auf den Trades von Groß-Box und `gold-zonen` nur gezählt, ob die Unruhe-Sperre sie verboten
  hätte (`suche/VORAB_unruhe_gold_vorwaerts.yaml`, Kirons "ja" vom 12.12.2026). Kein Bot ändert sich, erster Blick
  frühestens am 05.07.2027.
  Neben `gold-ausbruch4h` handelt ab dem 24.12.2026 sein Zwilling `gold-ausbruch4h-vier` mit vier Startzeiten auf
  Account 7 (Kirons Wahl vom 22.12.2026, `suche/VORAB_gold_ausbruch4h_vier.yaml`).
- **Scalper** (Test durchgefallen, läuft auf Kirons Wunsch): Nasdaq, DAX, Nikkei (verworfen am 25.12.2026).
- **Seit 19.11.2026:** `welt-ausbruch4h`, der 4-Std.-Ausbruch auf DAX, FTSE und Nikkei (Kandidat, Kirons Wahl).
- **Seit 20.11.2026:** `krypto-bollinger`, Bollinger und RSI auf Bitcoin und Ether umgedreht (Test durchgefallen,
  Kirons Wahl "die paar stärksten zu erst" aus dem Schatten direkt als Demo-Bot). Dazu `modell-indizes`, das
  Vorhersage-Modell auf US500, US100, DAX, FTSE und Nikkei (Kandidat, Kirons Wahl "Modell Indizes, jetzt bauen").
  Dazu `vix-sprung`, der Tag nach einem VIX-Sprung auf denselben fünf Indizes (Kandidat in Durchgang 1, Kirons Wunsch
  "baue danach aber weiter aus"). Dazu `williams-us`, Williams %R auf US500 und US100 (nicht bestanden, unter 100
  Trades, derselbe Wunsch). Dazu `krypto-ausbruch4h`, der 4-Std.-Ausbruch auf Bitcoin und Ether (nicht bestanden,
  2026 im Minus, derselbe Wunsch). Dazu `buendel9`, das Bündel aus 9 Bots auf "Vortag USDJPY". Es hat kein eigenes
  Signal und kopiert die Trades von 9 anderen Bots (Kirons Wahl "Ein Konto mit 9 Bots").
- **Seit 26.11.2026:** `gold-buendel`, das Gold-Bündel auf "Vortag USDJPY". Es kopiert die drei Gold-Bots aus
  `buendel9`, der seitdem nur noch die sechs anderen kopiert (Kirons Wahl "Zwei Bündel auf einem Konto"). Dazu
  `v1-wachsend`, V1 mit wachsendem Einsatz auf Account 3 neben dem Bollinger-Bot Krypto. Er kopiert alle 9 Bots von V1
  mit 2 % des eigenen gedachten Kontostands (Kirons Wahl "Eigener Demo-Bot auf Account 3"). Seit dem 25.12.2026 ruht er, und
  `v1-regelmaessig` kopiert auf demselben Konto nur noch drei Bots, die regelmäßig verdienten (Kirons Wort vom 25.12.2026, Übungs-Bot).
- **Seit Dezember 2026:** `spaetmelder-short`, Short nach Spätmeldung auf Account 1 (Test H2 im Repo portfolio-manager
  bestanden, aber knapp, unter 100 Fälle). Er verkauft eine Aktie nach einer NT 10-Q oder NT 10-K und kauft US500 im
  gleichen Dollarwert, 60 Handelstage lang (Kirons Wahl "Ja, Demo-Bot bauen"). Erster Bot mit Aktien.
  Dazu `tokio-usdjpy`, der erste Ausbruch aus der Tokio-Spanne auf Dollar/Yen, Account 7. Die Regel ist aus einem
  öffentlichen Konto abgelesen und danach verbessert, der Test ist bestanden, 2026 aber schwach (Kirons Wahl vom
  22.12.2026 "Auf Demo testen"). Er zählt nicht in der festen Gruppe.
  Dazu `verbund`, der Verbund-Bot auf Account 3. Er kopiert 19 Bots und setzt je Trade anders viel ein, nach Zeitplan, Einigkeit der
  Strategien und zur Probe nach dem Weltcheck (Kirons Auftrag vom 23.12.2026). Übungs-Bot, er misst nur.
  Dazu `gold-karte` auf demselben Konto. Er kopiert die vier Gold-Bots und halbiert den Einsatz, wenn die Lage bisher klar schlecht war (Kirons Auftrag vom 25.12.2026).
  Dazu `wochenplan`, auch dort. Er kopiert 15 Bots, und der News-Checker sagt jede Woche je Markt und Richtung, was stärker und was schwächer läuft.
  Dazu `mit-nachricht` ab dem 11.01.2027, auch dort. Er kopiert 15 Bots, aber nur in den 24 Stunden nach Fed, Inflation oder Arbeitsmarkt und nur in die Richtung der
  ersten Stunde (Kirons Worte vom 25.12.2026). Beschreibung in [mit-nachricht.md](mit-nachricht.md).
- **Übungs-Bots seit Dezember 2026** (Regel 14, kein bestandener Test, Kirons Auftrag vom 23.12.2026 22:39 UTC):
  `uebung-gold-hoch15`, `uebung-gold-schub`, `uebung-krypto-us100`, `uebung-krypto-band4h` und `uebung-coinbase` auf dem
  Konto "US500". Sie zählen nie in Gruppe oder Kombi, rücken nie als Ersatz nach und steigen nur allein auf. Kiron hatte am
  18.11.2026 keinen achten Gold-Bot gewollt, sein Auftrag vom 23.12.2026 geht vor. Beschreibung in [uebung.md](uebung.md).
  Dazu `oel-schock` auf demselben Konto, der ab dem 11.01.2027 Öl kauft, wenn der Welt-Checker einen neuen Kriegsschock meldet (Kirons
  Worte vom 25.12.2026). Beschreibung in [oel-schock.md](oel-schock.md).
  Dazu `us100-vorboerse` auf Account 2, der ab dem 28.12.2026 den Ausbruch aus der letzten Stunde vor dem New Yorker Börsenstart handelt (Kirons
  Worte vom 25.12.2026, nur noch billige Märkte). Beschreibung in [us100-vorboerse.md](us100-vorboerse.md).
  Dazu `band-ausbruch2h` auf Account 4, der ab dem 28.12.2026 Ausbrüche aus dem Bollinger-Band auf US100, US500 und Dollar/Yen handelt.
  Beschreibung in [band-ausbruch2h.md](band-ausbruch2h.md).
  Dazu `nachlegen` auf Account 1. Er setzt mit 5 € ein zweites Mal auf einen Trade von sieben anderen Bots, wenn er aus dem Minus zurückkommt (Kirons Worte vom
  25.12.2026). Beschreibung in [nachlegen.md](nachlegen.md).
- **Kein Bot, nur Papier:** `gold-aufpasser` bewertet jeden Trade der vier Gold-Bots und zählt in Euro mit, was weniger Einsatz bei Warnung gebracht
  hätte (Kirons Worte vom 25.12.2026 19:14 UTC). Er handelt nicht und zählt bei den Bots nicht mit. Beschreibung in [gold-aufpasser.md](gold-aufpasser.md).
- **Kein Bot, nur Anzeige:** der Vorteils-Wächter (`suche/vorteil.py`) merkt, wenn ein Bot auf Demo die Trades nicht mehr so gewinnt wie im Rückblick
  oder ungewöhnlich lange gar nicht handelt (Kirons Worte vom 26.12.2026 08:36 UTC). Beschreibung in [vorteil.md](vorteil.md).
- **Standby seit 03.12.2026** (Kirons Wort "die zu viel Minus machen auf standby"): Vortag GBP/USD, Vortag EUR/USD, der
  Mess-Bot Vortag EUR/USD 1-ATR und `krypto-ausbruch4h`, alle Bots ohne Gold mit -2 R oder weniger seit Start. Die drei
  Vortag-Bots sind seit dem 12.12.2026 beendet (Kirons Wahl auf der Karte, `BEENDET` geht vor dem Standby, ihre Einträge
  in `suche/standby.yaml` bleiben als Beleg). Im Standby bleibt `krypto-ausbruch4h`. Seit dem 24.12.2026 ruhen dort auch `buendel9` und
  `gold-buendel` für die Probe des Bot-Kontos. Beide bleiben auch danach aus, dazu ruhen `v1-wachsend`, `krypto-bollinger`, `r6-london-gbpusd` und
  `scalp-j225` (Kirons Worte vom 25.12.2026).
