"""Beschreibungen der Themenseiten (thema/<name>/): je Thema eine Datei mit Regeln, Bahnen und Texten.
Daten, Seite, Prozessbild, Kalender, Feed und Bild zum Teilen erzeugen pipeline/dossier.py und
pipeline/prozessbild.py für alle Themen gleich. Ein neues Thema erscheint erst nach Prüfung von Hand
(Phase 0, Regelentwurf, Prüfbogen; Vorgehen wie kultur/)."""
from . import digital, kinder, klima, kultur, schule, sicherheit, soziales, verkehr, verkehr_wuppertal, wirtschaft, wohnen

# Bonner Themenseiten (Regeln mit Bonner Ämtern, Gremien und Haushaltszeilen): bleiben im Code, erscheinen in Wuppertal
# nicht (CLAUDE.md 9, 09.11.2026 und 30.11.2026)
BONN = [kultur.THEMA, verkehr.THEMA, schule.THEMA, wohnen.THEMA, klima.THEMA, kinder.THEMA, soziales.THEMA,
        sicherheit.THEMA, wirtschaft.THEMA, digital.THEMA]
# Wuppertal: Pilot „Verkehr und Mobilität“ (Plan freigegeben 30.11.2026); erscheint nur mit dem Zusatzthema
# „themenseiten“ und braucht die Wuppertaler Themenzuordnung (config.THEMEN_WUPPERTAL)
ALLE = [verkehr_wuppertal.THEMA]
ENTWUERFE = []  # nur Prüfbogen (python -m pipeline <key>-stichprobe), keine Seite, kein Export
