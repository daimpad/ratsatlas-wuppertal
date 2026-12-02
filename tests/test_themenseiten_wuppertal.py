"""Die neun weiteren Wuppertaler Themenseiten (pipeline/themenseiten/*_wuppertal.py, Gerüst wuppertal.py),
Freigabe je Seite (config.THEMENSEITEN) und Haushalt je Thema; Entscheidung 01.12.2026 (CLAUDE.md 9). Ohne Netz,
erfundene Vorlagen; die Fälle in test_pruefung_* stammen aus den Prüfbögen (inventur/themen_<thema>_pruefbogen.tsv)."""
import pytest

from pipeline import config, dossier, themenseiten, topics
from pipeline.themenseiten import WUPPERTAL

SEITEN = {t.key: t for t in WUPPERTAL}
BETEILIGUNG = "403.5 Beteiligungsmanagement"


@pytest.fixture(autouse=True)
def wuppertal(monkeypatch):
    monkeypatch.setattr(topics, "WUPPERTAL", True)


def vorlage(name, amt=None, gremien=(), datum="2026-03-01"):
    p = {"reference": "VO/0001/26", "date": datum, "name": name, "amt": amt,
         "process": [{"gremium": g} for g in gremien], "responsibility": [{"label": amt, "name": amt}] if amt else []}
    p["themes"] = topics.themes(p)
    return p


def strang(key, name, **kw):
    kw.setdefault("amt", BETEILIGUNG if key == "wirtschaft" and "Gründung" in name else None)
    z = dossier.zuordnen(SEITEN[key], vorlage(name, **kw))
    return z and z[0]


def test_zehn_seiten_wie_die_themen():
    assert [t.key for t in WUPPERTAL] == [k for k, _ in topics.THEMES]
    assert len({t.pfad for t in WUPPERTAL}) == 10 and all(t.pfad.startswith("thema/") for t in WUPPERTAL)
    for t in WUPPERTAL:
        assert t.straenge[-1][0] == "weitere" and t.seit == "2025-11-01" and t.frueher_ab == "2020-01-01"
        assert "Bonn" not in t.lead + t.seo_text + " ".join(s[2] for s in t.straenge)
        assert {s[0] for s in t.straenge} == set(t.punkt_straenge)


def test_freigabe_je_seite():
    assert config.THEMENSEITEN == {"verkehr"}          # Vorgabe ohne Umgebungsvariable
    assert [t.key for t in themenseiten.ALLE] == ["verkehr"]
    assert {t.key for t in themenseiten.ENTWUERFE} == set(SEITEN) - {"verkehr"}


def test_haushalt_je_thema(monkeypatch):
    erwartet = {"verkehr": ("54",), "bauen": ("51", "52"), "umwelt": ("53", "55", "56"), "bildung": ("21",),
                "kinder": ("36",), "soziales": ("31", "41"), "kultur": ("25", "42"), "wirtschaft": ("57", "61"),
                "sicherheit": ("12",), "beteiligung": ()}
    assert {k: t.haushalt_pb for k, t in SEITEN.items()} == erwartet
    monkeypatch.setitem(config.ZUSATZTHEMEN, "haushalt", False)
    assert dossier.haushalt_wuppertal(SEITEN["bauen"]) is None
    monkeypatch.setitem(config.ZUSATZTHEMEN, "haushalt", True)
    h = dossier.haushalt_wuppertal(SEITEN["bauen"])
    assert [p["pb"] for p in h] == ["51", "52"]
    for p in h:
        assert set(p["werte"]) == set(dossier.HAUSHALT_SPALTEN)
        assert all(w["betrag"] > 0 and w["seite"] > 0 for w in p["werte"].values())
    assert dossier.haushalt_wuppertal(SEITEN["beteiligung"]) is None
    html = dossier._haushalt_wuppertal(SEITEN["bauen"], "../../")
    assert 'href="../../haushalt/#pb-51"' in html and "Lizenz des Dokuments offen" in html and "Mio. €" in html


@pytest.mark.parametrize("key, titel, erwartet", [
    ("bauen", "Bebauungsplan 9999 - Musterweg -", "bebauungsplan"),
    ("bauen", "Kurzzeitvermietung und Zweckentfremdung von Wohnraum", "wohnraum"),
    ("umwelt", "Umstellung der Grünflächen auf hitzeangepasste Wildpflanzen", "gruen"),
    ("umwelt", "Trinkwasserbrunnen am Musterplatz", "anpassung"),
    ("bildung", "Fortführung des Ausbaus von OGS-Plätzen", "plaetze"),
    ("bildung", "Errichtung einer temporären Lehrküche für die Mustergesamtschule", "bau"),
    ("kultur", "Eintrittspreise der Wuppertaler Bühnen", "buehnen"),
    ("kultur", "Erhöhung der Feriensportgebühren", "sport"),
    ("wirtschaft", "Jahresabschluss 2025 der Stadtsparkasse Wuppertal", "gesellschaften"),
    ("wirtschaft", "Schloss Muster: Gründung einer gGmbH", "gesellschaften"),
    ("wirtschaft", "Zukunft des Grundstücks Musterstraße", "liegenschaften"),
    ("sicherheit", "Ausweisung von Feuerwerksverbotszonen", "ordnung"),
    ("beteiligung", "Bürgerantrag gem. § 24 GO NRW - Tempo 30 Musterstraße", "buergerantraege"),
    ("beteiligung", "Einschränkungen bei der Sprachförderung", "integration"),
])
def test_pruefung_straenge(key, titel, erwartet):
    assert strang(key, titel) == erwartet


