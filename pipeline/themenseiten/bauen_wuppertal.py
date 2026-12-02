"""Themenseite „Bauen und Stadtentwicklung“ für Wuppertal (thema/bauen-und-stadtentwicklung/), Entscheidung 01.12.2026.
Stränge aus der Bonner Seite „Wohnen und Bauen“ (themenseiten/wohnen.py) abgeleitet und um Wuppertaler Großprojekte
(Döppersberg, Bundesgartenschau 2031) und die städtischen Gebäude (GMW) ergänzt; Gerüst themenseiten/wuppertal.py."""
import re

from . import wohnen as _bonn
from .wuppertal import geprueft, thema

PLAN = re.compile(r"Bebauungsplan|Flächennutzungsplan|Veränderungssperre|Bauleitplan|vorhabenbezogene|Fluchtlinienplan|"
                  r"Bau-?Turbo|§ ?36a|§ ?246e", re.I)
ENTWICKLUNG = re.compile(r"Döppersberg|Bundesgartenschau|\bBUGA|\bISEK\b|Städtebauförder|Stadtumbau|Soziale Stadt|"
                         r"Sanierungsgebiet|Sanierungssatzung|Quartiersentwickl|Quartiersmanagement|Rahmenplan|"
                         r"Stadtentwicklung|Masterplan|Integriertes? (?:städtebauliche|Handlungskonzept)|Innenstadtentwickl",
                         re.I)
WOHNRAUM = re.compile(r"Wohnungsbau|Wohnraum|geförderte[nmrs]? Wohn|Sozialwohnung|bezahlbare[nmrs]? Wohn|\bGWG\b|"
                      r"Wohnungsmarkt|Mietspiegel|Mietpreis|Mietwohn|Leerstand|Zweckentfremd|Wohnungslos|Obdachlos|"
                      r"Wohnbau|Wohnquartier|Wohnungen|Handlungskonzept Wohnen|Wohnen\b", re.I)
DENKMAL = re.compile(r"(?<!Bauen und )Denkmal", re.I)
GEBAEUDE = re.compile(r"\bGMW\b|Gebäudemanagement|Neubau|Sanierung|Erweiterung|Umbau|Modulbau|Interim|Brandschutz|"
                      r"Gebäude", re.I)
GREMIEN = ("Ausschuss für Stadtentwicklung und Bauen", "Ausschuss für Stadtentwicklung, Wirtschaft und Bauen",
           "Ausschuss für Stadtentwicklung, Wirtschaft, Bauen und Standortmarketing", "Betriebsausschuss Gebäudemanagement",
           "Planungs- und Baubegleitkommission Döppersberg", "Planungsbeirat BUGA", "Planungsbeirat Bundesgartenschau - BUGA")

THEMA = thema(
    key="bauen", pfad="thema/bauen-und-stadtentwicklung/", titel="Bauen und Stadtentwicklung",
    gegenstaende="Bebauungspläne, Döppersberg und Bundesgartenschau, Wohnraum, Denkmalschutz und städtische Gebäude",
    straenge=[
        ("bebauungsplan", "Bebauungspläne und Flächennutzungsplan",
         "Bebauungsplan, Flächennutzungsplan, Veränderungssperre oder Bauleitplanung", PLAN),
        ("entwicklung", "Stadtentwicklung und Großprojekte",
         "Döppersberg, Bundesgartenschau, ISEK, Städtebauförderung, Quartiersentwicklung oder Rahmenplan", ENTWICKLUNG),
        ("wohnraum", "Wohnraum", "Wohnungsbau, Wohnraum, geförderte Wohnungen, Mieten, Leerstand oder Wohnungslosigkeit",
         WOHNRAUM),
        ("denkmal", "Denkmalschutz", "Denkmal", DENKMAL),
        ("gebaeude", "Städtische Gebäude", "Gebäudemanagement (GMW), Neubau, Sanierung, Umbau oder Erweiterung", GEBAEUDE),
    ],
    gremien=GREMIEN, bahn_text="Ausschüsse für Stadtentwicklung und Bauen",
    ausschluss=r"Straßenbenennung|Umbenennung|Benennung (?:einer|von|der) Straße",
    kandidat=_bonn.THEMA.kandidat, farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("51", "52"),
    pruefung_text=geprueft(34, 20, 5, 3, 2, 6),
)
