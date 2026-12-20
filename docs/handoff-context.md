# CONTEXT: Handoff v2 (carried over from a previous chat)

Last updated: 2026-12-20. Paste this whole file into a new chat to continue.

## Who / how

- I'm Tahsin. For Handoff I want to learn and build it myself: teach concepts while we build, small steps, one concept per step, short sentences (caveman-lite style is fine). Review my code; don't just write it unless I ask.
- Code delivery when you do write code: give a git diff file, then `git add` the changes (so the next diff has only fresh changes). Never commit. I apply diffs locally and push.
- Be honest. Don't claim tests passed without running them, and say where they ran (Linux sandbox vs my Windows machine). Informal, concise.
- Say plainly which parts of the project are written by AI. I keep `AI_INVOLVEMENT.md` for that.

## Project

- Handoff v2 = a rebuilt, modular agent harness for Windows. Repo: https://github.com/Tahsin2155/handoff, branch `handoffv2` (v1 history is on `main`).
- The model gets a full environment: computer use through Vercel Labs `agent-desktop` + `agent-browser` (standalone `.exe` binaries called from Python, no Node), plus shell, file read/write in a working dir, and memory/preferences tools.
- Dropping the old Gemini computer-use action loop. Gemini Live API (function calls answered by call id) is planned for later, after the new architecture works. The model client sits behind an interface so Interactions vs Live is swappable.
- Tool preference order for the system prompt: shell/files > browser > desktop accessibility tree > screenshot (vision) as last fallback.

## Architecture (dependencies point one way)

```
__main__            entry point
   |
core/orchestrator   the loop: ask model -> run tool calls -> feed results back
core/context        system prompt, memory, history
   |                          |
model/*             tools/registry -> tools/middleware -> tools/<one file per tool>
(ModelClient)                                                  |
                                              hands.py  (runs the .exe binaries)
```

- `contract.py`: shared `ToolSpec` and `Result`.
- `hands.py`: low-level subprocess layer. Knows nothing about `Result`, tools or the model. Has its own `RunResult`. `tools/desktop.py` and `tools/browser.py` will be thin wrappers that translate `RunResult` into `Result`.
- `tools/middleware.py`: wraps every tool call. Error catching first; later the confirm gate for risky tools, output truncation, timing and logs.
- Safety: file tools are confined to the working dir. Shell can bypass that, so confirmation is enforced in middleware too.

## Repo state (2026-12-20)

Written and tested:

- `src/handoff/hands.py`: `RunResult(exit_code, error, stdout, stderr)` and `run(binary, *args, timeout=5.0)`. Uses `Popen` + `communicate`, UTF-8 with `errors="replace"`. Never raises: a missing binary or a timeout is reported in `error`, with `exit_code=None`. On timeout the whole process tree is killed with `taskkill /F /T /PID`. (I wrote it.)
- `src/handoff/contract.py`: `Result(ok, output="", error=None)` and `ToolSpec(name, description, parameters, run, risky=False)`. (I wrote it.)
- `src/handoff/tools/registry.py`: `ToolRegistry` with `register` (raises `ValueError` on a duplicate name), `get` (returns `None` if unknown) and `call(name, args)`. An unknown tool returns a failed `Result` that lists the registered names; otherwise it returns `middleware.execute(spec, args)`. (I wrote it.)
- `src/handoff/tools/middleware.py`: `execute(spec, args) -> Result` runs `spec.run(**args)`. Any `Exception` becomes `Result(ok=False, error="<ExceptionName>: <message>")`. `KeyboardInterrupt` is not caught. Only the error catching is written; the confirm gate, truncation, timing and logs are not. (I wrote it.)
- `src/handoff/model/base.py`: `ToolCall(call_id, name, args)`, `ModelReply(text="", tool_calls=[])`, `ToolResponse(call_id, result)`, `TurnInput(text="", tool_responses=[])`, and the `ModelClient` Protocol with `generate(turn: TurnInput) -> ModelReply`. (I wrote it.)
- `src/handoff/model/fake_model.py`: `FakeModel(model_replies)`. Copies the list, records every `TurnInput` in `.turns`, returns the scripted replies in order, raises `RuntimeError("No more scripted replies available.")` when they run out. (I wrote it.) The empty placeholder `tests/fake_model.py` was removed.
- Tests: `tests/test_hands.py` (8, written by Claude), `tests/test_registry.py` (6, a `registry` fixture and a `make_echo()` helper, written by me), `tests/test_model_base.py` (1, me), `tests/test_fake_model.py` (3, me).
- Test runs: Claude's Linux sandbox on 2026-12-20 gave 15 passed, 3 skipped (the three timeout tests that need Windows `taskkill`). On my Windows machine everything passed after the middleware step. I have not yet reported a Windows run that includes `model/base.py`, `fake_model.py` and their tests.

Empty files (planned): `config.py`, `core/orchestrator.py`, `core/context.py`, `model/interactions.py`, `tools/files.py`, `tools/shell.py`, `tools/desktop.py`, `tools/browser.py`, `tools/screenshot.py`, `tools/memory.py`, `ui/dialogs.py`, and a stray empty `scratch.py`.

Docs: `README.md` and `AI_INVOLVEMENT.md` match this state. Claude rewrote `AI_INVOLVEMENT.md` on 2026-12-20, at my request: it is written from Claude's point of view, with me in the third person, and it says who typed what and where the design came from.

