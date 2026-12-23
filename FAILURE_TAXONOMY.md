# Failure Taxonomy, Fixes and Benchmark Improvement

## 1. Verified baseline from retained pre-fix traces

Reviewing the retained traces shows that the old benchmark counted a model's final response as success even when a required operation failed. Strictly checking task completion, 20 of the 30 retained runs succeeded: file triage recovered from tool misuse in all ten runs, operations failed to retry in all ten runs, and data analysis completed all ten.

| Agent | Before fix | Observed failure |
|---|---:|---|
| File Triage | 10/10 | 10 recovered argument-format errors |
| Operations | 0/10 | 10 retries blocked by the duplicate-call guard |
| Data Analysis | 10/10 | No task failures |
| Total | 20/30 | 10 incomplete operations tasks |

## 2. Failure classification

| Failure class | Observed count | Evidence / remediation |
|---|---:|---|
| Tool misuse | 10 | File agent received a JSON array, but its tool only accepted a JSON string; changed the tool to accept either representation. |
| Looping guard / blocked retry | 10 | Operations retried the same endpoint, but the runtime rejected the duplicate; allow one retry and block a third identical call. |
| Goal drift | 0 | No evidence in the retained traces. |
| Hallucinated tool | 0 | No evidence in the retained traces. |
| Premature final | 0 | Runtime requires an environment observation before final. |

## 3. Fixes implemented

File triage now accepts structured JSON arrays directly, validates every filename and category, and preserves path restrictions and dry-run safety. The shared runtime allows one exact repeated tool call for a retry while blocking a third. The benchmark now verifies required tool calls and successful artifact writes instead of relying only on the agent's `ok` flag.

## 4. Before-and-after benchmark

The retained traces are the baseline. Run `python bench.py` after applying the fixes to generate a fresh, measured 30-run comparison in `benchmark_results.csv`, `benchmark_summary.md`, and `traces/`. The benchmark marks incomplete tasks as failures and records actual steps, elapsed time, and API-reported tokens.

| Metric | Verified baseline | After-fix run |
|---|---:|---:|
| File Triage | 10/10 | See generated benchmark summary |
| Operations | 0/10 | See generated benchmark summary |
| Data Analysis | 10/10 | See generated benchmark summary |
| Total successes | 20/30 | See generated benchmark summary |
| Overall success rate | 66.7% | See generated benchmark summary |

## 5. Conclusion

The old summary overstated success because it did not validate task requirements. The fixes address both trace-proven defects; the new harness produces the post-fix measurements without pre-filling or assuming an improvement.
