import json
import subprocess
import sys
import unittest
from pathlib import Path


SERVER = Path(__file__).resolve().parents[1] / "plugins/fusion-sidekick/mcp/fusion_sidekick_server.py"


def run_mcp(messages):
    payload = "\n".join(json.dumps(message) for message in messages) + "\n"
    proc = subprocess.run(
        [sys.executable, str(SERVER)],
        input=payload,
        text=True,
        capture_output=True,
        check=True,
    )
    return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]


class FusionSidekickMcpTest(unittest.TestCase):
    def test_lists_tools(self):
        responses = run_mcp(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            ]
        )

        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "fusion-sidekick")
        tools = {tool["name"] for tool in responses[1]["result"]["tools"]}
        self.assertEqual(tools, {"fusion_sidekick_plan", "fusion_consult", "fusion_partition_plan"})

    def test_planner_returns_report_schema(self):
        responses = run_mcp(
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "fusion_sidekick_plan",
                        "arguments": {"task": "Run DevEval 10 comparison", "max_sidekicks": 2},
                    },
                }
            ]
        )

        text = responses[0]["result"]["content"][0]["text"]
        self.assertIn("STATUS: OK | BLOCKED | ESCALATE_TO_MAIN", text)
        self.assertIn("Main agent: verify sidekick claims", text)

    def test_consult_dry_run_openrouter_shape(self):
        responses = run_mcp(
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "fusion_consult",
                        "arguments": {
                            "provider": "openrouter",
                            "dry_run": True,
                            "prompt": "Compare variants",
                            "panel": ["model-a", "model-b"],
                            "judge": "judge-model",
                        },
                    },
                }
            ]
        )

        text = responses[0]["result"]["content"][0]["text"]
        self.assertIn('"model": "openrouter/fusion"', text)
        self.assertIn('"analysis_models"', text)
        self.assertIn('"judge-model"', text)

    def test_partition_plan_returns_hubs_and_sidekick_prompts(self):
        responses = run_mcp(
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "fusion_partition_plan",
                        "arguments": {
                            "root_path": str(SERVER.parents[3]),
                            "task": "Add graph sidekicks",
                            "max_sidekicks": 2,
                        },
                    },
                }
            ]
        )

        text = responses[0]["result"]["content"][0]["text"]
        self.assertIn("Structural hub files", text)
        self.assertIn("SIDEKICK PARTITION", text)
        self.assertIn("Reviewer:", text)


if __name__ == "__main__":
    unittest.main()
