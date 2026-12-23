"""QSS stylesheet — 'Spruce & Brass' design tokens applied to Qt widgets.

All Light and Dark palette values live in :data:`LIGHT_TOKENS` and
:data:`DARK_TOKENS` and drive both the generated QSS stylesheets and runtime
vector icons via :func:`get_theme_tokens`.
"""

from __future__ import annotations

LIGHT_TOKENS: dict[str, str] = {
    "ground": "#F7F9F8",
    "surface": "#FFFFFF",
    "surface_subtle": "#EEF3F2",
    "surface_alt": "#F2F6F5",
    "hover_bg": "#E4ECEA",
    "pressed_bg": "#D4E0DD",
    "spine_bg": "#0F3D3E",
    "spine_surface": "#144A4B",
    "spine_input": "#0B2E2F",
    "spine_border": "#245E60",
    "spine_hover": "#1B5A5B",
    "spine_pressed": "#124243",
    "spine_ink": "#F4F8F8",
    "spine_muted": "#A9CECC",
    "ink": "#152324",
    "ink_secondary": "#445B5D",
    "ink_muted": "#607779",
    "rule": "#D6E0DD",
    "rule_strong": "#B8C7C3",
    "accent": "#C27D1A",
    "accent_hover": "#AA6C14",
    "accent_pressed": "#915B0F",
    "accent_ink": "#FFFFFF",
    "accent_tint": "#FDF7EC",
    "accent_tint_border": "#E5C38E",
    "accent_tint_ink": "#8A5409",
    "selection_bg": "#E6F0EF",
    "selection_ink": "#0F3D3E",
    "ok": "#047857",
    "ok_bg": "#D1FAE5",
    "warn": "#92400E",
    "warn_bg": "#FEF3C7",
    "spine_ok": "#6EE7B7",
    "spine_warn": "#FCD34D",
    "err": "#991B1B",
    "err_bg": "#FEE2E2",
    "err_border": "#F5B7B7",
    "player_btn_bg": "#EEF3F2",
    "player_btn_hover": "#DCE6E4",
    "player_btn_pressed": "#CBD9D6",
    "player_btn_fg": "#152324",
    "player_play_bg": "#0F3D3E",
    "player_play_hover": "#155152",
    "player_play_pressed": "#0B2E2F",
    "player_play_fg": "#FFFFFF",
    "bar_fill": "#0F3D3E",
    "bar_track": "#DCE6E4",
    "disabled_bg": "#E9EFEF",
}

DARK_TOKENS: dict[str, str] = {
    "ground": "#12191A",
    "surface": "#182223",
    "surface_subtle": "#1E2A2B",
    "surface_alt": "#151E1F",
    "hover_bg": "#253436",
    "pressed_bg": "#2E4042",
    "spine_bg": "#0A2425",
    "spine_surface": "#0F2F30",
    "spine_input": "#081C1D",
    "spine_border": "#1F4A4C",
    "spine_hover": "#174142",
    "spine_pressed": "#113132",
    "spine_ink": "#E6F0EF",
    "spine_muted": "#8FB6B4",
    "ink": "#E6EEED",
    "ink_secondary": "#A8B9B8",
    "ink_muted": "#7E9392",
    "rule": "#273738",
    "rule_strong": "#3B5152",
    "accent": "#D6922B",
    "accent_hover": "#E2A23D",
    "accent_pressed": "#B87B20",
    "accent_ink": "#111616",
    "accent_tint": "#2B2212",
    "accent_tint_border": "#7A5520",
    "accent_tint_ink": "#F6C87B",
    "selection_bg": "#1C3D3E",
    "selection_ink": "#9CE0DD",
    "ok": "#6EE7B7",
    "ok_bg": "#0F3A2E",
    "warn": "#FCD34D",
    "warn_bg": "#3B2B0E",
    "spine_ok": "#6EE7B7",
    "spine_warn": "#FCD34D",
    "err": "#FCA5A5",
    "err_bg": "#42171B",
    "err_border": "#7F2D34",
    "player_btn_bg": "#1E2A2B",
    "player_btn_hover": "#2A3A3C",
    "player_btn_pressed": "#34484A",
    "player_btn_fg": "#E6EEED",
    "player_play_bg": "#D6922B",
    "player_play_hover": "#E2A23D",
    "player_play_pressed": "#B87B20",
    "player_play_fg": "#111616",
    "bar_fill": "#3B8F91",
    "bar_track": "#223132",
    "disabled_bg": "#1A2425",
}


