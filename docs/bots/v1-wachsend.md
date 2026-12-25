# V1 mit wachsendem Einsatz

- **Standby seit dem 25.12.2026** (Kirons Wort 07:28 UTC, V1 soll nur noch Bots kopieren, die regelmäßig verdienen). Er kopiert nichts Neues mehr und
  führt nur seine offenen Kopien zu Ende. Nachfolger ist [v1-regelmaessig](v1-regelmaessig.md). Stand am 25.12.2026: 26 Kopien, -2,00 R, -43,63 €.
  Umgedreht verlor er im Rückblick auch (Gewinnfaktor 0,67 bis 0,86 in drei Fassungen).
- Kirons Wunsch vom 26.11.2026 13:07 UTC ("alles mal nach den echten Regeln") und seine Wahl 13:36 UTC "Eigener
  Demo-Bot auf Account 3". Derselbe Code `suche/buendel_bot.py`, Regeln `suche/VORAB_v1_wachsend_bot.yaml`, im
  Schritt `buendel` des 15-Minuten-Laufs nach `gold-buendel`, mit derselben Anmeldung. Er kopiert jeden neuen Trade der 9 Bots von V1 (die Mitglieder
  der ersten Regel von `buendel9`) auf Account 3, den er mit `krypto-bollinger` teilt.
- Einsatz 2 % des eigenen gedachten Kontostands bei der Eröffnung, Start 1.000 €. Gewinne gehen zurück ins Konto, der
  Einsatz wächst mit, Verluste lassen ihn schrumpfen. Keine Bremse, nur die Grenze des Brokers: Margin aller Kopien
  höchstens 100 % des gedachten Kontostands, beim Broker bleiben 250 € frei für den Bollinger-Bot. Fällt der gedachte
  Kontostand auf 0 €, kopiert er nichts mehr.
- Nie BTCUSD oder ETHUSD, nie eine Position des Bollinger-Bots. Die Kopien der Bündel auf "Vortag USDJPY" sind für ihn
  nicht fremd (anderes Konto), derselbe Trade kann dort und hier je eine Kopie bekommen. Er steht darum wie die Bündel
  nicht in der festen Gruppe aller Bots.
- Seit dem Verbund-Bot (`docs/bots/verbund.md`) liegen auf Account 3 auch dessen Kopien, zum Teil von denselben Trades. V1 läuft vorher, fasst
  sie nie an (`nachbar_kopien`) und ändert an seinen Regeln nichts. Er teilt sich mit ihm nur das freie Geld beim Broker.
- Vorher geprüft und durchgefallen: drei live erkennbare Gründe für die tiefen Rückgänge von V1
  (`suche/ergebnis_v1_rueckgang.md`, 0 von 3, umdrehen war überall schlechter). Darum hat er keinen Filter. Rückblick
  (Auskunft, an denselben Monaten ausgesucht): Start 01.01.2026 mit 1.000 € Ende Oktober 2.309 €, Rückgang 33 %.
  Das ist zu gut (berichtigt am 23.12.2026). Mit der berichtigten Trade-Liste und Scalper-Kopien, die wie live rund 15 Minuten
  später kaufen, sind es rund 1.200 €. Ab November 2024 werden aus 11.112 € rund 2.150 €, und der tiefste Rückgang ist 60
  statt 50 %. Kaufen auch die Gold-Kopien so spät wie live, bleibt ab Januar 2026 weniger als der Start, diese Zahl ist aber
  wacklig (Projektordner `bot-rat/2026-12-23-buendel-neue-liste/`).
  Die 2 % Einsatz je Trade sind darum keine Vorlage für ein echtes Konto.
  Urteil nach `suche/VORAB_aufstieg_alle.yaml` einzeln (100 Demo-Trades, 61 Tage, Gewinnfaktor 1,3). Echtes Geld
  entscheidet nur Kiron.
