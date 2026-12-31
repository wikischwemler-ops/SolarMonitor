Full manual. Short version: [README.md](../README.md)

<h1 align="center">☀️ SolarMonitor</h1>

<p align="center">
  Round-the-clock monitoring for a balcony solar system with <b>Bosswerk BW-MI600</b> (same hardware as Deye SUN600G3) –
  <b>without the manufacturer's app and without the manufacturer's cloud</b>, with its own dashboard on GitHub Pages.
</p>

<p align="center">
  <a href="https://wikischwemler-ops.github.io/SolarMonitor/"><b>➜ Open the live dashboard</b></a>
</p>

<p align="center">
  <img src="img/dashboard-dark.png" alt="Dashboard in dark mode: live gauge, energy flow, yields, connection" width="700">
</p>

---

## What it can do

| | |
|---|---|
| ⚡ **Live** | Gauge 0–600 W, animated energy flow module 1 / module 2 → inverter → house grid, efficiency η |
| 📈 **Daily curves** | power, module voltage, module current, grid voltage, grid frequency, temperature, yield – any day |
| 🔬 **Characteristics** | P-V (where the MPP tracker works), V-I, efficiency over DC power |
| 📊 **Yields** | days, weeks, months and years, with a trend line (moving average) or as a cumulative curve (years on top of each other for comparison); this week / this month / this year with the previous period; best values |
| 📶 **Connection** | Wi-Fi signal of the ESP32, radio signal of the inverter stick, response time of the stick, upload time to GitHub, lost queries – with a daily curve |
| 📱 **Everywhere** | responsive for phone, tablet and desktop, light and dark mode |
| 🔋 **Economical and robust** | the ESP32 is awake for only about 4 s per minute and sleeps otherwise (deep sleep); every pass is a fresh start. GitHub is free of charge (public repo) |

<p align="center">
  <img src="img/dashboard-mobile.png" alt="Dashboard on the phone, whole page" width="106">
  &nbsp;&nbsp;
  <img src="img/dashboard-desktop.png" alt="Dashboard on the desktop, whole page" width="520">
</p>
<p align="center"><sub>Pictures with sample data</sub></p>

## Structure

<p align="center">
  <img src="img/aufbau.svg" alt="Structure: modules → inverter with Wi-Fi logger → router ← ESP32 → GitHub Action → GitHub Pages" width="900">
</p>

1. The **Wi-Fi stick in the inverter** speaks the Solarman V5 protocol in the home network (TCP port 8899).
   Its serial number (**"WIFI-Nummer"** on the type plate) is enough to read it, no password.
2. The **ESP32** wakes from deep sleep every minute, joins the Wi-Fi, asks for the readings,
   stores them in RTC memory (up to 1 h if the internet is down) and goes back to sleep.
3. Every **10 minutes** it sends the collected lines to GitHub over HTTPS (`repository_dispatch`), plus a
   sign of life (restarts and their reason, Wi-Fi time) – even if there are no readings at the moment.
4. The **GitHub Action** [`ingest.yml`](../.github/workflows/ingest.yml) checks the values and writes them to
   `docs/data/days/YYYY-MM-DD.csv` (values per minute) and `docs/data/summary.json` (values per day).
5. **GitHub Pages** serves the dashboard [`docs/index.html`](index.html).

## Hardware

| Part | Details | approx. price |
|---|---|---|
| 2 × PV module | 410 Wp each, 820 Wp in total | existing |
| Inverter | Bosswerk BW-MI600, 600 W AC, 2 MPP trackers, built-in Wi-Fi logger | existing |
| Microcontroller | **ESP32-WROOM-32** DevKit (e.g. ESP32-DevKitC) with USB serial chip CP2102 or CH340 | €5–8 |
| Power supply | USB power supply 5 V / 1 A and a **data cable** (charge-only cables do not work for flashing) | €5 |
| Network | Wi-Fi router with 2.4 GHz, within reach of inverter and ESP32 | existing |

No soldering, no connection between ESP32 and inverter – both are only in the Wi-Fi.
The ESP32 can be plugged in anywhere in the house.

**Why ESP32 instead of Raspberry Pi?** About 0.4 W instead of 2–3 W, no SD card wear, starts by itself after a
power cut and needs no operating system updates.

## Measured values

| Column | Meaning | Register | Factor |
|---|---|---|---|
| `ts` | Unix time (UTC) | – | – |
| `p` | AC feed-in power, W | 86/87 | 0.1 |
| `u`, `i`, `f` | grid voltage V, current A, frequency Hz | 73, 76, 79 | 0.1 / 0.1 / 0.01 |
| `t` | inverter temperature °C | 90 | (x − 1000) / 100 |
| `u1`, `i1`, `u2`, `i2` | module 1 / module 2: voltage V, current A | 109–112 | 0.1 |
| `e_day`, `e_total` | yield today / total, kWh | 60, 63/64 | 0.1 |
| `rssi` | Wi-Fi signal ESP32 → router, dBm | – | – |
| `ap` | signal of the hotspot `AP_<WIFI-Nummer>` that the stick sends out, at the location of the ESP32, dBm (empty = not found) | – | – |
| `lat` | response time of the stick to the query, ms | – | – |

Holding registers, Modbus slave 1, function 3; block 59–112 is read in one request.
With every upload, the ESP32 also sends the duration of the previous upload and the number of failed queries.
The values appear in the dashboard every 10 minutes; the status page of the ESP32 in the home network shows them to the second.

## Setup

