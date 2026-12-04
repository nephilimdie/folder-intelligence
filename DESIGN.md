---
name: Folder Intelligence
description: A native Mac window where every section is a page and an answer is a document.
colors:
  tint-search: "#3B82F5"
  tint-photos: "#FA7317"
  tint-people: "#ED4799"
  tint-sorting: "#0FA878"
  tint-organize: "#8C5CF5"
  tint-talks: "#0D949E"
  tint-history: "#63738C"
  page: "#FFFFFF"
  page-dark: "#1E1E1E"
  card: "#FFFFFF"
  card-dark: "#1E1E1E"
  ink: "#000000D9"
  ink-dark: "#FFFFFFD9"
  muted: "#00000080"
  muted-dark: "#FFFFFF8C"
  faint: "#0000004D"
  faint-dark: "#FFFFFF40"
  hairline: "#0000001A"
  hairline-dark: "#FFFFFF1A"
  card-edge: "#00000014"
  card-edge-dark: "#FFFFFF14"
  well: "#0000000B"
  well-dark: "#FFFFFF0B"
  hover: "#0000000D"
  hover-dark: "#FFFFFF0D"
  chip: "#0000000F"
  chip-dark: "#FFFFFF0F"
  page: "#FFFFFF"
typography:
  display:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "32px"
    fontWeight: 700
  headline:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "26px"
    fontWeight: 700
  prose:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.5
  prose-fact:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "17px"
    fontWeight: 600
  panel-field:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "24px"
    fontWeight: 400
  title:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "13.5px"
    fontWeight: 600
  body:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "13.5px"
    fontWeight: 400
  label:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "13px"
    fontWeight: 600
  secondary:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "12.5px"
    fontWeight: 400
  caption:
    fontFamily: "SF Pro, -apple-system, system-ui"
    fontSize: "11.5px"
    fontWeight: 400
rounded:
  key: "4px"
  row: "8px"
  selection: "10px"
  card: "12px"
  panel: "18px"
  capsule: "9999px"
spacing:
  xxs: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "20px"
  xl: "28px"
  xxl: "36px"
components:
  section-tile:
    backgroundColor: "{colors.tint-search}"
    textColor: "{colors.page}"
    size: "22px"
  section-tile-header:
    backgroundColor: "{colors.tint-search}"
    textColor: "{colors.page}"
    size: "40px"
  file-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    typography: "{typography.title}"
    rounded: "{rounded.card}"
  file-card-preview-well:
    backgroundColor: "{colors.well}"
    height: "176px"
    padding: "14px"
  file-list-row:
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.row}"
    padding: "5px 8px"
  file-list-row-hover:
    backgroundColor: "{colors.hover}"
    rounded: "{rounded.row}"
  ask-field:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.capsule}"
    height: "46px"
    padding: "0 8px 0 16px"
  ask-field-large:
    backgroundColor: "{colors.card}"
    rounded: "{rounded.capsule}"
    height: "54px"
  page-header:
    typography: "{typography.headline}"
    textColor: "{colors.ink}"
    padding: "18px 28px 16px"
  preview-pane:
    backgroundColor: "{colors.page}"
    width: "340px"
    padding: "16px"
  quick-panel:
    backgroundColor: "{colors.page}"
    rounded: "{rounded.panel}"
    width: "728px"
  chip:
    backgroundColor: "{colors.chip}"
    rounded: "{rounded.key}"
---

# Design System: Folder Intelligence

## Overview

**Creative North Star: "The Answer Is a Document"**

Folder Intelligence looks like a Mac app made by Apple's own hand, then gives every section a page. One window, a translucent system sidebar on the left, and on the right a page with the same anatomy in every section: the section's colour tile, a large bold title, one line of what the page is for, a hairline, then the work. Search goes furthest: the question becomes the page title, the AI's lines are set as readable prose with the facts lifted out in the section's tint, the three best files become large preview cards, and the rest fall into a quiet list.

Everything that can be the system's is the system's: SF Pro, SF Symbols, semantic label and background colours that follow light and dark, native bordered and prominent buttons, Quick Look for previews. The app's own voice is narrow and specific: seven section tints, the rounded colour tile, the 12pt card with its hairline edge and soft shadow, the floating capsule ask field, and the tinted fact highlight in prose. The retired contact-sheet world (film edges, paper, frame numbers as decoration) is gone; the build refuses themed costume.

Density is calm, not sparse: a centred reading column capped near 860pt, generous header padding, list rows tight enough to scan a hundred files.

**Key Characteristics:**
- Native first: system sidebar, semantic colours, SF Pro and SF Symbols, standard control styles.
- One tint per section, carried by its tile and used as the accent inside its page.
- Same page anatomy in every section (tile, title, subtitle, divider, work).
- Answers read as prose; facts (amounts, dates, counts) highlighted in tint.
- Files are shown as their real previews, never as generic icons.

## Colors

A neutral system canvas that belongs to macOS, punctuated by seven saturated section tints that never compete because only one is in play per page.

