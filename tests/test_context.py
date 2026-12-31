from datetime import datetime, timedelta, timezone

from handoff.core import context
from handoff.core.context import BASE_PROMPT, MEMORY_RULES, build_system_prompt, environment_info
from handoff.hands import RunResult

# Naive time: astimezone() keeps the wall clock and only adds the local offset.
NOW = datetime(2026, 12, 30, 14, 5)


def test_parts_are_in_order(tmp_path):
    prompt = build_system_prompt(str(tmp_path), None, NOW)

    assert prompt.startswith(BASE_PROMPT)
    clock = prompt.index("This chat started on")
    rules = prompt.index(MEMORY_RULES)
    snapshot = prompt.index("## profile.md [version:")
    assert clock < rules < snapshot


def test_clock_line_uses_given_time(tmp_path):
    prompt = build_system_prompt(str(tmp_path), None, NOW)

    assert "This chat started on Wednesday, 30 December 2026, 14:05 (UTC" in prompt


def test_aware_time_is_shown_in_local_time(tmp_path):
    aware = datetime(2026, 12, 30, 23, 30, tzinfo=timezone(timedelta(hours=-7)))
    expected = aware.astimezone().strftime("%A, %d %B %Y, %H:%M (UTC%z)")

    assert f"This chat started on {expected}" in build_system_prompt(str(tmp_path), None, aware)


def test_memory_comes_from_given_dir(tmp_path):
    (tmp_path / "profile.md").write_text("Likes short answers.", encoding="utf-8")

    assert "Likes short answers." in build_system_prompt(str(tmp_path), None, NOW)


def test_missing_memory_dir_does_not_crash(tmp_path):
    prompt = build_system_prompt(str(tmp_path / "nope"), None, NOW)

    assert "None, not created yet" in prompt


def fake_machine(monkeypatch, found):
    monkeypatch.setattr(context, "run", lambda *a, **k: RunResult(0, None, "5.1.1\r\n", ""))
    monkeypatch.setattr(context.shutil, "which", lambda name: found.get(name))


def test_environment_lists_installed_and_missing(monkeypatch):
    fake_machine(monkeypatch, {"git": "C:/git.exe"})

    text = environment_info(None)

    assert "PowerShell: 5.1.1\n" in text
    assert "git: C:/git.exe" in text
    assert "npm: not installed" in text


def test_environment_mentions_cdp_only_when_on(monkeypatch):
    fake_machine(monkeypatch, {})

    assert "port 9222" in environment_info(9222)
    assert "Allow" not in environment_info(None)


def test_environment_explains_browser_choice_only_without_cdp(monkeypatch):
    fake_machine(monkeypatch, {})

    assert "--executable-path" in environment_info(None)
    assert "--executable-path" not in environment_info(9222)


def test_environment_comes_before_memory(monkeypatch, tmp_path):
    fake_machine(monkeypatch, {})

    prompt = build_system_prompt(str(tmp_path), None, NOW)

    assert prompt.index("# Environment") < prompt.index(MEMORY_RULES)
