"""Adresse einer Vorlage im Ratsinformationssystem (ris.wuppertal.de), abgeleitet aus ihrer Kennung.

Die Vorlagen der Schnittstelle tragen in Wuppertal kein Feld `web`; der Link „Original im Ratsinformationssystem“ fehlte
deshalb. Die Zahl am Ende der OParl-Kennung („…/papers/vo/31401“) ist die Nummer, unter der SessionNet dieselbe Vorlage
zeigt (`vo0050.asp?__kvonr=31401`). Beleg (25.12.2026): sechs Vorlagen von 2020 bis 2026, deren Nummer und Adresse
öffentlich zusammen genannt sind, stimmen mit den Kennungen des Abrufs überein (Nummer der Vorlage → kvonr):
VO/0380/20 → 23984, VO/1244/22 → 28050, VO/0189/24/Erg → 31364, VO/0224/24 → 31401, VO/0614/24 → 31816,
VO/0425/25/1-Neuf. → 34860 (njuuz.de; VO/0189/24/Erg aus einer Websuche). Kein Abruf von ris.wuppertal.de.

Nur ergänzt, wo die Quelle kein `web` liefert, und im Export als abgeleitet gekennzeichnet (`web_abgeleitet`).
Sitzungen erhalten keinen abgeleiteten Link: Dafür gibt es noch keinen Beleg. Abweichung für den gemeinsamen Kern: Bonn
und Köln erhalten `web` aus der Quelle bzw. haben ein anderes Muster (config.RIS_KENNUNG, config.RIS_VORLAGE)."""
import re

from . import config


def vorlage(kennung):
    """Adresse der Vorlage im Ratsinformationssystem oder None, wenn die Kennung nicht dem Muster folgt."""
    treffer = re.fullmatch(config.RIS_KENNUNG, kennung or "")
    return config.RIS_VORLAGE.format(treffer.group(1)) if treffer else None


def abgeleitet(kennung, web):
    """True, wenn `web` die hier abgeleitete Adresse ist (und nicht aus der Quelle stammt)."""
    return bool(web) and web == vorlage(kennung)
