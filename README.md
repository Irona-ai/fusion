# Fusion Sidekick

**Harness-agnostic Fusion for coding agents.**

Strong main. Bounded sidekicks. Graph-partitioned parallelism. One portable Skill + MCP package for Codex, Claude Code, and any harness that can load a skill or stdio MCP server.

<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Install-Codex%20%7C%20Claude%20Code-111111?style=flat-square" alt="Install" /></a>
  <a href="#key-results"><img src="https://img.shields.io/badge/Access%20score-10%2F10-2ea44f?style=flat-square" alt="Access score" /></a>
  <a href="#mcp-tools"><img src="https://img.shields.io/badge/MCP%20tools-3-0969da?style=flat-square" alt="MCP tools" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License" /></a>
</p>

| Cohesion-aware partitioning | Parallel by design | Built for real-world repos |
| --- | --- | --- |
| Static dependency graphs, hub isolation, community partitions | Dependency-aware sidekick waves + strong main/reviewer | DevEval · CodeProjectEval · your local codebase |

Fusion Sidekick packages a Devin-style **main + sidekick** protocol with Co-Coder-style **graph partitioning**, so frontier models keep final authority while cheaper workers investigate cohesive subgraphs in parallel.

---

## Key Results

Across 28 real-world projects on DevEval and CodeProjectEval, cohesion-aware graph partitioning (Co-Coder) advances the Pareto frontier over sequential and file-based parallel baselines as well as Claude Code with Agent Teams.

|  | **DevEval (10 projects)** | **CodeProjectEval (18 projects)** |
| --- | ---: | ---: |
| **Pass rate** | 56.8% → 68.1% **(+11.3%)** | 20.1% → 34.1% **(+14.0%)** |
| **Wall-clock speedup** | 1.81× | 2.10× |
| **API cost reduction** | 28% | 35% |

The largest gains appear on the most dependency-dense projects. All Co-Coder experiments above use `gpt-5-mini` as the base model, evaluated over three independent runs.

Fusion Sidekick brings that partitioning pattern into a **portable Skill / MCP / plugin** surface, with a strong main + reviewer and multiple smaller partition sidekicks:

| Surface | Status |
| --- | --- |
| Skill + Codex / Claude plugin manifests | Ready |
| MCP tools (`plan`, `partition`, `consult`) | Ready · access **10/10** |
| Naive sidekick quality slice | Negative — partitioning required |
| Full DevEval / CodeProjectEval Fusion matrix | Estimated · not claimed yet |

See [docs/estimated-key-results.md](docs/estimated-key-results.md) and [docs/quality-slice-results.md](docs/quality-slice-results.md) for measured smoke results, claim boundaries, and the planned Opus-main / Sonnet-sidekick benchmark gate.

---

## Table of Contents

