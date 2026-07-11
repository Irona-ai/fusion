# Graph-Partitioned Multi-Sidekick Workflow

This workflow adapts the Co-Coder idea to a harness-agnostic Fusion skill:

1. Build a static dependency graph.
2. Isolate structural hub files.
3. Partition the graph into cohesive work areas.
4. Execute partitions with a dependency-aware scheduler.
5. Use Devin-Fusion-style roles: strong main model, cheaper partition sidekicks, and a strong reviewer pass.

## MCP Tool

Use `fusion_partition_plan` when available.

Required input:

```json
{
  "task": "describe the coding task"
}
```

Useful optional inputs:

```json
{
  "root_path": "/path/to/repo",
  "max_sidekicks": 4,
  "include_globs": ["src/**/*.py", "tests/**/*.py"],
  "exclude_globs": ["fixtures/*"],
  "format": "text"
}
```

The current MCP implementation is deterministic and offline. It scans Python imports with the standard library, ranks hub files by inbound plus outbound dependency degree, groups weakly connected components into sidekick partitions, and returns dependency waves.

## Role Assignment

- Main: strong model. Owns user intent, decomposition, final edits, tests, and final answer.
- Partition sidekicks: smaller or cheaper models. Inspect one partition each and return evidence or patch sketches.
- Reviewer: strong model. Reviews hub files, cross-partition contracts, and conflicts before integration.

Recommended model shape:

- High-stakes or ambiguous: `Opus-4.8` main and reviewer, `Sonnet-4.6` partition sidekicks.
- Budget smoke: `Sonnet-4.6` main/reviewer, `Haiku-4.5` partition sidekicks.
- Hosted/local panel: call `fusion_consult` only for architecture or benchmark interpretation.

## Scheduling Rules

- Run independent leaf partitions concurrently.
- Serialize hub-file or shared-contract changes.
- If a sidekick needs files outside its partition, it must report `ESCALATE_TO_MAIN`.
- Do not merge patch sketches from multiple sidekicks until the reviewer pass resolves conflicts.

## Evaluation Rules

For validation, measure both access and coding quality:

- Access: the skill loads, MCP tools list, graph planner returns partitions, and the same files work in Codex and Claude Code.
- Quality: pass rate, wall-clock time, API cost, number of escaped conflicts, and reviewer rejection rate.

The access result is required for this package. Quality lift is a hypothesis that must be measured per benchmark and model mix.
