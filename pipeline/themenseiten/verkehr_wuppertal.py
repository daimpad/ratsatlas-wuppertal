"""Themenseite „Verkehr und Mobilität“ für Wuppertal (thema/verkehr-und-mobilitaet/), Pilot der Wuppertaler
Themenseiten. Plan freigegeben am 30.11.2026 (CLAUDE.md 9): sechs Stränge, Vorlagen seit Beginn der Wahlperiode
2025–2030 im Vordergrund, die der Wahlperiode 2020–2025 je Strang eingeklappt; sichtbar erst nach der Prüfung von Hand
und nach der Freischaltung der Wuppertaler Themenzuordnung (config.THEMEN_WUPPERTAL, Zusatzthema „themenseiten“).

Grundlage ist die abgeleitete Themenzuordnung „Verkehr und Mobilität“ (topics.py mit pipeline/themen_wuppertal.tsv:
Ressort 104 Straßen und Verkehr, 405 ServiceCenter und Straßenverkehrsamt, Ausschuss für Verkehr, Stichwörter).
Stränge nach Wörtern im Titel, aus der Bonner Fassung (themenseiten/verkehr.py) übernommen und für Wuppertal ergänzt
(Schwebebahn, WSW, Bahntrassen, Straßen und Brücken); ohne den Bonner Strang zur Nordbrücke. Keine Bewertung, keine
Beträge je Vorlage, keine Zitate."""
import re
from datetime import date

from ..dossier import Regel, Thema, Zustaendig
from .wuppertal import FORMALIA

# Grünpflege, Abwasser und Abfall gehören nicht zum Thema (Bonner Prüfung 26.10.2026, übernommen)
# Wuppertal (30.11.2026): Formalia der Ausschüsse (Schriftführung, Besetzung, Sitzungstermine) gehören nicht zum Thema
AUSSCHLUSS = re.compile(r"Verkehrsgrün|Straßenbegleitgrün|Landschaftsgärtnerische Pflege|Abwasser|Altglas|"
                        r"Glascontainer|Abfall|Müll|" + FORMALIA, re.I)   # Formalia wie die übrigen Seiten (01.12.2026)
BUS_BAHN = re.compile(r"Schwebebahn|ÖPNV|ÖSPV|Nahverkehr|\bNVP\b|\bBus(?!iness|ch)|Busse|Haltestelle|Seilbahn|S-Bahn|"
                      r"Regionalbahn|Bahnhof|Schienen|Fahrplan|\bTakt|\bLinie|Ticket|Rufbus|On-Demand|\bWSW\b", re.I)
# wie Bonn: Parken vor Bus und Bahn und vor Rad und Fuß, aber nicht Fahrradparken und nicht Fahrradstellplätze
PARKEN = re.compile(r"(?<!fahrrad)(?<!rad)park(?:en|platz|plätz|raum|haus|häus|gebühr|schein|verbot|druck|situation|regelung|"
                    r"möglichkeit|zone)|\bPark- |Park ?(?:&|\+|and) ?Ride|\bP\+R\b|Bewohnerpark|Anwohnerpark|Halteverbot|"
                    r"(?<!rad)(?<!rad-)(?<!ab)Stellpl(?:atz|ätz)|Ladezone|Lieferzone|(?<!rad)(?<!rad-)(?<!auf)Stellfläch|"
                    r"Taxi", re.I)
RAD_FUSS = re.compile(r"\bRad(?:verkehr|weg|fahr|streifen|schnell|spur|station|abstell|bügel|route|netz|parken|achse|"
                      r"pendler|wege|freigabe|ring)|Anlehnbügel|Fahrrad|Lastenrad|Fußverkehr|Fußgänger|Fußweg|Gehweg|Zebrastreifen|Querung|"
                      r"Bürgersteig|Gehsteig|E-Scooter|Scooter|Trasse|Modalfilter|einspurig", re.I)
TEMPO = re.compile(r"Tempo[- ]?(?:\d|limit|zone|reduz|beschränk)|Geschwindigkeit|km/h|Verkehrssicherheit|"
                   r"Verkehrssicher|Verkehrsberuhig|Blitzer|Radarkontroll|Unfall|Vorfahrt|rechts vor links|Anlieger|"
                   r"Durchfahrt|Poller|Grün(?:e |e-)?[Pp]feil|Hol- und Bringzone|Einbahn|Ampel|Lichtsignal|"
                   r"Markierung|Beschilderung|Verkehrszeichen|Schild", re.I)
