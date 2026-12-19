"""Recreate the two Nano source trees from verified release inputs. Linux, Python 3.12+."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

import check_patch
from tree_hash import fingerprint

ROOT = Path(__file__).resolve().parents[1]


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, got {actual}")


def unpack(source, spec, dest):
    archive = source / spec["archive"]
    check(hashlib.sha256(archive.read_bytes()).hexdigest(), spec["sha256"], archive.name)
    with tarfile.open(archive) as tf:
        tf.extractall(dest.parent, filter="data")
    (dest.parent / archive.name.removesuffix(".tar.gz")).rename(dest)
    check(fingerprint(dest), spec["before"], dest.name)


def apply(tree, patch):
    subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn",
                    str(patch.resolve())], cwd=tree, check=True)


def prepare(source, work, historical=False):
    lock = json.loads((ROOT / "sources.json").read_text())
    if work.is_relative_to(ROOT):
        raise ValueError("Use a new build directory outside the checkout")
    work.mkdir(parents=True)
    gufo, ext = work / "gufo-src", work / "ext-active"
    unpack(source, lock["gufo_nano"], gufo)
    unpack(source, lock["extension_nano"], ext)
    check_patch.verify(gufo, ext)
    apply(gufo, ext / lock["tool_patch"]["path"])
    check(fingerprint(gufo), lock["gufo_nano"]["after"], "patched Gufo")
    series = lock["series"][:4] if historical else lock["series"]
    for entry in series:
        patch = ROOT / "engines/nano/patches" / entry["file"]
        check_patch.read_match(patch, entry["sha256"])
        apply(ext, patch)
        check(fingerprint(ext), entry["tree"], patch.name)
        print("OK", patch.name)
    if not historical:
        check(fingerprint(ext), lock["extension_nano"]["after"], "patched extension")
    shutil.copyfile(ROOT / "engines/nano/sdk.sh", work / "env.sh")
    print("Both source trees match the recorded build inputs.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("new_directory", type=Path)
    cli.add_argument("--historical", action="store_true", help="Stop at 13bf919 for the non-MTP runs")
    args = cli.parse_args()
    prepare(args.archives.resolve(), args.new_directory.resolve(), args.historical)
