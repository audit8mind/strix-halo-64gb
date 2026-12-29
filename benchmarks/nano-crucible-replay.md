# Two alternating Nano conversations

28 December 2026 · [Crucible 0.62.0 profile](../profiles/nano-crucible-062.md) ·
[Request data](nano-crucible-requests.csv)

At about 217K tokens per conversation, the next pair of concurrent
requests finished in **6.19 s with session replay** and **242.17 s
with slot resume alone**. Both lookups passed in each run.

## What changed

The [0.56.0 field report](crucible-nano.md) records a failed 384K start
with a 512 MiB host cache and replay off. On 0.62.0 the following two
configurations both started. The engine version, memory layout and
host state differ from the December 25 run.

| Two streams, 393,216 each | Slot resume | Session replay |
| --- | ---: | ---: |
| Conversation cache (MiB) | 0 | 512 |
| Cached on four alternating follow-ups | 0% | 99.71–99.99% |
| Fresh tokens per follow-up | 217,229–217,848 | 15–634 |
| Engine TTFT (s) | 116.38–116.76 | 0.095–0.626 |
| Client first observed data (s) | 118.05–119.36 | 1.74–3.04 |
| Concurrent pair, fresh tokens combined | 435,932 | 30 |
| Concurrent pair, output tokens combined | 690 | 752 |

Both enabled slot resume. For the control set `--conversation-cache-mib 0`
and disable session replay. A zero conversation cache disables this replay
path. Consecutive requests can still reuse a slot. The trial changed cache
and replay together. It cannot isolate either setting or determine the
minimum useful cache size.

**Timing caveat.** The streaming client used 64 KiB reads. Its first
observed content or reasoning could arrive in the same read as the end
of the response. Use `engine_ttft_s` for server latency. `client_first_s`
includes buffering. Pair wall time runs until both requests finish.

## Repeat the test

Start each configuration in its own fresh process. Use two independent
message histories. Generate numbered rows with salts 75319 and 65537.

```python
def rows(start, stop, salt):
    return "".join(f"{i:05} tag {(i * salt + salt * 3) % 999983:06}\n"
                   for i in range(start, stop))
```

1. Give each conversation rows 0–19,999. Ask for a six-digit tag by row.
2. Append rows 20,000–30,999 in a second message. Preserve assistant
   replies including reasoning when constructing the next request.
3. Alternate A and B twice (`f1` and `f2` in the CSV), then submit one
   lookup per history together (`concurrent`). Request streamed usage.
4. Record prompt, cached, newly evaluated and completion tokens. Match
   each response to its engine event. Compare elapsed time separately.
   The remaining rows cover a competing append, two unscored questions
   and recovery after 60 seconds of idle time.

The original test asked B for row 34,417 before that row existed.
Both timings are retained as `invalid-row`. Use an existing row for a
new accuracy check. On the next B turn the replay run missed the valid
row 20,555 despite 217,270 cached tokens. The grader looked for the
expected tag in the last 14 characters. A cache hit says nothing about
whether the answer is correct.

A separate 0.61.0 check found that omitting reasoning from replayed
history could prevent a match. With complete history, a short continuation
reused 28,108 of 28,112 tokens. This does not guarantee an exact token
round trip through every client.

## Field sample · 28–29 December

The subsequent four-stream process recorded 1,737 completed engine
turns, including benchmark traffic and ordinary use. Counted once per
distinct turn record, including eight length stops. Request numbers
alone were not unique. These are server timings, with nearest-rank
percentiles over the complete sample.

| P50 | P90 | P95 | P99 | >10 s | >30 s | >60 s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.47 s | 6.05 s | 11.59 s | 27.63 s | 106 | 15 | 10 |

281,721,204 of 287,767,484 prompt tokens were cached (97.90%, weighted
by prompt length). The largest prompt was **378,660 tokens**, including
365,226 cached and 13,434 fresh. The largest fresh prefill was 202,659
tokens on a different turn. The workload changed since 0.56.0. These
samples cannot measure a version speedup.
