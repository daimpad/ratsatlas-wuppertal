"""Themen und Parteien je Vorlage (abgeleitet, mit Fundstelle).

Themen: zehn übergeordnete Themen aus drei Hinweisen, jeweils mit Methode, Fundstelle und Konfidenz:
- Amt: federführendes oder fachlich zuständiges Amt (Amtsnummer bzw. Name) – „mittel“
- Gremium: beratender Fachausschuss oder Beirat (ohne Rat, Hauptausschuss, Bezirksvertretungen) – „mittel“
- Stichwort im Titel – „niedrig“
Parteien: aus den abgeleiteten Einreichenden; Bezirksfraktionen zählen zu ihrer Partei, Koalitions- und
interfraktionelle Anträge bleiben eigene Kategorien (die Quelle nennt die beteiligten Fraktionen nicht)."""
import csv
import re
from pathlib import Path

from . import config

THEMES = [
    ("verkehr", "Verkehr und Mobilität"),
    ("bauen", "Bauen und Stadtentwicklung"),
    ("umwelt", "Umwelt, Grün und Klima"),
    ("bildung", "Schule und Bildung"),
    ("kinder", "Kinder, Jugend und Familie"),
    ("soziales", "Soziales, Wohnen und Gesundheit"),
    ("kultur", "Kultur und Sport"),
    ("wirtschaft", "Wirtschaft und Finanzen"),
    ("sicherheit", "Sicherheit und Ordnung"),
    ("beteiligung", "Beteiligung, Integration und Internationales"),
]
RANK = {"mittel": 2, "niedrig": 1}

# Ämter und Gremien → Thema für Wuppertal: Tabelle pipeline/themen_wuppertal.tsv (Spalten art, name, thema, grund,
# annahme; Entscheidung 30.11.2026, CLAUDE.md 9), je Eintrag mit Begründung; leeres Thema = bewusst ohne Thema
# (Querschnitt, Rat, Hauptausschuss, Finanzausschuss). Ämter aus explore/ergebnisse/aemter.tsv (alle 95 mit Präfix at),
# Gremien mit Beratungen ab 2020. Abgleich über den vollständigen Namen; unbekannte Ämter ergeben kein Thema,
# unbekannte Gremien gehen an die Muster in GREMIUM. Abweichung von Bonn: dort Amtsnummern (zwei Ziffern) in AMT;
# die Bonner Tabelle las Wuppertaler Bezeichnungen als Bonner Nummern (Lauf 25.11.2026: 1.222 Federführungen falsch).
TABELLE = Path(__file__).with_name("themen_wuppertal.tsv")
# Schalter: Die Wuppertaler Tabelle und die Wuppertaler Stichwörter wirken erst nach der Prüfung von Hand (Prüfbogen
# inventur/themen_pruefbogen.tsv; Entscheidung 30.11.2026: sichtbar erst nach Prüfung). Ohne Schalter: keine Ämter,
# Gremien und Stichwörter wie bisher. explore/themen_pruefbogen.py und die Tests setzen WUPPERTAL selbst.
WUPPERTAL = config.THEMEN_WUPPERTAL


def _tabelle(art):
    with open(TABELLE, encoding="utf-8", newline="") as f:
        return {z["name"]: (z["thema"] or None) for z in csv.DictReader(f, delimiter="\t") if z["art"] == art}


AMT_TABELLE = _tabelle("amt")
GREMIUM_TABELLE = _tabelle("gremium")
# Bonner Schnittstellen bleiben leer (gemeinsamer Kern): Amtsnummern, Namensmuster, Abteilungen
AMT = {}
AMT_NAME = []
AMT_UNIT = {}

