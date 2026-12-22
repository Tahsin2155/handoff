from pathlib import Path
from handoff.contract import ToolSpec, Result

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
        target = (root / path).resolve()

        if not target.is_relative_to(root):
            return Result(False, error=f"Access to '{target}' is denied. It is outside the working directory '{root}'.")

        return Result(True, output=target.read_text(encoding="utf-8"))
        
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