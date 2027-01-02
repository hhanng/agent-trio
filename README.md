# Agent Trio

Three AI agents on one hand-written agent loop. No LangChain, no CrewAI.

| Agent | What it does | Main skill |
|---|---|---|
| **browser** | Opens a real browser, clicks, fills forms, downloads files | Computer use, human approval |
| **repo** | Reads a code repo and writes a bug report | Coding agent, evals |
| **debate** | Proposer and Critic argue, then a Judge decides | Multi-agent |

## Demo

![Animated tutorial: how agent-trio works](demo.gif)

## How it works

```mermaid
flowchart LR
    G[Goal] --> M[AI model]
    M -->|picks a tool| R{Risky?}
    R -->|yes| H[Ask the human]
    R -->|no| T[Run the tool]
    H -->|approved| T
    H -->|refused| M
    T -->|result or error| M
    M -->|no more tools| D[Final answer]
```

The loop is in `core/loop.py`. Each agent is that loop plus a system prompt and a few tools.

## Setup

```bash
./setup.sh
```

Then put your Gemini API key in `.env`. The demos work without a key.

## Try the demos

```bash
.venv/bin/python main.py browser --demo
.venv/bin/python main.py repo --demo
.venv/bin/python main.py debate --demo
```

Demo answers are scripted. They show the loop and the tools, not how smart the model is.

## Use them for real

```bash
.venv/bin/python main.py browser "Go to news.ycombinator.com and give me the top 3 stories"
.venv/bin/python main.py repo ~/projects/my-app --since "7 days ago"
.venv/bin/python main.py debate "Should I learn PyTorch or build more agents this month?"
```

## Desktop app

Double-click `Agent Trio.app` (a copy is in `app/`). It starts `app/server.py`, which only this computer can reach, and opens a window. Closing the window stops it after about 20 seconds.

## Safety

- The browser agent asks before it presses buttons, downloads files or moves to a new site.
- It refuses to fill fields that look like passwords, one-time codes or card details.
- The repo agent can only read code. It skips `.env` and key files, and hides common API key formats.
- A bug report is rejected if the quoted code is not on the line it names.
- Code, pages and questions are sent to the Gemini API. Check Google's data terms before using private code.

These checks lower the risk but do not remove it. Watch the browser while it works.

## Eval

```bash
.venv/bin/python main.py eval --set dev --runs 3 --note "baseline"
```

| Set | Planted bugs | Use it for |
|---|---|---|
| mini | 5 | Quick check |
| dev | 10 | Original dev set |
| dev_hard | 15 | Harder dev set (cross-file bugs, fewer docstring hints, more clean files) |
| clean | 0 | Zero-bug project to catch false alarms |
| test | 10 | The final score only |

Precision is how many of its reports were real. Recall is how many planted bugs it found. Real runs are added to `evals/results.md`.

### Results (`gemini-3.8-flash`, 3 runs per row, Dec 28–29, 2026)

| Set | Version | Precision | Recall | Spread (min–max recall) |
|---|---|---|---|---|
| dev | baseline | 1.00 | 1.00 | 1.00–1.00 |
| clean | baseline | 1.00 | 1.00 | 1.00–1.00 (0 false alarms) |
| dev_hard | baseline | — | — | failed (`max_steps=40` on run 1, 6/15 reported) |
| dev_hard | round 1 (batch tool calls) | 1.00 | 0.73 | 0.67–0.80 |
| dev_hard | round 2 (+ subtle bug checklist) | 1.00 | 0.98 | 0.93–1.00 |
| dev_hard | round 3 (+ stop promptly when clean) | 1.00 | 0.98 | 0.93–1.00 |
| clean | round 3 (final) | 1.00 | 1.00 | 1.00–1.00 (0 false alarms) |
| test | baseline | 1.00 | 0.90 | 0.90–0.90 |
| test | final (after round 3) | 1.00 | 0.90 | 0.90–0.90 |

What improved the score:
1. **Batching tool calls in `SYSTEM`** let the agent finish the 22-file `dev_hard` repo in 7–21 steps instead of hitting `max_steps=40`.
2. **Adding a general subtle-bug checklist** (boundaries, rounding/remainder, date/timezone, untrusted-input security, cross-file contracts) raised `dev_hard` recall from **0.73 to 0.98** with **1.00 precision**.
3. **Telling the agent to stop promptly when code looks clean** prevented `504 DEADLINE_EXCEEDED` overthinking timeouts on the 0-bug `clean` set while keeping `dev_hard` at 0.98 recall. The held-out `test` score stayed at 1.00 precision / 0.90 recall (no overfitting to `test`).

`tests/test_eval_sets.py` and `tests/test_harder_eval.py` prove that every planted bug really breaks something and every clean file works. To improve the agent further, see `TRAIN.md`.

## Tests

```bash
.venv/bin/python -m pytest
```
