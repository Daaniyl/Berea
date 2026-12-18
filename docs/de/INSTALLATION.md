# Installation

*English: [../en/INSTALLATION.md](../en/INSTALLATION.md)*

Die Pakete gibt es auf GitHub unter **Releases**, sobald eine Version veröffentlicht ist.
Bis dahin liegen Testpakete unter **Actions → Pakete → (letzter Lauf) → Artifacts**.

| System | Datei | Art |
|---|---|---|
| Windows 10/11 (64 Bit) | `…-windows-x64-setup.exe` | Installer |
| Windows 10/11 (64 Bit) | `…-windows-x64-portable.zip` | Portabel (USB-Stick, ohne Installation) |
| macOS 11+ mit Apple-Chip (M1 …) | `…-macos-arm64.dmg` | Programm zum Hineinziehen |
| macOS 11+ mit Intel-Chip | `…-macos-x64.dmg` | Programm zum Hineinziehen |
| Linux (64 Bit, z. B. Ubuntu 22.04+) | `…-linux-x64.tar.gz` | Portabel |

**Empfohlener Rechner:** 4 CPU-Kerne, 8 GB Arbeitsspeicher, etwa 3 GB freier Speicher.
Auf schwächeren Rechnern in den Einstellungen das Modell `small` wählen.

## Windows

**Installer:** Datei starten und den Schritten folgen. Administratorrechte sind nicht nötig.

Windows zeigt beim ersten Start vermutlich die Warnung **„Der Computer wurde durch Windows geschützt“**
(SmartScreen). Grund: Das Programm ist nicht kostenpflichtig signiert. So geht es weiter:
**Weitere Informationen → Trotzdem ausführen**.

**Portabel:** ZIP entpacken, zum Beispiel auf einen USB-Stick. Dann `Bibelstellen-OpenLP.exe` starten.
Einstellungen und Sprachmodell liegen im Ordner `daten` daneben. Die Datei `portable.txt` nicht löschen.

**X32 über USB (X-USB):** Für mehr als 2 Kanäle in den Einstellungen den Eingang mit
„WASAPI“ oder „WDM-KS“ im Namen wählen, siehe [Audio](AUDIO.md).

## macOS

1. `.dmg` öffnen und das Programm in den Ordner **Programme** ziehen.
2. Beim ersten Start meldet macOS, dass das Programm „nicht überprüft“ werden kann. Dann:
   **Systemeinstellungen → Datenschutz & Sicherheit → „Dennoch öffnen“** (ganz unten).
   Bei älteren macOS-Versionen reicht Rechtsklick auf das Programm → **Öffnen**.
3. Beim ersten Start mit **Start** fragt macOS nach dem **Mikrofon-Zugriff**. Bitte erlauben,
   sonst kommt kein Ton an. Das gilt auch für Line-In und USB-Interfaces. Später lässt sich das unter
   *Datenschutz & Sicherheit → Mikrofon* ändern.

## Linux

```bash
tar xzf Bibelstellen-OpenLP-*-linux-x64.tar.gz
```

```bash
sudo apt install libportaudio2 libxcb-cursor0
```

```bash
./Bibelstellen-OpenLP/Bibelstellen-OpenLP
```

Mit `./Bibelstellen-OpenLP/menueintrag-anlegen.sh` erscheint das Programm im Anwendungsmenü.
Die Linux-Version ist immer portabel, Einstellungen liegen also im Ordner `daten`.

## Erster Start: Sprachmodell

Beim ersten Klick auf **Start** wird das Sprachmodell heruntergeladen. Für das Standardmodell sind das
etwa 1,6 GB, für `small` etwa 0,5 GB. Das geschieht nur einmal, danach läuft alles **ohne Internet**.

**Kirche ohne Internet:** Die portable Version zu Hause einmal starten und auf **Start** klicken, bis
das Modell geladen ist. Danach den ganzen Ordner samt `daten` auf den Kirchen-PC kopieren.

## Danach

- OpenLP einrichten: [OpenLP-Anbindung](OPENLP.md)
- Bedienung: [Bedienung](BEDIENUNG.md)
- Ton vom Mischpult: [Audio & X32](AUDIO.md)

## Wenn das Programm nicht startet

Unter Windows und macOS schreibt das Programm Meldungen in `protokoll.txt` im Datenordner:

- Windows: `%APPDATA%\bibleref\`
- macOS: `~/Library/Application Support/bibleref/`
- Portabel: `daten\`

Ob alle Bestandteile funktionieren, prüft der Selbsttest. Auf der Kommandozeile:

```bash
Bibelstellen-OpenLP --selbsttest bericht.txt
```

Die Datei `bericht.txt` könnt ihr uns schicken.

## Für Entwickler: selbst bauen

```bash
python -m pip install -e ".[live,gui]" pyinstaller pillow
```

```bash
python packaging/build.py --pruefen
```

Das Ergebnis liegt in `dist/pakete/`. Den Windows-Installer baut [Inno Setup](https://jrsoftware.org/isinfo.php)
aus `packaging/windows/installer.iss`. Die GitHub-Aktion „Pakete“ baut alles automatisch. Ein Tag wie `v1.0.0`
erzeugt einen Release-Entwurf.
