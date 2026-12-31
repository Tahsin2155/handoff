import hashlib
import tarfile

import pytest

from handoff import install
from handoff.install import download, unpack, unpack_skills

DATA = b"new exe"
GOOD = hashlib.sha256(DATA).hexdigest()


@pytest.fixture
def url(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(DATA)
    return source.as_uri()


@pytest.mark.parametrize("sha", [GOOD, GOOD.upper()])
def test_good_hash_saves_the_file_and_makes_folders(tmp_path, url, sha):
    dest = tmp_path / "a" / "bin" / "tool.exe"

    download(url, dest, sha)

    assert dest.read_bytes() == DATA
    assert list(dest.parent.iterdir()) == [dest]


def test_wrong_hash_raises_and_leaves_nothing(tmp_path, url):
    dest = tmp_path / "bin" / "tool.exe"

    with pytest.raises(ValueError):
        download(url, dest, "0" * 64)

    assert list(dest.parent.iterdir()) == []


def test_existing_file_is_replaced(tmp_path, url):
    dest = tmp_path / "tool.exe"
    dest.write_bytes(b"old")

    download(url, dest, GOOD)

    assert dest.read_bytes() == DATA


@pytest.fixture
def archive(tmp_path):
    source = tmp_path / "tool.exe"
    source.write_bytes(DATA)
    path = tmp_path / "tool.tar.gz"
    with tarfile.open(path, "w:gz") as tar:
        tar.add(source, arcname="tool.exe")
    return path


def test_unpack_writes_the_member_under_the_new_name(tmp_path, archive):
    dest = tmp_path / "tool-1.0.exe"

    unpack(archive, "tool.exe", dest)

    assert dest.read_bytes() == DATA


def test_unpack_missing_member_raises_and_writes_nothing(tmp_path, archive):
    dest = tmp_path / "out.exe"

    with pytest.raises(KeyError):
        unpack(archive, "nope.exe", dest)

    assert not dest.exists()


def test_unpack_skills_takes_only_skill_data_without_the_package_folder(tmp_path):
    source = tmp_path / "f"
    source.write_bytes(DATA)
    path = tmp_path / "skills.tgz"
    with tarfile.open(path, "w:gz") as tar:
        tar.add(source, arcname="package/skill-data/core/SKILL.md")
        tar.add(source, arcname="package/bin/other.js")

    unpack_skills(path, tmp_path / "bin")

    files = [p.relative_to(tmp_path / "bin").as_posix() for p in (tmp_path / "bin").rglob("*") if p.is_file()]
    assert files == ["skill-data/core/SKILL.md"]


@pytest.mark.parametrize("answer", ["", "n", "nope"])
def test_setup_downloads_nothing_without_a_yes(tmp_path, monkeypatch, answer):
    calls = []
    monkeypatch.setattr(install, "download", lambda *args: calls.append(args))

    assert install.setup(tmp_path / "bin" / "d.exe", tmp_path / "bin" / "b.exe", ask=lambda prompt: answer) is False
    assert calls == []


def test_setup_puts_all_three_at_the_given_paths(tmp_path, monkeypatch):
    source = tmp_path / "f"
    source.write_bytes(DATA)
    members = {"DESKTOP": "agent-desktop.exe", "SKILLS": "package/skill-data/core/SKILL.md"}
    for name, member in members.items():
        path = tmp_path / f"{name}.tgz"
        with tarfile.open(path, "w:gz") as tar:
            tar.add(source, arcname=member)
        monkeypatch.setattr(install, f"{name}_URL", path.as_uri())
        monkeypatch.setattr(install, f"{name}_SHA", hashlib.sha256(path.read_bytes()).hexdigest())
    monkeypatch.setattr(install, "BROWSER_URL", source.as_uri())
    monkeypatch.setattr(install, "BROWSER_SHA", GOOD)
    bin_dir = tmp_path / "bin"

    assert install.setup(tmp_path / "d" / "my-desktop.exe", bin_dir / "my-browser.exe", ask=lambda prompt: " Y ") is True
    assert (tmp_path / "d" / "my-desktop.exe").read_bytes() == DATA

    files = sorted(p.relative_to(bin_dir).as_posix() for p in bin_dir.rglob("*") if p.is_file())
    assert files == [
        "my-browser.exe",
        "skill-data/core/SKILL.md",
    ]


def test_setup_keeps_existing_files_and_does_not_ask(tmp_path, monkeypatch):
    desktop, browser = tmp_path / "d.exe", tmp_path / "b.exe"
    skill = tmp_path / "skill-data" / "core" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    for path in (desktop, browser, skill):
        path.write_bytes(b"mine")

    def fail(*args):
        raise AssertionError("should not be called")

    monkeypatch.setattr(install, "download", fail)

    assert install.setup(desktop, browser, ask=fail) is True
    assert desktop.read_bytes() == b"mine"
