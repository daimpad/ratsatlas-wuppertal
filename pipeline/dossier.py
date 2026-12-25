"""Themenseiten (thema/<name>/): Vorlagen und Verfahren eines Themas in Strängen, mit Prozessbild, Sitzungen und
Wegen zum Mitwirken. Die Beschreibung je Thema (Regeln, Bahnen, Texte) steht in pipeline/themenseiten/.

Die Zuordnung der Vorlagen zu den Strängen ist abgeleitet: feste Regeln aus Amt, Gremium, Titel und
Drucksachennummer, je Vorlage mit Grund. Keine Bewertung, keine Zitate aus den Dokumenten; Beträge nur je Produktbereich
aus den Haushaltsplänen (pipeline/haushaltsplan.py), nicht je Vorlage.
Ausgabe: export/<stadt>/dossiers/<key>.json (export_all) und die statische Seite (seo-Schritt).

Wuppertal (Pilot „Verkehr und Mobilität“, Plan freigegeben 30.11.2026, CLAUDE.md 9): Pfade, Stadtname und Quelle aus
config statt „Bonn“; keine berechnete Antragsfrist (FRIST_TAGE None: die Bonner 21 Tage nach GeschO §§ 26, 27 sind für
Wuppertal nicht belegt, Entscheidung 18.11.2026); kein OParl-Lite (Sitzungen aus derselben OParl-API); Bezirksvertretungen
heißen „BV …“, der Rat „Rat der Stadt Wuppertal“; Haushalt nur als Link auf die Wuppertaler Haushaltsseite (Zusatzthema
haushalt), Gremienbesetzung entfällt (Zusatzthema besetzung aus). Neu: `frueher_ab` – Vorlagen vor Beginn des Zeitraums
(`seit`) ab diesem Tag stehen je Strang in einem eingeklappten Abschnitt („frueher“), ohne Punkte im Bild und ohne
Zählung in Kachel, Balken und Feed. Abweichung von Bonn für den gemeinsamen Kern."""
import csv
import json
import random
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import date, timedelta
from html import escape
from urllib.parse import quote

from . import begriffsseite, besetzung, config, haushaltsplan, maske, process as proc

# Bonn: 21 Tage (GeschO §§ 26, 27). Wuppertal: nicht belegt (Entscheidung 18.11.2026), daher keine berechnete Frist
FRIST_TAGE = None
PFAD = f"data/export/{config.STADT}/dossiers"   # relativ zur Seite
QUELLE_TEXT = (f"Quelle: OParl-API der Stadt {config.STADT_NAME}, Ratsinformationssystem (Vorlagen, Beratungen, "
               f"Sitzungen und Ergebnisse); {config.LIZENZ_OPARL.split(';')[0]}")
RIS = "https://ris.wuppertal.de/"
TERMINE_LUECKE = ("Die Schnittstelle der Stadt liefert die Sitzungen nicht nach Datum geordnet; einzelne kommende "
                  "Sitzungen können fehlen.")


def ist_bv(gremium):
    """Bezirksvertretung: in Bonn „Bezirksvertretung …“, in Wuppertal „BV …“."""
    return (gremium or "").startswith(("Bezirksvertretung", "BV "))


RAT = ("Hauptausschuss", "Haupt- und Personalausschuss", "Rat", f"Rat der Stadt {config.STADT_NAME}")
FINANZ = ("Ausschuss für Finanzen, Beteiligungen und Vergabe",   # Bonn
          "Ausschuss für Finanzen, Beteiligungssteuerung und Betriebsausschuss WAW",   # Wuppertal bis 2025
          "Ausschuss für Finanzen, Beteiligungssteuerung und Controlling & Betriebsausschuss WAW")   # ab 2025
PUNKT_ARTEN = ("Beschlussvorlage", "Antrag", "Dringlichkeitsantrag")  # Punkte: Beschlüsse und Anträge


@dataclass(frozen=True)
class Zustaendig:
    """Zuständigkeit für eine Regel: federführendes Amt (Anfang der Bezeichnung), Stellen nur mit Wort im Titel,
    beratende Gremien; abteilungen: Anfang des Namens der federführenden Organisationseinheit (Abteilung, z. B.
    „33-2 “, oder „33 “ für das Amt allgemein ohne Abteilung), für Ämter, von denen nur einzelne Abteilungen zum
    Thema gehören."""
    aemter: tuple = ()
    stellen_mit_titel: dict = field(default_factory=dict)
    gremien: tuple = ()
    abteilungen: tuple = ()


@dataclass(frozen=True)
class Regel:
    """Eine Regel der Zuordnung. Reihenfolge der Prüfung: zuerst Stammnummern (unabhängig vom Zeitraum), dann
    nur Vorlagen ab Beginn des Zeitraums: Verfahren, deren Titel passt (ganzes Verfahren), danach die übrigen
    Regeln in ihrer Reihenfolge; die erste passende gilt.
    - stammnummer: Drucksache und ihre Folgevorlagen
    - verfahren_titel: ein Titel im Verfahren passt, das ganze Verfahren (Stammnummer) gehört zum Strang;
      mit nur_stammvorlage zählt nur der Titel der Stammvorlage (nicht z. B. ein einzelner Änderungsantrag)
    - titel: Wort im Titel; mit zustaendig oder thema zusätzlich dazu, sonst allein
    - zustaendig: Amt, Stelle oder Gremium; ohne Treffer im Titel gilt der Strang sonst
    - thema: Schlüssel der Themenzuordnung (topics.py, abgeleitet); wie zustaendig
    - bedingung: ein zweites Merkmal, das der Titel zusätzlich nennen muss (z. B. ein Wort für Schule)
    - ohne_thema: Schlüssel der Themenzuordnung; Vorlagen mit diesem Thema überspringen die Regel
    - ohne_seite: eine andere Themenseite (Thema) oder ein Tupel solcher Seiten; Vorlagen, die dort in einem Strang
      stehen, überspringen die Regel (Regeln der anderen Seite ohne deren Verfahren nach Titel, d. h. ohne
      verfahren_titel)"""
    strang: str
    stammnummer: str = None
    verfahren_titel: re.Pattern = None
    nur_stammvorlage: bool = False
    titel: re.Pattern = None
    zustaendig: Zustaendig = None
    thema: str = None
    sonst: str = None
    bedingung: re.Pattern = None
    ohne_thema: str = None
    ohne_seite: object = None  # Thema oder Tupel von Themen


