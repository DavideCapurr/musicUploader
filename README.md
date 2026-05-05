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

The first time the app tries to talk to Music, macOS will prompt for **Automation**
permission. If you accidentally deny it, re-enable it under
*System Settings → Privacy & Security → Automation → MusicUploader → Music*.

## How it works

```
URL ──► yt-dlp + ffmpeg ──► MP3 ─┐
                                 ├──► mutagen (ID3v2.4 + cover art) ──► osascript "Music" add ──► iCloud sync ──► iPhone
local MP3 ──────────────────────┘
```

1. You paste a SoundCloud / YouTube URL or drop an MP3 onto the window.
2. `yt-dlp` fetches the best audio stream and `ffmpeg` transcodes to 192 kbps MP3
   (local MP3s skip this step and are copied as-is).
3. `mutagen` writes ID3v2.4 tags + embedded cover art.
4. An AppleScript invocation (`osascript`) tells the Music app to `add` the file.
5. Music uploads the track to iCloud Music Library; within a couple of minutes
   it appears in Apple Music on every device signed into the same Apple ID.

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
