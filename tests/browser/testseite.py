"""Testseite für die Browser-Prüfung (tests/browser/*.test.mjs) aus erfundenen Daten.

Aufruf: python3 tests/browser/testseite.py <ziel> [<adresse>]
Schreibt zwei Fassungen der Seite:
- <ziel>/voll: site/ mit Gesamtexport (data/export) und den Seiten aus `seo.write` (Vorgänge, Begriffe, Gebiete, RSS,
  Sitemaps) für die Adresse <adresse> (Vorgabe http://127.0.0.1:8765/). Die Rohdaten kommen vom lokalen
  OParl-Testserver (tests/oparl_testserver.py) über den Kölner Adapter (sessionnet.fetch_all), danach build und export
  wie im regelmäßigen Lauf. Zwei Abrufe mit dem Änderungsprotokoll dazwischen (pipeline/aenderungen.py): Vor dem
  zweiten reicht der Testserver zu Vorlage 1 eine Anlage nach (`TestDaten.nachreichen`), damit Vorgang und
  Vorgangsseite „Unterlagen geändert am …“ zeigen; ihr Dateiname enthält einen erfundenen Personennamen, der nirgends
  auf der Seite erscheinen darf.
  Dazu drei erfundene Bebauungspläne (`TESTPLAENE`, zwei überlappend) als flaechen/bebauungsplaene.json, damit die
  Planebene (?plaene=1) geprüft wird; die Geo-Attrappe des Testservers hat keine.
- <ziel>/leer: nur site/, ohne data/ (Stand vor dem ersten Export).

Aufruf: python3 tests/browser/testseite.py --haushalt <ziel> [<adresse>]
Schreibt nur <ziel>/haushalt: wie voll, aber mit eingeschaltetem Zusatzthema `haushalt` (Plan vom 17.11.2026) und
erfundenen Haushaltsdaten (`testhaushalt`: drei Testbereiche, eine Test-Bezirksvertretung mit allen drei Fallgruppen,
zwei verortete Testmaßnahmen am selben Punkt, eine davon mit einer Einnahmezeile, und eine weitere im Testgebiet). Keine Zahlen aus dem Haushaltsplan.

Aufruf: python3 tests/browser/testseite.py --themen <ziel> [<adresse>]
Schreibt nur <ziel>/themen: wie voll, aber mit eingeschaltetem Zusatzthema `themenseiten` und der Wuppertaler
Themenzuordnung (topics.WUPPERTAL; Plan vom 30.11.2026) und erfundenen Verkehrsvorlagen (`TestDatenThemen`: Radweg,
Haltestelle, Tempo 30 in der laufenden Wahlperiode, Parkplätze aus 2021 im eingeklappten Abschnitt).

Aufruf: python3 tests/browser/testseite.py --gebietskarte <ziel> [<adresse>]
Schreibt <ziel>/gebiete: die Gebietskarte ohne Ratsdaten, gebaut mit tools/seite_bauen.py wie im Workflow pages.yml
(kein Gesamtexport, noindex), aus erfundenen Flächen (`testgebiete`: zwei Stadtbezirke, drei Quartiere, drei
Bebauungspläne, darunter ein sich selbst schneidender mit Koordinaten auf zehn Nachkommastellen, an dem sich zeigt,
dass die Geometrie unverändert bleibt). Ohne OParl-Testserver und ohne Pipeline-Lauf.

Keine Anfrage an fremde Hosts: der Endpunkt ist der Testserver auf 127.0.0.1; die modulweiten Öffner der Pipeline
(abruf, net) lassen während der Erzeugung nur Testadressen zu (wie tests/conftest.py). Alle Namen sind erfunden und
als Testnamen erkennbar (CLAUDE.md 1: keine erfundenen Wuppertaler Werte); keine Daten der Stadt, Bonns oder Kölns.
Anders als Bonn (tests.yml, Job browser: echte Rohdaten aus dem Zwischenspeicher oder Abruf) ohne Abruf von
Datenquellen."""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for pfad in (ROOT / "tests", ROOT):
    if str(pfad) not in sys.path:
        sys.path.insert(0, str(pfad))

from oparl_testserver import Daten, oparl_server_starten, pfade_umlenken  # noqa: E402

