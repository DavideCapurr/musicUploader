#!/usr/bin/env bash
# Download a static ffmpeg + ffprobe build for macOS into src/musicuploader/vendor/.
# These will be bundled into the .app at build time; the codesign step in
# scripts/sign_and_notarize.sh re-signs them with our Developer ID.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENDOR="$ROOT/src/musicuploader/vendor"
mkdir -p "$VENDOR"

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "ERROR: ffmpeg fetch script targets macOS only" >&2
    exit 1
fi

ARCH="$(uname -m)"   # arm64 or x86_64

echo "→ fetching static ffmpeg + ffprobe for $ARCH"

# evermeet.cx hosts notarized static builds for both architectures.
FFMPEG_URL="https://evermeet.cx/ffmpeg/getrelease/ffmpeg/zip"
FFPROBE_URL="https://evermeet.cx/ffmpeg/getrelease/ffprobe/zip"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

curl -fsSL -o "$tmp/ffmpeg.zip"  "$FFMPEG_URL"
curl -fsSL -o "$tmp/ffprobe.zip" "$FFPROBE_URL"

unzip -q -o "$tmp/ffmpeg.zip"  -d "$tmp"
unzip -q -o "$tmp/ffprobe.zip" -d "$tmp"

mv -f "$tmp/ffmpeg"  "$VENDOR/ffmpeg"
mv -f "$tmp/ffprobe" "$VENDOR/ffprobe"
chmod +x "$VENDOR/ffmpeg" "$VENDOR/ffprobe"

echo "✓ Wrote $VENDOR/ffmpeg + ffprobe"
"$VENDOR/ffmpeg" -version | head -1
