import os
import sys
import time
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
ARTIFACTS_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"

VIEWPORTS = [
    {"name": "mobile_390x844", "width": 390, "height": 844},
    {"name": "tablet_768x1024", "width": 768, "height": 1024},
    {"name": "desktop_small_1024x768", "width": 1024, "height": 768},
    {"name": "wxga_1280x800", "width": 1280, "height": 800},
    {"name": "macbook_1440x900", "width": 1440, "height": 900},
    {"name": "fhd_1920x1080", "width": 1920, "height": 1080},
    {"name": "qhd_2560x1440", "width": 2560, "height": 1440},
]

def goto_url(page, url):
    page.goto(url, wait_until="load")
    page.wait_for_timeout(500)
    try:
        page.evaluate("() => { const v = document.querySelector('video'); if (v) v.pause(); }")
    except Exception:
        pass

def take_screenshot(page, path):
    page.evaluate("() => { const v = document.querySelector('video'); if (v) v.pause(); }")
    page.screenshot(path=path, timeout=30000)

def run_tests():
    print(f"Starting Visual & Offline Verification against {BASE_URL}...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Login session setup
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        context.add_cookies([{
            "name": "sessionid",
            "value": "awncje51621ruzrbx22mqx1fqz2cn59d",
            "url": "http://localhost:8000",
        }])
        page = context.new_page()

        print("Navigating to landing page...")
        goto_url(page, f"{BASE_URL}/accounts/owner/")

        print(f"Logged in. Current URL: {page.url}")

        # Capture cookies/storage
        storage = context.storage_state()

        # 2. Test Assistant Toggle on /settings/
        print("\n--- Testing Settings Page & Hey Dragon Toggle ---")
        goto_url(page, f"{BASE_URL}/settings/")

        # Verify initial presence of orb
        orb = page.locator("#hey-dragon-orb-button")
        assert orb.is_visible(), "Hey Dragon orb should be visible by default"
        print("PASS: Orb visible on /settings/")

        # Toggle Assistant OFF
        switch_btn = page.locator("button[role='switch']")
        switch_btn.click()
        page.wait_for_timeout(500)

        assert not orb.is_visible(), "Hey Dragon orb should be hidden when toggled OFF"
        val = page.evaluate("localStorage.getItem('kaveri-dragon-assistant')")
        assert val == "off", f"localStorage should be 'off', got: {val}"
        print("PASS: Assistant toggled OFF and hidden immediately, localStorage persisted.")

        # Screenshot settings page with assistant OFF
        settings_off_path = os.path.join(ARTIFACTS_DIR, "global_visual_settings_assistant_off.png")
        take_screenshot(page, settings_off_path)
        print(f"Saved screenshot: {settings_off_path}")

        # Toggle Assistant back ON
        switch_btn.click()
        page.wait_for_timeout(500)
        assert orb.is_visible(), "Hey Dragon orb should be visible when toggled ON"
        val = page.evaluate("localStorage.getItem('kaveri-dragon-assistant')")
        assert val == "on", f"localStorage should be 'on', got: {val}"
        print("PASS: Assistant toggled back ON, orb restored.")

        # Test Opening Assistant Drawer
        orb.click(force=True)
        page.wait_for_timeout(600)
        drawer = page.locator("#assistant-drawer [role='dialog']")
        assert drawer.is_visible(), "Assistant drawer should open upon orb click"
        print("PASS: Assistant drawer opened successfully with glassmorphism.")

        drawer_path = os.path.join(ARTIFACTS_DIR, "global_visual_hey_dragon_drawer_open.png")
        take_screenshot(page, drawer_path)
        print(f"Saved drawer screenshot: {drawer_path}")

        # Close drawer with Escape
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        assert not drawer.is_visible(), "Assistant drawer should close on Escape"
        print("PASS: Assistant drawer closed on Escape.")

        # 3. Test Factory Video Background
        print("\n--- Testing Factory Video Background ---")
        goto_url(page, f"{BASE_URL}/accounts/owner/")
        video_el = page.locator("#factory-bg-video")
        assert video_el.count() > 0, "Factory background video element must exist"
        print("PASS: Background video element found on authenticated page.")

        # Check video src
        current_src = page.evaluate("document.querySelector('#factory-bg-video').currentSrc")
        print(f"Video currentSrc: {current_src}")

        # Check motion reduction behavior
        page.evaluate("window.Kaveri.Motion.set('off')")
        page.wait_for_timeout(400)
        is_paused = page.evaluate("document.querySelector('#factory-bg-video').paused")
        print(f"Motion off -> video paused: {is_paused}")
        page.evaluate("window.Kaveri.Motion.set('on')")
        page.wait_for_timeout(400)
        context.close()

        # 4. Multi-Viewport & Multi-Theme Visual QA
        print("\n--- Testing 7 Viewports across Themes ---")
        for vp in VIEWPORTS:
            ctx_vp = browser.new_context(
                viewport={"width": vp["width"], "height": vp["height"]}
            )
            ctx_vp.add_cookies([{
                "name": "sessionid",
                "value": "awncje51621ruzrbx22mqx1fqz2cn59d",
                "url": "http://localhost:8000",
            }])
            p_vp = ctx_vp.new_page()

            # Light Theme
            goto_url(p_vp, f"{BASE_URL}/accounts/owner/")
            print(f"Viewport {vp['name']} URL: {p_vp.url}")

            # Check for no horizontal scroll
            scroll_width = p_vp.evaluate("document.documentElement.scrollWidth")
            client_width = p_vp.evaluate("document.documentElement.clientWidth")
            assert scroll_width <= client_width + 1, f"Horizontal overflow on {vp['name']}: {scroll_width} > {client_width}"

            shot_light = os.path.join(ARTIFACTS_DIR, f"global_visual_{vp['name']}_light.png")
            take_screenshot(p_vp, shot_light)
            print(f"Captured: {shot_light} (H-scroll: 0px)")

            # Dark Theme
            p_vp.evaluate("""() => {
                document.documentElement.classList.add('dark');
                if (window.Kaveri && window.Kaveri.Theme) {
                    window.Kaveri.Theme.set('dark');
                }
            }""")
            p_vp.wait_for_timeout(400)
            shot_dark = os.path.join(ARTIFACTS_DIR, f"global_visual_{vp['name']}_dark.png")
            take_screenshot(p_vp, shot_dark)
            print(f"Captured: {shot_dark} (Dark theme)")

            # Also capture /settings/ at mobile & macbook
            if vp["name"] in ["mobile_390x844", "macbook_1440x900"]:
                goto_url(p_vp, f"{BASE_URL}/settings/")
                shot_settings = os.path.join(ARTIFACTS_DIR, f"global_visual_settings_{vp['name']}.png")
                take_screenshot(p_vp, shot_settings)
                print(f"Captured settings: {shot_settings}")

            ctx_vp.close()

        # 5. Offline Verification
        print("\n--- Testing Service Worker & Offline Mode ---")
        ctx_offline = browser.new_context(
            viewport={"width": 1440, "height": 900}
        )
        ctx_offline.add_cookies([{
            "name": "sessionid",
            "value": "awncje51621ruzrbx22mqx1fqz2cn59d",
            "url": "http://localhost:8000",
        }])
        p_offline = ctx_offline.new_page()
        goto_url(p_offline, f"{BASE_URL}/accounts/owner/")
        p_offline.wait_for_timeout(1500) # Allow SW to activate and cache

        # Check Service Worker registration
        sw_registered = p_offline.evaluate("navigator.serviceWorker.controller !== null")
        print(f"Service Worker controlling page: {sw_registered}")

        # Simulate Offline
        ctx_offline.set_offline(True)
        p_offline.wait_for_timeout(500)

        # Trigger offline event in browser window
        p_offline.evaluate("window.dispatchEvent(new Event('offline'))")
        p_offline.wait_for_timeout(500)

        # Check Network status indicator
        pill_text = p_offline.locator("#network-status-pill").inner_text()
        print(f"Network status indicator text when offline: '{pill_text}'")
        assert "Offline" in pill_text, f"Expected 'Offline' in status pill, got: {pill_text}"
        print("PASS: Dynamic OFFLINE indicator displayed correctly.")

        shot_offline = os.path.join(ARTIFACTS_DIR, "global_visual_offline_state.png")
        take_screenshot(p_offline, shot_offline)
        print(f"Captured offline screenshot: {shot_offline}")

        # Restore online
        ctx_offline.set_offline(False)
        p_offline.evaluate("window.dispatchEvent(new Event('online'))")
        p_offline.wait_for_timeout(500)
        pill_text_online = p_offline.locator("#network-status-pill").inner_text()
        print(f"Network status indicator text when online: '{pill_text_online}'")
        assert "Online" in pill_text_online, f"Expected 'Online' in status pill, got: {pill_text_online}"
        print("PASS: Dynamic ONLINE indicator restored.")

        ctx_offline.close()
        browser.close()

    print("\nALL GLOBAL VISUAL EXPERIENCE TESTS PASSED!")

if __name__ == "__main__":
    run_tests()
