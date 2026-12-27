"""The only place with colors: GeneoGraph palette v3.3.0, by role."""

import re
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QColor, QPalette

from voix.system import FONT


@dataclass(frozen=True, slots=True)
class Palette:
    background: str
    topbar: str
    sidebar: str
    panel: str
    raised: str
    hover: str
    border: str
    control: str
    outline: str  # Edges of fields and buttons, clear enough to find them.
    field: str
    error: str
    text: str
    text_secondary: str
    muted: str
    primary: str
    on_primary: str
    selected: str
    on_selected: str
    selected_border: str
    warning: str
    warning_box: str
    on_warning: str
    warning_soft: str


LIGHT = Palette(
    background="#F2F3F4",
    topbar="#F8F9FA",
    sidebar="#F7F8F9",
    panel="#FCFCFD",
    raised="#FFFFFF",
    hover="#ECEFF1",
    border="#D8DEE1",
    control="#87949B",
    outline="#718087",
    field="#FAFBFC",
    error="#BA1A1A",
    text="#202729",
    text_secondary="#515E63",
    muted="#637178",
    primary="#1C6B46",
    on_primary="#FFFFFF",
    selected="#DDEEE3",
    on_selected="#153D29",
    selected_border="#1C6B46",
    warning="#795900",
    warning_box="#FFE4A3",
    on_warning="#291A00",
    warning_soft="#FBEFCF",
)
DARK = Palette(
    background="#0D1112",
    topbar="#0E1213",
    sidebar="#171C1D",
    panel="#131819",
    raised="#1C2223",
    hover="#283032",
    border="#323B3E",
    control="#465156",
    outline="#77848A",
    field="#292F31",
    error="#FFB4AB",
    text="#E5E9EB",
    text_secondary="#B7C1C5",
    muted="#9BA8AE",
    primary="#2FAE74",
    on_primary="#002916",
    selected="#123C2B",
    on_selected="#C2F4D7",
    selected_border="#89D7AB",
    warning="#F4CC79",
    warning_box="#5B4200",
    on_warning="#FFE4A3",
    warning_soft="#3A3111",
)


IMAGES = (Path(__file__).parent / "images").as_posix()  # Style sheets take arrows and ticks only from files.


def qt_palette(p: Palette) -> QPalette:
    """Colors for the parts the style sheet leaves to Qt, such as scroll bars and tick boxes."""
    palette, role = QPalette(), QPalette.ColorRole
    for part, color in (
        (role.Window, p.background),
        (role.WindowText, p.text),
        (role.Base, p.panel),
        (role.AlternateBase, p.sidebar),
        (role.Text, p.text),
        (role.Button, p.raised),
        (role.ButtonText, p.text),
        (role.PlaceholderText, p.muted),
        (role.Highlight, p.primary),
        (role.HighlightedText, p.on_primary),
        (role.Light, p.hover),
        (role.Mid, p.border),
        (role.Dark, p.outline),
    ):
        palette.setColor(part, QColor(color))
    return palette


