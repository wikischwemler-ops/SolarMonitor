Erster MCP-Server für SolarMonitor: Claude und andere KI-Programme können Status, Erträge, Tagesverläufe und Verbindungsqualität abfragen und im Heimnetz live messen. Er liest nur.

## Einrichten
1. uv installieren: `winget install astral-sh.uv`
2. `SolarMonitor-MCP-1.0.0.zip` entpacken und eintragen (Pfad anpassen):

```
claude mcp add --scope user solarmonitor -- uv run --script D:\Pfad\zu\SolarMonitor-MCP\tools\mcp_server.py
```

Für `live_messung` zusätzlich `SOLARMONITOR_LOGGER_SN` (WIFI-Nummer vom Typenschild) setzen. Alle Werkzeuge: [README](https://github.com/wikischwemler-ops/SolarMonitor#ki-anbindung-mcp).

`live_messung` ist bisher nur mit simulierten Werten getestet, noch nicht am echten Wechselrichter.
