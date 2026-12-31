# SolarMonitor

Überwacht ein Balkonkraftwerk mit Bosswerk BW-MI600 rund um die Uhr, ohne App und Cloud des Herstellers. Ein ESP32 liest den Wechselrichter jede Minute im Heimnetz aus, GitHub speichert die Werte und zeigt sie als Dashboard.

**[Live-Dashboard öffnen](https://wikischwemler-ops.github.io/SolarMonitor/)**

![Das ganze Dashboard am Desktop](docs/img/dashboard-desktop.png)

<img src="docs/img/dashboard-mobile.png" alt="Das Dashboard am Handy" width="300">

*Bilder mit Beispieldaten.*

## Kurz gesagt

- Leistung, Energiefluss und Wirkungsgrad live
- Tagesverläufe, Kennlinien und Erträge je Tag, Woche, Monat und Jahr
- Hell und dunkel, für Handy, Tablet und Desktop
- MCP-Server für Fragen an die Daten

## Einrichten

Nötig sind ein ESP32-DevKit, ein USB-Netzteil und WLAN mit 2,4 GHz, kein Löten. Schritt für Schritt, Hardware, Betrieb und MCP: [Handbuch](docs/handbuch.md).
