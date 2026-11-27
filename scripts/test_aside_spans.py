from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1920, "height": 1080})
    page.goto("http://127.0.0.1:8000/accounts/login/")
    page.fill("#id_username", "owner")
    page.fill("#id_password", "Demo@1234")
    page.click("button[type='submit']")
    page.wait_for_load_state("networkidle")
    
    # Check expanded
    aside = page.locator("aside.lg\\:flex")
    print("Desktop aside box expanded:", aside.bounding_box())
    
    # Collapse
    page.click("button[aria-label='Collapse sidebar']:visible")
    page.wait_for_timeout(300)
    
    print("Desktop aside box collapsed:", aside.bounding_box())
    
    # Check visible spans inside desktop aside
    visible_spans = page.evaluate("""() => {
        const aside = document.querySelector('aside.lg\\\\:flex');
        const spans = Array.from(aside.querySelectorAll('span'));
        return spans.filter(s => {
            const style = window.getComputedStyle(s);
            return style.display !== 'none' && style.visibility !== 'hidden' && s.offsetWidth > 0;
        }).map(s => s.innerText.trim()).filter(Boolean);
    }""")
    print("Visible text inside collapsed desktop sidebar:", visible_spans)
    b.close()
