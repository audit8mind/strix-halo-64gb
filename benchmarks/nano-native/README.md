# Three streams while a fourth reads 64K

29 December 2026 · [Native K384](../../profiles/nano-native-k384.md) ·
[Offline data](sample.json) · [HTTP client](workload.py) · [Limits](limits.md)

A code generator, a technical analysis and a field journal were already
streaming when a fourth request submitted **65,536 fresh tokens, zero
cached**. The lookup returned the correct inventory bin. Time to its
first token was 34.81 s. The original three delivered 1,187 tokens
during that wait, down **77.8% in throughput** from the preceding window.

One synthetic text run with real HTTP streams.
The [four-stream profile](../../profiles/nano-native-k384.md) used full
native prefill, spec 3 and the original 512-expert drafter. Vision was
enabled. No coding agent, external tools or images were involved.

| Same three streams | Before | During prefill | After |
| --- | ---: | ---: | ---: |
| Observed seconds | 4.261 | 34.810 | 7.357 |
| Code tok/s | 72.99 | 14.68 | 65.11 |
| Analysis tok/s | 40.60 | 9.45 | 43.50 |
| Prose tok/s | 39.90 | 9.97 | 46.49 |
| **Combined tok/s** | **153.49** | **34.10** | **155.09** |
| Mean APU package W | 119.95 | 120.02 | 119.88 |
| Matching pool observations / total | 19/19 | 110/114 | 31/33 |

During the wait, 110 samples showed the three decoders and one prefill.
Four caught the three decoders alone. The client measured from sending
the lookup until its first ID. The engine reported 34.746 s for prefill.
The mean power is the arithmetic mean of host samples in each window.
Package power excludes other system components. The readings were
consistent with the 120 W reference. The preset could not be read back.

The longest gap between consecutive IDs on any continuing stream was
**377.82 ms** when counting whole gaps that intersected the wait.
Restricting both endpoints to the wait gave **224.55 ms**. The largest
gap crossed a window boundary. These are client delivery gaps, including
stream buffering. They do not measure individual kernel execution times.

## Four-way decode

| Common interval | Seconds | IDs | Aggregate tok/s |
| --- | ---: | ---: | ---: |
| First short fourth job | 9.033 | 1,519 | 168.16 |
| Final fourth job | 12.237 | 2,019 | 164.99 |

Both intervals start at the fourth stream's first ID. The first ends
at the last ID of the short job, the second at the earliest last ID
of any stream. All 39 and 49 pool observations respectively confirmed
four decoders. Every rate uses IDs delivered within the same half-open
window divided by its duration. The right endpoint is excluded.
These rates measure simultaneous delivery. They exclude startup and
trailing work. Do not sum per-request lifetime averages or compare
directly with [whole-batch Vulkan rates](../nano-diet-vulkan.md).

## Recalculate offline

From the repository root, Python 3.12 or newer, standard library only:

```sh
python3 -B benchmarks/nano-native/workload.py analyse
python3 -B benchmarks/nano-native/workload.py analyse benchmarks/nano-native/clean-build.json
```

Both samples contain request boundaries, relative delivery times in
microseconds (`ids` contains one timestamp per token), finish reasons
and numeric counters. No token values, responses, absolute timestamps
or host logs are included. The offline calculation reproduces the
client windows, rates and gaps. Power and pool counts were checked
separately against the original telemetry.

## Run your own workload

Only on a dedicated, idle instance of the [patched profile](../../profiles/nano-native-k384.md).
This command submits eight inference requests. It can occupy all four
streams for several minutes. Run it on the host to limit transport noise.

```sh
python3 -B benchmarks/nano-native/workload.py run runs-local.json --port 8080
python3 -B benchmarks/nano-native/workload.py analyse runs-local.json
```

The client uses two short calibration tasks, then staggers the three
[long jobs](jobs.json) by 7, 6 and 5 seconds after their respective
48th IDs. It runs a fourth short job, waits 4 seconds, submits a synthetic
inventory sized with `/v1/tokenize`, waits 7 seconds after completion,
then launches the final job. The stream must support `return_token_ids`
and final usage and timing counters. Output is never executed.

