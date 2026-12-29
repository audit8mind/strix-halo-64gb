# Verification

## Native K384 · 29 December 2026

Reconstructed the [experimental patch](engines/crucible/native-k384/README.md)
against Crucible commit `426f5d8`. Matched both internal source stages
against the build manifest before adapting the map envelope, tests and
paths. Verified clean application and static wiring. Read the original
router tensors with the standalone extractor and confirmed all 10,752
ordered IDs and their bias bits.

Repeated the setup from a fresh checkout on the same Ubuntu 26.04 host.
Used a new ROCm 10.2 environment, unmodified upstream Git objects and
cached distribution packages in an isolated directory. The Ubuntu
packages were checked against the package index and all 169 registry
archives against `Cargo.lock`. No earlier build tree, plugin, executable
or generated map was used. Network installation on a blank host and a
second machine remain unverified.

The extractor rehashed the GGUF and seven native files and reproduced
the pinned 40,972-byte map. All three host plans passed. Building the
compact plugin and CLI with one build job took 7 min 26 s. The plugin
resolved HIP and HSA from the new SDK. Both package checksums and
`diet-check --full` passed. The [launch profile](profiles/nano-native-k384.md)
returned `READY` for the short GPU probe with 28 fresh input tokens and
two output tokens. The server advertised vision. No new images were tested.

For the [four-client run](benchmarks/nano-native/README.md), checked the
eight streams against the engine journal and the order of 13,132 output
IDs against the saved SSE events. Replayed those events offline through
the public parser. Recalculated all five shared intervals from delivery
timestamps. Rechecked power means and matching session states against
the separate host samples.

