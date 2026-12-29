# Mistral 5 Nano on 64 GB · Crucible 0.56.0

25 December 2026 · AMD Strix Halo · NemoChonk Nano 95B-A7B Preview

The largest prompt reached **376,396 tokens**. The server offered four
384K streams, but its first pool snapshot allowed at most **655,360 unique
token positions** across all four. We saw up to three decoders active at once.

With slot resume enabled and a zero host conversation cache, one 256K
process reused 2,584,857 prompt tokens across 61 turns.
A separate attempt to reserve 512 MiB for conversation history at 384K
failed before the first request.

**28 December update.** [Crucible 0.62.0](nano-crucible-replay.md)
started with a 512 MiB cache, session replay and eight initial segments.
The figures below describe the original 0.56.0 runs.

## What ran

[Crucible 0.56.0](https://github.com/jaedync/crucible-strix-halo/releases/tag/v0.56.0)
on Linux with ROCm 10.2 and the Nano plugin. The engine packed the original
[Nano Preview safetensors](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2).
The index, tokenizer and parameters match revision `734979e`. The run
snapshot checked shard sizes and headers only. It cannot establish full
tensor identity. No weights or engine binaries are included here.

All seven processes used `--fit off --lookup 7 --no-vision --conversation-cache-mib 0`.
The profiles specify automatic MTP (5/3). All 1,001 completed turns
recorded draft proposals. The first two 128K processes and the first
256K process omitted the slot resume flag. The second 256K process and
all three 384K processes passed `--slot-resume 1`.

| Text profile | Streams | Positions per stream | Reserve | Largest prompt | Most fresh tokens | Peak active decoders |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128K | 1 | 131,072 | 5 GiB | 120,431 | 120,431 | 1 |
| 256K | 1 | 262,144 | 4 GiB | 166,904 | 166,904 | 1 |
| 384K shared | 4 | 393,216 | 2 GiB | 376,396 | 311,838 | 3 |

Each maximum is independent. The largest prompt plus its own completion
reached 377,469 tokens. The records do not establish simultaneous occupancy
at those depths or repeated fills to capacity.

## What the requests cost

The sample covers 1,001 completed turns, including short checks. Cancelled
requests are outside these statistics. Prompts, concurrency and cache history
varied. This was a field study without matched A/B trials. The 256K rows
separate two session policies.

| Profile | Turns | Median prompt / fresh | Fresh tok/s | Decode tok/s | TTFT | Reuse | Draft acceptance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128K | 36 | 69,105 / 69,105 | 1,943.1 | 84.09 | 35.534 s | 0% | 56.05% |
| 256K, slot resume flag omitted | 62 | 14,914 / 14,914 | 1,854.6 | 83.15 | 6.944 s | 0% | 58.34% |
| 256K, resume enabled | 61 | 63,891 / 727 | 1,588.2 | 84.69 | 0.445 s | 73.59% | 55.61% |
| 384K, resume enabled | 842 | 164,855 / 941 | 1,254.6 | 66.93 | 0.729 s | 95.71% | 55.85% |

Fresh prefill is the median of each turn's fresh tokens divided by prefill
seconds. TTFT is median server time to first token. Decode divides total
completion tokens by summed decode seconds. Overlapping decoders contribute
separate seconds, so this rate cannot give wall-clock server throughput.
Reuse and draft acceptance are token-weighted shares. Prompt and fresh
medians are calculated separately.

At 256K the median prompt more than quadrupled between processes. The TTFT
difference cannot isolate the effect of slot resume. At 384K, 137,666,845
input tokens came from cache. The 49 turns with zero cached tokens had
median fresh prefill of 1,932.9 tok/s. The counters do not distinguish
retained slot state, shared pages and checkpoint restores. They give no
evidence of persistence across a restart.

## Time to first token

Median server TTFT was **0.7824 s**. Of the 33 requests
that took longer than a minute, 29 had no cached tokens. Across all profiles,
**165 of 1,001 requests** (16.48%) had zero reuse and accounted for
**74.47% of recorded prefill time** (5,337.6176 of 7,167.0790 seconds).

| Profile | Turns | P50 (s) | P90 (s) | P95 (s) | P99 (s) | >10 s | >30 s | >60 s | Zero-reuse turns | Share of prefill time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128K | 36 | 35.534 | 58.674 | 61.521 | 63.838 | 31 | 21 | 3 | 36 | 100.00% |
| 256K, both policies | 123 | 0.660 | 67.519 | 77.729 | 88.591 | 37 | 32 | 17 | 80 | 97.98% |
| 384K | 842 | 0.729 | 8.923 | 15.101 | 78.637 | 72 | 25 | 13 | 49 | 52.31% |
| All | 1,001 | 0.782 | 17.049 | 49.308 | 82.779 | 140 | 78 | 33 | 165 | 74.47% |

Percentiles use linear interpolation over individual server TTFTs.
Threshold counts overlap. The last column divides summed prefill seconds
for turns with zero cached tokens by all prefill seconds in that row.
Concurrent requests count separately. The pooled distribution reflects
the workload mix, with 842 turns at 384K.

## Four streams share one pool

Each segment covers 1,024 pages of 64 positions. The first 384K start
illustrates three different meanings of capacity.

| Quantity | Segments | Positions | Basis |
| --- | ---: | ---: | --- |
| KV allowance at admission | 6 | 393,216 | One context at 6,440 bytes per position |
| Allocated at the initial snapshot | 2 | 131,072 | All 2,048 pages free |
| Reported growth limit at that start | 10 | 655,360 | 1.67 full stream lengths |

Admission budgeted 2,415 MiB for shared KV. The runtime reported 804.5 MiB
allocated and a 4,022.5 MiB ceiling. Each runtime segment holds 65,536
positions at 6,436 bytes each (402.25 MiB).

Crucible 0.56.0 [budgets four extra bytes per token for a reusable DSA score buffer](https://github.com/jaedync/crucible-strix-halo/blob/8b86ca65ef25c7033a879a5e95b64713b833b1b0/engine/runtime/kv_page_pool.h#L47-L70).
That adds 65,536 × 4 bytes = **256 KiB per segment** to the estimate,
bringing it to 402.5 MiB per segment or 1.5 MiB extra across six segments.
The allowance adds no token positions.

Four unrelated full prompts would need 1,572,864 positions before output.
Shared prefixes can reduce the physical requirement. The initial ceiling
does not prove that the pool grew to ten segments under load.

## The last 384K run slowed down

All three processes used the same nominal text settings, including slot
resume and zero host cache. RAM and GTT are host observations on unified
memory. Their extrema can occur at different times and must not be added.

| Start, CET | Turns | Median prompt / fresh | Reuse | Decode tok/s | TTFT | Peak decoders | Min available / peak GTT, MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15:57 | 693 | 154,518 / 916 | 95.83% | 69.18 | 0.690 s | 3 | 3,762 / 56,319 |
| 20:03 | 114 | 202,780.5 / 672 | 97.39% | 69.48 | 0.631 s | 1 | 4,389 / 56,319 |
| 21:00 | 35 | 271,911 / 2,179 | 87.11% | 32.32 | 2.290 s | 2 | 5,098 / 55,511 |

The first 807 turns combined yielded 69.23 tok/s. The last 35 were **53.3%
slower** on the same measure, even as draft acceptance rose to 61.95%
and the minimum available RAM increased. The last group also had longer
prompts and more fresh work. Four of its 35 turns had zero reuse. They
accounted for 457.2434 of 571.3284 prefill seconds (80.03%) and both TTFTs
above 60 seconds. Prefill time is excluded from the decode rate.

The **21:00 decode regression remains unexplained**. A power-profile change
was observed during the study. Its timing relative to these runs and the
effective power limit per request are unknown. It is a potential confounder
alongside workload mix, decoder overlap and memory pressure.

## Where startup failed

Crucible checks the unified memory budget before loading. Native KV
allocation can still fail later.

| Attempt | Reserve | Host cache | Outcome |
| --- | ---: | ---: | --- |
| 128K text | 6 GiB | 0 MiB | Admission refused. 57.2 GiB required against 56.8 GiB available. |
| 128K text | 5 GiB | 0 MiB | Started. Two short probes confirmed MTP. |
| 128K vision | 3 GiB | 0 MiB | Admission refused. 57.8 GiB required against 56.1 GiB available. No image was processed. |
| 256K text, session replay on | 4 GiB | 2,048 MiB | Two starts passed admission and failed native KV allocation. |
| 384K text, session replay off | 2 GiB | 512 MiB | 25 December, 20:55 CET. Native KV check failed, exit 4. No performance sample. |

The 128K calculation includes one extra 412,160-byte page per slot in
state and scratch. At 6 GiB reserve, this gives 57.180 GiB required.
The available budget varies by start and the refusal message rounds to
one decimal place.

The two 128K probes were outside the 1,001 turns. MTP accepted 105 of
146 draft tokens. One answer hit the 128-token cap. The other stopped
normally with the expected answer. Across the field records, 994 turns
ended with `stop` and seven with `length`. These labels do not grade answers.

The failed 512 MiB start and the slower 21:00 process were separate events.
There is no 0 versus 512 MiB performance comparison. A matched replay,
answer checks at depth and a restart test remain open.
