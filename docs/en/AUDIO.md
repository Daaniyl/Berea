# Audio & speech recognition

*Deutsch: [../de/AUDIO.md](../de/AUDIO.md)*

This guide explains how the sermon gets into the application. It also shows how to test this before
the graphical interface exists (phase 4).

## 1. What should reach the computer

Recognition is **much better** when only the preacher's microphone reaches the computer.
Music, congregational singing and room reverb should not be in the signal.

### Behringer X32 via line-in

1. Pick a free **mix bus** (or a **matrix**).
2. Send only the pulpit or headset microphone to it, **pre-fader**. That way the level stays the same
   when the sound engineer turns the channel down in the room.
3. Route the bus to the output that feeds the computer's line-in, for example an aux out
   or a rear XLR output.
4. Set the level so the meter (see below) shows roughly −30 to −12 dB while the preacher speaks,
   and never shows "ÜBERSTEUERT" (clipping).

A line-in is usually **stereo**. If the bus is only on one side, use `--kanal 1` (left)
or `--kanal 2` (right). Otherwise both sides are mixed.

### Alternative: X-USB (the X32's USB card)

USB gives you up to 32 channels, so you can pick the preacher's mic channel directly, for example `--kanal 5`.

- **Windows:** the same device appears several times, under MME, DirectSound, WASAPI and WDM-KS.
  **MME and DirectSound only deliver 2 channels.** For more channels, choose the **WASAPI** or
  **WDM-KS** entry. ASIO is not supported.
- **macOS/Linux:** the device appears once with all channels.

## 2. Trying it out

You need Python 3.10 or newer. Install the audio and speech packages once:

```
python -m pip install -e ".[live]"
```

The commands and options are currently in German.

### List audio inputs

```
python -m bibleref geraete
```

### Listen live

```
python -m bibleref live --geraet 3 --kanal 1 --pegel
```

- `--geraet`: the device number from the list. Without it, the default input is used.
- `--kanal`: `0` = all channels mixed (default), `1` = left or channel 1, `2` = right or channel 2, and so on.
- `--pegel`: shows the input level every second.
- The first start downloads the speech model, which is about 1.6 GB.
- Stop with Ctrl+C.

### Test mode with a recording

```
python -m bibleref datei sermon.mp3
```

The file plays **in real time**, as in a service. Add `--schnell` to process it as fast as possible.

### More options

| Option | Meaning |
|---|---|
| `--modell small` | Smaller, faster model for weaker computers |
| `--threads 4` | Number of CPU cores (default: automatic) |
| `--modell-ordner PATH` | Where the speech models are stored, e.g. for the portable version |
| `--sprache` | Sermon language (default `de`; detection currently understands German only) |

## 3. How it works

1. **Capture:** the audio is read in small blocks, reduced to one channel and resampled to 16 kHz.
2. **Speech segments:** a voice activity detector (Silero VAD) cuts the sermon at breathing pauses into
   segments of about 5 to 12 seconds. Silence and music are never sent to Whisper.
3. **Transcription:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper) transcribes each segment
   **offline**. Whisper is given the Bible book names as a hint.
4. **Typical Whisper hallucinations** on silence, such as "subtitles by …", are filtered out.
5. **Detection:** the text goes to the [reference detection](RECOGNITION.md).

**Privacy:** nothing is stored and nothing is sent to the internet. The only download is the model, on first start.

## 4. Which model for which computer?

These figures come from a 107-second test sermon with 10 references, pauses and music,
run on a 4-core CPU with no graphics card:

| Model | Download | Correct | Delay (end of sentence → reference) | CPU load |
|---|---|---|---|---|
| `large-v3-turbo` (default) | ~1.6 GB | 10 of 10 | avg 5.7 s, max 9 s | ~50 % |
| `small` | ~0.5 GB | 9 of 10, plus 1 wrong reference | avg 3.9 s, max 7.6 s | ~20 % |

- **Recommendation:** use `large-v3-turbo` on computers with about 4 cores and 8 GB of RAM or more. Use `small` on weaker ones.
- An NVIDIA graphics card (CUDA) is used automatically and is much faster.
- If the computer cannot keep up, the program warns you. Then choose a smaller model.

The test sermon used a synthetic voice, so results with a real recording may differ.
**Recordings from real services are very welcome.**

## 5. Known limits

- A misheard book name can lead to a wrong reference. For example, "Psalm 23" was heard as "Verse 23",
  which gave 1 Cor 13:23, a verse that does not exist. From phase 3 on, every reference is checked
  in OpenLP before it is shown, which removes such cases.
- Whisper needs whole sentences, so a reference appears a few seconds after the preacher says it.
