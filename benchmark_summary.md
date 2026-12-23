# Benchmark summary

Measured results from 30 actual executions. A task counts as successful only when its required tool calls and outputs are evidenced in the trace. See `benchmark_results.csv` and per-run traces.

| Agent | Successes / 10 | Avg steps | Avg seconds | Avg tokens |
|---|---:|---:|---:|---:|
| file_triage | 0/10 | 2.10 | 3.17 | 477.6 |
| operations | 10/10 | 6.00 | 24.60 | 3159.6 |
| data_analysis | 10/10 | 6.00 | 13.13 | 3895.8 |

## Verified success-rate comparison

| Agent | Baseline | After fixes | Change |
|---|---:|---:|---:|
| file_triage | 10/10 | 0/10 | -10 runs |
| operations | 0/10 | 10/10 | +10 runs |
| data_analysis | 10/10 | 10/10 | +0 runs |

**Overall:** 20/30 (66.7%) to 20/30 (66.7%); change +0/30 runs.
