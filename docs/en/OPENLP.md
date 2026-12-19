# Connecting to OpenLP

*Deutsch: [../de/OPENLP.md](../de/OPENLP.md)*

The application controls OpenLP through OpenLP's official remote API.
OpenLP itself is not modified and needs no extra software.

## 1. OpenLP settings (once)

1. **Enable the remote:** *Settings → Manage Plugins → "Remote"* must be **active**.
   In OpenLP 3 it usually already is.
2. **Port:** *Settings → Configure OpenLP → Remote*. The default is **4316**.
   This page also shows the computer's address, which you need for a second PC.
3. **Password** (recommended if OpenLP can be reached on the church network): on the same page,
   turn on user authentication and set a user name and password.
4. **Bible:** at least one bible must be imported. The application uses the bible selected
   as "primary bible" in OpenLP. To use another translation, select it **in OpenLP** ("Bibles"
   panel). Berea does not switch the bible itself, because OpenLP can crash when it does.
   `--bibel` only checks that the right bible is selected.
5. How verses look on screen (one verse per slide, verse numbers, theme) is set in OpenLP as usual.
   The application does not change any of it.

**Second computer:** the application can run on another PC on the same network, which takes load
off the presentation computer. Pass `--adresse 192.168.1.20` (the OpenLP computer's address) and allow
port 4316 in that computer's firewall.

## 2. Testing the connection

```
python -m bibleref openlp
python -m bibleref openlp --adresse 192.168.1.20 --benutzer openlp --passwort secret --bibel "KJV"
python -m bibleref openlp --live-test
```

The application checks the connection and logs in. Then it **learns the bible**:

- **Book names:** OpenLP only understands the book names stored in each bible, for example "John",
  "Johannes" or "Joh". The application tries all 66 books to find, for each one, a spelling that
  selects **exactly one** book. This stops "Phil" from also matching Philemon, for example.
  A German bible text stored with **English book names** ("John", "1 Kings", "Song of Solomon")
  works the same way: the preacher says "Johannes 3,16", Berea sends "John 3:16" to OpenLP.
- **Separators:** the default is "John 3:16-18,20". Custom separators set in OpenLP
  (*Settings → Bibles*) are detected automatically.

This takes about a second. Books missing from a bible (e.g. a New Testament only) are listed.

`--live-test` finally puts John 3:16 live. Note that this shows on the screen.

## Online bibles (BibleServer, BibleGateway, Crosswalk)

If OpenLP downloads the bible from the internet, **OpenLP 3.1 crashes** as soon as another program searches it.
This is a bug in OpenLP (see the [bug report](../openlp-fehlerbericht.md)). For such bibles Berea has an
**online bible mode**:

1. *Settings → OpenLP*: tick **"Online bible in OpenLP"**.
2. Click **"Try: show John 3:16 live"**. If the verse appears in OpenLP, you are done. If not, choose "German" under
   **Book names** and try again (only needed if OpenLP's *Settings → Bibles* uses book names in the application language).

In this mode Berea never searches in OpenLP. It checks references itself (does the chapter exist, are there that
many verses?) and only sends them to go live, exactly as if you had typed them in OpenLP. Differences:

- The check is a little generous: a verse just beyond the end of a chapter is still sent; OpenLP then shows nothing new.
- You see the text in OpenLP, not in Berea.
- OpenLP needs internet during the service to download new chapters.

With an imported bible you do not need this mode.

## 3. The three modes

Add `--openlp` to `live` or `datei`:

```
python -m bibleref live --geraet 3 --kanal 1 --openlp --modus pruefen
python -m bibleref live --geraet 3 --kanal 1 --openlp --modus live
```

### Check (`pruefen`, default)

Every detected reference is looked up in OpenLP and listed as a **numbered suggestion**, together
with the start of the verse text. Nothing is shown unless the operator chooses it:

| Input | Effect |
|---|---|
| `3` + Enter | put suggestion 3 live |
| Enter | put the newest suggestion live |
| `a 3` + Enter | add suggestion 3 to the service (experimental, see below) |

### Direct live (`live`)

References with a high **confidence** (0.85 or more, set with `--schwelle`) go live immediately.
These rules keep the screen calm and correct:

- **Only valid references:** every reference is first looked up in the bible. If the verse does
  not exist (e.g. a misheard number), it is dropped.
- **Lock time** (default 8 seconds, `--sperrzeit`): a reference shown automatically stays at least
  this long. A new reference arriving in that time **waits** and is shown afterwards. If several
  arrive, the newest wins. A refinement ("Psalm 23" … "verse 4") replaces it at once.
- **Songs stay:** if a song, presentation or image is live in OpenLP, the automatic mode does
  **not** cover it. The reference is only suggested. Use `--auch-ueber-lieder` to allow it.
- **Pause:** `p` + Enter pauses or resumes the automatic mode, for example during prayer.
- Uncertain references (e.g. only "Romans 8" without a verse) stay suggestions. Put them live by number.

### Add to service (`ablauf`, experimental)

This mode adds references to OpenLP's service. **OpenLP up to at least 3.1 crashes when this is done
through the API.** This is a bug in OpenLP; see the [bug report](../openlp-fehlerbericht.md).
The mode therefore needs `--experimentell` and is **not meant for services**.

## 4. States

| State | Meaning |
|---|---|
| neu (new) | suggestion, not shown yet |
| LIVE | shown in OpenLP |
| ersetzt (replaced) | a more precise reference followed ("1 Cor 13" → "1 Cor 13:7") |
| ungültig (invalid) | the bible does not have this verse (usually a misheard number) |
| Buch fehlt (book missing) | the selected bible does not contain this book |

## 5. Troubleshooting

| Message | Fix |
|---|---|
| "Keine Verbindung zu OpenLP" (no connection) | Is OpenLP running with the remote enabled? Check address, port and firewall |
| "OpenLP verlangt eine Anmeldung" (login required) | Pass `--benutzer` and `--passwort` as set in OpenLP |
| "Anmeldung fehlgeschlagen" (login failed) | Wrong user name or password |
| "OpenLP versteht keine Versangaben …" | Reset the separators in OpenLP (*Settings → Bibles*) to the defaults |

Tested with OpenLP 3.1 (API version 2). OpenLP 2.x is not supported.
