"""Dark theme in the look of the reference screenshots."""
from pathlib import Path

_ICONS = Path(__file__).resolve().parent / "icons"


def icon(name: str) -> str:
    """Absolute path of a bundled icon, in the form Qt style sheets expect."""
    return (_ICONS / name).as_posix()


BG = "#0c1016"
PANEL = "#161b22"
PANEL_BORDER = "#222a34"
ROW = "#1a1f27"
ROW_LINE = "#252c36"
BTN = "#1d232c"
BTN_BORDER = "#2d3540"
BTN_HOVER = "#262e39"
TEXT = "#e8ebef"
MUTED = "#8a939e"
DISABLED = "#56606b"
ACCENT = "#1fb6c8"
ACCENT_DARK = "#14899a"
GREEN = "#22c9a2"
RED = "#e2464f"
OK_GREEN = "#38d27a"

QSS = f"""
* {{ font-family: "Segoe UI", "Segoe UI Variable", Arial; color: {TEXT}; }}
QMainWindow, QDialog, #root {{ background: {BG}; }}
QWidget#page {{ background: {BG}; }}
QLabel {{ background: transparent; }}
QLabel#appTitle {{ font-size: 19px; font-weight: 700; letter-spacing: 0.5px; }}
QLabel#appSub {{ color: {MUTED}; font-size: 12px; }}
QLabel#cardTitle {{ font-size: 17px; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#statKey {{ color: {MUTED}; font-size: 12px; font-weight: 600; }}
QLabel#statVal {{ font-size: 13px; }}
QLabel#bigValue {{ font-size: 22px; font-weight: 600; }}
QLabel#zoneTitle {{ font-size: 23px; font-weight: 700; }}
QLabel#zoneInput {{ font-size: 24px; font-weight: 600; }}
QLabel#sectionTitle {{ color: {ACCENT}; font-size: 12px; font-weight: 700; letter-spacing: 0.3px; }}
QLabel#sectionDesc {{ color: {MUTED}; font-size: 11px; }}
QLabel#rowTitle {{ font-size: 13px; font-weight: 700; }}
QLabel#rowDesc {{ color: {MUTED}; font-size: 11px; }}
QLabel#rowTitle[off="true"], QLabel#rowDesc[off="true"] {{ color: {DISABLED}; }}
QLabel#navGroup {{ color: {MUTED}; font-size: 10px; font-weight: 600; letter-spacing: 0.5px; }}
QLabel#deviceName {{ font-size: 20px; font-weight: 700; }}
QLabel#connected {{ color: {OK_GREEN}; font-size: 12px; }}
QLabel#infoValue {{ font-size: 13px; font-weight: 600; }}

QFrame#card {{ background: {PANEL}; border: 1px solid {PANEL_BORDER}; border-radius: 2px; }}
QFrame#header {{ background: {BG}; }}
QFrame#zone {{ border: none;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0f6f95, stop:0.55 #0b3550, stop:1 #091521); }}
QFrame#rowsCard {{ background: {ROW}; border: none; }}
QFrame#row {{ background: transparent; border: none; border-bottom: 1px solid {ROW_LINE}; }}
QFrame#footer {{ background: {BG}; border-top: 1px solid {PANEL_BORDER}; }}

QPushButton {{ background: {BTN}; border: 1px solid {BTN_BORDER}; border-radius: 2px;
    padding: 6px 12px; font-size: 12px; }}
QPushButton:hover {{ background: {BTN_HOVER}; }}
QPushButton:pressed {{ background: #303945; }}
QPushButton:disabled {{ color: {DISABLED}; background: #171c23; border-color: #232a33; }}
QPushButton#accent {{ background: {ACCENT}; border-color: {ACCENT}; color: #04161a; font-weight: 600; }}
QPushButton#accent:hover {{ background: #33c6d6; }}
QPushButton#power {{ background: {GREEN}; border: 1px solid #5fe0c1; color: white; font-size: 14px; }}
QPushButton#power:hover {{ background: #33d8b1; }}
QPushButton#standby {{ background: {RED}; border: 1px solid #f07a82; color: white; font-size: 14px; }}
QPushButton#standby:hover {{ background: #ee5a62; }}
QPushButton#outline {{ background: #090c10; border: 1px solid #dfe4ea; color: white; }}
QPushButton#outline:hover {{ background: #141a21; }}
QPushButton#outline[active="true"] {{ background: #dfe4ea; color: #0b0f14; }}
QPushButton#zoneMute {{ background: #080b0f; border: 1px solid #dfe4ea; color: white; font-size: 14px; }}
QPushButton#zoneMute[active="true"] {{ background: #dfe4ea; color: #0b0f14; }}
QPushButton#grid[active="true"] {{ background: {ACCENT}; border-color: {ACCENT}; color: #04161a; font-weight: 600; }}
QPushButton#seg {{ border-radius: 0; padding: 6px 14px; min-width: 40px; }}
QPushButton#seg:checked {{ background: {ACCENT}; border-color: {ACCENT}; color: #04161a; }}
QPushButton#seg:checked:disabled {{ background: #3a4652; border-color: #3a4652; color: #aab3bd; }}
QPushButton#gear {{ background: transparent; border: none; font-size: 22px; color: #c9ced4; padding: 0 4px; }}
QPushButton#gear:hover {{ color: white; }}
QPushButton#nav {{ background: transparent; border: none; text-align: left; padding: 7px 14px;
    font-size: 14px; border-radius: 0; }}
QPushButton#nav:hover {{ background: #141a21; }}
QPushButton#nav:checked {{ background: #1b2129; color: {ACCENT}; }}

QLineEdit, QSpinBox, QDoubleSpinBox {{ background: #0e1217; border: 1px solid #3a434e;
    padding: 4px 6px; selection-background-color: {ACCENT}; selection-color: #04161a; }}
QLineEdit:disabled {{ color: {DISABLED}; border-color: #262d36; }}
QLineEdit#valueBox {{ font-size: 13px; font-weight: 600; qproperty-alignment: AlignRight; }}
QLineEdit#ipBox {{ qproperty-alignment: AlignCenter; }}
QComboBox {{ background: #11161c; border: 1px solid #3a434e; padding: 5px 8px; min-width: 200px; }}
QComboBox:disabled {{ color: {DISABLED}; border-color: #262d36; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox::down-arrow {{ image: url({icon("down.svg")}); width: 10px; height: 6px; margin-right: 8px; }}
QComboBox::down-arrow:disabled {{ image: url({icon("down_off.svg")}); }}
QComboBox QAbstractItemView {{ background: #151a21; border: 1px solid #3a434e;
    selection-background-color: {ACCENT}; selection-color: #04161a; }}

QSlider::groove:horizontal {{ height: 4px; background: #2c343e; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::sub-page:horizontal:disabled {{ background: #3a4450; }}
QSlider::handle:horizontal {{ background: #f2f4f6; width: 16px; height: 16px; margin: -6px 0;
    border-radius: 8px; }}
QSlider::handle:horizontal:disabled {{ background: #6d7781; }}
QSlider#volume::groove:horizontal {{ background: #e9ecef; height: 3px; }}
QSlider#volume::sub-page:horizontal {{ background: #e9ecef; }}
QSlider#volume::handle:horizontal {{ background: #1f7fe0; width: 12px; height: 18px; margin: -8px 0;
    border-radius: 2px; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: {BG}; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #2e3640; min-height: 30px; border-radius: 4px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: #1d232c; color: {TEXT}; border: 1px solid #3a434e; padding: 4px; }}
"""
