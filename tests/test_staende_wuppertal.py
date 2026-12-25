"""Stände nach Wuppertaler Wortlauten und Absagen aus dem Sitzungsnamen (Entscheidung des Auftraggebers 01.12.2026).

Gemessen an den lokalen Daten vom 30.11.2026: „vertagen“, „zurückgestellt“, „abgesetzt“ und „Entgegennahme ohne
Beschluss“ machten 2.891 Vorlagen fälschlich zu „entschieden“; Absagen stehen nur im Namen der Sitzung."""
import sqlite3

import pytest

from pipeline import build, config, export, glossar, process as proc, sessionnet


def _p(*beratungen):
    return {"process": [{"authoritative": a, "result": r} for a, r in beratungen]}


@pytest.mark.parametrize("ergebnis", ["vertagen", "zurückgestellt", "abgesetzt", "vertagt auf Rat",
                                      "zur Beratung und Entscheidung verwiesen"])
def test_wiederholung_ist_keine_entscheidung(ergebnis):
    assert not proc.is_final(ergebnis)
    assert proc.stand(_p((True, ergebnis))) == "in Beratung"


def test_entgegennahme_ohne_beschluss_ist_keine_entscheidung():
    assert proc.stand(_p((True, "Entgegennahme ohne Beschluss"))) == "beraten, ohne Entscheidung"


def test_beschluss_bleibt_entscheidung():
    assert proc.stand(_p((True, "vertagen"), (True, "ungeändert beschlossen"))) == "entschieden"
    assert proc.stand(_p((True, "abgelehnt"))) == "entschieden"


def test_zurueckgezogen_eigener_stand_auch_mit_ausstehender_beratung():
    assert proc.stand(_p((False, "zurückgezogen"), (True, None))) == "zurückgezogen"
    assert proc.stand(_p((True, "zurückgezogen"))) == "zurückgezogen"


def test_entscheidung_geht_zurueckgezogen_vor():
    assert proc.stand(_p((False, "zurückgezogen"), (True, "geändert beschlossen"))) == "entschieden"


def test_stand_im_glossar_und_in_der_liste():
    assert "zurückgezogen" in proc.STAENDE
    assert set(glossar.STAENDE) == set(proc.STAENDE)


@pytest.mark.parametrize("name", [
    "Absage öffentliche/nicht öffentliche Sitzung der Bezirksvertretung Barmen",
    "ABSAGE der Sitzung des Ausschusses für Kultur",
    "Die Sitzung des Ausschusses für Verkehr entfällt! Die Unterlagen stehen online zur Verfügung.",
    "DIE SITZUNG FÄLLT AUF GRUND DER PANDEMISCHEN LAGE AUS!\r\n\r\nöffentliche Sitzung des Rates",
    "öffentliche/nicht öffentliche Sitzung des Ausschusses - Die Präsenzsitzung wird abgesagt! -",
    "ENTFÄLLT: öffentliche/nicht öffentliche Sitzung des Ausschusses für Wirtschaft",
])
def test_absage_aus_dem_namen(name):
    assert sessionnet.absage({"name": name}) == "sitzungsname"


@pytest.mark.parametrize("name", [
    "öffentliche/nicht öffentliche Sitzung des Rates der Stadt Wuppertal",
    "öffentliche Sitzung des Ausschusses für Ordnung, Sicherheit und Sauberkeit",
    "konstituierende Sitzung der Bezirksvertretung Elberfeld-West",
    "öffentliche Sondersitzung des Ausschusses für Stadtentwicklung und Bauen",
])
def test_keine_absage(name):
    assert sessionnet.absage({"name": name}) is None


def test_absage_belegt_geht_vor():
    assert sessionnet.absage({"name": "Sitzung des Rates", "cancelled": True}) == "belegt"
    assert sessionnet.absage(None) is None


@pytest.mark.parametrize("rolle, erwartet", [
    ("Entscheidung", True), ("Genehmigung einer Dringlichkeitsentscheidung", True), ("Empfehlung/Anhörung", False),
    ("Entgegennahme o. B.", False), ("Beschlussempfehlung", False), ("-----", False), (None, False)])
def test_entscheidend_nach_der_rolle(rolle, erwartet):
    assert proc.entscheidend(rolle) is erwartet


def test_export_nimmt_die_rolle_statt_des_feldes_der_quelle(oparl):
    """`authoritative` der Quelle steht auch bei Empfehlungen und fehlt bei Entscheidungen des Rates (25.12.2026)."""
    oparl.papers[0]["consultation"][0].update(role="Empfehlung/Anhörung", authoritative=True)
    zweite = oparl.papers[1]["consultation"][0]
    zweite.update(role="Entscheidung", authoritative=None, meeting=f"{oparl.b}/meetings/1",
                  agendaItem=f"{oparl.b}/agendaitems/1")
    sessionnet.fetch_all()
    build.build()
    db = sqlite3.connect(config.DB)
    db.row_factory = sqlite3.Row
    staende = {}
    for i in (1, 2):
        p = export._paper_detail(db, f"{oparl.b}/papers/{i}")
        assert p["process"][0]["result"] == "ungeändert beschlossen"
        staende[i] = (proc.stand(p), [s["typ"] for s in proc.steps(p) if s["typ"] in ("beratung", "entscheidung")])
    assert staende == {1: ("beraten, ohne Entscheidung", ["beratung"]), 2: ("entschieden", ["entscheidung"])}
