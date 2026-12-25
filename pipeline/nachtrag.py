"""Nachtrag: Antworten der OParl-Schnittstelle, die der Auftraggeber im Browser geöffnet hat, in den Bestand
einspielen. Übergangsweg, solange der automatische Abruf an der Browserprüfung vor oparl.wuppertal.de scheitert
(HTTP 403, `cf-mitigated: challenge`, festgestellt 24.12.2026; Auswahl des Auftraggebers). Kein Schritt stellt eine
Anfrage oder umgeht die Prüfung.

1. `python3 -m pipeline nachtrag-adressen` nennt die Adressen, mit denen man beginnt.
2. `python3 -m pipeline nachtrag-kuerzen` (Arbeitsumgebung) liest die Rohdateien aus config.NACHTRAG_ROH (nie
   versioniert) und schreibt config.NACHTRAG, die einzige versionierte Datei mit Ratsdaten (Ausnahme, Entscheidung des
   Auftraggebers 25.12.2026, bis der Abruf wieder läuft). Darin stehen nur die Felder, die der Aufbau liest: keine Namen
   von Dateien und Tagesordnungspunkten (dort können Personen stehen), keine Hausnummern in Titeln aus der
   Einwohnerschaft, der Bauaufsicht und dem Umweltschutz (wie maske.py). Eine gespeicherte Prüfseite („Just a
   moment…“), anderes HTML, unlesbares JSON oder Objekte einer anderen Quelle brechen ab, bevor etwas geschrieben wird.
   Ein weiterer Durchgang ergänzt die Datei; in den Rohordner gehören nur die Dateien eines Durchgangs, sonst täuscht
   eine alte Seite 2 über eine fehlende hinweg. Fehlende Beratungen unveränderter Vorlagen stehen nur in der Liste ohne
   `modified_since`; mit RATSATLAS_NACHTRAG_SEIT bleiben davon nur Vorlagen mit einer Beratung in einer Sitzung des
   Nachtrags.
3. `python3 -m pipeline nachtrag` (GitHub Actions, nach dem Sichern des Abrufstands) führt config.NACHTRAG mit dem
   Bestand zusammen. Vorhandenes wird nur durch eine neuere Fassung ersetzt (`modified`, bei Gleichstand neue Beratungen), der Schritt ist daher beliebig
   wiederholbar, und ein später gelungener Abruf wird nicht überschrieben. Zeitraum und Beratungen wie beim Abruf
   (sessionnet). Der Abrufzustand bleibt unverändert: Der nächste gelungene Abruf holt alles seit dem letzten eigenen
   Abruf erneut. In STAND.json zählt `abruf_ok` weiter als letzter vollständiger Abruf; `papers` trägt den Zeitpunkt, zu
   dem die Antworten geöffnet wurden, nicht den des Laufs. `aenderungen` läuft danach nicht: Der Vorstand gehört zum
   eigenen Abruf, sonst entstünde das Protokoll jede Nacht neu mit falschem Datum.
Nach dem ersten gelungenen Abruf ist config.NACHTRAG überholt und wird gelöscht."""
import csv
import json
from datetime import datetime, timedelta, timezone

from . import config, maske, referenz, sessionnet
from .fetch import _write

LISTEN = {"papers": "Vorlagen", "meetings": "Sitzungen"}
# Felder, die build.py, aenderungen.py und sessionnet.py lesen
FELDER = {"papers": ("id", "reference", "name", "paperType", "date", "created", "modified", "deleted", "web",
                     "underDirectionOf", "superordinatedPaper", "subordinatedPaper"),
          "meetings": ("id", "name", "meetingState", "cancelled", "start", "end", "organization", "web", "created",
                       "modified", "deleted")}
BERATUNG = ("id", "meeting", "agendaItem", "organization", "role", "authoritative")
DATEI = ("id", "accessUrl", "downloadUrl", "mimeType", "date", "modified", "deleted")
TOP = ("id", "number", "result", "public", "consultation", "created", "modified")
AEMTER = config.ROOT / "explore" / "ergebnisse" / "aemter.tsv"
PRUEFSEITE = ("just a moment", "challenges.cloudflare.com", "cf-chl")


class NachtragUngueltig(ValueError):
    """Eine Datei ist kein brauchbarer Nachtrag; es wurde nichts geschrieben."""


def _basis():
    """Adresse des Bodys ohne Schema: Die Kennungen der Quelle beginnen mit http://, die Abrufe mit https://."""
    return config.OPARL_BODY.partition("://")[2].rstrip("/") + "/"


def _liste_von(kennung):
    """„papers“ oder „meetings“ einer Kennung oder Listenadresse dieses Bodys, sonst None."""
    if not isinstance(kennung, str) or not kennung.partition("://")[2].startswith(_basis()):
        return None
    name = kennung.partition("://")[2][len(_basis()):].replace("?", "/").split("/")[0]
    return name if name in LISTEN else None


