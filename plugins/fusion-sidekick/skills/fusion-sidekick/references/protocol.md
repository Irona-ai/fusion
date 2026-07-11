# Fusion Sidekick Protocol

## Roles

- Main: frontier model or highest-trust agent. Owns decomposition, final decisions, edits, verification, and the user-facing answer.
- Sidekick: cheaper or narrower agent. Performs bounded investigation and returns evidence, patch sketches, or escalation signals.
- Partition sidekick: cheaper or narrower agent assigned to one graph partition. It may inspect its cohesive file group and adjacent imports, but it does not rewrite hub files or cross-partition contracts without main-agent approval.
- Reviewer: high-trust model pass, often the main model or another strong model. Reconciles sidekick findings, checks hub-file risks, and rejects conflicting patch plans before integration.
- Fusion consultant: optional panel/judge backend used for high-value advice. It does not mutate the workspace.

## Delegation Rules

Use sidekicks for independent work items:

- Locate relevant files or symbols.
- Inspect a failing test or log.
- Summarize a narrow subsystem.
- Compare two implementation options.
- Draft a patch plan for a small area.
- Check dependency, benchmark, or documentation constraints.

Do not delegate:

- Broad architecture ownership.
- Final priority decisions.
- Risky edits.
- Cross-cutting implementation.
- Secret handling.
- Anything that requires user approval.

## Task Object

Represent a sidekick task as:

```json
{
  "id": "short-stable-id",
  "goal": "one narrow objective",
  "scope": ["path/or/topic"],
  "allowed_actions": ["read", "run-safe-commands"],
  "disallowed_actions": ["edit", "delete", "commit", "push"],
  "budget": {
    "max_minutes": 8,
    "max_tool_calls": 8
  },
  "escalate_if": [
    "the work spans unrelated subsystems",
    "the likely fix requires risky edits",
    "the evidence conflicts"
  ],
  "report_schema": "STATUS, SCOPE, FINDINGS, RISKS, RECOMMENDATION"
}
```

## Main-Agent Loop

1. Identify independent work items.
2. Launch sidekicks in parallel when the harness supports it.
3. Wait for all reports or timeouts.
4. Verify the most important evidence directly.
5. Decide and implement from the main context.
6. Run focused checks.
7. Report what changed and what remains uncertain.

## Graph-Partitioned Loop

Use this loop for multi-file coding tasks where file ownership is unclear:

1. Build a dependency graph from static analysis.
2. Identify structural hub files using inbound plus outbound dependency degree.
3. Partition the graph into cohesive components or communities.
4. Assign non-hub partitions to sidekicks with explicit file scopes.
5. Schedule work in dependency-aware waves: providers and contracts first, dependents later.
6. Run a reviewer pass over hub files, cross-partition imports, and conflicting sidekick reports.
7. Let the main model integrate only verified changes and run focused tests.

Hub files are not free-for-all parallel work. They should be inspected by the main model or reviewer, or handled in a serialized wave before leaf partitions.

## Escalation Semantics

`ESCALATE_TO_MAIN` means the sidekick found that the task is no longer a bounded investigation. The main agent should stop delegating that thread, inspect the evidence itself, and either handle it directly or ask the user for a decision.
