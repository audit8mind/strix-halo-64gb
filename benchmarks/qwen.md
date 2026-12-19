# Qwen measurements

## Drafter replay, 7 December 2026

Gufo 0.40.0, revision `37f2000`, base Unsloth UD-Q4_K_XL at `85a5118`, IQ4_NL
second shard. One Pi request with 60,889 input tokens and 15 tools, high effort,
1,024 output cap. Three greedy/sampled pairs per arm, batch width one.
The first arm used the built-in block 40. The second mapped the external Q5_K file.
The third restored the first configuration. Process maps confirmed the change.

| Arm | First greedy fresh / reused | Fresh tok/s | Client TTFT | Warm greedy tok/s | Warm sampled tok/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Built-in | 60,889 / 0 | 2,455.7 | 24.85 s | 88.4, 88.8 | 84.3, 84.7 |
| External | 60,889 / 0 | 2,650.8 | 23.01 s | 117.2, 117.7 | 109.1, 110.0 |
| Built-in again | 5 / 60,884 | 33.4 | 0.51 s | 86.9, 94.8 | 86.8, 86.7 |

Warm columns show repeats two and three with the entire prompt reused. Greedy text
changed after disk restore. Sampled outputs differed in length across arms.
A later Q8_0 run is listed separately as `qwen-e8` in [observations.json](observations.json).

### Repeat the comparison with a public input

```sh
python3 scripts/assets.py fetch replay "$LAB"
python3 scripts/serve.py old "$LAB" --pull
python3 scripts/serve.py old "$LAB" --run
# Second terminal
python3 benchmarks/qwen.py replay --rows 3600
```

Stop the foreground server between arms. Repeat with `new`, then `old` again.
Keep the old cache for the final start. The client uses a synthetic ledger and 15 tool
definitions. It alternates temperature 0 and temperature 1 with top-p 0.95, top-k 20,
seed 1234 for sampling. Record the actual prompt size. The original Pi conversation is private.

## Disk contention, 14 December 2026

Each row spans about 120 seconds. Rates are medians per completed chat request.
I/O stall is the change in Gufo cgroup full I/O pressure divided by elapsed time.
Await covers the entire device.

| Table and workload | Width | Requests | Median input | Reused¹ | Decode tok/s | Stall | Read / write await, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BF16, real | 3 | 22 | 23,387 | 83.5% | 36.4 | 17.68% | 11.20 / 67.48 |
| Q8_0, synthetic | 3 | 38 | 25,531 | 89.2% | 42.3 | 2.47% | 1.04 / 0.90 |
| Q8_0, synthetic | 4 | 40 | 21,802 | 89.1% | 32.05 | 8.78% | 3.89 / 5.32 |
| Q8_0, synthetic, full cache | 4 | 20 | 12,253 | 62.1% | 34.45 | 2.72% | 2.66 / 20.00 |

¹ Total reused tokens divided by total input tokens. The BF16 window had 734 read and
437 write IOPS, median fresh prefill 2,747.9 tok/s and TTFT 1.52 s. The cache published
52 checkpoints and evicted 44. Gufo wrote 753 GB over the preceding 13.5 hours.
That extrapolates to about 1.3 TB per day at the same load. A separate four-slot screenshot reported 57.5 tok/s
combined and 63.7% stall. Its averaging window is unknown.

On 15–16 December, 943 completed requests had batch widths one (808) or two (135).
There was one disconnect. The real workload gives no four-way comparison.
An earlier scheduling test on 0.40.0 also showed why rates drop during a fresh prefill.
A 100K arrival took about 46 s to first token while two existing streams ran at
6–10 tok/s each. Record prefill overlap as well as storage pressure.

### Repeat a storage test

Use [the Swift profile](../profiles/qwen4.md) and [sample the host](../system.md).
For BF16 substitute `bf16` for `swift` in the fetch and run commands.
The downloader copies the original standalone table and updates three GGUF fields on
the copy. `split.no` changes from 0 to 1, `split.count` from 1 to 2 and
`split.tensors.count` from 882 to 912. Both hashes are pinned.

```sh
python3 benchmarks/qwen.py parallel --clients 4 --turns 4 --seed 64
```

The client starts each turn together and keeps a separate history per client.
`wall_output_tps` divides all outputs of a turn by the interval from the first send
to the last response. It includes prefill and queuing. Check actual batch widths in
the server log. Repeat with the same seed on the other table and comparable cache
occupancy. These synthetic chats differ from the historical tasks.
