"""Themenseite „Kultur und Sport“ für Wuppertal (thema/kultur-und-sport/), Entscheidung 01.12.2026. Anders als in Bonn
(„Kunst und Kultur“) umfasst das Thema in Wuppertal auch Sport und Bäder (topics.THEMES); Stränge mit Wuppertaler
Einrichtungen (Wuppertaler Bühnen, Sinfonieorchester, Pina Bausch Zentrum, Von der Heydt-Museum, Zoo); Gerüst
themenseiten/wuppertal.py."""
import re

from . import kultur as _bonn
from .wuppertal import geprueft, thema

BUEHNEN = re.compile(r"Bühnen|Schauspiel|\bOper\b|Opernhaus|Theater|Sinfonieorchester|Orchester|Konzert|Pina Bausch|"
                     r"Tanztheater|Stadthalle", re.I)
MUSEEN = re.compile(r"Museum|Museen|Von der Heydt|Bibliothek|Bücherei|Archiv|Historisches Zentrum|\bZoo\b|Zoologisch|"
                    r"Engels|Musikschule|Ausstellung", re.I)
SPORT = re.compile(r"(?<!Tran)Sport|Schwimm|Hallenbad|Freibad|Bäder|\bBad\b|Stadtbad|Stadion|Sportplatz|Kunstrasen|Turnhalle|"
                   r"Sporthalle|Bolzplatz|Leichtathletik|Fußball", re.I)
FOERDERUNG = re.compile(r"Kulturförder|Förderung|Zuschuss|Zuschüsse|Festival|Veranstaltung|\bFest\b|freie Szene|"
                        r"Kunst im öffentlichen Raum|Kunstwerk|Kulturbüro|Kulturentwicklung", re.I)
GREMIEN = ("Ausschuss für Kultur", "Sportausschuss",
           "Ratskommission zur Begleitung und Steuerung des Projektes Pina Bausch Zentrum")

THEMA = thema(
    key="kultur", pfad="thema/kultur-und-sport/", titel="Kultur und Sport",
    gegenstaende="Bühnen und Orchester, Pina Bausch Zentrum, Museen, Bibliotheken und Zoo, Sport und Bäder, "
                 "Kulturförderung und Veranstaltungen",
    straenge=[
        ("buehnen", "Bühnen, Orchester und Tanz",
         "Bühnen, Theater, Oper, Sinfonieorchester, Konzerte, Pina Bausch Zentrum oder Stadthalle", BUEHNEN),
        ("museen", "Museen, Bibliotheken und Zoo",
         "Museum, Von der Heydt, Bibliothek, Archiv, Historisches Zentrum, Zoo oder Musikschule", MUSEEN),
        ("sport", "Sport und Bäder", "Sport, Schwimmbäder, Freibad, Stadion, Sportplatz, Kunstrasen oder Turnhalle", SPORT),
        ("foerderung", "Kulturförderung und Veranstaltungen",
         "Förderung, Zuschüsse, Festival, Veranstaltungen, Kunst im öffentlichen Raum", FOERDERUNG),
    ],
    gremien=GREMIEN, bahn_text="Ausschuss für Kultur, Sportausschuss",
    kandidat=re.compile(_bonn.THEMA.kandidat.pattern + r"|Sport|Bad\b|Bäder|Stadion|Zoo", re.I),
    farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("25", "42"),
    pruefung_text=geprueft(31, 17, 5, 3, 4, 6),
)
