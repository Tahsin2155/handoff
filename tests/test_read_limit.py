from handoff.tools.files import make_read_file


def test_big_file_is_cut(tmp_path):
    (tmp_path / "big.txt").write_text("x" * 50_000, encoding="utf-8")

    result = make_read_file(tmp_path).run(path="big.txt")

    assert result.ok and result.error is None
    assert result.output.startswith("x" * 20_000)
    assert "Truncated" in result.output
    assert len(result.output) < 20_100


def test_file_at_the_limit_is_not_cut(tmp_path):
    (tmp_path / "edge.txt").write_text("x" * 20_000, encoding="utf-8")

    result = make_read_file(tmp_path).run(path="edge.txt")

    assert result.output == "x" * 20_000