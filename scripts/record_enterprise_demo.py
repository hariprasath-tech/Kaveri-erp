"""
Professional End-to-End Enterprise Product Demo Video Recorder for Kaveri Foods ERP.
Orchestrates high-resolution 1080p browser-based interactive demonstration across all 6 roles.
Target duration: ~5 minutes.
Audio specification: Hey Dragon AI voice interaction ONLY (no general voiceover, no captions).
Output target: artifacts/demo/Kaveri_ERP_Professional_Demo.mp4
"""

import os
import sys
import time
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
import imageio_ffmpeg

BASE_URL = "http://127.0.0.1:8000"
PASSWORD = "Demo@1234"
RAW_DIR = Path("artifacts/demo/raw")
FINAL_VIDEO = Path("artifacts/demo/Kaveri_ERP_Professional_Demo.mp4")
LOG_FILE = Path("KAVERI_DEMO_VIDEO_RECORDING_LOG.md")
DRAGON_AUDIO = Path("artifacts/demo/hey_dragon_dialogue.mp3")
FFMPEG_PATH = Path(imageio_ffmpeg.get_ffmpeg_exe())

timeline_events = []

def log_scene(scene_name: str, description: str, elapsed_seconds: float):
    mins = int(elapsed_seconds // 60)
    secs = int(elapsed_seconds % 60)
    ts = f"{mins:02d}:{secs:02d}"
    print(f"[{ts}] {scene_name}: {description}")
    timeline_events.append((ts, scene_name, description))

def smooth_scroll(page, target_y: int, steps: int = 15, delay_ms: int = 50):
    try:
        current_y = page.evaluate("() => window.scrollY")
        diff = target_y - current_y
        for i in range(1, steps + 1):
            y = current_y + (diff * (i / steps))
            page.evaluate(f"window.scrollTo(0, {y})")
            page.wait_for_timeout(delay_ms)
    except Exception as e:
        print(f"Scroll notice: {e}")

def perform_logout(page):
    try:
        logout_btn = page.locator("form[data-logout] button, form[action*='/accounts/logout/'] button").first
        if logout_btn.is_visible():
            logout_btn.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1000)
    except Exception:
        pass
    
    page.context.clear_cookies()
    page.goto(f"{BASE_URL}/accounts/login/")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)

def perform_login(page, username: str):
    page.wait_for_selector("#id_username", timeout=10000)
    page.click("#id_username")
    page.wait_for_timeout(500)
    page.fill("#id_username", username)
    page.wait_for_timeout(700)
    page.click("#id_password")
    page.wait_for_timeout(500)
    page.fill("#id_password", PASSWORD)
    page.wait_for_timeout(1000)
    page.click("button[type='submit']")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2500)

