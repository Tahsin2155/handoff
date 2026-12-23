from pathlib import Path
from handoff.contract import ToolSpec, Result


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


# will make is tree dir, with depth defaul to 1 to make is work similar to this make_list_dir function,
# but with depth parameter to control how deep the tree should go,
# and the output should be a string representation of the tree structure,
# similar to the tree command in Unix/Linux systems.
def make_list_dir(work_dir: str = "workspace") -> ToolSpec:
    """
    Creates a function that lists files in a directory within the specified root directory.

    Args:
        work_dir (str): absolute path or relative path to the working directory

    Returns:
        ToolSpec: The list_dir tool, ready to register.
    """
    root = Path(work_dir).resolve()

    def list_dir(path: str = ".") -> Result:
        """
        Lists the contents of a directory located at the specified path, ensuring it is within the working directory.
        
        Args:
            path (str): The path to the directory to list.
        
        Returns:
            Result: A list of file and directory names in the specified directory.
        """
            
        target = _confined_path(root, path)
        

        items = sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))

        names = [item.name + "/" if item.is_dir() else item.name for item in items]

        return Result(True, output=("\n".join(names) or "(empty directory)"))

    return ToolSpec(
        name="list_dir",
        description=f"Lists files in a directory within the working directory '{root}'.",
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The path to the directory to list, relative or absolute, to the working directory."
                }
            },
            "required": []
        },
        run=list_dir
    )

