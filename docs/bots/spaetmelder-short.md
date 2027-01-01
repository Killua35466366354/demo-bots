# Short nach Spätmeldung

- `suche/spaetmelder_bot.py`, Regeln `suche/VORAB_spaetmelder_short_bot.yaml` (versiegelt am 06.12.2026 vor dem ersten
  Trade). Kirons Wunsch vom 06.12.2026 10:28 UTC, Firmen zu shorten, die stark fallen werden, und das auch in den
  Trading-Bots zu nutzen. Seine Wahl 11:42 UTC "Ja, Demo-Bot bauen" und 11:54 UTC "Ja, ich hole den Schlüssel" (Tiingo).
- Grundlage ist der versiegelte Test im Repo portfolio-manager (`welt/VORAB_forensik_spaetmeldung.yaml`, Commit
  ee1c37a, Hypothese H2, Gruppe "liquide", 60 Handelstage, bindend ist `journal/forensik_spaetmeldung_nachrechnung.json`).
  2024 bis November 2026 66 Fälle, Short gegen SPY nach Kosten im Mittel +8,35 %, Gewinnfaktor 2,31, Holm-p 0,0444,
  also knapp bestanden. 2015 bis 2023 nur +0,94 %, Gewinnfaktor 1,11, kein sicherer Vorteil. Bei Capital.com gibt es
  49 der 56 Aktien, also 59 der 66 Fälle (dort +6,85 %, Gewinnfaktor 1,98). Nach `suche/VORAB_bewertung_2024_26.yaml`
  nicht bestanden, weil unter 100 Trades. Darum ein Vorwärtstest, Urteil nach 40 Trades (bei rund 2 Fällen im
  Monat etwa 2029).
- Nachtrag vom 23.12.2026: Im Test fehlten sieben Fälle von Firmen, die inzwischen übernommen sind. Das ließ die Regeldatei offen
  zu. Mit ihnen sind es 73 Fälle, im Mittel +7,3 %, Gewinnfaktor 2,15 und Holm-p 0,056, also knapp nicht bestanden. Ohne den
  einen Fall SkyWater (-36 %) wäre er bestanden, das Urteil war also nie fest. Das versiegelte Urteil und die Regel des Bots bleiben, der
  Vorwärtstest hat die Lücke nicht (Projektordner `verbesserung/schwarm-2026-12-23/pruefung/P01.md`).
- Regel: Nach der ersten NT 10-Q oder NT 10-K einer Firma in 90 Kalendertagen (Tag D ist das Datum im Verzeichnis der
  SEC) prüft er das Kürzel (Nasdaq, NYSE, NYSE American, CBOE), den Schluss am Tag D (mindestens 5 Dollar) und den
  Median von Schluss mal Stückzahl der 20 Handelstage bis D (mindestens 20 Mio. Dollar). Dann verkauft er die Aktie
  am ersten Handelstag nach D ab 9:30 New York (bis 10:15) und kauft gleich danach US500 im gleichen Dollarwert. Kein
  Stop, kein Ziel. Am 60. Handelstag (Einstiegstag ist Tag 1) schließt er beide Teile ab 15:40 New York, an verkürzten
  Tagen ab 12:40.
- Größe: Zielwert der Aktie 0,02 mal US500-Kurs (etwa 135 Dollar), auf die Schrittweite gerundet, mindestens die
  kleinste Größe. Kostet das mehr als das 2,5-fache, lässt er den Fall aus (`zu_teuer`). US500 im Dollarwert der Aktie,
  meist 0,02. Margin etwa 30 € je Paar. Nach dem Paar müssen 300 € frei bleiben, für die Mitnutzer.
- 1 R ist 10 % des Dollarwerts der Aktie bei Einstieg. R ist das Ergebnis beider Teile in Dollar geteilt durch R, minus
  die Leihgebühr des Tests (0,10 % je 5 Handelstage, nach 60 Tagen 0,12 R). Spreads stecken in den Kursen. Echte
  Übernachtgebühren und Dividenden stehen nur im Kontostand. Für den Aufstieg zieht `suche/vergleich.py` ab, was die Gebühr
  über Nacht über die gebuchte Leihe hinaus kostet, rund 0,08 R je Trade (`suche/VORAB_aufstieg_nachtgebuehr_ergaenzung.yaml`).
- Quellen: Meldungen aus dem Tagesverzeichnis der SEC (abgerufen ab 20:00 New York am Tag selbst), beim allerersten
  Lauf die Quartalsverzeichnisse der laufenden und der zwei vorigen Quartale nur für die 90-Tage-Regel. Kürzel aus
  `company_tickers_exchange.json` der SEC. Kurse und Stückzahlen von Tiingo (nicht bereinigt, Secret `TIINGO_TOKEN`,
  höchstens 10 Abrufe je Lauf, 45 je Stunde, 900 je Tag und 480 Aktien im Monat). Fehlt der Kurs vom Tag D noch, fragt
  er nach einer Stunde wieder, bis 10:15 New York am Einstiegstag (danach `ohne_kurse`). Yahoo wird nicht benutzt.
