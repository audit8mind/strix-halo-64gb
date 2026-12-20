"""Fetch or check exact model files and source archives. No model conversion on the server."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "sources.json").read_text())
ARCHIVES = {"sources": ("gufo_nano", "extension_nano"),
            "glimmer-sources": ("gufo_glimmer", "extension_glimmer")}
GROUPS = {"sources": (), "glimmer-sources": (), "glimmer": (),
          "nano": ("nano",), "swift": ("swift", "q8", "vision", "drafter"),
          "replay": ("replay", "vision", "drafter"), "bf16": ("swift", "bf16", "vision", "drafter")}


def files(group):
    for key in ARCHIVES.get(group, ()):
        d = LOCK[key]
        yield d["url"], d["archive"], d["sha256"]
    if group == "glimmer":
        spec = LOCK["glimmer"]
        for line in (ROOT / spec["manifest"]).read_text().splitlines():
            digest, name = line.split()
            if not re.fullmatch(r"(model|assistant)/[A-Za-z0-9][A-Za-z0-9_.-]*", name):
                raise ValueError(f"Invalid Glimmer path: {name}")
            folder, filename = name.split("/")
            d = spec[folder]
            yield f"https://huggingface.co/{d['repo']}/resolve/{d['revision']}/{filename}", name, digest
    for key in GROUPS[group]:
        d = LOCK["models"][key]
        for item in d["files"]:
            url = f"https://huggingface.co/{d['repo']}/resolve/{d['revision']}/{item['path']}"
            yield url, item["file"], item["sha256"]


def verify(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch: {path}")
    print("OK", path, flush=True)


def fetch(url, dest, sha):
    if dest.exists():
        return verify(dest, sha)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    start = part.stat().st_size if part.exists() else 0
    print(f"Fetching {dest.name} from byte {start}", flush=True)
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-"} if start else {})
    with urllib.request.urlopen(req, timeout=120) as src:
        if start and (src.status != 206 or
                      not src.headers.get("Content-Range", "").startswith(f"bytes {start}-")):
            raise ValueError(f"Cannot resume {part}. Move it aside before retrying.")
        with part.open("ab" if start else "xb") as out:
            shutil.copyfileobj(src, out, length=2**20)
    verify(part, sha)
    part.rename(dest)


def patch_header(f):
    header = f.read(1 << 24)
    for key, kind, fmt, old, new in [(b"split.no", 2, "<H", 0, 1),
                                    (b"split.count", 2, "<H", 1, 2),
                                    (b"split.tensors.count", 5, "<i", 882, 912)]:
        marker = struct.pack("<Q", len(key)) + key + struct.pack("<I", kind)
        if header.count(marker) != 1:
            raise ValueError(f"Expected one {key!r}")
        pos = header.index(marker) + len(marker)
        if struct.unpack_from(fmt, header, pos)[0] != old:
            raise ValueError(f"Unexpected value for {key!r}")
        f.seek(pos)
        f.write(struct.pack(fmt, new))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["list", "fetch", "check"])
    cli.add_argument("group", choices=GROUPS)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    folder = args.root / args.group
    for url, name, sha in files(args.group):
        dest = folder / name
        if args.action == "list":
            print(url, "->", dest)
        elif args.action == "check":
            verify(dest, sha)
        else:
            fetch(url, dest, sha)
    if args.group == "bf16" and args.action != "list":
        dest = folder / LOCK["models"]["q8"]["files"][0]["file"]
        sha = LOCK["models"]["bf16"]["split_sha256"]
        if args.action == "fetch" and not dest.exists():
            part = dest.with_suffix(".split-part")
            with (folder / "engram.bf16").open("rb") as src, part.open("x+b") as out:
                shutil.copyfileobj(src, out, length=2**20)
                out.seek(0)
                patch_header(out)
            verify(part, sha)
            os.rename(part, dest)
        verify(dest, sha)


if __name__ == "__main__":
    main()
