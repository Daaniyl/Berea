"""Interface tests – run without a screen (Qt "offscreen"), with fake audio, fake Whisper and fake OpenLP."""

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")
np = pytest.importorskip("numpy")

from PySide6.QtWidgets import QApplication  # noqa: E402

from bibleref import config  # noqa: E402
from bibleref.audio import ArraySource, InputDevice  # noqa: E402
from bibleref.gui import texts  # noqa: E402
from bibleref.gui.engine import Engine  # noqa: E402
from bibleref.gui.settings_dialog import SettingsDialog  # noqa: E402
from bibleref.gui.window import MainWindow  # noqa: E402
from bibleref.openlp import OpenLPClient  # noqa: E402
from bibleref.speech import Transcript, energy_vad  # noqa: E402

from fake_openlp import FakeOpenLP  # noqa: E402

RATE = 16000
rng = np.random.default_rng(2)


_windows = []


@pytest.fixture(scope="module")
def app():
    a = QApplication.instance() or QApplication([])
    yield a
    for w in _windows:                    # stop all worker threads before Qt objects go away
        w.engine.shutdown()
        w.close()
        w.deleteLater()
    _windows.clear()
    for w in a.topLevelWidgets():         # dialogs etc. must not outlive the application
        w.close()
        w.deleteLater()
    a.setStyleSheet("")
    a.processEvents()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    a.processEvents()


def audio(n_sentences):
    t = np.arange(int(2.0 * RATE)) / RATE
    talk = (rng.standard_normal(len(t)) * 0.1 * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t))).astype(np.float32)
    pause = (rng.standard_normal(int(1.2 * RATE)) * 0.001).astype(np.float32)
    return np.concatenate([np.concatenate([talk, pause]) for _ in range(n_sentences)])


class FakeTranscriber:
    def __init__(self, sentences):
        self.sentences, self.calls = list(sentences), 0

    def transcribe(self, u):
        text = self.sentences[self.calls] if self.calls < len(self.sentences) else ""
        self.calls += 1
        return Transcript(text, u.start, u.end, 0.01)


