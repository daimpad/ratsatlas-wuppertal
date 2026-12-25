# Ratsatlas Wuppertal – Vorschau für die Stadt Wuppertal

Entwurf, Stand 30.11.2026 (3. Fassung, vom Auftraggeber bestätigt) · zur Abstimmung mit dem Ratsbüro (001.13) und dem Open-Data-Team (Amt 402) · Anlage zur Bitte um Bestätigung (`ANFRAGE_stadt_wuppertal.md`); Versand nur durch den Auftraggeber

## Was die Vorschau zeigt

Unter https://wuppertal.ratsatlas.de/ zeigt der Ratsatlas Wuppertal die öffentlichen Vorlagen des Rates, der
Ausschüsse und der zehn Bezirksvertretungen seit dem 01.01.2020 – derzeit 8.592 Vorlagen – räumlich, zeitlich und nach
Akteuren geordnet:

- **Wo?** Karte mit Stadtbezirken und Quartieren; rund 45 % der Vorlagen haben einen Ortsbezug (Straße, Adresse,
  Quartier, Bebauungsplan), abgeleitet aus Titel und Dokumenten und jeweils als „abgeleitet“ gekennzeichnet.
- **Wann?** Prozesslinie je Vorlage: Einreichung, Beratungen mit Gremium, Datum, Tagesordnungspunkt und Ergebnis im
  Wortlaut der Schnittstelle, Folgevorlagen; dazu kommende Sitzungen (noch unvollständig, siehe Frage 6).
- **Wer?** Federführendes Amt (bei 85 % der Vorlagen in der Schnittstelle angegeben; es fehlt fast nur bei Anträgen
  und Anfragen der Fraktionen), beratende Gremien, einreichende Fraktionen (aus der Vorlagenart abgeleitet).
- **Haushalt:** Produktbereiche und bezirksbezogene Haushaltsansätze aus dem Haushaltsplan 2026/2027 (Band 1), jede
  Zahl mit Fundstelle.

Die Vorschau ist nicht in Suchmaschinen eingetragen. Maßgeblich bleibt immer das Original im Ratsinformationssystem;
jede Angabe verweist auf ihr Quellobjekt.

## Datenweg und Abrufpolitik

- Quelle: OParl-Schnittstelle `https://oparl.wuppertal.de/oparl/bodies/0001`; kein Abruf der Oberfläche
  ris.wuppertal.de.
- Erster Vollabruf (Nacht 16./17.11.2026): 1.311 Anfragen in gut einer Stunde, ohne Fehler; mittlere Antwortzeit
  4,6 s je Vorlagenseite.
- Danach täglich nachts zwischen 23 und 1 Uhr aus GitHub Actions, nur geänderte Objekte (`modified_since`),
  einmal je Woche zusätzlich die ersten zehn Seiten der Vorlagenliste vollständig; eine Verbindung, Abstand zwischen den Anfragen, Pausen und Abbruch bei Fehlern oder Anzeichen einer Überlastung.
- Dokumente (Anlagen der Vorlagen seit 2020): einmal vollständig abgerufen vom 17. bis 25.11.2026, 15.777 Dateien,
  eine Verbindung, höchstens 2.000 Dateien je Tag. Nach einem Verbindungsabbruch in der Nacht zum 18.11.2026 liefen
  die Abrufe nur noch tagsüber (6–23 Uhr) mit mindestens 10 s Abstand; danach gab es keinen weiteren Abbruch. Künftig
  sollen nur neue oder geänderte Anlagen in derselben Form abgerufen werden. Der Text wird nur ausgewertet, um Orte zu
  erkennen (bei 606 Vorlagen ergab sich daraus ein Ort); die PDF-Dateien werden danach gelöscht. Auf der Seite stehen keine Zitate, keine Auszüge und keine Kopien
  der Dokumente – nur der erkannte Ortsname und der Dokumentteil.
- Anregungen und Beschwerden nach § 24 GO NRW: Anlagen werden nicht geladen; Orte höchstens auf Straßen- oder
  Quartiersebene; keine Personennamen auf der Seite.

## Prüfung der Daten

- **Abgleich mit der Schnittstelle (24.11.2026):** 50 zufällig gezogene Vorlagen einzeln neu abgefragt; alle 50
  stimmen in Nummer, Titel, Datum, Vorlagenart, Federführung, Zahl der Beratungen und Anlagen überein. Ein erster
  Durchgang hatte einen Fehler auf unserer Seite gezeigt: Wird eine Vorlage in einer späteren Sitzung erneut beraten,
  trägt die Beratung in der Schnittstelle dieselbe Kennung; wir hatten die frühere Sitzung dadurch überschrieben. Das
  ist behoben.
- **Prüfung von Hand (19.11.2026):** 30 zufällig gezogene Verortungen: 26 richtig, 4 teilweise richtig, keine falsch.
- **Datenpaket:** Die Daten der Vorschau, die Prüfprotokolle und die Abrufstatistik stehen als Zip-Datei zum Download
  bereit (https://wuppertal.ratsatlas.de/data/export/ratsatlas-wuppertal-export.zip), ohne Dokumente oder Texte.

## Offene Fragen an die Stadt

1. **Lizenz der Ratsdaten:** Das Feld `license` der Schnittstelle ist leer. Die Nutzung ist mündlich zugesagt; wir
   bitten um eine schriftliche Bestätigung und, wenn möglich, eine offene Lizenz (z. B. CC BY 4.0 oder Datenlizenz
   Deutschland – Namensnennung 2.0), auch für abgeleitete Angaben.
2. **Abrufe aus GitHub-Netzen:** Ist der nächtliche Abruf aus GitHub Actions (wechselnde Adressen) in Ordnung?
3. **Dokumente:** Ist die Auswertung der PDF-Texte zur Ortserkennung in der beschriebenen Form in Ordnung, auch für
   künftig neue oder geänderte Anlagen?
4. **Haushaltsplan:** Unter welcher Lizenz stehen die Daten des Haushaltsplans 2026/2027?
5. **Ansprechperson** für technische Rückfragen zur Schnittstelle (z. B. bei Wartungsfenstern).
6. **Sitzungstermine:** Die Sitzungsliste der Schnittstelle ist nicht nach Datum geordnet; wir lesen nur ihre ersten
   Seiten und die von Vorlagen verwiesenen Sitzungen. Gibt es eine Möglichkeit, gezielt die kommenden Sitzungen
   abzufragen (z. B. eine Sortierung oder einen Filter nach Datum)?

Kontakt: contact@nozilla.de · Quellcode: https://github.com/daimpad/ratsatlas-wuppertal
