#!/bin/bash
# Build /Applications/Mochi.app: the voice HUD under its own name and icon.
# macOS names a process after the bundle its binary sits in, so the bundle holds
# a copy of Python's launcher. Run again after moving this folder or upgrading Python.
set -euo pipefail
MOCHI="$(cd "$(dirname "$0")" && pwd)"
VENV_PY="$MOCHI/mark-lviii/.venv/bin/python"
BASE="$("$VENV_PY" -c 'import sys; print(sys.base_prefix)')"
WORK="$(mktemp -d)"; APP="$WORK/Mochi.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$BASE/Resources/Python.app/Contents/MacOS/Python" "$APP/Contents/MacOS/MochiRuntime"
cp "$MOCHI/mochi.icns" "$APP/Contents/Resources/icon.icns"
cat > "$APP/Contents/MacOS/Mochi" <<LAUNCH
#!/bin/bash
export __PYVENV_LAUNCHER__="$VENV_PY"
export PATH="\$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:\$PATH"
export PYTHONUNBUFFERED=1
cd "$MOCHI/mark-lviii"
mkdir -p "\$HOME/Library/Logs"
exec "\$(dirname "\$0")/MochiRuntime" "$MOCHI/mark-lviii/main.py" >"\$HOME/Library/Logs/Mochi.log" 2>&1
LAUNCH
chmod +x "$APP/Contents/MacOS/Mochi"
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Mochi</string>
<key>CFBundleDisplayName</key><string>Mochi</string>
<key>CFBundleIdentifier</key><string>io.github.hhanng.mochi</string>
<key>CFBundleExecutable</key><string>Mochi</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>11.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSMicrophoneUsageDescription</key><string>Mochi listens so you can talk to it.</string>
<key>NSSpeechRecognitionUsageDescription</key><string>Mochi listens on this Mac for "Mochi, stop" while it is talking.</string>
<key>NSCameraUsageDescription</key><string>Mochi uses the camera when you ask it to look at something.</string>
<key>NSAppleEventsUsageDescription</key><string>Mochi controls other apps when you ask it to.</string>
</dict></plist>
PLIST
codesign --force --sign - "$APP/Contents/MacOS/MochiRuntime"
codesign --force --sign - "$APP"
codesign --verify --strict "$APP"
rm -rf /Applications/Mochi.app
ditto "$APP" /Applications/Mochi.app
rm -rf "$WORK"
echo "Built /Applications/Mochi.app"
