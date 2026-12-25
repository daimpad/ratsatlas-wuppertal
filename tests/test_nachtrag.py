"""Nachtrag aus dem Browser (pipeline/nachtrag.py, 24./25.12.2026): ohne Netz, erfundene Daten."""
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
    monkeypatch.setattr(config, "NACHTRAG_ROH", tmp_path / "roh")
    monkeypatch.setattr(config, "NACHTRAG", tmp_path / "nachtrag" / "oparl.json")
    monkeypatch.setattr(config, "NACHTRAG_SEIT", "")
    config.NACHTRAG_ROH.mkdir()
    config.PAPERS.write_text("".join(json.dumps(p) + "\n" for p in (vorlage(1), vorlage(2))), encoding="utf-8")
    (raw / "meetings_roh.jsonl").write_text(json.dumps(sitzung(1)) + "\n", encoding="utf-8")
    config.STAND.write_text('{"abruf_ok": "2026-12-09T22:15:00+00:00"}', encoding="utf-8")
    config.ZUSTAND.write_text('{"papers": "2026-12-09T22:15:00+00:00"}', encoding="utf-8")
    return tmp_path


def datei(name, inhalt):
    (config.NACHTRAG_ROH / name).write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt),
                                              encoding="utf-8")


def seite(objekte, nummer=1, folge=None):
    links = {"self": f"{B}/papers?page={nummer}"}
    if folge:
        links["next"] = f"{B}/papers?page={folge}"
    return {"data": objekte, "pagination": {"currentPage": nummer}, "links": links}


def lauf():
    """Beide Schritte: kürzen (Arbeitsumgebung) und einspielen (GitHub Actions)."""
    seiten = nachtrag.kuerzen()
    r = nachtrag.einspielen()
    return {**r, "fehlt": seiten + r["fehlt"]}


def test_neuer_ersetzt_aelteres_nicht_umgekehrt(lage):
    datei("a.json", seite([vorlage(1, "2026-12-20T10:00:00+01:00", name="geändert"),
                           vorlage(2, "2026-11-01T10:00:00+01:00", name="veraltet"), vorlage(3)]))
    r = lauf()
    stand = jsonl(config.PAPERS)
    assert (r["neu"], r["geaendert"], r["fehlt"]) == (1, 1, [])
    assert stand[f"{B}/papers/vo/1"]["name"] == "geändert"
    assert stand[f"{B}/papers/vo/2"]["name"] == "Erfundene Vorlage 2"
    assert len(stand) == 3


def test_wiederholbar_und_abrufzustand_unveraendert(lage):
    vorher = config.ZUSTAND.read_text()
    datei("a.json", seite([vorlage(3)]))
    lauf()
    inhalt, stand = config.PAPERS.read_text(), config.STAND.read_text()
    r = nachtrag.einspielen()
    assert (r["neu"], r["geaendert"]) == (0, 0)
    assert config.PAPERS.read_text() == inhalt
    assert config.STAND.read_text() == stand
    assert config.ZUSTAND.read_text() == vorher   # der nächste Abruf holt den Zeitraum selbst noch einmal
    s = json.loads(config.STAND.read_text())
    assert s["abruf_ok"] == "2026-12-09T22:15:00+00:00" and s["nachtrag"]["vorlagen"] == 1
    # Zeitpunkt der Antworten, nicht des Laufs: Der Seitenbau wiederholt den Schritt jede Nacht
    assert s["papers"] == json.loads(config.NACHTRAG.read_text())["abgerufen"]


def test_sitzung_bringt_ergebnis_in_die_beratung(lage):
    datei("s.json", sitzung(1, "2026-12-16T10:00:00+01:00", ergebnis="einstimmig beschlossen"))
    assert lauf()["sitzungen"] == 1
    zeilen = [json.loads(z) for z in config.BERATUNGEN.read_text(encoding="utf-8").splitlines()]
    assert next(z for z in zeilen if z["uri"].endswith("/1"))["agendaItem"]["result"] == "einstimmig beschlossen"
    assert json.loads(config.MEETINGS.read_text())[0]["name"] == "Sitzung 1"


def test_fehlende_adressen(lage, capsys):
    """Folgeseite mit dem kodierten Filter (die Quelle lässt ihn hier weg) und unbekannte Sitzung, beide mit https."""
    datei("1.json", seite([vorlage(3, sitzung=7)], folge=2))
    filter_ = "modified_since=2026-12-08T22%3A15%3A00%2B00%3A00"
    assert lauf()["fehlt"] == [f"{BODY}/papers?{filter_}&page=2", f"{BODY}/meetings/7"]
    assert f"{BODY}/meetings/7" in capsys.readouterr().out
    datei("2.json", seite([vorlage(4)], nummer=2))
    datei("7.json", sitzung(7))
    assert lauf()["fehlt"] == []


