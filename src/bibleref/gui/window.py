"""Main window."""

from __future__ import annotations

import time

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QAction, QColor, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QHeaderView,
                               QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QSplitter,
                               QStatusBar, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import __version__ as VERSION
from .. import config
from ..presenter import INVALID, IN_SERVICE, LIVE, MISSING_BOOK, NEW, REPLACED, SHOWN, Suggestion
from .engine import DETECTED, Engine
from .settings_dialog import SettingsDialog
from .texts import tr, tr_status
from .widgets import LevelMeter


COLS = ("col_no", "col_time", "col_ref", "col_conf", "col_status", "col_text")
GREY = {INVALID, MISSING_BOOK, REPLACED}


class MainWindow(QMainWindow):
    def __init__(self, settings: config.Settings, engine: Engine | None = None, save_settings: bool = True,
                 devices=None):
        super().__init__()
        self.settings = settings
        self.engine = engine or Engine()
        self.engine.settings = settings
        self.save_settings = save_settings
        self._devices = devices
        self._rows: dict[int, int] = {}          # suggestion id -> row (0 = newest)
        self._suggestions: dict[int, Suggestion] = {}
        self._t0 = time.monotonic()
        self.setWindowTitle(tr("app_title"))
        self._build()
        self._connect_engine()
        if settings.window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(settings.window_geometry.encode()))
        else:
            self.resize(1000, 700)

    # ------------------------------------------------------------------ layout

    def _build(self) -> None:
        file_menu = self.menuBar().addMenu(tr("menu_file"))
        self.file_action = QAction(tr("file_test"), self, triggered=self.start_file)
        file_menu.addAction(self.file_action)
        file_menu.addAction(QAction(tr("export"), self, triggered=self.export_list,
                                    shortcut=QKeySequence.StandardKey.Save))
        file_menu.addAction(QAction(tr("settings"), self, triggered=self.open_settings))
        file_menu.addSeparator()
        file_menu.addAction(QAction(tr("quit"), self, triggered=self.close, shortcut=QKeySequence.StandardKey.Quit))
        help_menu = self.menuBar().addMenu(tr("menu_help"))
        help_menu.addAction(QAction(tr("about"), self, triggered=self.about))

        # top bar: start/stop, mode, automatic, settings
        self.start_btn = QPushButton(tr("start"))
        self.start_btn.setMinimumHeight(40)
        self.start_btn.setMinimumWidth(130)
        self.start_btn.clicked.connect(self.toggle_running)
        self.mode_box = QComboBox()
        self._fill_modes()
        self.mode_box.currentIndexChanged.connect(self._mode_changed)
        self.pause_btn = QPushButton(tr("auto_pause_btn"))
        self.pause_btn.setCheckable(True)
        self.pause_btn.setMinimumHeight(40)
        self.pause_btn.toggled.connect(self.set_paused)
        settings_btn = QPushButton(tr("settings"))
        settings_btn.setMinimumHeight(40)
        settings_btn.clicked.connect(self.open_settings)
        top = QHBoxLayout()
        top.addWidget(self.start_btn)
        top.addSpacing(12)
        top.addWidget(QLabel(tr("mode")))
        top.addWidget(self.mode_box)
        top.addWidget(self.pause_btn)
        top.addStretch()
        top.addWidget(settings_btn)

        level_row = QHBoxLayout()
        level_row.addWidget(QLabel(tr("level")))
        self.meter = LevelMeter()
        level_row.addWidget(self.meter, 1)

        # newest suggestion, big
        self.latest_ref = QLabel("–")
        f = QFont()
        f.setPointSize(f.pointSize() + 10)
        f.setBold(True)
        self.latest_ref.setFont(f)
        self.latest_text = QLabel("")
        self.latest_text.setWordWrap(True)
        self.latest_text.setStyleSheet("color: #555;")
        self.latest_btn = QPushButton(tr("show_latest"))
        self.latest_btn.setMinimumHeight(48)
        self.latest_btn.setMinimumWidth(200)
        self.latest_btn.clicked.connect(self.engine.show_latest)
        latest_box = QFrame()
        latest_box.setFrameShape(QFrame.Shape.StyledPanel)
        lb = QHBoxLayout(latest_box)
        left = QVBoxLayout()
        left.addWidget(self.latest_ref)
        left.addWidget(self.latest_text)
        lb.addLayout(left, 1)
        lb.addWidget(self.latest_btn)

        # table of suggestions
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in COLS])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        for i in range(len(COLS) - 1):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(len(COLS) - 1, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(lambda _i: self.show_selected())
        self.show_btn = QPushButton(tr("show_live"))
        self.show_btn.clicked.connect(self.show_selected)
        self.add_btn = QPushButton(tr("add_service"))
        self.add_btn.clicked.connect(self.add_selected)
        self.add_btn.setVisible(self.settings.allow_service_mode)
        btns = QHBoxLayout()
        btns.addWidget(QLabel(f"<b>{tr('suggestions')}</b>"))
        btns.addStretch()
        btns.addWidget(self.add_btn)
        btns.addWidget(self.show_btn)
        table_box = QWidget()
        tl = QVBoxLayout(table_box)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.addLayout(btns)
        tl.addWidget(self.table)

        self.transcript = QPlainTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setMaximumBlockCount(1000)
        tr_box = QWidget()
        trl = QVBoxLayout(tr_box)
        trl.setContentsMargins(0, 0, 0, 0)
        trl.addWidget(QLabel(f"<b>{tr('transcript')}</b>"))
        trl.addWidget(self.transcript)

        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(table_box)
        split.addWidget(tr_box)
        split.setSizes([400, 200])

        central = QWidget()
        main = QVBoxLayout(central)
        main.addLayout(top)
        main.addLayout(level_row)
        main.addWidget(latest_box)
        main.addWidget(split, 1)
        self.setCentralWidget(central)

        bar = QStatusBar()
        self.status_label = QLabel(tr("st_idle"))
        self.openlp_label = QLabel(tr("st_openlp_off"))
        self.delay_label = QLabel("")
        self.reconnect_btn = QPushButton(tr("reconnect"))
        self.reconnect_btn.setFlat(True)
        self.reconnect_btn.clicked.connect(self.engine.reconnect)
        bar.addWidget(self.status_label, 1)
        bar.addPermanentWidget(self.delay_label)
        bar.addPermanentWidget(self.openlp_label)
        bar.addPermanentWidget(self.reconnect_btn)
        self.setStatusBar(bar)

        QShortcut(QKeySequence(Qt.Key.Key_F9), self, activated=self.engine.show_latest)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self.pause_btn.toggle)
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(QKeySequence(key), self.table, activated=self.show_selected)
        self._update_pause_button(False)

    def _fill_modes(self) -> None:
        self.mode_box.blockSignals(True)
        self.mode_box.clear()
        self.mode_box.addItem(tr("mode_pruefen"), "pruefen")
        self.mode_box.addItem(tr("mode_live"), "live")
        if self.settings.allow_service_mode:
            self.mode_box.addItem(tr("mode_ablauf"), "ablauf")
        self.mode_box.setCurrentIndex(max(self.mode_box.findData(self.settings.mode), 0))
        self.settings.mode = self.mode_box.currentData()
        self.mode_box.blockSignals(False)

    def _connect_engine(self) -> None:
        e = self.engine
        e.level.connect(lambda lvl: self.meter.set_level(lvl.rms_db, lvl.clipping))
        e.transcript.connect(self.add_transcript)
        e.suggestion.connect(self.update_suggestion)
        e.warning.connect(self.show_warning)
        e.status.connect(self.status_label.setText)
        e.openlp_state.connect(self.set_openlp_state)
        e.running_changed.connect(self.set_running)
        e.error.connect(lambda msg: QMessageBox.critical(self, tr("app_title"), msg))
        e.delay.connect(lambda avg: self.delay_label.setText(tr("st_delay", avg=avg)))

    # ------------------------------------------------------------------ engine events

    def add_transcript(self, t) -> None:
        stamp = f"[{int(t.start // 60):02}:{int(t.start % 60):02}]"
        self.transcript.appendPlainText(f"{stamp} {t.text}")

    def update_suggestion(self, s: Suggestion) -> None:
        self._suggestions[s.id] = s
        if s.id not in self._rows:
            self.table.insertRow(0)
            self._rows = {k: v + 1 for k, v in self._rows.items()}
            self._rows[s.id] = 0
            self.table.setItem(0, 0, QTableWidgetItem(str(s.id) if s.id < 100000 else "–"))
            self.table.setItem(0, 1, QTableWidgetItem(time.strftime("%H:%M:%S")))
            self.table.item(0, 0).setData(Qt.ItemDataRole.UserRole, s.id)
        row = self._rows[s.id]
        d = s.detection
        status = tr_status(s.status) + (f" – {s.note}" if s.note else "")
        values = {2: d.reference.display(), 3: f"{d.confidence:.2f}", 4: status, 5: s.text or s.query or ""}
        for col, text in values.items():
            item = self.table.item(row, col)
            if item is None:
                item = QTableWidgetItem()
                self.table.setItem(row, col, item)
            item.setText(text)
            item.setToolTip(s.text or "")
        self._style_row(row, s)
        if s.status in (NEW, LIVE, SHOWN, DETECTED, IN_SERVICE) and row == 0:
            self.latest_ref.setText(d.reference.display())
            self.latest_text.setText((s.text or "")[:200])

    def _style_row(self, row: int, s: Suggestion) -> None:
        bg = QColor("#c8f7c5") if s.status == LIVE else (QColor("#eef7ee") if s.status == SHOWN else None)
        fg = QColor("#999999") if s.status in GREY else None
        bold = s.status in (NEW, LIVE) and s.detection.confidence >= self.settings.threshold
        for col in range(self.table.columnCount()):
            item = self.table.item(row, col)
            if not item:
                continue
            item.setBackground(bg if bg else QColor(0, 0, 0, 0))
            if fg:
                item.setForeground(fg)
            f = item.font()
            f.setBold(bold)
            item.setFont(f)

    def show_warning(self, msg: str) -> None:
        self.statusBar().showMessage(f"⚠ {msg}", 15000)
        self.transcript.appendHtml(f'<span style="color:#c0392b;">⚠ {msg}</span>')

    def set_openlp_state(self, ok: bool, text: str) -> None:
        self.openlp_label.setText(text if ok else tr("st_openlp_off"))
        self.openlp_label.setToolTip(text)
        self.openlp_label.setStyleSheet("color: #1e8449;" if ok else "color: #c0392b;")
        for w in (self.latest_btn, self.show_btn, self.add_btn):
            w.setEnabled(ok)

    def set_running(self, running: bool) -> None:
        self.start_btn.setText(tr("stop") if running else tr("start"))
        self.file_action.setEnabled(not running)

    # ------------------------------------------------------------------ user actions

    def toggle_running(self) -> None:
        if self.engine.running:
            self.engine.stop()
        else:
            self.engine.start(self.settings)

    def start_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("file_test"), "", tr("file_filter"))
        if path:
            self.engine.start(self.settings, file=path)

    def selected_id(self) -> int | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.table.item(rows[0].row(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def show_selected(self) -> None:
        sid = self.selected_id()
        if sid is not None:
            self.engine.show(sid)

    def add_selected(self) -> None:
        sid = self.selected_id()
        if sid is not None:
            self.engine.add(sid)

    def set_paused(self, paused: bool) -> None:
        self.engine.set_paused(paused)
        self._update_pause_button(paused)

    def _update_pause_button(self, paused: bool) -> None:
        self.pause_btn.setText(tr("auto_resume_btn") if paused else tr("auto_pause_btn"))
        self.pause_btn.setStyleSheet("background:#c0392b; color:white; font-weight:bold;" if paused else "")

    def _mode_changed(self) -> None:
        mode = self.mode_box.currentData()
        if mode == "ablauf":
            QMessageBox.warning(self, tr("app_title"), tr("service_warning"))
        self.settings.mode = mode
        self.engine.set_mode(mode)
        self._save()

    def open_settings(self) -> None:
        dlg = SettingsDialog(self.settings, self, devices=self._devices, client_factory=self.engine.client_factory)
        if dlg.exec():
            self.apply_settings(dlg.result_settings())

    def apply_settings(self, new: config.Settings) -> None:
        reconnect = (new.openlp_host, new.openlp_port, new.openlp_user, new.openlp_password, new.bible) != \
            (self.settings.openlp_host, self.settings.openlp_port, self.settings.openlp_user,
             self.settings.openlp_password, self.settings.bible)
        self.settings = new
        self._fill_modes()
        self.add_btn.setVisible(new.allow_service_mode)
        self.engine.apply_settings(new)
        if reconnect and (self.engine.presenter or self.engine.running):
            self.engine.reconnect()
        self._save()

    def export_rows(self) -> list[dict]:
        """Suggestions in the order they were detected (the table shows the newest first)."""
        rows = []
        for r in range(self.table.rowCount() - 1, -1, -1):
            sid = self.table.item(r, 0).data(Qt.ItemDataRole.UserRole)
            rows.append({"id": self.table.item(r, 0).text(), "clock": self.table.item(r, 1).text(),
                         "suggestion": self._suggestions[sid]})
        return rows

    def export_list(self, path: str | None = None) -> None:
        from ..export import write_csv

        if not path:
            name = time.strftime("bibelstellen-%Y-%m-%d.csv")
            path, _ = QFileDialog.getSaveFileName(self, tr("export"), name, tr("export_filter"))
        if path:
            write_csv(path, self.export_rows())
            self.statusBar().showMessage(tr("export_done", path=path), 8000)

    def about_box(self) -> QDialog:
        box = QDialog(self)
        box.setWindowTitle(tr("about"))
        icon = QLabel()
        if not self.windowIcon().isNull():
            icon.setPixmap(self.windowIcon().pixmap(72, 72))
        icon.setAlignment(Qt.AlignmentFlag.AlignTop)
        text = QLabel(tr("about_text", version=VERSION))
        text.setTextFormat(Qt.TextFormat.RichText)
        text.setWordWrap(True)
        text.setFixedWidth(420)
        ok = QPushButton(tr("ok"))
        ok.clicked.connect(box.accept)
        row = QHBoxLayout()
        row.addWidget(icon)
        row.addSpacing(12)
        row.addWidget(text)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(ok)
        layout = QVBoxLayout(box)
        layout.addLayout(row)
        layout.addLayout(buttons)
        return box

    def about(self) -> None:
        self.about_box().exec()

    def _save(self) -> None:
        if self.save_settings:
            self.settings.window_geometry = bytes(self.saveGeometry().toBase64()).decode()
            config.save(self.settings)

    def closeEvent(self, event) -> None:
        self._save()
        self.engine.shutdown()
        super().closeEvent(event)
