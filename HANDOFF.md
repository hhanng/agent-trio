# Handoff: Agent Trio

Updated Dec 29, 2026. Read `README.md` for what the three agents do.

## State

- All 40 tests pass on Han's Mac (Python 3.11.4). The three demos last ran on Dec 28, before `app/` was added.
- `TRAIN.md` was followed on Dec 28 with real Gemini runs. Scores are in `evals/results.md`:

| Set | Run | Precision | Recall |
|---|---|---|---|
| dev | baseline | 1.00 | 1.00 |
| test | baseline | 1.00 | 0.90 |
| test | final | 1.00 | 0.90 |

- Each row is 3 runs with `gemini-3.8-flash`, and all 3 runs scored the same.
- The repo agent was not changed. Dev was already perfect, so no improvement round could raise its score. "final" is the same agent as "baseline".
- Which bug is missed on test was deliberately not looked at. Keep it that way.
- The desktop app (`app/`, `Agent Trio.command`, `tests/test_app.py`) was added by another session at about 5 PM on Dec 28. Its tests pass, but the session that wrote this file did not review or open it.
- There is no git repository yet, so nothing can be undone with git. See task 3.

## Next step

Task 5: build a harder dev set. Then ask Han before running a new baseline and up to 5 improvement rounds, as in `TRAIN.md`. Han has not yet approved this work or its API runs.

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
