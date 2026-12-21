# CONTEXT: Handoff v2 (carried over from a previous chat)

Last updated: 2026-12-20. Paste this whole file into a new chat to continue.

## Who / how

- I'm Tahsin. For Handoff I want to learn and build it myself: teach concepts while we build, small steps, one concept per step, short sentences (caveman-lite style is fine). Review my code; don't just write it unless I ask.
- Code delivery when you do write code: give a git diff file, then `git add` the changes (so the next diff has only fresh changes). Never commit. I apply diffs locally and push.
- Be honest. Don't claim tests passed without running them, and say where they ran (Linux sandbox vs my Windows machine). Informal, concise.
- For Gemini API facts (parameters, response shapes, SDK names) I have another agent with direct access to the Gemini docs. Don't guess: give me direct, self-contained questions to pass to it, then build from its answers. Treat API details as unverified until they run against my key (Claude's sandbox can't call Gemini).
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
- `src/handoff/model/base.py`: `ToolCall(call_id, name, args)`, `ModelReply(text="", tool_calls=[])`, `ToolResponse(call_id, name, result)`, `TurnInput(text="", tool_responses=[])`, and the `ModelClient` Protocol with `generate(turn: TurnInput) -> ModelReply`. (I wrote it.)
- `src/handoff/model/fake_model.py`: `FakeModel(model_replies)`. Copies the list, records every `TurnInput` in `.turns`, returns the scripted replies in order, raises `RuntimeError("No more scripted replies available.")` when they run out. (I wrote it.) The empty placeholder `tests/fake_model.py` was removed.
- Tests: `tests/test_hands.py` (8, written by Claude), `tests/test_registry.py` (6, a `registry` fixture and a `make_echo()` helper, written by me), `tests/test_model_base.py` (1, me), `tests/test_fake_model.py` (3, me).
- Test runs: the repo was last committed as `bbc465d` ("feat: add middleware, ModelClient interface and FakeModel"). Claude's Linux sandbox gave 15 passed, 3 skipped at that commit (the three timeout tests need Windows `taskkill`). After adding `ToolResponse.name` I ran all 18 tests on my Windows machine and they passed (Claude has not seen that diff).

In progress, my local work, not committed and not yet seen by Claude as a diff:

- `ToolResponse.name` added to `model/base.py`: the Interactions API wants the tool name on every `function_result` (see Decisions).
- `model/interactions.py` has a first draft of `result_to_text(result: Result) -> str` (builds a dict with `ok`, plus `output` and `error` only when they are not empty). Known bug: it returns `str(dict)`, which is Python repr, not JSON (single quotes, `True`). Fix: `json.dumps`. No tests yet.

Empty files (planned): `config.py`, `core/orchestrator.py`, `core/context.py`, `model/interactions.py`, `tools/files.py`, `tools/shell.py`, `tools/desktop.py`, `tools/browser.py`, `tools/screenshot.py`, `tools/memory.py`, `ui/dialogs.py`, and a stray empty `scratch.py`.

Docs: `README.md` and `AI_INVOLVEMENT.md` match this state. Claude rewrote `AI_INVOLVEMENT.md` on 2026-12-20, at my request: it is written from Claude's point of view, with me in the third person, and it says who typed what and where the design came from.

Setup: `pip install -e ".[dev]"`, then `pytest`. pyproject has no runtime dependencies yet (`google-genai` and `python-dotenv` come later).

## Build order

1. [x] `hands.py`
2. [x] `contract.py`
3. [x] `tools/registry.py`
4. [x] echo tool: no real tool file, it stays as `make_echo()` in `tests/test_registry.py`
5. [x] the model interface (`model/base.py`) and `model/fake_model.py`
6. [ ] `model/interactions.py`: the real Gemini Interactions client (in progress, next). Order changed on 2026-12-20: the API's response format is fixed, so the interface is checked against it before the loop is built
7. [ ] `core/orchestrator.py` against the fake model (design settled, see Decisions)
8. [ ] the rest of `tools/middleware.py` (error catching is done), then real tools one by one: files, shell, desktop, browser, screenshot, memory
9. [ ] 5-task benchmark
10. [ ] Gemini Live API experiment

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

