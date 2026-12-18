# Installation

*Deutsch: [../de/INSTALLATION.md](../de/INSTALLATION.md)*

Packages are published on GitHub under **Releases** once a version is out.
Until then, test builds are under **Actions → Pakete → (latest run) → Artifacts**.

| System | File | Type |
|---|---|---|
| Windows 10/11 (64-bit) | `…-windows-x64-setup.exe` | Installer |
| Windows 10/11 (64-bit) | `…-windows-x64-portable.zip` | Portable (USB stick, no installation) |
| macOS 11+ with Apple chip (M1 …) | `…-macos-arm64.dmg` | Drag-and-drop app |
| macOS 11+ with Intel chip | `…-macos-x64.dmg` | Drag-and-drop app |
| Linux (64-bit, e.g. Ubuntu 22.04+) | `…-linux-x64.tar.gz` | Portable |

**Recommended computer:** 4 CPU cores, 8 GB RAM, about 3 GB free disk space.
On weaker computers choose the `small` model in the settings.

## Windows

**Installer:** run it and follow the steps. No administrator rights are needed.

Windows probably shows **"Windows protected your PC"** (SmartScreen) the first time, because the program
is not commercially signed. Click **More info → Run anyway**.

**Portable:** unzip, for example to a USB stick, and start `Bibelstellen-OpenLP.exe`. Settings and the speech
model are kept in the `daten` folder next to it. Do not delete `portable.txt`.

**X32 via USB (X-USB):** for more than 2 channels choose the input with "WASAPI" or "WDM-KS" in its name.
See [Audio](AUDIO.md).

## macOS

1. Open the `.dmg` and drag the app into **Applications**.
2. On first start macOS says the app cannot be verified. Go to **System Settings → Privacy & Security →
   "Open Anyway"** (at the bottom). On older macOS versions, right-click the app → **Open**.
3. When you first click **Start**, macOS asks for **microphone access**. Please allow it, otherwise no
   audio arrives. This also applies to line-in and USB interfaces.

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

`./Bibelstellen-OpenLP/menueintrag-anlegen.sh` adds it to the application menu. The Linux version is always portable.

## First start: speech model

The first time you click **Start**, the speech model is downloaded: about 1.6 GB for the default
model, about 0.5 GB for `small`. This happens only once. After that, everything runs **without internet**.

**Church without internet:** start the portable version once at home and click **Start** until the model
has loaded. Then copy the whole folder, including `daten`, to the church computer.

## Next steps

[OpenLP setup](OPENLP.md) · [Usage](USAGE.md) · [Audio & X32](AUDIO.md)

## If it does not start

On Windows and macOS the program writes messages to `protokoll.txt` in its data folder:
`%APPDATA%\bibleref\` on Windows, `~/Library/Application Support/bibleref/` on macOS, and `daten\` for the portable version.

The self-test checks all parts and writes a report you can send to us:

```bash
Bibelstellen-OpenLP --selbsttest report.txt
```

## Building it yourself

```bash
python -m pip install -e ".[live,gui]" pyinstaller pillow
```

```bash
python packaging/build.py --pruefen
```

The packages end up in `dist/pakete/`. The Windows installer is made with Inno Setup from
`packaging/windows/installer.iss`. The GitHub action "Pakete" builds everything. A tag like `v1.0.0` creates a draft release.
