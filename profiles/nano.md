# Mistral 5 Nano

29 December 2026 · This page covers Gufo. For other engines see
[Crucible 0.62.0](nano-crucible-062.md) and [Diet K384 on Vulkan](nano-diet-vulkan.md).

[Original safetensors](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2)
at `734979e`. Text only. Complete [the Nano build](../engines/nano/README.md) first.

The commands here use Gufo `4b866ba` and the patched Nano extension based on
`5d2322a`. The [256K MTP-2 experiment](../benchmarks/nano-256k.md) needs
additional changes. [EXL3 3.16 bpw](nano-exl3.md) uses a separate loader and weights.

```sh
python3 scripts/assets.py fetch nano "$LAB"
python3 scripts/serve.py nano192 "$LAB" --run
```

In a second terminal, check `curl -fsS http://127.0.0.1:18196/v1/models`.
The load log should show `sessions=1 context_tokens=196608 speculative=mtp draft_limit=2`.
Confirm `context_tokens` in the log. One early test still advertised a 128K alias at 192K.

| Profile | Context | Chunk | Drafts | Build | Observation |
| --- | ---: | ---: | ---: | --- | --- |
| `nano192` | 196,608 | 512 | 2 | build | 55.36 GiB GTT ready, 1.31 GiB available |
| `nano128` | 131,072 | 2,048 | 2 | build | 56,386 MiB GTT after load, minimum 1,439 MiB available in use |
| `nano128off` | 131,072 | 2,048 | 0 | build-off | Baseline for the [Pi task](../benchmarks/pi/README.md) |
| `nano256` | 262,144 | 2,048 | 0 | build-off | 53.97 GiB GTT, about 2.5 GiB available at the low point |

Substitute the profile name in the start command. Each uses one session, file-backed
embeddings, four pending requests, a 512 MiB RAM cache, 1 GiB reserve and the
8 GiB disk default. The 192K test ran with a separate embedding service stopped.
The launcher checks `MemAvailable` every second and kills only its own Nano container below
400 MiB, as in the trials. This cannot guarantee recovery from a sudden allocation.

## Four-code lookup

Run on a fresh 192K server before any other request. The script reconstructs both original
inputs from the pinned Gufo documentation and verifies their hashes. Without `--run` it stops there.

```sh
python3 benchmarks/nano.py "$LAB/build/gufo-src" --run
python3 benchmarks/nano.py "$LAB/build/gufo-src" --tool --run
```

The second command asks for a tool call, checks its arguments, supplies a fixed result
and checks the next response. No requested file is read.
For the initial failed lookup, use `--limit 512 --run` on a separate cold start.
The test exits nonzero on a miss, a truncated answer or a reused prompt.

18 December 2026, one request per output cap. Both had 189,165 fresh tokens, low effort,
temperature 1, top-p 1 and min-p 0.005. Gufo server rates in tokens/s.

| Output cap | Output / reasoning | Prefill | TTFT | Decode | Min. available | Visible result |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 512 | 512 / 511 | 857.6 | 220.98 s | 47.8 | 1,177 MiB | Empty, length limit |
| 4,096 | 32 / 0 | 857.8 | 220.81 s | 50.9 | 1,204 MiB | Four codes in order, stop |

The successful answer included a code fence. The historical check accepts formatting.
The [synthetic ledger](../benchmarks/retrieval.md) uses a separate prompt and stricter scoring.
Median PPT was 85.02 W during the successful lookup. There was one short completion at
temperature 1. The effect of the higher cap alone is unknown.

## Two-turn cache check

Use the matching server and build directory. Leave off `--run` to check the input offline.

```sh
# nano128
python3 benchmarks/nano.py "$LAB/build/gufo-src" --followup 128 --run
# nano256, after switching profiles
python3 benchmarks/nano.py "$LAB/build-off/gufo-src" --followup 256 --run
```

Each test uses the original filler and questions with a fixed nine-digit run ID.
The old client randomised that ID. Check both replies, cached tokens and the second TTFT.
Use a new cache to avoid reusing the fixed first line.

## Where it ran out of room

The upstream device embedding table costs 1.5 GiB. The first file-backed path still
needed MTP disabled. After adding draft lookups, reducing the chunk from 2,048 to 512
reduced calculated scratch space from 636 to 213 MiB before scores.
The 192K result is a short validation. We did not establish a hard failure at 2,048.

The first 189,165-token checkpoint requested 2,002,943,956 bytes against a
536,870,912-byte budget. Gufo refused capture. At 256K without MTP the first prompt
had 239,150 tokens. The follow-up processed 239,185 fresh tokens and took 226.19 s
to the first token. A 269,472-token request returned HTTP 400.

On 19 December a different build reached 260,953 input tokens with two drafts.
[Live reuse and restart](../benchmarks/nano-256k.md) required separate checks.
The launcher above retains the original padding and checkpoint writer.

## Pi review

A separate 192K Pi review used five requests and 15 tool calls in 154.2 s.
Input grew from 3,427 to 53,219 tokens. Across the run, 52,009 were fresh and
67,809 reused. Prefill was 904.4 tok/s, decode 39.1 tok/s, median TTFT 15.11 s.
Each rate divides total tokens by the sum of per-request phase times.
Minimum available RAM was 1,193 MiB. Live reuse worked even though a 55,750-token
checkpoint exceeded the RAM budget. The review did not test restart recovery.

## Native GGUF

1 January 2027 · The same model files now run on
[Gufo 0.46.0](nano-gufo.md) and an [experimental Elastic build](nano-elastic.md).

22 December 2026 · Source selection only. The [Gufo 0.44.0](https://github.com/gufo-org/gufo/tree/6162ae2b8e6a1368fa421eddf60ecca300c2869d)
model lock selects [two UD-Q4_K_XL shards](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/25d0e9572ce7fec24a70273d1b1e745f5f052290),
a Q8_0 MTP sidecar and a BF16 projector. The December check
stopped at file selection. [Unbound IQ2_M](unbound.md) has its own
tensor types and compatibility check.