@dataclass(frozen=True)
class Thema:
    """Beschreibung einer Themenseite (siehe pipeline/themenseiten/kultur.py)."""
    key: str
    pfad: str
    titel: str
    lead: str                 # mit {seit}
    seo_text: str             # mit {n}
    seit: str
    straenge: list            # (Schlüssel, Titel, Regel in Worten)
    regeln: list
    punkt_straenge: tuple
    bahnen: list              # (Schlüssel, Beschriftung) von oben nach unten; "plan" für die Phasen im Ganzen
    bahn_gremien: dict        # Bahn → Gremien (eigene Bahnen; sonst Bezirksvertretungen, Finanzausschuss, Rat, andere)
    sitzungen: tuple          # Gremien der nächsten Sitzungen (dazu je eine Sitzung jeder Bezirksvertretung)
    achse: tuple              # Zeitachse: Anfang, Ende, Knick, Anteil des Rückblicks
    bild_titel: str
    feed_text: str            # „zu …“
    hinweis: str
    pruefung_text: str
    nicht_gezeigt: list       # HTML
    eingeklappt: set = frozenset()
    alte_pfade: tuple = ()  # frühere Adressen der Seite; dort steht eine Weiterleitung (nicht in der Sitemap)
    leer_ausblenden: set = frozenset()  # diese Stränge erscheinen nicht, solange sie leer sind; die Regel bleibt
    sitzungen_je_gremium: int = 2
    terminplan: str = None    # Drucksache, aus der die Phasen stammen
    phasen: list = ()         # (Bahn, von, bis, Beschriftung, nicht öffentlich), geplant laut Terminplan
    phasen_text: str = ""
    fenster_text: str = ""
    schritte_titel: str = ""
    schritte: list = ()       # (Titel, Zeit, Text), selbst formuliert aus dem Terminplan
    vergleich: str = None
    vergleich_text: str = ""  # mit {ref} und {n}
    stichprobe_je_strang: dict = field(default_factory=dict)
    stichprobe_ohne: int = 0
    kandidat: re.Pattern = None  # Gegenprobe: Wörter im Titel nicht zugeordneter Vorlagen
    ausschluss: re.Pattern = None  # Titel, die zu keinem Strang gehören (vor allen Regeln)
    punkt_gremien: tuple = ()  # Punkte im Bild nur mit Beratung in diesen Gremien (leer: alle)
    nach_bezirk: frozenset = frozenset()  # Stränge, deren Vorlagen nach Stadtbezirk gegliedert erscheinen
    farben: tuple = ("#6d28d9", "#7c3aed", "#a78bfa")  # Übersicht thema/: Schrift, Verlauf von, Verlauf bis
    symbol: str = ""          # Übersicht thema/: Linien-Symbol (SVG-Inhalt, viewBox 0 0 24 24)
    produktbereich: str = None  # Haushalt: Produktbereich mit Ist und Plan (Entscheidung 27.10.2026: je Thema einer)
    # Wuppertal: Produktbereiche des Haushaltsplans 2026/2027 (data/haushalt/produktbereiche.tsv), Entscheidung 01.12.2026
    haushalt_pb: tuple = ()
    # Kasten „Wer berät mit“: Besetzung des Fachausschusses (Fraktion abgeleitet); ein Name oder ein Tupel von Namen
    fachausschuss: object = None
    # frühere Vorlagen (ab diesem Tag bis vor `seit`) je Strang eingeklappt; None: keine (Bonn)
    frueher_ab: str = None
    frueher_text: str = "Frühere Vorlagen"

    @property
    def stichprobe_pfad(self):
        return config.EXPORT / self.key / f"stichprobe_{self.key}.tsv"


def _stamm(ref):
    return re.split(r"[- ]", ref or "")[0]


def _wort(m):
    """Ganzes Wort um einen Treffer, z. B. „Förderung“ statt „Förder“."""
    text, a, b = m.string, m.start(), m.end()
    while a and (text[a - 1].isalnum() or text[a - 1] == "-"):
        a -= 1
    while b < len(text) and (text[b].isalnum() or text[b] == "-"):
        b += 1
    return text[a:b].strip("-")


def _verfahren(t, cache):
    """Stammnummer → (Strang, Grund) für Verfahren, die ein Titel seit Beginn des Zeitraums einem Strang zuweist."""
    regeln = [r for r in t.regeln if r.verfahren_titel]
    out = {}
    for p in sorted(cache.values(), key=lambda p: p["reference"]):
        if (p.get("date") or "") < t.seit:
            continue
        for r in regeln:
            if r.nur_stammvorlage and p["reference"] != _stamm(p["reference"]):
                continue
            m = r.verfahren_titel.search(p.get("name") or "")
            if m and _stamm(p["reference"]) not in out:
                out[_stamm(p["reference"])] = (r.strang, f"Verfahren {_stamm(p['reference'])}; Titel: „{_wort(m)}“")
    return out


def _zustaendig(z, p):
    name, amt = p.get("name") or "", p.get("amt") or ""
    gremien = sorted({s["gremium"] for s in p["process"] if s.get("gremium") in z.gremien})
    if amt.startswith(z.aemter) or (amt in z.stellen_mit_titel and z.stellen_mit_titel[amt].search(name)):
        return f"federführend: {amt}"
    if z.abteilungen:  # Abteilung aus der Federführung (underDirectionOf, Export: responsibility)
        abt = next((r.get("name") or "" for r in p.get("responsibility") or [] if r.get("kind") == "federfuehrend"), "")
        if abt.startswith(z.abteilungen):
            return f"federführend: {abt}"
    if gremien:
        return "Beratung im " + " und in der ".join(gremien)
    return None


def _thema(key, p):
    from . import topics
    hit = next((x for x in p.get("themes") or [] if x.get("theme") == key), None)
    if not hit:
        return None
    label = dict(topics.THEMES).get(key, key)
    return f"Thema „{label}“ ({hit.get('evidence')})" if hit.get("evidence") else f"Thema „{label}“"


def zuordnen(t, p, verfahren=None):
    """(Strang, Grund) einer Vorlage oder None; jede Vorlage gehört zu höchstens einem Strang."""
    name = p.get("name") or ""
    if t.ausschluss and t.ausschluss.search(name):
        return None
    for r in t.regeln:
        if r.stammnummer and _stamm(p["reference"]) == r.stammnummer:
            return r.strang, f"Folgevorlage zu {r.stammnummer}" if p["reference"] != r.stammnummer else "Stammvorlage"
    if (p.get("date") or "") < (t.frueher_ab or t.seit):
        return None
    if _stamm(p["reference"]) in (verfahren or {}):
        return verfahren[_stamm(p["reference"])]
    for r in t.regeln:
        if r.stammnummer or r.verfahren_titel:
            continue
        mb = r.bedingung and r.bedingung.search(name)
        if r.bedingung and not mb:
            continue
        if r.ohne_thema and _thema(r.ohne_thema, p):
            continue
        if r.ohne_seite and any(zuordnen(s, p) for s in (r.ohne_seite if isinstance(r.ohne_seite, tuple)
                                                          else (r.ohne_seite,))):
            continue
        if r.zustaendig or r.thema:
            grund = _zustaendig(r.zustaendig, p) if r.zustaendig else _thema(r.thema, p)
            if not grund:
                continue
            m = r.titel and r.titel.search(name)
            if m:
                return r.strang, f"{grund}; Titel: „{_wort(m)}“"
            if r.titel is None:
                return r.strang, grund
            if r.sonst:
                return r.sonst, grund
            continue
        m = r.titel and r.titel.search(name)
        if m:
            woerter = [_wort(m)] + ([_wort(mb)] if mb and _wort(mb) != _wort(m) else [])
            return r.strang, "Titel: " + " und ".join(f"„{w}“" for w in woerter)
    return None


def _eintrag(p, home, today):
    beraten = [s for s in p["process"] if s.get("result")]
    naechste = next((s for s in p["process"] if not s.get("result") and not s.get("cancelled") and s.get("start_date")
                     and proc.local_day(s["start_date"]) >= today), None)
    last = beraten[-1] if beraten else None
    return {
        "reference": p["reference"], "date": p.get("date"), "paper_type": p.get("paper_type"), "name": p.get("name"),
        "amt": p.get("amt"), "stand": p.get("stand"), "web": p.get("web"), "gebiet": home,
        "letzte_beratung": last and {"gremium": last["gremium"], "date": proc.local_day(last["start_date"]),
                                     "result": last["result"]},
        "naechste_beratung": naechste and {"gremium": naechste["gremium"],
                                           "date": proc.local_day(naechste["start_date"])},
    }


def bahn(t, gremium):
    g = gremium or ""
    for key, gremien in t.bahn_gremien.items():
        if g in gremien:
            return key
    if ist_bv(g):
        return "bv"
    if g in FINANZ:
        return "finanz"
    if g in RAT:
        return "rat"
    return "fach"


