<p align="center"><img src="site/favicon.svg" width="64" height="64" alt=""></p>

<h1 align="center">Ratsatlas Wuppertal</h1>

<p align="center"><strong>Womit befassen sich Rat, Ausschüsse und Bezirksvertretungen der Stadt Wuppertal – wo, wann und wer ist beteiligt?</strong></p>

<p align="center">
  <a href="https://github.com/daimpad/ratsatlas-wuppertal/actions/workflows/tests.yml"><img src="https://github.com/daimpad/ratsatlas-wuppertal/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Code-MIT-2563eb" alt="Code: MIT"></a>
  <a href="data/LICENSE-DATA.md"><img src="https://img.shields.io/badge/Daten-siehe%20LICENSE--DATA-6b7280" alt="Daten: siehe data/LICENSE-DATA.md"></a>
</p>

> **Stand 25.12.2026: online mit Ratsdaten.** Der automatische Abruf ist seit der Nacht 10./11.12.2026 unterbrochen: Vor der OParl-Schnittstelle der Stadt steht eine Browserprüfung, die ein automatischer Abruf nicht besteht und die das Projekt nicht umgeht. Eine Ausnahme ist bei der Stadt angefragt. Bis dahin zeigt die Seite einen teilweise aktualisierten Stand und weist darauf hin.

Der Ratsatlas Wuppertal zeigt die öffentlichen Vorlagen aus dem Ratsinformationssystem der Stadt Wuppertal ab 2020 auf einer Karte, einer Zeitleiste und als Liste – für Bürgerinnen und Bürger ohne Verwaltungswissen. Jede Angabe führt zum Original; was abgeleitet ist, ist gekennzeichnet.

**Seite:** https://wuppertal.ratsatlas.de/ · Ausweichadresse: https://daimpad.github.io/ratsatlas-wuppertal/ · **Technik:** [TECHNIK.md](TECHNIK.md)

## Was die Seite zeigt

| Frage | Inhalt |
|---|---|
| **Wo?** | Vorlagen mit Ortsbezug auf der Karte; Auswahl nach 10 Stadtbezirken und 69 Quartieren, wo belegbar bis zu Straße, Adresse oder Bebauungsplan. |
| **Wann?** | Je Vorlage eine Prozesslinie: Veröffentlichung, Beratungen (Gremium, Datum, Tagesordnungspunkt, Rolle, Ergebnis wörtlich), Folgevorlagen; kommende Sitzungen als offene Stationen. |
| **Wer?** | Federführendes Amt, befasste Gremien (Rat, Ausschüsse, 10 Bezirksvertretungen), einreichende Fraktionen und Gruppen. |

Dazu Suche, zehn Themenseiten, Haushalt 2026/2027, kommende Sitzungen, neue Vorlagen, Erklärung der Begriffe, Feeds und ein Datenpaket. Zeitraum: Vorlagen ab 01.01.2020 (Wahlperioden 2020–2025 und 2025–2030). Weitere Zusatzthemen aus Bonn (u. a. Baustellen, Wahlen, Ratsassistent) sind abgeschaltet, nicht gelöscht (CLAUDE.md 9).

## Stand der Arbeit

Hauptadresse ist https://wuppertal.ratsatlas.de/ (Plesk aus Branch `deploy`), Ausweichadresse https://daimpad.github.io/ratsatlas-wuppertal/ (Canonical auf die Hauptadresse). Beide zeigen seit 19.11.2026 die Ratsdaten, seit 23.11.2026 mit Datenpaket, und sind seit 05.12.2026 indexiert. Live-Prüfung (nach jeder Veröffentlichung und täglich) und Linkprüfung (monatlich) fragen keine Server der Stadt an ([TECHNIK.md](TECHNIK.md)).

