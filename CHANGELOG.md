# Changelog

Alle nennenswerten Änderungen an diesem Projekt. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
Versionen nach [Semantic Versioning](https://semver.org/lang/de/).

## [1.1.1] – 2026-12-14

### Behoben
- **Auto standby** (Setup > General) ließ sich nicht ändern: Der Receiver ignoriert den Telnet-Befehl `STBY…`
  und meldet den alten Wert zurück. Die App ändert den Wert jetzt über die Setup-Schnittstelle, wie die
  eigene Weboberfläche des Receivers. Telnet nur noch für Geräte ohne diese Schnittstelle.

## [1.1.0] – 2026-12-08

### Neu
- Unterstützung größerer Denon- und Marantz-Receiver. Zusätzliche Funktionen erscheinen nur, wenn der Receiver sie meldet:
  - **Zone 2 / Zone 3** im Hauptfenster: Tabs mit den Zonen-Namen vom Receiver; Power, Mute, Lautstärke und
    Quelle wirken auf die gewählte Zone, „Main source" übernimmt die Quelle der Hauptzone.
  - **Setup > General:** Zone-2/3-Einrichtung (Volume limit, Einschaltlautstärke, Bass/Treble, Stereo/Mono,
    Hochpass, HDMI-Audio), Auto-Standby je Zone, Zonen umbenennen.
  - **Setup > Speakers:** Amp Assign (Assign mode, Floor layout, Höhenlautsprecher, Height layout, Pre-out);
    Höhen- und Dolby-Lautsprecher, Wides, Center Height, Top Surround und bis zu 4 Subwoofer in Levels,
    Distances, Crossovers und Speaker configuration.
  - **Equalizer:** alle Kanalpegel, die der Receiver meldet, auch Subwoofer 2–4.
- `AVR_WEB_BASE` lenkt die Setup-Schnittstelle zum Testen auf einen Simulator um.

### Geändert
- Nach einer Änderung von „Assign mode" liest die App alle Setup-Seiten neu; die alten Werte bleiben bis dahin sichtbar.
- Lautsprecher-Namen kommen aus festen Tabellen nach Index statt aus der Reihenfolge der Liste.
- Amp Assign gehört nicht zur gesicherten Lautsprecher-Einrichtung.

### Bekannte Grenzen
- Die Funktionen für größere Receiver sind nur mit einem Simulator getestet, nicht mit echter Hardware.

## [1.0.0] – 2026-12-08

### Neu
- Windows-Fernbedienung für den Denon AVR-S660H, Aufbau nach der Vorlage:
  Power, Mute, Lautstärke (Knöpfe, Regler, Eingabe, MV 10 … 100), Quellen, 20 Sound-Modi,
  Current Audio und Receiver Status.
- Setup-Fenster mit 133 Einstellungen (Quick settings, Audio, Video, General, Speakers, Inputs);
  gesperrte Einstellungen sind grau und nennen den Grund; jede Änderung lässt sich rückgängig machen.
- Lautsprecher-Einrichtung sichern und wiederherstellen.
- Automatische Suche nach dem Receiver (SSDP, danach Suche im eigenen /24-Netz).
- Eigenständige `AVR Network Remote.exe` mit eigenem Icon (PyInstaller).
