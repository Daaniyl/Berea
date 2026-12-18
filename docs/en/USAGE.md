# Using the application

*Deutsch: [../de/BEDIENUNG.md](../de/BEDIENUNG.md)*

![Main window](../bilder/hauptfenster.png)

*(Screenshot with the German interface. Switch to English under Settings → Behaviour → Interface language.)*

## Starting

Until ready-made installers exist (phase 5), install and start it like this:

```
python -m pip install -e ".[live,gui]"
python -m bibleref.gui
```

After installation the command `bibleref` also starts it.

## First setup

Open **Settings …**:

| Tab | What to set |
|---|---|
| Audio | Input and channel, e.g. "Line-In, channel 1 (left)" or an X-USB channel. See [Audio & X32](AUDIO.md) |
| Speech recognition | Model: `large-v3-turbo` (best) or `small` for weaker computers |
| OpenLP | Address (same computer: `127.0.0.1`), port 4316, user and password if set. Click **Test connection**, then choose the bible. See [OpenLP](OPENLP.md) |
| Behaviour | Minimum confidence for automatic mode, lock time, whether songs may be replaced, interface language |

Settings are saved in `%APPDATA%\bibleref\` (Windows), `~/Library/Application Support/bibleref/` (macOS),
`~/.config/bibleref/` (Linux). The portable version stores them in the `daten` folder next to the program.
The speech models are stored there too.

## During the service

1. Start OpenLP, then this application.
2. Click **Start**. The first time, the speech model is downloaded (about 1.6 GB). After that,
   starting takes a few seconds.
3. The **level** meter should move in the green range while the preacher speaks. "CLIPPING" means
   turn it down on the mixer.
4. Detected references appear large at the top and in the list, newest first.

### Modes

| Mode | Behaviour |
|---|---|
| **Check – I decide** | Nothing is shown automatically. Select a reference and click **Show live** (or double-click or press Enter), or use **Latest live (F9)**. |
| **Direct live – automatic** | Sure references go live at once. Uncertain ones stay in the list. |

You can switch the mode at any time, even while running.

### Keys

| Key | Effect |
|---|---|
| **F9** | show the newest valid reference live |
| **Enter** / double-click | show the selected reference live |
| **Esc** | stop or resume the automatic mode (emergency stop) |

### States in the list

| State | Meaning |
|---|---|
| **LIVE** (green) | currently shown in OpenLP |
| shown (light green) | was live, then another reference followed |
| new | suggestion. The note explains why it was not shown automatically |
| replaced | a more precise reference followed |
| invalid | the bible does not have this verse (usually misheard) |
| book missing | the selected bible does not contain this book |
| detected | OpenLP is not connected. The reference is only listed |

## Save the list

*File → Save list (CSV) …* (Ctrl+S) saves all detected references as a table for Excel or LibreOffice.
The columns "Richtig?" (correct?) and "Bemerkung" (note) are for your evaluation, see the [test plan](TEST-PLAN.md).

## Test mode

*File → Test mode: play an audio file …* plays a recording in real time, as if someone were preaching.

## Troubleshooting

| Problem | Fix |
|---|---|
| Level does not move | Wrong input or channel. On Windows, check that the input is enabled |
| "OpenLP: not connected" | See [OpenLP](OPENLP.md#5-troubleshooting) |
| Many wrong detections | Is music or reverb in the signal? Use a bus with only the preacher's mic, see [Audio](AUDIO.md) |
| The program warns that recognition cannot keep up | Choose the `small` model |

Note: a few messages from the program's core are still in German, even with the English interface.