STRASSEN = re.compile(r"Brücke|Fahrbahn|Straßenausbau|Straßenbau|Ausbau|Sanierung|Instandsetz|Erneuerung|Widmung|"
                      r"Erschließung|Stützmauer|Treppe|Kreisverkehr|Knotenpunkt|Kreuzung|Umbau|Baustelle|Sperrung|"
                      r"Straßenbeleuchtung", re.I)
# Prüfung 01.12.2026: Beleuchtung und Brücken gehen vor Bus und Bahn sowie Rad- und Fußverkehr („Straßen-, Haltestellen-
# und Parkbeleuchtung“, „Fußgängerbrücke … über die Bahn“)
VOR_STRASSEN = re.compile(r"beleuchtung|brücke", re.I)
# Einkaufs- und Aufenthaltsbereiche am Bahnhof gehören nicht zu Bus und Bahn (Prüfung 01.12.2026: „Bahnhofs-Mall“)
MALL = re.compile(r"\bmall\b|einkaufs", re.I)
ZUSATZ = re.compile(r"Verkehrsführung|Fahrstreifen|Autobahn|Carsharing|Mobilitätsstation|Ladesäule|Ladeinfrastruktur",
                    re.I)
# Straßenverkehrsamt (405) nur mit Verkehrswort im Titel (wie Bonn 33-1, Entscheidung dort 02.11.2026)
STVA = Zustaendig(aemter=("405 ",))
MOBIL = ("Ausschuss für Verkehr",)
RAT = ("Rat der Stadt Wuppertal", "Hauptausschuss", "Haupt- und Personalausschuss")

