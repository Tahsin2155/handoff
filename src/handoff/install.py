import hashlib
import tarfile
import tempfile
import urllib.request
from pathlib import Path

DESKTOP_URL = "https://github.com/vercel-labs/agent-desktop/releases/download/v1.4.1/agent-desktop-v1.4.1-x86_64-pc-windows-msvc.tar.gz"
DESKTOP_SHA = "6eedf935ad62b73bd8fe2ce029d870694455f9a0b26bc5a548d4e0eebf8a0f7d"

BROWSER_URL = "https://github.com/vercel-labs/agent-browser/releases/download/v0.45.0/agent-browser-win32-x64.exe"
BROWSER_SHA = "191A4A04BED6FBECC0260EB0FE73F1AB3779A9595BB74E414606B4F57A0FF120"

SKILLS_URL = "https://registry.npmjs.org/agent-browser/-/agent-browser-0.45.0.tgz"
SKILLS_SHA = "81dc341752891b7e47c0c58226a9ecfe563066c5e69fed1628f1e01bc9b789c1"


def download(url: str, dest: Path, sha256: str) -> None:
    part = dest.with_name(dest.name + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)

    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read()

    part.write_bytes(data)

    if hashlib.sha256(data).hexdigest() != sha256.lower():
        part.unlink()
        raise ValueError(f"SHA256 mismatch for {url}")

    part.replace(dest)


def unpack(archive: Path, member: str, dest: Path) -> None:
    with tarfile.open(archive) as tar:
        data = tar.extractfile(member).read()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def unpack_skills(archive: Path, bin_dir: Path) -> None:
    with tarfile.open(archive) as tar:
        members = [m for m in tar.getmembers() if m.name.startswith("package/skill-data/")]
        for m in members:
            m.name = m.name.removeprefix("package/")
        tar.extractall(bin_dir, members=members, filter="data")


def setup(desktop_exe: Path, browser_exe: Path, ask=input) -> bool:
    """Download whatever is missing. Existing files are never replaced."""
    skills_dir = browser_exe.parent
    need_desktop = not desktop_exe.is_file()
    need_skills = not (skills_dir / "skill-data" / "core" / "SKILL.md").is_file()
    need_browser = not browser_exe.is_file()

    if not (need_desktop or need_skills or need_browser):
        print("Everything is already installed.")
        return True

    print("Setup will download:")
    if need_desktop:
        print(f"  agent-desktop 1.4.1 -> {desktop_exe}")
    if need_browser:
        print(f"  agent-browser 0.45.0 -> {browser_exe}")
    if need_skills:
        print(f"  agent-browser skill files -> {skills_dir / 'skill-data'}")

    if ask("Continue? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Nothing downloaded.")
        return False

    with tempfile.TemporaryDirectory() as folder:
        if need_desktop:
            archive = Path(folder) / "desktop.tar.gz"
            download(DESKTOP_URL, archive, DESKTOP_SHA)
            unpack(archive, "agent-desktop.exe", desktop_exe)

        if need_skills:
            archive = Path(folder) / "skills.tgz"
            download(SKILLS_URL, archive, SKILLS_SHA)
            unpack_skills(archive, skills_dir)

    # Last: a run that fails part way still has a missing exe, so startup offers setup again.
    if need_browser:
        download(BROWSER_URL, browser_exe, BROWSER_SHA)

    print("Done.")
    return True
