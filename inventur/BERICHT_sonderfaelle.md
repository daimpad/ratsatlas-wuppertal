# Sonderfälle: nicht öffentliche TOPs, zurückgezogene Vorlagen, abgesagte Sitzungen

Stand 01.12.2026 · lokale Daten des Abrufs vom 30.11.2026 (8.669 Vorlagen ab 2020, 1.427 Sitzungen, 17.878 Beratungen mit Sitzung), ohne Anfragen an die Stadt · offener Punkt aus CLAUDE.md 8

## Befunde

| Frage | Befund |
|---|---|
| Nicht öffentliche TOPs | Alle 26.149 TOPs der Schnittstelle tragen `public: true`; nicht öffentliche Punkte werden nicht geliefert. Lücken in der Hauptnummer nur in 16 Sitzungen (21 Nummern). Umfang nicht messbar. |
| Abgesagte Sitzungen | `cancelled` ist nie gesetzt. 54 Sitzungen nennen die Absage im Namen („Absage …“, „Die Sitzung … entfällt“, „fällt aus“, „abgesagt“), 39 davon 2020–2021. Darin 439 Beratungen, 98 mit Ergebnis (etwa „Entgegennahme ohne Beschluss“ ohne Sitzung). |
| Zurückgezogen | 105 TOPs; 95 Vorlagen, bei 80 das letzte Ergebnis. |
| Weitere | „abgesetzt“ 92 TOPs, „zurückgestellt“ 65, „erledigt durch Beschluss zu einem anderen TOP“ 82, „in der Sache erledigt“ 79. |
| Ohne Sitzung | 410 Beratungen ohne Sitzung und TOP (geplant, nicht terminiert oder nicht öffentlich; nicht unterscheidbar). |

## Fehler in den Ständen

Die Regeln in `pipeline/process.py` kannten nur Bonner und Kölner Wortlaute. „vertagen“ (792 TOPs), „zurückgestellt“ und „abgesetzt“ galten als abschließend, „Entgegennahme ohne Beschluss“ bei einer entscheidenden Beratung als Entscheidung. Folge: 2.891 Vorlagen standen fälschlich auf „entschieden“.

| Stand | bisher | neu (Simulation) |
|---|---|---|
| entschieden | 8.004 | 5.113 |
| beraten, ohne Entscheidung | 85 | 2.148 |
| in Beratung | 52 | 880 |
| offen | 528 | 528 |

Der neue Stand „zurückgezogen“ nimmt davon die Vorlagen mit diesem Ergebnis auf (ohne Entscheidung). Die genauen Zahlen ergibt der nächste nächtliche Lauf.

## Umsetzung (Entscheidung des Auftraggebers 01.12.2026)

- `process.SCHLEIFE` um „vertagen“, „zurückgestellt“, „abgesetzt“; `process.KEIN_BESCHLUSS` um „ohne Beschluss“, „zurückgezogen“.
- Neuer Stand „zurückgezogen“ (`process.STAENDE`, Glossar, Filter, Legende, Balken der Themenseiten, Mitwirkung). Eine Entscheidung geht vor; ausstehende Beratungen zählen danach nicht mehr.
- Absage aus dem Sitzungsnamen (`sessionnet.absage`, `cancelled_quelle` „sitzungsname“), gekennzeichnet als abgeleitet; Ergebnisse bleiben wörtlich; abgesagte Sitzungen erscheinen nicht unter kommenden Terminen. Wirksam ab dem nächsten Abruf.
- Nicht öffentliche TOPs: keine Änderung; die Seite zeigt nur, was die Schnittstelle liefert.

## Offen

- Bedeutung von „abgesetzt“, „zurückgestellt“, „erledigt …“ und „nur Rat“ nach der Wuppertaler Geschäftsordnung (nicht geprüft). Glossareinträge für alle beobachteten Ergebnisse seit 01.12.2026 (Nachtrag unten), allgemein formuliert.
- „in der Sache erledigt“ bei einer entscheidenden Beratung zählt weiter als „entschieden“; ob das zutrifft, hängt von der Geschäftsordnung ab.
- Abweichung für den gemeinsamen Kern: Köln und Bonn kennen diese Wortlaute und Absagen im Namen nicht.

## Nachtrag: Glossar der Ergebnisse (01.12.2026)

Zählung über alle 26.149 Tagesordnungspunkte der 1.427 Sitzungen des Abrufs vom 30.11.2026 (`explore/top_ergebnisse.py` → `explore/ergebnisse/top_ergebnisse_ab2020.tsv`): 16.790 mit Ergebnis, 15 verschiedene Werte. Neu im Glossar sind zehn Werte: „vertagen“, „zur Beratung und Entscheidung verwiesen“, „abgesetzt“, „zur Vorberatung verwiesen“, „vertagt auf Rat“, „in der Sache erledigt“, „erledigt durch Beschluss zu einem anderen TOP“, „zurückgestellt“, „nur Rat“ (Annahme) und „zur Entscheidung verwiesen“. „zurückgezogen“ stand schon im Glossar und ist jetzt als beobachtet belegt. Alle Erklärungen sind allgemein gehalten und tragen den Hinweis, dass die Geschäftsordnung nicht geprüft ist.
