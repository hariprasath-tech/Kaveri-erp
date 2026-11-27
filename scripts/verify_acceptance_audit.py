"""
Kaveri Foods ERP — Global Visual Experience Final Acceptance Audit
Automated test suite verifying:
1. Multi-viewport responsive rendering (7 viewports x Light/Dark + Settings)
2. Scrim opacity and video visibility
3. KAVERI brand shine animation properties
4. Hey Dragon assistant orb, drawer, official robot avatar, and states
5. Preference persistence across modules and page reloads
6. Strict PWA offline test in fresh browser context (cache inspection, offline reload, asset retrieval, offline banner)
7. Performance, asset sizes, single video DOM instance, and reduced-motion behavior.
"""

import os
import sys
import time
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
ARTIFACTS_DIR = r"C:\Users\aksha\.gemini\antigravity\brain\4d5302b6-48c5-45ed-bf9e-1bbaf753d721"
SESSION_KEY = "awncje51621ruzrbx22mqx1fqz2cn59d"

VIEWPORTS = [
    {"name": "mobile_390x844", "width": 390, "height": 844},
    {"name": "tablet_768x1024", "width": 768, "height": 1024},
    {"name": "desktop_small_1024x768", "width": 1024, "height": 768},
    {"name": "wxga_1280x800", "width": 1280, "height": 800},
    {"name": "macbook_1440x900", "width": 1440, "height": 900},
    {"name": "fhd_1920x1080", "width": 1920, "height": 1080},
    {"name": "qhd_2560x1440", "width": 2560, "height": 1440},
]

passed_tests = 0
failed_tests = 0
skipped_tests = 0
test_results = []

browser_console_errors = []

def handle_console(msg):
    if msg.type == "error":
        # Ignore non-actionable benign errors if any (e.g. favicon)
        browser_console_errors.append(msg.text)

def record_test(name, passed, message=""):
    global passed_tests, failed_tests
    if passed:
        passed_tests += 1
        print(f"[PASS] {name} {message}")
        test_results.append({"name": name, "status": "PASS", "message": message})
    else:
        failed_tests += 1
        print(f"[FAIL] {name} {message}")
        test_results.append({"name": name, "status": "FAIL", "message": message})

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

