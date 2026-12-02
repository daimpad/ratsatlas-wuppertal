"""Themenseite „Beteiligung, Integration und Internationales“ für Wuppertal
(thema/beteiligung-integration-und-internationales/), Entscheidung 01.12.2026. In Bonn ohne eigene Seite; Stränge neu:
Bürgeranträge und Anregungen nach § 24 GO NRW (Regel wie topics.PARAGRAPH_24), Bürgerbeteiligung und Beiräte,
Integration und Zuwanderung; Städtepartnerschaften und Europa unter „Weitere“ (siehe INTERNATIONAL). Kein Produktbereich des Haushalts passt eindeutig.
Gerüst themenseiten/wuppertal.py."""
import re

from .wuppertal import geprueft, thema

PARAGRAPH_24 = re.compile(r"§ ?24 GO|Bürgerantrag|Bürgeranregung|Anregungen? und Beschwerden?", re.I)
BETEILIGUNG = re.compile(r"Bürgerbeteiligung|Beteiligungsverfahren|Öffentlichkeitsbeteiligung|Bürgerforum|Bürgerbudget|"
                         r"Bürgerrat|Beirat|Einwohnerfrage|Ehrenamt|bürgerschaftlich|Quartiersfonds|Partizipation|"
                         r"Beteiligung der Bürger", re.I)
INTEGRATION = re.compile(r"Integration|Migrant|Migration|Zuwander|Zugewandert|Einbürgerung|Sprachkurs|interkulturell|"
                         r"Diskriminierung|Rassismus|Antisemitismus|Vielfalt|Muslim|Chancengerechtigkeit|Sprachförder|"
                         r"Ausländerbehörde", re.I)
# Städtepartnerschaften und Europa: nach den Korrekturen der Prüfung (01.12.2026, ohne „Internationaler Tag …“) nur noch
# eine Vorlage ab 2020; kein eigener Strang, diese Vorlagen stehen unter „Weitere“. Das Muster bleibt für später.
INTERNATIONAL = re.compile(r"Partnerstadt|Partnerstädte|Städtepartner|Europa|Europäisch|\bEU\b|internationale[ns]? "
                           r"(?:Netzwerk|Zusammenarbeit|Partner|Beziehung|Kooperation)|Delegation|Städtenetzwerk", re.I)
GREMIEN = ("Ausschuss für Chancengerechtigkeit und Integration", "Beirat Bürgerbeteiligung", "Integrationsausschuss",
           "Integrationsrat")

THEMA = thema(
    key="beteiligung", pfad="thema/beteiligung-integration-und-internationales/",
    titel="Beteiligung, Integration und Internationales",
    gegenstaende="Bürgeranträge nach § 24 GO NRW, Bürgerbeteiligung und Beiräte, Integration und Zuwanderung",
    straenge=[
        ("buergerantraege", "Bürgeranträge und Anregungen (§ 24 GO NRW)",
         "Bürgerantrag, Bürgeranregung oder Anregungen und Beschwerden nach § 24 GO NRW", PARAGRAPH_24),
        ("beteiligung", "Bürgerbeteiligung und Beiräte",
         "Bürgerbeteiligung, Öffentlichkeitsbeteiligung, Bürgerforum, Bürgerbudget, Beirat oder Ehrenamt", BETEILIGUNG),
        ("integration", "Integration und Zuwanderung",
         "Integration, Migration, Zuwanderung, Einbürgerung, Sprachkurse, Diskriminierung oder Vielfalt", INTEGRATION),
    ],
    gremien=GREMIEN, bahn_text="Integrationsrat und Beirat Bürgerbeteiligung",
    kandidat=re.compile(r"Beteiligung|Bürger|Einwohner|Integration|Migration|Partnerstadt|Europa|International|Beirat",
                        re.I),
    farben=("#4338ca", "#6366f1", "#a5b4fc"),
    symbol='<path d="M4 5h11v8H8l-4 3z"/><path d="M15 9h5v8l-3-2h-6v-2"/>',
    pruefung_text=geprueft(30, 12, 7, 5, 0, 6),
)
