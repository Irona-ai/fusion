# Fusion Sidekick

Harness-agnostic Fusion workflows for coding agents.

Fusion Sidekick packages a Devin-style main-plus-sidekick protocol as a portable Skill, MCP server, and plugin bundle. The goal is to make Fusion usable from Codex CLI, Claude Code, and any other harness that can read a skill or connect to a stdio MCP server.

## What It Provides

- A Codex-compatible skill at `plugins/fusion-sidekick/skills/fusion-sidekick/`
- A Claude Code sidekick agent prompt at `plugins/fusion-sidekick/agents/fusion-sidekick.md`
- Codex and Claude plugin manifests over the same shared files
- A dependency-free stdio MCP server with three tools:
  - `fusion_sidekick_plan`: create bounded sidekick prompts
  - `fusion_partition_plan`: build a static dependency graph and create graph-partitioned multi-sidekick work
  - `fusion_consult`: call local OpenFusion or hosted OpenRouter Fusion for panel-synthesized advice

The protocol keeps the strong main model responsible for planning, final edits, verification, and the user-facing answer. Sidekicks are bounded workers. For larger repos, `fusion_partition_plan` adds Co-Coder-style static dependency analysis, hub isolation, graph partitioning, dependency-aware execution waves, and a reviewer pass.

## Repo Structure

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
├── plugins/
│   └── fusion-sidekick/
│       ├── .claude-plugin/plugin.json
│       ├── .codex-plugin/plugin.json
│       ├── .mcp.json
│       ├── agents/fusion-sidekick.md
│       ├── mcp/fusion_sidekick_server.py
│       └── skills/fusion-sidekick/
│           ├── SKILL.md
│           ├── agents/openai.yaml
│           └── references/
├── scripts/
│   └── validate_access.py
└── tests/
    └── test_mcp_server.py
```

## Requirements

- Python 3.10+
- No Python package install is required for the MCP server or tests.
- Optional: Codex or Claude Code for harness-level use.
- Optional: OpenFusion or OpenRouter credentials for `fusion_consult`.

## Quick Start

```bash
git clone https://github.com/Irona-ai/fusion.git
cd fusion
python3 -m unittest discover -s tests
python3 scripts/validate_access.py
```

Then install the plugin for your harness below.

## Install In Codex

### Option A: Use As A Local Plugin

From the repo root, point Codex at the plugin directory:

```bash
codex plugin install ./plugins/fusion-sidekick
```

Then start Codex in a repo and ask:

```text
Use $fusion-sidekick to plan graph-partitioned sidekick work for this task.
```

If your Codex setup uses a marketplace file instead of direct local install, add an entry with this source path:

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

### Option B: Install Only The Skill

Copy or symlink the skill into your Codex skills directory:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
ln -s "$(pwd)/plugins/fusion-sidekick/skills/fusion-sidekick" \
  "${CODEX_HOME:-$HOME/.codex}/skills/fusion-sidekick"
```

Then ask Codex to use `$fusion-sidekick`. Pair this with Option C if you also want the MCP tools.

### Option C: Use Only The MCP Server

Add this server to the harness MCP config, adjusting the path to your clone:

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

## Install In Claude Code

Use the plugin directory directly:

```bash
claude --plugin-dir ./plugins/fusion-sidekick
```

Then ask Claude Code to use the sidekick agent or MCP tools:

```text
Use Fusion Sidekick. First call fusion_partition_plan, then launch partition sidekicks and keep hub files for main/reviewer integration.
```

For a direct MCP-only setup, add `plugins/fusion-sidekick/.mcp.json` to your Claude Code MCP configuration, or copy the server entry from the Codex MCP example above.

### Skill-Only Install For Claude Code / Cursor

If you only want the skill procedure without the full plugin:

```bash
mkdir -p ~/.claude/skills
ln -s "$(pwd)/plugins/fusion-sidekick/skills/fusion-sidekick" \
  ~/.claude/skills/fusion-sidekick
```

Cursor users can likewise symlink into `~/.cursor/skills` or project `.cursor/skills/`.

## Use The MCP Tools Manually

List tools:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

Create a simple sidekick plan:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_sidekick_plan","arguments":{"task":"Investigate failing tests in the auth module","max_sidekicks":3}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

Create a graph-partitioned multi-sidekick plan:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_partition_plan","arguments":{"root_path":".","task":"Refactor API error handling without breaking tests","max_sidekicks":4}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

Dry-run a Fusion consultation request:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"fusion_consult","arguments":{"provider":"mock","prompt":"Compare these two implementation strategies","panel":["anthropic/claude-sonnet-4-6"],"judge":"anthropic/claude-opus-4-8"}}}' \
  | python3 plugins/fusion-sidekick/mcp/fusion_sidekick_server.py
```

## Configure Fusion Backends

Local OpenFusion:

```bash
uvx --from git+https://github.com/shahar-dagan/openfusion openfusion web --no-open
export FUSION_PROVIDER=openfusion
export OPENFUSION_BASE_URL=http://localhost:8000/v1
```

Hosted OpenRouter Fusion:

```bash
export FUSION_PROVIDER=openrouter
export OPENROUTER_API_KEY=sk-or-v1-...
```

Offline testing:

```bash
export FUSION_DRY_RUN=1
```

## Validate Before Pushing

Run from the repo root:

```bash
python3 -m unittest discover -s tests
python3 scripts/validate_access.py
```

Expected current result:

- Unit tests: `4/4`
- Access score: `10/10`

GitHub Actions runs the same checks on every push/PR via [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

Optional Codex-local validators:

```bash
python3 "$CODEX_HOME/skills/.system/skill-creator/scripts/quick_validate.py" plugins/fusion-sidekick/skills/fusion-sidekick
python3 "$CODEX_HOME/skills/.system/plugin-creator/scripts/validate_plugin.py" plugins/fusion-sidekick
```

Latest validation details are in [docs/validation-results.md](docs/validation-results.md).

## Push To GitHub

```bash
git add .
git commit -m "Initial Fusion Sidekick skill, MCP server, and plugin package"
gh repo create fusion --public --source=. --remote=origin --push
```

Or create the empty GitHub repo first, then:

```bash
git remote add origin git@github.com:<your-org>/fusion.git
git add .
git commit -m "Initial Fusion Sidekick skill, MCP server, and plugin package"
git push -u origin main
```

## Evaluation Status

The package access path is validated. Accuracy improvement is not yet proven.

The first local quality slice on DevEval `ArXiv_digest` was negative for naive sidekick delegation:

- Solo `claude-sonnet-4-6`: `34/38` tests, `$0.257633`, `81.4s`
- `claude-sonnet-4-6` plus `claude-haiku-4-5` sidekick: `31/38` tests, `$0.350880`, `140.2s`

That result is why the repo now includes `fusion_partition_plan`: the next real benchmark should test graph partitions, hub isolation, dependency waves, and reviewer integration rather than simply adding more sidekicks.

See:

- [docs/quality-slice-results.md](docs/quality-slice-results.md)
- [docs/estimated-key-results.md](docs/estimated-key-results.md)
- [docs/verification-plan.md](docs/verification-plan.md)

## Claim Boundary

Allowed today:

> Fusion Sidekick exposes a harness-agnostic graph-partitioned multi-sidekick workflow as Skill/MCP/plugin surfaces for Codex and Claude Code, and local access checks pass.

Not claimed yet:

> Fusion Sidekick improves DevEval or CodeProjectEval accuracy.

That requires completed benchmark runs using the new `fusion_partition_plan` workflow.