def _punkt(t, p, e, strang):
    """Lage eines Beschlusses oder Antrags im Prozessbild: letzte Beratung mit Ergebnis, sonst die nächste,
    sonst das erste Gremium der Beratungsfolge am Tag der Vorlage. Dazu die Angaben des Detailfelds
    (Strang mit Grund, Art, Amt, Beratungsfolge mit Ergebnis wörtlich aus der Quelle)."""
    lb, nb = e["letzte_beratung"], e["naechste_beratung"]
    if lb:
        gremium, datum = lb["gremium"], lb["date"] or e["date"]
    elif nb:
        gremium, datum = nb["gremium"], nb["date"]
    else:
        gremium, datum = next((s["gremium"] for s in p["process"] if s.get("gremium")), "Rat"), e["date"]
    art = "entschieden" if e["stand"] == "entschieden" else "offen" if e["stand"] in ("offen", "ohne Beratungsfolge") \
        else "beraten"
    beratungen = [{"gremium": s["gremium"], "date": s.get("start_date") and proc.local_day(s["start_date"]),
                   "result": s.get("result"), "cancelled": bool(s.get("cancelled"))}
                  for s in p["process"] if s.get("gremium")]
    return {"reference": e["reference"], "name": e["name"], "date": datum, "bahn": bahn(t, gremium), "gremium": gremium,
            "art": art, "stand": e["stand"], "gebiet": e["gebiet"], "web": e["web"], "strang": strang,
            "grund": e["grund"], "paper_type": e["paper_type"], "amt": e["amt"], "beratungen": beratungen}


def _frist(datum):
    return (date.fromisoformat(datum) - timedelta(days=FRIST_TAGE)).isoformat() if FRIST_TAGE else None


def bezirk(p):
    """Stadtbezirk einer Vorlage für die Gliederung (aus den Ortsbezügen, abgeleitet)."""
    bezirke = {x.get("stadtbezirk") for x in p.get("locations") or [] if x.get("stadtbezirk")}
    if len(bezirke) == 1:
        return bezirke.pop()
    return "mehrere Stadtbezirke" if bezirke else "ohne Ortsbezug"


def sitzung_im_thema(t, gremium):
    """Sitzungen der Themenseite: die Gremien des Themas und alle Bezirksvertretungen (Kalender, Liste)."""
    return gremium in t.sitzungen or ist_bv(gremium)


def daten(t, cache, home, meetings, today, meta):
    """Inhalt der Themenseite aus den Vorlagen des Exports (cache: id → Vorgang, home: id → Gebiet)."""
    straenge = {k: [] for k, _, _ in t.straenge}
    frueher = {k: [] for k, _, _ in t.straenge}
    verfahren = _verfahren(t, cache)
    for pid, p in cache.items():
        hit = zuordnen(t, p, verfahren)
        if hit:
            eintrag = {**_eintrag(p, home.get(pid), today), "grund": hit[1], "_pid": pid}
            if hit[0] in t.nach_bezirk:
                eintrag["bezirk"] = bezirk(p)
            (straenge if (p.get("date") or "") >= t.seit else frueher)[hit[0]].append(eintrag)
    im_bild = lambda p: not t.punkt_gremien or any(s.get("gremium") in t.punkt_gremien for s in p["process"])
    punkte = sorted((_punkt(t, cache[r["_pid"]], r, k) for k in t.punkt_straenge for r in straenge[k]
                     if r["paper_type"] in PUNKT_ARTEN and im_bild(cache[r["_pid"]])),
                    key=lambda x: (x["date"] or "", x["reference"]))
    for i, x in enumerate(punkte, 1):
        x["nr"] = i
    for rows in (*straenge.values(), *frueher.values()):
        for r in rows:
            del r["_pid"]
        rows.sort(key=lambda r: (r["date"] or "", r["reference"]), reverse=True)
    termine, je = [], {}
    for m in meetings:
        bv = ist_bv(m["gremium"])
        if m["date"] >= today and not m["cancelled"] and sitzung_im_thema(t, m["gremium"]):
            if je.get(m["gremium"], 0) < (1 if bv else t.sitzungen_je_gremium):
                je[m["gremium"]] = je.get(m["gremium"], 0) + 1
                termine.append({**{k: m[k] for k in ("date", "time", "gremium", "web", "source_object")},
                                "bahn": bahn(t, m["gremium"]), "frist": _frist(m["date"])})
    by_ref = {p["reference"]: (pid, p) for pid, p in cache.items()}
    plan = t.terminplan and by_ref.get(t.terminplan)
    vergleich = t.vergleich and by_ref.get(t.vergleich)
    betraege = _betraege(t.produktbereich)
    ausschuss = fachausschuss(t)
    return {
        **({"haushalt_betraege": betraege} if betraege else {}),
        # ein Ausschuss: "fachausschuss" (wie bisher), mehrere: "fachausschuesse" (Liste)
        **({("fachausschuesse" if isinstance(ausschuss, list) else "fachausschuss"): ausschuss} if ausschuss else {}),
        "meta": {**meta, "seit": t.seit, "hinweis": t.hinweis, **({"frueher_ab": t.frueher_ab} if t.frueher_ab else {})},
        "straenge": [{"key": k, "titel": ti, "regel": r, "eingeklappt": k in t.eingeklappt, "vorlagen": straenge[k],
                      **({"frueher": frueher[k]} if t.frueher_ab else {})}
                     for k, ti, r in t.straenge if straenge[k] or frueher[k] or k not in t.leer_ausblenden],
        "heute": today,
        "sitzungen": termine,
        "punkte": punkte,
        "phasen": [{"bahn": b, "von": v, "bis": bis, "text": x, "intern": i} for b, v, bis, x, i in t.phasen],
        "haushalt_schritte": [{"titel": ti, "zeit": z, "text": x} for ti, z, x in t.schritte],

        "terminplan": plan and {"reference": t.terminplan, "web": plan[1].get("web"), "gebiet": home.get(plan[0])},
        "vergleich": vergleich and {
            "reference": t.vergleich, "name": vergleich[1].get("name"), "web": vergleich[1].get("web"),
            "gebiet": home.get(vergleich[0]),
            "vorlagen": sum(1 for r in by_ref if _stamm(r) == t.vergleich)},
    }


def fachausschuss(t, orgs=None, path=None):
    """Besetzung des Fachausschusses eines Themas (pipeline/besetzung.py): Vorsitz, Sitze nach Fraktion (abgeleitet),
    ohne Fraktion, sachkundige Bürger:innen; keine weiteren Namen. None ohne Auszug oder ohne Ausschuss.
    Nennt das Thema mehrere Ausschüsse (Tupel), dann eine Liste in dieser Reihenfolge (fehlende ausgelassen)."""
    if not t.fachausschuss or not config.ORGANIZATIONS.exists():
        return None
    orgs = orgs or {o["id"]: o for o in json.loads(config.ORGANIZATIONS.read_text())}
    if isinstance(t.fachausschuss, str):
        return _besetzung(t.fachausschuss, t.seit, orgs, path)
    out = [a for a in (_besetzung(n, t.seit, orgs, path) for n in t.fachausschuss) if a]
    return out or None