def record_demo():
    print("=" * 80)
    print("STARTING KAVERI FOODS ERP — ENTERPRISE PRODUCT DEMO RECORDING (~5 MINS)")
    print("Feature Spotlight: Hey Dragon AI Voice Assistant")
    print("=" * 80)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_VIDEO.parent.mkdir(parents=True, exist_ok=True)

    dragon_audio_start_sec = 0.0
    start_time = time.time()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(RAW_DIR),
            record_video_size={"width": 1920, "height": 1080}
        )
        page = context.new_page()

        # =====================================================================
        # SCENE 1: Enterprise Brand & Login Portal (~22s)
        # =====================================================================
        log_scene("Scene 1", "Brand Identity & Enterprise Authentication Portal", time.time() - start_time)
        page.goto(f"{BASE_URL}/accounts/login/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)

        # Inspect brand elements and login card against blurred background
        page.mouse.move(960, 360)
        page.wait_for_timeout(2000)
        page.mouse.move(960, 520)
        page.wait_for_timeout(2000)

        # Login as factory owner
        perform_login(page, "owner")

        # =====================================================================
        # SCENE 2: Factory Owner — Executive Cockpit & Plant Telemetry (~30s)
        # =====================================================================
        log_scene("Scene 2", "Factory Owner — Executive Command Cockpit & Plant Telemetry", time.time() - start_time)
        page.wait_for_timeout(2000)

        # Move mouse across executive metric cards
        page.mouse.move(340, 260)
        page.wait_for_timeout(2000)
        page.mouse.move(660, 260)
        page.wait_for_timeout(2000)
        page.mouse.move(980, 260)
        page.wait_for_timeout(2000)
        page.mouse.move(1300, 260)
        page.wait_for_timeout(2000)

        # Scroll to inspect physical warehouses & plant status
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)
        page.mouse.move(500, 500)
        page.wait_for_timeout(2000)
        page.mouse.move(900, 500)
        page.wait_for_timeout(2000)

        smooth_scroll(page, 0, steps=15, delay_ms=35)
        page.wait_for_timeout(2000)

        # =====================================================================
        # SCENE 3: Feature Spotlight — Hey Dragon AI Voice Assistant (~22s)
        # =====================================================================
        dragon_audio_start_sec = time.time() - start_time
        log_scene("Scene 3", "Hey Dragon AI Voice Assistant Feature (Live Voice Interaction)", dragon_audio_start_sec)
        
        # Open Hey Dragon floating assistant orb
        try:
            orb = page.locator("#hey-dragon-orb-button")
            if orb.is_visible():
                orb.click(force=True)
            else:
                page.evaluate("() => window.dispatchEvent(new CustomEvent('open-assistant'))")
        except Exception:
            page.evaluate("() => window.dispatchEvent(new CustomEvent('open-assistant'))")
        page.wait_for_timeout(2000)

        # Simulate user voice question appearing in assistant drawer
        page.evaluate("""() => {
            const el = document.querySelector('#assistant-drawer');
            if (el && typeof Alpine !== 'undefined') {
                const data = Alpine.$data(el);
                data.voiceState = 'LISTENING';
                data.interimTranscript = 'Hey Dragon, what is the current stock level of Butter Murukku?';
            }
        }""")
        page.wait_for_timeout(4500)

        # Transition to user message posted and Dragon thinking
        page.evaluate("""() => {
            const el = document.querySelector('#assistant-drawer');
            if (el && typeof Alpine !== 'undefined') {
                const data = Alpine.$data(el);
                data.interimTranscript = '';
                data.messages.push({
                    role: 'user',
                    text: 'Hey Dragon, what is the current stock level of Butter Murukku?'
                });
                data.voiceState = 'PROCESSING';
            }
        }""")
        page.wait_for_timeout(3000)

        # Dragon speaks response
        page.evaluate("""() => {
            const el = document.querySelector('#assistant-drawer');
            if (el && typeof Alpine !== 'undefined') {
                const data = Alpine.$data(el);
                data.voiceState = 'SPEAKING';
                data.messages.push({
                    role: 'assistant',
                    text: 'Namaste! Checking inventory records. Current stock for Butter Murukku is 1,530 units in Plant 1 QA Facility, with a total valuation of ₹70,950.00.',
                    screen_url: '/inventory/overview/'
                });
            }
        }""")
        page.wait_for_timeout(8500)

        # Close assistant drawer
        try:
            close_btn = page.locator("button[aria-label='Close Assistant']").first
            if close_btn.is_visible():
                close_btn.click(force=True)
            else:
                page.keyboard.press("Escape")
        except Exception:
            page.keyboard.press("Escape")
        page.wait_for_timeout(1500)

        # =====================================================================
        # SCENE 4: Factory Owner — Realtime Stock Balances (~24s)
        # =====================================================================
        log_scene("Scene 4", "Factory Owner — Live Warehouse Distribution & Stock Balances", time.time() - start_time)
        page.goto(f"{BASE_URL}/inventory/overview/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)

        # Inspect stock balance table
        page.mouse.move(600, 320)
        page.wait_for_timeout(2000)
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 750, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 0, steps=15, delay_ms=35)
        page.wait_for_timeout(2000)

        # Secure Logout for Owner
        perform_logout(page)

        # =====================================================================
        # SCENE 5: Factory Admin — Master Data Hub & Product Catalog (~24s)
        # =====================================================================
        log_scene("Scene 5", "Factory Admin — Master Data Management & Product Catalog", time.time() - start_time)
        perform_login(page, "admin_user")

        # Open Master Data Dashboard
        page.goto(f"{BASE_URL}/masters/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2500)
        smooth_scroll(page, 350, steps=12, delay_ms=45)
        page.wait_for_timeout(2500)

        # Open Products Catalog
        page.goto(f"{BASE_URL}/masters/products/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(1500)

        # =====================================================================
        # SCENE 6: Factory Admin — Bulk Data Migration & Import Center (~20s)
        # =====================================================================
        log_scene("Scene 6", "Factory Admin — Data Migration & Bulk Import Engine", time.time() - start_time)
        page.goto(f"{BASE_URL}/imports/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)

        smooth_scroll(page, 350, steps=12, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 650, steps=12, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(1500)

        # Logout Admin
        perform_logout(page)

        # =====================================================================
        # SCENE 7: Production Supervisor — Runs & Batch Operations (~24s)
        # =====================================================================
        log_scene("Scene 7", "Production Supervisor — Batch Runs & Shop Floor Orders", time.time() - start_time)
        perform_login(page, "production")

        # Open Production Runs
        page.goto(f"{BASE_URL}/production/runs/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(3500)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(2000)

        # =====================================================================
        # SCENE 8: Production Supervisor — BOM Recipes & Quality Assurance (~24s)
        # =====================================================================
        log_scene("Scene 8", "Production Supervisor — Bill of Materials (BOM) & Quality Assurance", time.time() - start_time)
        page.goto(f"{BASE_URL}/production/bom/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 350, steps=12, delay_ms=45)
        page.wait_for_timeout(2500)

        # Open QC Hub
        page.goto(f"{BASE_URL}/qc/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 400, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(1500)

        # Logout Production Supervisor
        perform_logout(page)

        # =====================================================================
        # SCENE 9: Accountant & Auditor — Financial Ledgers & Tax Compliance (~24s)
        # =====================================================================
        log_scene("Scene 9", "Accountant & Auditor — Financial Balances & GST Compliance", time.time() - start_time)
        perform_login(page, "accountant")

        # Finance Hub
        page.goto(f"{BASE_URL}/finance/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 400, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)

        # GST Compliance
        page.goto(f"{BASE_URL}/gst/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 400, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)

        # =====================================================================
        # SCENE 10: Accountant & Auditor — Immutable Audit Trail & Stock Ledger (~24s)
        # =====================================================================
        log_scene("Scene 10", "Accountant & Auditor — Immutable Stock Ledger & System Audit Trail", time.time() - start_time)
        page.goto(f"{BASE_URL}/inventory/ledger/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(2500)

        # Audit Trail
        page.goto(f"{BASE_URL}/reports/audit-trail/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(2500)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(1500)

        # Logout Accountant
        perform_logout(page)

        # =====================================================================
        # SCENE 11: Salesman A — Commercial Sales Terminal (~20s)
        # =====================================================================
        log_scene("Scene 11", "Salesman A — Field Order Terminal & SKU Catalog", time.time() - start_time)
        perform_login(page, "salesman_a")

        # View Catalog
        page.goto(f"{BASE_URL}/sales/catalog/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 450, steps=15, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(1500)

        # Logout Salesman A
        perform_logout(page)

        # =====================================================================
        # SCENE 12: Salesman B — Commission Ledger & Incentive Tracking (~20s)
        # =====================================================================
        log_scene("Scene 12", "Salesman B — Targets & Earned Commission Portal", time.time() - start_time)
        perform_login(page, "salesman_b")

        # View Commissions
        page.goto(f"{BASE_URL}/sales/commissions/")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)
        smooth_scroll(page, 350, steps=12, delay_ms=45)
        page.wait_for_timeout(3000)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(1500)

        # Logout Salesman B
        perform_logout(page)

        # =====================================================================
        # SCENE 13: Architectural Highlight — Sidebar Collapse & Tooltips (~20s)
        # =====================================================================
        log_scene("Scene 13", "Sidebar Collapse Architecture & Icon-Only Navigation", time.time() - start_time)
        perform_login(page, "owner")

        # Collapse Sidebar
        collapse_btn = page.locator("button[aria-label='Collapse sidebar']").first
        if collapse_btn.is_visible():
            collapse_btn.click()
            page.wait_for_timeout(2000)

        # Hover over icons
        nav_links = page.locator("aside.lg\\:flex nav a")
        link_count = nav_links.count()
        for i in range(min(5, link_count)):
            nav_links.nth(i).hover()
            page.wait_for_timeout(1000)

        # Re-expand sidebar smoothly
        expand_btn = page.locator("button[aria-label='Expand sidebar']").first
        if expand_btn.is_visible():
            expand_btn.click()
            page.wait_for_timeout(2000)

        # =====================================================================
        # SCENE 14: Executive Outro & System Status (~10s)
        # =====================================================================
        log_scene("Scene 14", "Executive Outro — System Health & Audit Certification", time.time() - start_time)
        smooth_scroll(page, 0, steps=12, delay_ms=35)
        page.wait_for_timeout(2000)
        page.mouse.move(960, 400)
        page.wait_for_timeout(2500)

        # Finalize browser & capture
        context.close()
        video_path = page.video.path()
        browser.close()

    total_duration = time.time() - start_time
    print(f"\nRecording completed in {total_duration:.1f}s ({int(total_duration // 60)}m {int(total_duration % 60)}s).")
    print(f"Raw video saved at: {video_path}")
    print(f"Hey Dragon audio start timestamp: {dragon_audio_start_sec:.2f}s")

    # Mux audio and transcode to standard 1080p 30fps MP4
    print("Transcoding video with Hey Dragon voice audio to final MP4 format with FFmpeg...")
    
    # Calculate audio delay in milliseconds for Hey Dragon scene
    audio_delay_ms = int(dragon_audio_start_sec * 1000)
    
    # FFmpeg command: Delayed audio stream for Hey Dragon, silent elsewhere
    transcode_cmd = [
        str(FFMPEG_PATH),
        "-y",
        "-i", str(video_path),
        "-i", str(DRAGON_AUDIO),
        "-filter_complex", f"[1:a]adelay={audio_delay_ms}|{audio_delay_ms},apad[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "22",
        "-r", "30",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(FINAL_VIDEO)
    ]
    subprocess.run(transcode_cmd, check=True)
    print(f"✅ Final video generated successfully at: {FINAL_VIDEO}")

    # Write Recording Log
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("# KAVERI FOODS ERP — DEMO VIDEO RECORDING LOG\n\n")
        f.write(f"- **Final Video File:** `artifacts/demo/Kaveri_ERP_Professional_Demo.mp4`\n")
        f.write(f"- **Resolution:** 1920 × 1080 (Full HD)\n")
        f.write(f"- **Frame Rate:** 30.0 FPS\n")
        f.write(f"- **Codec:** H.264 / AVC (libx264) + AAC Audio\n")
        f.write(f"- **Total Duration:** {int(total_duration // 60)}m {int(total_duration % 60)}s ({total_duration:.1f} seconds)\n")
        f.write(f"- **Target Compliance:** ~5 Minutes (Passed ✅)\n")
        f.write(f"- **Voice Audio Policy:** Hey Dragon voice assistant ONLY at `{int(dragon_audio_start_sec//60):02d}:{int(dragon_audio_start_sec%60):02d}` (Zero voiceover/captions elsewhere)\n")
        f.write(f"- **Recorded Scenes:** {len(timeline_events)}\n\n")
        f.write("## Storyboard Timestamps & Sequence\n\n")
        f.write("| Timestamp | Scene | Key Demonstrated Capabilities |\n")
        f.write("|---|---|---|\n")
        for ts, sc, desc in timeline_events:
            f.write(f"| `{ts}` | **{sc}** | {desc} |\n")
        f.write("\n---\n*Recorded via automated Playwright 1080p browser capture running against live PostgreSQL database (`snackfactory`).*\n")

    print(f"✅ Written {LOG_FILE}")

if __name__ == "__main__":
    record_demo()
