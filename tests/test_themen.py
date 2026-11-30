"""Themenzuordnung (pipeline/topics.py) für Wuppertal.

Entscheidung 30.11.2026 (CLAUDE.md 9): Die Bonner Ämtertabelle ist abgeschaltet, weil sie die ersten zwei Ziffern
Wuppertaler Bezeichnungen als Bonner Amtsnummern las. Bis zur geprüften Wuppertaler Zuordnung kommen Themen nur aus
Gremium und Stichwort."""
from pipeline import topics


def test_keine_bonner_amtsnummern_fuer_wuppertaler_stellen():
    # Bezeichnungen aus explore/ergebnisse/aemter.tsv, die mit der Bonner Tabelle falsch zugeordnet wurden
    for label in ("403.5 Beteiligungsmanagement", "201 Sozialamt", "209 - Sport- und Bäderamt",
                  "404 - Haupt- und Personalamt", "402 - Amt für Informationstechnik und Digitalisierung",
                  "214 - Stadtbibliothek", "Ressort 104 - Straßen und Verkehr"):
        assert topics._amt_theme(label, label) is None, label


def test_themen_aus_gremium_und_stichwort_bleiben():
    p = {"responsibility": [{"label": "403.5 Beteiligungsmanagement", "name": "403.5 Beteiligungsmanagement"}],
         "process": [{"gremium": "Ausschuss für Verkehr"}, {"gremium": "Rat der Stadt Wuppertal"}],
         "name": "Neubau eines Radwegs an der Probestraße"}
    th = topics.themes(p)
    assert [t["theme"] for t in th] == ["verkehr", "bauen"]
    assert th[0] == {"theme": "verkehr", "method": "gremium", "evidence": "Ausschuss für Verkehr", "confidence": "mittel"}
    assert th[1]["method"] == "stichwort"
    assert not any(t["method"] == "amt" for t in th)
