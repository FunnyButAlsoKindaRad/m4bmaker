"""Main application window.

Layout
------
┌─ Source ───────────────────────────────────────────────────┐
│  [ /path/to/folder                           ] [ Browse ]  │
└────────────────────────────────────────────────────────────┘
┌─ Build ──────────────────────┬─ Chapters ──────────────────┐
│  ┌─ Audiobook ─────────────┐ │  ┌─ flat table ───────────┐ │
│  │ [cover] Title           │ │  │  # │ Time │ Title      │ │
│  │         Author          │ │  │  …                      │ │
│  │         Narrator        │ │  └────────────────────────┘ │
│  │         Genre           │ │  (Enter / Shift+Enter move) │
│  └─────────────────────────┘ │  (right-click: bulk tools)  │
│  ┌─ Encoding ──────────────┐ │                             │
│  │ Bitrate [96k▾] ○M ●S   │ │                             │
│  └─────────────────────────┘ │                             │
│  ┌─ Output Location ───────┐ │                             │
│  │ ● …/Author/Title/T.m4b │ │                             │
│  │ ○ …/Author - Title.m4b │ │                             │
│  │ ○ Custom [path][Browse] │ │                             │
│  └─────────────────────────┘ │                             │
└──────────────────────────────┴─────────────────────────────┘
[ ▓▓▓░░░░ ]  Scanning…
                    [ Convert to M4B ]
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSize, Qt, QThread, QUrl
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QDesktopServices,
    QKeySequence,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from m4bmaker import __version__
from m4bmaker.models import Book, Chapter, PipelineResult
from m4bmaker.gui.player import AudioPlayerWidget
from m4bmaker.gui.icons import (
    app_icon,
    dark_mode_icon,
    queue_icon,
    settings_icon,
    split_icon,
)
from m4bmaker.gui.styles import get_stylesheet, get_theme_tokens
from m4bmaker.gui.widgets import ChapterTable, CoverWidget, FolderDropZone
from m4bmaker.gui.worker import (
    AlignWorker,
    ConvertWorker,
    LoadM4bWorker,
    LoadWorker,
    PreflightWorker,
    SaveChaptersWorker,
    SplitWorker,
)
from m4bmaker.gui.job import JobKind, JobStatus, job_from_book
from m4bmaker.gui.prefs import get as _prefs_get, set as _prefs_set
from m4bmaker.gui.queue_manager import QueueManager
from m4bmaker.gui.queue_window import QueueWindow
from m4bmaker.gui.updater import UpdateChecker, _RELEASES_URL
from m4bmaker.preflight import format_preflight_summary
from m4bmaker.utils import sanitize_filename_component

try:
    from PySide6.QtSvg import QSvgRenderer as _QSvgRenderer

    _HAS_SVG = True
except ImportError:
    _HAS_SVG = False

_BITRATES = ["32k", "48k", "64k", "96k", "128k", "192k", "256k", "320k"]
_DEFAULT_BITRATE = "96k"
_DONATE_URL = "https://buymeacoffee.com/sageframe"
_GITHUB_URL = "https://github.com/sageframe-no-kaji"
_SAGEFRAME_URL = "https://sageframe.net"
_BUG_REPORT_URL = "https://tally.so/r/1AKQPW"

# Sageframe brand SVG (embedded so the app has no file dependency)
_SAGEFRAME_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 301 301">'
    b"<defs><style>"
    b".s1{fill:none;stroke:#c45b35;stroke-linecap:square;stroke-miterlimit:10;stroke-width:23px}"
    b".s2{fill:#eae5dd}</style></defs>"
    b'<circle class="s2" cx="150.5" cy="150.5" r="150.5"/>'
    b'<line class="s1" x1="150.19" y1="52.98" x2="150.19" y2="257.92"/>'
    b'<line class="s1" x1="86.88" y1="106.38" x2="182.15" y2="203.64"/>'
    b'<line class="s1" x1="86.88" y1="236.27" x2="150.19" y2="172.97"/>'
    b'<line class="s1" x1="150.19" y1="43.08" x2="214.12" y2="106.38"/>'
    b'<line class="s1" x1="86.88" y1="106.38" x2="150.19" y2="43.08"/>'
    b"</svg>"
)


def _sageframe_pixmap(size: int = 16) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    if _HAS_SVG:
        renderer = _QSvgRenderer(_SAGEFRAME_SVG)
        painter = QPainter(pix)
        renderer.render(painter)
        painter.end()
    return pix


def _muted_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("sectionHint")
    return lbl


def _format_hms(seconds: float) -> str:
    total_s = max(0, int(round(seconds)))
    h, rem = divmod(total_s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}"


# Index of the primary workspace tab (Chapters).
_MODE_TAB_INDEX = 0


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("m4Bookmaker")
        icon = app_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)
        self.setMinimumWidth(980)
        self.setMinimumHeight(680)
        self.resize(1180, 780)
        self._dark_mode = False

        self._book: Optional[Book] = None
        self._m4b_total_duration: float = 0.0
        self._chapter_durations: list[float] = []
        self._chapters_diverged: bool = False
        self._load_worker: Optional[LoadWorker] = None
        self._m4b_load_worker: Optional[LoadM4bWorker] = None
        self._convert_worker: Optional[ConvertWorker] = None
        self._convert_running: bool = False
        self._preflight_worker: Optional[PreflightWorker] = None
        self._preflight_sample_rate: Optional[int] = None
        self._save_worker: Optional[SaveChaptersWorker] = None
        self._split_worker: Optional[SplitWorker] = None
        self._align_worker: Optional[AlignWorker] = None
        # Generation counter for load workers: each load stamps a generation id,
        # and result slots ignore payloads from a superseded generation so a slow
        # scan of folder A cannot populate the UI under folder B's path (H5).
        self._load_generation: int = 0
        # Superseded load workers kept alive until their native finished fires,
        # so a still-running QThread is never destroyed.
        self._stale_load_workers: list[QThread] = []
        self._extra_windows: list["MainWindow"] = []
        self._queue_manager = QueueManager()
        self._queue_window: Optional[QueueWindow] = None
        # H6: keep direct-convert controls gated on live queue state.
        # Bound methods only — a lambda here would outlive the window and a
        # late queue signal would invoke a slot on a destroyed C++ object.
        self._queue_manager.job_updated.connect(self._on_job_updated)
        self._queue_manager.queue_finished.connect(self._update_controls)

        self._build_menu_bar()
        self._build_ui()

        # Restore persisted theme preference and apply theme/icons.
        if _prefs_get("dark_mode"):
            self._dark_action.setChecked(True)
        self._toggle_dark_mode()

        # Start background update check (once per session, fails silently).
        # Respects the "Check for Updates on Startup" preference.
        self._update_checker = UpdateChecker(self)
        self._update_checker.update_available.connect(self._show_update_bar)
        if _prefs_get("check_for_updates"):
            self._update_checker.start()
        self._warmup_stt_model_background()

    # ── Menu bar ──────────────────────────────────────────────────────────────

    def _build_menu_bar(self) -> None:
        mb = self.menuBar()

        # File menu
        file_menu = mb.addMenu("File")

        new_action = QAction("New Window", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._new_window)
        file_menu.addAction(new_action)

        open_action = QAction("Open Folder\u2026", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(lambda: self._folder_zone._browse())
        file_menu.addAction(open_action)

        open_m4b_action = QAction("Open Audio File\u2026", self)
        open_m4b_action.setShortcut(QKeySequence("Ctrl+Shift+O"))
        open_m4b_action.triggered.connect(self._open_m4b_file)
        file_menu.addAction(open_m4b_action)

        file_menu.addSeparator()

        load_state_action = QAction("Load Project State\u2026", self)
        load_state_action.setShortcut(QKeySequence("Ctrl+Shift+L"))
        load_state_action.triggered.connect(self._on_load_state)
        file_menu.addAction(load_state_action)

        save_state_action = QAction("Save Project State", self)
        save_state_action.setShortcut(QKeySequence.StandardKey.Save)
        save_state_action.triggered.connect(self._on_save_state)
        file_menu.addAction(save_state_action)
        
        file_menu.addSeparator()

        quit_action = QAction("Quit m4Bookmaker", self)
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        # F11: route through close() so closeEvent's cancel/wait guard runs,
        # rather than QApplication.quit which bypasses it (Cmd+Q mid-encode
        # would otherwise abort the QThread and orphan ffmpeg).
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # Queue action
        queue_action = QAction("Show Encode Queue", self)
        queue_action.setShortcut("Ctrl+Shift+Q")
        queue_action.triggered.connect(self._show_queue_window)
        file_menu.addSeparator()
        file_menu.addAction(queue_action)

        # View menu
        view_menu = mb.addMenu("View")
        self._dark_action = QAction("Dark Mode", self)
        self._dark_action.setCheckable(True)
        self._dark_action.triggered.connect(self._toggle_dark_mode)
        view_menu.addAction(self._dark_action)

        # Tools menu
        tools_menu = mb.addMenu("Tools")
        api_prefs_action = QAction("API Settings...", self)
        api_prefs_action.triggered.connect(self._on_api_prefs)
        tools_menu.addAction(api_prefs_action)

        stt_prefs_action = QAction("Smart Alignment Settings\u2026", self)
        stt_prefs_action.triggered.connect(self._on_stt_settings)
        tools_menu.addAction(stt_prefs_action)

        help_menu = mb.addMenu("Help")

        about_action = QAction("About m4Bookmaker", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        
        self._tweaker_act = QAction("Icon Tweaker...", self)
        self._tweaker_act.setShortcut("Ctrl+Shift+T")
        self._tweaker_act.triggered.connect(self._on_tweaker)
        help_menu.addAction(self._tweaker_act)
        


        help_menu.addSeparator()

        self._updates_action = QAction("Check for Updates on Startup", self)
        self._updates_action.setCheckable(True)
        self._updates_action.setChecked(bool(_prefs_get("check_for_updates")))
        self._updates_action.toggled.connect(self._toggle_update_check)
        help_menu.addAction(self._updates_action)

        help_menu.addSeparator()
        view_log_act = QAction("View Log File", self)
        view_log_act.triggered.connect(self._on_view_log)
        help_menu.addAction(view_log_act)

        open_log_dir_act = QAction("Open Logs Folder", self)
        open_log_dir_act.triggered.connect(self._on_open_logs_dir)
        help_menu.addAction(open_log_dir_act)



    def _set_status(self, text: str) -> None:
        self._status_label.setText(text)
        self._status_label.setVisible(bool(text))

    def _on_dark_mode_btn(self) -> None:
        self._dark_action.setChecked(not self._dark_action.isChecked())
        self._toggle_dark_mode()

    def _toggle_update_check(self, enabled: bool) -> None:
        _prefs_set("check_for_updates", enabled)

    def _toggle_dark_mode(self) -> None:
        self._dark_mode = self._dark_action.isChecked()
        _prefs_set("dark_mode", self._dark_mode)
        app = QApplication.instance()
        stylesheet = get_stylesheet(self._dark_mode)
        if app.styleSheet() != stylesheet:
            app.setStyleSheet(stylesheet)
        tokens = get_theme_tokens(self._dark_mode)
        icon_ink = tokens["ink"]
        icon_sec = tokens["ink_secondary"]
        if hasattr(self, "_dark_btn"):
            self._dark_btn.setIcon(dark_mode_icon(self._dark_mode))
        if hasattr(self, "_queue_btn"):
            self._queue_btn.setIcon(queue_icon(icon_sec, 15))
        if hasattr(self, "_settings_btn"):
            self._settings_btn.setIcon(settings_icon(icon_sec, 15))
        if hasattr(self, "_split_btn"):
            self._split_btn.setIcon(split_icon(icon_ink, 15))
        if hasattr(self, "_add_to_queue_btn"):
            self._add_to_queue_btn.setIcon(queue_icon(icon_ink, 14))
        if self._queue_window is not None:
            self._queue_window.apply_stylesheet(self._dark_mode)
        if hasattr(self, "_player"):
            self._player.set_dark_mode(self._dark_mode)
            from m4bmaker.gui.icons import load_svg_icon
            from m4bmaker.gui.svg_icons import PREVIOUS_CHAPTER_SVG, NEXT_CHAPTER_SVG
            ch_color = tokens["player_btn_fg"]
            if hasattr(self, "_ch_prev_btn"):
                self._ch_prev_btn.setIcon(load_svg_icon(PREVIOUS_CHAPTER_SVG, ch_color, 16))
                self._ch_prev_btn.setIconSize(QSize(16, 16))
            if hasattr(self, "_ch_next_btn"):
                self._ch_next_btn.setIcon(load_svg_icon(NEXT_CHAPTER_SVG, ch_color, 16))
                self._ch_next_btn.setIconSize(QSize(16, 16))
        if hasattr(self, "_smart_align_btn"):
            from m4bmaker.gui.icons import load_svg_icon
            from m4bmaker.gui.svg_icons import WAND_SVG
            self._smart_align_btn.setIcon(
                load_svg_icon(WAND_SVG, tokens["accent_tint_ink"], 15)
            )
        if hasattr(self, "_chapter_table"):
            self._chapter_table.set_dark_mode(self._dark_mode)

    def _on_job_updated(self, job_id: object) -> None:
        if isinstance(job_id, str):
            job = self._queue_manager.get_job(job_id)
            if job is not None and job.status == JobStatus.RUNNING and hasattr(self, "_player"):
                # Release player if a running job targets the currently loaded file.
                try:
                    loaded = self._player._player.source().toLocalFile()
                    if loaded and Path(loaded).resolve() == job.output_path.resolve():
                        self._player.release()
                except Exception:  # noqa: BLE001
                    pass
        self._update_controls()

    def _new_window(self) -> None:
        win = MainWindow()
        win.show()
        self._extra_windows.append(win)
        # L2: drop the reference when the window is destroyed so the list does
        # not grow without bound across the session. Bound method, not a
        # lambda: the connection dies with THIS window instead of dangling.
        win.destroyed.connect(self._forget_extra_windows)

    def _forget_extra_windows(self, _obj: object = None) -> None:
        """Prune destroyed windows from the keep-alive list.

        The ``destroyed`` payload is the dying QObject's shell, so identity
        comparison against our list is unreliable — prune by validity instead.
        """
        import shiboken6

        self._extra_windows = [w for w in self._extra_windows if shiboken6.isValid(w)]

    def _open_m4b_file(self) -> None:
        """Open a .m4b file via dialog and load it in edit mode.

        Delegates to FolderDropZone._browse_m4b() so the same picker logic
        (osascript on macOS, Qt DontUseNativeDialog elsewhere) is used.
        """
        self._folder_zone._browse_m4b()



    def _on_tweaker(self) -> None:
        from m4bmaker.gui.tweaker import IconTweakerDialog
        self._tweaker_dlg = IconTweakerDialog(self, self)
        self._tweaker_dlg.show()

    def _show_about(self) -> None:
        tokens = get_theme_tokens(self._dark_mode)
        dlg = QDialog(self)
        dlg.setWindowTitle("About m4Bookmaker")
        dlg.setFixedWidth(340)

        v = QVBoxLayout(dlg)
        v.setContentsMargins(32, 30, 32, 28)
        v.setSpacing(0)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(_sageframe_pixmap(72))
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("background: transparent; margin-bottom: 14px;")
        v.addWidget(icon_lbl)

        name_lbl = QLabel("m4Bookmaker")
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet(
            f"font-size: 22px; font-weight: 700; color: {tokens['ink']}; background: transparent;"
        )
        v.addWidget(name_lbl)

        ver_lbl = QLabel(f"Version {__version__}")
        ver_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver_lbl.setStyleSheet(
            f"font-size: 12px; color: {tokens['ink_muted']}; background: transparent; margin-bottom: 18px;"
        )
        v.addWidget(ver_lbl)

        author_lbl = QLabel("by Andrew T. Marcus")
        author_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        author_lbl.setStyleSheet(
            f"font-size: 13px; color: {tokens['ink_secondary']}; background: transparent;"
        )
        v.addWidget(author_lbl)

        sf_lbl = QLabel(
            f'<a href="{_SAGEFRAME_URL}" style="color: {tokens["ink_muted"]}; text-decoration: none;">Sageframe</a>'
        )
        sf_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sf_lbl.setOpenExternalLinks(True)
        sf_lbl.setStyleSheet(
            "font-size: 12px; background: transparent; margin-bottom: 22px;"
        )
        v.addWidget(sf_lbl)

        links = QHBoxLayout()
        links.setSpacing(20)
        links.addStretch()
        gh_lbl = QLabel(
            f'<a href="{_GITHUB_URL}/m4bmaker" style="color: {tokens["accent"]}; text-decoration: none;">GitHub</a>'
        )
        gh_lbl.setOpenExternalLinks(True)
        gh_lbl.setStyleSheet("font-size: 13px; font-weight: 600; background: transparent;")
        links.addWidget(gh_lbl)
        ko_lbl = QLabel(
            f'<a href="{_DONATE_URL}" style="color: {tokens["accent"]}; text-decoration: none;">♥ Support</a>'
        )
        ko_lbl.setOpenExternalLinks(True)
        ko_lbl.setStyleSheet("font-size: 13px; font-weight: 600; background: transparent;")
        links.addWidget(ko_lbl)
        links.addStretch()
        v.addLayout(links)
        v.addSpacing(16)

        _privacy_url = "https://m4bookmaker.sageframe.net/help.html#privacy"
        privacy_lbl = QLabel(
            "Checks GitHub for updates on startup "
            "(disable: Help → Check for Updates on Startup). "
            f'<a href="{_privacy_url}" style="color: {tokens["ink_secondary"]};">Privacy info</a>'
        )
        privacy_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        privacy_lbl.setOpenExternalLinks(True)
        privacy_lbl.setStyleSheet(
            f"font-size: 11px; color: {tokens['ink_muted']}; background: transparent;"
        )
        privacy_lbl.setWordWrap(True)
        v.addWidget(privacy_lbl)
        v.addSpacing(14)

        ok_btn = QPushButton("OK")
        ok_btn.setObjectName("primaryActionBtn")
        ok_btn.setFixedWidth(96)
        ok_btn.clicked.connect(dlg.accept)
        ok_row = QHBoxLayout()
        ok_row.addStretch()
        ok_row.addWidget(ok_btn)
        ok_row.addStretch()
        v.addLayout(ok_row)

        dlg.exec()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        shell.addWidget(self._build_book_spine(), stretch=0)
        shell.addWidget(self._build_workspace_pane(), stretch=1)

        self._update_controls()

    def _build_book_spine(self) -> QFrame:
        """Left 348px Spruce Buckram spine: Source, Cover, Metadata, Audio Health."""
        spine = QFrame()
        spine.setObjectName("bookSpine")
        spine.setFixedWidth(348)

        layout = QVBoxLayout(spine)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(9)

        # Header row: product name + live state pill
        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(0, 0, 0, 0)
        brand_row.setSpacing(8)
        brand_lbl = QLabel("m4Bookmaker")
        brand_lbl.setObjectName("spineBrand")
        brand_row.addWidget(brand_lbl)
        brand_row.addStretch()
        self._mode_badge = QLabel("Ready")
        self._mode_badge.setObjectName("modeBadge")
        brand_row.addWidget(self._mode_badge)
        layout.addLayout(brand_row)

        # Source dropzone inside dashed card
        src_box = QFrame()
        src_box.setObjectName("spineSourceBox")
        src_layout = QVBoxLayout(src_box)
        src_layout.setContentsMargins(10, 10, 10, 10)
        src_layout.setSpacing(6)
        self._folder_zone = FolderDropZone(accept_m4b=True, compact=True)
        self._folder_zone.folder_changed.connect(self._on_folder_changed)
        self._folder_zone.folder_cleared.connect(self._on_folder_cleared)
        src_layout.addWidget(self._folder_zone)
        layout.addWidget(src_box)

        # Cover thumbnail + Browse / URL actions
        self._cover_widget = CoverWidget(compact=True, cover_size=136)
        self._cover_widget.cover_changed.connect(self._on_cover_changed)
        layout.addWidget(self._cover_widget)

        # Book Metadata fields
        self._title_edit = QLineEdit()
        self._title_edit.setPlaceholderText("Book title")
        self._author_edit = QLineEdit()
        self._author_edit.setPlaceholderText("Author name")
        self._narrator_edit = QLineEdit()
        self._narrator_edit.setPlaceholderText("Narrator (optional)")
        self._genre_edit = QLineEdit()
        self._genre_edit.setPlaceholderText("Audiobook")

        for label_text, widget in (
            ("Title", self._title_edit),
            ("Author", self._author_edit),
            ("Narrator", self._narrator_edit),
            ("Genre", self._genre_edit),
        ):
            field_box = QVBoxLayout()
            field_box.setContentsMargins(0, 0, 0, 0)
            field_box.setSpacing(3)
            lbl = QLabel(label_text)
            lbl.setObjectName("spineFieldLabel")
            field_box.addWidget(lbl)
            field_box.addWidget(widget)
            widget.textChanged.connect(self._update_output_preview)
            layout.addLayout(field_box)

        self._audnexus_btn = QPushButton("Fetch Online Metadata…")
        self._audnexus_btn.clicked.connect(self._on_fetch_metadata_clicked)
        layout.addWidget(self._audnexus_btn)

        layout.addStretch(1)

        # Pinned Health summary card (jumps to Analysis tab on click)
        self._health_card = QFrame()
        self._health_card.setObjectName("healthCard")
        self._health_card.setProperty("state", "idle")
        health_layout = QVBoxLayout(self._health_card)
        health_layout.setContentsMargins(12, 10, 12, 10)
        health_layout.setSpacing(4)

        health_top = QHBoxLayout()
        health_top.setContentsMargins(0, 0, 0, 0)
        health_top.setSpacing(6)
        self._health_status_lbl = QLabel("No audio loaded")
        self._health_status_lbl.setObjectName("healthStatus")
        self._health_status_lbl.setProperty("state", "idle")
        health_top.addWidget(self._health_status_lbl, 1)

        self._health_inspect_btn = QPushButton("Details")
        self._health_inspect_btn.setObjectName("spineSmallBtn")
        self._health_inspect_btn.setToolTip("Inspect source preflight analysis")
        self._health_inspect_btn.clicked.connect(lambda: self._tabs.setCurrentIndex(2))
        health_top.addWidget(self._health_inspect_btn)
        health_layout.addLayout(health_top)

        self._health_detail_lbl = QLabel("Drop a folder or .m4b file above to scan tracks.")
        self._health_detail_lbl.setObjectName("healthDetail")
        self._health_detail_lbl.setWordWrap(True)
        health_layout.addWidget(self._health_detail_lbl)

        layout.addWidget(self._health_card)
        return spine

    def _build_workspace_pane(self) -> QWidget:
        """Right flexible workspace: update banner, flat tabs, footer."""
        pane = QWidget()
        pane.setObjectName("workspacePane")
        layout = QVBoxLayout(pane)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._update_bar = self._build_update_bar()
        layout.addWidget(self._update_bar)

        layout.addWidget(self._build_tabs(), stretch=1)
        layout.addWidget(self._build_bottom_bar())
        return pane

    def _build_update_bar(self) -> QFrame:
        """Build the dismissible info bar shown when a new version is available."""
        bar = QFrame()
        bar.setObjectName("updateBar")
        bar.setStyleSheet(
            "QFrame#updateBar {"
            "  background: #0F3D3E;"
            "  border-bottom: 1px solid #245E60;"
            "  padding: 0px;"
            "}"
        )
        bar.setFixedHeight(36)
        bar.hide()

        row = QHBoxLayout(bar)
        row.setContentsMargins(16, 0, 12, 0)
        row.setSpacing(8)

        self._update_label = QLabel()
        self._update_label.setStyleSheet("color: #F4F8F8; font-size: 12px; font-weight: 600;")
        row.addWidget(self._update_label, stretch=1)

        download_btn = QPushButton("Download")
        download_btn.setStyleSheet(
            "QPushButton {"
            "  color: #FFFFFF; background: #C27D1A;"
            "  border: none; border-radius: 4px;"
            "  padding: 3px 10px; font-size: 12px; font-weight: 600;"
            "}"
            "QPushButton:hover { background: #AA6C14; }"
        )
        download_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(_RELEASES_URL))
        )
        row.addWidget(download_btn)

        dismiss_btn = QPushButton("×")
        dismiss_btn.setFixedSize(24, 24)
        dismiss_btn.setStyleSheet(
            "QPushButton {"
            "  color: #F4F8F8; background: transparent; border: none; font-size: 15px;"
            "}"
            "QPushButton:hover {"
            " background: rgba(255,255,255,0.15); border-radius: 4px; }"
        )
        dismiss_btn.clicked.connect(bar.hide)
        row.addWidget(dismiss_btn)

        return bar

    def _show_update_bar(self, new_version: str) -> None:
        """Slot called by UpdateChecker when a newer release is available."""
        self._update_label.setText(f"m4Bookmaker {new_version} is available.")
        self._update_bar.show()

    # ── Flat Workspace Tabs ───────────────────────────────────────────────────

    def _build_tabs(self) -> QTabWidget:
        self._tabs = QTabWidget()
        self._tabs.setObjectName("workspaceTabs")
        self._tabs.setUsesScrollButtons(False)
        self._tabs.addTab(self._build_chapters_tab(), "Chapters")  # _MODE_TAB_INDEX
        self._tabs.addTab(self._build_encoding_output_tab(), "Encoding / Output")
        self._tabs.addTab(self._build_analysis_tab(), "Analysis")

        # Quick utility controls tucked neatly into the tab header corner
        corner = QWidget()
        corner_layout = QHBoxLayout(corner)
        corner_layout.setContentsMargins(0, 2, 12, 2)
        corner_layout.setSpacing(6)

        self._queue_btn = QPushButton("Queue")
        self._queue_btn.setObjectName("cornerBtn")
        self._queue_btn.setToolTip("Open batch queue window (Ctrl+Shift+Q)")
        self._queue_btn.clicked.connect(self._show_queue_window)
        corner_layout.addWidget(self._queue_btn)

        self._settings_btn = QPushButton("Alignment Settings")
        self._settings_btn.setObjectName("cornerBtn")
        self._settings_btn.setToolTip("Configure Whisper Smart Chapter Alignment")
        self._settings_btn.clicked.connect(self._on_stt_settings)
        corner_layout.addWidget(self._settings_btn)

        self._dark_btn = QPushButton()
        self._dark_btn.setObjectName("darkModeBtn")
        self._dark_btn.setFixedSize(28, 28)
        self._dark_btn.setIcon(dark_mode_icon(self._dark_mode))
        self._dark_btn.setIconSize(QSize(16, 16))
        self._dark_btn.setToolTip("Toggle Light / Dark theme")
        self._dark_btn.clicked.connect(self._on_dark_mode_btn)
        corner_layout.addWidget(self._dark_btn)

        self._tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        return self._tabs

    def _build_encoding_output_tab(self) -> QWidget:
        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Card 1: Encoding settings
        enc_card = QFrame()
        enc_card.setObjectName("settingsCard")
        enc_layout = QVBoxLayout(enc_card)
        enc_layout.setContentsMargins(18, 16, 18, 16)
        enc_layout.setSpacing(12)

        enc_title = QLabel("Audio Stream & Conversion")
        enc_title.setObjectName("sectionTitle")
        enc_layout.addWidget(enc_title)
        enc_layout.addWidget(self._build_encoding_tab_content())
        layout.addWidget(enc_card)

        # Card 2: Output placement
        out_card = QFrame()
        out_card.setObjectName("settingsCard")
        out_layout = QVBoxLayout(out_card)
        out_layout.setContentsMargins(18, 16, 18, 16)
        out_layout.setSpacing(12)

        out_title = QLabel("Destination & File Naming")
        out_title.setObjectName("sectionTitle")
        out_layout.addWidget(out_title)
        out_layout.addWidget(self._build_output_tab_content())
        layout.addWidget(out_card)

        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(inner)
        return scroll

    def _build_analysis_tab(self) -> QWidget:
        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        card = QFrame()
        card.setObjectName("settingsCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel("Source Audio Preflight & Repair")
        title.setObjectName("sectionTitle")
        head.addWidget(title, 1)

        recheck_btn = QPushButton("Re-scan Source")
        recheck_btn.clicked.connect(
            lambda: self._start_preflight(self._book.files) if self._book else None
        )
        head.addWidget(recheck_btn)
        card_layout.addLayout(head)

        self._analysis_label = QLabel("No analysis yet.")
        self._analysis_label.setWordWrap(True)
        card_layout.addWidget(self._analysis_label)

        layout.addWidget(card)
        layout.addStretch()
        return inner

    def _build_analysis_section(self) -> None:  # kept for compat; unused
        pass

    def _build_encoding_tab_content(self) -> QWidget:
        w = QWidget()
        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        self._reencode_check = QCheckBox(
            "Re-encode audio stream (change bitrate, channels, or loudness)"
        )
        self._reencode_check.setChecked(False)
        self._reencode_check.setVisible(False)
        self._reencode_check.toggled.connect(lambda _: self._update_controls())
        outer.addWidget(self._reencode_check)

        self._lossless_hint = _muted_label(
            "Stream copy keeps original M4B audio untouched (~1–2 sec, zero quality loss)."
        )
        self._lossless_hint.setWordWrap(True)
        self._lossless_hint.setVisible(False)
        outer.addWidget(self._lossless_hint)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        row1_left = QHBoxLayout()
        row1_left.setSpacing(8)
        row1_left.addWidget(_muted_label("Bitrate"))
        self._bitrate_combo = QComboBox()
        self._bitrate_combo.addItems(_BITRATES)
        self._bitrate_combo.setCurrentText(_DEFAULT_BITRATE)
        self._bitrate_combo.setFixedWidth(96)
        self._bitrate_combo.currentTextChanged.connect(lambda _: self._update_footer_summary())
        row1_left.addWidget(self._bitrate_combo)
        row1_left.addSpacing(14)
        row1_left.addWidget(_muted_label("Channels"))
        self._mono_radio = QRadioButton("Mono")
        self._stereo_radio = QRadioButton("Stereo")
        self._mono_radio.setChecked(True)
        chan_group = QButtonGroup(self)
        chan_group.addButton(self._mono_radio)
        chan_group.addButton(self._stereo_radio)
        row1_left.addWidget(self._mono_radio)
        row1_left.addWidget(self._stereo_radio)
        row1_left.addStretch()
        grid.addLayout(row1_left, 0, 0)

        row2 = QHBoxLayout()
        row2.setSpacing(16)
        self._loudnorm_check = QCheckBox("Normalize (R128)")
        self._faststart_check = QCheckBox("Faststart (streaming header)")
        self._faststart_check.toggled.connect(lambda _: self._update_footer_summary())
        row2.addWidget(self._loudnorm_check)
        row2.addWidget(self._faststart_check)
        row2.addStretch()
        grid.addLayout(row2, 1, 0)

        outer.addLayout(grid)
        return w

    def _build_encoding_section(self) -> None:  # kept for compat; unused
        pass

    def _build_output_tab_content(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._out_group = QButtonGroup(self)

        self._out_overwrite = QRadioButton("Overwrite original file (.m4b)")
        self._out_overwrite.setVisible(False)
        self._out_overwrite.setEnabled(False)
        self._out_nested = QRadioButton()  # label set dynamically
        self._out_flat = QRadioButton()  # label set dynamically
        self._out_custom = QRadioButton("Custom")
        self._out_nested.setChecked(True)
        self._out_group.addButton(self._out_nested, 0)
        self._out_group.addButton(self._out_flat, 1)
        self._out_group.addButton(self._out_custom, 2)
        self._out_group.addButton(self._out_overwrite, 3)

        layout.addWidget(self._out_overwrite)
        layout.addWidget(self._out_nested)
        layout.addWidget(self._out_flat)

        custom_row = QHBoxLayout()
        custom_row.setSpacing(8)
        custom_row.addWidget(self._out_custom)
        self._custom_path_edit = QLineEdit()
        self._custom_path_edit.setPlaceholderText("Choose output path…")
        self._custom_path_edit.setEnabled(False)
        self._custom_browse_btn = QPushButton("Browse…")
        self._custom_browse_btn.setFixedWidth(84)
        self._custom_browse_btn.setEnabled(False)
        self._custom_browse_btn.clicked.connect(self._browse_custom_output)
        custom_row.addWidget(self._custom_path_edit, 1)
        custom_row.addWidget(self._custom_browse_btn)
        layout.addLayout(custom_row)

        self._out_custom.toggled.connect(self._custom_path_edit.setEnabled)
        self._out_custom.toggled.connect(self._custom_browse_btn.setEnabled)
        self._out_group.buttonClicked.connect(self._on_output_option_changed)

        self._update_output_preview()
        return w

    def _build_output_section(self) -> None:  # kept for compat; unused
        pass

    # ── Chapters tab (Empty Onboarding Guide + Live Chapter Editor + Deck) ────

    def _build_chapters_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._chapters_stack = QStackedWidget()

        # Page 0: Helpful onboarding empty state
        empty_wrap = QWidget()
        empty_outer = QVBoxLayout(empty_wrap)
        empty_outer.setContentsMargins(32, 32, 32, 32)
        empty_outer.addStretch()

        empty_card = QFrame()
        empty_card.setObjectName("emptyWorkspace")
        ec_layout = QVBoxLayout(empty_card)
        ec_layout.setContentsMargins(28, 26, 28, 26)
        ec_layout.setSpacing(10)

        ec_title = QLabel("Start an Audiobook Project")
        ec_title.setStyleSheet("font-size: 18px; font-weight: 700;")
        ec_layout.addWidget(ec_title)

        ec_sub = QLabel(
            "Drop a folder of audio tracks (MP3, M4A, FLAC, WAV, AAC, OGG) or an existing .m4b file "
            "into the left Book Spine to load chapters, verify audio health, and preview boundaries."
        )
        ec_sub.setObjectName("sectionHint")
        ec_sub.setWordWrap(True)
        ec_layout.addWidget(ec_sub)

        ec_btns = QHBoxLayout()
        ec_btns.setSpacing(10)
        open_dir_btn = QPushButton("Open Audio Folder…")
        open_dir_btn.setObjectName("primaryActionBtn")
        open_dir_btn.clicked.connect(lambda: self._folder_zone._browse())
        ec_btns.addWidget(open_dir_btn)

        open_file_btn = QPushButton("Open Audio / M4B File…")
        open_file_btn.clicked.connect(self._open_m4b_file)
        ec_btns.addWidget(open_file_btn)
        ec_btns.addStretch()
        ec_layout.addLayout(ec_btns)

        empty_outer.addWidget(empty_card)
        empty_outer.addStretch()
        self._chapters_stack.addWidget(empty_wrap)

        # Page 1: Active Chapter Editor + Toolbar + Docked Audio Deck
        editor_page = QWidget()
        layout = QVBoxLayout(editor_page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Chapter action toolbar bar
        toolbar_frame = QFrame()
        toolbar_frame.setObjectName("chapterToolbar")
        ch_tools_row = QHBoxLayout(toolbar_frame)
        ch_tools_row.setContentsMargins(16, 10, 16, 10)
        ch_tools_row.setSpacing(6)

        from m4bmaker.gui.icons import load_svg_icon
        from m4bmaker.gui.svg_icons import WAND_SVG

        tokens = get_theme_tokens(self._dark_mode)
        self._smart_align_btn = QToolButton()
        self._smart_align_btn.setObjectName("smartAlignBtn")
        self._smart_align_btn.setIcon(load_svg_icon(WAND_SVG, tokens["accent_tint_ink"], 15))
        self._smart_align_btn.setText("Smart Align")
        self._smart_align_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._smart_align_btn.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self._smart_align_btn.setToolTip("Align chapter timestamps to spoken audio using Speech-to-Text")
        self._smart_align_btn.setEnabled(False)
        self._smart_align_btn.clicked.connect(self._on_smart_align_selected)

        wand_menu = QMenu(self._smart_align_btn)
        act_sel = wand_menu.addAction("Smart Align Selected")
        act_sel.triggered.connect(self._on_smart_align_selected)
        act_all = wand_menu.addAction("Smart Align All Chapters…")
        act_all.triggered.connect(self._on_smart_align_all)
        wand_menu.addSeparator()
        act_cfg = wand_menu.addAction("Smart Alignment Settings…")
        act_cfg.triggered.connect(self._on_stt_settings)
        self._smart_align_btn.setMenu(wand_menu)
        ch_tools_row.addWidget(self._smart_align_btn)

        self._ch_add_btn = QPushButton("+ Chapter")
        self._ch_add_btn.setToolTip(
            "Add a new chapter marker at the current playback position"
        )
        self._ch_add_btn.setEnabled(False)
        self._ch_add_btn.setVisible(False)
        self._ch_add_btn.clicked.connect(self._on_add_chapter)
        ch_tools_row.addWidget(self._ch_add_btn)

        self._insert_time_btn = QPushButton("Set Time")
        self._insert_time_btn.setToolTip(
            "Set selected chapter start time to current playback position"
        )
        self._insert_time_btn.setEnabled(False)
        self._insert_time_btn.clicked.connect(self._on_insert_time)
        ch_tools_row.addWidget(self._insert_time_btn)

        self._ch_merge_btn = QPushButton("Merge")
        self._ch_merge_btn.setToolTip(
            "Merge selected consecutive rows into one chapter"
        )
        self._ch_merge_btn.setEnabled(False)
        self._ch_merge_btn.clicked.connect(self._on_chapter_merge)
        ch_tools_row.addWidget(self._ch_merge_btn)

        self._ch_remove_btn = QPushButton("Remove")
        self._ch_remove_btn.setToolTip("Remove selected track or chapter marker")
        self._ch_remove_btn.setEnabled(False)
        self._ch_remove_btn.clicked.connect(self._on_chapter_remove)
        ch_tools_row.addWidget(self._ch_remove_btn)

        self._ch_up_btn = QPushButton("Up")
        self._ch_up_btn.setToolTip("Move chapter up")
        self._ch_up_btn.setEnabled(False)
        self._ch_up_btn.clicked.connect(self._on_chapter_move_up)
        ch_tools_row.addWidget(self._ch_up_btn)

        self._ch_down_btn = QPushButton("Down")
        self._ch_down_btn.setToolTip("Move chapter down")
        self._ch_down_btn.setEnabled(False)
        self._ch_down_btn.clicked.connect(self._on_chapter_move_down)
        ch_tools_row.addWidget(self._ch_down_btn)

        ch_tools_row.addSpacing(6)
        ch_tools_row.addWidget(_muted_label("Shift (s):"))
        self._offset_spin = QDoubleSpinBox()
        self._offset_spin.setRange(-36000, 36000)
        self._offset_spin.setFixedWidth(78)
        ch_tools_row.addWidget(self._offset_spin)
        offset_btn = QPushButton("Apply")
        offset_btn.clicked.connect(self._on_shift_chapters)
        ch_tools_row.addWidget(offset_btn)

        ch_tools_row.addStretch()
        self._total_runtime_lbl = QLabel("0:00:00")
        self._total_runtime_lbl.setObjectName("monoLabel")
        ch_tools_row.addWidget(self._total_runtime_lbl)

        layout.addWidget(toolbar_frame)

        # Table body
        table_container = QWidget()
        tc_layout = QVBoxLayout(table_container)
        tc_layout.setContentsMargins(16, 12, 16, 12)
        tc_layout.setSpacing(0)

        self._chapter_table = ChapterTable()
        self._chapter_table.currentCellChanged.connect(self._on_chapter_selected)
        self._chapter_table.cellDoubleClicked.connect(self._on_chapter_double_clicked)
        self._chapter_table.align_to_player_requested.connect(self._on_align_to_player_requested)
        self._chapter_table.smart_align_requested.connect(self._on_smart_align_selected)
        self._chapter_table.chapter_reverted.connect(self._on_chapter_reverted)
        self._chapter_table.itemSelectionChanged.connect(self._update_chapter_buttons)
        tc_layout.addWidget(self._chapter_table, stretch=1)
        layout.addWidget(table_container, stretch=1)

        # Docked Audio Deck
        self._player = AudioPlayerWidget()
        self._player.position_changed.connect(self._on_playback_progress)

        self._ch_prev_btn = QPushButton()
        self._ch_prev_btn.setObjectName("playerPrevBtn")
        self._ch_prev_btn.setFixedSize(34, 34)
        self._ch_prev_btn.setToolTip("Previous chapter")
        self._ch_prev_btn.setEnabled(False)
        self._ch_prev_btn.clicked.connect(self._on_chapter_prev)

        self._ch_next_btn = QPushButton()
        self._ch_next_btn.setObjectName("playerNextBtn")
        self._ch_next_btn.setFixedSize(34, 34)
        self._ch_next_btn.setToolTip("Next chapter")
        self._ch_next_btn.setEnabled(False)
        self._ch_next_btn.clicked.connect(self._on_chapter_next)

        from m4bmaker.gui.svg_icons import PREVIOUS_CHAPTER_SVG, NEXT_CHAPTER_SVG

        ch_icon_color = tokens["player_btn_fg"]
        self._ch_prev_btn.setIcon(load_svg_icon(PREVIOUS_CHAPTER_SVG, ch_icon_color, 16))
        self._ch_prev_btn.setIconSize(QSize(16, 16))
        self._ch_next_btn.setIcon(load_svg_icon(NEXT_CHAPTER_SVG, ch_icon_color, 16))
        self._ch_next_btn.setIconSize(QSize(16, 16))

        self._player.transport_layout.insertWidget(1, self._ch_prev_btn)
        self._player.transport_layout.insertWidget(5, self._ch_next_btn)
        layout.addWidget(self._player)

        self._chapters_stack.addWidget(editor_page)
        outer.addWidget(self._chapters_stack)
        return tab

    # ── Bottom action footer (progress + summary + actions) ───────────────────

    def _build_bottom_bar(self) -> QFrame:
        footer = QFrame()
        footer.setObjectName("actionFooter")
        layout = QVBoxLayout(footer)
        layout.setContentsMargins(18, 10, 18, 12)
        layout.setSpacing(6)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setVisible(False)
        layout.addWidget(self._progress_bar)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(10)

        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(2)

        self._status_label = QLabel("")
        self._status_label.setObjectName("statusLabel")
        self._status_label.setVisible(False)
        left_col.addWidget(self._status_label)

        self._footer_summary_lbl = QLabel("Output: Nested · Bitrate: 96k AAC")
        self._footer_summary_lbl.setObjectName("sectionHint")
        self._footer_summary_lbl.setWordWrap(True)
        left_col.addWidget(self._footer_summary_lbl)

        btn_row.addLayout(left_col, 1)

        self._split_btn = QPushButton("Split into Chapters")
        self._split_btn.setObjectName("splitBtn")
        self._split_btn.setFixedHeight(36)
        self._split_btn.setToolTip("Export each chapter as a separate audio file")
        self._split_btn.clicked.connect(self._on_split_chapters)
        self._split_btn.setVisible(False)

        self._add_to_queue_btn = QPushButton("+ Queue")
        self._add_to_queue_btn.setObjectName("addToQueueBtn")
        self._add_to_queue_btn.setFixedHeight(36)
        self._add_to_queue_btn.setToolTip(
            "Add this book to the encode queue (Ctrl+Shift+Q to open queue)"
        )
        self._add_to_queue_btn.clicked.connect(self._on_add_to_queue)

        self._convert_btn = QPushButton("Convert to M4B")
        self._convert_btn.setObjectName("convertBtn")
        self._convert_btn.setFixedHeight(36)
        self._convert_btn.setMinimumWidth(185)
        self._convert_btn.clicked.connect(self._on_convert)

        btn_row.addWidget(self._split_btn)
        btn_row.addWidget(self._add_to_queue_btn)
        btn_row.addWidget(self._convert_btn)

        layout.addLayout(btn_row)
        return footer

    # ── Helpers ───────────────────────────────────────────────────────────────

    # ── Close-while-running guard (Feature 5) ────────────────────────────────

    def _is_busy(self) -> bool:
        return (
            (self._convert_worker is not None and self._convert_worker.isRunning())
            or (self._save_worker is not None and self._save_worker.isRunning())
            or (self._split_worker is not None and self._split_worker.isRunning())
        )

    def _live_workers(self) -> list[QThread]:
        """All owned QThreads that are currently running."""
        candidates = [
            self._convert_worker,
            self._save_worker,
            self._split_worker,
            self._load_worker,
            self._m4b_load_worker,
            self._preflight_worker,
            getattr(self, "_update_checker", None),
        ]
        candidates.extend(self._stale_load_workers)
        return [w for w in candidates if w is not None and w.isRunning()]

    def closeEvent(self, event: QCloseEvent) -> None:  # type: ignore[override]
        import logging

        _log = logging.getLogger(__name__)
        queue_busy = self._queue_manager.is_running
        if self._is_busy() or queue_busy:
            msg = (
                "The encode queue is running.\nAre you sure you want to quit?"
                if queue_busy
                else "A conversion is in progress.\nAre you sure you want to quit?"
            )
            reply = QMessageBox.question(
                self,
                "Cancel Conversion?",
                msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return

        # F10: request cancellation on everything that has a cancel event, then
        # wait (bounded) for every live worker.  ffmpeg children die when their
        # cancel events fire; a wait that times out is logged, not fatal.
        self._queue_manager.stop()
        for cancellable in (self._convert_worker, self._split_worker):
            if cancellable is not None and cancellable.isRunning():
                cancellable.request_cancel()
        qm_worker = self._queue_manager._worker
        if qm_worker is not None and qm_worker.isRunning():
            qm_worker.request_cancel()

        workers: list[QThread] = self._live_workers()
        if qm_worker is not None and qm_worker.isRunning():
            workers.append(qm_worker)
        for worker in workers:
            if not worker.wait(5000):
                _log.warning(
                    "Worker %s did not finish within timeout during shutdown; "
                    "proceeding.",
                    type(worker).__name__,
                )

        # L6: close the queue window explicitly so it does not linger.
        if self._queue_window is not None:
            self._queue_window.close()

        super().closeEvent(event)

    @property
    def _is_single_m4b(self) -> bool:
        return (
            self._book is not None
            and len(self._book.files) == 1
            and self._book.files[0].suffix.lower() == ".m4b"
        )

    @property
    def _is_lossless_copy(self) -> bool:
        return self._is_single_m4b and not self._reencode_check.isChecked()

    @property
    def _is_1to1_files(self) -> bool:
        return (
            self._book is not None
            and len(self._book.files) > 1
            and not self._chapters_diverged
        )

    def _on_output_option_changed(self, _btn: object = None) -> None:
        self._update_output_preview()
        self._update_controls()

    def _update_badge(self) -> None:
        if self._book is None:
            self._mode_badge.setText("Ready")
        elif self._is_single_m4b and not self._reencode_check.isChecked():
            self._mode_badge.setText("M4B · Lossless")
        elif self._is_single_m4b:
            self._mode_badge.setText("M4B · Re-encode")
        elif len(self._book.files) == 1:
            self._mode_badge.setText("Audio · Encode")
        else:
            self._mode_badge.setText("Folder · Encode")

    def _update_controls(self) -> None:
        has_book = self._book is not None
        busy = self._convert_worker is not None and self._convert_worker.isRunning()
        save_busy = self._save_worker is not None and self._save_worker.isRunning()
        split_busy = self._split_worker is not None and self._split_worker.isRunning()
        queue_busy = self._queue_manager.is_running
        # H6: a direct convert/save/split and the batch queue must never run the
        # same book to the same output path concurrently.  Each side disables the
        # other while it is active.
        direct_busy = busy or save_busy or split_busy

        is_m4b = self._is_single_m4b
        lossless = self._is_lossless_copy
        can_split = has_book and self._book is not None and len(self._book.files) == 1

        # Encoding tab controls: allow toggling Re-encode for .m4b sources
        self._reencode_check.setVisible(is_m4b)
        self._lossless_hint.setVisible(lossless)
        encode_params_enabled = not lossless
        self._bitrate_combo.setEnabled(encode_params_enabled)
        self._mono_radio.setEnabled(encode_params_enabled)
        self._stereo_radio.setEnabled(encode_params_enabled)
        self._loudnorm_check.setEnabled(encode_params_enabled)
        self._faststart_check.setEnabled(True)

        # Output tab controls: Overwrite original is only valid for single .m4b
        self._out_overwrite.setVisible(is_m4b)
        self._out_overwrite.setEnabled(is_m4b)
        if not is_m4b and self._out_overwrite.isChecked():
            self._out_nested.setChecked(True)

        # While a direct convert is running, the Convert button is a live Cancel
        # control — leave it enabled and labelled by _on_convert wiring.
        if self._convert_running:
            self._convert_btn.setEnabled(True)
        else:
            self._convert_btn.setEnabled(
                has_book and not direct_busy and not queue_busy
            )
        self._add_to_queue_btn.setEnabled(has_book and not direct_busy)
        self._split_btn.setVisible(can_split)
        self._split_btn.setEnabled(
            can_split and not split_busy and not save_busy and not queue_busy
        )
        self._tabs.setTabEnabled(0, True)
        self._chapters_stack.setCurrentIndex(1 if has_book else 0)
        if not self._convert_running:
            if lossless:
                btn_lbl = (
                    "Save M4B (Lossless)"
                    if self._out_overwrite.isChecked()
                    else "Export M4B (Lossless)"
                )
                self._convert_btn.setText(btn_lbl)
            else:
                self._convert_btn.setText("Convert to M4B")
        self._update_badge()
        self._update_footer_summary()
        self._update_chapter_buttons()

    def _update_footer_summary(self) -> None:
        if self._book is None:
            self._footer_summary_lbl.setText(
                "Load a folder or .m4b file to review chapters and export options."
            )
            return
        if self._is_lossless_copy:
            out_mode = (
                "Overwrite original"
                if self._out_overwrite.isChecked()
                else ("Custom path" if self._out_custom.isChecked() else "Export copy")
            )
            fast = " · Faststart" if self._faststart_check.isChecked() else ""
            self._footer_summary_lbl.setText(f"Stream copy (Lossless) · {out_mode}{fast}")
        else:
            br = self._bitrate_combo.currentText()
            ch = "Stereo" if self._stereo_radio.isChecked() else "Mono"
            out_mode = (
                "Overwrite original"
                if self._out_overwrite.isChecked()
                else (
                    "Custom path"
                    if self._out_custom.isChecked()
                    else ("Flat" if self._out_flat.isChecked() else "Nested")
                )
            )
            fast = " · Faststart" if self._faststart_check.isChecked() else ""
            self._footer_summary_lbl.setText(f"{br} AAC · {ch} · {out_mode}{fast}")

    def _refresh_chapter_durations_ui(self) -> None:
        if hasattr(self, "_chapter_table"):
            self._chapter_table.set_durations(self._chapter_durations)
        if hasattr(self, "_total_runtime_lbl"):
            total = sum(self._chapter_durations) if self._chapter_durations else self._m4b_total_duration
            self._total_runtime_lbl.setText(_format_hms(total))

    def _set_health_state(self, state: str, status_text: str, detail_text: str) -> None:
        self._health_status_lbl.setText(status_text)
        self._health_detail_lbl.setText(detail_text)
        for widget in (self._health_card, self._health_status_lbl):
            widget.setProperty("state", state)
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def _update_health_card(self, analysis: object) -> None:
        a = analysis  # type: ignore[assignment]
        file_count = int(getattr(a, "file_count", 0))
        has_issue = bool(getattr(a, "has_mismatches", False) or getattr(a, "has_codec_mismatch", False))
        parts: list[str] = []
        if getattr(a, "codecs", None):
            parts.append(a.codecs.most_common(1)[0][0].upper())
        if getattr(a, "bit_rates", None):
            parts.append(f"{a.bit_rates.most_common(1)[0][0] // 1000} kbps")
        if getattr(a, "sample_rates", None):
            parts.append(f"{next(iter(a.sample_rates)) / 1000:.1f} kHz")
        if getattr(a, "channels", None):
            ch = next(iter(a.channels))
            parts.append("Stereo" if ch >= 2 else "Mono")
        detail = " · ".join(parts) if parts else f"{file_count} audio stream(s) scanned"
        if has_issue:
            self._set_health_state(
                "warn",
                f"Mixed audio props · {file_count} files",
                f"{detail} — click Details for normalization info.",
            )
            self._tabs.setTabText(2, "Analysis (!)")
        else:
            self._set_health_state(
                "ok",
                f"Preflight clean · {file_count} track(s)",
                detail,
            )
            self._tabs.setTabText(2, "Analysis")

    def _build_encoding_section_visibility(self, visible: bool) -> None:  # kept for compat
        pass

    def _update_output_preview(self) -> None:
        author = self._author_edit.text().strip() or "Author"
        title = self._title_edit.text().strip() or "Title"
        self._out_nested.setText(f"…/{author}/{title}/{title}.m4b")
        self._out_flat.setText(f"…/{author} – {title}.m4b")
        if self._is_single_m4b and self._book is not None:
            self._out_overwrite.setText(
                f"Overwrite original ({self._book.files[0].name})"
            )
        else:
            self._out_overwrite.setText("Overwrite original file (.m4b)")

    def _computed_output_path(self) -> Optional[Path]:
        choice = self._out_group.checkedId()
        if choice == 3:
            if self._is_single_m4b and self._book is not None:
                return Path(self._book.files[0])
            return None

        folder = self._folder_zone.path()
        # M9: tag-prefilled title/author text can contain path separators,
        # "..", or Windows-reserved characters — sanitize before they become
        # filename/directory components.
        author = (
            sanitize_filename_component(self._author_edit.text().strip())
            if self._author_edit.text().strip()
            else "Unknown Author"
        )
        title = (
            sanitize_filename_component(self._title_edit.text().strip())
            if self._title_edit.text().strip()
            else "Unknown Title"
        )
        base = folder.parent if folder else Path.home()

        if choice == 0:
            return base / author / title / f"{title}.m4b"
        if choice == 1:
            return base / f"{author} – {title}.m4b"
        # choice == 2 (custom)
        t = self._custom_path_edit.text().strip()
        return Path(t) if t else None

    def _apply_book_to_ui(self, book: Book) -> None:
        self._book = book
        if book.total_duration > 0:
            self._m4b_total_duration = float(book.total_duration)
        self._title_edit.setText(book.metadata.title)
        self._author_edit.setText(book.metadata.author)
        self._narrator_edit.setText(book.metadata.narrator)
        self._genre_edit.setText(book.metadata.genre)
        self._cover_widget.set_cover(book.cover)
        self._chapter_table.populate(book.chapters)
        self._chapter_durations = self._derive_durations(book)
        self._refresh_chapter_durations_ui()
        if book.chapters:
            self._player.set_now_playing(book.chapters[0].title)
        else:
            self._player.set_now_playing("")
        self._set_health_state(
            "idle",
            f"Scanning {len(book.files)} track(s)…",
            "Probing codecs, sample rates, and channels.",
        )
        self._tabs.setTabText(2, "Analysis")
        self._chapters_diverged = bool(
            book.prefs.get("chapters_diverged", False)
        ) if hasattr(book, "prefs") and isinstance(book.prefs, dict) else False

        is_m4b = self._is_single_m4b
        self._reencode_check.blockSignals(True)
        self._reencode_check.setChecked(
            bool(book.prefs.get("reencode", False))
            if (is_m4b and hasattr(book, "prefs") and isinstance(book.prefs, dict))
            else False
        )
        self._reencode_check.blockSignals(False)

        if is_m4b:
            self._out_overwrite.setChecked(True)
        elif self._out_overwrite.isChecked():
            self._out_nested.setChecked(True)

        self._update_output_preview()
        if hasattr(book, "prefs") and book.prefs:
            if "bitrate" in book.prefs:
                self._bitrate_combo.setCurrentText(book.prefs["bitrate"])
            if "loudnorm" in book.prefs:
                self._loudnorm_check.setChecked(book.prefs["loudnorm"])
            if "faststart" in book.prefs:
                self._faststart_check.setChecked(book.prefs["faststart"])
            if "mono" in book.prefs:
                self._mono_radio.setChecked(book.prefs["mono"])
            if not book.prefs.get("mono", False):
                self._stereo_radio.setChecked(True)
        self._update_controls()
        self._set_status(
            f"Loaded {len(book.files)} file(s) · {len(book.chapters)} chapter(s)."
        )

    def _collect_book_edits(self) -> Book:
        """Deep-copy the book and apply current UI field values.

        Applies both title and start-time overrides from the chapter table
        (mirrors ``_gather_chapters_from_table``) so a user who edits a
        chapter's time and then Converts or Adds to Queue does not silently
        lose that edit (M8).
        """
        assert self._book is not None
        book = deepcopy(self._book)
        book.metadata.title = self._title_edit.text().strip()
        book.metadata.author = self._author_edit.text().strip()
        book.metadata.narrator = self._narrator_edit.text().strip()
        book.metadata.genre = self._genre_edit.text().strip()
        book.cover = self._cover_widget.cover_path()
        times_ms = self._chapter_table.times_ms()
        for i, (ch, new_title) in enumerate(
            zip(book.chapters, self._chapter_table.titles())
        ):
            ch.title = new_title
            ms = times_ms[i] if i < len(times_ms) else None
            if ms is not None:
                ch.start_time = ms / 1000.0
        return book

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _on_split_chapters(self) -> None:
        if self._book is None:
            return
        source = (
            self._book.files[0]
            if (self._book and self._book.files and Path(self._book.files[0]).is_file())
            else self._folder_zone.path()
        )
        if source is None:
            return
        default_dir = source.parent / (source.stem + " - Chapters")
        out_dir = QFileDialog.getExistingDirectory(
            self,
            "Choose output folder for chapter files",
            str(default_dir.parent),
        )
        if not out_dir:
            return
        chapters = self._gather_chapters_from_table()
        self._progress_bar.setVisible(True)
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._set_status("Splitting into chapters…")
        self._split_btn.setEnabled(False)
        self._split_worker = SplitWorker(
            source=source,
            chapters=chapters,
            total_duration=self._m4b_total_duration,
            output_dir=Path(out_dir),
        )
        self._split_worker.progress.connect(self._on_progress)
        self._split_worker.result_ready.connect(self._on_split_finished)
        self._split_worker.cancelled.connect(self._on_split_cancelled)
        self._split_worker.error.connect(self._on_split_error)
        self._split_worker.start()

    def _on_split_finished(self, out_dir: object) -> None:
        self._progress_bar.setVisible(False)
        self._update_controls()
        self._set_status(f"Split complete → {Path(out_dir).name}/")

    def _on_split_cancelled(self) -> None:
        self._progress_bar.setVisible(False)
        self._update_controls()
        self._set_status("Cancelled.")

    def _on_split_error(self, msg: str) -> None:
        self._progress_bar.setVisible(False)
        self._update_controls()
        self._set_status("Split failed.")
        if not self.isVisible():
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("Split Error")
        lines = msg.split("\n", 1)
        box.setText(lines[0])
        if len(lines) > 1:
            box.setDetailedText(msg)
        else:
            box.setInformativeText("Press Ctrl+C to copy this error.")
        box.exec()

    def _collect_job(self):
        """Snapshot current GUI state as a Job for the queue."""
        book = self._collect_book_edits()
        if book.total_duration <= 0 and self._m4b_total_duration > 0:
            book.total_duration = self._m4b_total_duration
        out = self._computed_output_path()
        if out is None:
            return None
        kind = JobKind.LOSSLESS_SAVE if self._is_lossless_copy else JobKind.ENCODE
        return job_from_book(
            book,
            out,
            bitrate=self._bitrate_combo.currentText(),
            stereo=self._stereo_radio.isChecked(),
            loudnorm=self._loudnorm_check.isChecked(),
            faststart=self._faststart_check.isChecked(),
            sample_rate=self._preflight_sample_rate,
            kind=kind,
        )

    def _on_add_to_queue(self) -> None:
        if self._book is None:
            return
        job = self._collect_job()
        if job is None:
            return
        self._queue_manager.add(job)
        self._show_queue_window()
        self._set_status(
            f'Added "{job.title}" to queue  ({len(self._queue_manager.jobs)} job(s))'
        )

    def _show_queue_window(self) -> None:
        if self._queue_window is None:
            # L6: parent to the main window so it does not outlive it as a
            # detached top-level keeping the app alive with stale rows.
            self._queue_window = QueueWindow(self._queue_manager, parent=self)
            self._queue_window.apply_stylesheet(self._dark_mode)
        self._queue_window.show()
        self._queue_window.raise_()
        self._queue_window.activateWindow()

    def _on_folder_changed(self, p: Path) -> None:
        self._book = None
        self._preflight_sample_rate = None  # M1: reset on any folder change
        self._analysis_label.setText("No analysis yet.")
        self._player.stop()
        self._update_controls()
        self._set_status("Scanning…")
        self._progress_bar.setVisible(True)
        self._progress_bar.setRange(0, 0)  # indeterminate spinner

        # Supersede any in-flight load (H5): bump the generation so late results
        # from the previous scan are ignored, and park the old worker so its
        # QThread is not destroyed while still running.
        self._load_generation += 1
        generation = self._load_generation
        self._retire_load_worker(self._load_worker)
        self._retire_load_worker(self._m4b_load_worker)
        self._load_worker = None
        self._m4b_load_worker = None

        # Worker signals are connected as BOUND METHODS, never lambdas: Qt
        # tracks the receiver of a bound-method connection and both disconnects
        # it and discards queued events when the window is destroyed. A lambda
        # has no receiver context, so a late signal from a worker thread would
        # invoke a slot on a destroyed window — a fatal error under PySide6.
        # The scan generation therefore rides on the worker object (read back
        # via sender()), not in a closure.
        target_m4b = None
        if p.is_file() and p.suffix.lower() == ".m4b":
            target_m4b = p
        elif p.is_dir():
            from m4bmaker.scanner import scan_audio_files

            try:
                audio_files = scan_audio_files(p)
                if len(audio_files) == 1 and audio_files[0].suffix.lower() == ".m4b":
                    target_m4b = audio_files[0]
            except Exception:
                audio_files = []

        if target_m4b is not None:
            self._mode_badge.setText("Loading M4B…")
            self._m4b_load_worker = LoadM4bWorker(target_m4b)
            self._m4b_load_worker.generation = generation
            self._m4b_load_worker.result_ready.connect(self._on_m4b_loaded)
            self._m4b_load_worker.error.connect(self._on_load_error)
            self._m4b_load_worker.start()
        else:
            self._mode_badge.setText("Scanning…")
            source = [p] if p.is_file() else p
            self._load_worker = LoadWorker(source)
            self._load_worker.generation = generation
            self._load_worker.result_ready.connect(self._on_load_finished)
            self._load_worker.error.connect(self._on_load_error)
            self._load_worker.start()

    def _sender_generation(self, generation: int) -> int:
        """Resolve the scan generation for a load-worker slot.

        Slots receive the default ``-1`` when invoked through a Qt signal
        (bound-method connections can't carry extra arguments) and read the
        real generation off the emitting worker; tests pass it explicitly.
        """
        if generation != -1:
            return generation
        return int(getattr(self.sender(), "generation", -1))

    def _retire_load_worker(self, worker: Optional[QThread]) -> None:
        """Disconnect a superseded load worker and keep it alive until it exits.

        Its signals are already generation-guarded, but we also drop the Qt
        connections and park the object so its native ``finished`` can clean it
        up without the QThread being garbage-collected mid-run.
        """
        if worker is None:
            return
        try:
            worker.result_ready.disconnect()  # type: ignore[attr-defined]
        except (RuntimeError, TypeError):
            pass
        try:
            worker.error.disconnect()  # type: ignore[attr-defined]
        except (RuntimeError, TypeError):
            pass
        if worker.isRunning():
            self._stale_load_workers.append(worker)
            worker.finished.connect(self._prune_stale_load_worker)

    def _prune_stale_load_worker(self) -> None:
        """Drop the finished worker (``sender()``) from the parking list."""
        worker = self.sender()
        if worker in self._stale_load_workers:
            self._stale_load_workers.remove(worker)
        if isinstance(worker, QThread):
            worker.deleteLater()

    def _on_folder_cleared(self) -> None:
        self._title_edit.clear()
        self._author_edit.clear()
        self._narrator_edit.clear()
        self._genre_edit.clear()
        self._cover_widget.set_cover(None)

        self._bitrate_combo.setCurrentIndex(3)
        self._mono_radio.setChecked(True)
        self._loudnorm_check.setChecked(False)
        self._faststart_check.setChecked(False)
        self._reencode_check.setChecked(False)
        self._out_nested.setChecked(True)

        self._preflight_sample_rate = None
        self._book = None
        self._m4b_total_duration = 0.0
        self._chapters_diverged = False
        self._analysis_label.setText("No analysis yet.")
        self._tabs.setTabText(2, "Analysis")
        self._set_health_state(
            "idle",
            "No audio loaded",
            "Drop a folder or .m4b file above to scan tracks.",
        )
        self._chapter_table.populate([])
        self._chapter_durations = []
        self._refresh_chapter_durations_ui()
        self._player.set_now_playing("")
        self._player.stop()
        self._progress_bar.setVisible(False)
        self._set_status("")
        self._update_output_preview()
        self._update_controls()

    def _start_preflight(self, files: list[Path]) -> None:
        if not files:
            return
        self._preflight_worker = PreflightWorker(files)
        self._preflight_worker.result_ready.connect(self._on_preflight_finished)
        self._preflight_worker.error.connect(self._on_preflight_error)
        self._preflight_worker.start()

    def _on_load_finished(self, book: Book, generation: int = -1) -> None:
        # H5: ignore results from a superseded scan.  ``generation == -1``
        # (signal invocation or a direct test call) resolves via sender().
        generation = self._sender_generation(generation)
        if generation != -1 and generation != self._load_generation:
            return
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setVisible(False)
        self._apply_book_to_ui(book)
        self._warmup_stt_model_background()
        # Start preflight analysis in the background
        self._start_preflight(book.files)

    def _on_m4b_loaded(self, payload: object, generation: int = -1) -> None:
        # H5: ignore results from a superseded scan (see _sender_generation).
        generation = self._sender_generation(generation)
        if generation != -1 and generation != self._load_generation:
            return
        # L8: validate the payload shape before unpacking.
        if not (isinstance(payload, tuple) and len(payload) == 2):
            import logging

            logging.getLogger(__name__).warning(
                "LoadM4bWorker returned an unexpected payload: %r", payload
            )
            return
        book, total_duration = payload
        if not isinstance(book, Book) or not isinstance(total_duration, (int, float)):
            import logging

            logging.getLogger(__name__).warning(
                "LoadM4bWorker payload has wrong types: %r", payload
            )
            return
        self._m4b_total_duration = float(total_duration)
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setVisible(False)
        self._apply_book_to_ui(book)
        self._warmup_stt_model_background()
        self._start_preflight(book.files)

    def _on_preflight_error(self, msg: str) -> None:
        """M2: surface preflight probe failures in the Analysis panel."""
        self._analysis_label.setText(f"Analysis unavailable: {msg}")
        self._set_health_state("warn", "Analysis unavailable", msg)
        self._tabs.setTabText(2, "Analysis (!)")

    def _on_preflight_finished(self, analysis: object) -> None:
        summary = format_preflight_summary(analysis)  # type: ignore[arg-type]
        self._analysis_label.setText(summary)
        self._update_health_card(analysis)
        # Auto-configure encoding from detected audio properties
        a = analysis  # type: ignore[assignment]
        if len(a.sample_rates) == 1:  # type: ignore[union-attr]
            self._preflight_sample_rate = next(iter(a.sample_rates))  # type: ignore[union-attr]
        else:
            self._preflight_sample_rate = None  # mixed rates — let ffmpeg decide
        has_saved_bitrate = self._book and getattr(self._book, "prefs", {}).get("bitrate") is not None
        has_saved_mono = self._book and getattr(self._book, "prefs", {}).get("mono") is not None
        # Snap bitrate to the best AAC default given the source.
        # For MP3/MP2 sources AAC achieves equivalent quality at ~75% of the
        # source bitrate, so we apply that discount before snapping — e.g.
        # 128k MP3 → 96k AAC, 112k MP3 → 96k AAC, 96k MP3 → 64k AAC.
        # For all other codecs (AAC, FLAC, WAV …) we snap without discount.
        if not has_saved_bitrate and a.bit_rates:  # type: ignore[union-attr]
            dominant_bps = a.bit_rates.most_common(1)[0][0]  # type: ignore[union-attr]
            dominant_kbps = dominant_bps // 1000
            dominant_codec = (
                a.codecs.most_common(1)[0][0]  # type: ignore[union-attr]
                if a.codecs  # type: ignore[union-attr]
                else ""
            )
            if dominant_codec in ("mp3", "mp2"):
                target_kbps = int(dominant_kbps * 0.75)
            else:
                target_kbps = dominant_kbps
            _avail = [int(r.rstrip("k")) for r in _BITRATES]
            # On a tie defer to the higher step (safer quality).
            closest = min(_avail, key=lambda x: (abs(x - target_kbps), -x))
            self._bitrate_combo.setCurrentText(f"{closest}k")
        # Snap mono/stereo to match source channels
        if not has_saved_mono and len(a.channels) == 1:  # type: ignore[union-attr]
            ch = next(iter(a.channels))  # type: ignore[union-attr]
            if ch >= 2:
                self._stereo_radio.setChecked(True)
            else:
                self._mono_radio.setChecked(True)

    def _global_time_to_file_and_offset(
        self, time_s: float, ch: Optional[Chapter] = None
    ) -> tuple[Optional[Path], int, Optional[float]]:
        """Map a global timeline position (seconds) to ``(source_file, offset_ms, file_dur)``."""
        if self._book is None:
            return (None, 0, None)
        if len(self._book.files) == 1:
            src = (
                ch.source_file
                if (ch and ch.source_file and Path(ch.source_file).is_file())
                else (
                    self._book.files[0]
                    if Path(self._book.files[0]).is_file()
                    else self._folder_zone.path()
                )
            )
            dur = self._m4b_total_duration or self._book.total_duration
            return (src, int(time_s * 1000), dur)

        if self._is_1to1_files and ch is not None and ch.source_file is not None:
            idx = (
                self._book.files.index(ch.source_file)
                if ch.source_file in self._book.files
                else -1
            )
            f_dur = (
                self._book.file_durations[idx]
                if 0 <= idx < len(self._book.file_durations)
                else None
            )
            return (ch.source_file, 0, f_dur)

        if self._book.file_durations:
            cursor = 0.0
            for i, dur in enumerate(self._book.file_durations):
                if cursor + dur > time_s or i == len(self._book.file_durations) - 1:
                    return (
                        self._book.files[i],
                        max(0, int((time_s - cursor) * 1000)),
                        dur,
                    )
                cursor += dur

        if ch is not None and ch.source_file is not None:
            return (ch.source_file, 0, None)
        return (self._book.files[0], int(time_s * 1000), self._book.total_duration)

    def _player_global_position_ms(self, row_hint: Optional[int] = None) -> int:
        """Return the player's current position mapped to the global book timeline."""
        ms = self._player.current_position_ms
        if self._book is None or len(self._book.files) <= 1:
            return ms

        current_src = ""
        try:
            current_src = self._player._player.source().toLocalFile()
        except Exception:  # noqa: BLE001
            current_src = ""

        if isinstance(current_src, str) and current_src:
            cursor = 0.0
            for i, f in enumerate(self._book.files):
                if Path(f).resolve() == Path(current_src).resolve():
                    return ms + int(cursor * 1000)
                if i < len(self._book.file_durations):
                    cursor += self._book.file_durations[i]

        row = self._chapter_table.currentRow() if row_hint is None else row_hint
        if 0 <= row < len(self._book.chapters) and self._book.chapters[row].source_file is not None:
            return ms + int(self._book.chapters[row].start_time * 1000)
        return ms

    def _on_chapter_selected(
        self, row: int, _col: int, _prev_row: int, _prev_col: int
    ) -> None:
        self._sync_times_from_table()
        self._update_chapter_buttons()
        n = self._chapter_table.rowCount()
        if self._book is None or row < 0 or row >= len(self._book.chapters):
            self._insert_time_btn.setEnabled(False)
            self._ch_add_btn.setEnabled(False)
            self._ch_prev_btn.setEnabled(False)
            self._ch_next_btn.setEnabled(False)
            return
        self._insert_time_btn.setEnabled(True)
        self._ch_add_btn.setEnabled(True)
        self._ch_prev_btn.setEnabled(row > 0)
        self._ch_next_btn.setEnabled(row < n - 1)
        ch = self._book.chapters[row]
        self._player.set_now_playing(ch.title)
        src, start_ms, _ = self._global_time_to_file_and_offset(ch.start_time, ch=ch)
        if src is not None:
            if self._player.is_playing:
                # Already playing — seek to the new chapter without restarting
                self._player.load(src, start_ms)
            else:
                # Not playing — load and position but stay paused
                self._player.load_paused(src, start_ms)

    def _on_align_to_player_requested(self) -> None:
        if not self._book or not self._book.chapters:
            return
        row = self._chapter_table.currentRow()
        if row < 0:
            return
        ch = self._book.chapters[row]

        ms = self._player_global_position_ms(row_hint=row)
        # Offset is difference between player global ms and chapter original global ms
        diff_s = (ms / 1000.0) - ch.start_time
        if diff_s == 0:
            return

        self._offset_spin.setValue(diff_s)
        self._on_shift_chapters()

    def _on_playback_progress(self, local_ms: int) -> None:
        if self._book is None or not self._book.chapters:
            return

        ms = local_ms
        if len(self._book.files) > 1:
            current_src = self._player._player.source().toLocalFile()
            cursor = 0.0
            for i, f in enumerate(self._book.files):
                if current_src and Path(f).resolve() == Path(current_src).resolve():
                    ms += int(cursor * 1000)
                    break
                if hasattr(self._book, "file_durations") and i < len(self._book.file_durations):
                    cursor += self._book.file_durations[i]

        current_chapter_index = 0
        for i, ch in enumerate(self._book.chapters):
            if ms >= int(ch.start_time * 1000):
                current_chapter_index = i
            else:
                break

        self._chapter_table.highlight_playing_chapter(current_chapter_index)
        if 0 <= current_chapter_index < len(self._book.chapters):
            self._player.set_now_playing(self._book.chapters[current_chapter_index].title)

    def _on_chapter_double_clicked(self, row: int, col: int) -> None:
        if col == 0:  # COL_NUM
            # Force reload the chapter to seek to its start timestamp
            self._on_chapter_selected(row, col, row, col)
            if self._player.has_source and not self._player.is_playing:
                self._player._toggle_play()

    def _on_insert_time(self) -> None:
        """Set the selected chapter's start time to the current player position."""
        row = self._chapter_table.currentRow()
        if row < 0 or self._book is None:
            return
        ms = self._player_global_position_ms(row_hint=row)
        self._chapter_table.set_chapter_time(row, ms)

    def _on_add_chapter(self) -> None:
        """Split the selected chapter at the current playback position."""
        if self._book is None:
            return
        row = self._chapter_table.currentRow()
        if row < 0 or row >= len(self._book.chapters):
            return

        # Commit any pending title and time edits before mutating the structure.
        self._sync_titles_from_table()
        self._sync_times_from_table()

        pos_ms = self._player_global_position_ms(row_hint=row)
        pos_s = pos_ms / 1000.0

        chapter_start = self._book.chapters[row].start_time
        chapter_dur = (
            self._chapter_durations[row] if row < len(self._chapter_durations) else 0.0
        )
        chapter_end = chapter_start + chapter_dur

        # Split point must sit strictly inside this chapter.
        if pos_s <= chapter_start or (chapter_dur > 0.0 and pos_s >= chapter_end):
            return

        dur_before = pos_s - chapter_start
        dur_after = chapter_dur - dur_before

        if dur_after <= 0.0:
            return

        # Update the duration of the chapter being split.
        self._chapter_durations[row] = dur_before
        self._chapter_durations.insert(row + 1, dur_after)

        # New chapter inherits source file; title uses the post-split 1-based index.
        new_ch = Chapter(
            index=0,
            start_time=0.0,
            title=f"Chapter {row + 2}",
            source_file=self._book.chapters[row].source_file,
        )
        self._book.chapters.insert(row + 1, new_ch)

        if len(self._book.files) > 1:
            self._chapters_diverged = True

        self._reindex_chapters()
        self._chapter_table.populate(self._book.chapters)
        self._refresh_chapter_durations_ui()
        self._chapter_table.setCurrentCell(row + 1, ChapterTable.COL_TITLE)
        self._update_chapter_buttons()
        self._set_status(
            f"{len(self._book.files)} file(s) \u00b7 {len(self._book.chapters)} chapter(s)."
        )

    def _on_chapter_prev(self) -> None:
        """Select the previous chapter row and load it in the player."""
        row = self._chapter_table.currentRow()
        if row > 0:
            self._chapter_table.setCurrentCell(row - 1, ChapterTable.COL_TITLE)

    def _on_chapter_next(self) -> None:
        """Select the next chapter row and load it in the player."""
        row = self._chapter_table.currentRow()
        if row < self._chapter_table.rowCount() - 1:
            self._chapter_table.setCurrentCell(row + 1, ChapterTable.COL_TITLE)

    # ── Chapter file management (build mode only) ─────────────────────────────

    def _derive_durations(self, book: "Book") -> list[float]:
        """Derive per-chapter durations from start_time diffs + book.total_duration."""
        result = []
        for i, ch in enumerate(book.chapters):
            if i + 1 < len(book.chapters):
                result.append(book.chapters[i + 1].start_time - ch.start_time)
            else:
                result.append(max(0.0, book.total_duration - ch.start_time))
        return result

    def _reindex_chapters(self) -> None:
        """Rebuild chapter indices and start_times from self._chapter_durations."""
        if self._book is None:
            return
        has_intro_zero = (
            len(self._book.chapters) > 0
            and self._book.chapters[0].index == 0
        )
        start_idx = 0 if has_intro_zero else 1
        cursor = 0.0
        for i, (ch, dur) in enumerate(
            zip(self._book.chapters, self._chapter_durations)
        ):
            ch.index = i + start_idx
            ch.start_time = cursor
            cursor += dur
        self._book.total_duration = cursor
        self._refresh_chapter_durations_ui()

    def _sync_titles_from_table(self) -> None:
        """Write table-edited titles back into self._book.chapters before structural change."""
        if self._book is None:
            return
        for i, title in enumerate(self._chapter_table.titles()):
            if i < len(self._book.chapters):
                self._book.chapters[i].title = title

    def _sync_times_from_table(self) -> None:
        """Apply time-column overrides (Insert Time / direct edits) to _book.chapters.

        Recomputes _chapter_durations afterwards so structural operations
        (add, remove, reorder) see up-to-date durations.  Called before any
        mutation that reads start_time or duration data.
        """
        if self._book is None:
            return
        for i, ms in enumerate(self._chapter_table.times_ms()):
            if ms is not None and i < len(self._book.chapters):
                self._book.chapters[i].start_time = ms / 1000.0
        self._chapter_durations = self._derive_durations(self._book)
        self._refresh_chapter_durations_ui()

    def _update_chapter_buttons(self) -> None:
        """Show/enable chapter toolbar buttons based on timeline structure and selection."""
        if not hasattr(self, "_ch_up_btn"):
            return
        has_book = self._book is not None
        is_1to1 = self._is_1to1_files
        self._ch_up_btn.setVisible(is_1to1)
        self._ch_down_btn.setVisible(is_1to1)
        self._ch_remove_btn.setVisible(has_book)
        self._ch_merge_btn.setVisible(has_book)
        self._ch_add_btn.setVisible(has_book)
        if hasattr(self, "_smart_align_btn"):
            self._smart_align_btn.setEnabled(
                has_book and bool(self._book and self._book.chapters) and not getattr(self, "_align_busy", False)
            )
        if not has_book:
            self._ch_merge_btn.setEnabled(False)
            self._ch_add_btn.setEnabled(False)
            return
        # Remove button label reflects whether removal drops a track file or a marker
        selected = sorted(
            {idx.row() for idx in self._chapter_table.selectionModel().selectedRows()}
        )
        sel_count = len(selected)
        if not is_1to1:
            label = (
                f"Remove {sel_count} Chapters" if sel_count > 1 else "Remove Chapter"
            )
            self._ch_remove_btn.setText(label)
            self._ch_remove_btn.setToolTip("Remove selected chapter marker(s) without modifying audio files")
        else:
            label = f"Remove {sel_count} Files" if sel_count > 1 else "Remove File"
            self._ch_remove_btn.setText(label)
            self._ch_remove_btn.setToolTip(
                "Remove selected file(s) from book\n"
                "Shift-click or Ctrl-click to select multiple."
            )
        if is_1to1:
            row = self._chapter_table.currentRow()
            n = self._chapter_table.rowCount()
            self._ch_up_btn.setEnabled(row > 0)
            self._ch_down_btn.setEnabled(0 <= row < n - 1)
        n = self._chapter_table.rowCount()
        self._ch_remove_btn.setEnabled(sel_count > 0 and sel_count < n)
        # Enable Merge when 2+ consecutive rows are selected
        is_consecutive = len(selected) >= 2 and selected == list(
            range(selected[0], selected[-1] + 1)
        )
        self._ch_merge_btn.setEnabled(is_consecutive)

    def _on_chapter_move_up(self) -> None:
        if not self._is_1to1_files:
            return
        row = self._chapter_table.currentRow()
        if row <= 0 or self._book is None:
            return
        self._sync_titles_from_table()
        i = row
        self._chapter_durations[i], self._chapter_durations[i - 1] = (
            self._chapter_durations[i - 1],
            self._chapter_durations[i],
        )
        self._book.files[i], self._book.files[i - 1] = (
            self._book.files[i - 1],
            self._book.files[i],
        )
        self._book.chapters[i], self._book.chapters[i - 1] = (
            self._book.chapters[i - 1],
            self._book.chapters[i],
        )
        self._reindex_chapters()
        self._chapter_table.populate(self._book.chapters)
        self._refresh_chapter_durations_ui()
        self._chapter_table.setCurrentCell(i - 1, ChapterTable.COL_TITLE)

    def _on_chapter_move_down(self) -> None:
        if not self._is_1to1_files:
            return
        if self._book is None:
            return
        row = self._chapter_table.currentRow()
        n = self._chapter_table.rowCount()
        if row < 0 or row >= n - 1:
            return
        self._sync_titles_from_table()
        i = row
        self._chapter_durations[i], self._chapter_durations[i + 1] = (
            self._chapter_durations[i + 1],
            self._chapter_durations[i],
        )
        self._book.files[i], self._book.files[i + 1] = (
            self._book.files[i + 1],
            self._book.files[i],
        )
        self._book.chapters[i], self._book.chapters[i + 1] = (
            self._book.chapters[i + 1],
            self._book.chapters[i],
        )
        self._reindex_chapters()
        self._chapter_table.populate(self._book.chapters)
        self._refresh_chapter_durations_ui()
        self._chapter_table.setCurrentCell(i + 1, ChapterTable.COL_TITLE)

    def _on_shift_chapters(self) -> None:
        if not self._book or not self._book.chapters:
            return
        offset = self._offset_spin.value()
        if offset == 0.0:
            return

        selected_rows = {idx.row() for idx in self._chapter_table.selectionModel().selectedRows()}
        if not selected_rows:
            self._set_status("Please select one or more chapters to shift.")
            return

        self._sync_titles_from_table()
        self._sync_times_from_table()

        for row in selected_rows:
            if row < len(self._book.chapters):
                ch = self._book.chapters[row]
                ch.start_time = max(0.0, ch.start_time + offset)

        self._chapter_table.populate(self._book.chapters)
        self._chapter_durations = self._derive_durations(self._book)
        self._refresh_chapter_durations_ui()

        # Reselect the shifted rows
        self._chapter_table.clearSelection()
        for row in selected_rows:
            for col in range(self._chapter_table.columnCount()):
                item = self._chapter_table.item(row, col)
                if item:
                    item.setSelected(True)

        if len(self._book.files) > 1:
            self._chapters_diverged = True
        self._update_chapter_buttons()

    def _on_chapter_remove(self) -> None:
        if self._book is None:
            return
        selected = sorted(
            {idx.row() for idx in self._chapter_table.selectionModel().selectedRows()}
        )
        if not selected:
            return
        # Must keep at least one row
        if len(selected) >= self._chapter_table.rowCount():
            return
        self._sync_titles_from_table()
        if self._is_1to1_files:
            self._remove_chapters_build_mode(selected)
        else:
            self._remove_chapters_edit_mode(selected)
        self._chapter_table.populate(self._book.chapters)
        self._refresh_chapter_durations_ui()
        new_row = min(selected[0], self._chapter_table.rowCount() - 1)
        if new_row >= 0:
            self._chapter_table.setCurrentCell(new_row, ChapterTable.COL_TITLE)
        self._update_chapter_buttons()
        self._set_status(
            f"{len(self._book.files)} file(s) · {len(self._book.chapters)} chapter(s)."
        )

    def _remove_chapters_build_mode(self, selected: list[int]) -> None:
        """Remove chapters (= files) and cumulatively rebuild the timeline."""
        assert self._book is not None
        for row in reversed(selected):
            del self._chapter_durations[row]
            del self._book.files[row]
            del self._book.chapters[row]
        self._reindex_chapters()

    def _remove_chapters_edit_mode(self, selected: list[int]) -> None:
        """Remove chapter markers without shifting the underlying timeline.

        A chapter is a time slice of one file, so deleting a marker must not
        change any other chapter's start time.  The removed span merges into
        the PREVIOUS chapter (row 0's span merges forward into the chapter
        that becomes the new row 0, whose start time moves to 0.0).  Files
        are never touched in edit mode.
        """
        assert self._book is not None
        for row in reversed(selected):
            removed_dur = self._chapter_durations[row]
            del self._chapter_durations[row]
            del self._book.chapters[row]
            if row > 0:
                # Absorb the removed span into the previous (still-present)
                # chapter; that chapter's own start_time is unchanged.
                self._chapter_durations[row - 1] += removed_dur
            elif self._chapter_durations:
                # First chapter removed: the new first chapter's start moves
                # to 0 and its duration grows by the removed span.
                self._chapter_durations[0] += removed_dur
                self._book.chapters[0].start_time = 0.0
        # Renumber indices only — start_times of surviving chapters (besides
        # a new row 0) are left exactly as they were.
        has_intro_zero = (
            len(self._book.chapters) > 0
            and self._book.chapters[0].index == 0
        )
        start_idx = 0 if has_intro_zero else 1
        for i, ch in enumerate(self._book.chapters):
            ch.index = i + start_idx

    def _on_chapter_merge(self) -> None:
        """Merge selected consecutive rows into a single chapter.

        All source files are still encoded in full — only the chapter markers
        collapse.  The merged chapter uses the first selected row's title and
        start time; subsequent selected rows are absorbed into it.
        """
        if self._book is None:
            return
        selected = sorted(
            {idx.row() for idx in self._chapter_table.selectionModel().selectedRows()}
        )
        if len(selected) < 2:
            return
        if selected != list(range(selected[0], selected[-1] + 1)):
            return  # non-consecutive; button should already be disabled

        self._sync_titles_from_table()

        first = selected[0]
        merged_dur = sum(self._chapter_durations[r] for r in selected)
        self._chapter_durations[first] = merged_dur
        for r in reversed(selected[1:]):
            del self._chapter_durations[r]
            del self._book.chapters[r]
            # book.files is intentionally left intact — all audio still encodes

        self._reindex_chapters()
        self._chapter_table.populate(self._book.chapters)
        self._refresh_chapter_durations_ui()
        self._chapter_table.setCurrentCell(first, ChapterTable.COL_TITLE)

        if len(self._book.files) > 1:
            self._chapters_diverged = True
        self._update_chapter_buttons()
        self._set_status(
            f"{len(self._book.files)} file(s) · {len(self._book.chapters)} chapter(s)."
        )

    def _on_load_error(self, msg: str, generation: int = -1) -> None:
        # H5: ignore errors from a superseded scan (see _sender_generation).
        generation = self._sender_generation(generation)
        if generation != -1 and generation != self._load_generation:
            return
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setVisible(False)
        self._set_status("Error loading folder.")
        self._update_controls()
        # No modal on a closed window: the user abandoned this scan, and a
        # dialog parented to a deletion-pending window is fatal under Qt.
        if not self.isVisible():
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("Load Error")
        # Split message into a short title and the full copyable traceback
        lines = msg.split("\n", 1)
        box.setText(lines[0])
        if len(lines) > 1:
            box.setDetailedText(msg)
        else:
            box.setInformativeText("Press Ctrl+C to copy this error.")
        box.exec()

    def _on_api_prefs(self) -> None:
        from m4bmaker.gui.api_prefs_dialog import ApiPrefsDialog
        dlg = ApiPrefsDialog(self)
        dlg.exec()

    def _on_fetch_metadata_clicked(self) -> None:
        if not self._book:
            return
        from m4bmaker.gui.fetcher_dialog import MetadataFetcherDialog
        dlg = MetadataFetcherDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            meta, chapters, cover = dlg.get_results()
            if meta:
                if meta.title: self._title_edit.setText(meta.title)
                if meta.author: self._author_edit.setText(meta.author)
                if meta.narrator: self._narrator_edit.setText(meta.narrator)
                if meta.genre: self._genre_edit.setText(meta.genre)
            if chapters:
                self._book.chapters = chapters
                self._chapter_table.populate(chapters)
                self._chapter_durations = self._derive_durations(self._book)
                self._refresh_chapter_durations_ui()
                if len(self._book.files) > 1:
                    self._chapters_diverged = True
                self._update_chapter_buttons()
            if cover:
                self._on_cover_changed(cover)
                self._cover_widget.set_cover(cover)

    def _on_cover_changed(self, p: Path) -> None:
        if self._book:
            self._book.cover = p

    def _browse_custom_output(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save M4B As", "", "M4B audiobook (*.m4b)"
        )
        if path:
            if not path.lower().endswith(".m4b"):
                path += ".m4b"
            self._custom_path_edit.setText(path)

    def _on_convert(self) -> None:
        # While a direct convert is running the button is a Cancel control.
        if self._convert_running:
            if self._convert_worker is not None and self._convert_worker.isRunning():
                self._convert_worker.request_cancel()
                self._set_status("Cancelling…")
                self._convert_btn.setEnabled(False)
            return

        if not self._book:
            return

        out = self._computed_output_path()
        if not out:
            QMessageBox.warning(
                self,
                "No Output Path",
                "Please specify a custom output path.",
            )
            return

        if self._is_lossless_copy:
            self._do_save_chapters(dest=out)
            return

        book = self._collect_book_edits()
        # If re-encoding an M4B in place, release the player so Windows file locking doesn't fail os.replace.
        try:
            loaded = self._player._player.source().toLocalFile()
            if loaded and Path(loaded).resolve() == out.resolve():
                self._player.release()
        except Exception:  # noqa: BLE001
            pass

        self._progress_bar.setVisible(True)
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._set_status("Starting…")
        self._convert_btn.setEnabled(False)

        self._convert_worker = ConvertWorker(
            book=book,
            output_path=out,
            bitrate=self._bitrate_combo.currentText(),
            stereo=self._stereo_radio.isChecked(),
            loudnorm=self._loudnorm_check.isChecked(),
            faststart=self._faststart_check.isChecked(),
            sample_rate=self._preflight_sample_rate,
        )
        self._convert_worker.progress.connect(self._on_progress)
        self._convert_worker.result_ready.connect(self._on_convert_finished)
        self._convert_worker.cancelled.connect(self._on_convert_cancelled)
        self._convert_worker.error.connect(self._on_convert_error)
        self._convert_worker.start()
        # Turn the Convert button into a Cancel control while the encode runs.
        self._convert_running = True
        self._convert_btn.setText("Cancel")
        self._convert_btn.setEnabled(True)

    def _do_save_chapters(self, dest: Optional[Path] = None) -> None:
        source = (
            self._book.files[0]
            if (self._book and self._book.files and Path(self._book.files[0]).is_file())
            else self._folder_zone.path()
        )
        if source is None:
            return
        target_dest = dest or self._computed_output_path() or source
        chapters = self._gather_chapters_from_table()
        from m4bmaker.models import BookMetadata

        metadata = BookMetadata(
            title=self._title_edit.text().strip(),
            author=self._author_edit.text().strip(),
            narrator=self._narrator_edit.text().strip(),
            genre=self._genre_edit.text().strip(),
        )
        cover = self._cover_widget.cover_path()
        faststart = self._faststart_check.isChecked()
        self._progress_bar.setVisible(True)
        self._progress_bar.setRange(0, 0)
        self._set_status("Saving M4B (lossless)…")
        self._convert_btn.setEnabled(False)

        # M6: the player may still hold the .m4b being rewritten — release
        # it (stop + clear source) before the worker starts, or the save can
        # fail with a sharing violation on Windows.
        try:
            if Path(target_dest).resolve() == Path(source).resolve():
                self._player.release()
        except Exception:  # noqa: BLE001
            self._player.release()

        self._save_worker = SaveChaptersWorker(
            source=source,
            chapters=chapters,
            total_duration=self._m4b_total_duration,
            dest=target_dest,
            metadata=metadata,
            cover=cover,
            faststart=faststart,
        )
        self._save_worker.result_ready.connect(self._on_save_finished)
        self._save_worker.error.connect(self._on_convert_error)
        self._save_worker.start()

    def _gather_chapters_from_table(self) -> list[Chapter]:
        assert self._book is not None
        from copy import deepcopy

        chapters = deepcopy(self._book.chapters)
        times_ms = self._chapter_table.times_ms()
        for i, (ch, new_title) in enumerate(
            zip(chapters, self._chapter_table.titles())
        ):
            ch.title = new_title
            ms = times_ms[i] if i < len(times_ms) else None
            if ms is not None:
                ch.start_time = ms / 1000.0
        return chapters

    def _on_load_state(self) -> None:
        if self._book is None:
            QMessageBox.warning(self, "No Audio Loaded", "Please load an audio file or folder first before loading a project state.")
            return
            
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Project State",
            "",
            "m4bmaker State (*.json);;All Files (*)",
            "",
        )
        if not path:
            return
            
        from m4bmaker.state import load_state
        meta, chapters, cover, prefs = load_state(Path(path), self._book.files)
        
        self._book.metadata = meta
        if chapters:
            self._book.chapters = chapters
        if cover:
            self._book.cover = cover
        if prefs:
            self._book.prefs = prefs
            
        self._apply_book_to_ui(self._book)
        self._set_status(f"Loaded project state from {Path(path).name}")

    def _on_save_state(self) -> None:
        if self._book is None or not self._folder_zone.path():
            return
        
        # Sync UI to Book
        self._sync_titles_from_table()
        self._sync_times_from_table()
        self._book.metadata.title = self._title_edit.text()
        self._book.metadata.author = self._author_edit.text()
        self._book.metadata.narrator = self._narrator_edit.text()
        self._book.metadata.genre = self._genre_edit.text()
        
        prefs_state = {
            "bitrate": self._bitrate_combo.currentText(),
            "loudnorm": self._loudnorm_check.isChecked(),
            "faststart": self._faststart_check.isChecked(),
            "mono": self._mono_radio.isChecked(),
            "reencode": self._reencode_check.isChecked(),
            "chapters_diverged": self._chapters_diverged,
        }
        
        from m4bmaker.state import save_state
        folder = self._folder_zone.path()
        if not folder.is_dir():
            folder = folder.parent
            
        try:
            saved_file = save_state(self._book, folder, prefs_state)
            self._set_status(f"Project state saved to {saved_file.name}")
        except Exception as e:
            self._set_status(f"Failed to save state: {e}")

    def _on_save_finished(self, dest: object) -> None:
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(100)
        # L4: don't leave the bar sitting at 100% forever — match the error path.
        self._progress_bar.setVisible(False)
        self._set_status(f"Saved — {Path(str(dest)).name}")
        self._update_controls()
        # M6: the save released the player's source; reload it now that the
        # rewrite is complete so playback/seek continues to work.
        self._player.load_paused(Path(str(dest)), 0)
        if not self.isVisible():
            return
        msg = QMessageBox(self)
        msg.setWindowTitle("Saved")
        msg.setIcon(QMessageBox.Icon.Information)
        mins = self._m4b_total_duration / 60
        msg.setText(
            f"Chapter metadata saved\n\n"
            f"{Path(str(dest)).name}\n\n"
            f"{len(self._book.chapters) if self._book else 0} chapter(s)  ·  {mins:.1f} min"
        )
        msg.exec()

    def _on_progress(self, msg: str, fraction: float) -> None:
        self._set_status(msg)
        self._progress_bar.setValue(int(fraction * 100))

    def _on_convert_finished(self, result: PipelineResult) -> None:
        self._convert_running = False
        self._progress_bar.setValue(100)
        self._set_status(f"Done — {result.output_file.name}")
        self._update_controls()
        if not self.isVisible():
            return
        mins = result.duration_seconds / 60
        msg = QMessageBox(self)
        msg.setWindowTitle("Saved")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(
            f"Audiobook saved\n\n"
            f"{result.output_file}\n\n"
            f"{result.chapter_count} chapter(s)  ·  {mins:.1f} min"
        )
        msg.exec()

    def _on_convert_cancelled(self) -> None:
        """ConvertWorker cancellation: hide progress, no error dialog (F18)."""
        self._convert_running = False
        self._progress_bar.setVisible(False)
        self._set_status("Cancelled.")
        self._update_controls()

    def _on_convert_error(self, msg: str) -> None:
        self._convert_running = False
        self._progress_bar.setVisible(False)
        self._set_status("Conversion failed.")
        self._update_controls()
        if not self.isVisible():
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Critical)
        box.setWindowTitle("Conversion Error")
        lines = msg.split("\n", 1)
        box.setText(lines[0])
        if len(lines) > 1:
            box.setDetailedText(msg)
        else:
            box.setInformativeText("Press Ctrl+C to copy this error.")
        box.exec()

    # ── Smart Chapter Alignment ───────────────────────────────────────────────

    def _on_stt_settings(self) -> None:
        """Open the Speech-to-Text configuration dialog."""
        from m4bmaker.gui.stt_dialog import SttSettingsDialog

        dlg = SttSettingsDialog(self)
        dlg.exec()

    def _on_chapter_reverted(self, row: int, old_start_time_s: float) -> None:
        """Handle undo button click in ChapterTable."""
        if self._book is None or row >= len(self._book.chapters):
            return
        self._book.chapters[row].start_time = old_start_time_s

        # If Chapter 1 was reverted back to 0:00:00, and an auto-created Chapter 0 exists,
        # remove Chapter 0 so there isn't a 0-second ghost chapter.
        if (
            row == 1
            and old_start_time_s <= 0.001
            and len(self._book.chapters) > 1
            and self._book.chapters[0].index == 0
        ):
            del self._book.chapters[0]
            self._chapter_table.removeRow(0)
            self._chapter_table.shift_revert_times(-1)
            self._sync_times_from_table()
            self._set_status("Reverted Chapter 1 to 0:00:00 and removed lead-in chapter.")
            return

        self._sync_times_from_table()
        self._set_status(f"Reverted chapter {row + 1} to original timestamp.")

    def _on_smart_align_selected(self) -> None:
        """Align currently selected chapter(s), or current row."""
        if not self._book or not self._book.chapters:
            return
        selected = sorted(
            {idx.row() for idx in self._chapter_table.selectionModel().selectedRows()}
        )
        if not selected:
            row = self._chapter_table.currentRow()
            selected = [row] if row >= 0 else [0]
        self._start_smart_align(selected)

    def _on_smart_align_all(self) -> None:
        """Align all chapters in the book."""
        if not self._book or not self._book.chapters:
            return
        self._start_smart_align(list(range(len(self._book.chapters))))

    def _start_smart_align(self, row_indices: list[int]) -> None:
        """Prepare tasks and launch AlignWorker."""
        if getattr(self, "_align_busy", False) or (self._align_worker is not None and self._align_worker.isRunning()):
            self._set_status("Smart alignment is already in progress...")
            return

        from m4bmaker.stt.models import (
            DEFAULT_MODEL,
            is_model_downloaded,
        )

        model_name = str(_prefs_get("stt_model") or DEFAULT_MODEL)
        if not is_model_downloaded(model_name):
            reply = QMessageBox.question(
                self,
                "Model Not Downloaded",
                f"The STT model '{model_name}' has not been downloaded yet.\n\n"
                "Would you like to open Smart Alignment Settings now to download it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._on_stt_settings()
            return

        self._align_busy = True
        self._smart_align_btn.setEnabled(False)
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setVisible(True)
        self._set_status(f"Starting alignment with {model_name}...")
        from PySide6.QtWidgets import QApplication

        QApplication.processEvents()

        self._sync_titles_from_table()
        self._sync_times_from_table()

        tasks = []
        for r in row_indices:
            if r >= len(self._book.chapters):
                continue
            ch = self._book.chapters[r]
            # Chapter 0 is anchored to 0:00:00 as the lead-in chapter; skip aligning it
            if ch.index == 0 and ch.start_time == 0.0:
                continue
            src_file, _, file_dur = self._global_time_to_file_and_offset(
                ch.start_time, ch=ch
            )
            if src_file is None or not Path(src_file).is_file():
                continue

            tasks.append({
                "row": r,
                "index": ch.index,
                "title": ch.title,
                "file": Path(src_file),
                "estimated_s": ch.start_time,
                "file_dur": file_dur,
                "custom_cue": self._chapter_table.get_custom_cue(r),
            })

        if not tasks:
            self._align_busy = False
            self._progress_bar.setVisible(False)
            self._update_chapter_buttons()
            self._set_status("No valid audio files found for alignment.")
            return

        search_win_min = _prefs_get("stt_window_min")
        if search_win_min is not None:
            search_win = float(search_win_min) * 60.0
        else:
            search_win = float(_prefs_get("stt_search_window_s") or 180.0)

        snap_silence = bool(
            _prefs_get("stt_silence_snap")
            if _prefs_get("stt_silence_snap") is not None
            else (_prefs_get("stt_snap_silence") if _prefs_get("stt_snap_silence") is not None else True)
        )
        silence_thresh = float(_prefs_get("stt_noise_db") or _prefs_get("stt_silence_thresh_db") or -35.0)
        silence_min_dur = float(_prefs_get("stt_min_silence_s") or _prefs_get("stt_silence_min_dur_s") or 0.3)

        self._set_status(f"Aligning {len(tasks)} chapter(s) with {model_name}...")

        custom_kw_str = str(_prefs_get("stt_heading_keywords") or "")
        custom_keywords = [k.strip() for k in custom_kw_str.split(",") if k.strip()] if custom_kw_str else None
        prompt_biasing = bool(
            _prefs_get("stt_prompt_biasing") if _prefs_get("stt_prompt_biasing") is not None else True
        )
        stt_lang = str(_prefs_get("stt_language") or "auto")

        self._align_worker = AlignWorker(
            tasks=tasks,
            model_name=model_name,
            search_window_s=search_win,
            snap_silence=snap_silence,
            silence_thresh_db=silence_thresh,
            silence_min_dur_s=silence_min_dur,
            custom_keywords=custom_keywords,
            use_prompt_biasing=prompt_biasing,
            language=stt_lang,
        )
        self._align_worker.progress.connect(self._on_progress)
        self._align_worker.chapter_aligned.connect(self._on_chapter_aligned)
        self._align_worker.result_ready.connect(self._on_align_all_finished)
        self._align_worker.cancelled.connect(self._on_align_cancelled)
        self._align_worker.error.connect(self._on_align_error)
        self._align_worker.finished.connect(self._on_align_worker_finished)
        self._align_worker.start()

    def _on_align_worker_finished(self) -> None:
        """Safely clean up AlignWorker after its thread has completely terminated."""
        self._align_busy = False
        self._progress_bar.setVisible(False)
        self._update_chapter_buttons()
        if self._align_worker is not None:
            self._align_worker.deleteLater()
            self._align_worker = None

    def _on_chapter_aligned(self, result: object) -> None:
        """Handle individual chapter alignment result."""
        from m4bmaker.stt.aligner import AlignmentResult

        if not isinstance(result, AlignmentResult) or not result.success:
            return

        row = result.row if result.row is not None else (result.chapter_index - 1)
        if self._book and 0 <= row < len(self._book.chapters):
            old_time = self._book.chapters[row].start_time
            self._book.chapters[row].start_time = result.aligned_time_s
            self._chapter_table.mark_chapter_aligned(row, result.aligned_time_s, old_time)
            self._sync_times_from_table()

    def _on_align_all_finished(self, results: list) -> None:
        succ = sum(1 for r in results if getattr(r, "success", False))
        total = len(results)
        if succ == 0 and total > 0:
            first_err = getattr(results[0], "error_message", "Speech match not found")
            self._set_status(f"Alignment completed: 0/{total} aligned ({first_err}).")
        else:
            self._set_status(f"Smart Alignment complete: {succ}/{total} chapter(s) aligned.")

        # Check if pre-chapter (e.g. Chapter 0) should be created for lead-in audio
        self._check_and_create_pre_chapter()

    def _check_and_create_pre_chapter(self) -> None:
        """If Chapter 1 starts after threshold with no chapter before it, create Chapter 0 at 00:00:00."""
        auto_pre = _prefs_get("stt_auto_pre_chapter")
        if auto_pre is None:
            auto_pre = True
        if not auto_pre:
            return

        if not self._book or not self._book.chapters:
            return

        threshold_s = float(_prefs_get("stt_pre_chapter_threshold_s") or 3.0)
        pre_title = str(_prefs_get("stt_pre_chapter_title") or "Chapter 0").strip()
        if not pre_title:
            pre_title = "Chapter 0"

        first_ch = self._book.chapters[0]
        # Only create if the first chapter starts at or after threshold
        if first_ch.start_time < threshold_s:
            return

        from m4bmaker.models import Chapter
        from m4bmaker.gui.widgets import _ms_to_display

        lead_duration = first_ch.start_time
        pre_ch = Chapter(
            index=0,
            start_time=0.0,
            title=pre_title,
            source_file=first_ch.source_file,
        )
        self._book.chapters.insert(0, pre_ch)

        # Update table and shift existing undo buttons
        self._chapter_table.prepend_pre_chapter(pre_title, ch_index=0)
        self._sync_times_from_table()
        time_str = _ms_to_display(int(lead_duration * 1000))
        self._set_status(
            f"Created '{pre_title}' (0:00:00 \u2013 {time_str}) before Chapter 1."
        )

    def _on_align_cancelled(self) -> None:
        self._align_busy = False
        self._progress_bar.setVisible(False)
        self._update_chapter_buttons()
        self._set_status("Smart Alignment cancelled.")

    def _on_align_error(self, err: str) -> None:
        self._align_busy = False
        self._progress_bar.setVisible(False)
        self._update_chapter_buttons()
        self._set_status("Smart Alignment error.")
        if self.isVisible():
            QMessageBox.critical(self, "Smart Alignment Error", err)

    def _warmup_stt_model_background(self) -> None:
        """Silently preload the active STT model in the background so alignment starts instantly."""
        from m4bmaker.gui.worker import ModelWarmupWorker
        from m4bmaker.stt.models import DEFAULT_MODEL, is_model_downloaded

        model_name = str(_prefs_get("stt_model") or DEFAULT_MODEL)
        if is_model_downloaded(model_name):
            if getattr(self, "_warmup_worker", None) is not None and self._warmup_worker.isRunning():
                return
            self._warmup_worker = ModelWarmupWorker(model_name)
            self._warmup_worker.finished.connect(lambda: setattr(self, "_warmup_worker", None))
            self._warmup_worker.start()

    def _on_view_log(self) -> None:
        """Open the active log file in the default text viewer."""
        from m4bmaker.logging_config import get_log_file_path

        log_file = get_log_file_path()
        if log_file.is_file():
            try:
                import os

                os.startfile(log_file)
            except Exception as exc:
                QMessageBox.warning(self, "Logs", f"Could not open log file:\n{exc}")
        else:
            QMessageBox.information(
                self, "Logs", f"No log file has been created yet at:\n{log_file}"
            )

    def _on_open_logs_dir(self) -> None:
        """Open the folder containing application logs in File Explorer."""
        from m4bmaker.logging_config import get_log_file_path

        log_dir = get_log_file_path().parent
        log_dir.mkdir(parents=True, exist_ok=True)
        try:
            import os

            os.startfile(log_dir)
        except Exception as exc:
            QMessageBox.warning(self, "Logs", f"Could not open logs folder:\n{exc}")

