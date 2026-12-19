# Handoff v2

Handoff v2 is a modular agent harness for Windows: it gives an AI model a working environment (shell, files, a browser, the desktop) and runs the loop of *ask the model, run its tool calls, feed the results back*.

**Status: early.** Only `hands.py` and its tests are written. Every other module exists as an empty file. This README describes what each file *will* do, and marks what is actually done.

Handoff v1 (a Gemini computer-use agent) lives on the `main` branch. v2 is a rebuild on the `handoffv2` branch, not a patch of v1.

> How much of this project was written by AI is tracked in [AI_INVOLVEMENT.md](AI_INVOLVEMENT.md).

## Idea

The model gets a full environment instead of a screen to click on. Computer use comes from two standalone Windows binaries, Vercel Labs' `agent-desktop` and `agent-browser`, which Python calls as subprocesses (no Node needed). On top of that the model has a shell, file access in a working directory, and memory/preferences tools.

Tool preference order (to be written into the system prompt):

1. shell and files
2. browser
3. desktop accessibility tree
4. screenshots (vision), as a last fallback

## Architecture

Dependencies point one way: each layer only knows the layers below it.

```
__main__            entry point
   |
core/orchestrator   the loop: ask model -> run tool calls -> feed results back
core/context        system prompt, memory, conversation history
   |                          |
model/*             tools/registry -> tools/middleware -> tools/<one file per tool>
(ModelClient)                                                  |
                                              hands.py  (runs the .exe binaries)
```

Design rules:

- The model sits behind an interface (`ModelClient`), so the Gemini Interactions API can be swapped for the Live API later.
- `hands.py` knows nothing about tools, results or the model. It runs a program and reports what happened.
- Every tool goes through the middleware: confirmation for risky tools, output truncation, error formatting, timing and logs.
- File tools are confined to the working directory. The shell tool can step outside it, so confirmation for risky shell use is enforced in the middleware, not left to the tool.

## Files

Status: **done** = written and tested, **planned** = empty file, behaviour described here is the intent.

| File | Status | What it does / will do |
|---|---|---|
| `src/handoff/__main__.py` | stub | Entry point for `python -m handoff`. Today it only prints "Handoff is ready." Later: load config, build the model client, tool registry and context, and start the orchestrator. |
| `src/handoff/config.py` | planned | Settings in one place: API key (from `.env`), working directory, paths to the agent binaries, timeouts and output-size limits. |
| `src/handoff/contract.py` | planned | The shared types. `ToolSpec` (name, description, parameter schema, risky flag, function to run) and `Result` (`ok`, `output`, `error`). Everything that talks about tools uses these. |
| `src/handoff/hands.py` | **done** | Lowest layer. `run(binary, *args, timeout)` starts a program, captures stdout/stderr as UTF-8, and always returns a `RunResult` (`exit_code`, `error`, `stdout`, `stderr`) instead of raising. A missing binary or a timeout is reported in `error`. On timeout the whole process tree is killed with `taskkill`, so no orphan processes are left behind. |
| `src/handoff/core/orchestrator.py` | planned | The agent loop: send context to the model, run the tool calls it asks for, feed the results back, repeat until the model is done or a limit is hit. |
| `src/handoff/core/context.py` | planned | Builds what the model sees: system prompt, memory and preferences, conversation history. |
| `src/handoff/model/base.py` | planned | The `ModelClient` interface the orchestrator talks to. |
| `src/handoff/model/interactions.py` | planned | `ModelClient` for the Gemini Interactions API. A Live API client is planned later behind the same interface. |
| `src/handoff/tools/registry.py` | planned | Holds all tools, hands their specs to the model, looks a tool up by name and runs it through the middleware. |
| `src/handoff/tools/middleware.py` | planned | Wraps every tool call: confirmation gate for risky tools, output truncation, error formatting, timing and logging. |
| `src/handoff/tools/files.py` | planned | Read and write files inside the working directory only. |
| `src/handoff/tools/shell.py` | planned | Run shell commands. Marked risky, so it needs confirmation. |
| `src/handoff/tools/desktop.py` | planned | Thin wrapper over `hands.py` for `agent-desktop`: read and act on native apps through the accessibility tree. |
| `src/handoff/tools/browser.py` | planned | Thin wrapper over `hands.py` for `agent-browser`: control a browser. |
| `src/handoff/tools/screenshot.py` | planned | Capture the screen for the vision fallback. |
| `src/handoff/tools/memory.py` | planned | Tools for the model to save and read memory and preferences. |
| `src/handoff/ui/dialogs.py` | planned | Tk dialogs used by the middleware to ask the user to confirm a risky action. |
| `tests/test_hands.py` | **done** | Tests for `hands.run`: success, non-zero exit, missing binary, invalid and valid UTF-8, timeout, and killing a grandchild process on timeout. |
| `tests/fake_model.py` | planned | A scripted fake model so the orchestrator loop can be tested without network or API calls. |
| `pyproject.toml` | done | Package metadata. No runtime dependencies yet (`google-genai` and `python-dotenv` will be added when the model client and config are written). `pip install -e ".[dev]"` adds pytest. |
| `AI_INVOLVEMENT.md` | done | Who wrote what, human or AI. |

## Setup

Windows only (the tree-kill on timeout uses `taskkill`, and the agent binaries are Windows `.exe` files). Developed on Python 3.12.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m handoff        # prints: Handoff is ready.
```

The `agent-desktop` and `agent-browser` binaries are not in the repo. They are meant to live in `/bin` (git-ignored) and be downloaded from their GitHub releases. Nothing uses them yet.

## Tests

```powershell
pytest
```

Two tests start a grandchild process and wait a few seconds, so the suite takes several seconds. They are skipped automatically when `taskkill` is not available (Linux/macOS).

## Build order

1. [x] `hands.py`: run the binaries safely
2. [ ] `contract.py`: `ToolSpec` and `Result`
3. [ ] `tools/registry.py`
4. [ ] an echo tool, to test the plumbing
5. [ ] `tests/fake_model.py`
6. [ ] minimal `core/orchestrator.py`, tested against the fake model
7. [ ] `tools/middleware.py`, then the real tools one by one (files, shell, desktop, browser, screenshot, memory)
8. [ ] a 5-task benchmark
9. [ ] Gemini Live API experiment
