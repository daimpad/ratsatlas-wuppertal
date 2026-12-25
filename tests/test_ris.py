"""Abgeleitete Adresse im Ratsinformationssystem (pipeline/ris.py, Entscheidung 25.12.2026). Ohne Netz."""
import json
import sqlite3

import pytest

from pipeline import build, config, export, ris, sessionnet

B = "http://oparl.wuppertal.de/oparl/bodies/0001"


@pytest.mark.parametrize("nr", ["23984", "28050", "31364", "31401", "31816", "34860"])   # Belege im Kopf von ris.py
def test_adresse_aus_kennung(nr):
    ziel = f"https://ris.wuppertal.de/vo0050.asp?__kvonr={nr}"
    assert ris.vorlage(f"{B}/papers/vo/{nr}") == ziel
    assert ris.vorlage(f"{B}/papers/vo/{nr}".replace("http://", "https://")) == ziel


@pytest.mark.parametrize("kennung", [None, "", f"{B}/papers/31401", f"{B}/papers/vo/", f"{B}/papers/vo/31401/x",
                                     f"{B}/papers/vo/31401?a=1", f"{B}/meetings/24593", f"{B}/papers/vo/3140a",
                                     "http://example.org/oparl/bodies/0001/papers/vo/31401"])
def test_andere_kennungen_ohne_adresse(kennung):
    assert ris.vorlage(kennung) is None


def test_abgeleitet_nur_bei_eigener_adresse():
    k = f"{B}/papers/vo/31401"
    assert ris.abgeleitet(k, ris.vorlage(k)) is True
    assert ris.abgeleitet(k, "https://example.org/quelle") is False and ris.abgeleitet(k, None) is False


def test_aufbau_und_export_ergaenzen_nur_fehlende_adressen(oparl, monkeypatch):
    """Vorlage 1 bringt `web` aus der Quelle mit und behält es; die übrigen erhalten die abgeleitete Adresse."""
    monkeypatch.setattr(config, "RIS_KENNUNG", r".*/papers/(\d+)")
    oparl.papers[0]["web"] = "https://example.org/quelle"
    sessionnet.fetch_all()
    build.build()
    export.export()
    db = sqlite3.connect(config.DB)
    web = {i.rsplit("/", 1)[1]: w for i, w in db.execute("SELECT id, web FROM paper")}
    db.close()
    assert len(web) > 1 and web.pop("1") == "https://example.org/quelle"
    assert all(w == config.RIS_VORLAGE.format(n) for n, w in web.items())
    gesehen = {}
    for f in (config.EXPORT / config.STADT).rglob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for p in (d.get("papers") or [] if isinstance(d, dict) else []):
            if isinstance(p, dict) and "web_abgeleitet" in p:
                gesehen[p["source_object"].rsplit("/", 1)[1]] = p["web_abgeleitet"]
    assert gesehen.pop("1") is False and gesehen and all(gesehen.values())
