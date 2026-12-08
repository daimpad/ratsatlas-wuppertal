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

## Schritt 3: neun weitere Themenseiten (01.12.2026)

Auftrag des Auftraggebers: „Bau nun die anderen Themenseiten“. Ausgewählt wurden alle neun, mit Freigabe je Seite nach der Prüfung, mit Haushalt je Thema und mit den vorgeschlagenen Strängen.

- **Gerüst** (`pipeline/themenseiten/wuppertal.py`): wie die Verkehrsseite.
  - Vorlagen seit 01.11.2025 im Vordergrund, die der Wahlperiode 2020–2025 je Strang eingeklappt.
  - Strang „Weitere“ nach Stadtbezirk; eigene Bahn für die Fachausschüsse des Themas.
  - Gemeinsame Ausschlüsse für Formalia (Besetzung, Verpflichtung, Abberufung und Bestellung, Wahl von Vertretungen, sachkundige Bürgerinnen und Bürger, Delegierte und Prüfer).
- **Herkunft der Stränge:** aus den Bonner Seiten abgeleitet, ohne Bonner Namen und mit Wuppertaler Ämtern, Ausschüssen und Begriffen. Die Seite „Beteiligung, Integration und Internationales“ ist neu.
- **Haushalt je Thema** (`dossier.haushalt_wuppertal`): ordentliche Aufwendungen (Zeile 17) der Produktbereiche aus dem Haushaltsplan 2026/2027, Band 1 – Ergebnis 2024, Ansatz 2026 und 2027, je mit Seite, Link auf die Haushaltsseite. Zuordnung:
  - Verkehr 54, Bauen 51 und 52, Umwelt 53, 55 und 56, Schule 21, Kinder 36;
  - Soziales 31 und 41, Kultur 25 und 42, Wirtschaft 57 und 61, Sicherheit 12;
  - Beteiligung: keiner.
- **Freigabe je Seite:** `RATSATLAS_THEMENSEITEN` (`config.THEMENSEITEN`, Vorgabe „verkehr“). Nicht freigegebene Seiten sind Entwürfe; für sie erzeugt `python -m pipeline themen-stichprobe` nur den Prüfbogen.

### Prüfung von Hand (Vorschläge von Claude, übernommen vom Auftraggeber)

Prüfbögen: `inventur/themen_<thema>_pruefbogen.tsv` (je Strang bis zu 5 Vorlagen, Gegenprobe 6; Startwert 20261201).

| Seite | passend | teilweise | unpassend | Gegenprobe fehlend |
|---|---|---|---|---|
| Bauen und Stadtentwicklung | 20 | 5 | 3 | 2 von 6 |
| Umwelt, Grün und Klima | 17 | 7 | 1 | 4 von 6 |
| Schule und Bildung | 13 | 2 | 5 | 0 von 2 |
| Kinder, Jugend und Familie | 14 | 10 | 1 | 0 von 6 |
| Soziales, Wohnen und Gesundheit | 23 | 4 | 2 | 1 von 6 |
| Kultur und Sport | 17 | 5 | 3 | 4 von 6 |
| Wirtschaft und Finanzen | 8 | 13 | 3 (1 nicht prüfbar) | 5 von 6 |
| Sicherheit und Ordnung | 11 | 6 | 0 | 1 von 6 |
| Beteiligung, Integration und Internationales | 12 | 7 | 5 | 0 von 6 |

### Korrekturen (Auswahl des Auftraggebers)

