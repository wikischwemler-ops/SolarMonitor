# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.10,<2", "pysolarmanv5>=3,<4", "tzdata"]
# ///
"""MCP-Server fuer SolarMonitor: Messwerte und Ertraege des Balkonkraftwerks fuer KI-Assistenten (nur lesend).

Umgebung (alles optional):
  SOLARMONITOR_DATEN      Ordner docs/data oder Webadresse davon; Standard: aktueller Stand auf GitHub
  SOLARMONITOR_LOGGER_SN  WIFI-Nummer des Wechselrichter-Sticks, nur fuer live_messung noetig
  SOLARMONITOR_LOGGER_IP  Adresse des Sticks im Heimnetz (Standard 192.168.0.155)
Start: uv run --script tools/mcp_server.py
"""
from __future__ import annotations

import csv
import io
import json
import os
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

STANDARD = "https://raw.githubusercontent.com/wikischwemler-ops/SolarMonitor/main/docs/data"
DATEN = os.environ.get("SOLARMONITOR_DATEN") or STANDARD
TZ = ZoneInfo("Europe/Berlin")
CACHE_S = 60
MAX_PUNKTE = 500
LESEN = ToolAnnotations(readOnlyHint=True)

mcp = FastMCP("solarmonitor", instructions=(
    "Balkonkraftwerk mit Wechselrichter Bosswerk BW-MI600 (max. 600 W) und zwei Modulen. Leistung in W, Ertrag in kWh, "
    "Zeiten in Ortszeit Europe/Berlin. An Tagen ohne Datei wurde nichts aufgezeichnet; das bedeutet nicht 0 kWh."))
_cache: dict[str, tuple[float, str | None]] = {}


def _lesen(pfad: str) -> str | None:
    """Inhalt einer Datei unter docs/data, None wenn es sie nicht gibt."""
    if not DATEN.startswith(("http://", "https://")):
        datei = Path(DATEN) / pfad
        return datei.read_text(encoding="utf-8") if datei.is_file() else None
    alt = _cache.get(pfad)
    if alt and time.monotonic() - alt[0] < CACHE_S:
        return alt[1]
    anfrage = urllib.request.Request(f"{DATEN.rstrip('/')}/{pfad}", headers={"User-Agent": "SolarMonitor-MCP"})
    try:
        with urllib.request.urlopen(anfrage, timeout=20) as antwort:
            text = antwort.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise RuntimeError(f"Messdaten nicht abrufbar: HTTP {e.code}") from None
        text = None
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError(f"Messdaten nicht abrufbar: {getattr(e, 'reason', e)}") from None
    _cache[pfad] = (time.monotonic(), text)
    return text


def _zusammenfassung() -> dict:
    text = _lesen("summary.json")
    if text is None:
        raise RuntimeError(f"summary.json fehlt unter {DATEN}")
    return json.loads(text)


def _zeit(ts: float) -> str:
    return datetime.fromtimestamp(ts, TZ).isoformat(timespec="seconds")


