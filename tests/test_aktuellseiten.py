"""Unterseiten „Neu eingereicht“ und „Nächste Sitzungen“ (pipeline/aktuellseiten.py, nach allris-test @185cecaf2, #249;
Entscheidung 05.12.2026). Erfundene Werte."""
import json
from pathlib import Path

from pipeline import aktuellseiten, config


def _p(ref, datum, **kw):
    return {"reference": ref, "name": f"Titel {ref}", "paper_type": "Antrag", "date": datum, **kw}


def _site(tmp):
    site = Path(tmp)
    base = site / "data" / "export" / config.STADT
    (base / "ortsteile").mkdir(parents=True)
    (base / "bezirke").mkdir()
    (base / "ohne-ortsbezug").mkdir()
    (base / "index.json").write_text(json.dumps({
        "aktuell": {"heute": "2026-11-30"},
        "ortsteile": [{"name": "Testquartier A", "slug": "testquartier-a", "stadtbezirk": "Testbezirk", "count": 2}],
        "bezirke": [{"name": "Testbezirk", "slug": "testbezirk", "count": 1}],
        "ohne_ortsbezug": [{"jahr": "2026", "count": 2}]}), encoding="utf-8")
    (base / "ortsteile" / "testquartier-a.json").write_text(json.dumps({"papers": [
        _p("VO/0300/26", "2026-11-30", seite=True), _p("VO/0301/26", "2026-11-30"), _p("VO/0001/26", "2026-10-31")]}),
        encoding="utf-8")
    (base / "bezirke" / "testbezirk.json").write_text(json.dumps({"papers": [_p("VO/0250/26", "2026-11-15")]}),
                                                      encoding="utf-8")
    (base / "ohne-ortsbezug" / "2026.json").write_text(json.dumps({"papers": [
        _p("VO/0200/26", "2026-11-01", seite=True), _p("VO/0400/26", "2026-12-01")]}), encoding="utf-8")
    (base / "zeit.json").write_text(json.dumps({"meetings": [
        {"date": "2026-12-01", "time": "16:00", "gremium": "Rat", "web": "https://example.org/to", "cancelled": False},
        {"date": "2026-12-01", "time": "15:00", "gremium": "Bezirksvertretung Testbezirk", "web": None, "cancelled": False},
        {"date": "2026-12-02", "time": "17:00", "gremium": "Hauptausschuss", "web": None, "cancelled": True},
        {"date": "2026-11-29", "time": "17:00", "gremium": "Schulausschuss", "web": None, "cancelled": False},
        {"date": "2027-01-26", "time": "17:00", "gremium": "Planungsausschuss", "web": None, "cancelled": False},
        {"date": "2027-01-24", "time": None, "gremium": "Sozialausschuss", "web": "javascript:alert(1)", "cancelled": False},
        # keine Sitzung im Februar und März 2027, danach wieder (Monate ohne erfasste Sitzung)
        {"date": "2027-04-20", "time": "16:00", "gremium": "Rat", "web": None, "cancelled": False},
        {"date": "2027-02-10", "time": "16:00", "gremium": "Rat", "web": None, "cancelled": True}]}),
        encoding="utf-8")
    return site


def _base(tmp):
    return _site(tmp) / "data" / "export" / config.STADT


def test_neue_vorlagen_30_tage_neueste_zuerst(tmp_path):
    vorlagen = aktuellseiten.neue_vorlagen(_base(tmp_path), "2026-11-30")
    # 31.10. liegt vor dem Fenster (1.11. bis 30.11.), 1.12. nach dem Datenstand
    assert [v["reference"] for v in vorlagen] == ["VO/0301/26", "VO/0300/26", "VO/0250/26", "VO/0200/26"]
    assert [v["ort"] for v in vorlagen] == ["Testquartier A", "Testquartier A", "Stadtbezirk Testbezirk", "stadtweit"]


def test_sitzungen_acht_wochen_ohne_abgesagte_ohne_frist(tmp_path):
    liste = aktuellseiten.naechste_sitzungen(_base(tmp_path), "2026-11-30")
    assert [(m["date"], m["gremium"]) for m in liste] == [
        ("2026-12-01", "Bezirksvertretung Testbezirk"), ("2026-12-01", "Rat"), ("2027-01-24", "Sozialausschuss")]
    assert all("frist" not in m for m in liste)   # Bonner Antragsfrist für Wuppertal nicht belegt


def test_monate_ohne_sitzung(tmp_path):
    # Dezember und Januar mit Sitzungen, Februar nur abgesagt, März leer, April letzte angekündigte Sitzung
    base = _base(tmp_path)
    assert aktuellseiten.monate_ohne_sitzung(base, "2026-11-30") == ["2027-02", "2027-03"]
    # nur die nächsten vier Monate: ab Mai ohne Hinweis, auch wenn später wieder Sitzungen angekündigt sind
    assert aktuellseiten.monate_ohne_sitzung(base, "2027-01-10") == ["2027-02", "2027-03"]
    assert aktuellseiten.monate_ohne_sitzung(base, "2026-10-05") == ["2027-02"]


def test_seiten(tmp_path):
    site = _site(tmp_path)
    pfade = aktuellseiten.write(site, "https://example.org/", lambda *a: a[4])
    neu = (site / "neu-eingereicht" / "index.html").read_text(encoding="utf-8")
    sitz = (site / "naechste-sitzungen" / "index.html").read_text(encoding="utf-8")
    assert pfade == ["neu-eingereicht/", "naechste-sitzungen/"]
    assert 'href="../?gebiet=ortsteil:testquartier-a#VO/0301/26"' in neu   # sonst die Karte
    assert ('<span class="akts-chip akts-chip-ort">Testquartier A</span><span class="akts-ref">Drucksache VO/0300/26</span>'
            in neu)
    assert 'akts-chip-ort">stadtweit</span>' in neu
    assert neu.index("Montag, 30.11.2026") < neu.index("Sonntag, 01.11.2026")
    assert "Ratsinformationssystem" in neu and "mündlich zugesagt" in neu
    assert "Tagesordnung folgt" in sitz
    assert "<b>1</b>Di</span>" in sitz                                  # Datumskachel
    assert "Woche vom 30.11. bis 06.12.2026" in sitz
    assert 'href="https://example.org/to"' in sitz
    assert "javascript:" not in sitz                                    # nur http(s)-Adressen als Link
    assert "Hauptausschuss" not in sitz
    assert "Frist für Anträge:" not in sitz and "berechnet" not in sitz
    assert "Für Februar 2027 und März 2027 ist noch keine Sitzung erfasst" in sitz
    assert "Einzelne kommende Sitzungen können fehlen" in sitz
    assert f'href="../data/export/{config.STADT}/termine.ics"' in sitz
    assert "Ratsinformationssystem" in sitz and "mündlich zugesagt" in sitz


def test_vorgangsseite_verlinkt(tmp_path):
    from pipeline.export import slug
    site = _site(tmp_path)
    aktuellseiten.write(site, "https://example.org/", lambda *a: a[4])
    neu = (site / "neu-eingereicht" / "index.html").read_text(encoding="utf-8")
    assert f'<a class="akts-titel" href="../vorgang/{slug("VO/0300/26")}/">Titel VO/0300/26</a>' in neu


def test_ohne_daten_keine_seiten(tmp_path):
    assert aktuellseiten.write(Path(tmp_path), "https://example.org/", None) == []
