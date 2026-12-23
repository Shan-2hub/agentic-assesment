import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import agent_files
import agent_ops
import runtime


class SharedRuntimeTests(unittest.TestCase):
    def test_allows_one_identical_retry_then_blocks_a_third_call(self):
        actions = [
            {"action": "check", "args": {"value": 1}},
            {"action": "check", "args": {"value": 1}},
            {"action": "check", "args": {"value": 1}},
            {"action": "final", "answer": "done"},
        ]

        class FakeCompletions:
            def create(self, **kwargs):
                decision = actions.pop(0)
                message = SimpleNamespace(content=json.dumps(decision))
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=message)],
                    usage=SimpleNamespace(total_tokens=1),
                )

        fake_client = SimpleNamespace(
            chat=SimpleNamespace(completions=FakeCompletions())
        )
        calls = []
        agent = runtime.Agent(
            {"check": {"fn": lambda value: calls.append(value) or "checked"}},
            "Test retry behavior.",
        )

        with patch.object(runtime, "OpenAI", return_value=fake_client), patch.dict(
            os.environ, {"OPENAI_API_KEY": "test-key"}
        ):
            result = agent.run("Check once and retry once.")

        self.assertTrue(result["ok"])
        self.assertEqual(calls, [1, 1])
        self.assertIn("looping guard", result["trace"][2]["observation"])


class ToolSafetyTests(unittest.TestCase):
    def test_file_tool_accepts_array_and_dry_run_does_not_move_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "inbox"
            root.mkdir()
            (root / "invoice.txt").write_text("invoice", encoding="utf-8")
            with patch.object(agent_files, "ROOT", root), patch.object(
                agent_files, "DRY_RUN", True
            ):
                previous = Path.cwd()
                try:
                    os.chdir(temp_dir)
                    result = agent_files.apply_triage(
                        [{"name": "invoice.txt", "category": "invoice"}]
                    )
                finally:
                    os.chdir(previous)

            self.assertIn("manifest.csv written (1 rows)", result)
            self.assertTrue((root / "invoice.txt").is_file())

    def test_http_tool_rejects_non_allowlisted_host_before_request(self):
        with patch.object(agent_ops.requests, "get") as get:
            result = agent_ops.http_get("https://example.com/")
        self.assertIn("denied", result)
        get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
