"""Prüfbogen und Messung der Wuppertaler Themenzuordnung (pipeline/topics.py, pipeline/themen_wuppertal.tsv).

Entscheidung 30.11.2026 (CLAUDE.md 9): Grundzuordnung „Vorlage → Thema“ mit Prüfung von Hand an 50 zufällig gezogenen
Vorlagen. Ohne Netz: liest nur die lokale Datenbank (`config.DB`, nach `python3 -m pipeline build`).

Aufruf: `python3 explore/themen_pruefbogen.py [--n 50] [--seed 20261201]`

Startwerte: 20261130 war die Entwicklungsstichprobe (von Claude gesichtet, danach Stichwörter für „Tempo-30“, P+R,
„autofrei“, „Autobahn“ berichtigt); 20261201 ist die davon unabhängige Stichprobe für die Prüfung von Hand.

Schreibt
- inventur/themen_pruefbogen.tsv: je gezogener Vorlage Nummer, Titel, Vorlagenart, Federführung, beratende Gremien,
  zugeordnete Themen mit Methode und Beleg, dazu leere Spalten für das Urteil von Hand
  (`urteil`: richtig / teilweise / falsch; `fehlt`: Thema, das fehlt; `bemerkung`);
- inventur/themen_messung.tsv: Zahl der Vorlagen je Thema, je Methode und nach Zahl der Themen, bisher (ohne Schalter)
  und mit der Wuppertaler Zuordnung.
Nur Metadaten der Schnittstelle (Titel mit derselben Maske für Hausnummern wie auf der Seite, Nummer, Art, Stellen,
Gremien); keine Texte aus Dokumenten, keine Namen von
Personen.
"""
import argparse
import collections
import csv
import random
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import config, maske, topics  # noqa: E402

PRUEFBOGEN = ROOT / "inventur" / "themen_pruefbogen.tsv"
MESSUNG = ROOT / "inventur" / "themen_messung.tsv"
SPALTEN = ["nr", "vorlage", "datum", "titel", "vorlagenart", "federfuehrung", "gremien", "themen", "urteil", "fehlt",
           "bemerkung"]


def vorlagen(db):
    """Je Vorlage die Angaben, die topics.themes liest, wie im Export (pipeline/export.py)."""
    db.row_factory = sqlite3.Row
    papers = {r["id"]: dict(r) for r in db.execute(
        "SELECT p.id, p.name, p.reference, p.date, p.paper_type FROM paper p")}
    resp = collections.defaultdict(list)
    for r in db.execute("SELECT r.paper_id, o.label, o.name FROM paper_responsibility r "
                        "JOIN organization o ON o.id = r.organization_id"):
        resp[r["paper_id"]].append({"label": r["label"], "name": r["name"]})
    proc = collections.defaultdict(list)
    for r in db.execute("SELECT c.paper_id, g.name AS gremium FROM consultation c "
                        "LEFT JOIN organization g ON g.id = c.organization_id ORDER BY c.paper_id, c.position"):
        proc[r["paper_id"]].append({"gremium": r["gremium"]})
    for pid, p in papers.items():
        p["responsibility"], p["process"] = resp[pid], proc[pid]
        p["themes"] = topics.themes(p)
    return papers


def _themen_text(themes):
    namen = dict(topics.THEMES)
    return "; ".join(f"{namen[t['theme']]} ({t['method']}: {t['evidence']})" for t in themes)


def _gremien(p):
    gesehen = []
    for s in p["process"]:
        if s["gremium"] and s["gremium"] not in gesehen:
            gesehen.append(s["gremium"])
    return "; ".join(gesehen)


def messung(papers):
    """Zeilen (gruppe, wert, anzahl) für themen_messung.tsv."""
    anzahl = collections.Counter(min(len(p["themes"]), 3) for p in papers.values())
    je = collections.Counter(t["theme"] for p in papers.values() for t in p["themes"])
    methode = collections.Counter(t["method"] for p in papers.values() for t in p["themes"])
    zeilen = [("vorlagen", "gesamt", len(papers))]
    zeilen += [("zahl_der_themen", {0: "0", 1: "1", 2: "2", 3: "3 und mehr"}[k], anzahl[k]) for k in range(4)]
    zeilen += [("thema", k, je[k]) for k, _ in topics.THEMES]
    zeilen += [("methode", k, methode[k]) for k in ("amt", "gremium", "stichwort")]
    return zeilen


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--nur-messung", action="store_true",
                    help="nur inventur/themen_messung.tsv neu schreiben; der geprüfte Prüfbogen bleibt (ab 01.12.2026)")
    a = ap.parse_args(argv)
    with sqlite3.connect(config.DB) as db:
        topics.WUPPERTAL = False
        bisher = messung(vorlagen(db))
        topics.WUPPERTAL = True  # Wuppertaler Tabelle und Stichwörter (Schalter config.THEMEN_WUPPERTAL)
        papers = vorlagen(db)
        db.row_factory = None
        titel_maske = maske.aus_db(db)  # Hausnummern wie auf der Seite ausblenden (pipeline/maske.py)
    if a.nur_messung:
        with open(MESSUNG, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(["gruppe", "wert", "bisher", "wuppertal"])
            w.writerows([g, wert, b, n] for (g, wert, b), (_, _, n) in zip(bisher, messung(papers)))
        print(f"Messung → {MESSUNG}")
        return
    ids = sorted(papers)
    auswahl = random.Random(a.seed).sample(ids, min(a.n, len(ids)))
    with open(PRUEFBOGEN, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(SPALTEN)
        for i, pid in enumerate(sorted(auswahl, key=lambda k: (papers[k]["date"] or "", papers[k]["reference"] or "")), 1):
            p = papers[pid]
            ff = "; ".join(r["name"] or r["label"] or "" for r in p["responsibility"])
            w.writerow([i, p["reference"], p["date"], titel_maske(p["name"] or "", p["reference"]), p["paper_type"], ff, _gremien(p),
                        _themen_text(p["themes"]) or "–", "", "", ""])
    with open(MESSUNG, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["gruppe", "wert", "bisher", "wuppertal"])
        w.writerows([g, wert, b, n] for (g, wert, b), (_, _, n) in zip(bisher, messung(papers)))
    print(f"Prüfbogen: {len(auswahl)} Vorlagen → {PRUEFBOGEN}; Messung → {MESSUNG}")


if __name__ == "__main__":
    main()