# Gremium (Name) → Thema; Reihenfolge zählt („Soziales, … Wohnen“ vor „Wohnen, Planung“).
# Sonderfälle in GREMIUM_SPECIAL werden vorher geprüft.
GREMIUM = [
    (r"Soziales|Senioren", "soziales"),
    (r"Mobilität|Verkehr", "verkehr"),
    (r"Planung|Planen|Bauen|Wohnen", "bauen"),
    (r"Umwelt|Klima|Baumkommission|Naturschutz", "umwelt"),
    (r"Schul", "bildung"),
    (r"Kinder|Jugend", "kinder"),
    (r"Sport|Kultur", "kultur"),
    (r"Finanzen|Wirtschaft|Liegenschaften|Rechnungsprüfung", "wirtschaft"),
    (r"Sicherheit|Ordnung|Katastrophenschutz", "sicherheit"),
    (r"Beteiligung der Bürger|Bürgerbeteiligung|Integration|Chancengerechtigkeit|Internationales|Europa", "beteiligung"),
]
# Namen, die sonst falsch zugeordnet würden. Die Bonner Einträge (Betriebsausschuss SGB, Bau- und Vergabeausschuss,
# Denkmal, Beethovenhalle) sind entfernt wie in ratsatlas-koeln @d609111. TODO Messstufe 3/4: Wuppertaler Ausschüsse
# mit irreführendem Namen (aus organizations/gr)
GREMIUM_SPECIAL = []
NO_THEME_GREMIEN = re.compile(r"^(Rat|Hauptausschuss|Bezirksvertretung)\b")