def wait(app, predicate, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        app.processEvents()
        if predicate():
            return True
        time.sleep(0.02)
    return False


SENTENCES = ["Wir lesen aus Johannes Kapitel 3, Vers 16.",
             "Paulus schreibt im Römerbrief, Kapitel 8, die Verse 28 bis 30.",
             "Und dann noch Hiob 19, Vers 25."]


def make_window(app, fake, mode="live", sentences=SENTENCES, port=None):
    settings = config.Settings(openlp_port=port or fake.port, mode=mode, lock_seconds=0)
    engine = Engine(source_factory=lambda s, f: ArraySource(audio(len(sentences)), RATE, realtime=False),
                    transcriber_factory=lambda s: FakeTranscriber(sentences),
                    client_factory=lambda s: OpenLPClient(s.openlp_host, s.openlp_port, timeout=1),
                    vad=energy_vad)
    win = MainWindow(settings, engine, save_settings=False, devices=[])
    _windows.append(win)
    return win


def test_live_mode_end_to_end(app, tmp_path):
    with FakeOpenLP() as fake:
        win = make_window(app, fake)
        win.show()
        win.toggle_running()
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        refs = [win.table.item(r, 2).text() for r in range(win.table.rowCount())]
        assert refs[:3] == ["Hi 19,25", "Röm 8,28–30", "Joh 3,16"]      # newest on top
        assert fake.live_calls == ["Johannes 3:16", "Römer 8:28-30"]
        assert "Buch fehlt" in win.table.item(0, 4).text()
        assert "gezeigt" in win.table.item(2, 4).text() and "LIVE" in win.table.item(1, 4).text()
        assert "Johannes" in win.transcript.toPlainText()
        csv_path = tmp_path / "liste.csv"
        win.export_list(str(csv_path))
        lines = csv_path.read_text(encoding="utf-8-sig").splitlines()
        assert lines[0].startswith("Nr;Uhrzeit;Stelle") and len(lines) == 4
        assert "Joh 3,16;Johannes 3:16;0,98;direkt;gezeigt" in lines[1] and "Hi 19,25" in lines[3]
        assert "Testbibel" not in win.openlp_label.text() and "Luther 2017" in win.openlp_label.text()
        win.engine.shutdown()
        win.close()


def test_check_mode_operator_shows(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="pruefen")
        win.toggle_running()
        # all three suggestions must be in, otherwise row 1 is not yet Röm 8 (OpenLP runs in its own thread)
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        assert fake.live_calls == []
        win.table.selectRow(1)                                   # Röm 8,28–30
        win.show_selected()
        assert wait(app, lambda: fake.live_calls == ["Römer 8:28-30"])
        win.engine.show_latest()                                 # F9: newest usable (Hiob is missing)
        assert wait(app, lambda: len(fake.live_calls) == 2)
        assert fake.live_calls[-1] == "Römer 8:28-30"
        assert wait(app, lambda: "LIVE" in win.table.item(1, 4).text())
        win.engine.shutdown()
        win.close()


def test_pause_button(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake)
        win.pause_btn.setChecked(True)
        assert win.engine._paused
        win.toggle_running()
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        assert fake.live_calls == []
        win.pause_btn.setChecked(False)
        assert not win.engine.presenter.auto_paused
        win.engine.shutdown()
        win.close()


def test_runs_without_openlp(app):
    with FakeOpenLP() as fake:
        port = fake.port
    win = make_window(app, None, port=port)                     # nobody listens on that port any more
    win.toggle_running()
    assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
    assert "erkannt" in win.table.item(2, 4).text()
    assert "nicht verbunden" in win.openlp_label.text()
    assert not win.latest_btn.isEnabled()
    win.close()


def test_audio_error_is_reported(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake)
        errors = []
        win.engine.error.disconnect()
        win.engine.error.connect(errors.append)

        def broken(_s, _f):
            raise ValueError("Kanal 5 gibt es nicht")
        win.engine.source_factory = broken
        win.toggle_running()
        assert wait(app, lambda: errors and not win.engine.running)
        assert "Kanal 5" in errors[0]
        assert win.start_btn.text() == texts.tr("start")
        win.close()


def test_settings_dialog(app):
    with FakeOpenLP() as fake:
        devices = [InputDevice(3, "X-USB", 32, 48000, "Windows WASAPI"), InputDevice(1, "Line-In", 2, 48000, "MME")]
        s = config.Settings(openlp_port=fake.port, device=3, device_name="X-USB", channel=5)
        dlg = SettingsDialog(s, devices=devices,
                             client_factory=lambda st: OpenLPClient(st.openlp_host, st.openlp_port, timeout=1))
        assert dlg.device_box.currentData().name == "X-USB"
        assert dlg.channel_box.count() == 33 and dlg.channel_box.currentData() == 5
        dlg.device_box.setCurrentIndex(2)                       # Line-In: 2 channels
        assert dlg.channel_box.count() == 3 and "links" in dlg.channel_box.itemText(1)
        assert dlg.test_connection()
        assert "Luther 2017" in dlg.bible_label.text()
        dlg.model_box.setCurrentIndex(dlg.model_box.findData("small"))
        r = dlg.result_settings()
        assert (r.device, r.device_name, r.channel, r.bible, r.model) == (1, "Line-In", 0, "", "small")
        assert fake.selected == "Luther 2017"                   # Berea never switches OpenLP's bible
        dlg.port_box.setValue(1)
        assert not dlg.test_connection() and "Keine Verbindung" in dlg.conn_label.text()
        dlg.deleteLater()


def test_service_mode_only_when_allowed(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake)
        assert win.mode_box.findData("ablauf") < 0
        s = config.Settings(**{**win.settings.to_dict(), "allow_service_mode": True})
        win.apply_settings(s)
        assert win.mode_box.findData("ablauf") >= 0 and win.add_btn.isVisibleTo(win)
        win.close()


def test_english_interface(app):
    texts.set_language("en")
    try:
        with FakeOpenLP() as fake:
            win = make_window(app, fake)
            assert win.start_btn.text() == "▶  Start" and win.mode_box.itemText(1).startswith("Direct live")
            win.close()
    finally:
        texts.set_language("de")


def test_settings_file_roundtrip(tmp_path):
    p = tmp_path / "einstellungen.json"
    s = config.Settings(device=4, device_name="X-USB", channel=7, mode="live", openlp_host="192.168.1.20")
    config.save(s, p)
    assert config.load(p) == s
    p.write_text('{"mode": "live", "unbekannt": 1}', encoding="utf-8")
    loaded = config.load(p)
    assert loaded.mode == "live" and loaded.extra == {"unbekannt": 1}
    p.write_text("kaputt", encoding="utf-8")
    assert config.load(p) == config.Settings()


def test_portable_detection(tmp_path):
    assert not config.is_portable(tmp_path)
    (tmp_path / "portable.txt").write_text("")
    assert config.is_portable(tmp_path)
    assert config.data_dir(tmp_path) == tmp_path / "daten"
    assert config.model_dir(tmp_path) == tmp_path / "daten" / "modelle"


# ---------------------------------------------------------------- new look (control-desk layout, themes)

def test_screen_preview_and_ready_card(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="pruefen")
        win.toggle_running()
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        # Hiob is missing in the fake bible -> the ready card offers the newest usable one: Röm 8
        assert win.latest_ref.text() == "Röm 8,28–30"
        assert win.screen_empty.isVisibleTo(win) and not win.live_badge.isVisibleTo(win)
        win.show_ready()                                            # F9
        assert wait(app, lambda: fake.live_calls == ["Römer 8:28-30"])
        assert wait(app, lambda: win.live_badge.isVisibleTo(win))
        assert "Röm 8,28–30" in win.screen_ref.text() and win.screen.property("live")
        assert win.latest_ref.text() == "Joh 3,16"                 # next one still waiting
        win.engine.shutdown()
        win.close()


def test_dismiss_removes_suggestion_from_ready(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="pruefen")
        win.toggle_running()
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        assert win.latest_ref.text() == "Röm 8,28–30"
        win.dismiss_ready()
        assert wait(app, lambda: "verworfen" in win.table.item(1, 4).text())
        assert win.latest_ref.text() == "Joh 3,16"
        win.engine.show_latest()                                    # a dismissed one never goes live
        assert wait(app, lambda: fake.live_calls == ["Johannes 3:16"])
        win.engine.shutdown()
        win.close()


def test_dismiss_without_openlp(app):
    win = make_window(app, None, port=1)
    win.toggle_running()
    assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
    assert win.latest_ref.text() == "Hi 19,25"
    win.dismiss_ready()
    assert wait(app, lambda: win.latest_ref.text() == "Röm 8,28–30")
    win.engine.shutdown()
    win.close()


def test_transcript_marks_reference(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="pruefen")
        win.toggle_running()
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        doc = win.transcript.document()
        cursor = doc.find("Johannes Kapitel 3")
        assert not cursor.isNull()
        assert cursor.charFormat().background().color().alpha() > 0
        win.engine.shutdown()
        win.close()


def test_theme_switch(app):
    from bibleref.gui import theme
    with FakeOpenLP() as fake:
        win = make_window(app, fake)
        theme.apply(app, "hell")
        assert not theme.current().dark
        win.toggle_theme()
        assert theme.current().dark and win.settings.theme == "dunkel"
        assert app.palette().color(app.palette().ColorRole.Window).lightness() < 80
        assert "Dunkel" in win.theme_btn.text()
        win.toggle_theme()
        assert not theme.current().dark and win.settings.theme == "hell"
        theme.apply(app, "auto")
        assert theme.choice() == "auto"
        win.engine.shutdown()
        win.close()


def test_mode_switch_is_segmented(app):
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="pruefen")
        assert win.mode_box.currentData() == "pruefen"
        win.mode_box._group.button(1).click()
        assert win.settings.mode == "live" and win.engine.settings.mode == "live"
        win.engine.shutdown()
        win.close()


