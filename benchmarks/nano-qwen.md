# Nano and a Qwen worker on separate machines

27 December 2026 · Delegation, independent checks and interactive use

- Coordinator on 64 GB Strix Halo — [Nano IQ3_S](nano-strata.md),
  Strata 0.2.44, DMTP-5, one 262,144-token sequence, High.
- Worker on a second computer — Qwen4-35B-A3B UD-Q3_K_XL,
  PolyStrata 0.2.20-poly.17, CUDA, DFlash 2, Q8_0 KV,
  one 196,608-token context, Low.

The user requested the initial delegation in each trial. Nano decided
when to send work back and what to check next. In one audit it requested
two revisions and accepted the third submission without another user turn.
We did not test whether Nano would choose a worker unprompted.

The worker used separate hardware. Nano still had one active sequence.

## First two jobs

Each job recorded one return. Nano resumed after receiving the result.

| Job | Worker s | Total s | Nano out | Qwen out | Worker calls | Overlap samples |
|---|---:|---:|---:|---:|---:|---:|
| Summary audit | 644.4 | 727.3 | 5,892 | 24,876 | 14 | 44 |
| Small function | 72.8 | 133.0 | 3,959 | 2,552 | 7 | 25 |

Total time runs from launch to client close and includes worker time.
The host sampler checked roughly every 0.7 s. Overlap counts first-turn
samples with Nano generating and Qwen processing, including prefill.
The Strix host recorded no increase in swap-out between the first and
last sample of either job.

**Summary audit.** The worker implemented a check of a derived summary.
The coordinator verified the discrepancy against the two source records.
The faster decode (59.7 vs 56.2 tok/s) also had the later visible answer
(5.0713 vs 4.8431 s). The summary assigned it to the other record.
The difference was 228.2 ms. Different inputs and completion lengths
preclude a causal comparison.

The worker's rolling endpoint retained 12 calls and 16,185 output tokens.
The full engine record counted 14 and 24,876. Using the rolling window
would miss **8,691 tokens**. Keep model totals separate.

**Small function.** The worker implemented the ordering check without
seeing the acceptance cases. The function passed all 617 pairs of strict
rankings for one through four entries. Ties were outside the test.
This job also used a 1,024-token worker reasoning budget per request.
The task changed and the budget was never forced to close a response.
The elapsed times cannot measure the effect of that budget.

## When the worker's tests passed

In a separate single-file task Qwen passed all 20 of its tests.
Its largest test integer was `10**30`. A case supplied to Nano but
withheld from the worker used `10**400`. A floating-point finiteness
check raised `OverflowError` while converting the integer. Nano recovered
from a malformed tool call, reproduced the fault and rejected the result.
An independent enumeration found 575 failures in 2,955 cases, all from
the same conversion. The worker ran at High in this trial.

Withholding the example was an instruction to the coordinator. The two
agents shared filesystem access. This tests verification of a supplied
edge case. Discovery of that case by Nano remains untested.

## One user turn, three submissions

The task was to reconcile client measurements with an HTTP metrics capture.
Nano set the checks and sent one implementation job at a time. It used
27,587 output tokens over 23 responses in 27 min 26 s.

| Qwen submission | Worker s | Calls observed | API output | Worker tests passed |
|---|---:|---:|---:|---:|
| Initial | 317.2 | 15 | 13,446 | 8 |
| First revision | 343.0 | 19 | 17,540 | 12 |
| Second revision | 503.0 | 32 | 24,816 | 14 |

The 66 calls and 55,802 output tokens come from rolling metrics within
the three job windows. Other clients could affect attribution. The data
cannot establish complete coverage.

1. Unmatched rows lost client fields. A changed prompt count still matched.
2. A contested server record went to the first client row. Four requests
   appeared in both timing and anomaly counts.
3. Both contenders were marked ambiguous in either order. All 21 original
   client rows survived. The 19 matched server IDs were unique.

**What the independent check established.** We matched by profile and
start time within 100 ms, then checked prompt and output counts, finish
reason and ID uniqueness. Of 21 completed requests, 14 agreed within
50 ms, one differed by 54 ms, four had multiple engine segments and two
had no HTTP sample. These categories are disjoint.

The original engine logs, unavailable to the agents, contained 25 segments.
The collector stopped at the first segment. Summing both segments for
each of the four affected requests reconciled generated tokens and draft
counts with HTTP. API output tokens are a separate counter.

The two unmatched clients stopped normally with 25 and 23 output tokens.
The logs confirm generation. Answer text was unavailable for inspection.
A final poll missed during shutdown is plausible. Per-poll evidence is
missing.

**Limits of acceptance.** The accepted version silently truncated a
fractional count from 109.5 to 109. A null server record or an array in
place of a client object crashed it. These synthetic cases were absent
from the capture. Acceptance covered this dataset only.

## Side questions while Qwen worked

Two separate interactive audits used one worker each. All side messages
arrived between Nano turns and received a reply before the worker finished.
Each result was delivered once. Nano resumed without a reminder.

| Run | Worker s | Side replies in order, s | Resume delay ms | Final turn s |
|---|---:|---|---:|---:|
| First | 162.043 | 5.6, 29.1, 6.2 | 64 | 71.7 |
| Second | 143.032 | 5.3, 20.4, 6.8, 30.6 | 64 | 74.5 |

First-run reply times start at message submission. The second run uses
turn start. Both end when the coordinator is ready again, including tool
time. Resume delay runs from worker completion to the next parent turn
on the same clock. The final turn includes verification and the answer.
The first run recorded 58 paired generating samples in sequential host
polls. These are snapshots, with no synchronized hardware trace.

In both runs Nano initially ranked 56.2 tok/s above 59.7 and corrected
itself after a follow-up. The audit replies still described two answers
as lost. The evidence establishes two missing HTTP samples. In a separate
check of the first interactive implementation, all 13 supplied tests passed
but a duplicated client row produced 20 matches against 19 server IDs.
This was a different implementation from the three-submission audit.

Delivery during another answer, interruption of a blocking tool call
and recovery after a worker restart remain untested.

## Direct paired requests

We also sent the same two cases to both endpoints, then repeated them.
One receiver recorded non-empty stream deltas from both models in
21, 53, 30 and 38 shared 100 ms windows respectively. The windows
include reasoning and measure arrival at the client. GPU timing was
not captured.

Nano returned correct strict JSON in 4/4 cases. Qwen passed 0/4 under
that contract. Both repeated Qwen answers contained the correct fields
inside Markdown fences. The first pair retained insufficient evidence
to classify their failure further. In a separate JSON-object mode check
both Qwen outputs parsed and one assigned the higher rate incorrectly.

Validate the fields against source data as well as parsing the response.
Unrelated concurrent clients were outside the test.
