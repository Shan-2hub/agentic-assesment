"""Run each agent 10 times and record measured results. Requires OPENAI_API_KEY."""
import json, csv, time, pathlib, subprocess, sys, os
from runtime import Agent
from agent_files import TOOLS as FILE_TOOLS
from agent_ops import TOOLS as OPS_TOOLS
import agent_data

CASES = [
 ("file_triage", FILE_TOOLS,
  "You triage documents. List files, inspect each file's content, classify it as invoice, contract, or other, then move it and write manifest.csv. Never classify without peeking.",
  "Classify every file in inbox and write manifest.csv."),
 ("operations", OPS_TOOLS,
  "Check each endpoint. Retry a failure or non-2xx status once, then write status_report.md.",
  "Check https://httpbin.org/status/200, https://httpbin.org/status/503 and https://api.github.com, retry failures once, and write status_report.md."),
 ("data_analysis", agent_data.TOOLS,
  "First inspect schema. Answer three business questions using only parameterised aggregation tools. Then call write_findings with args as a JSON object containing exactly the key text and the complete markdown string. Example: action=write_findings, args={\"text\":\"## Findings\\n...\"}. Never pass the markdown directly as args or use a different key.",
  "Which regions have highest total sales? Which products have highest average sales? How many orders have sales greater than 20000? Write findings.md.")
]


def task_succeeded(name, result):
    """Check that the required domain work, not just a final model response, completed."""
    trace = result.get("trace", [])
    if not result.get("ok"):
        return False

    calls = [entry for entry in trace if entry.get("observation_source") == "environment"]
    if name == "file_triage":
        return any(
            entry.get("action") == "apply_triage"
            and "manifest.csv written (8 rows)" in entry.get("observation", "")
            for entry in calls
        )

    if name == "operations":
        checks = [entry for entry in calls if entry.get("action") == "http_get"]
        urls = [
            entry.get("args", {}).get("url")
            for entry in checks
            if isinstance(entry.get("args"), dict)
        ]
        retry_url = "https://httpbin.org/status/503"
        report_calls = [entry for entry in calls if entry.get("action") == "write_report"]
        report_args = report_calls[0].get("args", {}) if report_calls else {}
        report_text = report_args.get("text", "") if isinstance(report_args, dict) else ""
        return (
            urls.count("https://httpbin.org/status/200") == 1
            and urls.count(retry_url) == 2
            and urls.count("https://api.github.com") == 1
            and all(entry.get("observation", "").startswith("status=") for entry in checks)
            and len(report_calls) == 1
            and "status_report.md written" in report_calls[0].get("observation", "")
            and retry_url in report_text
            and any(
                phrase in report_text.lower()
                for phrase in ("retry", "second attempt", "both attempts")
            )
        )

    if name == "data_analysis":
        aggregates = [entry for entry in calls if entry.get("action") == "aggregate"]
        filters = [entry for entry in calls if entry.get("action") == "filter_count"]
        schema_index = next(
            (i for i, entry in enumerate(calls) if entry.get("action") == "schema"),
            len(calls),
        )
        first_analysis_index = next(
            (i for i, entry in enumerate(calls)
             if entry.get("action") in {"aggregate", "filter_count"}),
            len(calls),
        )
        findings = [entry for entry in calls if entry.get("action") == "write_findings"]
        finding_args = findings[0].get("args", {}) if findings else {}
        finding_text = finding_args.get("text", "") if isinstance(finding_args, dict) else ""
        aggregate_args = [
            entry.get("args", {}) for entry in aggregates
            if isinstance(entry.get("args"), dict)
        ]
        filter_args = [
            entry.get("args", {}) for entry in filters
            if isinstance(entry.get("args"), dict)
        ]
        return (
            schema_index < first_analysis_index
            and any(a.get("group_by") == "region" and a.get("column") == "sales"
                    and a.get("how", "sum") == "sum" for a in aggregate_args)
            and any(a.get("group_by") == "product" and a.get("column") == "sales"
                    and a.get("how") == "mean" for a in aggregate_args)
            and any(f.get("column") == "sales" and f.get("op") == ">"
                    and float(f.get("value", 0)) == 20000 for f in filter_args)
            and len(findings) == 1
            and "findings.md written" in findings[0].get("observation", "")
            and all(
                question in finding_text.lower()
                for question in ("regions", "products", "orders")
            )
        )

    return False


