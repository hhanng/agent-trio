| Date | Set | Model | Runs | Precision | Recall | Note |
|---|---|---|---|---|---|---|
| 2026-12-28 16:49 | dev | gemini-3.8-flash | 3 | 1.00 | 1.00 | baseline |
| 2026-12-28 16:49 | test | gemini-3.8-flash | 3 | 1.00 | 0.90 | baseline |
| 2026-12-28 16:54 | test | gemini-3.8-flash | 3 | 1.00 | 0.90 | final |
| 2026-12-29 09:39 | clean | gemini-3.8-flash | 3 | 1.00 | 1.00 | baseline |
| 2026-12-29 09:45 | dev_hard | gemini-3.8-flash | 3 | 1.00 | 0.73 | round 1: batch tool calls and skip redundant reads |
| 2026-12-29 09:52 | dev_hard | gemini-3.8-flash | 3 | 1.00 | 0.98 | round 2: subtle bug checklist |
| 2026-12-29 10:30 | clean | gemini-3.8-flash | 3 | 1.00 | 1.00 | round 3: stop promptly when code is clean |
| 2026-12-29 10:36 | dev_hard | gemini-3.8-flash | 3 | 1.00 | 0.98 | round 3: stop promptly when code is clean |
| 2026-12-29 10:39 | test | gemini-3.8-flash | 3 | 1.00 | 0.90 | final (after round 3) |