ADRESSE = "http://127.0.0.1:8765/"
GEO_NAMEN = {"quartiere": ("Testquartier A", "Testquartier B"), "bezirk": "Testbezirk 1", "strasse": "Teststraße"}
# erfundene Geltungsbereiche (Rechtecke im Testgebiet um 0°/0°, Namen als Testnamen erkennbar), Testplan 2 überlappt 1
TESTPLAENE = {"Testplan 1": (0.002, 0.002, 0.006, 0.006), "Testplan 2": (0.004, 0.004, 0.008, 0.008),
              "Testplan 3": (0.012, 0.002, 0.016, 0.006)}


# Gebietskarte (erfunden, Rechtecke um 0°/0° wie die Geo-Attrappe): Stadtbezirk → Quartiere
TESTGEBIETE = {"Testbezirk 1": {"Testquartier A": (0.0, 0.0, 0.01, 0.01), "Testquartier B": (0.01, 0.0, 0.02, 0.01)},
               "Testbezirk 2": {"Testquartier C": (0.02, 0.0, 0.03, 0.01)}}
TESTGEBIETE_ABRUF = "2026-11-14T23:30:00+00:00"
# Bebauungspläne der Gebietskarte: zwei Rechtecke und eine sich selbst schneidende „Fliege“ mit zehn Nachkommastellen
# (flaechen.write darf weder runden noch reparieren, CC BY-ND 4.0)
TESTPLAN_FLIEGE = [[[0.0221234567, 0.0021234567], [0.0261234567, 0.0061234567], [0.0261234567, 0.0021234567],
                    [0.0221234567, 0.0061234567], [0.0221234567, 0.0021234567]]]
# laufendes Verfahren der Gebietskarte mit den Feldnamen der Wuppertaler Quelle (config.GEO_FELDER["bplan"]; Werte
# erfunden): app.js liest VERFAHREN, VSTAND, Plantitel nur für die Anzeige
TESTVERFAHREN = {"VERFAHREN": "Testverfahren 9", "VSTAND": "Aufstellungsbeschluss", "STATUS": "nicht rechtskräftig",
                 "Plantitel": "Testgebiet zwischen Testweg und Probeweg", "Dat_Recht": None, "Plan1": " "}
TESTVERFAHREN_FLAECHE = (0.013, 0.003, 0.017, 0.007)


def _rechteck(w, s, o, n):
    return {"type": "Polygon", "coordinates": [[[w, s], [o, s], [o, n], [w, n], [w, s]]]}


def testgebiete(ordner):
    """Schreibt erfundene Flächen im Bonner Modell (ortsteil_bez, bezirk_bez; Pläne mit name, inkraft_seit) nach
    <ordner> und liefert die Pfade für config.ORTSTEILE, config.STADTBEZIRKE, config.BPLAN und config.BPLAN_LAUFEND
    (ein laufendes Verfahren mit den Feldnamen der Wuppertaler Quelle). Keine Daten der Stadt."""
    ordner = Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    quartiere, bezirke = [], []
    for nr, (bezirk, qs) in enumerate(TESTGEBIETE.items(), 1):
        ws = [b for q in qs.values() for b in q]
        bezirke.append({"type": "Feature", "properties": {"bezirk": str(nr), "bezirk_bez": bezirk},
                        "geometry": _rechteck(min(ws[0::4]), min(ws[1::4]), max(ws[2::4]), max(ws[3::4]))})
        for q, r in qs.items():
            quartiere.append({"type": "Feature", "properties": {"ortsteil_bez": q, "bezirk": str(nr), "bezirk_bez": bezirk},
                              "geometry": _rechteck(*r)})
    plaene = [{"type": "Feature", "properties": {"name": name, "inkraft_seit": "2020-01-01"}, "geometry": _rechteck(*r)}
              for name, r in list(TESTPLAENE.items())[:2]]
    plaene.append({"type": "Feature", "properties": {"name": "Testplan 4", "inkraft_seit": "2021-06-01"},
                   "geometry": {"type": "Polygon", "coordinates": TESTPLAN_FLIEGE}})
    verfahren = [{"type": "Feature", "properties": dict(TESTVERFAHREN), "geometry": _rechteck(*TESTVERFAHREN_FLAECHE)}]
    pfade = {"ORTSTEILE": ordner / "quartiere.geojson", "STADTBEZIRKE": ordner / "stadtbezirke.geojson",
             "BPLAN": ordner / "bebauungsplaene.geojson", "BPLAN_LAUFEND": ordner / "bebauungsplaene_laufend.geojson"}
    # erfundener Abrufzeitpunkt (23:30 UTC = 00:30 Uhr in Berlin am Folgetag) für „Geodaten abgerufen am …“
    meta = {"source": "erfundene Testflächen", "retrieved_at": TESTGEBIETE_ABRUF}
    for name, feats in (("ORTSTEILE", quartiere), ("STADTBEZIRKE", bezirke), ("BPLAN", plaene),
                        ("BPLAN_LAUFEND", verfahren)):
        pfade[name].write_text(json.dumps({"type": "FeatureCollection", "meta": meta, "features": feats},
                                          ensure_ascii=False), encoding="utf-8")
    return pfade


