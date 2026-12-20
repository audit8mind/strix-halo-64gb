# Strix Halo 64 GB

Three Gufo profiles for a Ryzen AI Max+ 395 with a Radeon 8060S and 64 GB of shared memory.

- [Mistral 5 Nano](profiles/nano.md) fits one 192K session with two MTP drafts or 256K with drafting off.
- [Swift Qwen4-35B-A3B](profiles/qwen4.md) serves four 256K slots or two 384K slots. The four slots share enough state for three full contexts.
- [Muse Glimmer 1.5 30B](profiles/glimmer.md) runs native INT4 with vision, adaptive DFlash-2 and four 512K slots. Four full contexts remain untested.

[Set up the host](system.md) and start one profile at a time. All three listen on loopback.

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

## Inside a running server

![InferDeck showing Nano decoding at 119,826 of 131,072 tokens with 3.7 GiB of RAM available](assets/inferdeck-nano.svg)

*[InferDeck](https://github.com/audit8mind/inferdeck) during a separate 128K Nano run without MTP.
Gufo reused 28,672 tokens and processed 91,154 fresh tokens.*

## What made it fit

- **Nano.** Reading embedding rows from the model file saved 1.5 GiB of GPU memory. The drafter needed
  the same change. [Five patches and the build recipe](engines/nano/README.md)
- **Swift.** The second shard matters under load. With the 38.1 GiB BF16 table, reads queued behind
  checkpoint writes on the same NVMe. Gufo spent 17.7% of a two-minute window stalled on I/O.
  [Storage measurements and the switch to Q8_0](benchmarks/qwen.md#disk-contention-14-december-2026)
- **Glimmer.** With a 3 GiB RAM checkpoint budget, GTT use rose from 43.82 to 48.11 GiB during the first image request.
  [Memory before and after vision](profiles/glimmer.md#memory-and-vision) · [Decode by workload](benchmarks/glimmer.md#what-changed-decode-speed)

## Reproduce the tests

[Pi coding task and grader](benchmarks/pi/README.md) · [Synthetic lookup](benchmarks/retrieval.md) ·
[Source pins](sources.json) · [Checks and gaps](verification.md) · [Notices](NOTICE.md)

Run the offline checks with Python 3.12 or later. No GPU required.

```sh
python3 -B -m unittest discover -s tests -v
```
