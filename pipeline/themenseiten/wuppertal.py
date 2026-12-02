"""Gemeinsames Gerüst der Wuppertaler Themenseiten (Entscheidung des Auftraggebers 01.12.2026: alle neun weiteren
Themen der Themenzuordnung nach dem Muster von „Verkehr und Mobilität“, Freigabe je Seite nach der Prüfung von Hand,
Haushalt je Thema aus dem Haushaltsplan 2026/2027).

Jede Seite folgt dem Pilot (themenseiten/verkehr_wuppertal.py): Vorlagen seit Beginn der Wahlperiode 2025–2030 im
Vordergrund, die der Wahlperiode 2020–2025 je Strang eingeklappt; Stränge nach Wörtern im Titel innerhalb der
abgeleiteten Themenzuordnung (topics.py mit pipeline/themen_wuppertal.tsv), der letzte Strang „Weitere“ nach
Stadtbezirk. Die Stränge sind aus den Bonner Fassungen (themenseiten/<thema>.py) abgeleitet und auf Wuppertaler
Ämter, Ausschüsse und Begriffe umgestellt. Keine Bewertung, keine Beträge je Vorlage, keine Zitate."""
import re
from datetime import date

from ..dossier import Regel, Thema

SEIT = "2025-11-01"        # Beginn der Wahlperiode 2025–2030 (Kommunalwahl 14.09.2025; Gremien ab 01.11.2025)
FRUEHER_AB = "2020-01-01"  # Zeitraum des Ratsatlas (CLAUDE.md 2)
ACHSE = (date(2025, 11, 1), date(2027, 4, 1), date(2026, 12, 1), 0.7)
RAT = ("Rat der Stadt Wuppertal", "Hauptausschuss", "Haupt- und Personalausschuss")
# Formalia der Gremien (wie topics.FORMALIA, Prüfung 01.12.2026) und Sammellisten; „Nachbesetzung“ und die Wahl
# sachkundiger Einwohnerinnen und Einwohner nach der Durchsicht der Verkehrsseite (01.12.2026); Umbesetzung, Neuberufung,
# Benennung eines Prüfers, Bestellung von Beiratsmitgliedern, Gültigkeit der Wahl (zweite Stichprobe, 02.12.2026)
FORMALIA = (r"Schriftführ|Sitzungstermin|Sitzungskalender|Besetzung (?:des|der|von) |(?:Neu|Nach|Um)besetzung|"
            r"Neuberufung|Gültigkeit der Wahl|Benennung (?:eines|einer|von|der|des) (?:\w+ )?Prüfer|"
            r"Gremienbesetzung|Besetzung (?:Beirat|Ausschuss)|Wahl der [Ss]achkundigen|sachkundige|"
            r"Wahl (?:des|der)[ /].{0,20}Vorsitz|stellvertretenden Vorsitz|Wahl (?:einer|eines|eine/)|"
            r"Verpflichtung (?:von|der) Mitglied|Abberufung|Bestellung (?:der|von|des|eines|einer) (?:Delegierten|"
            r"Vertreter|Wirtschaftsprüfer|Abschlussprüfer|\w*Mitglied)|Bildung (?:des|der|eines|einer) \w*(?:beirat|"
            r"ausschuss|kommission)|Wahl eines Beigeordneten|Tagesordnungspunkte? in nicht ?öffentlicher Sitzung")
NICHT_GEZEIGT = [
    "<strong>Beträge:</strong> Kosten einzelner Vorlagen stehen in deren Dokumenten, nicht in den Daten des "
    "Ratsinformationssystems. Die Seite übernimmt keine Beträge je Vorlage.",
    "<strong>Örtliche Vorgänge</strong> stehen im Strang „Weitere“ nach Stadtbezirk, ohne Hausnummern; einzelne "
    "Straßen und Orte zeigt die Karte.",
    "<strong>Nichtöffentliche Beratungen</strong> und Vorlagen außerhalb der Themenzuordnung fehlen.",
]
PRUEFUNG_OFFEN = "Die Zuordnung wird an einer Stichprobe von Hand geprüft; das Ergebnis steht hier, sobald es vorliegt."


