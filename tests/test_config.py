import json
import pytest
from handoff import config


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HANDOFF_HOME", str(tmp_path))


PATH_KEYS = ("workspace", "memory_dir", "desktop_exe", "browser_exe", "log_file")


def resolved(home):
    return {**config.DEFAULTS, **{k: str(home / config.DEFAULTS[k]) for k in PATH_KEYS}}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_first_run_creates_both_files(tmp_path):
    settings = config.load()

    assert settings == resolved(tmp_path)
    assert read(tmp_path / "config.default.json") == config.DEFAULTS
    assert read(tmp_path / "config.json") == {}


def test_your_value_wins_and_the_rest_are_defaults(tmp_path):
    key = next(iter(config.DEFAULTS))
    (tmp_path / "config.json").write_text(json.dumps({key: "changed"}), encoding="utf-8")

    assert config.load() == {**resolved(tmp_path), key: "changed"}


def test_your_file_is_never_rewritten(tmp_path):
    path = tmp_path / "config.json"
    path.write_bytes(b"{ }")

    config.load()

    assert path.read_bytes() == b"{ }"


def test_defaults_file_is_refreshed(tmp_path):
    path = tmp_path / "config.default.json"
    path.write_text("old", encoding="utf-8")

    config.load()

    assert read(path) == config.DEFAULTS


def test_changing_the_result_leaves_defaults_alone(tmp_path):
    before = dict(config.DEFAULTS)

    config.load()[next(iter(before))] = "changed"

    assert config.DEFAULTS == before

@pytest.mark.parametrize("text", ['{"model": "x",}', '{"cdp_prot": 1}'])
def test_bad_file_raises_and_names_the_file(tmp_path, text):
    (tmp_path / "config.json").write_text(text, encoding="utf-8")

    with pytest.raises(ValueError, match="config.json"):
        config.load()


def test_home_dir_creates_the_env_folder_with_parents(tmp_path, monkeypatch):
    target = tmp_path / "a" / "b"
    monkeypatch.setenv("HANDOFF_HOME", str(target))

    assert config.home_dir() == target
    assert target.is_dir()


@pytest.mark.parametrize("value", [None, ""])
def test_home_dir_falls_back_to_the_user_folder(tmp_path, monkeypatch, value):
    if value is None:
        monkeypatch.delenv("HANDOFF_HOME")
    else:
        monkeypatch.setenv("HANDOFF_HOME", value)
    monkeypatch.setattr(config.Path, "home", lambda: tmp_path)

    assert config.home_dir() == tmp_path / ".handoff"
    assert (tmp_path / ".handoff").is_dir()


@pytest.mark.parametrize("key", PATH_KEYS)
def test_relative_path_is_inside_home(tmp_path, key):
    (tmp_path / "config.json").write_text(json.dumps({key: "sub/x"}), encoding="utf-8")

    assert config.load()[key] == str(tmp_path / "sub" / "x")


@pytest.mark.parametrize("key", PATH_KEYS)
def test_absolute_path_is_kept(tmp_path, key):
    target = str(tmp_path.parent / "elsewhere")
    (tmp_path / "config.json").write_text(json.dumps({key: target}), encoding="utf-8")

    assert config.load()[key] == target


@pytest.mark.parametrize("value", ["", "   "])
@pytest.mark.parametrize("key", PATH_KEYS)
def test_empty_path_raises_and_names_the_key(tmp_path, key, value):
    (tmp_path / "config.json").write_text(json.dumps({key: value}), encoding="utf-8")

    with pytest.raises(ValueError, match=key):
        config.load()


@pytest.mark.parametrize("value", [None, 5])
@pytest.mark.parametrize("key", PATH_KEYS)
def test_non_string_path_raises_and_names_the_key(tmp_path, key, value):
    (tmp_path / "config.json").write_text(json.dumps({key: value}), encoding="utf-8")

    with pytest.raises(ValueError, match=key):
        config.load()


@pytest.mark.parametrize("value", [".", "..", "workspace/.."])
def test_workspace_containing_home_is_rejected(tmp_path, value):
    (tmp_path / "config.json").write_text(json.dumps({"workspace": value}), encoding="utf-8")

    with pytest.raises(ValueError, match="workspace"):
        config.load()
