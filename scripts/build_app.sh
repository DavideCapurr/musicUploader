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

# py2app >= 0.28 refuses to build if `install_requires` is set on the
# Distribution. setuptools auto-populates it from pyproject.toml's
# `dependencies`, and there is no clean way to suppress that from setup.py
# alone. So we hide pyproject.toml for the duration of the py2app run; setup.py
# is self-contained, so the build doesn't need it. The trap restores the file
# even if py2app crashes.
HIDDEN=""
if [[ -f pyproject.toml ]]; then
    mv pyproject.toml .pyproject.toml.during-build
    HIDDEN=".pyproject.toml.during-build"
    cleanup() {
        if [[ -n "$HIDDEN" && -f "$HIDDEN" ]]; then
            mv -f "$HIDDEN" pyproject.toml
        fi
    }
    trap cleanup EXIT INT TERM
fi

python setup.py py2app

# Manually restore now (the trap will also fire on success but is a no-op).
if [[ -n "$HIDDEN" && -f "$HIDDEN" ]]; then
    mv -f "$HIDDEN" pyproject.toml
    HIDDEN=""
fi

echo
echo "✓ Built dist/MusicUploader.app"
echo "  Open locally:        open dist/MusicUploader.app"
echo "  Sign + notarize:     bash scripts/sign_and_notarize.sh"