def _https(url):
    return "https://" + url.partition("://")[2] if config.OPARL_BODY.startswith("https://") else url


def _lesen(pfad):
    """(Liste, Objekte, Seitenzahl, Folgeadresse) einer Datei; ohne Seitenzahl bei einzelnen Objekten."""
    text = pfad.read_text(encoding="utf-8-sig", errors="replace")
    if any(z in text[:20000].lower() for z in PRUEFSEITE):
        raise NachtragUngueltig(f"{pfad.name}: gespeicherte Browserprüfung statt der Daten; die Seite nach bestandener "
                                "Prüfung erneut speichern")
    try:
        d = json.loads(text)
    except (ValueError, RecursionError) as e:
        art = "HTML-Seite" if text.lstrip().startswith("<") else "kein lesbares JSON"
        raise NachtragUngueltig(f"{pfad.name}: {art}; bitte die Rohdaten speichern (Seite speichern als …)") from e
    seite = folge = None
    if isinstance(d, dict) and isinstance(d.get("data"), list):
        objekte = d["data"]
        links = d.get("links") if isinstance(d.get("links"), dict) else {}
        folge = links["next"] if isinstance(links.get("next"), str) else None
        blatt = d["pagination"].get("currentPage") if isinstance(d.get("pagination"), dict) else None
        seite = blatt if isinstance(blatt, int) else _seite(links["self"] if isinstance(links.get("self"), str) else "")
    else:
        objekte = [d]
    namen = {_liste_von(o.get("id")) if isinstance(o, dict) else None for o in objekte}
    if None in namen or len(namen) > 1:
        raise NachtragUngueltig(f"{pfad.name}: keine Vorlagen oder Sitzungen aus {config.OPARL_BODY}")
    return (namen.pop() if namen else None), objekte, seite, folge


def _geaendert(objekt):
    """Jüngste Änderung eines Objekts, bei Sitzungen samt Tagesordnungspunkten: Die Quelle trägt Ergebnisse nach, ohne
    `modified` der Sitzung zu ändern (Rat vom 21.12.2026: Sitzung 14.12., Ergebnisse 22.12.). None, wenn unlesbar."""
    eigen = sessionnet._zeit(objekt.get("modified"))
    tops = [sessionnet._zeit(t.get("modified")) for t in objekt.get("agendaItem") or [] if isinstance(t, dict)]
    return max([eigen, *(t for t in tops if t)]) if eigen else None


def _termine(objekt):
    return {(c.get("id"), c.get("meeting"), c.get("agendaItem")) for c in objekt.get("consultation") or []
            if isinstance(c, dict)}


def _neuer(neu, alt):
    """Ersetzt `neu` die vorhandene Fassung? Bei unlesbarem Zeitpunkt nur, wenn es noch keine Fassung gibt. Bei gleichem
    Zeitpunkt entscheidet die Beratungsfolge: Die Quelle ergänzt Beratungen, ohne `modified` der Vorlage zu ändern
    (gemessen 25.12.2026)."""
    if alt is None:
        return True
    a, n = _geaendert(alt), _geaendert(neu)
    if a is None or n is None:
        return False
    return n > a or (n == a and bool(_termine(neu) - _termine(alt)))


def _auswahl(objekte, bestand):
    """Je Kennung die neueste Fassung, soweit neuer als der Bestand."""
    wahl = {}
    for o in objekte:
        if _neuer(o, wahl.get(o["id"], bestand.get(o["id"]))):
            wahl[o["id"]] = o
    return list(wahl.values())


def _seite(url):
    """Seitenzahl einer Listenadresse (ohne `page`: 1)."""
    teil = [t[5:] for t in url.partition("?")[2].split("&") if t.startswith("page=")]
    return int(teil[0]) if teil and teil[0].isdigit() else 1


def startadresse(seit=None):
    """Vorlagen, die seit dem letzten eigenen Abruf (abzüglich der Überlappung) geändert wurden. Ohne Abrufzustand
    (Arbeitsumgebung) muss RATSATLAS_NACHTRAG_SEIT den Zeitpunkt nennen."""
    seit = seit or config.NACHTRAG_SEIT or sessionnet._zustand().get("papers")
    t = sessionnet._zeit(seit)
    if t is None:
        raise SystemExit("Kein Zeitpunkt des letzten Abrufs: RATSATLAS_NACHTRAG_SEIT setzen, z. B. "
                         "2026-12-09T22:00:00+00:00")
    t = t.astimezone(timezone.utc) - (timedelta() if config.NACHTRAG_SEIT else sessionnet.UEBERLAPPUNG)
    return sessionnet._mit_parametern(f"{config.OPARL_BODY}/papers",
                                      modified_since=t.strftime("%Y-%m-%dT%H:%M:%S+00:00"))


