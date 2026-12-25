# Checkliste Veröffentlichung (für den Auftraggeber)

Stand 25.12.2026. Zugangsdaten zu Netcup und Plesk bleiben beim Auftraggeber und gehören nicht ins Repository (CLAUDE.md 6). Plesk darf nie den Branch `main` ausliefern, sonst ist der ganze Quellcode unter der Domain abrufbar.

Veröffentlicht wurde zunächst die Anwendung ohne Daten (10.11.2026), dann die Gebietskarte (17.11.2026); seit 19.11.2026 zeigt die Seite die Ratsdaten, seit 05.12.2026 ist sie indexiert. `.github/workflows/pages.yml` läuft nachts mit Abruf der Ratsdaten sowie bei jedem Push auf `main` und auf Knopfdruck ohne Abruf, und zwar nur für `main` (auf anderen Branches gestartet, bleibt jeder Job aus).

## A. GitHub (einmalig)

1. **GitHub Pages** – Repository → Settings → Pages → Source: „GitHub Actions“.
2. **Variable** (optional, ist Vorgabe) – Settings → Secrets and variables → Actions → Variables: `SITE_URL` = `https://wuppertal.ratsatlas.de/`. Für den nächtlichen Abruf zusätzlich `RATSATLAS_STADT_INFORMIERT` = `ja` und bei Bedarf `RATSATLAS_KONTAKT`; `RATSATLAS_VOLLABRUF` = `ja` nur für eine Nacht setzen und danach löschen.
3. **Benachrichtigung** – Profil → Settings → Notifications → Actions: „Notify on failed workflows“.
4. **Erster Lauf** – Actions → „Seite veröffentlichen“ → „Run workflow“. Danach gibt es den Branch `deploy` (nur die fertige Seite mit `.htaccess`). Ist Pages noch nicht eingerichtet, scheitert nur der Job `pages`; der Branch `deploy` entsteht trotzdem.

## B. Netcup / Plesk

1. **Domain** – Subdomain `wuppertal.ratsatlas.de` anlegen; DNS (A/AAAA) auf das Webhosting zeigen lassen.
2. **TLS** – SSL/TLS-Zertifikate → Let's Encrypt für `wuppertal.ratsatlas.de`; „HTTP auf HTTPS umleiten“ einschalten.
3. **Git** – Websites & Domains → Git → Repository hinzufügen:
   - Remote-Repository: `https://github.com/daimpad/ratsatlas-wuppertal.git`, Branch `deploy`
   - Bereitstellungsmodus: automatisch; Zielverzeichnis: Dokumentstamm (`httpdocs`)
   - keine zusätzlichen Bereitstellungsaktionen (die Seite ist fertig gebaut)
4. **Webhook** – die von Plesk angezeigte Webhook-Adresse in GitHub eintragen: Repository → Settings → Webhooks → Add webhook, Content type `application/json`, Ereignis „Just the push event“.
5. **Apache und `.htaccess`** – Der Branch enthält `.htaccess` (Komprimierung, Zwischenspeicher, Sicherheitskopfzeilen, CORS für Feeds und JSON; ohne Daten zusätzlich `X-Robots-Tag: noindex`). nginx liefert statische Dateien sonst an Apache vorbei aus, ohne diese Kopfzeilen. Deshalb unter „Apache & nginx-Einstellungen“ die „Intelligente Verarbeitung statischer Dateien“ ausschalten (in Bonn so erprobt; zusätzliche nginx-Anweisungen bietet das Netcup-Paket dort nicht).
6. **Hinweis** – `deploy` wird bei jeder Änderung der Seite ohne Historie neu geschrieben (ein Commit, Force-Push). Plesk muss den Branch dann neu holen; Prüfung in C.6.

## C. Nach der ersten Veröffentlichung

