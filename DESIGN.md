---
name: m4Bookmaker
description: Spoken-word audiobook desktop studio anchored by a persistent spruce book spine and crisp alabaster workspace.
colors:
  spruce-spine: "#0F3D3E"
  spruce-spine-dark: "#0A2425"
  brass-accent: "#C27D1A"
  brass-accent-dark: "#D6922B"
  alabaster-ground: "#F7F9F8"
  night-ground: "#12191A"
  pure-surface: "#FFFFFF"
  dark-surface: "#182223"
  ink-primary: "#152324"
  ink-light: "#E6EEED"
  ink-secondary: "#445B5D"
  hairline-rule: "#D6E0DD"
  hairline-rule-dark: "#273738"
  ok-mint: "#6EE7B7"
  warn-amber: "#FCD34D"
  err-crimson: "#991B1B"
typography:
  ui-title:
    fontFamily: "Segoe UI, SF Pro Text, Inter, sans-serif"
    fontSize: "16px"
    fontWeight: 700
    letterSpacing: "-0.01em"
  ui-body:
    fontFamily: "Segoe UI, SF Pro Text, Inter, sans-serif"
    fontSize: "13px"
    fontWeight: 400
  ui-label:
    fontFamily: "Segoe UI, SF Pro Text, Inter, sans-serif"
    fontSize: "11px"
    fontWeight: 700
    letterSpacing: "0.05em"
  timecode-mono:
    fontFamily: "Consolas, SF Mono, JetBrains Mono, monospace"
    fontSize: "12px"
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  pill: "10px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
components:
  button-primary:
    backgroundColor: "{colors.brass-accent}"
    textColor: "{colors.pure-surface}"
    rounded: "{rounded.md}"
    padding: "8px 22px"
  button-primary-hover:
    backgroundColor: "#AA6C14"
  book-spine:
    backgroundColor: "{colors.spruce-spine}"
    textColor: "#F4F8F8"
    width: "336px"
---

# Design System: m4Bookmaker ("Spruce & Brass")

## Overview

**Creative North Star: "The Spoken-Word Library Clamshell & Spine"**

m4Bookmaker treats audiobook mastering—both assembling raw track folders and repairing existing `.m4b` files—as one calm, tactile desktop workshop. A deep dyed-buckram **spruce spine** stays anchored on the left to hold source files, cover art, book identity tags, and live preflight health, while a crisp **alabaster (or night-buckram dark) workspace** opens on the right for chapter scrubbing, alignment, encoding, and batch queueing.

This visual world deliberately replaces both the incumbent warm-cream/terracotta paper look and generic dark-gray DAW media converters. Surfaces rely on crisp 1px hairlines, tonal separation, and zero nested tabs.

**Key Characteristics:**
- Asymmetric two-column desktop split (`336px` fixed spruce spine + flexible workspace)
- Single-level horizontal workspace tabs (`Chapters`, `Encoding / Output`, `Analysis`) with corner quick utilities
- Proportional inline chapter duration bars (`_DurationDelegate`) revealing anomalously short clips on scan
- Strictly vector `QPainter` / monochrome SVG iconography (`icons.py`) with zero color-emoji codepoints

## Colors

Restrained dual-theme palette pairing a committed spruce spine with matte alabaster/night surfaces and one stamped brass primary action accent (`LIGHT_TOKENS` and `DARK_TOKENS` in `m4bmaker/gui/styles.py`).

### Primary & Structural Roles
- **Spruce Buckram** (`#0F3D3E` light / `#0A2425` dark): Left `QFrame#bookSpine` ground, unifying source inputs and metadata.
- **Stamped Brass** (`#C27D1A` light / `#D6922B` dark): Reserved exclusively for primary export/save/start actions (`#convertBtn`, `#primaryActionBtn`), active playback scrubber fill, active tab underline, and input focus borders.
- **Alabaster / Night Ground** (`#F7F9F8` light / `#12191A` dark) & **Card Surface** (`#FFFFFF` light / `#182223` dark): Clean working panes and `#settingsCard` panels.
- **Semantic Status**: Clean preflight mint (`#6EE7B7` inside dark `#healthCard`, `#047857` on light), warning amber (`#FCD34D` / `#92400E`), and error crimson (`#FCA5A5` / `#991B1B`).

**The Single-Spine Contrast Rule.** Because `#bookSpine` remains dark spruce in both Light and Dark themes, every text and status indicator inside `#healthCard` uses bright legible ink tokens (`#F4F8F8`, `#A9CECC`, `#6EE7B7`, `#FCD34D`).

