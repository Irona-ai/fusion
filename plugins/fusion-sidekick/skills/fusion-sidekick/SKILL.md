---
name: fusion-sidekick
description: Coordinate Devin-style Fusion sidekick workflows for coding agents. Use when the user asks for Fusion, OpenFusion, Devin Fusion, sidekick agents, main-plus-sidekick delegation, harness-agnostic coding-agent orchestration, Codex or Claude Code plugin behavior, or evals comparing solo models against sidekick/model-fusion variants on DevEval, DRACO, CodeProjectEval, or similar datasets.
---

# Fusion Sidekick

## Overview

Run a main-agent plus sidekick-agent workflow where the main model keeps final authority and delegates bounded, parallel investigation to cheaper or narrower workers. Use optional Fusion consultation only for questions whose value justifies extra model calls.

For larger repositories, prefer the graph-partitioned workflow: build a static dependency graph, identify structural hub files, split cohesive partitions into multiple sidekick tasks, then run a reviewer pass before the main model integrates changes.

## Workflow

1. Decide whether the task benefits from Fusion.
   - Use the sidekick workflow for multi-area repo investigation, unknown failing tests, architecture tradeoffs, eval setup, large refactors, or review passes.
   - Skip it for trivial edits, single-file fixes with obvious context, or tasks where launching workers would cost more than doing the work directly.

2. Split work into independent sidekick tasks.
   - Make each task read-only unless the user explicitly asks for sidekick edits.
   - Give each sidekick a narrow goal, a maximum scope, expected files or commands, and a report schema.
   - Launch independent sidekicks in the same batch when the harness supports parallel subagents.
   - If subagents are unavailable, use the `fusion_sidekick_plan` MCP tool when present, or manually write the sidekick prompts and execute them sequentially.

3. Use graph partitioning when the task spans many files.
   - Call `fusion_partition_plan` when MCP is available.
   - Treat hub files, public contracts, and cross-partition interfaces as main/reviewer-owned.
   - Run partition sidekicks in dependency waves; do not let sidekicks independently rewrite shared hubs.
   - Use a strong reviewer pass to reconcile sidekick reports before final edits.

4. Keep main-agent responsibilities with the main model.
   - Own the plan, ambiguity resolution, prioritization, risky edits, final implementation, test selection, and final answer.
   - Treat sidekick output as advisory evidence, not authority.
   - Stop delegating a thread if a sidekick reports `ESCALATE_TO_MAIN`.

5. Optionally call Fusion consultation.
   - Use `fusion_consult` for architecture choices, benchmark interpretation, competing patch strategies, or research-heavy questions.
   - Prefer OpenFusion when a local `openfusion web` service is running.
   - Prefer OpenRouter Fusion when a hosted panel is desired and `OPENROUTER_API_KEY` is set.
   - Do not call Fusion for routine code edits or tasks that require live workspace mutation.

6. Synthesize and act.
   - Deduplicate sidekick findings.
   - Check key claims against files, tests, logs, or primary docs before editing.
   - Implement only the changes the main model can justify.
   - Run the smallest meaningful verification first, then broaden if risk demands it.

## Sidekick Report Schema

Require sidekicks to report in this shape:

```text
STATUS: OK | BLOCKED | ESCALATE_TO_MAIN
SCOPE: files, commands, or sources inspected
FINDINGS: concise bullets with evidence
RISKS: uncertainty, missing coverage, or likely failure modes
RECOMMENDATION: one concrete next step for the main agent
```

## Prompt Template

```text
You are the sidekick worker for a Fusion coding workflow.

Goal:
<narrow investigation task>

Constraints:
- Prefer read-only investigation.
- Inspect only the smallest useful scope.
- Do not make final architecture decisions.
- Do not edit files unless explicitly allowed.
- Return ESCALATE_TO_MAIN if the task becomes broad, risky, or cross-cutting.

Report with:
STATUS, SCOPE, FINDINGS, RISKS, RECOMMENDATION.
```

## References

- Read `references/protocol.md` when implementing a new harness adapter or changing the delegation contract.
- Read `references/graph-partitioning.md` when using multiple sidekicks created from dependency analysis.
- Read `references/harness-adapters.md` when configuring Codex, Claude Code, OpenFusion, OpenRouter, or MCP usage.
- Read `references/eval-playbook.md` when running DevEval, DRACO, CodeProjectEval, or Co-Coder comparisons.
