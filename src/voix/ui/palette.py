"""The only place with colors: GeneoGraph palette v3.3.0, by role."""

import re
from dataclasses import dataclass

from PySide6.QtGui import QColor, QPalette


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
        (role.Dark, p.control),
    ):
        palette.setColor(part, QColor(color))
    return palette


def style(p: Palette, scale: float = 1.0) -> str:
    text = f"""
* {{ color: {p.text}; font-family: "Segoe UI"; font-size: 14px; }}
QMainWindow, QDialog, QMessageBox {{ background: {p.background}; }}
#toolbar {{ background: {p.raised}; border-bottom: 1px solid {p.border}; }}
#footer {{ background: {p.topbar}; border-top: 1px solid {p.border}; }}
#footer QLabel {{ color: {p.text_secondary}; font-size: 13px; }}
#glossary {{ background: {p.raised}; border-left: 1px solid {p.border}; }}
#viewer {{ background: {p.sidebar}; }}
#viewer QLabel {{ color: {p.text_secondary}; font-size: 13px; }}
#scan {{ background: {p.background}; border: 0; border-top: 1px solid {p.border}; }}
#scan:focus {{ border: 2px solid {p.selected_border}; }}
QSplitter::handle {{ background: {p.border}; }}
QSplitter::handle:hover {{ background: {p.control}; }}
#small {{ color: {p.muted}; font-size: 12px; }}
#small[warning="true"] {{ color: {p.warning}; }}
#title {{ font-weight: 600; }}
QPushButton {{ background: {p.raised}; border: 1px solid {p.control}; border-radius: 6px; padding: 5px 11px; }}
QPushButton:hover {{ background: {p.hover}; }}
QPushButton:focus {{ border: 2px solid {p.selected_border}; padding: 4px 10px; }}
QPushButton:disabled {{ color: {p.muted}; border-color: {p.border}; }}
QPushButton:checked {{ background: {p.selected}; color: {p.on_selected}; border-color: {p.selected_border}; }}
QPushButton::menu-indicator {{ image: none; width: 0; }}
#tool {{ padding: 4px 9px; }}
#tool:focus {{ padding: 3px 8px; }}
#primary {{ background: {p.primary}; color: {p.on_primary}; border-color: {p.primary}; font-weight: 600; }}
#primary:focus {{ border-color: {p.text}; }}
#listen {{ text-align: left; font-weight: 600; padding: 4px 12px; }}
#listen[start="true"] {{ background: {p.primary}; color: {p.on_primary}; border-color: {p.primary}; }}
#guess {{ font-size: 16px; padding: 2px 9px; }}
#guess[warning="true"] {{ background: {p.warning_soft}; border-color: {p.warning}; }}
#check:enabled {{ background: {p.warning_box}; color: {p.on_warning}; border-color: {p.warning}; font-weight: 600; }}
#sections {{ border: 0; background: transparent; }}
#sections::item {{ padding: 8px 10px; border-radius: 6px; }}
#sections::item:selected {{ background: {p.selected}; color: {p.on_selected}; }}
QTableView {{ background: {p.panel}; border: 0; gridline-color: {p.border}; }}
QTableView QLineEdit {{ background: {p.raised}; border: 2px solid {p.selected_border}; padding: 0 5px; }}
QHeaderView {{ background: {p.sidebar}; }}
QHeaderView::section, QTableCornerButton::section {{
    background: {p.sidebar}; color: {p.text_secondary}; border: 0; padding: 5px 8px;
    border-right: 1px solid {p.border}; border-bottom: 1px solid {p.border};
}}
QHeaderView::section:checked {{ background: {p.selected}; color: {p.on_selected}; }}
QLineEdit, QListWidget {{
    background: {p.panel}; border: 1px solid {p.control}; border-radius: 6px; padding: 4px 6px;
}}
QLineEdit:focus, QListWidget:focus {{ border-color: {p.selected_border}; }}
QListWidget {{ selection-background-color: {p.selected}; selection-color: {p.on_selected}; }}
QListWidget::indicator:unchecked, QCheckBox::indicator:unchecked {{
    width: 11px; height: 11px; background: {p.raised}; border: 1px solid {p.control}; border-radius: 2px;
}}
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