## Typography

**UI Sans / CJK Stack:** Platform native sans (`Segoe UI`, `SF Pro Text`, `Inter`, system CJK fallback) for full legibility across English and Japanese/CJK book titles and chapter lists.  
**Timecode Mono:** `Consolas, SF Mono, JetBrains Mono, monospace` for chapter timestamps, runtime totals, and player readouts.

### Hierarchy
- **Spine Brand & Empty Title** (700, `16px–18px`, tight tracking `-0.01em`)
- **Section Title** (`#sectionTitle`, 700, `13px`)
- **Body & Table Cells** (400, `13px`)
- **Uppercase Spine Labels & Table Headers** (700, `11px`, `letter-spacing: 0.04–0.06em`)

## Layout

- **Minimum Desktop Footprint**: `980 × 680` px (default launch `1180 × 780` px).
- **Left Spine (`QFrame#bookSpine`)**: Fixed `336px` width, `18px` padding, `12px` vertical rhythm. Houses compact two-row `FolderDropZone(compact=True)`, compact `CoverWidget(cover_size=92)`, 4 metadata inputs, `Fetch Online Metadata…`, and pinned `#healthCard`.
- **Right Workspace (`#workspacePane`)**: Flat `QTabWidget#workspaceTabs` (`setUsesScrollButtons(False)`) with top-right utility corner (`Queue`, `Alignment Settings`, Light/Dark toggle), `#chapterToolbar`, full-height `ChapterTable`, docked `AudioPlayerWidget` (`#playerDeck`), and `#actionFooter`.

## Elevation & Depth

**Flat Hairline Layering.** Surfaces avoid blurry drop shadows and floating `QGroupBox` title cutouts. Hierarchy is declared once via `1px` crisp borders (`#D6E0DD` light / `#273738` dark) and tonal background stepping (`surface` over `ground`).

## Shapes

- **Cards & Tables (`#settingsCard`, `#healthCard`, `#queueHeader`, `#emptyWorkspace`, `QTableWidget`)**: `8px` border radius.
- **Inputs & Standard Buttons**: `6px` border radius.
- **Badges & Transport Deck Buttons**: `10px` radius for `#modeBadge` pills; circular `17px` / `20px` radius for `#playerDeck` transport buttons.

## Components

- **Buttons**: Primary `#convertBtn` / `#primaryActionBtn` (`#C27D1A` / `#D6922B`, bold `13px`), secondary crisp bordered buttons (`#FFFFFF` / `#182223`, `12px`), tinted `#smartAlignBtn`, and semantic `#dangerBtn`.
- **ChapterTable (`widgets.py`)**: 5-column table (`COL_NUM=0`, `COL_TIME=1`, `COL_TITLE=2`, `COL_DURATION=3`, `COL_UNDO=4`) with `_DurationDelegate` rendering formatted lengths and proportional fill bars (short `<15s` clips flagged in amber) plus amber timestamps for modified rows.
- **AudioPlayerWidget (`player.py`)**: Single-row `#playerDeck` uniting chapter prev/next, `-15s`, circular Play/Pause, `+15s`, active chapter readout, accent scrubber slider, and monospace `time / duration` readout.
- **Dialogs & Batch Queue**: `QueueWindow`, `SttSettingsDialog`, `MetadataFetcherDialog`, `ApiPrefsDialog`, `FindReplaceDialog`, and `About` share `#settingsCard` panels, `#primaryActionBtn` commits, and `get_theme_tokens()` colors.

## Do's and Don'ts

- **Do** read every GUI color from `LIGHT_TOKENS` / `DARK_TOKENS` via `get_theme_tokens(dark)` in `m4bmaker/gui/styles.py`.
- **Do** paint icons through `QPainter` or monochrome SVG via `icons.py` (`test_icons.py` forbids emoji codepoints due to macOS SIGBUS).
- **Do** escape literal ampersands (`&&`) or avoid raw `&` in Qt button/tab labels so Qt doesn't swallow `&` as a mnemonic.
- **Don't** introduce nested `QTabWidget` hierarchies or floating `QGroupBox` cutouts in new panels.
- **Don't** style generic descendant `QWidget { background: transparent; }` inside `#settingsCard` / `#emptyWorkspace` (use `#transparentRow` explicitly so primary buttons keep their fills).
