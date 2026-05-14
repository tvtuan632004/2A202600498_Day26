from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "screenshots"


def run_command(command: list[str], cwd: Path) -> str:
    completed = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=120,
    )
    return completed.stdout.strip()


def load_font(size: int = 18) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/CascadiaMono.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def render_text_png(title: str, body: str, output: Path) -> None:
    font = load_font(18)
    title_font = load_font(24)
    width = 1400
    padding = 32
    line_height = 26
    title_height = 40

    wrapped_lines: list[str] = []
    for line in body.splitlines():
        if not line:
            wrapped_lines.append("")
            continue
        wrapped_lines.extend(textwrap.wrap(line, width=120, replace_whitespace=False) or [""])

    height = padding * 2 + title_height + max(1, len(wrapped_lines)) * line_height
    image = Image.new("RGB", (width, height), "#0f172a")
    draw = ImageDraw.Draw(image)
    draw.text((padding, padding), title, fill="#f8fafc", font=title_font)

    y = padding + title_height
    for line in wrapped_lines:
        draw.text((padding, y), line, fill="#dbeafe", font=font)
        y += line_height

    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)

    init_output = run_command([sys.executable, "implementation/init_db.py"], ROOT)
    render_text_png(
        "01 - Database initialization",
        f"$ python implementation/init_db.py\n{init_output}",
        OUT_DIR / "01-database-init.png",
    )

    pytest_output = run_command([sys.executable, "-m", "pytest", "-q"], ROOT / "implementation")
    render_text_png(
        "02 - Automated tests",
        f"$ python -m pytest -q\n{pytest_output}",
        OUT_DIR / "02-pytest-pass.png",
    )

    smoke_output = run_command([sys.executable, "implementation/smoke_mcp_client.py"], ROOT)
    useful_lines = []
    for line in smoke_output.splitlines():
        if line.startswith(("TOOLS:", "RESOURCES:", "RESOURCE_TEMPLATES:", "SEARCH:", "AGGREGATE:", "INVALID_SEARCH:", "DATABASE_SCHEMA_RESOURCE_ITEMS:", "TABLE_SCHEMA_RESOURCE_ITEMS:")):
            useful_lines.append(line)
    render_text_png(
        "03 - MCP stdio smoke test",
        "$ python implementation/smoke_mcp_client.py\n" + "\n".join(useful_lines),
        OUT_DIR / "03-mcp-smoke-test.png",
    )

    inspector_steps = """$ npx.cmd -y @modelcontextprotocol/inspector python implementation/mcp_server.py

Expected Inspector checks:
- Tools: search, insert, aggregate
- Resources: schema://database
- Resource template: schema://table/{table_name}
- Valid search call returns students in cohort A1
- Invalid search with missing_table returns validation_error

PowerShell note:
Use npx.cmd instead of npx when ExecutionPolicy blocks npx.ps1."""
    render_text_png(
        "04 - MCP Inspector local run instructions",
        inspector_steps,
        OUT_DIR / "04-inspector-checklist.png",
    )

    print(f"Created screenshots in {OUT_DIR}")


if __name__ == "__main__":
    main()
