Ausführliche Anleitung. Kurzfassung: [README.md](../README.md)

<h1 align="center">☀️ SolarMonitor</h1>

<p align="center">
  Rund-um-die-Uhr-Monitoring für ein Balkonkraftwerk mit <b>Bosswerk BW-MI600</b> (baugleich Deye SUN600G3) –
  <b>ohne Hersteller-App, ohne Cloud des Herstellers</b>, mit eigenem Dashboard auf GitHub Pages.
</p>

<p align="center">
  <a href="https://wikischwemler-ops.github.io/SolarMonitor/"><b>➜ Live-Dashboard öffnen</b></a>
</p>

<p align="center">
  <img src="img/dashboard-dark.png" alt="Dashboard im Dunkelmodus: Live-Tacho, Energiefluss, Erträge" width="900">
</p>

---

## Was es kann

| | |
|---|---|
| ⚡ **Live** | Tacho 0–600 W, animierter Energiefluss Modul 1 / Modul 2 → Wechselrichter → Hausnetz, Wirkungsgrad η |
| 📈 **Tagesverläufe** | Leistung, Modulspannung, Modulstrom, Netzspannung, Netzfrequenz, Temperatur, Ertrag – Tag frei wählbar |
| 🔬 **Kennlinien** | P-U (wo der MPP-Tracker arbeitet), U-I, Wirkungsgrad über DC-Leistung |
| 📊 **Erträge** | Tage, Wochen (KW), Monate und Jahre umschaltbar, mit Trendlinie (gleitender Ø) oder als aufsummierter Verlauf (Jahre übereinander zum Vergleich); diese Woche / dieser Monat / dieses Jahr mit Vorperiode; Bestwerte |
| 📶 **Verbindung** | WLAN-Signal des ESP32, Funksignal des Wechselrichter-Sticks, Antwortzeit des Sticks, Upload-Dauer zu GitHub, verlorene Abfragen – mit Tagesverlauf |
| 📱 **Überall** | Responsiv für Handy, Tablet und Desktop, Hell- und Dunkelmodus |
| 🔋 **Sparsam und robust** | ESP32 ist pro Minute nur ca. 4 s wach und schläft sonst (Tiefschlaf); jeder Durchlauf ist ein frischer Start. GitHub kostenlos (öffentliches Repo) |

<p align="center">
  <img src="img/dashboard-mobile.png" alt="Dashboard auf dem Handy" width="300">
  &nbsp;&nbsp;
  <img src="img/dashboard-desktop.png" alt="Dashboard auf dem Desktop, ganze Seite" width="520">
</p>
<p align="center"><sub>Bilder mit Beispieldaten</sub></p>

## Aufbau

<p align="center">
  <img src="img/aufbau.svg" alt="Aufbau: Module → Wechselrichter mit WLAN-Logger → Router ← ESP32 → GitHub Action → GitHub Pages" width="900">
</p>

1. Der **WLAN-Stick im Wechselrichter** spricht im Heimnetz das Solarman-V5-Protokoll (TCP-Port 8899).
   Zum Auslesen genügt seine Seriennummer (**„WIFI-Nummer“** auf dem Typenschild), kein Passwort.
2. Der **ESP32** wacht jede Minute aus dem Tiefschlaf auf, wählt sich ins WLAN ein, fragt die Messwerte ab,
   legt sie im RTC-Speicher ab (bis zu 1 h, falls das Internet weg ist) und schläft wieder.
3. Alle **10 Minuten** schickt er die gesammelten Zeilen per HTTPS (`repository_dispatch`) an GitHub, dazu ein
   Lebenszeichen (Neustarts und deren Grund, WLAN-Dauer) – auch wenn es gerade keine Messwerte gibt.
4. Die **GitHub Action** [`ingest.yml`](../.github/workflows/ingest.yml) prüft die Werte und schreibt sie nach
   `docs/data/days/JJJJ-MM-TT.csv` (Minutenwerte) und `docs/data/summary.json` (Tageswerte).
5. **GitHub Pages** liefert das Dashboard [`docs/index.html`](index.html) aus.

## Hardware

| Teil | Details | ca. Preis |
|---|---|---|
| 2 × PV-Modul | je 410 Wp, zusammen 820 Wp | vorhanden |
| Wechselrichter | Bosswerk BW-MI600, 600 W AC, 2 MPP-Tracker, eingebauter WLAN-Logger | vorhanden |
| Mikrocontroller | **ESP32-WROOM-32** DevKit (z. B. ESP32-DevKitC) mit USB-Seriell-Chip CP2102 oder CH340 | 5–8 € |
| Stromversorgung | USB-Netzteil 5 V / 1 A und **Datenkabel** (reine Ladekabel funktionieren nicht zum Flashen) | 5 € |
| Netzwerk | WLAN-Router mit 2,4 GHz, in Reichweite von Wechselrichter und ESP32 | vorhanden |