def _besetzung(name, seit, orgs, path):
    ids = [besetzung._kurz(k) for k, o in orgs.items() if o.get("name") == name and not o.get("endDate")]
    if len(ids) != 1:
        return None
    b = besetzung.gremien(seit, path=path, orgs=orgs)[0].get(ids[0])
    if not b:
        return None
    # Mitglieder ohne Fraktion, die keine sachkundigen Bürger:innen sind: Rollen wie in der Quelle (nur gezählt)
    rollen = {}
    for e in b["ordentlich"]:
        if not e["fraktion"] and not e["sachkundig"]:
            rolle = "Vorsitz" if e["vorsitz"] else e["rolle"]
            rollen[rolle] = rollen.get(rolle, 0) + 1
    return {"name": name, "id": ids[0].rsplit("/", 1)[-1], "mitglieder": b["sitze_gesamt"],
            "vorsitz": sorted(({"name": e["name"], "rolle": e["rolle"], "fraktion": e["fraktion"]}
                               for e in b["ordentlich"] if e["vorsitz"]),
                              key=lambda v: (not v["rolle"].startswith("Vorsitz"), v["rolle"])),  # Vorsitz, 1., 2. Stellv.
            "sitze": b["sitze"], "ohne_fraktion": b["ohne_fraktion"], "sachkundig": b["sachkundig"],
            **({"ohne_fraktion_rollen": [{"rolle": r, "n": n} for r, n in sorted(rollen.items(), key=lambda x: -x[1])]}
               if rollen else {}),
            "stichtag": json.loads((path or config.BESETZUNG).read_text(encoding="utf-8"))["meta"]["stichtag"]}


def _betraege(pb):
    """Ordentliche Aufwendungen eines Produktbereichs (Zeile 17): Ergebnis (Ist) und Ansatz des Haushaltsjahres (Plan),
    je Jahr mit Ausgabe, Datei und Seite; ohne Finanzplanung ab 2027. None ohne Produktbereich oder ohne Daten."""
    if not pb or not haushaltsplan.FREIGEGEBEN:
        return None
    rows = haushaltsplan.lesen()
    reihe = haushaltsplan.reihe(pb, rows)
    if not reihe:
        return None
    stand = json.loads(haushaltsplan.STAND.read_text(encoding="utf-8"))
    name = next(r["name"] for r in rows if r["produktbereich"] == pb)
    wert = lambda x: x and {"betrag": x[0], "ausgabe": x[1]["ausgabe"], "datei": x[1]["datei"], "seite": int(x[1]["seite"])}
    jahre = [{"jahr": j, "ist": wert(i), "plan": wert(p)} for j, i, p in reihe if j >= haushaltsplan.AB_JAHR]
    ausgaben = {a: {"seite": v["seite"], "dateien": {k: d["url"] for k, d in v["dateien"].items() if k == pb}}
                for a, v in stand["ausgaben"].items()}
    ist = haushaltsplan.ist_2024("Produktbereich", pb)   # Ist 2024 laut Jahresabschluss (Freigabe 03.11.2026)
    if ist:
        for j in jahre:
            if j["jahr"] == 2024 and not j["ist"]:
                j["ist"] = ist
        ausgaben[ist["ausgabe"]] = {"seite": stand["jahresabschluss"]["seite"], "dateien": {pb: stand["jahresabschluss"]["datei"]["url"]}}
    return {"produktbereich": pb, "name": name, "zeile": "Ordentliche Aufwendungen (Zeile 17 des Teilergebnisplans)",
            "jahre": jahre, "ausgaben": ausgaben, "abruf": stand["abruf"], "lizenz": stand["lizenz"]}


# --- Seite --------------------------------------------------------------------------------------------

def _date(iso):
    return f"{iso[8:10]}.{iso[5:7]}.{iso[:4]}" if iso and len(iso) >= 10 else "–"


def _map(root, gebiet, ref):
    return f"{root}?gebiet={quote(gebiet, safe=':')}#{quote(ref)}" if gebiet else None


def _ref(root, r):
    url = _map(root, r.get("gebiet"), r["reference"])
    return f'<a href="{escape(url)}">{escape(r["reference"])}</a>' if url else escape(r["reference"])


def _stand_klasse(stand):
    """Farbe des Stand-Chips (nur Darstellung; der Text bleibt der abgeleitete Stand). Nach allris-test @5a54ad2 (#252)."""
    s = (stand or "").lower()
    if s.startswith("entschieden"):
        return "st-ent"
    if "zurückgezogen" in s:
        return "st-zur"
    if s.startswith(("in beratung", "offen")):
        return "st-ber"
    return "st-neu"


def _row(root, r):
    """Eine Vorlage als kompakte Zeile (nach allris-test @5a54ad2, #252; Entscheidung des Auftraggebers 05.12.2026):
    Kopf mit Datum, Drucksache, Art und Stand, darunter der Titel, dann „Original“ und „Mehr“ mit Beratungsfolge und
    Grund. Wuppertal: Die Drucksache führt auf die Karte (kein eigener Link „Karte“)."""
    lb, nb = r.get("letzte_beratung"), r.get("naechste_beratung")
    verlauf = []
    if lb:
        verlauf.append(f'{escape(lb["gremium"] or "")} {_date(lb["date"])}: {escape(lb["result"])}')
    if nb:
        verlauf.append(f'als Nächstes: {escape(nb["gremium"] or "")} am {_date(nb["date"])}')
    links = (f'<a href="{escape(r["web"])}">Original<span class="visually-hidden"> zu {escape(r["reference"])}</span></a>'
             if r.get("web") else "")
    mehr = "".join(f"<p>{v}</p>" for v in verlauf) + f'<p>Grund: {escape(r["grund"])}</p>'
    stand = escape(r["stand"] or "")
    return (f'      <li class="vl"><p class="vl-kopf"><span>{_date(r["date"])}</span>'
            f'<span class="vl-ref">{_ref(root, r)}</span><span>{escape(r["paper_type"] or "")}</span>'
            + (f'<span class="vl-stand {_stand_klasse(r["stand"])}">{stand}</span>' if stand else "")
            + f'</p><p class="vl-titel">{escape(r["name"] or "")}</p>'
            f'<div class="vl-links">{links}<details class="vl-mehr"><summary>Mehr</summary>{mehr}</details></div></li>')


def _tabelle(rows):
    return f"""    <ol class="vliste">
{rows}
    </ol>"""


def _nach_bezirk(root, vorlagen):
    """Vorlagen je Stadtbezirk, jeder Abschnitt eingeklappt; zuletzt mehrere Stadtbezirke und ohne Ortsbezug."""
    gruppen = {}
    for r in vorlagen:
        gruppen.setdefault(r["bezirk"], []).append(r)
    folge = sorted(gruppen, key=lambda b: (b in ("mehrere Stadtbezirke", "ohne Ortsbezug"), b == "ohne Ortsbezug", b))
    teile = [f"    <details>\n      <summary>{escape(b)} ({len(gruppen[b])})</summary>\n"
             + _tabelle("\n".join(_row(root, r) for r in gruppen[b])) + "\n    </details>" for b in folge]
    return "    <p class=\"meta\">Nach Stadtbezirk (aus den Ortsbezügen, abgeleitet).</p>\n" + "\n".join(teile)


def _schritte(t, d, root):
    """Abschnitt zum Weg eines Verfahrens laut Terminplan (nur mit Schritten)."""
    if not d["haushalt_schritte"]:
        return ""
    schritte = "\n".join(f'      <li><strong>{escape(s["titel"])}</strong> ({escape(s["zeit"])}): {escape(s["text"])}</li>'
                         for s in d["haushalt_schritte"])
    tp = d.get("terminplan")
    tp_link = (f'Mitteilungsvorlage {_ref(root, tp)}' + (f' (<a href="{escape(tp["web"])}">Original</a>)' if tp.get("web") else "")
               if tp else f"Mitteilungsvorlage {t.terminplan}")
    return f"""    <h2>{escape(t.schritte_titel)}</h2>
    <p>Zusammengefasst aus der {tp_link} (abgeleitet, keine Zitate). Die Zeitangaben sind geplant; Abweichungen sind möglich.</p>
    <ol>
{schritte}
    </ol>
"""