Setup: `pip install -e ".[dev]"`, then `pytest`. pyproject has no runtime dependencies yet (`google-genai` and `python-dotenv` come later).

## Build order

1. [x] `hands.py`
2. [x] `contract.py`
3. [x] `tools/registry.py`
4. [x] echo tool: no real tool file, it stays as `make_echo()` in `tests/test_registry.py`
5. [x] the model interface (`model/base.py`) and `model/fake_model.py`
6. [ ] minimal `core/orchestrator.py` against the fake model (next)
7. [ ] the rest of `tools/middleware.py` (error catching is done), then real tools one by one: files, shell, desktop, browser, screenshot, memory
8. [ ] 5-task benchmark
9. [ ] Gemini Live API experiment

## Decisions so far, and why

- Two result types: `RunResult` is `hands.py`'s own language; `Result` is what every tool returns to the model. Wrappers translate between them, so `hands.py` never depends on the tool layer.
- `exit_code=None` when the program never produced one (missing binary, timeout). `-1` could be mistaken for a real exit code. Rule: if `error` is not `None`, the program never ran properly; otherwise read `exit_code`.
- A non-zero exit code is data, not an exception. Error notes are short, because the model reads them.
- Duplicate tool names raise `ValueError` at registration, so a clash fails at startup instead of silently overwriting.
- An unknown tool name returns a failed `Result` (listing valid names) instead of raising, so the model can correct itself and the loop survives.
- Convention: `ok=True` means `error is None`; `ok=False` means `error` holds the reason. Python doesn't enforce this.
- Middleware catches broad `Exception` on purpose: a tool is arbitrary code, we can't list what it raises, and we report the error to the model instead of fixing it. The error text keeps both the exception name and the message, because the model needs the message to retry correctly. The RuntimeError test checks both.
- Echo is test scaffolding, so there is no `tools/echo.py` (the model would see it in its tool list and waste tokens). `make_echo()` stays in `tests/test_registry.py`; move it to `tests/conftest.py` once a second test file needs it.
- One way to say "empty": `text` is `""` and `tool_calls` is `[]`, never `None`. The orchestrator can then write `if reply.tool_calls:` with no `None` checks. A list default needs `field(default_factory=list)`, because a plain `[]` would be shared by every instance (dataclasses refuse it with a `ValueError`).
- `ModelClient` only describes what changes each turn. Setup (system prompt, memory, tool list) goes in the client's constructor. History is not our job: the client chains turns itself (Interactions: previous interaction id). `generate` gets only the new input, either user text or tool results.
- `FakeModel` is a script plus a recorder, so tests can check what the orchestrator sent. It copies the list it is given (so it never empties the caller's list) and raises `RuntimeError` when the script runs out: the call is valid, the fake just can't answer.

## Where we are: next task (orchestrator loop, step 6)

Plain-words plan first, then I write `core/orchestrator.py` and tests against `FakeModel`; Claude reviews.

1. Send the user's text to the model as `TurnInput(text=...)`.
2. If the `ModelReply` has `tool_calls`, run each through `registry.call`, wrap each answer as `ToolResponse(call_id, result)`, send them back as `TurnInput(tool_responses=[...])`, and ask again.
3. If it has none, stop and return the text.

Two questions I still owe an answer to (in plain words, before any code):

- What protects the loop if the model never stops calling tools?
- What should `run(...)` return: only the final text, or something richer (a test may want the tool calls made, the number of turns, why it stopped)?

Tests use `FakeModel`: script the replies, then assert on `fake.turns`.

## Small follow-ups (not urgent)

- Type the registry dict: `self._tools: dict[str, ToolSpec] = {}`.
- `middleware.py`: `{str(e)}` is redundant in an f-string, `{e}` is enough.
- `FakeModel.generate(self, turn)` has no `TurnInput` hint and `self.turns` has no type. Add them so a type checker can confirm `FakeModel` matches `ModelClient` (Protocols are not enforced at runtime; mypy was not run on the repo).
- `tests/test_fake_model.py`: fix the typo `test_roder_recording`; in `test_exhausted_script` put the first `generate` call outside the `pytest.raises` block; no test checks that the turn of the failing call is still recorded in `turns`.
- `tests/test_model_base.py`: remove the unused `import pytest`; assert the intent as `reply2.tool_calls == []`.
- `tests/test_registry.py`: 3 lines have trailing whitespace.
- `scratch.py` is an empty tracked file: delete it or git-ignore it.
- `hands.py` after a timeout: we never call `communicate()` again after `taskkill`, so the pipes are not closed explicitly and partial output is lost. Could call it once the tree is dead.
- Browser launches may need a longer timeout than the 5.0 default; the browser wrapper can pass its own.
- The three timeout tests in `test_hands.py` skip when `taskkill` is missing, so they only run on Windows. Claude verified their logic in a Linux sandbox using a fake `taskkill`, not the real one.

## Where we stopped

Step 5 is finished (model interface and fake model, reviewed, tests pass in Claude's Linux sandbox). We then synced Claude's repo copy to my diff and updated `README.md`, `AI_INVOLVEMENT.md` and this file. Next: I commit and push locally, then we start step 6 with the two questions above.