def _datum(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(f"Datum als JJJJ-MM-TT angeben, nicht {text!r}") from None


def _messung(r: dict) -> dict:
    """Messzeile mit sprechenden Namen; dc_w und Wirkungsgrad sind berechnet."""
    dc = r["u1"] * r["i1"] + r["u2"] * r["i2"]
    return {
        "zeit": _zeit(r["ts"]), "leistung_w": r["p"], "netz_v": r["u"], "netz_a": r["i"], "netz_hz": r["f"],
        "temperatur_c": r["t"], "modul1_v": r["u1"], "modul1_a": r["i1"], "modul2_v": r["u2"], "modul2_a": r["i2"],
        "dc_w": round(dc, 1), "wirkungsgrad_prozent": round(100 * r["p"] / dc, 1) if dc >= 20 else None,
        "ertrag_heute_kwh": r["e_day"], "ertrag_gesamt_kwh": r["e_total"],
    }


@mcp.tool(annotations=LESEN)
def status() -> dict:
    """Letzte gespeicherte Messung (Leistung, Module, Netz, Temperatur, Ertrag) mit ihrem Alter, Gesamtertrag
    und Lebenszeichen des ESP32. Bei grossem Alter ist die Leistung nicht die aktuelle; dann live_messung verwenden."""
    s = _zusammenfassung()
    jetzt = time.time()
    aus: dict = {"gesamtertrag_kwh": s.get("total_kwh"), "letzte_messung": None, "esp32": None}
    if letzte := s.get("latest"):
        aus["letzte_messung"] = {**_messung(letzte), "alter_min": round((jetzt - letzte["ts"]) / 60)}
    if esp := s.get("esp"):
        aus["esp32"] = {"zuletzt_gemeldet": _zeit(esp["ts"]), "alter_min": round((jetzt - esp["ts"]) / 60),
                        "wlan_dbm": esp.get("rssi"), "fehlversuche": esp.get("fails"), "nachtbetrieb": esp.get("night")}
    return aus


def _gruppe(tag: str, art: str) -> str:
    if art == "woche":
        jahr, kw, _ = date.fromisoformat(tag).isocalendar()
        return f"{jahr}-W{kw:02d}"
    return {"tag": tag, "monat": tag[:7], "jahr": tag[:4]}[art]


@mcp.tool(annotations=LESEN)
def ertrag(von: str | None = None, bis: str | None = None,
           gruppierung: Literal["tag", "woche", "monat", "jahr"] = "tag") -> dict:
    """Ertrag in kWh je Tag, Woche, Monat oder Jahr, mit Summe, bestem Tag und hoechster Leistung.
    von/bis als JJJJ-MM-TT (einschliesslich); ohne Angabe alle Tage. tage_mit_daten zeigt, wie viele Tage
    aufgezeichnet wurden: Bei Luecken ist die Summe kleiner als der wirkliche Ertrag."""
    a = _datum(von) if von else None
    b = _datum(bis) if bis else None
    if a and b and a > b:
        raise ValueError("von liegt nach bis")
    tage = {d: t for d, t in sorted(_zusammenfassung().get("days", {}).items())
            if (a is None or d >= a.isoformat()) and (b is None or d <= b.isoformat())}
    if not tage:
        return {"zeilen": [], "summe_kwh": None, "tage_mit_daten": 0, "hinweis": "In diesem Zeitraum gibt es keine Messdaten."}
    gruppen: dict[str, dict] = {}
    for d, t in tage.items():
        g = gruppen.setdefault(_gruppe(d, gruppierung), {"kwh": 0.0, "spitze_w": 0.0, "tage_mit_daten": 0})
        g["kwh"] = round(g["kwh"] + t["kwh"], 2)
        g["spitze_w"] = max(g["spitze_w"], t["peak_w"])
        g["tage_mit_daten"] += 1
    bester = max(tage, key=lambda d: tage[d]["kwh"])
    spitze = max(tage, key=lambda d: tage[d]["peak_w"])
    erster, letzter = a or date.fromisoformat(min(tage)), b or date.fromisoformat(max(tage))
    return {
        "zeilen": [{gruppierung: k, **g} for k, g in gruppen.items()],
        "summe_kwh": round(sum(t["kwh"] for t in tage.values()), 2),
        "tage_mit_daten": len(tage), "tage_im_zeitraum": (letzter - erster).days + 1,
        "bester_tag": {"datum": bester, "kwh": tage[bester]["kwh"]},
        "hoechste_leistung": {"zeit": _zeit(tage[spitze]["peak_ts"]), "watt": tage[spitze]["peak_w"]},
    }


@mcp.tool(annotations=LESEN)
def tagesverlauf(datum: str | None = None, intervall_min: int = 15) -> dict:
    """Verlauf eines Tages (JJJJ-MM-TT, ohne Angabe heute) als Mittelwerte je Intervall (1 bis 240 Minuten):
    Leistung mit Spitze, Modulspannungen und -stroeme, Temperatur, Tagesertrag. Intervalle ohne Messung fehlen."""
    if not 1 <= intervall_min <= 240:
        raise ValueError("intervall_min muss 1 bis 240 sein")
    tag = _datum(datum) if datum else datetime.now(TZ).date()
    text = _lesen(f"days/{tag.isoformat()}.csv")
    if text is None:
        vorhanden = sorted(_zusammenfassung().get("days", {}))
        return {"datum": tag.isoformat(), "punkte": [], "letzte_tage_mit_daten": vorhanden[-10:],
                "hinweis": "Fuer diesen Tag gibt es keine Messdaten."}
    zeilen = [{k: float(v) if v else None for k, v in r.items()} for r in csv.DictReader(io.StringIO(text))]
    koerbe: dict[int, list[dict]] = {}
    for r in zeilen:
        koerbe.setdefault(int(r["ts"]) // (intervall_min * 60), []).append(r)
    if len(koerbe) > MAX_PUNKTE:
        raise ValueError(f"{len(koerbe)} Punkte sind zu viele (hoechstens {MAX_PUNKTE}), bitte intervall_min erhoehen")

    def mittel(rs: list[dict], k: str, stellen: int = 1) -> float | None:
        werte = [r[k] for r in rs if r[k] is not None]
        return round(sum(werte) / len(werte), stellen) if werte else None

    punkte = [{
        "zeit": datetime.fromtimestamp(k * intervall_min * 60, TZ).strftime("%H:%M"),
        "leistung_w": mittel(rs, "p"), "spitze_w": max(r["p"] for r in rs), "temperatur_c": mittel(rs, "t"),
        "modul1_v": mittel(rs, "u1"), "modul1_a": mittel(rs, "i1", 2),
        "modul2_v": mittel(rs, "u2"), "modul2_a": mittel(rs, "i2", 2),
        "ertrag_heute_kwh": max(r["e_day"] for r in rs),
    } for k, rs in sorted(koerbe.items())]
    return {"datum": tag.isoformat(), "intervall_min": intervall_min, "messungen": len(zeilen),
            "erste_messung": _zeit(zeilen[0]["ts"]), "letzte_messung": _zeit(zeilen[-1]["ts"]), "punkte": punkte}


@mcp.tool(annotations=LESEN)
def verbindung(tage: int = 7) -> dict:
    """Verbindungsqualitaet der letzten Tage mit Daten: WLAN-Signal des ESP32, Signal und Antwortzeit des
    Wechselrichter-Sticks, verlorene Abfragen, Upload-Dauer und Neustarts. Hilft bei Datenluecken."""
    if not 1 <= tage <= 366:
        raise ValueError("tage muss 1 bis 366 sein")
    s = _zusammenfassung()
    neustarts = s.get("restarts", {})
    return {"tage": [{
        "datum": d, "messungen": t["samples"], "wlan_dbm": t.get("rssi_avg"), "stick_dbm": t.get("ap_avg"),
        "antwortzeit_ms": t.get("lat_avg"), "verlorene_abfragen": t.get("lost"), "uploads": t.get("up_n"),
        "upload_ms": round(t["up_ms_sum"] / t["up_n"]) if t.get("up_n") else None, "neustarts": neustarts.get(d, 0),
    } for d, t in sorted(s.get("days", {}).items())[-tage:]]}


@mcp.tool(annotations=LESEN)
def live_messung() -> dict:
    """Fragt den Wechselrichter im Heimnetz direkt ab (nur Lesen). Geht nur auf einem Rechner im selben Netz und
    bei Tageslicht: Nachts ist der Stick aus. Braucht SOLARMONITOR_LOGGER_SN."""
    sn = os.environ.get("SOLARMONITOR_LOGGER_SN", "").strip()
    if not sn.isdigit():
        raise RuntimeError("SOLARMONITOR_LOGGER_SN fehlt: die WIFI-Nummer vom Typenschild des Wechselrichters eintragen.")
    import pc_collector
    from ingest import BASE

    ip = os.environ.get("SOLARMONITOR_LOGGER_IP") or "192.168.0.155"
    stick = None
    try:
        stick = pc_collector.PySolarmanV5(ip, int(sn), port=8899, mb_slave_id=1, socket_timeout=10)
        zeile = pc_collector.poll(stick)
    except Exception as e:  # die Bibliothek wirft je nach Fehler sehr verschiedene Ausnahmen
        raise RuntimeError(f"Wechselrichter unter {ip} antwortet nicht ({type(e).__name__}: {e}). "
                           "Nachts ist er aus; sonst Netzwerk, Adresse und WIFI-Nummer pruefen.") from None
    finally:
        if stick is not None:
            stick.disconnect()
    return _messung(dict(zip(BASE, map(float, zeile.split(",")))))


if __name__ == "__main__":
    mcp.run()