- Orchestrator limit (design settled in plain words, not coded yet). Count tool calls per `run()`; the limit is a constructor parameter (e.g. `max_tool_calls=20`, default from `config.py`) so a test can pass 2. Check the budget before running a batch: if `used + len(reply.tool_calls)` would exceed it, run none of that batch (all-or-nothing) and answer every pending call with a failed `Result` that names the tool ("not run: tool call limit reached"). Every `ToolCall` must be answered, because the client chains turns by id. Then the model replies once and can ask me whether to continue. My next `run(user_text)` starts a fresh counter; the model re-issues calls itself, nothing is replayed automatically.
- `run()` returns `Result`. Normal finish: `ok=True, output=<final text>`. Limit hit: `ok=False, output=<the model's text>, error="tool call limit reached"` (`output` keeps the model's question to me). Known gap: if the model still asks for tools after the notice, we stop and return the limit `Result`, and those calls stay unanswered. `TurnInput` can already hold text and tool responses together, so a later fix is possible.
- Interactions API facts, from the docs agent (it checked SDK 3.12.0; I run 2.3; the API is Beta):
  - `input` can be a string, a list of Content items, or a list of Steps; a list is all Content or all Steps, no mixing.
  - A `function_call` step has `id`, `name`, `arguments` (a dict). Parallel calls give several steps.
  - A `function_result` item has `call_id`, `name` (treat as required) and `result` (a string, a list of content parts like `[{"type": "text", "text": ...}]`, or a dict). There is an optional `is_error` flag; how the model treats it is not documented.
  - Send one result per call, in order. Mixing user text with `function_result` in one call is undocumented. Behavior for missing call ids is undocumented.
  - `output_text` is `None` when the reply has only function calls.
  - In stateful mode (`previous_interaction_id`) nothing is needed for thought signatures. `tools` and `system_instruction` are interaction-scoped, so re-send them every turn.
  - A tool declaration is flat: `{"type": "function", "name", "description", "parameters"}`, the same three fields as our `ToolSpec`.
  - Interactions are stored by default; retention is 55 days on the paid tier and 1 day on the free tier. After that the chain breaks. Model names differ between doc pages: check my own docs and keep the model name in config.
- Plan for `model/interactions.py`: pure translation functions that need no network, then a thin client. `result_to_text` (our `Result` to JSON text), `build_input(turn)` (only text: a plain string; only tool responses: one `function_result` per response, in order, with `is_error = not ok`; both or neither: `ValueError`, because the orchestrator never sends both and mixing is undocumented), `parse_reply(interaction)` (`text` is `output_text or ""`, one `ToolCall` per `function_call` step, other step types ignored), a function that turns `ToolSpec`s into declarations. Then `generate` calls `client.interactions.create`, stores the new interaction id inside the client and re-sends tools and system instruction. The wire format stays in this one file; convert `None` to `""` at this edge so the rest of the code never sees it.

## Where we are: next task (Interactions client, step 6)

1. Fix `result_to_text` to use `json.dumps`. Tests: `ok=True` with a `"` inside `output`, and `ok=False`; check with `json.loads` that the result parses and equals the expected dict.
2. Write `parse_reply(interaction) -> ModelReply`. Tests with `types.SimpleNamespace` fakes: text only; only function calls with `output_text=None` gives `text == ""`; two parallel calls keep their order; a `thought` step is ignored.
3. Write `build_input(turn)` with the rules above, plus tests.
4. Tool declarations from `ToolSpec`, plus tests.
5. The thin client `generate`. Run it on my machine with a real key (Claude can't call Gemini from its sandbox). Things to check there: the attribute names on SDK 2.3, what the API does with a missing call id, whether `is_error` changes the model's behavior, and the `previous_interaction_id` chain over several turns.

Then step 7: the orchestrator, using the limit design above. Tests with `FakeModel`: a plain text reply (`ok=True`, one turn recorded); one tool call then text (the second recorded turn has a `ToolResponse` with the right `call_id`, `name` and result); the limit with `max_tool_calls=2` and a reply asking for 3 calls (every response is `ok=False` and names the tool, final `Result` is `ok=False` with the model's text in `output`). `make_echo()` gets a second user there, so move it to `tests/conftest.py` at that point.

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

- `model/interactions.py` must keep the setup (system prompt, tools, model name) in its constructor and the interaction id inside the client.
- Put the tool-call limit and the model name in `config.py`.
- `FakeModel.generate` and the real client should both have `TurnInput`/`ModelReply` hints so a type checker (mypy, not installed yet) can confirm they match `ModelClient`.

## Where we stopped

Session of 2026-12-20. Done and committed as `bbc465d`: steps 1 to 5. After that commit I added `ToolResponse.name` (18 tests pass on my Windows machine) and started `result_to_text` in `model/interactions.py`. We settled the orchestrator limit design in words and then changed the order: the Interactions client comes first so the interface is built against the real API. The docs agent answered the six API questions (see Decisions). Next session: fix `result_to_text`, write `parse_reply`, `build_input` and the declarations with offline tests, then the thin client, then the orchestrator. Docs were updated at the end of this session; I commit and push locally. `AI_INVOLVEMENT.md` is mine to edit.
