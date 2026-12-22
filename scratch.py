from pathlib import Path
root = Path("D:/Developments/Projects/handoff/workspace").resolve()
print("Root:", root)
for p in ["notes.txt", "sub/../notes.txt", "../secrets.txt", "D:/Developments/Projects/handoff/workspace/notes.txt", "D:/Developments/Projects/handoff/secrets.txt"]:
    target = (root / p).resolve()
    print(p, "->\t", target, "\t", target.is_relative_to(root))