def test_pruefung_fehltreffer():
    # „Katernberger Schulweg“ ist eine Straße; „Bildung des …beirates“ ist kein Bildungsthema
    assert strang("bildung", "Unfallhäufigkeit in der Straße Katernberger Schulweg") is None
    assert strang("bildung", "Bildung des Planungsbeirates für die Bundesgartenschau") is None
    # „Rhein-Ruhr-Wupper“ ist kein Gewässer; „Internationaler Tag“ ist keine Städtepartnerschaft
    assert strang("umwelt", "Ergebnisse der Abfallwirtschaft Rhein-Ruhr-Wupper") == "abfall"
    assert strang("beteiligung", "Bericht zum Internationalen Frauentag") is None
    # barrierefreie Bushaltestellen gehören zu Verkehr, nicht zu Soziales
    assert strang("soziales", "Barrierefreier Ausbau der Bushaltestelle Musterstraße") is None
    assert strang("soziales", "Standardisierung von Piktogrammen zur Barrierefreiheit") == "senioren"


@pytest.mark.parametrize("titel", ["Verpflichtung der Mitglieder des Jugendhilfeausschusses",
                                   "Neubesetzung Beirat Bürgerbeteiligung",
                                   "Abberufung und Bestellung eines Mitglieds des Aufsichtsrates",
                                   "Wahl einer/eines Vertreterin/Vertreters des Integrationsausschusses",
                                   "Bennenung eines stv. sachkundigen Bürgers und Gremienbesetzung",
                                   "Wahl eines Beigeordneten für den Geschäftsbereich Kultur und Sport"])
def test_formalia_auf_keiner_seite(titel):
    for t in WUPPERTAL:
        assert t.ausschluss.search(titel), (t.key, titel)


def test_querschnitt_ohne_gremiumsthema():
    vier = ["Ausschuss für Kultur", "Sportausschuss", "Jugendhilfeausschuss", "Ausschuss für Schule und Bildung"]
    assert vorlage("Einbringung des Haushaltssicherungskonzeptes", gremien=vier)["themes"] \
        == [{"theme": "wirtschaft", "method": "stichwort", "evidence": "haushalt", "confidence": "niedrig"}]
    # Gegenprobe: drei Fachausschüsse vergeben ihr Thema weiter
    assert {x["theme"] for x in vorlage("Bericht", gremien=vier[:3])["themes"]} == {"kultur", "kinder"}


def test_zweite_stichprobe_ohne_geprueftes(tmp_path):
    """Zweite, unabhängige Stichprobe (explore/themen_stichprobe_zwei.py): schon geprüfte Vorlagen werden weder je
    Strang noch in der Gegenprobe gezogen; zusätzliche Spalten für Vorschläge."""
    import csv
    import sqlite3
    from pipeline import build
    db_pfad = tmp_path / "t.sqlite"
    db = sqlite3.connect(db_pfad)
    db.executescript(build.SCHEMA)
    spalten = {r[1] for r in db.execute("PRAGMA table_info(paper)")}
    zeilen = [("VO/0001/26", "Ampel Musterstraße"), ("VO/0002/26", "Ampel Beispielweg"),
              ("VO/0003/26", "Busspur Musterplatz"), ("VO/0004/26", "Busspur Beispielplatz")]
    for i, (ref, name) in enumerate(zeilen, 1):
        werte = {"id": f"p{i}", "reference": ref, "date": "2026-03-01", "name": name, "paper_type": "Antrag"}
        werte = {k: v for k, v in werte.items() if k in spalten}
        db.execute(f"INSERT INTO paper ({','.join(werte)}) VALUES ({','.join('?' * len(werte))})", list(werte.values()))
    db.commit()
    db.close()
    t = SEITEN["verkehr"]
    vorlage_ = {"reference": "VO/0001/26", "date": "2026-03-01", "paper_type": "Antrag", "name": "Ampel Musterstraße",
                "web": None, "grund": "Titel"}
    d = {"straenge": [{"key": t.straenge[0][0], "titel": "Strang", "vorlagen": [
        vorlage_, {**vorlage_, "reference": "VO/0002/26", "name": "Ampel Beispielweg"}]}]}
    out = tmp_path / "bogen.tsv"
    dossier.stichprobe(t, out=out, seed=1, db_path=db_pfad, ohne_refs={"VO/0001/26", "VO/0003/26"}, d=d,
                       spalten_zusatz=("vorschlag_urteil",))
    with out.open(encoding="utf-8") as f:
        bogen = list(csv.DictReader(f, delimiter="\t"))
    refs = {z["drucksache"] for z in bogen}
    assert "VO/0001/26" not in refs and "VO/0003/26" not in refs and "VO/0002/26" in refs
    assert all("vorschlag_urteil" in z for z in bogen)
