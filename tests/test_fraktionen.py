"""Einheitliche Fraktionsliste (pipeline/fraktionen_wuppertal.tsv, Entscheidung 30.11.2026, CLAUDE.md 9). Annahmen und
die Wuppertaler Titelmuster wirken erst mit config.FRAKTIONEN_WUPPERTAL; ohne Schalter bleibt alles wie bisher."""
import csv
import importlib

import pytest

from pipeline import actors, config, vorlagenart

ARTEN = {"fraktion", "gruppe", "einzelmandat"}


def _neu_laden(monkeypatch, an):
    monkeypatch.setattr(config, "FRAKTIONEN_WUPPERTAL", an)
    importlib.reload(vorlagenart)
    importlib.reload(actors)


@pytest.fixture
def schalter(monkeypatch):
    yield lambda an: _neu_laden(monkeypatch, an)
    monkeypatch.undo()
    importlib.reload(vorlagenart)
    importlib.reload(actors)


def test_tabelle_gueltig():
    with open(vorlagenart.TABELLE, encoding="utf-8", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter="\t"))
    assert len({z["schreibweise"] for z in zeilen}) == len(zeilen)
    for z in zeilen:
        assert z["name"] and z["langname"] and z["beleg"], z
        assert z["art"] in ARTEN and z["annahme"] in ("ja", "nein"), z
        assert int(z["vorlagen"]) > 0
        # Beleg ist eine Vorlagenart, deren Zerlegung die Schreibweise liefert
        teile = vorlagenart.einreichende_liste(vorlagenart.zerlege(z["beleg"])["einreichende"])
        assert z["schreibweise"] in teile, z


def test_ohne_schalter_wie_bisher(schalter):
    schalter(False)
    assert vorlagenart.anzeigename("Gr") == "Gr"
    assert vorlagenart.anzeigename("FW") == "FW"
    assert vorlagenart.anzeigename("B90/Gr") == "Grüne"
    assert "BSW" not in [n for n, _, _ in actors.PARTIES]


def test_mit_schalter(schalter):
    schalter(True)
    assert vorlagenart.anzeigename("Gr") == "Grüne"
    assert vorlagenart.anzeigename("FW") == "Freie Wähler"
    assert vorlagenart.anzeigename("FDP") == "FDP" and vorlagenart.anzeigename("FDP / WfW") == "FDP / WfW"
    p = {"paperType": "Gemeinsamer Antrag Rat", "date": "2026-03-01",
         "name": "Testvorlage - Antrag der Fraktionen von SPD, CDU, BÜNDNIS 90/DIE GRÜNEN und FDP"}
    namen = sorted(r["actor"] for r in actors.originators(p, []))
    assert namen == ["CDU", "FDP", "Grüne", "SPD"]
    p["name"] = "Testvorlage - Gemeinsame Große Anfrage des BSW, B90/G und Die Linke"
    p["paperType"] = "Gemeinsame große Anfrage"
    assert sorted(r["actor"] for r in actors.originators(p, [])) == ["BSW", "Die Linke", "Grüne"]
