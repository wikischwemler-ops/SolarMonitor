Erster MCP-Server für SolarMonitor: KI-Programme können Status, Erträge, Tagesverläufe und Verbindungsqualität abfragen und im Heimnetz live messen. Er liest nur.

## Einrichten
1. uv installieren: `winget install astral-sh.uv`
2. `SolarMonitor-MCP-1.0.0.zip` entpacken und eintragen (Pfad anpassen).

Der Server läuft mit jedem KI-Programm, das MCP über stdio unterstützt. Die meisten nehmen diesen Eintrag in ihrer MCP-Konfiguration:

```json
{"mcpServers": {"solarmonitor": {"command": "uv", "args": ["run", "--script", "C:\\Tools\\SolarMonitor-MCP\\tools\\mcp_server.py"]}}}
```

| Programm | Wo eintragen |
|---|---|
| Claude Desktop | Einstellungen, Entwickler, Konfiguration bearbeiten |
| Gemini CLI | `%USERPROFILE%\.gemini\settings.json` |
| GitHub Copilot | `%USERPROFILE%\.copilot\mcp-config.json`, im Eintrag zusätzlich `"type": "stdio", "tools": ["*"]` |
| ChatGPT, Codex | `codex mcp add solarmonitor -- uv run --script C:\Tools\SolarMonitor-MCP\tools\mcp_server.py` |
| Claude Code | `claude mcp add --scope user solarmonitor -- uv run --script C:\Tools\SolarMonitor-MCP\tools\mcp_server.py` |

Andere Programme: dort einen MCP-Server vom Typ „stdio“ mit demselben Befehl anlegen.

Für `live_messung` zusätzlich `SOLARMONITOR_LOGGER_SN` (WIFI-Nummer vom Typenschild) setzen. Alle Werkzeuge: [README](https://github.com/wikischwemler-ops/SolarMonitor#ki-anbindung-mcp).

`live_messung` ist bisher nur mit simulierten Werten getestet, noch nicht am echten Wechselrichter.
