"""Aufruf: python -m pipeline {fetch|schaetzung|aenderungen|dokumente|amtskopf|fetch-papers|fetch-organizations|fetch-besetzung|fetch-lite|fetch-meetings|fetch-plans|fetch-housenumbers|fetch-objects|fetch-texts|fetch-streets|gazetteer|build|export|check|verify|package|seo|baustellen|anliegen|anliegen-seite|kandidaten|baustellen-seite|kurzfassungen|stufe-c|soll|kontext-ausschnitte|wahlen-rohdaten|wahlen-ausschnitt|haushalt-wuppertal|haushalt-ausschnitt|haushalt-pruefbogen|haushalt-ebenen|haushalt-pruefbogen-ebenen|haushalt-ist2024|haushalt-investitionen|haushalt-pruefbogen-erweiterung|haushalt-ist2024-investitionen|haushalt-pruefbogen-erweiterung-finanz|haushalt-ertragsarten|haushalt-pruefbogen-ertragsarten|fetch-haltestellen|kontext|kultur-stichprobe|verkehr-stichprobe|themen-stichprobe|schule-stichprobe|wohnen-stichprobe|klima-stichprobe|kinder-stichprobe|soziales-stichprobe|sicherheit-stichprobe|wirtschaft-stichprobe|digital-stichprobe|all}"""
import sys

# Schalter und ersetzte Bonner Schritte aus ratsatlas-koeln @d609111 (pipeline/__main__.py), auf Wuppertal umgestellt.
# Jeder Schritt, der externe Server abfragt, läuft über pipeline/abruf.py (fetch) oder ist abgeschaltet: ersetzt
# (Bonner Quelle bzw. später Phase) oder Zusatzthema in config.ZUSATZTHEMEN aus. Nicht übernommen: geo-koeln,
# bplan-koeln, ebenen, ebenen-laden, verify-bonn (Kölner Module bzw. Bonner Verifikation; Inventur Phase 0, Abschnitt 4).
from . import aenderungen, amtskopf, anliegen, dokumente, nachtrag, paket, verifikation, baustellen, besetzung, build, check, config, dossier, export, kandidaten, kontext, haushaltsplan, haushalt_wuppertal, kurzfassung, seo, sessionnet, soll, wahlen
from . import themenseiten
from .themenseiten import digital, kinder, klima, kultur, schule, sicherheit, soziales, verkehr_wuppertal, wirtschaft, wohnen


def _ersetzt(durch):
    def schritt():
        raise SystemExit(f"In Wuppertal abgeschaltet, ersetzt durch {durch} (Bonner Quelle oder spätere Phase, "
                         "Inventur Phase 0). Keine Anfrage gesendet.")
    return schritt


