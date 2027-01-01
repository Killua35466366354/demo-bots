"""Kursdateien und Trade-Listen (suche/kurse.py), alles mit erfundenen Kursen. Dazu die Sperre gegen neue Programme, die
Kerzen an kurse.lade vorbei laden (Vorschlag VK-50 des Verbesserungs-Komitees)."""
import ast
import hashlib
import pathlib
import warnings

import pandas as pd
import pytest

from suche import kurse

ROOT = pathlib.Path(__file__).resolve().parent.parent
NY = "America/New_York"
# Alte Programme, die Kursdateien selbst lesen. Sie gehören zu fertigen, meist versiegelten Rechnungen und bleiben, wie sie sind.
# Hier kommt nichts dazu: Ein neues Programm nimmt kurse.lade.
ALT = {f"suche/{n}.py" for n in (
    "angehensweisen", "ausstiege_kern", "daten", "gold_matrix", "gold_zonen", "markt_regime", "opens", "pine5m", "pine5m_abfang4h",
    "pine5m_konto5", "pine5m_pruefer", "rettung_stops", "rueckblick_daten", "runde1", "scalping", "scalping2", "scalping_opens",
    "schatten", "schatten_quelle", "vier_fragen", "wechsler")}
# Ladefunktionen, die die Dateizeit ungeändert weitergeben
ROHE_LADER = {("daten", "read_bars"), ("pine5m", "lade"), ("scalping", "lade"), ("opens", "lade"), ("ausstiege_kern", "lade_5min")}


def woche(ab_uhr: int, von="2024-01-01", bis="2025-01-01") -> pd.DatetimeIndex:
    """Echtes UTC alle 5 Minuten, Handel von Sonntag `ab_uhr` bis Freitag 17 Uhr New York."""
    t = pd.date_range(von, bis, freq="5min", tz="UTC", inclusive="left").tz_convert(NY)
    tag, h = t.weekday, t.hour
    offen = ~((tag == 5) | ((tag == 4) & (h >= 17)) | ((tag == 6) & (h < ab_uhr)))
    return t[offen].tz_convert("UTC").tz_localize(None)


def dateizeit(utc: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return utc.tz_localize("UTC").tz_convert("Europe/Athens").tz_localize(None) - pd.Timedelta(hours=2)


def datei(ordner, symbol, zeiten):
    pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": range(len(zeiten))},
                 index=pd.Index(zeiten, name="utc")).to_csv(ordner / f"{symbol}_5min.csv.gz")


def test_im_sommer_eine_stunde_frueher_im_winter_gleich():
    z = kurse.echtes_utc(pd.to_datetime(["2025-07-01 13:30", "2025-01-15 13:30"]))
    assert list(z) == list(pd.to_datetime(["2025-07-01 12:30", "2025-01-15 13:30"]))


@pytest.mark.parametrize("symbol,ab", [("EURUSD", 17), ("XAUUSD", 18), ("SPXUSD", 18)])
def test_lade_gibt_echtes_utc_zurueck(tmp_path, symbol, ab):
    echt = woche(ab)
    datei(tmp_path, symbol, dateizeit(echt))
    d = kurse.lade(symbol, ordner=tmp_path)
    assert d.index.equals(echt.rename("utc"))
    assert list(d["close"]) == list(range(len(echt)))           # jede Kerze behält ihre eigenen Werte


@pytest.mark.parametrize("symbol,ab", [("EURUSD", 17), ("XAUUSD", 18)])
def test_eine_schon_umgerechnete_datei_faellt_auf(tmp_path, symbol, ab):
    """Doppelt umgerechnet wäre der Sommer eine Stunde zu früh."""
    datei(tmp_path, symbol, woche(ab))
    with pytest.raises(kurse.FalscheDaten, match="im Sommer"):
        kurse.lade(symbol, ordner=tmp_path)


def test_rohe_dateizeit_faellt_bei_der_uhrprobe_auf():
    with pytest.raises(kurse.FalscheDaten, match="im Sommer"):
        kurse.pruefe_uhr(dateizeit(woche(18)), "XAUUSD")
    kurse.pruefe_uhr(woche(18), "XAUUSD")


