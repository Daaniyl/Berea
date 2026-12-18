# Test plan for use in a church

*Deutsch: [../de/TESTPLAN.md](../de/TESTPLAN.md)*

Goal: find out whether the program reliably helps in a real service, and what to improve before version 1.0.
Plan for **three steps over two to three weeks**.

## Step 1 – check the setup (during the week, about 30 minutes)

| ✔ | Check | How |
|---|---|---|
| ☐ | Program starts | Installer or portable version, see [Installation](INSTALLATION.md) |
| ☐ | Self-test | `Berea --selbsttest report.txt` → last line "ERGEBNIS: OK" |
| ☐ | OpenLP connected | Settings → OpenLP → **Test connection** → "66 of 66 books" (or 27 for a New Testament) |
| ☐ | Right bible | The bible you show in services |
| ☐ | Audio arrives | Mixer: a bus with only the preacher's mic (pre-fader), see [Audio](AUDIO.md). The meter is green while speaking and never shows "CLIPPING" |
| ☐ | Model loaded | Click **Start** once and wait for "Listening" (first time: download of about 1.6 GB) |
| ☐ | Speech test | Say into the preacher's mic: „Wir lesen Johannes 3, Vers 16“. The reference appears after 3–8 seconds |

## Step 2 – run alongside, "Check" mode only (1–2 services)

- Mode **Check**. Nothing goes on the screen automatically.
- The OpenLP operator works **as usual** and watches whether the program finds the reference sooner.
  **F9** takes over the reference under "Ready", a double-click another one from the list.
  Drop wrong detections with **Dismiss**.
- After the service: **File → Save list (CSV)**. Fill in the column "Richtig?" (correct?) and note which
  references were said but **not detected**.

Questions to answer:

1. How many of the references said were detected? How many were wrong?
2. How many seconds after being said did each appear? (status bar: "Delay avg …")
3. Were there references that were only mentioned, not read?
4. Did the computer keep up? (Any warning that recognition cannot keep up?)

## Step 3 – try "Direct live" (if step 2 is convincing)

- Mode **Direct live**. The operator stays at the desk with a finger on **Esc** (automatic off).
- Start with a preacher who says references clearly.
- Save the list again and answer the same questions, plus:
  5. Did anything wrong or distracting go on the screen?
  6. Is the lock time right (default 8 seconds)? Is the minimum confidence right (default 0.85)?

## Feedback

Most helpful for us:

- the **CSV list** with the "Richtig?" column filled in
- a short note: operating system, computer (CPU, RAM), OpenLP version, name of the bible
- for problems: `report.txt` from the self-test and `protokoll.txt` from the data folder
- if possible and **with the preacher's consent**, a **recording** of the sermon (MP3 is fine).
  The program itself never stores audio.

Report bugs and wishes on GitHub under **Issues**, where templates are provided.

## Privacy

Everything runs on your own computer. The program stores no recording and sends nothing to the internet.
The transcript only exists in the window and is discarded when the program closes. Only what you export
explicitly (the CSV list) is saved. It is still a good idea to inform the preacher and church leadership.
