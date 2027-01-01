# CLAUDE.md für das Repo demo-bots

Dieses Repo ist Kirons öffentliches Testlabor. Alle Bots handeln nur auf Demokonten von Capital.com, also mit Spielgeld.
Das private Repo `portfolio-manager` enthält das echte Depot und die ältere Forschung. Wer hier arbeitet,
liest zuerst diese Datei. Sie beschreibt den Stand der Projekt-Prüfung vom 11.11.2026.

## Feste Regeln

1. **Bots ändern nie ihre eigenen Regeln.** Jede Änderung kommt als Pull Request. Nur Kiron merged.
2. **Nie mergen, nie force-pushen, nie direkt auf `main` pushen.** Arbeite auf deinem eigenen Zweig.
3. **Kein Claude platziert, ändert oder storniert Orders.** Orders kommen nur aus den Bots nach ihren festgelegten Regeln.
   Einen Workflow von Hand anstoßen nur mit Kirons Ja für genau diesen Fall.
4. **Tests werden vorab festgelegt.** Erst die Datei `suche/VORAB_<name>.yaml` schreiben, dann ihre Prüfsumme ins
   Protokoll, dann committen, erst danach mit echten Kursen rechnen. Nie nach dem Ergebnis nachbessern. Bei mehreren
   Varianten Holm über alle. Fürs Üben auf Demo mit neuen Strategien gilt Regel 14.
5. **Bewertung:** `suche/VORAB_bewertung_2024_26.yaml`. 2024 bis 2026 zählt am meisten, ältere Jahre sind Auskunft.
   Bestanden heißt mindestens 100 Trades, Gewinnfaktor ab 1,2, mit 1,5-fachen Kosten ab 1,0, beide Hälften und 2026
   über 1,0 und der Zufallsvergleich geschlagen. Seit Kirons Wort vom 25.12.2026 (12:33 UTC) wird für neue Rechnungen
   ab 2022 bewertet, 2015 bis 2018 ist der Vergleich, die Corona-Zeit bleibt draußen, und die Jahre bis 2014 werden
   nie gerechnet und nie gewertet, auch nicht als Gegenprobe. Eine eigene Hürde ersetzt diese Regel nie.
6. **Urteil über laufende Bots** (`suche/VORAB_wechsel.yaml`, für die Bots in `journal/konten.json`): Ein Bot wird abgelöst
   nach 15 Trades mit Gewinnfaktor unter 0,6 und nach 40 Trades unter 1,0. Liegt er nach 40 Trades zwischen 1,0 und 1,2,
   geht er nur, wenn ein bestandener Ersatz bereitsteht. Ein Bot mit festem Konto hat sein Urteil in seiner eigenen
   Regeldatei, meist 1,2 nach 40 Trades, und Kiron entscheidet. **Aufstieg zu echtem Geld**
   (`suche/VORAB_aufstieg_alle.yaml`, Kirons Wahl vom 18.11.2026 "2 Monate und 100 Trades", ersetzt dafür
   `suche/VORAB_aufstieg.yaml` mit 40 Trades und Kombi 60): jeder Bot allein, die Kombi der Kern-Bots und eine feste
   Gruppe aller Bots brauchen 100 Demo-Trades, mindestens 61 Tage, in den letzten 61 Tagen eine Summe über 0 und eine
   neuere Hälfte ohne Verlust. Gewinnfaktor 1,2 für die Kern-Bots und ihre Kombi, 1,3 für alle anderen und die Gruppe
   (1,4, seit mit `pine-tp3` ein Mitglied herausfiel, `pf_nach_ausfall`). Seit Kirons Wahl vom 21.11.2026 brauchen auch
   die drei Vortag-Bots allein 1,3 (`suche/VORAB_aufstieg_vortag.yaml`, alle drei sind inzwischen beendet). Mess-Bots
   und Zwillinge nie. Den Schritt zu echtem
   Geld entscheidet nur Kiron. **Bis zusammen 1.000 € echtes Geld** gilt für die Bots der Probe statt dieser Hürden
   `suche/VORAB_echtgeld_start.yaml` im privaten Repo (Kirons Wort vom 24.12.2026), darüber gilt diese Regel unverändert. Seit Kirons Wahl vom 10.12.2026 (`suche/VORAB_aufstieg_regel.yaml`) zählen
   Hand-Ausstiege nicht: Jeder Bot, die Kombi und die Gruppe müssen die Hürden auch ohne die Trades bestehen, die Kiron
   von Hand geschlossen hat. `pine-k5` ist ein Hand-Bot, steigt nur allein auf und zählt in Gruppe und Kombi nicht mit. Ein Schluss
   mit Quelle USER ist nur dann von Hand, wenn das Log des Bots keinen eigenen Schluss zeigt (der Abfänger schließt auch
   über die Schnittstelle). Seit Kirons Wahl vom 22.12.2026 (`suche/VORAB_prueftage.yaml`)
   zählen die Hürden nur an festen Prüftagen, nach 100, 200 und 400 gezählten Trades und frühestens an Tag 61. Ein Nein
   gilt bis zum nächsten Prüftag, ein Ja nur, solange die Hürden auch heute halten. Ist die Gruppe am 10.03.2027 nicht
   reif, endet sie als Weg zu echtem Geld, einzelne Bots und die Kombi zählen weiter. Verglichen wird immer
   der genaue Wert, gerundet nur die Anzeige (Gewinnfaktor 1,298 schafft 1,3 nicht). Jede reif-Karte nennt die
   Beweis-Zeile aus `suche/VORAB_beweiszeile.yaml` (Glück bei einem Blick und an allen Prüftagen, Chance mit kleinem
   Vorteil), gerechnet mit ganzen Tagen (`suche/VORAB_beweiszeile_tage.yaml`). Seit dem 22.12.2026 zieht `suche/vergleich.py`
   bei Bots, die ihr R ohne die Gebühr über Nacht buchen, diese Gebühr ab (`suche/VORAB_aufstieg_nachtgebuehr.yaml`, für
   Noise Nasdaq und den Short nach Spätmeldung `suche/VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml`). Ein neuer Bot bucht sie selbst
   (Feld `gebuehr_r`) oder kommt in eine neue Regeldatei, sonst wird `tests/test_listen_neuer_bots.py` rot.
   Vor jeder reif-Karte kommen seit dem 22.12.2026 noch zwei Prüfungen aus dem privaten Repo: das Spiegel-Tor (die
   Trades auf einem gedachten kleinen Konto mit echten Kontoregeln, `suche/VORAB_echtgeld_tor.yaml`, für Gruppe und Kombi
   `suche/VORAB_echtgeld_tor_gruppe.yaml`) und das Gericht nach `court/RUBRIC.md`, Abschnitt 2.4. Alle Hürden müssen
   gelten, bei zwei Zahlen für dasselbe die strengere.
   Bis zusammen 1.000 € gilt stattdessen die Start-Regel `suche/VORAB_echtgeld_start.yaml` im privaten Repo (Kirons Wort vom
   24.12.2026, 21:36 UTC): zuerst die Probe auf Demo, dann Kirons eigene Hürde je Bot, seine Startkarte und sein Merge. Die
   100 Trades, die Prüftage, die reif-Karte und das Gericht zählen für mehr Geld. Ändert ein PR die Handelsregel
   eines Bots, der auf dem echten Konto läuft, nimmt ihn zuerst ein PR im privaten Repo dort aus `echtgeld/freigabe.yaml`.
   Eine Fehlerbehebung braucht das nicht.
