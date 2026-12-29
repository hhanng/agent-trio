# Handoff: Agent Trio

Updated Dec 29, 2026. Read `README.md` for what the three agents do.

## State

- All 49 tests pass on Han's Mac (Python 3.11.4): 40 original tests + 9 new tests in `tests/test_harder_eval.py`.
- Local git repository is initialized (`main` branch, no remote). `.env`, `.venv/`, `reports/`, `downloads/` are ignored.
- Tasks 1, 2, 3, 4, and 5 are complete. Real Gemini eval scores (`gemini-3.8-flash`, 3 runs per row) are logged in `evals/results.md` and summarized in `README.md`:

| Set | Run | Precision | Recall |
|---|---|---|---|
| dev | baseline | 1.00 | 1.00 |
| clean | baseline | 1.00 | 1.00 |
| dev_hard | baseline | — | — (hit `max_steps=40`) |
| dev_hard | round 1 (batch tool calls) | 1.00 | 0.73 |
| dev_hard | round 2 (+ subtle bug checklist) | 1.00 | 0.98 |
| dev_hard | round 3 (+ stop promptly when clean) | 1.00 | 0.98 |
| clean | round 3 (final) | 1.00 | 1.00 |
| test | baseline | 1.00 | 0.90 |
| test | final (after round 3) | 1.00 | 0.90 |

- Which bug is missed on `test` was deliberately ignored and never used to tune the prompt.
- The desktop app (`app/`, `Agent Trio.command`, `tests/test_app.py`) was added by another session on Dec 28; its tests pass.

## Next step

Task 6: test whether the debate agent helps vs a single model call on ~10 questions with a clear best answer (ask Han before real Gemini API runs in a new session), OR Task 7 (JSONL run logging), OR build the 24/7 macOS Menu Bar wrapper for Agent Trio.

## Rules from the owner

- Explain in Vietnamese. Write code, docs and commits in English.
- Commit under Han Han's name only. No Claude author, co-author or session lines.
- Keep the loop hand-written. No LangChain, CrewAI or similar.
- Han must be able to explain every line in an interview. Keep changes small and teach each one.
- Ask before real API runs, and before creating a remote, pushing or publishing.
- Never read, print or commit `.env`. The repo agent sends code to Gemini, so ask before pointing it at a private project.

## Tasks, one at a time

Tasks 1 (eval cannot see this repo's history) and 2 (Python 3.11 check) are done.

### 3. Set up git

Run `git init`, confirm `.env`, `.venv/`, `reports/` and `downloads/` are ignored, then make the first commit. Local only.

### 4. Put the baseline in the README

The runs are done. Copy precision, recall, model, date and the spread between runs into the README.

### 5. Make the eval harder

The current dev set has 7 files and 87 lines, and its docstrings often state the correct behaviour. Add bugs that span two files, fewer docstring hints, more clean files, and one clean project where the right answer is zero bugs. `score()` in `agents/repo_watch.py` divides by the number of answers, so it needs a change before it can score a project with none. Prove each new bug is real with a test, as `tests/test_eval_sets.py` does, but put the new tests in a separate file so nobody has to open that one.

### 6. Test whether the debate helps

Compare the debate agent with one single model call on about 10 questions with a clear best answer. If the debate does not win, say so in the README. That is still a good result to talk about.

### 7. Log each run

Save one JSONL file per run with steps, tools, errors, tokens and time. Skip secrets and page text.

## Done when

The README shows a real score, how it was measured, and one change that improved it.
