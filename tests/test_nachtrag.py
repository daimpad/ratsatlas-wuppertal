"""Nachtrag aus dem Browser (pipeline/nachtrag.py, 24.12.2026): ohne Netz, erfundene Daten."""
import json

import pytest

from pipeline import config, nachtrag, sessionnet

BODY = "https://oparl.example.org/oparl/bodies/0001"
B = "http://oparl.example.org/oparl/bodies/0001"   # Kennungen wie in der Quelle mit http://


def vorlage(i, modified="2026-12-01T10:00:00+01:00", sitzung=1, **felder):
    return {"id": f"{B}/papers/vo/{i}", "reference": f"VO/{i:04d}/26", "name": f"Erfundene Vorlage {i}",
            "date": "2026-11-20", "created": "2026-11-18T10:00:00+01:00", "modified": modified,
            "consultation": [{"id": f"{B}/consultations/{i}", "meeting": f"{B}/meetings/{sitzung}",
                              "agendaItem": f"{B}/agendaitems/{i}"}], **felder}


def sitzung(i, modified="2026-12-01T10:00:00+01:00", ergebnis=None):
    return {"id": f"{B}/meetings/{i}", "name": f"Sitzung {i}", "start": "2026-12-15T16:00:00+01:00",
            "modified": modified, "organization": [f"{B}/organizations/gr/1"],
            "agendaItem": [{"id": f"{B}/agendaitems/{i}", "number": "1", "result": ergebnis, "public": True}]}


def jsonl(pfad):
    return {o["id"]: o for o in map(json.loads, pfad.read_text(encoding="utf-8").splitlines())}


@pytest.fixture
def lage(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    for name, datei in {"RAW": "", "PAPERS": "papers.jsonl", "MEETINGS": "meetings.json", "STAND": "STAND.json",
                        "BERATUNGEN": "beratungen.jsonl", "ZUSTAND": "zustand_abruf.json"}.items():
        monkeypatch.setattr(config, name, raw / datei if datei else raw)
    monkeypatch.setattr(config, "OPARL_BODY", BODY)
    monkeypatch.setattr(config, "NACHTRAG_ORDNER", tmp_path / "nachtrag")
    monkeypatch.setattr(config, "NACHTRAG_SEIT", "")
    config.NACHTRAG_ORDNER.mkdir()
    config.PAPERS.write_text("".join(json.dumps(p) + "\n" for p in (vorlage(1), vorlage(2))), encoding="utf-8")
    (raw / "meetings_roh.jsonl").write_text(json.dumps(sitzung(1)) + "\n", encoding="utf-8")
    config.STAND.write_text('{"abruf_ok": "2026-12-09T22:15:00+00:00"}', encoding="utf-8")
    config.ZUSTAND.write_text('{"papers": "2026-12-09T22:15:00+00:00"}', encoding="utf-8")
    return tmp_path


def datei(name, inhalt):
    (config.NACHTRAG_ORDNER / name).write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt),
                                              encoding="utf-8")


def seite(objekte, nummer=1, folge=None):
    links = {"self": f"{B}/papers?page={nummer}"}
    if folge:
        links["next"] = f"{B}/papers?page={folge}"
    return {"data": objekte, "pagination": {"currentPage": nummer}, "links": links}


def test_neuer_ersetzt_aelteres_nicht_umgekehrt(lage):
    datei("a.json", seite([vorlage(1, "2026-12-20T10:00:00+01:00", name="geändert"),
                           vorlage(2, "2026-11-01T10:00:00+01:00", name="veraltet"), vorlage(3)]))
    r = nachtrag.einspielen()
    stand = jsonl(config.PAPERS)
    assert (r["neu"], r["geaendert"], r["fehlt"]) == (1, 1, [])
    assert stand[f"{B}/papers/vo/1"]["name"] == "geändert"
    assert stand[f"{B}/papers/vo/2"]["name"] == "Erfundene Vorlage 2"
    assert len(stand) == 3


def test_wiederholbar_und_abrufzustand_unveraendert(lage):
    vorher = config.ZUSTAND.read_text()
    datei("a.json", seite([vorlage(3)]))
    nachtrag.einspielen()
    inhalt = config.PAPERS.read_text()
    r = nachtrag.einspielen()
    assert (r["neu"], r["geaendert"]) == (0, 0)
    assert config.PAPERS.read_text() == inhalt
    assert config.ZUSTAND.read_text() == vorher   # der nächste Abruf holt den Zeitraum selbst noch einmal
    s = json.loads(config.STAND.read_text())
    assert s["abruf_ok"] == "2026-12-09T22:15:00+00:00" and s["nachtrag"]["vorlagen"] == 1