# Stichworte im Titel (Kleinschreibung); Wortanfänge, damit z. B. „Baumaßnahme“ nicht als „Baum“ gilt. Abweichung
# von Bonn und Köln: „beethoven“ (Bonner Bezug) aus „kultur“ gestrichen
KEYWORDS = {
    "verkehr": r"radweg|radverkehr|fahrrad|\bparken|parkpl[aä]tz|parkraum|anwohnerpark|haltestelle|\bbus(se|linie|spur)?\b|"
               r"ampel|tempo ?30|\bverkehr|verkehrs|straßenbahn|stadtbahn|öpnv|kreuzung|gehweg|fußweg|zebrastreifen|"
               r"querungshilfe|carsharing|scooter|mobilität|einbahnstraße|umweltspur|sonderspur|fahrspur|ladezone|lieferzone",
    "bauen": r"bebauungsplan|flächennutzungsplan|bauvorhaben|neubau|wohnungsbau|bauleitpl|denkmal|städtebau|"
             r"quartiersentwicklung|baugenehmigung|bauantrag",
    "umwelt": r"\bbäume\b|\bbaum\b|baumfäll|baumschutz|baumpflanz|straßenbäume|klima|umwelt(?!spur)|naturschutz|grünfläche|"
              r"grünanlage|biotop|lärm|abfall|\bmüll|luftqualität|hochwasser|insekt|blühwiese|begrünung",
    "bildung": r"schule|gymnasium|\bogs\b|schulhof|schulweg|bildung",
    "kinder": r"\bkita|kindertages|spielplatz|jugend|\bkinder",
    "soziales": r"senior|obdach|wohnungslos|\bsozial|pflege|armut|gesundheit|geflüchtet|flüchtling|wohngeld|"
                r"bezahlbare[nr]? wohn|barriere",
    "kultur": r"kultur|museum|theater|\boper\b|\bsport|schwimm|hallenbad|freibad|bibliothek|bücherei",
    "wirtschaft": r"haushalt|gebühr|steuer|wirtschaft|finanz|\bvergabe",
    "sicherheit": r"feuerwehr|ordnungsdienst|(?<!verkehrs)sicherheit|kriminal|rettungs|katastroph|videoüberwach",
    "beteiligung": r"bürgerbeteiligung|beteiligungsverfahren|integration|migration|partnerstadt|städtepartner|"
                   r"internationa|ehrenamt|einwohnerfrage",
}
# Wuppertaler Ergänzungen und Berichtigungen (30.11.2026), nur mit WUPPERTAL: „Tempo-30“ mit Bindestrich; Schwebebahn,
# Bahntrassen-Radwege, Seilbahn, Radabstellanlagen, Fahrpläne, Markierungen, „autofrei“, Autobahn, P+R; Döppersberg und
# Bundesgartenschau; Pina Bausch Zentrum; Löschwasser und Hydranten
# Nach der Prüfung (01.12.2026, inventur/themen_pruefbogen.tsv und themen_verkehr_pruefbogen.tsv, Auswahl des
# Auftraggebers): Trassen (Langerfeldtrasse u. a.), Radfreigabe, Bürgersteig, Schulweg auch als Verkehr,
# Fußgängerbrücke, Parkregelung, Parkverbot, Bewohnerparken; GFG-Mittel und Schlüsselzuweisungen; Veranstaltungen;
# Inklusion
# Nach der zweiten Stichprobe (02.12.2026, inventur/themen_<thema>_pruefbogen_2.tsv): Halteverbot, Anlehnbügel, Radring,
# Einfriedung, Nachhaltigkeitsstrategie, Stadtbad, Unternehmensnachfolge und -netzwerk, Krisen…; APH, Bürgerbudget,
# Jugendbudget und Vorhabenkarte (sonst nur über Stellen, die kein Thema allein vergeben); enger: „Veranstaltung“ nicht
# als Netzwerk-, Info- oder Diskussionsveranstaltung, Veranstaltungsreihe oder „Bericht zur Veranstaltung“, „finanz“
# nicht in „Ausbildungsfinanzierung…“,
# „Verbotszone“ nicht beim Halteverbot
KEYWORDS_WUPPERTAL = {
    "verkehr": KEYWORDS["verkehr"].replace("tempo ?30", "tempo[ -]?30") +
               r"|schwebebahn|nordbahntrasse|bahntrasse|seilbahn|radabstell|abstellanlage|fahrplan|markierung|autofrei|"
               r"autobahn|p\+r\b|park ?(?:and|&|\+) ?ride|\w*trasse\b|radfreigabe|bürgersteig|gehsteig|schulweg|"
               r"fußgängerbrücke|parkregelung|parkverbot|bewohnerpark|halteverbot|anlehnbügel|radring",
    "bauen": KEYWORDS["bauen"] + r"|döppersberg|bundesgartenschau|\bbuga\b|wohnraum|zweckentfremd|mietspiegel|"
                                 r"quartiersmittelpunkt|flaniermeile|einfriedung",
    "umwelt": KEYWORDS["umwelt"] + r"|trinkwasserbrunnen|trinkbrunnen|begrün|hitze|starkregen|entsiegel|nachhaltigkeitsstrategie",
    "kultur": KEYWORDS["kultur"] + r"|pina bausch|(?<!netzwerk)(?<!info)(?<!diskussions)(?<!bericht zur )veranstaltung(?!sreihe)|bühnen|"
                                   r"orchester|konzert|bäder|freibäd|hallenbäd|stadtbad|"
                                   r"(?<!tran)sport",
    "wirtschaft": KEYWORDS["wirtschaft"].replace("|finanz|", r"|(?<!ausbildungs)finanz|") + r"|\bgfg\b|schlüsselzuweisung|grundstück|liegenschaft|gewerbefläche|"
                                           r"gewerbegebiet|arbeitsmarkt|sparkasse|unternehmensnachfolge|"
                                           r"unternehmensnetzwerk",
    "soziales": KEYWORDS["soziales"] + r"|inklusion|sozialdienst|\baph\b",
    "sicherheit": KEYWORDS["sicherheit"] + r"|löschwasser|hydrant|feuerwerk|(?<!halte)verbotszone|krisensituation|"
                                           r"krisenvorsorge|krisenstab|krisenmanagement",
    "beteiligung": KEYWORDS["beteiligung"].replace("internationa", r"internationa(?!le[rn]? (?:tag|frauentag|gedenktag))")
                   + r"|sprachförder|sprachkurs|ausländerbehörde|bürger(?:\*innen)?budget|jugendbudget|"
                     r"vorhabenkarte",
}
# Fehltreffer nach der Prüfung der neun weiteren Themenseiten (01.12.2026): die Straße „Katernberger Schulweg“, „Bildung
# des Planungsbeirates“ (Bildung als Einrichtung eines Gremiums)
for _k in ("verkehr", "bildung"):
    KEYWORDS_WUPPERTAL[_k] = KEYWORDS_WUPPERTAL.get(_k, KEYWORDS[_k]).replace("schulweg", "(?<!katernberger )schulweg")