STEPS = {
    "fetch": sessionnet.fetch_all,  # SessionNet-Adapter (Abrufpolitik über pipeline/abruf.py, inkrementell, Abrufstatistik)
    # Schätzung der Anfragen und der Dauer des ersten Vollabrufs aus den Messwerten, ohne Netz (RATSATLAS_SITZUNGEN=<Zahl>)
    "schaetzung": sessionnet.schaetzung_ausgeben,
    # Änderungsprotokoll (CLAUDE.md 5.1): papers.jsonl gegen den Stand des vorigen Laufs, keine Anfrage
    "aenderungen": aenderungen.protokollieren,
    # im Browser geöffnete Antworten kürzen und einspielen (25.12.2026, Übergang bei HTTP 403), ohne Netz
    "nachtrag-kuerzen": nachtrag.kuerzen,
    "nachtrag": nachtrag.einspielen,
    "nachtrag-adressen": nachtrag.adressen,
    # Anlagen der Vorlagen (auxiliaryFile): laden, Text nur lokal, PDF löschen; eigener Lauf nach `fetch`, gesperrt ohne
    # RATSATLAS_STADT_INFORMIERT=ja und RATSATLAS_PDF_FREIGEGEBEN=ja (pipeline/dokumente.py)
    "dokumente": dokumente.holen,
    # Federführendes Amt aus dem Kopf der Vorlagendokumente (Regeln der Stufe 6), ohne Netz aus den Texten von `dokumente`;
    # Audit data/export/audit_amtskopf.tsv, Ergebnis data/raw/amtskopf.json für build (pipeline/amtskopf.py)
    "amtskopf": amtskopf.auswerten,
    "fetch-papers": _ersetzt("`fetch`"),
    "fetch-organizations": _ersetzt("`fetch`"),
    "fetch-besetzung": besetzung.fetch,  # Zusatzthema „besetzung“ (aus); net.py verweigert Anfragen an die Stadt
    "fetch-lite": _ersetzt("`fetch`"),
    "fetch-meetings": _ersetzt("`fetch`"),
    "fetch-plans": _ersetzt("Geodaten Wuppertal (B-Pläne, nach Messstufe G; Phase 2/3)"),
    "fetch-housenumbers": _ersetzt("Geodaten Wuppertal (Bestandsadressen, nach Messstufe G; Phase 2/3)"),
    "fetch-objects": _ersetzt("kuratierte Ortsliste bzw. OSM, sobald config.STADT_BBOX aus Messstufe G vorliegt"),
    "fetch-texts": _ersetzt("Volltexte aus auxiliaryFile (Phase 3)"),
    "fetch-streets": _ersetzt("Geodaten Wuppertal (Straßenverzeichnis, nach Messstufe G)"),
    "gazetteer": _ersetzt("Geodaten Wuppertal (Straßenverzeichnis und Adressen, nach Messstufe G)"),
    "build": build.build,
    "export": export.export,
    "check": check.check,
    "verify": verifikation.verifizieren,  # Stichprobe gegen die OParl-API (Phase 6, 23.11.2026), nach export
    "package": paket.write,  # Datenpaket (Phase 5, 23.11.2026), nach export
    "seo": seo.write,  # nach dem Zusammenstellen der Seite in _site
    "baustellen": baustellen.archive,  # Archiv der Baustellen (eigener Workflow, Branch archiv)
    "anliegen": anliegen.archive,  # Archiv des Mängelmelders (Workflow baustellen.yml, Branch archiv, Ordner anliegen)
    "anliegen-seite": anliegen.seite,  # Zahlen je Ortsteil für den Steckbrief (nach dem Auschecken des Archivs)
    "kandidaten": kandidaten.write,  # Kandidaten Beschluss ↔ Baustelle (Audit, Stichprobe)
    "baustellen-seite": kandidaten.write_site,
    "kurzfassungen": kurzfassung.erzeugen,  # Kurzfassungen mit Mistral (Secret MISTRAL_API_KEY), Branch kurzfassungen
    "stufe-c": _ersetzt("Stufe C mit Volltexten aus auxiliaryFile (Phase 3; Sprachmodell-API)"),
    # Wuppertal (17.11.2026): Produktbereiche und bezirksbezogene Ansätze aus Band 1 in content/, lokal, ohne Netz
    "haushalt-wuppertal": haushalt_wuppertal.auslesen,
    "haushalt-ausschnitt": haushaltsplan.ausschnitt,  # einmalig, lokal (pdftotext): Beträge je Produktbereich aus den PDFs
    "haushalt-pruefbogen": haushaltsplan.pruefbogen,  # einmalig: Prüfbogen der Werte der Themenseiten
    "haushalt-ebenen": haushaltsplan.ebenen,  # einmalig, lokal (pdftotext -bbox): Aufwandsarten und Produktgruppen
    "haushalt-pruefbogen-ebenen": haushaltsplan.pruefbogen_ebenen,  # einmalig: Prüfbogen der Ebenen 2 und 3
    "haushalt-ist2024": haushaltsplan.ist2024,  # einmalig, lokal (pdftotext -bbox): Ist 2024 aus dem Jahresabschluss 2024
    "haushalt-investitionen": haushaltsplan.investitionen,  # einmalig, lokal (pdftotext -bbox): Teilfinanzplan A
    "haushalt-pruefbogen-erweiterung": haushaltsplan.pruefbogen_erweiterung,  # einmalig: Prüfbogen Ist 2024 und Investitionen
    "haushalt-ist2024-investitionen": haushaltsplan.ist2024_investitionen,  # einmalig, lokal: Ist 2024 der Investitionen
    "haushalt-pruefbogen-erweiterung-finanz": haushaltsplan.pruefbogen_erweiterung_finanz,  # einmalig: Ergänzung des Prüfbogens
    "haushalt-ertragsarten": haushaltsplan.ertragsarten,  # einmalig, lokal (pdftotext -bbox): Ertragsarten (Zeilen 1–10)
    "haushalt-pruefbogen-ertragsarten": haushaltsplan.pruefbogen_ertragsarten,  # einmalig: Prüfbogen der Ertragsarten
    "wahlen-rohdaten": wahlen.rohdaten,  # auf Knopfdruck (quellen.yml): Quelldateien der Wahl 2025 in den Branch quellen
    "wahlen-ausschnitt": wahlen.ausschnitt,  # einmalig: Wahl 2025 je Stimmbezirk und Zuordnung zum Ortsteil (Übergang)
    "kontext-ausschnitte": kontext.ausschnitte,  # einmalig: Ausschnitte für Bonn (Zensus, Bodenrichtwerte, Klima, ...)
    "fetch-haltestellen": kontext.fetch_haltestellen,  # monatlich: Haltestellen (VRS-GTFS)
    "kontext": kontext.write,  # Kontextdaten je Ortsteil (nach export)
    "kultur-stichprobe": lambda: dossier.stichprobe(kultur.THEMA),  # einmalig: Prüfbogen zur Themenseite (nach export)
    "verkehr-stichprobe": lambda: dossier.stichprobe(verkehr_wuppertal.THEMA),  # einmalig: Prüfbogen (Wuppertal, 30.11.2026)
    # Wuppertal (01.12.2026): Prüfbögen aller noch nicht freigegebenen Themenseiten (aus der Datenbank, einmalig je Seite)
    "themen-stichprobe": lambda: [dossier.stichprobe(t) for t in themenseiten.ENTWUERFE],
    "schule-stichprobe": lambda: dossier.stichprobe(schule.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "wohnen-stichprobe": lambda: dossier.stichprobe(wohnen.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "klima-stichprobe": lambda: dossier.stichprobe(klima.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "kinder-stichprobe": lambda: dossier.stichprobe(kinder.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "soziales-stichprobe": lambda: dossier.stichprobe(soziales.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "sicherheit-stichprobe": lambda: dossier.stichprobe(sicherheit.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "wirtschaft-stichprobe": lambda: dossier.stichprobe(wirtschaft.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "digital-stichprobe": lambda: dossier.stichprobe(digital.THEMA),  # einmalig: Prüfbogen (Entwurf, aus der Datenbank)
    "soll": soll.write,  # Soll-Modell der Prozessebene: Verfahren je Vorgang, Abgleich mit den Beratungen (Audit)  # Baustellen und mögliche Umsetzungen (hoch) für die Seite
}


# Schritte der Bonner Zusatzthemen: nur, wenn das Thema in config.ZUSATZTHEMEN freigegeben ist (CLAUDE.md 5.4)
THEMA_JE_SCHRITT = {
    "baustellen": "baustellen", "kandidaten": "baustellen", "baustellen-seite": "baustellen",
    "anliegen": "anliegen", "anliegen-seite": "anliegen", "kurzfassungen": "kurzfassungen",
    "fetch-besetzung": "besetzung", "soll": "soll", "kontext": "kontext", "kontext-ausschnitte": "kontext",
    "fetch-haltestellen": "kontext", "wahlen-rohdaten": "wahlen", "wahlen-ausschnitt": "wahlen",
}
THEMA_JE_SCHRITT.update({k: "haushalt" for k in STEPS if k.startswith("haushalt-")})
# Auslesen des Wuppertaler Haushalts (lokal, ohne Netz, schreibt nur data/haushalt) ist schon vor der Freischaltung
# erlaubt (Entscheidung 17.11.2026: erst Bericht, dann Seite); veröffentlicht wird erst mit config.ZUSATZTHEMEN["haushalt"]
THEMA_JE_SCHRITT.pop("haushalt-wuppertal")
THEMA_JE_SCHRITT.update({k: "themenseiten" for k in STEPS if k.endswith("-stichprobe")})


ALLE = ["fetch", "aenderungen", "amtskopf", "build"]


def main(argv):
    if len(argv) != 1 or argv[0] not in (*STEPS, "all"):
        raise SystemExit(__doc__)
    # Reihenfolge (16.11.2026, CLAUDE.md 9): Abruf → Änderungsprotokoll → Amt im PDF-Kopf (ohne Netz, aus den Texten
    # des zuletzt gelaufenen Dokumentabrufs) → Aufbau. Der Dokumentabruf (`dokumente`) läuft wegen eigener Rate und
    # Tagesgrenze getrennt; nach jedem Lauf von `dokumente` erneut `amtskopf` und `build`. export, check folgen mit
    # Phase 3–6.
    for step in (ALLE if argv[0] == "all" else argv):
        thema = THEMA_JE_SCHRITT.get(step)
        if thema and not config.ZUSATZTHEMEN.get(thema):
            raise SystemExit(f"Schritt „{step}“ gehört zum Zusatzthema „{thema}“ und ist deaktiviert (config.ZUSATZTHEMEN).")
        print(f"== {step}", flush=True)
        STEPS[step]()


main(sys.argv[1:])
