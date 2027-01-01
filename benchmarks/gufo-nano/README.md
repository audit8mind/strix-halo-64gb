# Nano on Gufo · where the memory goes

31 December 2026 – 1 January 2027 · 64 GB · UD-Q4_K_XL · MTP · vision enabled

[Standard](../../profiles/nano-gufo.md) · [Elastic](../../profiles/nano-elastic.md) ·
[One long coding session](agent.md)

## What does a third slot cost?

Gufo 0.46.0, automatic expert cache unless capped. We repeated the
two-slot test with the smaller cache to separate slot count from cache size.

| Slots × 512K | Seeded GiB | Solo tok/s | Two decoding, combined tok/s | Solo process reads, MiB/token |
| --- | ---: | ---: | ---: | ---: |
| 3 | 25.97 | 43.38 | 71.62 | 20.82 |
| 2, capped | 25.97 | 46.40 | 75.28 | 17.58 |
| 2 | 31.43 | 58.61 | 96.85 | 5.53 |

At two slots, removing the cap raised solo decode by 26.3%. Changing
from three slots to two at similar cache size gained 7.0%. The larger
cache accounts for most of the observed difference in this workload.
An extra slot has a cost even when the third agent is idle.

One warmup per configuration, then three rounds of one 6,083-token
prompt with 640 output tokens and two 1,171-token prompts with 512 outputs
each. All 27 measured calls reached their limits and corresponding output
digests matched. Solo rates divide output by summed engine decode time.
Paired rates count generated increments over sampled intervals with both
requests in decode, including stalls. Reads use process `read_bytes`
over matching intervals. Repeat rounds reused the prompts in full.
The first solo call reused 13 tokens on three slots and zero on both
two-slot configurations. [Per-round measurements](slots.csv) separate
summed engine decode time from the sampled overlap and client wall time.

Order was fixed as listed. The three-slot process was already running.
A controller pause after five measured calls followed a division by zero
on a fully cached prefill. The run resumed without repeating a request.
The smaller two-slot cache was capped at 27,885,075,169 bytes. Its measured
allocation exceeded the three-slot one by about 0.37 GiB. With two slots
and automatic allocation, available memory reached 4.63 GiB minimum and
the host wrote 140.5 MiB to swap during start, warmup and round one.
This test predates the increase in HTTP body limit.

## Sharing session memory

We compared [parent 87d7969](https://github.com/gufo-org/gufo/commit/87d79697e667b7783520784f3e32f9442ea1b1e5)
and [PR 69d7497](https://github.com/gufo-org/gufo/commit/69d7497d65e043cf9f23175f1f5937af9e0a39a6).
Both builds predate the ranking backport. Two logical 1,048,576-token
slots, 512 MiB RAM checkpoints, three fresh starts per build, medians.

| Measure | Parent | Elastic PR |
| --- | ---: | ---: |
| Loaded experts, GiB | 20.59 | 31.87 |
| First pair, combined tok/s including prefill | 23.2 | 57.2 |
| Process reads for that pair, GiB | 82.17 | 12.73 |
| Later 32-token prompt, server TTFT | 7.56 s | 1.11 s |

The pair produced 640 tokens per lane. In a separate stage the short
request arrived two seconds into a fresh 6,082-token prefill. The PR
changes scheduling as well as memory allocation. We measured the complete
change on its parent. These ratios do not apply to Standard 0.46.0.

One PR start admitted 786,537 and 65,641 prompt tokens together into
one shared 1M budget. The larger prompt took 572.3 s to first token.
We did not establish overlapping decode. Editing its suffix led to
**zero reuse** on 786,545 tokens and 494.8 s wall time. Gufo found no
compatible saved boundary. This was a synthetic capacity test on the
larger pool, separate from the four-slot profile.

## Changing an earlier message

Unranked Elastic, four logical 768K slots. One fresh start per RAM
checkpoint budget. After 65,577 input tokens and an 18-token answer,
we appended a turn, then branched by editing the original user message.

| Request | 512 MiB | 1 GiB |
| --- | ---: | ---: |
| Normal continuation, cached / prompt | 65,595 / 65,607 | 65,595 / 65,607 |
| Edited input, restored from RAM | 16,384 | 49,152 |
| Edited input, fresh | 49,197 | 16,429 |
| Edited input, wall time | 27.27 s | 10.58 s |

The live path needed only 12 new tokens in either case. The larger budget
saved 32,768 tokens of recomputation on the edit. Capture refusals still
occurred. Neither run forced parking or preemption.

## Which experts start in memory?

Same four-slot PR, 1 GiB RAM checkpoints, fresh processes in A B B A A B
order. A used interleaved seeding. B added the 0.46.0 expert ranking.
Both used a 33.75 GiB ceiling and loaded 10,842 entries. We retained
the host page cache. Each batch contained four synthetic programming
prompts totalling 4,664 tokens and 4 × 320 output tokens. We repeated
the batch exactly. No other inference preceded it on that process.

| Median of three starts | A | B |
| --- | ---: | ---: |
| Fresh batch, wall time | 32.06 s | 28.71 s |
| Fresh batch, combined tok/s | 39.9 | 44.6 |
| Repeat batch, combined tok/s | 106.0 | 112.9 |
| Fresh + repeat, wall time | 44.23 s | 40.01 s |
| Fresh + repeat, process reads | 33.97 GiB | 26.84 GiB |

Each rate divides 1,280 output tokens by batch wall time including prefill.
For combined times and reads, sum within each start before taking the
median. Ranking reduced the combined time by **9.5%** and reads by
**21.0%**. Across all eight starts including the single-client check,
all 76 HTTP calls returned 200 and all 38 paired response digests matched.
These checks include vision and continuation. They do not establish quality.

With automatic allocation and one client, the fresh call took 14.18 s
on A and 12.67 s on B. The repeat went the other way, 4.92 s versus
5.65 s, with process reads rising from 0.0023 to 0.7449 GiB. One start
per build leaves that difference open. The [agent run](agent.md) used
automatic allocation with B.

## Repeat the short workloads

Use a dedicated server. Run from the repository root with Python 3.12+.
[workload.py](workload.py) prints request hashes offline by default.
Add `--run` to send the batches to the loopback server on port 8080.
It prints aggregate counters and no response text.

```bash
python3 benchmarks/gufo-nano/workload.py standard
python3 benchmarks/gufo-nano/workload.py ranking
```

- Standard runs a warmup and three solo/pair rounds. To reproduce the
  other rows, change only `--sessions` to 3 or add
  `--expert-cache-bytes 27885075169` to the two-slot launch. Use a new
  process per configuration. The client reports wall rates. The first
  table requires server decode timings and overlapping slot samples.
- For the controlled A/B, replace `elastic` with `elastic-ab` in the
  [launch command](../../profiles/nano-elastic.md#build) for both builds.
  Use `ranking --run` once per fresh process. Expect zero cached tokens
  on the first batch and all 4,664 on the repeat. Check the seed count
  before comparing with [the eight starts](ranking.csv). The last two
  rows use `elastic` and `ranking-one --run`.
- The client reproduces the short text inputs. It omits service control,
  host telemetry, separate vision probes and long capacity trials.
  Keep free memory, swap and temperature visible during testing.
