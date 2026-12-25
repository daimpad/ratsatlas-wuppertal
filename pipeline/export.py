"""Exporte für ganz Wuppertal je Quartier, Stadtbezirk und Jahr (data/export/wuppertal, für die Webseite; wird bei der
Veröffentlichung erzeugt) und stadtweite Audits (data/export/audit_*.tsv). Jede Vorlage mit Prozesslinie, Akteuren und
Ortsbezügen samt Quelle. Bonner Zusatzthemen nur, wenn in config.ZUSATZTHEMEN freigegeben.

Schalter, Audits, _stand/_abruf_fehler und die Angaben in index.json (meta) aus ratsatlas-koeln @d609111. Wuppertaler
Abweichung für den gemeinsamen Kern: Die Vorgangsseiten gehören zum Kern (CLAUDE.md 9), daher bleiben `d["seite"]`
(publish.has_page) und die Datenschutzregel für Vorlagen aus der Einwohnerschaft erhalten (maske.einwohner, in Köln
chat.einwohner); Köln hat Vorgangsseiten entfernt. Interne Namen aus Bonn
(`ortsteile`, `ortsteil_bez`) bleiben bis zum gemeinsamen Kern; gemeint sind die Quartiere."""
import csv
import json
import random
import re
import shutil
import sqlite3
from datetime import date, datetime, timezone

from . import aenderungen, chat, config, dossier, flaechen, geo, prozessbild, gebietszahlen, glossar, maske, plans, process as proc, prozessarten, publish, referenz, ris, soll, topics
from .themenseiten import ALLE as THEMENSEITEN

DERIVED_NOTE = (
    "Einreichende (originators), fachliche Zuständigkeit (responsibility.kind = 'fachlich') und "
    "Ortsbezüge der Stufe B bzw. 'vererbt' (locations.stage, method, confidence, evidence) sind "
    "abgeleitet; alle übrigen Felder stammen unverändert aus den Quellen. VORLÄUFIGE FASSUNG: "
    "Stichprobenprüfung von Hand ausstehend."
)
AUDIT_COLUMNS = ["drucksache", "datum", "vorlagenart", "titel", "stufe", "methode", "ebene", "treffer",
                 "ortsteil", "stadtbezirk", "konfidenz", "fundstelle", "quellobjekt", "pruefstatus"]


def _status(row):
    if row["cancelled"]:
        return "abgesagt"
    if row["result"]:
        return "beraten"
    return "terminiert" if row["meeting_id"] else "offen"


_KURZ = None
KURZ_COLUMNS = ["drucksache", "kurzfassung", "modell", "erzeugt", "kennzeichnung"]
KURZ_HINWEIS = ("KI-Kurzfassung (abgeleitet): mit einem Sprachmodell aus dem Text des Dokuments formuliert, kein Zitat; "
                "Einzelheiten können ungenau sein, maßgeblich ist das Original")


def _kurzfassungen():
    """Freigegebene Kurzfassungen (kurzfassung.py); leer, solange die Stichprobe nicht geprüft ist."""
    global _KURZ
    if _KURZ is None:
        from . import kurzfassung
        _KURZ = kurzfassung.fuer_seite()
    return _KURZ


_MASKE = [None, None]


def _maske(db):
    """Hausnummern in Titeln aus der Einwohnerschaft (maske.py), je Datenbankverbindung einmal aufgebaut."""
    if _MASKE[0] is not db:
        _MASKE[:] = [db, maske.aus_db(db)]
    return _MASKE[1]


