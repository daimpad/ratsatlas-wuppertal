"""Beschlussergebnisse aller abgerufenen Tagesordnungspunkte (Feld `agendaItem.result`) zählen.

Entscheidung 01.12.2026 (CLAUDE.md 9, Sonderfälle): Die Stände kannten nur Bonner und Kölner Wortlaute; das Glossar
erklärt bisher nur die vier Ergebnisse aus Messstufe 4 (63 TOPs, 12.11.2026). Diese Zählung erweitert die Grundlage auf
alle Tagesordnungspunkte des Abrufs. Ohne Netz: liest nur die lokalen Rohdaten (`data/raw/meetings_roh.jsonl`,
`data/raw/STAND.json` aus `python3 -m pipeline fetch`).

Aufruf: `python3 explore/top_ergebnisse.py`

Schreibt explore/ergebnisse/top_ergebnisse_ab2020.tsv: je Wert von `result` die Zahl der Tagesordnungspunkte, dazu
Kennzahlen (TOPs insgesamt, TOPs mit result, Sitzungen, Zeitraum, Abrufdatum). Nur Ergebniswörter, keine Titel, keine
Namen von Personen.
"""
import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ZIEL = ROOT / "explore" / "ergebnisse" / "top_ergebnisse_ab2020.tsv"


def zaehlen(zeilen):
    """Zählung aus Sitzungen im Rohformat der Schnittstelle (je Zeile ein Objekt `Meeting` mit `agendaItem`)."""
    ergebnisse, tops, mit_tops, starts = collections.Counter(), 0, 0, []
    sitzungen = 0
    for m in zeilen:
        sitzungen += 1
        items = m.get("agendaItem") or []
        if items:
            mit_tops += 1
            if m.get("start"):
                starts.append(m["start"][:10])
        for a in items:
            tops += 1
            if a.get("result"):
                ergebnisse[a["result"]] += 1
    return {"ergebnisse": ergebnisse, "tops": tops, "tops_mit_result": sum(ergebnisse.values()),
            "sitzungen": sitzungen, "sitzungen_mit_tops": mit_tops,
            "von": min(starts) if starts else "", "bis": max(starts) if starts else ""}


def main():
    pfad = RAW / "meetings_roh.jsonl"
    if not pfad.exists():
        sys.exit(f"{pfad} fehlt: erst `python3 -m pipeline fetch` (lokale Rohdaten)")
    with open(pfad, encoding="utf-8") as f:
        z = zaehlen(json.loads(l) for l in f if l.strip())
    abruf = json.loads((RAW / "STAND.json").read_text(encoding="utf-8")).get("meetings", "")[:10]
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    with open(ZIEL, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["result", "anzahl"])
        w.writerow(["(leer)", z["tops"] - z["tops_mit_result"]])
        for wert, n in sorted(z["ergebnisse"].items(), key=lambda x: (-x[1], x[0])):
            w.writerow([wert, n])
        w.writerow(["TOPs mit result", z["tops_mit_result"]])
        w.writerow(["TOPs insgesamt", z["tops"]])
        w.writerow(["Sitzungen insgesamt", z["sitzungen"]])
        w.writerow(["Sitzungen mit TOPs", z["sitzungen_mit_tops"]])
        w.writerow(["Sitzungen von", z["von"]])
        w.writerow(["Sitzungen bis", z["bis"]])
        w.writerow(["abgerufen am", abruf])
    print(f"{z['tops_mit_result']} von {z['tops']} TOPs mit Ergebnis, {len(z['ergebnisse'])} Werte → {ZIEL}")


if __name__ == "__main__":
    main()