def _mio(x):
    return f"{x / 1e6:,.1f}".replace(",", " ").replace(".", ",").replace(" ", ".") + " Mio. €" if x is not None else "–"


def _haushalt(d, root=""):
    """Abschnitt „Haushalt im Produktbereich“: Ist und Plan getrennt, nominal, mit Fundstelle."""
    h = d.get("haushalt_betraege")
    if not h:
        return ""
    def zelle(x):
        quelle = x and (x["ausgabe"] if x["ausgabe"].startswith("Jahresabschluss") else f'Haushaltsplan {x["ausgabe"]}')
        return f'{_mio(x["betrag"])} <small>({quelle}, S. {x["seite"]})</small>' if x else "–"
    ja = "Jahresabschluss 2024"
    quellen = ", ".join(f'<a href="{escape(v["dateien"][h["produktbereich"]])}">Teilergebnisplan im Haushaltsplan {escape(a)}</a>'
                        for a, v in sorted(h["ausgaben"].items()) if h["produktbereich"] in v["dateien"] and a != ja)
    if ja in h["ausgaben"]:
        quellen += f', <a href="{escape(h["ausgaben"][ja]["dateien"][h["produktbereich"]])}">Teilergebnisrechnung im {ja}</a>'
    rows = "\n".join(f'        <tr><th scope="row">{j["jahr"]}</th><td>{zelle(j["ist"])}</td><td>{zelle(j["plan"])}</td></tr>'
                     for j in h["jahre"])
    return f"""    <h2 id="haushalt-produktbereich">Haushalt im Produktbereich {escape(h["produktbereich"])} {escape(h["name"])}</h2>
    <p>{escape(h["zeile"])}, in Mio. € ohne Preisbereinigung. Ergebnis heißt tatsächlich angefallen (Ist), Ansatz heißt geplant (Plan); beide weichen oft voneinander ab.</p>
    <table class="haushalt">
      <thead><tr><th scope="col">Jahr</th><th scope="col">Ergebnis (Ist)</th><th scope="col">Ansatz (Plan)</th></tr></thead>
      <tbody>
{rows}
      </tbody>
    </table>
    <p class="meta">Ausgelesen aus den Haushaltsplänen{" und dem Jahresabschluss 2024" if ja in h["ausgaben"] else ""} der Stadt {escape(config.STADT_NAME)} (PDF: {quellen}; Abruf {_date(h["abruf"])}); die Summe aller Produktbereiche trifft je Spalte den Gesamtergebnisplan. Der Produktbereich deckt sich nicht genau mit dem Thema dieser Seite; interne Leistungen und Umgliederungen verschieben Beträge. Die Finanzplanung ab 2027 ist nicht übernommen; der Entwurf des Haushalts 2027/2028 ist noch nicht eingebracht. Zu einzelnen Vorlagen nennt die Seite keine Beträge.</p>
    <p><a href="{root}haushalt/#{"zoom" if haushaltsplan.EBENEN_FREIGEGEBEN else "pb"}-{escape(h["produktbereich"])}">Produktgruppen dieses Bereichs und alle Produktbereiche im Vergleich: Haushalt auf einen Blick</a></p>
"""


HAUSHALT_SPALTEN = ("Ergebnis 2024", "Ansatz 2026", "Ansatz 2027")


def haushalt_wuppertal(t):
    """Ordentliche Aufwendungen (Zeile 17 des Teilergebnisplans) der Produktbereiche eines Themas aus dem Haushaltsplan
    2026/2027, Band 1 (data/haushalt/produktbereiche.tsv, pipeline/haushalt_wuppertal.py), je Spalte mit Seite.
    None ohne Produktbereiche, ohne Zusatzthema „haushalt“ oder ohne Daten (Entscheidung 01.12.2026)."""
    if not t.haushalt_pb or not config.ZUSATZTHEMEN.get("haushalt"):
        return None
    pfad = config.ROOT / "data" / "haushalt" / "produktbereiche.tsv"
    if not pfad.exists():
        return None
    with pfad.open(encoding="utf-8", newline="") as f:
        zeilen = [z for z in csv.DictReader(f, delimiter="\t") if z["zeile"] == "17" and z["produktbereich"] in t.haushalt_pb
                  and z["spalte"] in HAUSHALT_SPALTEN]
    out = []
    for pb in t.haushalt_pb:
        werte = {z["spalte"]: z for z in zeilen if z["produktbereich"] == pb}
        if not werte:
            continue
        name = next(iter(werte.values()))["name"]
        out.append({"pb": pb, "name": name,
                    "werte": {sp: {"betrag": abs(int(werte[sp]["betrag_eur"])), "seite": int(werte[sp]["seite"])}
                              for sp in HAUSHALT_SPALTEN if sp in werte}})
    return out or None


def _haushalt_wuppertal(t, root):
    h = haushalt_wuppertal(t)
    if not h:
        return ""
    zelle = lambda w: f'{_mio(w["betrag"])} <small>(S. {w["seite"]})</small>' if w else "–"
    rows = "\n".join(
        f'        <tr><th scope="row"><a href="{root}haushalt/#pb-{escape(p["pb"])}">{escape(p["pb"])} {escape(p["name"])}</a>'
        f'</th>' + "".join(f"<td>{zelle(p['werte'].get(sp))}</td>" for sp in HAUSHALT_SPALTEN) + "</tr>" for p in h)
    kopf = "".join(f'<th scope="col">{sp}</th>' for sp in HAUSHALT_SPALTEN)
    return f"""    <h2 id="haushalt-produktbereich">Haushalt im Produktbereich</h2>
    <p>Ordentliche Aufwendungen (Zeile 17 des Teilergebnisplans) in Mio. € ohne Preisbereinigung. Ergebnis heißt tatsächlich angefallen, Ansatz heißt geplant.</p>
    <table class="haushalt">
      <thead><tr><th scope="col">Produktbereich</th>{kopf}</tr></thead>
      <tbody>
{rows}
      </tbody>
    </table>
    <p class="meta">Quelle: Stadt Wuppertal, Haushaltsplan 2026/2027, Band 1 (Seite je Wert); Lizenz des Dokuments offen. Der Produktbereich deckt sich nicht genau mit dem Thema dieser Seite. Zu einzelnen Vorlagen nennt die Seite keine Beträge. Alle Produktbereiche: <a href="{root}haushalt/">Haushalt auf einen Blick</a>.</p>
"""


def _haushalt_link(root):
    """Wuppertal: ohne Bonner Haushaltszeilen nur ein Link auf die Haushaltsseite, wenn das Zusatzthema an ist."""
    if not config.ZUSATZTHEMEN.get("haushalt"):
        return ""
    return (f'    <p>Beträge stehen nicht je Vorlage in den Daten des Ratsinformationssystems. Den Haushalt der Stadt nach '
            f'Produktbereichen zeigt die Seite <a href="{root}haushalt/">Haushalt auf einen Blick</a>.</p>\n')


ZAHLWORT = {2: "zwei", 3: "drei", 4: "vier"}


def _ausschuss(d, root):
    """Kasten „Wer berät mit“: Vorsitz und Sitze des Fachausschusses, Fraktion abgeleitet. Mehrere Ausschüsse
    (fachausschuesse) je mit eigener Unterüberschrift unter einer gemeinsamen Überschrift."""
    if d.get("fachausschuesse"):
        alle = d["fachausschuesse"]
        return (f"""    <h2 id="fachausschuss">Wer berät mit</h2>
    <p>Zu diesem Thema beraten {ZAHLWORT.get(len(alle), len(alle))} Fachausschüsse:</p>
""" + "".join(_kasten(a, root, "h3", f"fachausschuss-{escape(a['id'])}", escape(a["name"])) for a in alle))
    a = d.get("fachausschuss")
    if not a:
        return ""
    return _kasten(a, root, "h2", "fachausschuss", f'Wer berät mit: {escape(a["name"])}')


