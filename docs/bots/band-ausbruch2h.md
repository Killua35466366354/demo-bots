# Ausbruch aus dem 2-Std.-Band

- `suche/band2h_bot.py`, Regeln `suche/VORAB_band_ausbruch2h.yaml`, Journal `journal/band-ausbruch2h/`. Eigener Schritt weit vorn im
  15-Minuten-Lauf, erste Kerze am 28.12.2026. Kirons Worte vom 25.12.2026: für jeden Markt eine eigene Strategie, und nur noch Märkte mit
  kleinen Handelskosten.
- **Übungs-Bot nach Regel 14 in `CLAUDE.md`**, kein bestandener versiegelter Test. Er zählt nie in Gruppe oder Kombi, rückt nie als Ersatz nach
  und steigt nur allein auf (100 Trades, Gewinnfaktor 1,3).
- **Trade:** Schließt eine 2-Stunden-Kerze (Beginn 18 Uhr New York) über dem Bollinger-Band (20 Kerzen, 2 Streuungen) und steht der RSI 14 über 70,
  kauft er zum Markt. Bei Dollar/Yen geht er auch gespiegelt mit nach unten. 5 € Risiko, je Markt höchstens ein Trade.

| Markt | Seite | Tagestrend | Stop | Ziel | Ausstieg |
|---|---|---|---|---|---|
| US100 | nur Kauf | egal | 1 ATR | 1 Stop-Abstand | nach 8 Stunden |
| US500 | nur Kauf | nur mit ihm | 1 ATR | 3 Stop-Abstände | nach 24 Stunden |
| Dollar/Yen | beide | nur mit ihm | 2 ATR | keins | nach 8 Stunden |

- **Rückblick** (dieselben Funktionen wie im Bot, `python -m suche.band2h_rueckblick <Arbeit>`), nach Kosten bei 5 € Risiko:

| Zeitraum | Trades | Gewinnfaktor | Euro |
|---|---|---|---|
| 01/2024 bis 10/2026 | 343 | 1,52 | +317 |
| 2022/23 | 223 | 1,31 | +127 |
| 06/2015 bis 2018 | 433 | 1,43 | +295 |

- **Erwartung:** höchstens die Hälfte, rund 5 € im Monat bei zehn Trades. Die Kosten (0,30 € je Trade) verdient er 4-fach.
- **Schwächen:** Er ist der beste Rest einer Suche über rund 1.100 Fassungen je Markt, die drei Märkte wurden nach dem Blick auf 2024 bis 2026
  gewählt. 2022/23 hing der ganze Gewinn an den zehn besten Trades. Fast der ganze Gewinn kommt aus Käufen. Kauft er 15 Minuten zu spät, bleiben
  214 statt 317 €. Der Stop schützt nicht vor einer Kurslücke am Wochenende, am 19.04.2026 verloren zwei Trades zusammen 25 statt 10 €.
- **Urteil:** nach 40 Trades nur ein grober Check (Gewinnfaktor unter 0,8), nach 100 Trades Gewinnfaktor ab 1,0.
- **Konto:** Account 4 neben `gold-ausbruch4h`, das nur Gold handelt.
- **Kerzen:** Stundenkerzen von Capital.com, daraus baut er die 2-Stunden-Kerzen. Zwischen 17 und 18 Uhr New York haben US100 und US500 in den
  Kursen des Rückblicks Pause, bei Capital.com nicht. Der Bot nimmt die Kerze ab 16 Uhr mit einer oder mit zwei Stunden. Bis zum 01.01.2027 wartete er
  dort auf eine Kerze, die schon da war, und prüfte die Grenze um 18 Uhr bei beiden nie. Den Tagestrend fragt er nur bei einem Ausbruch ab, weil er
  300 Tage Kerzen braucht.
- **Frist:** Bis 25 Minuten nach dem Ende der Kerze darf er kaufen, sonst verfällt das Signal.
- **Prüfen:** `tests/test_band2h_bot.py`. Suche und Auswahl liegen im Projektordner `bot-rat/2026-12-25-billige-maerkte/`.