The client uses a random run prefix and synthetic bin values.
`--seed abc12345` fixes the inputs. It sends `cache_control: "bypass"`
for the inventory request only. The other seven requests use automatic
caching. Repeating a seed on a warm server can change their cache hits.
Results are rejected if the lookup is not fully
fresh, its answer is wrong, a stream ends early or ID counts disagree.
Fresh input, launch timing, stream lengths and hardware can change the
outcome. This portable client does not poll the original controller or
sample hardware. It waits for HTTP completion instead of enforcing
the original final hold guard.

## Why the lookup bypasses the cache

The original recording used automatic caching and observed zero hits
on the lookup. In a fresh build check following a short smoke request,
the first client version sent a new inventory but reused 13 of its
65,536 tokens. The server evaluated 65,523. The answer was correct.
The client rejected the run before submitting the final job.

A new first line still shares the chat template. The pinned
[NemoChonk backend](https://github.com/jaedync/crucible-strix-halo/blob/426f5d820ae3f7e1a8c32e200d4fd411088319a7/engine/ffi/nemochonk_backend.h#L2072-L2086)
isolates a bypass request from the shared prefix pool. The client
also checks the returned counters. This measures contention during a
fresh prefill, not the hit rate of an automatic caching policy.

## Clean build check · 29 December 2026

One full run on the same machine after a fresh server start, using
`--seed abc12345`. No smoke request preceded this run. All eight
requests completed. The [timing export](clean-build.json) accounts for
14,372 output IDs. Seven jobs reached their length limits. The lookup
returned the expected bin and stopped after four IDs.

| Measurement | Original run | Clean build |
| --- | ---: | ---: |
| Lookup fresh / cached | 65,536 / 0 | 65,536 / 0 |
| Engine prefill tok/s, lookup | 1,886 | 1,903 |
| Client TTFT, lookup | 34.81 s | 34.53 s |
| Three clients before, tok/s | 153.49 | 147.74 |
| Three clients during, tok/s | 34.10 | 35.47 |
| Three clients after, tok/s | 155.09 | 148.99 |
| Longest overlapping delivery gap | 377.82 ms | 193.43 ms |
| First / final four-way tok/s | 168.16 / 164.99 | 165.94 / 158.20 |
| Device GTT at readiness, GiB | 53.37 | 53.37 |
| Available RAM at readiness, GiB | 6.08 | 6.33 |

Readiness compares the original pilot start with the clean build.
Prefill divides fresh tokens by the engine's prefill time, excluding
queueing and transport. The three clients delivered 555, 351 and 319
IDs during the new lookup. In 96 samples showing three decoders and
one prefill, APU power averaged 120.14 W. Across 490 workload samples
available memory stayed above 5.74 GiB. Swap usage was unchanged and
the pool reported no expansions, cold evictions or preemptions.

The original lookup used automatic caching. The new one bypassed it.
Six other requests reused 13 tokens each, compared with zero in the
original run. Inputs, output lengths, controller timing and window
durations differed. Both runs show continued delivery with a marked
slowdown. The gap difference does not establish a latency improvement.

## Why the controller reported an abort

The original controller required 11 s of continued decode after observing
token 48 of the final request. It observed that signal about 175 ms late.
The code stream reached its output cap 10.900 s after that observation.
The controller logged an abort 147 ms later. The actual interval from
token 48 to the last code ID was 11.075 s.

All eight HTTP streams finished. Independent checks matched all 13,132
ordered token IDs against the SSE captures and reconciled usage, cache and
draft totals with eight engine turns. Several tasks hit length limits.
Completion here establishes transport integrity, not the quality or
completeness of generated code.

Earlier attempts had a shorter analysis budget and missing display
samples. The selected run used a 4,864-token analysis cap. InferDeck
0.9.0 RC3 showed four transitions lasting roughly one second where
the decoder count and request rows disagreed, including a lingering
four after the short job ended. The timing evidence comes from HTTP
events and engine counters. No display frames enter the calculation.
