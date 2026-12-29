"""Run synthetic chat streams against a local Crucible server or analyse timings offline."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
import json
from pathlib import Path
import re
import secrets
import threading
import time

HERE = Path(__file__).resolve().parent
MAIN = ("code", "analysis", "prose")
TAGS = ("abcode", "abprose", *MAIN, "short", "inventory", "final")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def stream_options(name, limit):
    options = dict(temperature=0, max_tokens=limit, spec=3, stream=True,
                   stream_options={"include_usage": True}, return_token_ids=True)
    # A unique inventory still shares the chat template with earlier requests.
    if name == "inventory":
        options["cache_control"] = "bypass"
    return options


def intervals(records):
    for name in TAGS:
        r = records[name]
        ids = r["ids"]
        check(r["finish"] in ("stop", "length") and 0 < len(ids) == r["output"],
              f"{name}: incomplete stream")
        check(all(type(t) is int for t in ids) and ids == sorted(ids)
              and 0 <= r["begin"] <= ids[0] <= ids[-1] <= r["end"], f"{name}: bad clock")
        check(0 <= r["cached"] <= r["prompt"], f"{name}: invalid cache count")
    inv = records["inventory"]
    check(inv["prompt"] == 65536 and inv["cached"] == 0, "lookup is not 65,536 fresh tokens")
    first = lambda k: records[k]["ids"][0]
    last = lambda k: records[k]["ids"][-1]
    spans = [
        ("four", MAIN + ("short",), first("short"), last("short")),
        ("before", MAIN, records["short"]["end"], inv["begin"]),
        ("mixed", MAIN, inv["begin"], first("inventory")),
        ("recovery", MAIN, inv["end"], records["final"]["begin"]),
        ("finish", MAIN + ("final",), first("final"), min(last(k) for k in (*MAIN, "final"))),
    ]
    results = {}
    previous = 0
    for label, names, start, end in spans:
        check(previous <= start < end, f"{label}: missing or overlapping window")
        previous = end
        duration = (end - start) / 1e6
        rows = {}
        for k in names:
            check(first(k) <= start and last(k) >= end, f"{label}: {k} ended early")
            ticks = records[k]["ids"]
            gaps = [(x, y) for x, y in zip(ticks, ticks[1:]) if x < end and y > start]
            n = sum(start <= x < end for x in ticks)
            rows[k] = dict(tokens=n, tps=n / duration,
                           intersect_ms=max(((y-x)/1000 for x, y in gaps), default=0),
                           inside_ms=max(((y-x)/1000 for x, y in gaps if start <= x and y <= end),
                                         default=None))
        results[label] = dict(seconds=duration, tps=sum(x["tokens"] for x in rows.values()) / duration,
                              streams=rows)
    return results


def report(data):
    for name, p in intervals(data).items():
        streams = p["streams"]
        crossing = max(x["intersect_ms"] for x in streams.values())
        inside = max((x["inside_ms"] for x in streams.values() if x["inside_ms"] is not None),
                     default=float("nan"))
        print(f"{name:10} {p['seconds']:7.3f} s  {p['tps']:6.2f} tok/s  "
              f"max gap (ms) intersecting {crossing:.2f}  contained {inside:.2f}")
        print("  " + "  ".join(f"{k} {v['tokens']} IDs / {v['tps']:.2f} tok/s"
                                for k, v in streams.items()))


def inventory(seed, count):
    """Use the server chat tokenizer, including the template and role markers."""
    bins = ["B" + hashlib.sha256(f"{seed}:{n}".encode()).hexdigest()[:6].upper()
            for n in range(1, 8801)]
    prefix = (seed + "-inventory\nThis is a synthetic inventory. Use only the records below. "
              "The first field is the row number. The second field is the warehouse bin. "
              "Read the data and answer the question at the end.\n")
    question = ("\nWhat is the exact bin assigned to record 00023? "
                "Return only its seven-character bin ID without punctuation.")
    rows = 8751
    pad = 0
    for _ in range(12):
        text = prefix + "\n".join(f"{i:05} {v}" for i, v in enumerate(bins[:rows], 1))
        text += " a" * pad + question
        delta = 65536 - count(text)
        if delta == 0:
            return text, bins[22]
        if delta + pad < 0:
            rows -= (-delta + 7) // 6
            check(rows >= 23, "unexpected tokenizer")
            pad = 0
        else:
            pad += delta
    raise ValueError("tokenizer did not converge")


def stream(response, now, ready, expected=None):
    ids, text = [], []
    finish = usage = timings = None
    for line in response:
        if not line.startswith(b"data:"):
            continue
        at = now()
        payload = line[5:].strip()
        if payload == b"[DONE]":
            break
        item = json.loads(payload)
        check("error" not in item, "stream error")
        usage = item.get("usage") or usage
        timings = item.get("timings") or timings
        for choice in item.get("choices", []):
            token = choice.get("token_id")
            if token is not None:
                check(type(token) is int, "invalid token ID")
                ids.append(at)
                if len(ids) == 48:
                    ready.set()
            finish = choice.get("finish_reason") or finish
            if expected:
                text.append(choice.get("delta", {}).get("content") or "")
    else:
        raise ValueError("missing SSE terminator")
    check(usage and timings and finish in ("stop", "length"), "missing final counters")
    check(0 < len(ids) == usage["completion_tokens"] == timings["predicted_n"], "ID count mismatch")
    check(timings["cache_n"] + timings["prompt_n"] == usage["prompt_tokens"], "prompt mismatch")
    if expected:
        check("".join(text).strip() == expected, "incorrect inventory answer")
    return dict(end=now(), ids=ids, prompt=usage["prompt_tokens"], cached=timings["cache_n"],
                output=len(ids), finish=finish, accepted=timings.get("draft_n_accepted", 0),
                proposed=timings.get("draft_n", 0))


def run(args):
    jobs = json.loads((HERE / "jobs.json").read_text())
    seed = args.seed or secrets.token_hex(4)
    check(re.fullmatch("[a-z0-9]{8}", seed), "use eight lowercase letters or digits")
    target = args.output
    check(not target.exists(), "choose a new output path")
    origin = time.monotonic_ns()
    now = lambda: (time.monotonic_ns() - origin) // 1000

    def post(path, text, options, read):
        body = dict(model=args.model, messages=[dict(role="user", content=text)],
                    reasoning_effort="off", **options)
        conn = http.client.HTTPConnection("127.0.0.1", args.port, timeout=300)
        try:
            conn.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
            response = conn.getresponse()
            check(response.status == 200, f"{path}: HTTP {response.status}")
            return read(response)
        finally:
            conn.close()

    def count(text):
        return post("/v1/tokenize", text, {}, lambda res: len(json.load(res)["tokens"]))

    lookup, answer = inventory(seed, count)
    jobs["inventory"] = [48, lookup]
    records = {}
    pending = {}

    def request(k, ready):
        limit, text = jobs[k]
        if k in MAIN + ("short", "final"):
            text = seed + "-" + k + "\n" + text
        options = stream_options(k, limit)
        start = now()
        result = post("/v1/chat/completions", text, options,
                      lambda res: stream(res, now, ready, answer if k == "inventory" else None))
        return dict(begin=start, **result)

    with ThreadPoolExecutor(max_workers=4) as executor:
        for k in TAGS:
            for task in pending.values():
                if task.done():
                    task.result()
                    raise ValueError("a background stream finished before the next phase")
            event = threading.Event()
            task = executor.submit(request, k, event)
            if k in MAIN + ("final",):
                pending[k] = task
                if k != "final":
                    while not event.wait(0.05):
                        if task.done():
                            task.result()
                            raise ValueError(f"{k} ended before 48 IDs")
            else:
                records[k] = task.result()
                if k == "inventory":
                    check(records[k]["prompt"] == 65536 and records[k]["cached"] == 0,
                          f"expected 65,536 fresh tokens, got {records[k]['prompt']} total "
                          f"and {records[k]['cached']} cached")
            time.sleep(dict(code=7, analysis=6, prose=5, short=4, inventory=7).get(k, 0))
        records.update({k: task.result() for k, task in pending.items()})
    with target.open("x", encoding="utf8") as f:
        json.dump(records, f, separators=(",", ":"))
    print("Seed", seed)
    report(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    offline = modes.add_parser("analyse")
    offline.add_argument("path", type=Path, nargs="?", default=HERE / "sample.json")
    live = modes.add_parser("run", help="send eight inference requests and local tokenizer calls")
    live.add_argument("output", type=Path)
    live.add_argument("--port", type=int, default=8080)
    live.add_argument("--seed")
    live.add_argument("--model", default="nemochonk-nano-95b-a7b-preview")
    args = parser.parse_args()
    if args.mode == "analyse":
        report(json.loads(args.path.read_bytes()))
    else:
        run(args)


if __name__ == "__main__":
    main()
