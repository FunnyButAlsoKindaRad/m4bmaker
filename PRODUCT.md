# Product

<!-- impeccable:product-schema 1 -->

## Platform

adaptive

## Users

General audiobook creators and listeners on desktop (Windows and macOS, plus Linux via Python) organizing multi-file audio folders or fixing existing `.m4b` audiobooks. Secondary use includes multilingual and long-form chapter alignment workflows (including Japanese and English Whisper alignment) and sequential batch conversion.

## Product Purpose

**m4Bookmaker** (`m4bmaker`) converts folders of audio files or single audio tracks into chaptered, tagged `.m4b` audiobooks, and lets users inspect, repair, edit, split, and re-export existing `.m4b` files without leaving one unified project workflow.

Success means a user can drop in audio or an `.m4b`, verify metadata, cover art, chapters, and audio health at a glance, preview boundaries by ear, align/edit chapters, and export or queue cleanly without fighting hidden modes or scattered controls.

## Positioning

Local-first, unified audiobook workshop that handles both building `.m4b` files from raw audio folders and losslessly editing/repairing existing `.m4b` chapters, combined with built-in preflight repair, online metadata fetching (Audnexus/Audible, Google Books, iTunes), and offline Whisper-powered Smart Chapter Alignment—while staying 100% local for audio processing with a matching CLI (`m4bmaker`).

## Operating Context

Desktop usage (Windows, macOS, Linux) in a unified `PySide6` (`QMainWindow`) project window alongside secondary dialogs and a batch queue window:
- **Source & Metadata**: Drag-and-drop or browse for a folder of mixed audio (`mp3`, `m4a`, `aac`, `flac`, `wav`, `ogg`) or a single audio / `.m4b` file; cover art management (`CoverWidget`, auto-detection, online fetch, drag-drop); Title, Author, Narrator, Year, Genre metadata; and persistence via `.m4bmaker` state files.
- **Audio Analysis & Encoding/Output**: Source audio preflight analysis, bitrate/stereo/faststart settings, lossless M4B chapter/metadata rewrite vs. full re-encode toggle, and output placement rules (`Nested`, `Flat`, `Custom`, `Overwrite original file`).
- **Chapter Editing & Preview**: Inline chapter table with timestamps, offsets, merge/add/remove, find & replace, undo/redo (`QUndoStack`), embedded `AudioPlayerWidget` (`QMediaPlayer`) for boundary scrubbing, `Split into Chapters`, and offline `faster-whisper` Smart Chapter Alignment (`AlignWorker`, `SttSettingsDialog`).
- **Batch Queue & Utilities**: Sequential `QueueWindow` supporting both `ENCODE` and `LOSSLESS_SAVE` jobs, `MetadataFetcherDialog`, `ApiPrefsDialog`, `UpdateChecker`, and `IconTweakerDialog`.

## Capabilities and Constraints

- **Framework & Toolkit**: Python 3.11+, `PySide6` (`Qt 6`), styled via Qt Style Sheets (`QSS` in `m4bmaker/gui/styles.py`) and custom `QPainter` / `QSvgRenderer` runtime icons (`icons.py`, `svg_icons.py`). Not a web browser DOM or mobile UIKit/Compose app—desktop Qt widget architecture applies throughout.
- **Audio & Processing**: Bundled `ffmpeg` (Windows/macOS installers), `mutagen`, `natsort`, `faster-whisper`.
- **Whole-App Overhaul Scope**: Redesign covers `MainWindow`, `QueueWindow`, `AudioPlayerWidget`, and all secondary dialogs (`SttSettingsDialog`, `MetadataFetcherDialog`, `ApiPrefsDialog`, `FindReplaceDialog`, etc.) with freedom to reorganize tabs, panels, and navigation as long as all existing features, keyboard shortcuts, undo/redo, state saving, and worker behaviors remain intact.
- **Theme Requirement**: Light and Dark themes must both remain supported and toggleable.
- **Iconography Safety Constraint (macOS SIGBUS)**: Colour-emoji codepoints are strictly prohibited anywhere in `m4bmaker/gui` (`tests/gui/test_icons.py` enforces this); all icons must be drawn via runtime vector primitives or monochrome SVG paths.
- **Visual Identity**: Undecided (pending visual world selection in the UI redesign plan).

## Brand Commitments

- **Product Name**: **m4Bookmaker** (`m4bmaker` CLI/package).
- **Existing App Icon / Mark**: Existing brand mark referenced in README (`m4Bookmaker`) and SVG icon pipeline (`svg_icons.py`, `icons.py`); maintain clear, crisp vector iconography without emoji glyphs.

## Evidence on Hand

- Live PySide6 codebase in `e:\Gemini\m4b-converter\m4bmaker\m4bmaker\gui\` (`window.py`, `widgets.py`, `player.py`, `styles.py`, `queue_window.py`, `stt_dialog.py`, `fetcher_dialog.py`, `api_prefs_dialog.py`, `icons.py`, `svg_icons.py`, `tweaker.py`).
- Comprehensive unit and offscreen GUI test suite in `m4bmaker/tests/` (`tests/gui/`).
- No live hosted telemetry or external user analytics exist (privacy-preserving local-only processing; only outbound request is GitHub Releases version check).

## Product Principles

1. **Task clarity over nested chrome**: Users should immediately see source state, key metadata, audio preview, and export action without hunting through nested tabs.
2. **One unified workshop**: Folder encoding, single-file splitting, and lossless `.m4b` editing share consistent controls, terminology, and direct status feedback.
3. **Calm precision at high density**: Chapter lists, timestamps, encoding options, and alignment settings carry dense technical details that must stay readable and scannable at desktop scale.
4. **Local-first reliability**: Long-running conversions, batch queues, audio scrubbing, and preflight checks communicate real state cleanly without blocking workflow momentum.

## Accessibility & Inclusion

- Desktop keyboard navigation, full undo/redo support on chapter edits, high-contrast legibility in both Light and Dark themes, and clear multi-language support (including CJK / Japanese chapter titles in tables and inputs).
