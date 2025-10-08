import json
import os
import sys
import sqlite3
from typing import Any, Dict, Optional

# Minimal MCP-compatible stdio server (sync) for Windows compatibility
# Tools:
# - echo: returns the same text back
# - sql: runs a read-only SELECT against northwind.db in the cwd


def _send_line(obj: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def send_jsonrpc_result(req_id: Any, result: Dict[str, Any]) -> None:
    _send_line({"jsonrpc": "2.0", "id": req_id, "result": result})


def send_jsonrpc_error(req_id: Optional[Any], code: int, message: str) -> None:
    _send_line({"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}})


def handle_echo(params: Dict[str, Any]) -> Dict[str, Any]:
    text = params.get("text", "")
    return {"text": str(text)}


def _open_db() -> sqlite3.Connection:
    db_path = os.path.abspath(os.path.join(os.getcwd(), "northwind.db"))
    if not os.path.exists(db_path):
        raise FileNotFoundError("northwind.db not found in current directory")
    # Open in read-only mode for safety
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def handle_sql(params: Dict[str, Any]) -> Dict[str, Any]:
    query = params.get("query", "").strip()
    if not query:
        return {"error": "Empty query"}

    # Block write/schema-changing statements explicitly; allow others (WITH, EXPLAIN, PRAGMA, SELECT, etc.)
    first_token = query.split(None, 1)[0].lower()
    disallowed = {
        "insert", "update", "delete", "replace", "create", "drop", "alter",
        "vacuum", "analyze", "attach", "reindex", "truncate"
    }
    if first_token in disallowed:
        return {"error": f"Disallowed statement: {first_token.upper()}"}
    try:
        with _open_db() as conn:
            cur = conn.execute(query)
            rows = [dict(r) for r in cur.fetchall()]
        return {"rows": rows}
    except Exception as exc:
        return {"error": str(exc)}


def main() -> None:
    # JSON-RPC 2.0 based MCP-compatible protocol
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        try:
            msg = json.loads(line.strip())
        except Exception:
            continue

        # Detect JSON-RPC vs legacy
        jsonrpc = msg.get("jsonrpc")
        method = msg.get("method")
        req_id = msg.get("id")

        # Ignore notifications we don't need
        if jsonrpc == "2.0" and req_id is None:
            # e.g., "initialized" notification
            continue

        if jsonrpc == "2.0":
            params = msg.get("params", {})

            if method == "initialize":
                # Minimal MCP initialize response
                result = {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "ontology-text2sql", "version": "0.1.0"},
                    "capabilities": {"tools": {}}
                }
                send_jsonrpc_result(req_id, result)
                continue

            if method == "tools/list":
                tools = [
                    {
                        "name": "echo",
                        "description": "Echo text back",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"text": {"type": "string"}},
                            "required": ["text"]
                        }
                    },
                    {
                        "name": "sql",
                        "description": "Run read-only SQL on northwind.db (writes blocked)",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"query": {"type": "string"}},
                            "required": ["query"]
                        }
                    },
                ]
                send_jsonrpc_result(req_id, {"tools": tools})
                continue

            if method == "tools/call":
                name = params.get("name")
                arguments = params.get("arguments", {})
                if name == "echo":
                    out = handle_echo(arguments)
                elif name == "sql":
                    out = handle_sql(arguments)
                else:
                    send_jsonrpc_error(req_id, -32601, f"Unknown tool: {name}")
                    continue

                # Return as text content for compatibility
                send_jsonrpc_result(req_id, {"content": [{"type": "text", "text": json.dumps(out)}]})
                continue

            # Unknown JSON-RPC method
            send_jsonrpc_error(req_id, -32601, f"Unknown method: {method}")
            continue

        # Legacy fallback: {"id", "method", "params"}
        params = msg.get("params", {})
        if method == "echo":
            result = handle_echo(params)
        elif method == "sql":
            result = handle_sql(params)
        else:
            result = {"error": f"Unknown method: {method}"}
        _send_line({"id": req_id, "result": result})


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass


