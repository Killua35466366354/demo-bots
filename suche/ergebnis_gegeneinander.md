# Aus Minus-Trades noch Gewinn holen (25.12.2026)

Kirons Auftrag vom 25.12.2026, 16:52 UTC: etwas "rüberlaufen zu lassen, die guckt, ob eventuell Minusse auf irgendeine Art und Weise noch
anders in Profite verwandelt können werden".

**Ergebnis: Durchgefallen. Kein Bot ändert sich.** Die einzige Spur aus den Lernjahren hielt ab 2024 nicht.

Regel in `suche/VORAB_gegeneinander.yaml` (Siegel im Protokoll), Programm `suche/gegeneinander.py`, Trades und Gegenrechnung im
Projektordner `verbesserung/minus-2026-12-25/`. Ein zweites, einfaches Programm kommt auf dieselben Zahlen.

## Die Lernjahre 2015 bis 2018 und 2022 bis 2023

14 Bots, 2.773 Verluste am Stop und 1.107 Verluste beim Zeit-Ausstieg. Angesehen, ohne Urteil:

| Idee | Ergebnis |
|---|---|
| nach dem Stop noch einmal einsteigen | in allen gerechneten Fassungen im Minus, bei vier Stunden Haltezeit −150 bis −183 R |
| am Stop umdrehen | vier Stunden rund null (−2 und +13 R in zwei Rechnungen), sonst −50 bis −131 R |
| Tokio-Bot am Stop umdrehen | sah gut aus (+55 R), ist aber der zweite Ausbruch des Tages, der ab 2024 schon mit −0,9 R in 250 Trades gemessen ist |
| Gebühr über Nacht sparen | zu selten, weniger als jeder sechste Trade endet kurz nach der Gebühr |
| Trades in teuren Stunden | die Kosten schwanken je Stunde um höchstens 0,03 R |
| Trade auslassen, wenn ein anderer Bot dagegen steht (Regel A) | +28 R, p 0,24, zu schwach |
| Position schließen, wenn der Stop eines gegenläufigen Bots fällt (Regel B) | +50 R, p 0,03, die einzige Spur |

## Das Urteil 01/2024 bis 10/2026

| Regel | Positionen | Gewinn der Regel | je Hälfte | 2024, 2025, 2026 | p |
|---|---|---|---|---|---|
| B | 137 | −15,2 R (rund −76 € bei 5 € je R) | −23,0 und +7,8 | −13,9, −7,6, +6,3 | 0,85 |
| A, nur Auskunft | 185 | −30,9 R | −18,4 und −12,5 | +1,9, −19,2, −13,5 | 0,90 |

Zufällig früher geschlossene Trades derselben Bots verlieren ähnlich viel (−11,6 R). Mit 15 Minuten Verspätung −19,5 R, mit 60 Minuten −13,4 R.
Nachrichten (nur Auskunft): Von den 137 Schlüssen lagen 11 in den 24 Stunden nach einem großen US-Termin, sie kosteten zusammen 11,4 R. Ein
Zusammenhang mit lauten Nachrichtentagen ist nicht erkennbar.

## Was man daraus lernt

- Bots, die gegeneinander stehen, sind kein Fehler. Jeder verdient auf seine Weise, und wer einen davon abwürgt, verliert dessen Gewinner.
- Die Ausstiegszeit in einer Trade-Liste ist nicht immer die Kerze, in der der Stop fiel. Bei den Scalpern und der Groß-Box liegt sie oft eine
  oder zwei Kerzen daneben. Eine Rechnung, die nach einem Stop beginnt, muss die Kerze selbst suchen, sonst kennt sie die Zukunft. So sah
  Umdrehen bei den Scalpern zuerst nach +0,2 bis +0,4 R je Trade aus und war danach null.

## Der Minus-Prüfer

Im Projektordner `verbesserung/minus-pruefer/` rechnet ein Programm jede Woche jeden fertigen Demo-Trade mit acht anderen Ausgängen nach und
sucht bei jedem Verlust nach Fehlern. Es liest nur. Gezählt wird ab dem 26.12.2026 mit festen Blicken bei 100, 200 und 400 Trades. Von den 402
Trades bis zum 25.12.2026 ließen sich 336 nachrechnen. Nur Umdrehen lag klar vorn (+55 R), davon 39 R aus einer einzigen Woche.

Nicht wiederholen: andere Haltezeiten, Stops oder Verzögerungen für A und B auf denselben Jahren, Einsteigen oder Umdrehen nach dem Stop.
