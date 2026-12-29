# Mochi (Personal AI Assistant Module)

Isolated module inside `agent-trio` combining:
1. **Face, real-time voice (Gemini Live) & PC control:** [FatihMakes/Mark-LVIII](https://github.com/FatihMakes/Mark-LVIII) (`mochi/mark-lviii/`, CC BY-NC 4.0 — personal, non-commercial use).
2. **Local brain, long-term memory & daily briefing (Phase 4):** [open-jarvis/openjarvis](https://github.com/open-jarvis/openjarvis) (`mochi/openjarvis/`, Apache 2.0).

Both upstream repositories live in gitignored subfolders with their own Python 3.11 virtual environments so they never mix dependencies, licenses, or secrets with `agent-trio`.

## Interface
`agent-trio` talks to Mochi only through `mochi/bridge.py`:
- `status()` — checks whether Mark LVIII / OpenJarvis venvs and local configs are ready.
- `launch_mark_lviii()` — launches the Mark LVIII HUD/voice app in its isolated `.venv`.

## API Keys & Secrets
- Mark LVIII stores its Gemini API key in `mochi/mark-lviii/config/api_keys.json` (gitignored in both `mochi/mark-lviii/.gitignore` and `agent-trio/.gitignore`).
- Never commit API keys or OAuth tokens.

## Roadmap
- **Phase 0:** Mac M2 hardware, Python 3.11, audio, and disk check.
- **Phase 1:** Mark LVIII installed & verified (voice + app/volume control).
- **Phase 2:** Personalize as **Mochi** (greets Han, Dallas time, morning routine, confirmation for irreversible actions).
- **Phase 3:** Click / global shortcut / wake-word activation (no clap trigger).
- **Phase 4:** OpenJarvis + Ollama small local model (`1.5B–3B` for 8 GB RAM) + Gmail/Calendar read-only briefing.
- **Phase 5:** Route voice/PC tasks to Mark LVIII and memory/briefing tasks to OpenJarvis.
- **Phase 7 (prep):** Local HTTP webhook endpoint for Arduino Uno R4 WiFi sentry & desk robot.
