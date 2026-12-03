---
name: Folder Intelligence
description: A contact sheet for your Mac's files; circle the keeper in grease pencil.
colors:
  paper: "#F4F1EA"
  paper-dark: "#161615"
  ink: "#1B1B1A"
  ink-dark: "#ECE7DA"
  muted: "#5E5C57"
  muted-dark: "#A39E91"
  hairline: "#E0DACC"
  hairline-dark: "#2C2B28"
  hover: "#EAE5D8"
  hover-dark: "#21201D"
  key-cap: "#E6E0D2"
  key-cap-dark: "#2A2926"
  grease: "#D7263D"
  grease-dark: "#F0485C"
  frame-number: "#6E6A62"
  frame-number-dark: "#8E8A80"
  edge: "#141414"
  edge-dark: "#0B0B0A"
  edge-text: "#CFCABD"
  edge-text-dark: "#B9B3A5"
  sprocket: "#34332F"
  sprocket-dark: "#2A2926"
  print: "#FFFFFF"
  print-dark: "#F2EEE4"
typography:
  display:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "24px"
    fontWeight: 400
  title:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "14px"
    fontWeight: 600
  body:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: "1.3"
  body-sm:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "12px"
    fontWeight: 400
  hint:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "11.5px"
    fontWeight: 400
  edge-label:
    fontFamily: "SF Mono, ui-monospace, monospace"
    fontSize: "10px"
    fontWeight: 600
    letterSpacing: "0.8px"
  frame-number:
    fontFamily: "SF Mono, ui-monospace, monospace"
    fontSize: "11px"
    fontWeight: 600
  facts:
    fontFamily: "SF Mono, ui-monospace, monospace"
    fontSize: "11.5px"
    fontWeight: 400
  key-cap:
    fontFamily: "SF Mono, ui-monospace, monospace"
    fontSize: "10.5px"
    fontWeight: 600
rounded:
  sprocket: "1.2px"
  key-cap: "4px"
  row: "10px"
  panel: "18px"
spacing:
  xs: "6px"
  sm: "12px"
  md: "16px"
  gutter: "20px"
components:
  panel:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.panel}"
    width: "728px"
  search-field:
    textColor: "{colors.ink}"
    typography: "{typography.display}"
    padding: "16px 20px"
  film-edge:
    backgroundColor: "{colors.edge}"
    textColor: "{colors.edge-text}"
    typography: "{typography.edge-label}"
    padding: "5px 20px"
  frame-row:
    textColor: "{colors.ink}"
    typography: "{typography.title}"
    height: "64px"
    padding: "6px 22px 6px 14px"
  frame-row-hover:
    backgroundColor: "{colors.hover}"
    rounded: "{rounded.row}"
  frame-number-selected:
    textColor: "{colors.grease}"
    typography: "{typography.frame-number}"
  key-cap:
    backgroundColor: "{colors.key-cap}"
    textColor: "{colors.ink}"
    typography: "{typography.key-cap}"
    rounded: "{rounded.key-cap}"
    padding: "1px 5px"
  hint-bar:
    textColor: "{colors.muted}"
    typography: "{typography.hint}"
    padding: "9px 20px"
  progress-bar:
    backgroundColor: "{colors.hairline}"
    height: "3px"
---

# Design System: Folder Intelligence

## Overview

**Creative North Star: "Provino a contatto"**

Every search is a contact sheet. The floating panel is a sheet of photographic paper; the results are numbered frames with real prints of the files; a thin film-rebate band carries the count and the engine's state; and the one you will open is circled by hand in red grease pencil. It replaces the grey list with a blue highlight bar.

The world is narrow on purpose. It owns the search panel only: paper ground, ink type, the edge band, the frame numbers and the red loop. Everything else (buttons, menus, the Settings form, the menu bar menu) is stock macOS, so the app behaves like Spotlight and Finder. Density is that of a launcher: one 728px sheet, 64px frames, no chrome beyond a hairline.