def adressen():
    a = startadresse()
    print("Im Browser öffnen, „Kopieren“ und als Datei speichern:\n  " + a + "\n  " + a.replace("/papers?", "/meetings?"))


def _seit():
    return sessionnet._zeit(config.NACHTRAG_SEIT) if config.NACHTRAG_SEIT else None


def _aelter(objekt, seit):
    """Zuletzt vor `seit` geändert? Nur eine Listenseite ohne `modified_since` enthält solche Objekte."""
    t = _geaendert(objekt)
    return bool(seit and t and t < seit)


def _gebraucht(papers, vorhanden, meetings):
    """Vorlagen für den Nachtrag. Aus einer Liste ohne `modified_since` (fehlende Beratungen, _neuer) nur die mit einer
    Beratung in einer Sitzung des Nachtrags: so wenig Ratsdaten im Repository wie nötig."""
    seit, sitzungen = _seit(), {m["id"] for m in meetings}
    return [p for p in papers if not _aelter(p, seit) or p["id"] in vorhanden
            or any(c.get("meeting") in sitzungen for c in p["consultation"])]


def _fehlende_seiten(seiten):
    """Folgeseiten der Listen, die nicht unter den Dateien sind; `seiten`: (Liste, Seitenzahl, Folgeadresse). Den
    Filter `modified_since` gibt die Quelle in Folgeadressen womöglich nicht oder unkodiert weiter (sessionnet.
    _filter_in_folgeadresse), er wird deshalb aus der Startadresse ergänzt."""
    da = {(name, n) for name, n, _ in seiten}
    fehlt = sorted(((name, _seite(f), f) for name, _, f in seiten if f and (name, _seite(f)) not in da),
                   key=lambda x: (x[0] != "papers", x[1]))
    try:
        gesetzt = startadresse().partition("?")[2]
    except SystemExit:
        return [_https(f) for _, _, f in fehlt]
    return [f"{config.OPARL_BODY}/{name}?{gesetzt}&page={n}" for name, n, _ in fehlt]


def _verweis(wert):
    """Eingebettete Objekte (etwa eine verknüpfte Vorlage mit Titel) nur als Kennung."""
    if isinstance(wert, list):
        return [_verweis(w) for w in wert]
    return wert.get("id") if isinstance(wert, dict) else wert


def _teil(objekt, felder):
    return {k: _verweis(objekt[k]) for k in felder if objekt.get(k) is not None}


def _teile(liste, felder):
    return [_teil(x, felder) for x in liste or [] if isinstance(x, dict)]


def _maskiert(papers):
    """Titel ohne Hausnummer nach maske.py. Die Datenbank mit allen Beziehungen fehlt hier: Betroffen sind Vorlagen aus
    der Einwohnerschaft (Titel, Vorlagenart), mit einem Amt nach maske.AMT_PRIVAT und alle mit derselben Stammnummer."""
    with open(AEMTER, encoding="utf-8", newline="") as f:
        privat = {z["id"] for z in csv.DictReader(f, delimiter="\t") if maske.AMT_PRIVAT.match(z["name"])}
    def stamm(p):
        r = referenz.zerlege(p.get("reference"))
        return r.basis if r else p.get("reference")

    betroffen = {stamm(p) for p in papers
                 if maske.EINGABE.search(p.get("name") or "") or p.get("paperType") in maske.EINWOHNER
                 or privat & set(p.get("underDirectionOf") or [])}
    m = maske.Maske(p.get("reference") for p in papers if stamm(p) in betroffen)
    return [{**p, "name": m(p.get("name"), p.get("reference"))} for p in papers]


def _roh_lesen():
    """Alle Rohdateien geprüft: ({Liste: Objekte}, Listenseiten, Zeitpunkt der ältesten Datei)."""
    dateien = sorted(config.NACHTRAG_ROH.glob("*.json")) if config.NACHTRAG_ROH.is_dir() else []
    if not dateien:
        raise SystemExit(f"Keine Dateien in {config.NACHTRAG_ROH}")
    gelesen, seiten = {k: [] for k in LISTEN}, []
    for pfad in dateien:
        name, objekte, seite, folge = _lesen(pfad)
        if name:
            gelesen[name] += objekte
        if name and seite:   # Listenseite, kein einzelnes Objekt
            if any(_aelter(o, _seit()) for o in objekte):   # Liste ohne Filter: nur die gewünschten Seiten, kein Ende
                folge = None
            seiten.append((name, seite, folge))
    zeit = datetime.fromtimestamp(min(p.stat().st_mtime for p in dateien), timezone.utc)
    return gelesen, seiten, zeit.isoformat(timespec="seconds")


def _nachtrag():
    return json.loads(config.NACHTRAG.read_text(encoding="utf-8")) if config.NACHTRAG.exists() else {}


