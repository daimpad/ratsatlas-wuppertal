"""Themenseite „Umwelt, Grün und Klima“ für Wuppertal (thema/umwelt-gruen-und-klima/), Entscheidung 01.12.2026.
Stränge aus der Bonner Seite „Klima und Umwelt“ (themenseiten/klima.py) abgeleitet, ohne Bonner Namen (Rheinaue,
bonnorange), mit Wupper, Talsperren, AWG und ESW; Gerüst themenseiten/wuppertal.py. Nach der Prüfung (01.12.2026) steht „Bäume, Grün und Natur“ vor der
Klimaanpassung („hitzeangepasste Wildpflanzen auf Grünflächen“)."""
import re

from . import klima as _bonn
from .wuppertal import geprueft, thema

KLIMASCHUTZ = re.compile(r"Klimaschutz|Klimaplan|Klimaneutral|Klimanotstand|Klimabeirat|CO2|CO₂|Treibhaus|Wärmeplan|"
                         r"Wärmewende|Solar|Photovoltaik|\bPV\b|Fernwärme|Windenergie|Windkraft|Energiewende|"
                         r"Energieeinspar|Energiekonzept|Energieeffizien|Klimaschutzkonzept|Nachhaltigkeitsstrategie", re.I)
ANPASSUNG = re.compile(r"Klimaanpassung|Hitze|Starkregen|Hochwasser|Überschwemm|Schwammstadt|Entsiegel|Trinkbrunnen|"
                       r"Trinkwasserbrunnen|Regenwasser|(?<!-)\bWupper\b|Wupperufer|Wupperverband|Talsperre|Gewässer", re.I)
GRUEN = re.compile(r"\bBäume|\bBaum(?!aßnahme|arkt)|Fällgenehm|Fällung|Grünfläche|Grünanlage|Grünzug|Parkanlage|"
                   r"Stadtpark|Naturschutz|Biotop|Landschaftsschutz|Landschaftsplan|\bWald|Insekt|Blühwiese|Blühstreifen|"
                   r"Begrünung|Kleingarten|Streuobst|Artenschutz|Biodiversität|Friedhof", re.I)
ABFALL = re.compile(r"Abfall|Müll|Sauberkeit|Mülleimer|Papierkörbe|Wertstoff|Glascontainer|Altglas|Recycling|"
                    r"Straßenreinigung|Littering|Verpackung|Mehrweg|Sperrmüll|illegal entsorg|\bAWG\b|\bESW\b", re.I)
GREMIEN = ("Ausschuss für Umwelt", "Ausschuss für Umwelt, Gesundheit, Klima, Verbraucherschutz und Nachhaltigkeit",
           "Beirat bei der Unteren Naturschutzbehörde", "Beirat bei der unteren Naturschutzbehörde", "Klimabeirat")

THEMA = thema(
    key="umwelt", pfad="thema/umwelt-gruen-und-klima/", titel="Umwelt, Grün und Klima",
    gegenstaende="Klimaschutz und Energie, Klimaanpassung und Hochwasser, Bäume und Grünflächen, Abfall und Sauberkeit",
    straenge=[
        ("klimaschutz", "Klimaschutz und Energie",
         "Klimaschutz, Klimaneutralität, Wärmeplanung, Solar, Windenergie oder Energiewende", KLIMASCHUTZ),
        ("gruen", "Bäume, Grün und Natur",
         "Bäume, Grünflächen, Parks, Naturschutz, Landschaftsschutz, Wald, Insekten, Friedhöfe o. Ä.", GRUEN),
        ("anpassung", "Klimaanpassung, Hochwasser und Gewässer",
         "Klimaanpassung, Hitze, Starkregen, Hochwasser, Entsiegelung, Wupper, Talsperren oder Gewässer", ANPASSUNG),
        ("abfall", "Abfall und Sauberkeit", "Abfall, Müll, Sauberkeit, Straßenreinigung, Recycling, AWG oder ESW", ABFALL),
    ],
    gremien=GREMIEN, bahn_text="Ausschuss für Umwelt und Beiräte",
    kandidat=_bonn.THEMA.kandidat, farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("53", "55", "56"),
    pruefung_text=geprueft(31, 17, 7, 1, 4, 6),
)
