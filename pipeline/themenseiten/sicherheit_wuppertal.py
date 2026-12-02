"""Themenseite „Sicherheit und Ordnung“ für Wuppertal (thema/sicherheit-und-ordnung/), Entscheidung 01.12.2026. Stränge
aus der Bonner Seite (themenseiten/sicherheit.py) abgeleitet, ohne Bonner Namen (Pützchens Markt, Rhein in Flammen);
Gerüst themenseiten/wuppertal.py."""
import re

from . import sicherheit as _bonn
from .wuppertal import geprueft, thema

FEUERWEHR = re.compile(r"Feuerwehr|Feuerwache|Gerätehaus|Löschzug|Löschgruppe|Löschfahrzeug|Löschwasser|Hydrant|"
                       r"Drehleiter|Rettungsdienst|Rettungswache|Rettungswagen|\bRTW\b|Notarzt|Notärzt|Notfallsanität|"
                       r"Krankentransport|Leitstelle|Brandschutzbedarf|Brandbekämpfung|Rettungsweg", re.I)
BEVOELKERUNG = re.compile(r"Bevölkerungsschutz|Katastroph|Zivilschutz|Zivilverteidigung|Krisenvorsorge|Krisenstab|"
                          r"Krisensituation|"
                          r"Krisenmanagement|Resilienz|Sirene|Warnsystem|Warn-?App|Warntag|Notstrom|Blackout|Stromausfall|"
                          r"Notfalltreffpunkt|Leuchtt[uü]rm|Schutzr[aä]um|Bunker", re.I)
ORDNUNG = re.compile(r"(?<![\w-])Sicherheit(?!s| der \w*[Vv]ersorgung)|Ordnungsdienst|Ordnungsamt|Ordnungspartnerschaft|"
                     r"ordnungsbehördlich|ordnungsrechtlich|Gefahrenabwehr|Sperrzeit|Kriminal|(?<![\w-])Polizei|"
                     r"Videoüberwach|Videobeobacht|Waffenverbot|Messerverbot|Alkoholverbot|Betteln|Fundtier|Tierschutz|"
                     r"Hunde|Sauberkeit|Vermüllung|Angsträume|Feuerwerk|(?<!Halte)Verbotszone|Ranger", re.I)
MAERKTE = re.compile(r"Wochenmarkt|Weihnachtsmarkt|Flohmarkt|Trödelmarkt|Märkte|Marktsatzung|Marktgebühr|Kirmes|"
                     r"Volksfest|Stadtfest|Straßenfest|Karneval|Großveranstaltung|Veranstaltungsfläche|"
                     r"Offenhalten von Verkaufsstellen|verkaufsoffen|Sondernutzung", re.I)
GREMIEN = ("Ausschuss für Ordnung, Sicherheit und Sauberkeit und Betriebsausschuss ESW",
           "Ausschuss für öffentliche Ordnung, Bürgerservice und Digitalisierung & Betriebsausschuss ESW")

THEMA = thema(
    key="sicherheit", pfad="thema/sicherheit-und-ordnung/", titel="Sicherheit und Ordnung",
    gegenstaende="Feuerwehr und Rettungsdienst, Bevölkerungsschutz, Ordnung im öffentlichen Raum, Märkte und "
                 "Veranstaltungen",
    straenge=[
        ("feuerwehr", "Feuerwehr und Rettungsdienst",
         "Feuerwehr, Feuerwache, Löschwasser, Rettungsdienst, Rettungswache, Notarzt oder Leitstelle", FEUERWEHR),
        ("bevoelkerungsschutz", "Bevölkerungsschutz und Krisenvorsorge",
         "Bevölkerungsschutz, Katastrophenschutz, Krisenvorsorge, Sirenen, Warnsysteme oder Stromausfall", BEVOELKERUNG),
        ("ordnung", "Ordnung im öffentlichen Raum",
         "Sicherheit, Ordnungsdienst, Ordnungsamt, Polizei, Videoüberwachung, Verbote, Fundtiere oder Sauberkeit", ORDNUNG),
        ("maerkte", "Märkte und Veranstaltungen",
         "Wochenmärkte, Weihnachtsmarkt, Kirmes, Stadtfeste, Karneval, verkaufsoffene Sonntage oder Sondernutzung",
         MAERKTE),
    ],
    gremien=GREMIEN, bahn_text="Ausschuss für Ordnung und Sicherheit",
    kandidat=_bonn.THEMA.kandidat, farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("12",),
    pruefung_text=geprueft(23, 11, 6, 0, 1, 6),
)