def kuerzen():
    """Schritt 2: Rohdateien prüfen, kürzen und mit einem vorhandenen Nachtrag zusammenführen."""
    gelesen, seiten, zeit = _roh_lesen()
    papers = [{**_teil(p, FELDER["papers"]), "consultation": _teile(p.get("consultation"), BERATUNG),
               "auxiliaryFile": _teile(p.get("auxiliaryFile"), DATEI)} for p in gelesen["papers"]]
    meetings = [{**_teil(m, FELDER["meetings"]), "agendaItem": _teile(m.get("agendaItem"), TOP)}
                for m in gelesen["meetings"]]
    alt, neu = _nachtrag(), {"papers": _maskiert(papers), "meetings": meetings}
    ergebnis = {"abgerufen": max(zeit, alt.get("abgerufen") or ""),
                "quelle": f"Ratsinformationssystem der Stadt {config.STADT_NAME} (OParl-API), im Browser geöffnet; Felder "
                          "gekürzt, Hausnummern in Titeln aus der Einwohnerschaft ausgelassen",
                "lizenz": "Nutzung mündlich zugesagt, schriftliche Bestätigung und Lizenz ausstehend",
                "papers": [], "meetings": []}
    for name in ("meetings", "papers"):   # Sitzungen zuerst: Sie bestimmen die gebrauchten Vorlagen
        stand = {o["id"]: o for o in alt.get(name) or []}
        if name == "papers":
            neu[name] = _gebraucht(neu[name], stand, ergebnis["meetings"])
        stand.update({o["id"]: o for o in _auswahl(neu[name], stand)})
        ergebnis[name] = [stand[k] for k in sorted(stand)]
    config.NACHTRAG.parent.mkdir(parents=True, exist_ok=True)
    _write(config.NACHTRAG, json.dumps(ergebnis, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(ergebnis['papers'])} Vorlagen und {len(ergebnis['meetings'])} Sitzungen → {config.NACHTRAG}")
    fehlt = _fehlende_seiten(seiten)
    if fehlt:
        print("Noch fehlend:\n  " + "\n  ".join(fehlt))
    return fehlt


def einspielen():
    """Schritt 3: config.NACHTRAG mit dem Bestand zusammenführen; liefert die Zahlen des Laufs."""
    nachtrag = _nachtrag()
    if not nachtrag:
        print(f"Kein Nachtrag ({config.NACHTRAG}); Bestand unverändert.")
        return None
    if not config.PAPERS.exists():
        raise SystemExit(f"Fehlt: {config.PAPERS} – ein Nachtrag ergänzt nur einen vorhandenen Bestand.")
    fremd = [o.get("id") for name in LISTEN for o in nachtrag[name] if _liste_von(o.get("id")) != name]
    if fremd:
        raise NachtragUngueltig(f"{config.NACHTRAG.name}: fremde Kennungen {fremd[:3]}")
    neue = _auswahl(nachtrag["papers"], sessionnet._jsonl_lesen(config.PAPERS))
    papers, neu, geaendert, geloescht, draussen = sessionnet._zusammenfuehren(config.PAPERS, neue, voll=False,
                                                                              zeitraum=True)
    pfad = config.RAW / "meetings_roh.jsonl"
    sitzungen = sessionnet._jsonl_lesen(pfad)
    neue_sitzungen = _auswahl(nachtrag["meetings"], sitzungen)
    sitzungen.update({m["id"]: m for m in neue_sitzungen})
    if neue or neue_sitzungen:
        _write(config.PAPERS, "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in papers))
        _write(pfad, "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in sitzungen.values()))
        sessionnet.beratungen(papers, sessionnet.sitzungen_kurz(sitzungen.values()))
        # `papers` nach `abruf_ok`: Die Seite nennt den Datenstand dann „teilweise aktualisiert“ (export._abruf_teilweise)
        sessionnet._stand_setzen(papers=nachtrag["abgerufen"], nachtrag={
            "zeit": nachtrag["abgerufen"], "vorlagen": len(neue), "sitzungen": len(neue_sitzungen)})
    fehlt = [_https(k) for k in sessionnet.sitzungsverweise(neue) if k not in sitzungen and _liste_von(k) == "meetings"]
    print(f"Nachtrag vom {nachtrag['abgerufen']}: {neu} neue, {geaendert} geänderte, {geloescht} gelöschte Vorlagen, "
          f"{draussen} außerhalb des Zeitraums; {len(neue_sitzungen)} neue oder geänderte Sitzungen.")
    if fehlt:
        print("Unbekannte Sitzungen, im Browser zu öffnen:\n  " + "\n  ".join(fehlt))
    return {"neu": neu, "geaendert": geaendert, "sitzungen": len(neue_sitzungen), "fehlt": fehlt}
