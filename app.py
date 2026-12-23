from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
app = FastAPI(title="Agentic Assessment Demo")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

class RunRequest(BaseModel):
    mode: str = "dry-run"

def run_script(script, *args, timeout=180):
    p = subprocess.run(
        [sys.executable, str(ROOT / script), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return {
        "returncode": p.returncode,
        "stdout": p.stdout[-12000:],
        "stderr": p.stderr[-4000:],
        "success": p.returncode == 0,
    }

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/health")
def health():
    return {"status": "ok", "application": "Topic 3 Agentic Assessment Demo"}

@app.post("/api/file-triage")
def file_triage(req: RunRequest):
    mode = "--live" if req.mode == "live" else "--dry-run"
    return run_script("agent_files.py", mode)

@app.post("/api/operations")
def operations():
    return run_script("agent_ops.py")

@app.post("/api/blocked-host")
def blocked_host():
    return run_script("agent_ops.py", "--blocked-test")

@app.post("/api/data-analysis")
def data_analysis():
    return run_script("agent_data.py")

@app.get("/api/evidence")
def evidence():
    names = ["manifest.csv", "status_report.md", "findings.md", "benchmark_summary.md"]
    result = {}
    for name in names:
        path = ROOT / name
        result[name] = path.read_text(encoding="utf-8", errors="replace") if path.exists() else "Not generated yet."
    return result
