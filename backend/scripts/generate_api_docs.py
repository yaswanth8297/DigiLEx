"""Generate docs/API.md from the FastAPI OpenAPI schema.

Run from backend/:
    python scripts/generate_api_docs.py
"""

import json
import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
OUTPUT_PATH = REPO_ROOT / "docs" / "API.md"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


def _format_ref(schema: dict[str, Any] | None) -> str:
    if not schema:
        return "—"
    if "$ref" in schema:
        ref = str(schema["$ref"])
        return f"`{ref.rsplit('/', 1)[-1]}`"
    schema_type = schema.get("type")
    if schema_type == "array":
        items = schema.get("items")
        return f"array of {_format_ref(items if isinstance(items, dict) else None)}"
    if "anyOf" in schema and isinstance(schema["anyOf"], list):
        parts = [_format_ref(part) for part in schema["anyOf"] if isinstance(part, dict)]
        return " | ".join(parts)
    if schema_type:
        return f"`{schema_type}`"
    return "object"


def _render_endpoint(path: str, method: str, spec: dict[str, Any]) -> list[str]:
    lines: list[str] = [f"### `{method.upper()} {path}`", ""]
    summary = spec.get("summary")
    description = spec.get("description")
    if summary:
        lines.append(f"**{summary}**")
        lines.append("")
    if description:
        lines.append(description.strip())
        lines.append("")

    requires_auth = bool(spec.get("security"))
    lines.append(f"- **Auth:** {'Bearer JWT' if requires_auth else 'Public'}")

    params = spec.get("parameters", [])
    if params:
        param_names = ", ".join(
            f"`{p['name']}` ({p['in']}{', required' if p.get('required') else ''})"
            for p in params
        )
        lines.append(f"- **Parameters:** {param_names}")

    request_body = spec.get("requestBody")
    if isinstance(request_body, dict):
        content = request_body.get("content", {})
        if isinstance(content, dict):
            body_types = ", ".join(
                f"`{media}` → {_format_ref(meta.get('schema'))}"
                for media, meta in content.items()
                if isinstance(meta, dict)
            )
            if body_types:
                lines.append(f"- **Request body:** {body_types}")

    responses = spec.get("responses", {})
    if isinstance(responses, dict) and responses:
        lines.append("- **Responses:**")
        for status_code, resp_meta in responses.items():
            if not isinstance(resp_meta, dict):
                continue
            desc = resp_meta.get("description", "")
            resp_content = resp_meta.get("content", {})
            schema_label = ""
            if isinstance(resp_content, dict) and "application/json" in resp_content:
                json_meta = resp_content["application/json"]
                if isinstance(json_meta, dict):
                    schema_label = f" ({_format_ref(json_meta.get('schema'))})"
            lines.append(f"  - `{status_code}`: {desc}{schema_label}")

    lines.append("")
    return lines


def build_markdown(openapi_schema: dict[str, Any]) -> str:
    """Render a readable Markdown API reference from an OpenAPI dictionary."""
    info = openapi_schema.get("info", {})
    title = info.get("title", "DigiLEx API")
    version = info.get("version", "0.0.0")

    lines: list[str] = [
        f"# {title} Contract",
        "",
        "> **Generated file.** Do not edit by hand.",
        "> Regenerate with: `cd backend && python scripts/generate_api_docs.py`",
        "",
        f"- **Version:** `{version}`",
        "- **Base path:** `/api/v1`",
        "- **OpenAPI:** `/openapi.json` (interactive Swagger UI at `/docs`)",
        "",
        "## Standard Error Shape",
        "",
        "All error responses use one JSON envelope:",
        "",
        "```json",
        "{",
        '  "error": {',
        '    "code": "STRING_CODE",',
        '    "message": "Human-readable error message"',
        "  }",
        "}",
        "```",
        "",
        "## Endpoints",
        "",
    ]

    paths = openapi_schema.get("paths", {})
    for path in sorted(paths):
        methods = paths[path]
        if not isinstance(methods, dict):
            continue
        for method in ("get", "post", "put", "patch", "delete"):
            if method in methods and isinstance(methods[method], dict):
                lines.extend(_render_endpoint(path, method, methods[method]))

    components = openapi_schema.get("components", {}).get("schemas", {})
    if isinstance(components, dict) and components:
        lines.extend(["## Schemas", ""])
        for name in sorted(components):
            schema = components[name]
            if not isinstance(schema, dict):
                continue
            lines.append(f"### `{name}`")
            lines.append("")
            props = schema.get("properties", {})
            required = set(schema.get("required", []))
            if isinstance(props, dict) and props:
                lines.append("| Field | Type | Required |")
                lines.append("| --- | --- | --- |")
                for field_name, field_schema in props.items():
                    if not isinstance(field_schema, dict):
                        continue
                    req_flag = "yes" if field_name in required else "no"
                    lines.append(f"| `{field_name}` | {_format_ref(field_schema)} | {req_flag} |")
                lines.append("")
            else:
                lines.append(f"Type: {_format_ref(schema)}")
                lines.append("")

    lines.extend(
        [
            "## Raw OpenAPI Schema",
            "",
            "<details>",
            "<summary>Click to expand OpenAPI JSON</summary>",
            "",
            "```json",
            json.dumps(openapi_schema, indent=2, sort_keys=True),
            "```",
            "",
            "</details>",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    """Write docs/API.md from the current FastAPI application schema."""
    schema = app.openapi()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(build_markdown(schema), encoding="utf-8")
    print(f"Generated {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
