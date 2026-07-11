#!/usr/bin/env python3
"""Minimal stdio MCP server for Fusion Sidekick.

The server intentionally uses only the Python standard library so it can run
inside Codex, Claude Code, or another harness without a package install.
"""

from __future__ import annotations

import ast
import fnmatch
import json
import os
import sys
import textwrap
import urllib.error
import urllib.request
from collections import defaultdict, deque
from typing import Any


SERVER_NAME = "fusion-sidekick"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2024-11-05"
USE_FRAMING = False


def _read_messages() -> Any:
    global USE_FRAMING
    stream = sys.stdin.buffer
    while True:
        line = stream.readline()
        if not line:
            return
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(b"content-length:"):
            USE_FRAMING = True
            try:
                length = int(stripped.split(b":", 1)[1].strip())
            except ValueError:
                continue
            while True:
                header_line = stream.readline()
                if header_line in (b"\r\n", b"\n", b""):
                    break
            body = stream.read(length)
            if body:
                yield json.loads(body.decode("utf-8"))
            continue
        yield json.loads(line.decode("utf-8"))


def _write(message: dict[str, Any]) -> None:
    encoded = json.dumps(message, separators=(",", ":")).encode("utf-8")
    if USE_FRAMING:
        sys.stdout.buffer.write(b"Content-Length: " + str(len(encoded)).encode("ascii") + b"\r\n\r\n")
        sys.stdout.buffer.write(encoded)
    else:
        sys.stdout.buffer.write(encoded + b"\n")
    sys.stdout.buffer.flush()


def _result(request_id: Any, result: dict[str, Any]) -> None:
    _write({"jsonrpc": "2.0", "id": request_id, "result": result})


def _error(request_id: Any, code: int, message: str) -> None:
    _write({"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}})


def _tool_result(request_id: Any, text: str, is_error: bool = False) -> None:
    _result(request_id, {"content": [{"type": "text", "text": text}], "isError": is_error})


def _tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "fusion_sidekick_plan",
            "description": "Split a coding task into bounded sidekick prompts using the Fusion Sidekick report protocol.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "task": {"type": "string", "description": "User task or repo problem to split."},
                    "areas": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional explicit independent areas to delegate.",
                    },
                    "max_sidekicks": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 8,
                        "default": 4,
                    },
                    "allow_edits": {
                        "type": "boolean",
                        "default": False,
                        "description": "Whether sidekicks may edit files. Default is read-only.",
                    },
                },
                "required": ["task"],
                "additionalProperties": False,
            },
        },
        {
            "name": "fusion_consult",
            "description": "Ask an OpenFusion or OpenRouter Fusion backend for panel-synthesized advice without mutating the workspace.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "Question for the fusion backend."},
                    "context": {"type": "string", "description": "Optional concise workspace or decision context."},
                    "provider": {
                        "type": "string",
                        "enum": ["openfusion", "openrouter", "mock"],
                        "description": "Backend override. Defaults to FUSION_PROVIDER or openfusion.",
                    },
                    "preset": {"type": "string", "description": "OpenFusion preset such as quality or budget."},
                    "panel": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional analysis model list.",
                    },
                    "judge": {"type": "string", "description": "Optional synthesis/judge model."},
                    "model": {"type": "string", "description": "Top-level model slug override."},
                    "max_tokens": {"type": "integer", "minimum": 64, "maximum": 8192, "default": 1200},
                    "web_search": {"type": "boolean", "default": False},
                    "timeout_seconds": {"type": "integer", "minimum": 5, "maximum": 600},
                    "dry_run": {"type": "boolean", "default": False},
                },
                "required": ["prompt"],
                "additionalProperties": False,
            },
        },
        {
            "name": "fusion_partition_plan",
            "description": "Build a static Python dependency graph and create a Co-Coder-style multi-sidekick schedule.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "root_path": {
                        "type": "string",
                        "description": "Repository or package root. Defaults to the current working directory.",
                    },
                    "task": {
                        "type": "string",
                        "description": "User task to embed in the sidekick prompts.",
                    },
                    "max_sidekicks": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 12,
                        "default": 4,
                    },
                    "include_globs": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional file globs relative to root. Defaults to all Python files.",
                    },
                    "exclude_globs": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional extra exclusion globs relative to root.",
                    },
                    "format": {
                        "type": "string",
                        "enum": ["text", "json"],
                        "default": "text",
                    },
                },
                "required": ["task"],
                "additionalProperties": False,
            },
        },
    ]


