# MusicUploader

Download tracks from **SoundCloud** or **YouTube** (or drag in a local **MP3**),
auto-tag them, and push them into the **macOS Apple Music app**. From there
**iCloud Music Library** syncs them to the **Apple Music app on your iPhone**.

> **Why a Mac is required.** iOS does not let third-party apps write to the
> Music library directly. Apple's only sanctioned path for arbitrary user-supplied
> audio is to add it to the desktop Music app (or iTunes for Windows) and let
> iCloud sync it to your devices. MusicUploader automates that handoff.

## Requirements

- macOS 12 (Monterey) or later
- Python 3.11+ (only for development; the packaged `.app` bundles its own runtime)
- An **Apple Music** subscription (or **iTunes Match**) with **Sync Library** turned on
  - On the Mac: *Music → Settings → General → Sync Library*
  - On the iPhone: *Settings → Apps → Music → Sync Library*
- `ffmpeg` available on `PATH` (or bundled in `src/musicuploader/vendor/`)

## Install (development)

```bash
bash scripts/setup_dev.sh
source .venv/bin/activate
python -m musicuploader
```

## Build a clickable `.app`

```bash
bash scripts/build_app.sh
open dist/MusicUploader.app
```

This bundles a static `ffmpeg` + `ffprobe` inside the `.app`, so the
distributed build doesn't need Homebrew on the target machine.

The first time the app tries to talk to Music, macOS will prompt for **Automation**
permission. If you accidentally deny it, re-enable it under
*System Settings → Privacy & Security → Automation → MusicUploader → Music*.

## Distribution (Developer ID, notarized)

For shipping the app outside the Mac App Store — signed with Developer ID and
notarized so any Mac will run it without Gatekeeper warnings:

### One-time prerequisites

1. An **Apple Developer Program** membership ($99/yr).
2. A **Developer ID Application** certificate installed in your Keychain
   (Xcode → Settings → Accounts → Manage Certificates → "+").
3. An **app-specific password** for `notarytool`
   ([appleid.apple.com](https://appleid.apple.com) → Sign-In and Security →
   App-Specific Passwords).

### Build + sign + notarize + DMG

```bash
# 1. Build the .app
bash scripts/build_app.sh

# 2. Export the credentials notarytool needs
export DEVELOPER_ID_APP="Developer ID Application: Davide Capurro (XXXXXXXXXX)"
export APPLE_ID="you@example.com"
export APPLE_TEAM_ID="XXXXXXXXXX"            # 10-char team ID
export APPLE_APP_PASSWORD="abcd-efgh-ijkl-mnop"

# 3. Sign every nested binary with hardened runtime, submit to Apple's
#    notary service, staple the ticket, and produce a signed DMG.
bash scripts/sign_and_notarize.sh
```

Output: `dist/MusicUploader.dmg` — distribute this anywhere (your site, GitHub
releases, etc.). The first launch on any Mac will succeed without the
"unidentified developer" warning.

### What the sign+notarize script does

1. Walks the `.app` bottom-up and re-signs every `.dylib`, `.so`, framework,
   and helper binary (`ffmpeg`, `ffprobe`, the Python interpreter) with the
   hardened runtime enabled.
2. Signs the outer `.app` with the entitlements in
   `packaging/entitlements.plist`.
3. Submits a zip of the bundle to `xcrun notarytool` and waits for Apple's
   reply (typically 1–10 min).
4. Staples the notarization ticket so the app verifies offline.
5. Builds a UDZO DMG, signs it, notarizes it, and staples it as well.

### Why no Mac App Store

The Mac App Store would reject this app under **Review Guideline 5.2**
(violating SoundCloud / YouTube terms of service) and **5.2.5**
(facilitating copyright infringement). Direct Developer-ID distribution has
no review process — you take on the legal responsibility for how the app is
used, but Apple isn't a gatekeeper.

## How it works

```
URL ──► yt-dlp + ffmpeg ──► MP3 ─┐
                                 ├──► mutagen (ID3v2.4 + cover art) ──► osascript "Music" add ──► iCloud sync ──► iPhone
local MP3 / folder ─────────────┘
```

1. You paste a SoundCloud / YouTube URL, drop an MP3 onto the window, or
   drop an entire folder (recursively scanned).
2. `yt-dlp` fetches the best audio stream and `ffmpeg` transcodes to
   192 kbps MP3 (local MP3s skip this step and are copied as-is).
3. `mutagen` writes ID3v2.4 tags + embedded cover art.
4. (Optional) **Review each track before adding** pauses the queue so you
   can edit title / artist / album / cover art via the in-app dialog.
5. An AppleScript invocation (`osascript`) tells the Music app to `add` the
   file.
6. Music uploads the track to iCloud Music Library; within a couple of
   minutes it appears in Apple Music on every device signed into the same
   Apple ID.

## In the app

- **Paste-URL field** — accepts SoundCloud, YouTube, and ~1000 other sites
  yt-dlp supports. Multiple URLs separated by spaces / newlines are queued.
- **Drop zone** — drop one or many MP3 files, *or* whole folders.
  Subfolders are walked recursively. Click the zone to open a file picker.
- **Review each track** — toggle to edit metadata before importing. When on,
  every job pauses after tagging; the row exposes "Edit" + "Add" buttons.
- **Setup** (toolbar button) — opens a panel that checks ffmpeg, the Music
  app, iCloud Music Library, and Automation permission, and offers a
  one-click fix for each problem.

## Caveats

- **Legal use.** SoundCloud / YouTube terms of service forbid downloading
  content you don't have the right to download. Use this tool for your own
  uploads, Creative-Commons-licensed material, or tracks where the rights
  holder explicitly enabled downloads.
- **iCloud "match" replacement.** If your MP3 matches a track already in
  Apple's catalog, iCloud may serve the catalog version instead of your file
  and override some of the tags you wrote. This is Apple-side behaviour.
- **No DRM bypass.** MusicUploader only pushes user-supplied audio *into*
  Apple Music; it never extracts content *out* of it.

## Project layout

```
src/musicuploader/
  app.py                # QApplication entrypoint
  core/
    models.py           # dataclasses for Track / Job / JobStatus
    pipeline.py         # job queue + state machine, Qt signals
    downloader.py       # yt-dlp wrapper
    tagger.py           # mutagen ID3 writer
    apple_music.py      # AppleScript bridge
  gui/
    main_window.py      # paste-URL + drop zone + job log
    job_widget.py       # one row per job
  resources/
    *.applescript       # osascript helpers
```

## Testing

```bash
pytest
```

The download and Apple Music modules are unit-tested with mocks so the suite
runs on any platform without network or macOS dependencies.
