#!/usr/bin/env python3
"""Local stdio MCP server for mAI.Priority.

Reads MAIPRIORITY_TOKEN and MAIPRIORITY_API_BASE (default https://app.maipriority.com)
and calls /api/v1. Twenty-one tools. No approve or reject tool. Never returns the token.
Does not shell out, read .env, or open hosts other than the configured API base.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://app.maipriority.com"

TOOLS = [
    {
        "name": "whoami",
        "description": "Return the token identity from GET /api/v1/me.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_projects",
        "description": "List projects (initiatives) the token can see.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_project",
        "description": "Get one thin project card and its stored repo_url.",
        "inputSchema": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_plan",
        "description": "Get intake, overview, architecture Mermaid, WSJF inputs, score, and readiness.",
        "inputSchema": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_tasks",
        "description": "List tasks on a project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_task",
        "description": "Get one task, including notes and estimates.",
        "inputSchema": {
            "type": "object",
            "properties": {"task_id": {"type": "integer"}},
            "required": ["task_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_documents",
        "description": "List documents on a project. Set include_content to fetch markdown.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "include_content": {"type": "boolean"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_document",
        "description": "Get one document, including markdown and updated_at.",
        "inputSchema": {
            "type": "object",
            "properties": {"doc_id": {"type": "integer"}},
            "required": ["doc_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_estimates",
        "description": "Get project and task estimates.",
        "inputSchema": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_requirements",
        "description": "List requirements on a project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_requirement",
        "description": "Get one requirement.",
        "inputSchema": {
            "type": "object",
            "properties": {"requirement_id": {"type": "integer"}},
            "required": ["requirement_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_risks",
        "description": "List risks on a project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_risk",
        "description": "Get one risk.",
        "inputSchema": {
            "type": "object",
            "properties": {"risk_id": {"type": "integer"}},
            "required": ["risk_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_decisions",
        "description": "List decisions on a project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_decision",
        "description": "Get one decision.",
        "inputSchema": {
            "type": "object",
            "properties": {"decision_id": {"type": "integer"}},
            "required": ["decision_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_test_cases",
        "description": "List test cases on a project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_test_case",
        "description": "Get one test case.",
        "inputSchema": {
            "type": "object",
            "properties": {"test_case_id": {"type": "integer"}},
            "required": ["test_case_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_milestones",
        "description": "List milestones on a project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "required": ["project_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_proposal",
        "description": "Store a pending proposal. Does not apply writes. A person must approve in the app.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "project_id": {"type": "integer"},
                "ops": {"type": "array"},
                "idempotency_key": {"type": "string"},
            },
            "required": ["ops"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_proposals",
        "description": "List the caller's pending and recent proposals.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_proposal",
        "description": "Get one proposal and its status. Never approves.",
        "inputSchema": {
            "type": "object",
            "properties": {"proposal_id": {"type": "integer"}},
            "required": ["proposal_id"],
            "additionalProperties": False,
        },
    },
]


def _base() -> str:
    return (os.environ.get("MAIPRIORITY_API_BASE") or DEFAULT_BASE).rstrip("/")


def _token() -> str:
    token = os.environ.get("MAIPRIORITY_TOKEN") or ""
    if not token:
        raise RuntimeError("MAIPRIORITY_TOKEN is not set. Mint a coding-tool token in Settings.")
    return token


def _allowed_url(url: str) -> None:
    base = urllib.parse.urlparse(_base())
    got = urllib.parse.urlparse(url)
    if got.scheme not in ("http", "https") or got.netloc != base.netloc:
        raise RuntimeError("MCP may only call the configured API base")


def api_request(method: str, path: str, *, query: dict | None = None, body: dict | None = None,
                extra_headers: dict | None = None) -> dict:
    token = _token()
    url = _base() + path
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
    _allowed_url(url)
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/json",
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"detail": raw or exc.reason}
        payload["_status"] = exc.code
        return payload


def call_tool(name: str, arguments: dict | None) -> dict:
    args = arguments or {}
    if name == "whoami":
        return api_request("GET", "/api/v1/me")
    if name == "list_projects":
        return api_request("GET", "/api/v1/projects", query={"limit": args.get("limit"), "offset": args.get("offset")})
    if name == "get_project":
        pid = int(args["project_id"])
        project = api_request("GET", f"/api/v1/projects/{pid}")
        repo = api_request("GET", f"/api/v1/projects/{pid}/repo")
        if isinstance(project, dict) and "repo_url" not in project and isinstance(repo, dict):
            project["repo_url"] = repo.get("repo_url", "")
        return project
    if name == "get_plan":
        return api_request("GET", f"/api/v1/projects/{int(args['project_id'])}/plan")
    if name == "list_tasks":
        return api_request(
            "GET", f"/api/v1/projects/{int(args['project_id'])}/tasks",
            query={"limit": args.get("limit"), "offset": args.get("offset")},
        )
    if name == "get_task":
        return api_request("GET", f"/api/v1/tasks/{int(args['task_id'])}")
    if name == "list_documents":
        query = {"limit": args.get("limit"), "offset": args.get("offset")}
        if args.get("include_content"):
            query["include"] = "content"
        return api_request("GET", f"/api/v1/projects/{int(args['project_id'])}/documents", query=query)
    if name == "get_document":
        return api_request("GET", f"/api/v1/documents/{int(args['doc_id'])}")
    if name == "get_estimates":
        return api_request("GET", f"/api/v1/projects/{int(args['project_id'])}/estimates")
    if name == "list_requirements":
        return api_request(
            "GET", f"/api/v1/projects/{int(args['project_id'])}/requirements",
            query={"limit": args.get("limit"), "offset": args.get("offset")},
        )
    if name == "get_requirement":
        return api_request("GET", f"/api/v1/requirements/{int(args['requirement_id'])}")
    if name == "list_risks":
        return api_request(
            "GET", f"/api/v1/projects/{int(args['project_id'])}/risks",
            query={"limit": args.get("limit"), "offset": args.get("offset")},
        )
    if name == "get_risk":
        return api_request("GET", f"/api/v1/risks/{int(args['risk_id'])}")
    if name == "list_decisions":
        return api_request(
            "GET", f"/api/v1/projects/{int(args['project_id'])}/decisions",
            query={"limit": args.get("limit"), "offset": args.get("offset")},
        )
    if name == "get_decision":
        return api_request("GET", f"/api/v1/decisions/{int(args['decision_id'])}")
    if name == "list_test_cases":
        return api_request(
            "GET", f"/api/v1/projects/{int(args['project_id'])}/test-cases",
            query={"limit": args.get("limit"), "offset": args.get("offset")},
        )
    if name == "get_test_case":
        return api_request("GET", f"/api/v1/test-cases/{int(args['test_case_id'])}")
    if name == "list_milestones":
        return api_request(
            "GET", f"/api/v1/projects/{int(args['project_id'])}/milestones",
            query={"limit": args.get("limit"), "offset": args.get("offset")},
        )
    if name == "create_proposal":
        headers = {}
        if args.get("idempotency_key"):
            headers["Idempotency-Key"] = str(args["idempotency_key"])
        return api_request(
            "POST", "/api/v1/proposals",
            body={
                "summary": args.get("summary") or "",
                "project_id": args.get("project_id"),
                "ops": args["ops"],
            },
            extra_headers=headers or None,
        )
    if name == "list_proposals":
        return api_request("GET", "/api/v1/proposals", query={"limit": args.get("limit"), "offset": args.get("offset")})
    if name == "get_proposal":
        return api_request("GET", f"/api/v1/proposals/{int(args['proposal_id'])}")
    raise ValueError(f"Unknown tool: {name}")


def _result(id_, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": id_}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    return msg


def handle(message: dict) -> dict | None:
    method = message.get("method")
    id_ = message.get("id")
    if method == "initialize":
        return _result(id_, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "maipriority", "version": "1.1.0"},
        })
    if method == "notifications/initialized" or method is None:
        return None
    if method == "ping":
        return _result(id_, {})
    if method == "tools/list":
        return _result(id_, {"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params") or {}
        name = params.get("name")
        try:
            payload = call_tool(name, params.get("arguments") or {})
            text = json.dumps(payload, default=str)
            if "mai_pat_" in text:
                text = json.dumps({"detail": "refusing to return a token secret"})
            return _result(id_, {"content": [{"type": "text", "text": text}]})
        except Exception as exc:
            return _result(id_, {
                "content": [{"type": "text", "text": json.dumps({"detail": str(exc)})}],
                "isError": True,
            })
    if id_ is None:
        return None
    return _result(id_, error={"code": -32601, "message": f"Method not found: {method}"})


def _write_message(payload: dict, framing: str) -> None:
    body = json.dumps(payload).encode("utf-8")
    if framing == "content-length":
        sys.stdout.buffer.write(f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body)
        sys.stdout.buffer.flush()
        return
    sys.stdout.buffer.write(body + b"\n")
    sys.stdout.buffer.flush()


def _parse_error() -> dict:
    return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}


def _read_exact(stdin, buf: bytearray, size: int) -> bytes | None:
    while len(buf) < size:
        chunk = stdin.read(size - len(buf))
        if not chunk:
            buf.clear()
            return None
        buf.extend(chunk)
    data = bytes(buf[:size])
    del buf[:size]
    return data


def _read_until(stdin, buf: bytearray, marker: bytes) -> bytes | None:
    while marker not in buf:
        chunk = stdin.read(1)
        if not chunk:
            if not buf:
                return None
            data = bytes(buf)
            buf.clear()
            return data
        buf.extend(chunk)
    idx = buf.index(marker) + len(marker)
    data = bytes(buf[:idx])
    del buf[:idx]
    return data


def _header_length(header_blob: bytes) -> int | None:
    text = header_blob.decode("ascii", errors="replace")
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        name, sep, value = line.partition(":")
        if sep and name.strip().lower() == "content-length":
            try:
                length = int(value.strip())
            except ValueError:
                return None
            return length if length >= 0 else None
    return None


def _next_message(stdin, buf: bytearray) -> tuple[str, bytes] | None:
    while True:
        while buf[:1] in (b" ", b"\t", b"\r", b"\n"):
            del buf[:1]
        if buf:
            break
        chunk = stdin.read(1)
        if not chunk:
            return None
        buf.extend(chunk)

    if buf[:1] in (b"{", b"["):
        line = _read_until(stdin, buf, b"\n")
        if line is None:
            return None
        return "newline", line.strip()

    first_line = _read_until(stdin, buf, b"\n")
    if first_line is None:
        return None
    if b":" not in first_line:
        return "newline", first_line.strip()

    header = bytearray(first_line)
    if not header.endswith(b"\r\n"):
        # Header block used bare LF line endings.
        while not (header.endswith(b"\n\n") or header.endswith(b"\r\n\r\n")):
            nxt = _read_until(stdin, buf, b"\n")
            if nxt is None:
                return None
            header.extend(nxt)
    else:
        while not header.endswith(b"\r\n\r\n"):
            nxt = _read_until(stdin, buf, b"\n")
            if nxt is None:
                return None
            header.extend(nxt)

    length = _header_length(bytes(header))
    if length is None:
        return "content-length", b""
    body = _read_exact(stdin, buf, length)
    if body is None:
        return None
    return "content-length", body


def main() -> None:
    stdin = sys.stdin.buffer
    buf = bytearray()
    while True:
        incoming = _next_message(stdin, buf)
        if incoming is None:
            return
        framing, raw = incoming
        if not raw:
            _write_message(_parse_error(), framing)
            continue
        try:
            message = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            _write_message(_parse_error(), framing)
            continue
        if not isinstance(message, dict):
            _write_message(_parse_error(), framing)
            continue
        reply = handle(message)
        if reply is not None:
            _write_message(reply, framing)


if __name__ == "__main__":
    main()
