"""Main window – "control desk" layout: list and transcript on the left, screen preview and the next
reference on the right."""

from __future__ import annotations

import html
import re
import time

from PySide6.QtCore import QByteArray, QRegularExpression, Qt
from PySide6.QtGui import QAction, QColor, QFont, QKeySequence, QShortcut, QTextCharFormat, QTextDocument
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QFileDialog, QFrame, QHBoxLayout,
                               QHeaderView, QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
                               QSizePolicy, QSplitter, QStatusBar, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from .. import APP_NAME
from .. import __version__ as VERSION
from .. import config
from ..presenter import DISMISSED, INVALID, LIVE, MISSING_BOOK, NEW, REPLACED, Suggestion
from . import theme
from .engine import DETECTED, Engine
from .settings_dialog import SettingsDialog
from .texts import tr, tr_status
from .widgets import STATUS_ROLE, LevelMeter, RowDelegate, SegmentedControl, StatusDelegate

COLS = ("col_no", "col_time", "col_ref", "col_conf", "col_status", "col_text")
COL_NO, COL_TIME, COL_REF, COL_CONF, COL_STATUS, COL_TEXT = range(6)
NOTE_ROLE = Qt.ItemDataRole.UserRole + 2
GREY = {INVALID, MISSING_BOOK, REPLACED, DISMISSED}
READY = {NEW, DETECTED}               # states that can still be put live with F9