def _derive_areas(task: str, max_sidekicks: int) -> list[str]:
    areas: list[str] = []
    for raw in task.splitlines():
        item = raw.strip().lstrip("-*0123456789. )\t").strip()
        if 8 <= len(item) <= 120 and item.lower() != task.lower():
            areas.append(item)
    if not areas:
        lowered = task.lower()
        if any(token in lowered for token in ("test", "failing", "error", "traceback", "ci")):
            areas.append("Inspect the failing test, error, or log signal")
        if any(token in lowered for token in ("architecture", "design", "refactor", "harness")):
            areas.append("Map the relevant architecture and integration boundaries")
        if any(token in lowered for token in ("eval", "benchmark", "deveval", "draco", "codeprojecteval")):
            areas.append("Identify the evaluation setup, metrics, and likely blockers")
        areas.append("Locate the smallest relevant code and docs for the task")
    deduped: list[str] = []
    for area in areas:
        if area not in deduped:
            deduped.append(area)
    return deduped[:max_sidekicks]


def _fusion_sidekick_plan(args: dict[str, Any]) -> str:
    task = str(args["task"]).strip()
    max_sidekicks = int(args.get("max_sidekicks") or 4)
    explicit_areas = args.get("areas") or []
    areas = [str(area).strip() for area in explicit_areas if str(area).strip()]
    if not areas:
        areas = _derive_areas(task, max_sidekicks)
    else:
        areas = areas[:max_sidekicks]
    allowed = "read, run focused safe commands, edit only the named scope" if args.get("allow_edits") else "read, search, run focused safe commands"
    disallowed = "delete files, commit, push, broaden scope, make final decisions"

    blocks = ["Fusion Sidekick delegation plan", "", f"Main task: {task}", ""]
    for index, area in enumerate(areas, start=1):
        prompt = f"""
        SIDEKICK TASK {index}: {area}

        Goal:
        Investigate this area for the main Fusion workflow and return evidence the main agent can verify.

        Constraints:
        - Allowed actions: {allowed}.
        - Disallowed actions: {disallowed}.
        - Inspect the smallest useful scope.
        - Return ESCALATE_TO_MAIN if the issue becomes broad, risky, or cross-cutting.

        Report exactly:
        STATUS: OK | BLOCKED | ESCALATE_TO_MAIN
        SCOPE: files, commands, or sources inspected
        FINDINGS: concise bullets with evidence
        RISKS: uncertainty, missing coverage, or likely failure modes
        RECOMMENDATION: one concrete next step for the main agent
        """
        blocks.append(textwrap.dedent(prompt).strip())
        blocks.append("")
    blocks.append("Main agent: verify sidekick claims before editing and keep final responsibility.")
    return "\n".join(blocks)


def _safe_root(root_path: str | None) -> str:
    root = os.path.abspath(root_path or os.getcwd())
    if not os.path.isdir(root):
        raise ValueError(f"root_path is not a directory: {root}")
    return root


def _is_excluded(relative_path: str, exclude_globs: list[str]) -> bool:
    defaults = [
        ".git/*",
        ".venv/*",
        "venv/*",
        "__pycache__/*",
        "node_modules/*",
        "dist/*",
        "build/*",
        ".mypy_cache/*",
        ".pytest_cache/*",
    ]
    return any(fnmatch.fnmatch(relative_path, pattern) for pattern in defaults + exclude_globs)


def _module_name(root: str, path: str) -> str:
    relative = os.path.relpath(path, root)
    stem = relative[:-3].replace(os.sep, ".")
    if stem.endswith(".__init__"):
        stem = stem[: -len(".__init__")]
    return stem