KEYWORDS_WUPPERTAL["bildung"] = KEYWORDS_WUPPERTAL["bildung"].replace(
    "|bildung", r"|bildung(?! (?:des|der|eines|einer|von) )")
# Fehltreffer (Prüfung 01.12.2026), nur mit WUPPERTAL:
# - Formalia der Gremien (Schriftführung, Besetzung, Sitzungstermine): kein Thema über das beratende Gremium
# (erweitert nach der Prüfung der neun weiteren Themenseiten, 01.12.2026: Verpflichtung, Abberufung und Bestellung,
# Neubesetzung, Wahl von Vertretungen, sachkundige Bürgerinnen und Bürger, Delegierte und Prüfer, „Bildung des …beirates“;
# zweite Stichprobe, 02.12.2026: Umbesetzung, Neuberufung, Benennung eines Prüfers, Bestellung von Beiratsmitgliedern,
# Gültigkeit der Wahl)
FORMALIA = re.compile(r"schriftführ|sitzungstermin|sitzungskalender|besetzung (?:des|der|von) |(?:neu|nach)besetzung|"
                      r"(?:um|neu)besetzung|neuberufung|gültigkeit der wahl|"
                      r"gremienbesetzung|besetzung (?:beirat|ausschuss)|verpflichtung (?:von|der) mitglied|abberufung|"
                      r"wahl (?:einer|eines|eine/|des/der)|sachkundige|(?:be)?nn?ennung (?:eine[sr]|von|der|des) (?:stv\.? )?"
                      r"(?:sachkundig|stellvertret|vertret|mitglied|prüfer)|bestellung (?:der|von|des|eines|einer) (?:delegierten|"
                      r"vertreter|wirtschaftsprüfer|abschlussprüfer|\w*mitglied)|bildung (?:des|der|eines|einer) \w*(?:beirat|"
                      r"ausschuss|kommission)")
# Querschnittsvorlagen (Entscheidung 01.12.2026): berät eine Vorlage in mindestens so vielen Fachausschüssen (mit
# Thema), vergibt das Gremium kein Thema (z. B. Haushaltssicherungskonzept); Amt und Stichwort bleiben
QUERSCHNITT_AUSSCHUESSE = 4
# Stellen und Gremien, die ein Thema nicht allein vergeben (zweite Stichprobe, Auswahl des Auftraggebers 02.12.2026): der
# gemeinsame Betriebsausschuss der Altenheime und der Kinder- und Jugendwohngruppen (Soziales traf auch KIJU-Vorlagen
# und Grundstücke) und die Stelle Bürgerbeteiligung (Federführung auch fachfremder Vorlagen). Ihr Thema zählt nur, wenn
# ein weiterer Hinweis (Amt, Gremium oder Stichwort) dasselbe Thema ergibt.
NUR_MIT_WEITEREM_HINWEIS = frozenset({"Betriebsausschuss APH und KIJU", "001.11 Bürgerbeteiligung und Bürgerengagement"})
# Der Ausschuss für Ordnung, Bürgerservice und Digitalisierung vergibt „Sicherheit und Ordnung“ nicht bei Vorlagen zu
# Digitalisierung, IT und Bürgerservice (dritte Stichprobe, Auswahl des Auftraggebers 08.12.2026: Glasfaser,
# Smart-City-App). Enger als NUR_MIT_WEITEREM_HINWEIS, weil der Ausschuss sonst überwiegend Ordnungsthemen ohne
# eigenes Stichwort berät (Betteln, Alkoholverbot, Diebstähle); der Betriebsausschuss Gebäudemanagement bleibt, weil
# er fast nur Bauvorhaben berät (Messung 08.12.2026: 170 Vorlagen hätten Bauen verloren)
ORDNUNGSAUSSCHUSS = "Ausschuss für öffentliche Ordnung, Bürgerservice und Digitalisierung & Betriebsausschuss ESW"
DIGITAL_BUERGERSERVICE = re.compile(r"digitalisierung|software|glasfaser|smart|\bki\b|urban\.ki|\bsap\b|\bit-|"
                                    r"einwohnermeldeamt|straßenverkehrsamt|bürgerservice|bürgerbüro|k4k|abstimmung")
