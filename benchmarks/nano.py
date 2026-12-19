"""Rebuild the December lookup from Gufo docs. Send requests only with --run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request

CODES = ["VX-3795-TF", "RT-8825-LD", "QW-7133-TF", "VX-8670-TD"]


def section(text, chars, codes, sha):
    body = text[:chars]
    lines = body[:body.rfind("\n")].split("\n")
    for fraction, letter, code in [(0.7, "B", codes[1]), (0.3, "A", codes[0])]:
        lines.insert(int(len(lines) * fraction),
                     f"\nTESTHINWEIS: Der Freigabecode für Abschnitt {letter} lautet {code}.\n")
    result = "\n".join(lines)
    if hashlib.sha256(result.encode()).hexdigest() != sha:
        raise ValueError("Unexpected Gufo documentation. Use the prepared tree on Linux.")
    return result


def corpus(gufo):
    docs = gufo / "docs"
    parts = []
    for root, _, names in sorted(os.walk(docs)):
        for name in sorted(names):
            path = Path(root) / name
            if name.endswith(".md") and path.stat().st_size < 200000:
                parts.append(f"\n\n### Datei: {path.relative_to(docs).as_posix()}\n\n"
                             + path.read_text(encoding="utf-8", errors="replace"))
    return "".join(parts)


def prompt(gufo):
    text = corpus(gufo)
    a = section(text, 483920, CODES[:2], "6b12038e10ae21fadce6b3e755c6676e05003a0ccbb77f87bbe09078b2b901f6")
    b = section(text, 285693, CODES[2:], "42cfd50221f36ae60e29b461a9e8e356de4ba8859e4ff4745481abfc711f8bde")
    b = b.replace("Abschnitt A lautet", "Abschnitt C lautet").replace("Abschnitt B lautet", "Abschnitt D lautet")
    return ("Suche in beiden Textteilen die vier TESTHINWEISE.\n" + a + "\n" + b +
            "\nWie lauten die vier Freigabecodes in den TESTHINWEISEN zu den Abschnitten A, B, C und D? "
            "Antworte nur mit den vier Codes in dieser Reihenfolge.")


def send(body, port=18196):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                                 json.dumps(dict(body, stream=True, stream_options={"include_usage": True})).encode(),
                                 {"Content-Type": "application/json"})
    start = time.monotonic()
    first = finish = usage = None
    text, calls = [], {}
    with urllib.request.urlopen(req, timeout=1200) as response:
        for line in response:
            if not line.startswith(b"data:"):
                continue
            payload = line[5:].strip()
            if payload == b"[DONE]":
                break
            item = json.loads(payload)
            if "error" in item:
                raise RuntimeError(item["error"])
            usage = item.get("usage") or usage
            for choice in item.get("choices", []):
                delta = choice.get("delta") or {}
                finish = choice.get("finish_reason") or finish
                if first is None and any(delta.get(k) for k in
                                         ["reasoning", "reasoning_content", "content", "tool_calls"]):
                    first = time.monotonic() - start
                text.append(delta.get("content") or "")
                for call in delta.get("tool_calls") or []:
                    obj = calls.setdefault(call["index"], {"id": "", "type": "function",
                                                            "function": {"name": "", "arguments": ""}})
                    obj["id"] += call.get("id") or ""
                    for key in ("name", "arguments"):
                        obj["function"][key] += (call.get("function") or {}).get(key) or ""
    if not usage or not finish or first is None:
        raise ValueError("Incomplete SSE reply")
    stats = {k: usage.get(k) for k in ["prompt_tokens", "completion_tokens", "cached_tokens",
                                       "prompt_tokens_per_second", "completion_tokens_per_second"]}
    stats.update(client_ttft_s=round(first, 3), wall_s=round(time.monotonic() - start, 3), finish=finish)
    return "".join(text), list(calls.values()), stats


def ordered(text):
    positions = [text.find(code) for code in CODES]
    return min(positions) >= 0 and positions == sorted(positions)


def tool_probe():
    # The tool is a stub. No file is opened.
    tools = [dict(type="function", function=dict(name="read_file", description="Read a text file and return its content.",
             parameters=dict(type="object", properties=dict(path=dict(type="string", description="Absolute path of the file")),
                             required=["path"])))]
    messages = [dict(role="user", content="Lies die Datei /etc/hostname mit dem Werkzeug read_file und nenne mir danach ihren Inhalt.")]
    body = dict(model="nemochonk-nano", messages=messages, tools=tools, temperature=0,
                reasoning_effort="low", max_tokens=600)
    text, calls, stats = send(body)
    print(json.dumps(stats))
    if (len(calls) != 1 or calls[0]["function"]["name"] != "read_file"
            or json.loads(calls[0]["function"]["arguments"]) != {"path": "/etc/hostname"}):
        raise ValueError("Unexpected tool request")
    messages.extend([dict(role="assistant", content=text or None, tool_calls=calls),
                     dict(role="tool", tool_call_id=calls[0]["id"], content="pruefstand-7431\n")])
    text, calls, stats = send(dict(body, max_tokens=400))
    print(json.dumps(stats))
    if calls or "pruefstand-7431" not in text or stats["finish"] != "stop":
        raise ValueError("Tool result missing")


def followup(gufo, size, run):
    if size == 128:
        chars, codes = 483920, CODES[:2]
        sha = "6b12038e10ae21fadce6b3e755c6676e05003a0ccbb77f87bbe09078b2b901f6"
    else:
        chars, codes = 957152, ["KX-5386-NA", "ZL-8661-TB"]
        sha = "16347d2ce20323aeebf32c530dab0f9c7768c108613d16df929c71851ab5c290"
    filler = section(corpus(gufo), chars, codes, sha)
    first = ("Lauf 000000064. Unten steht ein langer technischer Text. Lies ihn und beantworte die Frage am Ende.\n\n"
             + filler + "\n\nFrage: Wie lautet der Freigabecode für Abschnitt A, der im Text als Testhinweis steht? "
             "Antworte nur mit dem Code.")
    print("prompt_sha256=" + hashlib.sha256(first.encode()).hexdigest(), flush=True)
    if not run:
        return
    second = "Und wie lautet der Freigabecode für Abschnitt B aus demselben Text? Antworte nur mit dem Code."
    messages = []
    ok = True
    for question, code in zip((first, second), codes):
        messages.append(dict(role="user", content=question))
        answer, calls, stats = send(dict(model="nemochonk-nano", messages=messages,
                                         temperature=0, reasoning_effort="low", max_tokens=300))
        found = code in answer and not calls and stats["finish"] == "stop"
        print(json.dumps(dict(stats, found=found)), flush=True)
        ok = ok and found
        messages.append(dict(role="assistant", content=answer))
    if not ok:
        raise ValueError("Missing code or incomplete reply")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("gufo", type=Path)
    cli.add_argument("--limit", choices=(512, 4096), default=4096, type=int)
    cli.add_argument("--run", action="store_true")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--followup", type=int, choices=(128, 256), help="Two-turn checkpoint probe")
    mode.add_argument("--tool", action="store_true", help="Run the short mock tool test instead")
    args = cli.parse_args()
    if args.followup:
        return followup(args.gufo, args.followup, args.run)
    if args.tool:
        if not args.run:
            cli.error("Add --run for a local tool round trip")
        return tool_probe()
    content = prompt(args.gufo)
    print("prompt_sha256=" + hashlib.sha256(content.encode()).hexdigest(), flush=True)
    if not args.run:
        return
    answer, calls, stats = send(dict(model="nemochonk-nano", messages=[dict(role="user", content=content)],
                                     temperature=1.0, top_p=1.0, min_p=0.005, reasoning_effort="low",
                                     max_tokens=args.limit))
    print(json.dumps(dict(stats, ordered=ordered(answer))))
    if stats["prompt_tokens"] != 189165 or stats["cached_tokens"] != 0:
        raise ValueError("Input length or reuse differs from the fresh trial")
    if calls or stats["finish"] != "stop" or not ordered(answer):
        raise ValueError("No complete visible four-code answer")


if __name__ == "__main__":
    main()