For the [clean build check](benchmarks/nano-native/README.md#clean-build-check--29-december-2026),
matched all eight HTTP counts to engine turns, including fresh and
cached input, output, draft proposals, acceptances and finish reasons.
Recalculated the five shared delivery windows from the numeric export.
The initial client attempt failed the zero-reuse check. Its seven
submitted jobs are excluded from the complete run.

The [capacity and power report](benchmarks/nano-native/limits.md)
uses separate trials. Its three 120 W mixed attempts each failed
the exact cache comparison. The capacity, exhaustion and power tests
were not repeated.

## NemoChonk Nano · 28–29 December 2026

- [Crucible](benchmarks/nano-crucible-replay.md) · Matched 57 client
  rows to 57 engine events by run, prompt size, cached and output counts.
  Excluded duplicate pair summaries. Kept invalid and missed lookups
  marked. The field sample uses a separate log and includes benchmark
  traffic. Only aggregated field measurements are published.
- [Concurrency](benchmarks/nano-crucible-concurrency.md) · Checked eight
  pool snapshots, cumulative counters and the two successful decode
  windows against engine records. The generic summary file was reused
  for a different model. Only the Nano run logs supply these rates.
- [Diet Vulkan](benchmarks/nano-diet-vulkan.md) · Checked six slot
  layouts, evaluated token counts, replays and output counts against
  server logs. Checked the image request separately. The test did not
  grade the answer or fill the configured contexts.
- [Build environment](engines/crucible/rocm-10.2-build.md) · Checked SDK
  package versions, CMake settings, binaries and plugin linkage. The
  standalone install recipes have not been rerun on a fresh host.

The model and build pins are in [sources.json](sources.json). No model
files, private prompts or raw server logs are supplied.

## Glimmer INT4, six sessions, 24 December 2026

Checked the takeover record against the live acceptance files: six slots
of 327,680 tokens with speculation, load time 9.416 s, the colour fixture
(4 of 4 correct) and the chart fixture (exact `4783 / 4286 / 3223 / 2048`
MiB, prefill 494.9 tok/s, decode 93.5 tok/s). Matched the six simultaneous
synthetic repeats (6 of 6 exact, peak 6 busy slots) and the service flags
(`--sessions 6`, `--context 327680`, `--cache-ram-bytes 3221225472`).
Checked the Q4 vision failure against the pixel-verified control and
the pinned chart fixture; the INT4 native-encoder checks passed the
same fixtures. The exact stage inside Q4 preprocessing was not
isolated. Recomputed the four productive prefill observations from the
Glimmer service journal by request ID. No full-context fill, no
host reboot and no Swift vision retest was performed.

## Records checked on 22 December 2026

The launchers and source pins remain at repository release v0.2.0.
The following additions use existing records only.

| Record | Scope |
| --- | --- |
| [Nano 256K](benchmarks/nano-256k.md) | Compared the W2 diff, HTTP turns, cache events and host counters. The two experimental changes are outside the patch set. |
| [Nano EXL3](profiles/nano-exl3.md) | Checked build and weight records, seven short requests and two separate blind reviews. The original review material stays private. |
| [Native GGUF](profiles/nano.md#native-gguf) and [Unbound](profiles/unbound.md) | Checked upstream file selection for the former and tensor types against loader bindings for the latter. Neither supplies throughput data. |
| [Glimmer](benchmarks/glimmer-versions.md) | Compared readiness counters, matched image requests and allocation code. Checked the later two-model run and two sequential reviews separately. |
| [Swift](benchmarks/swift-solo.md) | Checked the shared allocation, simultaneous activity and per-request counters. |

## Glimmer, 20 December 2026

Checked the pinned archive digests, SDK environment, runtime image ID and 23 model
file hashes against the recorded manifests. Compared the launcher with the original
server arguments and checked the four reported slot lengths. Recomputed the
memory changes from the samples before and after three images. Matched the
[agent counters](benchmarks/glimmer.json) to 171 successful calls across two runs.
The paired run contributed 91. The single agent completed 24 before a failed
stream and 56 after manual continuation. Checked the RAM restore and matched
the final decode progress count on all 81 attempts. The original trial used a separate
memory guard. The launcher uses a different loopback port and omits that guard.

The offline checks ran from a clean export. Small fixtures and a Podman stub
exercised file verification, archive extraction and command generation. The nine
existing Nano and Qwen commands and their asset lists matched the initial release.

Open checks include fresh downloads, a clean HIP build, an end-to-end run
with the example Pi configuration, a visible vision answer and sustained use near
the configured context limits. The RAM restore used the same server process.
Recovery after a process restart was outside the trial. The original tasks and
model weights stay external.

## Nano and Qwen, 19 December 2026

The measurements predate this reconstruction. The checks below used the original 64 GB
machine and local artefacts. The active server stayed running. No new inference requests
were sent to it.

| Checked | Evidence |
| --- | --- |
| Nano model | Rehashed the installed safetensors, index, tokenizer, parameters, model card and licence. Matched the LFS files to revision `734979e`. |
| Nano source | Replayed each diff against the archived upstream inputs. The final tree matched both the selected source and the copy passed to CMake. The earlier tree matched the non-MTP build. |
| Nano binary | Built Gufo from an empty build directory in the pinned image, without network or GPU access. The result matched the running executable byte for byte. Rebuilt the earlier extension using the same Gufo build objects and matched its saved binary too. |
| Tool calls | Both builds passed the CPU option and JSON constraint tests. The historical 128K run included a successful mock tool call and result. |
| Nano lookup | Regenerated both prompt sections from Gufo docs and checked SHA-256. Matched the HTTP records to server requests and memory samples. |
| Pi | Checked the model IDs, low/high requests, output cap and ten tool definitions against a local stub with Pi 1.10.0. Regraded the original InferDeck checkout and both MTP solutions. Scores were 2/4, 3/4 and 4/4. |
| Qwen | Checked image IDs, Gufo help, service definitions, the earlier process maps, model hashes and the single-producer startup journal. The later saved configuration uses two 384K slots. The BF16 split and the original table were checked by reversing the three field changes in memory. |
| Performance | Recomputed the replay rates, storage windows, prefix counts and review timings from recorded data. |

The offline tests passed on Windows and Linux. All nine generated commands reached
the correct binary's help in isolated containers using placeholder mounts with no GPU devices.
This checks paths and option names. The 192K lookup prompt SHA-256 is
`081f79b489dc8415b698ea0675cde3e631f8aeadd8f9a8d4c1990707ce5530a5`.

## What remains open

- Fresh GPU trials from these launchers, sustained 192K stability, cold checkpoint recovery
  and a second machine. The source archives and images were already available locally.
  Future availability of the pinned registry objects is not guaranteed.
- The original Qwen prompt and 192K review contain local context. Only the separate
  four-code lookup and Pi coding task have their original inputs here.
- Four simultaneous real sessions with Q8_0 and the same cache pressure as BF16.
  The four-client Q8_0 trials used synthetic loads. The BF16 screenshot has no matched
  counter interval. No second-drive comparison was made.
- The published `nano256` command uses MTP off. The [MTP-2 trial](benchmarks/nano-256k.md)
  still needs a reproducible build from the public sources.
  The 192K tests do not establish an optimal chunk size or a maximum context.
