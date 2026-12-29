#!/bin/bash
# Install Mochi on a friend's Mac: a clean copy with no owner memory, keys or tokens.
set -euo pipefail
cd "$(dirname "$0")"

PY="$(command -v python3.11 || command -v python3.12 || true)"
[ -n "$PY" ] || { echo "Install Python 3.11 first: https://www.python.org/downloads/"; exit 1; }
command -v git >/dev/null || { echo "Install git first: xcode-select --install"; exit 1; }

[ -d mark-lviii ] || git clone --depth 1 https://github.com/hhanng/mark-lviii.git
cd mark-lviii
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python setup.py
cd ..
./build_app.sh
open /Applications/Mochi.app
echo "Done. Paste your own free Gemini API key on Mochi's setup screen."
