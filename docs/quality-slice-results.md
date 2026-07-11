# Quality Slice Results

Purpose: find the cheapest/fastest signal for whether the Fusion Sidekick workflow improves coding outcomes, not just access.

## Slice

Dataset: DevEval  
Repo: `ArXiv_digest`  
Final evaluator: Co-Coder `run_unit_tests.py`, rerun with Homebrew Python 3.11.12 to avoid conda pytest segmentation faults.

Variants:

| Variant | Main | Sidekick |
| --- | --- | --- |
| Solo | `claude-sonnet-4-6` | none |
| Sidekick | `claude-sonnet-4-6` | `claude-haiku-4-5` |

## Results

| Variant | Tests Passed | Pass Rate | Task Pass | Generation Duration | Cost | Subagents |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Solo Sonnet | 34/38 | 89.5% | No | 81.4s | $0.257633 | 0 |
| Sonnet + Haiku sidekick | 31/38 | 81.6% | No | 140.2s | $0.350880 | 1 |

Delta, sidekick minus solo:

- Test pass rate: `-7.9 pp`
- Tests passed: `-3`
- Cost: `+36.2%`
- Generation duration: `+72.2%`

## Interpretation

This first quality slice does not show improvement. The Sonnet + Haiku sidekick variant was worse on final tests, slower, and more expensive.

Do not expand this exact protocol to the full 10-task DevEval set yet. The cheapest useful next step is to change the protocol, not simply run more tasks:

1. Use sidekick for review/diagnosis only after the main agent writes code, not for implementation delegation.
2. Try an even smaller task (`particle-swarm-optimization`) only after that protocol change.
3. Keep `ArXiv_digest` as a regression check because it produced a clear negative signal.

## Notes

An earlier evaluator run with conda Python exited `139` before reliable scoring. The scores above use the rerun with:

```bash
TEST_PYTHON_PATH=/opt/homebrew/opt/python@3.11/bin/python3.11
```
