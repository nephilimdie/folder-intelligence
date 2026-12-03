---
name: Folder Intelligence
description: A contact sheet for your Mac's files; the chosen print is lifted off the sheet.
colors:
  paper: "#F4F1EA"
  paper-dark: "#1C1A17"
  ink: "#1B1B1A"
  ink-dark: "#ECE6D8"
  muted: "#5E5C57"
  muted-dark: "#A59F92"
  hairline: "#E0DACC"
  hairline-dark: "#312E29"
  rim: "#D9D3C4"
  rim-dark: "#3D3933"
  hover: "#ECE7DB"
  hover-dark: "#23211D"
  lifted: "#FCFBF7"
  lifted-dark: "#2B2824"
  lifted-edge: "#E2DCCE"
  lifted-edge-dark: "#403C36"
  key-cap: "#E6E0D2"
  key-cap-dark: "#2D2A26"
  mark: "#1B1B1A"
  mark-dark: "#EE5A62"
  frame-number: "#6E6A62"
  frame-number-dark: "#8F8A80"
  edge: "#141414"
  edge-dark: "#070606"
  edge-text: "#CFCABD"
  edge-text-dark: "#B3AC9D"
  sprocket: "#34332F"
  sprocket-dark: "#2F2C28"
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
  caption:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "12px"
    fontWeight: 500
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
  panel-with-files:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.panel}"
    width: "1128px"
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
  frame-row-selected:
    backgroundColor: "{colors.lifted}"
    rounded: "{rounded.row}"
  frame-number-selected:
    textColor: "{colors.mark}"
    typography: "{typography.frame-number}"
  loupe-pane:
    backgroundColor: "{colors.paper}"
    width: "400px"
  loupe-caption:
    textColor: "{colors.ink}"
    typography: "{typography.caption}"
    padding: "8px 14px"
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

Every search is a contact sheet. The floating panel is a sheet of photographic paper; the results are numbered frames with real prints of the files; a thin film-rebate band carries the count and the engine's state; the file ↵ will open is a print lifted off the sheet, and beside the frames a loupe shows it through Quick Look. It replaces the grey list with a blue highlight bar.

The world is narrow on purpose. It owns the search panel only: paper ground, ink type, the edge band, the frame numbers, the lifted print and the loupe. Everything else (buttons, menus, the Settings form, the menu bar menu) is stock macOS, so the app behaves like Spotlight and Finder. Density is that of a launcher: a 728px sheet that becomes 1128px while there are files, 64px frames, no chrome beyond a hairline. In the dark the sheet is a darkroom, and red appears only as the safelight on the chosen number and the caret.

**Key Characteristics:**
- Warm paper and ink in both appearances; the dark sheet is a warm darkroom, never cool system greys.
- Selection is physical: the chosen row is lighter paper with a 1px edge and a soft shadow.
- One mark colour (`mark`): ink in light, safelight red in dark, only on the chosen number and the caret.
- Monospaced frame numbers (01A, 02A…) that are functional: ⌘1–⌘9 open that file. Copy says "files", never "frames".
- Real system thumbnails printed on white with a 2px border; a Quick Look loupe for the chosen one.
- Native controls everywhere outside the sheet.

## Colors

Photographic paper and ink, a near-black film band, and in the dark a single safelight. Every token is a light/dark pair resolved by the system appearance; the `-dark` key is the same role in the darkroom.

### Primary
- **Mark** (`mark`): the chosen file's frame number and the field's caret tint. Light: ink. Dark: safelight red. Nothing else.

### Neutral
- **Photographic Paper** (`paper`): the panel ground and the loupe column. Dark: darkroom near-black.
- **Ink** (`ink`): file names, the query, answers, key-cap glyphs, the loupe caption, the filled part of progress bars, the tint of the prominent confirm button, and the rim while a drop is targeted.
- **Faded Ink** (`muted`): folder lines, dates and sizes, hints, status and progress messages, the search and eye glyphs, the loupe placeholder.
- **Frame Number Grey** (`frame-number`): unchosen frame numbers and the suggestion arrow.
- **Paper Hairline** (`hairline`): the rule above the hint bar, the loupe's left rule and caption rule, the empty track of a progress bar.
- **Sheet Rim** (`rim`): the sheet's 1px outline, so it reads on any desktop.
- **Handled Paper** (`hover`): the hover wash behind a frame or a suggestion.
- **Lifted Print** (`lifted`) and **Print Edge** (`lifted-edge`): the chosen row's fill and its 1px stroke.
- **Key Cap** (`key-cap`): the small chip behind each key in the hint bar.
- **Film Rebate** (`edge`), **Edge Print** (`edge-text`), **Sprocket** (`sprocket`): the film band and its stamped text and holes.
- **Print White** (`print`): the border behind a thumbnail. Dark: a warm off-white.