def _paper_detail(db, pid):
    p = db.execute(
        "SELECT p.*, o.label AS amt, o.name AS vb_name FROM paper p "
        "LEFT JOIN organization o ON o.id = p.under_direction_of WHERE p.id = ?", (pid,)).fetchone()
    process = db.execute(
        "SELECT c.position, c.role, c.authoritative, c.meeting_id, g.name AS gremium, "
        "m.name AS meeting, m.start_date, m.cancelled, a.number, a.result, a.public "
        "FROM consultation c LEFT JOIN organization g ON g.id = c.organization_id "
        "LEFT JOIN meeting m ON m.id = c.meeting_id LEFT JOIN agenda_item a ON a.id = c.agenda_item_id "
        "WHERE c.paper_id = ? ORDER BY c.position", (pid,)).fetchall()
    resp = db.execute(
        "SELECT r.kind, r.method, r.evidence, r.derived, o.label, o.name FROM paper_responsibility r "
        "LEFT JOIN organization o ON o.id = r.organization_id WHERE r.paper_id = ?", (pid,)).fetchall()
    orig = db.execute(
        "SELECT actor, actor_type, organization_id, method, evidence, derived "
        "FROM paper_originator WHERE paper_id = ?", (pid,)).fetchall()
    locs = _locations(db, pid)
    m = _maske(db)

    def rel(sql, unten):
        """Bezüge einer Vorlage; aus der Referenz abgeleitete (pipeline/referenz.py) mit `derived`, `method` und
        `hinweis` (Zusatz der Folgevorlage, Bedeutung des Kürzels nur als Annahme); OParl-Bezüge ohne diese Felder."""
        out = []
        for r in db.execute(sql, (pid,)):
            d = {k: r[k] for k in ("reference", "paper_type", "date")}
            d["name"] = m(r["name"], r["reference"])
            if r["derived"]:
                d.update(derived=True, method=r["method"],
                         hinweis=referenz.hinweis(r["reference"] if unten else p["reference"]))
            out.append(d)
        return out
    d = {
        "reference": p["reference"],
        "name": m(p["name"], p["reference"]),
        "paper_type": p["paper_type"],
        "date": p["date"],
        "amt": p["amt"],
        "web": p["web"],
        "web_abgeleitet": ris.abgeleitet(p["id"], p["web"]),   # Adresse aus der Kennung (pipeline/ris.py)
        "main_file": p["main_file_url"],
        "responsibility": [dict(r) for r in resp],
        "originators": [dict(r) for r in orig],
        # Rolle ohne Platzhalter (Strichreihe → None, proc.rolle); Prozesslinie, Vorgangsseite, Feeds und Audits lesen
        # die Rolle von hier
        # `authoritative` nach der Rolle, nicht nach dem Feld der Quelle (proc.entscheidend); die Datenbank behält dieses
        "process": [{**dict(r), "role": proc.rolle(r["role"]), "authoritative": int(proc.entscheidend(r["role"])),
                     "status": _status(r)} for r in process],
        "superordinated": rel("SELECT p.reference, p.paper_type, p.name, p.date, r.method, r.derived "
                              "FROM paper_relation r JOIN paper p ON p.id = r.parent_id WHERE r.child_id = ?", False),
        "subordinated": rel("SELECT p.reference, p.paper_type, p.name, p.date, r.method, r.derived "
                            "FROM paper_relation r JOIN paper p ON p.id = r.child_id WHERE r.parent_id = ? "
                            "ORDER BY p.date", True),
        "locations": locs,
        # Plannummern im Titel (Methode B3); match = Treffer im Datensatz der rechtskräftigen Pläne,
        # names = zugeordnete Pläne (Teilpläne, Grundnummer), area = Geltungsbereich vorhanden
        "plans": [_plan_entry(nr, ev, match) for nr, ev, match in
                  db.execute("SELECT plan_nr, evidence, match FROM paper_plan WHERE paper_id = ?", (pid,))],
        "source_object": pid,
    }
    # Hinweis „Neufassung vorhanden“ (Entscheidung 16.11.2026; Kürzel „Neuf.“ nur als Annahme, referenz.neufassungen)
    neu = referenz.neufassungen(p["reference"], d["superordinated"] + d["subordinated"])
    if neu:
        d["neufassungen"] = [{k: n.get(k) for k in ("reference", "date")} for n in neu]
    d["stand"] = proc.stand(d)
    d["themes"] = topics.themes(d)
    d["parties"] = topics.parties(d)
    d["steps"] = [{k: v for k, v in s.items() if v not in (None, [], False)} for s in proc.steps(d)]
    d["soll"] = soll.lookup(db, p["reference"]) if _an("soll") else None  # Zusatzthema (Bonner Regelwerk)
    # Zusatzthema „kurzfassungen“: nur mit Freigabe, damit eine liegengebliebene Datei nicht auf Seite, Feeds und DCAT
    # gelangt (Abweichung von ratsatlas-koeln @d609111, dort ohne Schalter an dieser Stelle)
    if _an("kurzfassungen") and p["reference"] in _kurzfassungen():
        d["kurzfassung"] = _kurzfassungen()[p["reference"]]
    # Änderungsprotokoll (CLAUDE.md 5.1, aenderungen.py): Tag der jüngsten Änderung der Dateiliste, nur wenn vorhanden
    if pid in aenderungen.unterlagen_geaendert():
        d["unterlagen_geaendert"] = aenderungen.unterlagen_geaendert()[pid]
    return d


def _locations(db, pid):
    """Ortsbezüge einer Vorlage; Stufe-B-Bezüge entfallen, wo Stufe A denselben Ortsteil belegt."""
    rows = [dict(r) for r in db.execute(
        "SELECT l.level, COALESCE(l.street, l.description) AS name, l.ortsteil, l.stadtbezirk, "
        "l.lon, l.lat, pl.stage, pl.method, pl.confidence, pl.evidence, pl.source_object, "
        "l.source FROM paper_location pl JOIN location l ON l.id = pl.location_id "
        "WHERE pl.paper_id = ? ORDER BY pl.stage, l.level", (pid,))]
    a_ortsteile = {r["ortsteil"] for r in rows if r["stage"] == "A"}
    return [r for r in rows if r["stage"] == "A" or r["ortsteil"] not in a_ortsteile
            or r["ortsteil"] is None or r["level"] == "bebauungsplan"]


def _audit_rows(db, where="", params=()):
    """Audit-Zeilen je Ortsbezug; Stufe-B-Treffer bei Vorlagen mit Stufe A gelten als geprüft."""
    a = {}
    for pid, ot in db.execute("SELECT pl.paper_id, l.ortsteil FROM paper_location pl JOIN location l "
                              "ON l.id = pl.location_id WHERE pl.stage = 'A'"):
        a.setdefault(pid, set()).add(ot)
    out = []
    for r in db.execute(
            "SELECT p.id, p.reference, p.date, p.paper_type, p.name, pl.stage, pl.method, l.level, "
            "COALESCE(l.street, l.description), l.ortsteil, l.stadtbezirk, pl.confidence, pl.evidence, "
            "pl.source_object FROM paper_location pl JOIN paper p ON p.id = pl.paper_id "
            f"JOIN location l ON l.id = pl.location_id {where} ORDER BY p.date DESC, p.reference", params):
        pid, *vals = r
        vals[3] = _maske(db)(vals[3], vals[0])
        status = "Quelle (Stufe A)" if vals[4] == "A" else "ungeprüft"
        if vals[4] != "A" and pid in a and vals[6] != "stadtbezirk":
            status = "bestätigt durch Stufe A" if vals[8] in a[pid] else "abweichend von Stufe A"
        out.append(vals + [status])
    return out


def _write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def _vorlagenarten():
    """Vorlagenarten der Datenbank für glossar.json (`arten`: „Antrag CDU“ → Begriff „Antrag“); leer ohne Datenbank."""
    if not config.DB.exists():
        return []
    db = sqlite3.connect(config.DB)
    try:
        return sorted(r[0] for r in db.execute("SELECT DISTINCT paper_type FROM paper WHERE paper_type IS NOT NULL"))
    except sqlite3.OperationalError:
        return []
    finally:
        db.close()


