// Ratsatlas Wuppertal – Karte vollflächig, darüber Liste, Zeitleiste, Detail (Prozesslinie mit Evidenzstatus)
// und typische Wege. Liest die Exporte der Pipeline (data/export/wuppertal); ohne Gesamtexport kein Pilot-Rückfall.
(function () {
  "use strict";
  // Gebietsart „ganze Stadt“ in Links (?gebiet=wuppertal:ganz, ?suche=wuppertal); wie config.STADT/STADT_NAME
  // (aus ratsatlas-koeln @d609111). Alte Links mit „bonn:…“ fallen auf die Startansicht (parseArea).
  const STADT = "wuppertal", STADT_NAME = "Wuppertal";
  const BONN = `data/export/${STADT}/`;   // Name der Konstante aus Bonn; Pfad = config.EXPORT / config.STADT
  const PILOT = null;                             // kein Pilot-Stadtteil (CLAUDE.md 2: ganz Wuppertal von Beginn an)
  // Flächen aus dem Gesamtexport (pipeline/flaechen.py): Quartiere und Stadtbezirke vereinfacht (rund 2 m),
  // Bebauungspläne unverändert (CC BY-ND 4.0); sonst die Dateien aus data/geo (Namen wie pipeline/config.py)
  const GEO = { ortsteil: "data/geo/quartiere_wuppertal.geojson", bezirk: "data/geo/stadtbezirke_wuppertal.geojson",
    bplan: "data/geo/bebauungsplaene_wuppertal.geojson", bplan_laufend: "data/geo/bebauungsplaene_laufend_wuppertal.geojson" };
  const GEO_LIGHT = { ortsteil: `${BONN}flaechen/ortsteile.json`, bezirk: `${BONN}flaechen/bezirke.json`,
    bplan: `${BONN}flaechen/bebauungsplaene.json`, bplan_laufend: `${BONN}flaechen/bebauungsplaene_laufend.json` };
  // Fehlen beide (vor dem ersten Export, ohne data/geo), bleibt die Fläche leer und die Karte startet trotzdem
  // („Daten nicht verfügbar“, Hinweis in der Konsole); bisher brach der Start am JSON-Fehler der 404-Antwort ab (WCAG-Vorprüfung 10.11.2026)
  const loadGeo = (k) => fetch(GEO_LIGHT[k]).then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
    .catch(() => fetch(GEO[k]).then((r) => (r.ok ? r.json() : Promise.reject(r.status))))
    .catch(() => { console.warn(`Flächen „${k}“ nicht geladen; Karte ohne diese Flächen`); return { type: "FeatureCollection", features: [] }; });
  // Startzustand ohne Gebiet im Link: Übersicht über ganz Wuppertal (Stadtbezirke anklickbar, noch keine Vorlagen geladen)
  const DEFAULT_AREA = `${STADT}:alle`;
  const OVERVIEW_HINT = "Ganz Wuppertal: auf der Karte einen Stadtbezirk und dann ein Quartier anklicken oder oben ein Gebiet wählen. Die Suche findet Vorlagen in ganz Wuppertal.";
  // Gebietskarte ohne Ratsdaten (tools/seite_bauen.py; CLAUDE.md 9, 11.11. und 13.11.2026): index.json fehlt, die Flächen
  // der Stadtbezirke und Quartiere liegen vor. Die Karte zeigt die Gebiete mit Namen, ohne Vorlagenzahlen, und sagt
  // „Ratsdaten folgen“ statt „Daten nicht verfügbar“. Ohne diese Flächen bleibt alles wie ohne Daten (gebietskarte false).
  const RATSDATEN_FOLGEN = "Ratsdaten folgen";
  const gebieteText = () => `die ${geo.bezirk.features.length} Stadtbezirke und ${geo.ortsteil.features.length} Quartiere der Stadt Wuppertal`;
  const gebietskarteHint = () => `${RATSDATEN_FOLGEN}: Die Karte zeigt bisher nur ${gebieteText()}${planDateiDa ? " und auf Wunsch die Bebauungspläne (rechtsverbindlich und im Verfahren)" : ""}. Vorlagen und Beratungen kommen in einem späteren Schritt hinzu.`;
  const gebietskarteHtml = () => (gebietskarte ? `<p class="vorschau-hinweis" role="note"><strong>Vorschau:</strong> ${esc(gebietskarteHint())}
    Bis dahin stehen sie im <a href="https://ris.wuppertal.de/" target="_blank" rel="noopener">Ratsinformationssystem der Stadt<span class="visually-hidden"> (ris.wuppertal.de, neuer Tab)</span></a>.</p>` : "");
  const REPO = "https://github.com/daimpad/ratsatlas-wuppertal";
  const RANK = { hoch: 3, mittel: 2, niedrig: 1 };
  const LIST_STEP = 50;  // Liste in Schritten zu 50 mit „Weitere … anzeigen“ (Ladezeit Schritt 2, Entscheidung 02.11.2026)
  const MOBILE = matchMedia("(max-width: 900px)");
  const NARROW = matchMedia("(max-width: 1279px)");
  const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Herkunft der Ortsangabe (Entscheidung des Auftraggebers 17.11.2026; bisher „gesichert / erschlossen / unsicher“)
  const CONF = { hoch: "Ort belegt", mittel: "Ort erkannt", niedrig: "Ort unklar" };
  // Schlüssel sind Methodennamen aus pipeline/geocode.py (Bonner Wortwahl „ortsteil“, bleiben aus Kompatibilität);
  // sichtbar heißt die Ebene in Wuppertal „Quartier“
  const METHOD = {
    oparl_location: "Koordinate der Stadt (OParl)", strasse: "Straßenname im Titel",
    "strasse+ortsteil": "Straßen- und Quartiersname im Titel", "strasse+bezirk": "Straßenname im Titel, Bezirk eingegrenzt",
    "strasse+kreuzung": "Straßennamen im Titel, Quartier der Kreuzung",
    // Wuppertal (Phase 3): Quartier der Adresse aus den Bestandsadressen der Stadt (pipeline/ortsverzeichnis.py)
    "strasse+hausnummer": "Straßenname mit Hausnummer im Titel, Quartier laut Adressverzeichnis der Stadt",
    "strasse+hausnummer_punkt": "Straßenname mit Hausnummer im Titel, Lage laut Adressverzeichnis der Stadt",
    strasse_stadtbezirk: "Straßenname im Titel, nur Stadtbezirk bekannt",
    ortsteil_teilname: "Teil eines Quartiersnamens im Titel", stadtbezirk_teilname: "Teil eines Stadtbezirksnamens im Titel",
    ortsteil_mehrdeutig: "Quartiersname im Titel, mehrere Gebiete möglich",
    stadtbezirk_mehrdeutig: "Stadtbezirksname im Titel, mehrere Gebiete möglich",
    ortsliste: "Name eines Orts ohne Adresse im Titel, Quartier laut Ortsliste",
    district_from_committee: "nur in einer Bezirksvertretung beraten",
    strasse_mehrdeutig: "Straßenname im Titel, mehrere Lagen", ortsteil_name: "Quartiersname im Titel",
    // Beispiel erst nach Messstufe G mit einem belegten Quartiersnamen (Elberfeld ist ein Stadtbezirk)
    ortsteil_adjektiv: "Quartier im Titel, adjektivisch",
    ortsteil_variante: "Quartiersname im Titel, abweichende Schreibung", stadtbezirk_name: "Stadtbezirk im Titel",
    stadtbezirk_variante: "Stadtbezirk im Titel, abweichende Schreibung",
    stadtbezirk_adjektiv: "Stadtbezirk im Titel (Adjektiv)", vererbt: "von der übergeordneten Vorlage übernommen",
    bebauungsplan: "Bebauungsplan-Nummer im Titel, Geltungsbereich laut Stadt Wuppertal",
    objekt_name: "Name eines Gebäudes oder einer Anlage im Titel, Lage laut OpenStreetMap",
  };
  const STATUS = {
    belegt: "belegt", abgeleitet: "abgeleitet", soll: "soll", "nicht_öffentlich": "nicht öffentlich", unklar: "unklar",
  };
  // Glossar, Erläuterungen und Bezeichnungen der Prozessebene: data/export/glossar.json (pipeline/glossar.py)
  const GLOSSAR_URL = "data/export/glossar.json";
  let GLOSSAR = {}, NOTES = {}, STEP_LABEL = {}, STATUS_TEXT = {}, STAND_TEXT = {}, BEGRIFF = {}, ARTEN = {}, KUERZEL = {};
  // Herkunft eines Ortsbezugs in einfachen Worten (Stufe A/B/C im Audit; Entscheidung 02.11.2026)
  const STUFE = { A: "Angabe der Stadt", B: "nach festen Regeln erschlossen", C: "mit einem Sprachmodell erschlossen" };
  const LIMITS = `<details class="acc"><summary>Was diese Darstellung nicht zeigen kann</summary><ul>
    <li>Verwaltungsinterne Abläufe vor dem Datum der Vorlage (Erarbeitung, Mitzeichnung, Freigaben).</li>
    <li>Die Umsetzung von Beschlüssen: Die Beschlusskontrolle hat keine öffentliche Schnittstelle.</li>
    <li>Ob jeder Schritt nach Regelwerk eingehalten wurde: Ein Abgleich mit der Wuppertaler Zuständigkeitsordnung ist noch nicht eingebaut.</li>
    <li>Inhalte nichtöffentlicher Beratungen und Vorlagen vor 2020 (nur in ris.wuppertal.de).</li>
    <li>Beratungen, deren Sitzung oder Tagesordnungspunkt in den Daten fehlt.</li></ul>
    <p class="hint">Abweichungen zwischen Regel und Ablauf sind Befunde, keine Bewertung.</p></details>`;
  // Startfenster „Los geht's“ im Vorgang, solange keine Vorlage gewählt ist; die Tour steht in site/tour.js
  // Link auf einfach/ nur, wenn das Zusatzthema „einfache_sprache“ freigegeben ist (FN, index.json meta.funktionen);
  // Block „Aktuell“ nach Bonn (allris-test @730d593, #221, #222), nur mit Ratsdaten (index.json aktuell)
  // Kein eigener Vorschau-Hinweis im Startfenster (Entscheidung 20.11.2026); indexiert seit 05.12.2026 (ohne
  // RATSATLAS_VORSCHAU), die Lizenzangabe steht in den Quellenhinweisen
  // Reihenfolge nach Bonn (allris-test @185cecaf2, #249; Entscheidung des Auftraggebers 05.12.2026): Hinweis auf einen
  // veralteten Datenstand ganz oben, dann „Aktuell in Wuppertal“, danach Leitsatz, Tour und Einfache Sprache
  const INTRO = (offen) => { const hinweis = standHinweisHtml() + gebietskarteHtml(); return `${hinweis ? `<div class="intro">${hinweis}</div>` : ""}${aktuellHtml(offen)}<div class="intro">
    <p class="intro-lead">Was Rat und Bezirksvertretungen der Stadt Wuppertal beraten – wo, wann und wer.</p>
    <button type="button" class="btn btn-cta tour-cta" data-tour><span class="tour-cta-dot" aria-hidden="true"></span>Tour durch alle Funktionen</button>
    ${FN.einfache_sprache ? '<p><a href="einfach/">Der Ratsatlas in Einfacher Sprache</a></p>' : ""}</div>${LIMITS}`; };
  // Block „Aktuell“ im Startfenster (Entscheidungen des Auftraggebers 17.11.2026): zwei Karten, je drei nächste
  // Sitzungen (Datumskachel, Tagesordnung als Symbol) und neue Vorlagen (Titel höchstens zwei Zeilen, Art und Ort als
  // Chips) aus index.json (pipeline/export._aktuell); auf dem Telefon eingeklappt, außer beim Weg über „Aktuell in Wuppertal“
  const WOCHENTAG = new Intl.DateTimeFormat("de-DE", { timeZone: "Europe/Berlin", weekday: "short" });
  const TAG_MONAT = new Intl.DateTimeFormat("de-DE", { timeZone: "Europe/Berlin", day: "numeric", month: "long" });
  const KURZDATUM = new Intl.DateTimeFormat("de-DE", { timeZone: "Europe/Berlin", day: "2-digit", month: "2-digit" });
  const mittag = (iso) => new Date(iso + "T12:00:00Z");
  const uhr = (t) => (t ? (t.endsWith(":00") ? `${+t.slice(0, 2)} Uhr` : `${t} Uhr`) : "");
  // Termine unvollständig (Entscheidung 18.11.2026): die Sitzungsliste der Stadt ist nicht nach Datum geordnet; seit
  // dem einmaligen Nachholen (02.12.2026) fehlen kaum noch kommende Sitzungen, ausschließen lässt es sich nicht. Im
  // Startfenster nur eine kurze Zeile (05.12.2026), die Einschränkung steht auf naechste-sitzungen/ unter „Grenzen“
  const RIS_LINK = `<a href="https://ris.wuppertal.de/" target="_blank" rel="noopener">Ratsinformationssystem<span class="visually-hidden"> der Stadt (ris.wuppertal.de, neuer Tab)</span></a>`;
  const TERMINE_LUECKE = `Termine unvollständig erfasst: Die Schnittstelle der Stadt liefert die Sitzungen nicht nach Datum geordnet, einzelne kommende Sitzungen können fehlen. Vollständig im <a href="https://ris.wuppertal.de/" target="_blank" rel="noopener">Ratsinformationssystem der Stadt<span class="visually-hidden"> (ris.wuppertal.de, neuer Tab)</span></a>.`;
  function aktuellHtml(offen) {
    const a = index && index.aktuell;
    if (!a) return "";
    const h = heute(), morgen = new Date(mittag(h).getTime() + 864e5).toISOString().slice(0, 10);
    const sitzungen = a.sitzungen.filter((m) => m.date >= h).slice(0, 3), vorlagen = a.vorlagen.slice(0, 3);
    if (!sitzungen.length && !vorlagen.length) return "";
    const s = sitzungen.map((m) => {
      const web = safeUrl(m.web), wann = m.date === h ? "heute" : m.date === morgen ? "morgen" : TAG_MONAT.format(mittag(m.date));
      const frist = m.frist && m.frist >= h ? `<span class="akt-chip">Frist für Anträge: ${KURZDATUM.format(mittag(m.frist))} (berechnet)</span>` : "";
      return `<li class="akt-sitzung"><span class="akt-cal" aria-hidden="true"><b>${+m.date.slice(8)}</b>${WOCHENTAG.format(mittag(m.date)).replace(".", "")}</span>
        <span class="akt-body"><span class="akt-title">${esc(m.gremium)}</span><span class="akt-meta">${wann}${m.time ? ` · ${uhr(m.time)}` : ""}${web ? "" : " · Tagesordnung folgt"}</span>${frist}</span>
        ${web ? `<a class="akt-to" href="${web}" target="_blank" rel="noopener" title="Tagesordnung"><svg class="icon" aria-hidden="true"><use href="#i-external"/></svg><span class="visually-hidden">Tagesordnung ${esc(m.gremium)}, ${fmtDate(m.date)} (neuer Tab)</span></a>` : ""}</li>`;
    }).join("");
    const v = vorlagen.map((p) => `<li><button type="button" class="akt-open" data-open-ref="${esc(p.reference)}"${p.area ? ` data-area="${esc(p.area)}"` : ""}>
        <span class="akt-title akt-clamp">${esc(p.name)}</span>
        <span class="akt-chips"><span class="akt-chip">${esc(p.paper_type || "Vorlage")}</span><span class="akt-chip akt-chip-ort">${esc(p.ort.startsWith("stadtweit") ? "stadtweit" : p.ort)}</span><span class="akt-date">${KURZDATUM.format(mittag(p.date))}</span></span></button></li>`).join("");
    const oparl = ((index.meta && index.meta.sources) || []).find((x) => x.name === "oparl-wuppertal");
    const stand = oparl && oparl.retrieved_at ? fmtDate(oparl.retrieved_at.slice(0, 10)) : "";
    const kopf = (icon, titel, zusatz = "") => `<h3 class="akt-h"><span class="akt-icon"><svg class="icon" aria-hidden="true"><use href="#${icon}"/></svg></span>${titel}${zusatz ? ` <span class="akt-zusatz">· ${zusatz}</span>` : ""}</h3>`;
    return `<details class="aktuell" id="aktuell"${offen || !MOBILE.matches ? " open" : ""}><summary>Aktuell in Wuppertal${stand ? ` <span class="akt-stand">Stand ${stand}</span>` : ""}</summary>
      ${s ? `<section class="akt-card akt-card-sitzungen">${kopf("i-calendar", "Nächste Sitzungen")}<ul class="akt-list">${s}</ul>
        <a class="btn btn-soft akt-cta" href="naechste-sitzungen/">Alle Sitzungen der nächsten 8&nbsp;Wochen&nbsp;→</a>
        <p class="akt-hinweis">Alle Termine auch im ${RIS_LINK}.</p></section>` : ""}
      ${v ? `<section class="akt-card akt-card-neu">${kopf("i-doc", "Neu eingereicht", "ganz Wuppertal")}<ul class="akt-list">${v}</ul>
        <a class="btn btn-soft akt-cta" href="neu-eingereicht/">Alle neuen Vorlagen der letzten 30&nbsp;Tage&nbsp;→</a></section>` : ""}</details>`;
  }
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  // nur http(s)-Adressen aus den Daten werden zu Links
  const safeUrl = (u) => (/^https?:\/\//i.test(String(u || "")) ? esc(u) : null);
  // heutiges Datum in Europe/Berlin (nicht UTC: zwischen 0 und 2 Uhr wäre es sonst der Vortag), bei jedem Aufruf neu
  const heute = () => new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Berlin" }).format(new Date());
  const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
  // Formatierer einmal anlegen: toLocaleDateString mit Optionen baut sie bei jedem Aufruf neu (Ladezeit Schritt 2:
  // rund 200 ms beim Öffnen eines Gebiets, mobil gedrosselt gemessen)
  const DATUM = new Intl.DateTimeFormat("de-DE", { timeZone: "Europe/Berlin", day: "2-digit", month: "2-digit", year: "numeric" });
  const fmtDate = (iso) => iso ? DATUM.format(new Date(iso.length === 10 ? iso + "T12:00:00Z" : iso)) : "";
  // Kalendertag (JJJJ-MM-TT) eines Zeitpunkts (STAND.json, index.json; voller Zeitstempel, UTC) in Europe/Berlin:
  // 23:30 UTC ist dort schon der nächste Tag; ein Zeitstempel ohne Zone gilt als UTC; ist nur der Anfang lesbar, die
  // ersten zehn Zeichen; sonst null. zeitDatum: Datum nach derselben Regel, sonst „unbekannt“. Aus ratsatlas-koeln
  // origin/main @90928bc (site/app.js:74–88), unverändert.
  const BERLIN_TAG = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Berlin" });
  const zeitTag = (wert) => {
    const s = typeof wert === "string" ? wert : "";
    if (!ISO_DAY.test(s.slice(0, 10))) return null;
    const voll = new Date(s.length > 10 && !/(Z|[+-]\d{2}(:?\d{2})?)$/i.test(s) ? s + "Z" : s);
    const d = Number.isNaN(voll.getTime()) ? new Date(s.slice(0, 10) + "T12:00:00Z") : voll;
    const tag = Number.isNaN(d.getTime()) ? "" : BERLIN_TAG.format(d);
    return ISO_DAY.test(tag) ? tag : null;
  };
  const zeitDatum = (wert) => { const tag = zeitTag(wert); return tag ? fmtDate(tag) : "unbekannt"; };
  // Datenstand (CLAUDE.md 5.1): Fällt der Abruf aus, zeigt die Seite den letzten gültigen Stand und sagt es, ohne dass
  // man „Quellen, Lizenzen und Datenstand“ aufklappen muss (Los geht's, Vorgang, dazu #stand). Fehler: index.json
  // meta.abruf_fehler (nur, wenn jünger als der letzte vollständige Abruf, export._abruf_fehler). Veraltet: seit
  // STAND_VERALTET_TAGE Berliner Tagen kein vollständiger Abruf (meta.abruf_ok), etwa nach übersprungenen Läufen oder
  // wenn ein Lauf ohne neuen Export abbricht und die alte Seite online bleibt. Nicht bei Test- oder Vorschaudaten und
  // ohne index.json. Abweichung von ratsatlas-koeln (origin/main @90928bc: in #stand der Fehler und Warnungen zu nicht
  // aktualisierten Nebenlisten, index.json meta.abruf_warnungen, hier nicht übernommen; ohne „veraltet“, ohne
  // Teilstand, nicht in Los geht's und Vorgang).
  const STAND_VERALTET_TAGE = 3;
  const tageSeit = (tag) => Math.round((Date.parse(`${heute()}T12:00:00Z`) - Date.parse(`${tag}T12:00:00Z`)) / 864e5);
  function standHinweis() {
    const im = index && index.meta;
    if (!im || im.testdaten || im.vorschau) return "";
    const ok = zeitTag(im.abruf_ok) ? im.abruf_ok : null;
    // abruf_teilweise (export._abruf_teilweise): Der Lauf hat Vorlagen oder Sitzungen schon neu geschrieben, dann nicht
    // „letzter gültiger Datenstand vom …“
    if (im.abruf_fehler && im.abruf_teilweise) return `Der letzte Abruf am ${zeitDatum(im.abruf_fehler.zeit)} ist fehlgeschlagen; gezeigt wird ein teilweise aktualisierter Datenstand${ok ? ` (letzter vollständiger Abruf am ${zeitDatum(ok)})` : ""}. Bei einzelnen Vorlagen können Beratungen fehlen.`;
    if (im.abruf_fehler) return `Der letzte Abruf am ${zeitDatum(im.abruf_fehler.zeit)} ist fehlgeschlagen; gezeigt wird der letzte gültige Datenstand${ok ? ` vom ${zeitDatum(ok)}` : ""}.`;
    if (ok && tageSeit(zeitTag(ok)) >= STAND_VERALTET_TAGE) return `Die Daten wurden seit dem ${zeitDatum(ok)} nicht aktualisiert; gezeigt wird der letzte gültige Datenstand.`;
    return "";
  }
  // sichtbar als Text „Hinweis:“, nicht nur über die Farbe (1.4.1)
  const standHinweisHtml = () => { const t = standHinweis(); return t ? `<p class="stand-hinweis" role="note"><strong>Hinweis:</strong> ${esc(t)}
    Neuere Vorlagen und Termine können fehlen; aktuell sind sie im <a href="https://ris.wuppertal.de/" target="_blank" rel="noopener">Ratsinformationssystem der Stadt<span class="visually-hidden"> (ris.wuppertal.de, neuer Tab)</span></a>.</p>` : ""; };
  // Zeile „Unterlagen“ im Vorgang (Änderungsprotokoll, CLAUDE.md 5.1, pipeline/aenderungen.py; Wortlaut wie
  // pipeline/vorgangsseiten.UNTERLAGEN_TEXT)
  const UNTERLAGEN_TEXT = "Beim Vergleich mit dem vorigen Abruf festgestellt: Im Ratsinformationssystem wurden Dokumente zu dieser Vorlage hinzugefügt, ersetzt oder entfernt. Maßgeblich ist das Original.";
  // Zeile „Neufassung“ im Vorgang (Entscheidung 16.11.2026; Wortlaut wie pipeline/referenz.NEUFASSUNG_TEXT)
  const NEUFASSUNG_TEXT = "Zu dieser Vorlage gibt es eine Vorlage mit derselben Nummer und dem Zusatz „Neuf.“, vermutlich eine Neufassung. Maßgeblich ist der Stand im Ratsinformationssystem.";
  // Beginn des Zeitraums aus index.json (gebietszahlen: zahlen.seit; export: meta.daten_ab = config.DATEN_AB) statt
  // des Bonner „seit Oktober 2019“; ohne Daten „seit 2020“ (CLAUDE.md 2)
  const seitText = () => { const d = (index && ((index.zahlen && index.zahlen.seit) || (index.meta && index.meta.daten_ab))) || ""; return d ? `seit ${fmtDate(d)}` : "seit 2020"; };
  const debounce = (fn, ms) => { let h; return (...a) => { clearTimeout(h); h = setTimeout(() => fn(...a), ms); }; };

  // Freigaben der Bonner Zusatzthemen (index.json meta.funktionen = config.ZUSATZTHEMEN; CLAUDE.md 5.4); leer = alles aus
  let FN = {};
  // Gebietskarte ohne Ratsdaten (siehe RATSDATEN_FOLGEN); gewaehlt: Quartier, das zuletzt auf der Karte gewählt wurde;
  // planDateiDa: Flächen der Bebauungspläne liegen bei (nur für den Hinweis)
  let gebietskarte = false, gewaehlt = null, planDateiDa = false;
  let index = null, zeit = null, geo = {}, meta = null, papers = [], area = null, selected = null, dataStand = null, kontext = null, anliegen = null;
  let map, cluster, outline, markers = new Map(), tl = null, range = null, loadSeq = 0, detailSeq = 0, shown = LIST_STEP, lastList = [], lastMarkers = [], colorBy = "sicherheit", legendEl = null, mapStack = null, mapSheet = null, mapToggles = [], setMapMenu = () => {}, mapMenuCount = null, planOn = false, allPlans = null, shownPlan = null;
  let bau = null, bauOn = false, bauLayer = null, shownSite = null, bauByRef = new Map();
  // Maßnahmen im Haushalt (Zusatzthema „haushalt“, Plan vom 17.11.2026): Orte aus dem Namen der Maßnahme abgeleitet,
  // erst beim Einschalten geladen (haushalt/massnahmen.geojson, pipeline/haushaltsseite_wuppertal.py)
  let hh = null, hhOn = false, hhLayer = null;
  let kxOn = new Set(), kxData = {}, kxLayers = {}, brwBr = null;  // zuschaltbare Flächen (Überschwemmung, Bodenrichtwerte)
  // Suche über ganz Wuppertal (suche.json, erst bei Bedarf geladen)
  let search = null, searchLoading = null;
  const THEMES = {  // wie pipeline/topics.THEMES
    verkehr: "Verkehr und Mobilität", bauen: "Bauen und Stadtentwicklung", umwelt: "Umwelt, Grün und Klima",
    bildung: "Schule und Bildung", kinder: "Kinder, Jugend und Familie", soziales: "Soziales, Wohnen und Gesundheit",
    kultur: "Kultur und Sport", wirtschaft: "Wirtschaft und Finanzen", sicherheit: "Sicherheit und Ordnung",
    beteiligung: "Beteiligung, Integration und Internationales",
  };
  // Farben der Themen auf der Karte (in Anlehnung an Okabe-Ito, unterscheidbar bei Farbfehlsichtigkeit; weißer Rand)
  const THEME_COLOR = { verkehr: "#0072b2", bauen: "#d55e00", umwelt: "#009e73", bildung: "#cc79a7", kinder: "#e69f00",
    soziales: "#882255", kultur: "#56b4e9", wirtschaft: "#8c6d1f", sicherheit: "#332288", beteiligung: "#44aa99" };
  const NO_THEME = "#8a8a96";
  const THEME_METHOD = { amt: "Amt", gremium: "Gremium", stichwort: "Stichwort im Titel" };

  // --- Flächen ein- und ausklappen ---------------------------------------------------------------
  const SHEETS = ["panel-list", "panel-detail", "panel-auswertung", "panel-termine", "panel-prozesse", "panel-mitmachen", "timeline-wrap", "panel-assistent"];
  const LEFT = ["panel-list", "panel-assistent"];  // Liste und Assistent teilen sich die linke Seite
  const OVERLAYS = ["panel-auswertung", "panel-termine", "panel-prozesse", "panel-mitmachen"];
  const toggleFor = (id) => document.querySelector(`.toggle[data-panel="${id}"]`);
  // Ratsassistent (site/chat/ui.js und sechs weitere Module) erst laden, wenn die Fläche zum ersten Mal aufgeht
  // oder die Schaltfläche den Fokus bekommt; der Seitenstart braucht ihn nicht
  let chatReady = null;
  function loadChat() {
    if (!FN.chat) return Promise.resolve(null);   // Zusatzthema „chat“ abgeschaltet: Module nicht laden
    chatReady ||= import("./chat/ui.js").catch((e) => { chatReady = null; console.error("Ratsassistent nicht geladen", e); });
    return chatReady;
  }
  const opener = {};   // Element, das eine Fläche ohne eigene Schaltfläche in der Leiste geöffnet hat (Fokus beim Schließen)
  function setPanel(id, open) {
    const el = document.getElementById(id);
    if (open && el.hidden && document.activeElement && document.activeElement !== document.body) opener[id] = document.activeElement;
    el.hidden = !open;
    queueMicrotask(kartenTastatur);   // freies Kartenfeld geändert: Tab-Halte der Karte neu
    document.querySelectorAll(`.toggle[data-panel="${id}"]`).forEach((b) => b.setAttribute("aria-pressed", String(open)));
    if (id === "panel-list") { document.body.classList.toggle("list-open", open); document.body.classList.toggle("list-closed", !open); listeEinpassen(); }
    if (id === "panel-detail") { document.body.classList.toggle("detail-open", open); document.body.classList.toggle("detail-closed", !open); }
    if (id === "panel-assistent") { document.body.classList.toggle("chat-open", open); if (open) loadChat(); }
    if (id === "panel-prozesse") { if (open) openProzesse(); syncUrl(); }
    if (id === "panel-mitmachen") { if (open) openMitmachen(); syncUrl(); }
    if (!open) return;
    closeMega();
    // schmale Bildschirme: nur eine Fläche; mittlere Breiten: Liste oder Vorgang, damit die Zeitleiste Platz hat;
    // Auswertung und Termine liegen mittig übereinander, daher immer nur eines davon
    const others = MOBILE.matches ? SHEETS : OVERLAYS.includes(id) ? OVERLAYS
      : NARROW.matches && (id === "panel-list" || id === "panel-detail") ? ["panel-list", "panel-detail", ...(id === "panel-list" ? LEFT : [])]
      : LEFT.includes(id) ? LEFT : [];
    for (const other of others) if (other !== id && !document.getElementById(other).hidden) setPanel(other, false);
  }
  // Liste geöffnet oder geschlossen: Die Liste liegt links über der Karte. Ist ganz Wuppertal gewählt und zeigt die Karte
  // noch die Übersicht der Stadtbezirke, die Stadt neu in das freie Kartenfeld einpassen, damit sie nicht unter der
  // Liste verschwindet bzw. danach nicht nach rechts verschoben bleibt (Entscheidung 20.11.2026). Nur auf breiten
  // Bildschirmen (schmal: Liste als Blatt von unten) und nicht, wenn jemand schon in einen Stadtbezirk gezoomt hat
  function listeEinpassen() {
    const uebersicht = () => map && area && area.kind === STADT && navMode === "bezirke";
    if (MOBILE.matches || !uebersicht()) return;
    requestAnimationFrame(() => { if (uebersicht()) ganzeStadt(); });
  }
  function focusPanel(id) {
    const el = document.getElementById(id);
    const target = el.querySelector("h2[tabindex], .tl-stage, summary");
    if (target) target.focus();
  }
  function showIntro(offen) {
    detailSeq++;
    shownPlan = null;
    shownSite = null;
    if (planLayer) { planLayer.remove(); planLayer = null; }   // Umriss eines zuvor gewählten Vorgangs (Gebietswechsel)
    $("#detail-heading").textContent = "Los geht's";
    $("#detail").innerHTML = INTRO(offen);
  }
  // Rückweg zu „Los geht's“ (Entscheidung des Auftraggebers 17.11.2026): Logo, Kachel „Aktuell in Wuppertal“ im Menü
  // „Mitmachen“ und Link am Ende des Vorgangs; Karte, Gebiet und Filter bleiben, wie sie sind
  function goHome(zuAktuell) {
    closeMega();
    setNav(false);
    OVERLAYS.forEach((id) => { if (!document.getElementById(id).hidden) setPanel(id, false); });
    selected = null;
    document.querySelectorAll(".papers button[data-ref]").forEach((b) => b.setAttribute("aria-current", "false"));
    if (tl) tl.select(null);
    highlight();
    showIntro(zuAktuell);
    syncUrl();
    setPanel("panel-detail", true);
    $("#detail").scrollTop = 0;
    const ziel = zuAktuell && $("#aktuell");
    if (ziel) { ziel.scrollIntoView({ block: "start" }); ziel.querySelector("summary").focus(); } else $("#detail-heading").focus();
  }
  document.addEventListener("click", (e) => {
    const h = e.target.closest("[data-home]");
    if (!h) return;
    e.preventDefault();
    goHome(h.dataset.home === "aktuell");
  });
  function closePanel(id) {
    setPanel(id, false);
    const t = toggleFor(id);
    // Vorgang, Auswertung, Prozesse, Termine und Mitmachen haben keine Schaltfläche in der Leiste: Fokus zurück auf das
    // öffnende Element, sonst auf den Eintrag im Menü (Code-Prüfung 23.10.2026: Fokus lag danach auf <body>)
    const back = t && t.offsetParent ? t : opener[id]?.isConnected && opener[id].offsetParent ? opener[id]
      : id === "panel-detail" ? toggleFor("panel-list")
      : document.querySelector(`[data-mega][aria-controls="${{ "panel-auswertung": "mega-themen", "panel-prozesse": "mega-entscheiden", "panel-termine": "mega-mitmachen", "panel-mitmachen": "mega-mitmachen" }[id] || ""}"]`);
    if (back) back.focus();
  }
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-panel]");
    if (t) {
      const open = document.getElementById(t.dataset.panel).hidden;
      setPanel(t.dataset.panel, open);
      if (open) focusPanel(t.dataset.panel);
    }
    const c = e.target.closest("[data-close]");
    if (c) closePanel(c.dataset.close);
    const s = e.target.closest("[data-show]");
    if (s) { setPanel(s.dataset.show, true); focusPanel(s.dataset.show); }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || $("#about").open || $("#neu").open) return;
    if (openMegaId) return closeMega(true);
    if (navIsOpen()) return setNav(false, true);
    const overlay = OVERLAYS.find((id) => !document.getElementById(id).hidden);
    if (overlay) return closePanel(overlay);
    const inside = SHEETS.find((id) => document.getElementById(id).contains(document.activeElement));
    if (inside) closePanel(inside);
  });
  function applyLayout() {
    if (MOBILE.matches) {
      const open = SHEETS.filter((id) => !document.getElementById(id).hidden);
      open.slice(1).forEach((id) => setPanel(id, false));
    } else if (NARROW.matches && !$("#panel-list").hidden && !$("#panel-detail").hidden) setPanel("panel-detail", false);
    $("#timeline-wrap").classList.toggle("tl-compact", MOBILE.matches);
    if (!MOBILE.matches) setNav(false);
    clampWidths();
    if (tl) tl.select(selected);
  }

  // --- Mega-Menüs ------------------------------------------------------------------------------------
  let openMegaId = null;
  function openMega(id, trigger) {
    if (openMegaId && openMegaId !== id) closeMega();
    if (id === "mega-suche" && navIsOpen()) setNav(false);
    const el = document.getElementById(id);
    // im Hamburger-Menü klappt das Mega-Menü unter seinem Eintrag auf (Platz merken, beim Schließen zurück)
    const entry = navIsOpen() && navMore.querySelector(`[data-mega="${id}"]`);
    if (entry) { if (!megaHome.has(el)) { const mark = document.createComment(id); el.before(mark); megaHome.set(el, mark); } entry.after(el); }
    el.hidden = false;
    openMegaId = id;
    el.dataset.trigger = trigger ? trigger.id || "" : "";
    document.querySelectorAll(`[data-mega="${id}"]`).forEach((b) => b.setAttribute("aria-expanded", "true"));
    if (id === "mega-suche") fillChips();
    if (id === "mega-mitmachen" || id === "mega-ueber") fillMitmachen();   // Feeds und Hinweis-Link nach Gebiet und Vorgang
    if (MOBILE.matches) SHEETS.forEach((s) => !document.getElementById(s).hidden && setPanel(s, false));
  }
  function closeMega(returnFocus) {
    if (!openMegaId) return;
    const id = openMegaId;
    const el = document.getElementById(id);
    el.hidden = true;
    if (megaHome.has(el)) { megaHome.get(el).replaceWith(el); megaHome.delete(el); }
    openMegaId = null;
    document.querySelectorAll(`[data-mega="${id}"]`).forEach((b) => b.setAttribute("aria-expanded", "false"));
    if (returnFocus) (id === "mega-suche" ? $("#q") : document.querySelector(`[data-mega="${id}"]`)).focus();
  }
  document.addEventListener("click", (e) => {
    const m = e.target.closest("[data-mega]");
    if (m) {
      const id = m.dataset.mega;
      if (openMegaId === id) closeMega(); else { openMega(id, m); const f = document.getElementById(id).querySelector("button, a, input"); if (f && e.detail === 0) f.focus(); }
      return;
    }
    // Klick außerhalb schließt das Menü (das Suchfeld gehört zum Suchmenü)
    // (Ziele, die beim Klick neu aufgebaut wurden, z. B. Chips, sind nicht mehr im Dokument)
    if (openMegaId && e.target.isConnected && !e.target.closest(".mega") && !e.target.closest("#nav-search")) closeMega();
  });
  // Fokus verlässt das offene Menü (Tab, Umschalt+Tab): schließen, sonst verdeckt es die nächsten Bedienelemente
  // (WCAG 2.4.7, 2.4.11); zum Menü gehören sein Knopf und beim Suchmenü das Suchfeld. Ebenso das Telefonmenü (☰)
  document.addEventListener("focusin", (e) => {
    const t = e.target;
    if (openMegaId && !t.closest(`#${openMegaId}, [data-mega="${openMegaId}"]`)
      && !(openMegaId === "mega-suche" && t.closest("#nav-search"))) closeMega();
    if (navIsOpen() && !t.closest("#nav-more, #nav-burger")) setNav(false);
  });

  // --- Hamburger-Menü auf dem Telefon: Gebiet, Flächen und Menüs als Blatt über der Leiste --------------
  // (Entscheidung 02.11.2026: sichtbar bleiben nur Suche und ☰; Menüs klappen im Blatt auf)
  const burger = $("#nav-burger"), navMore = $("#nav-more"), megaHome = new Map();
  function navIsOpen() { return document.body.classList.contains("nav-open"); }
  function setNav(open, returnFocus) {
    if (open === navIsOpen()) return;
    if (!open) closeMega();
    else setMapMenu(false);   // nicht zugleich mit dem Blatt „Karte“
    document.body.classList.toggle("nav-open", open);
    burger.setAttribute("aria-expanded", String(open));
    if (!open && (returnFocus || navMore.contains(document.activeElement))) burger.focus();
  }
  burger.addEventListener("click", () => setNav(!navIsOpen()));
  // Wahl eines Eintrags schließt das Blatt (Flächen, Seiten, Dialoge, Tour, Links)
  navMore.addEventListener("click", (e) => {
    if (MOBILE.matches && e.target.closest(".toggle, [data-show], [data-panel], [data-pz-tab], [data-open-tab], #about-open, [data-about], [data-neu], [data-tour], a[href]")) setNav(false);
  });
  $("#f-area").addEventListener("change", () => { if (MOBILE.matches) setNav(false); });
  // Tippen außerhalb der Leiste schließt das Blatt
  document.addEventListener("click", (e) => {
    if (navIsOpen() && e.target.isConnected && !e.target.closest(".nav") && !e.target.closest("dialog")) setNav(false);
  });

  // --- Breite von Liste und Vorgang per Ziehgriff ---------------------------------------------------
  const WIDTH = { list: { v: "--list-w", min: 300, max: () => Math.min(680, innerWidth * 0.45), def: 360 },
    detail: { v: "--detail-w", min: 340, max: () => Math.min(760, innerWidth * 0.5), def: 420 } };
  // Breite aus dem Inline-Stil (gesetzt von setWidth oder aus dem Speicher), sonst die Vorgabe wie in style.css (:root);
  // getComputedStyle erzwang hier bei jedem Aufruf eine Stilberechnung (Ladezeit Schritt 2: rund 100 ms im Gebiet)
  const widthOf = (k) => parseFloat(document.documentElement.style.getPropertyValue(WIDTH[k].v)) || WIDTH[k].def;
  function setWidth(k, px, save) {
    const w = WIDTH[k], v = Math.round(Math.max(w.min, Math.min(w.max(), px)));
    document.documentElement.style.setProperty(w.v, v + "px");
    const r = document.querySelector(`.resizer[data-resize="${k}"]`);
    r.setAttribute("aria-valuemin", String(w.min)); r.setAttribute("aria-valuemax", String(Math.round(w.max())));
    r.setAttribute("aria-valuenow", String(v)); r.setAttribute("aria-valuetext", `${v} Pixel breit`);
    if (save) { try { localStorage.setItem("ris-breite-" + k, String(v)); } catch (e) { /* ohne Speicher */ } }
  }
  function clampWidths() { for (const k of Object.keys(WIDTH)) setWidth(k, widthOf(k)); }
  for (const k of Object.keys(WIDTH)) {
    try { const v = Number(localStorage.getItem("ris-breite-" + k)); if (v) document.documentElement.style.setProperty(WIDTH[k].v, v + "px"); } catch (e) { /* ohne Speicher */ }
  }
  document.querySelectorAll(".resizer").forEach((r) => {
    const k = r.dataset.resize, sign = k === "list" ? 1 : -1;
    r.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      r.setPointerCapture(e.pointerId);
      const x0 = e.clientX, w0 = widthOf(k);
      r.classList.add("active"); document.body.classList.add("resizing");
      const move = (ev) => setWidth(k, w0 + sign * (ev.clientX - x0));
      const up = () => { r.removeEventListener("pointermove", move); r.classList.remove("active"); document.body.classList.remove("resizing"); setWidth(k, widthOf(k), true); };
      r.addEventListener("pointermove", move);
      r.addEventListener("pointerup", up, { once: true });
      r.addEventListener("pointercancel", up, { once: true });
    });
    r.addEventListener("keydown", (e) => {
      const step = e.shiftKey ? 64 : 16;
      const map = { ArrowRight: sign * step, ArrowLeft: -sign * step };
      if (map[e.key] !== undefined) { e.preventDefault(); setWidth(k, widthOf(k) + map[e.key], true); }
      if (e.key === "Home") { e.preventDefault(); setWidth(k, WIDTH[k].def, true); }
    });
    r.addEventListener("dblclick", () => setWidth(k, WIDTH[k].def, true));
  });

  // --- Über ----------------------------------------------------------------------------------------
  // Fokus zurück zum Auslöser (WCAG 2.4.3): „Über“, „Was ist neu?“ und die Tour öffnen oft aus einem Menü, das sich
  // dabei schließt, oder aus „Über“, das sich dabei schließt. Ist der Auslöser danach nicht sichtbar, erhält der
  // nächste sichtbare Knopf den Fokus, der wieder zu ihm führt: Knopf des Menüs, „Über“, auf dem Telefon „Menü“.
  const sichtbar = (el) => Boolean(el && el.isConnected && el.getClientRects().length && getComputedStyle(el).visibility !== "hidden");
  function ausloeser(el) {
    const mega = el && el.closest ? el.closest(".mega") : null;
    const dialog = el && el.closest ? el.closest("#about, #neu") : null;
    // aus einem Dialog: dessen Auslöser (in Wuppertal liegt „Über den Ratsatlas“ im Menü „Über“, nicht in der Leiste)
    const vonDialog = dialog && dialogVon.get(dialog) !== el ? ausloeser(dialogVon.get(dialog)) : null;
    return [el, mega && document.querySelector(`.menu-btn[data-mega="${mega.id}"]`), vonDialog, dialog && $("#about-open"), $("#nav-burger")]
      .find(sichtbar) || null;
  }
  const dialogVon = new WeakMap();
  function dialogOeffnen(d, von) { dialogVon.set(d, von); d.showModal(); }
  for (const d of [$("#about"), $("#neu")]) {
    // Der Browser setzt den Fokus beim Schließen auf das zuvor fokussierte Element; ist das verschwunden, Ersatz
    d.addEventListener("close", () => {
      const a = document.activeElement;
      if (a && a !== document.body && sichtbar(a)) return;
      const ziel = ausloeser(dialogVon.get(d));
      if (ziel) ziel.focus();
    });
  }
  $("#about-open").addEventListener("click", (e) => { closeMega(); dialogOeffnen($("#about"), e.currentTarget); });
  $("#about-close").addEventListener("click", () => $("#about").close());
  $("#about").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-about]");
    if (!b) return;
    closeMega();
    dialogOeffnen($("#about"), b);
    const h = document.getElementById("about-" + b.dataset.about);
    if (h) { h.scrollIntoView({ block: "start" }); h.focus(); }
  });
  // Externe Links immer in einem neuen Tab (Entscheidung des Auftraggebers 28.10.2026); gilt auch für Links, die
  // erst zur Laufzeit entstehen (Vorgang, Prozesse, Mitmachen, Assistent)
  document.addEventListener("click", (e) => {
    const a = e.target.closest?.("a[href]");
    if (a && /^https?:$/.test(a.protocol) && a.host !== location.host && !a.target) { a.target = "_blank"; a.rel = a.rel || "noopener"; }
  }, true);
  // „Was ist neu?“ in einem eigenen Fenster (aus dem Dialog und dem Menü „Über“)
  document.addEventListener("click", (e) => {
    const neu = e.target.closest("[data-neu]");
    if (neu) { closeMega(); if ($("#about").open) $("#about").close(); dialogOeffnen($("#neu"), neu); }
    if (e.target.closest("[data-close-dialog]")) e.target.closest("dialog").close();
  });
  $("#neu").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });

  // --- Gebiet ----------------------------------------------------------------------------------------
  function parseArea(value) {
    const [kind, key] = (value || "").split(":");
    if (!index) return { kind: STADT, key: "alle", name: `ganz ${STADT_NAME}`, file: null };  // ohne Gesamtexport kein Pilot (wie Köln)
    if (kind === "ortsteil") {
      const o = index.ortsteile.find((x) => x.slug === key);
      if (o) return { kind, key, name: o.name, file: `${BONN}ortsteile/${key}.json` };
    }
    if (kind === "bezirk") {
      const b = index.bezirke.find((x) => x.slug === key);
      if (b) return { kind, key, name: b.name, file: `${BONN}bezirke/${key}.json` };
    }
    if (kind === STADT) return { kind, key: "alle", name: `ganz ${STADT_NAME}`, file: null };
    if (kind === "ohne" && index.ohne_ortsbezug.some((x) => x.jahr === key)) {
      return { kind, key, name: `ohne Ortsbezug ${key}`, file: `${BONN}ohne-ortsbezug/${key}.json` };
    }
    return parseArea(DEFAULT_AREA);
  }
  function fillAreaSelect() {
    const sel = $("#f-area");
    if (!index) { sel.innerHTML = `<option value="${STADT}:alle">${gebietskarte ? RATSDATEN_FOLGEN : "Daten nicht verfügbar"}</option>`; return; }
    const groups = {};
    index.ortsteile.forEach((o) => (groups[o.stadtbezirk] ||= []).push(o));
    // Ausgangszustand „Gebiet wählen“ (zeigt ganz Wuppertal); „Ganz Wuppertal“ als eigener Eintrag, wenn man dorthin zurückwechselt
    let html = `<option value="${STADT}:alle" hidden>Gebiet wählen</option><option value="${STADT}:ganz">Ganz ${STADT_NAME}</option>`;
    for (const bz of Object.keys(groups).sort()) {
      html += `<optgroup label="Stadtbezirk ${esc(bz)}">` + groups[bz].sort((a, b) => a.name.localeCompare(b.name, "de"))
        .map((o) => `<option value="ortsteil:${o.slug}">${esc(o.name)} (${o.count})</option>`).join("");
      const b = index.bezirke.find((x) => x.name === bz);
      if (b && b.count) html += `<option value="bezirk:${b.slug}">ganzer Stadtbezirk ${esc(bz)}, ohne genaueren Ort (${b.count})</option>`;
      html += "</optgroup>";
    }
    html += '<optgroup label="Stadtweit / ohne Ortsbezug">' + index.ohne_ortsbezug
      .map((y) => `<option value="ohne:${y.jahr}">${y.jahr} (${y.count})</option>`).join("") + "</optgroup>";
    sel.innerHTML = html;
  }
  function areaLocs(p) {
    if (area.kind === "ortsteil") return p.locations.filter((l) => l.ortsteil === area.name);
    if (area.kind === "bezirk") return p.locations.filter((l) => l.level === "stadtbezirk" && l.stadtbezirk === area.name);
    return [];
  }
  const bestConfidence = (p) => areaLocs(p).reduce((b, l) => (RANK[l.confidence] > RANK[b] ? l.confidence : b), "niedrig");

  function setLoading(on) {
    $("#papers").setAttribute("aria-busy", String(on));
    $("#panel-list").classList.toggle("loading", on);
  }
  // Gebietsdateien, die der Start schon angefordert hat (Gebiet im Link), je Adresse eine Antwort
  const vorab = new Map();
  async function loadArea(value, keepState) {
    const seq = ++loadSeq;
    const next = parseArea(value);
    $("#f-area").value = next.kind === STADT && value === `${STADT}:ganz` ? value : `${next.kind}:${next.key}`;
    $("#count").textContent = `Lade Vorlagen für ${next.name} …`;
    setLoading(true);
    let data;
    try {
      if (next.file) {
        const r = await (vorab.get(next.file) || fetch(next.file));
        vorab.delete(next.file);
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        data = await r.json();
      } else data = { meta: { sources: [] }, papers: [] };
    } catch (err) {
      if (seq !== loadSeq) return;
      setLoading(false);
      $("#count").innerHTML = `Die Vorlagen für ${esc(next.name)} konnten nicht geladen werden (${esc(err.message)}). <button type="button" class="btn btn-secondary" id="retry">Erneut versuchen</button>`;
      $("#retry").addEventListener("click", () => loadArea(value, keepState));
      return;
    }
    // ein späterer Gebietswechsel hat diese Antwort überholt
    if (seq !== loadSeq) return;
    setLoading(false);
    area = next;
    meta = data.meta;
    if (index && index.meta) meta = { ...meta, generated_at: index.meta.generated_at, sources: index.meta.sources };
    // Quellenkennung der Ratsdaten aus index.json (config.QUELLE_OPARL), nicht fest eingetragen (Hunk aus
    // ratsatlas-koeln @d609111 app.js:400, dort fest „oparl-koeln“)
    const quelleOparl = (index && index.meta && index.meta.quelle_oparl) || "oparl-wuppertal";
    const oparl = meta.sources.find((s) => s.name === quelleOparl) || {};
    dataStand = (oparl.retrieved_at || meta.generated_at || new Date().toISOString()).slice(0, 10);
    papers = data.papers;
    document.title = area.kind === STADT ? "Ratsatlas Wuppertal – Was Rat und Bezirksvertretungen beraten – wo, wann und wer"
      : `Ratsatlas Wuppertal – Ratsvorlagen ${area.kind === "ohne" ? "ohne Ortsbezug " + area.key : "in " + area.name}`;
    $("#f-conf").hidden = area.kind === "ohne" || area.kind === STADT;
    fillFilters();
    drawOutline();
    selected = null;
    shown = LIST_STEP;
    if (!keepState) showIntro();
    if (tl && zeit) {
      const series = zeit.areas[`${area.kind}:${area.key}`] || zeit.areas.gesamt;
      tl.setData({ months: zeit.months, categories: zeit.categories, density: series, meetings: zeit.meetings,
        terms: zeit.terms, dataStart: zeit.data_start, dataStand });
      tl.select(null);
      tl.setSites(areaSites());
    }
    subscribeArea();
    if (!$("#panel-termine").hidden) showTermine();
    if (!$("#panel-auswertung").hidden && !$("#stats").hidden) showStats();
    render();
    syncUrl();
    kartenTastatur();   // aria-current des gewählten Quartiers, Tab-Halte nach geöffneter Liste
    fokusRetten();
    // Hinweis auf einen fehlgeschlagenen Abruf aus ratsatlas-koeln @d609111 (app.js:421–424; CLAUDE.md 5.1: der letzte
    // gültige Datenstand wird als solcher angezeigt); Wortlaut und veraltete Daten: standHinweis
    const stand = meta.sources.map((s) => `${s.name}: ${String(s.retrieved_at || "–").slice(0, 10)}`).join(" · ");
    const hinweis = standHinweis();
    // ohne index.json (Seite ohne Daten, CLAUDE.md 9 vom 10.11.2026) kein leeres „Datenstand: “; abgerufen wird erst
    // nach Information der Stadt (CLAUDE.md 5.1)
    // Gebietskarte: ohne Satz zum Abruf (die Stadt ist informiert, CLAUDE.md 9, 13.11.2026; der Satz ohne Daten bleibt bis
    // zur Freigabe unverändert)
    $("#stand").textContent = !index && gebietskarte ? `Datenstand: noch keine Ratsdaten veröffentlicht. Die Karte zeigt ${gebieteText()}${geoStand()}.`
      : !index ? "Datenstand: noch keine Daten veröffentlicht. Ratsdaten werden erst abgerufen, wenn die Stadt informiert ist."
      : `Datenstand: ${stand}${meta.generated_at ? ` · erzeugt ${meta.generated_at.slice(0, 10)}` : ""}`
      + (hinweis ? ` · ${hinweis}` : "");
  }

  // --- Karte -----------------------------------------------------------------------------------------
  const MARKER = { radius: 7, weight: 2, color: "#fff", fillOpacity: 0.95 };
  // Karte mit Kacheln vor den übrigen Startdaten anlegen: Die Kacheln sind das größte Element beim Start und warteten
  // bisher auf alle Daten (Phase 0 „Verständlichkeit“: ein Viertel der Ladezeit mobil). Erster Ausschnitt aus dem
  // Umriss des Gebiets in index.json (bbox), sonst ganz Wuppertal (Vereinigung der bbox aller Stadtbezirke).
  // Bonn und Köln tragen hier feste Stadtgrenzen ein (BONN_BOUNDS); für Wuppertal ist keine Box gemessen
  // (config.STADT_BBOX = None, TODO Messstufe G, später ggf. über index.meta). Ohne index.json setzt createMap zuerst
  // den vorläufigen Ausschnitt um den Stadtmittelpunkt (bis Messstufe G), damit Kacheln sofort laden; danach nimmt initMap die
  // Flächen der Stadtbezirke, falls vorhanden.
  let kacheln = null, ausschnitt = false;
  const bboxBounds = (b) => (Array.isArray(b) && b.length === 4 ? [[b[0], b[1]], [b[2], b[3]]] : null);
  function stadtBounds(idx) {
    const bs = (idx && idx.bezirke ? idx.bezirke : []).map((x) => x.bbox).filter((b) => Array.isArray(b) && b.length === 4);
    if (!bs.length) return null;
    return [[Math.min(...bs.map((b) => b[0])), Math.min(...bs.map((b) => b[1]))],
      [Math.max(...bs.map((b) => b[2])), Math.max(...bs.map((b) => b[3]))]];
  }
  function startBounds(idx, value) {
    const [kind, key] = String(value || "").split(":");
    const liste = !idx ? [] : kind === "ortsteil" ? idx.ortsteile : kind === "bezirk" ? idx.bezirke : [];
    return bboxBounds((liste.find((x) => x.slug === key) || {}).bbox) || stadtBounds(idx);
  }
  // Vorläufiger Kartenausschnitt, solange keine Flächen der Stadtbezirke vorliegen: Mittelpunkt der Stadt Wuppertal
  // 51° 16′ N, 7° 12′ O (Wikipedia „Wuppertal“, Infobox), Zoom 12 zeigt die Stadt ungefähr. Vorläufig bis Messstufe G
  // (Flächen der Stadtbezirke); keine eigene Bounding Box.
  const STADT_MITTE = [51 + 16 / 60, 7 + 12 / 60], STADT_ZOOM = 12;
  // Gültige Grenzen einer Fläche (GeoJSON, Leaflet-Ebene, LatLngBounds oder [[lat, lon], [lat, lon]]); null bei leerer
  // oder ungültiger Geometrie. Leaflets fitBounds wirft sonst „Bounds are not valid.“ (z. B. ohne Gesamtexport).
  function grenzen(x) {
    if (!x) return null;
    try {
      const b = x instanceof L.LatLngBounds ? x : Array.isArray(x) ? L.latLngBounds(x)
        : typeof x.getBounds === "function" ? x.getBounds() : L.geoJSON(x).getBounds();
      return b && b.isValid() ? b : null;
    } catch (e) { return null; }
  }
  // Einpassen der ganzen Stadt bzw. des Startausschnitts: auf schmalen Bildschirmen in Viertelstufen, sonst füllt Wuppertal
  // nur die halbe Breite (Zoom 10 statt 10,5; 18.11.2026). Nur hier, nicht allgemein (zoomSnap der Karte bleibt 1):
  // Leaflet.markercluster und die übrigen Ausschnitte rechnen mit ganzen Stufen
  // Auf breiten Bildschirmen ebenso, wenn die ganze Stufe mindestens eine halbe Stufe verschenkt (z. B. 1024 px mit
  // Startfenster: Zoom 10 statt 10,5, die Bezirksnamen überdeckten sich; 20.11.2026). Höchstens eine halbe Stufe über
  // der ganzen, damit updateNav() die Übersicht der Stadtbezirke behält (Toleranz dort eine halbe Stufe)
  function einpassen(b, opts = {}) {
    const tl = L.point(opts.paddingTopLeft || opts.padding || [0, 0]), br = L.point(opts.paddingBottomRight || opts.padding || [0, 0]);
    const ganz = map.getBoundsZoom(b, false, tl.add(br));
    map.options.zoomSnap = 0.25;
    try {
      if (!MOBILE.matches && map.getBoundsZoom(b, false, tl.add(br)) - ganz < 0.5) { map.options.zoomSnap = 1; map.fitBounds(b, opts); return; }
      map.fitBounds(b, { ...opts, maxZoom: Math.min(opts.maxZoom ?? Infinity, ganz + 0.5) });
    } finally { map.options.zoomSnap = 1; }
  }
  // Ganz Wuppertal: aus den Flächen der Stadtbezirke, ohne Flächen der vorläufige Ausschnitt um den Stadtmittelpunkt
  function ganzeStadt(opts = mapPadding()) {
    const b = grenzen(bonnBounds) || grenzen(geo.bezirk);
    if (b) einpassen(b, opts);
    else map.setView(STADT_MITTE, STADT_ZOOM, { animate: opts.animate !== false && !REDUCED });
  }
  // Graue Standardansicht: eigene Rasterkacheln aus OSM-Daten vom Server dieser Seite (Workflow kacheln.yml, Ausschnitt
  // aus Protomaps, ODbL; Entscheidung 17.11.2026). Kachelbereich je Zoomstufe wie pipeline/kacheln/rahmen.py (Wuppertal,
  // geprüft in tests/test_kacheln.py), außerhalb fordert die Seite nichts an; über Zoom 16 werden die Kacheln vergrößert.
  // Fehlen die eigenen Kacheln (vor dem ersten Lauf von kacheln.yml), fällt die Karte nach zwei Fehlern auf
  // OSM-Kacheln mit grauem Filter zurück. „Farbige Karte“: Kacheln von OpenStreetMap.
  const KACHEL_RAHMEN = { 10: [530, 339, 534, 343], 11: [1061, 679, 1068, 687], 12: [2122, 1359, 2136, 1374], 13: [4253, 2727, 4264, 2740], 14: [8506, 5454, 8529, 5480], 15: [17019, 10919, 17052, 10950], 16: [34039, 21838, 34104, 21900] };
  // Flächen der Quartiere und Stadtbezirke (pipeline/flaechen.py, CC BY 4.0): Namensnennung in der Kartenzeile, sobald
  // sie gezeichnet sind (CLAUDE.md 3.2; config.NAMENSNENNUNG)
  const GEBIETE_NAMENSNENNUNG = "Gebiete: Datenquelle: Stadt Wuppertal – offenedaten-wuppertal.de, CC BY 4.0";
  // Impressum des Betreibers (nozilla.de) in der Fußzeile jeder Seite; auf der Karte vorn in der Quellenzeile
  const IMPRESSUM_LINK = '<a href="https://nozilla.de/impressum/" target="_blank" rel="noopener">Impressum<span class="visually-hidden"> (nozilla.de, neuer Tab)</span></a>';
  const TRENNER = ' <span aria-hidden="true">|</span> ';  // wie Leaflet zwischen Präfix und Quellen
  const OSM_LINK = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap-Mitwirkende</a> (ODbL)';
  const GrauKacheln = L.TileLayer.extend({
    _isValidTile(c) {
      const r = KACHEL_RAHMEN[c.z];
      return !!r && c.x >= r[0] && c.x <= r[2] && c.y >= r[1] && c.y <= r[3];
    },
  });
  let farbig = false;
  try { farbig = localStorage.getItem("ris-karte-farbig") === "1"; } catch (e) { /* ohne Speicher: grau */ }
  const osmKacheln = () => L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: OSM_LINK });
  function kachelnSetzen() {
    if (kacheln) map.removeLayer(kacheln);
    const el = document.getElementById("map");
    el.classList.toggle("map-grau", !farbig);
    el.classList.remove("map-gray");
    if (farbig) { kacheln = osmKacheln().addTo(map); return; }
    // ohne eigenen Kachelrahmen gleich der Rückfall: OSM-Kacheln grau gefiltert
    if (!Object.keys(KACHEL_RAHMEN).length) {
      el.classList.remove("map-grau");
      el.classList.add("map-gray");
      kacheln = osmKacheln().addTo(map);
      return;
    }
    const grau = new GrauKacheln("kacheln/{z}/{x}/{y}.png", { minZoom: 10, maxNativeZoom: 16, maxZoom: 19, attribution: `${OSM_LINK}, Protomaps` });
    // Ohne eigene Kacheln (z. B. vor dem ersten Lauf von kacheln.yml): OSM-Kacheln grau gefiltert wie bis 02.11.2026
    let geladen = false, fehler = 0;
    grau.on("tileload", () => { geladen = true; });
    grau.on("tileerror", () => {
      if (geladen || ++fehler < 2 || kacheln !== grau) return;
      grau.fire("load");  // wartenden Start (kachelnGeladen) freigeben, statt die volle Wartezeit abzuwarten
      map.removeLayer(grau);
      el.classList.remove("map-grau");
      el.classList.add("map-gray");
      kacheln = osmKacheln().addTo(map);
    });
    kacheln = grau.addTo(map);
  }
  function createMap(bounds = null) {
    if (map) return;
    map = L.map("map", { zoomControl: false, scrollWheelZoom: true, minZoom: 10, zoomAnimation: !REDUCED, fadeAnimation: !REDUCED, markerZoomAnimation: !REDUCED });
    kachelnSetzen();
    // immer ein Ausschnitt, damit Kacheln laden; ohne Grenzen vorläufig um den Stadtmittelpunkt (ausschnitt bleibt false,
    // initMap nimmt dann die Flächen der Stadtbezirke, falls vorhanden)
    const b = grenzen(bounds);
    if (b) { einpassen(b, { ...mapPadding(), animate: false }); ausschnitt = true; }
    else map.setView(STADT_MITTE, STADT_ZOOM, { animate: false });
  }
  // Schritt 1b: Daten, die das erste Bild nicht braucht, erst anfordern, wenn die sichtbaren Kacheln geladen sind
  // (höchstens ms Millisekunden warten), damit sie die Bandbreite nicht teilen
  const kachelnGeladen = (ms) => new Promise((resolve) => {
    if (!kacheln || !kacheln.isLoading()) { resolve(); return; }
    const t = setTimeout(resolve, ms);
    kacheln.once("load", () => { clearTimeout(t); resolve(); });
  });
  let wholeBtn = null;
  function initMap() {
    createMap();
    // noch kein Ausschnitt (ohne index.json): ganz Wuppertal aus den Flächen der Stadtbezirke
    const bz = ausschnitt ? null : grenzen(geo.bezirk);
    if (bz) {
      einpassen(bz, { ...mapPadding(), animate: false });
      ausschnitt = true;
    }
    karteSprung();
    // Beschriftung deutsch statt Leaflets „Zoom in“/„Zoom out“ (title und aria-label; WCAG 3.1.2, Vorprüfung 10.11.2026)
    L.control.zoom({ position: "bottomright", zoomInTitle: "Hineinzoomen", zoomOutTitle: "Herauszoomen" }).addTo(map);
    // Ganz Wuppertal ansehen: nur die Ansicht, das Gebiet bleibt; herausgezoomt sind die Stadtbezirke anklickbar
    const Whole = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style map-whole");
        b.type = "button";
        // Telefon: nur das Symbol, der Name bleibt für Bildschirmleser (Entscheidung 02.11.2026)
        b.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-fit"/></svg><span class="map-whole-text">Ganz Wuppertal ansehen</span>';
        // Hinweis auf anklickbare Flächen erst, wenn es sie gibt (initNav); die Seite ohne Daten hat keine
        b.title = "Karte auf ganz Wuppertal zoomen";
        wholeBtn = b;
        b.addEventListener("click", () => { navDeep = false; navFocus = null; gewaehlt = null; ganzeStadt(); });
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new Whole().addTo(map);
    // Kartenhintergrund standardmäßig grau, damit die Marker hervortreten; die Wahl merkt sich der Browser
    const MapStyle = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style");
        b.type = "button";
        b.textContent = "Farbige Karte";
        b.setAttribute("aria-pressed", String(farbig));
        b.addEventListener("click", () => {
          farbig = !farbig;
          try { localStorage.setItem("ris-karte-farbig", farbig ? "1" : "0"); } catch (e) { /* nicht speicherbar */ }
          b.setAttribute("aria-pressed", String(farbig));
          kachelnSetzen();
        });
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new MapStyle().addTo(map);
    // Farbe der Punkte: Herkunft der Ortsangabe (Standard) oder Thema; Legende darunter
    colorBy = new URLSearchParams(location.search).get("farbe") === "thema" ? "thema" : "sicherheit";
    const ColorBy = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style map-color");
        b.type = "button";
        b.textContent = "Farbe nach Thema";
        b.setAttribute("aria-pressed", String(colorBy === "thema"));
        b.addEventListener("click", () => {
          colorBy = colorBy === "thema" ? "sicherheit" : "thema";
          b.setAttribute("aria-pressed", String(colorBy === "thema"));
          drawMarkers(lastMarkers);
          syncUrl();
        });
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new ColorBy().addTo(map);
    // Geltungsbereiche aller rechtskräftigen Bebauungspläne als abschaltbare Ebene (erst beim Einschalten geladen)
    planOn = new URLSearchParams(location.search).get("plaene") === "1";
    const PlanToggle = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style map-plans");
        b.type = "button";
        b.textContent = "Bebauungspläne";
        b.setAttribute("aria-pressed", String(planOn));
        b.addEventListener("click", () => { planOn = !planOn; b.setAttribute("aria-pressed", String(planOn)); drawAllPlans(); syncUrl(); });
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new PlanToggle().addTo(map);
    // Baustellen der Stadt (Archiv bzw. Feeds); nur mit Gesamtexport
    bauOn = new URLSearchParams(location.search).get("baustellen") === "1";
    const BauToggle = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style map-bau");
        b.type = "button";
        b.textContent = "Baustellen";
        b.setAttribute("aria-pressed", String(bauOn));
        b.hidden = !bau;
        b.addEventListener("click", () => { bauOn = !bauOn; b.setAttribute("aria-pressed", String(bauOn)); drawSites(); syncUrl(); });
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new BauToggle().addTo(map);
    hhOn = !!FN.haushalt && new URLSearchParams(location.search).get("haushalt") === "1";
    const HaushaltToggle = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style map-haushalt");
        b.type = "button";
        b.textContent = "Maßnahmen im Haushalt";
        b.setAttribute("aria-pressed", String(hhOn));
        b.hidden = !FN.haushalt;
        b.addEventListener("click", () => { hhOn = !hhOn; b.setAttribute("aria-pressed", String(hhOn)); drawHaushalt(); syncUrl(); });
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new HaushaltToggle().addTo(map);
    // Überschwemmungsgebiete und Bodenrichtwertzonen (Kontextdaten): erst beim Einschalten geladen, ab Ortsteil-Zoom gezeichnet
    // ohne kontext.json keine Ebenen aus der Adresse: die Schalter wären ausgeblendet und die Ebene nicht abschaltbar
    kxOn = new Set((new URLSearchParams(location.search).get("ebenen") || "").split(",").filter((k) => kontext && Object.hasOwn(KX, k)));
    for (const [k, d] of Object.entries(KX)) {
      const Toggle = L.Control.extend({
        options: { position: "bottomright" },
        onAdd() {
          const b = L.DomUtil.create("button", `map-style map-kx map-kx-${k}`);
          b.type = "button";
          b.textContent = d.label;
          b.setAttribute("aria-pressed", String(kxOn.has(k)));
          b.hidden = !kontext;
          b.addEventListener("click", () => {
            if (kxOn.has(k)) kxOn.delete(k); else kxOn.add(k);
            b.setAttribute("aria-pressed", String(kxOn.has(k)));
            drawKx(); syncUrl();
          });
          L.DomEvent.disableClickPropagation(b);
          return b;
        },
      });
      new Toggle().addTo(map);
    }
    map.on("zoomend", () => { if (kxOn.size) drawKx(); });
    // „Ebenen“: alle zuschaltbaren Ebenen und Darstellungen hinter einer Schaltfläche, damit sie die Karte nicht
    // verdecken; die Zahl nennt die eingeschalteten (Entscheidung des Auftraggebers 28.10.2026)
    const MapMenu = L.Control.extend({
      options: { position: "bottomright" },
      onAdd() {
        const b = L.DomUtil.create("button", "map-style map-menu");
        b.type = "button";
        b.setAttribute("aria-expanded", "false");
        b.title = "Ebenen und Darstellung der Karte";
        const set = (open) => {
          map.getContainer().classList.toggle("map-menu-open", open); b.setAttribute("aria-expanded", String(open));
          if (open) setNav(false);   // Telefon: nicht zugleich mit dem Hamburger-Menü
          // Telefon und Zoom 200 %: Das Blatt liegt in der Karte und damit unter den Flächen; offene Flächen schließen,
          // sonst öffnet „Karte“ ein verdecktes Blatt (bei 640×400 CSS-Pixel vollständig, tests/browser/wcag.test.mjs)
          if (open && MOBILE.matches) SHEETS.forEach((id) => { if (!document.getElementById(id).hidden) setPanel(id, false); });
        };
        setMapMenu = set;
        // Zahl der eingeschalteten Ebenen; auf dem Telefon heißt der Knopf „Karte“ (Ebenen, Legenden und Quellen)
        mapMenuCount = () => {
          const n = [...map.getContainer().querySelectorAll('.map-style[aria-pressed="true"]:not(.map-menu)')].filter((x) => !x.hidden).length;
          b.innerHTML = `${MOBILE.matches ? "Karte" : "Ebenen"}${n ? ` <span class="map-menu-n">${n}<span class="visually-hidden"> eingeschaltet</span></span>` : ""}`;
          b.title = MOBILE.matches ? "Ebenen, Legenden und Quellen der Karte" : "Ebenen und Darstellung der Karte";
        };
        const count = mapMenuCount;
        b.addEventListener("click", () => set(b.getAttribute("aria-expanded") !== "true"));
        map.on("click", () => set(false));
        map.getContainer().addEventListener("keydown", (e) => {
          if (e.key === "Escape" && b.getAttribute("aria-expanded") === "true") { e.stopPropagation(); set(false); b.focus(); }
        });
        new MutationObserver(count).observe(map.getContainer(), { attributes: true, subtree: true, attributeFilter: ["aria-pressed", "hidden"] });
        count();
        L.DomEvent.disableClickPropagation(b);
        return b;
      },
    });
    new MapMenu().addTo(map);
    // Legenden übereinander unten links, alle eingeklappt: Flächen (initNav), Punkte, Quellen und Datenstand
    const Stack = L.Control.extend({
      options: { position: "bottomleft" },
      onAdd() {
        const d = L.DomUtil.create("div", "map-stack");
        legendEl = L.DomUtil.create("details", "map-legend", d);
        const src = document.getElementById("sources");
        if (src) d.appendChild(src);
        L.DomEvent.disableClickPropagation(d);
        L.DomEvent.disableScrollPropagation(d);
        return d;
      },
    });
    mapStack = new Stack().addTo(map).getContainer();
    // Telefon: Ebenen, Legenden und Quellen in einem Blatt über der Leiste statt rechts und unten links
    // (Entscheidung 02.11.2026); die Elemente wandern hinein und auf breiten Bildschirmen an ihren Platz zurück
    mapSheet = L.DomUtil.create("section", "map-sheet", map.getContainer());
    mapSheet.id = "map-sheet";
    mapSheet.setAttribute("aria-labelledby", "map-sheet-titel");
    mapSheet.innerHTML = '<div class="map-sheet-kopf"><h2 id="map-sheet-titel">Karte</h2>'
      + '<button type="button" class="icon-btn map-sheet-zu" aria-label="Schließen"><svg class="icon" aria-hidden="true"><use href="#i-close"/></svg></button></div>'
      + '<h3 class="map-sheet-h">Ebenen und Darstellung</h3><div class="map-sheet-ebenen"></div><h3 class="map-sheet-h">Legenden und Quellen</h3>';
    mapSheet.querySelector(".map-sheet-zu").addEventListener("click", () => { setMapMenu(false); document.querySelector(".map-menu").focus(); });
    L.DomEvent.disableClickPropagation(mapSheet);
    L.DomEvent.disableScrollPropagation(mapSheet);
    mapToggles = [...map.getContainer().querySelectorAll(".leaflet-right .map-style:not(.map-menu):not(.map-whole)")]
      .map((el) => { const mark = document.createComment("ebene"); el.before(mark); return [el, mark]; });
    { const mark = document.createComment("legenden"); mapStack.before(mark); mapToggles.push([mapStack, mark]); }
    placeMapControls();
    MOBILE.addEventListener("change", placeMapControls);
    // Sammelpunkte: Symbol wie markerclusters Vorgabe (_defaultIconCreateFunction), dazu ein Name; sichtbar bleibt nur
    // die Zahl, sie steht auch im Namen (2.5.3). Leaflet setzt tabindex und role="button" (Marker mit keyboard: true).
    const SammelIcon = L.DivIcon.extend({
      createIcon(alt) { const el = L.DivIcon.prototype.createIcon.call(this, alt); el.setAttribute("aria-label", this.options.name); return el; },
    });
    const sammelIcon = (c) => {
      const n = c.getChildCount();
      return new SammelIcon({ html: `<div><span>${n}</span></div>`, className: `marker-cluster marker-cluster-${n < 10 ? "small" : n < 100 ? "medium" : "large"}`,
        iconSize: L.point(40, 40), name: `Sammelpunkt mit ${n} Orten, vergrößern` });
    };
    cluster = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 40, animate: !REDUCED, iconCreateFunction: sammelIcon }).addTo(map);
    // Tastatur auf Inhalten der Karte (siehe tastbar): Angaben an jedem neu angelegten Pfad; nicht interaktive Pfade
    // (Umriss des Gebiets, Umriss eines Plans, Überschwemmungsgebiete) sind für Bildschirmleser verborgen; interaktive
    // ohne Ziel (Bodenrichtwerte, abgeschaltet) kein Tab-Halt
    map.on("layeradd", ({ layer }) => {
      if (!(layer instanceof L.Path) || !layer.getElement()) return;
      if (layer.taste) tastenAttribute(layer);
      else if (!layer.options.interactive) layer.getElement().setAttribute("aria-hidden", "true");
      else layer.getElement().setAttribute("tabindex", "-1");
    });
    map.on("moveend", () => { kartenTastatur(); fokusRetten(); });
    // Maus und Finger: Pfade mit tabindex nähmen beim mousedown den Fokus; danach wirkten Plus, Minus und Pfeiltasten
    // nicht mehr auf die Karte (Firefox), beim Stadtbezirk fiel er an <body>. Deshalb bleibt der Fokus auf der Karte
    // (Leaflet holt ihn beim mousedown dorthin, Map.Keyboard); Ziehen und Klick bleiben unberührt.
    map.getContainer().addEventListener("mousedown", (e) => {
      const el = e.target;
      if (!(el instanceof SVGPathElement) || el.getAttribute("role") !== "button" || !el.closest(".leaflet-map-pane")) return;
      e.preventDefault();
      if (document.activeElement !== map.getContainer()) map.getContainer().focus({ preventScroll: true });
    });
    // Eingabe- und Leertaste auf einem Pfad mit Ziel lösen einen Klick aus, wie die Maus (Leaflet leitet keypress nur an
    // Popups weiter, SVG-Pfade erzeugen keinen Klick aus der Tastatur). Ein DOM-Klick, kein layer.fire: Leaflet behandelt
    // ihn wie einen Mausklick (preclick, Klick auf die Karte). preventDefault verhindert keypress (Leaflets Popup-Taste)
    // und bei der Leertaste den Bildlauf; gedrückt gehaltene Tasten (repeat) lösen nichts aus. Sammelpunkte: Eingabetaste
    // wie bisher markercluster (clusterkeypress), Leertaste hier als Klick.
    map.getContainer().addEventListener("keydown", (e) => {
      if ((e.key !== "Enter" && e.key !== " ") || e.altKey || e.ctrlKey || e.metaKey) return;
      const el = e.target;
      const pfad = el instanceof SVGPathElement && el.getAttribute("role") === "button" && el.closest(".leaflet-map-pane") && el.dataset.ziel;
      const sammel = !pfad && e.key === " " && el.classList?.contains("marker-cluster");
      if (!pfad && !sammel) return;
      e.preventDefault();
      if (e.repeat) return;
      if (sammel) {   // wie markerclusters Eingabetaste: vergrößern, Fokus auf die Karte (das Symbol verschwindet)
        el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, view: window }));
        map.getContainer().focus({ preventScroll: true, focusVisible: true });
        return;
      }
      fokusZiel = { ziele: zieleNach(el), gesetzt: el, bis: Date.now() + 3000 };
      const r = el.getBoundingClientRect(), k = map.getContainer().getBoundingClientRect();
      const x = Math.min(Math.max(r.left + r.width / 2, k.left), k.right), y = Math.min(Math.max(r.top + r.height / 2, k.top), k.bottom);
      el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, view: window, clientX: x, clientY: y }));
      fokusRetten();
    });
    // Fokus auf Inhalten der Karte (Marker, Sammelpunkte, Flächen und Punkte; tabindex siehe tastbar): ins freie
    // Kartenfeld rücken, nicht unter Leiste oder Blätter (WCAG 2.4.7, 2.4.11). Leaflets eigenes
    // autoPanOnFocus kennt nur den Kartenrand und lässt Sammelpunkte (ohne iconAnchor) halb hinausragen; deshalb aus.
    L.Marker.mergeOptions({ autoPanOnFocus: false });
    const ebeneVon = (el) => { let layer = null; map.eachLayer((l) => { if (!layer && l.getElement?.() === el) layer = l; }); return layer; };
    map.getContainer().addEventListener("focusin", (e) => {
      if (!e.target.closest(".leaflet-map-pane")) return;
      const layer = ebeneVon(e.target);
      if (!layer) return;
      const p = mapPadding(), r = e.target.getBoundingClientRect(), halb = L.point(r.width / 2, r.height / 2);
      const frei = { paddingTopLeft: L.point(p.paddingTopLeft).add(halb), paddingBottomRight: L.point(p.paddingBottomRight).add(halb), animate: false };
      if (layer.getLatLng) { map.panInside(layer.getLatLng(), frei); return; }
      // Fläche: nur verschieben, wenn sie außerhalb des freien Kartenfelds liegt
      const b = layer.getBounds?.(), px = map.getPixelBounds();
      const feld = L.latLngBounds(map.unproject(px.min.add(p.paddingTopLeft)), map.unproject(px.max.subtract(p.paddingBottomRight)));
      if (b?.isValid() && !feld.intersects(b)) map.panInside(b.getCenter(), { ...p, animate: false });
    });
    // Fokus auf Flächen und Punkten (SVG-Pfade: Stadtbezirke, Quartiere, Einzelpunkte, Bebauungspläne; WCAG 1.4.11,
    // 2.4.7): Der Umriss (outline) liegt nur um das umgebende Rechteck und erreicht auf mittelgrauem Kartenbild keine
    // 3:1, box-shadow wirkt auf SVG nicht. Deshalb zwei Pfade über dem fokussierten: weißer Saum, darauf dunkler Strich
    // (style.css .fokus-saum, .fokus-strich), zweifarbig nach WCAG-Technik C40 (je ≥ 2 px, untereinander ≥ 9:1, also
    // gegen jeden Kartenton einer der beiden ≥ 3:1). Am fokussierten Pfad selbst ändert sich nichts: Leaflet-Stil nach
    // Hover und Auswahl bleibt, die Geometrie wird nur als Kopie von d gezeichnet. Punkte (circleMarker): Ring außen
    // um den Punkt, damit seine Farbe sichtbar bleibt. Der Strich folgt Zoom und Verschiebung (d) und bleibt oben,
    // wenn Leaflet einen anderen Pfad nach vorn holt.
    let fokus = null;
    const fokusWeg = () => { if (!fokus) return; fokus.beob.disconnect(); fokus.saum.remove(); fokus.strich.remove(); fokus = null; };
    const fokusZeichnen = () => {
      const { el, layer, saum, strich } = fokus;
      if (!el.isConnected || document.activeElement !== el) { fokusWeg(); return; }
      let d = el.getAttribute("d") || "";
      if (layer instanceof L.CircleMarker && layer._point) {
        const r = layer._radius + (layer.options.stroke ? layer.options.weight / 2 : 0) + 3.5, { x, y } = layer._point;
        d = `M${x - r},${y}a${r},${r} 0 1,0 ${2 * r},0 a${r},${r} 0 1,0 ${-2 * r},0`;
      }
      for (const p of [saum, strich]) if (p.getAttribute("d") !== d) p.setAttribute("d", d);
      if (el.parentNode.lastChild !== strich) el.parentNode.append(saum, strich);
    };
    map.getContainer().addEventListener("focusin", (e) => {
      fokusWeg();
      const el = e.target;
      if (!(el instanceof SVGPathElement) || !el.closest(".leaflet-map-pane") || !el.matches(":focus-visible")) return;
      const pfad = (klasse) => { const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("class", klasse); p.setAttribute("aria-hidden", "true"); return p; };
      fokus = { el, layer: ebeneVon(el), saum: pfad("fokus-saum"), strich: pfad("fokus-strich"), beob: new MutationObserver(() => fokus && fokusZeichnen()) };
      fokus.beob.observe(el, { attributes: true, attributeFilter: ["d"] });
      fokus.beob.observe(el.parentNode, { childList: true });
      fokusZeichnen();
    });
    map.getContainer().addEventListener("focusout", (e) => { if (fokus && e.target === fokus.el) fokusWeg(); });
  }
  // Sprunglink „Karteninhalte überspringen“ (WCAG 2.4.1; CLAUDE.md 9, 11.11.2026): unmittelbar vor der Karte, aber
  // außerhalb ihres Containers (dort wirken Leaflets Ziehen beim mousedown und die focusin-Logik). Verborgen bis zum
  // Fokus (style.css .karte-sprung). Führt hinter Flächen, Punkte und Pläne zum ersten sichtbaren Bedienelement der
  // Karte in DOM- und Tab-Folge: auf breiten Bildschirmen die erste Legende unten links (danach Quellen, „Ebenen“,
  // „Ganz Wuppertal ansehen“, Zoom, Quellenzeile), auf dem Telefon der Knopf „Karte“ (Ebenen, Legenden und Quellen
  // liegen dort im geschlossenen Blatt); ohne solches Element auf die Karte. Das Ziel wird bei jedem Aktivieren neu
  // bestimmt (Blatt, Breite, eingeblendete Schalter). Ohne Anker in der Adresse: Ein Anker gilt beim Laden als
  // Drucksache (start).
  function karteSprung() {
    if (document.querySelector(".karte-sprung")) return;
    const a = document.createElement("a");
    a.className = "karte-sprung";
    a.href = "#map";
    a.textContent = "Karteninhalte überspringen";
    a.addEventListener("click", (e) => {
      e.preventDefault();
      const ziel = [...map.getContainer().querySelectorAll(".leaflet-control-container :is(a[href], button, summary, select, input)")]
        .find((el) => !el.disabled && el.tabIndex >= 0 && !el.closest("[hidden]") && el.getClientRects().length > 0
          && getComputedStyle(el).visibility !== "hidden");
      // focusVisible: Fokusrahmen am Ziel auch nach einem Mausklick auf den Link (sonst nur nach Eingabetaste)
      (ziel || map.getContainer()).focus({ preventScroll: true, focusVisible: true });
    });
    map.getContainer().before(a);
  }
  function placeMapControls() {
    const mobil = MOBILE.matches;
    for (const [el, mark] of mapToggles) {
      if (mobil) (el === mapStack ? mapSheet : mapSheet.querySelector(".map-sheet-ebenen")).append(el);
      else mark.after(el);
    }
    // Quellenzeile auf dem Telefon in einer Zeile: ⓘ öffnet Quellen, Lizenzen und Datenstand im Blatt. Die Quellenzeile
    // ist die Fußzeile der Karte: Impressum (und auf breiten Bildschirmen Datenschutz) vorn, damit der Link sichtbar
    // bleibt, auch wenn die Zeile auf dem Telefon abgeschnitten wird (CLAUDE.md 9, 11.11.2026)
    map.attributionControl.setPrefix(mobil ? `<a href="#sources" class="attr-info" aria-label="Quellen, Lizenzen und Datenstand"><span aria-hidden="true">ⓘ</span></a>${TRENNER}${IMPRESSUM_LINK}`
      : `${IMPRESSUM_LINK} · <a href="datenschutz.html">Datenschutz</a>${TRENNER}${L.Control.Attribution.prototype.options.prefix}`);
    if (mapMenuCount) mapMenuCount();
  }
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".attr-info")) return;
    e.preventDefault();
    setMapMenu(true);
    const src = document.getElementById("sources");
    src.open = true;
    src.querySelector("summary").focus();
    src.scrollIntoView({ block: "nearest" });
  });
  function mapPadding() {
    const desktop = !MOBILE.matches;
    const left = !desktop ? 16 : !$("#panel-list").hidden ? widthOf("list") + 32 : !$("#panel-assistent").hidden ? $("#panel-assistent").offsetWidth + 32 : 16;
    const right = desktop && !$("#panel-detail").hidden ? widthOf("detail") + 32 : 16;
    const top = desktop && !$("#timeline-wrap").hidden ? 86 + $("#timeline-wrap").offsetHeight + 12 : 90;
    return { paddingTopLeft: [left, top], paddingBottomRight: [right, desktop ? 70 : 150], animate: !REDUCED };
  }
  function drawOutline() {
    if (outline) outline.remove();
    outline = null;
    if (area.kind === STADT) {
      navDeep = false;
      navFocus = null;
      ganzeStadt();
      if (navOrtsteile) updateNav(true);
      return;
    }
    let feature = null;
    if (area.kind === "ortsteil") feature = (geo.ortsteil?.features || []).find((f) => f.properties.ortsteil_bez === area.name);
    if (area.kind === "bezirk") feature = (geo.bezirk?.features || []).find((f) => f.properties.bezirk_bez === area.name);
    outline = L.geoJSON(feature || geo.bezirk, { style: { color: "#7c3aed", weight: 2, fillColor: "#c4b5fd", fillOpacity: 0.12 }, interactive: false,
      attribution: GEBIETE_NAMENSNENNUNG }).addTo(map);
    const b = grenzen(outline);
    if (b) map.fitBounds(b, mapPadding()); else ganzeStadt();
  }
  // Gebiete auf der Karte wählen: herausgezoomt die Stadtbezirke als Flächen mit Namen (Klick zoomt hinein und zeigt
  // seine Ortsteile mit Namen), näher die Ortsteile (Klick lädt das Gebiet wie die Auswahl oben). Eigene Ebene unter
  // Plänen, Baustellen und Punkten; die Namen liegen in der Ebene der Tooltips und fangen keine Klicks ab.
  // Farbstärke der Flächen: Vorlagen der letzten zwölf Monate (index.json, pipeline/gebietszahlen.py) in fünf Stufen,
  // als lila Verlauf (SVG-Verläufe in der Ebene „gebiete“). Beim Überfahren: heller Glaseffekt (weißer Verlauf, Rand, Schein).
  const RAMP = [[262, 92, 0.3], [262, 82, 0.4], [264, 70, 0.5], [266, 58, 0.58], [268, 46, 0.66]];
  const klass = (n, br) => br.filter((b) => n >= b).length;
  const step = (k) => `url(#nav-c${k})`;
  const NAV_LINE = { color: "#6d28d9", weight: 1, opacity: 0.4, fillOpacity: 1 };
  const BZ_LINE = { color: "#6d28d9", weight: 2, opacity: 0.7, fillOpacity: 1 };
  const GLASS = { color: "#ffffff", weight: 2.5, opacity: 1, fillColor: "url(#nav-glass)", fillOpacity: 1 };
  const navRenderer = L.svg({ pane: "gebiete", padding: 0.3 });
  // Farbverläufe, sobald das SVG da ist: beim Start mit ?gebiet= hat die Karte bei initNav noch keine Ansicht, Leaflet
  // legt die Ebene erst danach an und updateNav lief schon (Code-Prüfung 24.10.2026: Flächen ohne Füllung)
  navRenderer.on("add", () => navDefs());
  let otBreaks = [], bzBreaks = [];
  function navDefs() {
    const svg = navRenderer._container;
    if (!svg || svg.querySelector("#nav-glass")) return;
    const stops = (list) => list.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join("");
    const grads = RAMP.map(([h, l, a], k) => `<linearGradient id="nav-c${k}" x1="0" y1="0" x2="1" y2="1">${stops([[0, `hsl(${h},80%,${l + 6}%)`, a], [1, `hsl(${h + 6},65%,${l - 8}%)`, a * 0.8]])}</linearGradient>`).join("");
    const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
    defs.innerHTML = `${grads}<linearGradient id="nav-glass" x1="0" y1="0" x2="0.6" y2="1">${stops([[0, "#ffffff", 0.62], [0.45, "#ffffff", 0.3], [1, "#ede9fe", 0.22]])}</linearGradient>
      <filter id="nav-glow" x="-15%" y="-15%" width="130%" height="130%"><feGaussianBlur in="SourceAlpha" stdDeviation="5" result="b"/>
        <feFlood flood-color="#ffffff" flood-opacity="0.9"/><feComposite in2="b" operator="in" result="g"/>
        <feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
    svg.insertBefore(defs, svg.firstChild);
  }
  // Kontextdaten je Ortsteil (kontext.json, pipeline/kontext.py): Einordnung, kein Urteil; alle Werte abgeleitet.
  // Gefärbt werden nur Anteile und Mittelwerte – Zahlen wie Kitas oder Haltestellen bilden vor allem die Größe ab.
  const KONTEXT_FARBE = { unter_18: "Anteil unter 18 Jahren", ab_65: "Anteil ab 65 Jahren", miete: "Nettokaltmiete (Zensus 2022)",
    bodenrichtwert: "Bodenrichtwert Wohnbauland", hitze: "Hitze: dringender Handlungsbedarf", ueberschwemmung: "Im Überschwemmungsgebiet",
    wahlbeteiligung: "Wahlbeteiligung Ratswahl 2025" };
  const KONTEXT_STEP = { miete: 0.1, bodenrichtwert: 10 };
  const kKey = (m) => (m || "").startsWith("kontext-") ? m.slice(8) : null;
  function kFmt(key, v) {
    if (v == null) return "–";
    const unit = kontext.meta.kennzahlen[key].einheit;
    if (unit === "%") return `${Number(v).toLocaleString("de-DE", { maximumFractionDigits: 1 })} %`;
    if (unit === "€/m²") return `${Number(v).toLocaleString("de-DE", { minimumFractionDigits: key === "miete" ? 2 : 0, maximumFractionDigits: 2 })} €/m²`;
    return de(v);
  }
  // Wert eines Gebiets aus index.json (Ortsteile tragen stadtbezirk, Stadtbezirke nicht)
  const kValue = (info, key) => ((info.stadtbezirk ? kontext.ortsteile : kontext.bezirke)[info.name] || {})[key] ?? null;
  // Stufen nach Quintilen der Ortsteile, gerundet (Prozent ganz, Miete 0,1 €, Bodenrichtwert 10 €); gleich für Stadtbezirke
  function kBreaks(key) {
    const v = Object.values(kontext.ortsteile).map((o) => o[key]).filter((x) => x != null).sort((a, b) => a - b);
    const st = KONTEXT_STEP[key] || 1;
    const br = [0.2, 0.4, 0.6, 0.8].map((q) => Math.round(Math.ceil(v[Math.floor(q * (v.length - 1))] / st) * st * 10) / 10);
    return [...new Set(br)].filter((b) => b > 0);   // keine Klasse „unter 0 %“ (viele Ortsteile ohne Überschwemmungsgebiet)
  }
  // Tabellenzelle; beim Bodenrichtwert der Anteil der Einwohner in einer Zone, wenn viele außerhalb wohnen
  // (Misch- und Kerngebiete ohne Zone für Wohnbauland; Schwelle aus kontext.json)
  function kCell(key, o) {
    const v = kFmt(key, o[key]), cov = o.bodenrichtwert_abdeckung, ab = kontext.meta.bodenrichtwert_hinweis_ohne_zone;
    const ohne = kontext.meta.kennzahlen[key]?.ohne_wert;
    if (o[key] == null && ohne && o.einwohner >= kontext.meta.mindest_einwohner) return `${v}<br><span class="kontext-note">${esc(ohne)}</span>`;
    if (key !== "bodenrichtwert" || o[key] == null || cov == null || ab == null || 100 - cov < ab) return v;
    return `${v}<br><span class="kontext-note">gilt für ${Math.round(cov)} % der Einwohner, die übrigen wohnen außerhalb von Zonen für Wohnbauland</span>`;
  }
  // fehlender Wert: Grund laut kontext.json (z. B. „ohne eigenen Stimmbezirk“), sonst die Mindestgröße
  const kOhne = (key) => `keine Angabe (${esc(kontext.meta.kennzahlen[key]?.ohne_wert || `unter ${de(kontext.meta.mindest_einwohner)} Einwohnern`)})`;
  // „8,30 bis unter 8,90 €/m²“: die Einheit nur einmal
  const kNum = (key, v) => kFmt(key, v).replace(/\s?(%|€\/m²)$/, "");
  const kRanges = (br, key) => [0, ...br].map((lo, k) => (k === 0 ? `unter ${kFmt(key, br[0])}` : k === br.length ? `ab ${kFmt(key, lo)}`
    : `${kNum(key, lo)} bis unter ${kFmt(key, br[k])}`));
  function kQuelle(key) {
    const d = kontext.meta.kennzahlen[key], q = kontext.meta.quellen[d.quelle] || {};
    return { ...d, q, stand: q.stand ? (q.stand.length === 10 ? fmtDate(q.stand) : q.stand) : "" };
  }
  // Steckbrief in der Liste: alle Kennzahlen des Gebiets neben dem Stadtbezirk (Ortsteil) bzw. ganz Wuppertal (Stadtbezirk)
  function fillKontext() {
    const box = $("#kontext-box");
    if (!box) return;
    const own = kontext && area && (area.kind === "ortsteil" ? kontext.ortsteile[area.name] : area.kind === "bezirk" ? kontext.bezirke[area.name] : null);
    if (!own) { box.hidden = true; return; }
    const bez = area.kind === "ortsteil" ? areaBezirk() : null;
    const cmp = bez ? kontext.bezirke[bez] : kontext.bonn, cmpName = bez ? `Stadtbezirk ${bez}` : "ganz Wuppertal";
    const klein = own.einwohner < kontext.meta.mindest_einwohner;
    const rows = (kontext.meta.reihenfolge || Object.keys(kontext.meta.kennzahlen)).map((k) => `<tr><th scope="row">${esc(kontext.meta.kennzahlen[k].titel)}</th>
      <td>${kCell(k, own)}</td><td>${kCell(k, cmp)}</td></tr>`).join("");
    const quellen = Object.values(kontext.meta.quellen).map((q) => `<li>${safeUrl(q.url) ? `<a href="${safeUrl(q.url)}">${esc(q.titel)}</a>` : esc(q.titel)}
      – ${esc(q.lizenz)}${q.stand ? `, Stand ${esc(q.stand.length === 10 ? fmtDate(q.stand) : q.stand)}` : ""}${q.uebergang ? ` (${esc(q.uebergang)})` : ""}</li>`).join("");
    const methoden = (kontext.meta.reihenfolge || Object.keys(kontext.meta.kennzahlen)).map((k) => kontext.meta.kennzahlen[k]).map((d) => `<li><strong>${esc(d.titel)}:</strong> ${esc(d.methode)}</li>`).join("");
    box.innerHTML = `<summary>Zahlen zu ${esc(area.name)}<span class="derived">abgeleitet</span></summary>
      <p class="hint">Zur Einordnung der Vorlagen, kein Urteil über das Gebiet. Alle Werte sind auf ${area.kind === "ortsteil" ? "Quartiere" : "Stadtbezirke"} umgerechnet; Stichtage verschieden.${klein ? ` Unter ${de(kontext.meta.mindest_einwohner)} Einwohnern keine Anteile und Mittelwerte.` : ""}</p>
      <table class="kontext-table"><thead><tr><th scope="col">Kennzahl</th><th scope="col">${esc(area.name)}</th><th scope="col">${esc(cmpName)}</th></tr></thead>
      <tbody>${rows}</tbody></table>
      ${anliegenSteckbrief(bez)}
      <details class="acc"><summary>Quellen und Methode</summary><div><ul>${quellen}</ul><ul>${methoden}</ul></div></details>`;
    box.hidden = false;
  }
  // Mängelmelder (anliegen.json, pipeline/anliegen.py): Meldungen der Einwohnerschaft der letzten 90 Tage nach den
  // Gruppen der Stadt, getrennt von den Kennzahlen und den Vorlagen; kleine Werte als „unter 3“, keine Einzelmeldungen
  function anliegenSteckbrief(bez) {
    if (!anliegen) return "";
    const own = (area.kind === "ortsteil" ? anliegen.ortsteile : anliegen.bezirke)[area.name] || null;   // fehlt: keine Meldung
    const cmp = bez ? anliegen.bezirke[bez] : anliegen.bonn, cmpName = bez ? `Stadtbezirk ${bez}` : "ganz Wuppertal";
    const m = anliegen.meta, num = (v) => (v == null ? "unter 3" : typeof v === "number" ? de(v) : esc(v));
    const rows = [...m.gruppen, "gesamt"].map((g) => `<tr><th scope="row">${g === "gesamt" ? "Zusammen" : esc(g)}</th>
      <td>${num((own || {})[g])}</td><td>${num((cmp || {})[g])}</td></tr>`).join("");
    // „Ortsteil“ unten bleibt: nennt das Feld der Bonner Quelle (Zusatzthema anliegen, abgeschaltet, nicht umgestellt)
    const teil = m.unvollstaendig_vor ? ` Aufgezeichnet seit ${fmtDate(m.unvollstaendig_vor)}; frühere Meldungen nur, soweit sie an diesem Tag noch öffentlich waren.` : "";
    return `<section class="anliegen" aria-labelledby="anliegen-h"><h4 id="anliegen-h">Meldungen im Mängelmelder</h4>
      <p class="hint">${esc(m.hinweis)} Gezählt: ${fmtDate(m.von)} bis ${fmtDate(m.bis)} (${m.tage} Tage).${teil}</p>
      <table class="kontext-table"><thead><tr><th scope="col">Gruppe der Stadt</th><th scope="col">${esc(area.name)}</th><th scope="col">${esc(cmpName)}</th></tr></thead>
      <tbody>${rows}</tbody></table>
      <p class="hint">Quelle: <a href="${safeUrl(m.url)}">${esc(m.titel)}</a> – ${esc(m.lizenz.replace(/\s*\(.*\)$/, ""))}, Abruf ${fmtDate(m.abruf)}; nur Kategorie, Tag, Ortsteil und Status übernommen.</p></section>`;
  }
  // Vorgang: zwei bis drei Kennzahlen passend zum (abgeleiteten) Thema, nur bei genau einem Ortsteil (eigene Ortsbezüge)
  const KONTEXT_THEMA = { bauen: ["bodenrichtwert", "miete"], soziales: ["miete", "ab_65", "unter_18"],
    bildung: ["unter_18", "kitas", "kita_plaetze_ue3"], kinder: ["unter_18", "kitas", "kita_plaetze_u3"],
    verkehr: ["haltestellen", "einwohner"], umwelt: ["hitze", "ueberschwemmung"] };
  function kontextVorgang(p) {
    if (!kontext) return "";
    const own = p.locations.filter((l) => l.method !== "vererbt");
    const ots = [...new Set(own.map((l) => l.ortsteil).filter(Boolean))];
    if (ots.length !== 1 || !kontext.ortsteile[ots[0]]) return "";
    const ot = ots[0], bez = (kontext.stadtbezirk_je_ortsteil || {})[ot];
    if (!bez || own.some((l) => l.stadtbezirk && l.stadtbezirk !== bez)) return "";   // Ortsbezüge in einem anderen Stadtbezirk
    const keys = [...new Set((p.themes || []).flatMap((t) => KONTEXT_THEMA[t.theme] || []))].slice(0, 3);
    const v = kontext.ortsteile[ot], b = kontext.bezirke[bez] || {};
    if (!keys.some((k) => v[k] != null)) return "";
    const rows = keys.map((k) => `<tr><th scope="row">${esc(kontext.meta.kennzahlen[k].titel)}</th><td>${kCell(k, v)}</td><td>${kCell(k, b)}</td></tr>`).join("");
    const qs = [...new Set(keys.map((k) => kontext.meta.kennzahlen[k].quelle))].map((q) => kontext.meta.quellen[q]).filter(Boolean)
      .map((q) => `${esc(q.titel)} (${esc(q.lizenz)}${q.stand ? `, Stand ${esc(q.stand.length === 10 ? fmtDate(q.stand) : q.stand)}` : ""})`).join("; ");
    return `<section class="kontext-vorgang" aria-labelledby="kontext-h"><h4 id="kontext-h">Zum Quartier ${esc(ot)} <span class="derived">abgeleitet</span></h4>
      <table class="kontext-table"><thead><tr><th scope="col">Kennzahl</th><th scope="col">${esc(ot)}</th><th scope="col">Stadtbezirk ${esc(bez)}</th></tr></thead>
      <tbody>${rows}</tbody></table>
      <p class="hint">Einordnung, kein Beleg für die Vorlage und kein Urteil über das Quartier. Auswahl nach dem abgeleiteten Thema; Werte auf Quartiere umgerechnet.${v.einwohner < kontext.meta.mindest_einwohner ? ` Unter ${de(kontext.meta.mindest_einwohner)} Einwohnern keine Anteile und Mittelwerte.` : ""} Quellen: ${qs}.</p></section>`;
  }
  // Stufengrenzen: Ortsteile nach Quintilen, Stadtbezirke in gleichen Abständen bis zum Höchstwert
  function quintiles(values) {
    const v = [...values].sort((a, b) => a - b);
    return [...new Set([0.2, 0.4, 0.6, 0.8].map((q) => v[Math.floor(q * (v.length - 1))] + 1))];
  }
  const ranges = (br) => [0, ...br].map((lo, k) => (k === br.length ? `ab ${de(lo)}` : `${de(lo)}–${de(br[k] - 1)}`));
  // Anteile in Prozent: Grenzen auf ganze Prozent gerundet
  function shareBreaks(values, quant) {
    const v = values.filter((x) => x != null).sort((a, b) => a - b);
    if (!v.length) return [];
    const br = quant ? [0.2, 0.4, 0.6, 0.8].map((q) => Math.ceil(v[Math.floor(q * (v.length - 1))]))
      : [0.2, 0.4, 0.6, 0.8].map((q) => Math.ceil(q * v[v.length - 1]));
    return [...new Set(br.filter((b) => b > 0))];
  }
  const shareRanges = (br) => [0, ...br].map((lo, k) => (k === br.length ? `ab ${pct(lo)}` : `${pct(lo)} bis unter ${pct(br[k])}`));
  function navBreaks() {
    if (!index) { otBreaks = bzBreaks = []; return; }
    if (kKey(navMetric)) {
      otBreaks = bzBreaks = kBreaks(kKey(navMetric));
    } else if (!navMetric) {
      otBreaks = quintiles(index.ortsteile.map((o) => o.jahr || 0));
      const maxBz = Math.max(1, ...index.bezirke.map((b) => b.jahr || 0));
      bzBreaks = [0.2, 0.4, 0.6, 0.8].map((q) => Math.round(q * maxBz) + 1);
    } else {
      otBreaks = shareBreaks(index.ortsteile.map(metricValue), true);
      bzBreaks = shareBreaks(index.bezirke.map(metricValue), false);
    }
  }
  // Zahl im Hinweis beim Überfahren und in der Beschriftung
  // „1 Vorlage“, sonst „Vorlagen“ (auch 0), wie flName (CLAUDE.md 9, 11.11.2026)
  function navTip(info, scope) {
    const alle = scope === "bz" ? info.alle : info.count;
    if (!navMetric) return `<span class="nav-big">${de(info.jahr)}</span> ${vorlageWort(info.jahr)} in den letzten 12 Monaten
      <br><span class="nav-dim">${de(alle)} ${vorlageWort(alle)} ${seitText()}</span>${fact(info.auffaellig)}`;
    const kk = kKey(navMetric);
    if (kk) {
      const v = kValue(info, kk), d = kQuelle(kk), b = scope === "ot" ? kontext.bezirke[info.stadtbezirk] : null;
      if (v == null) return `${esc(d.titel)}: <span class="nav-dim">${kOhne(kk)}</span>`;
      return `<span class="nav-big">${kFmt(kk, v)}</span> ${esc(d.titel)}
        <br><span class="nav-dim">${b ? `Stadtbezirk ${esc(info.stadtbezirk)} ${kFmt(kk, b[kk])} · ` : ""}ganz Wuppertal ${kFmt(kk, kontext.bonn[kk])} · Stand ${esc(d.stand)} · abgeleitet</span>`;
    }
    const label = esc(THEMES[navMetric]), stadt = (index.zahlen?.themen_stadt || {})[navMetric] || 0;
    if (!info.themen) return `${label}: <span class="nav-dim">zu wenige Vorlagen für einen Anteil (unter ${de(index.zahlen?.themen_min || 20)})</span>`;
    const [n, share] = info.themen[navMetric] || [0, 0];
    return `<span class="nav-big">${pct(share)}</span> der Vorlagen: ${label}
      <br><span class="nav-dim">${de(n)} von ${de(alle)} ${vorlageWort(alle)} ${seitText()} · ganz ${STADT_NAME} ${pct(stadt)} · Themen abgeleitet</span>`;
  }
  const navNumber = (info) => (!index ? "" : kKey(navMetric) ? kFmt(kKey(navMetric), kValue(info, kKey(navMetric)))
    : !navMetric ? de(info.jahr) : info.themen ? pct((info.themen[navMetric] || [0, 0])[1]) : "–");
  // Gebietskarte ohne index.json: Name, Stadtbezirk und Schlüssel aus der Fläche, keine Zahlen
  const otInfo = (l) => (!index ? flInfo(l.feature) : index.ortsteile.find((o) => o.name === l.feature.properties.ortsteil_bez) || {});
  const bzInfo = (l) => (!index ? { name: l.feature.properties.bezirk_bez } : index.bezirke.find((b) => b.name === l.feature.properties.bezirk_bez) || {});
  const flInfo = (f) => ({ name: f.properties.ortsteil_bez, stadtbezirk: f.properties.bezirk_bez, slug: slug(f.properties.ortsteil_bez) });
  // Themenebene: statt der Zahl der Vorlagen der Anteil eines Themas an allen Vorlagen des Gebiets seit Beginn der Daten
  // (index.json, gebietszahlen.theme_shares; Themen abgeleitet); unter der Mindestzahl grau
  let navMetric = "";
  const NAV_NONE = "hsl(240, 6%, 82%)";
  const metricValue = (info) => (kKey(navMetric) ? kValue(info, kKey(navMetric))
    : !navMetric ? info.jahr || 0 : info.themen ? (info.themen[navMetric] || [0, 0])[1] : null);
  const PROZENT = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 0 });
  const pct = (v) => `${PROZENT.format(Number(v))} %`;
  // Gebietskarte: alle Flächen in der hellsten Stufe (keine Zahlen, keine Abstufung)
  const navFill = (info, br) => { if (!index) return step(0); const v = metricValue(info); return v == null ? NAV_NONE : step(klass(v, br)); };
  const fact = (a) => (a ? `<br><span class="nav-dim">Auffällig häufig: ${esc(a.label)} (${a.anteil} % hier, ${a.anteil_stadt} % in ganz ${STADT_NAME})</span>` : "");
  // bringToFront hängt den Pfad im DOM um; ein fokussierter Pfad verlöre dabei den Fokus (an <body>), deshalb bleibt er
  // an seinem Platz (Fokusstrich liegt ohnehin oben, siehe initMap). Für Flächen (glassOn) und Punkte (highlight).
  function nachVorn(layer) {
    if (document.activeElement !== layer.getElement?.()) layer.bringToFront();
  }
  // Tastatur auf Inhalten der Karte (WCAG 2.1.1, 2.4.3): Leaflet 1.9.4 setzt an SVG-Pfaden weder tabindex noch Rolle.
  // Chromium erreichte Pfade mit Tooltip trotzdem per Tab (bindTooltip hängt focus- und blur-Listener an den Pfad), ohne
  // Namen; Firefox erreicht SVG-Pfade nur mit tabindex; aktivieren ließen sie sich in keinem Browser (Messung 10.11.2026,
  // inventur/WCAG_vorpruefung.md). Deshalb trägt jede Ebene mit Ziel (Stadtbezirk, Quartier, Einzelpunkt,
  // Bebauungsplan) ihre Angaben in layer.taste; bei „layeradd“ und nach jeder Verschiebung bekommt ihr Pfad
  // role="button", einen Namen aus vorhandenen Daten (aria-label), data-ziel und tabindex: 0, wenn Fläche oder Punkt das
  // freie Kartenfeld (mapPadding) schneidet, sonst -1 (klickbar und im Barrierefreiheitsbaum, aber kein Tab-Halt; die
  // Karte holt solche Inhalte per Pfeiltasten ins Bild). An der Ebene, weil Leaflet den Pfad bei jedem Hinzufügen neu
  // anlegt (markercluster, updateNav). Eingabe- und Leertaste lösen einen Klick aus (initMap).
  // Ausnahmen von 0 (Durchsicht 10.11.2026, Messung mit erfundenen Daten in Originalmenge): Bebauungspläne nur, wenn
  // höchstens PLAN_HALTE im freien Feld liegen, sonst alle -1 (in der Übersicht lägen sonst rund 690 Halte vor den
  // Kartenknöpfen; Hinweis in der Legende, dazu „Pläne im Gebiet als Liste“); in der Ansicht eines Stadtbezirks
  // (navFocus) nur dessen Quartiere, die übrigen sind abgeblendet und -1 (sonst sprang Tab vom ersten Quartier in
  // andere Stadtbezirke).
  const PLAN_HALTE = 25;
  let planHalteAus = false;
  // ohneBeschreibung: Der Tooltip wiederholt nur den Namen (Einzelpunkt, Plan); Leaflet verweist beim Öffnen mit
  // aria-describedby auf ihn, das fiele für Bildschirmleser doppelt aus. Leaflet setzt den Verweis erst nach
  // „tooltipopen“, deshalb danach entfernen.
  const tastbar = (layer, name, ziel, extra = {}) => {
    layer.taste = { name, ziel, art: ziel.split(":")[0], ...extra };
    if (extra.ohneBeschreibung) layer.on("tooltipopen", () => queueMicrotask(() => layer.getElement?.()?.removeAttribute("aria-describedby")));
    return layer;
  };
  // Titel für den Namen eines Einzelpunkts, an einer Wortgrenze auf höchstens 80 Zeichen gekürzt
  const kurzTitel = (t, n = 80) => { t = String(t || "").replace(/\s+/g, " ").trim(); if (t.length <= n) return t; const k = t.slice(0, n - 1); return `${k.slice(0, k.lastIndexOf(" ") > n / 2 ? k.lastIndexOf(" ") : k.length)}…`; };
  // freies Kartenfeld einmal je Aufgabe messen (mapPadding liest Breiten), nicht je Pfad
  let feldMerk;
  function freiesFeld() {
    if (feldMerk !== undefined) return feldMerk;
    feldMerk = null;
    queueMicrotask(() => { feldMerk = undefined; });
    if (!map || !map._loaded) return null;
    const p = mapPadding(), px = map.getPixelBounds();
    const min = px.min.add(p.paddingTopLeft), max = px.max.subtract(p.paddingBottomRight);
    if (min.x < max.x && min.y < max.y) feldMerk = L.latLngBounds(map.unproject(min), map.unproject(max));
    return feldMerk;
  }
  function tastenAttribute(layer) {
    const el = layer.getElement?.(), t = layer.taste;
    if (!el || !t) return;
    const name = t.name();
    if (el.getAttribute("role") !== "button") el.setAttribute("role", "button");
    if (el.getAttribute("aria-label") !== name) el.setAttribute("aria-label", name);
    el.dataset.ziel = t.ziel;
    if (t.bezirk) el.dataset.bezirk = t.bezirk;
    if (t.aktuell?.()) el.setAttribute("aria-current", "true"); else el.removeAttribute("aria-current");
    if (el === document.activeElement && el.hasAttribute("tabindex")) return;   // fokussierter Pfad behält seinen Halt
    const halt = imFeld(layer) && !(t.art === "plan" && planHalteAus) && !(t.art === "ortsteil" && navFocus && t.bezirk !== navFocus);
    el.setAttribute("tabindex", halt ? "0" : "-1");
  }
  function imFeld(layer) {
    const feld = freiesFeld();
    return !feld || (layer.getLatLng ? feld.contains(layer.getLatLng()) : feld.intersects(layer.getBounds()));
  }
  function kartenTastatur() {
    if (!map) return;
    feldMerk = undefined;   // neu messen: Blätter können seit dem letzten Aufruf derselben Aufgabe auf- oder zugegangen sein
    let plaene = 0;
    if (allPlans) allPlans.eachLayer((l) => { if (plaene <= PLAN_HALTE && imFeld(l)) plaene++; });
    planHalteAus = plaene > PLAN_HALTE;
    map.eachLayer((l) => { if (l.taste) tastenAttribute(l); });
  }
  // Fokus nach dem Aktivieren per Tastatur: Leaflet entfernt den Pfad, wenn die Ansicht wechselt (Stadtbezirk → seine
  // Quartiere, Quartier → Gebiet laden), der Fokus fiel dann an <body>. Für kurze Zeit nach dem Aktivieren rückt er auf
  // das erste vorhandene Ziel der Liste (z. B. erstes Quartier des Stadtbezirks), sonst auf die Karte; liegt er schon
  // woanders (weiter getabbt), bleibt er dort.
  let fokusZiel = null;
  function fokusRetten() {
    const z = fokusZiel;
    if (!z || !map) return;
    if (Date.now() > z.bis) { fokusZiel = null; return; }
    const a = document.activeElement;
    if (a && a !== document.body && a !== z.gesetzt) { fokusZiel = null; return; }
    if (a === z.gesetzt && a !== map.getContainer()) return;   // Fokus liegt noch auf dem Pfad
    const mit = { preventScroll: true, focusVisible: true };
    for (const sel of z.ziele) {
      const el = map.getContainer().querySelector(`.leaflet-map-pane path${sel}`);
      if (!el) continue;
      if (el !== a) el.focus(mit);
      z.gesetzt = el;
      return;
    }
    if (a !== map.getContainer()) map.getContainer().focus(mit);
    z.gesetzt = map.getContainer();
  }
  const zielSel = (name, wert) => `[data-${name}="${CSS.escape(wert)}"]`;
  // Fokusziele nach einem Wechsel der Ansicht: die Fläche selbst, sonst beim Stadtbezirk sein erstes Quartier, beim
  // Quartier sein Stadtbezirk
  function zieleNach(el) {
    const ziel = el.dataset.ziel || "", bezirk = el.dataset.bezirk;
    return ziel.startsWith("bezirk:") ? [zielSel("ziel", ziel), zielSel("bezirk", ziel.slice(7))]
      : [zielSel("ziel", ziel), ...(bezirk ? [zielSel("ziel", `bezirk:${bezirk}`)] : [])];
  }
  // Überfahren holt die Fläche nach vorn (Glanz über den Nachbarn); beim Verlassen kehrt der Pfad an seinen Platz
  // zurück, sonst änderte jedes Überfahren dauerhaft die Tab-Folge (DOM-Folge, WCAG 2.4.3)
  const glassOn = (layer) => {
    layer.setStyle(GLASS);
    const el = layer.getElement();
    if (el && !layer.platz && document.activeElement !== el) layer.platz = { eltern: el.parentNode, vor: el.nextSibling };
    nachVorn(layer);
    el?.setAttribute("filter", "url(#nav-glow)");
  };
  const glassOff = (layer, style) => {
    layer.setStyle(style);
    const el = layer.getElement(), p = layer.platz;
    layer.platz = null;
    el?.removeAttribute("filter");
    if (!el || !p || el.parentNode !== p.eltern || document.activeElement === el) return;
    if (p.vor === null || p.vor.parentNode === p.eltern) p.eltern.insertBefore(el, p.vor);
  };
  const bzStyle = (layer) => ({ ...BZ_LINE, fillColor: navFill(bzInfo(layer), bzBreaks) });
  let navBezirke = null, navOrtsteile = null, bonnBounds = null, navDeep = false, navFocus = null, navLabels = null, navMode = null, navLabelZoom = null, navLegend = null;
  const ZAHL = new Intl.NumberFormat("de-DE");
  const de = (n) => ZAHL.format(Number(n || 0));
  const vorlageWort = (n) => (Number(n || 0) === 1 ? "Vorlage" : "Vorlagen");
  // Zoomstufe, bei der ganz Wuppertal ins freie Kartenfeld passt; bis dahin sind die Stadtbezirke anklickbar
  function wholeZoom() {
    const p = mapPadding(), b = grenzen(bonnBounds);
    if (!b) return STADT_ZOOM;
    return map.getBoundsZoom(b, false, L.point(p.paddingTopLeft[0] + p.paddingBottomRight[0], p.paddingTopLeft[1] + p.paddingBottomRight[1]));
  }
  function chooseArea(value) {
    navDeep = false;
    navFocus = null;
    updateNav();
    range = null;
    if (tl) tl.reset();
    loadArea(value);
  }
  const otStyle = (layer) => {
    const inFocus = navFocus && layer.feature.properties.bezirk_bez === navFocus;
    return { ...NAV_LINE, opacity: inFocus ? 0.7 : 0.4, fillOpacity: navFocus && !inFocus ? 0.35 : 1, fillColor: navFill(otInfo(layer), otBreaks) };
  };
  function initNav() {
    if (!index && !gebietskarte) return;
    map.createPane("gebiete").style.zIndex = 350;
    // Reihenfolge der Features alphabetisch: Leaflet hängt die Pfade in dieser Reihenfolge an, sie ist die Tab-Folge
    // (die Flächen überlappen sich nicht, die Zeichenreihenfolge ist gleichgültig)
    const abc = (fc, k) => fc && { ...fc, features: [...(fc.features || [])].sort((a, b) => String(a.properties[k]).localeCompare(String(b.properties[k]), "de")) };
    // Name der Fläche für Bildschirmleser: Art, Name (Quartier mit Stadtbezirk) und bei der Grundfärbung die Zahl wie in
    // der Beschriftung
    const flName = (art, info, bezirk) => `${art} ${info.name}${bezirk ? ` im Stadtbezirk ${bezirk}` : ""}${!navMetric && info.jahr != null ? `, ${de(info.jahr)} ${vorlageWort(info.jahr)} in den letzten 12 Monaten` : ""}`;
    // Tooltips der Flächen ohne Bezug auf Maus, Finger oder Tastatur („Zeigt …“ statt „Klick zeigt …“): Leaflet verweist
    // mit aria-describedby auf den offenen Tooltip, Bildschirmleser lesen ihn als Beschreibung vor (CLAUDE.md 9, 11.11.2026)
    navOrtsteile = L.geoJSON(abc(geo.ortsteil, "ortsteil_bez"), {
      pane: "gebiete", renderer: navRenderer, style: NAV_LINE, attribution: GEBIETE_NAMENSNENNUNG,
      filter: (f) => (index ? index.ortsteile.some((o) => o.name === f.properties.ortsteil_bez) : !!f.properties.ortsteil_bez),
      onEachFeature(f, layer) {
        const o = index ? index.ortsteile.find((x) => x.name === f.properties.ortsteil_bez) : flInfo(f);
        const current = () => (index ? area && area.kind === "ortsteil" && area.key === o.slug : gewaehlt === o.slug);
        // Gebietskarte: Name und Stadtbezirk statt Zahlen; der Klick zeigt das Quartier vergrößert (keine Vorlagen)
        layer.bindTooltip(() => (index ? `<strong>${esc(o.name)}</strong><br>${navTip(o, "ot")}
          <br><span class="nav-dim">${current() ? "Gewähltes Quartier" : "Zeigt die Vorlagen des Quartiers"}</span>`
          : `<strong>${esc(o.name)}</strong><br><span class="nav-dim">Quartier im Stadtbezirk ${esc(o.stadtbezirk)}</span>
          <br><span class="nav-dim">${current() ? "Gewähltes Quartier" : "Zeigt das Quartier vergrößert"} · ${RATSDATEN_FOLGEN}</span>`), { sticky: true, className: "nav-tip" });
        layer.on({ mouseover: () => glassOn(layer), mouseout: () => glassOff(layer, otStyle(layer)) });
        layer.on("click", () => { if (!index) zeigeQuartier(layer, o); else if (!current()) chooseArea(`ortsteil:${o.slug}`); });
        tastbar(layer, () => flName("Quartier", o, f.properties.bezirk_bez), `ortsteil:${o.slug}`, { aktuell: current, bezirk: f.properties.bezirk_bez });
      },
    });
    navBezirke = L.geoJSON(abc(geo.bezirk, "bezirk_bez"), {
      pane: "gebiete", renderer: navRenderer, style: BZ_LINE, attribution: GEBIETE_NAMENSNENNUNG,
      onEachFeature(f, layer) {
        const name = f.properties.bezirk_bez;
        const n = index ? index.ortsteile.filter((o) => o.stadtbezirk === name).length
          : geo.ortsteil.features.filter((x) => x.properties.bezirk_bez === name).length;
        const b = bzInfo(layer);
        layer.bindTooltip(() => `<strong>Stadtbezirk ${esc(name)}</strong> <span class="nav-dim">· ${n} ${Number(n) === 1 ? "Quartier" : "Quartiere"}</span> <br>${index ? navTip(b, "bz") : `<span class="nav-dim">${RATSDATEN_FOLGEN}</span>`}
          <br><span class="nav-dim">Zeigt die Quartiere des Stadtbezirks</span>`, { sticky: true, className: "nav-tip" });
        layer.on({ mouseover: () => glassOn(layer), mouseout: () => glassOff(layer, bzStyle(layer)) });
        layer.on("click", () => {
          navDeep = true; // die Ortsteile anbieten, auch wenn der Bezirk ganz Wuppertal ausfüllt
          navFocus = name;
          map.fitBounds(layer.getBounds(), mapPadding());
          updateNav(true);
        });
        tastbar(layer, () => flName("Stadtbezirk", { ...b, name }), `bezirk:${name}`);
      },
    });
    bonnBounds = navBezirke.getBounds();
    if (wholeBtn && grenzen(bonnBounds)) wholeBtn.title = "Karte auf ganz Wuppertal zoomen; Stadtbezirke und Quartiere lassen sich anklicken";
    const f = new URLSearchParams(location.search).get("flaechen");
    if (Object.hasOwn(THEMES, f || "") && index?.zahlen?.themen_stadt) navMetric = f;
    if (kontext && Object.hasOwn(KONTEXT_FARBE, kKey(f) || "")) navMetric = f;
    navBreaks();
    navBezirke.eachLayer((l) => l.setStyle(bzStyle(l)));
    // Gebietskarte: keine Legende der Flächen (keine Zahlen); Namensnennung in der Kartenzeile
    if (!index) { map.on("zoomend", () => updateNav()); updateNav(); return; }
    // Legende der Flächen: Stufen der jeweils sichtbaren Ebene; oben im Stapel der Legenden, eingeklappt
    navLegend = L.DomUtil.create("details", "nav-legend");
    const themes = index.zahlen?.themen_stadt ? Object.entries(THEMES) : [];
    const kx = kontext ? Object.entries(KONTEXT_FARBE) : [];
    const opt = (k, v) => `<option value="${k}"${k === navMetric ? " selected" : ""}>${esc(v)}</option>`;
    navLegend.innerHTML = `<summary></summary>${themes.length || kx.length ? `<label class="nav-metric">Flächen färben nach
      <select id="nav-metric"><option value="">Zahl der Vorlagen (12 Monate)</option>
      ${themes.length ? `<optgroup label="Anteil eines Themas (${seitText()})">${themes.map(([k, v]) => opt(k, v)).join("")}</optgroup>` : ""}
      ${kx.length ? `<optgroup label="Zahlen zum Gebiet (abgeleitet)">${kx.map(([k, v]) => opt(`kontext-${k}`, v)).join("")}</optgroup>` : ""}</select></label>` : ""}
      <div class="nav-legend-body"></div>`;
    navLegend.querySelector("#nav-metric")?.addEventListener("change", (e) => {
      navMetric = e.target.value;
      navBreaks();
      navBezirke.eachLayer((l) => l.setStyle(bzStyle(l)));
      updateNav(true);
      syncUrl();
    });
    mapStack.prepend(navLegend);
    map.on("zoomend", () => updateNav());
    updateNav();
  }
  // Gebietskarte: Quartier vergrößert zeigen, seinen Stadtbezirk hervorheben und im Vorgangsfeld kurz beschreiben (Name,
  // Stadtbezirk, Quelle); der Fokus bleibt auf der Fläche, Leaflet entfernt sie nicht (gleiche Ebene)
  function zeigeQuartier(layer, o) {
    gewaehlt = o.slug;
    navDeep = true;
    navFocus = o.stadtbezirk;
    map.fitBounds(layer.getBounds(), mapPadding());
    updateNav(true);
    detailSeq++;
    shownPlan = null;
    if (planLayer) { planLayer.remove(); planLayer = null; }
    $("#detail-heading").textContent = "Quartier";
    $("#detail").innerHTML = `<h3 tabindex="-1">Quartier ${esc(o.name)}</h3>
      <dl class="facts"><dt>Stadtbezirk</dt><dd>${esc(o.stadtbezirk)}</dd></dl>
      ${gebietskarteHtml()}
      <details class="acc"><summary>Quellen</summary><ul>
        <li>Fläche des Quartiers und des Stadtbezirks: ${esc(GEBIETE_NAMENSNENNUNG.replace(/^Gebiete: /, ""))}${geo.ortsteil.meta?.geometrie ? `; ${esc(geo.ortsteil.meta.geometrie)}` : ""}</li></ul></details>`;
    $("#announce").textContent = `Quartier ${o.name} im Stadtbezirk ${o.stadtbezirk} gewählt. ${RATSDATEN_FOLGEN}.`;
  }
  // Stand der Geodaten aus dem „meta“ der Flächen (retrieved_at), wenn vorhanden; sonst nichts
  function geoStand() {
    const t = [geo.bezirk.meta?.retrieved_at, geo.ortsteil.meta?.retrieved_at].map(zeitTag).filter(Boolean).sort();
    return t.length ? ` (Geodaten abgerufen am ${fmtDate(t[0])})` : "";
  }
  // Schwerpunkt der größten Teilfläche (Leaflets getCenter nimmt die erste, bei mehrteiligen Flächen oft eine kleine)
  function labelPoint(layer) {
    const rings = [];
    const walk = (x) => (x.length && x[0] instanceof L.LatLng ? rings.push(x) : x.forEach(walk));
    walk(layer.getLatLngs());
    let best = null, bestA = 0;
    for (const r of rings) {
      let a = 0, cx = 0, cy = 0;
      for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
        const f = r[j].lng * r[i].lat - r[i].lng * r[j].lat;
        a += f; cx += (r[j].lng + r[i].lng) * f; cy += (r[j].lat + r[i].lat) * f;
      }
      if (Math.abs(a) > bestA) { bestA = Math.abs(a); best = L.latLng(cy / (3 * a), cx / (3 * a)); }
    }
    return best || layer.getCenter();
  }
  // Namen als ruhende Beschriftung: Stadtbezirke in der Übersicht, Ortsteile des gewählten Bezirks
  // Bezirksnamen in die Mitte seiner Ortsteile, gewichtet nach Zahl der Vorlagen (bei einem Stadtbezirk mit ungleich
  // verteilten Ortsteilen läge der geometrische Schwerpunkt abseits der Vorlagen; Regel aus Bonn)
  function bezirkPoint(layer) {
    const name = layer.feature.properties.bezirk_bez;
    if (!index) return labelPoint(layer);
    let w = 0, lat = 0, lng = 0;
    navOrtsteile.eachLayer((l) => {
      if (l.feature.properties.bezirk_bez !== name) return;
      const n = (index.ortsteile.find((o) => o.name === l.feature.properties.ortsteil_bez) || {}).count || 0, c = labelPoint(l);
      w += n; lat += c.lat * n; lng += c.lng * n;
    });
    return w ? L.latLng(lat / w, lng / w) : labelPoint(layer);
  }
  function labels(layers, cls) {
    if (navLabels) navLabels.remove();
    navLabels = L.layerGroup(layers.map((l) => L.tooltip({ permanent: true, direction: "center", className: `nav-label ${cls}`, interactive: false })
      .setLatLng(l.feature.properties.ortsteil_bez ? labelPoint(l) : bezirkPoint(l))
      .setContent(`${esc(l.feature.properties.ortsteil_bez || l.feature.properties.bezirk_bez)}${index ? `<span class="nav-n">${navNumber(l.feature.properties.ortsteil_bez ? otInfo(l) : bzInfo(l))}</span>` : ""}`))).addTo(map);
    // ruhende Beschriftung nur für das Auge: Name und Zahl stehen im Namen der Fläche (tastbar), Leaflet gibt ihr
    // role="tooltip" ohne Verweis, Bildschirmleser läsen sie doppelt
    navLabels.eachLayer((t) => t.getElement()?.setAttribute("aria-hidden", "true"));
    if (cls === "nav-label-bz") labelsEntzerren(layers);
  }
  // Überlappen sich zwei Bezirksnamen (der gewichtete Punkt eines großen Bezirks rückt an einen schmalen Nachbarn,
  // in Wuppertal Langerfeld-Beyenburg an Heckinghausen), rückt der Name des größeren Bezirks auf den Schwerpunkt
  // seiner Fläche zurück
  function labelsEntzerren(layers) {
    const tips = navLabels.getLayers(), flaeche = (l) => { const b = l.getBounds(); return (b.getNorth() - b.getSouth()) * (b.getEast() - b.getWest()); };
    const box = (t) => t.getElement()?.getBoundingClientRect();
    const ueber = (a, b) => a && b && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
    const paare = () => { const r = []; for (let i = 0; i < tips.length; i++) for (let j = i + 1; j < tips.length; j++) if (ueber(box(tips[i]), box(tips[j]))) r.push([i, j]); return r; };
    for (const [i, j] of paare()) {
      const k = flaeche(layers[i]) >= flaeche(layers[j]) ? i : j;
      tips[k].setLatLng(labelPoint(layers[k]));
    }
    // Bleiben Überlappungen (Stadt klein gezeichnet, z. B. 1024 px mit Startfenster): kleinere Schrift, dann die
    // beiden Namen senkrecht auseinander, zuletzt nur die Namen; die Zahl steht weiter im Namen der Fläche und in der Legende
    const schieben = () => {
      for (let n = 0; n < 3; n++) for (const [i, j] of paare()) {
        const a = box(tips[i]), b = box(tips[j]), d = (Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)) / 2 + 1;
        const [o, u] = a.top + a.bottom <= b.top + b.bottom ? [tips[i], tips[j]] : [tips[j], tips[i]];
        for (const [t, dy] of [[o, -d], [u, d]]) t.setLatLng(map.containerPointToLatLng(map.latLngToContainerPoint(t.getLatLng()).add([0, dy])));
      }
    };
    for (const stufe of ["nav-label-eng", "schieben", "nav-label-ohne-zahl"]) {
      if (!paare().length) break;
      if (stufe === "schieben") schieben();
      else tips.forEach((t) => { t.getElement()?.classList.add(stufe); t.update(); });
    }
  }
  function updateNav(force) {
    if (!navOrtsteile) return;
    // Toleranz eine halbe Stufe: auf schmalen Bildschirmen passt einpassen() die Stadt in Viertelstufen ein (z. B. 10,5),
    // wholeZoom() rechnet in ganzen Stufen (10); ein Knopfdruck (+1) schaltet wie bisher in die Quartiere. Bei ganzen
    // Stufen (Desktop) ändert die Toleranz nichts
    const z = map.getZoom(), w = wholeZoom();
    if (z < w - 0.5) { navDeep = false; navFocus = null; }
    const mode = !navDeep && z <= w + 0.5 ? "bezirke" : navFocus ? "fokus:" + navFocus : "ortsteile";
    // gleiche Ebene, aber andere Zoomstufe (z. B. Stadt neu eingepasst, weil die Liste aufging): Bezirksnamen neu setzen
    // und entzerren, sonst überdecken sie sich bei kleiner gezeichneter Stadt wieder (20.11.2026)
    if (mode === navMode && !force) {
      if (mode === "bezirke" && z !== navLabelZoom) { navLabelZoom = z; labels(navBezirke.getLayers(), "nav-label-bz"); }
      return;
    }
    navMode = mode;
    navLabelZoom = z;
    const far = mode === "bezirke";
    // Fokus auf einer Fläche der Ebene, die gleich entfernt wird (z. B. Mausrad bei Fokus auf einem Stadtbezirk): danach
    // auf die entsprechende Fläche der neuen Ebene (fokusRetten), nicht an <body>
    const a = document.activeElement, weg = far ? "ortsteil:" : "bezirk:";
    if (a instanceof SVGPathElement && a.dataset.ziel?.startsWith(weg) && fokusZiel?.gesetzt !== a) fokusZiel = { ziele: zieleNach(a), gesetzt: a, bis: Date.now() + 3000 };
    (far ? navOrtsteile : navBezirke).remove();
    (far ? navBezirke : navOrtsteile).addTo(map);
    navDefs();
    navOrtsteile.eachLayer((l) => l.setStyle(otStyle(l)));
    if (navLegend) {
      const z = index.zahlen || {}, br = far ? bzBreaks : otBreaks;
      const kk = kKey(navMetric), kd = kk && kQuelle(kk);
      navLegend.querySelector(":scope > summary").textContent = "Flächen: " + (kk ? kd.titel : navMetric ? `Anteil ${THEMES[navMetric]}` : `Vorlagen je ${far ? "Stadtbezirk" : "Quartier"} (12 Monate)`);
      navLegend.querySelector(".nav-legend-body").innerHTML = kk
        ? `<ol class="nav-ramp">${kRanges(br, kk).map((r, k) => `<li><span class="nav-sw nav-sw${k}" aria-hidden="true"></span>${r}</li>`).join("")}
            <li><span class="nav-sw nav-sw-none" aria-hidden="true"></span>${kOhne(kk)}</li></ol>
          <p>Je ${far ? "Stadtbezirk" : "Quartier"}, Stufen nach den Werten der Quartiere; ganz Wuppertal ${kFmt(kk, kontext.bonn[kk])}. ${esc(kd.methode)}.
            Quelle: ${esc(kd.q.titel || "")} (${esc(kd.q.lizenz || "")}), Stand ${esc(kd.stand)}${kd.q.uebergang ? `; ${esc(kd.q.uebergang)}` : ""}. <span class="derived">abgeleitet</span> Zur Einordnung, kein Urteil über das Gebiet.</p>`
        : navMetric
        ? `<ol class="nav-ramp">${shareRanges(br).map((r, k) => `<li><span class="nav-sw nav-sw${k}" aria-hidden="true"></span>${r}</li>`).join("")}
            <li><span class="nav-sw nav-sw-none" aria-hidden="true"></span>zu wenige Vorlagen (unter ${de(z.themen_min || 20)})</li></ol>
          <p>Anteil der Vorlagen mit diesem Thema an allen Vorlagen mit Ortsbezug je ${far ? "Stadtbezirk" : "Quartier"} ${seitText()}; in ganz Wuppertal ${pct((z.themen_stadt || {})[navMetric] || 0)}. <span class="derived">abgeleitet</span> Themen aus Amt, Ausschuss und Stichwort; eine Vorlage kann mehrere Themen haben.</p>`
        : `<ol class="nav-ramp">${ranges(br).map((r, k) => `<li><span class="nav-sw nav-sw${k}" aria-hidden="true"></span>${r}</li>`).join("")}</ol>
          <p>Je ${far ? "Stadtbezirk" : "Quartier"}${z.seit ? `, ${fmtDate(z.seit)} bis ${fmtDate(z.bis)}` : ""}. Gezählt werden Vorlagen mit Ortsbezug im Gebiet (Verortung teils abgeleitet); mehr als die Hälfte aller Vorlagen hat keinen. „Auffällig häufig“ beim Überfahren: Thema, das im Gebiet deutlich häufiger vorkommt als in ganz Wuppertal (abgeleitet).</p>`;
    }
    if (far) labels(navBezirke.getLayers(), "nav-label-bz");
    else if (navFocus) labels(navOrtsteile.getLayers().filter((l) => l.feature.properties.bezirk_bez === navFocus), "nav-label-ot");
    else if (navLabels) { navLabels.remove(); navLabels = null; }
    kartenTastatur();   // Namen nach anderer Flächenfärbung, aria-current, Tab-Halte der neuen Ebene
    fokusRetten();
  }
  // CSS-Variablen einmal je Name lesen statt getComputedStyle je Punkt (Ladezeit Schritt 2: rund 120 ms)
  const farben = new Map();
  const color = (c) => {
    if (!farben.has(c)) farben.set(c, getComputedStyle(document.documentElement).getPropertyValue("--" + c).trim());
    return farben.get(c);
  };
  function markerColor(p, l) {
    if (colorBy !== "thema") return color(l.confidence);
    const t = (p.themes || [])[0];
    return t ? THEME_COLOR[t.theme] || NO_THEME : NO_THEME;
  }
  function drawLegend() {
    const rows = colorBy === "thema"
      ? [...Object.entries(THEMES).map(([k, v]) => [THEME_COLOR[k], v]), [NO_THEME, "ohne Thema"]]
      : [[color("hoch"), "Ort belegt (Adresse oder eindeutiger Bebauungsplan der Stadt)"], [color("mittel"), "Ort erkannt (Name im Titel oder Text)"], [color("niedrig"), "Ort unklar (mehrdeutig)"]];
    legendEl.innerHTML = `<summary>Punkte: ${colorBy === "thema" ? "Thema" : "Woher der Ort stammt"}</summary><ul>${rows
      .map(([c, t]) => `<li><span class="swatch" style="background:${c}" aria-hidden="true"></span>${esc(t)}</li>`).join("")}</ul>
      ${colorBy === "thema" ? '<p class="hint">Bei mehreren Themen zählt das erste. Themen sind abgeleitet.</p>' : ""}
      ${planOn ? `<ul><li><span class="swatch swatch-plan" aria-hidden="true"></span>Geltungsbereich eines rechtsverbindlichen Bebauungsplans</li>
        <li><span class="swatch swatch-plan-laufend" aria-hidden="true"></span>Geltungsbereich eines laufenden Bebauungsplanverfahrens (gestrichelt)</li></ul>
        <p class="hint">Bebauungspläne: Stadt Wuppertal, CC BY-ND 4.0, Geometrie unverändert.</p>
        <p class="hint">Per Tab erreichbar sind die Pläne, wenn höchstens ${PLAN_HALTE} im Kartenausschnitt liegen; sonst die Karte vergrößern${planIndexUrl() ? " oder die Liste nutzen" : ""}.</p>
        ${planIndexUrl() ? '<button type="button" class="btn btn-soft" id="plan-list">Pläne im Gebiet als Liste</button>' : ""}` : ""}
      ${bauOn && bau ? `<ul><li><span class="site-icon site-aktuell" aria-hidden="true"></span>Baustelle der Stadt, laufend</li>
        <li><span class="site-icon site-geplant" aria-hidden="true"></span>Baustelle der Stadt, geplant</li>
        <li><span class="site-icon site-fremd" aria-hidden="true"></span>Baustelle anderer Träger (Versorger, Straßen NRW, Bahn)</li></ul>
        <p class="hint">Termine unverbindlich; ${bau.meta.archiv_beginn ? `Archiv seit ${fmtDate(bau.meta.archiv_beginn)}` : "aktueller Stand, ohne Archiv"}.</p>
        <button type="button" class="btn btn-soft" id="bau-list">Baustellen im Gebiet als Liste</button>` : ""}
      ${hhOn && hh ? `<ul><li><span class="hh-icon" aria-hidden="true"></span>Maßnahme im Haushalt 2026/2027 (Zahl: mehrere am selben Ort)</li></ul>
        <p class="hint">Ort aus dem Namen der Maßnahme abgeleitet, nicht von der Stadt angegeben; ${hh.meta.verortet} von ${hh.meta.massnahmen} Maßnahmen verortet. Quelle: Haushaltsplan 2026/2027, Band 1, Anlage 9.</p>` : ""}
      ${kxLegend()}`;
    const b = legendEl.querySelector("#plan-list");
    if (b) b.addEventListener("click", showPlanList);
    const bl = legendEl.querySelector("#bau-list");
    if (bl) bl.addEventListener("click", showSiteList);
  }
  function drawMarkers(list) {
    lastMarkers = list;
    if (legendEl) drawLegend();
    cluster.clearLayers();
    markers.clear();
    for (const p of list) {
      const ms = areaLocs(p).filter((l) => (l.level === "strasse" || l.level === "adresse" || l.level === "objekt" || l.level === "bebauungsplan") && l.lon != null).map((l) => {
        const m = L.circleMarker([l.lat, l.lon], { ...MARKER, fillColor: markerColor(p, l) })
          .bindTooltip(`${esc(p.reference)} · ${esc(l.name)}`).on("click", () => select(p, true));
        tastbar(m, () => `${[kurzTitel(p.name), l.name].filter(Boolean).join(", ")} (Vorlage ${p.reference})`, `vorlage:${p.reference}`, { ohneBeschreibung: true });
        m.baseColor = markerColor(p, l);
        return m;
      });
      ms.forEach((m) => cluster.addLayer(m));
      markers.set(p.reference, ms);
    }
    highlight();
  }
  // gewählte Vorlage auf der Karte hervorheben
  function highlight() {
    for (const [ref, ms] of markers) {
      const on = selected && ref === selected.reference;
      ms.forEach((m) => { m.setStyle(on ? { radius: 11, weight: 3, color: "#0f0f14" } : { radius: MARKER.radius, weight: MARKER.weight, color: MARKER.color }); if (on) nachVorn(m); });
    }
  }

  // --- Liste und Filter ------------------------------------------------------------------------------
  function options(sel, values) {
    const cur = sel.value;
    sel.innerHTML = '<option value="">alle</option>' + values.map((v) => `<option value="${esc(v)}">${esc(v)}</option>`).join("");
    if (values.includes(cur)) sel.value = cur;
  }
  function fillFilters() {
    const uniq = (a) => [...new Set(a.filter(Boolean))].sort((x, y) => x.localeCompare(y, "de"));
    options($("#f-type"), uniq(papers.map((p) => p.paper_type)));
    options($("#f-amt"), uniq(papers.map((p) => p.amt)));
    options($("#f-gremium"), uniq(papers.flatMap((p) => p.process.map((s) => s.gremium))));
    fillParties();
  }
  function fillParties() {
    const sel = $("#f-party"), cur = sel.value;
    const list = scope() === STADT && search ? search.parties : [...new Set(papers.flatMap((p) => p.parties || []))];
    // Fraktionen und Gruppen zuerst, dann Koalition, interfraktionell, Einwohner:innen, Verwaltung
    const other = ["Koalition", "interfraktionell", "Einwohner:innen", "Verwaltung"];
    const sorted = [...list.filter((x) => !other.includes(x)).sort((a, b) => a.localeCompare(b, "de")), ...other.filter((x) => list.includes(x))];
    sel.innerHTML = '<option value="">alle</option>' + sorted.map((v) => `<option value="${esc(v)}">${esc(v === "Koalition" ? "Koalition (gemeinsamer Antrag)" : v)}</option>`).join("");
    if (sorted.includes(cur)) sel.value = cur;
  }
  const scope = () => (document.querySelector('input[name="scope"]:checked') || {}).value || "gebiet";
  function loadSearch() {
    if (search || !index) return Promise.resolve(search);
    return (searchLoading ||= fetch(BONN + "suche.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then((d) => {
        d.related = new Map(d.rows.map((r) => [r[0], new Set(r[8].map((i) => d.parties[i]))]));
        search = d;
        return d;
      }).catch((err) => { searchLoading = null; $("#count").textContent = `Der Suchindex konnte nicht geladen werden (${err.message}).`; return null; }));
  }
  // Parteien der übergeordneten Vorlage (z. B. Stellungnahme der Verwaltung zu einem Antrag)
  const relatedParties = (ref) => (search && search.related.get(ref)) || new Set();
  function inRange(p) {
    if (!range) return true;
    const [a, b] = range, dim = tl ? tl.dimension() : "vorlage";
    if (dim === "vorlage") return p.date >= a && p.date <= b;
    return p.steps.some((s) => (s.typ === "beratung" || s.typ === "entscheidung") && s.date && s.date >= a && s.date <= b);
  }
  function filtered(withRange = true) {
    const text = $("#f-text").value.trim().toLowerCase(), type = $("#f-type").value, amt = $("#f-amt").value;
    const gremium = $("#f-gremium").value, standF = $("#f-stand").value;
    const theme = $("#f-theme").value, party = $("#f-party").value, rel = $("#f-related").checked;
    const confs = new Set([...document.querySelectorAll("#f-conf input:checked")].map((i) => i.value));
    return papers.filter((p) => (!type || p.paper_type === type) && (!amt || p.amt === amt) &&
      (!theme || (p.themes || []).some((t) => t.theme === theme)) &&
      (!party || (p.parties || []).includes(party) || (rel && relatedParties(p.reference).has(party))) &&
      (!gremium || p.process.some((s) => s.gremium === gremium)) && (!standF || p.stand === standF) &&
      (area.kind === "ohne" || confs.has(bestConfidence(p))) && (!withRange || inRange(p)) &&
      (!text || (p.name + " " + p.reference).toLowerCase().includes(text)));
  }
  function resetFilters() {
    const sc = scope();
    $("#filters").reset();
    document.querySelector(`input[name="scope"][value="${sc}"]`).checked = true;
    $("#f-related-wrap").hidden = true;
    range = null;
    if (tl) tl.reset();
    shown = LIST_STEP;
    render();
    syncUrl();
  }
  function itemHtml(p) {
    const c = bestConfidence(p);
    const conf = area.kind === "ohne" ? "" : `<span class="conf conf-${c}">${CONF[c]}</span>`;
    // Ort nur von der übergeordneten Vorlage übernommen (Folgevorlage ohne eigenen Ortsbezug)
    const own = areaLocs(p);
    const taken = own.length && own.every((l) => l.method === "vererbt") ? '<span class="taken">Ort übernommen</span>' : "";
    return `<li><button type="button" data-ref="${esc(p.reference)}" aria-current="${selected === p}">
      <span class="title">${esc(p.name)}</span>
      <span class="meta"><span>${esc(p.reference)}</span><span>${fmtDate(p.date)}</span><span>${esc(p.paper_type)}</span>
      <span>${esc(p.stand)}</span>${conf}${taken}${themeTags(p.themes)}</span></button></li>`;
  }
  const themeTags = (ts) => (ts || []).slice(0, 2).map((t) => `<span class="theme">${esc(THEMES[t.theme || t])}</span>`).join("");

  // Suche über ganz Wuppertal: Treffer aus dem Index, Öffnen lädt das Gebiet der Vorlage
  // Suche im Text der Dokumente: in Bonn über die Volltextsuche von OParl-Lite (machdenstaat). Für Wuppertal gibt es
  // keinen solchen Dienst (CLAUDE.md 3.2); die Funktion bleibt abgeschaltet (LITE = null), die Schaltfläche ist in
  // index.html ausgeblendet (data-funktion="volltextsuche"; aus ratsatlas-koeln @d609111). Abgefragt würden nur die
  // Vorlagennummern der Treffer, kein Textausschnitt (keine Zitate, keine Auszüge).
  const LITE = null;
  const DOC_QUERY = "query($q:String!,$o:Int){ fileFullTextSearch(query:$q, limit:100, offset:$o){ totalCount pageInfo { hasNextPage } items { file { papers { reference } } } } }";
  const DOC_PAGES = 3;
  let docHits = null;
  async function docSearch(q) {
    if (!LITE) throw new Error(`Suche im Text der Dokumente für ${STADT_NAME} nicht verfügbar`);
    const refs = new Set();
    let total = 0;
    for (let page = 0; page < DOC_PAGES; page++) {
      const r = await fetch(LITE, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: DOC_QUERY, variables: { q, o: page * 100 } }) });
      const d = (await r.json()).data.fileFullTextSearch;
      total = d.totalCount;
      d.items.forEach((i) => i.file.papers.forEach((p) => refs.add(p.reference)));
      if (!d.pageInfo.hasNextPage) break;
    }
    return { q: q.toLowerCase(), refs, total, more: total > DOC_PAGES * 100 };
  }
  async function runDocSearch() {
    const q = $("#q").value.trim() || $("#f-text").value.trim();
    const status = $("#doc-status");
    if (q.length < 3) { status.textContent = "Bitte mindestens drei Zeichen eingeben."; return; }
    status.textContent = "Suche im Text der Dokumente …";
    try {
      docHits = await docSearch(q);
      if (index && scope() !== STADT) setScope(STADT);
      if (!search) await loadSearch();
      shown = LIST_STEP;
      render();
      const n = search.rows.filter((r) => docHits.refs.has(r[0])).length;
      status.textContent = `${n === 0 ? "Keine Vorlage erwähnt" : n === 1 ? "1 Vorlage erwähnt" : `${n} Vorlagen erwähnen`} „${q}“ in einem Dokument${docHits.more ? ` (die ersten ${DOC_PAGES * 100} von ${docHits.total} Dokumenttreffern)` : ""}.`;
    } catch (e) {
      docHits = null;
      status.textContent = "Die Suche im Text der Dokumente ist gerade nicht erreichbar.";
    }
  }
  function renderGlobal() {
    const text = $("#f-text").value.trim().toLowerCase(), type = $("#f-type").value, standF = $("#f-stand").value;
    const doc = docHits && docHits.q === text ? docHits.refs : null;
    const inTitle = (r) => (r[1] + " " + r[0]).toLowerCase().includes(text);
    const theme = search.themes.findIndex((t) => t.id === $("#f-theme").value), party = search.parties.indexOf($("#f-party").value);
    const rel = $("#f-related").checked, ti = search.types.indexOf(type), si = search.stands.indexOf(standF);
    const rows = search.rows.filter((r) => (!type || r[3] === ti) && (!standF || r[4] === si) && (theme < 0 || r[6].includes(theme)) &&
      (party < 0 || r[7].includes(party) || (rel && r[8].includes(party))) && (!range || (r[2] && r[2] >= range[0] && r[2] <= range[1])) &&
      (!text || inTitle(r) || (doc && doc.has(r[0]))));
    const span = range ? ` · ${fmtDate(range[0])}–${fmtDate(range[1])}` : "";
    const onlyDoc = doc ? rows.filter((r) => !inTitle(r)).length : 0;
    $("#count").textContent = `${rows.length} Treffer in ganz Wuppertal${doc ? `, davon ${onlyDoc} nur im Text der Dokumente` : ""}${span}`;
    let html = rows.slice(0, shown).map((r) => `<li><button type="button" data-gref="${esc(r[0])}" data-area="${esc(search.areas[r[5]].key)}" aria-current="${selected && selected.reference === r[0]}">
      <span class="title">${esc(r[1])}</span>
      <span class="meta"><span>${esc(r[0])}</span><span>${fmtDate(r[2])}</span><span>${esc(search.types[r[3]] || "")}</span>
      <span>${esc(search.stands[r[4]])}</span><span class="area-tag">${esc(search.areas[r[5]].name)}</span>${themeTags(r[6].slice(0, 2).map((i) => search.themes[i].id))}${doc && text && !inTitle(r) ? '<span class="doc-tag">im Dokument erwähnt</span>' : ""}</span></button></li>`).join("");
    if (rows.length > shown) html += `<li class="more"><button type="button" class="btn btn-secondary" id="more">Weitere ${Math.min(LIST_STEP, rows.length - shown)} von ${rows.length - shown} anzeigen</button></li>`;
    if (!rows.length) html = `<li class="empty-list"><p>Keine Vorlage in ganz Wuppertal passt zu Filtern und Zeitraum.</p><button type="button" class="btn btn-secondary" id="reset-filters">Filter und Zeitraum zurücksetzen</button></li>`;
    $("#papers").innerHTML = html;
    // auf der Karte: die Treffer, die im gerade geladenen Gebiet liegen
    const refs = new Set(rows.map((r) => r[0]));
    drawMarkers(papers.filter((p) => refs.has(p.reference)));
    if (openMegaId === "mega-suche") $("#mega-count").textContent = $("#count").textContent;
  }
  async function openGlobal(ref, areaKey) {
    if (!area || `${area.kind}:${area.key}` !== areaKey) await loadArea(areaKey, true);
    const p = papers.find((x) => x.reference === ref);
    if (p) select(p);
  }

  function render() {
    $("#f-related-wrap").hidden = !$("#f-party").value;
    $("#more-filters").hidden = scope() === STADT;
    if (scope() === STADT) {
      if (!search) { $("#count").textContent = "Lade den Suchindex für ganz Wuppertal …"; loadSearch().then((d) => d && (fillParties(), render())); return; }
      return renderGlobal();
    }
    if ($("#f-party").value && $("#f-related").checked && !search && index) { loadSearch().then((d) => d && render()); }
    const base = filtered(false);
    const list = range ? base.filter(inRange) : base;
    lastList = list;
    const where = area.kind === "ohne" ? `ohne Ortsbezug, ${area.key}` : area.name;
    const span = range ? ` · ${fmtDate(range[0])}–${fmtDate(range[1])}` : "";
    $("#count").textContent = area.kind === STADT ? (gebietskarte ? gebietskarteHint() : OVERVIEW_HINT) : `${list.length} von ${papers.length} ${vorlageWort(papers.length)} · ${where}${span}`;
    const active = [$("#f-amt").value, $("#f-gremium").value].filter(Boolean).length +
      (area.kind === "ohne" ? 0 : document.querySelectorAll("#f-conf input:not(:checked)").length);
    $("#active-filters").textContent = active ? ` (${active} aktiv)` : "";
    let html = list.slice(0, shown).map(itemHtml).join("");
    if (list.length > shown) html += `<li class="more"><button type="button" class="btn btn-secondary" id="more">Weitere ${Math.min(LIST_STEP, list.length - shown)} von ${list.length - shown} anzeigen</button></li>`;
    if (!list.length && gebietskarte) html = `<li class="empty-list"><p>Noch keine Vorlagen: ${esc(RATSDATEN_FOLGEN)}.</p></li>`;
    else if (!list.length && area.kind === STADT) html = `<li class="empty-list"><p>Noch kein Gebiet gewählt. Wählen Sie auf der Karte einen Stadtbezirk und ein Quartier oder oben ein Gebiet; „in ganz Wuppertal“ sucht über alle Vorlagen.</p></li>`;
    else if (!list.length) html = `<li class="empty-list"><p>Keine Vorlage passt zu Gebiet, Filtern und Zeitraum.</p><button type="button" class="btn btn-secondary" id="reset-filters">Filter und Zeitraum zurücksetzen</button></li>`;
    $("#papers").innerHTML = html;
    drawMarkers(list);
    if (tl) tl.setPapers(base);
    if (openMegaId === "mega-suche") $("#mega-count").textContent = $("#count").textContent;
  }
  const renderSoon = debounce(() => { shown = LIST_STEP; render(); }, 200);

  // --- Detail: Prozesslinie mit Evidenzstatus -------------------------------------------------------
  const glossKeys = (t) => (t ? t.split(" - ").map((x) => x.trim()).filter((x) => GLOSSAR[x]) : []);
  function stepHtml(s) {
    const status = s.status;
    const mark = status === "unklar" ? "?" : "";
    const dateLine = s.date ? `${fmtDate(s.date)}${s.date_status === "abgeleitet" ? " · Datum abgeleitet (über die Sitzung)" : ""}` : "";
    const body = [];
    if (s.typ === "initiierung" && s.actors && s.actors.length) body.push(`Eingereicht von ${esc(s.actors.join(", "))} <span class="derived">abgeleitet</span>`);
    if (s.role) body.push(`${esc(s.role)}${s.typ === "entscheidung" ? " (entscheidet)" : ""}${s.number ? ` · TOP ${esc(s.number)}` : ""}`);
    if (s.result) body.push(`Ergebnis: <q>${esc(s.result)}</q>${s.schleife ? " · Schleife" : ""}`);
    if (s.typ === "folgevorlage") body.push(`${esc(s.reference)} – ${esc(s.title)}${s.hinweis ? ` <span class="derived">abgeleitet</span><br><span class="meta">${esc(s.hinweis)}</span>` : ""}`);
    if (dateLine) body.push(dateLine);
    if (s.date) body.push(`<button type="button" class="jump" data-date="${esc(s.date)}">in der Zeitleiste zeigen</button>`);
    const box = s.note && (status === "nicht_öffentlich" || status === "unklar" || s.note === "ohne_sitzung")
      ? `<div class="blackbox">${esc(NOTES[s.note])}</div>` : (s.note ? `<div class="hint">${esc(NOTES[s.note])}</div>` : "");
    const cls = s.date_status === "abgeleitet" ? " date-derived" : "";
    // Knopf in den Reiter „Prozesse“ nur mit Zusatzthema „soll“ (Abweichung von ratsatlas-koeln, dort ohne Bedingung)
    const gremium = FN.soll && index && (s.typ === "beratung" || s.typ === "entscheidung") && s.label && s.status !== "nicht_öffentlich";
    const label = s.label && s.label !== STEP_LABEL[s.typ]
      ? ": " + (gremium ? `<button type="button" class="link-btn" data-gremium-name="${esc(s.label)}" title="Zuständigkeit und Besetzung im Reiter Prozesse">${esc(s.label)}</button>` : esc(s.label)) : "";
    return `<li class="step${cls}" data-status="${esc(status)}">
      <span class="mark mark-${esc(status)}" aria-hidden="true">${mark}</span>
      <div class="step-head">${esc(STEP_LABEL[s.typ] || s.typ)}${label}<span class="step-status">${esc(STATUS[status])}</span></div>
      <div class="step-body">${body.join("<br>")}${box}</div></li>`;
  }
  function legend() {
    return `<details class="acc"><summary>Legende Evidenzstatus</summary><div class="legend">${["belegt", "abgeleitet", "nicht_öffentlich", "unklar"]
      .concat("soll").map((s) => `<span><span class="mark mark-${s}" aria-hidden="true">${s === "unklar" ? "?" : ""}</span><strong>${STATUS[s]}</strong> – ${esc(STATUS_TEXT[s] || "")}</span>`).join("")}
      <span class="hint">Linie: durchgezogen = belegt, gestrichelt = abgeleitet, gepunktet = nicht öffentlich oder unklar.</span></div></details>`;
  }
  // Erklärung zum Aufklappen neben einem Begriff im Vorgang: Knopf „?“, ein Satz darunter (Glossar, pipeline/glossar.py)
  let erklN = 0;
  function erkl(begriff, text, anker) {
    if (!text) return "";
    const id = `erkl-${++erklN}`;
    return ` <button type="button" class="erkl-btn" aria-expanded="false" aria-controls="${id}" aria-label="Erklärung: ${esc(begriff)}"><span aria-hidden="true">?</span></button>`
      + `<span class="erkl-text" id="${id}" hidden>${esc(text)}${anker ? ` <a href="begriffe/#${esc(anker)}">Mehr unter Begriffe</a>` : ""}</span>`;
  }
  const erklBegriff = (anker, label) => (BEGRIFF[anker] ? erkl(label || BEGRIFF[anker].begriff, BEGRIFF[anker].erklaerung, anker) : "");
  function glossary(p) {
    const keys = [...new Set(p.process.flatMap((s) => [...glossKeys(s.result), ...glossKeys(s.role)]))];
    if (!keys.length) return "";
    return `<details class="acc glossary"><summary>Was bedeuten die Begriffe?</summary><div><dl>${keys
      .map((k) => `<dt>${esc(k)}</dt><dd>${esc(GLOSSAR[k])}</dd>`).join("")}</dl>
      <p class="hint">Erläuterung allgemein; maßgeblich ist das Original. <a href="begriffe/">Alle Begriffe</a></p></div></details>`;
  }
  function reportLink(p) {
    const q = new URLSearchParams({ template: "verortung.yml", title: `Verortung prüfen: ${p.reference}`, drucksache: p.reference, titel: p.name, gebiet: area.name });
    return `${REPO}/issues/new?${q}`;
  }
  const link = (url, text, cls) => { const u = safeUrl(url); return u ? `<a ${cls ? `class="${cls}" ` : ""}href="${u}" target="_blank" rel="noopener">${text}</a>` : ""; };
  // Bebauungspläne: Geltungsbereiche der Stadt Wuppertal (CC BY-ND 4.0), erst bei Bedarf geladen; Geometrie unverändert
  // (pipeline/flaechen.py), auch beim Zeichnen nicht geglättet (smoothFactor 0); Namensnennung in der Kartenzeile
  const BPLAN_NAMENSNENNUNG = "Bebauungspläne: Datenquelle: Stadt Wuppertal – offenedaten-wuppertal.de, CC BY-ND 4.0";
  // in allen Planebenen (Vorgang, alle Pläne, Plan aus dem Register); Text aus dem „meta“ der Datei, sonst fest
  const planNamensnennung = (data) => (data && data.meta && data.meta.attribution ? `Bebauungspläne: ${esc(data.meta.attribution)}` : BPLAN_NAMENSNENNUNG);
  let plansData = null, planLayer = null;
  // Wuppertal: rechtsverbindliche Pläne und laufende Verfahren in zwei Dateien, beide unverändert wie von der Stadt
  // (CC BY-ND 4.0; tools/geodaten_uebernehmen.py). Ihre Felder (VERFAHREN, Dat_Recht, Plan1, Plantitel, VSTAND;
  // pipeline/config.py GEO_FELDER["bplan"]) liest die Seite hier nur für die Anzeige in die Namen des Bonner Modells
  // (name, inkraft_seit, plan); Geometrie und Datei bleiben unberührt. Dateien im Bonner Modell (Tests) gehen unverändert durch.
  const deDatum = (s) => { const m = /^(\d{2})\.(\d{2})\.(\d{4})$/.exec(String(s || "").trim()); return m ? `${m[3]}-${m[2]}-${m[1]}` : null; };
  const planAnsicht = (f, laufend) => {
    const p = f.properties || {};
    return { type: "Feature", geometry: f.geometry, properties: { ...p, name: p.name ?? String(p.VERFAHREN ?? "").trim(),
      inkraft_seit: p.inkraft_seit ?? (laufend ? null : deDatum(p.Dat_Recht)), plan: p.plan ?? (String(p.Plan1 || "").trim() || null),
      titel: p.titel ?? (String(p.Plantitel || "").trim() || null), laufend, stand: laufend ? String(p.VSTAND || "").trim() : null } };
  };
  const planKey = (f) => `${f.properties.name}${f.properties.laufend ? "|laufend" : ""}`;
  const planStatus = (f) => (f.properties.laufend ? `im Verfahren${f.properties.stand ? ` (Stand: ${esc(f.properties.stand)})` : ""}`
    : `rechtskräftig seit ${fmtDate(f.properties.inkraft_seit)}`);
  const loadPlans = () => (plansData ||= Promise.all([loadGeo("bplan"), loadGeo("bplan_laufend")])
    .then(([r, l]) => ({ meta: r.meta || l.meta, features: [...r.features.map((f) => planAnsicht(f, false)), ...l.features.map((f) => planAnsicht(f, true))] }))
    .catch(() => ({ features: [] })));
  async function showPlans(p, fit) {
    if (planLayer) { planLayer.remove(); planLayer = null; }
    const withArea = (p.plans || []).filter((x) => x.area);
    if (!withArea.length) return;
    const names = (x) => x.names || [x.nr];  // ältere Exporte ohne names
    const data = await loadPlans();
    if (selected !== p) return;
    const wanted = new Set(withArea.flatMap(names));
    const feats = data.features.filter((f) => wanted.has(f.properties.name));
    planLayer = L.geoJSON({ type: "FeatureCollection", features: feats }, {
      style: { color: "#0f0f14", weight: 2, dashArray: "6 4", fillColor: "#7c3aed", fillOpacity: 0.12 }, interactive: false,
      smoothFactor: 0, attribution: planNamensnennung(data),
    }).addTo(map);
    const pb = fit && feats.length ? grenzen(planLayer) : null;
    if (pb) map.fitBounds(pb, { ...mapPadding(), maxZoom: 17 });
    for (const x of withArea) {
      const li = document.querySelector(`#detail .plans li[data-plan="${CSS.escape(x.nr)}"] .plan-meta`);
      if (!li) continue;
      const nr = x.nr, own = new Set(names(x));
      li.innerHTML = (x.match === "grundnummer" ? "– im Datensatz nur die Grundnummer:<br>" : x.match === "mehrdeutig" ? "– mehrere Pläne passen:<br>" : "")
        + [...new Map(feats.filter((f) => own.has(f.properties.name)).map((f) => [planKey(f), f])).values()].map((f) =>
        `– ${f.properties.name !== nr ? esc(f.properties.name) + ", " : ""}${planStatus(f)} · ${link(f.properties.plan, "Plan (PDF)")}${f.properties.begruendung ? " · " + link(f.properties.begruendung, "Begründung (PDF)") : ""}`).join("<br>");
    }
  }

  // Zuschaltbare Flächen aus den Kontextdaten (pipeline/kontext.py → flaechen/*.json); Einordnung, verbindlich sind die Quellen
  const KX_ZOOM = 13;
  const UESG_STYLE = { festgesetzt: { color: "#1d4ed8", weight: 1, fillColor: "#1d4ed8", fillOpacity: 0.32 },
    "vorläufig gesichert": { color: "#1d4ed8", weight: 1, dashArray: "4 3", fillColor: "#60a5fa", fillOpacity: 0.22 } };
  const BRW_FARBE = ["#fdecd2", "#f8c98f", "#ec9f52", "#c46d22", "#7f4210"];
  const KX = {
    uesg: { label: "Überschwemmungsgebiete", file: "ueberschwemmung", quelle: "ueberschwemmung" },
    brw: { label: "Bodenrichtwerte", file: "bodenrichtwerte", quelle: "bodenrichtwerte" },
  };
  // Stufen nach Quintilen der Zonenwerte, auf 10 €/m² gerundet
  function brwBreaks(feats) {
    const v = feats.map((f) => f.properties.brw).filter((x) => x != null).sort((a, b) => a - b);
    return [...new Set([0.2, 0.4, 0.6, 0.8].map((q) => Math.ceil(v[Math.floor(q * (v.length - 1))] / 10) * 10))];
  }
  const brwStufe = (v, br) => br.filter((b) => v >= b).length;
  const ERGAENZUNG = { EFH: "Ein- und Zweifamilienhäuser", MFH: "Mehrfamilienhäuser" };
  const kxQuelle = (k) => (kontext && kontext.meta.quellen[KX[k].quelle]) || {};
  async function drawKx() {
    if (legendEl) drawLegend();
    const visible = map.getZoom() >= KX_ZOOM;
    for (const k of Object.keys(KX)) {
      const want = kxOn.has(k) && visible;
      if (!want) { if (kxLayers[k]) { kxLayers[k].remove(); kxLayers[k] = null; } continue; }
      if (kxLayers[k]) continue;
      kxData[k] ||= fetch(`${BONN}flaechen/${KX[k].file}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
      const data = await kxData[k];
      if (!data || kxLayers[k] || !kxOn.has(k) || map.getZoom() < KX_ZOOM) continue;
      if (!map.getPane("kontextflaechen")) map.createPane("kontextflaechen").style.zIndex = 360;
      if (k === "uesg") {
        kxLayers[k] = L.geoJSON(data, { pane: "kontextflaechen", interactive: false, style: (f) => UESG_STYLE[f.properties.art] || UESG_STYLE.festgesetzt });
      } else {
        const br = brwBr = brwBreaks(data.features), stand = kxQuelle(k).stand;
        kxLayers[k] = L.geoJSON(data, {
          pane: "kontextflaechen",
          style: (f) => ({ color: "#7f4210", weight: 0.8, fillColor: BRW_FARBE[brwStufe(f.properties.brw, br)], fillOpacity: 0.45 }),
          onEachFeature: (f, layer) => layer.bindTooltip(`Bodenrichtwert ${esc(de(f.properties.brw))} €/m²${f.properties.ergaenzung ? ` · ${esc(ERGAENZUNG[f.properties.ergaenzung] || f.properties.ergaenzung)}` : ""}
            <br><span class="nav-dim">Wohnbauland, Zone ${esc(f.properties.zone)} · Stichtag ${esc(fmtDate(f.properties.stichtag || stand || ""))} · BORIS NRW</span>`, { sticky: true })
            .on("click", (e) => clickOrtsteil(e.latlng)),
        });
      }
      kxLayers[k].addTo(map);
    }
    if (legendEl) drawLegend();
  }
  // Die Zonen liegen über den Ortsteilflächen; ein Klick wählt wie sonst den Ortsteil an dieser Stelle
  function clickOrtsteil(ll) {
    if (!navOrtsteile || !map.hasLayer(navOrtsteile)) return;
    navOrtsteile.eachLayer((l) => { if (inGeom(ll.lng, ll.lat, l.feature.geometry)) l.fire("click"); });
  }
  function kxLegend() {
    if (!kontext || !kxOn.size) return "";
    const q = (k) => { const x = kxQuelle(k); return `${safeUrl(x.url) ? `<a href="${safeUrl(x.url)}">${esc(x.titel)}</a>` : esc(x.titel || "")}, ${esc(x.lizenz || "")}${x.stand ? `, Stand ${esc(x.stand.length === 10 ? fmtDate(x.stand) : x.stand)}` : ""}`; };
    const zoom = map.getZoom() < KX_ZOOM ? '<p class="hint">Zum Anzeigen der Flächen hineinzoomen.</p>' : "";
    let h = "";
    if (kxOn.has("uesg")) h += `<ul><li><span class="swatch swatch-area" style="background:${UESG_STYLE.festgesetzt.fillColor}" aria-hidden="true"></span>Überschwemmungsgebiet, festgesetzt</li>
      <li><span class="swatch swatch-area" style="background:${UESG_STYLE["vorläufig gesichert"].fillColor}" aria-hidden="true"></span>Überschwemmungsgebiet, vorläufig gesichert</li></ul>
      <p class="hint">Einordnung, keine Aussage zu Starkregen. Verbindlich sind die Karten des Landes. Quelle: ${q("uesg")}.</p>`;
    if (kxOn.has("brw")) {
      const br = brwBr;
      h += `${br ? `<ul>${[0, ...br].map((lo, i) => `<li><span class="swatch swatch-area" style="background:${BRW_FARBE[i]}" aria-hidden="true"></span>${i === 0 ? `unter ${de(br[0])}` : i === br.length ? `ab ${de(lo)}` : `${de(lo)} bis unter ${de(br[i])}`} €/m²</li>`).join("")}</ul>` : ""}
      <p class="hint">Bodenrichtwerte für Wohnbauland, andere Nutzungen fehlen. Einordnung, kein Urteil; verbindlich ist BORIS NRW. Quelle: ${q("brw")}.</p>`;
    }
    return h + zoom;
  }
  // Planebene: alle Geltungsbereiche; Klick öffnet die Planchronik
  const PLAN_STYLE = { color: "#0e7490", weight: 1.5, fillColor: "#0e7490", fillOpacity: 0.08 };
  // laufende Verfahren: gestrichelt in eigener Farbe (Kontrast über dem grauen Kartenbild mindestens 3:1)
  const PLAN_STYLE_LAUFEND = { color: "#9a3412", weight: 1.5, dashArray: "5 4", fillColor: "#9a3412", fillOpacity: 0.06 };
  async function drawAllPlans() {
    if (legendEl) drawLegend();
    if (!planOn) { if (allPlans) { allPlans.remove(); allPlans = null; } return; }
    const data = await loadPlans();
    if (!planOn || allPlans) return;
    planHalteAus = true;   // bis kartenTastatur gezählt hat: kein Tab-Halt beim Anlegen (layeradd)
    allPlans = L.geoJSON(data, {
      style: (f) => (f.properties.laufend ? PLAN_STYLE_LAUFEND : PLAN_STYLE), attribution: planNamensnennung(data),
      onEachFeature: (f, layer) => tastbar(layer.bindTooltip(`Bebauungsplan ${esc(f.properties.name)}${f.properties.laufend ? " (im Verfahren)" : ""}`, { sticky: true })
        .on("click", () => showPlan(f.properties.name)), () => `Bebauungsplan ${f.properties.name}${f.properties.laufend ? " (im Verfahren)" : ""}`, `plan:${planKey(f)}`, { ohneBeschreibung: true }),
    }).addTo(map);
    // Zeichenreihenfolge wie bisher (bei Überlappung liegt der erste Plan der Quelle oben und nimmt den Klick); die
    // Tab-Folge ist damit die umgekehrte Reihenfolge der Quelle, die ohnehin nicht festgelegt ist (pipeline/flaechen.py)
    allPlans.bringToBack();
    if (outline) outline.bringToBack();
    kartenTastatur();
  }
  // Register je Plannummer (data/export/wuppertal/plaene.json): Vorlagen chronologisch, Verfahrensschritte abgeleitet
  let planReg = null;
  const planIndexUrl = () => (index ? BONN + "plaene.json" : null);
  const loadPlanReg = () => (planReg ||= (planIndexUrl() ? fetch(planIndexUrl()).then((r) => (r.ok ? r.json() : null)).catch(() => null) : Promise.resolve(null)));
  const PLAN_MATCH = { eindeutig: "eindeutig zugeordnet", grundnummer: "im Datensatz nur die Grundnummer", mehrdeutig: "mehrere Pläne passen",
    nicht_im_datensatz: "nicht unter den rechtskräftigen Plänen (im Verfahren oder aufgehoben)" };
  // detailSeq: eine langsam geladene Planchronik überschreibt keine neuere Auswahl (Code-Prüfung 23.10.2026)
  async function showPlan(key) {
    const seq = ++detailSeq;
    const [reg, data] = await Promise.all([loadPlanReg(), loadPlans()]);
    if (seq !== detailSeq) return;
    const entries = reg ? reg.plaene.filter((e) => e.nr === key || e.plaene.some((v) => v.name === key)) : [];
    const names = new Set([key, ...entries.flatMap((e) => e.plaene.map((v) => v.name))]);
    const feats = [...new Map(data.features.filter((f) => names.has(f.properties.name)).map((f) => [planKey(f), f])).values()];
    if (!entries.length && !feats.length) { showIntro(); return; }   // unbekannte Plannummer (z. B. aus der Adresse)
    const vorlagen = [...new Map(entries.flatMap((e) => e.vorlagen).map((v) => [v.drucksache, v])).values()]
      .sort((a, b) => String(a.datum).localeCompare(String(b.datum)) || a.drucksache.localeCompare(b.drucksache));
    selected = null;
    shownPlan = key;
    document.querySelectorAll(".papers button[data-ref]").forEach((b) => b.setAttribute("aria-current", "false"));
    if (tl) tl.select(null);
    highlight();
    if (planLayer) { planLayer.remove(); planLayer = null; }
    if (feats.length) {
      planLayer = L.geoJSON({ type: "FeatureCollection", features: feats }, {
        style: { color: "#0f0f14", weight: 2, dashArray: "6 4", fillColor: "#0e7490", fillOpacity: 0.15 }, interactive: false,
        attribution: planNamensnennung(data) }).addTo(map);
      const pb = grenzen(planLayer);
      if (pb) map.fitBounds(pb, { ...mapPadding(), maxZoom: 17 });
    }
    const facts = feats.map((f) => `<li><strong>${esc(f.properties.name)}</strong> – ${planStatus(f)}
      <span class="derived">belegt, Stadt Wuppertal</span>${f.properties.titel ? `<br>${esc(f.properties.titel)}` : ""}<br>${link(f.properties.plan, "Plan (PDF)")}${f.properties.begruendung ? " · " + link(f.properties.begruendung, "Begründung (PDF)") : ""}</li>`).join("");
    const ortsteile = [...new Set(entries.flatMap((e) => e.ortsteile))];
    const match = [...new Set(entries.map((e) => e.treffer))].map((t) => PLAN_MATCH[t] || t).join("; ");
    const item = (v) => `<li><button type="button" class="link-btn" data-open-ref="${esc(v.drucksache)}">${esc(v.drucksache)}</button> · ${fmtDate(v.datum)} · ${esc(v.art || "")}<br>${esc(v.titel)}</li>`;
    const steps = (reg ? reg.schritte : []).map((st) => {
      const hits = vorlagen.filter((v) => (v.schritte || []).includes(st.id));
      const status = hits.length ? "abgeleitet" : "soll";
      return `<li class="step" data-status="${status}"><span class="mark mark-${status}" aria-hidden="true"></span>
        <div class="step-head">${esc(st.label)}<span class="step-status">${status === "soll" ? "soll, keine Vorlage zugeordnet" : "abgeleitet aus dem Titel"}</span></div>
        <div class="step-body">Fundstelle: ${esc(st.fundstelle)}${hits.length ? `<ul class="related">${hits.map(item).join("")}</ul>
          <button type="button" class="jump" data-date="${esc(hits[0].datum)}">in der Zeitleiste zeigen</button>` : ""}</div></li>`;
    }).join("");
    const inkraft = feats.map((f) => f.properties.inkraft_seit).filter(Boolean).sort().pop();
    const final = `<li class="step" data-status="${inkraft ? "belegt" : "soll"}"><span class="mark mark-${inkraft ? "belegt" : "soll"}" aria-hidden="true"></span>
      <div class="step-head">Inkrafttreten (Bekanntmachung)<span class="step-status">${inkraft ? "belegt, Stadt Wuppertal" : "soll, nicht unter den rechtsverbindlichen Plänen"}</span></div>
      <div class="step-body">Fundstelle: § 10 Abs. 3 BauGB${inkraft ? `<br>${fmtDate(inkraft)}` : ""}</div></li>`;
    $("#detail-heading").textContent = "Bebauungsplan";
    $("#detail").innerHTML = `
      <h3 tabindex="-1">Bebauungsplan ${esc(key)}</h3>
      ${facts ? `<ul class="locs plans">${facts}</ul>` : '<p class="hint">Kein Geltungsbereich im Datensatz der rechtskräftigen Pläne (im Verfahren oder aufgehoben).</p>'}
      <dl class="facts">${ortsteile.length ? `<dt>Quartiere</dt><dd>${esc(ortsteile.join(", "))}</dd>` : ""}
        ${match ? `<dt>Zuordnung</dt><dd>${esc(match)} <span class="derived">abgeleitet, Plannummer im Titel</span></dd>` : ""}</dl>
      ${reg ? `<h4>Planchronik</h4>
        <p class="hint">Verfahrensschritte nach BauGB als Soll; eine Vorlage ist einem Schritt zugeordnet, wenn ihr Titel ihn nennt (abgeleitet). Vereinfachte Verfahren (§§ 13, 13a BauGB) kennen weniger Schritte. „soll“ heißt: keine Vorlage ${seitText()} nennt den Schritt – nicht, dass er fehlt.</p>
        <ol class="steps">${steps}${final}</ol>
        <h4>Vorlagen mit dieser Plannummer (${vorlagen.length})</h4>
        ${vorlagen.length ? `<ol class="related plan-papers">${vorlagen.map(item).join("")}</ol>` : `<p>Keine Vorlage ${seitText()} nennt diese Plannummer im Titel.</p>`}` : ""}
      <details class="acc"><summary>Quellen</summary><ul>
        <li>Geltungsbereich und Angaben zum Plan: Stadt Wuppertal, rechtsverbindliche Bebauungspläne und laufende Bebauungsplanverfahren – Datenquelle: Stadt Wuppertal – offenedaten-wuppertal.de, CC BY-ND 4.0; Geometrie unverändert</li>
        ${index ? "<li>Vorlagen: OParl-API der Stadt Wuppertal (Nutzung mündlich zugesagt, Lizenz ausstehend); Zuordnung über die Plannummer im Titel (abgeleitet)</li>" : ""}</ul></details>`;
    $("#announce").textContent = `Bebauungsplan ${key} geöffnet`;
    if (MOBILE.matches || $("#panel-detail").hidden) setPanel("panel-detail", true);
    $("#detail").scrollTop = 0;
    syncUrl();
  }
  // Tastatur- und Listenzugang zur Planebene: Pläne mit Vorlagen im gewählten Gebiet
  async function showPlanList() {
    const seq = ++detailSeq;
    if (planLayer) { planLayer.remove(); planLayer = null; }
    const reg = await loadPlanReg();
    if (!reg || seq !== detailSeq) return;
    const inArea = (e) => area.kind !== "ortsteil" || e.ortsteile.includes(area.name);
    const refs = new Set(papers.map((p) => p.reference));
    const list = reg.plaene.filter((e) => inArea(e) && e.vorlagen.some((v) => refs.has(v.drucksache)));
    selected = null;
    shownPlan = null;
    highlight();
    $("#detail-heading").textContent = "Bebauungspläne";
    $("#detail").innerHTML = `<h3 tabindex="-1">Bebauungspläne mit Vorlagen · ${esc(area.name || "")}</h3>
      <p class="hint">Pläne, deren Nummer im Titel einer Vorlage dieses Gebiets steht. Die Karte zeigt alle rechtskräftigen Pläne der Stadt.</p>
      ${list.length ? `<ul class="related">${list.map((e) => `<li><button type="button" class="link-btn" data-open-plan="${esc(e.nr)}">Bebauungsplan ${esc(e.nr)}</button> · ${e.vorlagen.length} ${e.vorlagen.length === 1 ? "Vorlage" : "Vorlagen"}</li>`).join("")}</ul>` : "<p>Keine Vorlage dieses Gebiets nennt eine Plannummer.</p>"}`;
    if (MOBILE.matches || $("#panel-detail").hidden) setPanel("panel-detail", true);
    $("#detail h3").focus();
  }

  // --- Baustellen (data/export/bonn/baustellen.json, pipeline/kandidaten.py) -----------------------------
  const siteState = (b) => (!b.aktiv ? "entfallen" : b.von && b.von > heute() ? "geplant" : "aktuell");
  const SITE_STATE = { aktuell: "laufend", geplant: "geplant", entfallen: "nicht mehr gemeldet" };
  const siteClass = (b) => (b.fremd ? "site-fremd" : `site-${siteState(b)}`);
  // Punkt in Fläche (gerade-ungerade über alle Ringe, Löcher eingeschlossen)
  function inGeom(lon, lat, g) {
    const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
    return polys.some((rings) => {
      let inside = false;
      for (const ring of rings) for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const [xi, yi] = ring[i], [xj, yj] = ring[j];
        if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
      }
      return inside;
    });
  }
  function areaFeature() {
    if (area.kind === "ortsteil") return geo.ortsteil.features.find((f) => f.properties.ortsteil_bez === area.name);
    if (area.kind === "bezirk") return geo.bezirk.features.find((f) => f.properties.bezirk_bez === area.name);
    return null;
  }
  function areaSites() {
    if (!bau) return [];
    const f = area && areaFeature();
    return f ? bau.baustellen.filter((b) => inGeom(b.lon, b.lat, f.geometry)) : bau.baustellen;
  }
  function drawSites() {
    if (legendEl) drawLegend();
    if (bauLayer) { bauLayer.remove(); bauLayer = null; }
    if (!bauOn || !bau) return;
    bauLayer = L.layerGroup(bau.baustellen.filter((b) => b.aktiv).map((b) => L.marker([b.lat, b.lon], {
      icon: L.divIcon({ className: "site-marker", html: `<span class="site-icon ${siteClass(b)}"></span>`, iconSize: [18, 18], iconAnchor: [9, 9] }),
      title: `Baustelle ${b.bezeichnung} (${SITE_STATE[siteState(b)]})`, keyboard: true, riseOnHover: true,
    }).on("click", () => showSite(b.id)))).addTo(map);
  }
  // --- Maßnahmen im Haushalt ----------------------------------------------------------------------------
  const HH_URL = "haushalt/massnahmen.geojson";
  const HH_EBENE = { adresse: "Adresse", strasse: "Straße (Mitte der Adresspunkte)", objekt: "Ort aus der Ortsliste (Punkt des Quartiers)", ortsteil: "Quartier (Mittelpunkt)" };
  const HH_EURO = new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
  const hhEuro = (v) => HH_EURO.format(Math.abs(v));
  // Zeilen gleichen Namens (eine Maßnahme, mehrere Arten) zusammen; Reihenfolge wie in der Datei
  const hhMassnahmen = (fs) => {
    const je = new Map();
    for (const f of fs) {
      const k = `${f.properties.bezirksvertretung}|${f.properties.massnahme}`;
      if (!je.has(k)) je.set(k, []);
      je.get(k).push(f.properties);
    }
    return [...je.values()];
  };
  // Name ohne Kennziffern der Quelle („2_“, „4204_“), wie pipeline/haushaltsseite_wuppertal.anzeigename
  const hhName = (t) => String(t).replace(/\b\d{1,4}_/g, "").replace(/_/g, " ").replace(/\s+/g, " ").trim();
  const hhAnker = (bv) => `bv-${String(bv).toLowerCase().replace(/ /g, "-")}`;
  async function drawHaushalt() {
    if (hhLayer) { hhLayer.remove(); hhLayer = null; }
    if (!hhOn || !FN.haushalt) { if (legendEl) drawLegend(); return; }
    hh ||= await fetch(HH_URL).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (legendEl) drawLegend();
    if (!hh || !hhOn) return;
    // je Punkt eine Markierung; mehrere Maßnahmen am selben Ort (z. B. eine Straße) zusammen
    const je = new Map();
    for (const f of hh.features) {
      const k = f.geometry.coordinates.join(",");
      if (!je.has(k)) je.set(k, []);
      je.get(k).push(f);
    }
    hhLayer = L.layerGroup([...je.values()].map((fs) => {
      const [lon, lat] = fs[0].geometry.coordinates;
      const n = hhMassnahmen(fs).length, ort = fs[0].properties.ort;
      const m = L.marker([lat, lon], {
        icon: L.divIcon({ className: "hh-marker", html: `<span class="hh-icon">${n > 1 ? n : ""}</span>`, iconSize: [20, 20], iconAnchor: [10, 10] }),
        title: `Haushalt: ${n === 1 ? "1 Maßnahme" : `${n} Maßnahmen`} – ${ort} (Ort abgeleitet)`, keyboard: true, riseOnHover: true,
      }).on("click", () => showHaushalt(fs));
      // Eingabe- und Leertaste wie ein Klick (Leaflet gibt die Eingabetaste nur an Popups weiter; WCAG 2.1.1)
      m.on("add", () => m.getElement()?.addEventListener("keydown", (e) => {
        if ((e.key !== "Enter" && e.key !== " ") || e.altKey || e.ctrlKey || e.metaKey) return;
        e.preventDefault();
        if (!e.repeat) showHaushalt(fs);
      }));
      return m;
    })).addTo(map);
  }
  function showHaushalt(fs) {
    detailSeq++;
    selected = null;
    shownPlan = null;
    shownSite = null;
    document.querySelectorAll(".papers button[data-ref]").forEach((x) => x.setAttribute("aria-current", "false"));
    if (tl) tl.select(null);
    highlight();
    if (planLayer) { planLayer.remove(); planLayer = null; }
    const p0 = fs[0].properties;
    const jahre = ["2026", "2027", "2028", "2029", "2030"];
    // je Zeile (Art): im Plan sind Ausgaben negativ, Einnahmen (Zuweisungen, Verkäufe) positiv
    const zeile = (p) => {
      const s = p.summe_2026_2030, wie = s < 0 ? "Ausgabe" : s > 0 ? "Einnahme" : "ohne Betrag";
      return `<dt>${esc(p.art)}</dt><dd>${wie}${s ? ` ${hhEuro(s)} (2026–2030)` : ""}<br><span class="hint">${jahre.filter((j) => p.betraege[j]).map((j) => `${j}: ${hhEuro(p.betraege[j])}`).join(" · ") || "in keinem Jahr ein Betrag"}</span></dd>`;
    };
    const eintrag = (ps) => {
      const p = ps[0];
      return `<li><strong>${esc(hhName(p.massnahme))}</strong>
        <dl class="facts">
          <dt>Bezirksvertretung</dt><dd>${esc(p.bezirksvertretung)}</dd>
          ${ps.map(zeile).join("")}
          <dt>Fundstelle</dt><dd>${[...new Set(ps.map((x) => x.fundstelle))].map(esc).join("; ")}</dd>
        </dl>
        <a href="haushalt/#${esc(hhAnker(p.bezirksvertretung))}">Alle Mittel der Bezirksvertretung ${esc(p.bezirksvertretung)}</a></li>`;
    };
    $("#detail-heading").textContent = "Maßnahmen im Haushalt";
    $("#detail").innerHTML = `
      <h3 tabindex="-1">${esc(p0.ort)}</h3>
      <p class="hint"><span class="derived">abgeleitet</span> ${esc(p0.hinweis)}. Verortet als ${esc(HH_EBENE[p0.ebene] || p0.ebene)}${p0.quartier ? `, Quartier ${esc(p0.quartier)}` : ""}${p0.stadtbezirk ? `, Stadtbezirk ${esc(p0.stadtbezirk)}` : ""}; Sicherheit des Orts: ${esc(p0.konfidenz)}.</p>
      <ul class="related hh-liste">${hhMassnahmen(fs).map(eintrag).join("")}</ul>
      <details class="acc"><summary>Was diese Angaben nicht zeigen</summary><ul>
        <li>Beträge sind Planungen der Jahre 2026–2030, keine tatsächlichen Zahlungen; „Ausgabe“ und „Einnahme“ folgen dem Vorzeichen im Plan.</li>
        <li>Der Plan nennt keinen Ort, nur den Namen der Maßnahme; der Punkt ist daraus abgeleitet und kann danebenliegen.</li>
        <li>Nicht verortet sind ${hh.meta.massnahmen - hh.meta.verortet} von ${hh.meta.massnahmen} Maßnahmen; alle stehen auf der <a href="haushalt/#bezirke">Seite Haushalt</a>.</li></ul></details>
      <details class="acc"><summary>Quellen</summary><ul>
        <li>${esc(hh.meta.quelle)}; Lizenz des Haushaltsplans nicht angegeben (Klärung mit der Stadt offen)</li>
        <li>Verortung: Ortsnamen-Abgleich mit Straßen und Quartieren; ${esc(hh.meta.geodaten)}</li></ul></details>`;
    $("#announce").textContent = `Maßnahmen im Haushalt: ${p0.ort} geöffnet`;
    if (MOBILE.matches || $("#panel-detail").hidden) setPanel("panel-detail", true);
    $("#detail").scrollTop = 0;
    syncUrl();
  }
  const yes = (v) => (v ? "erfüllt" : "nicht erfüllt");
  function candHtml(c, withSite) {
    return `<li>${withSite ? "" : `<button type="button" class="link-btn" data-open-ref="${esc(c.drucksache)}">${esc(c.drucksache)}</button> – ${esc(c.titel)}<br>`}
      <span class="meta">Entschieden ${fmtDate(c.entschieden_am)} · Kriterien: räumlich ${yes(c.kriterien.raeumlich)} (${esc(c.abstand_m)} m, höchstens 150 m) · zeitlich ${yes(c.kriterien.zeitlich)} (Baubeginn nach der Entscheidung) · gleiche Straße ${yes(c.kriterien.strasse)} · Tiefbau oder Verkehr ${yes(c.kriterien.thema)} · Bau-Stichwort passend zur Maßnahme ${yes(c.kriterien.stichwort)}${c.kriterien.baubeschluss ? " · Baubeschluss (Beschlussvorlage) erfüllt" : ""}</span></li>`;
  }
  const UMSETZUNG_HINT = "Indiz, kein Beleg: Ort, Zeit und Thema passen zusammen; eine Stichprobe wurde von Hand geprüft. Termine der Baustellen sind laut Quelle unverbindlich.";
  function showSite(id) {
    const b = bau && bau.baustellen.find((x) => x.id === String(id));
    if (!b) return;
    detailSeq++;
    selected = null;
    shownPlan = null;
    shownSite = b.id;
    document.querySelectorAll(".papers button[data-ref]").forEach((x) => x.setAttribute("aria-current", "false"));
    if (tl) tl.select(null);
    highlight();
    if (planLayer) { planLayer.remove(); planLayer = null; }
    map.setView([b.lat, b.lon], Math.max(map.getZoom(), 16), { animate: !REDUCED });
    const state = siteState(b);
    const changes = b.aenderungen.map((a) => `<li>${fmtDate(a.datum)}: ${a.feld === "von" ? "Beginn" : "Ende"} ${esc(a.alt || "–")} → ${esc(a.neu || "–")}</li>`).join("");
    $("#detail-heading").textContent = "Baustelle";
    $("#detail").innerHTML = `
      <h3 tabindex="-1">${esc(b.bezeichnung)}</h3>
      <dl class="facts">
        ${b.strasse && b.strasse !== b.bezeichnung ? `<dt>Straße</dt><dd>${esc(b.strasse)}</dd>` : ""}
        <dt>Stadtbezirk</dt><dd>${esc(b.stadtbezirk || "–")}</dd>
        <dt>Maßnahme</dt><dd>${esc(b.massnahme || "–")}</dd>
        <dt>Träger</dt><dd>${esc(b.traeger || "–")}${b.fremd ? '<br><span class="hint">Anderer Träger: setzt in der Regel keinen Ratsbeschluss um.</span>' : ""}</dd>
        <dt>Zeitraum</dt><dd>${fmtDate(b.von)} – ${fmtDate(b.bis)} <span class="derived">laut Quelle unverbindlich</span></dd>
        <dt>Stand</dt><dd>${SITE_STATE[state]}${b.entfallen ? ` (seit ${fmtDate(b.entfallen)})` : ""}</dd>
        ${b.sperrung ? `<dt>Sperrung</dt><dd>${esc(b.sperrung)}</dd>` : ""}
        <dt>Im Archiv seit</dt><dd>${fmtDate(b.seit)}${b.seit === bau.meta.archiv_beginn ? " (Beginn des Archivs)" : ""}</dd>
      </dl>
      ${changes ? `<h4>Geänderte Termine</h4><ul class="related">${changes}</ul>` : ""}
      <h4>Mögliche Umsetzung</h4>
      ${b.kandidaten.length ? `<p class="hint"><span class="derived">abgeleitet</span> ${esc(UMSETZUNG_HINT)}</p><ul class="related plan-papers">${b.kandidaten.map((c) => candHtml(c)).join("")}</ul>`
        : `<p>${b.fremd ? "Für Baustellen anderer Träger werden keine Beschlüsse gesucht." : "Kein Beschluss erfüllt alle Kriterien (räumlich, zeitlich, gleiche Straße, Tiefbau oder Verkehr, Bau-Stichwort, Baubeschluss)."}</p>`}
      <details class="acc"><summary>Was diese Angaben nicht zeigen</summary><ul>${bau.meta.hinweise.map((h) => `<li>${esc(h)}</li>`).join("")}</ul></details>
      <details class="acc"><summary>Quellen</summary><ul>
        <li>Baustellen: Stadt Bonn, ${bau.meta.quelle.map((u) => link(u, esc(u.replace("https://", "")))).join(", ")} – ${esc(bau.meta.lizenz)}</li>
        <li>Abruf: ${esc(String(bau.meta.abruf || "–").slice(0, 10))} (${esc(bau.meta.herkunft)}); Baustellen-ID ${esc(b.id)}</li>
        <li>Mögliche Umsetzung: abgeleitet (pipeline/kandidaten.py), Audit ${link(REPO + "/blob/main/data/export/baustellen_kandidaten.tsv", "baustellen_kandidaten.tsv")}</li></ul></details>`;
    $("#announce").textContent = `Baustelle ${b.bezeichnung} geöffnet`;
    if (MOBILE.matches || $("#panel-detail").hidden) setPanel("panel-detail", true);
    $("#detail").scrollTop = 0;
    syncUrl();
  }
  function showSiteList() {
    detailSeq++;
    const list = areaSites().filter((b) => b.aktiv);
    selected = null;
    shownPlan = null;
    shownSite = null;
    highlight();
    $("#detail-heading").textContent = "Baustellen";
    $("#detail").innerHTML = `<h3 tabindex="-1">Baustellen · ${esc(area.name || "ganz Wuppertal")}</h3>
      <p class="hint">Gemeldete Baustellen mit Einfluss auf den Verkehr; Termine unverbindlich.</p>
      ${list.length ? `<ul class="related plan-papers">${list.map((b) => `<li><button type="button" class="link-btn" data-open-site="${esc(b.id)}">${esc(b.bezeichnung)}</button> · ${esc(b.massnahme || "")} · ${fmtDate(b.von)} – ${fmtDate(b.bis)} · ${SITE_STATE[siteState(b)]}${b.fremd ? " · anderer Träger" : ""}${b.kandidaten.length ? ' · <span class="derived">mögliche Umsetzung</span>' : ""}</li>`).join("")}</ul>` : "<p>In diesem Gebiet ist derzeit keine Baustelle gemeldet.</p>"}`;
    if (MOBILE.matches || $("#panel-detail").hidden) setPanel("panel-detail", true);
    $("#detail h3").focus();
  }
  // Soll-Modell (data/export/bonn/soll.json): Verfahren nach Regelwerk aus „Bonn entscheidet“ (MIT) mit Ergänzungen;
  // abgeglichen wird je Vorgang nur, welche Gremienarten beraten haben (pipeline/soll.py)
  let sollData = null;
  const loadSoll = () => (sollData ||= index && FN.soll ? fetch(BONN + "soll.json").then((r) => (r.ok ? r.json() : null)).catch(() => null) : Promise.resolve(null));
  const GREMIUM_BAHN = new Set(["bv", "aus", "rat"]);
  const lawLinks = (links) => (links || []).map((l) => link(l.url, esc(l.label))).filter(Boolean).join(" · ");
  function sollStep(st, d, ist) {
    const status = GREMIUM_BAHN.has(st.bahn) && ist.has(st.bahn) ? "belegt" : "soll";
    const note = status === "belegt" ? "ein Gremium dieser Art hat beraten (belegt)" : GREMIUM_BAHN.has(st.bahn) ? "soll, kein Gremium dieser Art hat beraten" : "soll, nicht abgeglichen";
    const who = st.bahn ? `Wer: ${esc(d.bahnen[st.bahn] || st.bahn)}<br>` : "";
    return `<li class="step" data-status="${status}"><span class="mark mark-${status}" aria-hidden="true"></span>
      <div class="step-head">${esc(st.label)}<span class="step-status">${note}</span></div>
      <div class="step-body">${who}${st.was !== st.label ? esc(st.was) + "<br>" : ""}${st.links ? `Rechtsgrundlage: ${lawLinks(st.links)}` : st.beleg ? `Rechtsgrundlage: ${esc(st.beleg)}` : ""}
        ${st.eigen ? ' <span class="derived">Ergänzung des Ratsatlas</span>' : ""}</div></li>`;
  }
  function zustoHtml(p, d) {
    const names = [...new Set(p.steps.filter((s) => s.typ === "beratung" || s.typ === "entscheidung").map((s) => s.label))];
    const hits = names.filter((n) => d.zusto[n]);
    const sections = hits.map((n) => {
      const z = d.zusto[n];
      const ent = z.rechte.filter((r) => r.art === "Entscheidung");
      return `<p><strong>${esc(n)}</strong> – Zuständigkeitsordnung, Abschnitt ${esc(z.nr)}: ${z.rechte.length} Rechte, davon ${ent.length} Entscheidungen.</p>
        ${ent.length ? `<details class="acc"><summary>Entscheidungsrechte (${ent.length})</summary><ul>${ent.map((r) =>
          `<li>${esc(z.nr)} ${esc(r.nr)}: ${esc(r.inhalt)}${r.an_bezirksvertretung ? " (Empfehlung an die zuständige Bezirksvertretung)" : ""}</li>`).join("")}</ul></details>` : ""}`;
    }).join("");
    return sections ? `${sections}<p class="hint">Welches Recht im Einzelfall greift, steht nur in der Vorlage. Zuordnung über den Namen des Gremiums; frühere Ausschüsse mit anderem Namen erscheinen nicht. ${link(d.meta.zusto_url, "Zuständigkeitsordnung")}, Stand ${esc(d.meta.zusto_stand || "")}.</p>` : "";
  }
  async function showSoll(p) {
    const box = document.querySelector("#detail .soll-box");
    if (!box) return;
    const d = await loadSoll();
    if (selected !== p || !box.isConnected) return;
    if (!d) { box.innerHTML = '<p class="hint">Das Soll-Modell konnte nicht geladen werden.</p>'; return; }
    const s = p.soll;
    const ist = new Set(s.ist);
    const v = s.verfahren && d.verfahren[s.verfahren];
    const befund = s.passung === "weicht ab"
      ? `<div class="befund"><strong>Befund:</strong> Beraten hat auch ${esc(s.abweichung.map((b) => d.bahnen[b] || b).join(", "))}. Das Regelwerk sieht das für dieses Verfahren nicht vor. Das ist ein Befund, keine Bewertung; das Modell ist vereinfacht.</div>`
      : s.passung === "nur Beirat" ? '<p class="hint">Beraten hat nur ein Beirat. Beiräte bildet das Modell nicht ab; ein Abgleich entfällt.</p>'
      : s.passung === "ohne Beratung" ? '<p class="hint">In den Daten ist keine Beratung verzeichnet; ein Abgleich entfällt.</p>' : "";
    const body = v ? `<p><strong>${esc(v.titel)}</strong>${v.kurz ? ` – ${esc(v.kurz)}` : ""}<br>
        <span class="derived">Zuordnung abgeleitet: ${esc(s.grund)}; Sicherheit ${esc(s.sicherheit)}</span></p>${befund}
      <p class="hint">Schritte nach Regelwerk. Nicht jeder Schritt kommt in jedem Fall vor. Abgeglichen wird nur, ob ein Gremium dieser Art beraten hat.</p>
      <ol class="steps">${v.schritte.map((st) => sollStep(st, d, ist)).join("")}</ol>`
      : `<p>Vorlagenart „${esc(p.paper_type)}“: ${esc(d.ohne_soll[p.paper_type] || "kein Verfahren im Regelwerk; kein Soll angenommen.")}</p>`;
    const zusto = zustoHtml(p, d);
    box.innerHTML = `${body}
      <details class="acc"><summary>Wer entscheidet was?</summary><div>${zusto}<dl>${d.zustaendigkeit.map((z) =>
        `<dt>${esc(z.frage)}</dt><dd>${esc(z.antwort)}${z.links.length ? `<br><span class="meta">Fundstelle: ${lawLinks(z.links)}</span>` : ""}</dd>`).join("")}</dl></div></details>
      <details class="acc"><summary>Fristen vor einer Sitzung</summary><ul>${d.fristen.map((f) =>
        `<li><strong>${esc(f.label)}</strong>: ${esc(f.was)}${f.links.length ? ` · ${lawLinks(f.links)}` : ""}</li>`).join("")}</ul></details>
      <details class="acc"><summary>Quelle des Soll-Modells</summary><ul>
        <li>${esc(d.meta.quelle)} · ${link("https://github.com/anster2025/bonn-entscheidet", "Bonn entscheidet")}</li>
        <li>${esc(d.meta.hinweis)}</li></ul></details>`;
    fillMitwirken(p, d);
  }

  // Station „mögliche Umsetzung“ in der Prozesslinie (neben der Umsetzung durch die Verwaltung, die unklar bleibt)
  function umsetzungHtml(p) {
    const hits = bauByRef.get(p.reference) || [];
    if (!hits.length) return "";
    return `<li class="step" data-status="abgeleitet"><span class="mark mark-abgeleitet" aria-hidden="true"></span>
      <div class="step-head">Mögliche Umsetzung<span class="step-status">abgeleitet</span></div>
      <div class="step-body">${hits.map(({ b, c }) => `Baustelle <button type="button" class="link-btn" data-open-site="${esc(b.id)}">${esc(b.bezeichnung)}</button>, ${esc(b.massnahme || "")}, ${fmtDate(b.von)} – ${fmtDate(b.bis)} (unverbindlich)<ul class="related">${candHtml(c, true)}</ul>`).join("")}
        <div class="hint">${esc(UMSETZUNG_HINT)} Ob und wie die Verwaltung den Beschluss umsetzt, bleibt unklar.</div></div></li>`;
  }

  // Beteiligung: nächste Sitzung eines beteiligten Gremiums (laut Sitzungsliste der Stadt), Bürgerantrag
  // Wie ratsatlas-koeln @d609111: ohne Link; die Wuppertaler Seite zu Anregungen und Beschwerden nach § 24 GO NRW steht
  // nicht in CLAUDE.md (TODO Phase 4, nicht erfinden)
  const BUERGERANTRAG = null;
  function participate(p) {
    const today = heute();
    const gremien = new Set(p.steps.filter((s) => s.typ === "beratung" || s.typ === "entscheidung").map((s) => s.label));
    const next = zeit && p.stand !== "entschieden" && p.stand !== "zurückgezogen"
      ? zeit.meetings.find((m) => m.date >= today && !m.cancelled && gremien.has(m.gremium)) : null;
    const onAgenda = next && p.steps.some((s) => s.label === next.gremium && s.date === next.date);
    const meeting = next ? `<li data-generic="sitzung" data-key="${esc(next.gremium)}|${esc(next.date)}">Nächste Sitzung eines beteiligten Gremiums: <strong>${esc(next.gremium)}</strong>, ${fmtDay(next.date)}${next.time ? `, ${esc(next.time)} Uhr` : ""}${onAgenda ? " – die Vorlage steht dort auf der Tagesordnung <span class=\"derived\">abgeleitet, über die Sitzung verknüpft</span>" : ""}.
      ${link(next.web, "Tagesordnung") || "Die Tagesordnung erscheint etwa zwei Wochen vorher."} Die Sitzung ist in der Regel öffentlich; Sie können zuhören.</li>` : "";
    const done = p.stand === "entschieden" || p.stand === "zurückgezogen" ? `<li data-generic="done">${p.stand === "entschieden" ? "Das Verfahren ist entschieden." : "Die Vorlage wurde zurückgezogen."} Neue Anliegen zum Thema lassen sich mit Anregungen und Beschwerden nach § 24 GO NRW einbringen.</li>` : "";
    return `<section class="participate" aria-labelledby="participate-h"><h4 id="participate-h">Selbst mitwirken</h4><ul>
      ${meeting}${done}
      ${p.soll?.verfahren === "buergerantrag" ? "" : `<li data-generic="buergerantrag">Mit Anregungen und Beschwerden nach § 24 GO NRW können Sie sich selbst an den Rat wenden.${BUERGERANTRAG ? ` <a href="${BUERGERANTRAG}" target="_blank" rel="noopener">Mehr dazu<span class="visually-hidden"> (Seite der Stadt, neuer Tab)</span></a>` : ""}</li>`}
      ${hasPaperFeed(p) ? "<li data-generic=\"feed\">Mit dem Feed „Diesen Vorgang abonnieren“ (unten) erfahren Sie von neuen Beratungen und Ergebnissen.</li>" : ""}
    </ul><p class="hint mitwirken-hint" hidden></p></section>`;
  }
  // Mitwirkung nach Regelwerk (site/mitwirken.js): ersetzt die allgemeinen Hinweise, wo eine Regel genauer ist
  let mitwirkenMod = null;
  async function fillMitwirken(p, d) {
    const ul = document.querySelector("#detail .participate ul");
    if (!ul || !d?.mitwirken) return;
    let res;
    try { res = (await (mitwirkenMod ||= import("./mitwirken.js"))).mitwirken(p, d, zeit ? zeit.meetings : [], heute()); }
    catch (e) { mitwirkenMod = null; return; }   // beim nächsten Vorgang neu laden (Code-Prüfung 24.10.2026)
    if (selected !== p || !ul.isConnected || !res.regeln.length) return;
    const ids = new Set(res.regeln.map((r) => r.id));
    const drop = (sel) => ul.querySelector(sel)?.remove();
    const termin = res.kontext.termin;
    if (res.kontext.status === "abgeschlossen") drop('[data-generic="sitzung"]');  // Vorgang erledigt: kein Sitzungshinweis
    if (ids.has("sitzung-besuchen") && termin) drop(`[data-generic="sitzung"][data-key="${CSS.escape(termin.gremium + "|" + termin.datum)}"]`);
    if (ids.has("eigener-buergerantrag")) drop('[data-generic="buergerantrag"]');
    if (["entschieden", "abgelehnt", "erledigt"].some((x) => ids.has(x))) drop('[data-generic="done"]');
    const items = res.regeln.map((r) => `<li data-rule="${esc(r.id)}">${esc(r.text)}
      ${r.id === "eigener-buergerantrag" && BUERGERANTRAG ? `<a href="${BUERGERANTRAG}" target="_blank" rel="noopener">Zum Bürgerantrag<span class="visually-hidden"> (Seite der Stadt Wuppertal, neuer Tab)</span></a>` : ""}
      ${r.sitzung?.web ? link(r.sitzung.web, "Tagesordnung") : ""}
      <br><span class="meta">Frist: ${esc(r.frist)}${r.verstrichen ? " – verstrichen" : ""}${r.links.length ? ` · ${lawLinks(r.links)}` : r.beleg ? ` · ${esc(r.beleg)}` : ""}</span></li>`).join("");
    const feed = ul.querySelector('[data-generic="feed"]');
    if (feed) feed.insertAdjacentHTML("beforebegin", items); else ul.insertAdjacentHTML("beforeend", items);
    const hint = document.querySelector("#detail .mitwirken-hint");
    hint.textContent = "Hinweise nach dem Regelwerk: vereinfachtes Modell aus „Bonn entscheidet“, Anrede angepasst. Stand und Termin sind aus den Daten abgeleitet. Keine Rechtsauskunft.";
    hint.hidden = false;
  }

  function select(p, fromMap) {
    detailSeq++;
    selected = p;
    shownPlan = null;
    shownSite = null;
    document.querySelectorAll(".papers button[data-ref]").forEach((b) => b.setAttribute("aria-current", String(b.dataset.ref === p.reference)));
    syncUrl();
    if (tl) tl.select(p);
    highlight();
    const resp = p.responsibility.map((r) => `${esc(r.label)}${r.derived ? ` <span class="derived">abgeleitet, über ${esc(r.evidence)}</span>` : ""}`).join("<br>");
    const outside = (l) => (area.kind === "ortsteil" && l.ortsteil && l.ortsteil !== area.name)
      || (area.kind === "bezirk" && l.stadtbezirk && l.stadtbezirk !== area.name);
    const locItem = (l) => `<li><strong>${esc(l.name || l.ortsteil || l.stadtbezirk)}</strong>
      ${l.ortsteil && (l.level === "strasse" || l.level === "adresse" || l.level === "objekt") ? `(${esc(l.ortsteil)})` : ""} – <span class="conf conf-${esc(l.confidence)}">${CONF[l.confidence] || esc(l.confidence)}</span>, ${esc(STUFE[l.stage] || `Stufe ${l.stage}`)}${outside(l) ? ' <span class="hint">außerhalb des gewählten Gebiets</span>' : ""}<br>
      <span class="meta">${methodText(l)}</span></li>`;
    // Volltext: erkannter Ort und Teil des Dokuments, kein Zitat (CLAUDE.md 2: keine Zitate, keine Auszüge)
    function methodText(l) {
      if (String(l.method).startsWith("llm_")) return `Mit einem Sprachmodell aus dem Text des Dokuments erkannt und mit dem Verzeichnis der Straßen, Orte, Gebäude und Anlagen abgeglichen <span class="derived">abgeleitet</span> · ${esc(l.evidence || "")}; kein Zitat`;
      if (!String(l.method).startsWith("volltext_")) return `${esc(METHOD[l.method] || l.method)}${l.evidence ? ` · Fundstelle: „${esc(l.evidence)}“` : ""}`;
      const base = METHOD[l.method.slice(9)] || "";
      return `Aus dem Text des Dokuments erschlossen <span class="derived">abgeleitet</span>${base ? ` (Regel wie „${esc(base.replace(/ im Titel/, ""))}“)` : ""} · ${esc(l.evidence || "")}; kein Zitat`;
    }
    // eigene Ortsbezüge zuerst; übernommene getrennt, damit klar bleibt, dass sie den Ursprungsvorgang betreffen
    const ownLocs = p.locations.filter((l) => l.method !== "vererbt"), takenLocs = p.locations.filter((l) => l.method === "vererbt");
    const locs = (ownLocs.length ? ownLocs.map(locItem).join("") : takenLocs.length ? "" : "<li>stadtweit / ohne Ortsbezug</li>")
      + (takenLocs.length ? `<li class="taken-group">Diese Vorlage nennt selbst keinen Ort. Übernommen von der übergeordneten Vorlage:<ul>${takenLocs.map(locItem).join("")}</ul></li>` : "");
    // aus der Referenz abgeleitete Bezüge (pipeline/referenz.py) sichtbar gekennzeichnet, Zusatz nur als Annahme
    const rel = (arr) => arr.map((r) => `<li>${esc(r.reference)} · ${esc(r.paper_type)} – ${esc(r.name)}${r.derived
      ? ` <span class="derived">abgeleitet</span><br><span class="meta">${esc(r.hinweis || "aus der Referenz abgeleitet")}</span>` : ""}</li>`).join("");
    const sources = meta.sources.map((s) => `<li>${esc(s.name)}: ${esc(s.license)}${s.retrieved_at ? ` · Abruf ${esc(String(s.retrieved_at).slice(0, 10))}` : ""}</li>`).join("");
    $("#detail-heading").textContent = "Vorgang";
    $("#detail").innerHTML = `
      <h3 tabindex="-1">${esc(p.name)}</h3>
      <dl class="facts">
        <dt>Vorlagennummer</dt><dd>${esc(p.reference)}${erklBegriff(KUERZEL[(String(p.reference).match(/ ([A-Z]{2})$/) || [])[1]], `Kürzel ${(String(p.reference).match(/ ([A-Z]{2})$/) || [])[1]}`)}</dd>
        <dt>Art</dt><dd>${esc(p.paper_type)}${erklBegriff(ARTEN[p.paper_type], p.paper_type)}</dd>
        <dt>Datum</dt><dd>${fmtDate(p.date)}</dd>
        ${p.unterlagen_geaendert ? `<dt>Unterlagen</dt><dd>geändert am ${fmtDate(p.unterlagen_geaendert)}${erkl("Unterlagen geändert", UNTERLAGEN_TEXT)}</dd>` : ""}
        ${(p.neufassungen || []).length ? `<dt>Neufassung</dt><dd>vorhanden: ${p.neufassungen.map((n) => esc(n.reference) + (n.date ? ` vom ${fmtDate(n.date)}` : "")).join(", ")}${erkl("Neufassung", NEUFASSUNG_TEXT)}</dd>` : ""}
        <dt>Amt</dt><dd>${resp || esc(p.amt)}${erklBegriff("federfuehrendes-amt", "federführendes Amt")}</dd>
        <dt>Stand</dt><dd>${esc(p.stand)}${erkl(`Stand ${p.stand}`, STAND_TEXT[p.stand], "stand-eines-vorgangs")}</dd>
        <dt>Themen</dt><dd>${(p.themes || []).length ? p.themes.map((t) => `${esc(THEMES[t.theme])} <span class="derived">abgeleitet, über ${esc(THEME_METHOD[t.method])} „${esc(t.evidence)}“</span>`).join("<br>") : "–"}</dd>
      </dl>
      <div class="links">${link(p.web, "Original im Ratsinformationssystem", "btn btn-primary")}
        ${link(p.main_file, "Dokument (PDF)", "btn btn-secondary")}</div>
      ${standHinweisHtml()}
      ${p.kurzfassung ? `<section class="kurz" aria-labelledby="kurz-h"><h4 id="kurz-h">Kurz gesagt</h4><p>${esc(p.kurzfassung.text)}</p>
        <p class="hint"><span class="derived">KI-Kurzfassung</span> Mit einem Sprachmodell (${esc(p.kurzfassung.modell)}) aus dem Text des Dokuments formuliert, kein Zitat. Einzelheiten können ungenau sein, etwa ob etwas beschlossen oder nur vorgeschlagen ist. Maßgeblich ist das Original.</p></section>` : ""}
      <h4>Prozesslinie</h4>
      <ol class="steps">${p.steps.map(stepHtml).join("")}${umsetzungHtml(p)}</ol>
      ${legend()}${glossary(p)}
      ${p.soll && index ? '<section class="soll" aria-labelledby="soll-h"><h4 id="soll-h">Nach Regelwerk (Soll)</h4><div class="soll-box"><p class="hint">Wird geladen …</p></div></section>' : ""}
      ${participate(p)}
      <h4>Ortsbezug</h4><ul class="locs">${locs}</ul>
      ${kontextVorgang(p)}
      ${(p.plans || []).length ? `<h4>Bebauungspläne</h4><ul class="locs plans">${p.plans.map((x) => `<li data-plan="${esc(x.nr)}"><strong>Bebauungsplan ${esc(x.nr)}</strong>
        ${x.area ? '<span class="plan-meta">– Geltungsbereich auf der Karte</span>' : " – nicht im Datensatz der rechtskräftigen Pläne (im Verfahren oder aufgehoben); keine Fläche verfügbar"}
        <br><span class="meta">Fundstelle: „${esc(x.evidence)}“</span>
        ${planIndexUrl() ? `<br><button type="button" class="link-btn" data-open-plan="${esc(x.nr)}">Planchronik öffnen</button>` : ""}</li>`).join("")}</ul>` : ""}
      <p class="links">${link(reportLink(p), "Verortung falsch? Hinweis geben", "btn btn-secondary")}
        ${hasPaperFeed(p) ? `<a class="btn btn-soft" href="${BONN}feeds/vorlagen/${slug(p.reference)}.xml" type="application/atom+xml"><svg class="icon" aria-hidden="true"><use href="#i-rss"/></svg>Diesen Vorgang abonnieren</a>` : ""}
        ${p.seite ? `<a class="btn btn-soft" href="vorgang/${slug(p.reference)}/">Seite zu dieser Vorlage</a>` : ""}</p>
      ${p.superordinated.length ? `<details class="acc"><summary>Bezieht sich auf (${p.superordinated.length})</summary><ul class="related">${rel(p.superordinated)}</ul></details>` : ""}
      <details class="acc"><summary>Quellen dieser Vorlage</summary><ul>
        <li>Quellobjekt: ${link(p.source_object, esc(p.source_object)) || esc(p.source_object)}</li>
        <li>Original: ${link(p.web, "Ratsinformationssystem") || "–"}${p.web && p.web_abgeleitet ? ' <span class="derived">Adresse aus der Kennung der Schnittstelle abgeleitet</span>' : ""}</li>
        ${sources}</ul></details>
      ${LIMITS}
      <p class="back-home"><button type="button" class="link-btn" data-home="aktuell">← Zurück zu „Los geht's“ und „Aktuell in Wuppertal“</button></p>`;
    $("#announce").textContent = `Vorgang ${p.reference} geöffnet: ${p.name}`;
    fillMitmachen();
    showPlans(p, !fromMap);
    if (p.soll && index) showSoll(p);
    if (MOBILE.matches || $("#panel-detail").hidden) setPanel("panel-detail", true);
    $("#detail").scrollTop = 0;
    const ms = markers.get(p.reference) || [];
    if (fromMap) {
      const b = document.querySelector(`.papers button[data-ref="${CSS.escape(p.reference)}"]`);
      if (b) b.scrollIntoView({ block: "nearest" });
    } else {
      // mit Bebauungsplan zoomt showPlans auf die Planfläche
      if (ms.length && !(p.plans || []).some((x) => x.area)) cluster.zoomToShowLayer(ms[0], () => { highlight(); map.panTo(ms[0].getLatLng(), { animate: !REDUCED }); });
      if (MOBILE.matches) $("#detail h3").focus();
    }
  }
  $("#detail").addEventListener("click", (e) => {
    const plan = e.target.closest("[data-open-plan]");
    if (plan) { showPlan(plan.dataset.openPlan); return; }
    const site = e.target.closest("[data-open-site]");
    if (site) { showSite(site.dataset.openSite); return; }
    const ref = e.target.closest("[data-open-ref]");
    if (ref) {
      const p = papers.find((x) => x.reference === ref.dataset.openRef);
      if (p) select(p); else if (ref.dataset.area) openGlobal(ref.dataset.openRef, ref.dataset.area); else window.risKarte.open(ref.dataset.openRef);
      return;
    }
    const erk = e.target.closest(".erkl-btn");
    if (erk) {
      const open = erk.getAttribute("aria-expanded") !== "true";
      erk.setAttribute("aria-expanded", String(open));
      document.getElementById(erk.getAttribute("aria-controls")).hidden = !open;
      return;
    }
    const gr = e.target.closest("[data-gremium-name]");
    if (gr) { setPanel("panel-prozesse", true); openProzesse({ tab: "gremien", gremiumName: gr.dataset.gremiumName }); focusPanel("panel-prozesse"); return; }
    const b = e.target.closest(".jump");
    if (b && tl) { if ($("#timeline-wrap").hidden) setPanel("timeline-wrap", true); tl.center(b.dataset.date); }
  });

  // --- Typische Wege (Aggregat) ------------------------------------------------------------------------
  async function showWege() {
    const box = $("#wege");
    if (box.dataset.loaded) return;
    let data;
    try {
      const r = await fetch(BONN + "prozesse.json");
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      data = await r.json();
    } catch (e) {
      box.innerHTML = `<p>${index ? "Die typischen Wege konnten nicht geladen werden." : "Für den Pilot nicht verfügbar."}</p>`;
      return;
    }
    box.dataset.loaded = "1";
    const types = data.types.filter((t) => t.count >= 20).length ? data.types.filter((t) => t.count >= 20) : data.types;
    box.innerHTML = `<label class="filters">Vorlagenart <select id="wege-type">${types.map((t) => `<option>${esc(t.paper_type)}</option>`).join("")}</select></label>
      <p class="hint">Weg = Folge der Beratungen (Gremium und Rolle) laut OParl-API. Am Ende steht das Ergebnis der entscheidenden Beratung, wörtlich aus der Quelle (in Anführungszeichen), oder ersatzweise der Stand des Verfahrens. Ganz Wuppertal.</p>
      <div id="wege-list"></div>${LIMITS}`;
    const draw = () => {
      const t = types.find((x) => x.paper_type === $("#wege-type").value);
      const total = t.paths.reduce((s, p) => s + p.count, 0);
      const final = (p) => (p.final_kind === "stand" ? `<span class="final final-stand">Stand: ${esc(p.final)}</span>` : `<span class="final">„${esc(p.final)}“</span>`);
      $("#wege-list").innerHTML = `<p class="count">${t.count} ${vorlageWort(t.count)}, ${t.distinct_paths} verschiedene Wege; gezeigt die ${t.paths.length} häufigsten (${Math.round(100 * total / t.count)} %).</p>` +
        t.paths.map((p) => `<div class="path"><div class="path-row">${p.stations.length ? p.stations.map((s) => `<span class="station">${esc(s)}</span>`).join('<span class="arrow" aria-hidden="true">→</span>') : '<span class="station">keine Beratung</span>'}
          <span class="arrow" aria-hidden="true">⇒</span>${final(p)}</div>
          <div class="meta">${p.count} ${vorlageWort(p.count)} · ${(100 * p.count / t.count).toFixed(1)} %</div>
          <div class="share-wrap" aria-hidden="true"><div class="share" style="width:${Math.max(2, 100 * p.count / t.paths[0].count)}%"></div></div></div>`).join("");
    };
    $("#wege-type").addEventListener("change", draw);
    draw();
  }

  // --- Abonnieren (Atom-Feeds) ------------------------------------------------------------------------
  // gleiche Regeln wie pipeline/export.slug und publish.has_paper_feed
  const slug = (s) => String(s).toLowerCase().replace(/[äöüß]/g, (c) => ({ ä: "ae", ö: "oe", ü: "ue", ß: "ss" }[c]))
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  const hasPaperFeed = (p) => Boolean(index && dataStand) &&
    ((p.date || "") >= `${Number(dataStand.slice(0, 4)) - 1}-01-01` || ["in Beratung", "offen"].includes(p.stand));
  function subscribeArea() {
    const box = $("#subscribe");
    // nur den Verweis des vorigen Gebiets entfernen; der Feed über ganz Wuppertal steht fest im Kopf (index.html)
    document.querySelectorAll('link[rel="alternate"][data-gebiet]').forEach((l) => l.remove());
    if (!index || area.kind === STADT) {
      box.innerHTML = index ? `<a class="btn btn-soft" href="${BONN}feeds/ganz-wuppertal.xml" type="application/atom+xml"><svg class="icon" aria-hidden="true"><use href="#i-rss"/></svg>Neues aus ganz Wuppertal abonnieren</a>` : "";
      box.hidden = !index;
      fillMitmachen(); fillKontext(); return;
    }
    const href = `${BONN}feeds/${area.kind}-${area.key}.xml`;
    const where = area.kind === "ohne" ? `Vorlagen ohne Ortsbezug ${area.key}` : area.name;
    box.innerHTML = `<a class="btn btn-soft" href="${href}" type="application/atom+xml"><svg class="icon" aria-hidden="true"><use href="#i-rss"/></svg>Neues aus ${esc(where)} abonnieren</a>`;
    box.hidden = false;
    fillMitmachen();
    fillKontext();
    const l = document.createElement("link");
    Object.assign(l, { rel: "alternate", type: "application/atom+xml", href, title: `Ratsatlas Wuppertal – ${where}` });
    l.dataset.gebiet = `${area.kind}:${area.key}`;
    document.head.appendChild(l);
  }

  // --- Termine: kommende Sitzungen -------------------------------------------------------------------
  const isBV = (g) => /^Bezirksvertretung/.test(g || "");
  function areaBezirk() {
    if (!area || !index) return null;
    if (area.kind === "ortsteil") return (index.ortsteile.find((o) => o.slug === area.key) || {}).stadtbezirk;
    if (area.kind === "bezirk") return area.name;
    return null;
  }
  const TAG = new Intl.DateTimeFormat("de-DE", { weekday: "short", day: "2-digit", month: "2-digit", year: "numeric", timeZone: "Europe/Berlin" });
  const MONAT = new Intl.DateTimeFormat("de-DE", { month: "long", year: "numeric", timeZone: "Europe/Berlin" });
  const fmtDay = (iso) => TAG.format(new Date(iso + "T12:00:00Z"));
  function showTermine() {
    if (!zeit) return;
    const box = $("#termine");
    const bezirk = areaBezirk();
    const scope = box.querySelector("#termine-scope") ? box.querySelector("#termine-scope").value : "gebiet";
    const today = heute();
    const relevant = (m) => scope === "alle" || !isBV(m.gremium) || !bezirk || m.gremium === `Bezirksvertretung ${bezirk}`;
    const list = zeit.meetings.filter((m) => m.date >= today && relevant(m));
    const where = area.kind === "ohne" ? "Vorlagen ohne Ortsbezug" : area.name;
    // Vorlagen des Gebiets, deren Beratung (über die Sitzung verknüpft) auf dieser Sitzung liegt
    const onAgenda = (m) => papers.filter((p) => p.steps.some((s) => (s.typ === "beratung" || s.typ === "entscheidung") && s.date === m.date && s.label === m.gremium));
    let month = "";
    const items = list.map((m) => {
      const head = m.date.slice(0, 7) !== month ? `<h3 class="month">${MONAT.format(new Date(m.date + "T12:00:00Z"))}</h3>` : "";
      month = m.date.slice(0, 7);
      const docs = [link(m.web, "Tagesordnung"), link(m.invitation, "Einladung (PDF)")].filter(Boolean).join(" · ");
      const ps = onAgenda(m);
      return `${head}<div class="meeting${m.cancelled ? " cancelled" : ""}">
        <div class="meeting-head"><span class="meeting-date">${fmtDay(m.date)}${m.time ? `, ${esc(m.time)} Uhr` : ""}</span>
          <strong>${esc(m.gremium)}</strong>${m.cancelled ? ` <span class="badge">abgesagt</span>${m.cancelled_quelle === "sitzungsname" ? ' <span class="derived">abgeleitet aus dem Namen der Sitzung</span>' : ""}` : ""}</div>
        <div class="meta">${docs || "Tagesordnung noch nicht veröffentlicht"}</div>
        ${ps.length ? `<div class="agenda"><span>Aus ${esc(where)} auf der Tagesordnung:</span><ul>${ps.map((p) => `<li><button type="button" class="linkish" data-ref="${esc(p.reference)}">${esc(p.reference)} – ${esc(p.name)}</button></li>`).join("")}</ul></div>` : ""}
      </div>`;
    }).join("");
    box.innerHTML = `<p class="hint">Sitzungen von Rat, Ausschüssen, Beiräten und Bezirksvertretungen laut OParl-API der Stadt. Sie sind in der Regel öffentlich; Ort und Tagesordnung stehen in der Einladung.</p>
      <p class="hint">${TERMINE_LUECKE}</p>
      <div class="filters termine-filters"><label>Gremien
        <select id="termine-scope"><option value="gebiet"${scope === "gebiet" ? " selected" : ""}>${bezirk ? `Rat, Ausschüsse und Bezirksvertretung ${esc(bezirk)}` : "alle (kein Stadtbezirk gewählt)"}</option>
        <option value="alle"${scope === "alle" ? " selected" : ""}>alle Gremien</option></select></label>
        <a class="btn btn-cta" href="${BONN}termine.ics" download><svg class="icon" aria-hidden="true"><use href="#i-download"/></svg>Alle Termine in den Kalender (.ics)</a></div>
      <p class="count">${list.length} kommende Sitzungen</p>
      ${items || "<p>Keine kommenden Sitzungen im Datenbestand.</p>"}`;
    box.querySelector("#termine-scope").addEventListener("change", showTermine);
  }
  $("#termine").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-ref]");
    if (b) { const p = papers.find((x) => x.reference === b.dataset.ref); if (p) { closePanel("panel-termine"); select(p); } }
  });

  // --- Menüs „Mitmachen“ und „Über“: Abonnieren und Hinweise ------------------------------------------
  function fillMitmachen() {
    if (!area) return;
    const where = area.kind === "ohne" ? `Vorlagen ohne Ortsbezug ${area.key}` : area.name;
    const acts = [];
    if (index) acts.push(area.kind === STADT
      ? `<a class="btn btn-cta" href="${BONN}feeds/ganz-wuppertal.xml" type="application/atom+xml"><svg class="icon" aria-hidden="true"><use href="#i-rss"/></svg>Neues aus ganz Wuppertal</a>`
      : `<a class="btn btn-cta" href="${BONN}feeds/${area.kind}-${area.key}.xml" type="application/atom+xml"><svg class="icon" aria-hidden="true"><use href="#i-rss"/></svg>Neues aus ${esc(where)}</a>`);
    if (selected && hasPaperFeed(selected)) acts.push(`<a class="btn btn-soft" href="${BONN}feeds/vorlagen/${slug(selected.reference)}.xml" type="application/atom+xml"><svg class="icon" aria-hidden="true"><use href="#i-rss"/></svg>Vorgang ${esc(selected.reference)}</a>`);
    acts.push('<a class="btn btn-soft" href="rss/">Alle Feeds und Anleitung</a>');
    $("#cta-feed").innerHTML = acts.join("");
    $("#cta-feed-text").textContent = `Neue Vorlagen und Beratungsergebnisse aus ${where} im Feed-Reader erhalten${selected ? ", oder nur den gewählten Vorgang" : ""}.`;
    const report = $("#cta-report");
    report.href = selected ? reportLink(selected) : `${REPO}/issues/new/choose`;
    report.querySelector(".card-title").textContent = selected ? `Hinweis zu ${selected.reference}` : "Hinweis geben";
  }

  // --- Suche in der Leiste mit Schnellfiltern (Mega-Menü „Suche“) ----------------------------------
  function setScope(v) {
    const r = document.querySelector(`input[name="scope"][value="${v}"]`);
    if (r) r.checked = true;
    document.querySelectorAll(".scope-switch [data-scope]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.scope === v)));
  }
  function chip(label, pressed, data, n) {
    return `<button type="button" class="chip" aria-pressed="${pressed}" ${data}>${esc(label)}${n != null ? ` <span class="n">${n}</span>` : ""}</button>`;
  }
  function fillChips() {
    const theme = $("#f-theme").value, party = $("#f-party").value;
    const counts = {};
    for (const p of papers) for (const t of p.themes || []) counts[t.theme] = (counts[t.theme] || 0) + 1;
    const local = scope() === "gebiet";
    $("#chips-theme").innerHTML = Object.entries(THEMES).map(([k, v]) => chip(v, theme === k, `data-theme="${k}"`, local ? counts[k] || 0 : null)).join("");
    const parties = [...$("#f-party").options].map((o) => o.value).filter(Boolean);
    $("#chips-party").innerHTML = parties.map((v) => chip(v === "Koalition" ? "Koalition (gemeinsam)" : v, party === v, `data-party="${esc(v)}"`)).join("")
      || '<span class="hint">Im gewählten Gebiet gibt es keine zugeordneten Einreichenden.</span>';
    document.querySelectorAll(".scope-switch [data-scope]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.scope === scope())));
    $("#mega-count").textContent = $("#count").textContent;
  }
  function applyFromBar() {
    shown = LIST_STEP;
    fillParties();
    render();
    syncUrl();
    if (openMegaId === "mega-suche") fillChips();
  }
  function initSearchBar() {
    const q = $("#q");
    q.addEventListener("focus", () => openMega("mega-suche"));
    q.addEventListener("input", debounce(() => {
      $("#f-text").value = q.value;
      $("#doc-status").textContent = "";
      if (q.value && index && scope() !== STADT) setScope(STADT);
      // nur, solange das Suchfeld den Fokus hat: Escape leert das Suchfeld (input) und schließt das Menü; ohne diese
      // Bedingung öffnete der verzögerte Aufruf die Suche erneut und schloss ein inzwischen geöffnetes anderes Menü
      if (document.activeElement === q) openMega("mega-suche");
      applyFromBar();
    }, 200));
    $("#nav-search").addEventListener("submit", (e) => {
      e.preventDefault();
      setPanel("panel-list", true);
      closeMega();
      $("#papers").focus();
    });
    $("#f-text").addEventListener("input", () => { q.value = $("#f-text").value; });
    $("#mega-suche").addEventListener("click", (e) => {
      const sc = e.target.closest("[data-scope]");
      if (sc) { setScope(sc.dataset.scope); return applyFromBar(); }
      const t = e.target.closest("[data-theme]");
      if (t) { $("#f-theme").value = $("#f-theme").value === t.dataset.theme ? "" : t.dataset.theme; return applyFromBar(); }
      const pa = e.target.closest("[data-party]");
      if (pa) { $("#f-party").value = $("#f-party").value === pa.dataset.party ? "" : pa.dataset.party; return applyFromBar(); }
    });
    $("#mega-show").addEventListener("click", () => { setPanel("panel-list", true); closeMega(); focusPanel("panel-list"); });
    $("#doc-search").addEventListener("click", runDocSearch);
    $("#mega-reset").addEventListener("click", () => { q.value = ""; resetFilters(); fillChips(); });
    if (!index) document.querySelector(".scope-switch").hidden = true;
  }

  // --- Auswertung: Kennzahlen zum Gebiet und Verfahrenswege ------------------------------------------
  function openAuswertung(tab, focusTab) {
    closeMega();
    setPanel("panel-auswertung", true);
    const stats = tab === "stats";
    $("#tab-stats").setAttribute("aria-selected", String(stats)); $("#tab-stats").tabIndex = stats ? 0 : -1;
    $("#tab-wege").setAttribute("aria-selected", String(!stats)); $("#tab-wege").tabIndex = stats ? -1 : 0;
    $("#stats").hidden = !stats; $("#wege").hidden = stats;
    if (stats) showStats(); else showWege();
    (focusTab ? document.getElementById(stats ? "tab-stats" : "tab-wege") : $("#auswertung-heading")).focus();
  }
  function bars(title, rows, attr) {
    const max = Math.max(1, ...rows.map((r) => r.n));
    return `<section class="stat-block"><h3>${esc(title)}</h3><ul class="bars">${rows.map((r) => `<li><button type="button" class="bar" ${attr}="${esc(r.key)}" aria-label="${esc(r.label)}: ${r.n} ${vorlageWort(r.n)} – Liste danach filtern">
      <span>${esc(r.label)}</span><span class="bar-track" aria-hidden="true"><span class="bar-fill" style="width:${(100 * r.n / max).toFixed(1)}%"></span></span><span class="bar-n">${r.n}</span></button></li>`).join("")}</ul></section>`;
  }
  function showStats() {
    const list = papers, where = area.kind === "ohne" ? `Vorlagen ohne Ortsbezug ${area.key}` : area.name;
    if (area.kind === STADT) { $("#stats").innerHTML = `<p class="hint">Die Kennzahlen beziehen sich auf ein Gebiet. Wählen Sie auf der Karte oder oben ein Gebiet; die Verfahrenswege im Reiter daneben gelten für ganz Wuppertal.</p>`; return; }
    const count = (f) => { const c = new Map(); for (const p of list) for (const k of f(p)) c.set(k, (c.get(k) || 0) + 1); return c; };
    const th = count((p) => (p.themes || []).map((t) => t.theme));
    const pa = count((p) => p.parties || []);
    const yr = count((p) => (p.date ? [p.date.slice(0, 4)] : []));
    const st = count((p) => [p.stand]);
    $("#stats").innerHTML = `<p class="hint">${list.length} ${vorlageWort(list.length)} in ${esc(where)}. Ein Klick auf einen Balken filtert die Liste. Themen und Parteien sind abgeleitet.</p>
      ${bars("Nach Thema", Object.keys(THEMES).filter((k) => th.get(k)).map((k) => ({ key: k, label: THEMES[k], n: th.get(k) })).sort((a, b) => b.n - a.n), "data-stat-theme")}
      ${pa.size ? bars("Nach Einreichenden (Partei, Fraktion, Verwaltung)", [...pa].map(([k, n]) => ({ key: k, label: k, n })).sort((a, b) => b.n - a.n), "data-stat-party") : ""}
      ${bars("Nach Jahr (Datum der Vorlage)", [...yr].map(([k, n]) => ({ key: k, label: k, n })).sort((a, b) => a.key.localeCompare(b.key)), "data-stat-year")}
      ${bars("Nach Stand des Verfahrens", [...st].map(([k, n]) => ({ key: k, label: k, n })).sort((a, b) => b.n - a.n), "data-stat-stand")}`;
  }
  $("#stats").addEventListener("click", (e) => {
    const b = e.target.closest(".bar");
    if (!b) return;
    // die Zahl am Balken gilt für das ganze Gebiet: übrige Filter und Zeitraum zurücksetzen
    $("#filters").reset();
    $("#q").value = "";
    range = null;
    if (tl) tl.reset();
    setScope("gebiet");
    if (b.dataset.statTheme) $("#f-theme").value = b.dataset.statTheme;
    if (b.dataset.statParty) { fillParties(); $("#f-party").value = b.dataset.statParty; }
    if (b.dataset.statStand) $("#f-stand").value = b.dataset.statStand;
    if (b.dataset.statYear && tl) { const y = b.dataset.statYear; tl.setRange(`${y}-01-01`, `${y}-12-31`); range = [`${y}-01-01`, `${y}-12-31`]; }
    shown = LIST_STEP;
    render();
    syncUrl();
    closePanel("panel-auswertung");
    setPanel("panel-list", true);
    focusPanel("panel-list");
  });

  // --- Reiter „Prozesse“ (site/prozesse.js, erst beim Öffnen geladen) ---------------------------------------
  let pzState = null, pzReady = null;
  function openProzesse(s) {
    pzReady ||= import("./prozesse.js").then(async (m) => {
      await m.init({
        BONN, loadSoll,
        onState(st) { pzState = st; syncUrl(); },
        async openRef(ref) {
          setPanel("panel-prozesse", false);
          const p = papers.find((x) => x.reference === ref);
          if (p) select(p); else await window.risKarte.open(ref);
        },
        filterGremium(name) {
          const sel = $("#f-gremium");
          if (![...sel.options].some((o) => o.value === name)) return false;
          sel.value = name;
          sel.dispatchEvent(new Event("input", { bubbles: true }));
          setPanel("panel-prozesse", false);
          setPanel("panel-list", true);
          focusPanel("panel-list");
          return true;
        },
        filterAmt(name) {
          const sel = $("#f-amt");
          if (![...sel.options].some((o) => o.value === name)) return false;
          sel.value = name;
          sel.dispatchEvent(new Event("input", { bubbles: true }));
          setPanel("panel-prozesse", false);
          setPanel("panel-list", true);
          focusPanel("panel-list");
          return true;
        },
      });
      return m;
    }).catch((e) => { pzReady = null; console.warn("Prozesse nicht geladen", e); return null; });   // beim nächsten Öffnen erneut
    return pzReady.then((m) => { if (m) m.show(s); return m; });
  }

  // --- Fläche „Mitmachen in Bonn“ (site/beteiligung.js, erst beim Öffnen geladen) --------------------------
  let mmState = null, mmReady = null;
  function openMitmachen(s) {
    mmReady ||= import("./beteiligung.js").then(async (m) => {
      await m.init({
        loadSoll,
        meetings: () => (zeit ? zeit.meetings : []),
        onState(st) { mmState = st; syncUrl(); },
        openTermine() { setPanel("panel-mitmachen", false); setPanel("panel-termine", true); showTermine(); focusPanel("panel-termine"); },
        openPlaene() {
          setPanel("panel-mitmachen", false);
          const b = document.querySelector(".map-plans");
          if (b && !planOn) b.click();
        },
        openGremium(name) {
          if (!FN.soll) return;   // Reiter „Prozesse“ gehört zum Zusatzthema „soll“
          setPanel("panel-mitmachen", false);
          setPanel("panel-prozesse", true);
          openProzesse({ tab: "gremien", gremiumName: name });
        },
      });
      return m;
    }).catch((e) => { mmReady = null; console.warn("Mitmachen nicht geladen", e); return null; });   // beim nächsten Öffnen erneut
    return mmReady.then((m) => { if (m) m.show(s || { bezirk: mmState ? mmState.bezirk : areaBezirk() || "Bonn" }); return m; });
  }

  // --- URL-Zustand -----------------------------------------------------------------------------------
  function syncUrl() {
    if (!area) return;
    const url = new URL(location.href);
    if (area.kind === STADT) url.searchParams.delete("gebiet"); else url.searchParams.set("gebiet", `${area.kind}:${area.key}`);
    if (tl && range) { const s = tl.getState(); for (const k of ["von", "bis", "zoom", "achse"]) url.searchParams.set(k, s[k]); }
    else for (const k of ["von", "bis", "zoom", "achse"]) url.searchParams.delete(k);
    const state = { thema: $("#f-theme").value, partei: $("#f-party").value, suche: scope() === STADT ? STADT : "" };
    state.farbe = colorBy === "thema" ? "thema" : "";
    state.flaechen = navMetric;
    state.plaene = planOn ? "1" : "";
    state.plan = !selected && shownPlan ? shownPlan : "";
    state.baustellen = bauOn ? "1" : "";
    state.baustelle = !selected && shownSite ? shownSite : "";
    state.haushalt = hhOn ? "1" : "";
    state.ebenen = Object.keys(KX).filter((k) => kxOn.has(k)).join(",");
    const pz = !$("#panel-prozesse").hidden && pzState;
    state.prozesse = pz ? pz.tab : "";
    state.ansicht = pz && pz.view === "liste" ? "liste" : "";
    state.verfahren = pz && pz.tab === "verfahren" && pz.verfahren ? pz.verfahren : "";
    state.gremium = pz && pz.tab === "gremien" && pz.gremium ? pz.gremium : "";
    state.amt = pz && pz.tab === "aemter" && pz.amt ? pz.amt : "";
    const mm = !$("#panel-mitmachen").hidden && mmState;
    state.mitmachen = mm ? "1" : "";
    state.bezirk = mm ? mm.bezirk : "";
    for (const [k, v] of Object.entries(state)) (v ? url.searchParams.set(k, v) : url.searchParams.delete(k));
    url.hash = selected ? encodeURIComponent(selected.reference) : "";
    history.replaceState(null, "", url);
  }

  // --- Start -----------------------------------------------------------------------------------------
  // Elemente mit data-funktion (index.html) nur zeigen, wenn die Funktion freigegeben ist (aus ratsatlas-koeln
  // @d609111, ohne die Kölner Hinweise auf Testdaten und Vorschau)
  function applyFunktionen(fn) {
    document.querySelectorAll("[data-funktion]").forEach((el) => { el.hidden = !fn[el.dataset.funktion]; });
  }
  async function start() {
    // Alle Startdaten gleichzeitig anfordern (index.html lädt sie zusätzlich vorab); ohne Glossar erscheinen
    // Schlüssel statt Erläuterungen; ohne index.json (Pilot) entfallen Zeitleiste und Baustellen
    // Daten, die das erste Bild nicht braucht (Zeitleiste, Baustellen, Kontext, Mängelmelder), mit niedriger
    // Priorität, damit sie die Kacheln nicht bremsen (Priority Hints; Browser ohne Unterstützung ignorieren sie)
    const json = (url, priority = "auto") => fetch(url, { priority }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const startGebiet = new URLSearchParams(location.search).get("gebiet") || DEFAULT_AREA;
    const [gKind, gKey] = startGebiet.split(":");
    // 1. index.json (klein, vorab angefordert) gibt den ersten Ausschnitt; die Kacheln laden sofort
    const idx = await json(BONN + "index.json");
    // Bonner Zusatzthemen nur, wenn index.json sie freigibt (config.ZUSATZTHEMEN); sonst keine Anfrage. Vor Karte und
    // Kacheln anwenden, damit ausgeblendete Elemente nicht kurz sichtbar sind (aus ratsatlas-koeln @d609111)
    FN = (idx && idx.meta && idx.meta.funktionen) || {};
    applyFunktionen(FN);
    // Verweise auf Dateien, die erst mit dem ersten Datenstand entstehen (Datenpaket, GeoJSON, DCAT, Kalender, gebiete/):
    // ohne index.json ausblenden und den Hinweis zeigen, statt auf 404 zu verlinken
    document.querySelectorAll("[data-mit-daten]").forEach((el) => { el.hidden = !idx; });
    document.querySelectorAll("[data-ohne-daten]").forEach((el) => { el.hidden = !!idx; });
    createMap(startBounds(idx, startGebiet));
    // 2. alles Übrige nach den sichtbaren Kacheln (höchstens 2,5 s warten)
    await kachelnGeladen(2500);
    if ((gKind === "ortsteil" || gKind === "bezirk") && /^[a-z0-9-]+$/.test(gKey || "")) {
      const datei = `${BONN}${gKind === "ortsteil" ? "ortsteile" : "bezirke"}/${gKey}.json`;
      vorab.set(datei, fetch(datei));
    }
    const shapes = Promise.all([loadGeo("ortsteil"), loadGeo("bezirk")]);
    const opt = (an, url) => (an ? json(url, "low") : Promise.resolve(null));
    // Baustellen mit möglichen Umsetzungen (nur Konfidenz hoch); ohne Datei bleibt die Funktion ausgeblendet
    const [g, z, bs, kx, an] = await Promise.all([json(GLOSSAR_URL), json(BONN + "zeit.json", "low"),
      opt(FN.baustellen, BONN + "baustellen.json"), opt(FN.kontext, BONN + "kontext.json"), opt(FN.anliegen, BONN + "anliegen.json")]);
    index = idx;
    kontext = index && kx && kx.ortsteile ? kx : null;
    anliegen = kontext && an && an.ortsteile ? an : null;
    zeit = index ? z : null;
    bau = index && bs && bs.baustellen.length ? bs : null;
    for (const b of bau ? bau.baustellen : []) for (const c of b.kandidaten) {
      if (!bauByRef.has(c.drucksache)) bauByRef.set(c.drucksache, []);
      bauByRef.get(c.drucksache).push({ b, c });
    }
    if (g) {
      ({ ergebnisse: GLOSSAR, hinweise: NOTES, schritte: STEP_LABEL, evidenz: STATUS_TEXT, staende: STAND_TEXT = {}, arten: ARTEN = {}, kuerzel: KUERZEL = {} } = g);
      BEGRIFF = Object.fromEntries((g.begriffe || []).filter((b) => b.anker).map((b) => [b.anker, b]));
    }
    [geo.ortsteil, geo.bezirk] = await shapes;
    gebietskarte = !index && geo.ortsteil.features.length > 0 && geo.bezirk.features.length > 0;
    // Bebauungspläne der Gebietskarte: nur prüfen, ob die Datei da ist (HEAD, ohne sie zu laden)
    if (gebietskarte) planDateiDa = await fetch(GEO_LIGHT.bplan, { method: "HEAD" }).then((r) => r.ok).catch(() => false);
    initMap();
    fillAreaSelect();
    initNav();
    if (zeit) {
      tl = Timeline.create($("#timeline-wrap"), {
        onRange(a, b) { range = [a, b]; shown = LIST_STEP; render(); syncUrl(); },
        onDate(d) { tl.center(d); },
        onSite(id) { showSite(id); },
      });
    } else {
      setPanel("timeline-wrap", false);
      toggleFor("timeline-wrap").hidden = true;
    }
    applyLayout();
    MOBILE.addEventListener("change", applyLayout);
    NARROW.addEventListener("change", applyLayout);
    $("#filters").addEventListener("submit", (e) => e.preventDefault());
    $("#filters").addEventListener("input", (e) => {
      if (e.target.id === "f-text") return renderSoon();
      shown = LIST_STEP;
      if (e.target.name === "scope") { fillParties(); setScope(e.target.value); }
      render();
      syncUrl();
    });
    $("#f-area").addEventListener("change", (e) => { range = null; if (tl) tl.reset(); loadArea(e.target.value); });
    $("#papers").addEventListener("click", (e) => {
      if (e.target.closest("#more")) {
        // Fokus auf den ersten neu gezeigten Eintrag, damit Tastatur und Vorleseprogramm an der Stelle weitermachen
        const vorher = shown;
        shown += LIST_STEP; render();
        const neu = $("#papers").children[vorher];
        const ziel = neu && neu.querySelector("button, a[href]");
        if (ziel) ziel.focus();
        return;
      }
      if (e.target.closest("#reset-filters")) { resetFilters(); return; }
      const g = e.target.closest("button[data-gref]");
      if (g) { openGlobal(g.dataset.gref, g.dataset.area); return; }
      const b = e.target.closest("button[data-ref]");
      if (b) select(papers.find((p) => p.reference === b.dataset.ref));
    });
    // Vorschau in der Zeitleiste nur beim Wechsel der Vorlage (mouseover feuert für jedes Kindelement erneut)
    let hoverRef = null;
    $("#papers").addEventListener("mouseover", (e) => {
      const b = e.target.closest("button[data-ref]");
      if (!b || !tl || b.dataset.ref === hoverRef) return;
      hoverRef = b.dataset.ref;
      tl.select(papers.find((p) => p.reference === hoverRef), true);
    });
    $("#papers").addEventListener("mouseleave", () => { hoverRef = null; if (tl) tl.select(selected); });
    // Menü „Mitmachen“: Termine; Menüs „Themen“ und „Wer entscheidet“: Kennzahlen, Verfahrenswege, Prozesse
    if (zeit) $("#cta-termine").addEventListener("click", () => { setPanel("panel-termine", true); showTermine(); focusPanel("panel-termine"); });
    else $("#cta-termine").hidden = true;
    $("#cta-mitmachen").addEventListener("click", () => { closeMega(); setPanel("panel-mitmachen", true); focusPanel("panel-mitmachen"); });
    // Menü „Themen“: Kartenebene „Maßnahmen im Haushalt“ einschalten (Schalter unter „Ebenen“; Fokus danach auf ihn)
    document.querySelectorAll("[data-haushalt-ebene]").forEach((b) => b.addEventListener("click", () => {
      closeMega();
      const schalter = document.querySelector("button.map-haushalt");
      if (schalter && schalter.getAttribute("aria-pressed") !== "true") schalter.click();
      $("#announce").textContent = "Kartenebene „Maßnahmen im Haushalt“ eingeschaltet";
    }));
    document.querySelectorAll("[data-open-tab]").forEach((b) => b.addEventListener("click", () => openAuswertung(b.dataset.openTab)));
    document.querySelectorAll("[data-pz-tab]").forEach((b) => b.addEventListener("click", () => {
      closeMega();
      setPanel("panel-prozesse", true);
      openProzesse({ tab: b.dataset.pzTab }).then(() => focusPanel("panel-prozesse"));
    }));
    $("#tab-stats").addEventListener("click", () => openAuswertung("stats"));
    $("#tab-wege").addEventListener("click", () => openAuswertung("wege"));
    $("#panel-auswertung .tabs").addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") { e.preventDefault(); openAuswertung($("#tab-stats").getAttribute("aria-selected") === "true" ? "wege" : "stats", true); }
    });
    initSearchBar();
    document.querySelectorAll('.toggle[data-panel="panel-assistent"]').forEach((b) => {
      b.addEventListener("pointerenter", loadChat, { once: true });
      b.addEventListener("focus", loadChat, { once: true });
    });
    $("#f-theme").innerHTML = '<option value="">alle</option>' + Object.entries(THEMES).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("");
    if (index) $("#scope").hidden = false;
    const params = new URLSearchParams(location.search);
    // fehlerhafte Kodierung im Anker (abgeschnittener Link) darf den Start nicht verhindern (Code-Prüfung 23.10.2026)
    let ref = "";
    try { ref = decodeURIComponent(location.hash.slice(1)); } catch (e) { ref = ""; }
    if (Object.hasOwn(THEMES, params.get("thema") || "")) $("#f-theme").value = params.get("thema");
    if (index && params.get("suche") === STADT) document.querySelector(`input[name="scope"][value="${STADT}"]`).checked = true;
    if (params.get("partei")) await loadSearch();
    await loadArea(params.get("gebiet") || DEFAULT_AREA, true);
    if (params.get("partei")) { fillParties(); $("#f-party").value = params.get("partei"); render(); }
    const von = params.get("von"), bis = params.get("bis");
    // Startzustand: nur „Los geht's“; Liste und Zeitleiste öffnen sich, wenn der Link Filter oder einen Zeitraum enthält
    if (["thema", "partei", "suche"].some((k) => params.get(k))) setPanel("panel-list", true);
    if (tl && ISO_DAY.test(von || "") && ISO_DAY.test(bis || "") && !Number.isNaN(Date.parse(von)) && !Number.isNaN(Date.parse(bis))) {
      setPanel("timeline-wrap", true);
      tl.setState({ von, bis, zoom: params.get("zoom"), achse: params.get("achse") });
      const st = tl.getState();   // die Zeitleiste ordnet vertauschte Daten; Liste und Zeitleiste zeigen dasselbe
      range = [st.von, st.bis];
      render();
    }
    if (planOn) drawAllPlans();
    if (bauOn) drawSites();
    if (hhOn) drawHaushalt();
    if (kxOn.size) drawKx();
    const initial = papers.find((p) => p.reference === ref);
    if (initial) select(initial);
    else if (params.get("plan")) await showPlan(params.get("plan"));
    else if (params.get("baustelle") && bau && bau.baustellen.some((b) => b.id === params.get("baustelle"))) showSite(params.get("baustelle"));
    else showIntro();
    // Direktlinks nur bei freigegebenem Zusatzthema (Abweichung von ratsatlas-koeln, dort ohne Bedingung)
    if (params.get("mitmachen") === "1" && FN.mitmachen) {
      setPanel("panel-mitmachen", true);
      await openMitmachen({ bezirk: params.get("bezirk") || areaBezirk() || "Bonn" });
    }
    if (["verfahren", "gremien", "aemter"].includes(params.get("prozesse")) && FN.soll) {
      setPanel("panel-prozesse", true);
      await openProzesse({ tab: params.get("prozesse"), view: params.get("ansicht") === "liste" ? "liste" : "schaubild",
        verfahren: params.get("verfahren"), gremium: params.get("gremium"), amt: params.get("amt") });
    }
    syncUrl();
  }
  // Beispielgebiet der Tour aus den Daten (kein fest eingetragener Name): Quartier mit den meisten Vorlagen, bei
  // Gleichstand alphabetisch; null ohne index.json oder ohne Quartier mit Vorlagen
  const beispielGebiet = () => {
    const kandidaten = index ? index.ortsteile.filter((o) => (o.count || 0) > 0) : [];
    return kandidaten.sort((a, b) => b.count - a.count || String(a.name).localeCompare(String(b.name), "de"))[0] || null;
  };
  // Schnittstelle für den Ratsassistenten (site/chat/ui.js): Vorlage öffnen, Kontext der Karte
  window.risKarte = {
    async open(ref) {
      const s = await loadSearch();
      const row = s && s.rows.find((r) => r[0] === ref);
      const key = row && s.areas[row[5]] ? s.areas[row[5]].key : null;
      if (!key) return false;
      await openGlobal(ref, key);
      return selected?.reference === ref;
    },
    context() {
      return { gebiet: area ? area.name : null, von: range ? range[0] : null, bis: range ? range[1] : null };
    },
    // für die Tour (site/tour.js): Flächen und Menüs öffnen, ein Beispiel zeigen, Lage des Gebiets auf der Karte
    ui: {
      panel(id, open) { if (!toggleFor(id) || !toggleFor(id).hidden) setPanel(id, open); },
      mapMenu(open) { const b = document.querySelector(".map-menu"); if (b && (b.getAttribute("aria-expanded") === "true") !== open) b.click(); },
      menu(id) { if (id) openMega(id); else closeMega(); },
      nav(open) { if (MOBILE.matches || !open) setNav(open); },
      // Zusatzthema freigegeben (config.ZUSATZTHEMEN über index.json); die Tour beschreibt sonst nur den Kern
      funktion(name) { return Boolean(FN[name]); },
      // sichtbarer Knopf, der zum Auslöser führt (Fokus nach dem Ende der Tour)
      ausloeser,
      // Beispielgebiet der Tour: Bonn lud fest „bonn-zentrum“, Köln fest „altstadt-nord“. Für Wuppertal kein fester
      // Name, solange die Quartiersnamen nicht gemessen sind (TODO Messstufe G): in der Startansicht wird zur Laufzeit
      // das Quartier mit den meisten Vorlagen aus index.json geladen (beispielGebiet). Ohne index.json oder ohne
      // Vorlagen bleibt die Tour in der Startansicht; der Schritt „Der Vorgang“ entfällt dann (requires).
      prefetch() {
        const o = area && area.kind === STADT && beispielGebiet();
        if (o) fetch(`${BONN}ortsteile/${o.slug}.json`).catch(() => {});
      },
      async example() {
        if (selected) return true;
        if (area.kind === STADT) {
          const o = beispielGebiet();
          if (!o) return false;
          await loadArea(`ortsteil:${o.slug}`, true);
        }
        const list = filtered();
        // jüngste entschiedene Vorlage mit Ort auf der Karte, Entscheidung und Folgevorlage (selbst keine Folgevorlage)
        // Bonner Annahme: Folgevorlagen tragen einen Zusatz an der Nummer („261088-01“); in Wuppertal tragen sie meist
        // einen Zusatz mit „-“ („VO/NNNN/JJ/1-A“, Messstufe 5, pipeline/referenz.py), ohne „-“ nur wenige („…/Neuf.“)
        const has = (x, typ) => x.steps.some((s) => s.typ === typ);
        const p = list.filter((x) => x.stand === "entschieden" && !x.reference.includes("-") && has(x, "entscheidung") && has(x, "folgevorlage")
          && (markers.get(x.reference) || []).length).sort((a, b) => String(b.date).localeCompare(String(a.date)))[0] || list[0];
        if (p) select(p);
        return Boolean(p);
      },
      areaRect() {
        const b = grenzen(outline);
        if (!b) return null;
        const r = map.getContainer().getBoundingClientRect();
        const nw = map.latLngToContainerPoint(b.getNorthWest()), se = map.latLngToContainerPoint(b.getSouthEast());
        return { left: r.left + nw.x, top: r.top + nw.y, right: r.left + se.x, bottom: r.top + se.y };
      },
    },
  };

  start().catch((err) => { $("#detail").innerHTML = `<p>Die Daten konnten nicht geladen werden (${esc(err.message)}).</p>`; });
})();