def main():
    # Fail fast before producing misleading zero-run benchmark files.
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=pathlib.Path(__file__).resolve().parent / ".env")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit(
            "OPENAI_API_KEY is missing. Create .env in this project folder "
            "using .env.example, add your key, then rerun: python bench.py"
        )
    rows=[]
    for name, tools, prompt, goal in CASES:
        for run_no in range(1,11):
            a=Agent(tools,prompt,max_steps=20)
            start=time.time()
            try:
                result=a.run(goal)
                ok=task_succeeded(name, result)
                steps=result["steps"]; secs=result["secs"]; tokens=result.get("tokens",0)
                trace=result["trace"]
            except Exception as e:
                ok=False; steps=0; secs=round(time.time()-start,3); tokens=0
                trace=[{"error":f"{type(e).__name__}: {e}"}]
            pathlib.Path("traces").mkdir(exist_ok=True)
            pathlib.Path(f"traces/bench_{name}_{run_no:02d}.json").write_text(json.dumps(
                {"agent":name,"run":run_no,"ok":ok,"steps":steps,"secs":secs,"tokens":tokens,"trace":trace},indent=2),encoding="utf-8")
            rows.append([name,run_no,ok,steps,secs,tokens])
            print(f"{name} run {run_no}/10: ok={ok} steps={steps} secs={secs} tokens={tokens}")
    with open("benchmark_results.csv","w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["agent","run","success","steps","seconds","tokens"]); w.writerows(rows)
    with open("benchmark_summary.md","w",encoding="utf-8") as f:
        f.write("# Benchmark summary\n\nMeasured results from 30 actual executions. A task counts as successful only when its required tool calls and outputs are evidenced in the trace. See `benchmark_results.csv` and per-run traces.\n\n")
        f.write("| Agent | Successes / 10 | Avg steps | Avg seconds | Avg tokens |\n|---|---:|---:|---:|---:|\n")
        for name, *_ in CASES:
            subset=[r for r in rows if r[0]==name]
            f.write(f"| {name} | {sum(bool(r[2]) for r in subset)}/10 | {sum(r[3] for r in subset)/10:.2f} | {sum(r[4] for r in subset)/10:.2f} | {sum(r[5] for r in subset)/10:.1f} |\n")
        baseline_path=pathlib.Path("benchmark_baseline_results.csv")
        if baseline_path.is_file():
            with baseline_path.open(newline="",encoding="utf-8-sig") as baseline_file:
                baseline_rows=list(csv.DictReader(baseline_file))
            f.write("\n## Verified success-rate comparison\n\n")
            f.write("| Agent | Baseline | After fixes | Change |\n|---|---:|---:|---:|\n")
            for name, *_ in CASES:
                before=sum(r["agent"]==name and r["success"].lower()=="true" for r in baseline_rows)
                after=sum(r[0]==name and bool(r[2]) for r in rows)
                f.write(f"| {name} | {before}/10 | {after}/10 | {after-before:+d} runs |\n")
            before_total=sum(r["success"].lower()=="true" for r in baseline_rows)
            after_total=sum(bool(r[2]) for r in rows)
            f.write(f"\n**Overall:** {before_total}/30 ({before_total/30:.1%}) to {after_total}/30 ({after_total/30:.1%}); change {after_total-before_total:+d}/30 runs.\n")
    print("Wrote benchmark_results.csv and benchmark_summary.md")
if __name__=="__main__": main()