THEMA = Thema(
    key="verkehr",
    pfad="thema/verkehr-und-mobilitaet/",
    titel="Verkehr und Mobilität",
    lead="Welche Vorlagen und Verfahren betreffen Verkehr und Mobilität in Wuppertal – Schwebebahn, Bus und Bahn, Rad- "
         "und Fußverkehr, Parken, Straßen und Brücken? Diese Seite ordnet Vorlagen aus dem Ratsinformationssystem seit "
         "Beginn der Wahlperiode ({seit}) und zeigt, wann und wo darüber beraten wird. Vorlagen der Wahlperiode "
         "2020–2025 stehen eingeklappt je Strang.",
    seo_text="Verkehr und Mobilität in Wuppertal: {n} Vorlagen aus dem Ratsinformationssystem zu Schwebebahn, Bus und "
             "Bahn, Rad- und Fußverkehr, Parken, Straßen und Brücken, mit den nächsten Sitzungen.",
    seit="2025-11-01",       # Beginn der Wahlperiode 2025–2030 (Kommunalwahl 14.09.2025; Gremien ab 01.11.2025)
    frueher_ab="2020-01-01",  # Zeitraum des Ratsatlas (CLAUDE.md 2)
    frueher_text="Wahlperiode 2020–2025",
    straenge=[
        ("bus_bahn", "Schwebebahn, Bus und Bahn",
         "Thema Verkehr und Mobilität, und der Titel nennt Schwebebahn, ÖPNV, Nahverkehr, Bus, Haltestelle, Bahnhof, "
         "Fahrplan, Linie, Ticket, WSW o. Ä. (nicht Parken)"),
        ("parken", "Parken",
         "Thema Verkehr und Mobilität, und der Titel nennt Parken, Parkplätze, Parkgebühren, Bewohnerparken, "
         "Halteverbot, Stellplätze, Ladezonen oder Taxiplätze (nicht Fahrradparken)"),
        ("rad_fuss", "Rad- und Fußverkehr",
         "Thema Verkehr und Mobilität, und der Titel nennt Radverkehr, Radwege, Fahrrad, Bahntrassen, Fußverkehr, "
         "Gehwege, Zebrastreifen, Querungen, E-Scooter o. Ä."),
        ("tempo", "Tempo, Verkehrsregeln und Sicherheit",
         "Titel mit Tempo, Geschwindigkeit, Verkehrssicherheit, Verkehrsberuhigung, Unfall, Vorfahrt, Anliegern, "
         "Pollern, Einbahnstraßen, Ampeln, Markierungen oder Schildern (Tempo und Verkehrssicherheit auch außerhalb der "
         "Themenzuordnung)"),
        ("strassen", "Straßen und Brücken",
         "Thema Verkehr und Mobilität, und der Titel nennt Brücken, Fahrbahn, Straßenbau, Ausbau, Sanierung, "
         "Instandsetzung, Erneuerung, Widmung, Erschließung, Stützmauern, Treppen, Kreuzungen, Umbau oder Sperrungen"),
        ("weitere", "Weitere Vorlagen zu Verkehr und Mobilität",
         "Thema Verkehr und Mobilität ohne die Merkmale der anderen Stränge, dazu Titel mit Verkehrsführung, "
         "Fahrstreifen, Autobahn, Carsharing oder Ladesäulen; ohne Abwasser, Abfall und Grünpflege; nach Stadtbezirk"),
    ],
    regeln=[
        Regel("parken", thema="verkehr", titel=PARKEN),
        Regel("strassen", thema="verkehr", titel=VOR_STRASSEN),
        Regel("weitere", thema="verkehr", titel=MALL),
        Regel("bus_bahn", thema="verkehr", titel=BUS_BAHN),
        Regel("rad_fuss", thema="verkehr", titel=RAD_FUSS),
        Regel("tempo", thema="verkehr", titel=TEMPO),
        Regel("strassen", thema="verkehr", titel=STRASSEN),
        Regel("weitere", thema="verkehr"),
        # außerhalb der Themenzuordnung: Tempo und Verkehrssicherheit im Titel; Straßenverkehrsamt nur mit Verkehrswort
        Regel("tempo", titel=re.compile(r"Tempo[- ]?(?:\d|limit|zone|reduz|beschränk)|Verkehrssicherheit|"
                                        r"Verkehrsberuhig", re.I)),
        Regel("parken", zustaendig=STVA, titel=PARKEN),
        Regel("rad_fuss", zustaendig=STVA, titel=RAD_FUSS),
        Regel("tempo", zustaendig=STVA, titel=TEMPO),
        Regel("weitere", titel=ZUSATZ),
    ],
    ausschluss=AUSSCHLUSS,
    nach_bezirk=frozenset({"weitere"}),
    punkt_straenge=("bus_bahn", "parken", "rad_fuss", "tempo", "strassen", "weitere"),
    # Punkte im Bild nur mit Beratung in Rat, Hauptausschuss oder Ausschuss für Verkehr (wie Bonn)
    punkt_gremien=RAT + MOBIL,
    bahnen=[("bv", "Bezirksvertretungen"), ("mobil", "Ausschuss für Verkehr"), ("fach", "andere Ausschüsse"),
            ("finanz", "Finanzausschuss"), ("rat", "Hauptausschuss, Rat")],
    bahn_gremien={"mobil": MOBIL},
    sitzungen=MOBIL + RAT,
    sitzungen_je_gremium=2,
    achse=(date(2025, 11, 1), date(2027, 4, 1), date(2026, 12, 1), 0.7),
    hinweis="Zuordnung zu den Strängen abgeleitet (feste Regeln aus der Themenzuordnung und Wörtern im Titel, je "
            "Vorlage mit Grund)",
    bild_titel="Zeitleiste: Verkehr und Mobilität in Rat, Hauptausschuss und Ausschuss für Verkehr",
    feed_text="zu Verkehr und Mobilität",
    pruefung_text="Geprüft an 36 zufällig gezogenen Vorlagen (01.12.2026): 24 passend, 4 teilweise, 2 unpassend, in der "
                  "Gegenprobe 2 von 6 fehlend; die Regeln sind danach berichtigt.",
    nicht_gezeigt=[
        "<strong>Beträge:</strong> Kosten von Maßnahmen stehen in den Dokumenten der Vorlagen und im Haushaltsplan "
        "der Stadt, nicht in den Daten des Ratsinformationssystems. Die Seite übernimmt keine Beträge je Vorlage.",
        "<strong>Örtliche Vorgänge</strong> stehen nach Stadtbezirk, ohne Hausnummern; einzelne Straßen und Orte "
        "zeigt die Karte.",
        "<strong>Nichtöffentliche Beratungen</strong> und Vorlagen außerhalb der Themenzuordnung fehlen.",
    ],
    stichprobe_je_strang={"bus_bahn": 5, "parken": 5, "rad_fuss": 5, "tempo": 5, "strassen": 5, "weitere": 5},
    stichprobe_ohne=6,
    kandidat=re.compile(r"Verkehr|Mobilität|Straße|Radweg|Fahrrad|Gehweg|\bBus|Bahn|Haltestelle|Parken|Parkpl|Ampel|"
                        r"Kreuzung|Tempo|Brücke|Trasse", re.I),
    farben=("#1d4ed8", "#2563eb", "#0891b2"),
    haushalt_pb=("54",),   # Verkehrsflächen und -anlagen, ÖPNV (Haushalt je Thema, Entscheidung 01.12.2026)
    symbol='<circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/>'
           '<path d="M5.5 17 9.5 9h6l3 8M9.5 9l3 8h-7M13.5 6H17"/>',
)
