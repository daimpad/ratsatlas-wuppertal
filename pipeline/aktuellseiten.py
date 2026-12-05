"""Unterseiten zum Block „Aktuell in Wuppertal“ im Startfenster, nach dem Ratsatlas Bonn (allris-test @185cecaf2, #249,
nur gelesen; Entscheidung des Auftraggebers 05.12.2026):

- neu-eingereicht/: alle Vorlagen aus ganz Wuppertal der letzten 30 Tage bis zum Datenstand, neueste zuerst, nach Tag
  gegliedert; je Vorlage Titel (maskiert wie überall), Art, Ort und Drucksache, verlinkt auf die Seite je Vorgang
  oder auf die Karte.
- naechste-sitzungen/: alle angekündigten, nicht abgesagten Sitzungen der nächsten 8 Wochen, nach Woche gegliedert;
  je Sitzung Gremium, Uhrzeit und Tagesordnung, sobald die Stadt sie veröffentlicht.

Wuppertaler Abweichungen von Bonn: keine berechnete Frist für Anträge (die Bonner Regel, 21 Tage nach GeschO §§ 26, 27,
ist für Wuppertal nicht belegt; Entscheidung 18.11.2026); Quellen mit dem Lizenzvermerk der Ratsdaten; unter
„Grenzen“ der Hinweis auf möglicherweise fehlende Sitzungen (Sitzungsliste nicht nach Datum geordnet, Messstufe 7) und
Monate ohne erfasste Sitzung zwischen dem Datenstand und der letzten angekündigten Sitzung.

Grundlage sind die Gebietsdateien und zeit.json aus dem Export; „heute“ ist der Tag des Datenstands
(index.json → aktuell.heute). Keine Erzeugungszeitpunkte (stabile Ausgabe)."""
import json
from collections import defaultdict
from datetime import date, timedelta
from html import escape

from . import config
from .export import slug
from .gebietsseiten import _date
from .vorgangsseiten import _karte, _vorlagen

ROOT = "../"
NEU_PFAD = "neu-eingereicht/"
SITZUNGEN_PFAD = "naechste-sitzungen/"
NEU_TAGE = 30
SITZUNGEN_TAGE = 56   # 8 Wochen
WOCHENTAG = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
MONAT = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
         "Dezember")
RIS = "https://ris.wuppertal.de/"
QUELLE = (f"Ratsinformationssystem der Stadt {config.STADT_NAME} (OParl-API; Nutzung mündlich zugesagt, schriftliche "
          "Bestätigung und Lizenz ausstehend)")


def _tag(iso):
    return f"{WOCHENTAG[date.fromisoformat(iso).weekday()]}, {_date(iso)}"


def _ort(key, namen):
    if not key or key.startswith("ohne:") or key not in namen:
        return "stadtweit"
    return namen[key]


def neue_vorlagen(base, heute):
    """Vorlagen der letzten NEU_TAGE Tage bis heute, neueste zuerst (wie export._aktuell: Datum, dann Drucksache)."""
    alle, gebiet, _ = _vorlagen(base)
    index = json.loads((base / "index.json").read_text(encoding="utf-8"))
    namen = {f"ortsteil:{o['slug']}": o["name"] for o in index["ortsteile"]}
    namen.update({f"bezirk:{b['slug']}": f"Stadtbezirk {b['name']}" for b in index["bezirke"]})
    ab = (date.fromisoformat(heute) - timedelta(days=NEU_TAGE - 1)).isoformat()
    liste = [{"reference": ref, "date": p["date"], "name": p.get("name"), "paper_type": p.get("paper_type"),
              "seite": bool(p.get("seite")), "gebiet": gebiet[ref], "ort": _ort(gebiet[ref], namen)}
             for ref, p in alle.items() if p.get("date") and ab <= p["date"] <= heute]
    return sorted(liste, key=lambda v: (v["date"], v["reference"]), reverse=True)


def _sitzungen(base):
    return json.loads((base / "zeit.json").read_text(encoding="utf-8")).get("meetings") or []


