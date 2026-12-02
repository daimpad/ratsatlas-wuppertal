"""Themenseite „Soziales, Wohnen und Gesundheit“ für Wuppertal (thema/soziales-wohnen-und-gesundheit/), Entscheidung
01.12.2026. Stränge aus der Bonner Seite (themenseiten/soziales.py) abgeleitet, ohne Bonner Namen (Bonn-Ausweis); in
Wuppertal gehören Gleichstellung (Entscheidung 01.12.2026) und die Altenheime (APH) hierher, Integration steht auf der
Seite „Beteiligung, Integration und Internationales“; Gerüst themenseiten/wuppertal.py."""
import re

from . import soziales as _bonn
from .wuppertal import geprueft, thema

GEFLUECHTET = re.compile(r"Geflüchtete|Geflüchteten|Flüchtling|Asyl|Unterkunft für|Unterkünfte|Übergangswohnheim|"
                         r"Notunterkunft|Erstaufnahme|Landesaufnahme|Zentrale Unterbringung|\bZUE\b|Ukrain|Abschiebung|"
                         r"Rückführung|Bezahlkarte|Schutzsuchend", re.I)
ARMUT = re.compile(r"Armut|Sozialticket|Sozialpass|Grundsicherung|Bürgergeld|SGB II\b|SGB XII|Sozialhilfe|"
                   r"Kosten der Unterkunft|\bKdU\b|Jobcenter|Wohngeld|Schuldnerberatung|(?<![\w/-])Tafel\b|"
                   r"Bildung und Teilhabe|Sozialleistung|Existenzsicherung|Wohnungslos|Obdachlos|Housing First|Kältehilfe",
                   re.I)
SENIOREN = re.compile(r"Senior|Pflege(?:versicherung|satz|sätze|dienst|heim|einrichtung|stützpunkt|bedürftig|kr[aä]ft|"
                      r"beratung|konferenz|bedarf|platz|plätze|angebot|grad)|pflegebedürftig|Altenpflege|Altenheim|"
                      r"Kurzzeitpflege|Altenhilfe|[Ää]ltere[nr]? Menschen|im Alter\b|Demenz|Inklusion|Behinderung|"
                      r"behindert|barrierefrei|Barrierefreiheit|\bAPH\b", re.I)
GESUNDHEIT = re.compile(r"Gesundheit|Krankenhaus|Krankenhäuser|Klinikum|ärztlich|Ärzt|Hebamme|Schwangerschaft|Drogen|"
                        r"Sucht|Crack|Konsumraum|Alkohol|Cannabis|Substitution|Impf|Infektion|Psychiatr|psychisch|Suizid|"
                        r"Pandemie|Corona|Masern", re.I)
GLEICHSTELLUNG = re.compile(r"Gleichstellung|Frauen|Gewalt gegen|Frauenhaus|Istanbul-Konvention|Antidiskriminierung|"
                            r"queer|LSBTI|Regenbogen|Gender|geschlechter", re.I)
GREMIEN = ("Ausschuss für Soziales, Familie und Gesundheit", "Ausschuss für Soziales, Gleichstellung und Inklusion",
           "Ausschuss für Gleichstellung und Antidiskriminierung", "Beirat der Menschen mit Behinderung",
           "Betriebsausschuss APH und KIJU", "Gesundheits-, Alters- und Pflegekonferenz", "Seniorenbeirat")

THEMA = thema(
    key="soziales", pfad="thema/soziales-wohnen-und-gesundheit/", titel="Soziales, Wohnen und Gesundheit",
    gegenstaende="Geflüchtete, Armut und soziale Leistungen, Senioren, Pflege und Inklusion, Gesundheit und Gleichstellung",
    straenge=[
        ("gefluechtete", "Geflüchtete und Unterbringung",
         "Geflüchtete, Asyl, Unterkünfte, Ukraine, Abschiebung oder Bezahlkarte", GEFLUECHTET),
        ("armut", "Armut, soziale Leistungen und Wohnungslosigkeit",
         "Armut, Grundsicherung, Bürgergeld, Jobcenter, Wohngeld, Kosten der Unterkunft oder Wohnungslosigkeit", ARMUT),
        ("senioren", "Senioren, Pflege und Inklusion",
         "Senioren, Pflege, Altenheime (APH), Demenz, Inklusion, Behinderung oder Barrierefreiheit", SENIOREN),
        ("gesundheit", "Gesundheit und Sucht",
         "Gesundheit, Krankenhaus, Ärzte, Drogen, Sucht, Impfungen, psychische Gesundheit oder Pandemie", GESUNDHEIT),
        ("gleichstellung", "Gleichstellung und Antidiskriminierung",
         "Gleichstellung, Frauen, Gewalt gegen Frauen, Antidiskriminierung, queer oder LSBTI", GLEICHSTELLUNG),
    ],
    gremien=GREMIEN, bahn_text="Ausschuss für Soziales und Beiräte",
    kandidat=_bonn.THEMA.kandidat, farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("31", "41"),
    pruefung_text=geprueft(35, 23, 4, 2, 1, 6),
)
