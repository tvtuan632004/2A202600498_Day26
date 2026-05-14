from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "screenshots"
INSPECTOR_URL = "http://localhost:6274"


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    chrome_path = "C:/Program Files/Google/Chrome/Application/chrome.exe"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=chrome_path,
            headless=True,
            args=["--no-sandbox"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(INSPECTOR_URL, wait_until="networkidle", timeout=30000)
        page.screenshot(path=str(OUT_DIR / "05-mcp-inspector-ui.png"), full_page=True)
        print(page.title())
        print(f"Saved {OUT_DIR / '05-mcp-inspector-ui.png'}")
        browser.close()


if __name__ == "__main__":
    main()
