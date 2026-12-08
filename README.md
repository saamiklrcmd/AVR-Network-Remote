# AVR Network Remote (Nachbau)

Windows-Fernbedienung für den Denon AVR-S660H und andere Denon/Marantz-Receiver im Netzwerk.
Steuert Lautstärke, Quellen, Sound-Modi, Zonen und das komplette Setup des Receivers über das lokale Netz.

> **Inoffiziell.** Dies ist ein privater, unabhängiger Nachbau. Er steht in keiner Verbindung zu Denon, Marantz,
> Sound United / Masimo oder den Entwicklern der gleichnamigen Store-App. Alle Marken gehören ihren Inhabern.
> Benutzung auf eigene Gefahr.

## Download

Die fertige **`AVR Network Remote.exe`** liegt unter [Releases](../../releases). Herunterladen und doppelklicken,
Python wird nicht gebraucht. Windows SmartScreen kann beim ersten Start warnen, weil die Datei nicht signiert ist
(„Weitere Informationen" → „Trotzdem ausführen").

## Starten

Doppelklick auf **`AVR Network Remote.exe`** (selbst gebaut: `dist\AVR Network Remote.exe`). Die Datei läuft
allein, ohne Python, und lässt sich überallhin kopieren (Desktop, Startmenü, an die Taskleiste anheften).

Beim ersten Start sucht die App den Receiver im Netz und verbindet sich. Sie probiert erst SSDP, dann prüft sie
das eigene /24-Netz auf die Ports 60006 und 23. Klappt das nicht: IP oben eintragen und **Save** klicken.
Die IP wird gespeichert.

Neu bauen (nach Änderungen am Code): Doppelklick auf **`build_exe.bat`**. Die Datei erzeugt auch das Icon
neu (`tools\make_icon.py`).

Ohne Exe aus dem Quellcode: **`AVR-Remote.bat`**. Beim ersten Start ohne `.venv` richtet sie Python und
PySide6 ein (braucht Python 3.10 oder neuer).

Manuell: `.venv\Scripts\python.exe -m avr_remote` (mit `--setup` öffnet sich gleich das Setup-Fenster).

## Was die App kann

**Hauptfenster**
- Power On / Standby / Mute, Volume-Knöpfe (-5, -1, +1, +5), Schieberegler, Eingabefeld, MV 10 … MV 100
- Quellen (Namen und ausgeblendete Quellen kommen direkt vom Receiver)
- 20 Sound-Modi, aktueller Modus ist hervorgehoben
- Current Audio (Modus, Format, Signal, Kanäle) und Receiver Status

**Receiver setup** (Zahnrad oben, links neben der IP): 133 Einstellungen in Quick settings, Audio, Video, General,
Speakers und Inputs. Gesperrte Einstellungen sind grau und zeigen den Grund.
Jede Änderung gilt sofort und lässt sich unten links rückgängig machen.
Unter Speakers kann man die Lautsprecher-Einrichtung sichern und wiederherstellen.

## Größere Denon/Marantz-Receiver

Die App zeigt zusätzliche Funktionen nur, wenn der Receiver sie meldet. Beim S660H bleibt alles wie oben.

- **Zone 2 / Zone 3:** Im Hauptfenster erscheinen Tabs (Main, Zone 2, Zone 3, mit den Namen vom Receiver).
  Power, Mute, Lautstärke und Quelle wirken dann auf die gewählte Zone. „Main source" heißt: Die Zone spielt
  die Quelle der Hauptzone. Der Sound-Modus gilt immer für die Hauptzone.
- **Setup > General:** Zone-2/3-Einrichtung (Volume limit, Einschaltlautstärke, Bass/Treble, Kanäle,
  Hochpass, HDMI-Audio), Auto-Standby je Zone und Zonen-Namen.
- **Setup > Speakers:** Amp Assign (Assign mode, Floor layout, Höhenlautsprecher, Height layout, Pre-out),
  Höhen-/Dolby-Lautsprecher, Wides, Center Height, Top Surround und bis zu 4 Subwoofer in Levels,
  Distances, Crossovers und Speaker configuration.
- **Equalizer > Channel levels:** alle Kanäle, die der Receiver meldet, auch Subwoofer 2–4.

Nach einer Änderung von **Assign mode** liest die App alle Setup-Seiten nach 2 Sekunden neu, weil der
Receiver dann andere Lautsprecher ansteuert. Amp Assign gehört nicht zur gesicherten Lautsprecher-Einrichtung.

Getestet ist das mit einem lokalen Simulator eines großen Receivers (11.2 Kanäle, Höhenlautsprecher,
2 Subwoofer, Zone 2 und 3). Mit echter großer Hardware ist es noch nicht geprüft.

## Technik

- Telnet (Port 23): Denon-Steuerprotokoll für Lautstärke, Quelle, Sound-Modus, Klang
- HTTPS (Port 10443): die Setup-Schnittstelle des Receivers für die Setup-Einstellungen
- SSDP für **Find**
- Test ohne Receiver: Die Umgebungsvariable `AVR_WEB_BASE` (z. B. `http://127.0.0.1:18443`) lenkt die
  Setup-Schnittstelle auf einen Simulator um.

Der Receiver erlaubt nur **eine** Telnet-Verbindung gleichzeitig. Andere Telnet-Tools daher vorher schließen.
Die HEOS-App stört nicht.

Einstellungen liegen in `%APPDATA%\AVRNetworkRemote\`. Fehler der Exe stehen dort in `error.log`.

### Aufbau des Codes

| Pfad | Inhalt |
| --- | --- |
| `avr_remote/core/telnet.py` | Telnet-Verbindung (eine Verbindung, Befehle mit Abstand) |
| `avr_remote/core/state.py` | Antworten des Receivers als Schlüssel/Wert, inkl. Zone 2/3 |
| `avr_remote/core/webapi.py` | Setup-Schnittstelle (HTTPS 10443), liest nur Seiten, die der Receiver anbietet |
| `avr_remote/core/settings_model.py` | Jede Setup-Einstellung: lesen, schreiben, wann gesperrt |
| `avr_remote/core/models.py` | Namen-Tabellen für größere Modelle (Lautsprecher, Amp Assign, Zonen) |
| `avr_remote/core/discovery.py` | Receiver-Suche (SSDP, dann Netz-Scan) |
| `avr_remote/ui/` | Hauptfenster, Setup-Fenster, Widgets, Stil, Icons |
| `tools/` | Icon-Erzeugung, Versionsinfo der Exe |

## Änderungen

Siehe [CHANGELOG.md](CHANGELOG.md).

## Lizenz

[MIT](LICENSE)
