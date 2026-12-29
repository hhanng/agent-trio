#!/bin/bash
# Get everything ready, then open Claude Code so it can also be used from a phone.
set -e
cd "$(dirname "$0")"

command -v claude >/dev/null || { echo "Claude Code is not installed or not in PATH."; exit 1; }
[ -d .venv ] || ./setup.sh
[ -f .env ] || cp .env.example .env

if ! grep -q '^GEMINI_API_KEY=.' .env; then
  echo "Paste your Gemini API key and press Enter. It stays hidden and is saved only in .env."
  read -rs KEY
  [ -n "$KEY" ] || { echo "No key given. Nothing was changed."; exit 1; }
  { grep -v '^GEMINI_API_KEY=' .env || true; printf 'GEMINI_API_KEY=%s\n' "$KEY"; } > .env.new
  mv .env.new .env
  unset KEY
fi
chmod 600 .env

echo "Opening Claude Code with Remote Control. Keep this window open and the Mac plugged in."
if command -v caffeinate >/dev/null; then
  exec caffeinate -i claude --remote-control "Agent Trio"
fi
exec claude --remote-control "Agent Trio"
