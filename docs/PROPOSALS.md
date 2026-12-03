# folderIntelligence — features and proposals

Status as of 18 Nov 2026 (version 1.21.1). Part 1 sums up what the app already does; part 2 collects the
**proposals** raised so far, each with the why, what it would take and the open decisions. Nothing in
part 2 is decided: it is a list to choose from.

---

## Part 1 — What it already does

### Understanding files
- **Two-step indexing**: a fast pass (text, OCR, vectors: files are searchable right away) and AI
  understanding (title, description, tags, document type) during idle time.
- **OCR with Apple Vision** (Tesseract as fallback, optional local model) and **document fields**: type,
  date, amount, currency, issuer, number.
- **PDF tables** preserved (columns `a | b | c`; optional docling for Markdown tables).
- **Photos**: scene, number of people, animals (Apple Vision, ~0.05 s per photo); photos without text skip
  the slow vision model (~0.45 s instead of ~15 s).
- **Face recognition** (opt-in, encrypted data): the same person across photos, names from Contacts.

### Searching
- **Search everywhere by default** (all indexed folders + Spotlight in the home folder), by words,
  meaning, dates and amounts ("above 100 €").
- **The AI model interprets requests** with the conversation context: follow-ups ("a recent one?",
  "is it a pdf?") continue the active search, a new subject starts a new one.
- **Results boxes** in the right column, one per search, with preview, Quick Look and Finder.
- **Saved searches**, history, **Finder tags** or alias folders (only when you ask).

### Tidying up
- **Duplicates everywhere** (Downloads, Desktop, Documents, iCloud Drive), keeping the right copy;
  **versions of the same document** on request.
- **Smart rename** based on content, with preview, confirmation and undo.
- **Organize by type**, **undo the last operation**, a log of every change.

### Everything else
- **Agenda and reminders** with events in the Mac Calendar.
- **Automatic indexing** of watched folders, also while the chat is open but idle.
- **Test bench** to compare OCR engines and models on your own files.
- Everything **local and encrypted** (AES-256-GCM, key in the Keychain); Italian and English.

---

## Part 2 — Proposals

Effort legend: **S** a few hours · **M** a day · **L** several days · **XL** several weeks.

### A. Mac app: one search bar with floating boxes — stages 1–2 ✅ done (1.31.0)

Built as a menu bar app (`mac/`) with the engine as a child process (`--app`), shortcut ⌃⌥Space, a
contact-sheet panel, Quick Look, Finder reveal, drag and drop, Finder Services, notifications, open at login.
Still open: detachable floating boxes (stage 3), Shortcuts app actions, signing for distribution (stage 5).


**Why.** Manage files intelligently without opening the terminal: a Spotlight-like bar, always one
shortcut away, with results that stay on screen as long as you need them.

**What it looks like.**
- No fixed window and no Dock icon: just a small **menu bar** icon (which also shows indexing progress).
- **One search bar** that appears with a shortcut: type and results arrive as you type, grouped like in
  the chat.
- **Floating boxes**: each search can be "detached" into a panel that stays above other windows, can be
  moved and closed; several can stay open at once.
- **Mac gestures**: space for Quick Look, drag a file from a box to Finder or into an email, ⌘↵ to reveal
  it in Finder, thumbnails for photos and PDFs.
- **The same bar to talk**: "is it a pdf?", "rename them", "remind me tomorrow at 11…"; the answer appears
  under the bar and confirmations become buttons.

**Technical strategy: the engine as a child process, no server.**
- The app (Swift/SwiftUI) starts the Python engine as **its own child process** and the two talk over a
  private channel (standard input/output, JSON messages), the way code editors talk to their language
  engines. **No port and no address, not even local**: only the app can talk to the engine.
- The engine lives as long as the app is open; since the app sits in the menu bar it is almost always
  open, so it also does the idle-time indexing. The background service stays for when the app is closed.
- Rejected alternative: the Python engine inside the app (same process). More closed, but much harder to
  build and update, and an engine crash would take the app down.

**Stages** (each one usable on its own):

| # | Stage | Effort |
|---|---|---|
| 1 | `--engine` mode with its protocol (requests, responses, events) and tests | M |
| 2 | Menu bar app: shortcut, floating bar, results as you type, Quick Look, Finder | L |
| 3 | Detachable floating boxes, drag and drop, thumbnails | L |
| 4 | Conversation in the bar, confirmations as buttons, agenda, settings | L |
| 5 | (Only to distribute it) Apple signing and notarization, engine bundled in the app | L |

**To decide.**
- The shortcut (⌥Space? is it already taken by something else?).
- App just for you, or to distribute one day (this changes how the engine is bundled and requires an
  Apple developer account, 99 €/year).
- Whether the terminal chat and the app must work at the same time (see proposal C).

### B. Remove the REST API from the default install

**Why.** It is not running today (it starts only with `--serve`), but it is extra code and extra surface.
With the child-process app it is not needed.
**What to do.** Move it to an optional extra (`pip install .[api]`) or remove it entirely.
**Effort.** S. **To decide:** optional extra or removal.

### C. Chat and app together, without network ports

**Why.** With the engine as the app's child, the terminal chat waits while the app is open.
**What to do.** A local channel through a **protected file** (a Unix socket in `~/.folder_intelligence`,
accessible only to your user, no network port): the chat becomes another client of the same engine.
**Effort.** M. **Only if** you want to use chat and app at the same time.

### D. "Probable duplicates" among iCloud-only files

