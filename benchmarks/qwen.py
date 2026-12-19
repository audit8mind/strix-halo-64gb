"""Loopback only. Independent synthetic conversations or a controlled drafter replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import threading
import time

from nano import send
from retrieval import build


def replay(rows, seed):
    tools = [dict(type="function", function=dict(name=f"lookup_{i}", description=f"Read store {i}",
             parameters={"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]}))
             for i in range(15)]
    content = build(rows, seed)[0].decode()
    body = dict(model="qwen4-q4kxl", messages=[dict(role="user", content=content)], tools=tools,
                reasoning_effort="high", max_tokens=1024)
    for rep in range(3):
        for label, params in [("greedy", dict(temperature=0)),
                              ("sampled", dict(temperature=1, top_p=0.95, top_k=20, seed=1234))]:
            _, calls, stats = send(dict(body, **params), 18194)
            print(json.dumps(dict(stats, rep=rep + 1, mode=label, calls=len(calls))), flush=True)


def parallel(rows, seed, clients, turns):
    barrier = threading.Barrier(clients, timeout=1200)
    start = time.monotonic()

    def worker(i):
        messages = []
        records = []
        try:
            for turn in range(turns):
                data, answer = build(rows if turn == 0 else max(8, rows // 4), seed + clients * turn + i)
                text = f"Session {i}, turn {turn}. Use the last table.\n" + data.decode()
                messages.append(dict(role="user", content=text))
                barrier.wait()
                before = time.monotonic() - start
                result, calls, stats = send(dict(model="swift-q4kxl", messages=messages, temperature=0,
                                                 reasoning_effort="low", max_tokens=650), 18194)
                after = time.monotonic() - start
                if calls:
                    raise ValueError("Unexpected tool request")
                messages.append(dict(role="assistant", content=result))
                row = dict(stats, client=i, turn=turn, start_s=before, end_s=after,
                           exact=result.strip() == answer and stats["finish"] == "stop")
                records.append(row)
                print(json.dumps(row), flush=True)
            return records
        except BaseException:
            barrier.abort()
            raise

    with ThreadPoolExecutor(max_workers=clients) as pool:
        runs = list(pool.map(worker, range(clients)))
    for turn in range(turns):
        rows = [run[turn] for run in runs]
        duration = max(r["end_s"] for r in rows) - min(r["start_s"] for r in rows)
        print(json.dumps(dict(turn=turn, clients=clients,
                              wall_output_tps=sum(r["completion_tokens"] for r in rows) / duration)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["parallel", "replay"])
    cli.add_argument("--rows", type=int)
    cli.add_argument("--seed", type=int, default=64)
    cli.add_argument("--clients", type=int, choices=range(1, 5), default=4)
    cli.add_argument("--turns", type=int, choices=range(1, 17), default=4)
    args = cli.parse_args()
    if args.mode == "replay":
        replay(args.rows or 3600, args.seed)
    else:
        parallel(args.rows or 650, args.seed, args.clients, args.turns)