def naechste_sitzungen(base, heute):
    """Nicht abgesagte Sitzungen von heute bis SITZUNGEN_TAGE Tage voraus, nach Datum und Uhrzeit."""
    bis = (date.fromisoformat(heute) + timedelta(days=SITZUNGEN_TAGE)).isoformat()
    liste = [{"date": m["date"], "time": m.get("time"), "gremium": m.get("gremium") or m.get("name") or "Sitzung",
              "web": m.get("web")}
             for m in _sitzungen(base) if heute <= m["date"] <= bis and not m.get("cancelled")]
    return sorted(liste, key=lambda m: (m["date"], m["time"] or "", m["gremium"]))


HORIZONT_MONATE = 4   # Monate nach dem Datenstand, für die eine Lücke genannt wird (Sitzungskalender weiter voraus lückenhaft)


def monate_ohne_sitzung(base, heute):
    """Die HORIZONT_MONATE Monate nach dem Monat des Datenstands, in denen keine (nicht abgesagte) Sitzung erfasst ist,
    obwohl in einem späteren Monat eine angekündigt ist – als „JJJJ-MM“. Ein Befund über die Daten, keine Aussage über
    die Ursache (am 05.12.2026: März 2027)."""
    monate = {m["date"][:7] for m in _sitzungen(base) if m["date"] >= heute and not m.get("cancelled")}
    if not monate:
        return []
    j, mo = int(heute[:4]), int(heute[5:7])
    letzter, aus = max(monate), []
    for _ in range(HORIZONT_MONATE):
        j, mo = (j + 1, 1) if mo == 12 else (j, mo + 1)
        monat = f"{j:04d}-{mo:02d}"
        if monat >= letzter:
            break
        if monat not in monate:
            aus.append(monat)
    return aus


def _monat(jm):
    return f"{MONAT[int(jm[5:7]) - 1]} {jm[:4]}"


def _gruppen(eintraege, schluessel):
    gruppen = defaultdict(list)
    for e in eintraege:
        gruppen[schluessel(e["date"])].append(e)
    return gruppen


def _woche(iso):
    """Montag der Kalenderwoche."""
    d = date.fromisoformat(iso)
    return (d - timedelta(days=d.weekday())).isoformat()


# Symbole wie im Startfenster „Los geht's“ (site/index.html), hier eingebettet: Textseiten laden kein Symbolblatt
SYMBOL = {
    "doc": '<path d="M14 3H6.5A2.5 2.5 0 0 0 4 5.5v13A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V9z"/>'
           '<path d="M14 3v6h6M8 13h8M8 17h5"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "external": '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11'
                'A1.5 1.5 0 0 1 5.5 6H10"/>',
}


def _symbol(name):
    return (f'<svg class="akts-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{SYMBOL[name]}</svg>')


def _karte_kopf(symbol, titel, zusatz, anker):
    zusatz = f' <span class="akts-zusatz">· {zusatz}</span>' if zusatz else ""
    return f'<h2 class="akts-h" id="{anker}"><span class="akts-icon">{_symbol(symbol)}</span>{titel}{zusatz}</h2>'


def _vorlage(v):
    ziel = f"{ROOT}vorgang/{slug(v['reference'])}/" if v["seite"] else _karte(v["gebiet"], v["reference"]).replace("../../", ROOT)
    return (f'<li><a class="akts-titel" href="{escape(ziel)}">{escape(v["name"] or v["reference"])}</a>'
            f'<span class="akts-chips"><span class="akts-chip">{escape(v["paper_type"] or "Vorlage")}</span>'
            f'<span class="akts-chip akts-chip-ort">{escape(v["ort"])}</span>'
            f'<span class="akts-ref">Drucksache {escape(v["reference"])}</span></span></li>')


def _sicher(url):
    """Nur http(s)-Adressen aus den Daten werden zu Links (wie safeUrl in site/app.js)."""
    return url if isinstance(url, str) and url.lower().startswith(("http://", "https://")) else None