def test_settings_dialog_theme(app):
    d = SettingsDialog(config.Settings(theme="dunkel"), devices=[])
    assert d.theme_box.currentData() == "dunkel"
    d.theme_box.setCurrentIndex(d.theme_box.findData("hell"))
    assert d.result_settings().theme == "hell"


class HoldSource(ArraySource):
    """Plays the sentences at once, then stays "live" with silence until stopped (like a service)."""

    def __init__(self, audio):
        super().__init__(audio, RATE)
        self.closed = False

    def read(self):
        block = super().read()
        if block is not None:
            return block
        if self.closed:
            return None
        time.sleep(0.05)
        return np.zeros(self.block, dtype=np.float32)

    def close(self):
        self.closed = True
        super().close()


def make_offline_window(app, port):
    settings = config.Settings(openlp_port=1, mode="pruefen", lock_seconds=0)
    engine = Engine(source_factory=lambda s, f: HoldSource(audio(len(SENTENCES))),
                    transcriber_factory=lambda s: FakeTranscriber(SENTENCES),
                    client_factory=lambda s: OpenLPClient("127.0.0.1", port[0], timeout=1),
                    vad=energy_vad)
    engine.retry_seconds = 0.2
    win = MainWindow(settings, engine, save_settings=False, devices=[])
    _windows.append(win)
    return win


