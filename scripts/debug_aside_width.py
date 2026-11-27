from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    context.add_cookies([{"name": "sessionid", "value": "w787nb53fnebb6ymj5xfbdhrhk03seq5", "domain": "localhost", "path": "/"}])
    page = context.new_page()
    page.goto("http://localhost:8000/accounts/owner/")
    aside = page.locator("aside[aria-label='Desktop Navigation']")
    print("Initial width:", aside.bounding_box()["width"])
    print("Aside class:", aside.get_attribute("class"))
    page.click("#sidebar-collapse-btn")
    page.wait_for_timeout(500)
    print("After collapse width:", aside.bounding_box()["width"])
    print("After collapse class:", aside.get_attribute("class"))
    computed_width = page.evaluate("() => getComputedStyle(document.querySelector('aside[aria-label=\"Desktop Navigation\"]')).width")
    print("Computed width:", computed_width)
    browser.close()