def test_ausserhalb_des_zeitraums(lage):
    datei("a.json", seite([vorlage(9, date="2015-03-01")]))
    assert lauf()["neu"] == 0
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
        nachtrag.kuerzen()
    assert not config.NACHTRAG.exists()
    assert {p.name: p.read_bytes() for p in config.RAW.iterdir()} == vorher


def test_ohne_dateien_oder_bestand(lage):
    with pytest.raises(SystemExit, match="Keine Dateien"):
        nachtrag.kuerzen()
    assert nachtrag.einspielen() is None
    datei("a.json", seite([vorlage(3)]))
    nachtrag.kuerzen()
    config.PAPERS.unlink()
    with pytest.raises(SystemExit, match="vorhandenen Bestand"):
        nachtrag.einspielen()


def test_gekuerzt_ohne_namen_und_hausnummern(lage):
    """Versionierte Datei: keine Namen von Dateien und TOPs, keine Hausnummer bei Eingaben samt ihrer Antwort und bei
    Bauaufsicht; ein städtisches Vorhaben behält sie für die Verortung."""
    bau = "http://oparl.wuppertal.de/oparl/bodies/0001/organizations/at/7"
    datei("a.json", seite([
        vorlage(3, name="Bürgerantrag gem. § 24 GO NRW - Musterstraße 12", keyword=["x"], auxiliaryFile=[
            {"id": f"{B}/files/1", "name": "Brief von Erika Mustermann", "fileName": "1.pdf", "accessUrl": "http://a/1"}]),
        vorlage(4, reference="VO/0003/26/1-A", name="Stellungnahme zur Musterstraße 12"),
        vorlage(5, name="Bauantrag Musterstraße 12", underDirectionOf=[bau]),
        vorlage(6, name="Neubau der Schule Musterstraße 12", superordinatedPaper=[{"id": f"{B}/papers/vo/1",
                                                                                 "name": "Musterweg 3"}])]))
    m = sitzung(1, "2026-12-20T10:00:00+01:00", ergebnis="vertagt")
    m["agendaItem"][0]["name"] = "Beschwerde von Erika Mustermann"
    m["participant"] = [f"{B}/people/1"]
    datei("s.json", m)
    nachtrag.kuerzen()
    text = config.NACHTRAG.read_text(encoding="utf-8")
    d = json.loads(text)
    titel = {p["reference"]: p["name"] for p in d["papers"]}
    assert all("12" not in titel[r] for r in ("VO/0003/26", "VO/0003/26/1-A", "VO/0005/26"))
    assert titel["VO/0006/26"].endswith("Musterstraße 12")
    assert not any(w in text for w in ("Mustermann", "keyword", "1.pdf", "people", "Musterweg"))
    assert "http://a/1" in text and "vertagt" in text and "mündlich zugesagt" in d["lizenz"]


def test_zweiter_durchgang_ergaenzt(lage):
    datei("a.json", seite([vorlage(3), vorlage(4)]))
    nachtrag.kuerzen()
    (config.NACHTRAG_ROH / "a.json").unlink()
    datei("b.json", seite([vorlage(4, "2026-12-30T10:00:00+01:00", name="neuer"), vorlage(5)]))
    nachtrag.kuerzen()
    d = json.loads(config.NACHTRAG.read_text(encoding="utf-8"))
    assert [p["name"] for p in d["papers"]] == ["Erfundene Vorlage 3", "neuer", "Erfundene Vorlage 5"]


def test_leere_seite(lage):
    datei("a.json", seite([]))
    assert lauf()["neu"] == 0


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
    lauf()


def test_ergebnis_ohne_neues_modified_der_sitzung(lage):
    """Die Quelle trägt Ergebnisse nach, ohne `modified` der Sitzung zu ändern."""
    m = sitzung(1, ergebnis="ungeändert beschlossen")
    m["agendaItem"][0]["modified"] = "2026-12-22T09:00:00+01:00"
    datei("m.json", seite([m]))
    assert lauf()["sitzungen"] == 1
    assert nachtrag.einspielen()["sitzungen"] == 0
    assert "ungeändert beschlossen" in config.BERATUNGEN.read_text(encoding="utf-8")


