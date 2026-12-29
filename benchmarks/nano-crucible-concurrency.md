# Four streams on a shared KV pool

28 December 2026 · [Crucible 0.62.0](../profiles/nano-crucible-062.md) ·
[Requests](nano-crucible-requests.csv) · [Pool snapshots](nano-crucible-pool.csv)

Four streams could each address 393,216 positions. Adding those limits
gives 1,572,864 logical positions. The observed pool had eight segments
of 65,536 positions, or **524,288 allocated**. Its startup limit of nine
segments would allow 589,824. All eight snapshots showed eight segments,
yet the cumulative counters recorded **three expansions and three
shrinks**. Looking only at the sampled pool size misses all six changes.

## Growing conversations

Use the [numbered rows](nano-crucible-replay.md#repeat-the-test) and four
histories with salts 75319, 65537, 42413 and 99991. Start with 20,000,
17,000, 12,000 and 9,000 rows. Append 8,000, 6,000, 8,000 and 5,000
respectively. After two rounds of alternating lookups submit all four
together.

| Session | Prompt | Cached | Fresh | Engine TTFT (s) |
| --- | ---: | ---: | ---: | ---: |
| A | 196,454 | 140,032 | 56,422 | 64.98 |
| B | 162,160 | 13 | 162,147 | 201.93 |
| C | 140,509 | 84,136 | 56,373 | 30.73 |
| D | 98,560 | 13 | 98,547 | 115.76 |

The requests summed to **597,683 prompt tokens**. All four lookups
passed. These were concurrent submissions with staggered prefills.
Each engine record reported `decoders_per_pass = 1.0`. The four long
requests show queueing and reuse, without evidence of four-way decode.
The sum includes previously seen tokens and does not measure simultaneous
residency. The snapshot after this batch reported 162,752 active,
328,384 cached and 33,152 free positions.

Append another 4,000 rows to A, wait 60 seconds, then resume A through D
in order. Later requests see a pool already changed by earlier ones.

| Session | Prompt | Fresh | Engine TTFT (s) | Client first data (s) |
| --- | ---: | ---: | ---: | ---: |
| A | 224,737 | 15 | 0.109 | 0.78 |
| B | 162,777 | 15 | 0.099 | 2.64 |
| C | 140,641 | 140,628 | 72.128 | 72.83 |
| D | 98,684 | 98,671 | 49.451 | 50.53 |

Cold page evictions had already reached 13,740 before the pause and
remained there immediately afterwards. The end snapshot showed 17,085
cold evictions, 215 pressure-shrink page evictions and zero idle-shrink
evictions. These are cumulative counters. They cannot identify the
eviction responsible for a particular miss. At the end 524,224 positions
were cached, 64 free and none active.

In a separate run two 119K histories each needed only 15 fresh tokens
after five minutes idle. Both histories were created **after** restarting
the server. This did not test persistence across a restart.

## Warm decode

A separate workload asked for a long technical essay about operating
systems and schedulers. Each request used a 55-token prompt, temperature
1.0, streaming with usage and a 6,144-token output limit.

| Clients | Estimated overlap (s) | Combined tok/s in overlap | Per client tok/s |
| ---: | ---: | ---: | ---: |
| 1 | 80.10 | 75.9 | 75.9 |
| 2 | 105.80 | 112.5 | 55.5–57.0 |
| 3 | 126.98 | 137.2 | 44.7–46.4 |
| 4 | 152.18 | 154.5 | 37.4–40.0 |

The client measured elapsed times from each worker's own start. It took
the latest first data and earliest end, then estimated each worker's
tokens in that interval as total output times its fraction of non-empty
stream events inside the interval. Summing those estimates and dividing
by interval length gives the combined rate. Worker start offsets, 64 KiB
buffering and variable event sizes limit precision.

These are **overlap estimates**. They exclude startup and trailing work.
Do not compare them directly with [Diet batch rates](nano-diet-vulkan.md)
or infer sustained throughput at 384K. The four-way rerun produced 24,511
tokens in total. Its four engine records reported 3.9275–4.0000
decoders per pass, confirming substantial overlap on this short input.
A matching full-batch wall time was not retained.

## Interrupted run

The first four-way trial ended in a host OOM with incomplete usage.
The table uses the successful four-way rerun after reboot. The first
three rows predate that reboot and the [change in available memory](../system.md#crucible-admission).

Swap was exhausted. A large temporary archive was growing on a RAM-backed
filesystem. Kernel accounting showed about 54.9 GiB of active GPU memory.
A later driver counter initially suggested a second large GPU allocation.
Process and kernel records did not support that explanation. Monitor
host memory, tmpfs and swap alongside GPU counters during long runs.
