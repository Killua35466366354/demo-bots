# Schatten-Labor und Kombinierer

- Seit 20.11.2026 (Kirons Wunsch, Regeln `suche/VORAB_schatten.yaml`). Kein Bot liest ihre Dateien, keine Order.
- **Schatten-Labor** (`suche/schatten.py`): alle 52 Fassungen der sechs Runden auf `suche/rueckblick.py` zählen ab
  23.11.2026 ohne Order vorwärts, einmal im Monat auf neuen HistData-Kerzen (`nachladen`, `daten`, `zaehlen`). Neue
  Monate kommen als eigene Dateien nach `strategie-suche/daten/monate/`, die Grunddateien bleiben unverändert.
  Kandidat erst nach 100 Trades, 61 Tagen, Gewinnfaktor 1,3 und Holm über alle 52. Dann eine Karte an Kiron für
  einen Demo-Bot mit eigener VORAB-Datei. Nichts steigt von allein auf.
  Seit 20.11.2026 zählt `modell_breit` aus der Runde "Kirons Trade-Notizen" als 53. Fassung mit (Kirons Wahl,
  `suche/VORAB_schatten_modell_breit.yaml`, Holm dann über 53). Seit dem 22.12.2026 braucht ein Kandidat dazu einen
  zweiten, geeichten Glücksvergleich (`suche/VORAB_schatten_eichung.yaml`, VK-28), weil der erste mit zufälligem
  Vorzeichen zu freundlich ist. Das macht die Hürde nur strenger. `nachladen` holt dafür jeden Monat den DIX als neue
  Datei. Ein Trade von `modell_breit` zählt nur in Jahren, für die `gold/v2/termine.yaml` alle Termine hat.
- **Kombinierer** (`suche/kombinierer.py`, Schritt im 15-Minuten-Lauf): rechnet die Gruppe aller Bots und die
  Kern-Kombi als ein Konto mit 1.000 € und 10 € je R, ohne Grenzen und mit den Regeln eines echten Kontos
  (höchstens 3 offen, einer je Markt, Tagesstopp 3 %, Bremse 20 %). Die Trades kommen aus `suche/vergleich.py`
  (`sammeln`), es gibt keine zweite Liste. Ergebnis in `journal/kombinierer.md`. Fällt ein Bot mit schlechtem
  Gewinnfaktor aus der Gruppe, fehlen dort alle seine Trades. Seit dem 23.12.2026 nennt der Bericht ihn und zeigt dieselbe
  Rechnung mit ihm daneben (am 23.12. ohne `pine-tp3` +309 €, mit ihm +163 €). Seit dem 01.01.2027 beginnt der Bericht mit der Gruppe, wie sie für
  echtes Geld zählt, ohne `pine-k5` und ohne Hand-Ausstiege (`suche/VORAB_aufstieg_regel.yaml`, Gruppe `demo_streng`), und nennt
  die Zahl mit ihnen daneben (am 01.01.2027 −11 € ohne und +283 € mit).
- **Margin-Ampel** (seit 20.11.2026, Kirons Ja, `suche/VORAB_kombinierer_margin.yaml`): zwei weitere Regeln im
  Kombinierer. Ein Trade zählt nur, wenn die Margin aller offenen Trades mit ihm höchstens 30 % (zum Vergleich 50 %)
  des Kontostands ist. Margin = 10 € mal Einstieg durch Stop-Abstand durch Hebel (30 Devisen, 20 Gold und Indizes).
  Ein Vortag-Trade mit 2 bis 3 Pips Stop bindet so über 1.000 €. Die alten Regeln bleiben unverändert daneben.
  Seit dem 22.12.2026 zählt dafür der erste Stop eines Trades (`suche/VORAB_kombinierer_margin_stop.yaml`). Vorher nahm
  die Rechnung bei Pine-K5, TP3 und Gold-Staffel den nachgezogenen Stop, bei 83 von 232 Trades war der Abstand falsch.