### Named Rules
**The Safelight Rule.** `mark` touches exactly two things: the chosen file's number and the caret. In light it is ink; in the dark it is the safelight red. It never fills a surface, tints a button or marks status.

**The Darkroom Rule.** Dark mode is a darkroom: warm near-black paper (`paper-dark`), the film band blacker still (`edge-dark`), never the system's cool grey materials.

## Typography

**Display / Body Font:** SF Pro (system)
**Label/Mono Font:** SF Mono (system monospaced)

**Character:** The system sans for everything the person reads; SF Mono for everything printed by the film or measured: frame numbers, edge stamps, dates, sizes, key caps.

### Hierarchy
- **Display** (400, 24px): the query field only.
- **Title** (600, 14px): file names, and the confirmation question.
- **Body** (400, 14px, +2pt line spacing): the assistant's answer and suggestions. Long answers (over 7 lines or 600 characters) scroll in a 150px box.
- **Body small** (400, 12–13.5px): folder line (12), loupe placeholder (12.5), progress message (13), status and "No files for…" line (13.5).
- **Caption** (500, 12px): the file name under the loupe.
- **Hint** (400, 11.5px): the hint bar labels.
- **Edge label** (SF Mono 600, 10px, 0.8 tracking, uppercase): the film band only.
- **Frame number** (SF Mono 600, 11px, format `%02dA`), **Facts** (SF Mono 400, 11.5px, right-aligned), **Key cap** (SF Mono 600, 10.5px).

### Named Rules
**The Film Prints in Mono Rule.** Anything the film or the engine stamps (numbers, counts, sizes, dates, keys) is SF Mono; anything a person wrote or reads as prose is SF Pro.

**The Uppercase Lives on the Edge Rule.** Tracked uppercase exists only inside the film band, where it imitates rebate printing. Nowhere else in the panel.

## Layout

The sheet sits in a 1176×660 transparent window (24px margin for the shadow), anchored at the top. Top to bottom: search field (16px vertical, 20px horizontal), film band, optional answer block (14px top, 10px bottom), frames or suggestions, hint bar (9px vertical, 1px hairline above). The common horizontal gutter is 20px.

With no files the sheet is a single 728px column. With files it is 1128px: the frame list on the left and a 400px loupe column on the right, at least 360px tall. Width animates 0.18s ease-out only when files appear or disappear.

Frames are fixed at 64px; the list grows with the results up to 400px, then scrolls and follows the selection. Inside a row: frame number column (32px, right-aligned), 12px gap, 40×48 print, the name/folder stack (2px apart), flexible space, a Quick Look eye button on hover or selection, the facts column. Suggestions align their arrow to the same 32px number column, so the empty sheet and the full sheet share one left edge.

**The Steady Sheet Rule.** While there are files the loupe column is always present, with a placeholder when nothing is chosen, so the sheet never changes shape on ↓ or a click.

**The Name Once Rule.** A row says its name once, its folder once, and date and size only as decision aids. A content hint is shown only when no other row in the list carries the same hint.

## Elevation & Depth

Paper floating over the desktop. The sheet casts `black 32%`, 26pt blur, 16pt down; its edge is a 1px `rim` plus a faint inner top highlight (white 7% fading to clear by the middle) so it reads on a dark desktop. Inside the sheet two things lift: thumbnail prints (`black 18%`, 1.5pt blur, 1pt down) and the chosen row (`black 10%`, 4pt blur, 2pt down). Everything else is tonal: hover washes and the black film band.

**The Lifted Print Rule.** Exactly one row is lifted at a time: the file ↵ will open. Lifting is lighter paper (`lifted`), a 1px `lifted-edge` stroke and the soft row shadow, eased in over 0.14s (instant under Reduce Motion). Never a coloured fill or a system accent bar.

## Shapes

