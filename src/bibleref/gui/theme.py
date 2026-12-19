"""Light and dark look of the interface (Qt style sheet plus palette).

``apply(app, "auto" | "hell" | "dunkel")`` sets the look for the whole program. "auto" follows the
operating system and switches along when the system changes.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette

THEMES = ("auto", "hell", "dunkel")
GOLD, GOLD_TEXT, RED, GREEN = "#F5B041", "#1D1405", "#E5484D", "#22A06B"


@dataclass(frozen=True)
class Colors:
    dark: bool
    bg: str
    surface: str
    surface2: str
    border: str
    text: str
    muted: str
    accent: str
    accent_text: str
    row_sel: str
    chip: str
    live_bg: str
    live_text: str
    new_bg: str
    new_text: str
    shown_bg: str
    shown_text: str
    warn_bg: str
    warn_text: str
    screen: str


LIGHT = Colors(False, bg="#F3F5F8", surface="#FFFFFF", surface2="#F7F9FB", border="#E1E7EE", text="#17212E",
               muted="#66758A", accent="#1F5FA0", accent_text="#FFFFFF", row_sel="#E3EEFA", chip="#EBEFF5",
               live_bg="#DDF3E8", live_text="#137A4E", new_bg="#FFF0D4", new_text="#8F5300",
               shown_bg="#EBEFF5", shown_text="#66758A", warn_bg="#FDE7E8", warn_text="#B4232A", screen="#0E1621")
DARK = Colors(True, bg="#0F141B", surface="#171E28", surface2="#1B2330", border="#2A3544", text="#E6ECF3",
              muted="#8C9AAD", accent="#4C9BE8", accent_text="#0B1220", row_sel="#1D3048", chip="#222C39",
              live_bg="#133A29", live_text="#4ADE9A", new_bg="#3C2C10", new_text="#F5B041",
              shown_bg="#222C39", shown_text="#8C9AAD", warn_bg="#3E1A1D", warn_text="#FF8A8E", screen="#05080C")

_current: Colors = LIGHT
_choice = "auto"
_listening = False


def current() -> Colors:
    return _current


def choice() -> str:
    return _choice


def system_is_dark() -> bool:
    app = QGuiApplication.instance()
    if app is None:
        return False
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:                      # Qt < 6.5: guess from the palette
        return app.palette().color(QPalette.ColorRole.Window).lightness() < 128


def resolve(name: str) -> Colors:
    if name == "dunkel":
        return DARK
    if name == "hell":
        return LIGHT
    return DARK if system_is_dark() else LIGHT


def apply(app, name: str = "auto") -> Colors:
    """Set the look for the whole program and return the colours in use."""
    global _current, _choice, _listening
    _choice = name if name in THEMES else "auto"
    _current = resolve(_choice)
    app.setStyle("Fusion")
    app.setPalette(palette(_current))
    app.setStyleSheet(stylesheet(_current))
    if not _listening:
        try:
            app.styleHints().colorSchemeChanged.connect(lambda _s: _follow_system(app))
            _listening = True
        except AttributeError:
            pass
    return _current


def _follow_system(app) -> None:
    if _choice == "auto":
        apply(app, "auto")
        for w in app.topLevelWidgets():
            if hasattr(w, "theme_changed"):
                w.theme_changed()


def palette(c: Colors) -> QPalette:
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: c.bg, QPalette.ColorRole.WindowText: c.text,
        QPalette.ColorRole.Base: c.surface, QPalette.ColorRole.AlternateBase: c.surface2,
        QPalette.ColorRole.Text: c.text, QPalette.ColorRole.Button: c.surface,
        QPalette.ColorRole.ButtonText: c.text, QPalette.ColorRole.Highlight: c.accent,
        QPalette.ColorRole.HighlightedText: c.accent_text, QPalette.ColorRole.ToolTipBase: c.surface,
        QPalette.ColorRole.ToolTipText: c.text, QPalette.ColorRole.PlaceholderText: c.muted,
        QPalette.ColorRole.Link: c.accent, QPalette.ColorRole.Mid: c.border,
        QPalette.ColorRole.Midlight: c.border, QPalette.ColorRole.Dark: c.border,
    }
    for role, colour in roles.items():
        p.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(c.muted))
    return p


def stylesheet(c: Colors) -> str:
    return f"""
* {{ font-family: "Segoe UI", "Inter", "SF Pro Text", "Helvetica Neue", "Noto Sans", sans-serif; }}
QMainWindow, QDialog {{ background: {c.bg}; color: {c.text}; }}
QWidget {{ color: {c.text}; font-size: 10pt; }}
QToolTip {{ background: {c.surface}; color: {c.text}; border: 1px solid {c.border}; padding: 4px 6px; }}

QMenuBar {{ background: {c.surface}; border-bottom: 1px solid {c.border}; }}
QMenuBar::item {{ padding: 4px 10px; background: transparent; }}
QMenuBar::item:selected {{ background: {c.chip}; border-radius: 4px; }}
QMenu {{ background: {c.surface}; border: 1px solid {c.border}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {c.row_sel}; color: {c.text}; }}
QMenu::separator {{ height: 1px; background: {c.border}; margin: 4px 8px; }}

