# gecko.cpp · where prefix reuse ends

23 December 2026 · Ryzen AI Max+ 395, Radeon 8060S, 64 GB unified memory, Linux.
Qwen2.5-Coder-1.5B-Instruct Q4_K_M, Gecko `31036da`, CPU.

**Keep the native session alive.** At eight threads, repeating a 497-token
prompt in the same session cut engine time to first token from 11.947 s to
42.884 ms. The HTTP server created a new session for each completion.

[Request data](gecko.csv) · [Replay check](#replay-check) · [Checks for maintainers](#checks-for-maintainers) · [llama.cpp controls and correction](llama.md)

## Same prompt, different session lifetime

One pair per interface from the eight-thread sweep. Temperature zero,
64 generated tokens per request. TTFT is the engine timer, including prefill.
It starts after tokenization and ends with the [first sampled token](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/generation/generation.cpp#L217-L226).
Session creation and HTTP transport fall outside that interval.

| Call | Fresh | Reused | TTFT ms | Fresh tok/s | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native, new session | 497 | 0 | 11,946.854 | 41.60 | 21.75 |
| Native, same session | 1 | 496 | 42.884 | 23.58 | 22.08 |
| HTTP, first request | 497 | 0 | 11,446.1 | 43.42 | 21.38 |
| HTTP, exact repeat | 497 | 0 | 11,546.9 | 43.05 | 21.09 |

The replay rate covers just one fresh token. Compare TTFT for this case.
[Gecko keeps the last token](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/generation/generation.cpp#L158-L188)
to compute fresh logits. The [generation stats](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/generation/generation.cpp#L259-L276)
count only tokens evaluated during prefill. We subtracted that count from
the tokenized input length to obtain reuse.

The [HTTP handler](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/server/server.cpp#L461-L526)
creates and destroys a session per request. It returns the fresh count in
`usage.prompt_tokens`. The same behaviour appeared at four and sixteen
threads. In all five single-slot llama.cpp controls, the second request
reported 496 cached tokens. This difference follows the server lifecycle.

### Change only the suffix

Two additional eight-thread sequences each ran A → A → B in one session.
B shared 318 tokens with A. Separate fresh sessions supplied the controls.

| B input | Fresh | Reused | TTFT ms | Fresh tok/s | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 418, after A → A | 100 | 318 | 2,467.45 | 40.55 | 25.61 |
| 418, second sequence | 100 | 318 | 2,510.03 | 39.85 | 21.96 |
| 418, fresh session | 418 | 0 | 9,948.27 | 42.02 | 22.31 |

For each input, the saved native output text matched its fresh control
byte for byte across the recorded cases. This checks two prompts with greedy
decoding. It says nothing about sampled output or cross-engine equivalence.

## Thread scaling and KV memory

Three fresh sessions per thread count, one exact replay in the first session.
Fresh columns show medians of the three requests. Every request used 497 input
tokens and generated 64. The sweep ran in order 8, 4, 16.

| Threads | Fresh tok/s | Decode tok/s | Fresh TTFT s | Replay TTFT ms |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 25.74 | 16.16 | 19.310 | 61.749 |
| 8 | 41.67 | 21.90 | 11.928 | 42.884 |
| 16 | 58.06 | 31.35 | 8.560 | 33.176 |

The harness kept earlier sessions open while issuing requests sequentially.
At 4,096 positions per session, `kv_cache_bytes` rose from **224 to 448 to
672 MiB** with one, two and three sessions. Replaying A left the total at
224 MiB. [KVCache](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/cache/kv_cache.cpp#L26-L36)
counts allocated float vector capacity. [GenerationEngine](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/generation/generation.cpp#L93-L116)
sums it across sessions. This measures reservation. Live tokens, process RSS
and the number of simultaneous decoders are separate quantities.

## Replay check

The [standalone check](replay.cpp) uses synthetic inputs with the same token
counts and prefix length. It checks cache behaviour and output equality.
The timings above came from a separate harness with private inputs.

- [Gecko source](https://github.com/loftytechlabs-dev/gecko.cpp/tree/31036da33cb6de747572e1381af0023fcdfd1a30) · Release build, GNU C++ 15.2. This Linux build used CPU only. Upstream also supports [Apple Metal](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/CMakeLists.txt#L55-L56).
- [Official GGUF](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/blob/f86cb2c1fa58255f8052cc32aeede1b7482d4361/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf) · SHA-256 `cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046`.

From this directory, set `GECKO` to the pinned checkout and `MODEL` to the GGUF.
Use a separate build directory.

```sh
cmake -S "$GECKO" -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target gecko_static gecko-cli -j 4
g++ -O3 -std=c++20 -I "$GECKO/include" replay.cpp build/libgecko_static.a -pthread -o replay
./replay "$MODEL"
build/gecko serve "$MODEL" --host 127.0.0.1 --port 8080 --device cpu --threads 8
```

Expect fresh counts of **497, 1, 100, 418** for A, A again, B and B in a
second session. Once the server is ready, send A twice from another terminal.
Both HTTP responses should report 497 prompt tokens on this revision.

```sh
python3 - <<'PY'
import json
from urllib.request import Request, urlopen

payload = json.dumps(dict(prompt=" a" * 497, temperature=0, max_tokens=64)).encode()
for _ in range(2):
    req = Request("http://127.0.0.1:8080/v1/completions", data=payload,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=180) as response:
        result = json.load(response)
        print(result["usage"], result["timings"])
PY
```

The historical native sweep used a four-token warm-up in a discarded session.
HTTP used the [4,096-position default](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/include/gecko/scheduler.hpp#L19-L23).
In the CSV, session numbers restart per test and thread count.
Blank fields were unavailable on the HTTP path.

## Checks for maintainers

- **Session retention.** If HTTP reuse becomes opt-in, test A → A and A → B
  within one client, then send A from an independent client. Check isolation,
  expiry and KV bytes after release. Keep stateless requests as a control.
- **Monitoring.** Expose total, fresh and reused prompt tokens separately.
  A replay can otherwise look like a one-token prompt to a client.
- **CPU and future HIP profiling.** Compare 497 fresh tokens, 100 after a
  suffix change and one on replay. Trace [projection dispatch](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/transformer/transformer.cpp#L69-L82)
  and the [CPU row loop](https://github.com/loftytechlabs-dev/gecko.cpp/blob/31036da33cb6de747572e1381af0023fcdfd1a30/src/quantization/quantization.cpp#L838-L860)
  separately from decode. Record the executed backend per phase and CPU
  fallbacks. The timings alone cannot identify a bottleneck.
