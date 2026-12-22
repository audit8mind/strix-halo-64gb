# Swift · three sessions sharing 512K

21 December 2026 · Operating reference on Gufo 0.44.0, Swift UD-Q4_K_XL
with the multilingual shard, Q5_K MTP and BF16 vision. RAM checkpoints off.
The [Gufo 0.42.0 launchers](../profiles/qwen4.md) use different allocations.

Gufo reported three sessions, a per-session ceiling of 524,288 positions
and 11 GiB of shared state, enough for **one full context in total**.
The endpoint reported a maximum prompt of 524,287 tokens. Admission also
accounts for output reservation and page overhead.

## Short concurrency check

Two tool chains and one image request ran concurrently. All five streams
finished. Six samples showed three busy sessions and Gufo logged batch width
three. The image answer identified all three shapes and colours in order.
Both tool returns matched. Rates below are per request.

| Stream | Input | Reused | Output | Fresh tok/s | Decode tok/s | TTFT ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Image | 228 | 0 | 82 | 672.6 | 83.2 | 929.7 |
| Tool return | 250 | 227 | 17 | 207.7 | 49.9 | 175.6 |
| Tool return | 250 | 227 | 26 | 213.3 | 52.0 | 289.8 |
| Pi tool call | 884 | 0 | 44 | 1,957.7 | 143.3 | 456.8 |
| Pi continuation | 952 | 928 | 78 | 219.0 | 134.7 | 111.4 |

Minimum available RAM was 19,299 MiB. Peak GTT use was 38,696 MiB.
The host swapped out 113 pages of 4 KiB. No state waits, pauses or preemptions
were recorded. The largest input in this window was 952 tokens.

## Single review

22 December 2026 · A separate direct request with xHigh settings processed
13,190 fresh tokens at 2,978.4 tok/s. Gufo reported 4.435 s to first token
and 90.7 tok/s for 24,426 generated tokens, including 23,228 reasoning tokens.
The reply finished and missed the held-out defect. The run reached 37,616
positions including output. It gives no evidence for three deep contexts.
