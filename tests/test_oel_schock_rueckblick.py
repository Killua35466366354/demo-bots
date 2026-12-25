"""Rückblick zur Lesevorschrift des Übungs-Bots oel-schock: Lesestoff, was neu ist, und das Siegel. Ohne Kurse."""
import pandas as pd
import pytest

from suche import oel_schock_rueckblick as m
from suche.runde1 import journal_lines, last_value, sha256_text


def _d(*zeilen):
    return pd.DataFrame([dict(tag=pd.Timestamp(t), stufe=s, ort=m.ort(s, o)) for t, s, o in zeilen])


def test_siegel():
    assert last_value(journal_lines(), m.KEY) == sha256_text(m.VORAB.read_text(encoding="utf-8"))


def test_neu_ist_nur_was_dreissig_tage_ruhte():
    d = _d(("2024-04-01", "ANGRIFF", "IRN-ISR"), ("2024-04-10", "ANGRIFF", "ISR-IRN"), ("2024-05-10", "ANGRIFF", "IRN-ISR"),
           ("2024-06-10", "ANGRIFF", "IRN-ISR"), ("2024-04-05", "ANGRIFF", "IRN-SAU"), ("2024-04-05", "ANLAGE", "SAU"))
    n = m.neue_tage(d, d, "2018-02-01")
    assert [(str(t.date()), s, o) for t, s, o in n.itertuples(index=False)] == [
        ("2024-04-01", "ANGRIFF", "IRN-ISR"), ("2024-04-05", "ANGRIFF", "IRN-SAU"), ("2024-04-05", "ANLAGE", "SAU"),
        ("2024-06-10", "ANGRIFF", "IRN-ISR")]                    # 10.04. bis 10.05. sind genau 30 Tage, also noch nicht neu


def test_das_gedaechtnis_des_anderen_lesers_sperrt():
    n = m.neue_tage(_d(("2024-04-20", "SEEWEG", "HORMUS")), _d(("2024-04-20", "SEEWEG", "HORMUS"), ("2024-04-02", "SEEWEG", "HORMUS")), "2018-02-01")
    assert n.empty


def test_ukraine_zaehlt_nur_am_ersten_tag_und_vorgeschichte_fehlt_im_januar_2018():
    d = _d(("2022-02-24", "ANGRIFF", "RUS-UKR"), ("2023-01-14", "ANGRIFF", "UKR-RUS"), ("2018-01-20", "ANLAGE", "IRQ"))
    assert [str(t.date()) for t in m.neue_tage(d, d, "2018-02-01")["tag"]] == ["2022-02-24"]


@pytest.mark.parametrize("zeile, ja", [
    ("- Iran launches ballistic missiles at Israel.", True), ("- An oil tanker is seized off Singapore.", True),
    ("- Russia shells Kharkiv in Ukraine.", False), ("- Saudi Arabia hosts a football match.", False),
    ("- Russia launches a full-scale invasion of Ukraine.", True), ("- An earthquake kills ten people in Peru.", False)])
def test_lesestoff_nimmt_nur_zeilen_mit_oel_oder_oelland_und_tat(zeile, ja):
    assert m.zeile_passt(zeile) is ja


def test_fremde_stufe_bricht_ab(tmp_path):
    (tmp_path / "x.csv").write_text("nr,stufe,ort\n1,DROHUNG,IRN\n")
    with pytest.raises(SystemExit):
        m.lade_leser(tmp_path / "x.csv", pd.DataFrame({"nr": [1], "pid": ["a"], "tag": ["2024-01-01"]}))
