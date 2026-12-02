"""Themenseite „Kinder, Jugend und Familie“ für Wuppertal (thema/kinder-jugend-und-familie/), Entscheidung 01.12.2026.
Stränge aus der Bonner Seite (themenseiten/kinder.py) abgeleitet; Gerüst themenseiten/wuppertal.py."""
import re

from . import kinder as _bonn
from .wuppertal import geprueft, thema

KITA = re.compile(r"\bKita|Kindertages|Kindergarten|Kindergärten|KiBiz|Familienzentr|\bU3\b|Kinderbetreuung|"
                  r"Betreuungs(?:lücke|zeiten|reduktion|angebot)|Tagespflege|Elternbeitr|vorschulisch|"
                  r"Tageseinrichtung(?:en)? für Kinder", re.I)
SPIEL = re.compile(r"Spielplatz|Spielplätze|Spielfläche|Bolzplatz|Skateanlage|Skatepark|Pumptrack|Kletter|Spielgerät|"
                   r"kinderfreundlich", re.I)
# Beteiligung junger Menschen gehört zur Jugendarbeit (eigener Strang hätte 3 Vorlagen ab 2020, Zählung 01.12.2026)
JUGEND = re.compile(r"Jugendbeteiligung|Kinder- und Jugendbeteiligung|Jugendrat|Jugendparlament|Kinderrechte|"
                    r"Jugendzentr|Jugendtreff|Jugendarbeit|Jugendförder|Jugendverb|Jugendring|Jugendeinricht|"
                    r"Gewaltprävention|Streetwork|Jugendsozialarbeit|Ferienfreizeit|Ferienangebot|Jugendkultur|"
                    r"Offene Tür|\bOT\b", re.I)
FAMILIE = re.compile(r"Frühen? Hilfen|Kinderschutz|Hilfen? zur Erziehung|Jugendhilfe|Inklusionsassistenz|"
                     r"(?<!Jugend und )\bFamilie\b|Familien(?!fest|zentr)|Kinderarmut|Unterhaltsvorschuss|Vormund|"
                     r"Pflegekind|Adoption|Alleinerziehend|\bKIJU\b|Wohngruppe", re.I)

THEMA = thema(
    key="kinder", pfad="thema/kinder-jugend-und-familie/", titel="Kinder, Jugend und Familie",
    gegenstaende="Kitas, Spielplätze, Jugendarbeit, Hilfen für Familien",
    straenge=[
        ("kita", "Kitas und Kindertagespflege",
         "Kita, Kindertageseinrichtung, Familienzentrum, U3, Tagespflege oder Elternbeiträge", KITA),
        ("spiel", "Spielplätze und Freiflächen", "Spielplatz, Bolzplatz, Skateanlage, Pumptrack o. Ä.", SPIEL),
        ("jugend", "Jugendarbeit, Jugendförderung und Beteiligung",
         "Jugendzentrum, Jugendtreff, Jugendarbeit, Jugendförderung, Streetwork, Ferienangebote, Jugendbeteiligung oder "
         "Kinderrechte", JUGEND),
        ("familie", "Familie, Kinderschutz und Hilfen",
         "Frühe Hilfen, Kinderschutz, Hilfen zur Erziehung, Jugendhilfe, Familien oder Wohngruppen (KIJU)", FAMILIE),
    ],
    gremien=("Jugendhilfeausschuss",), bahn_text="Jugendhilfeausschuss",
    kandidat=_bonn.THEMA.kandidat, farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("36",),
    pruefung_text=geprueft(31, 14, 10, 1, 0, 6),
)
