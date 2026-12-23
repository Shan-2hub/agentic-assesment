# Shared runtime import graph

```text
agent_files.py  ─┐
agent_ops.py    ─┼──> runtime.py (Agent)
agent_data.py   ─┘
bench.py        ────> runtime.py (Agent)
```

All domains instantiate the same `runtime.Agent`; domain differences are limited to tool registries and prompts.