def _collect_python_files(root: str, include_globs: list[str], exclude_globs: list[str]) -> tuple[list[str], dict[str, str]]:
    files: list[str] = []
    module_to_file: dict[str, str] = {}
    includes = include_globs or ["**/*.py", "*.py"]
    for current, dirs, filenames in os.walk(root):
        rel_dir = os.path.relpath(current, root)
        dirs[:] = [
            directory
            for directory in dirs
            if not _is_excluded(os.path.normpath(os.path.join(rel_dir, directory, "*")), exclude_globs)
        ]
        for filename in filenames:
            if not filename.endswith(".py"):
                continue
            path = os.path.join(current, filename)
            relative = os.path.relpath(path, root)
            if _is_excluded(relative, exclude_globs):
                continue
            if not any(fnmatch.fnmatch(relative, pattern) for pattern in includes):
                continue
            files.append(relative)
            module_to_file[_module_name(root, path)] = relative
    return sorted(files), module_to_file


def _resolve_import(module: str, module_to_file: dict[str, str]) -> str | None:
    parts = module.split(".")
    for index in range(len(parts), 0, -1):
        candidate = ".".join(parts[:index])
        if candidate in module_to_file:
            return module_to_file[candidate]
    return None


def _imports_for_file(root: str, relative_path: str, module_to_file: dict[str, str]) -> set[str]:
    path = os.path.join(root, relative_path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=relative_path)
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                target = _resolve_import(alias.name, module_to_file)
                if target and target != relative_path:
                    imports.add(target)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            if node.module:
                target = _resolve_import(node.module, module_to_file)
                if target and target != relative_path:
                    imports.add(target)
    return imports


def _weak_components(files: list[str], graph: dict[str, set[str]], reverse: dict[str, set[str]]) -> list[list[str]]:
    seen: set[str] = set()
    components: list[list[str]] = []
    for file_path in files:
        if file_path in seen:
            continue
        queue: deque[str] = deque([file_path])
        seen.add(file_path)
        component: list[str] = []
        while queue:
            current = queue.popleft()
            component.append(current)
            for neighbor in graph.get(current, set()) | reverse.get(current, set()):
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        components.append(sorted(component))
    return sorted(components, key=lambda group: (-len(group), group[0] if group else ""))


def _partition_components(components: list[list[str]], max_sidekicks: int) -> list[list[str]]:
    partitions: list[list[str]] = [[] for _ in range(max_sidekicks)]
    sizes = [0 for _ in range(max_sidekicks)]
    for component in components:
        index = min(range(max_sidekicks), key=lambda item: sizes[item])
        partitions[index].extend(component)
        sizes[index] += len(component)
    return [sorted(partition) for partition in partitions if partition]


def _dependency_waves(partitions: list[list[str]], graph: dict[str, set[str]]) -> list[list[int]]:
    file_to_partition = {
        file_path: index
        for index, partition in enumerate(partitions)
        for file_path in partition
    }
    deps: dict[int, set[int]] = {index: set() for index in range(len(partitions))}
    outgoing: dict[int, set[int]] = {index: set() for index in range(len(partitions))}
    for source, targets in graph.items():
        source_index = file_to_partition.get(source)
        if source_index is None:
            continue
        for target in targets:
            target_index = file_to_partition.get(target)
            if target_index is not None and target_index != source_index:
                deps[source_index].add(target_index)
                outgoing[target_index].add(source_index)
    ready = deque(sorted(index for index, needed in deps.items() if not needed))
    waves: list[list[int]] = []
    emitted: set[int] = set()
    while ready:
        wave = sorted({ready.popleft() for _ in range(len(ready))} or set())
        if not wave:
            break
        waves.append(wave)
        for index in wave:
            emitted.add(index)
            for dependent in outgoing[index]:
                deps[dependent].discard(index)
                if not deps[dependent] and dependent not in emitted and dependent not in ready:
                    ready.append(dependent)
    remainder = sorted(set(range(len(partitions))) - emitted)
    if remainder:
        waves.append(remainder)
    return waves


