from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

from db import DatabaseAdapter, SQLiteAdapter, ValidationError
from init_db import DB_PATH, create_database


def build_adapter() -> DatabaseAdapter:
    backend = os.getenv("MCP_DB_BACKEND", "sqlite").lower()
    if backend == "sqlite":
        if not Path(DB_PATH).exists():
            create_database(DB_PATH)
        return SQLiteAdapter(DB_PATH)
    if backend == "postgres":
        from db_postgres import PostgreSQLAdapter

        return PostgreSQLAdapter(
            os.getenv("DATABASE_URL", ""),
            schema=os.getenv("POSTGRES_SCHEMA", "public"),
        )
    raise ValidationError(f"unsupported MCP_DB_BACKEND: {backend}")


def build_auth():
    token = os.getenv("MCP_AUTH_TOKEN")
    if not token:
        return None
    from fastmcp.server.auth.providers.debug import DebugTokenVerifier

    return DebugTokenVerifier(
        validate=lambda incoming: incoming == token,
        client_id="sqlite-lab-demo-client",
        scopes=["database:read", "database:write"],
    )


adapter = build_adapter()
mcp = FastMCP("SQLite Lab MCP Server", auth=build_auth())


def _run_safely(operation: str, func, *args, **kwargs) -> dict[str, Any]:
    try:
        return {"ok": True, "data": func(*args, **kwargs)}
    except ValidationError as exc:
        return {"ok": False, "error": {"type": "validation_error", "message": str(exc)}}
    except Exception as exc:
        return {"ok": False, "error": {"type": "server_error", "message": f"{operation} failed: {exc}"}}


@mcp.tool(name="search")
def search(
    table: str,
    filters: list[dict[str, Any]] | dict[str, Any] | None = None,
    columns: list[str] | None = None,
    limit: int = 20,
    offset: int = 0,
    order_by: str | None = None,
    descending: bool = False,
) -> dict[str, Any]:
    """Search rows with optional filters, selected columns, ordering, limit, and offset."""
    return _run_safely(
        "search",
        adapter.search,
        table=table,
        filters=filters,
        columns=columns,
        limit=limit,
        offset=offset,
        order_by=order_by,
        descending=descending,
    )


@mcp.tool(name="insert")
def insert(table: str, values: dict[str, Any]) -> dict[str, Any]:
    """Insert one row into a validated table and return the inserted payload."""
    return _run_safely("insert", adapter.insert, table=table, values=values)


@mcp.tool(name="aggregate")
def aggregate(
    table: str,
    metric: str,
    column: str | None = None,
    filters: list[dict[str, Any]] | dict[str, Any] | None = None,
    group_by: str | None = None,
) -> dict[str, Any]:
    """Run count, avg, sum, min, or max with optional filters and grouping."""
    return _run_safely(
        "aggregate",
        adapter.aggregate,
        table=table,
        metric=metric,
        column=column,
        filters=filters,
        group_by=group_by,
    )


@mcp.resource("schema://database")
def database_schema() -> str:
    """Return a JSON description of all database tables, columns, and foreign keys."""
    return json.dumps(adapter.get_database_schema(), indent=2)


@mcp.resource("schema://table/{table_name}")
def table_schema(table_name: str) -> str:
    """Return a JSON description for one table."""
    try:
        payload = {"ok": True, "data": adapter.get_table_schema(table_name)}
    except ValidationError as exc:
        payload = {"ok": False, "error": {"type": "validation_error", "message": str(exc)}}
    return json.dumps(payload, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the SQLite Lab MCP server.")
    parser.add_argument("--transport", choices=["stdio", "http", "sse"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run()
    else:
        mcp.run(transport=args.transport, host=args.host, port=args.port)