7. **Eine Woche live** (`suche/VORAB_eine_woche.yaml`): 7 Tage ab Start, Kontoübergabe oder letzter Regeländerung
   keine Regeländerung und keine Abschaltung. Gilt nicht für `gold-cb`.
8. **Zwilling-Regel** (`suche/VORAB_zwilling.yaml`): Verbesserungen laufen als Zwilling neben dem unveränderten Bot,
   höchstens einer je Original, höchstens ein neuer pro Woche, nie für `gold-cb` oder Mess-Bots.
9. **Live geht nur nach Kirons Wahl** auf einer Karte und über einen PR, auch wenn ein Test bestanden hat. Für neue
   Übungs-Bots nach Regel 14 reicht statt der Karte der PR, den er merged.
10. **Keine Schlüssel, Passwörter oder Kontonummern** in Chat, Dokumenten, PR-Texten oder neuen Dateien. Das Repo ist
    öffentlich. Konten heißen in Texten nach ihrem Namen ("Account 5", "US500"). In Tests nur erfundene Nummern. Die
    Nummer eines Demokontos steht nur dort, wo ein Bot sie zum Handeln braucht: als Konstante `KONTO` in seinem Code
    und in `journal/konten.json`. Sie wird von dort gelesen und nie abgetippt oder ausgegeben.
11. **Kein Test wird abgeschaltet, übersprungen oder gelockert**, damit etwas grün wird. Eine versiegelte VORAB-Datei
    wird nie geändert. Eine neue Regel bekommt eine neue Datei.
12. **Keine Modellnamen** in Commits, PR-Titeln, PR-Texten oder Code. Die Mitautor-Zeile eines Commits heißt
    `Co-Authored-By: Claude <noreply@anthropic.com>`, auch wenn die Arbeitsumgebung sie mit Modellnamen vorgibt.
    `tests/test_commit_nachrichten.py` prüft das für neue Commits.
