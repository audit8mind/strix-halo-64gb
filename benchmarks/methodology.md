# Benchmark method

Start with the upstream benchmark. Extend it one variable at a time.
Then check how long the configuration remains usable under load on 64 GB.

This is the plan for new measurements. Earlier reports keep their original methods.

## 1. Reproduce the reference

Pin the upstream instructions, tool revision, engine, extension, weights,
quantization, drafter and KV format. Record the command, hardware, power limit,
sampling settings, warm-up and starting cache state. List every difference
beside the result. If the reference does not fit, record where it failed and
give the reduced configuration its own row.

Keep upstream figures, local measurements and calculations separate.
Preserve the tool's output and aggregation method. For local comparisons,
use at least three measured runs per setting where feasible. Show the sample count,
median and range. Report failures and incomplete runs alongside timings.

### Proposed first comparison · Nano EXL3 3.16 bpw

Check each setting against the [euroKitty v0.1.2 benchmark notes](https://github.com/abliter8-ai/euroKitty-Gufo-extension/blob/ee1130e0c6da1e0f05b32d13a0bc3ec771250597/docs/BENCHMARKS.md)
before running Gufo's `model-bench.py`. These are test targets. The
[seven short requests and blind reviews](../profiles/nano-exl3.md) used a different workload.

| Test | Starting depth | Fresh prompt + generation | Variable |
| --- | --- | --- | --- |
| Single user | 0, 4K, 16K, 32K | 2,048 + 128 | Autoregressive vs MTP s125 |
| Concurrent users | As specified upstream | 1,024 + 128 per user | 1, 2, 4, 8 users |

Allow room for the prompt and output beyond the starting depth. Record the
actual allocation. A 32K slot cannot start at 32K and still accept new tokens.

## 2. Extend the workload

- Try 64K, 128K, 192K and 256K where supported. At each capacity, sample
  25%, 50%, 75% and 95% occupancy with the same continuation task.
- Compare MTP on and off, then vary the dense prefill cache separately.
  Keep prompts fixed and record differences in generated length and content.
- Measure cold startup with and without preloading. Include preload time
  and distinguish a process restart from a cold OS page cache.
- Add an image after a long text sequence. Record memory before, during
  and after the request. Check the visible answer.
- For [Pi workloads](pi/README.md), report task correctness, reasoning and
  visible output, tool calls, retries and elapsed time through completion.

## 3. Test operating limits

**Does the fifth near-full context perform like the first?**

Keep one server process running throughout each sequence. Fix the slot count,
cache budgets, output allowance and sampling settings. Use independent synthetic
histories with equal token counts and a different marker near the start of each.

1. Fill A to a fixed target between 90% and 95% of the configured context.
   Reserve space for three equal-length follow-up prompts and their replies.
2. Ask for the marker on each follow-up. Check the expected value and reject
   markers from other histories. Record the actual token counts.
3. Repeat with B, C, D and E. Compare fresh fills A and E, then compare their
   corresponding follow-ups. Keep all five readings and any failed attempts.
4. In a separate sequence, run A → B → A → C → A → D → A → E → A.
   Replay the same saved A history on each return. Record live reuse, RAM or
   SSD restore, or fresh prefill. Mark the source unknown if the engine cannot
   identify it. A correct marker alone cannot prove a cache hit.

Start each independent trial from the same recorded baseline. Rotate the
histories across trials so a particular prompt does not always come fifth.
Check the fresh token count before comparing fill times. Report any prefix
reuse separately. Five fills in one process share state.

If the server rejects a request, loses a session or restarts,
record the last successful step and the failure before changing the setup.

## What to record

| Scope | Measurements |
| --- | --- |
| Request | Starting depth, fresh and reused input, generated tokens, fresh prefill and decode tok/s, server TTFT, client time to first token and first visible text |
| Drafting | Accepted and proposed tokens, draft rounds and output tokens per round |
| Capacity | Configured slots, shared pool, observed busy slots, actual KV occupancy if exposed, checkpoint captures, evictions and restores |
| Host | Available RAM, GTT used, major page faults, NVMe reads and writes, swap-in and swap-out, power and temperature |

Align request events with timestamped host samples. Report the sampling interval,
gaps and counter deltas. RAM and GTT overlap on unified memory. Host counters
include other processes.

For concurrency, publish the original tool metric alongside **aggregate output
tok/s**. Divide total generated tokens by wall time from the first submission
to the last completion, including queueing and prefill. Report actual overlap,
per-request latency and failed requests. Summing individual decode rates
overstates throughput when requests only partly overlap.

Publish the method, version pins and sanitized counters together. Keep private
prompts, tool payloads, local paths and credentials out of the results.
