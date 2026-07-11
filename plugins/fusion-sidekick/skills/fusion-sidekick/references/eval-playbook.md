# Evaluation Playbook

## Primary Question

Prove that Fusion is accessible through harness-agnostic Skill/MCP/plugin surfaces. Coding benchmark quality is secondary until the access path is reproducible.

## Access Validation First

Run deterministic checks before any DevEval task:

1. Validate the skill with Codex's skill validator.
2. Validate the Codex plugin manifest.
3. JSON-validate the Claude plugin manifest.
4. Start the MCP server over stdio and call `initialize`.
5. Call `tools/list` and confirm `fusion_sidekick_plan`, `fusion_partition_plan`, and `fusion_consult`.
6. Call `fusion_sidekick_plan` and confirm the sidekick report schema.
7. Call `fusion_partition_plan` and confirm hubs, partitions, and reviewer/main instructions.
8. Call `fusion_consult` with `provider: mock` or `dry_run: true` for both OpenFusion and OpenRouter shapes.

Only continue to DevEval when all access checks pass.

## Recommended Harness Slice

Use DevEval after access checks because it is compact and coding-agent-shaped. Start with one task, then expand to all 10 tasks if cost and runtime are acceptable.

Compare:

1. Access A: regular Opus 4.8 in the Claude Code harness with the plugin/skill/MCP package available.
2. Access B: Opus 4.8 main plus Sonnet 4.6 sidekick through the same sidekick contract.
3. Access C: Fable 5 main plus Opus 4.8 sidekick through the same sidekick contract.

Keep the sidekick protocol constant across variants. Only change the model assignment.

## Metrics

Collect:

- skill/plugin/MCP access pass/fail
- evidence of sidekick invocation or intentional solo mode
- backend mode: mock, OpenFusion, or OpenRouter
- pass/fail or benchmark score per task
- wall-clock time
- total model cost
- number of sidekick launches
- number of escalations
- edit size
- test command success
- qualitative mergeability notes

Normalize by task and report both access pass rate and benchmark score. For this package, access failure dominates benchmark success.

## Suggested Task Selection

Use exactly 10 DevEval tasks for the first run:

- Prefer tasks with existing tests.
- Avoid tasks requiring unavailable external services.
- Keep the same task order for every variant.
- Record skipped tasks with reason.

## Co-Coder Baseline Hooks

Co-Coder's quick start documents DevEval commands shaped like:

```bash
cd code_team
python -m codebase run --dataset DevEval --repo ArXiv_digest
python -m parallelbase run --dataset DevEval --repo ArXiv_digest
python -m codebase list --dataset DevEval
```

Use those commands as dataset orientation, then route the same selected task set through the Claude Code harness wrapper.

## DRACO And CodeProjectEval

Use DRACO after the coding slice if you want research/tool-use evidence. Block benchmark rubric/result domains from web tools to reduce contamination. Use CodeProjectEval when you want larger multi-file coding tasks after DevEval smoke confidence.

## Acceptance Bar

Promote the package only if:

- the Skill, MCP, and plugin surfaces work without harness-specific code changes,
- the same package can be loaded by Codex and Claude-style plugin layouts,
- Fusion consultation can be configured for OpenFusion or OpenRouter without changing code,
- at least one DevEval harness run proves the access path in a real coding task.

Reject or revise if users must manually paste prompts, depend on private harness state, or edit benchmark-specific code to access Fusion.