13. **Fremde Bereiche:** Jeder Thread im Projekt besitzt seinen Code und seine Zweige. Erst absprechen, dann ändern.
14. **Üben auf Demo** (Kirons Wort vom 23.12.2026, 14:59 UTC). Gilt nur für Strategien und Fassungen, die noch nie live
    liefen. Nötig sind ein Rückblick 2024 bis 2026, der nach Kosten im Plus ist, die Zahl der gerechneten Fassungen im
    PR, eine eigene versiegelte Regeldatei vor dem Start und Kirons Merge. Ein bestandener versiegelter Test ist dafür
    nicht nötig. Für eine kleine logische Änderung vor dem Start reichen drei Sätze im PR (was, warum, woran man merkt,
    dass es falsch war) oder ein einfacher Rückblick. Ein Übungs-Bot gilt nie als bestanden, rückt nie als Ersatz nach,
    zählt nicht in Gruppe oder Kombi und steigt nur allein auf (Gewinnfaktor 1,3). Alle Hürden vor echtem Geld gelten
    auch für ihn (mit der Ausnahme aus Regel 6), und seine reif-Karte sagt, dass er nie einen versiegelten Test bestanden hat. Höchstens ein neuer pro
    Woche, Ausnahme sind die fünf `uebung-*` vom 23.12.2026 (Kirons Auftrag um 22:39 UTC, alle fünf auf einmal) und der
    Verbund-Bot (sein Auftrag um 22:42 bis 22:46 UTC, sofort auf Demo), dazu `gold-praezise` und `v1-regelmaessig` vom 25.12.2026 (sein
    Auftrag um 07:28 UTC, sie lösen zwei Bots ab). `gold-karte` ist der neue der Woche ab dem 28.12.2026, `oel-schock` der der Woche ab dem 04.01.2027 (seine zweite Fassung handelt ab dem 11.01.2027), `us100-vorboerse` und `band-ausbruch2h` kommen schon ab dem 28.12.2026 dazu und gleich mit vollem Einsatz (Kirons Wort vom 25.12.2026, 18:03 UTC, früher starten, vorher gründlich mit alten Kursen prüfen). Dazu kommt
    `wochenplan` ab dem 03.01.2027 (Kirons Auftrag vom 25.12.2026 13:01 UTC, "baue dieses System auch ausführlich rein. Sodass es funktioniert")
    und `nachlegen` auf Kirons Worte vom 25.12.2026 18:03 UTC ("Da kannst du auch früher damit starten", auf Demo dann "direkt im vollen Ausmaß").
    `mit-nachricht` ist der neue der Woche ab dem 11.01.2027.
    Was in `suche/VERWORFEN.md` steht, kommt nur mit einem neuen Gedanken zurück. Für laufende Bots ändert sich
    nichts. Ändert etwas, welche Trades entstehen oder wie viel R sie bringen, beginnen die 100 Trades neu. Eine
    Fehlerbehebung liegt nur vor, wenn der Bot danach tut, was seine Regeldatei schon sagte, dann zählen alle Trades
    weiter, auch die schlechten. Beginnt die Zählung neu, schreibt der Bot den Zeitpunkt als `fassung_ab` in seine Karte
    `journal/<bot>.json`. `suche/vergleich.py` zählt ihn dann allein ab da, in der Gruppe bleiben alle Trades.
