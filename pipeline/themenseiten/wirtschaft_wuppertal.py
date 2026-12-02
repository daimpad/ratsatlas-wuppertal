"""Themenseite „Wirtschaft und Finanzen“ für Wuppertal (thema/wirtschaft-und-finanzen/), Entscheidung 01.12.2026. Anders
als in Bonn („Wirtschaft und Wissenschaft“) umfasst das Thema in Wuppertal Haushalt und Finanzen und die städtischen
Gesellschaften (Beteiligungsmanagement 403.5); Wissenschaft und Internationales stehen auf der Seite „Beteiligung,
Integration und Internationales“. Gerüst themenseiten/wuppertal.py. Nach der Prüfung (01.12.2026) stehen die Gesellschaften vor Haushalt und Finanzen."""
import re

from . import wirtschaft as _bonn
from .wuppertal import geprueft, thema

HAUSHALT = re.compile(r"Haushalt|Nachtrag|Jahresabschluss|Gesamtabschluss|Steuer|Gebühr|Hebesatz|Kredit|Finanz|\bGFG\b|"
                      r"Schlüsselzuweisung|überplanmäßig|außerplanmäßig|Mittelbereitstellung|Budget|Kostenneufestsetzung",
                      re.I)
WIRTSCHAFT = re.compile(r"Wirtschaftsförder|Wirtschaftsstandort|(?:die|der) Wirtschaft\b|Gewerbe(?!steuer)|Unternehm|"
                        r"Arbeitsmarkt|Arbeitsplätze|Ausbildung|Fachkräfte|Einzelhandel|Innenstadt|Touris|Stadtmarketing|"
                        r"Smart Tec|Handwerk|Existenzgründ|Gründerzentr|Start-?up|Wirtschaft und Arbeit", re.I)
# vor Haushalt (Prüfung 01.12.2026): Jahresabschlüsse und Entlastungen von Gesellschaften, Sparkasse, Anteile
GESELLSCHAFTEN = re.compile(r"Jahresabschluss (?:20\d\d )?(?:der|des) (?!Stadt\b)|Sparkasse|Entlastung des Aufsichtsrat|"
                            r"Anteile|Zweckverband|Beteiligungsbericht|Beteiligungsmanagement|Beteiligungssteuerung|Gesellschaftsvertrag|"
                            r"Gesellschafter|GmbH|\bAG\b|\bWSW\b|Stadtwerke|Aufsichtsrat|Wirtschaftsplan|Eigenbetrieb|"
                            r"Monitoring", re.I)
LIEGENSCHAFTEN = re.compile(r"Liegenschaft|Grundstück|Veräußerung|Verkauf|Ankauf|Erbbau|Verpachtung|Vermietung|"
                            r"Anmietung|Immobilie", re.I)
# Fachausschüsse für Wirtschaft und für Finanzen (alte und neue Namen); der Finanzausschuss erhält hier keine eigene Bahn
GREMIEN = ("Ausschuss für Wirtschaft, Arbeit und Nachhaltigkeit", "Unterausschuss Strategische Beteiligungssteuerung",
           "Ausschuss für Finanzen, Beteiligungssteuerung und Betriebsausschuss WAW",
           "Ausschuss für Finanzen, Beteiligungssteuerung und Controlling & Betriebsausschuss WAW")

THEMA = thema(
    key="wirtschaft", pfad="thema/wirtschaft-und-finanzen/", titel="Wirtschaft und Finanzen",
    gegenstaende="Haushalt und Finanzen, Wirtschaftsförderung und Gewerbe, städtische Gesellschaften und Liegenschaften",
    straenge=[
        ("gesellschaften", "Städtische Gesellschaften und Eigenbetriebe",
         "Beteiligungsbericht, Gesellschaftsvertrag, GmbH, WSW, Aufsichtsrat, Wirtschaftsplan oder Eigenbetrieb",
         GESELLSCHAFTEN),
        ("haushalt", "Haushalt und Finanzen",
         "Haushalt, Jahresabschluss, Steuern, Gebühren, Kredite, GFG-Mittel oder über- und außerplanmäßige Mittel",
         HAUSHALT),
        ("wirtschaft", "Wirtschaftsförderung und Gewerbe",
         "Wirtschaftsförderung, Gewerbe, Unternehmen, Arbeitsmarkt, Einzelhandel, Innenstadt oder Tourismus", WIRTSCHAFT),
        ("liegenschaften", "Liegenschaften", "Liegenschaften, Grundstücke, Verkauf, Ankauf, Erbbaurecht oder Vermietung",
         LIEGENSCHAFTEN),
    ],
    gremien=GREMIEN, bahn_text="Ausschüsse für Wirtschaft und Finanzen",
    kandidat=re.compile(_bonn.THEMA.kandidat.pattern + r"|Haushalt|Finanz|Steuer|Gebühr", re.I),
    farben=_bonn.THEMA.farben, symbol=_bonn.THEMA.symbol, haushalt_pb=("57", "61"),
    pruefung_text=geprueft(31, 8, 13, 3, 5, 6),
)
