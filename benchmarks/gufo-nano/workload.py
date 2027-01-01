"""Recreate the synthetic Nano inputs. Print hashes unless --run is explicit."""
import argparse
import hashlib
import http.client
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

MODEL = "nemochonk-nano-95b-a7b-preview"


def request(case, lane):
    # Keep key order for the original Standard input digests.
    pair = case in ("pair", "ranking")
    seed = (82 if pair else 113 if case == "solo" else 51) + 11 * (lane % 2)
    rows = {"warmup": 140, "solo": 540, "pair": 96, "ranking": 96}[case]
    task = {
        "warmup": "Build an offline audit of request telemetry",
        "solo": "Review a ticket handoff system",
        "pair": "Design a renderer for a weekly calendar",
        "ranking": "Design a renderer for a weekly calendar",
    }[case]
    if lane % 2:
        task = "Implement a parser for an append-only build history"
    if case != "ranking":
        task = ("Synthetic warmup 53. " if case == "warmup" else "Synthetic repeatability study 53. ") + task
    elif lane >= 2:
        task = f"Independent reviewer {lane}. {task}"
    records = []
    for i in range(rows):
        worker = ("oak", "elm", "ash", "fir")[(i + seed) % 4]
        status = ("ok", "retry", "cancel")[(i * i + seed) % 3]
        records.append(f"{i:04d},{worker},{(i*71+seed)%441},{(i*337+seed)%1070},{status}")
    content = (
        f"{task}. Sample records follow in CSV (sequence,worker,start,end,status).\n"
        + "\n".join(records)
        + "\nUse Python 3 with the standard library only. Explain how to handle retries, "
        "duplicate records, out-of-order entries, negative durations, cancellation and "
        "malformed data. Include the complete implementation and a runnable set of at "
        "least eight tests, then discuss its performance and limitations. This is a "
        "design exercise. No tools."
    )
    limit = {"warmup": 192, "solo": 640, "pair": 512, "ranking": 320}[case]
    return dict(model=MODEL, messages=[dict(role="user", content=content)], temperature=0,
                seed=seed + (lane if lane >= 2 else 0), reasoning_effort="high",
                max_tokens=limit, stream=False)


def digest(case, body):
    data = json.dumps(body, sort_keys=case == "ranking").encode()
    return hashlib.sha256(data).hexdigest()


def batch(bodies, port):
    gate = threading.Barrier(len(bodies))

    def send(body):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=600)
        try:
            gate.wait(timeout=10)
            start = time.monotonic()
            conn.request("POST", "/v1/chat/completions", json.dumps(body),
                         {"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read()
            end = time.monotonic()
            if response.status != 200:
                raise RuntimeError(f"HTTP {response.status}")
            result = json.loads(raw)
            usage = result["usage"]
            if usage["completion_tokens"] != body["max_tokens"]:
                raise ValueError("Short output. Exclude this batch from comparisons.")
            return start, end, usage
        finally:
            conn.close()

    with ThreadPoolExecutor(len(bodies)) as pool:
        results = list(pool.map(send, bodies))
    seconds = max(end for _, end, _ in results) - min(start for start, _, _ in results)
    total = sum(u["completion_tokens"] for _, _, u in results)
    return dict(wall_s=seconds, output=total, wall_tps=total/seconds,
                prompt=[u["prompt_tokens"] for _, _, u in results],
                cached=[u.get("cached_tokens", u.get("prompt_tokens_details", {}).get("cached_tokens"))
                        for _, _, u in results])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["standard", "ranking", "ranking-one"])
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--run", action="store_true", help="send batches to a local test server")
    args = parser.parse_args()
    if args.case == "standard":
        plan = [("warmup", 1)] + [("solo", 1), ("pair", 2)] * 3
    else:
        plan = [("ranking", 4 if args.case == "ranking" else 1)] * 2
    for case, count in plan:
        bodies = [request(case, lane) for lane in range(count)]
        result = {"case": case, "sha256": [digest(case, b) for b in bodies]}
        if args.run:
            result.update(batch(bodies, args.port))
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