def style(p: Palette, scale: float = 1.0) -> str:
    tick = "dark" if p is DARK else "light"
    text = f"""
* {{ color: {p.text}; font-family: "{FONT}"; font-size: 14px; }}
QMainWindow {{ background: {p.background}; }}
QDialog, QMessageBox {{ background: {p.raised}; }}
#toolbar {{ background: {p.raised}; border-bottom: 1px solid {p.border}; }}
#footer {{ background: {p.topbar}; border-top: 1px solid {p.border}; }}
#find {{ background: {p.topbar}; border-bottom: 1px solid {p.border}; }}
#footer QLabel {{ color: {p.text_secondary}; font-size: 13px; }}
#glossary {{ background: {p.raised}; border-left: 1px solid {p.border}; }}
#viewer {{ background: {p.sidebar}; }}
#viewer QLabel {{ color: {p.text_secondary}; font-size: 13px; }}
#scan {{ background: {p.background}; border: 0; border-top: 1px solid {p.border}; }}
#scan:focus {{ border: 2px solid {p.selected_border}; }}
#page-arrow {{ padding: 0; border-radius: 20px; border-color: {p.control}; }}
#page-arrow:focus {{ padding: 0; }}
QSplitter::handle {{ background: {p.border}; }}
QSplitter::handle:hover {{ background: {p.control}; }}
#small {{ color: {p.muted}; font-size: 12px; }}
#small[warning="true"] {{ color: {p.warning}; }}
#small[good="true"] {{ color: {p.primary}; font-weight: 600; }}
#title {{ font-weight: 600; }}
#heading {{ font-size: 20px; font-weight: 600; }}
#group {{ color: {p.text_secondary}; font-weight: 600; }}
#card {{ background: {p.sidebar}; border: 1px solid {p.border}; border-radius: 12px; }}
#rule {{ background: {p.border}; }}
#ending {{ background: {p.raised}; border-top: 1px solid {p.border}; }}
#page, QScrollArea {{ background: {p.raised}; border: 0; }}
QPushButton {{ background: {p.raised}; border: 1px solid {p.outline}; border-radius: 8px; padding: 5px 11px; }}
QPushButton:hover {{ background: {p.hover}; }}
QPushButton:focus {{ border: 2px solid {p.selected_border}; padding: 4px 10px; }}
QPushButton:disabled {{ color: {p.muted}; border-color: {p.border}; }}
QPushButton:checked {{ background: {p.selected}; color: {p.on_selected}; border-color: {p.selected_border}; }}
QPushButton::menu-indicator {{ image: none; width: 0; }}
QDialog QPushButton {{ min-height: 22px; padding: 5px 14px; }}
QDialog QPushButton:focus {{ padding: 4px 13px; }}
#tool {{ padding: 4px 9px; border-color: {p.control}; }}
#tool:focus {{ padding: 3px 8px; }}
#primary {{ background: {p.primary}; color: {p.on_primary}; border-color: {p.primary}; font-weight: 600; }}
#primary:hover {{ background: {p.selected_border}; }}
#primary:focus {{ border-color: {p.text}; }}
#primary:disabled {{ background: {p.hover}; color: {p.muted}; border-color: {p.border}; }}
#danger:enabled {{ color: {p.error}; }}
#guess {{ font-size: 16px; padding: 2px 9px; }}
#guess[warning="true"] {{ background: {p.warning_soft}; border-color: {p.warning}; }}
#sections {{ background: {p.sidebar}; border: 0; border-right: 1px solid {p.border}; border-radius: 0; padding: 12px; }}
#sections::item {{ color: {p.text_secondary}; padding: 10px; border-radius: 8px; margin-bottom: 4px; }}
#sections::item:hover {{ background: {p.hover}; }}
#sections::item:selected {{ background: {p.selected}; color: {p.on_selected}; }}
QTableView {{ background: {p.panel}; border: 0; gridline-color: {p.border}; }}
QTableView QLineEdit, QTableView QPlainTextEdit {{
    background: {p.raised}; border: 2px solid {p.selected_border}; padding: 0 5px; min-height: 0; border-radius: 0;
}}
QHeaderView {{ background: {p.sidebar}; }}
QHeaderView::section, QTableCornerButton::section {{
    background: {p.sidebar}; color: {p.text_secondary}; border: 0; padding: 5px 8px;
    border-right: 1px solid {p.border}; border-bottom: 1px solid {p.border};
}}
QHeaderView::section:checked {{ background: {p.selected}; color: {p.on_selected}; }}
QLineEdit, QComboBox, QSpinBox {{
    background: {p.field}; border: 1px solid {p.outline}; border-radius: 8px; padding: 4px 10px; min-height: 24px;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 2px solid {p.selected_border}; padding: 3px 9px; }}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{ color: {p.muted}; border-color: {p.border}; }}
#footer QLineEdit {{ padding: 2px 6px; min-height: 22px; }}
#footer QLineEdit:focus {{ padding: 1px 5px; }}
QComboBox:hover {{ background: {p.hover}; }}
QComboBox {{ combobox-popup: 0; }}
QComboBox::drop-down {{ border: 0; width: 30px; }}
QComboBox::down-arrow {{ image: url("{IMAGES}/down.svg"); width: 14px; height: 14px; }}
QComboBox QAbstractItemView {{
    background: {p.raised}; border: 1px solid {p.outline}; padding: 4px; outline: 0;
    selection-background-color: {p.selected}; selection-color: {p.on_selected};
}}
QComboBox QAbstractItemView::item {{ min-height: 30px; padding: 0 8px; }}
QSpinBox::up-button, QSpinBox::down-button {{ background: transparent; border: 0; width: 26px; }}
QSpinBox::up-arrow {{ image: url("{IMAGES}/up.svg"); width: 11px; height: 11px; }}
QSpinBox::down-arrow {{ image: url("{IMAGES}/down.svg"); width: 11px; height: 11px; }}
QListWidget, QTreeWidget, QTableWidget {{
    background: {p.panel}; border: 1px solid {p.border}; border-radius: 8px; padding: 4px; outline: 0;
}}
QListWidget:focus, QTreeWidget:focus {{ border-color: {p.selected_border}; }}
QListWidget::item {{ padding: 5px 6px; border-radius: 6px; }}
QTreeWidget::item {{ min-height: 34px; }}
#details {{ color: {p.muted}; }}
QListWidget::item:selected, QTreeWidget::item:selected {{ background: {p.selected}; color: {p.on_selected}; }}
QListWidget::indicator, QCheckBox::indicator {{
    width: 16px; height: 16px; background: {p.field}; border: 1px solid {p.outline}; border-radius: 4px;
}}
QListWidget::indicator:checked, QCheckBox::indicator:checked {{
    background: {p.primary}; border-color: {p.primary}; image: url("{IMAGES}/tick-{tick}.svg");
}}
QCheckBox {{ spacing: 8px; }}
QCheckBox:disabled {{ color: {p.muted}; }}
QCheckBox::indicator:focus {{ border: 2px solid {p.selected_border}; }}
QScrollBar {{ background: {p.sidebar}; border: 0; }}
QScrollBar:vertical {{ width: 13px; }}
QScrollBar:horizontal {{ height: 13px; }}
QScrollBar::handle {{ background: {p.control}; border-radius: 4px; margin: 2px; }}
QScrollBar::handle:vertical {{ min-height: 30px; }}
QScrollBar::handle:horizontal {{ min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QMenu {{ background: {p.raised}; border: 1px solid {p.control}; padding: 5px; }}
QMenu::item {{ padding: 6px 26px 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {p.hover}; }}
QMenu::item:disabled {{ color: {p.muted}; }}
QToolTip {{ background: {p.raised}; color: {p.text}; border: 1px solid {p.control}; }}
"""
    return re.sub(r"font-size: (\d+)px", lambda size: f"font-size: {round(int(size[1]) * scale)}px", text)
