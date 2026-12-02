"""Beschreibungen der Themenseiten (thema/<name>/): je Thema eine Datei mit Regeln, Bahnen und Texten.
Daten, Seite, Prozessbild, Kalender, Feed und Bild zum Teilen erzeugen pipeline/dossier.py und
pipeline/prozessbild.py für alle Themen gleich. Ein neues Thema erscheint erst nach Prüfung von Hand
(Phase 0, Regelentwurf, Prüfbogen; Vorgehen wie kultur/)."""
from .. import config
from . import (beteiligung_wuppertal, bildung_wuppertal, bauen_wuppertal, digital, kinder, kinder_wuppertal, klima,
               kultur, kultur_wuppertal, schule, sicherheit, sicherheit_wuppertal, soziales, soziales_wuppertal,
               umwelt_wuppertal, verkehr, verkehr_wuppertal, wirtschaft, wirtschaft_wuppertal, wohnen)

# Bonner Themenseiten (Regeln mit Bonner Ämtern, Gremien und Haushaltszeilen): bleiben im Code, erscheinen in Wuppertal
# nicht (CLAUDE.md 9, 09.11.2026 und 30.11.2026)
BONN = [kultur.THEMA, verkehr.THEMA, schule.THEMA, wohnen.THEMA, klima.THEMA, kinder.THEMA, soziales.THEMA,
        sicherheit.THEMA, wirtschaft.THEMA, digital.THEMA]
# Wuppertal: alle zehn Themen der Themenzuordnung (Pilot „Verkehr und Mobilität“ 30.11.2026, die übrigen neun
# 01.12.2026), in der Reihenfolge von topics.THEMES. Sie erscheinen nur mit dem Zusatzthema „themenseiten“, brauchen die
# Wuppertaler Themenzuordnung (config.THEMEN_WUPPERTAL) und je Seite die Freigabe nach der Prüfung von Hand
# (config.THEMENSEITEN)
WUPPERTAL = [verkehr_wuppertal.THEMA, bauen_wuppertal.THEMA, umwelt_wuppertal.THEMA, bildung_wuppertal.THEMA,
             kinder_wuppertal.THEMA, soziales_wuppertal.THEMA, kultur_wuppertal.THEMA, wirtschaft_wuppertal.THEMA,
             sicherheit_wuppertal.THEMA, beteiligung_wuppertal.THEMA]
_unbekannt = config.THEMENSEITEN - {t.key for t in WUPPERTAL}
if _unbekannt:
    raise SystemExit(f"RATSATLAS_THEMENSEITEN: unbekannte Themenseite {sorted(_unbekannt)}")
ALLE = [t for t in WUPPERTAL if t.key in config.THEMENSEITEN]
ENTWUERFE = [t for t in WUPPERTAL if t.key not in config.THEMENSEITEN]  # nur Prüfbogen, keine Seite, kein Export
