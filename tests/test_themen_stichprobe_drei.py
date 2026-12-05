"""Dritte Stichprobe der Themenseiten (explore/themen_stichprobe_drei.py): Ziehung ohne Netz. Erfundene Werte."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "explore"))
import themen_stichprobe_drei as s3  # noqa: E402


def _z(ref, strang="A"):
    return [ref, "2026-11-01", "Antrag", f"Titel {ref}", "", strang, "Grund"]


def _k(ref):
    return [ref, "2026-11-01", "Antrag", f"Titel {ref}", "", "Titel: „x“ (Gegenprobe)"]


def test_umfang_ausschluss_und_keine_doppelten():
    seite_a = ("Seite A", [_z(f"VO/{i:04d}/26") for i in range(30)], [_k("VO/0900/26"), _k("VO/0901/26")])
    # Seite B teilt Vorlagen mit Seite A; doppelt gezogene Vorlagen sind ausgeschlossen
    seite_b = ("Seite B", [_z(f"VO/{i:04d}/26", "B") for i in range(20, 40)], [_k("VO/0900/26"), _k("VO/0950/26")])
    rows = s3.ziehen([seite_a, seite_b], {"VO/0000/26", "VO/0001/26"}, seed=1, je_seite=10, gegen=2)
    refs = [r[1] for r in rows]
    assert len(refs) == len(set(refs))
    assert not {"VO/0000/26", "VO/0001/26"} & set(refs)
    assert sum(1 for r in rows if r[0] == "Seite A" and r[6] != "nicht zugeordnet") == 10
    assert sum(1 for r in rows if r[0] == "Seite B" and r[6] == "nicht zugeordnet") >= 1


def test_gegenprobe_eine_je_verfahren():
    seite = ("Seite", [], [_k("VO/0100/26"), _k("VO/0100/26-1"), _k("VO/0100/26 Neuf.")])
    rows = s3.ziehen([seite], set(), seed=3, je_seite=10, gegen=2)
    assert len(rows) == 1 and rows[0][6] == "nicht zugeordnet"


def test_wiederholbar():
    seite = ("Seite", [_z(f"VO/{i:04d}/26") for i in range(50)], [])
    assert s3.ziehen([seite], set(), seed=7) == s3.ziehen([seite], set(), seed=7)
