#!/usr/bin/env python3
"""Generate a synthetic lookup prompt or score a saved Chat Completions reply offline."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def build(rows: int, seed: int) -> tuple[bytes, str]:
    if not 8 <= rows <= 250_000 or not 0 <= seed < 2**32:
        raise ValueError("expected 8..250000 rows and a seed in 0..4294967295")

    def key(i):
        # An odd multiplier permutes 32-bit IDs without collisions.
        return f"{(i * 2654435761 + seed) % 2**32:08X}"

    def code(i):
        digest = hashlib.sha256(f"halo64-v1/{seed}/{i}".encode("ascii"))
        return digest.hexdigest()[:16].upper()

    targets = [rows * percent // 100 for percent in (65, 5, 95, 35)]
    ids = ", ".join(key(i) for i in targets)
    answer = " ".join(code(i) for i in targets)
    lines = [f"Ledger v1 | rows={rows} | seed={seed}", "ID CODE"]
    lines.extend(f"{key(i)} {code(i)}" for i in range(rows))
    lines += [
        "",
        f"Look up the codes for these four IDs in this exact order: {ids}.",
        "Reply with only the four uppercase codes separated by single spaces.",
    ]
    return ("\n".join(lines) + "\n").encode("ascii"), answer


def check_reply(path: Path, answer: str) -> None:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    choices = data.get("choices") if isinstance(data, dict) else None
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        raise ValueError("expected one Chat Completions choice")
    choice = choices[0]
    if choice.get("finish_reason") != "stop":
        raise ValueError("expected finish_reason=stop")
    message = choice.get("message")
    if not isinstance(message, dict) or message.get("role") != "assistant":
        raise ValueError("expected an assistant message")
    if any(message.get(k) for k in ("refusal", "tool_calls", "function_call")):
        raise ValueError("refusal or tool call")
    content = message.get("content")
    if not isinstance(content, str) or content.strip(" \r\n\t") != answer:
        raise ValueError("visible content failed the exact ordered four-code check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="create a new UTF-8 prompt file")
    generate.add_argument("prompt", type=Path)
    generate.add_argument("--rows", type=int, default=4096)
    generate.add_argument("--seed", type=int, default=64)
    check = commands.add_parser("check", help="verify the prompt and a local JSON reply")
    check.add_argument("prompt", type=Path)
    check.add_argument("response", type=Path)
    args = parser.parse_args()

    if args.command == "generate":
        prompt, _ = build(args.rows, args.seed)
        with args.prompt.open("xb") as output:
            output.write(prompt)
    else:
        prompt = args.prompt.read_bytes()
        header = re.fullmatch(rb"Ledger v1 \| rows=(\d+) \| seed=(\d+)", prompt.partition(b"\n")[0])
        if not header:
            raise ValueError("unrecognized prompt header")
        original, answer = build(int(header[1]), int(header[2]))
        if prompt != original:
            raise ValueError("prompt differs from the generated workload")
    print(f"prompt_sha256={hashlib.sha256(prompt).hexdigest()}")
    if args.command == "check":
        check_reply(args.response, answer)
        print("PASS: 4/4 visible codes in order, finish_reason=stop")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"ERROR: {exc}")
