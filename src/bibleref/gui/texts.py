"""Interface texts in German and English. ``tr("key", name=...)`` returns the current language."""

from __future__ import annotations

LANGUAGES = {"de": "Deutsch", "en": "English"}
_lang = "de"

T: dict[str, tuple[str, str]] = {
    "app_title": ("Berea – Bibelstellen für OpenLP", "Berea – Bible references for OpenLP"),
    # main window
    "start": ("▶  Start", "▶  Start"),
    "stop": ("■  Stopp", "■  Stop"),
    "settings": ("Einstellungen …", "Settings …"),
    "mode": ("Modus:", "Mode:"),
    "mode_pruefen": ("Prüfen – ich entscheide", "Check – I decide"),
    "mode_live": ("Direkt live – automatisch", "Direct live – automatic"),
    "mode_ablauf": ("In den Ablauf (experimentell)", "Add to service (experimental)"),
    "auto_on": ("Automatik läuft", "Automatic on"),
    "auto_paused": ("AUTOMATIK GESTOPPT", "AUTOMATIC STOPPED"),
    "auto_pause_btn": ("Automatik stoppen (Esc)", "Stop automatic (Esc)"),
    "auto_resume_btn": ("Automatik fortsetzen (Esc)", "Resume automatic (Esc)"),
    "show_live": ("Live zeigen (Enter)", "Show live (Enter)"),
    "show_latest": ("Letzte Stelle live (F9)", "Latest live (F9)"),
    "add_service": ("In den Ablauf", "Add to service"),
    "suggestions": ("Erkannte Bibelstellen", "Detected references"),
    "transcript": ("Mitschrift", "Transcript"),
    "col_no": ("Nr.", "No."),
    "col_time": ("Zeit", "Time"),
    "col_ref": ("Stelle", "Reference"),
    "col_conf": ("Sicherheit", "Confidence"),
    "col_status": ("Zustand", "State"),
    "col_text": ("Text", "Text"),
    "level": ("Pegel", "Level"),
    "mode_short_pruefen": ("Prüfen", "Check"),
    "mode_short_live": ("Direkt live", "Direct live"),
    "mode_short_ablauf": ("In den Ablauf", "Add to service"),
    "auto_short_pause": ("⏸  Automatik aus", "⏸  Automatic off"),
    "auto_short_resume": ("▶  Automatik an", "▶  Automatic on"),
    "on_screen": ("JETZT AUF DER LEINWAND", "ON SCREEN NOW"),
    "on_screen_empty": ("Noch keine Stelle von Berea live.", "Nothing from Berea live yet."),
    "ready": ("BEREIT", "READY"),
    "ready_empty": ("Noch keine neue Stelle erkannt.", "No new reference detected yet."),
    "show_ready": ("Live zeigen   F9", "Show live   F9"),
    "dismiss": ("Verwerfen", "Dismiss"),
    "dismiss_tip": ("Falsch erkannt – nicht mehr anbieten", "Wrong detection – do not offer it any more"),
    "table_hint": ("Doppelklick oder Enter = live", "Double-click or Enter = live"),
    "theme_light": ("☀  Hell", "☀  Light"),
    "theme_dark": ("☾  Dunkel", "☾  Dark"),
    "theme_tip": ("Hell/Dunkel umschalten", "Switch light/dark"),
    "theme": ("Darstellung:", "Appearance:"),
    "theme_auto": ("Automatisch (wie das System)", "Automatic (like the system)"),
    "theme_hell": ("Hell", "Light"),
    "theme_dunkel": ("Dunkel", "Dark"),
    "openlp_chip": ("OpenLP", "OpenLP"),
    "clipping": ("ÜBERSTEUERT", "CLIPPING"),
    # status
    "st_idle": ("Bereit. Auf „Start“ klicken.", "Ready. Click “Start”."),
    "st_connecting": ("Verbinde mit OpenLP …", "Connecting to OpenLP …"),
    "st_openlp_ok": ("OpenLP: {bible} ({books} Bücher)", "OpenLP: {bible} ({books} books)"),
    "st_openlp_off": ("OpenLP: nicht verbunden", "OpenLP: not connected"),
    "st_openlp_failed": ("OpenLP ist nicht erreichbar. Berea hört trotzdem zu und listet die Stellen auf; "
                         "sobald OpenLP läuft, verbindet es sich von selbst.",
                         "OpenLP is not reachable. Berea keeps listening and lists the references; "
                         "it connects by itself as soon as OpenLP is running."),
    "st_openlp_lost": ("Verbindung zu OpenLP verloren. Berea hört weiter zu und verbindet sich wieder, "
                       "sobald OpenLP läuft.",
                       "Lost the connection to OpenLP. Berea keeps listening and reconnects as soon as "
                       "OpenLP is running."),
    "st_openlp_back": ("OpenLP ist wieder verbunden. Stellen von vorher lassen sich jetzt auch live zeigen.",
                       "OpenLP is connected again. Earlier references can now be shown live too."),
    "st_loading_model": ("Lade Sprachmodell „{model}“ … (beim ersten Mal Download, ca. {size})",
                         "Loading speech model “{model}” … (first time: download, about {size})"),
    "st_listening": ("Höre zu: {device}", "Listening: {device}"),
    "st_stopped": ("Gestoppt.", "Stopped."),
    "st_delay": ("Verzögerung Ø {avg:.1f} s", "Delay avg {avg:.1f} s"),
    "reconnect": ("OpenLP neu verbinden", "Reconnect OpenLP"),
    "err_audio": ("Audioeingang konnte nicht geöffnet werden:\n{err}",
                  "Could not open the audio input:\n{err}"),
    "err_model": ("Sprachmodell konnte nicht geladen werden:\n{err}", "Could not load the speech model:\n{err}"),
    "err_missing": ("Für die Spracherkennung fehlen Pakete: {err}\nInstallation: pip install \"bibleref[live]\"",
                    "Packages for speech recognition are missing: {err}\nInstall: pip install \"bibleref[live]\""),
    "file_test": ("Testmodus: Audiodatei abspielen …", "Test mode: play an audio file …"),
    "file_filter": ("Audiodateien (*.wav *.mp3 *.m4a *.ogg *.flac);;Alle Dateien (*)",
                    "Audio files (*.wav *.mp3 *.m4a *.ogg *.flac);;All files (*)"),
    "export": ("Liste speichern (CSV) …", "Save list (CSV) …"),
    "export_filter": ("Tabelle (*.csv)", "Table (*.csv)"),
    "export_done": ("Gespeichert: {path}", "Saved: {path}"),
    "menu_file": ("&Datei", "&File"),
    "menu_help": ("&Hilfe", "&Help"),
    "quit": ("Beenden", "Quit"),
    "about": ("Über …", "About …"),
    "about_text": (
        "<b>Berea</b> {version} – Bibelstellen für OpenLP<br><br>"
        "Hört die Predigt mit, erkennt Bibelstellen und zeigt sie in OpenLP.<br><br>"
        "<i>„Sie forschten täglich in der Schrift, ob sich’s so verhielte.“ (Apg 17,11)</i><br><br>"
        "Alles läuft offline auf diesem Rechner; es wird keine Aufnahme gespeichert.<br><br>"
        "Frei für alle Gemeinden. Lizenz: GNU GPL Version 3 oder neuer, ohne Gewährleistung.",
        "<b>Berea</b> {version} – Bible references for OpenLP<br><br>"
        "Listens to the sermon, detects Bible references and shows them in OpenLP.<br><br>"
        "<i>“They examined the Scriptures every day to see if these things were so.” (Acts 17:11)</i><br><br>"
        "Everything runs offline on this computer; nothing is recorded.<br><br>"
        "Free for every church. License: GNU GPL version 3 or later, no warranty."),
    "service_warning": (
        "Achtung: Beim Aufnehmen in den Ablauf stürzt OpenLP bis mindestens Version 3.1 ab "
        "(Fehler in OpenLP). Nur zum Testen, nicht im Gottesdienst verwenden!",
        "Warning: adding to the service crashes OpenLP up to at least version 3.1 "
        "(a bug in OpenLP). For testing only, not during a service!"),
    # settings dialog
    "dlg_title": ("Einstellungen", "Settings"),
    "tab_audio": ("Audio", "Audio"),
    "tab_speech": ("Spracherkennung", "Speech recognition"),
    "tab_openlp": ("OpenLP", "OpenLP"),
    "tab_behaviour": ("Verhalten", "Behaviour"),
    "device": ("Audioeingang:", "Audio input:"),
    "device_default": ("Standardeingang des Systems", "System default input"),
    "channel": ("Kanal:", "Channel:"),
    "channel_mix": ("Alle gemischt", "All mixed"),
    "channel_n": ("Kanal {n}", "Channel {n}"),
    "channel_left": ("Kanal 1 (links)", "Channel 1 (left)"),
    "channel_right": ("Kanal 2 (rechts)", "Channel 2 (right)"),
    "refresh": ("Aktualisieren", "Refresh"),
    "audio_hint": (
        "Tipp: Am Mischpult (z. B. X32) einen eigenen Bus nur mit dem Predigermikrofon (pre-fader) "
        "auf den Line-In legen. Windows + X-USB: für mehr als 2 Kanäle den Eintrag mit WASAPI oder WDM-KS wählen.",
        "Tip: on the mixer (e.g. X32), feed a dedicated bus with only the preacher's mic (pre-fader) to "
        "the line-in. Windows + X-USB: for more than 2 channels choose the WASAPI or WDM-KS entry."),
    "model": ("Modell:", "Model:"),
    "model_turbo": ("large-v3-turbo – beste Erkennung (empfohlen, ca. 1,6 GB)",
                    "large-v3-turbo – best recognition (recommended, about 1.6 GB)"),
    "model_small": ("small – schneller, für schwache Rechner (ca. 0,5 GB)",
                    "small – faster, for weaker computers (about 0.5 GB)"),
    "model_medium": ("medium – dazwischen (ca. 1,5 GB)", "medium – in between (about 1.5 GB)"),
    "threads": ("CPU-Kerne (0 = automatisch):", "CPU cores (0 = automatic):"),
    "host": ("Rechner (Adresse):", "Computer (address):"),
    "port": ("Port:", "Port:"),
    "user": ("Benutzer (falls Passwort):", "User (if password set):"),
    "password": ("Passwort:", "Password:"),
    "bible": ("Bibel:", "Bible:"),
    "bible_openlp": ("Die Bibel, die in OpenLP gewählt ist. Umstellen in OpenLP im Bereich „Bibeln“.",
                     "The bible selected in OpenLP. Change it in OpenLP's \"Bibles\" panel."),
    "online_bible": ("Online-Bibel in OpenLP (z. B. BibleServer)", "Online bible in OpenLP (e.g. BibleServer)"),
    "online_tip": ("Für Bibeln, die OpenLP aus dem Internet lädt. Berea sucht dann nicht in OpenLP (OpenLP 3.1 stürzt "
                   "dabei ab), sondern prüft die Stellen selbst und schaltet sie nur live.",
                   "For bibles OpenLP downloads from the internet. Berea then does not search in OpenLP (OpenLP 3.1 "
                   "crashes), it checks references itself and only puts them live."),
    "online_names": ("Buchnamen:", "Book names:"),
    "online_names_en": ("Englisch (Standard bei Online-Bibeln)", "English (default for online bibles)"),
    "online_names_de": ("Deutsch (OpenLP: Buchnamen in Programmsprache)", "German (OpenLP: book names in app language)"),
    "online_probe": ("Probe: Johannes 3,16 live zeigen", "Try: show John 3:16 live"),
    "online_probe_sent": ("Gesendet: „{query}“. Steht der Vers jetzt in OpenLP live? Wenn nicht, die andere "
                          "Einstellung bei „Buchnamen“ wählen.",
                          "Sent: \"{query}\". Is the verse live in OpenLP now? If not, choose the other book names."),
    "conn_ok_online": ("✓ Verbunden. Bibel „{bible}“ (Online-Bibel-Modus: Berea prüft die Stellen selbst).",
                       "✓ Connected. Bible \"{bible}\" (online bible mode: Berea checks references itself)."),
    "st_openlp_online": ("OpenLP: {bible} (Online-Bibel)", "OpenLP: {bible} (online bible)"),
    "online_text": ("Den Bibeltext zeigt OpenLP (Online-Bibel).", "OpenLP shows the text (online bible)."),
    "bible_selected": ("„{bible}“ (in OpenLP gewählt; umstellen in OpenLP im Bereich „Bibeln“)",
                       "\"{bible}\" (selected in OpenLP; change it in OpenLP's \"Bibles\" panel)"),
    "test_connection": ("Verbindung testen", "Test connection"),
    "conn_ok": ("✓ Verbunden. Bibel „{bible}“: {books} von 66 Büchern.",
                "✓ Connected. Bible “{bible}”: {books} of 66 books."),
    "threshold": ("Mindest-Sicherheit für Automatik:", "Minimum confidence for automatic:"),
    "lock": ("Stelle bleibt mindestens (Sekunden):", "Keep a reference on screen at least (seconds):"),
    "protect": ("Lieder, Präsentationen und Bilder nicht automatisch überblenden",
                "Do not automatically replace songs, presentations or images"),
    "allow_service": ("Modus „In den Ablauf“ erlauben (experimentell, OpenLP stürzt ab)",
                      "Allow mode “Add to service” (experimental, OpenLP crashes)"),
    "ui_language": ("Sprache der Oberfläche:", "Interface language:"),
    "restart_hint": ("(gilt nach Neustart)", "(after restart)"),
    "ok": ("OK", "OK"),
    "cancel": ("Abbrechen", "Cancel"),
}

STATUS = {  # presenter states -> (de, en)
    "neu": ("neu", "new"),
    "live": ("LIVE", "LIVE"),
    "im Ablauf": ("im Ablauf", "in service"),
    "ungültig": ("ungültig", "invalid"),
    "Buch fehlt": ("Buch fehlt", "book missing"),
    "ersetzt": ("ersetzt", "replaced"),
    "gezeigt": ("gezeigt", "shown"),
    "verworfen": ("verworfen", "dismissed"),
    "erkannt": ("erkannt", "detected"),
}


def set_language(lang: str) -> None:
    global _lang
    _lang = lang if lang in LANGUAGES else "de"


def language() -> str:
    return _lang


def tr(key: str, **kw) -> str:
    de, en = T.get(key, (key, key))
    text = en if _lang == "en" else de
    return text.format(**kw) if kw else text


def tr_status(status: str) -> str:
    de, en = STATUS.get(status, (status, status))
    return en if _lang == "en" else de
