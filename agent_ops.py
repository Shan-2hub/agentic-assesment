"""Operations agent. HTTP host allowlist is enforced inside the tool."""
import argparse, json, time, urllib.parse, requests, pathlib
from runtime import Agent

ALLOWED = {"httpbin.org", "api.github.com"}
def http_get(url: str) -> str:
    parsed=urllib.parse.urlparse(url)
    host=(parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED or parsed.username or parsed.password:
        return f"denied: URL host/scheme not allowed ({host or 'missing host'})"
    t0=time.time()
    try:
        r=requests.get(url,timeout=8,allow_redirects=False)
        return f"status={r.status_code} ms={int((time.time()-t0)*1000)} bytes={len(r.content)}"
    except requests.RequestException as exc:
        return f"error: {type(exc).__name__}"


def write_report(text: str) -> str:
    pathlib.Path("status_report.md").write_text(text,encoding="utf-8")
    return "status_report.md written"
TOOLS={
 "http_get":{"fn":http_get,"args":["url"],"desc":"GET an HTTPS URL on httpbin.org or api.github.com; returns status, latency, size."},
 "write_report":{"fn":write_report,"args":["text"],"desc":"Write markdown status report."}
}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--blocked-test",action="store_true")
    args=p.parse_args()
    if args.blocked_test:
        print(http_get("https://example.com")); return
    a=Agent(TOOLS,"You are an operations agent. Check each requested endpoint. If a request fails or returns a non-2xx status, call http_get again with the exact same URL exactly once; the runtime permits one retry. Then write a markdown report with endpoint, final status, latency, response bytes, outcome, and retry result.")
    goal=("Check https://httpbin.org/status/200, https://httpbin.org/status/503 and "
          "https://api.github.com, retry failures once, then write status_report.md.")
    result=a.run(goal)
    pathlib.Path("traces/operations.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="trace"},indent=2))
if __name__=="__main__": main()
