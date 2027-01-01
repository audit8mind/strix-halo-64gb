# Strix Halo 64 GB

How far can you push local LLM inference on 64 GB of unified memory?

Independent experiments on a Ryzen AI Max+ 395 with a Radeon 8060S.
We measure how inference engines handle long contexts, memory pressure,
speculative decoding and real-world coding agent workloads.

## Getting started

[Host setup](system.md) · [Gufo Standard](profiles/nano-gufo.md) ·
[Gufo Elastic](profiles/nano-elastic.md) · [Crucible Nano](profiles/nano-crucible-062.md) ·
[Native K384 on Crucible](profiles/nano-native-k384.md) ·
[Diet K384 on llama.cpp Vulkan](profiles/nano-diet-vulkan.md)

## Real-world agent workload — 2 hours 44 minutes

Starting from an existing scene, NemoChonk Nano 95B-A7B produced a
**22-second Blender animation** without further user input. The agent
designed a new character, wrote scripts, rendered the film, delegated
reviews and added a stereo soundtrack. [Gufo Elastic](profiles/nano-elastic.md)
served the main agent and all eight review jobs on a single 64 GB Strix Halo.

The main agent made **403 model requests and 565 tool calls**, generating
273,330 tokens without context compaction. The last request had the
largest prompt at **593,663 tokens**. The response added 1,454 tokens,
bringing the final context to **595,117 tokens**.

Gufo declined 437 checkpoint captures across the service during the run.
**All 402 main-agent follow-ups still reused the full live prefix.**
Recovery after eviction or restart remains unverified.

[Agent measurements, delegation and limits](benchmarks/gufo-nano/agent.md)

## Nano with all 512 experts per routed layer · 1 January 2027

For a main agent and a reviewer, start with **[Gufo Standard](profiles/nano-gufo.md)**.
Two 512K slots left 31.43 GiB for streamed experts. We measured 58.61 tok/s
solo and 96.85 tok/s combined while two short requests decoded together.

**[Gufo Elastic](profiles/nano-elastic.md)** uses an experimental scheduler
and a ranking backport. Four logical sessions share one 768K state budget.
The final request in the Blender run processed just 51 fresh tokens.
The first token arrived after 1.22 s.

