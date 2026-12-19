"""Settings dialog: audio, speech recognition, OpenLP, behaviour."""

from __future__ import annotations

import copy
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QTabWidget, QVBoxLayout,
                               QWidget)

from .. import gpu
from ..config import Settings
from ..openlp import OpenLPError, calibrate
from .engine import default_client
from .texts import LANGUAGES, tr

MODELS = (("large-v3-turbo", "model_turbo"), ("small", "model_small"), ("medium", "model_medium"))


def list_devices():
    """Input devices, or [] if sounddevice is missing or no audio system is available."""
    try:
        from ..audio import list_input_devices
        return list_input_devices()
    except Exception:  # noqa: BLE001
        return []


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None, devices=None, client_factory=default_client):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg_title"))
        self.settings = copy.deepcopy(settings)
        self.client_factory = client_factory
        self._devices = devices
        tabs = QTabWidget()
        tabs.addTab(self._audio_tab(), tr("tab_audio"))
        tabs.addTab(self._speech_tab(), tr("tab_speech"))
        tabs.addTab(self._openlp_tab(), tr("tab_openlp"))
        tabs.addTab(self._behaviour_tab(), tr("tab_behaviour"))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("ok"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(tabs)
        layout.addWidget(buttons)
        self.resize(620, 420)

    # ------------------------------------------------------------------ tabs

    def _audio_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self.device_box = QComboBox()
        self.channel_box = QComboBox()
        refresh = QPushButton(tr("refresh"))
        refresh.clicked.connect(lambda: self._fill_devices(reload=True))
        row = QHBoxLayout()
        row.addWidget(self.device_box, 1)
        row.addWidget(refresh)
        form.addRow(tr("device"), row)
        form.addRow(tr("channel"), self.channel_box)
        hint = QLabel(tr("audio_hint"))
        hint.setWordWrap(True)
        hint.setObjectName("hint")
        form.addRow(hint)
        self.device_box.currentIndexChanged.connect(self._fill_channels)
        self._fill_devices()
        return w

    def _fill_devices(self, reload: bool = False) -> None:
        if reload or self._devices is None:
            self._devices = list_devices()
        self.device_box.blockSignals(True)
        self.device_box.clear()
        self.device_box.addItem(tr("device_default"), None)
        select = 0
        for d in self._devices:
            self.device_box.addItem(f"{d.name}  ({d.channels} ch, {d.api})", d)
            if d.index == self.settings.device and (not self.settings.device_name or d.name == self.settings.device_name):
                select = self.device_box.count() - 1
        self.device_box.setCurrentIndex(select)
        self.device_box.blockSignals(False)
        self._fill_channels()

    def _fill_channels(self) -> None:
        d = self.device_box.currentData()
        channels = d.channels if d else 2
        self.channel_box.clear()
        self.channel_box.addItem(tr("channel_mix"), 0)
        for n in range(1, channels + 1):
            label = {1: tr("channel_left"), 2: tr("channel_right")}.get(n) if channels == 2 else None
            self.channel_box.addItem(label or tr("channel_n", n=n), n)
        idx = self.channel_box.findData(self.settings.channel)
        self.channel_box.setCurrentIndex(max(idx, 0))

    def _speech_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self.model_box = QComboBox()
        for name, key in MODELS:
            self.model_box.addItem(tr(key), name)
        idx = self.model_box.findData(self.settings.model)
        if idx < 0:
            self.model_box.addItem(self.settings.model, self.settings.model)
            idx = self.model_box.count() - 1
        self.model_box.setCurrentIndex(idx)
        self.threads_box = QSpinBox(minimum=0, maximum=64, value=self.settings.threads)
        form.addRow(tr("model"), self.model_box)
        form.addRow(tr("threads"), self.threads_box)
        self.gpu_box = QComboBox()
        for kind in gpu.KINDS:
            self.gpu_box.addItem(tr(f"gpu_{kind}_item"), kind)
        self.gpu_box.setCurrentIndex(max(self.gpu_box.findData(gpu.chosen(self.settings)), 0))
        self.gpu_hint = QLabel()
        self.gpu_hint.setWordWrap(True)
        self.gpu_hint.setObjectName("hint")
        self.gpu_box.currentIndexChanged.connect(self._gpu_changed)
        form.addRow(tr("gpu"), self.gpu_box)
        form.addRow(self.gpu_hint)
        self._gpu_changed()
        return w

    def _gpu_changed(self) -> None:
        kind = self.gpu_box.currentData()
        if not gpu.supported():
            self.gpu_box.setCurrentIndex(0)
            self.gpu_box.setEnabled(False)
            self.gpu_hint.setText(tr("gpu_only_windows"))
            return
        lines = [tr("gpu_hint")]
        if kind != "cpu" and gpu.installed(kind):
            lines.append(tr("gpu_installed"))
        if kind == "amd" and gpu.active() != "amd" and "ctranslate2" in sys.modules:
            lines.append(tr("gpu_restart"))
        self.gpu_hint.setText("\n".join(lines))

    def _openlp_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        s = self.settings
        self.host_edit = QLineEdit(s.openlp_host)
        self.port_box = QSpinBox(minimum=1, maximum=65535, value=s.openlp_port)
        self.user_edit = QLineEdit(s.openlp_user)
        self.pass_edit = QLineEdit(s.openlp_password)
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.bible_label = QLabel(tr("bible_openlp"))     # the bible is chosen in OpenLP, not here
        self.bible_label.setWordWrap(True)
        self.bible_label.setObjectName("hint")
        self.online_box = QCheckBox(tr("online_bible"))
        self.online_box.setToolTip(tr("online_tip"))
        self.online_box.setChecked(s.online_bible)
        self.names_box = QComboBox()
        for code in ("en", "de"):
            self.names_box.addItem(tr(f"online_names_{code}"), code)
        self.names_box.setCurrentIndex(max(self.names_box.findData(s.online_names), 0))
        self.probe_btn = QPushButton(tr("online_probe"))
        self.probe_btn.clicked.connect(self.probe_online)
        online_hint = QLabel(tr("online_tip"))
        online_hint.setWordWrap(True)
        online_hint.setObjectName("hint")
        self.online_box.toggled.connect(lambda on: (self.names_box.setEnabled(on), self.probe_btn.setEnabled(on)))
        self.names_box.setEnabled(s.online_bible)
        self.probe_btn.setEnabled(s.online_bible)
        test = QPushButton(tr("test_connection"))
        test.clicked.connect(self.test_connection)
        self.conn_label = QLabel("")
        self.conn_label.setWordWrap(True)
        self.conn_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(tr("host"), self.host_edit)
        form.addRow(tr("port"), self.port_box)
        form.addRow(tr("user"), self.user_edit)
        form.addRow(tr("password"), self.pass_edit)
        form.addRow(tr("bible"), self.bible_label)
        form.addRow(self.online_box)
        form.addRow(online_hint)
        form.addRow(tr("online_names"), self.names_box)
        form.addRow(self.probe_btn)
        form.addRow(test)
        form.addRow(self.conn_label)
        return w

    def _behaviour_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        s = self.settings
        self.threshold_box = QDoubleSpinBox(minimum=0.5, maximum=1.0, singleStep=0.05, decimals=2,
                                            value=s.threshold)
        self.lock_box = QDoubleSpinBox(minimum=0, maximum=120, singleStep=1, decimals=0, value=s.lock_seconds)
        self.protect_box = QCheckBox(tr("protect"))
        self.protect_box.setChecked(s.protect_other_items)
        self.service_box = QCheckBox(tr("allow_service"))
        self.service_box.setChecked(s.allow_service_mode)
        self.lang_box = QComboBox()
        for code, name in LANGUAGES.items():
            self.lang_box.addItem(name, code)
        self.lang_box.setCurrentIndex(max(self.lang_box.findData(s.ui_language), 0))
        self.theme_box = QComboBox()
        for code in ("auto", "hell", "dunkel"):
            self.theme_box.addItem(tr(f"theme_{code}"), code)
        self.theme_box.setCurrentIndex(max(self.theme_box.findData(s.theme), 0))
        form.addRow(tr("threshold"), self.threshold_box)
        form.addRow(tr("lock"), self.lock_box)
        form.addRow(self.protect_box)
        form.addRow(self.service_box)
        lang_row = QHBoxLayout()
        lang_row.addWidget(self.lang_box)
        lang_row.addWidget(QLabel(tr("restart_hint")))
        lang_row.addStretch()
        form.addRow(tr("ui_language"), lang_row)
        form.addRow(tr("theme"), self.theme_box)
        return w

    # ------------------------------------------------------------------ actions

    def test_connection(self) -> bool:
        s = self.result_settings()
        QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            client = self.client_factory(s)
            client.connect()
            if s.online_bible:                         # never search an online bible (OpenLP 3.1 crashes)
                from ..online import online_setup
                setup = online_setup(client.bibles()[1], s.online_names)
            else:
                setup = calibrate(client)
        except OpenLPError as e:
            self.conn_label.setText(f"✗ {e}")
            self.conn_label.setStyleSheet("color: #c0392b;")
            return False
        finally:
            QGuiApplication.restoreOverrideCursor()
        self.bible_label.setText(tr("bible_selected", bible=setup.bible))
        if setup.online:
            self.conn_label.setText(tr("conn_ok_online", bible=setup.bible))
            self.conn_label.setStyleSheet("color: #1e8449;")
            return True
        text = tr("conn_ok", bible=setup.bible, books=len(setup.names))
        if setup.missing:
            text += f"\n! {', '.join(setup.missing)}"
        self.conn_label.setText(text)
        self.conn_label.setStyleSheet("color: #1e8449;")
        return True

    def probe_online(self) -> bool:
        """Online bible: put John 3:16 live with the chosen book names (safe: OpenLP does it in its main thread)."""
        from ..online import online_setup
        from ..reference import Reference
        s = self.result_settings()
        query = online_setup("", s.online_names).query(Reference("John", 3, ((16, 16),)))
        try:
            client = self.client_factory(s)
            client.connect()
            client.go_live(query)
        except OpenLPError as e:
            self.conn_label.setText(f"✗ {e}")
            self.conn_label.setStyleSheet("color: #c0392b;")
            return False
        self.conn_label.setText(tr("online_probe_sent", query=query))
        self.conn_label.setStyleSheet("")
        return True

    def result_settings(self) -> Settings:
        s = copy.deepcopy(self.settings)
        d = self.device_box.currentData()
        s.device, s.device_name = (d.index, d.name) if d else (None, "")
        s.channel = self.channel_box.currentData() or 0
        s.model = self.model_box.currentData()
        s.threads = self.threads_box.value()
        s.gpu = self.gpu_box.currentData() or "cpu"
        s.openlp_host = self.host_edit.text().strip() or "127.0.0.1"
        s.openlp_port = self.port_box.value()
        s.openlp_user = self.user_edit.text().strip()
        s.openlp_password = self.pass_edit.text()
        s.bible = ""                                      # always the bible selected in OpenLP
        s.online_bible = self.online_box.isChecked()
        s.online_names = self.names_box.currentData() or "en"
        s.threshold = self.threshold_box.value()
        s.lock_seconds = self.lock_box.value()
        s.protect_other_items = self.protect_box.isChecked()
        s.allow_service_mode = self.service_box.isChecked()
        if not s.allow_service_mode and s.mode == "ablauf":
            s.mode = "pruefen"
        s.ui_language = self.lang_box.currentData()
        s.theme = self.theme_box.currentData()
        return s
