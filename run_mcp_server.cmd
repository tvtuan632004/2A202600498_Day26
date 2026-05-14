@echo off
cd /d "%~dp0"
python implementation\init_db.py
python implementation\mcp_server.py
