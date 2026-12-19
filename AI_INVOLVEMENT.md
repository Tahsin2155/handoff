# AI involvement

Handoff v2 is built by Tahsin with Claude (an AI assistant by Anthropic) as teacher and reviewer. The goal is that Tahsin learns the code by writing it, so Claude writes code only when asked. This file says plainly who wrote what. It covers v2 only, and is updated as the project grows (last update: 2026-12-19).

## Who wrote what

| Part | Written by | Notes |
|---|---|---|
| `src/handoff/hands.py` (41 lines) | Tahsin | Typed step by step. Claude explained the concepts (subprocess, dataclasses, try/except, Popen, process trees), proposed the design choices (return a result instead of raising, `None` when there is no exit code, short error notes, `taskkill /T` to kill the process tree) and reviewed each step. Tahsin fixed the bugs Claude pointed out. |
| `tests/test_hands.py` (115 lines) | Claude | Tahsin asked Claude to write it. The tree-kill tests were checked only in Claude's Linux sandbox, with a stand-in for `taskkill`. They have not been run by Claude on Windows. |
| `README.md` | Claude | Written from Tahsin's plan. The file descriptions for unwritten modules are the plan, not finished code. |
| `AI_INVOLVEMENT.md` | Claude | Written at Tahsin's request. |
| `pyproject.toml` dev extra, `.pytest_cache/` in `.gitignore` | Claude | Two small additions so the tests can run. |
| Architecture and module layout | Planned with Claude, decided by Tahsin | Discussed in earlier chats. The name `hands.py` is Tahsin's. |
| Empty skeleton files, packaging setup | Tahsin | How much AI help went into this was not recorded. |
| All other source files (`contract.py`, `orchestrator.py`, tools, ...) | not written yet | |

In short, right now: **all 41 lines of source code are Tahsin's, and all 115 lines of tests plus the docs are Claude's.**

## Teaching

Claude explained the concepts in chat while Tahsin built `hands.py`. That teaching is not counted as code above.

## How code from Claude arrives

Claude never commits. Code from Claude comes as a git diff that Tahsin reviews, applies locally and pushes.

## Handoff v1

The `main` branch (v1) was built with AI assistance, including some code written by Claude. v2 starts from scratch and does not reuse it.
