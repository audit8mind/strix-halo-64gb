# Swift Qwen4-35B-A3B

The [operating reference on 21–22 December](../benchmarks/swift-solo.md)
used Gufo 0.44.0 with three sessions sharing 524,288 positions.
The commands below reproduce the earlier four- and two-slot configurations.

[Set up the host](../system.md). Use the stock Gufo 0.42.0 image at `4c07096`.
The original service name included `q4km` for client compatibility. The actual first shard is Q4_K_XL.

```sh
python3 scripts/assets.py fetch swift "$LAB"
python3 scripts/serve.py swift "$LAB" --pull
python3 scripts/serve.py swift "$LAB" --run 2>&1 | tee "$LAB/start.log"
```

In a second terminal after startup, check the model and the state allocation.

```sh
curl -fsS http://127.0.0.1:18194/v1/models
python3 scripts/check_sessions.py < "$LAB/start.log"
python3 benchmarks/qwen.py parallel --clients 4 --turns 4
```

| File | Source |
| --- | --- |
| Shard 1 | [Swift Q4_K_XL](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/tree/660ec6cb76afef682697c24d03c331ee2d9c0d05/Q4_K_XL), part 1 |
| Shard 2 | [Unsloth UD-Q6_K](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c/UD-Q6_K), part 2, Q8_0 n-gram table |
| Drafter | [Unsloth Q5_K](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/400b9113d44de8dfb8541a690aebbeaf8f597d3b/MTP), passed with `--mtp-model` |
| Vision | Unsloth `mmproj-BF16.gguf` at `85a5118` |

The downloader saves part 2 under the matching Swift split name. Downloading both files
from Swift's Q4_K_XL folder gives a different second shard. Its SHA-256 starts with
`419b9385`. The Q8_0 file used here starts with `537fac73`. No GGUF edits are needed for Q8_0.

## Capacity

| Profile | Sessions × context | State reserved | GPU used at load | Recorded start |
| --- | ---: | ---: | ---: | --- |
| `swift` | 4 × 262,144 | 14,405 MiB | 35,760 MiB | 14 Dec |
| `swift384` | 2 × 393,216 | 17,468 MiB | 34,822 MiB | 16 Dec |

For two longer chats substitute `swift384` in the start command. Both use MTP, eight pending
requests, 8 GiB of RAM cache and a 64 GiB disk cache. Reserved and mapped memory overlap.
The four-slot startup logged 15,105,005,812 shared state bytes, enough for **three**
full contexts. Four simultaneous clients can use less than their individual limits.

The checker expects one `event=sessions_share_state` line from one four-slot start.
Journal captures can contain the same line twice from Podman and conmon.
Select one producer and one start before running it. A missing event is inconclusive.

## Under load

On 14 December, reads from the 38.1 GiB BF16 table queued behind checkpoint writes on
the same NVMe. Only 4.6% of the table was resident at the start of the measured window.
We switched to the 20.3 GiB Q8_0 table. The next real workload only reached batch
widths one and two. The [storage results and drafter replay](../benchmarks/qwen.md)
separate those runs from the synthetic four-client test.

The 117 tok/s result belongs to the older base Qwen model with a different engine,
one stream and a fully cached prompt.
