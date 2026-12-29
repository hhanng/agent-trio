#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/com.hanhan.agent-trio.secretary.plist"
HOUR="${1:-8}"
MINUTE="${2:-0}"

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.hanhan.agent-trio.secretary</string>
  <key>ProgramArguments</key>
  <array>
    <string>$DIR/.venv/bin/python</string>
    <string>$DIR/main.py</string>
    <string>secretary</string>
    <string>--google</string>
    <string>--notify</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$DIR</string>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key>
    <integer>$HOUR</integer>
    <key>Minute</key>
    <integer>$MINUTE</integer>
  </dict>
  <key>StandardOutPath</key>
  <string>$HOME/Library/Logs/AgentTrio-secretary.log</string>
  <key>StandardErrorPath</key>
  <string>$HOME/Library/Logs/AgentTrio-secretary.err.log</string>
</dict>
</plist>
EOF

launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "Scheduled Daily Secretary at $(printf '%02d:%02d' "$HOUR" "$MINUTE") every day."
echo "Plist: $PLIST"