def mit_feiertagen(z: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Wie an der Börse: Karfreitag zu, Heiligabend ab 13:15 bis Weihnachten 18 Uhr zu, Silvester 17 bis Neujahr 18 Uhr."""
    ny = z.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    zu = [("2024-03-28 17:00", "2024-03-31 18:00"), ("2024-12-24 13:15", "2024-12-25 18:00"), ("2024-12-31 17:00", "2025-01-01 18:00")]
    return z[~sum((ny >= a) & (ny < b) for a, b in zu).astype(bool)]


def ohne(z: pd.DatetimeIndex, von: str, stunden: int) -> pd.DatetimeIndex:
    a = pd.Timestamp(von)
    return z[(z < a) | (z >= a + pd.Timedelta(hours=stunden))]


def test_wochenenden_und_feiertage_sind_keine_loecher():
    z = mit_feiertagen(woche(18, bis="2025-02-01"))
    assert (z.to_series().diff() > pd.Timedelta(hours=70)).any()             # Ostern ist wirklich lang
    assert kurse.loecher(z) == []
    kurse.pruefe_luecken(z, "XAUUSD")


@pytest.mark.parametrize("von,stunden", [
    ("2024-06-12 00:00", 24), ("2024-06-12 14:00", 24), ("2024-06-10 00:00", 24), ("2024-06-14 04:00", 24),   # auch am Wochenrand
    ("2024-11-28 09:55", 33), ("2024-12-26 01:00", 24), ("2024-04-01 00:00", 24)])                            # nach Feiertagen
def test_ein_fehlender_handelstag_faellt_auf(tmp_path, von, stunden):
    z = ohne(mit_feiertagen(woche(18, bis="2025-02-01")), von, stunden)
    (a, b, h), = kurse.loecher(z)
    assert a < pd.Timestamp(von) <= b and h >= 24
    datei(tmp_path, "XAUUSD", dateizeit(z))
    with pytest.raises(kurse.FalscheDaten, match="Stunden Kerzen"):
        kurse.lade("XAUUSD", "2024-07-01", ordner=tmp_path)                  # auch wenn das Loch vor dem Ausschnitt liegt


def test_vor_2024_und_bekannte_loecher_halten_nichts_auf(tmp_path, monkeypatch):
    kurse.pruefe_luecken(ohne(woche(18, "2023-06-01", "2023-08-01"), "2023-07-12", 24), "XAUUSD")
    z = ohne(woche(18, "2024-06-01", "2024-08-01"), "2024-07-10", 24)
    monkeypatch.setitem(kurse.BEKANNTE_LOECHER, "2024-07-09", {"XAUUSD"})
    kurse.pruefe_luecken(z, "XAUUSD")
    with pytest.raises(kurse.FalscheDaten):
        kurse.pruefe_luecken(z, "XAGUSD")
    monkeypatch.setitem(kurse.BEKANNTE_LOECHER, "2024-07-09", None)
    kurse.pruefe_luecken(z, "XAGUSD")


def test_krypto_hat_kein_wochenende():
    z = pd.date_range("2024-06-01", "2024-07-01", freq="5min")
    kurse.pruefe_luecken(z, "BTCUSD")
    with pytest.raises(kurse.FalscheDaten):
        kurse.pruefe_luecken(ohne(z, "2024-06-08", 24), "BTCUSD")             # ein fehlender Samstag


def test_doppelte_kerzen_die_letzte_gilt(tmp_path):
    z = dateizeit(woche(17))
    datei(tmp_path, "EURUSD", z.append(z[:1]))
    d = kurse.lade("EURUSD", ordner=tmp_path)
    assert len(d) == len(z) and d["close"].iloc[0] == len(z)     # die Wiederholung steht am Ende der Datei


def test_von_gehoert_dazu_bis_nicht(tmp_path):
    datei(tmp_path, "EURUSD", dateizeit(woche(17)))
    d = kurse.lade("EURUSD", "2024-07-02", "2024-07-03", ordner=tmp_path)
    assert d.index[0] == pd.Timestamp("2024-07-02") and d.index[-1] == pd.Timestamp("2024-07-02 23:55")


def test_der_fremde_index_in_der_dax_datei_faellt_weg(tmp_path):
    z = woche(18, "2020-06-08", "2024-12-01")[::6]
    datei(tmp_path, "GRXEUR", dateizeit(z))
    d = kurse.lade("GRXEUR", ordner=tmp_path)
    assert not ((d.index >= "2020-06-15") & (d.index < "2023-12-04")).any()
    assert (d.index < "2020-06-15").any() and (d.index >= "2023-12-04").any()
    assert len(kurse.lade("GRXEUR", ordner=tmp_path, dax_luecke=False)) == len(z)


def liste(**anders):
    g = {"id": ["a", "a", "b"], "markt": ["GOLD", "EURUSD", "BTCUSD"],
         "ein": ["2025-07-01 14:00", "2025-07-01 15:00", "2025-07-05 12:00"],
         "aus": ["2025-07-01 21:10", "2025-07-02 15:00", "2025-07-06 12:00"], "r": [1.0, -1.0, 0.5]}
    g.update(anders)
    t = pd.DataFrame(g)
    return t.assign(ein=pd.to_datetime(t["ein"]), aus=pd.to_datetime(t["aus"]))


def test_eine_gute_liste_hat_keinen_fund():
    """Mit dabei: Ausstieg am Ende der letzten Kerze (21:10 UTC ist 17:10 New York) und Krypto am Samstag."""
    assert kurse.fehler_in_liste(liste()) == []


@pytest.mark.parametrize("anders,wort", [
    ({"ein": ["2025-07-01 21:05", "2025-07-01 15:00", "2025-07-05 12:00"], "aus": ["2025-07-02 09:00", "2025-07-02 15:00", "2025-07-06 12:00"]}, "Goldpause"),
    ({"aus": ["2025-07-01 21:30", "2025-07-02 15:00", "2025-07-06 12:00"]}, "Goldpause"),
    ({"ein": ["2025-07-01 14:00", "2025-06-28 15:00", "2025-07-05 12:00"]}, "Wochenende"),
    ({"aus": ["2025-07-01 20:00", "2025-07-01 14:00", "2025-07-06 12:00"]}, "vor ihrem Einstieg"),
    ({"r": [1.0, None, 0.5]}, "ohne Ergebnis"),
    ({"r_brutto": [1.1, -0.9, 0.6], "kosten_r": [0.1, 0.1, 0.05]}, "bei 1 Trades"),
])
def test_jeder_fehler_wird_genannt(anders, wort):
    funde = kurse.fehler_in_liste(liste(**anders))
    assert len(funde) == 1 and wort in funde[0]


def test_doppelte_trades_werden_genannt():
    t = liste()
    assert "1 Trades stehen doppelt" in kurse.fehler_in_liste(pd.concat([t, t.iloc[[0]]], ignore_index=True))[0]


def test_ganze_liste_eine_stunde_spaeter_faellt_auf():
    """So sah der echte Fehler aus: Gold-Trades auf der Dateizeit."""
    ein = pd.date_range("2025-07-01 14:00", periods=20, freq="D")
    ein = ein[ein.weekday < 4]
    gut = pd.DataFrame({"id": "g", "markt": "GOLD", "ein": ein, "aus": ein + pd.Timedelta(hours=6, minutes=45), "r": 1.0})
    assert kurse.fehler_in_liste(gut) == []
    spaet = gut.assign(ein=gut["ein"] + pd.Timedelta(hours=1), aus=gut["aus"] + pd.Timedelta(hours=1))
    assert "Goldpause" in kurse.fehler_in_liste(spaet)[0]


def test_lade_liste_bricht_ab(tmp_path, monkeypatch):
    p = tmp_path / "l.csv"
    liste().to_csv(p, index=False)
    assert len(kurse.lade_liste(p)) == 3
    monkeypatch.setitem(kurse.FALSCHE_LISTEN, hashlib.sha256(p.read_bytes()).hexdigest(), "l.csv")
    with pytest.raises(kurse.FalscheDaten, match="Ersatz"):
        kurse.lade_liste(p)
    liste(r=[1.0, None, 0.5]).to_csv(tmp_path / "m.csv", index=False)
    with pytest.raises(kurse.FalscheDaten, match="ohne Ergebnis"):
        kurse.lade_liste(tmp_path / "m.csv")


def liest_roh(quelltext: str) -> list[str]:
    """Womit ein Programm Kerzen in Dateizeit bekommt: Name einer Kursdatei im Code oder eine der alten Ladefunktionen."""
    baum = ast.parse(quelltext)
    doku = {id(k.body[0].value) for k in ast.walk(baum)
            if isinstance(k, (ast.Module, ast.FunctionDef, ast.ClassDef)) and k.body and isinstance(k.body[0], ast.Expr)}
    modul, funde = {}, []
    for k in ast.walk(baum):
        if isinstance(k, ast.ImportFrom):
            ab = (k.module or "").split(".")[-1]
            for a in k.names:
                modul[a.asname or a.name] = a.name
                if (ab, a.name) in ROHE_LADER:
                    funde.append(f"{ab}.{a.name}")
        elif isinstance(k, ast.Import):
            for a in k.names:
                modul[a.asname or a.name.split(".")[0]] = a.name.split(".")[-1]
    for k in ast.walk(baum):
        if isinstance(k, ast.Constant) and isinstance(k.value, str) and "_5min.csv" in k.value and id(k) not in doku:
            funde.append(k.value)
        if isinstance(k, ast.Attribute):
            basis = k.value.id if isinstance(k.value, ast.Name) else k.value.attr if isinstance(k.value, ast.Attribute) else ""
            if (modul.get(basis, basis), k.attr) in ROHE_LADER:
                funde.append(f"{modul.get(basis, basis)}.{k.attr}")
    return funde


def test_kein_neues_programm_laedt_kerzen_an_kurse_vorbei():
    funde = {}
    for p in sorted([*(ROOT / "suche").rglob("*.py"), *(ROOT / "gold").rglob("*.py")]):
        name = p.relative_to(ROOT).as_posix()
        if name not in ALT | {"suche/kurse.py"} and (f := liest_roh(p.read_text(encoding="utf-8"))):
            funde[name] = f
    assert not funde, f"Die Kursdateien stehen im Sommer eine Stunde zu spät. Bitte suche.kurse.lade nehmen: {funde}"


def test_die_liste_der_alten_programme_wird_nicht_laenger():
    assert len(ALT) == 21 and all((ROOT / n).exists() and liest_roh((ROOT / n).read_text(encoding="utf-8")) for n in ALT)


@pytest.mark.parametrize("text", [
    'import pandas as pd\nd = pd.read_csv(ORDNER / f"{sym}_5min.csv.gz")',
    "from suche import pine5m as p5\nd = p5.lade('XAUUSD')",
    "from suche.daten import read_bars\nd = read_bars(x)",
    "import suche.scalping as sc\nd = sc.lade(x)",
    "import suche.opens\nd = suche.opens.lade(x, y)",
    "from suche import ausstiege_kern\nd = ausstiege_kern.lade_5min('XAUUSD', False)",
])
def test_die_sperre_erkennt_jeden_weg(text):
    assert liest_roh(text)


@pytest.mark.parametrize("text", [
    "from suche import kurse\nd = kurse.lade('XAUUSD')",
    '"""Kerzen aus XAUUSD_5min.csv.gz."""\nx = 1',
    "from suche import pine5m as p5\nm = p5.Markt(spec, d)",
])
def test_die_sperre_laesst_den_rest_in_ruhe(text):
    assert not liest_roh(text)


def jede_zweite_stunde(z: pd.DatetimeIndex, von: str, bis: str) -> pd.DatetimeIndex:
    ny = z.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    return z[~((ny >= von) & (ny < bis) & (ny.hour % 2 == 1) & (ny.hour > 4) & (ny.hour < 20))]


def test_halbe_tage_fallen_auf():
    """Vom 20.02. bis 28.07.2023 fehlte in allen Dateien jede zweite Stunde, und niemand sah es, weil kein ganzer Tag fehlte."""
    z = mit_feiertagen(woche(18))
    kurse.pruefe_luecken(z, "XAUUSD")
    kurse.pruefe_luecken(jede_zweite_stunde(z, "2024-03-04", "2024-03-07"), "XAUUSD")        # drei Tage sind noch kein Muster
    kaputt = jede_zweite_stunde(z, "2024-03-04", "2024-03-16")
    assert kurse.loecher(kaputt) == []
    assert len(kurse.halbe_tage(kaputt)) - len(kurse.halbe_tage(z)) == 10
    with pytest.raises(kurse.FalscheDaten, match="mindestens drei Stunden"):
        kurse.pruefe_luecken(kaputt, "XAUUSD")


def test_die_monate_von_2023_warnen_und_lassen_sich_weglassen(tmp_path):
    echt = woche(18, "2023-01-02", "2024-01-01")
    datei(tmp_path, "XAUUSD", dateizeit(echt))
    with pytest.warns(UserWarning, match="jede zweite Stunde"):
        kurse.lade("XAUUSD", "2023-07-01", ordner=tmp_path)
    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        kurse.lade("XAUUSD", "2023-08-01", ordner=tmp_path)
        kurse.lade("XAUUSD", bis="2023-02-01", ordner=tmp_path)
    t = pd.DataFrame({"ein": ["2023-02-17 15:00", "2023-02-21 15:00", "2023-07-28 15:00", "2023-07-31 15:00"], "r": [1, 2, 3, 4]})
    assert list(kurse.ohne_halbe_tage(t)["r"]) == [1, 4]