# erfundene Haushaltsdaten (Format von pipeline/haushalt_wuppertal.py; Beträge frei gewählt, Seiten erfunden)
TESTBEREICHE = {"01": ("Testbereich Verwaltung", 300, 900), "02": ("Testbereich Schule", 100, 600),
                "03": ("Testbereich Steuern", 2000, 200)}   # Nummer: Name, Erträge, Aufwendungen (Tausend Euro)
TESTBEZIRK_ZEILEN = [("1", "Unterhaltung des Infrastrukturvermögens", "2_Bezirksvertretung Testbezirk 1", -50000),
                     ("2", "Schulwegsicherung", "Testpauschale Schulwege", -20000),
                     ("3", "Tiefbaumaßnahmen", "Ausbau der Teststraße", -250000),
                     ("3", "Testzuweisung Land", "Ausbau der Teststraße", 100000),   # Einnahme derselben Maßnahme
                     ("3", "Grünflächen", "Testspielplatz an der Teststraße", -40000),
                     ("3", "Brücken", "Testbrücke Probeweg", -90000),
                     ("3", "Hochbau", "Testmaßnahme ohne Ort", -10000)]
TESTMASSNAHMEN_PUNKTE = {"Ausbau der Teststraße": (0.0052, 0.0049), "Testspielplatz an der Teststraße": (0.0052, 0.0049),
                         "Testbrücke Probeweg": (0.0151, 0.0052)}


def testhaushalt(ordner):
    """Schreibt erfundene Haushaltsdaten nach <ordner> (produktbereiche.tsv, bezirke.tsv, massnahmen.geojson,
    STAND.json) wie pipeline/haushalt_wuppertal.py sie schreibt; liefert den Ordner."""
    import csv
    from pipeline import haushalt_wuppertal as h
    ordner = Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    zeilen, summe = [], {10: 0, 17: 0, 18: 0}
    for pb, (name, ertrag, aufwand) in TESTBEREICHE.items():
        for z, b in ((10, ertrag * 1000), (17, -aufwand * 1000), (18, (ertrag - aufwand) * 1000)):
            summe[z] += b
            zeilen += [[pb, name, z, "Testzeile", sp, b + 1000 * i, "Testplan.pdf", 10 + int(pb)]
                       for i, sp in enumerate(h.SPALTEN)]
    zeilen += [["Gesamt", "Gesamtergebnisplan", z, "Testzeile", sp, b + 3000 * i, "Testplan.pdf", 9]
               for z, b in summe.items() for i, sp in enumerate(h.SPALTEN)]
    with open(ordner / "produktbereiche.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["produktbereich", "name", "zeile", "bezeichnung", "spalte", "betrag_eur", "datei", "seite"])
        w.writerows(zeilen)
    with open(ordner / "bezirke.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["bezirksvertretung", "fallgruppe", "art", "erlaeuterung", "spalte", "betrag_eur", "datei", "seite"])
        w.writerows([["Testbezirk 1", fg, art, erl, sp, b, "Testplan.pdf", 30]
                     for fg, art, erl, b in TESTBEZIRK_ZEILEN for sp in h.BEZIRK_SPALTEN])
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": list(TESTMASSNAHMEN_PUNKTE[erl])},
              "properties": {"bezirksvertretung": "Testbezirk 1", "art": art, "massnahme": erl,
                             "betraege": {str(j): b for j in range(2026, 2031)}, "summe_2026_2030": 5 * b,
                             "ort": "Teststraße" if "Teststraße" in erl else "Probeweg", "ebene": "strasse",
                             "quartier": "Testquartier A", "stadtbezirk": "Testbezirk 1", "methode": "strasse",
                             "konfidenz": "niedrig", "hinweis": h.HINWEIS_ORT, "fundstelle": "Testplan, S. 30"}}
             for fg, art, erl, b in TESTBEZIRK_ZEILEN if erl in TESTMASSNAHMEN_PUNKTE]
    (ordner / "massnahmen.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats, "meta": {
        "quelle": "erfundener Testplan", "verortung": h.HINWEIS_ORT, "massnahmen": 4, "verortet": 3, "zeilen": 5,
        "zeilen_verortet": len(feats),
        "geodaten": "erfundene Testflächen"}}, ensure_ascii=False), encoding="utf-8")
    (ordner / "STAND.json").write_text(json.dumps({"quelle": "Testplan.pdf", "produktbereiche": 3}), encoding="utf-8")
    return ordner