1. Die Startseite zeigt die Ratsdaten (ohne Daten: „Daten nicht verfügbar“).
2. Der Quelltext enthält `<link rel="canonical" href="https://wuppertal.ratsatlas.de/">`; `<meta name="robots" content="noindex">` nur ohne Daten und ohne Gebietskarte (seit 17.11.2026 nicht mehr).
3. `curl -sI https://wuppertal.ratsatlas.de/` zeigt `X-Content-Type-Options: nosniff`, `Strict-Transport-Security` und `Permissions-Policy` (Kamera, Mikrofon, Standort, Zahlung, USB und Topics-API abgeschaltet; Begründung in `deploy/htaccess`).
4. `/CLAUDE.md`, `/pipeline/` und `/.git/` liefern 404.
5. Die Ausweichadresse https://daimpad.github.io/ratsatlas-wuppertal/ zeigt dieselbe Seite mit Canonical auf die Hauptadresse. Ihre 404-Seite verweist bewusst auf die Hauptadresse (Favicon, Startseite, Datenschutz); vor B ins Leere.
6. **Erledigt am 10.11.2026:** Nach einem zweiten Lauf mit geänderter Seite zeigt Plesk unter Git den neuen Commit. Übernimmt Plesk ihn künftig nicht (Fehlermeldung, alter Stand), bitte „Pull Updates“ versuchen und Bescheid geben; die Live-Prüfung (8.) meldet das als abweichenden Stand.
7. Datenschutzerklärung und Impressum für die Hauptadresse prüfen (`site/datenschutz.html`). Eigene graue Kartenkacheln (Entscheidung 17.11.2026): Der Workflow `kacheln.yml` legt sie im Branch `kacheln` ab, `pages.yml` übernimmt sie nach `kacheln/` in den Branch `deploy`. Mit Kacheln lädt die graue Karte nichts von tile.openstreetmap.org, nur die farbige; die Datenschutzerklärung sagt das dann so. Prüfen nach dem ersten Lauf: `curl -sI https://wuppertal.ratsatlas.de/kacheln/stand.json` liefert 200.
8. **Live-Prüfung läuft automatisch** (`.github/workflows/live.yml`, Logik in `tools/live_pruefen.py`): nach jeder erfolgreichen Veröffentlichung auf `main` (nach 3 Minuten Wartezeit für Plesk; stimmt der Stand dann noch nicht, bis zu viermal im Abstand von 60 s erneut), täglich um 9:47 UTC und auf Knopfdruck (Actions → „Live-Prüfung“ → „Run workflow“). Geprüft werden an der Hauptadresse Status und Titel, `noindex` in HTML und `X-Robots-Tag`, solange weder Daten noch Gebietskarte vorliegen (mit Gebietskarte: kein `noindex`), Canonical, die Sicherheitskopfzeilen auf `/` und `app.js` (`Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, `Strict-Transport-Security`, `Permissions-Policy`), die Umleitung von http auf https, die eigene 404-Seite, 404 für `/CLAUDE.md`, `/site/app.js`, `/explore/STUFEN.md`, `/pipeline/` und `/.git/HEAD`, das Zertifikat (mindestens 14 Tage gültig) und der Stand (`version.txt` = Kopf des Branches `deploy`, Soll über die GitHub-API mit dem Token des Laufs, nur Leserecht); an der Ausweichadresse Status, Titel und Canonical. Ein Fehler lässt den Lauf scheitern; GitHub benachrichtigt dann wie unter A.3. Vorübergehende Antworten 429 und 5xx werden wiederholt. Lokal: `python3 tools/live_pruefen.py` (hinter einem Proxy ist das Zertifikat nicht prüfbar und wird nur als Hinweis gemeldet; im Workflow ist ein gesetzter Proxy ein Fehler).
9. **Linkprüfung** (`.github/workflows/links.yml`, Logik in `tools/links_pruefen.py`): monatlich am 3. um 8:23 UTC und auf Knopfdruck (Actions → „Linkprüfung“). Baut die Seite und prüft jeden Verweis (Dateien und Anker; Ziele, die erst mit Daten entstehen, als „erst mit Daten“) sowie die externen Links (HEAD, je Host höchstens eine Anfrage alle 2 s). Links auf Server der Stadt werden nie angefragt, sondern als „nicht geprüft“ ausgewiesen. Ergebnis als `links.tsv` im Artefakt „links“ (14 Tage); ein kaputter Verweis lässt den Lauf scheitern, „unklar“ (z. B. 403 für automatische Abrufe) nicht. Lokal: `python3 tools/seite_bauen.py _site && python3 tools/links_pruefen.py _site --extern`.

## D. Bedingungen für die Veröffentlichung der Ratsdaten

Aus der Prüfung der Datenschutzerklärung und der Quellenhinweise vom 11.11.2026.

1. **§ 24 GO NRW:** Erfüllt. Wuppertal hat dafür keine eigene Vorlagenart; maßgeblich ist der Titel (`EINWOHNER_TITEL` in `pipeline/maske.py`, CLAUDE.md 9, 15.11.2026), dazu die Ressorts 103, 105 und 106 (`AMT_PRIVAT`). Geprüft am 25.12.2026 am veröffentlichten Datenpaket: 417 Vorlagen mit Hinweis im Titel, keine mit Adresspunkt oder Vorgangsseite, keine Hausnummer im Titel gefunden (Suche nach Straßennamen mit Nummer). Die mit ihnen verbundenen Vorlagen waren nicht Teil dieser Prüfung, nur der Tests.
2. **Datenpaket:** Erledigt (23.11.2026): `pipeline/paket.py` (Schritt `package` in `pages.yml`) legt `ratsatlas-wuppertal-export.zip` nach `data/export/`; es kommt mit der Seite in den Branch `deploy` und auf GitHub Pages und wird von der Hauptadresse geladen (`config.PAKET_URL`). Weil der Browser es vom Server dieser Seite lädt, bleibt die Datenschutzerklärung unverändert. Die Beschreibung im Paket (`LIESMICH.txt`) nennt beide Namensnennungen und die ausstehende Lizenz der Ratsdaten.
3. **Zeitplan:** `pipeline/rssseite.py` nennt den nächtlichen Lauf (`LAUF`, `AKTUALISIERUNG`). Die DCAT-Beschreibung (`pipeline/publish.py`, `dct:accrualPeriodicity`) steht auf „IRREG“, solange der automatische Abruf unterbrochen ist.
