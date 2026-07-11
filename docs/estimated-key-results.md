# Estimated Key Results

These are planning estimates, not measured benchmark results. The current measured smoke result is negative for the simple sidekick protocol, so improvement should not be claimed until the graph-partitioned multi-sidekick protocol is run.

## Evidence We Have

Co-Coder reports the following results with `gpt-5-mini`:

| Dataset | Baseline Pass Rate | Co-Coder Pass Rate | Delta | Wall-Clock | API Cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| DevEval, 10 projects | 56.8% | 68.1% | +11.3 pp | 1.81x faster | 28% lower |
| CodeProjectEval, 18 projects | 20.1% | 34.1% | +14.0 pp | 2.10x faster | 35% lower |

Our local quality slice on DevEval `ArXiv_digest` did not improve with naive sidekick delegation:

| Variant | Tests Passed | Pass Rate | Cost | Duration |
| --- | ---: | ---: | ---: | ---: |
| Solo `claude-sonnet-4-6` | 34/38 | 89.5% | $0.257633 | 81.4s |
| `claude-sonnet-4-6` + `claude-haiku-4-5` sidekick | 31/38 | 81.6% | $0.350880 | 140.2s |

Interpretation: the next protocol must add graph partitioning, hub isolation, dependency waves, and a reviewer pass. Simply adding sidekicks is not enough.

## Estimated Results For Fusion Graph-Sidekick

Assumed variant: strong main and reviewer, smaller partition sidekicks.

Recommended first serious run:

- Main: `Opus-4.8`
- Reviewer: `Opus-4.8` or a second strong review pass in the main session
- Partition sidekicks: `Sonnet-4.6`
- Planner: `fusion_partition_plan`
- Benchmarks: DevEval 10 projects, then CodeProjectEval 18 projects in batches of 6

| Dataset | Expected Pass-Rate Lift vs Solo Strong Main | Expected Wall-Clock | Expected Cost | Confidence |
| --- | ---: | ---: | ---: | --- |
| DevEval, 10 projects | +0 to +5 pp | 1.1x to 1.5x faster | -10% to +20% | Low |
| CodeProjectEval, 18 projects | +3 to +8 pp | 1.3x to 1.8x faster | -5% to +25% | Low-medium |

Why CodeProjectEval should be more informative:

- Co-Coder reports lower baseline accuracy there, so there is more headroom.
- The projects are larger and more dependency-shaped, which is where partitioning should help.
- DevEval tasks can be small enough that sidekick overhead overwhelms benefits.

## Cheap Decision Gate

Do not run all 28 projects immediately. Use this cheaper gate:

1. Run 3 DevEval projects with graph sidekicks and reviewer.
2. Continue to all 10 DevEval projects only if at least one of these is true:
   - pass rate improves,
   - time drops by at least 20% without pass-rate loss,
   - reviewer catches a real cross-partition defect.
3. Run CodeProjectEval 18 only if DevEval is neutral or positive, or if the selected DevEval tasks are too small to exercise graph partitioning.

## Claim Boundary

Allowed claim today:

> Fusion Sidekick now exposes a harness-agnostic graph-partitioned multi-sidekick workflow as Skill/MCP/plugin surfaces for Codex and Claude Code, and local access checks pass.

Not allowed yet:

> Fusion Sidekick improves DevEval or CodeProjectEval accuracy.

That accuracy claim requires a completed benchmark run using the new `fusion_partition_plan` workflow.
