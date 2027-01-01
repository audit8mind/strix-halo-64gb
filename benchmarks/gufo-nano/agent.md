# A 593,663-token prompt on 64 GB

1 January 2027 · [Ranked Elastic](../../profiles/nano-elastic.md) · Pi · Blender animation

**402 consecutive follow-ups kept the entire preceding prefix live.**
The final call took 1.22 s to first token. Rebuilding that history
from a cold start was outside this run.

## What the agent delivered

The agent extended an existing Blender scene with a new character,
scripted the animation and produced an editable scene and a 22-second
film with stereo audio. The delivered file contains 528 frames at 24 fps
and 1280 × 720. A single 64 GB Strix Halo served the model for the main
agent and all eight review jobs. Rendering and encoding ran separately.
Elapsed time includes tool execution and waits for reviewers.

Pi recorded one user message, 403 main-agent responses at maximum
thinking and 565 tool calls with matching results over 2 h 44 min.
These counts exclude the reviewers’ own calls and an earlier abandoned
attempt. A tool result can also report an error.

## Prompt and final context

The largest prompt was the input to the final request. Its 593,612
reused tokens plus 51 fresh tokens total **593,663**. The 1,454 tokens
generated in that response brought the context to **595,117**.

Across the session, the main agent added 321,787 fresh input tokens
including the initial 15,193-token prompt. It generated 273,330 tokens,
including 145,108 reported as reasoning. Pi recorded no compaction.

## How much did it reuse?

For every follow-up, Gufo reported `live` and the cached count equalled
the previous prompt plus its generated tokens. The session also balances
end to end (321,787 + 273,330 = 595,117). Summing the prompt of every
call counts history repeatedly. Of those 146,500,108 submitted positions,
146,178,321 were cached (99.78% by token count).

Gufo reported 20 captures for the main requests, all within the first
11 calls. Across the service window Gufo declined 437 frontier checkpoint
captures, 390 for budget and 47 for headroom. Live continuation still worked.
This offers no evidence that a 1 GiB checkpoint cache can recover the
same history after a restart, eviction or an edit to an earlier message.
See the [branching control](README.md#changing-an-earlier-message).

## Decode and response time

Per-call server metrics on the main session. P50 decode was **57.5 tok/s**.
Time to first token was 1.36 s at P50, 6.87 s at P95 and 23.87 s at
the maximum. The initial cold call took 18.35 s to first token.

| Prompt size, K = 1,024 | Calls | Median decode, tok/s | Median TTFT, s | MTP accepted |
| --- | ---: | ---: | ---: | ---: |
| Below 128K | 16 | 53.6 | 6.34 | 59.0% |
| 128K to <256K | 92 | 62.6 | 0.60 | 63.1% |
| 256K to <384K | 105 | 59.6 | 0.72 | 61.6% |
| 384K to <512K | 131 | 51.8 | 2.04 | 65.5% |
| 512K and above | 59 | 56.5 | 1.57 | 63.9% |

The late rebound coincided with less batching. In the 384–512K band,
63 of 131 calls reached a batch width above one. In the final band
only 5 of 59 did. Restricting both bands to width one gives 62.0 and
60.45 tok/s. Content, new input size and concurrent work also changed.
This run cannot isolate the cost of context depth.

| Maximum batch width | Calls | Median decode, tok/s | Median TTFT, s |
| ---: | ---: | ---: | ---: |
| 1 | 285 | 64.2 | 1.24 |
| 2 | 105 | 44.0 | 1.94 |
| 3 | 13 | 29.8 | 3.58 |

[Gufo records peak execution width](https://github.com/gufo-org/gufo/blob/69d7497d65e043cf9f23175f1f5937af9e0a39a6/src/serving/text/text_generation_scheduler.cpp#L1919-L1920).
A request can spend only part of its lifetime at that width. These rates
describe one stream. Multiplying by the width would overstate the evidence
for simultaneous throughput.

## Delegation and disconnects

The main agent requested one story critique and seven targeted visual
checks from separate sessions of the same model. Five reviews requested
changes and one accepted a single still. These checks did not establish
whether an uninformed viewer could follow the story.

Seven of eight delegated jobs finished. One reached its 900 s timeout.
In the same second Gufo logged a cancelled request with 7,170 generated
tokens. Timing suggests a link. We have no common job ID to prove it.

Gufo logged 462 chat requests ending in the window. We matched all
403 main calls uniquely by fresh, cached and output token counts and
checked completion times within one second. We exclude the other 59
from the main statistics. They include four RAM restores.

Eight matched requests were marked `disconnected` by the server. Each
had HTTP 200, `finish=stop`, a recorded Pi response and a full live
continuation. A [transport outcome](https://github.com/gufo-org/gufo/blob/69d7497d65e043cf9f23175f1f5937af9e0a39a6/src/serving/api/router/src/app.rs#L441-L454)
alone would misclassify these turns as lost. Counts cannot establish
byte-for-byte delivery. The ninth disconnect was the cancellation above.

## Memory and storage

- At readiness GTT was 55.90 GiB and available host memory was 3.80 GiB.
  These overlap. The lowest available memory at main request completion
  was 1,566 MiB. A separate model-list poll caught **940 MiB**.
  We have no continuous GTT trace for this run.
- The service logged two session-tail releases of 360 and 306 MiB.
  [Tail trimming](https://github.com/gufo-org/gufo/blob/69d7497d65e043cf9f23175f1f5937af9e0a39a6/src/serving/text/component_cache_support.hpp#L260-L277)
  returns excess pages to the pool or cache. Neither event demonstrates
  eviction and restoration of the main session.
- Across 8,215 expert-cache intervals, the median route hit rate was
  99.7% and the median reported read volume was 2.08 MiB/token.
  All reported 34.14 GiB allocated. These are unweighted interval
  medians across the service, including prefill and worker traffic.
- Over 15 complete host sampling intervals inside the run (about
  150 minutes), NVMe reads averaged 233.6 MiB/s. Swap averaged 6.84
  pages/s in and 8.07 out with 4 KiB pages. These are system-wide
  `sar` counters. Other processes contribute. Neither endpoint of the
  task is covered by those complete intervals.

[Grouped counters](agent.csv) use lower-inclusive 128K bands and peak
width. The last band stops at the observed maximum. Acceptance divides
accepted by proposed tokens. P95 uses nearest rank. Medians use individual
requests and cannot be reconstructed by averaging subgroup medians.
Only aggregates are included. This case measures continuity and latency.
It does not grade the work or establish long-term stability.
