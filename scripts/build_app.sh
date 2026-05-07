#!/usr/bin/env bash
# Build a clickable MusicUploader.app via py2app.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "ERROR: py2app only works on macOS" >&2
    exit 1
fi

if [[ ! -d .venv ]]; then
    bash scripts/setup_dev.sh
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# Fetch the static ffmpeg + ffprobe to bundle inside the .app, so the
# distributed build doesn't depend on Homebrew on the user's machine.
if [[ ! -x src/musicuploader/vendor/ffmpeg ]]; then
    bash scripts/fetch_ffmpeg.sh
fi

rm -rf build dist
python setup.py py2app

echo
echo "✓ Built dist/MusicUploader.app"
echo "  Open locally:        open dist/MusicUploader.app"
echo "  Sign + notarize:     bash scripts/sign_and_notarize.sh"
