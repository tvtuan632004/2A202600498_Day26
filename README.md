# SQLite Lab MCP Server

This project implements the Day 26 Track 3 lab: a FastMCP server backed by SQLite.
It also includes the bonus backend abstraction for PostgreSQL and optional bearer-token auth for HTTP/SSE demos.

It exposes three MCP tools:

- `search`
- `insert`
- `aggregate`

It also exposes schema resources:

- `schema://database`
- `schema://table/{table_name}`

## Project Structure

```text
implementation/
  db.py
  db_postgres.py
  init_db.py
  mcp_server.py
  verify_server.py
  requirements.txt
  tests/
    test_db.py
```

## Setup

Use Python 3.10+.

```bash
cd implementation
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python init_db.py
```

On macOS/Linux, activate with:

```bash
source .venv/bin/activate
```

## Run The MCP Server

From the repository root:

```bash
python implementation/mcp_server.py
```

The server uses stdio by default, which is the expected local transport for Claude Code, Codex, Gemini CLI, and MCP Inspector.

HTTP transport is also available:

```bash
python implementation/mcp_server.py --transport http --host 127.0.0.1 --port 8000
```

SSE transport is available for clients that still expect it:

```bash
python implementation/mcp_server.py --transport sse --host 127.0.0.1 --port 8000
```

## Bonus: HTTP/SSE Bearer Auth

Set `MCP_AUTH_TOKEN` before starting an HTTP or SSE server:

```powershell
$env:MCP_AUTH_TOKEN = "dev-secret-token"
python implementation/mcp_server.py --transport http --host 127.0.0.1 --port 8000
```

Clients must send:

```text
Authorization: Bearer dev-secret-token
```

This uses FastMCP's token verifier hook and is intended for local lab demos. Use a real OAuth/JWT provider for production.

## Database

The SQLite database is created at:

```text
implementation/school.sqlite3
```

Tables:

- `students`: student profile data
- `courses`: course catalog data
- `enrollments`: student-course records with score and status

Run this any time to reset the database to reproducible seed data:

```bash
python implementation/init_db.py
```

## Bonus: PostgreSQL Backend

SQLite remains the default. To use PostgreSQL, install requirements and set these environment variables:

```powershell
$env:MCP_DB_BACKEND = "postgres"
$env:DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE"
$env:POSTGRES_SCHEMA = "public"
python implementation/mcp_server.py
```

The PostgreSQL adapter exposes the same `search`, `insert`, `aggregate`, `schema://database`, and `schema://table/{table_name}` behavior as the SQLite adapter. It validates table and column names against `information_schema` before building SQL.

## Tool Reference

### `search`

Search rows with safe filters, selected columns, ordering, limit, and offset.

Example:

```json
{
  "table": "students",
  "filters": { "cohort": "A1" },
  "columns": ["id", "name", "cohort"],
  "order_by": "name",
  "limit": 10
}
```

Supported filter operators:

- `eq`
- `ne`
- `gt`
- `gte`
- `lt`
- `lte`
- `like`
- `in`

Structured filter example:

```json
{
  "table": "enrollments",
  "filters": [
    { "column": "score", "operator": "gte", "value": 80 },
    { "column": "status", "operator": "eq", "value": "completed" }
  ],
  "order_by": "score",
  "descending": true
}
```

### `insert`

Insert one row and return the inserted payload.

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

### `aggregate`

Run `count`, `avg`, `sum`, `min`, or `max`.

Count rows:

```json
{
  "table": "students",
  "metric": "count"
}
```

Average score by status:

```json
{
  "table": "enrollments",
  "metric": "avg",
  "column": "score",
  "group_by": "status"
}
```

## Resources

Read the full database schema:

```text
schema://database
```

Read one table schema:

```text
schema://table/students
```

## Validation And Safety

The implementation rejects:

- unknown table names
- unknown column names
- unsupported filter operators
- invalid aggregate requests
- empty inserts
- negative pagination values
- `limit` values over 100

