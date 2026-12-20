# Glimmer on one 64 GB Strix Halo

20 December 2026 · [Muse Glimmer 1.5, native INT4](../profiles/glimmer.md) · High reasoning

Two independent Pi coding tasks finished 91 model calls in the same Gufo process.
The agents generated 88,836 tokens including reasoning and tool calls. The last turns
reached **103,212** and **149,266** tokens including output. These are separate
endpoints in time. Four full 524,288-token contexts remain untested.

| Workload | Calls | Largest input | Generated | Reused | Fresh tok/s | Decode tok/s | Median TTFT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Agent A | 32 | 102,463 | 34,896 | 97.06% | 439.9 | 33.8 | 759 ms |
| Agent B | 59 | 148,449 | 53,940 | 98.50% | 373.0 | 37.4 | 958 ms |
| Single agent, all completed calls | 80 | 153,383 | 67,419 | 98.97% | 391.5 | 46.0 | 497 ms |
| Single agent, before interruption | 24 | 97,396 | 33,607 | 94.93% | 496.0 | 48.0 | 812 ms |
| Same agent, after resume | 56 | 153,383 | 33,812 | 99.68% | 245.8 | 44.1 | 479 ms |

The last two rows split the 80 completed calls around one failed stream.
Each successful Pi call matched one Gufo completion by fresh, cached and generated token counts.
Reuse divides total cached input by total input. Rates divide total tokens by summed
phase times reconstructed from Gufo's reported rates. TTFT runs to the first token,
which can be reasoning. The tasks differed. The table cannot isolate a concurrency penalty.

## Where the time went

Gufo reported batch width two on 43 of the 91 calls. In **296 one-second bins**
both agents reported decode progress. The median sum of their running decode
rates was **65.2 tok/s**. We averaged repeated `avg_tps` reports per request within
each second before adding the two rates. One more second contained two successive
requests from the same agent and was excluded. These are sampled running rates.
Over the full 2,042 s from first request to last completion, including
prefill, tool work and gaps, the two agents generated **43.5 tok/s** together.

One answer produced 3,341 tokens. Gufo reported 20.2 tok/s decode, but 245.59 s
elapsed from first token to completion, or 13.6 tok/s. About 107 s of that interval
overlapped other requests waiting for their first token. Two of those requests
had 14,952 and 14,999 fresh tokens. During one such prefill, the first stream
advanced by only 49 tokens in 11 s. Request timestamps have one-second resolution.
The overlap includes queueing and scheduling. It cannot attribute every lost second to prefill.

## Memory during the paired run

During 646 host samples over 1,951 s, available RAM reached 5.89 GiB and GTT use
peaked at 48.13 GiB. The host paged in 2,458 pages, paged out zero and recorded
no OOM kill. Sampling began about 94 s after the first request. The counters do
not cover that opening interval.

## Recovery after a failed tool call

Call 25 spent **259.6 s** generating 12,788 of the 16,384 allowed tokens.
HTTP 200 and `finish=stop` accompanied `outcome=stream_error` and
`error_code=generation_failed`. Gufo could not reconcile the streamed tool
call with its [final parse](https://github.com/gufo-org/gufo/blob/107c2c2f88de1d6c2a7df130b3b9b8edcbd6d816/src/serving/text/generation_parse/src/stream/tool_deltas.rs#L65-L90).
The raw arguments were unavailable. Pi recorded zero output and no tool result.
This cost 13.3% of the single agent's total server time. Check the final stream
outcome and inspect the target file before retrying an edit.

After manual continuation, Gufo restored **97,396 of 97,659** input tokens
from RAM in 25.3 ms. That checkpoint matched the preceding successful input.
With 263 fresh tokens, TTFT was 866 ms. The following 55
calls all reused live state. The last turn reached 153,938 tokens including
output. This tests recovery in the same process. Disk checkpoints were off.
The 307 host samples for this task cover only part of the first leg.

## What changed decode speed

One active request, High reasoning, adaptive DFlash-2. Medians across successful
calls with at least 500 generated tokens in the single-agent run.

| Output | Calls | Input tokens | Accepted | Proposed/round | Output/draft round | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Code writes and edits | 13 | 103,245 | 45.8% | 11.32 | 6.14 | 60.8 |
| Reasoning-heavy | 8 | 107,008 | 27.1% | 6.21 | 2.64 | 28.8 |

Code calls targeted source files with at most 20% reasoning. Reasoning-heavy
calls spent at least 60% of output on reasoning. Eight other long calls were
excluded. Counts include tool syntax. Acceptance divides accepted by proposed
tokens. [Draft rounds](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/d6bc049e7ff9d79e1bdecddce76cac5cfae0d214/runner.cpp#L777-L785)
yield one base token plus accepted tokens per round. Across all 80 completed
calls we counted 14,668 draft rounds and 88 steps without drafts.

In two mixed writes, progress rose from about 24 to 61 and 25 to 66 tok/s
across the estimated reasoning boundary. Median SoC power stayed near 85 W
on both sides. We skipped 50 tokens either side of Pi's reasoning count and
used the first and last progress samples in each segment. Boundaries are approximate.

Code ranged from 42.9 to 70.9 tok/s in this group. Restricting both groups
to 500–2,000 tokens gave 53.5 versus 29.3 tok/s (6 and 7 calls). In the
earlier paired run, the same 500-token minimum at batch width two gave
45.15 versus 18.7 tok/s (6 and 5 calls). These are engine rates.

A short shell command reached 135.1 tok/s over five rounds and then failed.
The final answer ran at 23.3 tok/s. One answer cannot establish a general
rate for prose.

## Context depth and draft efficiency

Context depth was easier to see in time per step. We divided elapsed time
after the first token by (generated − accepted) tokens. Two code writes at
48,082 and 91,607 input tokens took 94.6 and 103.1 ms per step. Output
per draft round rose from 6.26 to 6.94, keeping decode near 66 tok/s.
Draft width and content also varied, so the effect of depth alone is unknown.

## Four slots with a queue

In a separate short test, each agent had to call a tool and return a unique
fixture value. Three groups per width. Medians include both requests per job.

| Agents | Correct jobs | Time for group | First tool token | Combined output tok/s |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 6/6 | 4.79 s | 0.49 s | 92.2 |
| 3 | 9/9 | 6.50 s | 0.65 s | 97.0 |
| 4 | 12/12 | 8.18 s | 0.69 s | 96.6 |

With four slots, separate streaming tests completed 15/15 streams from five
callers and 24/24 from eight. The last caller waited a median 8.66 and 10.98 s
respectively for the first token. Those short streams could spend all 192 tokens
on reasoning. Stream completion alone says little about answer quality.

With **eight 192K slots** on the same pins, only 12/15 streams at five callers
and 12/24 at eight completed successfully. All three deliberately late fifth
requests failed too. Across the scaling and crossover tests, 20 responses started
with HTTP 200 and failed with `text runner cannot decode a step with a pending token`.
The [extension](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/d6bc049e7ff9d79e1bdecddce76cac5cfae0d214/engine.hpp#L49-L54)
allows eight regular rows and four drafting sessions. The failure mechanism remains
open. Four slots limit active work while additional clients wait.

[Aggregated agent counters](glimmer.json) · Private prompts and tool payloads are omitted.
The original development tasks cannot be replayed from these counters.
