# Agent instructions

Read `HANDOFF.md` first (current state and next task), then `README.md`.

- Talk to Han Han in Vietnamese. Write code, prompts, docs and commits in English.
- Do the work end to end, then give a short report. Ask only before something irreversible, public or paid.
- Ask before real Gemini API runs. Approval given in an earlier session does not carry over.
- Never read, print, log or commit `.env`. Never ask for a key in chat.
- Do not open `evals/test/`, `evals/answers/test.json`, `tests/test_eval_sets.py` or the test-set reports in `reports/`, and ignore the missed-bug list that a test eval prints. They would spoil the final score.
- Never put eval answers, file names or bug-specific hints in the agent's prompt.
- Keep the loop hand-written: no LangChain, CrewAI or similar. Keep changes small enough for Han to explain in an interview.
- Commit or push only when asked, under Han Han's name only, with no AI author or co-author lines.
- Run the tests after every change: `.venv/bin/python -m pytest -q`