def _kasten(a, root, h, anker, ueberschrift):
    def teile(x):
        return " (" + ", ".join(f'{escape(t["fraktion"])} {t["n"]}' for t in x["aus"]) + ")" if x.get("aus") else ""
    sitze = "\n".join(f'      <li>{escape(x["fraktion"])}: {x["n"]}{teile(x)}</li>' for x in a["sitze"])
    # Rollen der Mitglieder ohne Fraktion, die keine sachkundigen Bürger:innen sind, wie in der Quelle (z. B. im
    # Ausschuss für Chancengerechtigkeit und Integration); nur gezählt, ohne Namen
    darunter = ([f'{a["sachkundig"]} sachkundige Bürger:innen und Einwohner:innen'] if a["sachkundig"] else []) + [
        f'{x["n"]} im Vorsitz oder in der Stellvertretung' if x["rolle"] == "Vorsitz" else f'{x["n"]} mit der Rolle „{escape(x["rolle"])}“'
        for x in a.get("ohne_fraktion_rollen", [])]
    ohne = (f'\n      <li>ohne Angabe einer Fraktion: {a["ohne_fraktion"]}'
            + (f' (darunter {", ".join(darunter)})' if darunter else "") + "</li>"
            if a["ohne_fraktion"] else "")
    vorsitz = "; ".join(f'{escape(v["rolle"])}: {escape(v["name"])}' + (f' ({escape(v["fraktion"])})' if v["fraktion"] else "")
                        for v in a["vorsitz"])
    return f"""    <{h} id="{anker}">{ueberschrift}</{h}>
    <p>{a["mitglieder"]} Mitglieder{f". {vorsitz}" if vorsitz else ""}. Sitze nach Fraktion <span class="meta">(abgeleitet aus der Mitgliedschaft in einer Fraktion; die Quelle nennt nicht, für wen jemand im Ausschuss sitzt)</span>:</p>
    <ul>
{sitze}{ohne}
    </ul>
    <p class="meta">Laufende Mitgliedschaften laut OParl-API der Stadt {escape(config.STADT_NAME)}, Stand {_date(a["stichtag"])}. <a href="{root}?prozesse=gremien&amp;gremium={escape(a["id"])}">Alle Mitglieder mit Namen im Reiter „Prozesse“</a></p>
"""


def body(t, d, root):
    from . import prozessbild
    vg = d.get("vergleich")
    vergleich = f'    <p>{t.vergleich_text.format(ref=_ref(root, vg), n=vg["vorlagen"])}</p>\n' if vg else ""
    sitzungen = "\n".join(
        f'      <li>{_date(m["date"])}{(", " + m["time"] + " Uhr") if m.get("time") else ""}: {escape(m["gremium"])}'
        + (f' (<a href="{escape(m["web"])}">Tagesordnung</a>)' if m.get("web") else "")
        + (f' <small>– Frist für Anträge und Fragen: {_date(m["frist"])}</small>' if (m.get("frist") or "") >= d["heute"]
           else "") + "</li>"
        for m in d["sitzungen"]) or "      <li>Keine Sitzungen eingetragen.</li>"
    straenge = []
    for s in d["straenge"]:
        rows = "\n".join(_row(root, r) for r in s["vorlagen"])
        tabelle = _tabelle(rows) if rows else "    <p>Keine Vorlagen.</p>"
        if rows and any("bezirk" in r for r in s["vorlagen"]):
            tabelle = _nach_bezirk(root, s["vorlagen"])
        elif rows and s.get("eingeklappt"):
            tabelle = (f"    <details>\n      <summary>Alle {len(s['vorlagen'])} Vorlagen anzeigen</summary>\n"
                       f"{tabelle}\n    </details>")
        if s.get("frueher"):
            alt = s["frueher"]
            inhalt_alt = (_nach_bezirk(root, alt) if any("bezirk" in r for r in alt)
                          else _tabelle("\n".join(_row(root, r) for r in alt)))
            tabelle += (f"\n    <details class=\"thema-frueher\">\n      <summary>{escape(t.frueher_text)} "
                        f"({len(alt)})</summary>\n{inhalt_alt}\n    </details>")
        straenge.append(f"""    <h3 id="{s['key']}">{escape(s['titel'])} ({len(s['vorlagen'])})</h3>
    <p class="meta">Regel (abgeleitet): {escape(s['regel'].rstrip('.'))}.</p>
""" + tabelle)
    inhalt = " · ".join(f'<a href="#{s["key"]}">{escape(s["titel"])}</a>' for s in d["straenge"])
    h, a = d.get("haushalt_betraege"), d.get("fachausschuss") or d.get("fachausschuesse")
    hw = None if h else haushalt_wuppertal(t)
    ziele = ([("haushalt-produktbereich", f'Haushalt (Produktbereich {escape(h["produktbereich"])})')] if h else []) \
        + ([("haushalt-produktbereich", "Haushalt")] if hw else []) \
        + ([("fachausschuss", "Wer berät mit")] if a else []) \
        + [("sitzungen", "Nächste Sitzungen"), ("mitwirken", "Mitwirken"), ("vorlagen", "Vorlagen nach Strang")]
    # klebende Navigation (nach allris-test @5a54ad2, #252; 05.12.2026): Stränge mit Zahl, auf breiten Bildschirmen
    # neben dem Text; „Vorlagen nach Strang“ als Trenner vor den Strängen
    weitere_nav = "".join(f'<li class="tn-weitere"><a href="#{k}">{x}</a></li>' for k, x in ziele[:-1])
    strang_nav = ('<li class="tn-trenner" aria-hidden="true">Vorlagen nach Strang</li>'
                  + "".join(f'<li><a href="#{s["key"]}">{escape(s["titel"])} <span>{len(s["vorlagen"])}</span></a></li>'
                            for s in d["straenge"]))
    nicht = "\n".join(f"      <li>{x}</li>" for x in t.nicht_gezeigt)
    # Akkordeon „Begriffe auf dieser Seite“ (Entscheidung 02.11.2026): Vorlagenarten, Stände und Ergebnisse der Seite
    texte = [x for s in d["straenge"] for r in s["vorlagen"] + s.get("frueher", [])
             for x in (r.get("paper_type"), r.get("stand"), (r.get("letzte_beratung") or {}).get("result"))]
    texte += [b.get("result") for p in d.get("punkte") or [] for b in p.get("beratungen") or []]
    begriffe = begriffsseite.akkordeon(texte, root)
    ink, von, bis = t.farben  # Kopf wie die Kachel der Übersicht thema/ (Symbol und Farbverlauf)
    return f"""    <div class="thema-kopf" style="--k-ink:{ink};--k-von:{von};--k-bis:{bis}">
      <div class="kachel-kopf thema-band">{_svg(t.symbol, "kachel-symbol")}<a class="thema-alle" href="{root}{UEBERSICHT}">Alle Themen</a></div>
      <h1>{escape(t.titel)}</h1>
    </div>
    <p class="lead">{escape(t.lead.format(seit=_date(d["meta"]["seit"])))}</p>
    <p class="meta">Die Seite beschreibt Verfahren; sie bewertet keine Entscheidungen. Maßgeblich sind die Originale im Ratsinformationssystem.</p>
    <nav class="thema-sprung thema-nav" aria-labelledby="sprung-h"><h2 id="sprung-h">Auf dieser Seite</h2>
      <p class="tn-filter" hidden><label for="tn-suche">Vorlagen filtern</label><input id="tn-suche" type="search" placeholder="Titel oder Drucksache" autocomplete="off"><span class="tn-treffer" aria-live="polite"></span></p>
      <ul class="tn-straenge">{weitere_nav}{strang_nav}</ul></nav>
{prozessbild.abschnitt(t, d, root)}
{_schritte(t, d, root)}{_haushalt(d, root) or _haushalt_wuppertal(t, root) or _haushalt_link(root)}{vergleich}{_ausschuss(d, root)}    <h2 id="sitzungen">Nächste Sitzungen</h2>
    <p>Sitzungen sind in der Regel öffentlich. Die Tagesordnung erscheint etwa zwei Wochen vorher.{" Die Frist (" + str(FRIST_TAGE) + " Tage vorher, GeschO §§ 26, 27) ist berechnet." if FRIST_TAGE else " " + TERMINE_LUECKE + f' Alle Termine im <a href="{RIS}">Ratsinformationssystem der Stadt</a>.'}</p>
    <ul>
{sitzungen}
    </ul>
    <h2 id="mitwirken">Mitwirken</h2>
    <ul>
      <li><strong>Sitzungen besuchen:</strong> Rat und Ausschüsse tagen in der Regel öffentlich (§ 48 GO NRW).</li>
      <li><strong>Einwohnerfragestunde:</strong> Einwohnerinnen und Einwohner können in Sitzungen Fragen stellen; Einzelheiten regelt die Geschäftsordnung.</li>
      <li><strong>Anregungen und Beschwerden (§ 24 GO NRW):</strong> Jede Person kann sich schriftlich mit Anregungen oder Beschwerden an den Rat wenden; in Wuppertal behandelt sie der Hauptausschuss (Hauptsatzung).</li>
      <li><a href="{root}?mitmachen=1">Alle Wege{", Fristen" if FRIST_TAGE else ""} und Sitzungen je Stadtbezirk auf der Karte</a></li>
    </ul>
    <h2 id="vorlagen">Vorlagen nach Strang</h2>
    <p class="vl-inhalt">{inhalt}</p>
    <p class="meta">Jede Vorlage steht in höchstens einem Strang. Die Zuordnung folgt festen Regeln (Amt, Gremium, Wörter im Titel, Drucksachennummer); der Grund steht je Vorlage dabei. {t.pruefung_text} Der Stand ist aus der Beratungsfolge abgeleitet, Ergebnisse stehen wörtlich wie in der Quelle.</p>
{chr(10).join(straenge)}
{begriffe}    <h2>Was diese Seite nicht zeigt</h2>
    <ul>
{nicht}
    </ul>
    <p class="meta">{escape(QUELLE_TEXT)}. Die Daten als JSON: <a href="{root}{PFAD}/{t.key}.json">{t.key}.json</a>.</p>"""


