# AI involvement

Handoff v2. Built it to learn, with Claude as teacher and reviewer. Claude wrote this file.

## Tahsin

- **Wrote most of the source code**: the agent loop, model client, tools, confirm gate, memory, config and entry point.
- **Made the decisions**, many from his own ideas, such as a partial tool call limit, redirecting the model from the confirm prompt, and truncating inside each tool.
- **Tested it for real**: the Windows runs, the live Gemini runs and the benchmark tasks.

## Claude

- Explained concepts, proposed designs, reviewed code and found bugs. Some code follows its snippets closely.
- Wrote most of the tests.
- Wrote some code directly: most of the terminal UI (`ui/console.py`), the `setup` command, and smaller fixes and prompt wording.
- Wrote the documentation.

Claude ran its checks in a Linux sandbox.
