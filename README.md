# Handoff

An AI agent for Windows that you chat with in the terminal. Ask for a task in plain English and it works on it with a shell, files, your browser and your desktop apps.

> "Add up the numbers in numbers.txt and save the total to total.txt."

[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/tahsin2155/handoff?utm_source=readme&utm_medium=badge)

## Before you run it

Handoff acts on your real computer.

- It **asks first** before shell commands, file writes, screenshots and some browser and desktop actions.
- It **does not ask** before clicking, typing, closing apps, reading the screen or clipboard, or most browser actions.
- What it reads (files, pages, screen text) is sent to Google's Gemini API.
- Text on a page or screen could try to steer it. Keep sensitive data and logins away from it.

## Get started

Download `handoff-<version>.exe` from [Releases](https://github.com/tahsin2155/handoff/releases), set `GEMINI_API_KEY` and run it. To run from source instead:

You need Windows, Python 3.11 or newer (developed on 3.12) and a Gemini API key.

```powershell
git clone https://github.com/tahsin2155/handoff
cd handoff
python -m venv .venv
.venv\Scripts\activate
pip install -e .
$env:GEMINI_API_KEY = "your-key"
python -m handoff
```

On the first run Handoff offers to download the two tools it drives, [agent-desktop](https://github.com/vercel-labs/agent-desktop) 1.4.1 and [agent-browser](https://github.com/vercel-labs/agent-browser) 0.45.0. It lists what it will fetch, asks, and checks each download against a pinned SHA-256. You can also run `python -m handoff setup` yourself.

## Using it

- Type a task and press Enter.
- At a confirm prompt: `y` allows, `n` blocks, and any other text blocks and is passed to the model.
- `exit` or `cls` quits and prints a chat id. Continue with `python -m handoff --id <id>`.

## Configuration

Your files live in `%USERPROFILE%\.handoff` (or the folder in `HANDOFF_HOME`): config, log, `memory\`, `workspace\` and `bin\`.

`config.default.json` lists every setting. Put only your changes in `config.json`.

| Setting | Default | Meaning |
|---|---|---|
| `model` | `gemini-3.5-flash-lite` | Gemini model |
| `api_timeout_ms` | `30000` | Time limit for a model request |
| `workspace` | `workspace` | Folder the file tools work in |
| `memory_dir` | `memory` | Saved memory |
| `desktop_exe`, `browser_exe` | in `bin\` | Paths to the two tools |
| `cdp_port` | `null` | Set to drive your own browser over CDP |
| `max_tool_calls` | `20` | Tool calls allowed per message |
| `default_tool_timeout_s` | `30` | Tool time limit, 5 to 60 seconds |
| `log_level`, `log_file` | `INFO`, `handoff.log` | Logging |

Relative paths are resolved against the home folder. The workspace cannot be that folder or contain it.

To use your own Edge or Chrome, start it with `--remote-debugging-port=9222` and its own `--user-data-dir`, then set `"cdp_port": 9222`.

## Architecture

```text
__main__            loads config, runs setup if needed, wires the parts
   |
ui/chat             reads your input
   |
core/orchestrator   the agent loop  <--  core/context (system prompt)
   |                       |
model/gemini_client     tools/registry -> tools/middleware -> tools/*
   |                                                             |
Gemini API                                  hands.py -> .exe tools, PowerShell
```

### One message, step by step

1. `ui/chat.py` passes your text to `core/orchestrator.py`.
2. The orchestrator sends it to `model/gemini_client.py`, which calls the Gemini Interactions API.
3. The model replies with text or tool calls.
4. Each call goes through `tools/registry.py` to `tools/middleware.py`.
5. For a risky action, the middleware asks you through `ui/dialogs.py`.
6. The tool runs, and its result goes back to the model.
7. Steps 3 to 6 repeat until the model answers in text, or the call limit is reached.

### Parts

All paths are under `src/handoff/`.

| File | Job |
|---|---|
| `__main__.py` | Entry point |
| `config.py` | Home folder, defaults, config checks |
| `install.py` | Downloads and verifies the two tools |
| `core/orchestrator.py` | Agent loop and tool call limit |
| `core/context.py` | Builds the system prompt from rules, environment and memory |
| `model/base.py` | Model interface and the data that crosses it |
| `model/gemini_client.py` | Gemini implementation |
| `model/fake_model.py` | Scripted model for tests |
| `contract.py` | `ToolSpec` and `Result` |
| `tools/registry.py` | Holds the tools and calls them by name |
| `tools/middleware.py` | Error handling, confirm gate, timing, logs |
| `tools/files.py` | Read, list and write inside the workspace |
| `tools/shell.py` | PowerShell. Starts in the workspace, **not confined** to it |
| `tools/browser.py` | Wraps agent-browser |
| `tools/desktop.py` | Wraps agent-desktop |
| `tools/screenshot.py` | Screenshot, sent to the model as an image |
| `tools/memory.py` | Markdown memory files kept between chats |
| `hands.py` | Runs programs with timeouts and kills the process tree |
| `helper_func.py` | Truncation and timeout limits |
| `ui/chat.py`, `ui/console.py`, `ui/dialogs.py` | Input, display, confirm prompt |

## Development

```powershell
pip install -e ".[dev]"
pytest
```

Tests use a fake model and need no API key.

See [AI_INVOLVEMENT.md](docs/AI_INVOLVEMENT.md) for how AI was used. Licensed under [MIT](LICENSE).
