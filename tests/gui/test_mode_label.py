"""Unified workspace tabs and live Source badge labelling."""

from __future__ import annotations

from pathlib import Path

import pytest

from m4bmaker.gui.window import _MODE_TAB_INDEX, MainWindow
from m4bmaker.models import Book, BookMetadata, Chapter


@pytest.fixture
def window(qapp):
    w = MainWindow()
    yield w
    w.close()


def _fake_book(files: list[Path]) -> Book:
    return Book(
        files=files,
        chapters=[Chapter(index=1, start_time=0.0, title="Ch 1", source_file=files[0])],
        metadata=BookMetadata(title="Test"),
        total_duration=60.0,
    )


def test_starts_in_ready_state(window):
    assert window._mode_badge.text() == "Ready"
    assert window._tabs.tabText(_MODE_TAB_INDEX) == "Chapters"


def test_m4b_defaults_to_lossless_and_keeps_static_tab_label(window, tmp_path):
    m4b = tmp_path / "book.m4b"
    m4b.write_bytes(b"\x00")
    window._apply_book_to_ui(_fake_book([m4b]))
    assert window._mode_badge.text() == "M4B · Lossless"
    assert window._tabs.tabText(_MODE_TAB_INDEX) == "Chapters"


def test_m4b_reencode_toggle_updates_badge(window, tmp_path):
    m4b = tmp_path / "book.m4b"
    m4b.write_bytes(b"\x00")
    window._apply_book_to_ui(_fake_book([m4b]))
    window._reencode_check.setChecked(True)
    assert window._mode_badge.text() == "M4B · Re-encode"
    window._reencode_check.setChecked(False)
    assert window._mode_badge.text() == "M4B · Lossless"


def test_multi_file_folder_shows_folder_encode_badge(window, tmp_path):
    f1 = tmp_path / "01.mp3"
    f2 = tmp_path / "02.mp3"
    f1.write_bytes(b"\x00")
    f2.write_bytes(b"\x00")
    window._apply_book_to_ui(_fake_book([f1, f2]))
    assert window._mode_badge.text() == "Folder · Encode"
    assert window._tabs.tabText(_MODE_TAB_INDEX) == "Chapters"


def test_clearing_the_folder_returns_to_ready(window, tmp_path):
    m4b = tmp_path / "book.m4b"
    m4b.write_bytes(b"\x00")
    window._apply_book_to_ui(_fake_book([m4b]))
    window._on_folder_cleared()
    assert window._mode_badge.text() == "Ready"
    assert window._tabs.tabText(_MODE_TAB_INDEX) == "Chapters"


def test_mode_tab_index_points_at_chapters_workspace_tab(window):
    """Tab order stays consistent: Chapters, Encoding / Output, Analysis."""
    assert window._tabs.tabText(_MODE_TAB_INDEX) == "Chapters"
    assert window._tabs.tabText(1) == "Encoding / Output"
    assert window._tabs.tabText(2) == "Analysis"
