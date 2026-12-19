"""Hash sorted relative paths, symlink targets and file contents, ignoring timestamps."""
import hashlib
import os
from pathlib import Path
import sys


def fingerprint(root):
    if not root.is_dir():
        raise ValueError(f"Missing directory: {root}")
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if path.is_symlink():
            item = b"L" + os.fsencode(os.readlink(path))
        elif path.is_file():
            item = b"F" + hashlib.sha256(path.read_bytes()).digest()
        else:
            continue
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + item + b"\0")
    return digest.hexdigest()


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(fingerprint(Path(arg)), arg)
