from __future__ import annotations

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "screenshots"
SERVER_PATH = ROOT / "implementation" / "mcp_server.py"
INSPECTOR_URL = "http://localhost:6274"


def click_if_visible(page, name: str) -> bool:
    locator = page.get_by_role("button", name=name)
    if locator.count() and locator.first.is_visible():
        locator.first.click()
        return True
    return False


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    chrome_path = "C:/Program Files/Google/Chrome/Application/chrome.exe"

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome_path, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(INSPECTOR_URL, wait_until="networkidle", timeout=30000)

        page.get_by_label("Command").fill(sys.executable)
        page.get_by_placeholder("Arguments (space-separated)").fill(str(SERVER_PATH))
        page.get_by_role("button", name="Connect").click()
        page.wait_for_timeout(6000)
        page.screenshot(path=str(OUT_DIR / "05-inspector-connected.png"), full_page=True)

        for tab_name in ["Tools", "Resources"]:
            tab = page.get_by_role("tab", name=tab_name)
            if tab.count():
                tab.first.click()
                page.wait_for_timeout(1000)
                click_if_visible(page, "List Tools")
                click_if_visible(page, "List Resources")
                page.wait_for_timeout(2000)
                page.screenshot(path=str(OUT_DIR / f"06-inspector-{tab_name.lower()}.png"), full_page=True)

        text = page.locator("body").inner_text(timeout=5000)
        print(text[:4000])
        print(f"Saved Inspector screenshots in {OUT_DIR}")
        time.sleep(1)
        browser.close()


if __name__ == "__main__":
    main()