| Phase | Stand |
|---|---|
| 0 Kopie und Inventur | abgeschlossen ([Bericht](inventur/BERICHT_phase0.md)) |
| 1 Exploration | abgeschlossen; Messstufen und Ergebnisse in [explore/STUFEN.md](explore/STUFEN.md) |
| 2 Datenpipeline | in Betrieb, automatischer Abruf derzeit unterbrochen (siehe oben) |
| 3 Verortung | Stufe B in Betrieb: 3.947 von 8.796 Vorlagen mit Ortsbezug (Stand 25.12.2026), davon 394 nur über die beratende Bezirksvertretung; Stufe C (Sprachmodell) nicht begonnen ([Bericht](inventur/BERICHT_phase3_verortung.md)) |
| 4 Frontend | in Betrieb; Browser-Tests mit axe, Tastatur und Kontrast, Prüfung mit Bildschirmleser offen ([WCAG-Prüfung](inventur/WCAG_vorpruefung.md)) |
| 5 Repository und Deployment | in Betrieb; Lizenz der Ratsdaten offen |
| 6 Verifikation | 24.11.2026: 50 von 50 Vorlagen stimmen in den geprüften Feldern mit der OParl-API überein; Abgleich von Hand mit ris.wuppertal.de offen ([Bericht](inventur/BERICHT_phase6.md)) |

## Herkunft

