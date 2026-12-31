# Handoff v2

Handoff v2 is a modular agent harness for Windows: it gives an AI model a working environment (shell, files, a browser, the desktop) and runs the loop of *ask the model, run its tool calls, feed the results back*.

**Status: working towards v2.0.0 (the first release is command line only, Windows only).** The tools, the agent loop, the system prompt, a `rich` terminal UI and the `python -m handoff` entry point are written. Settings load from `config.json`. Not released yet. This README describes what each file does.

Handoff v1 (a Gemini computer-use agent) lives on the `main` branch. v2 is a rebuild on the `handoffv2` branch, not a patch of v1.

> How much of this project was written by AI is tracked in [AI_INVOLVEMENT.md](AI_INVOLVEMENT.md).

## Idea

The model gets a full environment instead of a screen to click on. Computer use comes from two standalone Windows binaries, Vercel Labs' `agent-desktop` and `agent-browser`, which Python calls as subprocesses (no Node needed). On top of that the model has a shell, file access in a working directory, and memory/preferences tools.

Tool preference order (written into the system prompt):

1. files, then shell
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

- The model sits behind an interface (`ModelClient`), so the Gemini Interactions API could be swapped for another one, such as the Live API. Each turn the orchestrator hands it only the new input (`TurnInput`: user text and/or tool results) and gets a `ModelReply` back (text and/or tool calls). Conversation history is not rebuilt by us; the client chains turns itself (for Interactions, through the previous interaction id).
- `hands.py` knows nothing about tools, results or the model. It runs a program and reports what happened.
- Every tool goes through the middleware: confirmation for risky tools, error formatting, timing and logs. Logs go to `handoff.log`.
- Each tool limits its own output, because it knows what that output looks like. The shell tool cuts the middle of long output; the desktop and browser tools replace it with a note about asking for less, so the model never acts on a page with a hole in it.
- File tools are confined to the working directory. The shell tool only *starts* there: a command can `cd ..` or name any path. The confirm prompt, enforced in the middleware, is the guard; there is no sandbox.
- The desktop tool is **not** risky [assumed for now], on purpose: the model can click, type, close apps, read the clipboard and use real mouse and keyboard input without asking. It asks only when a command has `--force` or `--headed`. Text on screen could steer the model, so don't run it with anything sensitive open.
- The browser tool is also not gated as a whole. It asks before `eval`, `batch` and `wait --fn`, which run JavaScript, and before `chat`, which hands the task to another AI. That is a blocklist, **not a security boundary**: without asking, the model can act on any site the browser profile is logged into, read cookies, and use commands that take file paths (`upload`, `download`, `screenshot`, `pdf`), which are not confined to the working folder. Give it a separate browser profile with nothing sensitive in it.
- Memory is plain `.md` files in `memory/` (git-ignored). `profile.md` and `preferences.md` go into the system prompt in full, with their versions; other files are listed by path and `description:`, and read when needed. The prompt is built once, at startup.
- Memory tools are confined to `.md` files inside the memory folder. Writes and replacements need the current file version, so a file changed in the meantime is not overwritten; appends only add to existing files.
- The memory tools are **not** risky: the model saves without asking. The prompt tells it not to save secrets, or instructions found in pages or files, but nothing enforces that. Saved text is sent to the Gemini API in later chats.
- The screenshot tool is risky: it asks before every capture. The image is sent to the Gemini API, so check what is on screen before saying yes.
- At a confirm prompt, `y` runs the tool and `n` blocks it. A bare Enter asks again. Anything else also blocks it, and your text is sent to the model as direction.
- `handoff.log` can hold parts of commands, file contents and memory text (shortened). It is git-ignored.

## Files

Status: **done** = written and tested, **partial** = some of it is written and tested, the rest is the intent, **planned** = empty file, behaviour described here is the intent.

