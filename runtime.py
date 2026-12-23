"""Shared tool-using agent runtime. Domain logic belongs in each agent's tool registry."""
from __future__ import annotations
import json, os, time
from dataclasses import dataclass, field
from typing import Any, Callable

try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=__import__('pathlib').Path(__file__).resolve().parent / '.env', override=False)
except ImportError:
    pass

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

@dataclass
class Agent:
    tools: dict
    system_prompt: str
    max_steps: int = 12
    model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    trace: list = field(default_factory=list)
    require_observation: bool = True

    def _system(self) -> str:
        listing = "\n".join(
            f"- {name}({', '.join(spec.get('args', []))}): {spec.get('desc', '')}"
            for name, spec in self.tools.items()
        )
        return (
            f"{self.system_prompt}\nAvailable tools:\n{listing}\n"
            'Return ONLY a JSON object: {"thought":"","action":"TOOL_NAME or final",'
            '"args":{},"answer":""}. Use exact tool names and pass args as a JSON object '
            "with the required argument names. "
            "Do not claim an action succeeded unless its observation confirms it."
        )

    def run(self, goal: str) -> dict:
        if OpenAI is None:
            raise RuntimeError("Install dependencies: pip install -r requirements.txt")
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is missing. Copy .env.example to .env and set your key.")
        client = OpenAI()
        messages = [{"role": "system", "content": self._system()},
                    {"role": "user", "content": goal}]
        started = time.time()
        self.trace = []
        total_tokens = 0
        call_counts = {}
        for step in range(1, self.max_steps + 1):
            response = client.chat.completions.create(
                model=self.model, temperature=0,
                response_format={"type": "json_object"}, messages=messages
            )
            raw = response.choices[0].message.content or "{}"
            usage = getattr(response, "usage", None)
            if usage:
                total_tokens += int(getattr(usage, "total_tokens", 0) or 0)
            try:
                decision = json.loads(raw)
            except json.JSONDecodeError:
                decision = {"action": "invalid_json", "args": {}, "answer": ""}
            if not isinstance(decision, dict):
                decision = {"action": "invalid_response", "args": {}, "answer": ""}
            action = decision.get("action", "")
            entry = {"step": step, "goal": goal, **decision}
            if action == "final":
                if self.require_observation and not any(x.get("observation_source") == "environment" for x in self.trace):
                    entry["observation"] = "Rejected: at least one tool observation is required before final."
                    entry["observation_source"] = "guardrail"
                    self.trace.append(entry)
                    messages += [{"role": "assistant", "content": raw},
                                 {"role": "user", "content": entry["observation"]}]
                    continue
                self.trace.append(entry)
                return {"ok": True, "answer": decision.get("answer", ""),
                        "steps": step, "secs": round(time.time()-started, 3),
                        "tokens": total_tokens, "trace": self.trace}
            spec = self.tools.get(action)
            if spec is None:
                obs = f"unknown tool {action!r}; choose from {list(self.tools)}"
            else:
                args = decision.get("args") or {}
                if not isinstance(args, dict):
                    obs = f"tool argument error: args must be a JSON object with keys {spec.get('args', [])}"
                else:
                    signature = (action, json.dumps(args, sort_keys=True, default=str))
                    attempts = call_counts.get(signature, 0)
                    if attempts >= 2:
                        obs = "looping guard: identical tool call already attempted twice; choose a different action."
                    else:
                        call_counts[signature] = attempts + 1
                        try:
                            obs = spec["fn"](**args)
                        except TypeError as exc:
                            obs = f"tool argument error: {exc}"
                        except Exception as exc:
                            obs = f"tool error: {type(exc).__name__}: {exc}"
            entry["observation"] = str(obs)[:2000]
            entry["observation_source"] = "environment"
            self.trace.append(entry)
            messages += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": f"Observation: {obs}\nRemember the goal: {goal}"}]
        return {"ok": False, "answer": "step limit reached", "steps": self.max_steps,
                "secs": round(time.time()-started, 3), "tokens": total_tokens, "trace": self.trace}
