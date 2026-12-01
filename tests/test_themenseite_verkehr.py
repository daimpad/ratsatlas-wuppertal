"""Themenseite „Verkehr und Mobilität“ für Wuppertal (pipeline/themenseiten/verkehr_wuppertal.py) und die Wuppertaler
Anpassungen des Gerüsts (pipeline/dossier.py); Plan freigegeben 30.11.2026 (CLAUDE.md 9). Ohne Netz, erfundene Vorlagen."""
import pytest

from pipeline import dossier, topics
from pipeline.themenseiten import ALLE, BONN, verkehr_wuppertal

T = verkehr_wuppertal.THEMA


@pytest.fixture(autouse=True)
def wuppertal(monkeypatch):
    monkeypatch.setattr(topics, "WUPPERTAL", True)


def vorlage(name, datum="2026-03-01", amt=None, gremien=(), ref="VO/0001/26"):
    p = {"reference": ref, "date": datum, "name": name, "amt": amt, "process": [{"gremium": g} for g in gremien],
         "responsibility": [{"label": amt, "name": amt}] if amt else []}
    p["themes"] = topics.themes(p)
    return p


def test_nur_wuppertal_in_alle():
    assert ALLE == [T]
    assert T not in BONN


def test_gremien_wuppertal():
    assert dossier.ist_bv("BV Elberfeld") and dossier.ist_bv("Bezirksvertretung 4 (Ehrenfeld)")
    assert dossier.bahn(T, "BV Barmen") == "bv"
    assert dossier.bahn(T, "Ausschuss für Verkehr") == "mobil"
    assert dossier.bahn(T, "Rat der Stadt Wuppertal") == "rat"
    assert dossier.bahn(T, "Haupt- und Personalausschuss") == "rat"
    assert dossier.bahn(T, "Ausschuss für Finanzen, Beteiligungssteuerung und Betriebsausschuss WAW") == "finanz"
    assert dossier.bahn(T, "Ausschuss für Umwelt") == "fach"
    assert dossier.sitzung_im_thema(T, "BV Ronsdorf")


def test_keine_berechnete_frist():
    assert dossier.FRIST_TAGE is None
    assert dossier._frist("2026-12-10") is None


@pytest.mark.parametrize("titel, strang", [
    ("Barrierefreier Ausbau der Bushaltestelle Testplatz", "bus_bahn"),
    ("Schwebebahn: Taktung am Wochenende", "bus_bahn"),
    ("Anpassung der Parkgebühren", "parken"),
    ("Radweg an der Teststraße", "rad_fuss"),
    ("Querung an der Nordbahntrasse", "rad_fuss"),
    ("Tempo-30-Strecken im Testbezirk", "tempo"),
    ("Instandsetzung der Testbrücke", "strassen"),
    ("Verkehrskonzept Testquartier", "weitere"),
    # Prüfung 01.12.2026 (inventur/themen_verkehr_pruefbogen.tsv)
    ("Verbesserung der Straßen-, Haltestellen- und Parkbeleuchtung", "strassen"),
    ("Wiederherstellung der Fußgängerbrücke Teststraße über die Bahn", "strassen"),
    ("Bürgeranregung nach § 24 GO, Parkregelung Am Testhof", "parken"),
    ("Situation der Bahnhofs-Mall am Testhauptbahnhof", "weitere"),
])
def test_straenge(titel, strang):
    p = vorlage(titel, amt="Ressort 104 - Straßen und Verkehr")
    assert dossier.zuordnen(T, p)[0] == strang


def test_ausschluss_und_ohne_thema():
    assert dossier.zuordnen(T, vorlage("Bestellung der Schriftführung", gremien=("Ausschuss für Verkehr",))) is None
    assert dossier.zuordnen(T, vorlage("Abwasserbeseitigungskonzept", amt="Ressort 104 - Straßen und Verkehr")) is None
    # ohne Thema Verkehr nur über die Regeln außerhalb der Themenzuordnung
    assert dossier.zuordnen(T, vorlage("Jahresabschluss der Testgesellschaft")) is None
    assert dossier.zuordnen(T, vorlage("Tempo 30 vor der Testschule"))[0] == "tempo"
    # Straßenverkehrsamt nur mit Verkehrswort im Titel
    stva = "405 Stadtbetrieb ServiceCenter und Straßenverkehrsamt"
    assert dossier.zuordnen(T, vorlage("Halteverbot in der Teststraße", amt=stva))[0] == "parken"