QPushButton {{ background: {c.surface}; border: 1px solid {c.border}; border-radius: 8px; padding: 7px 14px; }}
QPushButton:hover {{ border-color: {c.accent}; }}
QPushButton:pressed {{ background: {c.chip}; }}
QPushButton:disabled {{ color: {c.muted}; background: {c.surface2}; }}
QPushButton:flat {{ border: none; background: transparent; color: {c.accent}; }}
QPushButton#startBtn {{ background: {c.accent}; color: {c.accent_text}; border: none; font-weight: 600;
                        padding: 8px 18px; }}
QPushButton#startBtn[running="true"] {{ background: {RED}; color: white; }}
QPushButton#pauseBtn:checked {{ background: {RED}; color: white; border: none; font-weight: 600; }}
QPushButton#goldBtn {{ background: {GOLD}; color: {GOLD_TEXT}; border: none; font-size: 12pt; font-weight: 700;
                       padding: 12px; }}
QPushButton#goldBtn:hover {{ background: #F7BE5E; }}
QPushButton#goldBtn:disabled {{ background: {c.chip}; color: {c.muted}; }}
QPushButton#chipBtn {{ background: {c.chip}; border: none; border-radius: 13px; padding: 5px 12px; color: {c.muted}; }}
QPushButton#chipBtn:hover {{ color: {c.text}; }}
QPushButton#segment {{ background: transparent; border: none; border-radius: 7px; padding: 6px 14px;
                       color: {c.muted}; font-weight: 500; }}
QPushButton#segment:checked {{ background: {c.surface}; color: {c.text}; border: 1px solid {c.border}; }}
QFrame#segments {{ background: {c.chip}; border-radius: 9px; }}

QFrame#topbar {{ background: {c.surface}; border-bottom: 1px solid {c.border}; }}
QLabel#brand {{ font-size: 13pt; font-weight: 700; }}
QLabel#chip {{ background: {c.chip}; border-radius: 13px; padding: 5px 12px; color: {c.muted}; }}
QLabel#section {{ color: {c.muted}; font-size: 8.5pt; font-weight: 700; }}
QLabel#hint {{ color: {c.muted}; font-size: 9pt; }}
QLabel#muted {{ color: {c.muted}; }}
QLabel#version {{ color: {c.muted}; font-size: 8pt; padding: 0 6px 0 10px; }}
QWidget#pane {{ background: {c.surface}; }}
QFrame#rightPanel {{ background: {c.surface2}; border-left: 1px solid {c.border}; }}
QFrame#screen {{ background: {c.screen}; border: 3px solid {c.border}; border-radius: 12px; }}
QFrame#screen[live="true"] {{ border-color: {GREEN}; }}
QFrame#screen QLabel {{ color: #FFFFFF; background: transparent; }}
QLabel#screenVerse {{ font-family: "Georgia", "Cambria", "DejaVu Serif", serif; font-size: 13pt; }}
QLabel#screenRef {{ color: #9AA7B8; font-size: 9pt; }}
QLabel#screenEmpty {{ color: #6B7788; font-size: 10pt; }}
QFrame#screen QLabel#liveBadge {{ background: {GREEN}; color: white; border-radius: 5px; padding: 2px 8px; font-size: 8pt;
                    font-weight: 800; }}
QFrame#readyCard {{ background: {c.surface}; border: 2px dashed {GOLD}; border-radius: 14px; }}
QFrame#readyCard[empty="true"] {{ border-color: {c.border}; }}
QLabel#readyLabel {{ color: {c.new_text}; font-size: 8.5pt; font-weight: 800; }}
QLabel#readyRef {{ font-size: 22pt; font-weight: 800; }}
QLabel#readyText {{ color: {c.muted}; }}

QTableWidget {{ background: {c.surface}; border: none; gridline-color: transparent;
                selection-background-color: {c.row_sel}; selection-color: {c.text}; outline: 0; }}
QTableWidget::item {{ padding: 8px 10px; border: none; }}
QTableWidget::item:selected {{ background: {c.row_sel}; color: {c.text}; }}
QHeaderView::section {{ background: {c.surface}; color: {c.muted}; border: none; border-bottom: 1px solid {c.border};
                        padding: 8px 10px; font-size: 8.5pt; font-weight: 700; }}
QTableCornerButton::section {{ background: {c.surface}; border: none; }}
QPlainTextEdit {{ background: {c.surface}; border: none; padding: 8px 14px; font-size: 10.5pt; }}
QSplitter::handle {{ background: {c.border}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}

QStatusBar {{ background: {c.surface}; border-top: 1px solid {c.border}; color: {c.muted}; }}
QStatusBar QLabel {{ color: {c.muted}; padding: 0 6px; }}
QStatusBar::item {{ border: none; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {c.border}; border-radius: 4px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {c.border}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QComboBox, QLineEdit {{ background: {c.surface}; border: 1px solid {c.border};
    border-radius: 7px; padding: 6px 8px; min-height: 18px; }}
QComboBox:focus, QLineEdit:focus {{ border-color: {c.accent}; }}
QSpinBox, QDoubleSpinBox {{ min-height: 26px; }}
QComboBox QAbstractItemView {{ background: {c.surface}; border: 1px solid {c.border};
    selection-background-color: {c.row_sel}; selection-color: {c.text}; }}
QTabWidget::pane {{ background: {c.surface}; border: 1px solid {c.border}; border-radius: 10px; top: -1px; }}
QTabBar::tab {{ background: transparent; color: {c.muted}; padding: 8px 16px; border: none; margin-right: 2px; }}
QTabBar::tab:selected {{ color: {c.text}; border-bottom: 2px solid {c.accent}; font-weight: 600; }}
QCheckBox {{ spacing: 8px; }}
"""
