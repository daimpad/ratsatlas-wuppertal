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

## Schritt 2: Pilotseite „Verkehr und Mobilität“ (Plan freigegeben 30.11.2026)

- **Gerüst** (`pipeline/dossier.py`, `prozessbild.py`, `site/thema.js`): Pfade, Stadtname und Quelle aus `config`. Es entfallen die berechnete Frist (`FRIST_TAGE` None), OParl-Lite, der Bonner Bürgerantrag-Link, die Bonner Haushaltszeilen und die Gremienbesetzung. Bezirksvertretungen „BV …“, Rat „Rat der Stadt Wuppertal“, Wuppertaler Finanzausschuss. Neu ist `frueher_ab`: Vorlagen der Wahlperiode 2020–2025 stehen je Strang eingeklappt; sie zählen nicht in Bild, Kachel, Balken und Feed.
- **Seite** (`pipeline/themenseiten/verkehr_wuppertal.py`): sechs Stränge – Schwebebahn, Bus und Bahn; Parken; Rad- und Fußverkehr; Tempo, Verkehrsregeln und Sicherheit; Straßen und Brücken; Weitere (nach Stadtbezirk). Grundlage ist die Themenzuordnung aus Schritt 1, dazu Vorlagen des Straßenverkehrsamts (405) mit einem Verkehrswort im Titel. Ausgeschlossen sind Formalia der Ausschüsse (Schriftführung, Besetzung, Sitzungstermine). Die Bonner Themenseiten bleiben im Code (`themenseiten.BONN`) und erscheinen nicht.
- **Umfang mit den lokalen Daten:**

  | Strang | seit 01.11.2025 | 2020–2025 |
  |---|---|---|
  | Schwebebahn, Bus und Bahn | 41 | 183 |
  | Parken | 20 | 174 |
  | Rad- und Fußverkehr | 68 | 506 |
  | Tempo, Verkehrsregeln und Sicherheit | 32 | 209 |
  | Straßen und Brücken | 33 | 208 |
  | Weitere | 93 | 547 |

- **Prüfbogen** `inventur/themen_verkehr_pruefbogen.tsv`: 36 Vorlagen, je 5 je Strang, dazu eine Gegenprobe von 6 nicht zugeordneten Vorlagen mit Verkehrswort im Titel. Spalte „urteil“: passend / teilweise / unpassend, bei der Gegenprobe fehlt / richtig ausgelassen.
- **Bekannte Lücke:** Das Stichwort „Bewohnerparken“ fehlt in der Themenzuordnung. Gefunden werden nur „Anwohnerpark…“ und „Parken“ als eigenes Wort. Solche Vorlagen kommen bisher nur über den Ausschuss für Verkehr oder das Amt ins Thema. Die Ergänzung folgt mit der Auswertung der Prüfbögen.
- **Prüfung:** `tests/test_themenseite_verkehr.py`; Browser-Prüfung `tests/browser/themen.test.mjs` mit erfundenen Vorlagen (axe bei 1440, 1024 und 390 px ohne Befund).
- **Zeitleiste:** Punkte bleiben an ihrem Datum und werden übereinander gestapelt (bis zu 13 Beschlüsse des Ausschusses für Verkehr am selben Tag). Das Bonner Verfahren schob sie stattdessen nach rechts, bis zu mehreren Monaten.
- **Sichtbar** erst nach der Prüfung von Hand: Dafür sind `RATSATLAS_THEMEN_WUPPERTAL=ja` und das Zusatzthema `themenseiten` in `pages.yml` nötig.

## Ergebnis der Prüfung (01.12.2026)

Die Urteile hat Claude vorgeschlagen (Spalten `vorschlag_*` in beiden Prüfbögen); der Auftraggeber hat sie übernommen.

| Prüfbogen | Ergebnis |
|---|---|
| Themen (50 Vorlagen) | 34 richtig, 7 teilweise, 8 falsch, 1 nicht prüfbar; Präzision 0,69, mit Teiltreffern 0,84 |
| Verkehr (30 zugeordnet, 6 Gegenprobe) | 24 passend, 4 teilweise, 2 unpassend; Gegenprobe 4 richtig ausgelassen, 2 fehlend |

Korrekturen (Auswahl des Auftraggebers), nur mit `RATSATLAS_THEMEN_WUPPERTAL=ja`:

- **Stichwörter:** Trassen, Radfreigabe, Bürgersteig, Schulweg (auch Verkehr), Fußgängerbrücke, Parkregelung, Parkverbot, Bewohnerparken; GFG-Mittel, Schlüsselzuweisungen; Veranstaltungen; Inklusion.
- **Fehltreffer:** Formalia der Gremien (Schriftführung, Besetzung, Sitzungstermine) erhalten kein Thema über das Gremium. „Gymnasium“, „Ampel“ und „Kreuzung“ zählen nicht nach einer Ortsangabe („am …-Gymnasium“, „im Bereich von Ampelkreuzungen“). Bebauungs- und Flächennutzungspläne erhalten Verkehr nicht über ein Wort im Titel.
- **§ 24 GO NRW:** Bürgeranträge und Bürgeranregungen erhalten zusätzlich „Beteiligung, Integration und Internationales“. Die Regel ist enger als `maske.EINWOHNER_TITEL` und erfasst kein „Einwohnermeldeamt“.
- **Tabelle:** Die 22 Annahmen sind bestätigt. Gleichstellungsstelle und Ausschuss für Gleichstellung gehören zu „Soziales, Wohnen und Gesundheit“.
- **Verkehrsseite:** Beleuchtung und Brücken gehen zu „Straßen und Brücken“, die Bahnhofs-Mall zu „Weitere“, Parkregelung zu „Parken“.

Wirkung (lokaler Lauf vom 30.11.2026, 8.669 Vorlagen, `inventur/themen_messung.tsv`):

- ohne Thema 1.325 statt 1.443 Vorlagen;
- Beteiligung 804 statt 390 (§ 24 GO);
- Kultur 592 statt 511 (Veranstaltungen);
- Stränge der Verkehrsseite seit 01.11.2025: Bus und Bahn 41, Parken 22, Rad- und Fußverkehr 72, Tempo 33, Straßen und Brücken 40, Weitere 103.

Die Korrekturen sind an derselben Stichprobe entwickelt; eine neue, unabhängige Stichprobe steht aus.

Freigeschaltet in `pages.yml`: `RATSATLAS_THEMEN_WUPPERTAL`, `RATSATLAS_FRAKTIONEN_WUPPERTAL` und das Zusatzthema `themenseiten` (Kachel „Verkehr und Mobilität“ im Menü „Themen“).
