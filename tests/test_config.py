import json
import pytest
from handoff import config


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_first_run_creates_both_files(tmp_path):
    settings = config.load(tmp_path)

    assert settings == config.DEFAULTS
    assert read(tmp_path / "config.default.json") == config.DEFAULTS
    assert read(tmp_path / "config.json") == {}


def test_your_value_wins_and_the_rest_are_defaults(tmp_path):
    key = next(iter(config.DEFAULTS))
    (tmp_path / "config.json").write_text(json.dumps({key: "changed"}), encoding="utf-8")

    assert config.load(tmp_path) == {**config.DEFAULTS, key: "changed"}


def test_your_file_is_never_rewritten(tmp_path):
    path = tmp_path / "config.json"
    path.write_bytes(b"{ }")

    config.load(tmp_path)

    assert path.read_bytes() == b"{ }"


def test_defaults_file_is_refreshed(tmp_path):
    path = tmp_path / "config.default.json"
    path.write_text("old", encoding="utf-8")

    config.load(tmp_path)

    assert read(path) == config.DEFAULTS


def test_changing_the_result_leaves_defaults_alone(tmp_path):
    before = dict(config.DEFAULTS)

    config.load(tmp_path)[next(iter(before))] = "changed"

    assert config.DEFAULTS == before

@pytest.mark.parametrize("text", ['{"model": "x",}', '{"cdp_prot": 1}'])
def test_bad_file_raises_and_names_the_file(tmp_path, text):
    (tmp_path / "config.json").write_text(text, encoding="utf-8")

    with pytest.raises(ValueError, match="config.json"):
        config.load(tmp_path)