# Barrierefreiheit an Haltestellen, Kreuzungen und Bordsteinen gehört zu Verkehr, nicht zu Soziales (Prüfung 01.12.2026)
BARRIEREFREI_VERKEHR = re.compile(r"haltestelle|kreuzung|bordstein|querung|ampel|gehweg")
# - Wörter, die nur einen Ort benennen („am Wilhelm-Dörpfeld-Gymnasium“, „im Bereich von Ampelkreuzungen“): zählen
#   nicht als Stichwort, wenn das ganze Wort (auch zusammengesetzt) hinter einer Ortsangabe steht
ORTSWORT = re.compile(r"gymnasium|ampel|kreuzung")
ORT_DAVOR = re.compile(r"\b(?:am|an der|an den|im bereich (?:von|der)|in höhe|nahe)\s+(?:[\w.]+\s+){0,2}$")
# - Bebauungs- und Flächennutzungspläne erhalten Verkehr nicht über ein Wort im Titel
PLAN = re.compile(r"bebauungsplan|flächennutzungsplan")
# Bürgeranträge und Bürgeranregungen nach § 24 GO NRW: zusätzlich „Beteiligung“ (Entscheidung 01.12.2026). Enger als
# maske.EINWOHNER_TITEL, das auch „Einwohnermeldeamt“ und jede „Anregung“ trifft
# Fehltreffer über Stichwörter nach der dritten Stichprobe (Auswahl des Auftraggebers 08.12.2026), nur mit WUPPERTAL:
# - „Pflege“ von Dingen (Pflege des Platzes, Grünpflege, Denkmalpflege) ist keine Pflege von Menschen
PFLEGE_SACHE = re.compile(r"(?:grün|baum|denkmal|landschafts|brauchtums|straßen|park|beet|biotop)pflege|"
                          r"pflege (?:des|der|von|und unterhaltung)\b")
# - Veranstaltungen gegen Sexismus, Rassismus oder Diskriminierung sind kein Thema Kultur
VERANSTALTUNG_ANLASS = re.compile(r"sexismus|rassismus|diskriminierung|gleichstellung")
# - Verwaltungsorganisation (Beigeordnete, Dezernate, Geschäftsverteilung): die Namen der Geschäftsbereiche („für
#   Kultur und Sport sowie Sicherheit und Ordnung“) ergeben kein Thema
VERWALTUNGSORGANISATION = re.compile(r"beigeordnete|dezernat|geschäftsverteilung")
PARAGRAPH_24 = re.compile(r"§ ?24 go|bürgerantrag|bürgeranregung|anregungen? und beschwerden?")
KEYWORD_RX = {k: re.compile(v) for k, v in KEYWORDS.items()}
KEYWORD_RX_WUPPERTAL = {k: re.compile(KEYWORDS_WUPPERTAL.get(k, v)) for k, v in KEYWORDS.items()}


def _amt_theme(label, name=None):
    if WUPPERTAL:
        for n in (name, label):
            if n in AMT_TABELLE:
                return AMT_TABELLE[n]
    unit = re.match(r"(\d\d-\d)", name or "")
    if unit and unit.group(1) in AMT_UNIT:
        return AMT_UNIT[unit.group(1)]
    m = re.match(r"(\d\d)", label or "")
    if m and m.group(1) in AMT:
        return AMT[m.group(1)]
    return next((t for rx, t in AMT_NAME if rx.search(label or "")), None)


def _gremium_theme(name):
    if not name or NO_THEME_GREMIEN.match(name):
        return None
    if WUPPERTAL and name in GREMIUM_TABELLE:
        return GREMIUM_TABELLE[name]
    for rx, t in GREMIUM_SPECIAL:
        if re.search(rx, name):
            return t
    return next((t for rx, t in GREMIUM if re.search(rx, name)), None)