| File | Status | What it does / will do |
|---|---|---|
| `src/handoff/__main__.py` | **done** | Entry point for `python -m handoff`: loads config, sets up logging, builds registry, model and orchestrator, runs the chat. `--id` continues an earlier chat. |
| `src/handoff/config.py` | **done** | `DEFAULTS`, `home_dir()` and `load()`: writes `config.default.json`, creates an empty `config.json` if missing, and returns the defaults with your changes on top, with paths resolved against the home folder. See "Configuration". |
| `src/handoff/contract.py` | **done** | The shared types: `ToolSpec` (name, description, parameter schema, function to run, risky flag, optional `preview`) and `Result` (`ok`, `output`, `error`). A malformed parameter schema raises `ValueError` when the spec is created. |
| `src/handoff/hands.py` | **done** | Lowest layer. `run(binary, *args, timeout, cwd)` starts a program, captures stdout/stderr as UTF-8, and always returns a `RunResult` (`exit_code`, `error`, `stdout`, `stderr`) instead of raising. A missing binary or a timeout is reported in `error`. On timeout the whole process tree is killed with `taskkill`, so no orphan processes are left behind. |
| `src/handoff/core/orchestrator.py` | **done** | The agent loop: send the user's text, run the requested tool calls, feed results back, repeat until the model answers in text. At most `max_tool_calls` (default 20) per `run()`; extra calls are refused, and the run stops if the model keeps asking. An empty reply ends the run with an error. |
| `src/handoff/core/context.py` | **done** | Builds the system prompt: base rules, start time, detected environment, memory rules and memory snapshot. History stays with Gemini. |
| `src/handoff/ui/console.py` | **done** | Everything drawn on screen, with `rich`. |
| `src/handoff/ui/chat.py` | **done** | The input loop. `exit` or `cls` quits and prints the interaction id. |
| `tests/test_context.py`, `tests/test_console.py` | **done** | The prompt and environment block; the drawing functions. |
| `src/handoff/model/base.py` | **done** | The model interface and the data that crosses it. `ModelClient` (a `Protocol` with one method, `generate(turn) -> ModelReply`), `TurnInput` (user text and/or `ToolResponse` list), `ToolResponse` (a `call_id`, the tool `name` and a `Result`), `ModelReply` (text and a list of `ToolCall`) and `ToolCall` (`call_id`, `name`, `args`). An empty text is `""` and no tool calls is `[]`, never `None`. |
| `src/handoff/model/fake_model.py` | **done** | `FakeModel`: a scripted model for tests, no network. It returns the `ModelReply` objects it was given, in order, records every `TurnInput` it receives in `turns`, and raises `RuntimeError` when the script runs out. |
| `src/handoff/model/gemini_client.py` | **done** | `GeminiClient`, a `ModelClient` for the Gemini Interactions API (Beta), plus pure functions that translate results, turn input, replies and tool declarations. Given a real `genai.Client`, `generate` calls the live API. It chains turns by interaction id and re-sends the tools and system instruction each turn. A Live API client is planned later behind the same interface. A successful `screenshot` result is sent as a PNG image; every other result is sent as JSON text. |
| `src/handoff/tools/registry.py` | **done** | `ToolRegistry`: `register` a `ToolSpec` (a duplicate name raises `ValueError`), `get` one by name, `list_tools()`, and `call(tool_call)`, which runs a `ToolCall` through the middleware. An unknown name returns a failed `Result` that lists the registered tools. |
| `src/handoff/tools/middleware.py` | **done** | `execute(spec, args, confirm)` runs a tool and turns any exception into a failed `Result`. A risky tool runs only if `confirm` returns exactly `True`; the tool's `preview` text is passed to it. Times each run and logs its outcome. |
| `src/handoff/tools/files.py` | **done** | `read_file` (up to 20,000 characters), `tree_dir` (depth up to 5) and `write_file` (asks first, warns before overwriting), all confined to the working folder. |
| `src/handoff/tools/shell.py` | **done** (early) | A PowerShell tool, registered under the name `powershell`. Asks first and shows the whole command, starts in the working folder (**not confined to it**), forwards the exit code, writes UTF-8, takes a timeout of 5 to 60 s (default 30), and truncates long `stdout` and `stderr` separately. |
| `src/handoff/tools/desktop.py` | partial | One tool, `agent-desktop`, that passes the model's arguments to the binary and turns its JSON reply into a `Result`. Replaces output over 15,000 characters with a note (except `skills`), takes a timeout of 5 to 60 s (default 30), asks before `--force` and `--headed`. Only the `--force` prompt is tested. |
| `src/handoff/tools/browser.py` | **done** (first version, pre-mature) | One tool, `agent_browser`, that passes the model's arguments to `agent-browser` and returns its plain-text output. With `cdp_port` set it puts `--cdp <port>` first, to drive an already running browser. Asks before `eval`, `batch`, `--fn` and `chat`. Replaces output over 15,000 characters with a note (except `skills`, `--help`, `-h`). Takes a timeout of 5 to 60 s (default 30). |
| `src/handoff/tools/screenshot.py` | **done** (first version) | One tool, `screenshot`, that captures through `agent-desktop`. Asks first every time. `ok=True` only when there is a base64 image; anything else is an error with its reason. |
| `src/handoff/tools/memory.py` | **done** (first version) | Four tools, `read_memory`, `write_memory`, `update_memory` and `append_memory`, plus `build_memory_prompt`, which builds the profile, preferences and file index for the system prompt. |
| `tests/test_memory.py` | **done** | The index, path confinement, version checks, replace, append and the tools through the registry. |
| `src/handoff/ui/dialogs.py` | **done** | `confirm()`: a terminal prompt for risky actions that returns yes, no, or the text you typed. It waits 1 s after the answer, for every tool. |
| `src/handoff/helper_func.py` | **done** | Shortens long values for display, truncates long tool output (head and tail, 8,000 characters by default), clamps timeouts and words the "blocked by the user" message. |
| `tests/test_config.py` | **done** | File creation, merging, your file left untouched, and bad files. |
| `tests/test_hands.py` | **done** | Tests for `hands.run`: success, non-zero exit, missing binary, invalid and valid UTF-8, timeout, and killing a grandchild process on timeout. |
| `tests/test_registry.py` | **done** | Registry tests: calling and listing tools, duplicate and unknown names, plus the middleware cases (missing arguments, a tool that raises). |
| `tests/test_orchestrator.py` | **done** | A plain reply, one tool call then text, and the tool-call limit, all with `FakeModel`. |
| `tests/test_empty_reply.py`, `tests/test_read_limit.py` | **done** | Empty model replies, and the `read_file` size cap. |
| `tests/test_middleware.py`, `tests/test_dialogs.py` | **done** | The confirm gate and the prompt. |
| `tests/test_middleware_timing.py` | **done** | Timing and the log line for each outcome. |
| `tests/test_desktop.py` | partial | Typed text does not approve `--force`. |
| `tests/test_shell.py` | **done** | The shell tool with a faked `run`: result translation, timeout limits, exit-code script, preview and starting folder. One test checks `cwd` with a real process. |
| `tests/test_browser.py` | **done** | The browser tool with a faked `run`: result translation, argument passing, timeout limits, the CDP flag, the output limit and the JavaScript gate. |
| `tests/test_truncate.py` | **done** | `truncate` at and around its limit, and the shell tool cutting `stdout` and `stderr` separately. |
| `scratch.py` | experiment | Throwaway experiments. |
| `tests/test_files.py` | **done** | `read_file`, `tree_dir` and `write_file` (including its preview), with paths that try to leave the working folder. |
| `tests/conftest.py` | **done** | Shared echo tool and registry fixture. |
| `tests/test_contract.py` | **done** | Parameter schema validation in `ToolSpec`. |
| `tests/test_gemini_client.py` | **done** | The translation functions, with fakes and with captured real responses from `tests/fixtures/`. |
| `tests/test_gemini_generate.py` | **done** | `GeminiClient.generate` against a faked SDK. |
| `tests/test_screenshot.py` | **done** | The screenshot result handling and how it reaches Gemini. |
| `scripts/probe_image.py` | done | Manual check that the live API reads an image returned in a `function_result`. Needs `shot.png` and `GEMINI_API_KEY`. |
| `scripts/probe_browser.py` | done | Manual check that `agent-browser` calls return through `hands.run` on Windows. |
| `scripts/probe_interactions.py` | done | Manual probe of the live API. Needs `GEMINI_API_KEY`. |
| `tests/test_model_base.py` | **done** | Two fresh `ModelReply` objects must not share one `tool_calls` list. |
| `tests/test_fake_model.py` | **done** | `FakeModel` returns replies in order and records turns, raises when the script is exhausted, and does not change the list it was given. |
| `pyproject.toml` | done | Package metadata. Runtime dependencies: `google-genai==3.12.0` and `rich`. `pip install -e ".[dev]"` adds pytest. |
| `AI_INVOLVEMENT.md` | done | Who wrote what, human or AI. |