def test_fehlende_folgeseite_der_sitzungen(lage):
    s = seite([sitzung(1)], folge=2)
    s["links"] = {k: v.replace("/papers", "/meetings") for k, v in s["links"].items()}
    datei("m.json", s)
    datei("p.json", seite([vorlage(1)], nummer=2))   # Seite 2 der anderen Liste zählt nicht
    adresse, = nachtrag.kuerzen()
    assert adresse.startswith(f"{BODY}/meetings?") and adresse.endswith("&page=2")


def test_termin_aus_der_tagesordnung(lage):
    """Vorlage unverändert (`modified`), aber nachträglich auf Tagesordnungen: offener Termin und erneute Beratung."""
    v = vorlage(1)
    v["consultation"] = [{"id": f"{B}/consultations/1", "role": "Entscheidung"},
                         {**vorlage(1)["consultation"][0], "id": f"{B}/consultations/2"}]
    config.PAPERS.write_text(json.dumps(v) + "\n", encoding="utf-8")

    def top(i, beratung, angelegt):
        return {"id": f"{B}/agendaitems/{i}", "number": "1", "result": f"Ergebnis {i}", "public": True,
                "consultation": f"{B}/consultations/{beratung}", "created": angelegt}
    rat = {**sitzung(7), "agendaItem": [top(70, 1, "2026-11-01T10:00:00+01:00"),
                                        top(71, 2, "2026-12-05T10:00:00+01:00")]}
    alt = {**sitzung(8), "agendaItem": [top(80, 2, "2026-11-01T10:00:00+01:00")]}   # älter als die Vorlage
    datei("m.json", seite([rat, alt]))
    for _ in range(2):   # wiederholbar
        lauf()
        sessionnet.beratungen(list(jsonl(config.PAPERS).values()),
                              sessionnet.sitzungen_kurz(sessionnet._jsonl_lesen(config.RAW / "meetings_roh.jsonl").values()))
        folge = jsonl(config.PAPERS)[f"{B}/papers/vo/1"]["consultation"]
        assert [(c["id"][-1], c["agendaItem"].rpartition("/")[2], c.get("_aus_sitzung")) for c in folge] == \
            [("1", "70", "termin"), ("2", "1", None), ("2", "71", "neu")]
        zeilen = [json.loads(z) for z in config.BERATUNGEN.read_text(encoding="utf-8").splitlines()]
        assert [z["uri"].rpartition("/")[2] for z in zeilen] == ["1", "2", "2#2"]
        assert (zeilen[0]["agendaItem"]["result"], zeilen[2]["agendaItem"]["result"]) == ("Ergebnis 70", "Ergebnis 71")
    from pipeline import aenderungen
    assert aenderungen._beratungen(jsonl(config.PAPERS)[f"{B}/papers/vo/1"]) == aenderungen._beratungen(v)


def test_liste_ohne_filter_bringt_fehlende_beratungen(lage, monkeypatch):
    """`modified` unverändert, aber neue Beratung: aus der Liste ohne `modified_since`, nur gebrauchte Vorlagen."""
    monkeypatch.setattr(config, "NACHTRAG_SEIT", "2026-12-08T22:00:00+00:00")
    datei("m.json", {**seite([sitzung(9, "2026-12-14T10:00:00+01:00", "ungeändert beschlossen")]),
                     "links": {"self": f"{B}/meetings?page=1"}})
    neu = vorlage(1)
    neu["consultation"].append({"id": f"{B}/consultations/99", "meeting": f"{B}/meetings/9", "role": "Entscheidung",
                                "agendaItem": f"{B}/agendaitems/9"})
    datei("p1.json", seite([vorlage(5, "2026-12-20T10:00:00+01:00"), neu], 1, 2))
    datei("p2.json", seite([vorlage(2), vorlage(3)], 2, 3))   # keine Beratung in einer Sitzung des Nachtrags
    for _ in range(2):   # wiederholbar; die Folgeseite 3 fehlt nicht, die Liste reicht bis 2003
        assert nachtrag.kuerzen() == []
        abgelegt = json.loads(config.NACHTRAG.read_text(encoding="utf-8"))["papers"]
        assert [p["id"].rpartition("/")[2] for p in abgelegt] == ["1", "5"]
        nachtrag.einspielen()
        folge = jsonl(config.PAPERS)[f"{B}/papers/vo/1"]["consultation"]
        assert [c["id"].rpartition("/")[2] for c in folge] == ["1", "99"]
    ergebnisse = [json.loads(z).get("agendaItem") or {} for z in config.BERATUNGEN.read_text(encoding="utf-8").splitlines()]
    assert "ungeändert beschlossen" in [e.get("result") for e in ergebnisse]


def test_gleicher_zeitpunkt_ohne_neue_beratung_bleibt():
    assert not nachtrag._neuer(vorlage(1, name="anders"), vorlage(1))
