"""Themenseite „Schule und Bildung“ für Wuppertal (thema/schule-und-bildung/), Entscheidung 01.12.2026. Stränge aus der
Bonner Seite „Schule und Bildung“ (themenseiten/schule.py) abgeleitet; Kitas stehen auf der Seite „Kinder, Jugend und
Familie“; Gerüst themenseiten/wuppertal.py. Nach der Prüfung (01.12.2026) stehen Schulplätze und Ganztag vor dem
Schulbau („Ausbau von OGS-Plätzen“)."""
import re

from . import schule as _bonn
from .wuppertal import geprueft, thema

SCHULWEG = re.compile(r"(?<!Katernberger )Schulweg|Elterntaxi|Schülerverkehr|Schüler\S*\s?-?Ticket|Schülerticket|Schulbus|Schulstraße|"
                      r"Querung|Ampel|Zebrastreifen|\bTempo\b|Fußgänger|Radweg|Fahrrad|Verkehr|Haltestelle|Parken|Parkpl", re.I)
BAU = re.compile(r"Neubau|Sanierung|saniert|Erweiterung|Umbau|Ausbau|Modulbau|Container|Interim|Turnhalle|Sporthalle|"
                 r"Mensa|Toilette|Schulhof|Brandschutz|Schulbau|Gebäude|Pavillon|Dach|Baugesellschaft|Errichtung|Lehrküche",
                 re.I)
PLAETZE = re.compile(r"\bOGS\b|Ganztag|Zügigkeit|zügig|Schulplätze|(?:Errichtung|Gründung) (?:einer|eines|der|des) "
                     r"(?:\S+ )?\S*(?:schule|Gymnasium|Berufskolleg|Förderzentrum)|Auflösung|Anmelde|Kapazität|"
                     r"Eingangsklasse|Schulentwicklung|Aufnahme|Klassenbildung|Betreuung", re.I)

THEMA = thema(
    key="bildung", pfad="thema/schule-und-bildung/", titel="Schule und Bildung",
    gegenstaende="Schulwege, Schulbau und Sanierung, Schulplätze und Ganztag",
    straenge=[
        ("schulweg", "Schulweg und Verkehr an Schulen",
         "Schulweg, Elterntaxi, Schulbus, Schülerticket, Querung, Ampel, Tempo oder Haltestelle", SCHULWEG),
        ("plaetze", "Schulplätze und Ganztag",
         "Offener Ganztag (OGS), Zügigkeit, Schulplätze, Gründung oder Auflösung einer Schule, Anmeldungen oder "
         "Schulentwicklung", PLAETZE),
        ("bau", "Schulbau und Sanierung",
         "Neubau, Sanierung, Erweiterung, Umbau, Turnhalle, Mensa, Schulhof oder Brandschutz", BAU),
    ],
    gremien=("Ausschuss für Schule und Bildung",), bahn_text="Ausschuss für Schule und Bildung",
    ausschluss=r"\bKita|Kindertages|Kindergarten|KiBiz",
    kandidat=_bonn.THEMA.kandidat, farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("21",),
    pruefung_text=geprueft(22, 13, 2, 5, 0, 2),
)
