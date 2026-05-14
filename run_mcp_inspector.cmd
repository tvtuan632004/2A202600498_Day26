@echo off
cd /d "%~dp0"
python implementation\init_db.py
npx.cmd -y @modelcontextprotocol/inspector python implementation\mcp_server.py
