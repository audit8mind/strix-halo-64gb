# Muse Glimmer 1.5 · slots, stream cadence and late arrivals

26 December 2026 · 30B · Ryzen AI Max+ 395, Radeon 8060S, 64 GB

Crucible 0.58.2, EXL3-SC 4.0 with the
EXL3 6.0 DFlash-2 assistant in linear mode and a 2 GiB conversation
cache. The [native INT4 check](#native-int4-check) used Gufo.

## Does a smaller configuration help one client?

One active client, 65,536 fresh tokens, synthetic audit task. Two runs
per setting. All six final objects matched. Rates are engine tok/s.
TTFT starts at client submission and includes reasoning. Arithmetic means
except GTT, which is the highest sampled reading across both runs.

| Configured slots × cap | Prefill | TTFT s | Decode | Peak GTT GiB |
|---|---:|---:|---:|---:|
| 6 × 384K | 413.1 | 159.13 | 23.97 | 25.84 |
| 4 × 384K | 415.6 | 158.17 | 24.20 | 25.78 |
| 6 × 128K | 415.4 | 158.11 | 24.26 | 22.59 |

Reducing the slot count changed mean decode by 1.0%. Keeping six slots
and lowering the cap saved 3.25 GiB of observed peak GTT. These runs
leave the cost of filling several slots at once open.

## Where did the extra round time go?

Separate instrumented build, Crucible 0.58.2 plus changes from #394,
#397 and #446 (combined source tree `001ac12c8fb8962647880453cb364983ccff7c1b`).
One fresh input per depth, one active stream. Each row averages rounds
5–10 captured with rocprofv3. The 160-token cap was for tracing only.

| Input | Round ms | Full attention ms | Sliding window ms |
|---:|---:|---:|---:|
| 16,384 | 149.07 | 37.39 | 14.93 |
| 32,768 | 186.73 | 73.89 | 14.82 |
| 65,536 | 261.01 | 149.49 | 15.02 |
| 131,072 | 396.02 | 280.59 | 14.18 |

Between the endpoints full-attention kernel time grew by 243.20 ms
and wall time per round by 246.96 ms. Their ratio is **98.5% of the
increase**. This compares durations in a trace. It gives neither a DRAM
bandwidth measurement nor an expected speedup on the release build.

## Draft acceptance and delivery

One synthetic review with 28,182 fresh tokens per run. Six 384K slots
configured, one active. High, seed 29411, temperature 1, top-k 64,
top-p 0.95, min-p 0, 1,536 output limit, cache bypass. Only draft depth
changed. One pass per setting in table order.

| Depth | Out | Accepted | Decode tok/s | Median burst gap ms | First visible text s |
|---|---:|---:|---:|---:|---:|
| 15 | 746 | 19.91% | 22.79 | 174.72 | 84.998 |
| 7 | 746 | 37.71% | 21.05 | 172.55 | 86.54 |
| 3 | 746 | 61.09% | 16.52 | 171.39 | 93.888 |
| Off | 687 | — | 10.93 | 91.66 | 105.058 |

Consecutive non-empty stream events up to 20 ms apart form one burst.
Gaps are measured between burst starts, including reasoning. Terminal
rendering is outside the measurement.

The three speculative runs produced identical visible text. At depth 3
the fraction accepted tripled relative to depth 15. The median gap fell
by only 3.33 ms and throughput fell by 27.5%. With drafting off the
stream updated most often and the answer started last.

## A third request arrives during decode

**Field observation.** A request with 12,644 prompt tokens recorded
195.10 s server TTFT, 0.037 s in the queue and 21.70 s of prefill.
Between its second and third prompt blocks the scheduler spent 131.67 s
on other work, including 420 paired verification steps. A low queue
counter alone would have missed the delay.

**Synthetic replay.** Two streams with 17,642 and 21,058 input tokens
were decoding. Five seconds after confirming both, the client submitted
a third request with 12,687 prompt tokens. Same six-slot configuration.
One long batch per setting in order, no restart. A used
the sampling defaults above. B set top-k 0 and top-p 1. C repeated B at
temperature 0. All nine final answers passed the fixture checks.

| Run | Pair steps ≥250 ms | Wait to first block s | Prefill work s | Third TTFT s |
|---|---:|---:|---:|---:|
| A | 42/42 | 6.709 | 21.85 | 30.62 |
| B | 0/41 | 0.202 | 21.88 | 24.14 |
| C | 0/42 | 0.200 | 21.88 | 24.20 |

The first column of counts covers all verification steps for the original
pair. Wait starts when the scheduler finished opening the third request.
Prefill work sums its prompt blocks. TTFT uses the client clock. These
intervals have different boundaries.

The trace in A shows 21 paired verification steps and one solo step
before the late prompt could start. B and C each had one paired step.
Prefill work varied by less than 0.04 s across the three runs.
Check scheduling gaps when a client reports a long
wait despite an ordinary prefill rate. The run order was fixed and the
sampling changes also changed generation. A general remedy remains open.

## Native INT4 check

Gufo, native INT4, DFlash-2, four 393,216-token slots, 16,000 MiB RAM
cache with 8 GiB reserve. The earlier one-slot reference used Gufo
0.44.0 with muse_glimmer 0.6.0. One fresh 65,536-token audit request
per configuration. Input IDs, request body, reasoning and answer hashes
matched between the two Gufo runs. Both produced 237 tokens.

| Slots × cap | Prefill tok/s | TTFT s | First text s | Decode tok/s |
|---|---:|---:|---:|---:|
| 1 × 128K | 592.7 | 110.68 | 114.70 | 54.00 |
| 4 × 384K | 611.5 | 107.31 | 110.94 | 59.37 |

A separate check occupied all four slots with distinct 204-token inputs.
All four stopped correctly after 70–71 tokens at 54.4–59.3 tok/s per
stream. Short predictable sequences leave sustained four-agent load and
four full contexts unverified.

The Gufo and Crucible runs used different weights, templates and draft
implementations. The measurements describe complete configurations.
They cannot isolate an engine or quantization effect.

[Earlier coding workloads](glimmer.md) · [Six-session Gufo profile](../profiles/glimmer-int4-6x320k.md)
