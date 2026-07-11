# Harness Adapters

## Codex

Use the Codex plugin manifest at `.codex-plugin/plugin.json`. The skill loads as `fusion-sidekick`, and the optional MCP server exposes:

- `fusion_sidekick_plan`: deterministic sidekick task prompt generation.
- `fusion_partition_plan`: deterministic static dependency graph planner for multiple sidekicks.
- `fusion_consult`: OpenFusion/OpenRouter-backed panel consultation.

Environment variables for the MCP server:

- `FUSION_PROVIDER`: `openfusion`, `openrouter`, or `mock`.
- `OPENFUSION_BASE_URL`: default `http://localhost:8000/v1`.
- `OPENFUSION_API_KEY`: optional bearer token for a protected OpenFusion gateway.
- `OPENROUTER_API_KEY`: required for hosted OpenRouter Fusion.
- `FUSION_MODEL`: default `openfusion` for OpenFusion, `openrouter/fusion` for OpenRouter.
- `FUSION_TIMEOUT_SECONDS`: default `120`.
- `FUSION_DRY_RUN`: set to `1` to return the request body without calling a provider.

## Claude Code

Use the Claude plugin manifest at `.claude-plugin/plugin.json`. The same `skills/`, `agents/`, and `.mcp.json` directories are intentionally shared.

For quick local testing:

```bash
claude --plugin-dir ./plugins/fusion-sidekick
```

The sidekick agent prompt lives at `agents/fusion-sidekick.md`. Mention that agent or use the skill to drive a main-plus-sidekick workflow.

For multi-file work, call `fusion_partition_plan` first, then launch Claude Code sidekick agents from the returned partition prompts. Use the main Claude Code session as the main/reviewer owner for hub files and final integration.

## OpenFusion

OpenFusion is an OpenAI-compatible proxy. Start it separately:

```bash
uvx --from git+https://github.com/shahar-dagan/openfusion openfusion web --no-open
```

Then point the MCP server at it:

```bash
export FUSION_PROVIDER=openfusion
export OPENFUSION_BASE_URL=http://localhost:8000/v1
```

The MCP server sends `model: "openfusion"` and optional per-request `openfusion` overrides for `preset`, `panel`, `judge`, and `tools.web_search`.

## OpenRouter Fusion

Use this when you want hosted panel synthesis:

```bash
export FUSION_PROVIDER=openrouter
export OPENROUTER_API_KEY=sk-or-v1-...
```

The MCP server sends `model: "openrouter/fusion"` and maps `panel` and `judge` to the OpenRouter Fusion plugin fields.

## No MCP Or Subagents

When a harness cannot launch subagents or MCP tools, use the skill as a procedure:

1. Manually split independent investigations.
2. If possible, mimic `fusion_partition_plan` by listing imports, hub files, and cohesive areas.
3. Run each investigation in a separate context if possible.
4. Paste reports back to the main agent.
5. Let the main agent verify, edit, and test.