def export():
    config.EXPORT.mkdir(parents=True, exist_ok=True)
    (config.EXPORT / "glossar.json").write_text(json.dumps(glossar.glossar(_vorlagenarten()), ensure_ascii=False,
                                                           indent=1) + "\n")
    export_all()
    export_audits()


def _an(thema):
    return bool(config.ZUSATZTHEMEN.get(thema))


def export_audits():
    """Stadtweite Audits (CLAUDE.md 2: Audit-Protokolle als TSV) und die Stichprobe je Methode (7.3)."""
    db = sqlite3.connect(config.DB)
    db.row_factory = sqlite3.Row
    papers = [_paper_detail(db, r[0]) for r in db.execute("SELECT id FROM paper ORDER BY date DESC, reference")]
    _write_tsv(config.EXPORT / "audit_geokodierung.tsv", AUDIT_COLUMNS, _audit_rows(db))
    _write_tsv(config.EXPORT / "audit_bebauungsplaene.tsv", PLAN_AUDIT, plan_audit_rows(db))
    _write_tsv(config.EXPORT / "audit_prozess.tsv", PROCESS_AUDIT, process_audit_rows(papers))
    _write_tsv(config.EXPORT / "audit_zeit.tsv", TIME_AUDIT, time_audit_rows(papers, _meetings(db)))
    _write_tsv(config.EXPORT / "audit_themen.tsv", THEME_AUDIT, theme_audit_rows(papers))
    n = _sample_methods(db, config.EXPORT / "stichprobe_geokodierung.tsv")
    db.close()
    # Die TSV-Dateien haben keinen Platz für Quellen und Lizenzen (Kommentarzeilen stören Parser): Lizenzdatei daneben,
    # auch für abrufstatistik.tsv (CLAUDE.md 3.2: Namensnennung in jedem Export)
    shutil.copy(config.ROOT / "data" / "LICENSE-DATA.md", config.EXPORT / "LICENSE-DATA.md")
    print(f"Audits: {len(papers)} Vorlagen; Stichprobe je Methode: {n} Zeilen → {config.EXPORT}")


def _sample_methods(db, path, n=50, seed=2026):
    """Stichprobe zur Prüfung von Hand: je Methode bis zu n Vorlagen (CLAUDE.md 7.3). Wird nur einmal gezogen; eine
    vorhandene Datei ist Prüfgrundlage und bleibt unverändert."""
    if path.exists():
        return 0
    rows, maske_ = [], _maske(db)
    methods = [r[0] for r in db.execute("SELECT DISTINCT method FROM paper_location ORDER BY method")]
    for m in methods:
        ids = [r[0] for r in db.execute("SELECT DISTINCT paper_id FROM paper_location WHERE method = ? ORDER BY paper_id",
                                        (m,))]
        for pid in sorted(random.Random(f"{seed}{m}").sample(ids, min(n, len(ids)))):
            p = list(db.execute("SELECT reference, date, paper_type, name, web FROM paper WHERE id = ?", (pid,)).fetchone())
            p[3] = maske_(p[3], p[0])
            locs = db.execute(
                "SELECT COALESCE(l.street, l.description, l.ortsteil, l.stadtbezirk), l.level, l.ortsteil, l.stadtbezirk, "
                "pl.confidence, pl.evidence FROM paper_location pl JOIN location l ON l.id = pl.location_id "
                "WHERE pl.paper_id = ? AND pl.method = ?", (pid, m)).fetchall()
            rows.append([m, *p, "; ".join(str(l[0]) for l in locs), "; ".join(sorted({l[1] for l in locs})),
                         "; ".join(sorted({str(l[2] or l[3]) for l in locs})), "; ".join(sorted({l[4] for l in locs})),
                         "; ".join(sorted({str(l[5]) for l in locs})), "", ""])
    _write_tsv(path, ["methode", "drucksache", "datum", "vorlagenart", "titel", "link", "ort", "ebene",
                      "quartier_oder_stadtbezirk", "konfidenz", "fundstelle", "urteil (richtig/teilweise/falsch)",
                      "anmerkung"], rows)
    return len(rows)