def test_fruehere_wahlperiode_eingeklappt():
    cache = {"a": vorlage("Radweg an der Teststraße", datum="2026-03-01", amt="Ressort 104 - Straßen und Verkehr", ref="VO/0001/26"),
             "b": vorlage("Radweg am Testplatz", datum="2021-05-10", amt="Ressort 104 - Straßen und Verkehr", ref="VO/0002/21"),
             "c": vorlage("Radweg vor 2020", datum="2019-05-10", amt="Ressort 104 - Straßen und Verkehr", ref="VO/0003/19")}
    for p in cache.values():
        p.update({"stand": "offen", "paper_type": "Antrag", "web": None})
    d = dossier.daten(T, cache, {}, [], "2026-11-30", {})
    rad = next(s for s in d["straenge"] if s["key"] == "rad_fuss")
    assert [r["reference"] for r in rad["vorlagen"]] == ["VO/0001/26"]
    assert [r["reference"] for r in rad["frueher"]] == ["VO/0002/21"]
    assert d["meta"]["frueher_ab"] == "2020-01-01"
    html = dossier.body(T, d, "../../")
    assert "Wahlperiode 2020–2025 (1)" in html and 'class="thema-frueher"' in html
    for bonn in ("Bonn", "OParl-Lite", "21 Tage", "bonn.de", "data/export/bonn"):
        assert bonn not in html, bonn


def test_zeitleiste_stapelt_am_datum():
    # Entscheidung 30.11.2026: Punkte bleiben an ihrem Datum; am selben Tag übereinander, die Bahn wird höher
    from pipeline import prozessbild
    punkte = [{"nr": i, "date": "2026-04-28", "bahn": "mobil", "art": "entschieden", "reference": f"VO/{i:04d}/26",
               "name": "Testvorlage", "stand": "entschieden", "gremium": "Ausschuss für Verkehr"} for i in range(1, 6)]
    punkte.append({**punkte[0], "nr": 6, "date": "2026-10-01"})
    d = {"heute": "2026-11-30", "punkte": punkte, "sitzungen": [], "phasen": [], "meta": {"seit": T.seit}}
    reihe, hoehe, anzahl = prozessbild.stapeln(T, d, prozessbild.Achse(T))
    assert [reihe[i] for i in range(1, 6)] == [0, 1, 2, 3, 4] and reihe[6] == 0
    assert anzahl["mobil"] == 5 and hoehe["mobil"] > prozessbild.BAHN and hoehe["rat"] == prozessbild.BAHN
    svg = prozessbild.svg(T, d)
    x = prozessbild.Achse(T).x("2026-04-28")
    assert svg.count(f'cx="{x:.1f}"') == 5   # alle fünf am selben x, nicht nach rechts verschoben


def test_sitzung_verdeckt_keinen_punkt():
    # Sitzungssymbol am Tag eines Beschlusses derselben Bahn: eigene Reihe statt Überdeckung (30.11.2026)
    from pipeline import prozessbild
    p = {"nr": 1, "date": "2026-11-16", "bahn": "rat", "art": "entschieden", "reference": "VO/0001/26",
         "name": "Testvorlage", "stand": "entschieden", "gremium": "Rat der Stadt Wuppertal"}
    s = {"date": "2026-11-16", "time": "16:00", "gremium": "Rat der Stadt Wuppertal", "bahn": "rat", "frist": None,
         "web": None}
    d = {"heute": "2026-11-30", "punkte": [p], "sitzungen": [s], "phasen": [], "meta": {"seit": T.seit}}
    reihe, hoehe, anzahl = prozessbild.stapeln(T, d, prozessbild.Achse(T))
    assert reihe[1] == 0 and reihe["s0"] == 1 and anzahl["rat"] == 2
    assert "<circle" in prozessbild.svg(T, d)
