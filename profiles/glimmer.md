# Muse Glimmer 1.5 30B

For the current six-session production configuration (24 December 2026),
see [glimmer-int4-6x320k.md](glimmer-int4-6x320k.md). This page documents
the earlier four 512K sessions.

Complete the [Gufo build with muse_glimmer v0.1.0](../engines/glimmer/README.md) first.
The same model handles text, images and tools.

All figures here use v0.1.0. See [later extension measurements](../benchmarks/glimmer-versions.md)
for v0.1.1 at the same capacity and v0.2.0 with two resident models.

```sh
python3 scripts/assets.py fetch glimmer "$LAB"
python3 scripts/serve.py glimmer "$LAB" --run
```

The download checks the [23 files](glimmer.sha256) against SHA-256. Keep the
target and DFlash-2 assistant in separate directories. For existing downloads,
use `$LAB/glimmer/model` and `$LAB/glimmer/assistant` and run
`python3 scripts/assets.py check glimmer "$LAB"`. No GGUF conversion or
separate vision projector is needed.

In a second terminal, check for `glimmer-15` and four slots after loading.

```sh
curl -fsS http://127.0.0.1:8080/v1/models
curl -fsS http://127.0.0.1:8080/slots | python3 -c '
import json, sys
slots = json.load(sys.stdin)
if len(slots) != 4 or not all(s["n_ctx"] == 524288 and s["speculative"] for s in slots):
    sys.exit("Unexpected Glimmer slots")
print("4 x 524288, speculation enabled")'
```

| Setting | Value |
| --- | --- |
| Model | Meta native INT4, original safetensors |
| Drafting | DFlash-2, original assistant, adaptive width |
| Slots | 4 × 524,288 tokens, up to 16 pending requests |
| KV | 16-bit K and V, full storage for global layers, ring buffers for sliding layers and drafts |
| Checkpoints | 3 GiB RAM total, disk off, default 4 GiB host reserve |
| Reasoning | High on the server and in Pi |

Two Pi agents reached 103,212 and 149,266 tokens on their respective last turns.
**Four full 512K contexts have not been tested.**
A separate single agent reached 153,938 tokens in a run that included a RAM checkpoint restore.
[Parallel work, draft acceptance and recovery](../benchmarks/glimmer.md)

## Operating limits

Run Glimmer alone on the GPU. The original host had an external guard at
2,048 MiB available RAM and 1,536 MiB free GTT. This launcher omits the guard.
[Monitor both counters](../system.md#measuring-a-run) during use.

No fixed draft count is set. The [draft policy](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/d6bc049e7ff9d79e1bdecddce76cac5cfae0d214/draft_policy.hpp)
allocates verification work across active sessions and can back off per request.

**Keep four active slots on these pins.** On an eight-slot 192K configuration
the fifth concurrent decoder could fail after HTTP 200. Queue additional clients
and check the final stream outcome. At width one, a separate tool call failed
Gufo's final stream check. Pi continued after manual intervention.

## Memory and vision

One [four-slot trial](../benchmarks/glimmer.json), 20 December 2026. Host and GTT
counters overlap on unified memory.

| Stage | Host available | GTT used of 56 GiB |
| --- | ---: | ---: |
| Ready | 11.21 GiB | 43.82 GiB |
| Before images | 10.52 GiB | 43.82 GiB |
| First image, extrema | 6.05 GiB | 48.11 GiB |
| After three images | 6.22 GiB | 48.02 GiB |

After three images, GTT was **4,297 MiB higher** and available RAM **4,405 MiB lower**
than before the first image. These deltas include other host activity.
The three requests used 3,424, 1,378 and 1,421 fresh tokens. Each hit its
512-token output cap with 509 reasoning tokens and no visible answer.
This run verified image processing only. A [v0.1.1 retry](../benchmarks/glimmer-versions.md#same-image-one-request-per-version)
produced a correct visible answer with a larger output cap.

The host swapped out one 4 KiB page during this trial and recorded no OOM kill.
The later [agent run](../benchmarks/glimmer.md) had a separate sampling window.

Gufo estimated 7,107,668,240 bytes for one full 512K checkpoint. The shared
3 GiB budget covered an estimated 232,337 tokens. Losing a live slot may require
a long prefill. The measured checkpoint ledger peaked at 2,762 MiB in this trial.

## Pi

Merge this provider into the `providers` object in Pi's `models.json`.
Use the local endpoint below for a client on the server. The API key is a
placeholder for a loopback server without authentication.

```json
{
  "glimmer": {
    "baseUrl": "http://127.0.0.1:8080/v1",
    "api": "openai-completions",
    "apiKey": "local",
    "compat": {
      "supportsStore": false,
      "supportsDeveloperRole": false,
      "supportsReasoningEffort": false,
      "maxTokensField": "max_tokens",
      "thinkingFormat": "chat-template",
      "chatTemplateKwargs": {
        "reasoning_effort": { "$var": "thinking.effort" }
      }
    },
    "models": [{
      "id": "glimmer-15",
      "name": "Muse Glimmer 1.5 30B",
      "input": ["text", "image"],
      "reasoning": true,
      "contextWindow": 524288,
      "maxTokens": 16384,
      "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
      "thinkingLevelMap": {
        "off": null, "minimal": null, "low": "low", "medium": "medium",
        "high": "high", "xhigh": "xhigh", "max": null
      }
    }]
  }
}
```

Select `glimmer/glimmer-15` and High in Pi. Pi passes effort through the chat
template. The extension maps low, medium, high and xhigh to strengths 8, 32,
256 and 512. The output budget is separate. One read-tool round trip passed
after activation. The server took 17.64 s to load in that start.
