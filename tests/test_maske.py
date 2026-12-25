"""Namen von Privatpersonen in Titeln (maske.OHNE_NAME, Entscheidung 25.12.2026). Nur erfundene Namen; keine Anfrage."""
import json

import pytest

from pipeline import check, maske

REF = next(iter(sorted(maske.OHNE_NAME)))


@pytest.mark.parametrize("name", ["Herrn E. Mustermann", "Frau Dr. Erika Muster-Mann", "Herrn Max von der Muster",
                                  "Herr Mustermann"])
def test_name_ausgelassen(name):
    m = maske.Maske([], [])
    for ref in (REF, REF + "/1-Neuf."):
        assert m(f"Schenkung einer Bank durch {name}", ref) == "Schenkung einer Bank durch [Name ausgelassen]"
    assert m(f"Schenkung durch {name} - Annahme", REF) == "Schenkung durch [Name ausgelassen] - Annahme"


def test_andere_vorlagen_unveraendert():
    """Personen in Amt oder Mandat bleiben genannt: Die Regel gilt nur für einzelne Vorlagen."""
    m = maske.Maske([], [])
    titel = "Anfrage von Frau Stadtverordneter Mustermann"
    assert m(titel, "VO/0001/20") == titel and not m.offen(titel, "VO/0001/20")
    assert m(titel, None) == titel and m(None, REF) is None


def test_name_und_hausnummer():
    assert maske.Maske([REF], [])("Bürgerantrag von Frau Mustermann, Musterstraße 12", REF) == (
        "Bürgerantrag von [Name ausgelassen], Musterstraße [Hausnummer ausgelassen]")


def test_pruefung_findet_namen(tmp_path):
    m = maske.Maske([], [])
    titel = "Schenkung durch Herrn Mustermann"
    (tmp_path / "suche.json").write_text(json.dumps({"rows": [[REF, titel], ["VO/0001/20", titel]]}), encoding="utf-8")
    assert check.titel_mit_hausnummer(m, tmp_path) == [REF]
    (tmp_path / "suche.json").write_text(json.dumps({"rows": [[REF, m(titel, REF)]]}), encoding="utf-8")
    assert check.titel_mit_hausnummer(m, tmp_path) == []