- **Fehlende Stichwörter** (`topics.py`): Wohnraum, Zweckentfremdung, Mietspiegel, Trinkwasserbrunnen, „begrünt“, Hitze, Bühnen, Orchester, Bäder, Sport auch in Zusammensetzungen (Feriensport), Grundstück, Gewerbeflächen, Arbeitsmarkt, Sparkasse, Feuerwerk, Sprachförderung, Ausländerbehörde, Sozialdienst.
- **Formalia:** Diese Vorlagen erhalten kein Thema über das Gremium und erscheinen auf keiner Themenseite. Dazu zählen Verpflichtung, Abberufung, Neubesetzung, Wahl von Vertretungen, sachkundige Bürgerinnen und Bürger, Delegierte und Prüfer sowie „Bildung des …beirates“. Entlastungen bleiben.
- **Fehltreffer:**
  - die Straße „Katernberger Schulweg“;
  - „Bildung des …“;
  - „temporär“ als Tempo;
  - „Rhein-Ruhr-Wupper“ als Gewässer;
  - „Internationaler Tag …“ als Städtepartnerschaft;
  - barrierefreie Bushaltestellen und Kreuzungen bei Soziales.
- **Reihenfolge der Stränge:** Bei Wirtschaft stehen die Gesellschaften vor Haushalt und Finanzen (Jahresabschlüsse, Sparkasse, Anteile), „Gründung“ zählt nur als Existenzgründung. Bei Schule stehen Schulplätze und Ganztag vor dem Schulbau, bei Umwelt Grün vor der Klimaanpassung.
- **Querschnittsvorlagen:** Berät eine Vorlage in mindestens 4 Fachausschüssen mit Thema, vergibt das Gremium kein Thema (z. B. Haushaltssicherungskonzept). Amt und Stichwort bleiben.
- **Städtepartnerschaften und Europa:** nach den Korrekturen nur noch 1 Vorlage ab 2020, kein eigener Strang mehr; diese Vorlagen stehen unter „Weitere“.
- **Kinder:** Der Strang „Beteiligung von Kindern und Jugendlichen“ (3 Vorlagen ab 2020) ist Teil von „Jugendarbeit, Jugendförderung und Beteiligung“.

### Umfang nach den Korrekturen

Vorlagen seit 01.11.2025, in Klammern Wahlperiode 2020–2025:

| Seite | Stränge |
|---|---|
| Bauen und Stadtentwicklung | Bebauungspläne und Flächennutzungsplan 48 (266) · Stadtentwicklung und Großprojekte 28 (175) · Wohnraum 14 (78) · Denkmalschutz 3 (32) · Städtische Gebäude 48 (184) · Weitere 113 (519) |
| Umwelt, Grün und Klima | Klimaschutz und Energie 5 (50) · Bäume, Grün und Natur 38 (108) · Klimaanpassung, Hochwasser und Gewässer 18 (64) · Abfall und Sauberkeit 7 (54) · Weitere 74 (345) |
| Schule und Bildung | Schulweg und Verkehr an Schulen 7 (50) · Schulplätze und Ganztag 24 (72) · Schulbau und Sanierung 13 (69) · Weitere 62 (250) |
| Kinder, Jugend und Familie | Kitas und Kindertagespflege 14 (92) · Spielplätze und Freiflächen 17 (53) · Jugendarbeit, Jugendförderung und Beteiligung 5 (24) · Familie, Kinderschutz und Hilfen 24 (102) · Weitere 37 (157) |
| Soziales, Wohnen und Gesundheit | Geflüchtete und Unterbringung 4 (25) · Armut, soziale Leistungen und Wohnungslosigkeit 14 (42) · Senioren, Pflege und Inklusion 39 (217) · Gesundheit und Sucht 10 (41) · Gleichstellung und Antidiskriminierung 9 (15) · Weitere 93 (300) |
| Kultur und Sport | Bühnen, Orchester und Tanz 14 (74) · Museen, Bibliotheken und Zoo 6 (64) · Sport und Bäder 37 (132) · Kulturförderung und Veranstaltungen 27 (108) · Weitere 21 (107) |
| Wirtschaft und Finanzen | Städtische Gesellschaften und Eigenbetriebe 100 (509) · Haushalt und Finanzen 107 (448) · Wirtschaftsförderung und Gewerbe 9 (81) · Liegenschaften 12 (50) · Weitere 36 (378) |
| Sicherheit und Ordnung | Feuerwehr und Rettungsdienst 15 (71) · Bevölkerungsschutz und Krisenvorsorge 1 (21) · Ordnung im öffentlichen Raum 32 (35) · Märkte und Veranstaltungen 1 (26) · Weitere 42 (215) |
| Beteiligung, Integration und Internationales | Bürgeranträge und Anregungen (§ 24 GO NRW) 40 (376) · Bürgerbeteiligung und Beiräte 6 (32) · Integration und Zuwanderung 22 (115) · Weitere 18 (125) |

