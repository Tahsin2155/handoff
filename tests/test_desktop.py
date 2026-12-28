from handoff.tools import desktop


def test_typed_text_does_not_approve_force(monkeypatch, tmp_path):
    exe = tmp_path / "agent-desktop.exe"
    exe.write_bytes(b"")
    ran = []
    monkeypatch.setattr(desktop, "run", lambda *a, **k: ran.append(a))
    monkeypatch.setattr(desktop, "confirm", lambda *a, **k: "do not do that")

    result = desktop.make_agent_desktop(str(exe)).run(args=["click", "--force"])

    assert not result.ok and ran == []
