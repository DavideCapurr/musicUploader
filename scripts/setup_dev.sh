#!/usr/bin/env bash
# Bootstrap a development environment.
#   * creates .venv/ with Python 3.11+
#   * installs runtime + dev dependencies
#   * checks for ffmpeg on PATH and warns if missing
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# py2app is best supported on Python 3.12 and 3.11.
# Python 3.14 may work for running the app but can break py2app bundling.
# Prefer an explicit older version if available; fall back to python3.
if [[ -z "${PYTHON:-}" ]]; then
    for candidate in python3.12 python3.11 python3; do
        if command -v "$candidate" >/dev/null 2>&1; then
            PYTHON="$candidate"
            break
        fi
    done
fi

if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
    echo "ERROR: Python 3.11+ is required (got $($PYTHON --version))" >&2
    exit 1
fi

PYVER=$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "→ using $PYTHON ($PYVER)"
if [[ "$PYVER" == "3.14" ]] || [[ "$PYVER" > "3.13" ]]; then
    echo "⚠  Python $PYVER detected. py2app may have issues with this version."
    echo "   If the build fails, install Python 3.12:  brew install python@3.12"
    echo "   Then rerun:  PYTHON=python3.12 bash scripts/setup_dev.sh"
fi

if [[ ! -d .venv ]]; then
    echo "→ creating .venv"
    "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"

if ! command -v ffmpeg >/dev/null 2>&1; then
    cat <<'WARN'

⚠  ffmpeg is not on PATH. yt-dlp needs it to transcode to MP3.
   On macOS:  brew install ffmpeg
   Or drop a static binary into src/musicuploader/vendor/ffmpeg
WARN
fi

echo
echo "✓ Done. Run with:  source .venv/bin/activate && python -m musicuploader"
