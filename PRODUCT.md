# Product

<!-- impeccable:product-schema 1 -->

## Platform

macos (native app; the terminal chat stays as a second interface)

## Stack

- Mac app: SwiftUI + AppKit (Swift Package in `mac/`, built into an `.app` by `mac/build.sh`), chosen by the user.
- Engine: the existing Python package, started by the app as its child process (`folder-intelligence --app`),
  JSON lines over standard input/output. No network port, not even local.

## Users

One person, the owner of the Mac, using it for themselves (not distributed: ad-hoc signed local build).
They keep years of documents, photos, voice notes, projects and AI models across the home folder and iCloud,
and want to find, understand and tidy them without opening the terminal.

## Product Purpose

A local AI assistant for the Mac's files: ask in plain Italian or English ("il mio cv più recente",
"le fatture di marzo", "i modelli AI in ~/Progetti") and get the right files, a short answer, and safe
actions (rename, dedupe, organize) that run only after an explicit yes.

## Positioning

Everything runs on the Mac: local models (llama.cpp, Ollama, MLX Whisper), an encrypted index
(AES-256-GCM, key in the Keychain), no cloud and no port. It understands contents (OCR, summaries,
transcripts, photo matching), not just names.

## Operating Context

- Summoned from anywhere with a global shortcut (default ⌃⌥Space) or the menu bar icon; no Dock icon.
- Lives next to Finder: Quick Look, reveal in Finder, drag results out, drop files in, Finder Services.
- Works in the background while idle (indexing watched folders), only on AC power when configured.
- The terminal chat (`folder-intelligence`) can still be used; the app hands it the index while it is open.

## Capabilities and Constraints

- Search everywhere by words, meaning, dates, amounts and file type; find a photo by image; voice notes are
  transcribed and searchable; duplicates, versions, smart rename, organize, agenda, undo.
- Data-changing actions are always triggered and confirmed by the user; never delete the user's files.
- All app data stays encrypted; nothing leaves the Mac.
- Languages: Italian and English (the engine follows the app's language).
- Undecided: App Shortcuts (Shortcuts app) integration, distribution/notarization.

## Brand Commitments

Name: folderIntelligence ("Folder Intelligence" as the app name). No other binding brand assets yet.

## Evidence on Hand

Real use on the owner's files (CV search, ~/Progetti AI models, voice notes, photo matches). No testimonials,
metrics or press; do not invent any.

## Product Principles

1. Ask, don't navigate: one field understands sentences; results come as you type.
2. Native first: behave like Spotlight and Finder; reuse Quick Look, drag and drop, Services.
3. Nothing changes without a yes; destructive choices default to No.
4. Private by construction: local models, encrypted index, no ports.
5. Calm when idle, fast when summoned.