- Ausgangsstand ist der Code des Ratsatlas Bonn (daimpad/allris-test) @ `52fe9ca`, als unabhängige Kopie ohne Daten und mit eigener Historie (https://github.com/daimpad/allris-test).
- SessionNet-Adapter, Messwerkzeuge in `explore/`, Test-Workflow und weitere Teile aus [daimpad/ratsatlas-koeln](https://github.com/daimpad/ratsatlas-koeln) @ `d609111`.
- Einzelheiten und Drittanbieter-Bestandteile: [NOTICE](NOTICE).

## Quellen und Lizenzen

| Quelle | Wofür | Lizenz |
|---|---|---|
| OParl-API der Stadt Wuppertal (`oparl.wuppertal.de`, Somacos Session) | Vorlagen, Beratungen, Sitzungen, Gremien, Ämter | **ausstehend** (Feld `license` leer; Nutzung mündlich zugesagt, schriftliche Bestätigung offen); Namensnennung „Stadt Wuppertal“ immer |
| Quartiere, Straßenverzeichnis, georeferenzierte Bestandsadressen (`daten.wuppertal.de`) | Gebiete und Verortung | CC BY 4.0 |
| Stadtbezirke (`offenedaten-wuppertal.de`) | Gebiete | laut Open-Data-Katalog CC BY 4.0 (Quellenprüfung 10.11.2026) |
| Haushaltsplan 2026/2027 der Stadt Wuppertal, Band 1 | Haushaltsseite, Themenseiten, Maßnahmen auf der Karte | nicht angegeben, Klärung offen |
| Bebauungspläne: rechtsverbindliche und laufende Verfahren | Verortung über die Plannummer; Flächen unverändert | CC BY-ND 4.0; Open.NRW nennt abweichend „Andere geschlossene Lizenz“, Klärung offen |
| OpenStreetMap | nur nachrangig für Orte ohne Adresse, getrennt gekennzeichnet | ODbL 1.0 |
| OpenStreetMap über Protomaps (eigene graue Kacheln, `kacheln.yml`) und Kacheln von `tile.openstreetmap.org` | Kartenhintergrund (grau aus eigenen Kacheln, farbig von OpenStreetMap; ohne eigene Kacheln grau gefiltert), Vorschaubild für geteilte Links | Daten ODbL 1.0, © OpenStreetMap-Mitwirkende; Kacheln nach der Tile Usage Policy der OSMF |

Namensnennung auf jeder Seite und in jedem Export ([data/LICENSE-DATA.md](data/LICENSE-DATA.md), Entwurf; die Geodaten liegen in `data/geo/`):

- „Datenquelle: Stadt Wuppertal – offenedaten-wuppertal.de, CC BY 4.0“
- Bebauungspläne: „Datenquelle: Stadt Wuppertal – offenedaten-wuppertal.de, CC BY-ND 4.0“

## Grenzen

- **Zeitraum:** Vorlagen vor dem 01.01.2020 sind nicht enthalten.
- **Verortung in Stufen:** A (Ort aus der Quelle) entfällt, die Quelle nennt keine Orte; B über Adressen, Straßen, Quartiere, Stadtbezirke und Plannummern; C per Sprachmodell ist nicht umgesetzt. Jede Verortung nennt Methode, Konfidenz und Fundstelle. Prüfung von Hand am 19.11.2026 (30 Vorlagen): 26 richtig, 4 teilweise, 0 falsch; die Stichprobe ist klein (95-%-Intervall für „richtig“: 0,70–0,95).
- **Ableitungen:** Einreichende sind aus der Vorlagenart abgeleitet. Das federführende Amt nennt die Quelle bei 85 % der Vorlagen (Vollabruf 17.11.2026); es fehlt fast nur bei Anträgen und Anfragen der Fraktionen. Themen sind aus Amt, Gremium und Stichwörtern abgeleitet (letzte Stichprobe, 111 Vorlagen: 72 % passend, mit teilweise passenden 92 %; [Bericht](inventur/BERICHT_themen_phase1.md)).
- **Volltexte:** Bis zur Lizenzklärung keine Volltexte, Zitate, Auszüge oder PDFs der Stadt; die Seite verlinkt auf das Original.
- **Datenschutz:** keine Verortung von Wohnadressen natürlicher Personen; Anregungen und Beschwerden nach § 24 GO NRW nur auf Quartiers- oder Straßenebene; keine Personennamen aus dem System-Objekt der Schnittstelle oder aus Dokumenten ([site/datenschutz.html](site/datenschutz.html)).
- **Nicht einsehbar:** nichtöffentliche Beratungen und die Arbeit innerhalb der Verwaltung.
- **Maßgeblich** ist immer das Original im Ratsinformationssystem (https://ris.wuppertal.de/).

## Abruf der Ratsdaten

- Nur über die OParl-Schnittstelle, kein Scraping von `ris.wuppertal.de`.
- Eine Verbindung, mindestens 2 s Abstand, nachts (23–1 Uhr), nach Fehlern Pausen bis 3 Stunden (regelmäßiger Abruf; bei Messungen höchstens 30 min, danach Abbruch), User-Agent mit Projektadresse und Kontakt.
- Regelmäßiger Abruf jede Nacht aus GitHub Actions (`pages.yml`), nur neue und geänderte Vorlagen, einmal je Woche zusätzlich die 1.000 neuesten; die Stadt hat dem mündlich zugestimmt (17.11.2026). Messungen (`explore/`) nur mit eigener Freigabe und nicht aus GitHub Actions.
- Derzeit unterbrochen (Browserprüfung der Schnittstelle, HTTP 403). Übergang: Der Betreiber öffnet einzelne Antworten selbst im Browser; gekürzt liegen sie in `data/nachtrag/oparl.json` ([TECHNIK.md](TECHNIK.md)).
- Fällt der Abruf aus, zeigt die Seite den letzten gültigen Datenstand und kennzeichnet ihn als solchen.

## Entwickeln

```bash
pip install -r requirements.txt pytest pypdf==6.17.0             # wie .github/workflows/tests.yml
RATSATLAS_SPERRE=$(mktemp -d) python3 -m pytest -q tests        # ohne Anfragen an die Stadt
(cd tests/browser && npm ci && npx playwright install chromium) && node --test "tests/browser/*.test.mjs"
python3 tools/seite_bauen.py && python3 -m http.server -d _site 8000   # fertige Seite wie pages.yml
```

Ordner: `pipeline/` Abruf, Aufbereitung und Seitenbau · `site/` Seite · `explore/` Messwerkzeuge der Phase 1 · `inventur/` Inventur und Berichte · `tests/` Tests mit erfundenen Daten · `tools/seite_bauen.py` fertige Seite bauen · `.github/workflows/` Tests, Abruf und Veröffentlichung · `.github/workflows-inaktiv/` übernommene Bonner Workflows, abgeschaltet.

## Mitmachen, Kontakt, Lizenz

Hinweise auf falsche Orte oder Fehler bitte als [Issue](https://github.com/daimpad/ratsatlas-wuppertal/issues/new/choose); wie man am Code mitarbeitet, steht in [CONTRIBUTING.md](CONTRIBUTING.md).

Kontakt: contact@nozilla.de · [Impressum](https://nozilla.de/impressum/) · Code: [MIT](LICENSE) · Daten: [data/LICENSE-DATA.md](data/LICENSE-DATA.md) (Entwurf) · Herkunft und Drittanbieter: [NOTICE](NOTICE)
