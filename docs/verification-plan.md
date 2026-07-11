# Verification Plan

## Goal

The current verification goal is to prove that Fusion is accessible to anyone through harness-agnostic surfaces: Skill, MCP, and plugin. DevEval is useful only as an end-to-end harness exercise after those surfaces pass deterministic checks.

Do not treat benchmark score as the primary acceptance criterion yet. A high DevEval score is not enough if the workflow only works in one private harness.

## Access Experiments

### Experiment 1: Skill And Plugin Discovery

Validate:

- Codex plugin manifest is valid.
- Claude plugin manifest is JSON-valid and points at the same shared assets.
- Skill frontmatter validates.
- `agents/openai.yaml` exists for Codex skill UI metadata.

Expected score:

- `plugin_manifest_codex`: pass/fail
- `plugin_manifest_claude`: pass/fail
- `skill_validate`: pass/fail
- `shared_asset_layout`: pass/fail

### Experiment 2: MCP Portability

Validate:

- stdio JSON-RPC initialize works.
- `tools/list` returns `fusion_sidekick_plan`, `fusion_partition_plan`, and `fusion_consult`.
- `fusion_sidekick_plan` returns bounded sidekick prompts with the required report schema.
- `fusion_partition_plan` returns hub files, partition prompts, dependency waves, and reviewer/main instructions.
- `fusion_consult` dry-run shapes both OpenFusion and OpenRouter request bodies without provider credentials.

Expected score:

- `mcp_initialize`: pass/fail
- `mcp_tools_list`: pass/fail
- `planner_contract`: pass/fail
- `partition_contract`: pass/fail
- `openfusion_dry_run_shape`: pass/fail
- `openrouter_dry_run_shape`: pass/fail

### Experiment 3: Harness Exercise On DevEval

Run a tiny DevEval slice first, then 10 tasks if cost and runtime are acceptable. The purpose is to prove the same access package works through model/harness assignments, not to make a final quality claim.

Variants:

| Variant | Main | Sidekick | Notes |
| --- | --- | --- | --- |
| Access A | Opus 4.8 | none | Main can use plugin/skill/MCP |
| Access B | Opus 4.8 | Sonnet 4.6 | Main delegates through sidekick contract |
| Access C | Fable 5 | Opus 4.8 | Cross-model delegation through the same contract |

## Controls

- Same 10 tasks in the same order.
- Same harness, sandbox, permissions, timeout, and test command policy.
- Same sidekick protocol and report schema.
- Same graph-partitioning protocol when testing multiple sidekicks.
- Same plugin, skill, and MCP package path.
- Same backend mode, or explicit backend mode recorded per run.
- No benchmark rubric/result access from web tools.
- Log skipped tasks with exact reason.

## Metrics

- access surface pass/fail
- MCP tool availability
- sidekick invocation evidence
- backend selected: mock, OpenFusion, or OpenRouter
- task pass/fail or benchmark score
- wall-clock time
- estimated model cost
- number of sidekick launches
- number of graph partitions and dependency waves
- number of `ESCALATE_TO_MAIN` reports
- files changed and LOC changed
- test commands run
- qualitative mergeability note

## Co-Coder Orientation

Use Co-Coder's documented DevEval entrypoints to inspect available repos and baseline behavior:

```bash
cd code_team
python -m codebase list --dataset DevEval
python -m codebase run --dataset DevEval --repo ArXiv_digest
python -m parallelbase run --dataset DevEval --repo ArXiv_digest
```

Then pass the same selected tasks to Claude Code harness wrappers for the three access variants. If the wrapper cannot load the plugin/skill/MCP package, the run is a failed access experiment even if generated code passes tests.

## Pass Criteria

Keep the Fusion Sidekick package if it proves:

- the Skill can be discovered and used,
- the MCP server works over stdio without provider credentials,
- Codex and Claude plugin manifests share the same implementation,
- local OpenFusion and hosted OpenRouter request shapes are both supported,
- graph-partitioned multi-sidekick plans are available through the same MCP server,
- DevEval harness runs can exercise the same access package.

Revise if the package requires harness-specific hidden state, private model aliases, manual prompt copying, or access paths that cannot be reproduced by another user.