**Key Characteristics:**
- Warm paper and ink in both appearances; film negative darks, not cool system greys.
- One accent, grease red, reserved for the chosen frame, its number and the text caret.
- Monospaced frame numbers (01A, 02A…) that are functional: ⌘1–⌘9 open that frame.
- Real system thumbnails printed on white with a 2px border.
- Native controls everywhere outside the sheet.

## Colors

Photographic paper and ink, a near-black film band, and a single red china marker. Every token is a light/dark pair resolved by the system appearance; the `-dark` key is the same role on developed film.

### Primary
- **Grease Pencil Red** (`grease`): the hand-drawn loop around the selected frame, that frame's number, and the field's caret tint. Nothing else.

### Neutral
- **Photographic Paper** (`paper`): the panel ground. Dark: developed-film black.
- **Ink** (`ink`): file names, the query, answers, key-cap glyphs, the filled part of progress bars, and the tint of the prominent confirm button.
- **Faded Ink** (`muted`): folder lines, dates and sizes, hints, status and progress messages, the search glyph.
- **Frame Number Grey** (`frame-number`): unselected frame numbers and the suggestion arrow.
- **Paper Hairline** (`hairline`): the panel's 1px border, the rule above the hint bar, the empty track of a progress bar.
- **Handled Paper** (`hover`): the hover wash behind a frame or a suggestion.
- **Key Cap** (`key-cap`): the small chip behind each key in the hint bar.
- **Film Rebate** (`edge`), **Edge Print** (`edge-text`), **Sprocket** (`sprocket`): the film band and its stamped text and holes.
- **Print White** (`print`): the border behind a thumbnail. Dark: a warm off-white.

### Named Rules
**The One Loop Rule.** Grease red marks exactly one thing at a time: the frame ↵ will open. It never fills a surface, never tints a button, never marks status.

**The Warm Dark Rule.** Dark mode is developed film (`paper-dark`), warm and near-black, never the system's cool grey materials.

## Typography

**Display / Body Font:** SF Pro (system)
**Label/Mono Font:** SF Mono (system monospaced)

**Character:** The system sans for everything the person reads; SF Mono for everything printed by the film or measured: frame numbers, edge stamps, dates, sizes, key caps.

### Hierarchy
- **Display** (400, 24px): the query field only.
- **Title** (600, 14px): file names, and the confirmation question.
- **Body** (400, 14px, +2pt line spacing): the assistant's answer and suggestions. Long answers (over 7 lines or 600 characters) scroll in a 150px box.
- **Body small** (400, 12–13.5px): folder line (12), progress message (13), status and "no frames" line (13.5).
- **Hint** (400, 11.5px): the hint bar labels.
- **Edge label** (SF Mono 600, 10px, 0.8 tracking, uppercase): the film band only.
- **Frame number** (SF Mono 600, 11px, format `%02dA`), **Facts** (SF Mono 400, 11.5px, right-aligned), **Key cap** (SF Mono 600, 10.5px).

### Named Rules
**The Film Prints in Mono Rule.** Anything the film or the engine stamps (numbers, counts, sizes, dates, keys) is SF Mono; anything a person wrote or reads as prose is SF Pro.

**The Uppercase Lives on the Edge Rule.** Tracked uppercase exists only inside the film band, where it imitates rebate printing. Nowhere else in the panel.

## Layout

A single column sheet, 728px wide inside a 776×660 transparent window (24px margin for the shadow), anchored at the top. Top to bottom: search field (16px vertical, 20px horizontal), film band, optional answer block (14px top, 10px bottom), frames or suggestions, hint bar (9px vertical, 1px hairline above). The common horizontal gutter is 20px.

Frames are fixed at 64px; the list grows with the results up to 400px, then scrolls and follows the selection. Inside a row: frame number column (32px, right-aligned), 12px gap, 40×48 print, the name/folder stack (2px apart), flexible space, the facts column. Suggestions align their arrow to the same 32px number column, so the empty sheet and the full sheet share one left edge.

**The Name Once Rule.** A frame says its name once, its folder once, and date and size only as decision aids. A content hint is shown only when no other frame in the list carries the same hint.