Schwach besetzt bleiben Denkmalschutz, Klimaschutz, Bevölkerungsschutz sowie Märkte und Veranstaltungen. In der Wahlperiode 2020–2025 haben sie jeweils über 20 Vorlagen und bleiben deshalb als Stränge.

### Freigabe und Grenzen

Freigegeben sind alle neun Seiten (Auswahl des Auftraggebers, ohne zweite Prüfrunde); in `pages.yml` steht `RATSATLAS_THEMENSEITEN` mit allen zehn Schlüsseln. Die Korrekturen sind an denselben Stichproben entwickelt; bei Wirtschaft und Beteiligung waren die Teiltreffer zahlreich. Eine neue, unabhängige Stichprobe für alle zehn Seiten steht aus.

Probebau mit den lokalen Daten: alle zehn Seiten und die Übersicht `thema/` gebaut; axe (WCAG 2.1 A und AA) ohne Befund bei 1440 und 390 px auf der Übersicht und sechs Themenseiten.


## Zweite, unabhängige Stichprobe (02.12.2026)

Gezogen mit `explore/themen_stichprobe_zwei.py` (Startwert 20261202) aus der lokalen Datenbank (Abruf vom 30.11.2026), ohne die 327 Vorlagen aller früheren Prüfbögen: `inventur/themen_<thema>_pruefbogen_2.tsv`, 261 Vorlagen. Die Spalten `vorschlag_*` enthalten Vorschläge von Claude; das Urteil trifft der Auftraggeber.

| | passend | teilweise | unpassend | Gegenprobe fehlend |
|---|---|---|---|---|
| erste Runde (01.12.2026, vor den Korrekturen) | 159 | 63 | 25 | 6 von 51 |
| zweite Runde (Vorschläge) | 159 | 39 | 17 | 7 von 46 |

Präzision nach den Vorschlägen 0,74 (95-%-Intervall 0,68–0,79), mit Teiltreffern 0,92 (0,88–0,95); erste Runde 0,64 bzw. 0,90.

Häufigste Fehlerarten in der zweiten Runde:
- Formalia, die die Muster nicht abdecken: Neuberufung, Umbesetzung, Benennung eines Prüfers, Bestellung von Beiratsmitgliedern, Wahlprüfung.
- Zu weite Wörter: „Veranstaltung“ (Kultur), „Bus“ in „Busch“, „finanz“ in Verordnungsnamen, „verbotszone“ beim Halteverbot, „Sicherheit“ bei Verkehrsthemen.
- Zuordnung nur über eine Stelle oder einen gemeinsamen Ausschuss: Betriebsausschuss APH und KIJU, Stelle Bürgerbeteiligung, Ressort 104 bei Veranstaltungen, Umweltausschuss bei Gesundheit.
- Fehlende Stichwörter: Anlehnbügel, Radring, Halteverbot, Stadtbad, Tageseinrichtungen für Kinder, Krise, Unternehmensnachfolge und -netzwerk, Nachhaltigkeitsstrategie, Einfriedung, Rettungswege.

### Ergebnis und Korrekturen (Auswahl des Auftraggebers 02.12.2026)

Die Vorschläge gelten als Urteil. Umgesetzt (`pipeline/topics.py`, `pipeline/themen_wuppertal.tsv`, `pipeline/themenseiten/*_wuppertal.py`):

- **Formalia:** zusätzlich Umbesetzung, Neuberufung, Benennung eines Prüfers, Bestellung von Beiratsmitgliedern, Gültigkeit der Wahl.
- **Fehltreffer:**
  - „Busch“ zählt nicht als Bus;
  - „Veranstaltung“ zählt nicht bei Netzwerk-, Info- und Diskussionsveranstaltungen, Veranstaltungsreihen und „Bericht zur Veranstaltung“;
  - „finanz“ in „Ausbildungsfinanzierung…“ und die Verbotszone beim Halteverbot zählen nicht;
  - „Sicherheit“ in einem Titel über Verkehr zählt nicht für Sicherheit und Ordnung.