def test_sitzung_bringt_ergebnis_in_die_beratung(lage):
    datei("s.json", sitzung(1, "2026-12-16T10:00:00+01:00", ergebnis="einstimmig beschlossen"))
    assert nachtrag.einspielen()["sitzungen"] == 1
    zeilen = [json.loads(z) for z in config.BERATUNGEN.read_text(encoding="utf-8").splitlines()]
    assert next(z for z in zeilen if z["uri"].endswith("/1"))["agendaItem"]["result"] == "einstimmig beschlossen"
    assert json.loads(config.MEETINGS.read_text())[0]["name"] == "Sitzung 1"


def test_fehlende_adressen(lage, capsys):
    """Folgeseite mit dem kodierten Filter (die Quelle lässt ihn hier weg) und unbekannte Sitzung, beide mit https."""
    datei("1.json", seite([vorlage(3, sitzung=7)], folge=2))
    filter_ = "modified_since=2026-12-08T22%3A15%3A00%2B00%3A00"
    assert nachtrag.einspielen()["fehlt"] == [f"{BODY}/papers?{filter_}&page=2", f"{BODY}/meetings/7"]
    assert f"{BODY}/meetings/7" in capsys.readouterr().out
    datei("2.json", seite([vorlage(4)], nummer=2))
    datei("7.json", sitzung(7))
    assert nachtrag.einspielen()["fehlt"] == []


def test_ausserhalb_des_zeitraums(lage):
    datei("a.json", seite([vorlage(9, date="2015-03-01")]))
    assert nachtrag.einspielen()["neu"] == 0
    assert len(jsonl(config.PAPERS)) == 2


@pytest.mark.parametrize("inhalt, meldung", [
    ("<!DOCTYPE html><title>Just a moment...</title>", "Browserprüfung"),
    ("<html><body><pre>{}</pre></body></html>", "HTML-Seite"),
    ("{kaputt", "kein lesbares JSON"),
    ('{"data": [{"id": "http://anderswo.example/oparl/bodies/0001/papers/1"}]}', "keine Vorlagen oder Sitzungen"),
    ('{"id": "http://oparl.example.org/oparl/bodies/0001/people/1"}', "keine Vorlagen oder Sitzungen"),
])
def test_unbrauchbare_datei_schreibt_nichts(lage, inhalt, meldung):
    vorher = {p.name: p.read_bytes() for p in config.RAW.iterdir()}
    datei("a_gut.json", seite([vorlage(3)]))
    datei("b_schlecht.json", inhalt)
    with pytest.raises(nachtrag.NachtragUngueltig, match=meldung):
        nachtrag.einspielen()
    assert {p.name: p.read_bytes() for p in config.RAW.iterdir()} == vorher


def test_ohne_dateien_oder_bestand(lage):
    assert nachtrag.einspielen() is None
    datei("a.json", seite([vorlage(3)]))
    config.PAPERS.unlink()
    with pytest.raises(SystemExit, match="vorhandenen Bestand"):
        nachtrag.einspielen()


def test_leere_seite(lage):
    datei("a.json", seite([]))
    assert nachtrag.einspielen()["neu"] == 0


def test_startadresse(lage, monkeypatch):
    assert nachtrag.startadresse().endswith("/papers?modified_since=2026-12-08T22%3A15%3A00%2B00%3A00")
    config.ZUSTAND.unlink()
    with pytest.raises(SystemExit, match="RATSATLAS_NACHTRAG_SEIT"):
        nachtrag.startadresse()
    monkeypatch.setattr(config, "NACHTRAG_SEIT", "2026-12-09T00:00:00+00:00")
    assert "2026-12-09T00%3A00" in nachtrag.startadresse()


def test_stellt_keine_anfrage(lage, monkeypatch):
    def verboten(*a, **k):
        raise AssertionError("Anfrage ans Netz")
    monkeypatch.setattr(sessionnet.abruf, "get_json", verboten)
    monkeypatch.setattr("urllib.request.urlopen", verboten)
    datei("a.json", seite([vorlage(3, sitzung=7)], folge=2))
    nachtrag.einspielen()
