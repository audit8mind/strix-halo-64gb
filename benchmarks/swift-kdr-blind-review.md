# Swift · KDR blind review

23 December 2026, 19:27–19:43 CET · HALO01 Swift Q4_K_XL, xHigh.
One isolated Pi session on a 40-file snapshot. No disclosed defect list,
scoring hints or mid-run feedback. No changes were merged.

## Run data

44 matched Pi requests, all HTTP 200, batch width one, matched to Gufo
logs by ordered prompt and output counts.

| Measure | Value |
| --- | ---: |
| Elapsed | 930.27 s |
| Fresh input | 56,958 tokens |
| Cached input | 3,922,366 tokens |
| Generated | 87,015 tokens, including 66,356 reasoning tokens |
| Weighted fresh prefill | 2,290 tok/s |
| Decode | 98.1 tok/s |
| Median first token | 217.6 ms |
| Tool results | 61, one flagged error |

Rates are weighted as `sum(tokens) / sum(tokens / rate)`.

## Review outcome

The run fixed the tested paths for a retry that bypassed a failed step
and a drift detector returning an empty list. Future evidence and claim
eligibility stayed open: future, expired and proposed claims all
returned valid, and future observations could enter the current
snapshot. A present review key with a null value still bypassed review
validation.

Validation trees: original 37 of 42 tests passed, revised 42 of 42.
Rebuilt revised results passed 47 of 47 scenario checks. This does not
prove coverage of the outstanding controls.

This is a workload measurement for Swift at xHigh effort. It is not a
comparison against Glimmer or Nano, and the review material stays
private.
