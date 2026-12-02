"""Zweite, unabhängige Stichprobe für die zehn Wuppertaler Themenseiten (pipeline/themenseiten/*_wuppertal.py).

Hintergrund (CLAUDE.md 9, 01.12.2026; inventur/BERICHT_themen_phase1.md, „Freigabe und Grenzen“): Die Korrekturen nach
der ersten Prüfung von Hand sind an denselben Stichproben entwickelt worden; eine neue, unabhängige Stichprobe stand aus.
Diese Stichprobe misst die Zuordnung nach den Korrekturen an Vorlagen, die in keinem früheren Prüfbogen standen.

Ohne Netz: liest nur die lokale Datenbank (`config.DB`, nach `python3 -m pipeline build` mit
`RATSATLAS_THEMEN_WUPPERTAL=ja`), dazu die früheren Prüfbögen in inventur/ (nur die Drucksachennummern).

Aufruf: `RATSATLAS_THEMEN_WUPPERTAL=ja python3 explore/themen_stichprobe_zwei.py [--seed 20261202]`

Schreibt je Seite inventur/themen_<thema>_pruefbogen_2.tsv in derselben Form wie die erste Runde (je Strang bis zu
5 Vorlagen, Gegenprobe 6), mit leeren Spalten für Vorschläge; eine vorhandene Datei bleibt unverändert. Nur Metadaten
der Schnittstelle (Titel mit der Maske für Hausnummern), keine Texte aus Dokumenten, keine Namen von Personen.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import dossier, topics  # noqa: E402
from pipeline.themenseiten import WUPPERTAL  # noqa: E402

INVENTUR = ROOT / "inventur"
VORSCHLAG = ("vorschlag_urteil", "vorschlag_richtig", "vorschlag_begruendung")


def schon_geprueft(ordner=INVENTUR):
    """Drucksachennummern aus allen früheren Prüfbögen der Themen (erste Runde und Grundzuordnung)."""
    refs = set()
    for pfad in sorted(ordner.glob("themen*_pruefbogen*.tsv")):
        with pfad.open(encoding="utf-8") as f:
            for z in csv.DictReader(f, delimiter="\t"):
                ref = z.get("drucksache") or z.get("vorlage")
                if ref:
                    refs.add(ref.strip())
    return refs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261202)
    a = ap.parse_args()
    if not topics.WUPPERTAL:
        sys.exit("RATSATLAS_THEMEN_WUPPERTAL=ja fehlt: die Seiten nutzen die Wuppertaler Themenzuordnung")
    ohne = frozenset(schon_geprueft())
    print(f"{len(ohne)} Vorlagen aus früheren Prüfbögen ausgenommen")
    for t in WUPPERTAL:
        dossier.stichprobe(t, out=INVENTUR / f"themen_{t.key}_pruefbogen_2.tsv", seed=a.seed, ohne_refs=ohne,
                           d=dossier.entwurf(t), spalten_zusatz=VORSCHLAG)


if __name__ == "__main__":
    main()