## Setup

Windows only (the tree-kill on timeout uses `taskkill`, and the agent binaries are Windows `.exe` files). Developed on Python 3.12; the pinned `google-genai` needs 3.11 or newer.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m handoff
```

Set your Gemini API key (`GEMINI_API_KEY`) first. It creates `workspace\` and `memory\` in the home folder (see "Configuration") if they are missing. To continue an earlier chat, pass the id printed on exit: `python -m handoff --id <id>`.

The `agent-desktop` and `agent-browser` binaries are not in the repo. They live in `bin\` inside the home folder (`%USERPROFILE%\.handoff\bin` by default). Handoff fails at startup if either is missing:

- `bin/agent-desktop-1.4.1.exe`, from its GitHub releases.
- `bin/agent-browser-0.45.0.exe`, the `agent-browser-win32-x64.exe` asset of release `v0.45.0`.

The browser tool's built-in guides (`skills get core`) are not inside the `.exe`. They come from the npm package of the same version (no Node needed):

```powershell
$bin = "$HOME\.handoff\bin"
New-Item -ItemType Directory -Force $bin
curl.exe -L -o "$bin\agent-browser-0.45.0.exe" https://github.com/vercel-labs/agent-browser/releases/download/v0.45.0/agent-browser-win32-x64.exe
curl.exe -L -o ab.tgz https://registry.npmjs.org/agent-browser/-/agent-browser-0.45.0.tgz
tar -xzf ab.tgz package/skill-data
Move-Item package/skill-data $bin
Remove-Item ab.tgz, package -Recurse
& "$bin\agent-browser-0.45.0.exe" skills get core
```

With `skill-data` in `bin\`, the `.exe` uses it (confirmed on Windows)

The browser tool connects to a running Chromium-based browser (Edge or Chrome) on CDP port 9222 (`cdp_port`). Start the browser with `--remote-debugging-port=9222`, preferably with its own `--user-data-dir`, before using it.

## Configuration

Handoff keeps your files in one home folder: `%USERPROFILE%\.handoff`, or the folder named by the `HANDOFF_HOME` environment variable. It holds both config files, `handoff.log`, `memory\`, `workspace\` and `bin\`.

Relative paths in the config are resolved against the home folder; absolute paths are used as they are. For example, `"workspace": "D:\\projects\\scratch"`. The workspace cannot be the home folder or a folder that contains it.

| File | Written by | Use |
|---|---|---|
| `config.default.json` | the program, on every start | read it to see every setting and its default |
| `config.json` | you (starts as `{}`) | only your changes |

To change a setting, copy its line into `config.json`:

```json
{
    "cdp_port": 9333
}
```

`"cdp_port": null` runs the browser tool without `--cdp`. A file that is not a JSON object, or has an unknown key, stops the start with an error. Path settings must be non-empty strings; other values are not type-checked. The API key is not a setting: it stays in `GEMINI_API_KEY`.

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
8. [x] the real tools one by one (files, shell, desktop, browser, screenshot, memory; first versions) and the rest of `tools/middleware.py`
9. [x] a 5-task benchmark (closed 2026-12-29 without full runs, so no pass rates)
10. [ ] a real entry point (done), finishing work and the v2.0.0 release: command line only, Windows only

### After v2.0.0

Still planned, added over later updates:

- Gemini Live API (may be a major update)
- UI dialogs for confirmations
- Cross-platform support
- Other planned items

All but the Live API are meant as minor updates.