def test_works_without_openlp_and_connects_later(app):
    port = [1]                                    # nothing listens here: OpenLP is not running
    win = make_offline_window(app, port)
    win.toggle_running()
    assert wait(app, lambda: win.table.rowCount() >= 3)
    assert win.engine.running and win.engine.presenter is None
    assert all("erkannt" in win.table.item(r, 4).text() for r in range(3))
    time.sleep(1.0)                               # several retries happen meanwhile …
    app.processEvents()
    assert win.transcript.toPlainText().count("nicht erreichbar") == 1   # … but only one message
    with FakeOpenLP() as fake:                    # OpenLP is started during the service
        port[0] = fake.port
        assert wait(app, lambda: win.engine.presenter is not None and "Luther 2017" in win.openlp_label.text())
        assert "wieder verbunden" in win.transcript.toPlainText()
        assert win.latest_btn.isEnabled()
        win.table.selectRow(1)                    # Röm 8,28–30, found while OpenLP was off
        win.show_selected()
        assert wait(app, lambda: fake.live_calls == ["Römer 8:28-30"])
        assert wait(app, lambda: "LIVE" in win.table.item(1, 4).text())
        assert win.table.rowCount() == 3          # the same row, no duplicate
        win.engine.shutdown()
        win.close()


def test_openlp_closed_during_service(app):
    port = [1]
    with FakeOpenLP() as fake:
        port[0] = fake.port
        win = make_offline_window(app, port)
        win.toggle_running()
        assert wait(app, lambda: win.table.rowCount() >= 3 and win.engine.presenter is not None)
    win.table.selectRow(2)                        # OpenLP is gone now
    win.show_selected()
    assert wait(app, lambda: win.engine.presenter is None and "verloren" in win.transcript.toPlainText()), \
        win.transcript.toPlainText()[-600:]
    assert win.engine.running and not win.latest_btn.isEnabled()
    with FakeOpenLP() as fake2:                   # OpenLP is started again
        port[0] = fake2.port
        assert wait(app, lambda: win.engine.presenter is not None)
        win.table.selectRow(2)                    # Joh 3,16
        win.show_selected()
        assert wait(app, lambda: fake2.live_calls == ["Johannes 3:16"])
        win.engine.shutdown()
        win.close()


def test_online_bible_mode(app):
    # OpenLP uses an online bible: Berea must never search (OpenLP 3.1 crashes), only go live.
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="live")
        win.settings.online_bible = True
        win.toggle_running()
        assert wait(app, lambda: not win.engine.running and win.table.rowCount() >= 3)
        assert fake.searches == []
        assert fake.live_calls[:2] == ["John 3:16", "Romans 8:28-30"]
        assert "Online-Bibel" in win.openlp_label.text()
        assert "OpenLP" in win.screen_verse.text()         # no text: OpenLP shows it
        win.engine.shutdown()
        win.close()


