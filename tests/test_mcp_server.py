"""Tests des MCP-Servers mit eigenen Messdaten, ohne Netz und ohne Wechselrichter.

    uv run --with pytest --with "mcp>=1.10,<2" --with pysolarmanv5 --with tzdata pytest tests
"""
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import ingest  # noqa: E402
import mcp_server as srv  # noqa: E402
import pc_collector  # noqa: E402


def ts(text: str) -> int:
    return int(datetime.fromisoformat(text).replace(tzinfo=srv.TZ).timestamp())


def zeile(zeit: str, p: float, e_day: float) -> str:
    return f"{ts(zeit)},{p},230,1,50,20,30,2,30,2,{e_day},800"


@pytest.fixture
def daten(tmp_path, monkeypatch):
    """Messdaten, angelegt mit dem echten Import (ingest.py)."""
    rows = [zeile("2025-06-28T12:00", 100, 0.5), zeile("2025-06-28T12:05", 114, 0.6),
            zeile("2025-06-28T12:20", 60, 0.7), zeile("2025-06-30T13:00", 300, 2.0), zeile("2025-07-01T13:00", 200, 1.5)]
    monkeypatch.setattr(sys, "argv", ["ingest.py", "--data", str(tmp_path), "--rows", ";".join(rows), "--net", "4000,3"])
    assert ingest.main() == 0
    monkeypatch.setattr(srv, "DATEN", str(tmp_path))
    return tmp_path


def test_status(daten):
    m = srv.status()["letzte_messung"]
    assert m["zeit"].startswith("2025-07-01T13:00") and m["leistung_w"] == 200
    assert m["dc_w"] == 120 and m["alter_min"] > 0


def test_ertrag_gruppen(daten):
    e = srv.ertrag()
    assert [z["tag"] for z in e["zeilen"]] == ["2025-06-28", "2025-06-30", "2025-07-01"]
    assert e["summe_kwh"] == 4.2 and e["tage_mit_daten"] == 3 and e["tage_im_zeitraum"] == 4
    assert e["bester_tag"] == {"datum": "2025-06-30", "kwh": 2.0}
    assert e["hoechste_leistung"]["watt"] == 300
    assert [(z["monat"], z["kwh"]) for z in srv.ertrag(gruppierung="monat")["zeilen"]] == [("2025-06", 2.7), ("2025-07", 1.5)]
    # 28.06. ist KW 26, der 30.06. (Montag) und der 01.07. liegen in KW 27
    assert [(z["woche"], z["kwh"]) for z in srv.ertrag(gruppierung="woche")["zeilen"]] == [("2025-W26", 0.7), ("2025-W27", 3.5)]


def test_ertrag_zeitraum(daten):
    e = srv.ertrag("2025-06-29", "2025-06-30")
    assert e["summe_kwh"] == 2.0 and e["tage_im_zeitraum"] == 2 and e["tage_mit_daten"] == 1
    assert srv.ertrag("2024-01-01", "2024-02-01")["tage_mit_daten"] == 0
    with pytest.raises(ValueError):
        srv.ertrag("2025-07-01", "2025-06-01")
    with pytest.raises(ValueError):
        srv.ertrag("1.7.2025")


def test_tagesverlauf(daten):
    v = srv.tagesverlauf("2025-06-28", 15)
    assert [(p["zeit"], p["leistung_w"], p["spitze_w"]) for p in v["punkte"]] == [("12:00", 107, 114), ("12:15", 60, 60)]
    leer = srv.tagesverlauf("2025-06-29")
    assert leer["punkte"] == [] and leer["letzte_tage_mit_daten"][-1] == "2025-07-01"
    for falsch in (0, 241):
        with pytest.raises(ValueError):
            srv.tagesverlauf("2025-06-28", falsch)


def test_verbindung(daten):
    t = srv.verbindung(1)["tage"]
    assert len(t) == 1 and t[0]["upload_ms"] == 4000 and t[0]["verlorene_abfragen"] == 3


def test_live(monkeypatch):
    monkeypatch.delenv("SOLARMONITOR_LOGGER_SN", raising=False)
    with pytest.raises(RuntimeError, match="LOGGER_SN"):
        srv.live_messung()

    register = {60: 12, 63: 7940, 64: 0, 73: 2360, 76: 10, 79: 4989, 86: 2500, 87: 0, 90: 3090,
                109: 300, 110: 45, 111: 310, 112: 44}
    zu = []

    class Stick:
        def __init__(self, ip, sn, **_):
            assert (ip, sn) == ("192.168.0.155", 123)

        def read_holding_registers(self, register_addr, quantity):
            return [register.get(register_addr + k, 0) for k in range(quantity)]

        def disconnect(self):
            zu.append(1)

    monkeypatch.setenv("SOLARMONITOR_LOGGER_SN", "123")
    monkeypatch.delenv("SOLARMONITOR_LOGGER_IP", raising=False)
    monkeypatch.setattr(pc_collector, "PySolarmanV5", Stick)
    m = srv.live_messung()
    assert (m["leistung_w"], m["temperatur_c"], m["ertrag_gesamt_kwh"], m["modul1_v"]) == (250, 20.9, 794, 30)
    assert zu == [1]

    def kaputt(*a, **k):
        raise OSError("timed out")
    monkeypatch.setattr(pc_collector, "PySolarmanV5", kaputt)
    with pytest.raises(RuntimeError, match="antwortet nicht"):
        srv.live_messung()


def test_ueber_mcp(daten):
    """Startet den Server wie ein KI-Programm und ruft jedes Werkzeug auf."""
    async def lauf():
        start = StdioServerParameters(command=sys.executable, args=[str(TOOLS / "mcp_server.py")],
                                      env={"SOLARMONITOR_DATEN": str(daten), "SOLARMONITOR_LOGGER_SN": ""})
        async with stdio_client(start) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            namen = {t.name for t in (await s.list_tools()).tools}
            assert namen == {"status", "ertrag", "tagesverlauf", "verbindung", "live_messung"}
            e = await s.call_tool("ertrag", {"gruppierung": "jahr"})
            assert not e.isError and json.loads(e.content[0].text)["summe_kwh"] == 4.2
            for name, args in (("status", {}), ("verbindung", {}), ("tagesverlauf", {"datum": "2025-06-30"})):
                assert not (await s.call_tool(name, args)).isError
            assert (await s.call_tool("live_messung", {})).isError
            assert (await s.call_tool("ertrag", {"gruppierung": "stunde"})).isError
    asyncio.run(lauf())