Kein Löten, keine Verbindung zwischen ESP32 und Wechselrichter – beide hängen nur im WLAN.
Der ESP32 kann irgendwo im Haus an einer Steckdose stecken.

**Warum ESP32 statt Raspberry Pi?** Ca. 0,4 W statt 2–3 W, kein SD-Karten-Verschleiß, startet nach
Stromausfall von selbst und braucht keine Updates des Betriebssystems.

## Gemessene Werte

| Spalte | Bedeutung | Register | Faktor |
|---|---|---|---|
| `ts` | Unix-Zeit (UTC) | – | – |
| `p` | Einspeiseleistung AC, W | 86/87 | 0,1 |
| `u`, `i`, `f` | Netzspannung V, Strom A, Frequenz Hz | 73, 76, 79 | 0,1 / 0,1 / 0,01 |
| `t` | Temperatur Wechselrichter °C | 90 | (x − 1000) / 100 |
| `u1`, `i1`, `u2`, `i2` | Modul 1 / Modul 2: Spannung V, Strom A | 109–112 | 0,1 |
| `e_day`, `e_total` | Ertrag heute / gesamt, kWh | 60, 63/64 | 0,1 |
| `rssi` | WLAN-Signal ESP32 → Router, dBm | – | – |
| `ap` | Signal des Hotspots `AP_<WIFI-Nummer>`, den der Stick aussendet, am Ort des ESP32, dBm (leer = nicht gefunden) | – | – |
| `lat` | Antwortzeit des Sticks auf die Abfrage, ms | – | – |

Holding-Register, Modbus-Slave 1, Funktion 3; gelesen wird der Block 59–112 in einer Anfrage.
Zusätzlich schickt der ESP32 bei jedem Upload die Dauer des vorigen Uploads und die Zahl der fehlgeschlagenen Abfragen.
Die Werte erscheinen alle 10 Minuten im Dashboard; sekundengenau zeigt sie die Status-Seite des ESP32 im Heimnetz.

## Einrichtung

### 1. Feste IP für den Wechselrichter
Im Router dem WLAN-Stick (aktuell `192.168.0.155`) eine feste IP zuweisen.

**Wichtig bei Gäste-WLAN:** Viele Router (z. B. D-Link DIR-2660) trennen Geräte *innerhalb* der Gästezone
voneinander. Hängt der Stick im Gäste-WLAN, muss der ESP32 ins Haupt-WLAN (und im Router darf
„Internet Access Only“ für Gäste nicht aktiv sein). Erkennbar im Log am Satz `Logger: keine TCP-Verbindung`.

### 2. GitHub-Token
GitHub → Settings → Developer settings → **Fine-grained personal access tokens** → *Generate new token*:
- Repository access: **Only select repositories → SolarMonitor**
- Permissions: **Contents: Read and write** (sonst nichts)
- Ablauf: z. B. 1 Jahr (Erinnerung setzen! Danach neu flashen bzw. per OTA aktualisieren)