- **Stichwörter:** Halteverbot, Anlehnbügel, Radring, Einfriedung, Nachhaltigkeitsstrategie, Stadtbad, Unternehmensnachfolge und -netzwerk, Krisensituation, „Tageseinrichtungen für Kinder“, Rettungsweg.
- **Stellen ohne eigenes Thema:** Der Betriebsausschuss APH und KIJU und die Stelle 001.11 Bürgerbeteiligung vergeben ein Thema nur zusammen mit einem weiteren Hinweis (`topics.NUR_MIT_WEITEREM_HINWEIS`). Damit dabei keine richtigen Zuordnungen verloren gehen, sind zusätzliche Stichwörter aufgenommen: „APH“, Bürgerbudget, Jugendbudget, Vorhabenkarte.

**Wirkung** (lokale Daten, Abruf 30.11.2026): 123 von 8.669 Vorlagen haben andere Themen. Überwiegend entfällt dabei ein Thema:
- Soziales bei 61 Vorlagen, fast alle KIJU-Vorlagen;
- Sicherheit bei 23 Vorlagen, Verkehrssicherheit;
- Kultur bei 8 Vorlagen;
- Wirtschaft bei 6 Vorlagen, Pflegesätze und Pflegeausbildung.

Hinzu kommt ein Thema bei 26 Vorlagen.

Keine der als passend oder richtig ausgelassen beurteilten Vorlagen der zweiten Stichprobe ändert ihren Strang. Von den 17 unpassenden Fällen bleiben 3, für die keine Korrektur ausgewählt wurde:
- eine Veranstaltung, die nur über Ressort 104 bei Verkehr steht;
- Stadttauben am Döppersberg;
- „Gesund aufwachsen“ über den Umweltausschuss.

Die Präzision nach den Korrekturen war damit nicht gemessen.

## Dritte Stichprobe zur Prüfung von Hand (05.12.2026)

Auswahl des Auftraggebers (05.12.2026): eine dritte Stichprobe misst den Stand nach den Korrekturen vom 02.12.2026;
anders als in den ersten beiden Runden urteilt der Auftraggeber selbst, die Vorschläge von Claude stehen in eigenen
Spalten.

- Ziehung `explore/themen_stichprobe_drei.py`, Startwert 20261205, ohne Netz aus der lokalen Datenbank (neu gebaut am
  05.12.2026, Abrufstand 01.12.2026, 8.669 Vorlagen); ausgenommen alle 564 Vorlagen früherer Prüfbögen.
- Je Seite 10 zugeordnete Vorlagen, einfach zufällig über alle Stränge (Anteile wie auf der Seite, nicht je Strang
  geschichtet), dazu bis zu 2 nicht zugeordnete Vorlagen mit passenden Wörtern im Titel (Gegenprobe, eine je
  Verfahren); keine Vorlage doppelt. Ergebnis: 100 Zuordnungen und 11 Gegenproben (bei Umwelt, Bildung, Kinder und
  Kultur blieb nach dem Ausschluss keine Gegenprobe übrig).
- Prüfbogen `inventur/themen_pruefbogen_3.tsv`. Vorschläge von Claude (noch kein Urteil): 74 passend, 16 teilweise,
  8 unpassend, 2 nicht prüfbar; Gegenprobe 11 richtig ausgelassen.

### Ergebnis der Prüfung von Hand (Auftraggeber, 08.12.2026)

Urteile des Auftraggebers in `inventur/themen_pruefbogen_3.tsv` (Spalten „urteil“, „richtiger strang“, „anmerkung“);
sie bestätigen die Vorschläge bis auf drei Fälle, in denen ein abweichender Strang zu „teilweise“ statt „passend“ führt
(Nr. 4, 31, 86). Einzelne Anmerkungen stützen sich auf eine Recherche des Auftraggebers außerhalb des Ratsatlas.

