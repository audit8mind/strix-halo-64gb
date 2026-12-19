"""Check the historical Gufo tool-call patch against known Git blobs, offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


LOCK = Path(__file__).resolve().parents[1] / "sources.json"


def read_match(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {path.name}. Check revision and LF endings.")
    return data


def git(root, *args, data=None):
    p = subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(root), *args], input=data,
                       env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
                       capture_output=True, check=True)
    return p.stdout.strip().decode("ascii")


def verify(gufo, extension):
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    patch = lock["tool_patch"]
    files = patch["targets"]
    buf = read_match(extension / patch["path"], patch["sha256"])
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        git(work, "init", "-q", "--object-format=sha1")
        for name, spec in files.items():
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Invalid target path")
            dst = work / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(read_match(gufo / name, spec["sha256"]))
        for options in [("--check",), (), ("--reverse", "--check"), ("--reverse",)]:
            git(work, "apply", *options, "-", data=buf)
            if "--check" in options:
                continue
            for name, spec in files.items():
                current = git(work, "hash-object", "--no-filters", name)
                if current != spec["before" if options else "after"]:
                    raise ValueError(f"Unexpected patch result: {name}")
    print("PASS: pinned Gufo tool-call patch applied and reversed on two exact file copies.")
    print("This check covers the two upstream files only.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gufo", type=Path)
    parser.add_argument("extension", type=Path)
    args = parser.parse_args()
    try:
        verify(args.gufo, args.extension)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"FAIL: {exc}\n")


if __name__ == "__main__":
    main()
