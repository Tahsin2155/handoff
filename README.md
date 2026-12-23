# Handoff v2

Handoff v2 is a modular agent harness for Windows: it gives an AI model a working environment (shell, files, a browser, the desktop) and runs the loop of *ask the model, run its tool calls, feed the results back*.

**Status: early.** Written and tested: `hands.py`, the tool contract and registry, the error-catching part of the middleware, the model interface with a scripted fake model, the Gemini Interactions client, the orchestrator loop (with two known gaps) and two file tools (`read_file`, `tree_dir`). You can try it with `scripts/interaction_echo.py`. Context, config, the other tools, the UI and a real entry point are not written yet. This README describes what each file does or *will* do, and marks which is which.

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

- The model sits behind an interface (`ModelClient`), so the Gemini Interactions API can be swapped for the Live API later. Each turn the orchestrator hands it only the new input (`TurnInput`: user text and/or tool results) and gets a `ModelReply` back (text and/or tool calls). Conversation history is not rebuilt by us; the client chains turns itself (for Interactions, through the previous interaction id).
- `hands.py` knows nothing about tools, results or the model. It runs a program and reports what happened.
- Every tool goes through the middleware: confirmation for risky tools, output truncation, error formatting, timing and logs. So far only error catching is written.
- File tools are confined to the working directory. The shell tool can step outside it, so confirmation for risky shell use is enforced in the middleware, not left to the tool.

## Files

Status: **done** = written and tested, **partial** = some of it is written and tested, the rest is the intent, **planned** = empty file, behaviour described here is the intent.

| File | Status | What it does / will do |
|---|---|---|
| `src/handoff/__main__.py` | stub | Entry point for `python -m handoff`. Today it only prints "Handoff is ready." Later: load config, build the model client, tool registry and context, and start the orchestrator. |
| `src/handoff/config.py` | planned | Settings in one place: API key (from `.env`), working directory, paths to the agent binaries, timeouts and output-size limits. |
| `src/handoff/contract.py` | **done** | The shared types: `ToolSpec` (name, description, parameter schema, function to run, risky flag) and `Result` (`ok`, `output`, `error`). A `ToolSpec` with a malformed parameter schema raises `ValueError` when it is created. |
| `src/handoff/hands.py` | **done** | Lowest layer. `run(binary, *args, timeout)` starts a program, captures stdout/stderr as UTF-8, and always returns a `RunResult` (`exit_code`, `error`, `stdout`, `stderr`) instead of raising. A missing binary or a timeout is reported in `error`. On timeout the whole process tree is killed with `taskkill`, so no orphan processes are left behind. |
| `src/handoff/core/orchestrator.py` | partial | The agent loop: send the user's text to the model, run the tool calls it asks for, feed the results back, repeat until it answers in text. At most `max_tool_calls` (default 20) tool calls per `run()`; extra calls get a failed result. Known gaps: an empty reply crashes it, and a model that keeps asking for tools after the limit keeps the loop going. |
| `src/handoff/core/context.py` | planned | Builds what the model sees: system prompt, memory and preferences, conversation history. |
| `src/handoff/model/base.py` | **done** | The model interface and the data that crosses it. `ModelClient` (a `Protocol` with one method, `generate(turn) -> ModelReply`), `TurnInput` (user text and/or `ToolResponse` list), `ToolResponse` (a `call_id`, the tool `name` and a `Result`), `ModelReply` (text and a list of `ToolCall`) and `ToolCall` (`call_id`, `name`, `args`). An empty text is `""` and no tool calls is `[]`, never `None`. |
| `src/handoff/model/fake_model.py` | **done** | `FakeModel`: a scripted model for tests, no network. It returns the `ModelReply` objects it was given, in order, records every `TurnInput` it receives in `turns`, and raises `RuntimeError` when the script runs out. |
| `src/handoff/model/gemini_client.py` | **done** | `GeminiClient`, a `ModelClient` for the Gemini Interactions API (Beta), plus pure functions that translate results, turn input, replies and tool declarations. Given a real `genai.Client`, `generate` calls the live API. It chains turns by interaction id and re-sends the tools and system instruction each turn. A Live API client is planned later behind the same interface. |
| `src/handoff/tools/registry.py` | **done** | `ToolRegistry`: `register` a `ToolSpec` (a duplicate name raises `ValueError`), `get` one by name, `list_tools()`, and `call(tool_call)`, which runs a `ToolCall` through the middleware. An unknown name returns a failed `Result` that lists the registered tools. |
| `src/handoff/tools/middleware.py` | partial | `execute(spec, args)` runs a tool and turns any exception (wrong arguments, a tool that crashes) into a failed `Result` with the exception name and message, so the agent loop survives. Planned: confirmation gate for risky tools, output truncation, timing and logging. |
| `src/handoff/tools/files.py` | partial | `read_file` and `tree_dir` (folder tree, depth up to 5), both confined to the working folder. Writing files is planned. |
| `src/handoff/tools/shell.py` | planned | Run shell commands. Marked risky, so it needs confirmation. |
| `src/handoff/tools/desktop.py` | planned | Thin wrapper over `hands.py` for `agent-desktop`: read and act on native apps through the accessibility tree. |
| `src/handoff/tools/browser.py` | planned | Thin wrapper over `hands.py` for `agent-browser`: control a browser. |
| `src/handoff/tools/screenshot.py` | planned | Capture the screen for the vision fallback. |
| `src/handoff/tools/memory.py` | planned | Tools for the model to save and read memory and preferences. |
| `src/handoff/ui/dialogs.py` | planned | Tk dialogs used by the middleware to ask the user to confirm a risky action. |
| `tests/test_hands.py` | **done** | Tests for `hands.run`: success, non-zero exit, missing binary, invalid and valid UTF-8, timeout, and killing a grandchild process on timeout. |
| `tests/test_registry.py` | **done** | Registry tests: calling and listing tools, duplicate and unknown names, plus the middleware cases (missing arguments, a tool that raises). |
| `tests/test_orchestrator.py` | **done** | A plain reply, one tool call then text, and the tool-call limit, all with `FakeModel`. |
| `tests/test_files.py` | **done** | `read_file` and `tree_dir`, including paths that try to leave the working folder. |
| `tests/conftest.py` | **done** | Shared echo tool and registry fixture. |
| `scripts/interaction_echo.py` | done | Chat with the agent in a terminal using the file tools on `workspace/`. Calls the live API. |
| `tests/test_contract.py` | **done** | Parameter schema validation in `ToolSpec`. |
| `tests/test_gemini_client.py` | **done** | The translation functions, with fakes and with captured real responses from `tests/fixtures/`. |
| `tests/test_gemini_generate.py` | **done** | `GeminiClient.generate` against a faked SDK. |
| `scripts/probe_interactions.py` | done | Manual probe of the live API. Needs `GEMINI_API_KEY`. |
| `tests/test_model_base.py` | **done** | Two fresh `ModelReply` objects must not share one `tool_calls` list. |
| `tests/test_fake_model.py` | **done** | `FakeModel` returns replies in order and records turns, raises when the script is exhausted, and does not change the list it was given. |
| `pyproject.toml` | done | Package metadata. One runtime dependency, `google-genai==3.12.0` (`python-dotenv` comes with config). `pip install -e ".[dev]"` adds pytest. |
| `AI_INVOLVEMENT.md` | done | Who wrote what, human or AI. |

