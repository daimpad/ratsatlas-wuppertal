# Themen – Grundzuordnung für Wuppertal (Schritt 1)

Stand 30.11.2026 · Grundlage: Entscheidung des Auftraggebers vom 30.11.2026 (CLAUDE.md 9) · lokaler Lauf vom 25.11.2026 (8.592 Vorlagen ab 2020), ohne Netz

## Ausgangslage

`pipeline/topics.py` ordnet jeder Vorlage bis zu zehn Themen zu, aus drei Hinweisen: federführendes Amt, beratendes Gremium, Stichwort im Titel. Die Ämtertabelle stammte aus Bonn und las die ersten zwei Ziffern einer Bezeichnung als Bonner Amtsnummer. In Wuppertal erhielten so 1.222 Federführungen ein Thema, nahezu alle falsch (etwa „403.5 Beteiligungsmanagement“ als Schule und Bildung). Die Tabelle ist seit Pull Request #78 abgeschaltet.

## Vorgehen

- **Ämter und Gremien:** `pipeline/themen_wuppertal.tsv`, je Eintrag Thema (oder bewusst leer), Grund und Vermerk „Annahme“.
  - 94 Ämter aus `explore/ergebnisse/aemter.tsv` (95 Organisationen, ein Name doppelt): 47 mit Thema; 13 Zuordnungen sind Annahmen.
  - 41 Gremiennamen mit Beratungen ab 2020: 32 mit Thema; 9 Zuordnungen sind Annahmen.
  - Ohne Thema bleiben Querschnittsstellen (Büro OB, Geschäftsbereiche, Personal, IT, Recht) sowie Rat, Hauptausschuss, Bezirksvertretungen, Finanz- und Rechnungsprüfungsausschuss.
  - Unbekannte Ämter erhalten kein Thema; für unbekannte Gremien gelten weiter die Namensmuster.
- **Stichwörter:** Die Bonner Liste bleibt die Grundlage. Ergänzt sind Wuppertaler Begriffe (Schwebebahn, Bahntrassen, Seilbahn, Döppersberg, Bundesgartenschau, Pina Bausch Zentrum, Löschwasser) und Lücken aus einer ersten Sichtung („Tempo-30“ mit Bindestrich, P+R, „autofrei“, Autobahn, Radabstellanlagen, Fahrpläne, Markierungen).
- **Schalter:** Tabelle und neue Stichwörter wirken nur mit `RATSATLAS_THEMEN_WUPPERTAL=ja` (`config.THEMEN_WUPPERTAL`). Bis zur Prüfung von Hand bleibt die Seite beim bisherigen Stand: Themen nur aus Gremium und Stichwort.

## Messung (`inventur/themen_messung.tsv`)

| | bisher | Wuppertal |
|---|---|---|
| ohne Thema | 2.216 (26 %) | 1.443 (17 %) |
| ein Thema | 4.860 | 5.287 |
| zwei Themen | 1.271 | 1.617 |
| drei und mehr | 245 | 245 |

Je Thema (Wuppertal): Verkehr 2.098, Wirtschaft 1.648, Bauen 1.534, Soziales 806, Umwelt 759, Bildung 626, Kinder 556, Kultur 511, Sicherheit 477, Beteiligung 390. Der Rückgang bei Wirtschaft (bisher 2.129) kommt vom Finanzausschuss, der Vorlagen aller Themen berät und nun kein Thema mehr vergibt.

Ohne Thema bleiben vor allem Vorlagen mit Federführung des Büros OB (rund 900), Verwendungen freier Mittel der Bezirksvertretungen, Besetzungen von Gremien und Wahlen sowie politische Anträge ohne Fachbegriff im Titel.

## Prüfung von Hand

`inventur/themen_pruefbogen.tsv`: 50 zufällig gezogene Vorlagen (Startwert 20261201). Sie ist unabhängig von der Entwicklungsstichprobe (Startwert 20261130), an der die Stichwörter berichtigt wurden. Je Zeile in die Spalte `urteil`: richtig, teilweise oder falsch; in `fehlt` ein fehlendes Thema; `bemerkung` frei. Titel mit derselben Maske für Hausnummern wie auf der Seite.

## Offen

- Gleichstellung und Digitalisierung haben kein eigenes Thema in der Liste der zehn Themen. Sollen sie eines bekommen?
- Die 22 Annahmen in der Tabelle, etwa GMW → Bauen, ESW → Sicherheit, WAW → Umwelt, Zoo → Kultur, BUGA → Bauen.
- Freischaltung auf der Seite (`RATSATLAS_THEMEN_WUPPERTAL=ja` in `pages.yml`) erst nach der Prüfung von Hand.
