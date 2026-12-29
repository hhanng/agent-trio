#!/bin/bash
set -e
cd "$(dirname "$0")"

PY=""
for p in python3.14 python3.13 python3.12 python3.11 python3; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    PY="$p"
    break
  fi
done
[ -n "$PY" ] || { echo "Python 3.11 or newer is needed. Get it from python.org, then run this again."; exit 1; }

"$PY" -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env

if .venv/bin/python -m playwright install chromium; then
  .venv/bin/python -m pytest -q
else
  echo "The browser download failed, so the browser agent will not work yet. Checking the other two."
  .venv/bin/python -m pytest -q -k "not browser and not enter"
fi
echo "Ready. Try: .venv/bin/python main.py debate --demo"
