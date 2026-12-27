from pathlib import Path
import hashlib
from handoff.contract import Result, ToolSpec

def _confined(base: Path, rel_path: str) -> Path:
    """Return path if it is inside base, else raise FileNotFoundError."""
    path = (base / rel_path).resolve()
    if (not path.is_relative_to(base)) or path.suffix != ".md":
        raise FileNotFoundError(f"Memory file '{rel_path}' not found in memory")
    return path

def _version(data:bytes) -> str:
    """Return a hash of the data for versioning."""
    return hashlib.sha256(data).hexdigest()

def read_description(path):
    with open(path, encoding="utf-8-sig") as f:
        if f.readline().strip() != "---":
            return None                  # no frontmatter

        for line in f:
            line = line.strip()
            if line == "---":
                break                    # end of frontmatter
            if line.startswith("description:"):
                return line.removeprefix("description:").strip()

    return None

def build_index(mem_root:str)-> str:
    root = Path(mem_root).resolve()

    ALWAYS_LOADED = {"profile.md", "preferences.md"}

    index = []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if not path.is_file() or rel in ALWAYS_LOADED:
            continue
        description = read_description(path)
        index.append(f"{rel}: {description}" if description else rel)
    return "\n".join(index)

def read_memory(root: str, rel_path: str) -> tuple[str, str]:
    path = _confined(Path(root).resolve(), rel_path)

    if not path.is_file():
        raise FileNotFoundError(f"Memory file '{rel_path}' not found in memory")

    data = path.read_bytes()
    return data.decode("utf-8-sig"), _version(data)

def write_memory(root: str, rel_path: str, content: str, expected_version: str | None) -> str:
    path = _confined(Path(root).resolve(), rel_path)

    current_version = _version(path.read_bytes()) if path.is_file() else None
    
    if current_version != expected_version:
        raise ValueError(f"{rel_path} has changed or already exists; read it first")

    path.parent.mkdir(parents=True, exist_ok=True)
    data = content.encode("utf-8")
    path.write_bytes(data)
    
    return _version(data)

def update_memory(root: str, rel_path: str, old: str, new: str, expected_version: str) -> str:
    content, current_version = read_memory(root, rel_path)

    if content.count(old) == 1:
        new_content = content.replace(old, new)
    else:
        raise ValueError(f"{rel_path} does not contain exactly one occurrence of '{old}'")

    return write_memory(root, rel_path, new_content, expected_version)

def append_memory(root: str, rel_path: str, text: str) -> str:
    content, version = read_memory(root, rel_path)     # missing file raises here
    if content and not content.endswith("\n"):
        content += "\n"
    new_content = content + text.rstrip("\n") + "\n"

    return write_memory(root, rel_path, new_content, version)

def build_memory_prompt(root: str) -> str:

    prompt = []

    profile, prof_v = read_memory(root, "profile.md") if Path(root, "profile.md").exists() else ("", "None, not created yet")
    prompt.append(f"## profile.md [version: {prof_v}]:")
    prompt.append(profile)

    preferences, pref_v = read_memory(root, "preferences.md") if Path(root, "preferences.md").exists() else ("", "None, not created yet")
    prompt.append(f"## preferences.md [version: {pref_v}]:")
    prompt.append(preferences)

    prompt.append("## Other memory files:")
    prompt.append(build_index(root))

    return "\n".join(prompt)

def make_read_memory_tool(root: str) -> ToolSpec:

    def read_memory_tool(rel_path: str) -> Result:
        content, version = read_memory(root, rel_path)
        return Result(
            ok=True,
            output=f"version: {version}\ncontent:\n{content}"
        )

    return ToolSpec(
        name="read_memory",
        description="Read a memory file from the memory directory.",
        parameters={
            "type": "object",
            "properties": {
                "rel_path": {
                    "type": "string",
                    "description": "The relative path of the memory file to read."
                }
            },
            "required": ["rel_path"]
        },
        run=read_memory_tool,
    )

def make_write_memory_tool(root: str) -> ToolSpec:

    def write_memory_tool(rel_path: str, content: str, expected_version: str | None = None) -> Result:
        new_version = write_memory(root, rel_path, content, expected_version)
        return Result(
            ok=True,
            output=f"New version: {new_version}"
        )

    return ToolSpec(
        name="write_memory",
        description="Write a memory file to the memory directory.",
        parameters={
            "type": "object",
            "properties": {
                "rel_path": {
                    "type": "string",
                    "description": "The relative path of the memory file to write."
                },
                "content": {
                    "type": "string",
                    "description": "The content to write to the memory file."
                },
                "expected_version": {
                    "type": ["string", "null"],
                    "description": "The expected version of the memory file. Use null for new files."
                }
            },
            "required": ["rel_path", "content"]
        },
        run=write_memory_tool,
    )

def make_update_memory_tool(root: str) -> ToolSpec:

    def update_memory_tool(rel_path: str, old: str, new: str, expected_version: str) -> Result:
        new_version = update_memory(root, rel_path, old, new, expected_version)
        return Result(
            ok=True,
            output=f"New version: {new_version}"
        )

    return ToolSpec(
        name="update_memory",
        description="Replace a string in an existing memory file.",
        parameters={
            "type": "object",
            "properties": {
                "rel_path": {
                    "type": "string",
                    "description": "The relative path of the memory file to modify."
                },
                "old": {
                    "type": "string",
                    "description": "The string to be replaced."
                },
                "new": {
                    "type": "string",
                    "description": "The string to replace with."
                },
                "expected_version": {
                    "type": "string",
                    "description": "The expected version of the memory file."
                }
            },
            "required": ["rel_path", "old", "new", "expected_version"]
        },
        run=update_memory_tool,
    )

def make_append_memory_tool(root: str) -> ToolSpec:

    def append_memory_tool(rel_path: str, text: str) -> Result:
        new_version = append_memory(root, rel_path, text)
        return Result(
            ok=True,
            output=f"New version: {new_version}"
        )

    return ToolSpec(
        name="append_memory",
        description="Append text to an existing memory file.",
        parameters={
            "type": "object",
            "properties": {
                "rel_path": {
                    "type": "string",
                    "description": "The relative path of the memory file to modify."
                },
                "text": {
                    "type": "string",
                    "description": "The text to append to the memory file."
                },
            },
            "required": ["rel_path", "text"]
        },
        run=append_memory_tool,
    )
