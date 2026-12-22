# Nano · 256K with two MTP drafts

19 December 2026 · Original preview safetensors, patched Gufo `4b866ba` and
Nano extension based on `5d2322a`. The [published build](../engines/nano/README.md)
ends before the changes below. Its [nano256](../profiles/nano.md) launcher disables MTP.

## Making room

One slot, file-backed embeddings for both paths, chunk 512. At 196,608 positions
the routed W2 row contained 2,048 bytes plus padding. Reducing that padding from
128 to 32 bytes cut the reported weight allocation by **1,044 MiB**. Removing
the remaining padding cost about 15% prefill and 7% decode against the original
control. The 262,144-position trial kept 32 bytes.

## Live history

The client replayed the complete assistant turns including `reasoning_content`.
Six requests completed in one process. TTFT below is measured by Gufo.

| Turn | Input | Reused | Fresh | Output | Prefill tok/s | Decode tok/s | TTFT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First | 259,754 | 0 | 259,754 | 117 | 819.1 | 49.7 | 317.40 s |
| Sixth | 260,953 | 260,937 | 16 | 67 | 180.8 | 46.7 | 184 ms |

The last turn reached **261,020 positions including output**. The five follow-ups
processed 203 fresh tokens in total. Median TTFT was 213 ms. Available RAM fell
to 1,484 MiB, GTT peaked at 56,373 MiB and the host swapped out about 225 MiB
in 385 s. Gufo declined 13 over-budget checkpoint captures.

In a separate visible-text-only replay, 239,143 tokens matched the earlier
prefix but Gufo reused zero. Processing 259,802 fresh tokens took 314.61 s to
first token. A matching prefix still needs a usable saved state if the live
sequence has diverged. The prompts differed across runs.

## Restart with an SSD checkpoint

A second build wrote KV data in blocks and used a separate cache identity.
It kept BF16 K/V and the full draft head, with 512 MiB for RAM checkpoints
and 8 GiB on SSD. Four requests before restart and 16 after restart passed
the response checks.

| Same input | Fresh | Restored | TTFT |
| --- | ---: | ---: | ---: |
| Initial process | 259,754 | 0 | 325.35 s |
| New process | 0 | 259,754 | 1.86 s |

Gufo restored 2,737,350,756 bytes in 1.59 s. TTFT starts after the server is
ready. Loading the model took another 37.4 s. The OS page cache was left intact.
During the first three follow-ups in the writing process, the host swapped out
1,335 MiB and one request spent 10.94 s in the queue.

This checks process restart only. The extra patches, a cold-boot test and
sustained operation under memory pressure remain outside the published recipe.
