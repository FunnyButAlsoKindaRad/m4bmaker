---
version: 1
slug: "m4bmaker-gui-window-py"
primary_target: "m4bmaker/gui/window.py"
related_targets: ["m4bmaker/gui/widgets.py","m4bmaker/gui/player.py","m4bmaker/gui/styles.py","m4bmaker/gui/queue_window.py","m4bmaker/gui/stt_dialog.py","m4bmaker/gui/fetcher_dialog.py","m4bmaker/gui/api_prefs_dialog.py"]
---

# Surface Brief: m4Bookmaker Desktop Studio

- **Mode:** operate
- **Scope:** Whole-app desktop GUI overhaul (`MainWindow`, `QueueWindow`, `AudioPlayerWidget`, `ChapterTable`, `CoverWidget`, `FolderDropZone`, `SttSettingsDialog`, `MetadataFetcherDialog`, `ApiPrefsDialog`, `FindReplaceDialog`, and `About`)
- **Audience & Job:** General audiobook creators and listeners on Windows/macOS/Linux converting audio folders or editing existing `.m4b` files, inspecting source health, previewing chapter boundaries by ear, and queueing batch exports.
- **Hard Constraints:** Python 3.11+ / PySide6 (`Qt 6`), dual Light + Dark themes, vector/QPainter icons only (zero color emojis per `test_icons.py`), full CJK/Latin legibility, and preservation of all worker/queue/undo behaviors.

## Direction contract

- **THESIS:** Turns audiobook creation and `.m4b` repair from stacked generic boxes into a calm spoken-word library workshop anchored by a persistent deep spruce book spine and an open alabaster workspace, refusing both the incumbent warm-cream terracotta rut and generic dark-gray DAW converter shells.
- **OWN-WORLD:** Library-buckram spruce-teal navigation/metadata spine (`#0F3D3E` light / `#0A2425` dark), matte alabaster working ground (`#F7F9F8` light / `#131A1B` dark), crisp hairline borders (`#D6E0DD` / `#263536`), tabular timestamps, proportional duration strips, and stamped warm-brass primary action focus (`#C27D1A` / `#D6922B`).
- **STORY:** Drop a folder or `.m4b` into the left spine, immediately confirm cover art, metadata, and preflight health at a glance, work directly in the open Chapters/Encoding/Analysis canvas with synchronized audio scrubbing, and trigger or queue Lossless Save vs. Re-encode cleanly from the docked bottom bar.
- **FIRST VIEWPORT:** Asymmetric two-column desktop split (`~330px` fixed spruce Book & Source spine on the left; flexible main workspace on the right with flat top view pills replacing nested tabs, chapter table with inline proportional duration bars and persistent state badges, docked bottom audio deck, and unified Export/Queue footer).
- **FORM:** Spruce & Brass (Candidate 3 of 7 grounded directions, seed:0363020804b6131c)
- **FINISH:** "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"
