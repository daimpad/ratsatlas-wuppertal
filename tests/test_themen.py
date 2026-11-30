"""Themenzuordnung (pipeline/topics.py) für Wuppertal.

Entscheidungen 30.11.2026 (CLAUDE.md 9): Die Bonner Ämtertabelle ist abgeschaltet, weil sie die ersten zwei Ziffern
Wuppertaler Bezeichnungen als Bonner Amtsnummern las. Ämter und Gremien werden über die Tabelle
pipeline/themen_wuppertal.tsv zugeordnet, je Eintrag mit Begründung."""
import csv
from pathlib import Path

import pytest

from pipeline import topics

ROOT = Path(__file__).resolve().parents[1]


def _zeilen():
    with open(topics.TABELLE, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def test_tabelle_vollstaendig_und_gueltig():
    zeilen = _zeilen()
    themen = {k for k, _ in topics.THEMES}
    for z in zeilen:
        assert z["art"] in ("amt", "gremium"), z
        assert z["thema"] == "" or z["thema"] in themen, z
        assert z["grund"].strip(), z
        assert z["annahme"] in ("ja", "nein"), z
    namen = [(z["art"], z["name"]) for z in zeilen]
    assert len(namen) == len(set(namen)), "doppelte Einträge"
    # alle 95 Organisationen mit Präfix at aus der Ämterliste (ein Name kommt dort zweimal vor)
    with open(ROOT / "explore" / "ergebnisse" / "aemter.tsv", encoding="utf-8", newline="") as f:
        aemter = {z["name"] for z in csv.DictReader(f, delimiter="\t")}
    assert aemter == {n for a, n in namen if a == "amt"}


@pytest.fixture
def wuppertal(monkeypatch):
    monkeypatch.setattr(topics, "WUPPERTAL", True)


def test_ohne_schalter_wie_bisher(monkeypatch):
    # bis zur Prüfung von Hand (config.THEMEN_WUPPERTAL aus): kein Thema über das Amt, Stichwörter wie bisher
    monkeypatch.setattr(topics, "WUPPERTAL", False)
    assert topics._amt_theme("201 Sozialamt", "201 Sozialamt") is None
    assert topics._amt_theme("Ressort 104 - Straßen und Verkehr", "Ressort 104 - Straßen und Verkehr") is None
    assert topics._gremium_theme("Ausschuss für Verkehr") == "verkehr"
    assert topics.themes({"responsibility": [], "process": [], "name": "Schwebebahnstation"}) == []


def test_keine_bonner_amtsnummern(wuppertal):
    # mit der Bonner Tabelle falsch zugeordnet (Lauf 25.11.2026); jetzt aus der Wuppertaler Tabelle
    erwartet = {"403.5 Beteiligungsmanagement": "wirtschaft", "201 Sozialamt": "soziales",
                "209 - Sport- und Bäderamt": "kultur", "404 - Haupt- und Personalamt": None,
                "402 - Amt für Informationstechnik und Digitalisierung": None, "214 - Stadtbibliothek": "kultur",
                "Ressort 104 - Straßen und Verkehr": "verkehr", "Ressort 000 - Büro OB": None}
    for name, thema in erwartet.items():
        assert topics._amt_theme(name, name) == thema, name
    assert topics._amt_theme("40 Schulamt", "40 Schulamt") is None   # unbekannte Stelle: kein Thema, keine Bonner Nummer


def test_gremien(wuppertal):
    assert topics._gremium_theme("Ausschuss für Verkehr") == "verkehr"
    assert topics._gremium_theme("Jugendhilfeausschuss") == "kinder"
    for name in ("Rat der Stadt Wuppertal", "Hauptausschuss", "Haupt- und Personalausschuss", "BV Elberfeld",
                 "Ausschuss für Finanzen, Beteiligungssteuerung und Betriebsausschuss WAW", "Rechnungsprüfungsausschuss"):
        assert topics._gremium_theme(name) is None, name
    # unbekanntes Gremium: Muster als Rückfall
    assert topics._gremium_theme("Unterausschuss Schulentwicklung") == "bildung"


def test_wuppertaler_stichwoerter(wuppertal):
    def th(titel):
        return [t["theme"] for t in topics.themes({"responsibility": [], "process": [], "name": titel})]
    assert th("Verbindung der Tempo-30-Strecken") == ["verkehr"]
    assert th("Barrierefreier Ausbau der Schwebebahnstation") == ["verkehr", "soziales"]
    assert th("Umfeld Döppersberg") == ["bauen"]
    assert th("Pina Bausch Zentrum – Sachstand") == ["kultur"]
    assert th("Löschwasserversorgung im Außenbereich") == ["sicherheit"]


def test_themen_aus_amt_gremium_und_stichwort(wuppertal):
    p = {"responsibility": [{"label": "Ressort 104 - Straßen und Verkehr", "name": "Ressort 104 - Straßen und Verkehr"}],
         "process": [{"gremium": "Ausschuss für Verkehr"}, {"gremium": "Rat der Stadt Wuppertal"}],
         "name": "Neubau eines Radwegs an der Probestraße"}
    th = topics.themes(p)
    assert [t["theme"] for t in th] == ["verkehr", "bauen"]
    assert th[0] == {"theme": "verkehr", "method": "amt", "evidence": "Ressort 104 - Straßen und Verkehr",
                     "confidence": "mittel"}
    assert th[1]["method"] == "stichwort"