### Primary (the seven section tints)
- **Search Blue** (tint-search): Search tile, the search page accent, the fact highlight behind amounts and dates in answers.
- **Photos Orange** (tint-photos): Photos tile and page accent.
- **People Pink** (tint-people): People tile and page accent.
- **Put Away Green** (tint-sorting): Put Away (sorting) tile and page accent.
- **Tidy Up Violet** (tint-organize): Tidy Up (organize) tile and page accent.
- **Conversations Teal** (tint-talks): Conversations tile and page accent.
- **History Slate** (tint-history): History tile and page accent; the quietest, because History is a record.

Tiles fill with the tint's system `.gradient` and carry a white symbol.

### Neutral
- **Page** (page / page-dark): `textBackgroundColor`. The background of every page and of the quick panel.
- **Card** (card / card-dark): `controlBackgroundColor`. File cards and the ask field.
- **Ink** (ink / ink-dark): `labelColor`. Titles, file names, prose, and the deciding fact on a card or row.
- **Muted** (muted / muted-dark): `secondaryLabelColor`. Subtitles, folders, crumbs, section labels like "The others", background status.
- **Faint** (faint / faint-dark): `tertiaryLabelColor`. Result index numbers in the quick panel.
- **Hairline** (hairline / hairline-dark): `separatorColor`. Dividers under page headers, the preview pane's leading edge, the panel rim.
- **Card Edge** (card-edge): primary at 8%. The 1pt edge on cards and the ask field.
- **Well** (well): primary at 4.5%. The tray behind a preview inside a card.
- **Hover** (hover) and **Chip** (chip): primary at 5% and 6%. Row hover and keyboard-hint caps.
- **Page** (page): pure white. The page of a document inside a preview, and the symbol on a tile.

The hex values for neutrals are the light/dark resolutions of the named NSColor semantics; the semantic name is the source of truth (see sidecar).

### Named Rules
**The One Tint Per Page Rule.** A page uses only its own section's tint. Another section's colour appears only on that section's tile (sidebar, crumbs).

**The System Owns Neutrals Rule.** Neutrals are NSColor semantics or `primary` at a stated opacity, never fixed greys, so light and dark come for free.

**The Tinted Fact Rule.** Inside answer prose, amounts, dates and counts get the page tint at 14% behind them and semibold weight; nothing else in the prose is coloured.

## Typography

**Display Font:** SF Pro (system)
**Body Font:** SF Pro (system)

**Character:** One family, worked through weight and size alone. Big bold titles do the hierarchy, 17pt prose makes answers readable, and 12 to 13.5pt carries the dense file lists the way Finder does.

### Hierarchy
- **Display** (700, 32px): the question as the title of a search answer. The empty search page uses 30px bold for "What are you looking for?".
- **Headline** (700, 26px): every section page title in the page header.
- **Prose** (400, 17px, +4pt line spacing, max 640pt wide): the AI's answer text. Facts inside it step to 600.
- **Panel Field** (400, 24px): the quick panel's search field.
- **Title** (600, 13.5px): file card names; 14px semibold in quick-panel rows and the confirm bar question.
- **Body** (400, 13.5px): list-row file names, ask field text (14.5px; 18px when large).
- **Label** (600, 13px): section labels inside a page ("The others"), sidebar is system list type.
- **Secondary** (400, 12 to 12.5px): folders, crumbs, card metadata, link buttons in the preview pane.
- **Caption** (400, 11.5px): background status, preview-pane path, hints.

Numbers that matter (amounts, dates, counts) use `monospacedDigit()` so columns of amounts align.

### Named Rules
**The Title Carries the Page Rule.** Each page has exactly one bold title at 26px or above; nothing else on the page goes above 18px except answer prose at 17px.

## Layout

A `NavigationSplitView`: sidebar 210 to 300pt (ideal 232pt), window minimum 960 x 620pt. The sidebar lists the seven sections with 22pt tiles and counts as badges, then "Recent questions", and pins background progress (label, count, linear progress) to its bottom.

Every non-search section is a `SectionPage`: the page header (40pt tile, 14pt gap, title over subtitle with 4pt between; 28pt horizontal, 18pt top, 16pt bottom), a full-width divider, then the content filling the remaining space and clipped so a tall page never resizes the window.

The search answer is a centred document column, max 860pt, 36pt side padding, 28pt top, 18pt between blocks: crumb (20pt tile + "Search · N files"), question title, prose, progress, confirm bar, then files. The best three files sit in an adaptive grid (200 to 300pt per column, 16pt gaps); the others follow as a list with 2pt row gaps. The ask field floats over the bottom (max 640pt wide, 20pt from the bottom; the scroll content reserves 96pt so nothing hides behind it). Choosing a file slides a 340pt preview pane in from the trailing edge (0.2s ease-out).

The quick panel is 728pt wide, growing by a 400pt preview column when there are files, so the width does not change while moving through results.

Spacing steps observed: 4, 8, 12, 16, 20, 28, 36pt; 40pt pads empty states.

## Elevation & Depth

Mostly flat, as macOS is: pages sit on the window, separated by hairlines. Shadows are soft, offset downward, and reserved for things that float or can be picked up.