def geprueft(n, passend, teilweise, unpassend, fehlt, gegenprobe):
    """Text zum Ergebnis der Prüfung von Hand (Stichprobe vom 01.12.2026, Urteile übernommen vom Auftraggeber)."""
    return (f"Geprüft an {n} zufällig gezogenen Vorlagen (01.12.2026): {passend} passend, {teilweise} teilweise, "
            f"{unpassend} unpassend, in der Gegenprobe {fehlt} von {gegenprobe} fehlend; die Regeln sind danach "
            "berichtigt.")


def thema(key, pfad, titel, gegenstaende, straenge, gremien, bahn_text, kandidat, farben, symbol,
          haushalt_pb=(), ausschluss=None, zusatz_regeln=(), pruefung_text=PRUEFUNG_OFFEN):
    """Themenseite nach dem Wuppertaler Muster.
    - straenge: [(Schlüssel, Titel, Regel in Worten, Muster im Titel)] ohne „Weitere“; die Reihenfolge ist die der
      Regeln (der erste passende Strang gilt)
    - gremien: Fachausschüsse und Beiräte des Themas (alte und neue Namen); eigene Bahn im Bild, nächste Sitzungen
    - gegenstaende: Aufzählung für Einleitung und Beschreibung („Kitas, Spielplätze, …“)
    - zusatz_regeln: weitere Regeln (z. B. Tempo außerhalb der Themenzuordnung), nach den Strängen, vor „Weitere“"""
    weitere = ("weitere", f"Weitere Vorlagen zu {titel}",
               f"Thema {titel} ohne die Merkmale der anderen Stränge; nach Stadtbezirk")
    regeln = [Regel(k, thema=key, titel=rx) for k, _, _, rx in straenge]
    regeln += list(zusatz_regeln) + [Regel("weitere", thema=key)]
    ausschluss_rx = re.compile(FORMALIA + (f"|{ausschluss}" if ausschluss else ""), re.I)
    alle = [s[0] for s in straenge] + ["weitere"]
    return Thema(
        key=key,
        pfad=pfad,
        titel=titel,
        lead=f"Welche Vorlagen und Verfahren betreffen {titel} in Wuppertal – {gegenstaende}? Diese Seite ordnet "
             "Vorlagen aus dem Ratsinformationssystem seit Beginn der Wahlperiode ({seit}) und zeigt, wann und wo "
             "darüber beraten wird. Vorlagen der Wahlperiode 2020–2025 stehen eingeklappt je Strang.",
        seo_text=f"{titel} in Wuppertal: {{n}} Vorlagen aus dem Ratsinformationssystem zu {gegenstaende}, mit den "
                 "nächsten Sitzungen.",
        seit=SEIT,
        frueher_ab=FRUEHER_AB,
        frueher_text="Wahlperiode 2020–2025",
        straenge=[(k, t, f"Thema {titel}, und der Titel nennt {worte}") for k, t, worte, _ in straenge] + [weitere],
        regeln=regeln,
        ausschluss=ausschluss_rx,
        nach_bezirk=frozenset({"weitere"}),
        punkt_straenge=tuple(alle),
        punkt_gremien=RAT + tuple(gremien),
        bahnen=[("bv", "Bezirksvertretungen"), ("aus", bahn_text), ("fach", "andere Ausschüsse"),
                ("finanz", "Finanzausschuss"), ("rat", "Hauptausschuss, Rat")],
        bahn_gremien={"aus": tuple(gremien)},
        sitzungen=tuple(gremien) + RAT,
        sitzungen_je_gremium=2,
        achse=ACHSE,
        hinweis="Zuordnung zu den Strängen abgeleitet (feste Regeln aus der Themenzuordnung und Wörtern im Titel, je "
                "Vorlage mit Grund)",
        bild_titel=f"Zeitleiste: {titel} in Rat, Hauptausschuss und {bahn_text}",
        feed_text=f"zu {titel}",
        pruefung_text=pruefung_text,
        nicht_gezeigt=list(NICHT_GEZEIGT),
        stichprobe_je_strang={k: 5 for k in alle},
        stichprobe_ohne=6,
        kandidat=kandidat,
        farben=farben,
        symbol=symbol,
        haushalt_pb=tuple(haushalt_pb),
    )