def _sitzung(m, heute):
    d = date.fromisoformat(m["date"])
    tag = "heute" if m["date"] == heute else WOCHENTAG[d.weekday()]
    uhr = f' · {escape(m["time"])} Uhr' if m.get("time") else ""
    web = _sicher(m.get("web"))
    folgt = "" if web else " · Tagesordnung folgt"
    to = (f'<a class="akts-to" href="{escape(web)}" target="_blank" rel="noopener" title="Tagesordnung">'
          f'{_symbol("external")}<span class="visually-hidden">Tagesordnung {escape(m["gremium"])}, {_date(m["date"])} '
          f'(Ratsinformationssystem, neuer Tab)</span></a>') if web else ""
    return (f'<li class="akts-sitzung"><span class="akts-cal" aria-hidden="true"><b>{d.day}</b>'
            f'{WOCHENTAG[d.weekday()][:2]}</span><span class="akts-body"><span class="akts-name">{escape(m["gremium"])}</span>'
            f'<span class="akts-meta"><span class="visually-hidden">{_date(m["date"])}, </span>{tag}{uhr}{folgt}</span>'
            f'</span>{to}</li>')


def _quellen(text):
    return (f'    <details class="hh-mehr"><summary>Quellen</summary><p>{text}</p></details>\n'
            f'    <p><a href="{ROOT}">Zur Karte</a> · <a href="{ROOT}begriffe/">Begriffe</a></p>')


def _anzahl(n, eins, viele):
    return f"{n} {eins if n == 1 else viele}"


def body_neu(vorlagen, heute):
    tage = _gruppen(vorlagen, lambda d: d)
    teile = "".join(f'    <section class="akts-card akts-card-neu">'
                    f'{_karte_kopf("doc", _tag(d), _anzahl(len(liste), "Vorlage", "Vorlagen"), "t" + d)}'
                    f'<ul class="akts-liste">{"".join(_vorlage(v) for v in liste)}</ul></section>\n'
                    for d, liste in tage.items())
    leer = "    <p>In diesem Zeitraum ist keine Vorlage erschienen.</p>\n" if not vorlagen else ""
    return f"""    <h1>Neu eingereicht</h1>
    <p class="lead">Alle Vorlagen aus ganz {escape(config.STADT_NAME)} der letzten {NEU_TAGE} Tage, die neuesten zuerst: {_anzahl(len(vorlagen), "Vorlage", "Vorlagen")} bis {_date(heute)}.</p>
    <p><a class="pb-knopf pb-knopf-leise" href="{ROOT}rss/">Neue Vorlagen abonnieren (Feed)</a></p>
{teile}{leer}    <h2 id="grenzen">Grenzen</h2>
    <ul>
      <li>Datum ist das Datum der Vorlage laut Ratsinformationssystem, nicht der Tag, an dem sie dort erschienen ist.</li>
      <li>Nichtöffentliche Vorlagen fehlen. Hausnummern privater Grundstücke sind in Titeln ausgeblendet.</li>
      <li>Der Ort ist das Gebiet, unter dem die Vorlage auf der Karte steht; er ist teils abgeleitet. „stadtweit“ heißt: kein Ortsbezug erkannt.</li>
    </ul>
{_quellen(f"Vorlagen: {escape(QUELLE)}. Ortsbezüge abgeleitet ({escape(config.SEITENNAME)}). Maßgeblich ist das Original im Ratsinformationssystem.")}"""


