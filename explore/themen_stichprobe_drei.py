"""Dritte Stichprobe für die zehn Wuppertaler Themenseiten, zur Prüfung von Hand durch den Auftraggeber.

Hintergrund (CLAUDE.md 9, 02.12.2026 und 05.12.2026; inventur/BERICHT_themen_phase1.md): Die zweite Stichprobe
(261 Vorlagen) wurde mit Vorschlägen von Claude als Urteil ausgewertet, danach änderten Korrekturen die Themen von
123 Vorlagen. Diese Stichprobe misst den Stand nach den Korrekturen an Vorlagen, die in keinem früheren Prüfbogen
standen; die Urteile trifft der Auftraggeber, die Vorschläge von Claude stehen in eigenen Spalten.

Anders als die ersten beiden Runden wird nicht je Strang gezogen, sondern je Seite einfach zufällig aus allen
zugeordneten Vorlagen (Anteil der Stränge wie auf der Seite), damit die Präzision die Seite so misst, wie man sie liest.
Dazu je Seite eine Gegenprobe aus nicht zugeordneten Vorlagen mit passenden Wörtern im Titel (eine je Verfahren).
Eine Vorlage erscheint höchstens einmal im ganzen Bogen.

Ohne Netz: liest nur die lokale Datenbank (`config.DB`, nach `python3 -m pipeline build` mit
`RATSATLAS_THEMEN_WUPPERTAL=ja`) und die früheren Prüfbögen in inventur/ (nur die Drucksachennummern).

Aufruf: `RATSATLAS_THEMEN_WUPPERTAL=ja python3 explore/themen_stichprobe_drei.py [--seed 20261205]`

Schreibt inventur/themen_pruefbogen_3.tsv; eine vorhandene Datei bleibt unverändert. Nur Metadaten der Schnittstelle
(Titel mit der Maske für Hausnummern), keine Texte aus Dokumenten, keine Namen von Personen.
"""
import argparse
import csv
import random
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import config, dossier, maske, topics  # noqa: E402
from pipeline.themenseiten import WUPPERTAL  # noqa: E402

sys.path.insert(0, str(ROOT / "explore"))
from themen_stichprobe_zwei import schon_geprueft  # noqa: E402

INVENTUR = ROOT / "inventur"
AUSGABE = INVENTUR / "themen_pruefbogen_3.tsv"
JE_SEITE = 10
GEGENPROBE = 2
KOPF = ["nr", "thema", "drucksache", "datum", "vorlagenart", "titel", "link", "strang (laut Regel)", "grund",
        "urteil (passend/teilweise/unpassend; bei „nicht zugeordnet“: fehlt/richtig ausgelassen)",
        "richtiger strang (falls abweichend)", "anmerkung", "vorschlag_urteil", "vorschlag_richtig",
        "vorschlag_begruendung"]


def ziehen(seiten, ohne, seed, je_seite=JE_SEITE, gegen=GEGENPROBE):
    """seiten: Liste (titel, zugeordnet, kandidaten). zugeordnet: Zeilen [ref, datum, art, titel, link, strang, grund];
    kandidaten: nicht zugeordnete Zeilen [ref, datum, art, titel, link, grund]. Gibt Zeilen [thema, *zeile] zurück,
    ohne Vorlagen aus `ohne` und ohne Doppelte im Bogen."""
    rnd = random.Random(seed)
    gezogen, rows = set(ohne), []
    for titel, zugeordnet, kandidaten in seiten:
        pool = sorted({z[0]: z for z in zugeordnet if z[0] not in gezogen}.values())
        for z in rnd.sample(pool, min(je_seite, len(pool))):
            gezogen.add(z[0])
            rows.append([titel, *z])
        je_verfahren = {}  # eine Vorlage je Verfahren (Stammnummer), damit die Gegenprobe breiter streut
        for k in sorted(kandidaten):
            if k[0] not in gezogen:
                je_verfahren.setdefault(dossier._stamm(k[0]), k)
        for k in rnd.sample(sorted(je_verfahren.values()), min(gegen, len(je_verfahren))):
            gezogen.add(k[0])
            rows.append([titel, *k[:5], "nicht zugeordnet", k[5]])
    return rows


def seite(t, db, m):
    d = dossier.entwurf(t)
    zugeordnet = [[r["reference"], r["date"], r["paper_type"], r["name"], r["web"] or "", s["titel"], r["grund"]]
                  for s in d["straenge"] for r in s["vorlagen"]]
    drin = {z[0] for z in zugeordnet}
    kandidaten = []
    if t.kandidat:
        for ref, datum, art, name, web in db.execute(
                "SELECT reference, date, paper_type, name, web FROM paper WHERE date >= ? ORDER BY reference",
                (t.seit,)):
            name = name or ""
            if ref in drin or not t.kandidat.search(name) or (t.ausschluss and t.ausschluss.search(name)):
                continue
            grund = f"Titel: „{dossier._wort(t.kandidat.search(name))}“ (Gegenprobe)"
            kandidaten.append([ref, datum, art, m(name, ref), web or "", grund])
    return t.titel, zugeordnet, kandidaten


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261205)
    a = ap.parse_args()
    if not topics.WUPPERTAL:
        sys.exit("RATSATLAS_THEMEN_WUPPERTAL=ja fehlt: die Seiten nutzen die Wuppertaler Themenzuordnung")
    if AUSGABE.exists():
        print(f"Stichprobe vorhanden, unverändert: {AUSGABE}")
        return
    ohne = schon_geprueft()
    print(f"{len(ohne)} Vorlagen aus früheren Prüfbögen ausgenommen")
    db = sqlite3.connect(config.DB)
    m = maske.aus_db(db)
    seiten = [seite(t, db, m) for t in WUPPERTAL]
    db.close()
    rows = ziehen(seiten, ohne, a.seed)
    with AUSGABE.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(KOPF)
        for i, r in enumerate(rows, 1):
            w.writerow([i, *r, "", "", "", "", "", ""])
    for titel, zugeordnet, kandidaten in seiten:
        n = sum(1 for r in rows if r[0] == titel)
        print(f"{titel}: {len(zugeordnet)} zugeordnet, {len(kandidaten)} Kandidaten der Gegenprobe, {n} gezogen")
    print(f"{len(rows)} Vorlagen → {AUSGABE}")


if __name__ == "__main__":
    main()