def test_settings_dialog_online_bible(app):
    with FakeOpenLP() as fake:
        s = config.Settings(openlp_port=fake.port)
        dlg = SettingsDialog(s, devices=[], client_factory=lambda st: OpenLPClient(st.openlp_host, st.openlp_port,
                                                                                  timeout=1))
        assert not dlg.names_box.isEnabled()
        dlg.online_box.setChecked(True)
        assert dlg.names_box.isEnabled() and dlg.probe_btn.isEnabled()
        assert dlg.test_connection() and "Online-Bibel-Modus" in dlg.conn_label.text()
        assert fake.searches == []
        dlg.names_box.setCurrentIndex(dlg.names_box.findData("de"))
        assert dlg.probe_online() and fake.live_calls == ["Johannes 3:16"]
        r = dlg.result_settings()
        assert r.online_bible and r.online_names == "de"
        dlg.deleteLater()


def test_device_and_version_in_status_bar(app):
    from bibleref import __version__, gpu
    with FakeOpenLP() as fake:
        win = make_window(app, fake, mode="pruefen", sentences=["Guten Morgen."])
        win.settings.gpu = "nvidia"
        e = win.engine
        calls = []
        e.gpu_supported = lambda: True
        e.gpu_installed = lambda kind: False
        e.gpu_download = lambda kind, progress: (calls.append(("download", kind)), progress(50, 100))
        e.gpu_activate = lambda kind: calls.append(("activate", kind))
        e.transcriber_factory = lambda s: type("T", (FakeTranscriber,), {"device": "cpu", "gpu_error": "kein Treiber"})([])
        assert win.version_label.text() == f"v{__version__}" and win.version_label.isVisibleTo(win)
        win.start_btn.click()
        assert wait(app, lambda: win.device_label.text() != "")
        assert calls == [("download", "nvidia"), ("activate", "nvidia")]
        assert win.device_label.text() == "Rechnet auf: Prozessor" and "kein Treiber" in win.device_label.toolTip()
        assert "Grafikkarte nicht nutzbar" in win.statusBar().currentMessage()
        stop(app, win)
        gpu_used = type("T", (FakeTranscriber,), {"device": "cuda", "gpu_error": None})
        e.transcriber_factory = lambda s: gpu_used([])
        e._transcriber = None
        e.gpu_installed = lambda kind: True
        e.gpu_activate = lambda kind: None
        old = gpu._active
        gpu._active = "nvidia"
        try:
            win.start_btn.click()
            assert wait(app, lambda: win.device_label.text() == "Rechnet auf: Grafikkarte (NVIDIA)")
        finally:
            gpu._active = old
        stop(app, win)


def stop(app, win):
    wait(app, lambda: win.engine.pipeline is not None or not win.engine.running, 5)
    if win.engine.running:
        win.start_btn.click()
    assert wait(app, lambda: not win.engine.running and not (win.engine._starter and win.engine._starter.is_alive()))


def test_settings_dialog_gpu_choice(app, monkeypatch):
    from bibleref import gpu
    monkeypatch.setattr(gpu, "supported", lambda: True)
    dlg = SettingsDialog(config.Settings(), devices=[])
    assert dlg.gpu_box.isEnabled() and dlg.gpu_box.currentData() == "cpu"
    dlg.gpu_box.setCurrentIndex(dlg.gpu_box.findData("nvidia"))
    assert "1–2" in dlg.gpu_hint.text()
    assert dlg.result_settings().gpu == "nvidia"
    monkeypatch.setattr(gpu, "supported", lambda: False)
    dlg2 = SettingsDialog(config.Settings(gpu="nvidia"), devices=[])
    assert not dlg2.gpu_box.isEnabled() and dlg2.result_settings().gpu == "cpu"
    assert "nur für Windows" in dlg2.gpu_hint.text()
    dlg.deleteLater()
    dlg2.deleteLater()