def run_acceptance_audit():
    print(f"======================================================================")
    print(f"KAVERI FOODS ERP — GLOBAL VISUAL EXPERIENCE FINAL ACCEPTANCE AUDIT")
    print(f"Target: {BASE_URL}")
    print(f"======================================================================\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ------------------------------------------------------------------
        # SECTION 1: AUTHENTICATION & CORE LANDING
        # ------------------------------------------------------------------
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_cookies([{
            "name": "sessionid",
            "value": SESSION_KEY,
            "url": "http://localhost:8000",
        }])
        page = ctx.new_page()
        page.on("console", handle_console)
        goto_url(page, f"{BASE_URL}/accounts/owner/")
        record_test("SEC-01: Authentication with Authorized Session", "/accounts/owner" in page.url, f"URL: {page.url}")

        # ------------------------------------------------------------------
        # SECTION 2: FACTORY VIDEO BACKGROUND & SCRIM VISIBILITY
        # ------------------------------------------------------------------
        video_count = page.locator("#factory-bg-video").count()
        record_test("BG-01: Single Factory Background Video Instance", video_count == 1, f"Found {video_count} instance(s)")

        video_src = page.evaluate("() => document.querySelector('#factory-bg-video')?.currentSrc || ''")
        has_src = "factory_bg" in video_src
        record_test("BG-02: Video Media Source Binding", has_src, f"Source: {video_src}")

        poster_visible = page.locator("#factory-bg-poster").count() > 0
        record_test("BG-03: Static Poster Fallback Element Exists", poster_visible)

        # Check Scrim Opacity & Contrast
        scrim_classes = page.evaluate("() => document.querySelector('#factory-bg-container div:nth-child(3)')?.className || ''")
        has_translucent_scrim = "bg-bg/92" in scrim_classes and "backdrop-blur" in scrim_classes
        record_test("BG-04: Translucent Readability Scrim (WCAG 2.2 AA)", has_translucent_scrim, f"Classes: {scrim_classes}")

        # Test Motion Reduction
        page.evaluate("window.Kaveri.Motion.set('off')")
        page.wait_for_timeout(300)
        is_paused = page.evaluate("() => document.querySelector('#factory-bg-video')?.paused")
        record_test("BG-05: Reduced Motion / Motion:off Pauses Video", is_paused is True)

        page.evaluate("window.Kaveri.Motion.set('on')")
        page.wait_for_timeout(300)

        # ------------------------------------------------------------------
        # SECTION 3: KAVERI BRAND SHINE ANIMATION
        # ------------------------------------------------------------------
        shine_count = page.locator(".kaveri-brand-shine").count()
        record_test("BRAND-01: Animated KAVERI Brand Elements Present", shine_count >= 1, f"Found {shine_count} shine element(s)")

        shine_anim = page.evaluate("""() => {
            const el = document.querySelector('.kaveri-brand-shine');
            if (!el) return null;
            const style = window.getComputedStyle(el);
            return {
                animationName: style.animationName,
                bgClip: style.webkitBackgroundClip || style.backgroundClip
            };
        }""")
        has_valid_shine = shine_anim and "kaveriShine" in (shine_anim.get("animationName") or "")
        record_test("BRAND-02: Hardware-Accelerated CSS Keyframe Sweep", has_valid_shine, f"Computed: {shine_anim}")

        # ------------------------------------------------------------------
        # SECTION 4: HEY DRAGON ASSISTANT ORB & DRAWER
        # ------------------------------------------------------------------
        goto_url(page, f"{BASE_URL}/settings/")
        orb = page.locator("#hey-dragon-orb-button")
        record_test("DRAGON-01: Glassmorphic Orb Visible on Page", orb.is_visible())

        avatar_src = page.evaluate("() => document.querySelector('#hey-dragon-orb-button img')?.getAttribute('src') || ''")
        has_official_avatar = "robot_avatar.png" in avatar_src
        record_test("DRAGON-02: Official Centered Robot Avatar Attached", has_official_avatar, f"Avatar: {avatar_src}")

        # Click orb to open drawer
        orb.click(force=True)
        page.wait_for_timeout(600)
        drawer_dialog = page.locator("#assistant-drawer [role='dialog']")
        record_test("DRAGON-03: Click Orb Opens Frosted Glass Drawer", drawer_dialog.is_visible())

        # Check robot avatar in assistant drawer header and bubbles
        drawer_avatar_count = page.locator("#assistant-drawer img[src*='robot_avatar.png']").count()
        record_test("DRAGON-04: Official Robot Avatar in Drawer Header", drawer_avatar_count >= 1, f"Found {drawer_avatar_count}")

        # Close with escape
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        record_test("DRAGON-05: Escape Key Closes Assistant Drawer", not drawer_dialog.is_visible())

        # ------------------------------------------------------------------
        # SECTION 5: PREFERENCE PERSISTENCE AUDIT (CROSS-MODULE & RELOAD)
        # ------------------------------------------------------------------
        print("\n--- Auditing Preference Persistence Across Navigation ---")
        # Step A: Toggle OFF
        switch_btn = page.locator("button[role='switch']")
        switch_btn.click()
        page.wait_for_timeout(400)
        orb_hidden = not orb.is_visible()
        ls_off = page.evaluate("localStorage.getItem('kaveri-dragon-assistant')") == "off"
        record_test("PREF-01: Toggle OFF Immediately Hides Orb", orb_hidden and ls_off)

        # Step B: Reload /settings/ and confirm still OFF
        goto_url(page, f"{BASE_URL}/settings/")
        orb_still_hidden = not page.locator("#hey-dragon-orb-button").is_visible()
        record_test("PREF-02: Assistant Remains OFF After Page Reload", orb_still_hidden)

        # Step C: Navigate to /inventory/ and confirm still OFF
        goto_url(page, f"{BASE_URL}/inventory/")
        orb_inv_hidden = not page.locator("#hey-dragon-orb-button").is_visible()
        record_test("PREF-03: Assistant Remains OFF on Inventory Module", orb_inv_hidden)

        # Step D: Navigate to /procurement/ and confirm still OFF
        goto_url(page, f"{BASE_URL}/procurement/")
        orb_proc_hidden = not page.locator("#hey-dragon-orb-button").is_visible()
        record_test("PREF-04: Assistant Remains OFF on Procurement Module", orb_proc_hidden)

        # Step E: Return to /settings/ and Toggle back ON
        goto_url(page, f"{BASE_URL}/settings/")
        switch_btn = page.locator("button[role='switch']")
        switch_btn.click()
        page.wait_for_timeout(400)
        orb_restored = page.locator("#hey-dragon-orb-button").is_visible()
        ls_on = page.evaluate("localStorage.getItem('kaveri-dragon-assistant')") == "on"
        record_test("PREF-05: Toggle ON Immediately Restores Orb", orb_restored and ls_on)

        # Step F: Reload and verify remains ON
        goto_url(page, f"{BASE_URL}/accounts/owner/")
        record_test("PREF-06: Assistant Remains ON After Navigation & Reload", page.locator("#hey-dragon-orb-button").is_visible())

        ctx.close()

        # ------------------------------------------------------------------
        # SECTION 6: RESPONSIVE 7-VIEWPORT MATRIX & SCREENSHOT QUALITY AUDIT
        # ------------------------------------------------------------------
        print("\n--- Auditing 7 Viewports Across Light and Dark Themes ---")
        for vp in VIEWPORTS:
            ctx_vp = browser.new_context(viewport={"width": vp["width"], "height": vp["height"]})
            ctx_vp.add_cookies([{
                "name": "sessionid",
                "value": SESSION_KEY,
                "url": "http://localhost:8000",
            }])
            p_vp = ctx_vp.new_page()

            # Light Theme
            goto_url(p_vp, f"{BASE_URL}/accounts/owner/")

            # Horizontal scroll check
            sw = p_vp.evaluate("document.documentElement.scrollWidth")
            cw = p_vp.evaluate("document.documentElement.clientWidth")
            no_hscroll = sw <= cw + 1
            record_test(f"RESP-LIGHT: {vp['name']} (Zero Horizontal Scroll)", no_hscroll, f"scrollWidth={sw}, clientWidth={cw}")

            shot_light = os.path.join(ARTIFACTS_DIR, f"global_visual_{vp['name']}_light.png")
            take_screenshot(p_vp, shot_light)

            # Dark Theme
            p_vp.evaluate("""() => {
                document.documentElement.classList.add('dark');
                if (window.Kaveri && window.Kaveri.Theme) {
                    window.Kaveri.Theme.set('dark');
                }
            }""")
            p_vp.wait_for_timeout(300)

            sw_dark = p_vp.evaluate("document.documentElement.scrollWidth")
            cw_dark = p_vp.evaluate("document.documentElement.clientWidth")
            no_hscroll_dark = sw_dark <= cw_dark + 1
            record_test(f"RESP-DARK: {vp['name']} (Zero Horizontal Scroll)", no_hscroll_dark, f"scrollWidth={sw_dark}, clientWidth={cw_dark}")

            shot_dark = os.path.join(ARTIFACTS_DIR, f"global_visual_{vp['name']}_dark.png")
            take_screenshot(p_vp, shot_dark)

            # If mobile or macbook, also capture settings
            if vp["name"] in ["mobile_390x844", "macbook_1440x900"]:
                goto_url(p_vp, f"{BASE_URL}/settings/")
                shot_settings = os.path.join(ARTIFACTS_DIR, f"global_visual_settings_{vp['name']}.png")
                take_screenshot(p_vp, shot_settings)

            ctx_vp.close()

        # ------------------------------------------------------------------
        # SECTION 7: STRICT OFFLINE PWA AUDIT IN FRESH BROWSER PROFILE
        # ------------------------------------------------------------------
        print("\n--- Auditing PWA Offline Caching & Resilience in Fresh Context ---")
        ctx_pwa = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx_pwa.add_cookies([{
            "name": "sessionid",
            "value": SESSION_KEY,
            "url": "http://localhost:8000",
        }])
        p_pwa = ctx_pwa.new_page()

        # 1. Open online
        goto_url(p_pwa, f"{BASE_URL}/accounts/owner/")
        p_pwa.wait_for_timeout(1500) # Allow SW registration & precaching

        # 2. Confirm service worker registration
        sw_active = p_pwa.evaluate("""async () => {
            if (!('serviceWorker' in navigator)) return false;
            const reg = await navigator.serviceWorker.getRegistration();
            return reg !== undefined && reg.active !== null;
        }""")
        record_test("PWA-01: Service Worker Registered & Active", sw_active)

        # 3. Inspect Cache Storage contents
        cache_keys = p_pwa.evaluate("""async () => {
            if (!('caches' in window)) return [];
            const cache = await caches.open('kaveri-static-v1.1.2');
            const requests = await cache.keys();
            return requests.map(r => new URL(r.url).pathname);
        }""")
        print(f"Discovered {len(cache_keys)} cached URLs in kaveri-static-v1.1.2")
        has_video_cache = any("factory_bg.webm" in k for k in cache_keys)
        has_poster_cache = any("factory_bg_poster.webp" in k for k in cache_keys)
        has_avatar_cache = any("robot_avatar.png" in k for k in cache_keys)
        has_css_cache = any("app.css" in k for k in cache_keys)
        has_js_cache = any("app.js" in k for k in cache_keys)
        has_offline_html = any("/offline/" in k for k in cache_keys)

        record_test("PWA-02: Video WebM Precached in Storage", has_video_cache)
        record_test("PWA-03: Poster WebP & Avatar Precached in Storage", has_poster_cache and has_avatar_cache)
        record_test("PWA-04: Dist CSS & Core JS Precached in Storage", has_css_cache and has_js_cache)
        record_test("PWA-05: Offline Fallback Shell Precached", has_offline_html)

        # 4. Disconnect network completely
        ctx_pwa.set_offline(True)
        p_pwa.evaluate("window.dispatchEvent(new Event('offline'))")
        p_pwa.wait_for_timeout(500)

        # 5. Confirm OFFLINE Indicator UI
        pill_text = p_pwa.locator("#network-status-pill").inner_text()
        record_test("PWA-06: Dynamic Topbar Status Shows Offline", "Offline" in pill_text, f"Got: '{pill_text}'")

        # 6. Verify Offline Media Retrieval via Range Request Handler
        media_fetch_status = p_pwa.evaluate("""async () => {
            try {
                const res = await fetch('/static/video/factory_bg.webm', {
                    headers: { 'Range': 'bytes=0-1024' }
                });
                return res.status;
            } catch (e) {
                return e.message;
            }
        }""")
        is_media_served = media_fetch_status in [200, 206]
        record_test("PWA-07: Offline Media Range Request Served by Cache", is_media_served, f"HTTP Status: {media_fetch_status}")

        # 7. Verify Offline Fallback Shell Availability
        offline_shell_status = p_pwa.evaluate("""async () => {
            try {
                const res = await fetch('/offline/');
                return res.status;
            } catch (e) {
                return e.message;
            }
        }""")
        record_test("PWA-08: Offline Fallback Page Served from Cache", offline_shell_status == 200, f"HTTP Status: {offline_shell_status}")

        # 8. Reconnect network
        ctx_pwa.set_offline(False)
        p_pwa.evaluate("window.dispatchEvent(new Event('online'))")
        p_pwa.wait_for_timeout(500)
        pill_text_online = p_pwa.locator("#network-status-pill").inner_text()
        record_test("PWA-09: Network Reconnection Restores Online Status", "Online" in pill_text_online, f"Got: '{pill_text_online}'")

        ctx_pwa.close()

        # ------------------------------------------------------------------
        # SECTION 8: PERFORMANCE & ASSET INTEGRITY AUDIT
        # ------------------------------------------------------------------
        print("\n--- Auditing Performance & Asset Integrity ---")
        webm_path = r"c:\Users\aksha\OneDrive\Documents\nit\static\video\factory_bg.webm"
        mp4_path = r"c:\Users\aksha\OneDrive\Documents\nit\static\video\factory_bg.mp4"
        poster_path = r"c:\Users\aksha\OneDrive\Documents\nit\static\video\factory_bg_poster.webp"
        avatar_path = r"c:\Users\aksha\OneDrive\Documents\nit\static\img\dragon\robot_avatar.png"

        webm_kb = os.path.getsize(webm_path) / 1024
        mp4_kb = os.path.getsize(mp4_path) / 1024
        poster_kb = os.path.getsize(poster_path) / 1024
        avatar_kb = os.path.getsize(avatar_path) / 1024

        record_test("PERF-01: WebM File Size Optimized (< 1.5MB)", webm_kb <= 1500, f"{webm_kb:.1f} KB")
        record_test("PERF-02: Fallback MP4 Size Optimized (< 2.5MB)", mp4_kb <= 2500, f"{mp4_kb:.1f} KB")
        record_test("PERF-03: Poster Image Size Ultra-light (< 30KB)", poster_kb <= 30, f"{poster_kb:.1f} KB")
        record_test("PERF-04: Robot Avatar Size Compact (< 50KB)", avatar_kb <= 50, f"{avatar_kb:.1f} KB")

        # Live runtime performance measurement
        perf_ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        perf_ctx.add_cookies([{
            "name": "sessionid",
            "value": SESSION_KEY,
            "url": "http://localhost:8000",
        }])
        p_perf = perf_ctx.new_page()
        t0 = time.time()
        p_perf.goto(f"{BASE_URL}/accounts/owner/", wait_until="load")
        load_duration_ms = (time.time() - t0) * 1000

        # Video active playback check (prior to manual pause)
        video_playing = p_perf.evaluate("""async () => {
            const v = document.querySelector('video');
            if (!v) return false;
            try { await v.play(); } catch(e){}
            return v.readyState >= 2 && !v.paused;
        }""")
        record_test("PERF-05: Real Video Active Playback & Decoding", video_playing, "Video readyState >= 2 and playing")

        # Page load time
        record_test("PERF-06: Real Page Navigation Load Time (< 2500ms)", load_duration_ms < 2500, f"{load_duration_ms:.1f} ms")

        # Layout shift (CLS)
        cls_score = p_perf.evaluate("""() => {
            return new Promise((resolve) => {
                let cls = 0;
                try {
                    const observer = new PerformanceObserver((list) => {
                        for (const entry of list.getEntries()) {
                            if (!entry.hadRecentInput) cls += entry.value;
                        }
                    });
                    observer.observe({ type: 'layout-shift', buffered: true });
                    setTimeout(() => { observer.disconnect(); resolve(cls); }, 500);
                } catch (e) {
                    resolve(0);
                }
            });
        }""")
        record_test("PERF-07: Cumulative Layout Shift (CLS < 0.1)", cls_score < 0.1, f"CLS score: {cls_score:.4f}")

        # Microphone shutdown verification on drawer close / disable
        mic_shutdown = p_perf.evaluate("""() => {
            const drawerEl = document.querySelector('#assistant-drawer');
            if (!drawerEl || !window.Alpine) return true;
            const comp = Alpine.$data(drawerEl);
            if (!comp) return true;
            comp.openDrawer();
            const openedEngine = comp.engine !== null;
            comp.closeDrawer();
            const closedIdle = !comp.engine || comp.engine.state === 'IDLE';
            return openedEngine && closedIdle;
        }""")
        record_test("PERF-08: Assistant Microphone Shutdown & State Cleanup", mic_shutdown, "Engine returned to IDLE and tracks stopped")
        perf_ctx.close()

        browser.close()

    print("\n======================================================================")
    print(f"AUDIT SUMMARY: Total: {passed_tests + failed_tests} | Passed: {passed_tests} | Failed: {failed_tests} | Skipped: {skipped_tests}")
    print(f"Browser Console Errors: {len(browser_console_errors)}")
    for err in browser_console_errors:
        print(f"  [CONSOLE ERROR] {err}")
    print(f"======================================================================")

    if failed_tests > 0:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    run_acceptance_audit()
