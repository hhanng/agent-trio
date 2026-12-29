# Task for Claude Code: improve the repo agent

Eval work in HANDOFF.md tasks 1, 2 and part of 5 is already done (temporary copy, history limit, Python 3.11 check, two new bug sets with clean files).

Read README.md, core/loop.py and agents/repo_watch.py first. The goal is a better bug-finding score for the repo agent, measured by evals. Talk to the user in Vietnamese. Keep code and prompts in English.

1. **Setup.** If .venv is missing, run ./setup.sh and fix any macOS problem. Run the tests and all three demos.
2. **API key.** If GEMINI_API_KEY in .env is empty, open .env for the user and wait. Never print, log or commit the key. Never ask for it in chat.
3. **Baseline.** Ask the user once before the first real API run. Then run `main.py eval` on dev and on test, 3 runs each, with `--note "baseline"`. Never use --demo for scores. Do not open test reports, test files or test answers, and do not use the missed-bug list it prints for test.
4. **Improve.** Do up to 5 rounds. In each round, look at missed bugs and false alarms on dev only. Make ONE change to the system prompt or tools, then run dev 3 times. Keep the change only if the average improves. Otherwise undo it. Log every round, including failures, with `--note`.
5. **Final.** Run test 3 times with `--note "final"` and compare with the baseline.

Rules:
- Never put eval answers, file names or bug-specific hints in the prompt.
- Do not change the eval files or answers to raise the score.
- Keep all safety checks and tests passing.
- At a Gemini rate limit, wait, or stop and tell the user.
- Commit or push only if the user asks. Use the user's name only, with no Claude author or co-author lines.

At the end, show a before/after table and explain in simple Vietnamese which change helped and why. Say so plainly if nothing helped or if the difference is small enough to be noise.
