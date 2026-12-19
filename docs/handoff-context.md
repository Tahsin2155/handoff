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

## Repo state (as of the last commit)

Written and tested:

- `src/handoff/hands.py`: `RunResult(exit_code, error, stdout, stderr)` and `run(binary, *args, timeout=5.0)`. Uses `Popen` + `communicate`, UTF-8 with `errors="replace"`. Never raises: a missing binary or a timeout is reported in `error`, with `exit_code=None`. On timeout the whole process tree is killed with `taskkill /F /T /PID`. (I wrote it.)
- `src/handoff/contract.py`: `Result(ok, output="", error=None)` and `ToolSpec(name, description, parameters, run, risky=False)`. (I wrote it.)
- `src/handoff/tools/registry.py`: `ToolRegistry` with `register` (raises `ValueError` on a duplicate name), `get` (returns `None` if unknown) and `call(name, args)` (unknown tool returns a failed `Result` that lists the registered names; otherwise `spec.run(**args)`). (I wrote it.)
- `tests/test_hands.py` (8 tests, written by Claude) and `tests/test_registry.py` (4 tests, with a `registry` fixture and a `make_echo()` helper, written by me).
- Last full run on my Windows machine: 12 passed. That was before the middleware work.

Empty files (planned): `config.py`, `core/orchestrator.py`, `core/context.py`, `model/base.py`, `model/interactions.py`, `tools/middleware.py`, `tools/files.py`, `tools/shell.py`, `tools/desktop.py`, `tools/browser.py`, `tools/screenshot.py`, `tools/memory.py`, `ui/dialogs.py`, `tests/fake_model.py`.

Docs: `README.md` has a table of every file, but it still marks `contract.py` and `registry.py` as planned and doesn't list `test_registry.py`. `AI_INVOLVEMENT.md` has no rows for `contract.py`, `registry.py` or `test_registry.py` yet (I'm editing it myself).

Setup: `pip install -e ".[dev]"`, then `pytest`. pyproject has no runtime dependencies yet (`google-genai` and `python-dotenv` come later).

## Build order

1. [x] `hands.py`
2. [x] `contract.py`
3. [x] `tools/registry.py`
4. [ ] echo tool. So far it only exists as `make_echo()` inside `tests/test_registry.py`. Decide if a real tool file is needed.
5. [ ] `tests/fake_model.py` (scripted fake model, no network)
6. [ ] minimal `core/orchestrator.py` against the fake model
7. [ ] `tools/middleware.py` (starting now), then real tools one by one: files, shell, desktop, browser, screenshot, memory
8. [ ] 5-task benchmark
9. [ ] Gemini Live API experiment

## Decisions so far, and why

- Two result types: `RunResult` is `hands.py`'s own language; `Result` is what every tool returns to the model. Wrappers translate between them, so `hands.py` never depends on the tool layer.
- `exit_code=None` when the program never produced one (missing binary, timeout). `-1` could be mistaken for a real exit code. Rule: if `error` is not `None`, the program never ran properly; otherwise read `exit_code`.
- A non-zero exit code is data, not an exception. Error notes are short, because the model reads them.
- Duplicate tool names raise `ValueError` at registration, so a clash fails at startup instead of silently overwriting.
- An unknown tool name returns a failed `Result` (listing valid names) instead of raising, so the model can correct itself and the loop survives.
- Convention: `ok=True` means `error is None`; `ok=False` means `error` holds the reason. Python doesn't enforce this.

## Where we are: next task (middleware.py)

A tool called with wrong or missing arguments raises `TypeError` straight out of `registry.call` and would kill the agent loop. I reproduced this. Plan:

