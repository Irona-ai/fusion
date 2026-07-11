#!/usr/bin/env python3
"""Validate Fusion Sidekick access surfaces without provider credentials."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/fusion-sidekick"
MCP_SERVER = PLUGIN / "mcp/fusion_sidekick_server.py"


def ok(name: str, detail: str = "") -> tuple[str, bool, str]:
    return name, True, detail


def fail(name: str, detail: str) -> tuple[str, bool, str]:
    return name, False, detail


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check_codex_manifest() -> tuple[str, bool, str]:
    path = PLUGIN / ".codex-plugin/plugin.json"
    data = load_json(path)
    missing = [key for key in ("name", "version", "description", "skills", "mcpServers") if key not in data]
    if missing:
        return fail("plugin_manifest_codex", f"missing {missing}")
    if data["skills"] != "./skills/" or data["mcpServers"] != "./.mcp.json":
        return fail("plugin_manifest_codex", "manifest does not point at shared skill/MCP paths")
    return ok("plugin_manifest_codex", str(path))


def check_claude_manifest() -> tuple[str, bool, str]:
    path = PLUGIN / ".claude-plugin/plugin.json"
    data = load_json(path)
    missing = [key for key in ("name", "version", "description", "skills", "mcpServers") if key not in data]
    if missing:
        return fail("plugin_manifest_claude", f"missing {missing}")
    if data["skills"] != "./skills/" or data["mcpServers"] != "./.mcp.json":
        return fail("plugin_manifest_claude", "manifest does not point at shared skill/MCP paths")
    return ok("plugin_manifest_claude", str(path))


def check_skill() -> tuple[str, bool, str]:
    path = PLUGIN / "skills/fusion-sidekick/SKILL.md"
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return fail("skill_contract", "missing YAML frontmatter")
    frontmatter = text.split("---", 2)[1]
    if "name: fusion-sidekick" not in frontmatter:
        return fail("skill_contract", "missing expected skill name")
    if "description:" not in frontmatter:
        return fail("skill_contract", "missing description")
    for required in ("fusion_sidekick_plan", "fusion_consult", "fusion_partition_plan", "Sidekick Report Schema"):
        if required not in text:
            return fail("skill_contract", f"missing {required}")
    if not (PLUGIN / "skills/fusion-sidekick/agents/openai.yaml").exists():
        return fail("skill_contract", "missing agents/openai.yaml")
    return ok("skill_contract", str(path))


def check_mcp_config() -> tuple[str, bool, str]:
    path = PLUGIN / ".mcp.json"
    data = load_json(path)
    server = data.get("mcpServers", {}).get("fusion-sidekick")
    if not server:
        return fail("mcp_config", "missing fusion-sidekick server entry")
    if server.get("command") != "python3":
        return fail("mcp_config", "expected python3 command")
    if "./mcp/fusion_sidekick_server.py" not in server.get("args", []):
        return fail("mcp_config", "expected MCP server script arg")
    return ok("mcp_config", str(path))


def run_mcp(messages: list[dict]) -> list[dict]:
    payload = "\n".join(json.dumps(message) for message in messages) + "\n"
    proc = subprocess.run(
        [sys.executable, str(MCP_SERVER)],
        input=payload,
        text=True,
        capture_output=True,
        check=True,
    )
    return [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]


def check_mcp_initialize() -> tuple[str, bool, str]:
    responses = run_mcp([{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}])
    info = responses[0].get("result", {}).get("serverInfo", {})
    if info.get("name") != "fusion-sidekick":
        return fail("mcp_initialize", f"unexpected serverInfo {info}")
    return ok("mcp_initialize", info.get("version", ""))


def check_mcp_tools() -> tuple[str, bool, str]:
    responses = run_mcp([{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}])
    tools = {tool["name"] for tool in responses[0].get("result", {}).get("tools", [])}
    expected = {"fusion_sidekick_plan", "fusion_consult", "fusion_partition_plan"}
    if tools != expected:
        return fail("mcp_tools_list", f"got {sorted(tools)}")
    return ok("mcp_tools_list", ", ".join(sorted(tools)))


def check_planner_contract() -> tuple[str, bool, str]:
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "fusion_sidekick_plan",
                    "arguments": {"task": "Verify Fusion access on DevEval", "max_sidekicks": 2},
                },
            }
        ]
    )
    text = responses[0]["result"]["content"][0]["text"]
    if "STATUS: OK | BLOCKED | ESCALATE_TO_MAIN" not in text:
        return fail("planner_contract", "missing report schema")
    if "Main agent: verify sidekick claims" not in text:
        return fail("planner_contract", "missing main-agent verification instruction")
    return ok("planner_contract", "report schema present")


def check_partition_contract() -> tuple[str, bool, str]:
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "fusion_partition_plan",
                    "arguments": {
                        "root_path": str(ROOT),
                        "task": "Verify graph-partitioned sidekick access",
                        "max_sidekicks": 2,
                    },
                },
            }
        ]
    )
    text = responses[0]["result"]["content"][0]["text"]
    for required in ("Structural hub files", "SIDEKICK PARTITION", "Reviewer:", "Main:"):
        if required not in text:
            return fail("partition_contract", f"missing {required}")
    return ok("partition_contract", "graph partition plan present")


def check_openfusion_shape() -> tuple[str, bool, str]:
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "fusion_consult",
                    "arguments": {
                        "provider": "mock",
                        "prompt": "Verify OpenFusion shape",
                        "panel": ["anthropic/claude-sonnet-4-6"],
                        "judge": "anthropic/claude-opus-4-8",
                        "web_search": True,
                    },
                },
            }
        ]
    )
    text = responses[0]["result"]["content"][0]["text"]
    if '"model": "openfusion"' not in text or '"openfusion"' not in text:
        return fail("openfusion_dry_run_shape", "missing OpenFusion request shape")
    return ok("openfusion_dry_run_shape", "openfusion override present")


def check_openrouter_shape() -> tuple[str, bool, str]:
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
                        "prompt": "Verify OpenRouter shape",
                        "panel": ["anthropic/claude-sonnet-4-6"],
                        "judge": "anthropic/claude-opus-4-8",
                    },
                },
            }
        ]
    )
    text = responses[0]["result"]["content"][0]["text"]
    if '"model": "openrouter/fusion"' not in text or '"id": "fusion"' not in text:
        return fail("openrouter_dry_run_shape", "missing OpenRouter Fusion plugin shape")
    return ok("openrouter_dry_run_shape", "fusion plugin present")


def main() -> int:
    checks = [
        check_codex_manifest,
        check_claude_manifest,
        check_skill,
        check_mcp_config,
        check_mcp_initialize,
        check_mcp_tools,
        check_planner_contract,
        check_partition_contract,
        check_openfusion_shape,
        check_openrouter_shape,
    ]
    results = []
    for check in checks:
        try:
            results.append(check())
        except Exception as exc:
            results.append(fail(check.__name__.removeprefix("check_"), f"{type(exc).__name__}: {exc}"))

    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    for name, success, detail in results:
        status = "PASS" if success else "FAIL"
        suffix = f" - {detail}" if detail else ""
        print(f"{status} {name}{suffix}")
    print(f"\nAccess score: {passed}/{total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
