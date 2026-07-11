# Access Verification

Use this checklist to validate Fusion availability before running quality benchmarks.

## Deterministic Checks

Run from the repo root:

```bash
python3 -m unittest discover -s tests
python3 scripts/validate_access.py
```

Expected result:

- MCP tests pass (`4/4`).
- Access score is `10/10`.

Optional Codex-local checks, when the Codex validator scripts are available:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" plugins/fusion-sidekick/skills/fusion-sidekick
python3 "$CODEX_HOME/skills/.system/plugin-creator/scripts/validate_plugin.py" plugins/fusion-sidekick
```

## MCP Manual Smoke

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"fusion_sidekick_plan","arguments":{"task":"Verify Fusion access on DevEval","max_sidekicks":2}}}' \
  '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"fusion_partition_plan","arguments":{"root_path":".","task":"Verify graph partition planning","max_sidekicks":3}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

Expected result:

- `initialize` returns server info.
- `tools/list` includes `fusion_sidekick_plan`, `fusion_partition_plan`, and `fusion_consult`.
- planner output includes `STATUS: OK | BLOCKED | ESCALATE_TO_MAIN`.
- partition output includes hubs, sidekick partitions, and reviewer/main instructions.

## Backend Dry Runs

OpenFusion shape:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_consult","arguments":{"provider":"mock","prompt":"Verify local OpenFusion shape","panel":["anthropic/claude-sonnet-4-6"],"judge":"anthropic/claude-opus-4-8","web_search":true}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

OpenRouter shape:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_consult","arguments":{"provider":"openrouter","dry_run":true,"prompt":"Verify hosted Fusion shape","panel":["anthropic/claude-sonnet-4-6"],"judge":"anthropic/claude-opus-4-8"}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

Expected result:

- OpenFusion dry run contains an `openfusion` override object.
- OpenRouter dry run contains a `plugins` entry with `id: "fusion"`.

## DevEval Harness Check

Only after deterministic checks pass, use DevEval to prove the package works in a real coding harness. Record access evidence first, then benchmark score:

- Was the plugin/skill/MCP package loaded?
- Did the main agent invoke the sidekick or intentionally run solo?
- Which backend mode was used?
- Did the generated project pass tests?