1. In `src/handoff/tools/middleware.py`, write `execute(spec: ToolSpec, args: dict) -> Result`. It runs `spec.run(**args)`. On any exception it returns `Result(ok=False, error=...)` with the exception name and message, e.g. `TypeError: ... missing 1 required positional argument: 'text'`.
2. Use a broad `except Exception` here on purpose. A tool is arbitrary code, we can't list what it might raise, and we are reporting the error to the model rather than handling it. It does not catch `KeyboardInterrupt`. Later also log the full traceback for me.
3. `registry.call` keeps the unknown-tool check, then calls `middleware.execute` instead of `spec.run` directly. Dependencies: registry imports middleware, middleware imports only `contract`.
4. Add 2 tests to `tests/test_registry.py`: wrong or missing args gives `ok=False` with `TypeError` in the error; a tool that raises `RuntimeError("boom")` gives `ok=False` with `boom` in the error (use a normal `def` for that tool, since a lambda can't raise).

I write the code; Claude reviews. Paste `middleware.py` and the `pytest` result.

## Small follow-ups (not urgent)

- Fix the indentation inside `make_echo()` in `tests/test_registry.py` (cosmetic).
- Type the registry dict: `self._tools: dict[str, ToolSpec] = {}`.
- `.gitignore` has `*.pyc` twice (harmless).
- `hands.py` after a timeout: we never call `communicate()` again after `taskkill`, so the pipes are not closed explicitly and partial output is lost. Could call it once the tree is dead.
- Browser launches may need a longer timeout than the 5.0 default; the browser wrapper can pass its own.
- The tree-kill tests in `test_hands.py` skip when `taskkill` is missing, so they only run on Windows. Claude verified their logic in a Linux sandbox using a fake `taskkill`, not the real one.
- Update the README status table and `AI_INVOLVEMENT.md`.

## Previous response (paste here)

Paste Claude's latest response or my current `middleware.py` below this line, so the new chat sees exactly where we stopped.
This latest response wasnt replied or worked on

````markdown
The tests look good. Fixture, helper, loosened assert and clear names all done, 12 passed. Cosmetic only: the lines inside `make_echo` aren't indented one level deeper than `return`. It runs fine, but fix it so the file reads cleanly.

**Your answer is right on what matters:** catch it, turn it into `Result(ok=False)`, and tell the model the cause and the message. The model can read "missing argument 'text'" and retry correctly.

One adjustment on **where** the code lives. Remember the architecture:

```
registry  ->  middleware  ->  tool
```

`registry` only looks tools up. `middleware` wraps every call with the shared stuff: error catching now, later the confirm gate for risky tools, output truncation, timing and logs. If you put the `try/except` in `registry.call`, the registry slowly turns into a mix of everything. So `registry.call` will still trigger it, but the catching code goes in `middleware.py`.

**Step 6: catching any error at the tool boundary**

Remember the rule I gave you for `hands.py`: name the exact exception, never a broad `except Exception`, or you hide your own bugs. Here we deliberately break that rule, and here's why it's different:

- In `hands.py` we knew the 2 things that could fail and handled each properly.
- A tool is arbitrary code. We can't list everything it might raise (`TypeError`, `PermissionError`, `KeyError`, ...). And we're not trying to *fix* the error. We're **reporting** it to the model, which can react.
- Bugs aren't hidden: the model sees the error text, and later we'll also log the full traceback for you.

Syntax:

```python
try:
    ...
except Exception as e:
    msg = f"{type(e).__name__}: {e}"
```

- `as e` gives you the error object.
- `type(e).__name__` is its class name, like `"TypeError"`.
- `str(e)` (or `{e}` in an f-string) is its message.
- `except Exception` does **not** catch `KeyboardInterrupt` (Ctrl+C), so you can still stop the program. That's on purpose.

**Your task**

1. In `src/handoff/tools/middleware.py`, write `def execute(spec: ToolSpec, args: dict) -> Result:`. It runs `spec.run(**args)` and, if anything goes wrong, returns `Result(ok=False, error=...)` with the exception name and message.
2. Change `registry.call` to use it instead of calling `spec.run` directly. The "unknown tool" check stays in the registry.
3. Add 2 tests to `test_registry.py`:
   - Calling echo with missing or wrong args gives `ok=False`, and the error mentions `TypeError`.
   - A tool whose function raises `RuntimeError("boom")` gives `ok=False`, and the error contains `"boom"`.

For the second test you need a function that raises. A lambda can't, so define a normal `def` inside the test and use it as `run=`.

Run `pytest` and paste the result. Also paste `middleware.py`.
````