def _fusion_partition_payload(args: dict[str, Any]) -> dict[str, Any]:
    root = _safe_root(args.get("root_path"))
    task = str(args["task"]).strip()
    max_sidekicks = int(args.get("max_sidekicks") or 4)
    include_globs = [str(item) for item in args.get("include_globs") or []]
    exclude_globs = [str(item) for item in args.get("exclude_globs") or []]
    files, module_to_file = _collect_python_files(root, include_globs, exclude_globs)
    graph: dict[str, set[str]] = {file_path: set() for file_path in files}
    reverse: dict[str, set[str]] = defaultdict(set)
    for file_path in files:
        graph[file_path] = _imports_for_file(root, file_path, module_to_file)
        for target in graph[file_path]:
            reverse[target].add(file_path)
    ranked = sorted(
        files,
        key=lambda file_path: (-(len(graph.get(file_path, set())) + len(reverse.get(file_path, set()))), file_path),
    )
    hub_count = min(len(ranked), max(1, max_sidekicks // 2))
    hubs = ranked[:hub_count]
    components = _weak_components(files, graph, reverse)
    partitions = _partition_components(components, max_sidekicks)
    waves = _dependency_waves(partitions, graph)
    partition_payload = []
    for index, partition in enumerate(partitions, start=1):
        inbound = sorted({dep for file_path in partition for dep in graph.get(file_path, set()) if dep not in partition})
        outbound = sorted({user for file_path in partition for user in reverse.get(file_path, set()) if user not in partition})
        prompt = textwrap.dedent(
            f"""
            SIDEKICK PARTITION {index}

            Task:
            {task}

            Scope:
            {chr(10).join("- " + file_path for file_path in partition[:40])}

            Dependency notes:
            - Imports outside this partition: {", ".join(inbound[:12]) or "none"}
            - Imported by outside files: {", ".join(outbound[:12]) or "none"}

            Instructions:
            - Work only inside this partition unless you return ESCALATE_TO_MAIN.
            - Treat hub files and cross-partition contracts as main/reviewer-owned.
            - Return evidence, patch sketch, and test suggestions; do not make final integration decisions.

            Report exactly:
            STATUS: OK | BLOCKED | ESCALATE_TO_MAIN
            SCOPE: files and commands inspected
            FINDINGS: concise bullets with evidence
            RISKS: cross-partition or hub-file concerns
            RECOMMENDATION: one next action for the main agent
            """
        ).strip()
        partition_payload.append(
            {
                "id": f"partition-{index}",
                "files": partition,
                "imports_outside_partition": inbound,
                "imported_by_outside_partition": outbound,
                "prompt": prompt,
            }
        )
    return {
        "root_path": root,
        "task": task,
        "file_count": len(files),
        "hubs": hubs,
        "partitions": partition_payload,
        "dependency_waves": [[f"partition-{index + 1}" for index in wave] for wave in waves],
        "reviewer_task": (
            "Review hub files and cross-partition contracts after sidekick reports. "
            "Verify conflicts directly before the main agent integrates patches."
        ),
        "main_integration_notes": [
            "Main owns final edits, verification, and user-facing answer.",
            "Run hub/contract changes before broad parallel edits when possible.",
            "Treat sidekick findings as advisory until verified against files or tests.",
        ],
    }


def _fusion_partition_plan(args: dict[str, Any]) -> str:
    payload = _fusion_partition_payload(args)
    if args.get("format") == "json":
        return json.dumps(payload, indent=2)
    blocks = [
        "Fusion graph-partitioned multi-sidekick plan",
        "",
        f"Root: {payload['root_path']}",
        f"Task: {payload['task']}",
        f"Python files scanned: {payload['file_count']}",
        "",
        "Structural hub files:",
    ]
    blocks.extend(f"- {hub}" for hub in payload["hubs"])
    blocks.extend(["", "Dependency-aware execution waves:"])
    for index, wave in enumerate(payload["dependency_waves"], start=1):
        blocks.append(f"- Wave {index}: {', '.join(wave)}")
    blocks.extend(["", "Sidekick partitions:"])
    for partition in payload["partitions"]:
        blocks.append("")
        blocks.append(partition["prompt"])
    blocks.extend(["", f"Reviewer: {payload['reviewer_task']}"])
    blocks.append("Main: " + " ".join(payload["main_integration_notes"]))
    return "\n".join(blocks)


def _endpoint_for(provider: str, args: dict[str, Any]) -> tuple[str, str, str]:
    model_override = args.get("model")
    if provider == "openrouter":
        base = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
        key = os.getenv("OPENROUTER_API_KEY", "")
        model = str(model_override or os.getenv("FUSION_MODEL") or "openrouter/fusion")
    else:
        base = os.getenv("OPENFUSION_BASE_URL", "http://localhost:8000/v1").rstrip("/")
        key = os.getenv("OPENFUSION_API_KEY", "local-dev")
        model = str(model_override or os.getenv("FUSION_MODEL") or "openfusion")
    if base.endswith("/chat/completions"):
        url = base
    else:
        url = base + "/chat/completions"
    return url, key, model


def _build_body(provider: str, args: dict[str, Any]) -> dict[str, Any]:
    prompt = str(args["prompt"]).strip()
    context = str(args.get("context") or "").strip()
    user_text = prompt if not context else f"Context:\n{context}\n\nQuestion:\n{prompt}"
    _, _, model = _endpoint_for(provider, args)
    max_tokens = int(args.get("max_tokens") or 1200)
    body: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": user_text}],
        "stream": False,
        "max_tokens": max_tokens,
    }
    panel = args.get("panel") or []
    judge = args.get("judge")
    if provider == "openrouter":
        plugin: dict[str, Any] = {"id": "fusion"}
        if judge:
            plugin["model"] = judge
        if panel:
            plugin["analysis_models"] = panel
        if len(plugin) > 1:
            body["plugins"] = [plugin]
    else:
        override: dict[str, Any] = {}
        if args.get("preset"):
            override["preset"] = args["preset"]
        if panel:
            override["panel"] = panel
        if judge:
            override["judge"] = judge
        if args.get("web_search"):
            override["tools"] = {"web_search": True}
        if max_tokens:
            override["max_tokens"] = max_tokens
        if override:
            body["openfusion"] = override
    return body


def _extract_answer(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        return json.dumps(payload, indent=2)
    first = choices[0]
    message = first.get("message") or {}
    content = message.get("content")
    if content:
        return str(content)
    text = first.get("text")
    if text:
        return str(text)
    return json.dumps(payload, indent=2)


def _fusion_consult(args: dict[str, Any]) -> str:
    provider = str(args.get("provider") or os.getenv("FUSION_PROVIDER") or "openfusion").lower()
    if provider not in {"openfusion", "openrouter", "mock"}:
        raise ValueError("provider must be openfusion, openrouter, or mock")
    body = _build_body("openrouter" if provider == "openrouter" else "openfusion", args)
    if provider == "mock" or args.get("dry_run") or os.getenv("FUSION_DRY_RUN") == "1":
        return "DRY RUN fusion_consult request:\n" + json.dumps(body, indent=2)

    url, api_key, _ = _endpoint_for(provider, args)
    if provider == "openrouter" and not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is required for provider=openrouter")
    timeout = int(args.get("timeout_seconds") or os.getenv("FUSION_TIMEOUT_SECONDS") or 120)
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{provider} returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"could not reach {provider} at {url}: {exc.reason}") from exc
    answer = _extract_answer(payload)
    usage = payload.get("usage")
    if usage:
        answer += "\n\nUsage:\n" + json.dumps(usage, indent=2)
    return answer


def _handle_tool_call(request_id: Any, params: dict[str, Any]) -> None:
    name = params.get("name")
    args = params.get("arguments") or {}
    try:
        if name == "fusion_sidekick_plan":
            _tool_result(request_id, _fusion_sidekick_plan(args))
        elif name == "fusion_consult":
            _tool_result(request_id, _fusion_consult(args))
        elif name == "fusion_partition_plan":
            _tool_result(request_id, _fusion_partition_plan(args))
        else:
            _tool_result(request_id, f"Unknown tool: {name}", is_error=True)
    except Exception as exc:  # Keep MCP tool errors structured for the host agent.
        _tool_result(request_id, f"{type(exc).__name__}: {exc}", is_error=True)


def _handle(message: dict[str, Any]) -> None:
    method = message.get("method")
    request_id = message.get("id")
    if request_id is None:
        return
    if method == "initialize":
        _result(
            request_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )
    elif method == "ping":
        _result(request_id, {})
    elif method == "tools/list":
        _result(request_id, {"tools": _tools()})
    elif method == "tools/call":
        _handle_tool_call(request_id, message.get("params") or {})
    elif method in {"resources/list", "prompts/list"}:
        _result(request_id, {"resources": []} if method == "resources/list" else {"prompts": []})
    else:
        _error(request_id, -32601, f"Method not found: {method}")


def main() -> None:
    try:
        for message in _read_messages():
            _handle(message)
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