def write(t, site, site_url, page):
    """Schreibt die Themenseite nach site; gibt die Pfade relativ zu site_url zurück (für die Sitemap)."""
    src = site / PFAD / f"{t.key}.json"
    if not src.exists():
        return []
    d = json.loads(src.read_text(encoding="utf-8"))
    n = sum(len(s["vorlagen"]) for s in d["straenge"])
    out = site / t.pfad / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    titel = f"{t.titel} – {config.SEITENNAME}"
    text = t.seo_text.format(n=n)
    head = ""
    png = site / PFAD / f"{t.key}-zeitleiste.png"
    if png.exists():  # Vorschaubild beim Teilen: die Zeitleiste
        bild = f"{site_url}{PFAD}/{t.key}-zeitleiste.png"
        head = "".join(f'\n  <meta property="{k}" content="{escape(v)}">' for k, v in (
            ("og:type", "article"), ("og:site_name", config.SEITENNAME), ("og:locale", "de_DE"), ("og:title", titel),
            ("og:description", text), ("og:url", site_url + t.pfad), ("og:image", bild),
            ("og:image:alt", t.bild_titel)))
        head += '\n  <meta name="twitter:card" content="summary_large_image">'
    root = "../" * t.pfad.rstrip("/").count("/") + "../"
    # Feed-Erkennung: Feed der Themenseite (der Feed über die ganze Stadt kommt aus dem Seitenrahmen)
    head += (f'\n  <link rel="alternate" type="application/atom+xml" title="{escape(config.SEITENNAME + " – " + t.titel)}" '
             f'href="{root}{PFAD}/{t.key}.xml">')
    out.write_text(page(site_url, t.pfad, titel, text, body(t, d, root), root, head), encoding="utf-8")
    for alt in t.alte_pfade:  # geteilte Links auf die frühere Adresse führen weiter
        ziel = site / alt / "index.html"
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(weiterleitung(t, site_url), encoding="utf-8")
    print(f"Themenseite {t.titel}: {n} Vorlagen")
    return [t.pfad]


def weiterleitung(t, site_url):
    """Seite unter einer früheren Adresse der Themenseite: leitet sofort weiter, nicht für Suchmaschinen."""
    neu = escape(site_url + t.pfad)
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(t.titel)} – {escape(config.SEITENNAME)}</title>
  <meta name="robots" content="noindex">
  <link rel="canonical" href="{neu}">
  <meta http-equiv="refresh" content="0; url={neu}">
</head>
<body>
  <p>Diese Seite heißt jetzt <a href="{neu}">{escape(t.titel)}</a>.</p>
