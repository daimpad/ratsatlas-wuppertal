"""Prozessebene: Schritte je Vorlage mit Evidenzstatus (PROMPT_prozessebene_v0.1, Abschnitt 3–4).

Evidenzstatus
- belegt            Schritt ist als Datenobjekt in einer Quelle vorhanden (OParl-API der Stadt)
- abgeleitet        aus Quelldaten erschlossen (Verknüpfung von Beratung und Sitzung, Textmuster, Vererbung)
- soll              nach Regelwerk zu erwarten, nicht dokumentiert (Soll-Modell noch nicht formalisiert)
- nicht_öffentlich  findet regelmäßig statt, ist extern nicht einsehbar
- unklar            aus öffentlichen Quellen nicht bestimmbar

Lücken werden als eigene Schritte ausgegeben, nicht weggelassen.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from . import config
from .actors import kategorie

BERLIN = ZoneInfo("Europe/Berlin")

# Vorlagenarten aus Bonn (SONDER_TYPES, NICHTOEFFENTLICH_TYPE und die Mengen aus actors.py); Wuppertaler Namen nach
# Messstufe 5 (paperType). Bis dahin gelten Wuppertaler Arten meist als „sonstige“ (initiation_kind).
SONDER_TYPES = {
    "Dringlichkeitsentscheidung OB": "Dringlichkeitsentscheidung der Oberbürgermeisterin bzw. des Oberbürgermeisters",
    "Dringlichkeitsentscheidung BV": "Dringlichkeitsentscheidung in der Bezirksvertretung",
    "Eilentscheidung HA": "Eilentscheidung im Hauptausschuss",
}
NICHTOEFFENTLICH_TYPE = "Tagesordnungspunkte in nichtöffentlicher Sitzung"
# Ergebnisse, nach denen die Vorlage erneut beraten wird. Wuppertaler Wortlaute (Messung 01.12.2026, 17.878 TOPs ab
# 2020): „vertagen“ (792), „zurückgestellt“ (65), „abgesetzt“ (92) galten mit den Bonner und Kölner Wortlauten als
# abschließend, bei einer entscheidenden Beratung als Entscheidung. Abweichung für den gemeinsamen Kern: dort fehlen sie.
SCHLEIFE = ("vertagt", "verwiesen", "nicht aufgenommen", "weitere Lesung", "vertagen", "zurückgestellt", "abgesetzt")
# Ergebnisse, die eine Beratung abschließen, ohne dass das Gremium entschieden hat (Code-Prüfung 24.10.2026:
# „nicht abgestimmt“ einer entscheidenden Beratung galt als Entscheidung, 326 Vorlagen). Wuppertal: „Entgegennahme
# ohne Beschluss“ (4.340 TOPs) und „zurückgezogen“ (105 TOPs, eigener Stand ZURUECKGEZOGEN).
KEIN_BESCHLUSS = ("nicht abgestimmt", "ohne Votum", "ohne Beschluss", "zurückgezogen")
# Ergebnis, das die Vorlage beendet, ohne dass entschieden wurde (Entscheidung des Auftraggebers 01.12.2026)
ZURUECKGEZOGEN = "zurückgezogen"
VOLLZUG = ("beschlossen",)

# Erläuterungen; in den Exporten steht nur der Schlüssel (`note`), die Texte stehen in der Seite.
NOTES = {
    "sonderweg": "Sonderweg: Entscheidung vor der Beratung, nachträgliche Genehmigung durch das Gremium.",
    "vorbereitung": "Erarbeitung, Mitzeichnung und Freigabe der Vorlage in der Verwaltung sind von "
                    "außen nicht einsehbar.",
    "datum": "Datum der Vorlage laut Ratsinformationssystem; ob es Erstellung, Freigabe oder "
             "Veröffentlichung bezeichnet, ist nicht dokumentiert.",
    "ohne_sitzung": "Beratung ist vorgesehen; Sitzung und Ergebnis sind (noch) nicht verknüpft.",
    "vollzug": "Ob und wann der Beschluss umgesetzt ist, steht in der Beschlusskontrolle; dafür gibt "
               "es keine öffentliche Schnittstelle.",
    "nichtoeffentlich": "Der Tagesordnungspunkt wurde nichtöffentlich beraten; Inhalte sind nicht einsehbar.",
    "referenz": "Zuordnung aus der Vorlagennummer abgeleitet: gleiche Grundnummer mit Zusatz (z. B. „/1-A“). Die "
                "Bedeutung des Zusatzes ist in der Quelle nicht dokumentiert; die Lesart ist eine Annahme.",
    "datum_vor_vorlage": "Dieser Schritt liegt vor dem angegebenen Datum der Vorlage; die Quelle erklärt "
                         "die Abweichung nicht.",
}


# Platzhalter statt einer Beratungsrolle: Reihe aus Binde- oder Gedankenstrichen (Messstufe 5: 24-mal
# „--------------------------------------------------“, explore/ergebnisse/oparl_beratungsrollen.tsv)
STRICHE = frozenset("-‐‑‒–—―−")


def rolle(wert):
    """Beratungsrolle für Anzeige und Export: eine Strichreihe (nur Striche, ggf. mit Leerraum) gilt als „keine Rolle
    angegeben“ und wird None; alles andere bleibt wörtlich. Die Rohdaten (Cache, Datenbank, Änderungsprotokoll)
    behalten den Wert der Quelle."""
    if wert is None:
        return None
    zeichen = set(str(wert)) - set(" \t\r\n ")
    return None if not zeichen or zeichen <= STRICHE else wert


# Rollen, mit denen ein Gremium entscheidet (Entscheidung des Auftraggebers 25.12.2026). Das OParl-Feld `authoritative`
# taugt in Wuppertal nicht dafür: Es steht auch bei 5.267 von 6.127 Beratungen „Empfehlung/Anhörung“ und fehlt bei fast
# allen Entscheidungen des Rates vom 21.12.2026 (gezählt am 25.12.2026). Abweichung für den gemeinsamen Kern.
ENTSCHEIDUNGSROLLEN = frozenset({"Entscheidung", "Genehmigung einer Dringlichkeitsentscheidung"})


def entscheidend(rolle_quelle):
    """Entscheidet das Gremium in dieser Beratung? Maßgeblich ist allein die Beratungsrolle; ohne Rolle: nein."""
    return (rolle_quelle or "").strip() in ENTSCHEIDUNGSROLLEN


def local_day(ts):
    """Kalendertag in Europe/Berlin; Sitzungszeiten können in UTC stehen (z. B. 22:30Z = 00:30 Uhr)."""
    if not ts:
        return None
    if len(ts) == 10:
        return ts
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return (dt.astimezone(BERLIN) if dt.tzinfo else dt).date().isoformat()


def is_final(result):
    """Ergebnis, das die Beratung abschließt (nicht vertagt, verwiesen, nicht aufgenommen)."""
    return bool(result) and not any(k in result for k in SCHLEIFE)


def initiation_kind(paper_type):
    if paper_type in SONDER_TYPES:
        return "sonderweg"
    if paper_type == NICHTOEFFENTLICH_TYPE:
        return "nichtoeffentlich"
    kat = kategorie(paper_type)
    if kat == "einwohner":
        return "einwohner"
    if kat == "politik":
        return "anfrage" if "anfrage" in paper_type.lower() else "antrag"
    if kat == "verwaltung":
        return "verwaltung"
    return "sonstige"


def steps(p):
    """Schrittfolge einer exportierten Vorlage (dict aus export._paper_detail)."""
    kind = initiation_kind(p["paper_type"])
    out = [{
        "typ": "initiierung", "label": p["paper_type"], "status": "belegt",
        "date": None, "source": config.QUELLE_OPARL, "source_object": p["source_object"],
        "note": "sonderweg" if p["paper_type"] in SONDER_TYPES else None,
        "actors": [o["actor"] for o in p["originators"]],
        "actors_status": "abgeleitet" if p["originators"] else None,
    }]
    if kind in ("verwaltung", "sonderweg"):
        out.append({"typ": "vorbereitung", "label": "Verwaltungsinterne Vorbereitung",
                    "status": "nicht_öffentlich", "date": None, "note": "vorbereitung"})
    out.append({"typ": "veroeffentlichung", "label": "Datum der Vorlage", "status": "belegt",
                "date": p["date"], "source": config.QUELLE_OPARL, "source_object": p["source_object"],
                "note": "datum"})
    if kind == "nichtoeffentlich":
        out.append({"typ": "beratung", "label": "Nichtöffentliche Beratung", "status": "nicht_öffentlich",
                    "date": None, "note": "nichtoeffentlich"})

    decided = False
    for s in p["process"]:
        day = local_day(s["start_date"])
        step = {
            "typ": "entscheidung" if s["authoritative"] else "beratung",
            "label": s["gremium"] or "Gremium unbekannt", "role": s["role"],
            "status": "belegt", "source": config.QUELLE_OPARL,
            "date": day, "date_status": "abgeleitet" if day else "unklar",
            "date_source": config.QUELLE_SITZUNG if day else None,
            "number": s["number"], "result": s["result"], "stand": s["status"],
            "result_source": config.QUELLE_SITZUNG if s["result"] or s["number"] else None,
            "note": None if day or s["result"] else "ohne_sitzung",
        }
        if day and p["date"] and day < p["date"]:
            step["note"] = "datum_vor_vorlage"
        if s["result"] and any(k in s["result"] for k in SCHLEIFE):
            step["schleife"] = True
        if s["authoritative"] and s["result"] and any(k in s["result"] for k in VOLLZUG):
            decided = True
        out.append(step)

    for sub in p["subordinated"]:
        early = sub.get("date") and p["date"] and sub["date"] < p["date"]
        # aus der Referenz abgeleitete Folgevorlage (pipeline/referenz.py): Status „abgeleitet“, Zusatz als `hinweis`
        derived = bool(sub.get("derived"))
        out.append({"typ": "folgevorlage", "label": sub["paper_type"], "status": "abgeleitet" if derived else "belegt",
                    "date": sub.get("date"), "source": config.QUELLE_OPARL, "reference": sub["reference"],
                    "title": sub["name"], "method": sub.get("method") if derived else None,
                    "hinweis": sub.get("hinweis") if derived else None,
                    "note": "datum_vor_vorlage" if early else ("referenz" if derived else None)})
    if decided:
        out.append({"typ": "vollzug", "label": "Umsetzung durch die Verwaltung", "status": "unklar",
                    "date": None, "note": "vollzug"})

    # Datierte Schritte nach Datum; eine undatierte Beratung folgt der vorigen in der Beratungsfolge,
    # undatierte Folgevorlagen stehen am Ende
    head = [s for s in out if s["typ"] in ("initiierung", "vorbereitung")]
    tail = [s for s in out if s["typ"] == "vollzug"]
    mid = [s for s in out if s not in head and s not in tail]
    keys, carry = [], p["date"] or ""
    for i, s in enumerate(mid):
        if s["date"]:
            if s["typ"] in ("beratung", "entscheidung"):
                carry = s["date"]
            keys.append((s["date"], i))
        elif s["typ"] == "folgevorlage":
            keys.append(("9999", i))
        else:
            keys.append((carry, i))
    mid = [s for _, s in sorted(zip(keys, mid), key=lambda x: x[0])]
    return head + mid + tail


STAENDE = ("entschieden", "zurückgezogen", "beraten, ohne Entscheidung", "in Beratung", "offen", "ohne Beratungsfolge")


def stand(p):
    """Stand des Verfahrens (STAENDE):
    - entschieden: eine entscheidende Beratung (`entscheidend`, nach der Rolle) hat ein abschließendes Ergebnis
    - zurückgezogen: eine Beratung hat das Ergebnis „zurückgezogen“ und keine hat entschieden; ausstehende
      Beratungen zählen nicht mehr (Wuppertal, Entscheidung des Auftraggebers 01.12.2026)
    - beraten, ohne Entscheidung: alle Beratungen abgeschlossen, keine davon entscheidend
      (z. B. Mitteilungen und Stellungnahmen, die zur Kenntnis genommen wurden)
    - in Beratung: mindestens eine Beratung hat ein Ergebnis, andere stehen aus oder wurden vertagt
    - offen: noch keine Beratung mit Ergebnis"""
    s = p["process"]
    if not s:
        return "ohne Beratungsfolge"
    if any(x["authoritative"] and is_final(x["result"]) and not any(k in x["result"] for k in KEIN_BESCHLUSS)
           for x in s):
        return "entschieden"
    if any(x["result"] and ZURUECKGEZOGEN in x["result"] for x in s):
        return "zurückgezogen"
    if not any(x["result"] for x in s):
        return "offen"
    if any(not is_final(x["result"]) for x in s):
        return "in Beratung"
    return "beraten, ohne Entscheidung"


def path_key(p):
    """Weg einer Vorlage für die Aggregatdarstellung: Gremien mit Rolle (in der Beratungsfolge), dann
    das Ergebnis der entscheidenden Beratung (wörtlich aus der Quelle) oder ersatzweise der Stand."""
    stations = [f"{s['gremium'] or '?'} ({s['role'] or '?'})" for s in p["process"]]
    final = next((s["result"] for s in reversed(p["process"]) if s["authoritative"] and s["result"]), None)
    return tuple(stations), final or stand(p), "ergebnis" if final else "stand"
