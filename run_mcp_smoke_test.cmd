@echo off
cd /d "%~dp0"
python implementation\init_db.py
python implementation\smoke_mcp_client.py