### 3. Firmware flashen
Benötigt [PlatformIO](https://platformio.org/) (VS Code-Erweiterung oder `pip install platformio`).
Unter Windows in **PowerShell** bauen, nicht in Git Bash.

```powershell
cd firmware
copy include\secrets.example.h include\secrets.h   # ausfüllen: WLAN, LOGGER_SN, GH_TOKEN, OTA_PASS
pio run -e esp32dev -t upload                        # ESP32 per USB angeschlossen
pio device monitor                                   # Log ansehen
```

`secrets.h` steht in `.gitignore` und wird nie committet. Fehlen Seriennummer oder Token, bricht der Build mit
einem Hinweis ab.

Updates nur per USB: Der ESP32 schläft fast immer, ein Update per WLAN ist deshalb nicht vorgesehen.
Klappt das Flashen nicht („Wrong boot mode“), **BOOT** halten, kurz **EN** tippen, BOOT loslassen.

### 4. GitHub Pages
Repo → Settings → Pages → *Deploy from a branch* → `main` / `/docs`.

## Betrieb

- Erstes Lebenszeichen gleich nach dem Einschalten, danach alle 10 Minuten. Im Dashboard zeigt die Kachel
  **ESP32 zuletzt gemeldet**, ob er läuft und wie oft er heute neu gestartet ist (mit Grund).
- Nachts schaltet sich der WLAN-Stick des Wechselrichters ab. Der ESP32 erkennt das nach 15 min, lädt den
  Rest hoch und prüft dann nur noch alle 30 min.
- Log am PC: ESP32 per USB anstecken, `pio device monitor`.
- Ohne ESP32 (Test oder Ersatz):
  `python tools/pc_collector.py --sn <WIFI-Nummer> --count 5 --interval 60 --dispatch wikischwemler-ops/SolarMonitor`
  (Token in `GH_TOKEN`).
- Testzeilen ohne Hardware: Actions → *Messwerte einsammeln* → *Run workflow*.

## KI-Anbindung (MCP)

Mit dem MCP-Server [`tools/mcp_server.py`](../tools/mcp_server.py) beantwortet ein KI-Programm Fragen
zur Anlage, z. B. „Wie viel Strom kam diese Woche?“ Er liest nur und kann nichts verstellen.

1. [uv](https://docs.astral.sh/uv/) installieren: `winget install astral-sh.uv` (lädt Python-Bibliotheken beim ersten Start selbst).
2. Den Server eintragen (Pfad anpassen).

   Der Server läuft mit jedem KI-Programm, das MCP über stdio unterstützt. Die meisten nehmen diesen Eintrag in ihrer MCP-Konfiguration:

   ```json
   {"mcpServers": {"solarmonitor": {"command": "uv", "args": ["run", "--script", "D:\\Pfad\\zu\\SolarMonitor\\tools\\mcp_server.py"]}}}
   ```

   | Programm | Wo eintragen |
   |---|---|
   | Claude Desktop | Einstellungen, Entwickler, Konfiguration bearbeiten |
   | Gemini CLI | `%USERPROFILE%\.gemini\settings.json` |
   | GitHub Copilot | `%USERPROFILE%\.copilot\mcp-config.json`, im Eintrag zusätzlich `"type": "stdio", "tools": ["*"]` |
   | ChatGPT, Codex | `codex mcp add solarmonitor -- uv run --script D:\Pfad\zu\SolarMonitor\tools\mcp_server.py` |
   | Claude Code | `claude mcp add --scope user solarmonitor -- uv run --script D:\Pfad\zu\SolarMonitor\tools\mcp_server.py` |

   Andere Programme: dort einen MCP-Server vom Typ „stdio“ mit demselben Befehl anlegen.

   Claude Code erkennt ihn im Repo-Ordner selbst über `.mcp.json`.

| Werkzeug | Liefert |
|---|---|
| `status` | letzte Messung mit Alter, Gesamtertrag, Lebenszeichen des ESP32 |
| `ertrag` | kWh je Tag, Woche, Monat oder Jahr, Summe, bester Tag, höchste Leistung |
| `tagesverlauf` | Leistung, Module und Temperatur eines Tages je Zeitabschnitt |
| `verbindung` | WLAN-Signal, Antwortzeiten, verlorene Abfragen, Neustarts |
| `live_messung` | aktuelle Werte direkt vom Wechselrichter, nur im Heimnetz und bei Tageslicht |

Die Daten kommen vom veröffentlichten Stand auf GitHub. Einstellungen über Umgebungsvariablen:
`SOLARMONITOR_LOGGER_SN` (WIFI-Nummer, nur für `live_messung`), `SOLARMONITOR_LOGGER_IP` (Standard `192.168.0.155`),
`SOLARMONITOR_DATEN` (anderer Ordner oder andere Adresse mit `summary.json`).

Tests: `uv run --with pytest --with "mcp>=1.10,<2" --with pysolarmanv5 --with tzdata pytest tests`

## Projektstruktur

```
firmware/            ESP32-Firmware (PlatformIO, Arduino)
  src/main.cpp       Abfrage, Puffer, Upload, Nachtschlaf, OTA, Status-Seite
  include/           Root-Zertifikate, secrets.example.h
tools/ingest.py      Prüft Messzeilen und schreibt docs/data (läuft in der Action)
tools/pc_collector.py  Test-/Ersatz-Collector für den PC
tools/mcp_server.py  MCP-Server für KI-Programme (Tests in tests/)
docs/                Dashboard (GitHub Pages) und Messdaten
.github/workflows/   Action „Messwerte einsammeln“
```

Die Daten-Commits macht die Action direkt auf `main` (automatische Messwerte).
Code-Änderungen laufen über Pull Requests mit Branch-Namen `xxx/yyy` (siehe `docs/branch-naming-setup.md`).
