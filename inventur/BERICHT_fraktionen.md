# Einheitliche Fraktionsliste

Stand 30.11.2026 · Grundlage: Entscheidung des Auftraggebers vom 30.11.2026 (CLAUDE.md 9) · lokaler Lauf vom 16./17.11.2026 (8.592 Vorlagen ab 2020), ohne Netz

## Befund

- **Keine Fraktionen in der Schnittstelle:** Die Schnittstelle führt nur Gremien (145, Präfix `gr`) und Stellen der Verwaltung (95, Präfix `at`) als Organisationen, aber keine Fraktionen. Einzige Ausnahme ist die „Ratsgruppe BSW“ unter `at/120`. Eine Zuordnung der Einreichenden zu Organisationen der Quelle ist daher nicht möglich; es gibt auch keine Mitgliederlisten.
- **Grundlage der Liste:** Sie stammt allein aus den Vorlagenarten (`paperType`) und, wo diese keine Einreichenden nennen, aus dem Titel.
- **Schreibweisen:** Die Vorlagenarten enthalten 16 Schreibweisen von Einreichenden. Davon waren 9 schon vereinheitlicht. Uneinheitlich blieben „Gr“ (15 Vorlagen, bisher als eigene „Partei“) und „FW“ (2).

## Umsetzung

- **Tabelle** `pipeline/fraktionen_wuppertal.tsv`: Schreibweise → einheitlicher Name (Kurzform für Suche und Filter, wie bisher), Langname, Art (Fraktion, Gruppe, Einzelmandat), Wahlperioden, Anzahl, Beleg (eine Vorlagenart) und Vermerk „Annahme“.
- **„FDP“ und „FDP / WfW“** bleiben getrennt (Entscheidung 30.11.2026). Ob es dieselbe Fraktion ist, geht als Frage an die Stadt.
- **„Gewähltes Mitglied“** bleibt ein Einzelmandat ohne Namen.
- **Titel:** Neu gesucht werden Freie Wähler, BSW, LokalPatrioten und die Kurzform „B90/G“. Hinter „Antrag“ oder „Anfrage“ wird jetzt in 60 statt 25 Zeichen gesucht, damit gemeinsame Anträge alle Genannten erfassen.
- **Bezirksfraktionen:** Der Bezirk kommt wie bisher aus der einzigen beratenden Bezirksvertretung, abgeleitet. Beraten keine oder mehrere, bleibt der Bezirk offen.
- **Schalter:** Annahmen und Titelregeln wirken nur mit `RATSATLAS_FRAKTIONEN_WUPPERTAL=ja`. Ohne Schalter bleibt die Seite wie bisher.

## Wirkung mit Schalter

125 von 8.592 Vorlagen erhalten andere oder zusätzliche Einreichende, 108 davon über den Titel gemeinsamer Anträge.

| Einreichende (Zahl der Vorlagen) | bisher | mit Schalter |
|---|---|---|
| Grüne | 525 | 595 |
| SPD | 541 | 556 |
| CDU | 486 | 524 |
| Die Linke | 264 | 299 |
| FDP | 28 | 62 |
| Freie Wähler | 50 | 58 |
| BSW | 3 | 7 |
| „Gr“, „FW“ | 17 | 0 |

Stichprobe der über den Titel geänderten Vorlagen (12 Fälle): Alle zusätzlich erkannten Fraktionen stehen so im Titel. Ein Beispiel: „Antrag der Fraktionen von SPD, CDU, BÜNDNIS 90/DIE GRÜNEN und FDP“ ergab bisher nur SPD, jetzt alle vier.

## Prüfung von Hand

Die Tabelle selbst mit 16 Zeilen; besonders die Annahmen:
- „Gr“ → Grüne
- „FW“ → Freie Wähler
- Langname „FDP / Wählergemeinschaft für Wuppertal“
- Art von „LokalPatrioten“

## Offen

- Ob „FDP“ und „FDP / WfW“ dieselbe Fraktion sind.

## Prüfung (01.12.2026)

Der Auftraggeber hat die Tabelle bestätigt, einschließlich der vier Annahmen: „Gr“ = Grüne, „FW“ = Freie Wähler, Langname von „FDP / WfW“ und LokalPatrioten als Gruppe (Art weiter nicht belegt). `RATSATLAS_FRAKTIONEN_WUPPERTAL=ja` ist in `pages.yml` gesetzt.
