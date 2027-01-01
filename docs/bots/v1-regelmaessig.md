# V1 mit regelmäßigen Bots

- Kirons Wort vom 25.12.2026 07:28 UTC: V1 soll sich nur auf Bots beziehen, "die besonders viel Profit machen und halt regelmäßig Profit
  machen". Derselbe Code wie die anderen Kopierer (`suche/buendel_bot.py`), Regeln `suche/VORAB_v1_regelmaessig_bot.yaml`, im Schritt `buendel`
  des 15-Minuten-Laufs zwischen `v1-wachsend` und `verbund`, mit derselben Anmeldung.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi und steigt nur allein auf
  (100 Trades, 61 Tage, Gewinnfaktor 1,3 an den Prüftagen, dazu alle anderen Hürden).
- **Er löst `v1-wachsend` ab.** Der ruht seit dem 25.12.2026 (`suche/standby.yaml`) und führt nur seine offenen Kopien zu Ende.
- **Drei Quellen:** `gold-ausbruch4h`, `modell-indizes` und `vix-sprung`. Gewählt nur mit November 2024 bis Dezember 2025 und fünf vorher
  aufgeschriebenen Bedingungen (mindestens 0,5 R im Monat bei Gewinnfaktor 1,2, mindestens 60 % der Monate im Plus, höchstens 120 Tage ohne neuen Höchststand,
  höchstens die Hälfte des Gewinns aus drei Trades, auf Demo nicht im Minus). Geurteilt wurde mit Januar bis Oktober 2026 (Projektordner
  `bot-rat/2026-12-25-v1-regelmaessig/`).
- **Einsatz** wie bei `v1-wachsend`: 2 % des eigenen gedachten Kontostands je Kopie, Start 1.000 €, Gewinne gehen zurück ins Konto. Neu ist, dass
  der Bot die Gebühr über Nacht selbst bucht (`r_roh` und `gebuehr_r` in `trades.jsonl`).
- **Rückblick (Auskunft):** 2026 werden aus 1.000 € 1.891 € mit 5,8 % Rückgang, die alten neun kamen auf 2.408 € mit 23,1 %. Er verdient also
  weniger, dafür gleichmäßiger. Geplant wird mit der Hälfte. Der Rückgang zählt nur geschlossene Trades.
- **Schwäche:** `modell-indizes` und `vix-sprung` kaufen vor allem US-Indizes. Fällt der Markt, verlieren beide zusammen.
  `vix-sprung` öffnet immer alle fünf Indizes zugleich. Im Rückblick lagen so bis zu 22 % des Kontos auf einmal im Risiko, und der schlimmste Tag
  kostete 8,4 % (04.04.2025, bei 1.000 € also 84 €). Der Rückgang von 5,8 % zeigt das nicht.
- **Konto "Account 3"**, geteilt mit `krypto-bollinger`, `verbund`, `gold-karte`, `wochenplan`, `mit-nachricht` und den letzten Kopien von `v1-wachsend`. Zwei Kopierer können dort denselben
  Trade kopieren. `nachbar_kopien` nennt darum jede Kopie jedes anderen Kopierers, auch wenn zwei auf dieselbe Quelle zeigen.
- **Urteil:** Zwischencheck ab 15 Kopien (unter 0,6), Urteil nach 40 (ab 1,2 und im Plus). Die Kopien von `v1-wachsend` zählen nicht mit.