SQL identifiers are validated against SQLite schema metadata before use. User values are passed through SQLite placeholders.
For PostgreSQL, identifiers are validated against `information_schema`; user values are passed through psycopg placeholders.

## Verification

Run the repeatable smoke test:

```bash
python implementation/verify_server.py
```

Run a real MCP stdio smoke test:

```bash
python implementation/smoke_mcp_client.py
```

On Windows, you can also run:

```cmd
run_mcp_smoke_test.cmd
```

This starts the MCP server as a child process, discovers tools/resources, calls `search`, calls `aggregate`, reads both schema resources, and verifies an invalid table error.

Run automated tests:

```bash
cd implementation
python -m pytest
```

Expected coverage:

- database initialization
- `search` filters, ordering, and pagination
- `insert`
- `aggregate`
- invalid table rejection
- invalid column rejection
- unsupported operator rejection
- invalid aggregate rejection
- empty insert rejection

## MCP Inspector

From the repository root, replace `python` with the absolute Python path if needed:

```bash
npx -y @modelcontextprotocol/inspector python implementation/mcp_server.py
```

On Windows PowerShell, use `npx.cmd` if script execution policy blocks `npx.ps1`:

```cmd
npx.cmd -y @modelcontextprotocol/inspector python implementation/mcp_server.py
```

Or run the included helper:

```cmd
run_mcp_inspector.cmd
```

Checklist in Inspector:

- tools show `search`, `insert`, and `aggregate`
- resources show `schema://database`
- resource template accepts `schema://table/students`
- valid tool calls return data
- invalid calls return clear validation errors

## Client Configuration Examples

Use absolute paths in real client configs.

### Claude Code `.mcp.json`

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

### Codex `~/.codex/config.toml`

```toml
[mcp_servers.sqlite_lab]
command = "python"
args = ["D:/AI_thucchien/Day26/Day26-Track3-MCP-tool-integration/implementation/mcp_server.py"]
```

### Gemini CLI

```bash
gemini mcp add sqlite-lab python D:/AI_thucchien/Day26/Day26-Track3-MCP-tool-integration/implementation/mcp_server.py --description "SQLite lab FastMCP server" --timeout 10000
gemini mcp list
gemini --allowed-mcp-server-names sqlite-lab --yolo -p "Use the sqlite-lab MCP server and show me the top 2 students by score."
```

## Demo Script

For a short demo video:

1. Run `python implementation/init_db.py`.
2. Start MCP Inspector with the command above.
3. Show `search` for all students in cohort `A1`.
4. Show `insert` for a new student.
5. Show `aggregate` count on `students`.
6. Show `aggregate` average score on `enrollments` grouped by `status`.
7. Read `schema://database`.
8. Read `schema://table/students`.
9. Call `search` with `table = "missing_table"` and show the validation error.

## Screenshots

Generated evidence screenshots are stored in:

```text
screenshots/
```

Included files:

- `01-database-init.png`: database reset/init result
- `02-pytest-pass.png`: automated tests passing
- `03-mcp-smoke-test.png`: real MCP stdio client discovering tools/resources and calling tools
- `04-inspector-checklist.png`: MCP Inspector command and checklist
- `05-mcp-inspector-ui.png`: MCP Inspector UI opened locally
- `06-inspector-tools-list.png`: Inspector CLI `tools/list` output
- `07-inspector-resources.png`: Inspector CLI resource and resource template discovery
- `08-inspector-valid-tool-calls.png`: Inspector CLI successful `search` and `aggregate` calls
- `09-inspector-invalid-call.png`: Inspector CLI invalid table validation response
- `10-inspector-read-schema.png`: Inspector CLI `schema://database` read
- `11-codelab-screenshot-checklist.png`: screenshot checklist mapped to the codelab requirements

Regenerate them with:

```bash
python implementation/make_screenshots.py
python implementation/make_codelab_screenshots.py
```