def body_sitzungen(sitzungen, heute, luecken=()):
    wochen = _gruppen(sitzungen, _woche)

    def kopf(montag, liste):
        sonntag = (date.fromisoformat(montag) + timedelta(days=6)).isoformat()
        titel = f"Woche vom {_date(montag)[:6]} bis {_date(sonntag)}"
        return _karte_kopf("calendar", titel, _anzahl(len(liste), "Sitzung", "Sitzungen"), "w" + montag)
    teile = "".join(f'    <section class="akts-card akts-card-sitzungen">{kopf(w, liste)}'
                    f'<ul class="akts-liste">{"".join(_sitzung(m, heute) for m in liste)}</ul></section>\n'
                    for w, liste in wochen.items())
    leer = "    <p>In diesem Zeitraum ist keine Sitzung angekündigt.</p>\n" if not sitzungen else ""
    monate = ""
    if luecken:
        namen = [_monat(m) for m in luecken]
        liste = namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " und " + namen[-1]
        monate = (f"\n      <li>Für {liste} ist noch keine Sitzung erfasst, obwohl spätere Sitzungen angekündigt sind "
                  f"(Stand {_date(heute)}). Ob die Stadt diese Termine noch nicht angelegt hat oder sie im Abruf fehlen, "
                  f"ist offen.</li>")
    ris = (f'<a href="{RIS}" target="_blank" rel="noopener">Ratsinformationssystem der Stadt'
           f'<span class="visually-hidden"> (ris.wuppertal.de, neuer Tab)</span></a>')
    return f"""    <h1>Nächste Sitzungen</h1>
    <p class="lead">Alle angekündigten Sitzungen von Rat, Ausschüssen, Bezirksvertretungen und Beiräten der nächsten 8 Wochen: {_anzahl(len(sitzungen), "Sitzung", "Sitzungen")} ab {_date(heute)}.</p>
    <p><a class="pb-knopf" href="{ROOT}data/export/{config.STADT}/termine.ics" download>Alle Termine in den Kalender (.ics)</a></p>
{teile}{leer}    <h2 id="grenzen">Grenzen</h2>
    <ul>
      <li>Einzelne kommende Sitzungen können fehlen: Die Schnittstelle der Stadt liefert die Sitzungen nicht nach Datum geordnet. Vollständig im {ris}.</li>{monate}
      <li>Solange die Stadt keine Tagesordnung veröffentlicht hat, steht „Tagesordnung folgt“.</li>
      <li>Abgesagte Sitzungen fehlen; kurzfristige Änderungen erscheinen erst mit der nächsten nächtlichen Aktualisierung.</li>
      <li>Eine Frist für Anträge ist nicht angegeben: Eine Regel dafür ist für {escape(config.STADT_NAME)} hier nicht belegt. Maßgeblich sind die Geschäftsordnung und die Angaben der Stadt.</li>
    </ul>
{_quellen(f"Sitzungen und Tagesordnungen: {escape(QUELLE)}. Maßgeblich ist das Original im Ratsinformationssystem.")}"""


def write(site, site_url, page):
    """Schreibt neu-eingereicht/ und naechste-sitzungen/; gibt die Pfade für die Sitemap zurück."""
    base = site / "data" / "export" / config.STADT
    if not (base / "zeit.json").exists() or not (base / "index.json").exists():
        return []
    index = json.loads((base / "index.json").read_text(encoding="utf-8"))
    heute = (index.get("aktuell") or {}).get("heute")
    if not heute:
        return []
    name, marke = config.STADT_NAME, config.SEITENNAME
    seiten = [
        (NEU_PFAD, f"Neu eingereicht: Vorlagen der letzten 30 Tage – {marke}",
         f"Alle neuen Vorlagen aus Rat, Ausschüssen und Bezirksvertretungen der Stadt {name} der letzten 30 Tage, nach Tag geordnet.",
         body_neu(neue_vorlagen(base, heute), heute)),
        (SITZUNGEN_PFAD, f"Nächste Sitzungen: Rat, Ausschüsse, Bezirksvertretungen – {marke}",
         f"Alle angekündigten Sitzungen der Stadt {name} der nächsten 8 Wochen mit Uhrzeit und Tagesordnung.",
         body_sitzungen(naechste_sitzungen(base, heute), heute, monate_ohne_sitzung(base, heute))),
    ]
    for pfad, titel, beschreibung, body in seiten:
        out = site / pfad / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(site_url, pfad, titel, beschreibung, body, ROOT), encoding="utf-8")
    return [pfad for pfad, *_ in seiten]
