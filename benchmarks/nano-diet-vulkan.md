# Diet K384 · context, throughput and vision

29 December 2026 · [Build and launch](../profiles/nano-diet-vulkan.md) ·
[Measurements](nano-diet-vulkan.csv)

Four 512K slots left 22.3 GiB available after text startup. With the
projector loaded, a separate start left 18.4 GiB. The largest text layout
initialized four 1,048,576-token slots. No run filled them.

## Text layouts

One run per layout, without the projector. K and M denote powers of two.
GTT is the driver's used counter at readiness. Available memory is Linux
`MemAvailable`. Both refer to the same physical memory.

| Slots × limit | GTT GiB | Available GiB | Prompt tokens | Input tok/s | Single decode tok/s | Batch output tokens | Batch tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 × 512K | 30.93 | 29.0 | 65,502 | 575 | 48.1 | 113 | 42.6 |
| 2 × 512K | 33.09 | 26.8 | 65,371 | 554 | 47.5 | 311 | 48.9 |
| 4 × 256K | 32.09 | 27.8 | 65,542 | 549 | 48.5 | 468 | 65.1 |
| 4 × 384K | 34.96 | 24.9 | 65,354 | 570 | 47.4 | 583 | 68.8 |
| 4 × 512K | 37.62 | 22.3 | 65,596 | 549 | 46.6 | 525 | 63.2 |
| 4 × 1M | 48.24 | 11.3 | 65,466 | 552 | 47.9 | 680 | 53.9 |

Each row combines **three different requests or groups**.

1. **Long input.** Prompt tokens divided by non-streaming request time,
   including one output token. The server evaluated all but at most one
   input token. Elapsed time ranged from 114.003 to 119.382 s.
2. **Single decode.** A fresh short request. Completion tokens divided
   by time from first non-empty stream event to end. This includes the
   first token in the count. Output length varied from 58 to 256.
3. **Batch.** One short request per slot, launched together. Total
   completion tokens divided by time from starting the workers until
   all returned, including prefill and the tail after shorter jobs ended.
   The one-slot batch is a separate trial. These rates differ from the
   [Crucible overlap estimates](nano-crucible-concurrency.md#warm-decode).

At 4 × 512K the four outputs contained 185, 115, 137 and 88 tokens.
The sum of their individual rates was 95.0 tok/s. The batch delivered
**63.2 tok/s** across its full elapsed time. CSV batch seconds were
rounded to tenths after computing rates. Output lengths and sampling
varied, so the table cannot establish an optimal slot size.

## Repeat the workload

Run the layouts in table order with a fresh process per row. Use
`/v1/chat/completions` and set `reasoning_effort` to `off` on each request.
The synthetic input generator used Python's standard library.

```python
import random

rng = random.Random(1337)
words = ("lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor "
         "incididunt ut labore et dolore magna aliqua enim ad minim veniam quis nostrud "
         "exercitation ullamco laboris nisi aliquip ex ea commodo consequat").split()

def prompt(n):
    return " ".join(rng.choice(words) for _ in range(n)) + "\n\nAnswer briefly: ok?"
```

Keep the generator across rows. Send 30 words to warm up, then 11,000
to measure tokens per word. The latter produced 11,649–11,675 evaluated
tokens despite the old “16K” label. Generate `int(65536 / (prompt_tokens / 11000))`
words and repeat the exact same string immediately. Use `max_tokens=1`
and no streaming for these four calls. Then stream a 40-word request,
followed by simultaneous requests of `40 + 17 * i` words for zero-based
slot index `i`. Request usage with `stream_options.include_usage=true`
and cap each output at 256. The input seed does not fix thread order
or model sampling.

All six exact repeats re-evaluated four prompt tokens each and completed
in 96–109 ms. At 4 × 512K the request fell from 119.382 to 0.102 s.
This checks immediate reuse within a running server. Cross-slot sharing
was disabled. Persistence across restarts was not tested.

## Vision smoke test

Four 512K slots, BF16 projector, server and request reasoning off. The
server loaded in 16 s. GTT rose from 41.36 GiB at readiness to 41.58 GiB
after the call. Available RAM went from 18.4 to 18.0 GiB. The **3.74 GiB**
startup difference versus text is a comparison of two starts, not a
measurement of the encoder alone.

Send the [test JPEG](https://huggingface.co/JackAgentLead/NemoChonk-Diet-95B-A7B-K384-GGUF/blob/bf7de48fd81b675c9a27ad6face767cd93fc871f/nemochonk_diet_mascot.jpg)
as an inline JPEG data URL in an `image_url` part, followed by a text
part asking for a two-sentence description in German. Keep the default
image cap of 2,116 tokens and `max_tokens=120`.

The request took 10.0 s for 1,342 prompt tokens and 120 output tokens.
The check accepted non-empty content or reasoning. Output reached the
cap. Image recognition, answer completeness and multiple simultaneous
images remain unverified.

To repeat the check, save the linked JPEG as `nemochonk_diet_mascot.jpg`.
With the vision profile running, use a second shell on the inference host.
This example prints the usage and the same non-empty check. Inspect the
answer against the image before drawing any quality conclusion.

```python
import base64
import hashlib
import json
import urllib.request
from pathlib import Path

image = Path("nemochonk_diet_mascot.jpg").read_bytes()
assert hashlib.sha256(image).hexdigest() == "3116b2fcfb238fce0c5e8b206b3a2995352ae121de21eee3eb5ddfa1c873ffd8"
url = "data:image/jpeg;base64," + base64.b64encode(image).decode()
parts = [
    {"type": "image_url", "image_url": {"url": url}},
    {"type": "text", "text": "Beschreibe in zwei Saetzen, was auf dem Bild zu sehen ist."},
]
body = {"model": "nemochonk-nano-95b-a7b-preview", "max_tokens": 120,
        "reasoning_effort": "off", "messages": [{"role": "user", "content": parts}]}
request = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=300) as response:
    result = json.load(response)
message = result["choices"][0]["message"]
text = message.get("content") or message.get("reasoning_content") or ""
print(result["usage"], bool(text.strip()))
print(message.get("content"))
```

## Observed slot occupancy

In subsequent use with vision enabled, the largest observed slot at
release held 126,968 tokens including generated output. Just 717 prompt
tokens were evaluated on that turn. The remaining context included
earlier work. Simultaneous full-slot use remains untested.

## Limits

An earlier run reported 69,769 input tok/s without a trustworthy cold
start. It is excluded. The table uses the later six runs with matched
server timings and completion counts. Startup swap usage ranged from
1.38 to 1.74 GiB. Snapshots cannot establish swap traffic or peak memory.