def gebietskarte(ziel, adresse=ADRESSE):
    """Baut <ziel>/gebiete mit tools/seite_bauen.py aus den erfundenen Flächen (testgebiete) ohne Ratsdaten; die
    umgelenkten Pfade der Pipeline sind danach wiederhergestellt. Liefert den Pfad."""
    import importlib.util
    from pipeline import config
    ziel = Path(ziel)
    spec = importlib.util.spec_from_file_location("seite_bauen", ROOT / "tools" / "seite_bauen.py")
    bau = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bau)
    namen = ("ORTSTEILE", "STADTBEZIRKE", "BPLAN", "BPLAN_LAUFEND", "EXPORT")
    alt = {n: getattr(config, n) for n in namen}
    try:
        with tempfile.TemporaryDirectory(prefix="ratsatlas-gebietskarte-") as tmp:
            for n, pfad in {**testgebiete(Path(tmp) / "geo"), "EXPORT": Path(tmp) / "ohne-export"}.items():
                setattr(config, n, pfad)
            bau.main(ziel / "gebiete", adresse, gebietskarte=True)
    finally:
        for n, wert in alt.items():
            setattr(config, n, wert)
    return ziel / "gebiete"


def testplaene():
    """FeatureCollection der erfundenen Pläne wie flaechen.write sie schreibt (Features unverändert, dazu „meta“)."""
    from pipeline import flaechen
    feats = [{"type": "Feature", "properties": {"name": name, "inkraft_seit": "2020-01-01"},
              "geometry": {"type": "Polygon", "coordinates": [[[w, s], [o, s], [o, n], [w, n], [w, s]]]}}
             for name, (w, s, o, n) in TESTPLAENE.items()]
    return flaechen.unveraendert({"type": "FeatureCollection", "features": feats})


