"""Check the real Windows executable with Edge and external requests blocked."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

url = "http://127.0.0.1:8067/"


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge" if sys.platform=="win32" else "chrome")
        page = browser.new_page(viewport={"width":1366,"height":768})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url)
                   else route.abort())
        page.goto(url)
        page.wait_for_selector("#map .choroplethlayer path")
        page.wait_for_selector("#ranking .barlayer path")
        assert page.locator(".panel .js-plotly-plot").count() == 6
        assert page.evaluate("document.documentElement.scrollHeight <= innerHeight")
        assert page.locator("#spotlight").count() == 0
        assert page.evaluate("""document.fonts.check('16px "Source Sans 3"')""")
        assert "Mean ρ by edition" in page.locator("#gdp-tag").inner_text()
        page.locator("#show-findings").click()
        assert page.locator("dialog[open] article").count() == 9
        page.locator("summary").first.click()
        page.wait_for_selector("details[open] table")
        page.keyboard.press("Escape")
        page.locator("#event").click()
        page.get_by_text("Men’s World Cup",exact=True).click()
        page.wait_for_function("document.querySelector('#scope').innerText.includes('16 editions')")
        page.wait_for_function("document.querySelector('#ranking').innerText.includes('Brazil')")
        page.locator("#reset").click()
        page.wait_for_function("document.querySelector('#scope').innerText.includes('49 editions')")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    command = (["dist/SportsDashboard.exe"] if sys.platform == "win32" else [sys.executable,"app.py"])
    process = subprocess.Popen(command + ["--no-browser", "--port", "8067"], cwd=Path(__file__).parent)
    try:
        for attempt in range(90):
            if process.poll() is not None:
                raise RuntimeError("App stopped before starting")
            try:
                with urlopen(url, timeout=1):
                    break
            except OSError:
                time.sleep(1)
        check()
        print("Offline browser checks passed")
    finally:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], check=False)
        else:
            process.terminate()
        process.wait(timeout=15)