Continuous (squircle) corners throughout: 18px for the sheet, 10px for hover and lifted rows and suggestions, 4px for key caps, 1.2px for sprocket holes. The film band, the loupe column and its caption are hard-edged.

## Components

### Search Field
- **Style:** plain, borderless TextField on paper; 20pt medium magnifying-glass symbol in `muted`; placeholder "Ask or search your files".
- **Caret:** `mark`.
- **Busy:** a plain `stop.circle.fill` button appears at the right while the assistant answers.

### Film Edge
- **Style:** full-width `edge` strip, 5px vertical padding, three 9×6 sprocket holes at each end, edge-label type.
- **Content:** left, the app name and file count ("Folder Intelligence · 4 files"); right, real engine state (working job, reading folders, ready/local and encrypted). It carries status, never decoration alone.

### Frame Row (signature)
- **Default:** frame number in `frame-number`, print, name in `ink`, folder (head-truncated) in `muted`, facts in mono `muted`.
- **Hover:** `hover` wash, 10px radius; a 28×28 eye button (Quick Look) appears.
- **Selected:** the lifted print (see The Lifted Print Rule); number turns `mark`; the eye button stays.
- **Interaction:** click selects, double-click opens, drag exports the file, context menu holds file actions, tooltip shows the full path.

### Loupe
- **Style:** 400px `paper` column with a 1px `hairline` on its left; the Mac's Quick Look preview (compact style, media does not autostart) fills it.
- **Caption:** the chosen file's name (caption type, middle-truncated) and a small native Open button, 8×14 padding, hairline above.
- **Empty:** centred muted 12.5px note "Choose a file with ↓ or a click to preview it here."

### Print (thumbnail)
- **Style:** the system thumbnail fitted into 40×48, 2px `print` border, soft print shadow. Files without a thumbnail show their Finder icon bare, with no border.

### Answer and Confirmation
- **Answer:** body type in `ink`, selectable, inline Markdown only.
- **Progress:** message in `muted`, optional mono count "done / total"; a 3px capsule bar (`hairline` track, `ink` fill) appears only when the total is known, animating 0.2s ease-out. Without a known total, a small native spinner.
- **Confirm:** native large bordered buttons. The prominent one is tinted `ink` and is what ↵ does; when files would change, it is No, and Yes carries the native destructive role.

### Hint Bar
- **Style:** hint type in `muted`, 18px between hints; each key in a `key-cap` chip; Close (esc) always at the far right.
- **States:** empty (↑ Last question, only when there is one), typing (↵ Ask), files (↵ Ask, ↓ Choose a file, ⌘1–n Open by number), choosing (↵ Open, space Quick Look, ⌘↵ Show in Finder, ⌘1–n), confirming (↵ Yes or No, matching the default). Only keys that work now are shown.

### Suggestion List
- **Style:** four example questions as plain buttons, 14px `ink`, 8×10 padding, hover wash; a 12px muted note below explains dropping a photo or folder.

### Native Surfaces
- **Menu bar menu and Settings:** stock SwiftUI. Settings is a grouped Form, 500px wide, sections for shortcut/login and Engine; captions in `.callout` secondary. No Palette tokens are used outside the panel.
- **App icon:** a film strip of prints with the middle one lifted, white-bordered and shadowed; no red.

## Do's and Don'ts

### Do:
- **Do** show the selection as the lifted print: `lifted` fill, 1px `lifted-edge`, soft shadow.
- **Do** keep `mark` for the chosen number and the caret only.
- **Do** keep the loupe column present while there are files, so nothing jumps on selection.
- **Do** set every stamped value (frame numbers, sizes, dates, counts, keys) in SF Mono.
- **Do** make the film band carry real status (count, engine state) and keep it a single thin strip.
- **Do** use exact progress: a bar only when the total is known, exactly as long as the work done.
- **Do** say "file" and "files" in copy; frame numbers stay as the visual index.
- **Do** use native controls, menus and forms outside the panel.
- **Do** respect Reduce Motion: the lift and the sheet width change are instant.

### Don't:
- **Don't** use a coloured highlight bar (blue or otherwise) for the selection.
- **Don't** use red beyond dark `mark` and the native destructive role; never tint buttons red.
- **Don't** repeat a fact in a row (name, folder, hint) or show a hint every row shares.
- **Don't** add indeterminate progress bars or decorative film elements (extra bands, perforations, grain) that carry no information.
- **Don't** use cool system greys for the dark panel.
