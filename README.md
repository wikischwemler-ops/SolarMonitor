# SolarMonitor

Monitors a balcony solar system with a Bosswerk BW-MI600 around the clock, without the manufacturer's app and cloud. An ESP32 reads the inverter every minute in the home network, GitHub stores the values and shows them as a dashboard.

**[Open the live dashboard](https://wikischwemler-ops.github.io/SolarMonitor/)**

| Desktop | Phone |
|:---:|:---:|
| <img src="docs/img/dashboard-desktop.png" alt="The whole dashboard on the desktop" width="600"> | <img src="docs/img/dashboard-mobile.png" alt="The whole dashboard on the phone" width="122"> |

*Pictures with sample data.*

## Key points

- Power, energy flow and efficiency live
- Daily curves, characteristics and yields per day, week, month and year
- Light and dark, for phone, tablet and desktop
- MCP server for questions about the data

## Set up

You need an ESP32 DevKit, a USB power supply and 2.4 GHz Wi-Fi, no soldering. Step by step, hardware, operation and MCP: [manual](docs/manual.md).