[Clean build and GPU checks](verification.md#gufo-clean-build) ·
[Slot and cache tests](benchmarks/gufo-nano/README.md) ·
[What happens when history changes](benchmarks/gufo-nano/README.md#changing-an-earlier-message)

## Three streams and a fresh 64K prompt · 29 December 2026

What happens to three running clients when a fourth sends 65,536 fresh
tokens? All three kept receiving output in both synthetic HTTP runs.

| Three streams, combined tok/s | Before | During prefill | After |
| --- | ---: | ---: | ---: |
| Original build | 153.49 | 34.10 | 155.09 |
| [Clean build](benchmarks/nano-native/README.md#clean-build-check--29-december-2026) | 147.74 | 35.47 | 148.99 |

**Verified from a clean checkout on the same machine.** The patched
server passed the GPU smoke test. The HTTP client completed **8/8**
requests with 14,372 output tokens. The fourth client waited **34.53 s**
for its first token on the fresh lookup.

In the original run, that wait was **34.81 s**. APU power
averaged 120.02 W during that wait. The longest delivery gap overlapping
it was 378 ms. A separate test near the KV ceiling saw a **51.34 s** pause.

[Experimental native K384 build](engines/crucible/native-k384/README.md) ·
[Four-stream setup](profiles/nano-native-k384.md) ·
[Workload and offline replay](benchmarks/nano-native/README.md) ·
[Validation and limits](verification.md#native-k384--29-december-2026) ·
[Memory pressure and power](benchmarks/nano-native/limits.md)

This experiment patches Crucible 0.62.0 and runs Nano's original MXFP4
weights with the Diet expert selection. Four 512K limits shared 1,048,576
initial KV positions. The Vulkan results below use the GGUF directly.
Quality relative to the unpruned model remains untested.

## Independent engine investigations

### NemoChonk Nano on 64 GB · 28–29 December 2026

With two alternating 217K conversations, adding a **512 MiB conversation
cache** and enabling [session replay](benchmarks/nano-crucible-replay.md)
cut wall time for the next pair of concurrent requests from 242.17 s
with slot resume alone to 6.19 s — a **39× speedup** for that pair.

| Profile | Configured | Observed |
| --- | ---: | --- |
| Crucible 0.62.0 · replay | 2 × 384K | 30 fresh tokens across both requests, down from 435,932 |
| Crucible 0.62.0 · [shared KV pool](benchmarks/nano-crucible-concurrency.md) | 4 × 384K | 524,288 allocated positions across all four streams at each snapshot |
| Diet Vulkan · [text](benchmarks/nano-diet-vulkan.md) | 4 × 512K | 63.2 tok/s across four short requests. Separate prefill of 65,596 tokens |
| Diet Vulkan · [vision](benchmarks/nano-diet-vulkan.md#vision-smoke-test) | 4 × 512K | 18.4 GiB available after loading. One image request completed, accuracy unchecked |

### Field notes · 26–27 December 2026

- [Nano on Strata](benchmarks/nano-strata.md) · 132,096 fresh tokens tested with a 256K limit. Returning to a parked conversation restored 4,181 of 4,195 tokens.
- [Muse Glimmer 1.5](benchmarks/muse-runtime.md) · Slot budgets, draft depth and a 6.7 s wait before the third request's first prefill block.
- [Nano and Qwen](benchmarks/nano-qwen.md) · Nano requested two revisions without another user turn. In separate runs it answered three and four side questions while Qwen worked.

### Crucible 0.56.0 · Mistral 5 Nano on 64 GB

25 December 2026 · 1,001 completed turns across 128K, 256K and 384K configurations.

The largest prompt reached **376,396 tokens**. Four 384K streams shared a KV
pool with an initial growth limit of **655,360 unique token positions**.
The 165 requests with no cached tokens accounted for **74.47% of prefill time**.

[Field report](benchmarks/crucible-nano.md) · [TTFT distribution](benchmarks/crucible-nano.md#time-to-first-token) · [Startup limits](benchmarks/crucible-nano.md#where-startup-failed)

### gecko.cpp · CPU inference, prefix reuse and HTTP sessions

23 December 2026 · Qwen2.5-Coder-1.5B-Instruct Q4_K_M on 4, 8 and 16 CPU threads.

At eight threads, replaying the same prompt in one native session reused
**496 of 497 tokens**. Time to first token fell from **11.95 s to 42.9 ms**.
In Gecko `31036da`, the HTTP server created a new session per request.
Both requests processed all 497 tokens.

The investigation traces the session lifecycle in the source and suggests
checks for KV memory use, client isolation and future HIP support.

[Investigation](benchmarks/gecko/README.md) · [C++ regression test](benchmarks/gecko/replay.cpp) ·
[Measurements](benchmarks/gecko/gecko.csv) · [llama.cpp controls](benchmarks/gecko/llama.md)

## Gufo model profiles

- [Mistral 5 Nano 95B-A7B](profiles/nano.md) · Original safetensors, EXL3 and GGUF compatibility
- [Muse Glimmer 1.5 30B](profiles/glimmer.md) · Native INT4, adaptive DFlash-2 and vision
- [Muse Glimmer 1.5 · six sessions](profiles/glimmer-int4-6x320k.md) · Native INT4, 6 × 327,680, native vision (24 December 2026)
- [Swift Qwen4-35B-A3B](profiles/qwen4.md) · Long context and parallel sessions

### Gufo findings · 24 December 2026

- [Glimmer INT4, six sessions](profiles/glimmer-int4-6x320k.md) served six
  simultaneous requests, all exact, in 6 × 327,680-token slots. The native
  encoder returned all four colours and the exact chart values. No full-context
  fill was tested.
- The Q4 GGUF/mmproj vision path failed the same fixtures. Its earlier
  `vision_ok` check required only non-empty content. The failure
  reproduces on that path; the exact preprocessing stage was not isolated.
  See the [vision comparison](profiles/glimmer-int4-6x320k.md#vision-q4-versus-int4).
- The host [GTT rose from 56 to 58 GiB](system.md#memory) with a 512 MiB
  graphics reservation. Swift's memory guard was unchanged.
- [Swift · KDR blind review](benchmarks/swift-kdr-blind-review.md) ran 44 agent
  requests (87,015 output tokens in 930.27 s): fresh prefill 2,290 tok/s,
  decode 98.1 tok/s. This is a Swift workload, not a Glimmer measurement.

### Gufo findings · 22 December 2026

- [Nano EXL3 3.16 bpw](profiles/nano-exl3.md) reached a median decode rate of **50.1 tok/s**
  across seven short functional checks with MTP enabled, including vision and tool calls.
- [Nano with MTP-2](benchmarks/nano-256k.md) reached **261,020 tokens** including output in a 256K slot after a W2 padding change.
- [Glimmer 0.1.1](benchmarks/glimmer-versions.md) used **18.1 GiB less GTT** than 0.1.0 at readiness with four 512K slots.
- [Swift](benchmarks/swift-solo.md) ran three short requests concurrently in **one shared 512K pool**.

## Configured and observed context

[Release v0.2.0](https://github.com/audit8mind/strix-halo-64gb/releases/tag/v0.2.0) ships Nano
safetensors, Glimmer 0.1.0 and Swift on Gufo 0.42.0. The [Gufo findings above](verification.md)
come from separate experiments. Observed input counts prompt tokens before generation.

| Profile and version | Configured | Observed input | Vision, tools and limits |
| --- | --- | ---: | --- |
| [Nano GGUF · Standard](profiles/nano-gufo.md) · Gufo 0.46.0 | 2 × 512K | 507,590 | 256 MiB HTTP limit. Two full sessions untested. |
| [Nano GGUF · Elastic](profiles/nano-elastic.md) · PR #2584 + ranking | 4 sharing 768K | 593,663 | Peak batch width three in Pi. Four on short synthetic prompts. |
| [Nano safetensors](profiles/nano.md) · Gufo `4b866ba` | 192K MTP-2 / 256K off | 189,165 / 239,185 | Text and tools. One slot. |
| [Nano W2 trial](benchmarks/nano-256k.md) · extra patches | 256K MTP-2 | 260,953 | Text replay. SSD restart needs a second change. |
| [Nano EXL3 3.16 bpw](profiles/nano-exl3.md) · Gufo 0.44.0, extension 0.1.2 | 32K MTP | 12,162 | Vision and tools passed short checks. Blind review missed the defect. |
| [Glimmer INT4](profiles/glimmer.md) · extension 0.1.0 | 4 × 512K DFlash-2 | 153,383 | Pi tools. Image replies hit the output cap. |
| [Glimmer INT4 · six sessions](profiles/glimmer-int4-6x320k.md) · Gufo 0.44.0, `muse_glimmer` 0.6.0 | 6 × 327,680 DFlash-2 | 136,725 | Native vision verified on two fixtures. Six simultaneous short requests exact. Productive prefill 511.6–717.9 tok/s. Full contexts untested. |
| [Glimmer INT4](benchmarks/glimmer-versions.md) · extension 0.1.1 | 4 × 512K DFlash-2 | 3,424 | Vision and tools checked. Four full contexts untested. |
| [Glimmer with Swift](benchmarks/glimmer-versions.md#two-resident-models) · extension 0.2.0 | 1 × 128K DFlash-2 | 12,074 | Glimmer used text and tools. Swift handled vision. |
| [Swift operating reference](benchmarks/swift-solo.md) · Gufo 0.44.0 | 3 slots sharing 512K | 13,190 | Vision and tools. Three busy slots on short inputs only. |

**[Unbound IQ2_M](profiles/unbound.md)** · Separate variant. Its GGUF tensor types
conflict with Gufo 0.44.0's native Nano loader. Header check only.

[Set up the host](system.md) and start one published profile at a time.
[Swift on Gufo 0.42.0](profiles/qwen4.md) offers four 256K slots sharing capacity for
three full contexts, or two 384K slots. All three profiles listen on loopback.

## Matched requests

| Pair, one request per row | Fresh input | Output | Prefill tok/s | First token | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Nano EXL3 · blind review](profiles/nano-exl3.md#blind-review-and-answer-budget) | 12,162 | 16,384 | 1,143.1 | 10.71 s | 41.5 |
| Nano EXL3 · 12,288 reasoning cap | 12,162 | 13,664 | 1,149.0 | 10.71 s | 42.0 |
| [Glimmer 0.1.0 · image](benchmarks/glimmer-versions.md#same-image-one-request-per-version) | 3,424 | 512 | 204.9 | 16.84 s | 63.1 |
| Glimmer 0.1.1 · same image | 3,424 | 512 | 212.1 | 16.26 s | 56.8 |

Compare within each pair. Client time to first token includes reasoning.
Only the capped Nano review produced visible text, after 305.69 s.
Both image runs exhausted the output cap.

<details>
<summary>Earlier measurements · repository v0.2.0</summary>

## Measured on one machine

| Workload | Input tokens | Reused | Prefill tok/s | First token | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Nano · four-code lookup](profiles/nano.md#four-code-lookup) | 189,165 | 0% | 858 | 220.81 s | **50.9** |
| [Nano · Pi review](profiles/nano.md#pi-review) | 3,427–53,219 | 56.6% | 904 | 15.11 s | **39.1** |
| [Swift · four clients](benchmarks/qwen.md#disk-contention-14-december-2026) | 12,253 | 62.1% | 2,796 | 1.26 s | **34.5** per request |
| [Glimmer · one Pi agent](benchmarks/glimmer.md) | 5,083–153,383 | 98.97% | 392 | 0.50 s | **46.0** |
| [Qwen4 base · cold replay](benchmarks/qwen.md#drafter-replay-7-december-2026) | 60,889 | 0% | 2,651 | 23.00 s | **103.5** |
| [Qwen4 base · warm replay](benchmarks/qwen.md#drafter-replay-7-december-2026) | 60,889 | 100% | — | 19–24 ms | **117.2–117.7** |

Nano found all four codes in one 32-token reply. The Pi review took 154 s across five requests and 15 tool calls.
Swift shows medians from 20 synthetic requests with a full disk cache. The base Qwen4 rows use the same greedy
prompt and external Q5_K drafter, once cold and twice warm.

Glimmer completed 80 calls with one interrupted stream excluded. In a separate run,
[two agents](benchmarks/glimmer.md#where-the-time-went) completed 91 calls at **43.5 tok/s combined**
over the full task, including prefill and tool work.

Prefill counts fresh tokens. Decode and time to first token include reasoning. Reuse is the share of all input
served from cache. Pi rows show time-weighted rates and median first-token latency.
[Nano and Qwen measurements](benchmarks/observations.json) · [Glimmer counters](benchmarks/glimmer.json)

</details>

## Inside a running server

https://github.com/user-attachments/assets/98f872ae-4f77-4429-a554-3926b348eefc

[InferDeck](https://github.com/audit8mind/inferdeck) shows Swift serving two sessions
in real time (3:00). At 1:31 both slots are decoding.
Each [Swift slot](profiles/qwen4.md#capacity) allows 384K tokens. The requests shown are much shorter.

## What made it fit

- **Nano.** Reading embedding rows from the model file saved 1.5 GiB of GPU memory. The drafter needed
  the same change. [Five patches and the build recipe](engines/nano/README.md)
- **Swift.** The second shard matters under load. With the 38.1 GiB BF16 table, reads queued behind
  checkpoint writes on the same NVMe. Gufo spent 17.7% of a two-minute window stalled on I/O.
  [Storage measurements and the switch to Q8_0](benchmarks/qwen.md#disk-contention-14-december-2026)
- **Glimmer 0.1.0.** With a 3 GiB RAM checkpoint budget, GTT use rose from 43.82 to 48.11 GiB during the first image request.
  [Memory before and after vision](profiles/glimmer.md#memory-and-vision) · [Decode by workload](benchmarks/glimmer.md#what-changed-decode-speed)

## Ongoing investigations

Where possible, we reproduce upstream benchmarks using the original tools and settings
before extending them with additional workloads and sustained memory pressure.
[Benchmark method and five-fill test](benchmarks/methodology.md)

- Can we reproduce the upstream EXL3 benchmarks on 64 GB?
- Does the fifth near-full context perform like the first without a server restart?
- When do concurrent requests trigger swapping or checkpoint eviction?
- How do quantization and speculative decoding affect throughput on the same prompts?
- How much reasoning fits alongside a complete answer in an agent's output budget?

## Reproduce the tests

[Pi coding task and grader](benchmarks/pi/README.md) · [Synthetic lookup](benchmarks/retrieval.md) ·
[Source pins](sources.json) · [Checks and gaps](verification.md) · [Notices](NOTICE.md)

Run the offline checks with Python 3.12 or later. No GPU required.

```sh
python3 -B -m unittest discover -s tests -v
```
