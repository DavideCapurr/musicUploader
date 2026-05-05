#!/usr/bin/env bash
# Bootstrap a development environment.
#   * creates .venv/ with Python 3.11+
#   * installs runtime + dev dependencies
#   * checks for ffmpeg on PATH and warns if missing
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-python3}"

if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
    echo "ERROR: Python 3.11+ is required (got $($PYTHON --version))" >&2
    exit 1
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
