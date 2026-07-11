# Validation Results

Current verification focus: Fusion access through harness-agnostic Skill/MCP/plugin surfaces.

## Experiment Scores

| Experiment | Scope | Score |
| --- | --- | --- |
| Experiment 1 | Skill and plugin discovery | `4/4` |
| Experiment 2 | MCP portability | `6/6` |
| Experiment 3 | DevEval harness access exercise | `3/3` |

Overall access score across the three experiments: `13/13`

## Experiment 1: Skill And Plugin Discovery

Command: inline Python manifest/skill layout check.

| Check | Result |
| --- | --- |
| Codex plugin manifest points at shared skill/MCP paths | PASS |
| Claude plugin manifest points at shared skill/MCP paths | PASS |
| Skill frontmatter validates | PASS |
| Shared asset layout includes `agents/openai.yaml` and `.mcp.json` | PASS |

Experiment 1 score: `4/4`

## Experiment 2: MCP Portability

Command: inline Python runner using `scripts/validate_access.py` MCP checks.

| Check | Result |
| --- | --- |
| MCP initialize | PASS |
| MCP tools list includes `fusion_consult`, `fusion_partition_plan`, and `fusion_sidekick_plan` | PASS |
| Planner contract returns required report schema | PASS |
| Graph partition contract returns hubs, sidekick partitions, and reviewer/main instructions | PASS |
| OpenFusion dry-run request shape | PASS |
| OpenRouter dry-run request shape | PASS |

Experiment 2 score: `6/6`

## Experiment 3: DevEval Harness Access Exercise

Task context: DevEval `readtime`, access-only sidekick planning. This did not run the full coding benchmark; it verified that the plugin, skill, MCP server, and planner tool are reachable from Claude Code across the three planned model assignments.

| Variant | Main | Sidekick Assignment | Plugin Loaded | MCP Connected | Skill Loaded | Planner Tool Called | Schema Returned | Result | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Access A | `claude-opus-4-8` | none | PASS | PASS | PASS | PASS | PASS | PASS | `$0.28105475` |
| Access B | `claude-opus-4-8` | `claude-sonnet-4-6` | PASS | PASS | PASS | PASS | PASS | PASS | `$0.27194475` |
| Access C | `claude-fable-5` | `claude-opus-4-8` | PASS | PASS | PASS | PASS | PASS | PASS | `$0.15121150` |

Experiment 3 score: `3/3`

## Access Score

Command:

```bash
python3 scripts/validate_access.py
```

Result:

| Check | Result |
| --- | --- |
| Codex plugin manifest | PASS |
| Claude plugin manifest | PASS |
| Skill contract | PASS |
| MCP config | PASS |
| MCP initialize | PASS |
| MCP tools list | PASS |
| Planner contract | PASS |
| Partition contract | PASS |
| OpenFusion dry-run shape | PASS |
| OpenRouter dry-run shape | PASS |

Access score: `10/10`

## Additional Local Checks

```bash
python3 -m unittest discover -s tests
```

Result: `4/4` tests passed.

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" plugins/fusion-sidekick/skills/fusion-sidekick
```

Result: `Skill is valid!`

```bash
python3 "$CODEX_HOME/skills/.system/plugin-creator/scripts/validate_plugin.py" plugins/fusion-sidekick
```

Result: `Plugin validation passed`

## DevEval Status

DevEval is not the primary score for the current goal. Use it only after access checks pass, to prove the same package works in real coding harnesses.

An exploratory `readtime` smoke run with `claude-opus-4-8` generated code and reported internally that the shipped `check_tests` passed. It is not counted as an official DevEval matrix result because it did not exercise all three access variants through the finalized package contract.

## Quality Slice

A separate quality slice is recorded in `docs/quality-slice-results.md`.

Summary: on DevEval `ArXiv_digest`, `claude-sonnet-4-6` solo beat `claude-sonnet-4-6` plus `claude-haiku-4-5` sidekick:

- Solo: `34/38` tests, `$0.257633`, `81.4s`
- Sidekick: `31/38` tests, `$0.350880`, `140.2s`

This is a negative improvement signal for the current sidekick protocol.