## Elevation & Depth

Flat paper floating over the desktop. The panel is the only lifted object (`black 32%`, 26pt blur, 16pt down). Inside the sheet depth is tonal: hover washes and the black film band. The one internal shadow is on thumbnail prints (`black 18%`, 1.5pt blur, 1pt down), just enough to lift a print off the paper.

## Shapes

Continuous (squircle) corners throughout: 18px for the sheet, 10px for frame hover, 4px for key caps, 1.2px for sprocket holes. The film band is a hard-edged full-width strip. The red loop is the only organic shape: an open, slightly uneven ellipse whose end overshoots its start, seeded per frame number so each loop differs, stroked at 2.4pt with round caps and joins, overhanging the row by about 10px left and right.

## Components

### Search Field
- **Style:** plain, borderless TextField on paper; 20pt medium magnifying-glass symbol in `muted`; placeholder "Ask or search your files".
- **Caret:** grease red.
- **Busy:** a plain `stop.circle.fill` button appears at the right while the assistant answers.

### Film Edge
- **Style:** full-width `edge` strip, 5px vertical padding, three 9×6 sprocket holes at each end, edge-label type.
- **Content:** left, the app name and frame count ("Folder Intelligence · 4 frames"); right, real engine state (working job, reading folders, ready/local and encrypted). It carries status, never decoration alone.

### Frame Row (signature)
- **Default:** frame number in `frame-number`, print, name in `ink`, folder (head-truncated) in `muted`, facts in mono `muted`.
- **Hover:** `hover` wash, 10px radius; suppressed when selected.
- **Selected:** number turns `grease`; the grease-pencil loop is drawn with a 0.32s ease-out trim from 0 to 1 (instant under Reduce Motion). No background fill.
- **Interaction:** click selects, double-click opens, drag exports the file, context menu holds file actions, tooltip shows the full path.

### Print (thumbnail)
- **Style:** the system thumbnail fitted into 40×48, 2px `print` border, soft print shadow. Files without a thumbnail show their Finder icon bare, with no border.

### Answer and Confirmation
- **Answer:** body type in `ink`, selectable, inline Markdown only.
- **Progress:** message in `muted`, optional mono count "done / total"; a 3px capsule bar (`hairline` track, `ink` fill) appears only when the total is known, animating 0.2s ease-out. Without a known total, a small native spinner.
- **Confirm:** native large bordered buttons. The prominent one is tinted `ink` and is what ↵ does; when files would change, it is No, and Yes carries the native destructive role.

### Hint Bar
- **Style:** hint type in `muted`, 18px between hints; each key in a `key-cap` chip. Shows only the keys that work now; Close (esc) sits at the far right.

### Suggestion List
- **Style:** four example questions as plain buttons, 14px `ink`, 8×10 padding, hover wash; a 12px muted note below explains dropping a photo or folder.

### Native Surfaces
- **Menu bar menu and Settings:** stock SwiftUI. Settings is a grouped Form, 500px wide, sections for shortcut/login and Engine; captions in `.callout` secondary. No Palette tokens are used outside the panel.

## Do's and Don'ts

### Do:
- **Do** keep grease red for the one selected frame, its number and the caret.
- **Do** set every stamped value (frame numbers, sizes, dates, counts, keys) in SF Mono.
- **Do** make the film band carry real status (count, engine state) and keep it a single thin strip.
- **Do** use exact progress: a bar only when the total is known, exactly as long as the work done.
- **Do** use native controls, menus and forms outside the panel.
- **Do** respect Reduce Motion: the loop appears fully drawn.

### Don't:
- **Don't** use a filled highlight bar (blue or otherwise) for the selection; the loop is the selection.
- **Don't** add a second accent color or tint buttons red.
- **Don't** repeat a fact in a row (name, folder, hint) or show a hint every frame shares.
- **Don't** add indeterminate progress bars or decorative film elements (extra bands, perforations, grain) that carry no information.
- **Don't** use cool system greys for the dark panel.
