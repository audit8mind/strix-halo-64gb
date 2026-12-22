# Mistral 5 Nano · EXL3 3.16 bpw

22 December 2026 · One 32,768-token slot on the Radeon 8060S.
This is a separate experimental build. The [original safetensors launcher](nano.md)
uses a different extension. See [native GGUF](nano.md#native-gguf) for the
upstream selection and [Unbound](unbound.md) for the IQ2_M header check.

| Input | Recorded configuration |
| --- | --- |
| Engine | [Gufo 0.44.0](https://github.com/gufo-org/gufo/tree/6162ae2b8e6a1368fa421eddf60ecca300c2869d), extension API 0.3.122, HIP gfx1151, no local engine patch |
| Extension | [nemochonk_exl3 0.1.2](https://github.com/abliter8-ai/euroKitty-Gufo-extension/tree/ee1130e0c6da1e0f05b32d13a0bc3ec771250597) |
| Weights | [GSQ-RCO-EXL3 3.16 bpw](https://huggingface.co/abliter8-ai/NemoChonk-Nano-95B-A7B-GSQ-RCO-EXL3-3.16bpw/tree/220f96d6cd2b0ccc567cf851b7824b0966ccc006), 16 selected files, 42,313,637,020 bytes |
| Runtime | High reasoning, MTP, automatic overlay, native Pixtral vision, automatic dense prefill cache, 512 MiB RAM checkpoint budget |

Recorded Gufo options for a build with this extension and an existing model directory.
The repository does not build this binary or fetch these weights.

```sh
"$GUFO" serve llm -i 127.0.0.1 -p 8080 -m "$MODEL" \
  --served-model-name nemochonk-exl3-3.16bpw -j 1 -c 32768 \
  --speculative mtp --mtp-overlay auto --reasoning-effort high \
  --dense-prefill-cache auto --cache-ram-bytes 536870912 --max-pending 4
```

## Seven short requests

One sequential pass. All seven HTTP requests succeeded. The longest input
was 1,480 tokens. The tool selection was
non-streamed. All six streams reached their terminal marker. Gufo TTFT includes
reasoning. Visible time is measured at the client. Prefill counts fresh tokens.

| Request | Input | Cached | Output | Prefill tok/s | Decode tok/s | TTFT ms | Visible ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lookup | 1,448 | 0 | 35 | 990.3 | 49.1 | 1,524 | 2,095 |
| Follow-up | 1,480 | 1,448 RAM | 72 | 100.6 | 56.5 | 374 | 1,507 |
| Image A | 218 | 0 | 56 | 52.6 | 46.3 | 4,198 | 5,268 |
| Image B | 218 | 0 | 56 | 154.9 | 50.1 | 1,460 | 2,438 |
| Tool selection | 105 | 0 | 40 | 293.8 | 56.7 | 440 | — |
| Tool result | 157 | 145 live | 89 | 118.1 | 51.5 | 152 | 1,555 |
| Short code review | 64 | 0 | 403 | 216.2 | 50.0 | 348 | 7,034 |

The model distinguished the swapped colours in two synthetic images and interpreted
a simulated tool result correctly. Median decode was **50.1 tok/s**. Gufo accepted
437 of 628 proposals in 314 rounds (69.6%). No matched run with MTP off was recorded.

| Stage | Available RAM | GTT used |
| --- | ---: | ---: |
| Ready | 16.35 GiB | 39.86 GiB |
| After text follow-up | 12.30 GiB | 43.80 GiB |
| After first image | 9.19 GiB | 46.92 GiB |
| Window extrema | 9.13 GiB | 46.95 GiB |

GTT rose 3.12 GiB between the follow-up and the first image. This includes
any deferred allocation. RAM and GTT overlap.
The startup window accounted for 146 of 169 s and 2.215 of 2.219 MiB of host
swap-out. The seven requests occupied the remaining 23 s. No OOM kill was observed.

## Blind review and answer budget

Two separate launches, one request each. Both used the same messages, 12,162
fresh tokens, temperature zero, High effort and `max_tokens=16384`. Only the
second payload specified `reasoning_budget_tokens=12288`. No tools were offered.

| Measurement | No separate limit | 12,288 reasoning tokens |
| --- | ---: | ---: |
| Fresh prefill tok/s | 1,143.1 | 1,149.0 |
| Decode tok/s | 41.5 | 42.0 |
| First streamed token | 10.71 s | 10.71 s |
| First visible text | None | 305.69 s |
| Generated / reasoning | 16,384 / 16,383 | 13,664 / 12,288 |
| Client elapsed | 405.42 s | 335.74 s |
| Finish | length | stop |

The second answer contained 1,374 re-tokenized visible tokens and missed the
held-out defect. The remaining 4,096 positions in the budget include framing.
They do not guarantee 4,096 visible tokens. Loading strategies differed and
startup time is excluded. Two requests cannot establish a speedup.

Neither series exercised a full 32K context, parallel use or a complete agent workflow.
