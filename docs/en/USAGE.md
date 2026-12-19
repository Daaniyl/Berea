# Using the application

*Deutsch: [../de/BEDIENUNG.md](../de/BEDIENUNG.md)*

![Main window](../bilder/main-window.png)

![Main window in dark mode](../bilder/main-window-dark.png)

*(Switch the language under Settings → Behaviour → Interface language.)*

## Starting

See [Installation](INSTALLATION.md). Then start **Berea** from the Start menu, the Applications folder or the
unpacked folder.

## The window at a glance

| Area | Contents |
|---|---|
| **Top** | **Start/Stop**, switch **Check / Direct live**, **Automatic off** (emergency stop), level, OpenLP connection (green or red dot), **Light/Dark**, ⚙ settings |
| **Left** | List of detected references (newest first) and below it the **transcript**. Detected references are marked in gold in the transcript |
| **Right, top – On screen now** | What Berea has put live in OpenLP, with a green frame |
| **Right – Ready** | The next detected reference with its verse text (dashed gold). Below: **Show live (F9)** and **Dismiss** |
| **Bottom** | Audio input, delay, **Computing on** processor or graphics card ([Installation](INSTALLATION.md#graphics-card-windows-faster)), bible in OpenLP, **Reconnect OpenLP**, version number (small, far right) |

## First setup

Open **Settings …**:

| Tab | What to set |
|---|---|
| Audio | Input and channel, e.g. "Line-In, channel 1 (left)" or an X-USB channel. See [Audio & X32](AUDIO.md) |
| Speech recognition | Model: `large-v3-turbo` (best) or `small` for weaker computers |
| OpenLP | Address (same computer: `127.0.0.1`), port 4316, user and password if set. Click **Test connection**. The bible is selected in OpenLP; Berea shows which one. **Online bible** (e.g. BibleServer): tick the box, see [Online bibles](OPENLP.md#online-bibles-bibleserver-biblegateway-crosswalk). See [OpenLP](OPENLP.md) |
| Behaviour | Minimum confidence for automatic mode, lock time, whether songs may be replaced, interface language |

Settings are saved in `%APPDATA%\bibleref\` (Windows), `~/Library/Application Support/bibleref/` (macOS),
`~/.config/bibleref/` (Linux). The portable version stores them in the `daten` folder next to the program.
The speech models are stored there too.

## During the service

1. Start OpenLP, then Berea.
2. Click **Start** (the button turns red and reads **Stop**). The first time, the speech model is downloaded
   (about 1.6 GB). After that, starting takes a few seconds.
3. The **level** meter at the top right should move in the green range while the preacher speaks. If it turns
   red and shows "CLIPPING", turn it down on the mixer.
4. Detected references appear in the list and on the right under **Ready**.

### Modes

| Mode | Behaviour |
|---|---|
| **Check** (I decide) | Nothing is shown automatically. **Show live (F9)** puts the reference under "Ready" live. Another one from the list: select it and press Enter, double-click or **Show live (Enter)**. |
| **Direct live** (automatic) | Sure references go live at once. Uncertain ones wait under "Ready". |

You can switch the mode at any time, even while running.

### Wrong detection?

**Dismiss** (or select it in the list and press **Del**) drops the reference under "Ready". It is no longer
offered and F9 will not show it. It stays in the list, struck through.

### Keys

| Key | Effect |
|---|---|
| **F9** | show the reference under "Ready" live |
| **Enter** / double-click | show the selected reference live |
| **Del** | dismiss the selected reference |
| **Esc** | automatic off / on again (emergency stop) |

### States in the list

| State | Meaning |
|---|---|
| **● LIVE** (green) | currently shown in OpenLP |
| shown (grey) | was live, then another reference followed |
| new (gold) | suggestion. The note explains why it was not shown automatically |
| dismissed | marked as wrong by you |
| replaced | a more precise reference followed |
| invalid (red) | the bible does not have this verse (usually misheard) |
| book missing (red) | the selected bible does not contain this book |
| detected (gold) | OpenLP was not connected when it was found. Once OpenLP is running, it can still be shown live |

### Light or dark

The **☀ Light / ☾ Dark** button at the top right switches at once. In a dark tech booth the dark mode is
easier on the eyes. Under *Settings → Behaviour → Appearance* you can also choose **Automatic**: Berea then
follows the setting of Windows, macOS or Linux.

### Without OpenLP

Berea also works when OpenLP is not running: it listens, writes the transcript and lists the references.
This is handy for trying it out or when you want to type the references into OpenLP yourself.
While Berea is listening, it tries to reach OpenLP every 10 seconds. As soon as OpenLP is running, it connects
by itself, even if OpenLP was closed and reopened during the service. References found in the meantime can
then be shown live as usual. Berea shows the notice only once. **Reconnect OpenLP** at the bottom right tries at once.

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