def get_theme_tokens(dark: bool = False) -> dict[str, str]:
    """Return a copy of the active theme token dictionary."""
    return dict(DARK_TOKENS if dark else LIGHT_TOKENS)


def _build_stylesheet(t: dict[str, str]) -> str:
    """Compile a full Qt Style Sheet from a theme token dictionary."""
    return f"""
/* ── Base ────────────────────────────────────────────────────────────── */
* {{
    font-size: 13px;
}}

QMainWindow,
QDialog {{
    background-color: {t["ground"]};
    color: {t["ink"]};
}}

QWidget {{
    background-color: {t["ground"]};
    color: {t["ink"]};
}}

QMenuBar {{
    background-color: {t["surface"]};
    color: {t["ink"]};
    border-bottom: 1px solid {t["rule"]};
    padding: 2px 6px;
}}

QMenuBar::item {{
    background: transparent;
    padding: 4px 10px;
    border-radius: 4px;
}}

QMenuBar::item:selected {{
    background-color: {t["hover_bg"]};
}}

/* ── Structural Shells (Left Book Spine + Right Workspace) ───────────── */
QFrame#bookSpine {{
    background-color: {t["spine_bg"]};
    border-right: 1px solid {t["spine_border"]};
}}

QFrame#bookSpine QWidget {{
    background-color: transparent;
    color: {t["spine_ink"]};
}}

QFrame#bookSpine QLabel#spineBrand {{
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: {t["spine_ink"]};
}}

QFrame#bookSpine QLabel#spineFieldLabel {{
    font-size: 11px;
    font-weight: 600;
    color: {t["spine_muted"]};
    letter-spacing: 0.04em;
    text-transform: uppercase;
}}

QFrame#bookSpine QLabel#modeBadge {{
    background-color: {t["spine_surface"]};
    color: {t["spine_ink"]};
    border: 1px solid {t["spine_border"]};
    border-radius: 10px;
    padding: 2px 9px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}}

QFrame#spineSourceBox {{
    background-color: {t["spine_surface"]};
    border: 1px dashed {t["spine_border"]};
    border-radius: 8px;
}}

QFrame#bookSpine QLineEdit {{
    background-color: {t["spine_input"]};
    border: 1px solid {t["spine_border"]};
    border-radius: 6px;
    padding: 5px 9px;
    color: {t["spine_ink"]};
    selection-background-color: {t["accent"]};
    selection-color: {t["accent_ink"]};
    min-height: 22px;
}}

QFrame#bookSpine QLineEdit:focus {{
    border-color: {t["accent"]};
}}

QFrame#bookSpine QLineEdit[readOnly="true"] {{
    background-color: {t["spine_input"]};
    color: {t["spine_muted"]};
}}

QFrame#bookSpine QPushButton {{
    background-color: {t["spine_surface"]};
    border: 1px solid {t["spine_border"]};
    border-radius: 6px;
    padding: 5px 10px;
    color: {t["spine_ink"]};
    font-size: 12px;
    font-weight: 600;
    min-height: 20px;
}}

QFrame#bookSpine QPushButton#spineSmallBtn {{
    padding: 3px 10px;
    min-height: 18px;
    font-size: 11px;
}}

QFrame#bookSpine QPushButton:hover {{
    background-color: {t["spine_hover"]};
}}

QFrame#bookSpine QPushButton:pressed {{
    background-color: {t["spine_pressed"]};
}}

QFrame#bookSpine QPushButton:disabled {{
    color: {t["spine_muted"]};
    border-color: {t["spine_surface"]};
}}

QFrame#bookSpine QPushButton#clearBtn {{
    background: transparent;
    border: 1px solid {t["spine_border"]};
    border-radius: 4px;
    color: {t["spine_muted"]};
    font-size: 11px;
    padding: 0;
}}

QFrame#bookSpine QPushButton#clearBtn:hover {{
    background-color: {t["spine_hover"]};
    color: {t["spine_ink"]};
}}

QFrame#bookSpine QFrame#coverWidget {{
    background-color: transparent;
    border: none;
}}

QFrame#bookSpine QLabel#coverThumb {{
    background-color: {t["spine_input"]};
    border: 1px solid {t["spine_border"]};
    border-radius: 6px;
    color: {t["spine_muted"]};
    font-size: 11px;
}}

QFrame#healthCard {{
    background-color: {t["spine_input"]};
    border: 1px solid {t["spine_border"]};
    border-radius: 8px;
}}

QFrame#healthCard[state="ok"] {{
    border-color: {t["spine_ok"]};
}}

QFrame#healthCard[state="warn"] {{
    border-color: {t["spine_warn"]};
}}

QLabel#healthStatus {{
    font-size: 12px;
    font-weight: 700;
    color: {t["spine_ink"]};
}}

QLabel#healthStatus[state="ok"] {{
    color: {t["spine_ok"]};
}}

QLabel#healthStatus[state="warn"] {{
    color: {t["spine_warn"]};
}}

QLabel#healthDetail {{
    font-size: 11px;
    color: {t["spine_muted"]};
}}

/* ── Right Workspace Chrome ──────────────────────────────────────────── */
QWidget#workspacePane {{
    background-color: {t["ground"]};
}}

QFrame#workspaceHeader {{
    background-color: {t["surface"]};
    border-bottom: 1px solid {t["rule"]};
}}

QFrame#chapterToolbar {{
    background-color: {t["surface_subtle"]};
    border-bottom: 1px solid {t["rule"]};
}}

QFrame#playerDeck {{
    background-color: {t["surface"]};
    border-top: 1px solid {t["rule"]};
}}

QFrame#actionFooter {{
    background-color: {t["surface_subtle"]};
    border-top: 1px solid {t["rule"]};
}}

QFrame#settingsCard,
QFrame#queueHeader,
QFrame#emptyWorkspace {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 8px;
}}

QWidget#transparentRow {{
    background-color: transparent;
}}

/* ── Legacy / fallback QGroupBox styling (for any unmigrated boxes) ─── */
QGroupBox {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 8px;
    margin-top: 18px;
    padding: 12px 10px 10px 10px;
    font-size: 12px;
    font-weight: 700;
    color: {t["ink_secondary"]};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    top: 2px;
    padding: 2px 8px;
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 4px;
    color: {t["ink"]};
}}

/* ── Labels & Status ─────────────────────────────────────────────────── */
QLabel {{
    background: transparent;
    color: {t["ink"]};
}}

QLabel#sectionTitle {{
    font-size: 13px;
    font-weight: 700;
    color: {t["ink"]};
}}

QLabel#sectionHint {{
    font-size: 12px;
    color: {t["ink_secondary"]};
}}

QLabel#statusLabel {{
    color: {t["ink_secondary"]};
    font-size: 12px;
}}

QLabel#monoLabel {{
    font-family: "Consolas", "SF Mono", "JetBrains Mono", monospace;
    font-size: 12px;
    color: {t["ink_secondary"]};
}}

QLabel#modeBadge {{
    color: {t["selection_ink"]};
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 2px 8px;
    border: 1px solid {t["rule"]};
    border-radius: 10px;
    background-color: {t["selection_bg"]};
}}

/* ── Inputs ──────────────────────────────────────────────────────────── */
QLineEdit,
QSpinBox,
QDoubleSpinBox {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 6px;
    padding: 5px 9px;
    color: {t["ink"]};
    selection-background-color: {t["accent"]};
    selection-color: {t["accent_ink"]};
    min-height: 22px;
}}

QLineEdit:focus,
QSpinBox:focus,
QDoubleSpinBox:focus {{
    border-color: {t["accent"]};
}}

QSpinBox::up-button,
QSpinBox::down-button,
QDoubleSpinBox::up-button,
QDoubleSpinBox::down-button {{
    border: none;
    background: transparent;
    width: 16px;
}}

QLineEdit:disabled,
QSpinBox:disabled,
QDoubleSpinBox:disabled {{
    background-color: {t["disabled_bg"]};
    color: {t["ink_muted"]};
}}

QLineEdit[readOnly="true"] {{
    background-color: {t["surface_subtle"]};
    color: {t["ink_secondary"]};
}}

QComboBox {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 6px;
    padding: 4px 10px;
    color: {t["ink"]};
    min-height: 22px;
}}

QComboBox:focus {{
    border-color: {t["accent"]};
}}

QComboBox:disabled {{
    background-color: {t["disabled_bg"]};
    color: {t["ink_muted"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 22px;
}}

QComboBox QAbstractItemView {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    outline: none;
    selection-background-color: {t["selection_bg"]};
    selection-color: {t["selection_ink"]};
}}

/* ── Buttons ─────────────────────────────────────────────────────────── */
QPushButton,
QToolButton {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 6px;
    padding: 5px 12px;
    color: {t["ink"]};
    min-height: 22px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton:hover,
QToolButton:hover {{
    background-color: {t["hover_bg"]};
    border-color: {t["rule_strong"]};
}}

QPushButton:pressed,
QToolButton:pressed {{
    background-color: {t["pressed_bg"]};
}}

QPushButton:disabled,
QToolButton:disabled {{
    background-color: {t["disabled_bg"]};
    color: {t["ink_muted"]};
    border-color: {t["rule"]};
}}

QPushButton#convertBtn,
QPushButton#primaryActionBtn {{
    background-color: {t["accent"]};
    color: {t["accent_ink"]};
    border: none;
    border-radius: 6px;
    padding: 8px 22px;
    font-size: 13px;
    font-weight: 700;
}}

QPushButton#convertBtn:hover,
QPushButton#primaryActionBtn:hover {{
    background-color: {t["accent_hover"]};
}}

QPushButton#convertBtn:pressed,
QPushButton#primaryActionBtn:pressed {{
    background-color: {t["accent_pressed"]};
}}

QPushButton#convertBtn:disabled,
QPushButton#primaryActionBtn:disabled {{
    background-color: {t["disabled_bg"]};
    color: {t["ink_muted"]};
}}

QToolButton#smartAlignBtn,
QPushButton#accentOutlineBtn {{
    background-color: {t["accent_tint"]};
    border: 1px solid {t["accent_tint_border"]};
    color: {t["accent_tint_ink"]};
}}

QToolButton#smartAlignBtn {{
    padding: 5px 26px 5px 12px;
}}

QToolButton#smartAlignBtn::menu-button {{
    border: none;
    border-left: 1px solid {t["accent_tint_border"]};
    width: 18px;
}}

QToolButton#smartAlignBtn:hover,
QPushButton#accentOutlineBtn:hover {{
    border-color: {t["accent"]};
}}

QPushButton#dangerBtn {{
    background-color: {t["err_bg"]};
    border: 1px solid {t["err_border"]};
    color: {t["err"]};
}}

QPushButton#dangerBtn:hover {{
    border-color: {t["err"]};
}}

QPushButton#darkModeBtn {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 6px;
    padding: 4px 8px;
    color: {t["ink_secondary"]};
}}

QPushButton#darkModeBtn:hover {{
    background-color: {t["hover_bg"]};
    border-color: {t["rule_strong"]};
}}

QPushButton#cornerBtn {{
    padding: 4px 10px;
    min-height: 18px;
    font-size: 12px;
}}

QPushButton#clearBtn {{
    background: transparent;
    border: 1px solid {t["rule"]};
    border-radius: 4px;
    color: {t["ink_muted"]};
    font-size: 10px;
    padding: 0;
}}

/* ── Radios & Checkboxes ─────────────────────────────────────────────── */
QRadioButton,
QCheckBox {{
    background: transparent;
    color: {t["ink"]};
    spacing: 7px;
}}

QRadioButton:disabled,
QCheckBox:disabled {{
    color: {t["ink_muted"]};
}}

QRadioButton::indicator {{
    width: 15px;
    height: 15px;
    border: 1px solid {t["rule_strong"]};
    border-radius: 8px;
    background-color: {t["surface"]};
}}

QRadioButton::indicator:checked {{
    background-color: {t["accent"]};
    border-color: {t["accent"]};
}}

QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border: 1px solid {t["rule_strong"]};
    border-radius: 3px;
    background-color: {t["surface"]};
}}

QCheckBox::indicator:checked {{
    background-color: {t["accent"]};
    border-color: {t["accent"]};
}}

/* ── Flat Workspace & Dialog Tabs ────────────────────────────────────── */
QTabWidget::pane {{
    border: none;
    border-top: 1px solid {t["rule"]};
    background-color: {t["ground"]};
}}

QTabWidget#workspaceTabs::pane {{
    border: none;
    background-color: {t["ground"]};
}}

QTabBar {{
    background: transparent;
}}

QTabBar::tab {{
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 16px;
    color: {t["ink_secondary"]};
    font-size: 13px;
    font-weight: 600;
    margin-right: 4px;
}}

QTabBar::tab:selected {{
    color: {t["selection_ink"]};
    background-color: {t["selection_bg"]};
    border-bottom: 2px solid {t["accent"]};
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}}

QTabBar::tab:hover:!selected {{
    color: {t["ink"]};
    background-color: {t["hover_bg"]};
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}}

QTabBar::tab:disabled {{
    color: {t["ink_muted"]};
}}

/* ── Progress & Sliders ──────────────────────────────────────────────── */
QProgressBar {{
    background-color: {t["surface_subtle"]};
    border: 1px solid {t["rule"]};
    border-radius: 3px;
    min-height: 6px;
    max-height: 6px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {t["accent"]};
    border-radius: 2px;
}}

QProgressBar#jobProgress {{
    border: 1px solid {t["rule"]};
    border-radius: 4px;
    background-color: {t["surface_subtle"]};
    text-align: center;
    font-size: 11px;
    color: {t["ink"]};
    max-height: 16px;
}}

QProgressBar#jobProgress::chunk {{
    background-color: {t["accent"]};
    border-radius: 3px;
}}

QProgressBar#sttDownloadProgress {{
    border: 1px solid {t["rule"]};
    border-radius: 4px;
    background-color: {t["surface_subtle"]};
    text-align: center;
    font-size: 11px;
    font-weight: 700;
    color: {t["ink"]};
    min-height: 20px;
    max-height: 20px;
}}

QProgressBar#sttDownloadProgress::chunk {{
    background-color: {t["accent"]};
    border-radius: 3px;
}}

QSlider::groove:horizontal {{
    height: 6px;
    background: {t["bar_track"]};
    border-radius: 3px;
}}

QSlider::sub-page:horizontal {{
    background: {t["accent"]};
    border-radius: 3px;
}}

QSlider::handle:horizontal {{
    background: {t["accent"]};
    border: 2px solid {t["surface"]};
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}}

/* ── Tables ──────────────────────────────────────────────────────────── */
QTableWidget {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 8px;
    gridline-color: {t["surface_subtle"]};
    alternate-background-color: {t["surface_alt"]};
    color: {t["ink"]};
    selection-background-color: {t["selection_bg"]};
    selection-color: {t["selection_ink"]};
    outline: none;
}}

QTableWidget::item {{
    padding: 6px 10px;
    border-bottom: 1px solid {t["surface_subtle"]};
}}

QTableWidget::item:selected {{
    background-color: {t["selection_bg"]};
    color: {t["selection_ink"]};
}}

QTableWidget#queueTable {{
    border: 1px solid {t["rule"]};
    gridline-color: {t["surface_subtle"]};
    background-color: {t["surface"]};
    alternate-background-color: {t["surface_alt"]};
}}

QHeaderView::section {{
    background-color: {t["surface_subtle"]};
    border: none;
    border-right: 1px solid {t["rule"]};
    border-bottom: 1px solid {t["rule"]};
    padding: 7px 10px;
    color: {t["ink_secondary"]};
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}}

QHeaderView::section:last {{
    border-right: none;
}}

/* ── Scroll Areas & Scrollbars ───────────────────────────────────────── */
QScrollArea,
QScrollArea > QWidget > QWidget {{
    background-color: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px 0;
}}

QScrollBar::handle:vertical {{
    background: {t["rule_strong"]};
    border-radius: 4px;
    min-height: 24px;
}}

QScrollBar::handle:vertical:hover {{
    background: {t["ink_muted"]};
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 0 2px;
}}

QScrollBar::handle:horizontal {{
    background: {t["rule_strong"]};
    border-radius: 4px;
    min-width: 24px;
}}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── Menus ───────────────────────────────────────────────────────────── */
QMenu {{
    background-color: {t["surface"]};
    border: 1px solid {t["rule"]};
    border-radius: 6px;
    padding: 4px 0;
}}

QMenu::item {{
    padding: 6px 20px;
    color: {t["ink"]};
    background: transparent;
}}

QMenu::item:selected {{
    background-color: {t["selection_bg"]};
    color: {t["selection_ink"]};
}}

QMenu::separator {{
    height: 1px;
    background-color: {t["rule"]};
    margin: 4px 8px;
}}

/* ── Player Transport Deck ───────────────────────────────────────────── */
QPushButton#playerPlayBtn,
QPushButton#playerStopBtn,
QPushButton#playerRwBtn,
QPushButton#playerFfBtn,
QPushButton#playerPrevBtn,
QPushButton#playerNextBtn {{
    background-color: {t["player_btn_bg"]};
    border: 1px solid {t["rule"]};
    border-radius: 17px;
    color: {t["player_btn_fg"]};
    padding: 0;
}}

QPushButton#playerPlayBtn {{
    background-color: {t["player_play_bg"]};
    border: none;
    border-radius: 20px;
    color: {t["player_play_fg"]};
    min-width: 40px;
    max-width: 40px;
    min-height: 40px;
    max-height: 40px;
}}

QPushButton#playerPlayBtn:hover {{
    background-color: {t["player_play_hover"]};
}}

QPushButton#playerPlayBtn:pressed {{
    background-color: {t["player_play_pressed"]};
}}

QPushButton#playerRwBtn,
QPushButton#playerFfBtn,
QPushButton#playerPrevBtn,
QPushButton#playerNextBtn {{
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
}}

QPushButton#playerRwBtn:hover,
QPushButton#playerFfBtn:hover,
QPushButton#playerPrevBtn:hover,
QPushButton#playerNextBtn:hover {{
    background-color: {t["player_btn_hover"]};
    border-color: {t["rule_strong"]};
}}

QPushButton#playerRwBtn:pressed,
QPushButton#playerFfBtn:pressed,
QPushButton#playerPrevBtn:pressed,
QPushButton#playerNextBtn:pressed {{
    background-color: {t["player_btn_pressed"]};
}}

QPushButton#playerPlayBtn:disabled,
QPushButton#playerRwBtn:disabled,
QPushButton#playerFfBtn:disabled,
QPushButton#playerPrevBtn:disabled,
QPushButton#playerNextBtn:disabled {{
    background-color: {t["disabled_bg"]};
    border-color: {t["rule"]};
    color: {t["ink_muted"]};
}}

/* ── Cover Widget (standalone / non-spine fallback) ──────────────────── */
QFrame#coverWidget {{
    background-color: transparent;
    border: none;
}}

QLabel#coverThumb {{
    background-color: {t["surface_subtle"]};
    border: 1px solid {t["rule"]};
    border-radius: 6px;
    color: {t["ink_muted"]};
    font-size: 11px;
}}

/* ── Dialog buttons ──────────────────────────────────────────────────── */
QDialogButtonBox QPushButton {{
    min-width: 78px;
}}
"""


STYLESHEET = _build_stylesheet(LIGHT_TOKENS)
DARK_STYLESHEET = _build_stylesheet(DARK_TOKENS)


def get_stylesheet(dark: bool = False) -> str:
    """Return the appropriate stylesheet for the given colour mode."""
    return DARK_STYLESHEET if dark else STYLESHEET