15. **Nur billige Märkte** (Kirons Wort vom 25.12.2026, 16:13 UTC: herausnehmen, "wo die Gebühren so hoch sind und die Profitabilität nicht
    irgendwie deutlich höher ist und diese Kosten easy decken kann"). Kosten sind Spread, Rutschen am Stop und Gebühr über Nacht, gemessen am
    Risiko des Trades. Neue Strategien werden nur auf US100, DAX, Gold, Nikkei, US500 und USD/JPY gesucht, dort kostet ein Trade im Mittel
    höchstens 6 % des Risikos. Auf anderen Märkten nur, wenn eine Idee ihre Kosten in den Lernjahren dreifach verdient. Ein laufender Bot mit
    Kosten über 5 % des Risikos muss sie im Rückblick ab 2022 oder ab 2024 mindestens doppelt verdienen. Sonst bekommt er so kein echtes Geld,
    und auf Demo bleibt er nur, solange andere Bots seine Trades nachmachen. Bei `pine-k5` macht Kiron den
    Ausstieg, darum entscheidet er selbst. Mehr Einsatz ändert nichts, die Kosten wachsen mit. Messung aller Bots und Märkte im Projektordner
    `bot-rat/2026-12-25-rote-maerkte-umdrehen/`.

## Siegel und Protokoll

- `journal/strategie-suche-protokoll.md` wird nur angehängt. Eine Regeldatei gilt nur, wenn dort die Zeile
  `<Dateiname ohne .yaml> sha256 <Prüfsumme>` steht. Die letzte Zeile mit diesem Schlüssel zählt.
- Fehlt eine Zeile oder passt sie nicht, öffnen die Bots nichts mehr. Das ist gewollt.
- **Nie zwei offene PRs, die beide an das Protokoll anhängen.** Das gibt einen Konflikt.
- **Konflikte löst der Thread selbst in seinem Zweig**, Zeichen für Zeichen, nie im Web-Editor. Bei #30 und #35 ging
  dabei je eine Siegel-Zeile verloren, und Bots standen still.
- `suche/wache.py` prüft alle Siegel. Im PR macht `tests/test_wache.py` einen fehlenden Eintrag rot. Im Betrieb meldet
  der 15-Minuten-Lauf an healthchecks.io.
- Hilfen: `suche.runde1.journal_add(text)`, `sha256_text`, `last_value`. Viele Rechen-Programme haben `--festlegen`.

## Was wo läuft

| Workflow | Takt | Was |
|---|---|---|
| `gold-bot.yml` | jede Stunde zur Minute 11 | Gold-Bot C/B (`gold-cb`), dazu Gold-Bot 2.0 und TikTok-Box im Schatten (ohne Order) |
| `demo-bots.yml` | alle 15 Minuten | Prüfung nach 15/40 Trades, Rücksetzer, London-Bot und Noise-Bot Nasdaq, Gold-Hand, Groß-Box, Gold-Staffel mit genaueren Einstiegen, Gold 4-Std.-Ausbruch und sein Zwilling mit vier Startzeiten, 4-Std.-Ausbruch DAX/FTSE/Nikkei, Bollinger Krypto, Vorhersage-Modell Indizes, VIX-Sprung, Williams %R, Tokio-Ausbruch USD/JPY, 4-Std.-Ausbruch Krypto, Short nach Spätmeldung, fünf Übungs-Bots auf Gold und Krypto, Öl nach einem Kriegsschock, US100 vor dem Börsenstart, Ausbruch aus dem 2-Std.-Band, Bündel ohne Gold, Gold-Bündel, V1 mit wachsendem Einsatz, V1 mit regelmäßigen Bots, Verbund-Bot, Gold-Karte, Wochenplan, Mit der Nachricht, Nachlegen beim Comeback, Schlusskurse nachprüfen, einmal je Stunde Abgleich Konto gegen Buch (`suche/abgleich.py`), Vergleich, Vorteils-Wächter, Kunden-Stimmung (nur mitschreiben, `suche/stimmung.py`), Wache |
| `pine5m.yml` | alle 5 Minuten | Pine-Gold-Bots, Scalper, die alte Gold-Staffel (öffnet seit dem 25.12.2026 nichts Neues), Gold-Zonen, Wache |
| `tests.yml` | bei jedem PR | alle Tests |

Angestoßen wird von außen über cron-job.org. Bot-Schritte laufen mit `continue-on-error`, damit ein Fehler die anderen
nicht aufhält. Darum zählt die Wache gescheiterte Schritte und meldet ab 3 Läufen in Folge oder ab 6 Fehlern
in 24 Stunden (seit 17.12.2026, ein Schritt scheiterte jeden dritten Lauf und blieb unbemerkt).

Capital.com nimmt je API-Schlüssel höchstens 20 Anmeldungen in 5 Minuten an, über alle Workflows zusammen. Darum teilen
sich die Bots in `demo-bots.yml` eine Anmeldung je Lauf (Umgebung `CAPITAL_SITZUNG`, `login` und `logout` in
`gold/bot/capital.py`). Ein neuer Bot meldet sich wie die anderen mit `login()` an und mit `logout()` in `finally` ab.

Alarme bei healthchecks.io (E-Mail an Kiron): `gold-bot`, `demo-bots`, `pine5m` (Lebenszeichen), `siegel`,
`bot-schritte`, `abgleich`, `bot-stumm` (ein Bot läuft grün, kann aber nicht handeln, Wortlaute und Fristen in `STUMM` in
`suche/wache.py`, ein neuer Bot schreibt seinen Grund mit einem dieser Wortlaute in `status`). Zeitplan und Wartezeit
richtet `ops/lebenszeichen.py` im privaten Repo ein.

**Abgleich** (`suche/abgleich.py`): vergleicht jede Stunde alle Demokonten mit dem Buch der Bots und meldet, was zwei
Lesungen nacheinander nur auf einer Seite steht. Er liest nur, kein Bot richtet sich danach. Ein neuer Bot schreibt seine offenen Positionen in `journal/<bot>/state.json` so, dass `offene()` sie findet
(`trade`, `open`, `offen`, `kopien` oder `paare`), sonst gelten sie dort als vergessen.

## Bots und Konten

Welcher Bot auf welchem Konto handelt, steht an zwei Stellen. Beide sind die Quelle, keine zweite Liste führen.

- `journal/konten.json` unter `zuordnung`: Bots unter der Prüfung nach 15/40 Trades.
- `python -m suche.mitnutzer`: Bots mit festem Konto im Code (Scalper, beide Gold-Staffeln, Groß-Box, Gold-Zonen, Gold
  4-Std.-Ausbruch und sein Zwilling, 4-Std.-Ausbruch DAX/FTSE/Nikkei, Bollinger Krypto, Vorhersage-Modell Indizes, VIX-Sprung,
  Williams %R, Tokio-Ausbruch USD/JPY, 4-Std.-Ausbruch Krypto, Short nach Spätmeldung, fünf Übungs-Bots, Öl nach einem Kriegsschock, US100 vor dem Börsenstart, Ausbruch aus dem 2-Std.-Band, Bündel ohne Gold,
  Gold-Bündel, beide V1, Verbund-Bot, Gold-Karte, Wochenplan, Mit der Nachricht, Nachlegen beim Comeback, Pine-Bots, Gold-Hand).

Mehrere Bots teilen sich ein Konto. Ein Bot darf darum nie fremde Positionen als eigene zählen oder schließen. Die
Prüfung vergibt kein Konto, auf dem ein Mitnutzer handelt. Ein neuer Bot mit festem Konto wird in `suche/mitnutzer.py`
eingetragen.

`journal/konten.json` nennt unter `konten` jedes Konto nur mit den letzten vier Stellen (…1234). Wer sein Konto nach
dem Namen sucht, nimmt `suche.mitnutzer.konto_nach_name`. Sie findet die volle Nummer unter `zuordnung`, `frei` oder
`haupt`. Mit der gekürzten Nummer fanden `welt-ausbruch4h` und `krypto-bollinger` ihr Konto beim Broker nicht und
handelten bis zum 20.11.2026 nie (Lauf meldet "kein Konto"). `tests/test_mitnutzer.py` prüft das jetzt.

Auch jede andere Datei unter `journal/` nennt ein Konto nur mit seinen letzten vier Stellen, zum Beispiel `konto_id` und
`quelle_konto` in den `state.json`. Wer daraus wieder die volle Nummer braucht, nimmt `suche.mitnutzer.volle_nummer`, nie
die gekürzte. Trifft eine Endung kein oder mehr als ein Konto, gilt das Konto als unbekannt. `tests/test_kontonummern.py`
wird rot, wenn eine volle Nummer in einem Journal, Test oder Text landet.

Die Gruppen der Bots (Kern, Labor, Gold, Scalper und alle neueren) stehen in [docs/bots/README.md](docs/bots/README.md).
Die Gold-Bots sind sechs Bots und ein Zwilling auf einem Markt, sie verlieren oft gemeinsam. Vor einem weiteren Gold-Bot erst diese
auswerten.

## Standby

- Liste `suche/standby.yaml`, Regel `suche/VORAB_standby.yaml` (versiegelt am 03.12.2026), Helfer `suche/standby.py`.
  Ein Bot im Standby öffnet nichts Neues, löscht liegende Stop-Orders, führt eine offene Position nach seinen Regeln zu
  Ende und behält sein Konto. Seine bisherigen Trades zählen weiter. Ist die Liste nicht lesbar, öffnet kein Bot, der
  fragt, etwas Neues.
- Den Standby kennen nur `suche/r6_bots.py` (dort handelt kein Bot mehr, London GBP/USD ruht seit dem 25.12.2026), `suche/krypto4h_bot.py`,
  `suche/krypto_bollinger_bot.py`, `suche/scalper_bot.py`, `suche/nachlegen_bot.py` und die acht Kopierer in `suche/buendel_bot.py`. Ein anderer Bot braucht erst Code
  dafür, `tests/test_standby.py` lässt keinen Eintrag ohne Wirkung zu.
- Was am 25.12.2026 verworfen wurde und wofür jeder bleibende Bot da ist, steht in [docs/bots/README.md](docs/bots/README.md).
- Hinein und heraus nur per PR mit Kirons datiertem Wort. Zurück per Weltvorhersage erst, wenn die Quelle ihr eigenes
  versiegeltes Urteil bestanden hat (Prognose-Buch frühestens 15.01.2027) und eine eigene versiegelte Rückkehr-Regel je
  Bot auf Daten geprüft ist. Kein Programm nimmt einen Bot von selbst heraus.
- Vortag EUR/USD, Vortag GBP/USD und der Mess-Bot 1-ATR sind seit dem 12.12.2026 beendet (Kirons Wahl "Beenden", `BEENDET`
  in `suche/r6_bots.py` geht vor dem Standby). Ihre Einträge in `suche/standby.yaml` bleiben als Beleg vom 03.12.2026.

## Die Bots einzeln

Die neueren Bots haben ihre Beschreibung in einer eigenen Datei in `docs/bots/`. Für die älteren (Rücksetzer, Noise, London, Scalper,
Pine, Gold-Hand) gilt ihre Regeldatei in `suche/`. Wer an einem Bot
arbeitet, liest zuerst diese Datei. Kommt ein Bot dazu, bekommt er eine neue Datei und eine Zeile hier.

| Bot | Beschreibung |
|---|---|
| Gold-Bot C/B (`gold-cb`) | [docs/bots/gold-cb.md](docs/bots/gold-cb.md) |
| Groß-Box, nur mit dem Tagestrend (`gold-grossbox`) | [docs/bots/gold-grossbox.md](docs/bots/gold-grossbox.md) |
| Gold-Zonen-Bot (`gold-zonen`) | [docs/bots/gold-zonen.md](docs/bots/gold-zonen.md) |
| Gold-Staffel, genauere Einstiege (`gold-praezise`, löst `gold-staffel` ab) | [docs/bots/gold-praezise.md](docs/bots/gold-praezise.md) |
| Gold 4-Std.-Ausbruch (`gold-ausbruch4h`) | [docs/bots/gold-ausbruch4h.md](docs/bots/gold-ausbruch4h.md) |
| Sein Zwilling mit vier Startzeiten (`gold-ausbruch4h-vier`) | [docs/bots/gold-ausbruch4h-vier.md](docs/bots/gold-ausbruch4h-vier.md) |
| 4-Std.-Ausbruch DAX, FTSE, Nikkei (`welt-ausbruch4h`) | [docs/bots/welt-ausbruch4h.md](docs/bots/welt-ausbruch4h.md) |
| Bollinger Krypto umgedreht (`krypto-bollinger`) | [docs/bots/krypto-bollinger.md](docs/bots/krypto-bollinger.md) |
| Vorhersage-Modell Indizes (`modell-indizes`) | [docs/bots/modell-indizes.md](docs/bots/modell-indizes.md) |
| Tag nach einem VIX-Sprung (`vix-sprung`) | [docs/bots/vix-sprung.md](docs/bots/vix-sprung.md) |
| Williams %R US500 und US100 (`williams-us`) | [docs/bots/williams-us.md](docs/bots/williams-us.md) |
| Tokio-Ausbruch USD/JPY (`tokio-usdjpy`) | [docs/bots/tokio-usdjpy.md](docs/bots/tokio-usdjpy.md) |
| Short nach Spätmeldung, eröffnet seit dem 31.12.2026 nichts Neues (`spaetmelder-short`) | [docs/bots/spaetmelder-short.md](docs/bots/spaetmelder-short.md) |
| 4-Std.-Ausbruch Bitcoin und Ether (`krypto-ausbruch4h`) | [docs/bots/krypto-ausbruch4h.md](docs/bots/krypto-ausbruch4h.md) |
| Fünf Übungs-Bots auf Gold und Krypto (`uebung-*`) | [docs/bots/uebung.md](docs/bots/uebung.md) |
| Öl nach einem Kriegsschock, startet auf Meldung des Welt-Checkers (`oel-schock`) | [docs/bots/oel-schock.md](docs/bots/oel-schock.md) |
| US100 vor dem Börsenstart, Orders um 9:16 Uhr New York (`us100-vorboerse`) | [docs/bots/us100-vorboerse.md](docs/bots/us100-vorboerse.md) |
| Ausbruch aus dem 2-Std.-Band auf US100, US500 und Dollar/Yen (`band-ausbruch2h`) | [docs/bots/band-ausbruch2h.md](docs/bots/band-ausbruch2h.md) |
| Bündel ohne Gold und Gold-Bündel (`buendel9`, `gold-buendel`) | [docs/bots/buendel.md](docs/bots/buendel.md) |
| V1 mit wachsendem Einsatz (`v1-wachsend`) | [docs/bots/v1-wachsend.md](docs/bots/v1-wachsend.md) |
| V1 mit regelmäßigen Bots (`v1-regelmaessig`, löst `v1-wachsend` ab) | [docs/bots/v1-regelmaessig.md](docs/bots/v1-regelmaessig.md) |
| Verbund-Bot, 19 Bots verbunden mit eigenem Einsatz je Trade (`verbund`) | [docs/bots/verbund.md](docs/bots/verbund.md) |
| Gold-Karte, kopiert die vier Gold-Bots und halbiert den Einsatz in klar schlechten Lagen (`gold-karte`) | [docs/bots/gold-karte.md](docs/bots/gold-karte.md) |
| Wochenplan, kopiert 15 Bots, der News-Checker sagt je Woche, welche Märkte stärker und welche schwächer laufen (`wochenplan`) | [docs/bots/wochenplan.md](docs/bots/wochenplan.md) |
| Nachlegen beim Comeback, setzt ein zweites Mal auf Trades von sieben Bots, die aus dem Minus zurückkommen (`nachlegen`) | [docs/bots/nachlegen.md](docs/bots/nachlegen.md) |
| Mit der Nachricht, kopiert 15 Bots nur nach großen US-Zahlen und nur in deren Richtung (`mit-nachricht`) | [docs/bots/mit-nachricht.md](docs/bots/mit-nachricht.md) |
| Gold-Aufpasser, nur Papier, bewertet jeden Trade der vier Gold-Bots und zählt mit, was weniger Einsatz bei Warnung gebracht hätte (`gold-aufpasser`) | [docs/bots/gold-aufpasser.md](docs/bots/gold-aufpasser.md) |
| Vorteils-Wächter, nur Anzeige, merkt, wenn ein Bot auf Demo die Trades nicht mehr so gewinnt wie im Rückblick, wann er zurück ist und ob er ungewöhnlich lange nicht handelt (`vorteil`) | [docs/bots/vorteil.md](docs/bots/vorteil.md) |
| Schatten-Labor und Kombinierer | [docs/bots/schatten-labor-und-kombinierer.md](docs/bots/schatten-labor-und-kombinierer.md) |
| Strategie-Werkstatt, sucht und prüft jeden Monat neue Ideen, kein Bot und keine Order (`werkstatt/`) | [docs/bots/strategie-werkstatt.md](docs/bots/strategie-werkstatt.md) |
| Gruppen aller Bots | [docs/bots/README.md](docs/bots/README.md) |

## Arbeiten im Repo

- Tests: `python -m pytest -p no:warnings`. Vor jedem Push lokal grün.
- Pakete haben in `requirements.txt` eine feste Version und Prüfsummen, jede Action in den Workflows hängt an einem festen
  Commit (`tests/test_pakete.py`). Nie von Hand ändern. Der Befehl für neue Fassungen steht in `requirements.in`. Nur per
  PR, und erst wenn `tests.yml` damit grün war, denn passt eine Prüfsumme nicht, stehen alle Bots still.
- Ein Schluss zum Markt wird nur mit Beleg gebucht (`suche/schluss.py`): Die Position steht nicht mehr in der
  Liste des Kontos, und der bestätigte Kurs liegt höchstens einen Stop-Abstand vom Kurs des Laufs. Sonst bucht der
  Bot nichts und schließt im nächsten Lauf wieder oder liest den Kurs aus der Kontoaktivität. So arbeiten die Bots
  mit Zeit-Ausstieg seit 19.11.2026 und die Kopierer, seit dem 22.12.2026 auch der Gold 4-Std.-Ausbruch, die
  Rücksetzer, London, der Noise-Bot Nasdaq, die Groß-Box, die Gold-Zonen und die Gold-Staffel.
- **Der Kurs in der Bestätigung von Capital.com ist nicht immer der Schlusskurs** (18.11., 27.11., 08.12. und
  19.12.2026). Liegt er mehr als ein Viertel Stop-Abstand vom Kurs des Laufs weg, bucht der Bot den Kurs des Laufs.
  Der Schritt "Schlusskurse nachprüfen" (`suche/schluss_pruefen.py`) liest danach den echten Kurs in der
  Kontoaktivität und berichtigt die Zeile in `trades.jsonl`, der alte Kurs bleibt als `exit_confirm` stehen. Bei der
  Groß-Box und bei Short nach Spätmeldung geht das je Teil, beim Zwilling `gold-ausbruch4h-vier` je Stück, und seine
  Runde wird neu gezählt. Ein neuer Bot aus `demo-bots.yml` gehört dort in eine der Listen `BOTS` oder `ALTE`. Er fasst
  nur Dateien des 15-Minuten-Laufs an. Für einen Bot aus `pine5m.yml` gehört die Prüfung in den 5-Minuten-Lauf, sonst
  scheitert das Sichern des Journals. `gold-cb` prüft seine Schlüsse selbst nach (`check_bot_closes`).
- Ein Test, der das echte `journal/konten.json` liest, verlangt nie, dass ein Bot unter der Prüfung noch sein Konto
  hält. Die Prüfung kann ihn jederzeit ablösen, dann steht sein Konto frei. Ein solcher Test läuft vor dem Bot im
  selben Schritt, und wird er rot, handelt der Bot nicht. So stand Williams am 01.12.2026 einen Tag still, weil sein
  Test noch die Zuordnung von Noise USD/JPY verlangte. Vor einem Push darum auch die Tests der Bot-Schritte mit
  einem `journal/konten.json` laufen lassen, in dem die Bots der Prüfung abgelöst sind.
- PR als Entwurf, bis der letzte Push drin ist. Möglichst ein gebündelter PR.
- Kiron merged erst, wenn der grüne Haken da ist. Zeigt GitHub "Resolve conflicts", wartet er und schreibt dem Thread.
- Kursdaten liegen nicht im Repo, sondern im Projektordner `strategie-suche/daten/` (5-Minuten-Kerzen, Bid). Die Spalte
  `utc` der HistData-Dateien ist nur im europäischen Winter echtes UTC, im Sommer steht jede Kerze eine Stunde zu spät.
  Kerzen darum nur mit `suche/kurse.py` laden (`kurse.lade`), es rechnet um und prüft die Uhr. Trade-Listen lädt
  `kurse.lade_liste` und bricht bei falscher Uhr, doppelten Trades und bekannt falschen Listen ab. Fehlt seit 2024 ein ganzer
  Handelstag, bricht `kurse.lade` ab, `kurse.loecher` prüft jede andere Kursreihe darauf. Vom 20.02. bis 28.07.2023 fehlt in allen
  Dateien tagsüber jede zweite Stunde. Ein Ergebnis ab 2022 steht darum auch ohne diese Monate da (`kurse.ohne_halbe_tage`). Ein neues Programm, das Kerzen daran
  vorbei lädt, macht `tests/test_kurse.py` rot, bei Trade-Listen merkt der Test es nicht. Hintergrund in
  `strategie-suche/daten/LIESMICH_zeit.md`.
- Was schon gerechnet wurde, steht in `suche/IDEEN.md`, in den Dateien `suche/ergebnis_*.md` und im Protokoll. Erst dort
  nachsehen, dann eine Idee neu testen. Die Trendfolge über viele Märkte ist zweimal durchgefallen (Runde 5 und
  `suche/ergebnis_nachpruefung_runde5.md`), Zonen und News auf Gold einmal (`suche/ergebnis_gold_zonen.md`), die
  Gold-Matrix über alle Zeitebenen von 1 Min. bis 4 Std. einmal (`suche/ergebnis_gold_matrix.md`, 54.375 Varianten,
  0 bestanden, 3 Kandidaten).
- Neue Regeldateien rechnen Holm, die nötige Zahl Trades und andere Auskünfte mit `suche/beweiskraft.py`, statt die
  Funktionen neu zu schreiben. Die alten Kopien in `suche/` bleiben, sie gehören zu versiegelten Rechnungen.
- Jede neue Regeldatei sagt in ein bis zwei Sätzen, warum die Regel verdienen soll und wann nicht (Kirons Wunsch vom 04.12.2026).
- Jede neue Regeldatei legt `kosten_zahl` aus `suche/beweiskraft.py` als Sieb fest (VK-37). Die Zahl braucht nur Kosten, Stop,
  Streuung und Trades im Jahr, kein Ergebnis. Fassungen über 1 nennt das Programm und lässt sie weg, bevor es Gewinne
  rechnet, sie zählen dann auch bei Holm nicht mit. Müssen die Trades erst in echten Kursen gezählt werden, dann nach dem
  Versiegeln. Nie nach dem Ergebnis anwenden. Eine Idee, die Kiron selbst bringt, wird trotzdem gerechnet. Für laufende
  Bots ist die Zahl nur Auskunft.
- Jede neue Regeldatei vergleicht zusätzlich mit Zufallsläufen, in denen jeder Trade seinen Wochentag behält (`wochen_summen` und
  `p_gleicher_wochentag` in `suche/beweiskraft.py`, Komitee vom 24.12.2026). 2024 bis 2026 ist das eine Hürde, p höchstens 0,05
  ohne Holm (mit 147 Wochen ist der kleinste mögliche p schon 0,7 %), ältere Jahre sind Auskunft. Der übliche Vergleich mischt
  die Wochentage und hält eine Regel, die nur gern montags kauft, für gut. Ist der Wochentag selbst die Idee, steht das vorher
  in der Regeldatei. Für versiegelte Dateien und laufende Bots ändert sich nichts.
- Neue Regeldateien nennen ihr Ergebnis zweimal, freundlich und streng gelesen (`streng_gelesen` in `suche/beweiskraft.py`). Streng heißt,
  berührt schon die Einstiegskerze den Stop, zählt der Trade höchstens −1 R. Für jede Hürde und für Regel 14 zählt die strenge Zahl.
  Liegen beide weit auseinander, braucht es feinere Kerzen. Für laufende Bots ändert sich nichts.
- Jeder Rückblick druckt die Nachrichten-Tabelle der damaligen Zeit (Kirons Auftrag vom 24.12.2026), das Programm liegt im Projektordner
  `strategie-suche/nachrichten/` mit eigener `LIESMICH.md`. Sie ist Auskunft und nie eine Regel. Gerechnet wird mit dem Termin, den man
  vorher kannte, nicht mit dem, an dem die Zahl am Ende kam.
- Ein neuer Bot mit einer Trade-Liste ab 2022 und mindestens 40 Trades bekommt beim Start seine Linie beim Vorteils-Wächter
  (`python -m suche.vorteil linie <trades.csv>`, als eigene versiegelte Datei `suche/VORAB_vorteil_<name>.yaml`, siehe [docs/bots/vorteil.md](docs/bots/vorteil.md)).
  So fällt auf, wenn er nachlässt. Die Linie schaltet nichts ab.
- Eine Regel mit Kerzen ab einer Stunde wird vor dem Start auf Demo auch mit verschobener Startzeit der Kerzen gerechnet
  (Lehre 70). Verdient nur eine Startzeit, war es wohl Glück. Das ist Auskunft und keine Hürde, es steht vorab in der
  VORAB-Datei und gilt nicht für Regeln, die an einer echten Börsenzeit hängen.
- Eine Regel, die auf eine schnelle Bewegung wettet (weiter oder zurück) oder Kerzen bis 15 Minuten nutzt, wird vor dem
  Start auf Demo auch mit einer bis fünf Minuten Verspätung gerechnet (Lehre 88). Dabei wandern Stop, Ziel und Größe mit
  dem späteren Kaufkurs mit, so wie der Bot es macht, und es zählt das Mittel der Minuten mit Fehlerangabe, weil eine
  einzelne Minute stark springt (`suche/ergebnis_kaufmethoden.md`, berichtigt am 23.12.2026). Die meisten Bots kaufen
  rund zwei Minuten nach der Signalkerze, die des 5-Minuten-Laufs rund vier, `gold-cb` rund 11 Minuten (sein Lauf
  startet zur Minute 11). Eine Kopie der Kopierer kommt bis zu eine
  Viertelstunde nach ihrer Quelle. Das ist Auskunft und keine Hürde und steht vorab in der VORAB-Datei.
- Eine neue Rechnung, die auf `suche/rueckblick.py` aufbaut, läuft vor dem Versiegeln einmal durch `suche/zukunft_probe.py`. Das
  Programm ersetzt alles nach einem Einstieg durch andere Kurse und schaut, ob alte Trades sich ändern. Die 53 Fassungen des
  Schatten-Labors und der 4-Std.-Ausbruch auf Gold haben am 23.12.2026 bestanden (zwei Läufe mit je 2.150 Einstiegen, kein alter Trade anders).
- `suche/VERWORFEN_MARKEN.md` sagt je altem Test, ob er klar schlecht war oder nur zu wenig Daten hatte. Nach jedem
  neuen Archiv-Eintrag `strategie-katalog/marken_bauen.py` im Projektordner laufen lassen.
- Texte für Kiron: Deutsch, einfache ganze Sätze, zuerst was er tun muss, Schritte nummeriert mit direktem Link.
