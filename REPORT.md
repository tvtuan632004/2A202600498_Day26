# Report: FastMCP SQLite Database Server

Student: Tran Van Tuan

## 1. Overview

This project implements a Model Context Protocol server using FastMCP and SQLite. The server exposes a small relational school database through three MCP tools and two schema resources.

The implementation is located in:

```text
implementation/
```

Main files:

- `implementation/db.py`: SQLite adapter, validation, safe SQL construction
- `implementation/db_postgres.py`: optional PostgreSQL backend for the bonus requirement
- `implementation/init_db.py`: reproducible SQLite schema and seed data
- `implementation/mcp_server.py`: FastMCP server, tools, resources, HTTP/SSE options, optional auth
- `implementation/verify_server.py`: repeatable verification script
- `implementation/tests/test_db.py`: automated tests

## 2. Required Features

### MCP Server

The server is implemented with `FastMCP("SQLite Lab MCP Server")`.

It exposes exactly the required tool categories:

- `search`
- `insert`
- `aggregate`

The default transport is stdio, which works with MCP Inspector and local MCP clients such as Claude Code, Codex, and Gemini CLI.

### Database

The default database is SQLite.

Database file:

```text
implementation/school.sqlite3
```

The seed dataset contains three related tables:

- `students`
- `courses`
- `enrollments`

The database can be reset at any time with:

```bash
python implementation/init_db.py
```

### Resources

The server exposes:

- `schema://database`
- `schema://table/{table_name}`

These resources return JSON schema information, including table names, column names, column types, primary key flags, and foreign key metadata where available.

## 3. Tool Behavior

### `search`

Supports:

- selected columns
- filters
- ordering
- descending order
- limit
- offset
- pagination metadata

Supported operators:

- `eq`
- `ne`
- `gt`
- `gte`
- `lt`
- `lte`
- `like`
- `in`

Example task:

```json
{
  "table": "students",
  "filters": { "cohort": "A1" },
  "columns": ["id", "name", "cohort"],
  "order_by": "name",
  "limit": 10
}
```

### `insert`

Supports inserting one row into a validated table.

Example:

```json
{
  "table": "students",
  "values": {
    "name": "Hoa Vu",
    "cohort": "A1",
    "email": "hoa.vu@example.com"
  }
}
```

The response returns the inserted payload and generated `id`.

### `aggregate`

Supports:

- `count`
- `avg`
- `sum`
- `min`
- `max`
- optional filters
- optional `group_by`

Example:

```json
{
  "table": "enrollments",
  "metric": "avg",
  "column": "score",
  "group_by": "status"
}
```

## 4. Safety And Validation

The implementation rejects unsafe or invalid requests before SQL execution.

Validated cases:

- unknown table names
- invalid table identifiers
- unknown column names
- invalid column identifiers
- unsupported filter operators
- invalid aggregate metrics
- aggregate metrics missing required columns
- empty inserts
- invalid pagination values
- `limit` values over 100

The server does not blindly concatenate user input into SQL.

For SQLite:

- table and column names are validated against SQLite schema metadata
- values are passed through SQLite placeholders

For PostgreSQL:

- table and column names are validated against `information_schema`
- values are passed through psycopg placeholders

## 5. Bonus Features

### HTTP/SSE Auth

The server supports optional bearer-token auth for HTTP and SSE transports.

Run with HTTP:

```powershell
$env:MCP_AUTH_TOKEN = "dev-secret-token"
python implementation/mcp_server.py --transport http --host 127.0.0.1 --port 8000
```

Clients must send:

```text
Authorization: Bearer dev-secret-token
```

### PostgreSQL Backend

The database layer is swappable.

SQLite is the default backend. PostgreSQL can be enabled with:

```powershell
$env:MCP_DB_BACKEND = "postgres"
$env:DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE"
$env:POSTGRES_SCHEMA = "public"
python implementation/mcp_server.py
```

The PostgreSQL adapter implements the same MCP surface:

- `search`
- `insert`
- `aggregate`
- `schema://database`
- `schema://table/{table_name}`

### Extra Polish

The `search` tool returns pagination metadata:

- `limit`
- `offset`
- `next_offset`
- `max_limit`

## 6. Verification Results

The following commands were run successfully.

Initialize database:

```bash
python implementation\init_db.py
```

Result:

```text
Created database at D:\AI_thucchien\Day26\Day26-Track3-MCP-tool-integration\implementation\school.sqlite3
```

Run smoke verification:

```bash
python implementation\verify_server.py
```

Verified output included:

- tables: `courses`, `enrollments`, `students`
- `schema_students`
- successful `search` for cohort `A1`
- successful `insert` of `Hoa Vu`
- successful `count` aggregate on `students`
- successful `avg` aggregate on `enrollments`
- validation error for `missing_table`

Run automated tests:

```bash
cd implementation
python -m pytest -q
```

Result:

```text
.........                                                                [100%]
9 passed in 0.48s
```

Import server check:

```bash
python -c "import mcp_server; print(mcp_server.mcp.name)"
```

Result:

```text
SQLite Lab MCP Server
```

PostgreSQL adapter import check:

```bash
python -c "from db_postgres import PostgreSQLAdapter; print(PostgreSQLAdapter.__name__)"
```

Result:

```text
PostgreSQLAdapter
```

## 7. MCP Client Setup

### MCP Inspector

```bash
npx -y @modelcontextprotocol/inspector python implementation/mcp_server.py
```

Inspector checklist:

- tools show `search`, `insert`, `aggregate`
- resources show `schema://database`
- resource template reads `schema://table/students`
- valid tool calls return rows
- invalid tool calls return validation errors

### Codex Config Example

```toml
[mcp_servers.sqlite_lab]
command = "python"
args = ["D:/AI_thucchien/Day26/Day26-Track3-MCP-tool-integration/implementation/mcp_server.py"]
```

### Claude Code Config Example

```json
{
  "mcpServers": {
    "sqlite-lab": {
      "type": "stdio",
      "command": "python",
      "args": ["D:/AI_thucchien/Day26/Day26-Track3-MCP-tool-integration/implementation/mcp_server.py"],
      "env": {}
    }
  }
}
```

### Gemini CLI Example

```bash
gemini mcp add sqlite-lab python D:/AI_thucchien/Day26/Day26-Track3-MCP-tool-integration/implementation/mcp_server.py --description "SQLite lab FastMCP server" --timeout 10000
gemini mcp list
```

## 8. Rubric Checklist

- FastMCP server starts successfully: completed
- Clean project structure: completed
- Reproducible SQLite schema and data: completed
- Server logic and database logic separated: completed
- `search` with filters, ordering, pagination: completed
- `insert` with returned payload: completed
- `aggregate` with count, avg, sum, min, max: completed
- Full schema resource: completed
- Per-table schema resource template: completed
- Invalid table and column rejection: completed
- Unsupported operators and bad aggregate rejection: completed
- Parameterized SQL values: completed
- Tool/resource verification script: completed
- Automated tests: completed
- Client configuration examples: completed
- Bonus HTTP/SSE bearer auth: completed
- Bonus PostgreSQL backend: completed
- Bonus pagination polish: completed

## 9. Screenshots

Evidence screenshots are included in:

```text
screenshots/
```

Files:

- `01-database-init.png`: database initialization
- `02-pytest-pass.png`: automated tests passing
- `03-mcp-smoke-test.png`: MCP stdio client tool/resource discovery and tool calls
- `04-inspector-checklist.png`: MCP Inspector command and required UI checklist
- `05-mcp-inspector-ui.png`: MCP Inspector UI opened locally
- `06-inspector-tools-list.png`: Inspector CLI `tools/list` evidence
- `07-inspector-resources.png`: Inspector CLI resources and templates evidence
- `08-inspector-valid-tool-calls.png`: Inspector CLI successful tool calls
- `09-inspector-invalid-call.png`: Inspector CLI validation error evidence
- `10-inspector-read-schema.png`: Inspector CLI schema resource read
- `11-codelab-screenshot-checklist.png`: checklist mapped to README/Rubric requirements

These were generated with:

```bash
python implementation/make_screenshots.py
python implementation/make_codelab_screenshots.py
```

## 10. Notes

The PostgreSQL adapter was implemented and import-verified, but end-to-end PostgreSQL execution requires a real PostgreSQL database and a valid `DATABASE_URL`.

The primary SQLite implementation was fully executed and verified locally.