### 1. Fixed IP for the inverter
Assign a fixed IP to the Wi-Fi stick in the router (currently `192.168.0.155`).

**Important with guest Wi-Fi:** Many routers (e.g. D-Link DIR-2660) separate devices *within* the guest zone
from each other. If the stick is in the guest Wi-Fi, the ESP32 has to be in the main Wi-Fi (and "Internet Access Only"
for guests must not be active in the router). You can tell from the line `Logger: keine TCP-Verbindung` in the log.

### 2. GitHub token
GitHub → Settings → Developer settings → **Fine-grained personal access tokens** → *Generate new token*:
- Repository access: **Only select repositories → SolarMonitor**
- Permissions: **Contents: Read and write** (nothing else)
- Expiry: e.g. 1 year (set a reminder! After that, flash again)

### 3. Flash the firmware
Needs [PlatformIO](https://platformio.org/) (VS Code extension or `pip install platformio`).
On Windows, build in **PowerShell**, not in Git Bash.

```powershell
cd firmware
copy include\secrets.example.h include\secrets.h   # fill in: Wi-Fi, LOGGER_SN, GH_TOKEN, OTA_PASS
pio run -e esp32dev -t upload                        # ESP32 connected over USB
pio device monitor                                   # watch the log
```

`secrets.h` is in `.gitignore` and is never committed. If the serial number or the token is missing, the build stops with
a note.

Updates only over USB: the ESP32 is asleep almost all the time, so an update over Wi-Fi is not intended.
If flashing does not work ("Wrong boot mode"), hold **BOOT**, tap **EN** briefly, release BOOT.

### 4. GitHub Pages
Repo → Settings → Pages → *Deploy from a branch* → `main` / `/docs`.

## Operation

- First sign of life right after switching on, then every 10 minutes. In the dashboard, the tile
  **ESP32 zuletzt gemeldet** (last report) shows whether it is running and how often it restarted today (with the reason).
- At night the inverter's Wi-Fi stick switches off. The ESP32 notices this after 15 min, uploads the
  rest and then checks only every 30 min.
- Log on the PC: connect the ESP32 over USB, `pio device monitor`.
- Without an ESP32 (test or replacement):
  `python tools/pc_collector.py --sn <WIFI-Nummer> --count 5 --interval 60 --dispatch wikischwemler-ops/SolarMonitor`
  (token in `GH_TOKEN`).
- Test lines without hardware: Actions → *Messwerte einsammeln* → *Run workflow*.

## AI connection (MCP)

With the MCP server [`tools/mcp_server.py`](../tools/mcp_server.py) an AI program answers questions
about the system, e.g. "How much power came in this week?" It only reads and cannot change anything.

1. Install [uv](https://docs.astral.sh/uv/): `winget install astral-sh.uv` (it loads Python libraries itself on the first start).
2. Register the server (adjust the path).

   The server runs with every AI program that supports MCP over stdio. Most of them take this entry in their MCP configuration:

   ```json
   {"mcpServers": {"solarmonitor": {"command": "uv", "args": ["run", "--script", "D:\\path\\to\\SolarMonitor\\tools\\mcp_server.py"]}}}
   ```

   | Program | Where to enter it |
   |---|---|
   | Claude Desktop | Settings, Developer, Edit config |
   | Gemini CLI | `%USERPROFILE%\.gemini\settings.json` |
   | GitHub Copilot | `%USERPROFILE%\.copilot\mcp-config.json`, with `"type": "stdio", "tools": ["*"]` added to the entry |
   | ChatGPT, Codex | `codex mcp add solarmonitor -- uv run --script D:\path\to\SolarMonitor\tools\mcp_server.py` |
   | Claude Code | `claude mcp add --scope user solarmonitor -- uv run --script D:\path\to\SolarMonitor\tools\mcp_server.py` |

   Other programs: add an MCP server of type "stdio" with the same command there.

   Claude Code recognizes it in the repo folder by itself through `.mcp.json`.

| Tool | Returns |
|---|---|
| `status` | last reading with its age, total yield, sign of life of the ESP32 |
| `ertrag` | kWh per day, week, month or year, sum, best day, highest power |
| `tagesverlauf` | power, modules and temperature of one day per time slot |
| `verbindung` | Wi-Fi signal, response times, lost queries, restarts |
| `live_messung` | current values directly from the inverter, only in the home network and in daylight |

The data comes from the published state on GitHub. Settings through environment variables:
`SOLARMONITOR_LOGGER_SN` (WIFI-Nummer, only for `live_messung`), `SOLARMONITOR_LOGGER_IP` (default `192.168.0.155`),
`SOLARMONITOR_DATEN` (another folder or address with `summary.json`).

Tests: `uv run --with pytest --with "mcp>=1.10,<2" --with pysolarmanv5 --with tzdata pytest tests`

## Project structure

```
firmware/            ESP32 firmware (PlatformIO, Arduino)
  src/main.cpp       Query, buffer, upload, night sleep, OTA, status page
  include/           Root certificates, secrets.example.h
tools/ingest.py      Checks lines of readings and writes docs/data (runs in the Action)
tools/pc_collector.py  Test/replacement collector for the PC
tools/mcp_server.py  MCP server for AI programs (tests in tests/)
docs/                Dashboard (GitHub Pages) and readings
.github/workflows/   Action "Messwerte einsammeln" (collect readings)
```

The Action makes the data commits directly on `main` (automatic readings).
Code changes go through pull requests with branch names `xxx/yyy` (see `docs/branch-naming-setup.md`).
