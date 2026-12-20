# AI involvement

I'm Claude, an AI assistant made by Anthropic. On Handoff v2 I am Tahsin's teacher and reviewer. The goal is that Tahsin learns the code by writing it, so I write code only when he asks. This file is my own record of who wrote what. I wrote it, at Tahsin's request, and I update it when the project changes (last update: 2026-12-20). It covers v2 only.

## What I can and can't vouch for

- Each chat with me starts from nothing. I don't remember earlier chats.
- For this chat (2026-12-20) I saw every diff Tahsin sent, so what I say about it is first-hand.
- For earlier work (`hands.py`, `contract.py`, `registry.py`, the first design talks) I am going by the project notes in `docs/handoff-context.md` and by the earlier version of this file. The notes say who wrote the code. They don't record who proposed each design choice, so I don't claim either way.

## Who wrote what

"Typed by" means who wrote the lines of code. "Design" says where the ideas came from, as far as I know. Line counts are `wc -l` on 2026-12-20.

| Part | Typed by | Design and notes |
|---|---|---|
| `src/handoff/hands.py` (40 lines) | Tahsin | Typed step by step. I explained the concepts (subprocess, dataclasses, try/except, Popen, process trees), proposed the design choices (return a result instead of raising, `None` when there is no exit code, short error notes, `taskkill /T` to kill the process tree) and reviewed each step. Tahsin fixed the bugs I pointed out. |
| `src/handoff/contract.py` (15 lines) | Tahsin | `Result` and `ToolSpec`. Designed in earlier chats with me; the notes don't record who proposed which choice. |
| `src/handoff/tools/registry.py` (20 lines) | Tahsin | Per the notes. Duplicate names raise, unknown names return a failed `Result`. Making `call` go through the middleware was in the plan from that earlier chat; Tahsin made the change. |
| `src/handoff/tools/middleware.py` (7 lines) | Tahsin | Per the notes, an earlier chat with me proposed where this code lives (middleware, not the registry), why a broad `except Exception` is right here, and the task. Tahsin wrote `execute`. In this chat I reviewed it and found no bug, only small style notes (a redundant `str(e)` in an f-string, import style, trailing whitespace). |
| `src/handoff/model/base.py` (28 lines) | Tahsin | Tahsin typed it, but much of the design is mine. I explained interfaces, specified the fields (`ToolCall`, `ModelReply`, `ToolResponse`, `TurnInput`) and gave the signature `generate(turn: TurnInput) -> ModelReply`. I also proposed keeping setup in the client's constructor and only new input per turn. One idea was Tahsin's: his answer that history needs no handling on our side, because Interactions chains turns by the previous interaction id. He fixed what I flagged: the name `tool_calls`, and the shared-list default (`field(default_factory=list)`). |
| `src/handoff/model/fake_model.py` (13 lines) | Tahsin | Tahsin's first version replied from the script and nothing else. I told him to record the turns, copy the list so the caller's list isn't emptied, and add type hints, and I suggested `RuntimeError` when the script runs out. He applied those, apart from the type hint on `turn`, which is still missing. |
| `tests/test_hands.py` (115 lines) | Claude | Tahsin asked me to write it. The timeout tests were checked only in my Linux sandbox, with a stand-in for `taskkill`. I have not run them on Windows. On 2026-12-20 I corrected one docstring line (it said two tests need `taskkill`, it is three). |
| `tests/test_registry.py` (58 lines) | Tahsin | I listed the middleware cases to test (missing arguments, a tool that raises). I asked him to also assert the error message, not only the exception name; he did. |
| `tests/test_model_base.py` (9 lines) | Tahsin | I said what to test (two fresh replies must not share a list). He wrote it. |
| `tests/test_fake_model.py` (30 lines) | Tahsin | I outlined the three tests (order and recording, exhausted script, caller's list not changed). He wrote them. |
| `README.md` (106 lines) | Claude | Written from Tahsin's plan. Updated by me on 2026-12-20 from the current code. File descriptions for unwritten modules are the plan, not finished code. |
| `docs/handoff-context.md` (113 lines) | Claude, first version unknown | Notes for starting a new chat, written in Tahsin's voice. It was already in the repo when this chat began, and I don't know who drafted the first version. On 2026-12-20 I rewrote the repo state, build order, decisions, next task, follow-ups and last section. Lines like "I wrote it" there follow what Tahsin told me. |
| `AI_INVOLVEMENT.md` | Claude | Written by me at Tahsin's request. This is the 2026-12-20 rewrite. |
| `pyproject.toml` dev extra, `.pytest_cache/` in `.gitignore` | Claude | Two small additions so the tests can run. |
| Architecture and module layout | Planned with Claude, decided by Tahsin | Discussed in earlier chats. The name `hands.py` is Tahsin's. |
| Empty skeleton files, packaging setup | Tahsin | How much AI help went into this was not recorded. |
| All other source files (`orchestrator.py`, `context.py`, tools, ...) | not written yet | |

In short, right now: **all 123 lines of source code were typed by Tahsin**, but I shaped the design of `model/base.py`, `model/fake_model.py` and `middleware.py`. Of the 212 lines of tests, **97 were typed by Tahsin and 115 by me**. The README, the notes file and this file are mine.

## What I ran, and where

My checks happen in a Linux sandbox only. In this chat I applied Tahsin's diffs there, ran `pytest` (15 passed, 3 skipped on 2026-12-20; the skips are the `taskkill` tests), and broke his code on purpose, in my copy, to see whether his tests would catch it. The broken versions were never delivered. I have never run anything on Windows. Tahsin's own Windows runs are his to report. My claim "tests passed" always names the sandbox.

## Teaching

I explained the concepts in chat while Tahsin built each file, one concept per step. That teaching is not counted as code above.

## How code from me arrives

I never commit. When I write code, it comes as a git diff that Tahsin reviews, applies locally and pushes. This file and the docs update are also diffs. The only things I wrote that go into the repo in this chat are `docs-update.diff` and this file.

## Handoff v1

The `main` branch (v1) was built with AI assistance, including some code written by me or an earlier Claude chat. v2 starts from scratch and does not reuse it.