| Maß (100 Zuordnungen, 2 nicht prüfbar, n = 98) | Anteil | 95-%-Intervall (Wilson) |
|---|---|---|
| passend | 71 (0,72) | 0,63–0,80 |
| passend oder teilweise | 90 (0,92) | 0,85–0,96 |
| Thema richtig (passend, nur Strang abweichend, teilweise ohne besseres Thema) | 83 (0,85) | 0,76–0,90 |

- „teilweise“ (19): 8 mit richtigem Thema, aber anderem Strang (Nr. 3, 4, 13, 17, 31, 53, 83, 86); 7, bei denen ein
  anderes Thema näher läge (Nr. 27, 32, 38, 43, 49, 54, 93); 4 ohne bessere Alternative (Nr. 57, 91, 95, 97).
- „unpassend“ (8): Zuordnung nur über ein breit zuständiges Gremium oder Amt (Nr. 14, 18, 29, 88, 96) und Fehltreffer
  über ein Stichwort (Nr. 56 „Pflege“, 74 „Veranstaltungen“, 75 „Sport“).
- Gegenprobe: 11 von 11 richtig ausgelassen.
- Je Seite: Beteiligung 10 von 10 passend; die meisten Abweichungen bei Bauen (2 unpassend, 2 nicht prüfbar) und
  Sicherheit (2 unpassend, 4 teilweise, davon 3 Eigenbetrieb Straßenreinigung).

Vergleich mit dem 02.12.2026 (Vorschläge von Claude als Urteil, je Strang geschichtet, n = 215): passend 0,74
(0,68–0,79), mit Teiltreffern 0,92 (0,88–0,95). Die Werte nach den Korrekturen liegen gleichauf; eine Verbesserung ist
mit dieser Stichprobengröße nicht nachweisbar, eine Verschlechterung auch nicht. Die Urteile vom 02.12. stammen von
Claude, die heutigen vom Auftraggeber; beide Runden sind deshalb nur eingeschränkt vergleichbar.

### Korrekturen (Auswahl des Auftraggebers 08.12.2026)

Umgesetzt in `pipeline/topics.py`, nur mit `RATSATLAS_THEMEN_WUPPERTAL`:

- Stichwort-Fehltreffer: „Pflege“ von Dingen (Pflege des Platzes, Grünpflege, Denkmalpflege) ergibt nicht Soziales;
  „Veranstaltung“ bei Sexismus, Rassismus, Diskriminierung oder Gleichstellung ergibt nicht Kultur; Titel zur
  Verwaltungsorganisation (Beigeordnete, Dezernate, Geschäftsverteilung) erhalten kein Thema über Stichwörter.
- Gremium: Der Ausschuss für Ordnung, Bürgerservice und Digitalisierung vergibt „Sicherheit und Ordnung“ nicht bei
  Titeln zu Digitalisierung, IT und Bürgerservice (Glasfaser, Smart City, Software, KI, Einwohnermeldeamt u. a.).
  Ausgewählt war „nur mit weiterem Hinweis“ für diesen Ausschuss und den Betriebsausschuss Gebäudemanagement; die
  Messung zeigte, dass dabei 170 überwiegend richtige Zuordnungen zu Bauen (Sanierungen, Schulbauten, Monitoring des
  Gebäudemanagements) und richtige Ordnungsthemen ohne eigenes Stichwort (Betteln, Alkoholverbot, Diebstähle)
  verloren gingen. Deshalb die engere Regel für den Ordnungsausschuss; das Gebäudemanagement bleibt unverändert
  (Nr. 14 bleibt ein Fehltreffer).

Wirkung (lokaler Stand 08.12.2026, 8.723 Vorlagen): 25 Vorlagen verlieren ein Thema (Sicherheit 17, Soziales 4,
Kultur 3, übrige je 1, davon 4 Wahlen von Beigeordneten), keine gewinnt eines; ohne Thema 1.296 statt 1.278.
