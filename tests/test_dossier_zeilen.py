"""Themenseiten: Vorlagen als kompakte Zeilen (dossier._row, _tabelle, _stand_klasse; nach allris-test @5a54ad2, #252;
Entscheidung 05.12.2026). Erfundene Werte."""
from pipeline import dossier


def _r(**kw):
    return {"reference": "VO/0123/26", "date": "2026-11-20", "name": "Testtitel <Radweg>", "paper_type": "Antrag SPD",
            "gebiet": "ortsteil:testquartier-a", "stand": "in Beratung", "grund": "Wort im Titel „Radweg“",
            "web": "https://example.org/vo", "letzte_beratung": {"gremium": "Rat", "date": "2026-11-25",
                                                                 "result": "vertagt"}, **kw}


def test_stand_klasse():
    assert dossier._stand_klasse("entschieden (Rat)") == "st-ent"
    assert dossier._stand_klasse("in Beratung") == "st-ber"
    assert dossier._stand_klasse("zurückgezogen") == "st-zur"
    assert dossier._stand_klasse("eingebracht") == "st-neu"
    assert dossier._stand_klasse(None) == "st-neu"


def test_zeile_kopf_titel_links_mehr():
    z = dossier._row("../../", _r())
    assert z.startswith('      <li class="vl"><p class="vl-kopf"><span>20.11.2026</span>')
    # Drucksache führt auf die Karte; kein eigener Link „Karte“
    assert '<span class="vl-ref"><a href="../../?gebiet=ortsteil:testquartier-a#VO/0123/26">VO/0123/26</a></span>' in z
    assert ">Karte</a>" not in z
    assert '<span class="vl-stand st-ber">in Beratung</span>' in z
    assert '<p class="vl-titel">Testtitel &lt;Radweg&gt;</p>' in z
    assert '<a href="https://example.org/vo">Original<span class="visually-hidden"> zu VO/0123/26</span></a><details class="vl-mehr"><summary>Mehr</summary>' in z
    assert "<p>Rat 25.11.2026: vertagt</p>" in z and "<p>Grund: Wort im Titel „Radweg“</p>" in z


def test_zeile_ohne_original_ohne_stand():
    z = dossier._row("../../", _r(web=None, stand=None, letzte_beratung=None))
    assert "Original" not in z and "vl-stand" not in z
    assert '<div class="vl-links"><details class="vl-mehr">' in z


def test_tabelle_als_liste():
    assert dossier._tabelle("x") == '    <ol class="vliste">\nx\n    </ol>'