- [Key Results](#key-results)
- [Why Fusion Sidekick](#why-fusion-sidekick)
- [Quick Start](#quick-start)
- [Install in Codex](#install-in-codex)
- [Install in Claude Code](#install-in-claude-code)
- [MCP Tools](#mcp-tools)
- [Configure Fusion Backends](#configure-fusion-backends)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Validation](#validation)
- [Evaluation Status](#evaluation-status)
- [Claim Boundary](#claim-boundary)

---

## Why Fusion Sidekick

Most “multi-agent coding” setups either:

1. dump the whole repo on every worker, or
2. split by file list without respecting dependency structure.

Fusion Sidekick does neither. It keeps a **strong main** in charge, then:

1. builds a static dependency graph
2. isolates structural **hub** files for main/reviewer ownership
3. partitions the graph into cohesive sidekick scopes
4. runs sidekicks in **dependency-aware waves**
5. optionally calls OpenFusion / OpenRouter Fusion for panel advice

Use it when the task spans many files, unknown failing tests, architecture tradeoffs, or large refactors. Skip it for trivial single-file edits.

---

## Quick Start

```bash
git clone https://github.com/Irona-ai/fusion.git
cd fusion
python3 -m unittest discover -s tests
python3 scripts/validate_access.py
```

Expected: **4/4** tests, access score **10/10**. Then install for your harness below.

**Requirements:** Python 3.10+ · no pip packages for the MCP server · optional Codex / Claude Code · optional OpenFusion or OpenRouter for `fusion_consult`.

---

## Install in Codex

### Plugin (recommended)

```bash
codex plugin install ./plugins/fusion-sidekick
```

Then ask:

```text
Use $fusion-sidekick to plan graph-partitioned sidekick work for this task.
```

Marketplace-style local entry:

```json
{
  "name": "fusion-sidekick",
  "source": {
    "source": "local",
    "path": "./plugins/fusion-sidekick"
  },
  "policy": {
    "installation": "AVAILABLE",
    "authentication": "ON_INSTALL"
  },
  "category": "Productivity"
}
```

### Skill only

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
ln -s "$(pwd)/plugins/fusion-sidekick/skills/fusion-sidekick" \
  "${CODEX_HOME:-$HOME/.codex}/skills/fusion-sidekick"
```

### MCP only

```json
{
  "mcpServers": {
    "fusion-sidekick": {
      "command": "python3",
      "args": [
        "/absolute/path/to/fusion/plugins/fusion-sidekick/mcp/fusion_sidekick_server.py"
      ]
    }
  }
}
```

---

## Install in Claude Code

```bash
claude --plugin-dir ./plugins/fusion-sidekick
```

Then ask:

```text
Use Fusion Sidekick. First call fusion_partition_plan, then launch partition sidekicks and keep hub files for main/reviewer integration.
```

### Skill only (Claude Code / Cursor)

```bash
mkdir -p ~/.claude/skills
ln -s "$(pwd)/plugins/fusion-sidekick/skills/fusion-sidekick" \
  ~/.claude/skills/fusion-sidekick
```

Cursor: symlink into `~/.cursor/skills` or project `.cursor/skills/`.

---

## MCP Tools

| Tool | Purpose |
| --- | --- |
| `fusion_sidekick_plan` | Bounded sidekick prompts for a task |
| `fusion_partition_plan` | Dependency graph → hubs, partitions, waves, reviewer brief |
| `fusion_consult` | OpenFusion or OpenRouter Fusion panel synthesis |

### List tools

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

### Plan sidekicks

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_sidekick_plan","arguments":{"task":"Investigate failing tests in the auth module","max_sidekicks":3}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

### Graph-partitioned multi-sidekick plan

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_partition_plan","arguments":{"root_path":".","task":"Refactor API error handling without breaking tests","max_sidekicks":4}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

### Dry-run Fusion consult

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_consult","arguments":{"provider":"mock","prompt":"Compare these two implementation strategies","panel":["anthropic/claude-sonnet-4-6"],"judge":"anthropic/claude-opus-4-8"}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

---

## Configure Fusion Backends

**Local OpenFusion**

```bash
uvx --from git+https://github.com/shahar-dagan/openfusion openfusion web --no-open
export FUSION_PROVIDER=openfusion
export OPENFUSION_BASE_URL=http://localhost:8000/v1
```

**Hosted OpenRouter Fusion**

```bash
export FUSION_PROVIDER=openrouter
export OPENROUTER_API_KEY=sk-or-v1-...
```

**Offline / CI**

```bash
export FUSION_DRY_RUN=1
```

---

## Architecture

```text
                 ┌──────────────────────────────┐
                 │  Main (frontier model)       │
                 │  plan · edit · verify · answer│
                 └──────────────┬───────────────┘
                                │
              fusion_partition_plan / fusion_sidekick_plan
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
   Sidekick A              Sidekick B              Sidekick C
   (cohesive               (cohesive               (cohesive
    partition)              partition)              partition)
        │                       │                       │
        └───────────────────────┼───────────────────────┘
                                ▼
                     Reviewer / main integration
                     (hubs + cross-partition contracts)
                                │
                     optional fusion_consult
                     (OpenFusion / OpenRouter panel)
```

**Main owns:** planning, ambiguity, risky edits, hubs, final answer.  
**Sidekicks own:** bounded investigation inside a partition.  
**Reviewer owns:** reconciling reports before integration.

Protocol details: [plugins/fusion-sidekick/skills/fusion-sidekick/references/protocol.md](plugins/fusion-sidekick/skills/fusion-sidekick/references/protocol.md) · [graph-partitioning.md](plugins/fusion-sidekick/skills/fusion-sidekick/references/graph-partitioning.md)

---

## Project Structure

```text
.
├── LICENSE
├── README.md
├── .github/workflows/ci.yml
├── docs/
│   ├── access-verification.md
│   ├── estimated-key-results.md
│   ├── quality-slice-results.md
│   ├── validation-results.md
│   └── verification-plan.md
├── plugins/fusion-sidekick/
│   ├── .claude-plugin/plugin.json
│   ├── .codex-plugin/plugin.json
│   ├── .mcp.json
│   ├── agents/fusion-sidekick.md
│   ├── mcp/fusion_sidekick_server.py
│   └── skills/fusion-sidekick/
│       ├── SKILL.md
│       ├── agents/openai.yaml
│       └── references/
├── scripts/validate_access.py
└── tests/test_mcp_server.py
```

---

## Validation

```bash
python3 -m unittest discover -s tests
python3 scripts/validate_access.py
```

| Check | Result |
| --- | ---: |
| Unit tests | 4/4 |
| Access score | 10/10 |

CI runs the same checks on every push/PR ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

Optional Codex validators:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" plugins/fusion-sidekick/skills/fusion-sidekick
python3 "$CODEX_HOME/skills/.system/plugin-creator/scripts/validate_plugin.py" plugins/fusion-sidekick
```

Details: [docs/validation-results.md](docs/validation-results.md) · [docs/access-verification.md](docs/access-verification.md)

---

## Evaluation Status

The **access path is validated**. Accuracy improvement for the Fusion graph-sidekick variant is **not yet proven**.

First local quality slice on DevEval `ArXiv_digest` (naive sidekick, no partitioning):

| Variant | Tests | Cost | Duration |
| --- | ---: | ---: | ---: |
| Solo `claude-sonnet-4-6` | 34/38 | $0.257633 | 81.4s |
| + `claude-haiku-4-5` sidekick | 31/38 | $0.350880 | 140.2s |

That negative signal is why `fusion_partition_plan` exists. The next serious run should use graph partitions, hub isolation, dependency waves, and a reviewer — recommended: **Opus 4.8** main/reviewer with **Sonnet 4.6** partition sidekicks on DevEval (10) then CodeProjectEval (18).

- [docs/quality-slice-results.md](docs/quality-slice-results.md)
- [docs/estimated-key-results.md](docs/estimated-key-results.md)
- [docs/verification-plan.md](docs/verification-plan.md)

---

## Claim Boundary

**Allowed today**

> Fusion Sidekick exposes a harness-agnostic graph-partitioned multi-sidekick workflow as Skill / MCP / plugin surfaces for Codex and Claude Code, and local access checks pass.

**Not claimed yet**

> Fusion Sidekick improves DevEval or CodeProjectEval accuracy.

That requires completed benchmark runs using the `fusion_partition_plan` workflow. The Key Results pass-rate / speedup / cost table above reports published **Co-Coder** cohesion-aware partitioning results, which this package is designed to operationalize inside Fusion-style main + sidekick harnesses.
