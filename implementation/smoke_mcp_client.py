from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


SERVER_PATH = Path(__file__).resolve().parent / "mcp_server.py"


def _to_jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    return value


async def main() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_PATH)],
        env=None,
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools = await session.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            print("TOOLS:", ", ".join(tool_names))

            resources = await session.list_resources()
            print("RESOURCES:", ", ".join(str(resource.uri) for resource in resources.resources))

            templates = await session.list_resource_templates()
            print("RESOURCE_TEMPLATES:", ", ".join(str(template.uriTemplate) for template in templates.resourceTemplates))

            search_result = await session.call_tool(
                "search",
                {
                    "table": "students",
                    "filters": {"cohort": "A1"},
                    "columns": ["id", "name", "cohort"],
                    "order_by": "name",
                    "limit": 2,
                },
            )
            print("SEARCH:", json.dumps(_to_jsonable(search_result.content), indent=2))

            aggregate_result = await session.call_tool(
                "aggregate",
                {"table": "enrollments", "metric": "avg", "column": "score", "group_by": "status"},
            )
            print("AGGREGATE:", json.dumps(_to_jsonable(aggregate_result.content), indent=2))

            invalid_result = await session.call_tool("search", {"table": "missing_table"})
            print("INVALID_SEARCH:", json.dumps(_to_jsonable(invalid_result.content), indent=2))

            database_schema = await session.read_resource("schema://database")
            print("DATABASE_SCHEMA_RESOURCE_ITEMS:", len(database_schema.contents))

            table_schema = await session.read_resource("schema://table/students")
            print("TABLE_SCHEMA_RESOURCE_ITEMS:", len(table_schema.contents))


if __name__ == "__main__":
    anyio.run(main)