### Shadow Vocabulary
- **Card rest** (black 6%, radius 6, y 2): file cards; also arrival cards in Put Away (black 6%, radius 3, y 1).
- **Floating field** (black 8%, radius 12, y 4): the ask field hovering over the answer.
- **Panel** (black 32%, radius 26, y 16): the quick panel over the desktop, with a 1pt white-7% top-edge light so it reads on dark wallpapers.
- **Selected row** (black 10%, radius 4, y 2): appears only on the selected row/photo, otherwise zero.

### Named Rules
**The Soft Lift Rule.** A shadow is always blurred and offset downward; there are no hard offset shadows and no glows.

## Shapes

Continuous (squircle) corners everywhere, matching the system. Radii by role: 4pt for key caps and inline filename chips, 7 to 8pt for list rows and the preview image, 10pt for selection fills and proposal/arrival/talk cards, 12pt for file cards and the confirm bar, 18pt for the quick panel, capsule for the ask field. Section tiles scale their radius with their size (27% of the edge).

## Components

### Section Tile
The app's signature. An SF Symbol, semibold at 52% of the tile size, white on the section tint's gradient, in a continuous rounded square. Sizes: 20pt in crumbs, 22pt in the sidebar, 40pt in page headers, 52pt on the empty search page. Decorative to accessibility (the label beside it names the section).

### Page Header
Tile, bold 26pt title, muted 13pt subtitle that says what the page is for, optional trailing controls, then a divider. Every section uses it unchanged; that sameness is the point.

### File Card
- **Corner Style:** 12pt continuous.
- **Background:** card colour; the top 176pt is a well holding the file's real thumbnail with 14pt inset.
- **Border:** 1pt card-edge; selected becomes a 2pt accent ring.
- **Shadow Strategy:** card rest.
- **Content:** 13.5pt semibold name (middle-truncated), then folder (head-truncated, muted 12pt) and the deciding fact (amount or date) in ink semibold, 12pt horizontal / 10pt vertical padding.
- **Behaviour:** click selects and opens the preview pane, double-click opens, draggable, context menu.

### File List Row
A 28 x 34pt thumbnail, name (13.5pt), folder (12.5pt muted), then the fact right-aligned in 13pt semibold monospaced digits. 8pt horizontal, 5pt vertical padding, 8pt radius; hover fills with hover, selection with the 10% accent fill.

### Buttons
Native only: `.bordered` for secondary, `.borderedProminent` for the primary action, `.link` for inline actions, `.plain` for icon-only. Controls are `.large` in the confirm bar. When an action would change files, the prominent button and Return are bound to No.

### Ask Field
A capsule on the card colour with a 1pt card-edge (accent at 60% when focused), a muted magnifying glass, plain text field, and a 28pt circular send button with a white arrow, at 40% opacity until there is text. 46pt tall floating; 54pt tall and auto-focused on the empty page, with bordered example chips beneath.

### Answer Prose
17pt prose, +4pt line spacing, max 640pt, selectable, with markdown inline styles; facts highlighted per the Tinted Fact Rule.

### Confirm Bar
A 12pt-radius fill of the 10% accent, a filled question-mark symbol, the question in 14pt semibold, and the two native buttons on the right.

### Preview Pane
340pt wide, 16pt padding, leading hairline. File name (13pt semibold, up to two lines) over its folder (11.5pt muted), a close button bound to Escape, the Quick Look preview clipped to 8pt with a hairline, and Open / Show in Finder as 12.5pt link buttons.

### Navigation
The system sidebar list: section rows with 22pt tiles and count badges, system selection highlight, a "Recent questions" section of plain buttons, background status pinned at the bottom.

### Quick Panel
The menu-bar panel uses the same neutrals: page background, 18pt continuous radius, hairline rim, panel shadow, 24pt field, result rows at 10pt radius with hover and selection fills, a 400pt preview column, and a hint bar of 4pt-radius key caps.

## Do's and Don'ts

### Do:
- **Do** build every section on the shared page anatomy: 40pt tile, 26pt bold title, 13pt muted subtitle, divider, work.
- **Do** take colours from NSColor semantics or `primary` at a stated opacity; only the seven section tints are fixed values.
- **Do** apply the page's section tint with `.tint(section.tint)` at the page root so native controls inherit it.
- **Do** show files as their real previews (thumbnail or Quick Look), with the deciding fact (amount or date) in ink semibold monospaced digits.
- **Do** use 12pt continuous corners, a 1pt card edge and the card-rest shadow for any card that holds a file.
- **Do** keep a reading column (max 860pt page, max 640pt prose) on document-like pages.

### Don't:
- **Don't** dress the app in a theme: no film edges, sprockets, paper textures or contact-sheet framing.
- **Don't** use another section's tint inside a page, or a second accent alongside the page tint.
- **Don't** use hard offset shadows or glows; shadows are soft and downward only.
- **Don't** show a file as a generic document icon when a preview can be drawn.
- **Don't** replace native buttons, sidebar or Quick Look with custom-drawn equivalents.