- **Gold-Duo doppelt** (seit 25.11.2026, Kirons Wahl "g11", `suche/gold_duo.py`, `suche/VORAB_gold_duo_doppelt.yaml`):
  eine Zählung ohne Order als eigener Abschnitt in `journal/kombinierer.md`. Gold-Bot C/B und Pine-K5 zusammen auf
  einem gedachten Konto mit 1.000 €, jeder Trade mit der doppelten Größe des Demo-Trades. Es zählen nur Trades, die ab
  dem 25.11.2026 08:00 UTC eröffnet wurden. Der November davor (+207 €, fast alles an zwei Tagen mit fallendem Gold)
  zählt nicht. Ein Trade zählt nur, wenn sein Sicherheitsgeld bei Hebel 20 noch auf das Konto passt. Liegt das Konto
  30 % unter seinem Höchststand, ist die Zählung beendet. Urteil nach 100 gezählten Trades und 61 Tagen mit
  Gewinnfaktor 1,3. "reif" heißt nur eine Karte an Kiron. Kein neuer Bot, kein Konto, keine Zwillings-Regel berührt.
- **Zweite Kursquelle** (seit 22.12.2026, `suche/schatten_quelle.py`, `suche/VORAB_schatten_quelle.yaml`): HistData liefert
  seit dem 13.11.2026 keine neuen Kerzen. Hat HistData einen Monat nicht ganz, kommen die 5-Minuten-Kerzen von Capital.com
  (Lauf `schatten-kerzen.yml` im privaten Repo, am 3. des Monats, nur lesen). Nach `nachladen` prüft
  `python -m suche.schatten_quelle <Kursordner> <Kerzenordner> <JJJJ-MM>` sie gegen den Teil, den HistData hat, wirft
  Uhrzeiten weg, die HistData nie liefert, und legt sie als Monatsdateien ab. Fällt ein Markt durch, wird nichts übernommen.
  Die Teilmonate von HistData bleiben in `monate/teil/`, die Akte steht in `monate/quelle.json`.
- **Fremde Reihen** (seit 23.12.2026): 15 der 53 Fassungen lesen VIX, VIX3M, US-Zinsen (`DGS10`, `DGS2`, `DFII10`), DIX oder
  die Funding-Sätze von Binance. Bis dahin lud das Labor nur den DIX nach. Die anderen Dateien endeten am 18.11.2026 oder
  früher, neun Fassungen hätten ohne Warnung null Trades gezählt und vier falsche (gefunden vom Verbesserungs-Komitee, bevor
  zum ersten Mal gezählt wurde). `nachladen` holt Zinsen, DIX und Funding als neue Dateien nach
  `strategie-suche/daten/monate/`. Seit dem 31.12.2026 kommen die Zinsen vom US-Finanzministerium und VIX und VIX3M von Cboe
  (`suche/VORAB_schatten_reihen.yaml`), weil FRED keine Abrufe durch Programme erlaubt. Die Werte von Cboe liest `daten` jedes
  Mal frisch und legt sie nur in den Arbeitsordner, der darum nie im Repo oder im Kursordner liegen darf. Passt eine neue
  Quelle auf den gemeinsamen Tagen nicht zur Grunddatei, bricht `daten` ab. `daten/fred/` und `krypto/funding/` bleiben unberührt, denn ihre
  Prüfsummen stehen in versiegelten Regeldateien. `daten` nimmt die alten Werte von dort und hängt nur neuere Tage an.
  `zaehlen` bricht ab, wenn eine Reihe seit dem Zählbeginn mehr als 5 Tage ohne Wert ist (Funding 1 Tag), auch am Ende. Das
  Datum des letzten Werts steht in `suche/ergebnis_schatten.json` unter `fremde_reihen_bis`. Eine neue Reihe gehört in `REIHEN`
  in `suche/schatten.py`, ein Test vergleicht die Liste mit allen gezählten Fassungen.
