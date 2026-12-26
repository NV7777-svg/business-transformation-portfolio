import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

p = subprocess.Popen([sys.executable, "core.py", "serve"], stderr=subprocess.DEVNULL)
try:
    time.sleep(2)
    with sync_playwright() as w:
        b = w.chromium.launch(channel="chrome", headless=False)
        page = b.new_page()
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto("http://127.0.0.1:8765")
        page.wait_for_selector("td")
        for width in (1400, 390):
            page.set_viewport_size(dict(width=width, height=920))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=str(width) + ".png")
        if page.locator("select option").count() > 1:
            page.locator("select").select_option(index=1)
            page.locator("select").select_option(index=0)
        for tab in page.locator("nav button").all():
            tab.click()
            if page.locator("#pager button").count():
                page.locator("#pager button").last.click()
                assert page.locator("#count").inner_text().startswith("51")
                page.locator("#pager button").first.click()
        page.fill("#filter", "zzzNONMATCH")
        assert page.locator("#csv").is_disabled()
        with page.expect_response("**/"):
            page.click("#reset")
        page.wait_for_selector("td")
        with page.expect_download():
            page.click("#csv")
        with page.expect_download():
            page.click("#brief")
        page.locator("summary").first.click()
        page.locator("form input").first.fill(
            page.locator("form input").first.get_attribute("min")
        )
        with page.expect_response("**/") as r:
            page.click("#apply")
        assert r.value.ok
        page.wait_for_selector("td")
        assert not errors, errors
        print("browser passed")
        b.close()
finally:
    p.terminate()
    p.wait()

