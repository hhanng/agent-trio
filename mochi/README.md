# MOCHI — Han's Personal AI Assistant

An isolated module inside `agent-trio` that pairs a real-time voice/HUD body with a local-first memory & briefing brain.

## Architecture (Phase 5)

```text
           [ Click Menu Bar / Ctrl+Space / Wake Word / Phase 7 Hardware ]
                                       │
                                 mochi/bridge.py
                             (deterministic router)
                        ┌──────────────┴──────────────┐
                        ▼                             ▼
           mochi/mark-lviii/                 mochi/openjarvis/
        Face · Voice · PC Control          Local Brain · Briefing
        (Gemini Live · PyQt6 HUD)          (Ollama qwen2.5:3b)
        • Open Spotify/Chrome/Editor       • Morning digest & memory
        • Volume & window control          • Read-only Gmail/Calendar
        • Confirm gate: shutdown/delete    • Offline Q&A (0 cloud cost)
```

### Routing Rule (no double-answers)
`mochi.bridge.route(request_text)` assigns every request to **exactly one** system:
- **OpenJarvis** owns: `briefing`, `digest`, `email`, `gmail`, `inbox`, `calendar`, `schedule`, `memory`, `recall`, `offline/local`.
- **Mark LVIII** owns: real-time voice conversation, HUD, opening apps, volume, window management, browser control, and desktop actions.

## Daily Usage
- **Click to wake / sleep (no clap trigger):** Click the `🤖` icon on the macOS menu bar → **`Đánh thức / Tắt Mochi (Voice HUD)`**.
  - First wake-up each Dallas day (`America/Chicago`) automatically opens **Claude**, **Antigravity**, **Grok Bot**, **Google Calendar**, and **Gmail**.
  - Clicking again cleanly stops/mutes Mochi.
- **Interrupt:** say **"Mochi, stop"** while it is talking (recognised on the Mac, needs Speech Recognition permission), or press **`ESC`**.
- **Push-to-Talk:** Hold **`Ctrl + Space`** while Mochi's window is focused.
- **Dock app:** `mochi/build_app.sh` builds `/Applications/Mochi.app`.
- **Local brain test (0 API cost):**
  ```bash
  mochi/openjarvis/.venv/bin/jarvis ask --engine ollama --model qwen2.5:3b "Good morning"
  ```
- **Connect Gmail & Google Calendar (read-only first) in OpenJarvis:**
  ```bash
  mochi/openjarvis/.venv/bin/jarvis connect gdrive
  mochi/openjarvis/.venv/bin/jarvis digest --fresh
  ```

## Safety & Secrets
- Irreversible actions (**shutdown, restart, delete file, send message**) require your own yes: spoken right after Mochi asks, or the on-screen **CONFIRM** button (`core/confirm.py`) — the model cannot confirm its own actions.
- All keys and tokens are local-only and gitignored:
  - Mark LVIII Gemini key: `mochi/mark-lviii/config/api_keys.json`
  - OpenJarvis config & OAuth: `~/.openjarvis/`
  - Mochi daily state: `mochi/state.json`

## Roadmap
- **Phase 6 (Cloud 24/7 — skipped for now per Han):** Move OpenJarvis + scheduled briefings to a free/cheap VPS (e.g. Oracle Cloud Always Free ARM or Hetzner CX22) talking to local Mark LVIII over HTTPS + Bearer token.
- **Phase 7 (Hardware Webhook — interface ready):** Start `mochi/webhook.py` on your home LAN so an Arduino Uno R4 WiFi sentry or Furbo desk robot can trigger Mochi:
  ```bash
  MOCHI_WEBHOOK_TOKEN="pick-a-secret" .venv/bin/python mochi/webhook.py
  # Arduino / robot sends:
  # POST http://<mac-lan-ip>:47620/wake
  # Authorization: Bearer <MOCHI_WEBHOOK_TOKEN>
  # {"source": "arduino-sentry", "event": "person_detected"}
  ```

## Credits & Licenses
- **Mark LVIII** by [FatihMakes](https://github.com/FatihMakes/Mark-LVIII) — Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0, personal non-commercial use).
- **OpenJarvis** by [Stanford SAIL / Hazy Research](https://github.com/open-jarvis/openjarvis) — Apache 2.0 License.
- Both upstream repos live in gitignored subfolders with separate Python 3.11 virtual environments.