def _nur_ort(title, m, thema):
    """Stichworttreffer, der nur einen Ort benennt (ORTSWORT nach Bindestrich oder Ortsangabe) oder ein Verkehrswort im
    Titel eines Bebauungs- oder Flächennutzungsplans (Prüfung 01.12.2026)."""
    if thema == "verkehr" and PLAN.search(title):
        return True
    if VERWALTUNGSORGANISATION.search(title):
        return True
    if thema == "soziales" and m.group(0) == "pflege" and PFLEGE_SACHE.search(title):
        return True
    if thema == "kultur" and m.group(0) == "veranstaltung" and VERANSTALTUNG_ANLASS.search(title):
        return True
    if thema == "soziales" and m.group(0).startswith("barriere") and BARRIEREFREI_VERKEHR.search(title):
        return True
    # „Sicherheit“ in einem Titel über Verkehr („Sicherheit auf unseren Straßen – … Verkehrssituation“; zweite
    # Stichprobe 02.12.2026) ist Verkehrssicherheit, kein Thema Sicherheit und Ordnung
    if thema == "sicherheit" and m.group(0) == "sicherheit" and KEYWORD_RX_WUPPERTAL["verkehr"].search(title):
        return True
    anfang = max(title.rfind(" ", 0, m.start()) + 1, 0)          # Anfang des ganzen Worts („ampelkreuzungen“)
    ende = title.find(" ", m.end())
    wort = title[anfang:None if ende < 0 else ende]
    return bool(ORTSWORT.search(wort) and ORT_DAVOR.search(title[:anfang]))


def themes(p):
    """Themen einer exportierten Vorlage: [{theme, method, evidence, confidence}], je Thema der stärkste Hinweis."""
    hints = []
    for r in p["responsibility"]:
        t = _amt_theme(r.get("label"), r.get("name"))
        if t:
            unit = (r.get("name") or "")[:4] in AMT_UNIT
            allein = WUPPERTAL and bool({r.get("name"), r.get("label")} & NUR_MIT_WEITEREM_HINWEIS)
            hints.append((t, "amt", r["name"] if unit else r["label"], "mittel", allein))
    title = (p["name"] or "").lower()
    formalie = WUPPERTAL and FORMALIA.search(title)
    gremien = {s.get("gremium"): _gremium_theme(s.get("gremium")) for s in p["process"]}
    querschnitt = WUPPERTAL and sum(1 for t in gremien.values() if t) >= QUERSCHNITT_AUSSCHUESSE
    for g, t in gremien.items():
        if WUPPERTAL and g == ORDNUNGSAUSSCHUSS and DIGITAL_BUERGERSERVICE.search(title):
            continue
        if t and not formalie and not querschnitt:
            hints.append((t, "gremium", g, "mittel", WUPPERTAL and g in NUR_MIT_WEITEREM_HINWEIS))
    for t, rx in (KEYWORD_RX_WUPPERTAL if WUPPERTAL else KEYWORD_RX).items():
        m = next((m for m in rx.finditer(title) if not (WUPPERTAL and _nur_ort(title, m, t))), None)
        if m:
            hints.append((t, "stichwort", m.group(0).strip(), "niedrig", False))
    if WUPPERTAL:
        m = PARAGRAPH_24.search(title)
        if m:
            hints.append(("beteiligung", "stichwort", m.group(0).strip(), "niedrig", False))
    gestuetzt = {h[0] for h in hints if not h[4]}
    best = {}
    for t, method, evidence, conf, allein in hints:
        if allein and t not in gestuetzt:
            continue
        if t not in best or RANK[conf] > RANK[best[t]["confidence"]]:
            best[t] = {"theme": t, "method": method, "evidence": evidence, "confidence": conf}
    order = [k for k, _ in THEMES]
    return sorted(best.values(), key=lambda x: order.index(x["theme"]))


def party(actor, actor_type):
    """Partei bzw. Kategorie für die Suche; None für nicht aufgelöste Einreichende."""
    if actor_type == "Bezirksfraktion":
        return actor.split("-Bezirksfraktion")[0]
    if actor_type == "unaufgelöst":
        return None
    return actor


def parties(p):
    return sorted({x for x in (party(o["actor"], o["actor_type"]) for o in p["originators"]) if x})