**Why.** Your folders hold ~30,900 iCloud-only files (not downloaded): they can't be compared byte by
byte, and that is probably where the duplicates are.
**What to do.** Group them by same name and same size (macOS knows both without downloading anything),
shown separately and only on request, never proposed for the Trash until they are downloaded.
**Effort.** M.

### E. Index the Photos library (read-only)

**Why.** Photos of documents (ID card, receipts) often live only in the Photos app, which indexing skips
on purpose today.
**What to do.** Read the library originals read-only, never modifying the library; photos of documents
become documents with their fields.
**Effort.** M. **To decide:** which albums or periods, so the index doesn't fill up.

### F. Names and descriptions for photos too

**Why.** Smart rename skips photos without text today (scene labels would produce worse names).
**What to do.**
- a **smaller, faster vision model** only for photos without text;
- **reuse the description** for near-identical photos (bursts, series), with the fingerprints the app
  already computes for similar photos.

**Effort.** M. Measure it on the test bench first.

### G. Better models (to download)

**Why.** The test bench on synthetic samples is promising but needs confirming on your files.
**What to do.** Download and measure:
- `qwen3-vl:8b` (~6 GB) for photographed documents and receipts;
- `glm-ocr` (2.7 GB) for difficult scans;
- `qwen3-embedding:0.6b` (~0.6 GB) for search by meaning (thresholds need tuning);
- `docling` (~2 GB) for PDF tables: the one installed today is broken (it points to a Python 3.11 that no
  longer exists).

**Effort.** S each, plus bench time. **To decide:** disk space.

### H. Test bench on your files

**Why.** The comparisons so far use a few synthetic samples.
**What to do.** `folder-intelligence --bench-init ~/some-folder` (20–30 mixed files), write the right
answers in `bench.json`, then `--bench` with the chat closed. The same for the router: your own
sentences with the expected command.
**Effort.** S on the app side; filling in the answers is your time.

### I. Reranker for result order

**Why.** Put the right result on top when the first 30 are all plausible.
**What to do.** A model that re-orders the top search results.
**Effort.** M. **Only if** the bench shows it is needed (postponed for now, YAGNI).

### J. Chat messages without mixed emoji

**Why.** The panels have been cleaned up; messages still start with assorted emoji (🔎 📅 ✅ ❗ 📌…), some
with irregular widths in the terminal.
**What to do.** A small consistent set of symbols for result, warning, error and info, in Italian and
English.
**Effort.** M (hundreds of sentences, with translations).

### K. Refactor the legacy files to the project rules

**Why.** New code follows SOLID, KISS, YAGNI, the Law of Demeter, max 300 lines and one class per file;
several legacy files don't.
**What to do.** Split them one at a time, with the tests as a safety net. The largest: `tui.py`
(~1,000 lines), `api.py` (~830, see proposal B), `cli.py` (~630), `intelligence.py` (~550, 4 classes),
`similarity.py`, `llamacpp.py`, `organizer.py`, `scanner.py`, `assistant.py`, `index.py`.
**Effort.** L (in stages, one file at a time).

### L. Product brief for design (`PRODUCT.md`)

**Why.** Design work starts from the code today; a brief with users, tone and principles would keep it
consistent, including for the Mac app.
**What to do.** `/impeccable init`: a few questions, out comes `PRODUCT.md`.
**Effort.** S.

### M. Search by photo, with the image-finder-extension techniques — ✅ done (1.30.0)

**Why.** Today "similar photos" compares only a 64-bit grayscale fingerprint (dHash, via `sips`):
it finds resized and recompressed copies, but misses crops, screenshots of a photo and photos with the
same shapes but different colors. The Chrome extension in `~/Progetti/image-finder-extension` already
solves this, in JavaScript, with a proven pipeline.
**What to reuse** (ported to Python, OpenCV is already an optional dependency):
- **color grid 16×16** next to dHash: score = 0.52 × dHash + 0.38 × color + 0.10 × aspect ratio
  (the extension's weights);
- **aspect-aware crops** (left/center/right or top/center/bottom): finds a crop or a screenshot of a photo;
- **ORB + ratio test + RANSAC homography** only on uncertain candidates: confirms a match even when the
  photo is cropped, rotated or photographed from a screen.
**What it enables.** "find this photo" (drag an image or give a path → where it is, its copies and
crops), better photo duplicates (same picture, different size or format), screenshots traced back to
their originals.
**Effort.** M (signature + comparison + command); the fingerprints already live in the encrypted index.

### N. Searchable audio: local transcription (from media-intelligence) — ✅ done (1.30.0)

**Why.** Voice notes and recordings (`.m4a`, `.opus`, WhatsApp voice messages, e.g. the recordings in
the Nextip folder) are indexed today only by name and metadata: their content cannot be searched.
`~/Progetti/media-intelligence` already has a `faster-whisper` engine.
**What to do.** A transcription extractor (Whisper `small`/`medium`, local, Apple GPU via
`whisper.cpp`/MLX or faster-whisper on CPU) in the AI-understanding pass: the transcript becomes the
file's text, searchable by words and meaning.
**Effort.** M. **To decide:** model size (speed vs accuracy in Italian), and whether to transcribe
every audio file or only on request.

---

## Suggested order

1. **B** (remove the REST API from the install) and **A1** (`--engine`): they prepare the app.
2. **A2–A3**: the single search bar and the floating boxes.
3. **H** and **G**: measure and choose the models on your files.
4. **E** and **D**: find what is left out today (Photos, iCloud).
5. The rest when needed.