class TestDaten(Daten):
    """Synthetische Vorlagen wie in den Python-Tests, mit klar erfundenen Namen. Vorlagen 4 und 5 tragen zusätzlich
    einen Punkt (`location.geojson`, Stufe A, Konfidenz „hoch“) dicht nebeneinander in Testquartier A, damit die
    Browser-Prüfung „hoch“ in der Liste und einen Sammelpunkt (HTML-Marker) auf der Karte sieht; Koordinaten frei
    gewählt wie die Flächen der Geo-Attrappe (um 0°/0°)."""
    GREMIUM_BV = "Bezirksvertretung 1 (Testbezirk 1)"
    TITEL_ORT = "Umgestaltung der Teststraße in Testquartier A"
    UNTERORT = "Testquartier B"
    PUNKTE = {4: (0.0031, 0.0042), 5: (0.0032, 0.0041)}
    # erfundener Personenname im Dateinamen der nachgereichten Anlage (Datenschutz: darf nicht auf die Seite)
    ANLAGE_NAME = "Stellungnahme Erika Mustermann"

    def __init__(self, basis):
        """Zusätzlich zwei kommende Sitzungen des Rats, 7 und 12 Tage nach dem Erzeugen (der Datenstand der Testseite
        ist der Tag des Abrufs), eine mit Tagesordnung: für „Aktuell in Wuppertal“ und naechste-sitzungen/ (05.12.2026)."""
        super().__init__(basis)
        from datetime import date, timedelta
        for n, tage, web in ((2, 7, "https://example.org/tagesordnung"), (3, 12, None)):
            tag = (date.today() + timedelta(days=tage)).isoformat()
            m = {"id": f"{basis}/meetings/{n}", "type": "https://schema.oparl.org/1.1/Meeting", "name": "Rat",
                 "start": f"{tag}T16:00:00+01:00", "organization": [f"{basis}/organizations/rat"],
                 "modified": "2026-10-02T08:00:00+02:00"}
            if web:
                m["web"] = web
            self.meetings.append(m)

    def paper(self, i, *a, **k):
        p = super().paper(i, *a, **k)
        if i in self.PUNKTE:
            lon, lat = self.PUNKTE[i]
            p["location"] = [{"id": f"{self.b}/locations/{i}", "description": f"Testplatz {i}",
                              "geojson": {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}}}]
        return p

    def nachreichen(self):
        """Vorlage 1 bekommt eine Anlage (Wuppertaler Muster: nur auxiliaryFile, CLAUDE.md 3.1) und ein neues modified,
        das der inkrementelle Abruf über modified_since holt."""
        from datetime import datetime, timezone
        p = self.papers[0]
        p["auxiliaryFile"] = [{"id": f"{self.b}/files/1", "type": "https://schema.oparl.org/1.1/File",
                               "name": self.ANLAGE_NAME, "fileName": "Mustermann_Erika.pdf", "mimeType": "application/pdf",
                               "accessUrl": f"{self.b}/downloadfiles/a/1.pdf", "size": 1234}]
        p["modified"] = datetime.now(timezone.utc).isoformat(timespec="seconds")


class TestDatenThemen(TestDaten):
    """Erfundene Verkehrsvorlagen für die Themenseite (Titel als Testtitel erkennbar); Vorlage 5 aus der Wahlperiode
    2020–2025 (eingeklappter Abschnitt)."""
    TITEL = {2: "Neuer Radweg an der Teststraße (Testvorlage)", 3: "Haltestelle Testplatz barrierefrei (Testvorlage)",
             4: "Tempo 30 vor der Testschule (Testvorlage)", 5: "Parkplätze im Testquartier (Testvorlage)"}

    def paper(self, i, *a, **k):
        p = super().paper(i, *a, **k)
        if i in self.TITEL:
            p["name"] = self.TITEL[i]
        if i == 5:
            p["date"] = "2021-05-10"
        return p


class _NurTestadressen:
    """Hülle um einen modulweiten Öffner: Anfragen an andere Hosts als Testadressen brechen die Erzeugung ab."""

    def __init__(self, oeffner):
        self._oeffner = oeffner

    def open(self, req, *a, **k):
        from pipeline import abruf
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if not abruf.testadresse(url):
            raise RuntimeError(f"Anfrage an einen fremden Host beim Erzeugen der Testseite: {url}")
        return self._oeffner.open(req, *a, **k)

    def __getattr__(self, name):
        return getattr(self._oeffner, name)


