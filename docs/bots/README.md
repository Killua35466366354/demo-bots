# Die Bots von demo-bots

Die Beschreibung jedes Bots steht in seiner eigenen Datei in diesem Ordner. Die Übersicht mit Links steht in
`CLAUDE.md` unter "Die Bots einzeln". Welcher Bot auf welchem Konto handelt, steht nur in
`journal/konten.json` und `python -m suche.mitnutzer`.

Gruppen (Stand 25.12.2026). Es handeln 29 Bots, darunter ein Zwilling (`gold-ausbruch4h-vier`), sechs Übungs-Bots mit eigenem Einstieg und zwei, die nur andere
Bots kopieren (`v1-regelmaessig`, `verbund`). Vier stehen im Standby (`krypto-ausbruch4h`, `buendel9`, `gold-buendel`, `v1-wachsend`). Die laufenden Zahlen stehen in `journal/vergleich.md`, wie gut die alten
Tests waren, in `suche/VERWORFEN.md` und `suche/VERWORFEN_MARKEN.md`.

- **Kern und Kombi** (Test bestanden): US500- und US100-Rücksetzer, Nasdaq Noise-Band, Vortag EUR/USD, GBP/USD, GBP/JPY. Vortag
  GBP/JPY ist seit dem 22.11.2026 beendet (Kirons Wort, größtes Minus, `BEENDET` in `suche/r6_bots.py`), Vortag EUR/USD
  und GBP/USD seit dem 12.12.2026 (Kirons Wahl "Beenden" nach der 1-Minuten-Prüfung mit 0 von 8). Ihre Trades zählen in
  Kombi und Gruppe weiter.
- **Labor** (knapp durchgefallen, läuft auf Kirons Wunsch): Dow-Rücksetzer, London GBP/USD. Noise USD/JPY ist seit dem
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
- **Scalper** (Test durchgefallen, läuft auf Kirons Wunsch): Nasdaq, DAX, Nikkei.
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
- **Übungs-Bots seit Dezember 2026** (Regel 14, kein bestandener Test, Kirons Auftrag vom 23.12.2026 22:39 UTC):
  `uebung-gold-hoch15`, `uebung-gold-schub`, `uebung-krypto-us100`, `uebung-krypto-band4h` und `uebung-coinbase` auf dem
  Konto "US500". Sie zählen nie in Gruppe oder Kombi, rücken nie als Ersatz nach und steigen nur allein auf. Kiron hatte am
  18.11.2026 keinen achten Gold-Bot gewollt, sein Auftrag vom 23.12.2026 geht vor. Beschreibung in [uebung.md](uebung.md).
- **Standby seit 03.12.2026** (Kirons Wort "die zu viel Minus machen auf standby"): Vortag GBP/USD, Vortag EUR/USD, der
  Mess-Bot Vortag EUR/USD 1-ATR und `krypto-ausbruch4h`, alle Bots ohne Gold mit -2 R oder weniger seit Start. Die drei
  Vortag-Bots sind seit dem 12.12.2026 beendet (Kirons Wahl auf der Karte, `BEENDET` geht vor dem Standby, ihre Einträge
  in `suche/standby.yaml` bleiben als Beleg). Im Standby bleibt `krypto-ausbruch4h`. Seit dem 24.12.2026 ruhen dort auch `buendel9` und
  `gold-buendel` für die Probe des Bot-Kontos. `buendel9` bleibt auch danach pausiert, dazu ruht `v1-wachsend` (beides Kirons Wort vom 25.12.2026).