def _meta(db, stable=False, **extra):
    """Metadaten je Datei. stable=True (Gebietsdateien für die ganze Stadt): ohne Erzeugungs- und
    Abrufzeitpunkte, damit sich eine Datei nur ändert, wenn sich ihr Inhalt ändert; die Zeitpunkte
    stehen in index.json."""
    sources = [dict(r) for r in db.execute("SELECT * FROM source")]
    if stable:
        return {**extra, "sources": [{k: v for k, v in s.items() if k != "retrieved_at"} for s in sources],
                "note": DERIVED_NOTE}
    return {**extra, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sources": sources, "note": DERIVED_NOTE}


def slug(name):
    name = name.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def _dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def export_all():
    """Ganze Stadt: je Quartier (intern „ortsteile“), je Stadtbezirk (nur Bezüge auf Bezirksebene) und Vorlagen ohne
    Ortsbezug je Jahr; dazu index.json mit Zählungen für die Auswahl auf der Webseite."""
    db = sqlite3.connect(config.DB)
    db.row_factory = sqlite3.Row
    out = config.EXPORT / config.STADT
    shutil.rmtree(out, ignore_errors=True)
    cache = {}
    sources = [dict(r) for r in db.execute("SELECT * FROM source")]
    stand = next((s["retrieved_at"] for s in sources if s["name"] == config.QUELLE_OPARL), None) or ""
    since = f"{int((stand or datetime.now(timezone.utc).isoformat())[:4]) - 1}-01-01"   # Vorjahr des Datenstands
    # Seiten je Vorgang (vorgangsseiten.py, publish.has_page): Feld „seite“ in den Gebietsdateien
    # Datenschutz (CLAUDE.md 2, § 24 GO NRW): keine Vorgangsseite für Vorlagen aus der Einwohnerschaft und verbundene
    # Vorlagen; Kernregel in maske.py, gilt auch bei abgeschaltetem Ratsassistenten (config.ZUSATZTHEMEN["chat"])
    einwohner = set(maske.einwohner(maske.vorlagen(db)))

    def detail(pid):
        if pid not in cache:
            d = _paper_detail(db, pid)
            if publish.has_page(d, since, einwohner):
                d["seite"] = True
            cache[pid] = d
        return cache[pid]

    order = "ORDER BY p.date DESC, p.reference"
    index = {"ortsteile": [], "bezirke": [], "ohne_ortsbezug": []}

    def bbox(feature):
        """Umriss als [Süd, West, Nord, Ost] für den ersten Kartenausschnitt (die Seite lädt die Flächen erst nach
        den Kacheln; Phase 0 „Verständlichkeit“, Schritt 1b)."""
        xs, ys = [], []

        def walk(c):
            if c and isinstance(c[0], (int, float)):
                xs.append(c[0])
                ys.append(c[1])
            else:
                for x in c:
                    walk(x)
        walk(feature["geometry"]["coordinates"])
        return [round(min(ys), 4), round(min(xs), 4), round(max(ys), 4), round(max(xs), 4)]
    areas, names = {}, {}

    for ot in geo.features(config.ORTSTEILE):
        name, bezirk = ot["properties"]["ortsteil_bez"], ot["properties"]["bezirk_bez"]
        ids = [r[0] for r in db.execute(
            "SELECT DISTINCT pl.paper_id FROM paper_location pl JOIN location l ON l.id = pl.location_id "
            f"JOIN paper p ON p.id = pl.paper_id WHERE l.ortsteil = ? {order}", (name,))]
        _dump(out / "ortsteile" / f"{slug(name)}.json",
              {"meta": _meta(db, True, ortsteil=name, stadtbezirk=bezirk, count=len(ids)),
               "papers": [detail(i) for i in ids]})
        index["ortsteile"].append({"name": name, "slug": slug(name), "stadtbezirk": bezirk,
                                   "count": len(ids), "bbox": bbox(ot)})
        areas[f"ortsteil:{slug(name)}"] = ids
        names[f"ortsteil:{slug(name)}"] = name

    for bz in geo.features(config.STADTBEZIRKE):
        name = bz["properties"]["bezirk_bez"]
        ids = [r[0] for r in db.execute(
            "SELECT DISTINCT pl.paper_id FROM paper_location pl JOIN location l ON l.id = pl.location_id "
            "JOIN paper p ON p.id = pl.paper_id WHERE l.level = 'stadtbezirk' AND l.stadtbezirk = ? "
            "AND pl.paper_id NOT IN (SELECT pl2.paper_id FROM paper_location pl2 JOIN location l2 "
            f"ON l2.id = pl2.location_id WHERE l2.ortsteil IS NOT NULL AND l2.stadtbezirk = ?) {order}",
            (name, name))]
        _dump(out / "bezirke" / f"{slug(name)}.json",
              {"meta": _meta(db, True, stadtbezirk=name, count=len(ids)), "papers": [detail(i) for i in ids]})
        index["bezirke"].append({"name": name, "slug": slug(name), "count": len(ids), "bbox": bbox(bz)})
        areas[f"bezirk:{slug(name)}"] = ids
        names[f"bezirk:{slug(name)}"] = f"Stadtbezirk {name}, ohne genaueren Ort"

    # ohne Ortsbezug: auch Vorlagen, deren Orte weder einem Ortsteil noch einem Stadtbezirk zugeordnet
    # werden konnten (z. B. Straße ohne Koordinate), damit keine Vorlage verloren geht
    placed = ("SELECT pl.paper_id FROM paper_location pl JOIN location l ON l.id = pl.location_id "
              "WHERE l.ortsteil IS NOT NULL OR l.level = 'stadtbezirk'")
    years = [r[0] for r in db.execute(
        f"SELECT DISTINCT substr(date, 1, 4) y FROM paper WHERE id NOT IN ({placed}) ORDER BY y DESC")]
    for year in years:
        ids = [r[0] for r in db.execute(
            f"SELECT p.id FROM paper p WHERE substr(p.date, 1, 4) = ? AND p.id NOT IN ({placed}) {order}",
            (year,))]
        _dump(out / "ohne-ortsbezug" / f"{year}.json",
              {"meta": _meta(db, True, jahr=year, count=len(ids)), "papers": [detail(i) for i in ids]})
        index["ohne_ortsbezug"].append({"jahr": year, "count": len(ids)})
        areas[f"ohne:{year}"] = ids
        names[f"ohne:{year}"] = f"stadtweit / ohne Ortsbezug {year}"
    areas["gesamt"] = [r[0] for r in db.execute("SELECT id FROM paper")]
    for pid in areas["gesamt"]:
        detail(pid)
    if cache:   # ohne Vorlagen keine Zeitleiste (die Seite blendet sie ohne zeit.json aus)
        _dump(out / "zeit.json", _time_index(db, areas, cache))
    _dump(out / "prozesse.json", _paths(db, cache))

    _dump(out / "suche.json", _search_index(cache, areas, names, _meta(db, True)))

    # Abonnieren und Nachnutzen (publish.py)
    home = {}
    for key, ids in areas.items():
        if key == "gesamt":   # ganz Wuppertal ist kein Ort einer Vorlage (wie allris-test @730d593, #221)
            continue
        for pid in ids:
            home.setdefault(pid, key)
    publish.write_feeds(out / "feeds", areas, cache, names, home, slug, since)
    meetings = _meetings(db)
    publish.write_calendar(out / "termine.ics", meetings)
    n_points = publish.write_geojson(out / "vorlagen.geojson", cache,
                                     [{k: v for k, v in s.items() if k != "retrieved_at"} for s in sources])
    # Kurzfassungen (Zusatzthema, nur freigegebene): eigene Datei für das Datenpaket, ohne Text der Quelle
    kurz = _kurzfassungen() if _an("kurzfassungen") else {}
    if kurz:
        _write_tsv(out / "kurzfassungen.tsv", KURZ_COLUMNS,
                   [(ref, k["text"], k["modell"], k["erzeugt"], KURZ_HINWEIS) for ref, k in sorted(kurz.items())])
    publish.write_dcat(out / "dcat.jsonld", min((p["date"] for p in cache.values() if p["date"]), default=None),
                       stand[:10] or datetime.now(timezone.utc).date().isoformat(), kurzfassungen=bool(kurz))
    n_shards = chat.write_chat(out / "chat", db, cache, meetings, sources, _meta(db, True)) if _an("chat") else 0
    # Bebauungspläne: Register je Plannummer (Grundlage der Planchronik); leer, bis Geltungsbereiche vorliegen
    reg = plans.register(cache.values(), _plans())
    _dump(out / "plaene.json", {"meta": {**_meta(db, True), "note": "Pläne und Inkrafttreten belegt (Stadt "
                                         f"{config.STADT_NAME}, Bebauungspläne); Verfahrensschritte aus dem Titel "
                                         "abgeleitet"}, **reg})
    # Bonner Zusatzthemen (deaktiviert, CLAUDE.md 5.4): Soll-Modell, Reiter „Prozesse“, Themenseiten
    if _an("soll"):
        _dump(out / "soll.json", soll.site_data())
        _dump(out / "prozessarten.json", prozessarten.site_data(db))

    # Themenseiten (pipeline/themenseiten/): Vorlagen in Strängen, Sitzungen, Phasen laut Terminplan (dossier.py)
    heute = proc.local_day(stand) if stand else datetime.now(timezone.utc).date().isoformat()
    for t in (THEMENSEITEN if _an("themenseiten") else []):
        thema = dossier.daten(t, cache, home, meetings, heute, _meta(db, True))
        _dump(out / "dossiers" / f"{t.key}.json", thema)
        # Aufrufe: Kalender mit den Sitzungen der beteiligten Gremien, Feed mit den Vorlagen der Stränge, Bild
        publish.write_calendar(out / "dossiers" / f"{t.key}.ics",
                               [m for m in meetings if dossier.sitzung_im_thema(t, m["gremium"])],
                               date.fromisoformat(heute))
        prozessbild.schreibe_bild(t, thema, out / "dossiers", f"{config.SITE_URL}{t.pfad}")
        refs = {r["reference"] for s in thema["straenge"] for r in s["vorlagen"]}
        publish.write_topic_feed(out / "dossiers" / f"{t.key}.xml", t.key,
                                 t.titel, [(pid, p) for pid, p in cache.items() if p["reference"] in refs],
                                 home, f"{config.SITE_URL}{t.pfad}")

    # Vereinfachte Flächen für die Seite (Navigation, Umrisse, Bebauungspläne), komprimierbar als .json
    flaechen.write(out)
    # Übersichtskarte: Vorlagen der letzten zwölf Monate und auffälliges Thema je Gebiet
    gebietszahlen.annotate(index, areas, cache, stand or datetime.now(timezone.utc).isoformat())
    index["aktuell"] = _aktuell(cache, home, names, meetings, heute)
    _dump(out / "index.json", {"meta": _meta(db, stadt=config.STADT_NAME, seitenname=config.SEITENNAME,
                                             daten_ab=config.DATEN_AB, quelle_oparl=config.QUELLE_OPARL,
                                             funktionen=dict(config.ZUSATZTHEMEN),
                                             testdaten=bool(_stand().get("testdaten")),
                                             vorschau=bool(_stand().get("vorschau")),
                                             # Vorschau für die Stadt (17.11.2026): Hinweis im Startfenster, noindex
                                             vorschau_stadt=config.VORSCHAU,
                                             abruf_fehler=_abruf_fehler(_stand()),
                                             # letzter vollständiger Abruf (STAND.json): Hinweis „veraltet“ auf der Seite
                                             abruf_ok=_stand().get("abruf_ok"),
                                             abruf_teilweise=_abruf_teilweise(_stand())), **index})
    db.close()
    print(f"{config.STADT_NAME}: {len(index['ortsteile'])} Quartiere, {len(index['bezirke'])} Stadtbezirke, "
          f"{len(years)} Jahre ohne Ortsbezug, {len(cache)} Vorlagen, {n_points} Punkte im GeoJSON, {n_shards} Dateien für den Assistenten → {out}")


def _stand():
    return json.loads(config.STAND.read_text()) if config.STAND.exists() else {}


def _abruf_fehler(stand):
    """Fehler des letzten Abrufs für die Seite („Der letzte Abruf … ist fehlgeschlagen“): nur, wenn er nach dem letzten
    vollständigen Abruf (`abruf_ok`) liegt; ein älterer Eintrag gilt nicht mehr. Unlesbare Zeitpunkte: Fehler zeigen."""
    fehler = stand.get("abruf_fehler")
    ok = stand.get("abruf_ok")
    if not fehler or not ok:
        return fehler or None
    try:
        if datetime.fromisoformat(fehler["zeit"]) <= datetime.fromisoformat(ok):
            return None
    except (TypeError, ValueError, KeyError):
        pass
    return fehler


# Listen, die sessionnet.fetch_all vor dem Ende eines Laufs schon neu schreibt (papers.jsonl, Sitzungen); bricht der
# Lauf danach ab, ist der Stand gemischt. Die Gremienliste allein zählt nicht: Sie ändert keine Vorlage und Beratung.
TEILSTAND_LISTEN = ("papers", "meetings")


def _abruf_teilweise(stand):
    """True, wenn der gezeigte Fehler (`_abruf_fehler`) einen Lauf betrifft, der Vorlagen oder Sitzungen schon nach dem
    letzten vollständigen Abruf (`abruf_ok`) geschrieben hat: Dann zeigt die Seite keinen „letzten gültigen Datenstand
    vom …“, sondern einen teilweise aktualisierten (Beratungen zu neu geholten Vorlagen können fehlen). Ohne `abruf_ok`
    zählt jede geschriebene Liste; unlesbare Zeitpunkte zählen als teilweise. Abweichung von ratsatlas-koeln (dort
    nicht unterschieden)."""
    if not _abruf_fehler(stand):
        return False
    ok = stand.get("abruf_ok")
    for liste in TEILSTAND_LISTEN:
        zeit = stand.get(liste)
        if not zeit:
            continue
        if not ok:
            return True
        try:
            if datetime.fromisoformat(zeit) > datetime.fromisoformat(ok):
                return True
        except (TypeError, ValueError):
            return True
    return False


# Bonner Pilotexport (export_pilot, _sample mit audit_geokodierung_bonn.tsv und Stichprobe je Ortsteil) entfernt:
# Wuppertal hat kein Pilotgebiet (CLAUDE.md 2); die stadtweiten Prüfprotokolle schreibt export_audits
# (audit_geokodierung.tsv). Abweichung von ratsatlas-koeln @d609111, dort noch export_pilot und _sample in pipeline/export.py.


# --- Suche über die ganze Stadt: Themen und Parteien -------------------------------------------------------

def _search_index(cache, areas, names, meta=None):
    """Kompakter Index aller Vorlagen für die Suche über die ganze Stadt. Je Zeile: Drucksache, Titel, Datum,
    Vorlagenart, Stand, Gebiet (zum Öffnen), Themen, eigene Parteien, Parteien der übergeordneten Vorlage
    (z. B. Stellungnahme der Verwaltung zu einem Antrag). meta: Quellen mit Lizenzen (_meta), wie in den übrigen
    Exporten (CLAUDE.md 3.2: Namensnennung in jedem Export)."""
    home = {}
    for key, ids in areas.items():
        if key != "gesamt":
            for pid in ids:
                home.setdefault(pid, key)
    by_ref = {p["reference"]: p for p in cache.values()}
    party_list = sorted({x for p in cache.values() for x in p["parties"]})
    area_list = sorted(set(home.values()))
    types = sorted({p["paper_type"] for p in cache.values() if p["paper_type"]})
    theme_ids = [k for k, _ in topics.THEMES]
    aemter = sorted({p["amt"] for p in cache.values() if p["amt"]})
    gremien = sorted({c["gremium"] for p in cache.values() for c in p["process"] if c["gremium"]})
    rows = []
    for pid, p in sorted(cache.items(), key=lambda x: (x[1]["date"] or "", x[1]["reference"]), reverse=True):
        related = {x for s in p["superordinated"] for x in (by_ref.get(s["reference"]) or {}).get("parties", [])}
        rows.append([p["reference"], p["name"], p["date"], types.index(p["paper_type"]) if p["paper_type"] else -1,
                     proc.STAENDE.index(p["stand"]), area_list.index(home[pid]) if pid in home else -1,
                     [theme_ids.index(t["theme"]) for t in p["themes"]],
                     [party_list.index(x) for x in p["parties"]],
                     [party_list.index(x) for x in sorted(related - set(p["parties"]))],
                     aemter.index(p["amt"]) if p["amt"] else -1,
                     sorted({gremien.index(c["gremium"]) for c in p["process"] if c["gremium"]})])
    return {"meta": {**(meta or {}), "note": "Themen und Parteien sind abgeleitet (siehe pipeline/topics.py); Spalten: "
                             "Vorlagennummer, Titel, Datum, Vorlagenart, Stand, Gebiet, Themen, Parteien, "
                             "Parteien der übergeordneten Vorlage, federführendes Amt, beratende Gremien"},
            "themes": [{"id": k, "label": v} for k, v in topics.THEMES], "parties": party_list,
            "areas": [{"key": k, "name": names[k]} for k in area_list], "types": types, "stands": list(proc.STAENDE),
            "aemter": aemter, "gremien": gremien, "rows": rows}


THEME_AUDIT = ["drucksache", "titel", "thema", "methode", "fundstelle", "konfidenz", "pruefstatus"]


def theme_audit_rows(papers):
    label = dict(topics.THEMES)
    return [[p["reference"], p["name"], label[t["theme"]], t["method"], t["evidence"], t["confidence"], "ungeprüft"]
            for p in papers for t in p["themes"]] + \
           [[p["reference"], p["name"], "", "", "", "", "ohne Thema"] for p in papers if not p["themes"]]


# --- Zeitleiste: Aggregate je Monat, Sitzungen, Wahlperioden --------------------------------------

def _months(first, last):
    y, m = int(first[:4]), int(first[5:7])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _time_index(db, areas, cache):
    """Monatszählungen je Gebiet für zwei Zeitdimensionen: Datum der Vorlage (belegt) und
    Sitzungsdatum der Beratungen (abgeleitet über die Verknüpfung mit der Sitzung); dazu Sitzungen und Wahlperioden."""
    from collections import Counter
    meetings = _meetings(db)
    papers = list(cache.values())
    dates = [p["date"] for p in papers if p["date"]] + [m["date"] for m in meetings]
    # Achse ab config.DATEN_AB (CLAUDE.md 2); nur Anzeige, ältere Vorlagen verwirft erst der Zeitfilter des Abrufs
    months = _months(min((d for d in dates if d >= config.DATEN_AB), default=min(dates))[:7], max(dates)[:7])
    pos = {m: i for i, m in enumerate(months)}
    types = [t for t, _ in Counter(p["paper_type"] for p in papers).most_common(6)]
    by_ref = {p["source_object"]: p for p in papers}

    def series(ids):
        vorlage = {t: [0] * len(months) for t in types + ["Sonstige"]}
        sitzung = [0] * len(months)
        for pid in ids:
            p = by_ref[pid]
            if p["date"] and p["date"][:7] in pos:
                vorlage[p["paper_type"] if p["paper_type"] in types else "Sonstige"][pos[p["date"][:7]]] += 1
            for st in p["steps"]:
                if st["typ"] in ("beratung", "entscheidung") and st.get("date") and st["date"][:7] in pos:
                    sitzung[pos[st["date"][:7]]] += 1
        return {"vorlage": {k: v for k, v in vorlage.items() if any(v)}, "sitzung": sitzung}

    terms = json.loads(config.LEGISLATIVE_TERMS.read_text()) if config.LEGISLATIVE_TERMS.exists() else []
    return {
        "meta": _meta(db, True, note="vorlage = Datum der Vorlage (OParl-API, belegt); sitzung = Sitzungsdatum "
                                "der Beratungen (über die Sitzung verknüpft, abgeleitet)"),
        "months": months, "categories": types + ["Sonstige"],
        "data_start": min(p["date"] for p in papers if p["date"]),
        "areas": {k: series(v) for k, v in areas.items()},
        "meetings": [{k: v for k, v in m.items() if k not in ("start", "end")} for m in meetings],
        "terms": [{"name": t["name"], "start": t.get("startDate"), "end": t.get("endDate"),
                   "source_object": t["id"]} for t in terms if (t.get("endDate") or "9999") >= "2014"],
    }


def _nominativ(name):
    """„Städtebau- und Gestaltungsbeirates“ → „…beirat“, „Ausschusses“ → „Ausschuss“ (Sitzungsnamen im Genitiv)."""
    name = re.sub(r"(rat)es\b", r"\1", name, flags=re.I)
    return re.sub(r"(schuss)es\b", r"\1", name, flags=re.I)


def _schluessel(name):
    """Vergleich von Gremiennamen ohne Satzzeichen: „Kinder-, Jugend“ wie „Kinder, Jugend“."""
    return re.sub(r"[\s,\-–]+", " ", name or "").strip().lower()


def gremium_der_sitzung(m, names, bekannt=None):
    """Gremium einer Sitzung: aus der Organisation; fehlt sie (z. B. neue Wahlperiode, Sitzung am 25.11.2026), aus
    dem Sitzungsnamen, bei gleichem Namen ohne Satzzeichen in der Schreibweise des bekannten Gremiums."""
    org = (m.get("organization") or [None])[0]
    if names.get(org):
        return names[org]
    name = _nominativ(re.sub(r"^(Gemeinsame )?Sitzung (des|der) ", "", m.get("name") or ""))
    bekannt = bekannt if bekannt is not None else {_schluessel(n): n for n in sorted(names.values(), key=str)}
    return bekannt.get(_schluessel(name), name) or "unbekannt"


AKTUELL_SITZUNGEN, AKTUELL_VORLAGEN = 6, 5   # die Seite zeigt je drei; Reserve für Sitzungen, die am Tag vergehen


def _ort_kurz(key, names):
    """Kurzer Ortsname für das Startfenster: Quartier, Stadtbezirk oder „stadtweit“."""
    if not key or key.startswith("ohne:") or key not in names:
        return "stadtweit / ohne Ortsbezug"
    return names[key].split(",")[0]


def _aktuell(cache, home, names, meetings, heute):
    """Startfenster „Los geht's“, Block „Aktuell in Wuppertal“ (aus allris-test @730d593, #221, export._aktuell): die nächsten
    Sitzungen mit Tagesordnung und die jüngsten Vorlagen aus ganz Wuppertal, nur nach Datum geordnet. Ohne berechnete
    Antragsfrist: die Bonner Regel (21 Tage, dossier._frist, Bonner GeschO §§ 26, 27) ist für Wuppertal nicht belegt. Steht in index.json, damit der Seitenstart keine weitere Datei braucht; Titel wie
    überall maskiert (cache)."""
    sitzungen = [{"date": m["date"], "time": m["time"], "gremium": m["gremium"], "web": m["web"],
                  "frist": None, "source_object": m["source_object"]}
                 for m in sorted(meetings, key=lambda m: (m["date"], m["time"] or ""))
                 if m["date"] >= heute and not m["cancelled"]][:AKTUELL_SITZUNGEN]
    neu = sorted(((pid, p) for pid, p in cache.items() if p.get("date") and p["date"] <= heute),
                 key=lambda x: (x[1]["date"], x[1]["reference"] or ""), reverse=True)[:AKTUELL_VORLAGEN]
    vorlagen = [{"reference": p["reference"], "date": p["date"], "paper_type": p.get("paper_type"), "name": p["name"],
                 "area": home.get(pid), "ort": _ort_kurz(home.get(pid), names), "seite": bool(p.get("seite"))}
                for pid, p in neu]
    return {"heute": heute, "sitzungen": sitzungen, "vorlagen": vorlagen}


def _meetings(db):
    """Sitzungen der städtischen OParl-API (auch künftige, als Termin belegt)."""
    if not config.MEETINGS.exists():
        return []
    names = dict(db.execute("SELECT id, name FROM organization"))
    bekannt = {_schluessel(n): n for n in sorted(names.values(), key=str)}
    out = []
    for m in json.loads(config.MEETINGS.read_text()):
        if not m.get("start"):
            continue
        time = m["start"][11:16] if len(m["start"]) > 10 and m["start"][11:16] != "00:00" else None
        gremium = gremium_der_sitzung(m, names, bekannt)
        out.append({"date": proc.local_day(m["start"]), "time": time, "gremium": gremium,
                    "name": m.get("name"), "cancelled": bool(m.get("cancelled")),
                    # Wuppertal: Absage aus dem Sitzungsnamen abgeleitet (sessionnet.absage), sonst „belegt“
                    "cancelled_quelle": m.get("cancelled_quelle") or ("belegt" if m.get("cancelled") else None),
                    "state": m.get("meetingState"),
                    "web": m.get("web"), "invitation": m.get("invitation"),
                    "agenda_items": m.get("agenda_items") or 0, "start": m["start"], "end": m.get("end"),
                    "source_object": m["id"]})
    return sorted(out, key=lambda x: x["date"])


# --- Prozessebene: typische Wege je Vorlagenart ----------------------------------------------------

def _paths(db, cache, top=12):
    from collections import Counter, defaultdict
    by_type = defaultdict(Counter)
    totals = Counter()
    for p in cache.values():
        by_type[p["paper_type"]][proc.path_key(p)] += 1
        totals[p["paper_type"]] += 1
    out = []
    for ptype, n in totals.most_common():
        paths = [{"stations": list(st), "final": fin, "final_kind": kind, "count": c}
                 for (st, fin, kind), c in by_type[ptype].most_common(top)]
        out.append({"paper_type": ptype, "count": n, "distinct_paths": len(by_type[ptype]),
                    "paths": paths})
    return {"meta": _meta(db, True, note="Weg = Folge der Beratungen (Gremium, Rolle) laut OParl-API; Ende = "
                                   "Ergebnis der entscheidenden Beratung (Ratsinformationssystem) oder Stand"),
            "types": out}


PROCESS_AUDIT = ["drucksache", "schritt", "bezeichnung", "status", "datum", "datum_status", "quelle",
                 "fundstelle", "pruefvermerk"]


PLAN_AUDIT = ["drucksache", "titel", "plannummer", "fundstelle", "treffer", "geltungsbereich", "inkraft_seit",
              "ortsteile", "konfidenz", "zurueckgestellt", "pruefstatus"]
_PLANS = None


def _plans():
    global _PLANS
    if _PLANS is None:
        from .plans import Plans
        _PLANS = Plans()
    return _PLANS


def _plan_entry(nr, evidence, match):
    from .plans import plan_name
    hits = _plans().classify(nr)[1]
    return {"nr": nr, "evidence": evidence, "match": match or "nicht_im_datensatz",
            "names": sorted({plan_name(f["properties"]) for f in hits}), "area": bool(hits)}


def plan_audit_rows(db, where="", args=()):
    """Je Plannummer im Titel (B3): Treffer im Datensatz der rechtskräftigen Pläne, berührte Ortsteile, Konfidenz
    und die Ortsbezüge aus dem Titel, die dem eindeutigen Plan weichen."""
    from .plans import CONFIDENCE, inkraft, plan_name
    out = []
    for ref, name, pid, nr, ev, match in db.execute(
            "SELECT p.reference, p.name, p.id, pp.plan_nr, pp.evidence, pp.match FROM paper_plan pp "
            f"JOIN paper p ON p.id = pp.paper_id {where} ORDER BY p.date DESC, p.reference", args):
        hits = _plans().classify(nr)[1]
        names = sorted({plan_name(f["properties"]) for f in hits})
        ortsteile = sorted({r[0] for n in names for r in db.execute(
            "SELECT l.ortsteil FROM paper_location pl JOIN location l ON l.id = pl.location_id "
            "WHERE pl.paper_id = ? AND pl.method = 'bebauungsplan' AND l.description = ?", (pid, f"Bebauungsplan {n}"))})
        back = "; ".join(f"{e} ({m}, {ot or 'ohne Ortsteil'})" for e, m, ot in db.execute(
            "SELECT DISTINCT pp.evidence, pp.method, l.ortsteil FROM plan_precedence pp JOIN location l ON l.id = pp.location_id "
            "WHERE pp.paper_id = ? ORDER BY 1, 3", (pid,)))
        out.append([ref, _maske(db)(name, ref), nr, ev, match, "; ".join(names) or "nicht im Datensatz",
                    "; ".join(sorted({inkraft(f["properties"]) or "" for f in hits})), "; ".join(ortsteile),
                    CONFIDENCE.get(match, "–"), back,
                    "ungeprüft" if hits else "kein rechtskräftiger Plan (Verfahren oder aufgehoben)"])
    return out


TIME_AUDIT = ["drucksache", "zeitdimension", "wert", "quelle", "status", "bemerkung"]


def time_audit_rows(papers, meetings):
    """Datumsabdeckung der Zeitleiste: woher stammt jedes Datum, und gibt es zum abgeleiteten
    Beratungsdatum eine Sitzung desselben Gremiums in der OParl-API der Stadt?"""
    held = {(m["gremium"], m["date"]) for m in meetings if not m["cancelled"]}
    rows = []
    for p in papers:
        rows.append([p["reference"], "datum_vorlage", p["date"] or "", config.QUELLE_OPARL,
                     "belegt" if p["date"] else "unklar", "Bedeutung des Datums nicht dokumentiert"])
        for st in p["steps"]:
            if st["typ"] in ("beratung", "entscheidung") and st.get("role"):
                dim = f"beratung: {st['label']} ({st['role']})"
                if st.get("date"):
                    same = (st["label"], st["date"]) in held
                    rows.append([p["reference"], dim, st["date"], config.QUELLE_SITZUNG, "abgeleitet",
                                 "Sitzung des Gremiums an diesem Tag in der OParl-API der Stadt" if same
                                 else "keine Sitzung des Gremiums an diesem Tag in der OParl-API der Stadt"])
                else:
                    rows.append([p["reference"], dim, "", "", "unklar", "Beratung ohne verknüpfte Sitzung"])
            elif st["typ"] == "folgevorlage":
                rows.append([p["reference"], f"folgevorlage: {st['reference']}", st.get("date") or "",
                             config.QUELLE_OPARL, "belegt" if st.get("date") else "unklar",
                             (st["label"] or "") + (f" ({st['hinweis']})" if st.get("hinweis") else "")])
    return rows


def process_audit_rows(papers):
    rows = []
    for p in papers:
        for st in p["steps"]:
            ref = st.get("reference") or st.get("source_object") or p["source_object"]
            rows.append([p["reference"], st["typ"], st["label"] + (f" ({st['role']})" if st.get("role") else ""),
                         st["status"], st.get("date") or "", st.get("date_status") or "",
                         st.get("source") or "", ref if st["status"] in ("belegt", "abgeleitet") else
                         proc.NOTES.get(st.get("note"), ""), "ungeprüft"])
    return rows
