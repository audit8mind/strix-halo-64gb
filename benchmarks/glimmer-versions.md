# Glimmer · extension versions

21 December 2026 · The [launcher](../profiles/glimmer.md) and
[agent runs](glimmer.md) use **muse_glimmer v0.1.0**. Version numbers below
refer to the extension.

## Four slots at readiness

Same Gufo `107c2c2f`, native INT4, adaptive DFlash-2, High effort, four
524,288-token slots, 3 GiB RAM checkpoints and disk off. Only the extension
changed between the two service starts.

| Measured, MiB | [v0.1.0](https://github.com/franzmoca/muse-glimmer-gufo-extension/tree/d6bc049e7ff9d79e1bdecddce76cac5cfae0d214) | [v0.1.1](https://github.com/franzmoca/muse-glimmer-gufo-extension/tree/e88cc56961804482520df82a85ec7bebe83a6dea) |
| --- | ---: | ---: |
| GTT used at readiness | 44,875.94 | 26,323.94 |
| RAM available at readiness | 11,543.06 | 30,120.59 |
| GTT used after first image | 49,172.99 | 30,616.70 |
| RAM available after first image | 6,373.42 | 25,346.27 |

**GTT use fell by 18,552 MiB at readiness**, before any image. Host RAM and
GTT overlap. The image rows are snapshots after matching requests. The v0.1.0
image came from a separate lab run after other tests. The
[original memory table](../profiles/glimmer.md#memory-and-vision) includes
peak use during that request.

### Allocation calculation

- [Global KV](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/e88cc56961804482520df82a85ec7bebe83a6dea/hip/executor.cpp#L112-L136)
  fell from 1,024 to 320 bytes per position per global layer.
  4 × 524,288 × 13 × 704 bytes saves **18,304 MiB** across the slots.
  The sliding layers and draft ring retain their format.
- [Attention segments](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/e88cc56961804482520df82a85ec7bebe83a6dea/hip/layers.hpp#L116-L136)
  fell from 1,024 to 536 before equal overhead. At 266,240 bytes per segment,
  the prefill and decode executors together save **247.8125 MiB**.

The calculated 18,551.8125 MiB leaves 0.1875 MiB unexplained. A full 512K
checkpoint capture and restore remains untested.

## Same image, one request per version

Identical request hash, 3,424 fresh tokens, output cap 512. Both generated
509 reasoning tokens and no visible answer. TTFT is measured at the client
and includes reasoning.

| Measurement | v0.1.0 | v0.1.1 |
| --- | ---: | ---: |
| Prefill tok/s | 204.9 | 212.1 |
| First token | 16.842 s | 16.264 s |
| Accepted / proposed | 415 / 1,203 | 401 / 1,267 |
| Draft rounds | 97 | 111 |
| Output per round | 5.28 | 4.61 |
| Decode tok/s | 63.09 | 56.78 |

Each round produced one token plus the accepted drafts. Lower yield outweighed
a shorter mean round on this pair. One pair cannot establish a general slowdown.

A separate v0.1.1 retry with a 2,048-token cap reused all 3,424 tokens from RAM.
The first token arrived at 118 ms and visible text at 18.59 s. The reply got
all four requested details right. A separate tool selection and result check
also passed, with 685 of 772 input tokens restored from RAM on the return.

## Two resident models

The later [v0.2.0 extension](https://github.com/franzmoca/muse-glimmer-gufo-extension/tree/8c06dd01e9e1ddb32d46a93226816c7f84cbfc2d)
ran on Gufo 0.44.0 in a different configuration. Glimmer had one 131,072-token
text slot. Swift ran in a separate process with two slots sharing 286,720
positions and handled vision.

Five short streams completed. All three slots were busy in 32 samples.
Tool returns reused 819 of 849 tokens on Glimmer and 227 of 250 on Swift
from live state. The host swapped out 521 MiB in about 11 s.
This checks short concurrent activity only.

### Sequential review requests

Two subsequent Glimmer requests used the same review input, temperature zero
and a 16,384-token output cap. Only the reasoning effort changed.

| Effort | Fresh input | Prefill tok/s | Gufo TTFT | Output | Decode tok/s | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| High | 12,074 | 605.2 | 20.10 s | 16,384 | 33.3 | Length limit, no visible text |
| Low | 12,074 | 599.0 | 20.16 s | 2,862 | 34.0 | Finished, missed the held-out defect |

The difference in elapsed time (512 s versus 104 s) came mainly from output
length. The [EXL3 review](../profiles/nano-exl3.md#blind-review-and-answer-budget)
tested an explicit token budget instead. The two experiments used different
model inputs and do not establish a model ranking.