- Seit dem PR vom 31.12.2026 ruhen die Abrufe bei Tiingo (`KURSE_RUHEN` in `suche/spaetmelder_bot.py`), der Bot eröffnet
  so lange nichts Neues. Der freie Zugang verbietet seit den Bedingungen vom 03.12.2026
  ([tiingo.com/tos](https://www.tiingo.com/tos), 1.6(a) und 1.6(c)), Kurse oder daraus gerechnete Ergebnisse dauerhaft zu
  speichern. Der Bot muss aber über Nacht behalten, ob ein Fall den Filter bestanden hat. Meldungen der SEC liest und zählt
  er weiter, Fälle enden als `ohne_kurse`, ein offenes Paar führt er normal zu Ende. Weiter geht es mit einer Quelle, die
  das Speichern erlaubt, und einer neuen versiegelten Regeldatei. Kurs und Umsatz einer Aktie schreibt er in keine Datei
  mehr. Aus den neun Fällen vom Dezember 2026 in `ereignisse.jsonl` sind die beiden Felder entfernt, alles andere steht
  dort wie vorher.
- Fehlt das Tagesverzeichnis nach Form (`form.<JJJJMMTT>.idx`), liest er das nach Firmen (`company.<JJJJMMTT>.idx`).
  Es hat dieselben Zeilen (geprüft an fünf Tagen mit 1 bis 125 Spätmeldungen). Vom 07. bis 11.12.2026 gab es bei der
  SEC nur dieses, und der Bot las nichts. Eine Datei, die es nicht gibt, beantwortet die SEC mit 403 und "AccessDenied",
  das zählt als "noch nicht da". Ist die SEC über 26 Stunden nicht lesbar oder fehlen 3 Handelstage vor heute, endet
  der Lauf mit Fehler (`Alarm` im Zustand und in der Statusdatei), und die Wache meldet es nach 3 Läufen.
- Dasselbe gilt für Tiingo, solange ein Fall auf Kurse wartet: Antwortet Tiingo 3 Stunden lang nur mit Fehlern oder fehlt
  der Schlüssel, endet der Lauf mit Fehler. Vorher fiel ein Ausfall nicht auf, der Fall endete still als `ohne_kurse`.
  Hat Tiingo nur den Kurs vom Tag D nicht, ist das kein Alarm. So war es bei Car-Mart (CRMT) am 11.12.2026: Die Aktie
  war seit Anfang Dezember nicht mehr an der Nasdaq, stand aber noch in der Kürzel-Liste der SEC.
- Bei Capital.com meldet er sich nur an, wenn etwas fällig ist: ein Einstieg in seiner Frist, ein Ausstieg, ein Teil
  oder eine Order, die er klären muss, oder der tägliche Abgleich ab 15:40 New York, solange ein Paar offen ist.
- Account 1 teilt er mit `gold-praezise`, `nachlegen`, dem Rest der alten Gold-Staffel und den Scalpern auf DE40, J225 und US100. Dort handelt kein anderer Bot
  Aktien oder US500. Liegt eine fremde Position auf derselben Aktie oder auf US500, öffnet er nichts (`sperre`), damit
  sich nichts verrechnet. Die Kontonummer liest er nach dem Namen aus `journal/konten.json`.
- Orders werden nie wiederholt. Ohne Bestätigung sucht der nächste Lauf die Position an Markt, Richtung und Größe. Wird
  der Kauf von US500 abgelehnt oder liegt er auch im nächsten Lauf nicht da, schließt er die Aktie sofort wieder. Das
  steht in `abgebrochen.jsonl` und zählt nicht als Trade. Fehlt ein Teil beim Broker (Handelsstopp, Kapitalmaßnahme),
  liest er den Schluss aus der Kontoaktivität (sonst nach einer Stunde der zuletzt gesehene Kurs, `exit_geschaetzt`) und
  schließt den anderen Teil im nächsten Lauf mit offenem Markt.
- Jeder Fall mit Kürzel steht mit seinem Ergebnis in `journal/spaetmelder-short/ereignisse.jsonl` (`eroeffnet`,
  `ohne_kurse`, `zu_billig`, `zu_wenig_umsatz`, `nicht_bei_capital`, `zu_teuer`, `sperre`, `verfallen`, `abgelehnt`).
  Die Zähler stehen im Zustand und in der Statusdatei (`journal/spaetmelder-short.json`).
- Der Kalender der Börse New York steht im Code von 2024 bis 2028 (2024 bis 2026 nur für die Gegenprobe). Ab 2028
  meldet die Statusdatei, dass er ergänzt werden muss.
- Gegenprobe vor dem Start (Projektordner `demo-check/spaetmelder/`): Die Auswahl des Bots auf den Rohdaten des Tests
  (Verzeichnisse der SEC, Kürzel-Liste, Kurse) ergibt dieselben Fälle wie der Test.
- Ab -25 R seit Start öffnet er nichts mehr, zurück nur mit Kirons Entscheidung. Urteil nach `suche/VORAB_wechsel.yaml`
  (Frühwarnung nach 15 Trades bei Gewinnfaktor unter 0,6, Urteil nach 40 Trades mit Gewinnfaktor ab 1,2 und Summe über
  0). Echtes Geld nur nach `suche/VORAB_aufstieg_alle.yaml` und Kirons Wort.