## Setup

Windows only (the tree-kill on timeout uses `taskkill`, and the agent binaries are Windows `.exe` files). Developed on Python 3.12.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m handoff        # prints: Handoff is ready.
```

To try the agent, create a `workspace/` folder (git-ignored), set your Gemini API key (`GEMINI_API_KEY`) and run:

```powershell
python scripts/interaction_echo.py
```

The `agent-desktop` and `agent-browser` binaries are not in the repo. They are meant to live in `/bin` (git-ignored) and be downloaded from their GitHub releases. Nothing uses them yet.

## Tests

```powershell
pytest
```

The three timeout tests in `test_hands.py` need Windows `taskkill`, and two of them start a grandchild process and wait a few seconds, so on Windows the suite takes several seconds. On Linux/macOS those three are skipped automatically, so they have only been run for real on Windows.

## Build order

1. [x] `hands.py`: run the binaries safely
2. [x] `contract.py`: `ToolSpec` and `Result`
3. [x] `tools/registry.py`
4. [x] an echo tool, to test the plumbing: no real tool file, it lives as `make_echo()` in `tests/conftest.py`
5. [x] the model interface (`model/base.py`) and `model/fake_model.py`
6. [x] `model/gemini_client.py`: the real Gemini Interactions client (built before the orchestrator so the interface fits the API's response format)
7. [x] minimal `core/orchestrator.py`, tested against the fake model, with a per-run limit on tool calls
8. [ ] the real tools one by one (files in progress, then shell, desktop, browser, screenshot, memory) and the rest of `tools/middleware.py`
9. [ ] a 5-task benchmark
10. [ ] Gemini Live API experiment
