from __future__ import annotations

import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "screenshots"
SERVER = "implementation\\mcp_server.py"


def run(command: list[str]) -> str:
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=90,
    )
    return completed.stdout.strip()


def font(size: int) -> ImageFont.ImageFont:
    for path in ["C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/CascadiaMono.ttf"]:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def png(title: str, command: str, output: str, filename: str) -> None:
    title_font = font(24)
    body_font = font(17)
    width = 1500
    padding = 30
    line_height = 24
    body = f"$ {command}\n\n{output}"

    lines: list[str] = []
    for line in body.splitlines():
        lines.extend(textwrap.wrap(line, width=135, replace_whitespace=False) or [""])
    if len(lines) > 46:
        lines = lines[:46] + ["... output truncated for screenshot ..."]

    height = padding * 2 + 42 + len(lines) * line_height
    image = Image.new("RGB", (width, height), "#101827")
    draw = ImageDraw.Draw(image)
    draw.text((padding, padding), title, fill="#ffffff", font=title_font)
    y = padding + 42
    for line in lines:
        draw.text((padding, y), line, fill="#dbeafe", font=body_font)
        y += line_height
    image.save(OUT_DIR / filename)


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)

    tools_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method tools/list"
    tools_output = run(tools_cmd.split())
    png("Codelab Requirement: Tool discovery", tools_cmd, tools_output, "06-inspector-tools-list.png")

    resources_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method resources/list"
    templates_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method resources/templates/list"
    resources_output = run(resources_cmd.split()) + "\n\n" + run(templates_cmd.split())
    png(
        "Codelab Requirement: Schema resources",
        resources_cmd + "\n$ " + templates_cmd,
        resources_output,
        "07-inspector-resources.png",
    )

    search_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method tools/call --tool-name search --tool-arg table=students"
    aggregate_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method tools/call --tool-name aggregate --tool-arg table=enrollments --tool-arg metric=avg --tool-arg column=score --tool-arg group_by=status"
    valid_output = run(search_cmd.split()) + "\n\n" + run(aggregate_cmd.split())
    png(
        "Codelab Requirement: Successful tool calls",
        search_cmd + "\n$ " + aggregate_cmd,
        valid_output,
        "08-inspector-valid-tool-calls.png",
    )

    invalid_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method tools/call --tool-name search --tool-arg table=missing_table"
    invalid_output = run(invalid_cmd.split())
    png("Codelab Requirement: Clear error response", invalid_cmd, invalid_output, "09-inspector-invalid-call.png")

    schema_cmd = f"npx.cmd -y @modelcontextprotocol/inspector --cli python {SERVER} --method resources/read --uri schema://database"
    schema_output = run(schema_cmd.split())
    png("Codelab Requirement: Read schema resource", schema_cmd, schema_output, "10-inspector-read-schema.png")

    checklist = """Required screenshots for this codelab:
1. Server/database setup: 01-database-init.png
2. Automated tests: 02-pytest-pass.png
3. MCP client smoke test: 03-mcp-smoke-test.png
4. Inspector UI opened: 05-mcp-inspector-ui.png
5. Inspector tool discovery: 06-inspector-tools-list.png
6. Inspector schema resources/templates: 07-inspector-resources.png
7. Valid calls search and aggregate: 08-inspector-valid-tool-calls.png
8. Invalid request error: 09-inspector-invalid-call.png
9. Schema resource read: 10-inspector-read-schema.png"""
    png("Codelab Screenshot Checklist", "README.md and Rubric.md requirements", checklist, "11-codelab-screenshot-checklist.png")

    print(f"Created codelab screenshots in {OUT_DIR}")


if __name__ == "__main__":
    main()
