from pathlib import Path
from handoff.contract import ToolSpec, Result
from handoff.helper_func import shorten_repr

def _confined_path(root: Path, path: str) -> Path:
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise ValueError(
            f"Access to '{target}' is denied. It is outside the working directory '{root}'."
        )
    return target


def make_read_file(work_dir: str = "workspace") -> ToolSpec:
    """
    Creates a function that reads a file from within the specified root directory.

    Args:
        work_dir (str): absolute path or relative path to the working directory

    Returns:
        ToolSpec: The read_file tool, ready to register.
    """
    root = Path(work_dir).resolve()

    def read_file(path: str) -> Result:
        """
        Reads the contents of a file located at the specified path, ensuring it is within the working directory.
        
        Args:
            path (str): The path to the file to read.

        Returns:
            Result: The contents of the file as a string.
        """

        target = _confined_path(root, path)

        with target.open("r", encoding="utf-8") as f:
            text = f.read(20000)
            if f.read(1):
                text += "\n\n(Truncated to 20000 characters)"
        return Result(True, output=text)
        
    return ToolSpec(
        name="read_file",
        description=f"Reads a file from within the working directory '{root}'.",
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The path to the file to read, relative or absolute, to the working directory."
                }
            },
            "required": ["path"]
        },
        run=read_file
    )

def make_tree_dir(work_dir: str = "workspace") -> ToolSpec:
    """
    Creates a function that generates a tree representation of a directory within the specified root directory.

    Args:
        work_dir (str): absolute path or relative path to the working directory

    Returns:
        ToolSpec: The tree_dir tool, ready to register.
    """
    root = Path(work_dir).resolve()

    # TODO: implement a way to truncate the output to 200 lines if it is too long,
    # for example if the directory has thousands of files.
    # the easy way is to cut the list after walk returns: keep the first 200 lines and add (truncated)
    # and one more argument to not truncate the output, but that would be a bit more complex to implement.
    def walk(target: Path, depth: int, prefix: str) -> list[str]:
        SKIP = {"__pycache__", "node_modules", "venv"}
        try:
            items = [p for p in target.iterdir()
                        if p.name not in SKIP and not p.name.startswith(".")]
        except PermissionError:
            return [prefix + "└── (permission denied)"]
    
        items.sort(key=lambda p: (p.is_file(), p.name.lower()))
        
        lines = []
        for i, p in enumerate(items):
            last = i == len(items) - 1
            lines.append(prefix + ("└── " if last else "├── ") + (p.name + "/" if p.is_dir() else p.name))
            if depth > 1 and p.is_dir() and not p.is_symlink():
                lines += walk(p, depth - 1, prefix + ("    " if last else "│   "))
        return lines

    def tree_dir(path: str = ".", depth: int = 1) -> Result:
        """
        Generates a tree representation of a directory located at the specified path, ensuring it is within the working directory.
        
        Args:
            path (str): The path to the directory to generate the tree for.
            depth (int): The depth of the tree to generate.

        Returns:
            Result: A string representation of the directory tree.
        """

        depth_clamp = False
        if depth > 5:
            depth_clamp = True
            depth = 5

        target = _confined_path(root, path)

        return Result(True, output=("\n".join(walk(target, depth, "")) or "(empty directory)") + ("\n\n(Depth clamped to 5)" if depth_clamp else ""))

        
    return ToolSpec(
        name="tree_dir",
        description=f"Generates a tree representation of a directory within the working directory '{root}'.",
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The path to the directory to generate the tree for, relative or absolute, to the working directory. Defaults to the working directory."
                },
                "depth": {
                    "type": "integer",
                    "description": "The depth of the tree to generate. Defaults to 1 (single level like `ls` command)."
                }
            },
            "required": []
        },
        run=tree_dir
    )

def make_write_file(work_dir: str = "workspace") -> ToolSpec:
    """
    Creates a function that writes content to a file within the specified root directory.

    Args:
        work_dir (str): absolute path or relative path to the working directory

    Returns:
        ToolSpec: The write_file tool, ready to register.
    """
    root = Path(work_dir).resolve()

    def _preview(args: dict) -> str:
        """
        Generates a preview of the content to be written to a file, ensuring it is within the working directory.
        
        Args:
            args (dict): A dictionary containing the 'path' and 'content' keys.

        Returns:
            str: A preview of the content to be written to the file.
        """
        path = args.get("path")
        content = args.get("content")

        target = _confined_path(root, path)
        preview_text = "Model wants to write content to a file:\n"
        if target.exists():
            stat = target.stat()
            if stat.st_size != 0:
                preview_text += f"**OVERWRITES** ({stat.st_size} bytes)"
            else:
                preview_text += "**Writes into an empty file**"
        else:
            preview_text += "**Creates new file**"

        preview_text += f" at {target}\n\n"

        return preview_text + shorten_repr(content)

    def write_file(path: str, content: str) -> Result:
        """
        Writes the provided content to a file located at the specified path, ensuring it is within the working directory.
        
        Args:
            path (str): The path to the file to write.
            content (str): The content to write to the file.
        
        Returns:
            Result: A success message if the write operation was successful.
        """
        target = _confined_path(root, path)

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8"))
        return Result(True, output=f"Content written to {target}")

    return ToolSpec(
        name="write_file",
        description=f"Writes content to a file within the working directory '{root}'.",
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The path to the file to write, relative or absolute, to the working directory."
                },
                "content": {
                    "type": "string",
                    "description": "The content to write to the file."
                }
            },
            "required": ["path", "content"]
        },
        run=write_file,
        risky=True,
        preview=_preview
    )