</body>
</html>
"""


UEBERSICHT = "thema/"


HAND = ('<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12M11 11V4.5a1.5 1.5 0 0 1 3 0V12M14 11.5V6a1.5 1.5 0 0 1 3 0v8a7 7 0 '
        '0 1-7 7h-.5a6 6 0 0 1-5.1-2.8L3.3 15a1.5 1.5 0 0 1 2.4-1.8L8 15.5"/>')
WOCHENTAG = ("Mo.", "Di.", "Mi.", "Do.", "Fr.", "Sa.", "So.")


def _svg(inhalt, klasse):
    return (f'<svg class="{klasse}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{inhalt}</svg>')


def _kachel(t, d):
    """Kachel der Übersicht: Symbol und Farbverlauf, Zahl der Vorlagen, Stränge mit Zahl, nächste Sitzung des
    Fachausschusses (erstes Gremium in t.sitzungen) mit Frist; Hinweis auf den Abschnitt „Haushalt“ der Seite."""
    n = sum(len(s["vorlagen"]) for s in d["straenge"])
    ink, von, bis = t.farben
    straenge = "".join(f'<li>{escape(s["titel"])} <span class="kachel-n">{len(s["vorlagen"])}</span></li>'
                       for s in d["straenge"])
    heute = d.get("heute") or ""
    sitzung = next((m for m in d.get("sitzungen") or [] if m.get("gremium") == t.sitzungen[0]
                    and (m.get("date") or "") >= heute), None)
    if sitzung:
        tag = WOCHENTAG[date.fromisoformat(sitzung["date"]).weekday()]
        frist = (f' · Anregungen bis {_date(sitzung["frist"])}' if sitzung.get("frist")
                 and sitzung["frist"] >= heute else "")  # abgelaufene oder fehlende Fristen nicht zeigen
        termin = (f'<p class="kachel-sitzung">{_svg(HAND, "kachel-hand")}<span>Nächste Sitzung: {escape(t.sitzungen[0])}, '
                  f'<time datetime="{sitzung["date"]}">{tag} {_date(sitzung["date"])}</time>{frist}</span></p>')
    else:
        termin = f'<p class="kachel-sitzung kachel-leise">{_svg(HAND, "kachel-hand")}<span>Noch keine Sitzung des ' \
                 f'{escape(t.sitzungen[0])} angekündigt</span></p>'
    h = d.get("haushalt_betraege")
    haushalt = (f'          <p class="kachel-haushalt">Mit Haushalt im Produktbereich {escape(h["produktbereich"])} '
                f'{escape(h["name"])}</p>\n' if h else "")
    return (f'      <li class="kachel" style="--k-ink:{ink};--k-von:{von};--k-bis:{bis}">\n'
            f'        <div class="kachel-kopf">{_svg(t.symbol, "kachel-symbol")}</div>\n'
            f'        <div class="kachel-inhalt">\n'
            f'          <h2><a href="../{t.pfad}">{escape(t.titel)}</a></h2>\n'
            f'          <p class="kachel-zahl"><strong>{n}</strong> Vorlagen in {len(d["straenge"])} Strängen</p>\n'
            f'          <ul class="kachel-straenge" aria-label="Stränge">{straenge}</ul>\n'
            + haushalt
            + f'          {termin}\n'
            f'        </div>\n'
            f'      </li>')


def uebersicht(themen, site, site_url, page):
    """Übersicht thema/ über die geschriebenen Themenseiten als Kacheln (Symbol, Farbe, Zahlen, Stränge, nächste
    Sitzung); gibt den Pfad für die Sitemap zurück, ohne Themenseiten keinen."""
    kacheln, refs, stand = [], set(), ""
    for t in themen:
        src = site / PFAD / f"{t.key}.json"
        if not (site / t.pfad / "index.html").exists() or not src.exists():
            continue
        d = json.loads(src.read_text(encoding="utf-8"))
        kacheln.append(_kachel(t, d))
        refs |= {r["reference"] for s in d["straenge"] for r in s["vorlagen"]}
        stand = max(stand, d.get("heute") or "")
    if not kacheln:
        return []
    body = f"""    <div class="themen-kopf">
    <h1>Themen</h1>
    <p class="lead">Themenseiten ordnen Vorlagen aus dem Ratsinformationssystem der Stadt {escape(config.STADT_NAME)} nach Strängen und zeigen, wo ein Verfahren steht, was entschieden ist und wo man sich einbringen kann.</p>
    <ul class="themen-zahlen" aria-label="Auf einen Blick">
      <li><strong>{len(refs)}</strong> Vorlagen seit Beginn der Wahlperiode</li>
      <li><strong>{len(kacheln)}</strong> Themen</li>
      <li>Stand <strong>{_date(stand)}</strong></li>
    </ul>
    <p class="meta">Die Zuordnung ist abgeleitet: feste Regeln je Thema, je Vorlage mit Grund, an einer Stichprobe von Hand geprüft. Eine Vorlage kann auf mehreren Themenseiten stehen. Maßgeblich sind die Originale im Ratsinformationssystem.</p>
    </div>
    <ul class="kacheln">
{chr(10).join(kacheln)}
    </ul>
    <p><a href="../">Zur Karte</a></p>"""
    out = site / UEBERSICHT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(site_url, UEBERSICHT, f"Themen – {config.SEITENNAME}",
                        f"Themenseiten des {config.SEITENNAME}: Vorlagen und Verfahren je Thema mit Prozessbild, Sitzungen "
                        "und Wegen zum Mitwirken.", body, "../"), encoding="utf-8")
    return [UEBERSICHT]


# --- Stichprobe zur Prüfung von Hand --------------------------------------------------------------------

def entwurf(t, db_path=None):
    """Daten eines Themas direkt aus der Datenbank (für den Prüfbogen eines Themas, das noch nicht in ALLE steht
    und deshalb nicht exportiert wird; ohne Gebiete und Sitzungen)."""
    from .export import _paper_detail
    db = sqlite3.connect(db_path or config.DB)
    db.row_factory = sqlite3.Row
    cache = {pid: _paper_detail(db, pid) for (pid,) in db.execute("SELECT id FROM paper WHERE date >= ?",
                                                                    (t.frueher_ab or t.seit,))}
    for r in t.regeln:  # Stammnummern gelten auch vor Beginn des Zeitraums
        if r.stammnummer:
            for (pid,) in db.execute("SELECT id FROM paper WHERE reference = ? OR reference LIKE ? OR reference LIKE ?",
                                     (r.stammnummer, f"{r.stammnummer}-%", f"{r.stammnummer} %")):
                cache.setdefault(pid, _paper_detail(db, pid))
    db.close()
    return daten(t, cache, {}, [], date.today().isoformat(), {})


def stichprobe(t, src=None, out=None, seed=2026, db_path=None, ohne_refs=frozenset(), d=None, spalten_zusatz=()):
    """Prüfbogen: je Strang einige zugeordnete Vorlagen (passt die Zuordnung?) und nicht zugeordnete Vorlagen mit
    passenden Wörtern im Titel (fehlen sie?). Wird nur einmal gezogen; eine vorhandene Datei bleibt unverändert.
    - ohne_refs: Vorlagen, die nicht gezogen werden (z. B. schon geprüfte, für eine unabhängige zweite Stichprobe)
    - d: Daten der Seite (sonst aus `src` oder `entwurf`); spalten_zusatz: weitere leere Spalten am Ende"""
    out = out or t.stichprobe_pfad
    if out.exists():
        print(f"Stichprobe vorhanden, unverändert: {out}")
        return
    if d is None:
        src = src or config.EXPORT / config.STADT / "dossiers" / f"{t.key}.json"
        d = json.loads(src.read_text(encoding="utf-8")) if src.exists() else entwurf(t, db_path)
    rnd = random.Random(seed)
    rows = []
    for s in d["straenge"]:
        kandidaten = [r for r in s["vorlagen"] if r["reference"] not in ohne_refs]
        for r in rnd.sample(kandidaten, min(t.stichprobe_je_strang.get(s["key"], 0), len(kandidaten))):
            rows.append([r["reference"], r["date"], r["paper_type"], r["name"], r["web"] or "", s["titel"], r["grund"]])
    drin = {r["reference"] for s in d["straenge"] for r in s["vorlagen"]}
    db = sqlite3.connect(db_path or config.DB)
    m = maske.aus_db(db)
    ohne = [list(r) for r in db.execute("SELECT reference, date, paper_type, name, web FROM paper WHERE date >= ? "
                                        "ORDER BY reference", (t.seit,))
            if t.kandidat and r[0] not in drin and r[0] not in ohne_refs and t.kandidat.search(r[3] or "")
            and not (t.ausschluss and t.ausschluss.search(r[3] or ""))]  # Ausgeschlossenes ist entschieden
    je_verfahren = {}  # eine Vorlage je Verfahren (Stammnummer), damit die Gegenprobe breiter streut
    for r in ohne:
        je_verfahren.setdefault(_stamm(r[0]), r)
    for r in rnd.sample(sorted(je_verfahren.values()), min(t.stichprobe_ohne, len(je_verfahren))):
        r[3] = m(r[3], r[0])
        rows.append([*r[:4], r[4] or "", "nicht zugeordnet", f"Titel: „{_wort(t.kandidat.search(r[3]))}“ (Gegenprobe)"])
    db.close()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["nr", "drucksache", "datum", "vorlagenart", "titel", "link", "strang (laut Regel)", "grund",
                    "urteil (passend/teilweise/unpassend; bei „nicht zugeordnet“: fehlt/richtig ausgelassen)",
                    "richtiger strang (falls abweichend)", "anmerkung", *spalten_zusatz])
        for i, r in enumerate(rows, 1):
            w.writerow([i, *r, "", "", "", *("" for _ in spalten_zusatz)])
    print(f"Stichprobe {t.titel}: {len(rows)} Vorlagen ({len(je_verfahren)} Verfahren ohne Zuordnung) → {out}")