def erzeugen(ziel, adresse=ADRESSE, haushalt=False, themen=False):
    """Erzeugt <ziel>/voll und <ziel>/leer (siehe oben); vorhandene Fassungen werden ersetzt. Liefert beide Pfade.
    Mit haushalt=True nur <ziel>/haushalt (Zusatzthema `haushalt` an, erfundene Haushaltsdaten)."""
    from pipeline import abruf, aenderungen, build, config, export, flaechen, haushaltsseite_wuppertal, net, seo, sessionnet
    from pipeline import topics
    ziel = Path(ziel)
    voll, leer = ((ziel / "haushalt", None) if haushalt else (ziel / "themen", None) if themen
                  else (ziel / "voll", ziel / "leer"))
    alt = []

    def setze(obj, name, wert):
        alt.append((obj, name, getattr(obj, name)))
        setattr(obj, name, wert)

    umgebung = {k: os.environ.pop(k) for k in ("RATSATLAS_STADT_INFORMIERT", "RATSATLAS_VOLLABRUF") if k in os.environ}
    server, daten = oparl_server_starten(TestDatenThemen if themen else TestDaten)
    try:
        with tempfile.TemporaryDirectory(prefix="ratsatlas-testseite-") as tmp:
            pfade_umlenken(Path(tmp), daten.b, setze, GEO_NAMEN)
            setze(abruf, "_OEFFNER", _NurTestadressen(abruf._OEFFNER))
            setze(net, "_OEFFNER", _NurTestadressen(net._OEFFNER))
            if haushalt:
                setze(config, "ZUSATZTHEMEN", {**config.ZUSATZTHEMEN, "haushalt": True})
                setze(haushaltsseite_wuppertal, "DATEN", testhaushalt(Path(tmp) / "haushalt"))
            if themen:
                setze(config, "ZUSATZTHEMEN", {**config.ZUSATZTHEMEN, "themenseiten": True})
                setze(topics, "WUPPERTAL", True)
            # Kennungen des Testservers („…/papers/1“) statt der Wuppertaler; die Links werden nie geöffnet (pipeline/ris.py)
            setze(config, "RIS_KENNUNG", r".*/papers/(\d+)")
            setze(config, "RIS_VORLAGE", "https://example.org/original?nr={}")
            sessionnet.fetch_all()
            aenderungen.protokollieren()
            daten.nachreichen()
            sessionnet.fetch_all()
            if aenderungen.protokollieren() != 2:   # modified und auxiliaryFile
                raise RuntimeError("Änderungsprotokoll: nachgereichte Anlage nicht erkannt")
            build.build()
            export.export()
            if not (config.EXPORT / config.STADT / "index.json").exists():
                raise RuntimeError("Gesamtexport fehlt (index.json); Abruf vom Testserver gescheitert?")
            for fassung in (voll, leer):
                if fassung and fassung.exists():
                    shutil.rmtree(fassung)
            shutil.copytree(ROOT / "site", voll)
            shutil.copytree(config.EXPORT, voll / "data" / "export")
            (voll / "data" / "export" / config.STADT / "flaechen" / "bebauungsplaene.json").write_text(
                json.dumps(testplaene(), ensure_ascii=False), encoding="utf-8")
            # laufende Verfahren (Wuppertal): leere Sammlung, damit die Seite keine fehlende Datei anfragt
            (voll / "data" / "export" / config.STADT / "flaechen" / "bebauungsplaene_laufend.json").write_text(
                json.dumps(flaechen.unveraendert({"type": "FeatureCollection", "features": []}, "bebauungsplaene_laufend"),
                           ensure_ascii=False), encoding="utf-8")
            seo.write(voll, adresse)
    finally:
        server.shutdown()
        server.server_close()
        for obj, name, wert in reversed(alt):
            setattr(obj, name, wert)
        abruf.sperre_freigeben()
        os.environ.update(umgebung)
    if haushalt or themen:
        return (voll,)
    shutil.copytree(ROOT / "site", leer)
    return voll, leer


if __name__ == "__main__":
    if len(sys.argv) in (3, 4) and sys.argv[1] == "--gebietskarte":
        print(gebietskarte(*sys.argv[2:]))
        sys.exit(0)
    mit_haushalt = len(sys.argv) in (3, 4) and sys.argv[1] == "--haushalt"
    mit_themen = len(sys.argv) in (3, 4) and sys.argv[1] == "--themen"
    if mit_haushalt or mit_themen:
        sys.argv.pop(1)
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__.split("\n\n")[1].splitlines()[0])
    # Sperrdatei nie in ~/.cache (wie tests/conftest.py); der Abruf vom Testserver nimmt sie nicht, sicher ist sicher
    sperre = None if os.environ.get("RATSATLAS_SPERRE") else tempfile.mkdtemp(prefix="ratsatlas-sperre-")
    if sperre:
        os.environ["RATSATLAS_SPERRE"] = sperre
    try:
        for pfad in erzeugen(sys.argv[1], *sys.argv[2:], haushalt=mit_haushalt, themen=mit_themen):
            print(pfad)
    finally:
        if sperre:
            shutil.rmtree(sperre, ignore_errors=True)
