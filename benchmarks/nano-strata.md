# Mistral 5 Nano on Strata

27 December 2026 · Ryzen AI Max+ 395, Radeon 8060S, 64 GB · Linux, HIP gfx1151

One active sequence. A **132,096-token** fresh prompt returned the expected
six digits in **148.10 s**. The first reasoning event arrived about four
seconds earlier. The configured ceiling was 262,144 tokens.

## Setup

- Strata 0.2.44, control 0.1.96 (`464a7bd`), HIP engine 0.1.96 (`3cc82e5a4e61`).
- NemoChonk Nano 95B-A7B Preview GSQ-RCO, IQ3_S GGUF, model revision
  `e91443894077fb5c48c426c242fe05e277bf9137`. Text only, High reasoning.
- Native DMTP-5, one sequence, automatic conversation cache. Read the
  native counters to check drafting. The generic controller flag can disagree.
- 131,072 tokens for the first four lookups. A separate load at 262,144
  for the last row. The automatic cache budgets were 2,560 and 2,304 MiB.

## Fresh lookups

One request per row, zero reused tokens. A short key near the beginning
of a synthetic record was requested at the end. Prompt counts include the
template. Prefill and decode are engine tok/s. Client times start at
submission. The first event can carry reasoning. Text means visible answer.

| Prompt | Prefill | Event s | Text s | Out | Decode | Min available GiB | Peak GTT GiB | Samples |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4,096 | 998.9 | 4.16 | 5.07 | 59 | 59.7 | 15.67 | 40.27 | 5 |
| 32,768 | 990.6 | 33.17 | 34.24 | 59 | 50.8 | 15.48 | 40.27 | 34 |
| 65,536 | 968.4 | 67.79 | 69.19 | 83 | 55.3 | 14.83 | 40.27 | 69 |
| 122,880 | 921.6 | 133.51 | — | 180 | 48.2 | 14.07 | 40.27 | 137 |
| 132,096 | 917.6 | 144.13 | 148.10 | 209 | 51.1 | 14.84 | 41.52 | 147 |

The 122,880-token request hit its 180-token output cap without visible
text. The other four answers matched. The longest run allowed 768 output
tokens. This leaves retrieval at the full 256K ceiling open.

Whole-host readings at about 1 Hz, restricted to each request. The sampled
swap-out counter stayed flat within each row. Brief peaks can be missed.
RAM and GTT share physical memory. The available figure includes the
effects of other host activity.

## DMTP-5

Two short prompts, one chat and one code, each capped at 512 output tokens
per mode. Divide 1,024 tokens by summed engine decode time per mode.

| DMTP-5 | Decode time s | Decode tok/s | Accepted / offered |
|---|---:|---:|---:|
| Enabled | 18.7933 | 54.49 | 442 / 784 |
| Shard removed | 24.0514 | 42.58 | 0 / 0 |

Both modes retained lookup speculation. All four generations exhausted
the budget before visible text. The measured **28.0%** rate increase
applies to these capped generations. Answer quality remains untested here.

## Conversation parking

A and B each started with 4,096 fresh tokens. After B, the client sent A's
history including the previous reasoning, reply and a follow-up. Strata
restored **4,181 of 4,195** tokens. The remaining 14 were fresh. The first
event took 240 ms and the correct visible answer started at 751 ms.

Cache occupancy depends on when the server parks the sequence. Immediately
after the 120K request the last parked entry still held 65,618 tokens.
A later snapshot showed a 123,059-token entry, two parked conversations
using 2,516.8 MiB and six evictions. The cache was RAM-only.

In a separate overlap check the second request arrived while the first
stream was active. One request waited and the second stream took 5.973 s
to start. The output intervals did not overlap. For simultaneous work we
also tested [a Qwen worker on a second machine](nano-qwen.md).

[Gufo model profile](../profiles/nano.md) · [Crucible field report](crucible-nano.md)
