# llama.cpp · checking where prefill runs

23 December 2026 · Control for the [Gecko session study](README.md).
Same Linux host and Qwen2.5-Coder-1.5B-Instruct Q4_K_M file.

**Correction.** Our first pass treated `-ngl 0` as proof of CPU execution
and reported a 37–83× CPU prefill advantage for llama.cpp. We withdraw that
comparison. A second build reversed the decode ranking, so we also withdraw
the claim that Gecko always decodes faster. The final control changed only
operator offload on b13570. The session reuse findings stand.

## Measurements

Eight threads for both generation and batching, one slot, 4,096 context positions.
Each row is one request with 497 fresh input and 64 output tokens. CE-B2
repeats CE-B in a new process. Rates use the first measured response's
`timings.prompt_per_second` and `timings.predicted_per_second`.

| Case | Build | Flags after `-ngl 0` | Prefill tok/s | Decode tok/s | Peak GPU busy | Samples |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| CE-A | b13570 | defaults | 2,225.08 | 13.88 | 10% | 59 |
| CE-B | b13570 | `--device none` | 18.64 | 13.72 | 0% | 80 |
| CE-B2 | b13570 | `--device none` | 18.59 | 13.65 | 0% | 80 |
| CE-C | b12977 | `--device none` | 705.88 | 53.45 | 0% | 20 |
| CE-D | b13570 | `--no-op-offload` | 18.75 | 13.81 | 0% | 80 |

[Phase timings, repeat counters and sampling windows](llama.csv).
Each immediate repeat reported 496 cached tokens and one fresh token.
The repeats are excluded from the rates above.

GPU busy is a device-wide sample. The sampler started before the readiness
probe and slept 150 ms between reads, up to 80 samples. In B, B2 and D it
covered only the first 12.7–12.8 s of the probe. Prefill alone took over 26 s.
A sampled zero cannot exclude device activity outside that window or between reads.

## Calculations and interpretation

- **Same binary, A versus D.** Prefill took 223.363 ms in A and 26,508.684 ms
  in D. At equal token counts, D time divided by A time gives **118.7×**
  higher throughput in A. Decode changed by **−0.5%** from A to D.
  The HIP libraries remained mapped in both processes. This is strong
  evidence of GPU participation in A's prefill. No per-kernel trace was
  captured. Decode placement cannot be proven from similar rates alone.
- **Same device restriction, C versus B and B2.** CPU prefill differed by
  **37.9× and 38.0×**. [b13570](https://github.com/ggml-org/llama.cpp/tree/7eac9b583139229f67dffd2c5d50f007d6ced695)
  used Clang 24 and a ROCm build with a generic CPU library.
  [b12977](https://github.com/ggml-org/llama.cpp/tree/1579b02545274244eb159d204218d8dfab37baf0)
  used GCC 11.4 and a Vulkan build with a Zen4 CPU library mapped.
  Revision, compiler, CPU kernels and build options changed together.
  The measurements do not isolate their contributions or identify a
  thermal, compute or bandwidth limit.

## Why layer count is insufficient

In b13570 the [scheduler](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/ggml/src/ggml-backend.cpp#L1435-L1444)
can assign a supported operation on host-backed weights to a higher-priority
backend. The [HIP build](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/ggml/src/ggml-hip/CMakeLists.txt#L60-L65)
uses the shared CUDA sources. The [default](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/ggml/src/ggml-cuda/ggml-cuda.cu#L215-L218)
for `GGML_OP_OFFLOAD_MIN_BATCH` is 32 and can be overridden.
[Device initialization](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/ggml/src/ggml-cuda/ggml-cuda.cu#L4322-L4345) stores this value.
For `GGML_OP_MUL_MAT` the [predicate](https://github.com/ggml-org/llama.cpp/blob/7eac9b583139229f67dffd2c5d50f007d6ced695/ggml/src/ggml-cuda/ggml-cuda.cu#L4119-L4138)
tests `op->ne[1] >= threshold`. Batched prefill can satisfy that condition
where single-token decode does not. It is an operation dimension. The run
did not measure a prompt-length cutoff or capture the environment override.

## Repeating the control

Use a fresh server per row. Set `BUILD` to the directory containing the
selected binary and its matching libraries. Append the table flags for B–D.

```sh
LD_LIBRARY_PATH="$BUILD" "$BUILD/llama-server" -m "$MODEL" -c 4096 -np 1 \
  -t 8 -tb 8 -ngl 0 --host 127.0.0.1 --port 8080
```

Check `--version`, `--list-devices` and the running process's library mappings
separately. Even with `--device none`, accelerator libraries remained mapped.
Send a one-token readiness completion with prompt `hi`, then the same greedy
`/v1/completions` request twice. Use the [synthetic pair](README.md#replay-check)
for a public input. Read `timings.prompt_n`, `timings.cache_n` and
`timings.predicted_n` to check input, reuse and output before comparing runs.
For a new attribution study, keep sampling through both requests and trace
kernel dispatch separately for prefill and decode.
