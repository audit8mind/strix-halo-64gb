# Muse Glimmer 1.5 30B · Native INT4, six sessions

24 December 2026 · Ryzen AI Max+ 395, Radeon 8060S, 64 GB unified memory, Linux.
Gufo 0.44.0 (`6162ae2b`) with `muse_glimmer` 0.6.0 (`32df77fd`).

This is the production configuration taken over on 24 December 2026. It is a
separate host service, not the [four 512K sessions](glimmer.md) documented
for `muse_glimmer` v0.1.0. The earlier profile and its measurements are
unchanged.

## Configuration

| Setting | Value |
| --- | --- |
| Model | Meta native INT4, original safetensors, 23 files, SHA-256 checked |
| Drafting | Adaptive DFlash-2, original assistant |
| Vision | Native image encoder. No external `mmproj` |
| Sessions | 6 × 327,680 tokens |
| Port | 127.0.0.1:18226 |
| Checkpoints | 3 GiB RAM, disk off |
| Reasoning | High, server budget 12,288 thinking tokens |
| Pending | Up to 4 pending requests |

The service runs as the user unit `muse-int4.service`, one foreground
Podman container started from `/srv/inference/profiles/muse-int4/`. It
restarts only its own process on failure. No automatic model substitution.
The previous Swift boot selector and the Q4 window service were disabled.
A host reboot was not tested.

The launcher flags used for the checks:

```sh
/eval/gufo serve llm --host 127.0.0.1 --port 18226 \
  --served-model-name glimmer-15 --model /eval/model \
  --sessions 6 --context 327680 --speculative dflash2 \
  --dflash-model /eval/assistant --reasoning-effort high \
  --reasoning-budget 12288 --cache-ram-bytes 3221225472 \
  --max-pending 4 --max-tokens 32768
```

Check the slots after loading:

```sh
curl -fsS http://127.0.0.1:18226/slots | python3 -c '
import json, sys
slots = json.load(sys.stdin)
if len(slots) != 6 or not all(s["n_ctx"] == 327680 and s["speculative"] for s in slots):
    sys.exit("Unexpected Glimmer slots")
print("6 x 327680, speculation enabled")'
```

## Functional checks, 24 December 2026

Server load completed in **9.416 s**. The Pi client used provider
`halo01-muse-int4`, High, 16,384 max output, text plus image, dynamic
slots, over an SSH tunnel to the loopback port.

| Check | Input | Result |
| --- | ---: | --- |
| Colour fixture | 593 prompt tokens | All four correct: red, blue, white, black |
| Chart fixture | 1,441 fresh prompt tokens, no reuse | Exact JSON: `4783 / 4286 / 3223 / 2048` MiB |
| Six simultaneous repeats | 204 prompt tokens each | 6/6 exact, peak 6 distinct busy slots |

The chart request ran at High, temperature zero. Server prefill was
**494.9 tok/s**; 655 tokens were generated at **93.5 tok/s**, including
615 reasoning tokens and 568 of 1,218 drafts accepted. Non-streaming wall
time was 9.96 s. No first-token time was measured for this request.

The six simultaneous repeats were short synthetic sequence prompts. They
check concurrency and exact output, not context capacity.

## Productive prefill observations, 24 December 2026

Separate from the acceptance fixtures above, productive requests on the
same service reached much larger prompts. The figures below are the
server's own completed-request log lines for `muse-int4.service`,
matched by request ID. Prefill counts fresh tokens only; the rest of the
prompt was served from cache.

| Request | Prompt tokens | Fresh (prefill) | Cached | Prefill tok/s | Generated | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `r66139` | 10,717 | 2,430 | 8,287 | 691.5 | 307 | 41.4 |
| `r66065` | 7,973 | 7,779 | 194 | 717.9 | 314 | 48.4 |
| `r66239` | 27,692 | 13,061 | 14,631 | 641.0 | 431 | 35.6 |
| `r49258` | 136,725 | 131,340 | 5,385 | 511.6 | 444 | 34.4 |

The largest productive request used 136,725 prompt tokens, 131,340 of
them fresh. That is well below the configured 327,680-token context.
First-token times for these requests include reasoning and cache
restores, so they are not reported here as a speed measure.

## Vision: Q4 versus INT4

The native INT4 encoder passed the colour and chart fixtures above.
A separate Q4 GGUF profile with an external `mmproj` failed the same
kind of checks on the same day: a pixel-verified synthetic image was
described as diagonal stripes, and the chart fixture returned
`32 / 64 / 128 / 16` instead of the expected values. The earlier
production `vision_ok` gate only required non-empty content, so those
failures scored as passes.

The failure reproduces on the Q4 GGUF/mmproj path (Gufo /
`muse_glimmer` 0.6.0 with `--mmproj /eval/vision.gguf`) and not on the
native-INT4 path. The exact stage inside the Q4 image preprocessing was
not isolated; the evidence does not distinguish, for example, tile
handling from encoder input preparation. It does not point to the Pi
client, `models.json` or image transport. Swift vision on the
separate profile was not retested while the Q4 window occupied the
machine. Do not infer Swift vision correctness from historical
content-only checks.

## Limits

- **No full-context fill.** The largest observed prompt was 136,725
  tokens (131,340 fresh) in the productive observations above. Six
  sessions at 327,680 tokens were configured, not filled.
- **Reboot untested.** The service is enabled, but a host reboot was not
  performed for this takeover.
- **Vision is n=1 per fixture.** One colour and one chart request.
- **Six simultaneous requests were synthetic and short.** Agent work
  through this profile is not yet measured here.
- Host memory was the 58 GiB GTT configuration described in
  [system.md](../system.md#memory). No full-capacity or generation test
  was run under that configuration alone.
