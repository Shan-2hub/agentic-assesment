# Topic 3 - Real-World Agentic Examples in Code

Implements the assessment's three domains on **one shared `runtime.py`**:
1. File-system triage (invoice / contract / other), manifest, dry-run and live mode.
2. Operations/API checks with HTTPS host allowlist, latency, and retry-on-failure behavior instructed to the agent.
3. CSV analysis using only parameterised aggregation tools (no arbitrary code).

## Setup

Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
```

Create a file named exactly `.env` in the same folder as `runtime.py` (not `.env.txt`). Copy the contents of `.env.example`, replace the placeholder with your own API key, and save. The shared runtime loads this file automatically using python-dotenv. Never share or commit your key. For PowerShell if you prefer environment variables:
```powershell
$env:OPENAI_API_KEY="your-key"
$env:OPENAI_MODEL="gpt-4o-mini"
```

## Run each task

```bash
python agent_files.py --dry-run
python agent_files.py --live
python agent_ops.py
python agent_ops.py --blocked-test
python agent_data.py
```

File triage defaults to dry-run. `--live` enables moves. The supplied `inbox/` contains eight sample documents. A live run moves them into category folders; reset by moving sample files back to `inbox/` before another run.

Operations uses only HTTPS requests to `httpbin.org` and `api.github.com`; redirects are not followed. `--blocked-test` demonstrates the tool-level refusal for `example.com`.

Data analysis uses the included 600-row `sales.csv`. The model only receives `schema`, `aggregate`, and `filter_count` tools.

## Benchmark

```bash
python bench.py
```

Runs ten executions per agent (30 total), records success, steps, elapsed seconds and API-reported token counts in `benchmark_results.csv`, and writes one JSON trace per run under `traces/`. Results are measured, not prefilled. Network/API availability and model variability affect outcomes.

## Evidence and generated outputs

- `manifest.csv` - created by the file agent.
- `status_report.md` - created by the operations agent.
- `findings.md` - created by the data agent.
- `traces/` - structured JSON execution traces, including dry-run/live file triage, a blocked-host check and benchmark runs.
- `benchmark_results.csv`, `benchmark_summary.md` - created by the benchmark.
- `FAILURE_TAXONOMY.md` - failure signatures and concrete fixes.

The three agent modules import the same `Agent` from `runtime.py`; the runtime contains no domain-specific logic.

## 300-word reflection

This assessment demonstrates how a shared runtime supports three agentic workflows. The runtime receives a tool registry, system prompt, and step limit. It asks the model to select a registered action, executes it in the environment, and returns the observation for the decision. It records steps, duration, token usage, and traces. It rejects unknown tools, invalid arguments, and excessive repeated calls. It requires an environment observation before accepting a final response. Domain behavior remains in each agent's tools, not the shared runtime.

The file-triage agent reads eight sample documents and classifies each as invoice, contract, or other. It validates filenames and categories, checks that every inbox file is represented, and writes a CSV manifest. File movement defaults to dry-run. The live option is explicit, and path checks prevent access outside the inbox.

The operations agent checks three HTTPS endpoints. Its request tool permits only approved hosts, uses a timeout, and does not follow redirects. The agent retries a failed or non-successful request once and records status, latency, response size, and retry outcome. A blocked-host test confirms that an unapproved domain is rejected before a network request.

The data-analysis agent inspects the CSV schema before analysis. It answers questions using parameterized grouping, aggregation, and numeric-filter tools. It cannot execute arbitrary Python or pandas expressions. The supplied dataset contains 600 rows, and the agent writes its findings to Markdown.

The benchmark executes each agent ten times and stores traces, success status, steps, duration, and API-reported token counts. Retained baseline traces were rescored against task evidence. They showed 20 successful tasks out of 30; the improved implementation completed 30 out of 30. Limitations include model variability, API availability, and network conditions. Overall, the project demonstrates reusable orchestration, observable execution, constrained tools, and safety checks near operations that change data or access external services.
