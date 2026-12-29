# NemoChonk Nano · native MXFP4 with the Diet expert selection

29 December 2026 · experimental Crucible 0.62.0 patch · Linux · 64 GB

Three clients kept receiving output while a fourth submitted 65,536
fresh tokens. Their combined rate fell from 153.49 to 34.10 tok/s for
34.81 s. With the KV pool under pressure in a separate test, an open
stream stopped delivering tokens for **51.34 s**.

[Build and extract the map](../engines/crucible/native-k384/README.md) ·
[Replay the timing data](../benchmarks/nano-native/README.md) ·
[Power and pressure tests](../benchmarks/nano-native/limits.md)

## Launch

Complete the build first. Continue in the same Bash shell with `model`,
`map`, `pkg` and `work` set. Keep the ROCm SDK and runtime libraries
in place. Use the compact build, a fresh user cache
and an otherwise idle GPU. The other Nano profiles can use the same
model alias. Check the plugin, map and startup log before comparing runs.

```sh
export CRUCIBLE_PLUGIN_DIR="$pkg/lib"
export CRUCIBLE_NEMO_EXPERT_MAP="$map"
export CRUCIBLE_NEMO_TRUNK=native_prefill=all
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
unset CRUCIBLE_ROUTER_BIAS CRUCIBLE_EXACT
(cd "$pkg" && sha256sum -c SHA256SUMS)
"$pkg/bin/crucible" serve "$model" --offline --no-update-check \
  --host 127.0.0.1 --port 8080 --streams 4 --ctx 524288 \
  --kv-min-segments 16 --vision --host-reserve-mib 2048 \
  --admission-reserve-mib 2048 --conversation-cache-mib 512 \
  --session-replay 1 --slot-resume 1 --log-prefix-cache \
  --lookup 0 --max-requests-per-client 4
```

Wait for the foreground server to finish loading. Startup checks the
checkpoint again before allocating GPU memory. During that interval
the port can refuse connections. The first clean build took 149 s to
reach readiness here. In a second shell check all three endpoints.

```sh
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/v1/models
curl -fsS http://127.0.0.1:8080/v1/crucible/kv-pool
```

Expect `status=ok`, four sessions, context 524,288 and vision enabled
for `nemochonk-nano-95b-a7b-preview`. In the pool response check
`segments.min_segments`, `segments.allocated_segments` and
`segments.max_segments` separately. A fresh start here had 16 allocated,
zero cached tokens and `reserve_bytes=2147483648`.

For one short GPU check on the idle server, send a text request.
Check the assistant reply, finish reason, usage and draft counters.

```sh
curl -fsS http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' -d '{
    "model": "nemochonk-nano-95b-a7b-preview",
    "messages": [{"role":"user","content":"Reply with exactly the word READY and nothing else."}],
    "temperature": 0, "spec": 3, "reasoning_effort": "off", "max_tokens": 16
  }'
```

Run the [eight-request client](../benchmarks/nano-native/README.md#run-your-own-workload)
from the repository root in this second shell. Stop the foreground server
with Ctrl+C and wait for GPU memory to be released before starting another.

For a workstation, use the [loopback tunnel](nano-crucible-062.md#check-from-a-second-shell).
Do not expose an unauthenticated listener. The workload uses the
chat-completions endpoint, `spec=3` and reasoning off per request.
The full 512-expert drafter and vision tower remain available.
Only the main routed expert set was reduced from 512 to 384 per layer.

## Check the budget

| Quantity | Observed or calculated |
| --- | ---: |
| Logical limit per stream, input plus output | 524,288 |
| Sum of four limits | 2,097,152 |
| Initial shared KV allocation, 16 × 65,536 | 1,048,576 |
| Cached at readiness | 0 |
| Maximum on this start, 20 × 65,536 | 1,310,720 |
| Admission estimate with cache and reserve | 56.777 GiB |
| Device-wide GTT at pilot readiness | 53.37 GiB |
| Host memory available at pilot readiness | 6.08 GiB |

Each segment has 1,024 pages of 64 positions and 421,789,696 bytes of
payload. The initial 16 segments cost 6,436 MiB. The host and admission
reserve settings both stayed at 2,048 MiB. The live reserve was 2 GiB.
Host RAM and GTT share physical memory.

The pool can grow if the host permits. Its ceiling can change between
starts. At this ceiling, four equally sized resident histories would
average at most 327,680 positions each before allowing for output and
page rounding. There is no fixed per-client share. A full 32-segment
floor failed admission on this host.

## Running several coding clients

- Preserve assistant reasoning, tool calls and message order when
  [replaying histories](../benchmarks/nano-crucible-replay.md).
  Check fresh tokens before attributing a wait to decode speed.
- If interactive latency matters, stagger large repository imports
  and fresh context rebuilds. This is an operational suggestion based
  on the contention trace. No scheduling policy was benchmarked.
- Track client inter-token gaps, paused sessions, free pages and cold
  evictions together. A stream may be alive and silent during replay.
  Use bounded retries with backoff for a pre-stream queue refusal.
  Check for partial output before resubmitting an interrupted job.
- If startup fails, check [admission headroom](../system.md#crucible-admission)
  and other consumers first. Reducing the advertised context alone
  freed little memory at the same segment floor. Keep both reserves.

The [earlier Vulkan profile](nano-diet-vulkan.md) runs a different
quantization and KV layout. Its batch rates and this profile's
simultaneous delivery rates answer different questions.