def _restyle(widget: QWidget, **props) -> None:
    """Set dynamic properties used by the style sheet and refresh the look."""
    for name, value in props.items():
        widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def _section(text: str) -> QLabel:
    label = QLabel(text.upper())
    label.setObjectName("section")
    return label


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
        self._order: list[int] = []              # suggestion ids, oldest first
        self._seen_at: dict[int, str] = {}       # suggestion id -> clock time
        self._ready: Suggestion | None = None    # next reference for F9
        self._live: Suggestion | None = None     # what Berea put on the screen
        self._connected = False
        self._t0 = time.monotonic()
        self.setWindowTitle(tr("app_title"))
        self._build()
        self._connect_engine()
        if settings.window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(settings.window_geometry.encode()))
        else:
            self.resize(1200, 760)

    # ------------------------------------------------------------------ layout

    def _build(self) -> None:
        self._build_menu()
        central = QWidget()
        main = QVBoxLayout(central)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        main.addWidget(self._build_top())
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        split.addWidget(self._build_left())
        split.addWidget(self._build_right())
        split.setStretchFactor(0, 1)
        split.setSizes([760, 420])
        main.addWidget(split, 1)
        self.setCentralWidget(central)
        self._build_status()

        QShortcut(QKeySequence(Qt.Key.Key_F9), self, activated=self.show_ready)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self.pause_btn.toggle)
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(QKeySequence(key), self.table, activated=self.show_selected)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.table, activated=self.dismiss_selected)
        self._update_pause_button(False)
        self._update_screen()
        self._update_ready()

    def _build_menu(self) -> None:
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

    def _build_top(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("topbar")
        top = QHBoxLayout(bar)
        top.setContentsMargins(16, 10, 16, 10)
        top.setSpacing(10)

        self.brand_icon = QLabel()
        self.brand_icon.setFixedSize(30, 30)
        brand = QLabel(APP_NAME)
        brand.setObjectName("brand")
        top.addWidget(self.brand_icon)
        top.addWidget(brand)
        top.addSpacing(14)

        self.start_btn = QPushButton(tr("start"))
        self.start_btn.setObjectName("startBtn")
        self.start_btn.setMinimumWidth(120)
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self.toggle_running)
        top.addWidget(self.start_btn)

        self.mode_box = SegmentedControl()
        self._fill_modes()
        self.mode_box.currentIndexChanged.connect(self._mode_changed)
        top.addWidget(self.mode_box)

        self.pause_btn = QPushButton()
        self.pause_btn.setObjectName("pauseBtn")
        self.pause_btn.setCheckable(True)
        self.pause_btn.setToolTip(tr("auto_pause_btn"))
        self.pause_btn.toggled.connect(self.set_paused)
        top.addWidget(self.pause_btn)
        top.addStretch(1)

        self.meter = LevelMeter()
        self.meter.setFixedWidth(170)
        top.addWidget(self.meter)
        self.openlp_chip = QLabel()
        self.openlp_chip.setObjectName("chip")
        top.addWidget(self.openlp_chip)
        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("chipBtn")
        self.theme_btn.setToolTip(tr("theme_tip"))
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.clicked.connect(self.toggle_theme)
        top.addWidget(self.theme_btn)
        settings_btn = QPushButton("⚙")
        settings_btn.setToolTip(tr("settings"))
        settings_btn.setFixedWidth(42)
        settings_btn.clicked.connect(self.open_settings)
        top.addWidget(settings_btn)
        self._set_chip(False)
        return bar

    def _build_left(self) -> QWidget:
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels([tr(c).upper() for c in COLS])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.table.setItemDelegate(RowDelegate(self.table))
        self.table.setItemDelegateForColumn(COL_STATUS, StatusDelegate(self.table))
        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setHighlightSections(False)
        for i in range(len(COLS)):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COL_TEXT, QHeaderView.ResizeMode.Stretch)
        header.moveSection(COL_CONF, COL_TEXT)            # confidence shown last
        self.table.doubleClicked.connect(lambda _i: self.show_selected())

        self.show_btn = QPushButton(tr("show_live"))
        self.show_btn.clicked.connect(self.show_selected)
        self.add_btn = QPushButton(tr("add_service"))
        self.add_btn.clicked.connect(self.add_selected)
        self.add_btn.setVisible(self.settings.allow_service_mode)
        hint = QLabel(tr("table_hint"))
        hint.setObjectName("hint")
        head = QHBoxLayout()
        head.setContentsMargins(16, 12, 16, 6)
        head.addWidget(_section(tr("suggestions")))
        head.addStretch()
        head.addWidget(hint)
        head.addWidget(self.add_btn)
        head.addWidget(self.show_btn)
        table_box = QWidget()
        table_box.setObjectName("pane")
        tl = QVBoxLayout(table_box)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(0)
        tl.addLayout(head)
        tl.addWidget(self.table)

        self.transcript = QPlainTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setMaximumBlockCount(1000)
        tr_box = QWidget()
        tr_box.setObjectName("pane")
        trl = QVBoxLayout(tr_box)
        trl.setContentsMargins(0, 0, 0, 0)
        trl.setSpacing(0)
        tr_head = QHBoxLayout()
        tr_head.setContentsMargins(16, 10, 16, 4)
        tr_head.addWidget(_section(tr("transcript")))
        trl.addLayout(tr_head)
        trl.addWidget(self.transcript)

        split = QSplitter(Qt.Orientation.Vertical)
        split.setChildrenCollapsible(False)
        split.addWidget(table_box)
        split.addWidget(tr_box)
        split.setSizes([420, 220])
        return split

    def _build_right(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("rightPanel")
        panel.setMinimumWidth(360)
        col = QVBoxLayout(panel)
        col.setContentsMargins(18, 14, 18, 18)
        col.setSpacing(12)

        col.addWidget(_section(tr("on_screen")))
        self.screen = QFrame()
        self.screen.setObjectName("screen")
        self.screen.setMinimumHeight(200)
        sl = QVBoxLayout(self.screen)
        sl.setContentsMargins(22, 14, 22, 18)
        badge_row = QHBoxLayout()
        self.live_badge = QLabel("● LIVE")
        self.live_badge.setObjectName("liveBadge")
        badge_row.addWidget(self.live_badge)
        badge_row.addStretch()
        sl.addLayout(badge_row)
        sl.addStretch(1)
        self.screen_verse = QLabel()
        self.screen_verse.setObjectName("screenVerse")
        self.screen_verse.setWordWrap(True)
        self.screen_ref = QLabel()
        self.screen_ref.setObjectName("screenRef")
        self.screen_empty = QLabel(tr("on_screen_empty"))
        self.screen_empty.setObjectName("screenEmpty")
        self.screen_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sl.addWidget(self.screen_verse)
        sl.addWidget(self.screen_ref)
        sl.addWidget(self.screen_empty)
        sl.addStretch(1)
        col.addWidget(self.screen)

        self.ready_card = QFrame()
        self.ready_card.setObjectName("readyCard")
        rl = QVBoxLayout(self.ready_card)
        rl.setContentsMargins(18, 14, 18, 16)
        rl.setSpacing(4)
        self.ready_label = QLabel(tr("ready"))
        self.ready_label.setObjectName("readyLabel")
        self.latest_ref = QLabel("–")
        self.latest_ref.setObjectName("readyRef")
        self.latest_text = QLabel("")
        self.latest_text.setObjectName("readyText")
        self.latest_text.setWordWrap(True)
        self.latest_text.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        rl.addWidget(self.ready_label)
        rl.addWidget(self.latest_ref)
        rl.addWidget(self.latest_text)
        col.addWidget(self.ready_card)

        self.latest_btn = QPushButton(tr("show_ready"))
        self.latest_btn.setObjectName("goldBtn")
        self.latest_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.latest_btn.clicked.connect(self.show_ready)
        self.dismiss_btn = QPushButton(tr("dismiss"))
        self.dismiss_btn.setToolTip(tr("dismiss_tip"))
        self.dismiss_btn.setMinimumHeight(38)
        self.dismiss_btn.clicked.connect(self.dismiss_ready)
        col.addWidget(self.latest_btn)
        col.addWidget(self.dismiss_btn)
        col.addStretch(1)
        return panel

    def _build_status(self) -> None:
        bar = QStatusBar()
        bar.setSizeGripEnabled(False)
        self.status_label = QLabel(tr("st_idle"))
        self.openlp_label = QLabel(tr("st_openlp_off"))
        self.delay_label = QLabel("")
        self.reconnect_btn = QPushButton(tr("reconnect"))
        self.reconnect_btn.setFlat(True)
        self.reconnect_btn.clicked.connect(self.engine.reconnect)
        self.device_label = QLabel("")             # filled once the speech model is loaded
        self.device_label.setToolTip(tr("dev_tip"))
        self.version_label = QLabel(f"v{VERSION}")
        self.version_label.setObjectName("version")
        self.version_label.setToolTip(tr("version_tip", version=VERSION))
        bar.addWidget(self.status_label, 1)
        bar.addPermanentWidget(self.delay_label)
        bar.addPermanentWidget(self.device_label)
        bar.addPermanentWidget(self.openlp_label)
        bar.addPermanentWidget(self.reconnect_btn)
        bar.addPermanentWidget(self.version_label)
        self.setStatusBar(bar)

    def show_device(self, used: str, why: str) -> None:
        self.device_label.setText(tr(f"dev_{used}"))
        self.device_label.setToolTip(f"{tr('dev_tip')}\n{why}" if why else tr("dev_tip"))

    def _fill_modes(self) -> None:
        self.mode_box.blockSignals(True)
        self.mode_box.clear()
        self.mode_box.addItem(tr("mode_short_pruefen"), "pruefen", tr("mode_pruefen"))
        self.mode_box.addItem(tr("mode_short_live"), "live", tr("mode_live"))
        if self.settings.allow_service_mode:
            self.mode_box.addItem(tr("mode_short_ablauf"), "ablauf", tr("mode_ablauf"))
        self.mode_box.setCurrentIndex(max(self.mode_box.findData(self.settings.mode), 0))
        self.settings.mode = self.mode_box.currentData()
        self.mode_box.blockSignals(False)

    def _connect_engine(self) -> None:
        e = self.engine
        e.level.connect(lambda lvl: self.meter.set_level(lvl.rms_db, lvl.clipping))
        e.transcript.connect(self.add_transcript)
        e.suggestion.connect(self.update_suggestion)
        e.warning.connect(self.show_warning)
        e.device.connect(self.show_device)
        e.status.connect(self.status_label.setText)
        e.openlp_state.connect(self.set_openlp_state)
        e.running_changed.connect(self.set_running)
        e.error.connect(lambda msg: QMessageBox.critical(self, tr("app_title"), msg))
        e.delay.connect(lambda avg: self.delay_label.setText(tr("st_delay", avg=avg)))

    # ------------------------------------------------------------------ look

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.theme_changed()

    def theme_changed(self) -> None:
        """Refresh the parts that are drawn by hand after a light/dark switch."""
        icon = self.windowIcon()
        if not icon.isNull():
            self.brand_icon.setPixmap(icon.pixmap(30, 30))
        dark = theme.current().dark
        self.theme_btn.setText(tr("theme_dark") if dark else tr("theme_light"))
        self._set_chip(self._connected)
        for sid, row in self._rows.items():
            self._style_row(row, self._suggestions[sid])
        self.table.viewport().update()
        self.meter.update()

    def toggle_theme(self) -> None:
        new = "hell" if theme.current().dark else "dunkel"
        self.settings.theme = new
        app = QApplication.instance()
        if app is not None:
            theme.apply(app, new)
        self.theme_changed()
        self._save()

    def _set_chip(self, ok: bool) -> None:
        colour = theme.GREEN if ok else theme.RED
        self.openlp_chip.setText(f'<span style="color:{colour}">●</span>&nbsp;{tr("openlp_chip")}')

    # ------------------------------------------------------------------ engine events

    def add_transcript(self, t) -> None:
        stamp = time.strftime("%H:%M")
        self.transcript.appendHtml(f'<span style="color:#8C9AAD">{stamp}</span>&nbsp;&nbsp;{html.escape(t.text)}')

    def _highlight(self, words: str) -> None:
        """Mark the words a reference was found in (searching from the end of the transcript)."""
        parts = re.findall(r"\w+", words)
        if not parts:
            return
        pattern = QRegularExpression(r"\b" + r"\W+".join(re.escape(p) for p in parts) + r"\b",
                                     QRegularExpression.PatternOption.CaseInsensitiveOption)
        doc = self.transcript.document()
        found = doc.find(pattern, doc.characterCount(), QTextDocument.FindFlag.FindBackward)
        if found.isNull():
            return
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(245, 176, 65, 70))
        fmt.setFontWeight(QFont.Weight.DemiBold)
        found.mergeCharFormat(fmt)

    def update_suggestion(self, s: Suggestion) -> None:
        new = s.id not in self._rows
        self._suggestions[s.id] = s
        if new:
            self._order.append(s.id)
            self._seen_at[s.id] = time.strftime("%H:%M:%S")
            self.table.insertRow(0)
            self._rows = {k: v + 1 for k, v in self._rows.items()}
            self._rows[s.id] = 0
            self.table.setItem(0, COL_NO, QTableWidgetItem(str(s.id) if s.id < 100000 else "–"))
            self.table.setItem(0, COL_TIME, QTableWidgetItem(self._seen_at[s.id]))
            self.table.item(0, COL_NO).setData(Qt.ItemDataRole.UserRole, s.id)
            self._highlight(s.detection.text)
        row = self._rows[s.id]
        d = s.detection
        status = tr_status(s.status) + (f" – {s.note}" if s.note else "")
        values = {COL_REF: d.reference.display(), COL_CONF: f"{d.confidence:.2f}", COL_STATUS: status,
                  COL_TEXT: s.text or s.query or ""}
        for col, text in values.items():
            item = self.table.item(row, col)
            if item is None:
                item = QTableWidgetItem()
                self.table.setItem(row, col, item)
            item.setText(text)
            item.setToolTip(s.text or "")
        status_item = self.table.item(row, COL_STATUS)
        status_item.setData(STATUS_ROLE, s.status)
        status_item.setData(NOTE_ROLE, s.note)
        self._style_row(row, s)

        if s.status == LIVE:
            self._live = s
        elif self._live is not None and self._live.id == s.id:
            self._live = None
        self._update_screen()
        self._update_ready()

    def _style_row(self, row: int, s: Suggestion) -> None:
        c = theme.current()
        grey = s.status in GREY
        for col in range(self.table.columnCount()):
            item = self.table.item(row, col)
            if not item:
                continue
            if col in (COL_NO, COL_TIME, COL_CONF, COL_TEXT) or grey:
                item.setForeground(QColor(c.muted))
            else:
                item.setForeground(QColor(c.text))
            f = item.font()
            f.setBold(col == COL_REF and not grey)
            f.setStrikeOut(s.status == DISMISSED and col == COL_REF)
            item.setFont(f)

    def _update_screen(self) -> None:
        s = self._live
        live = s is not None
        self.live_badge.setVisible(live)
        self.screen_verse.setVisible(live)
        self.screen_ref.setVisible(live)
        self.screen_empty.setVisible(not live)
        if live:
            text = s.text or tr("online_text")
            self.screen_verse.setText(text if len(text) <= 260 else text[:257].rsplit(" ", 1)[0] + " …")
            bible = getattr(getattr(self.engine, "setup", None), "bible", "") or ""
            self.screen_ref.setText(s.detection.reference.display() + (f"  ·  {bible}" if bible else ""))
        _restyle(self.screen, live=live)

    def _update_ready(self) -> None:
        ready = next((self._suggestions[i] for i in reversed(self._order)
                      if self._suggestions[i].status in READY and self._suggestions[i].usable), None)
        self._ready = ready
        if ready is None:
            self.ready_label.setText(tr("ready"))
            self.latest_ref.setText("–")
            self.latest_text.setText(tr("ready_empty"))
        else:
            self.ready_label.setText(f'{tr("ready")} · {self._seen_at.get(ready.id, "")[:5]}')
            self.latest_ref.setText(ready.detection.reference.display())
            text = ready.text or tr("online_text")
            self.latest_text.setText(text if len(text) <= 160 else text[:157].rsplit(" ", 1)[0] + " …")
        self.dismiss_btn.setEnabled(ready is not None)
        _restyle(self.ready_card, empty=ready is None)

    def show_warning(self, msg: str) -> None:
        self.statusBar().showMessage(f"⚠ {msg}", 15000)
        self.transcript.appendHtml(f'<span style="color:{theme.RED};">⚠ {html.escape(msg)}</span>')

    def set_openlp_state(self, ok: bool, text: str) -> None:
        self._connected = ok
        self.openlp_label.setText(text if ok else tr("st_openlp_off"))
        self.openlp_label.setToolTip(text)
        self.openlp_chip.setToolTip(text if ok else tr("st_openlp_off"))
        self._set_chip(ok)
        for w in (self.latest_btn, self.show_btn, self.add_btn):
            w.setEnabled(ok)

    def set_running(self, running: bool) -> None:
        self.start_btn.setText(tr("stop") if running else tr("start"))
        _restyle(self.start_btn, running=running)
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
        item = self.table.item(rows[0].row(), COL_NO)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def show_selected(self) -> None:
        sid = self.selected_id()
        if sid is not None:
            self.engine.show(sid)

    def show_ready(self) -> None:
        """F9: the reference in the "ready" card goes live (or the newest usable one)."""
        if self._ready is not None:
            self.engine.show(self._ready.id)
        else:
            self.engine.show_latest()

    def dismiss_ready(self) -> None:
        if self._ready is not None:
            self.engine.dismiss(self._ready.id)

    def dismiss_selected(self) -> None:
        sid = self.selected_id()
        if sid is not None:
            self.engine.dismiss(sid)

    def add_selected(self) -> None:
        sid = self.selected_id()
        if sid is not None:
            self.engine.add(sid)

    def set_paused(self, paused: bool) -> None:
        self.engine.set_paused(paused)
        self._update_pause_button(paused)

    def _update_pause_button(self, paused: bool) -> None:
        self.pause_btn.setText(tr("auto_short_resume") if paused else tr("auto_short_pause"))
        self.pause_btn.setToolTip(tr("auto_resume_btn") if paused else tr("auto_pause_btn"))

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
        def key(x):
            return (x.openlp_host, x.openlp_port, x.openlp_user, x.openlp_password, x.online_bible, x.online_names)
        reconnect = key(new) != key(self.settings)
        theme_changed = new.theme != self.settings.theme
        self.settings = new
        self._fill_modes()
        self.add_btn.setVisible(new.allow_service_mode)
        self.engine.apply_settings(new)
        if reconnect and (self.engine.presenter or self.engine.running):
            self.engine.reconnect()
        if theme_changed and QApplication.instance() is not None:
            theme.apply(QApplication.instance(), new.theme)
            self.theme_changed()
        self._save()

    def export_rows(self) -> list[dict]:
        """Suggestions in the order they were detected (the table shows the newest first)."""
        rows = []
        for r in range(self.table.rowCount() - 1, -1, -1):
            sid = self.table.item(r, COL_NO).data(Qt.ItemDataRole.UserRole)
            rows.append({"id": self.table.item(r, COL_NO).text(), "clock": self.table.item(r, COL_TIME).text(),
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
