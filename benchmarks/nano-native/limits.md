# Native K384 · capacity, preemption and power

29 December 2026 · [Profile](../../profiles/nano-native-k384.md) ·
[Three streams and a 64K prefill](README.md)

## Four slots do not guarantee four full histories

All starts used vision, the full draft, 512 MiB of conversation cache
and both 2,048 MiB reserve settings. The native prefill overlay was on
except in the last row. Estimates include cache and reserve.

| Logical slots | Minimum segments | Admission GiB | Initial / max segments |
| --- | ---: | ---: | --- |
| 4 × 384K | 24 | 59.891 | refused |
| 4 × 384K | 16 | 56.746 | 16 / 21 |
| 4 × 512K | 32 | 63.066 | refused |
| 4 × 512K | 16 | 56.777 | 16 / 20 |
| 2 × 1M | 32 | 62.470 | refused |
| 2 × 1M | 16 | 56.181 | 16 / 22 |
| 4 × 384K, overlay off | 24 | 57.266 | 24 / 26 |

Increasing the four slot limits from 384K to 512K at a fixed floor
of 16 added 32 MiB to the device estimate. Both readiness samples
showed 54,652.53 MiB GTT. With 24 segments and the overlay off,
capacity covered four 384K limits on paper. Filling all four was
not demonstrated.

## What happens at the ceiling

In the 4 × 512K pressure run the third growing history exhausted free
pages. At the first observed 20-segment state, 431,488 positions were
active and 879,232 cold. The pool had already evicted 770 cold pages.
Device-wide GTT rose by 1,616 MiB across four expansions. Active page
occupancy later reached 1,310,720 positions. Pages round to 64 positions
and may be reserved ahead of evaluation.

Across 4,976 pool samples the counters recorded 36,518 cold page
evictions and one preemption. Counts can include repeated eviction of
the same history. Minimum available host memory was 3.94 GiB. System
swap usage rose by up to 102 MiB and the OOM counter did not advance.

Two different failure modes matter to clients:

- **Before streaming.** In each of three bursts, three submissions
  offered 1,294,384 prompt tokens in total. Two were accepted and one
  received HTTP 503. The scheduler's pending token limit was 1,000,000.
  This is consistent with queue admission. The generic error alone
  does not identify which queue limit was hit.
- **After streaming began.** A newcomer with 24,229 input tokens
  delivered 196 IDs, then paused. The next ID arrived **51.34 s** later.
  The engine replayed 24,425 positions and continued on the same
  connection. Its turn record reported `stall_s=0.0`. A client that
  watches only that field misses the interruption.

Across the three qualification windows 87 of 90 inference submissions
completed. The three pre-stream refusals account for the rest. The
separate 64K demonstration ran with ample pool space.

## MTP and functional checks

Four 384K streams, full overlay, lookup disabled. Two greedy 384-token
outputs per setting and task. Rate is the sum of delivered ID intervals
divided by the sum of first-to-last durations.

| Task | Spec 0 tok/s | Spec 3 tok/s | Accepted / proposed |
| --- | ---: | ---: | ---: |
| Code | 58.31 | 102.13 | 460 / 712 |
| Prose | 58.58 | 85.83 | 360 / 594 |

Two fresh 323-token image requests with speculation correctly described
green and yellow squares. Previously repeated red and blue prompts
were fully cached. A structured tool call and a synthetic result round
trip succeeded. One code answer included unwanted Markdown fences.
These small checks do not measure general model quality.

## 85 W and 120 W

Separate 4 × 384K comparison. One 85 W reference window and three
120 W attempts. Labels identify settings. Reported APU power is a
sample mean, not a wall-meter measurement or a guaranteed ceiling.

| Same cache hits and outputs | 85 W tok/s | 120 W tok/s | Measured APU W, reference → attempts |
| --- | ---: | ---: | --- |
| Cold 65,536, input / time to first ID | 2,688.18 | 2,969.59–2,977.62 | 89.5 → 121.6–122.4 |
| Warm code decode | 102.39 | 102.65–103.26 | 85.1 → 107.0–108.7 |
| Warm prose decode | 86.17 | 86.61–87.67 | 85.0 → 104.1–106.5 |
| Four decoders, common interval | 171.34 | 176.78–180.65 | 85.0 → 117.4–119.3 |

The cold request took 24.379 s versus 22.010–22.069 s to first ID.
The higher setting used about 0.50–0.52 kJ more package energy for that
request. Warm code changed by less than 1%. No MTP-off repeat was made
in these windows.

**All three mixed trials failed the cache-match criterion.** One of
the three continuing inputs reused 13 tokens at 120 W, compared with
zero in the reference. The incoming 65,536-token request reused 13 in
all four runs. During its wait the existing streams delivered 37.27
versus 40.73–41.25 tok/s combined. This comparison cannot isolate
the effect of power. The [separate demonstration](README.md) used
4 × 512K and a fully fresh lookup.
