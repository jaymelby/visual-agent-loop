"""Automated Playwright click-path & visual regression test for the interactive UI prototype."""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def assert_clean_layout(page, label: str):
    dims = page.evaluate(
        "() => ({ sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, vw: window.innerWidth, vh: window.innerHeight })"
    )
    if dims["sw"] > dims["vw"] + 1 or dims["sh"] > dims["vh"] + 2:
        raise AssertionError(f"[{label}] Layout overflow detected: {dims}")


def run_tests():
    html_path = Path("ui.html").resolve()
    out_dir = Path("renders/proto_checks")
    out_dir.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page = context.new_page()
        page.on(
            "console",
            lambda m: console_errors.append(f"[{m.type}] {m.text}")
            if m.type in ("error", "warning")
            else None,
        )
        page.on("pageerror", lambda e: console_errors.append(f"[uncaught] {e}"))

        page.goto(html_path.as_uri(), wait_until="networkidle")
        page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        assert_clean_layout(page, "initial")

        # 1. Test Chart Timeframe Switching (3M -> 12M)
        page.click('button[data-range="3M"]')
        assert "active" in (page.get_attribute('button[data-range="3M"]', "class") or "")
        page.click('button[data-range="12M"]')

        # 2. Test Call Mute & Hold toggles
        page.click("#btn-mute")
        assert "active-ctrl" in (page.get_attribute("#btn-mute", "class") or "")
        page.click("#btn-mute")

        # 3. Test Ledger Row Slide-Over Drawer
        page.locator(".ledger-table tbody tr").first.click()
        assert page.locator("#detail-drawer.open").count() == 1
        page.screenshot(path=str(out_dir / "check_01_tx_drawer.png"))
        page.keyboard.press("Escape")
        assert page.locator("#detail-drawer.open").count() == 0

        # 4. Test Co-Pilot Suggestion Chip + Custom Live Prompt
        page.click('button[data-chip="0"]')
        assert page.locator(".copilot-reply").count() == 1
        page.fill("#copilot-input", "What are the wire fees?")
        page.press("#copilot-input", "Enter")
        assert page.locator(".copilot-reply").count() == 2
        assert_clean_layout(page, "copilot-replies")
        page.screenshot(path=str(out_dir / "check_02_copilot_chat.png"))

        # 5. Test Toggle Switch (Send on approve) & Edit Modal
        page.click("#toggle-send")
        assert "off" in (page.get_attribute("#toggle-send", "class") or "")
        page.click("#toggle-send")
        page.click("#btn-edit")
        assert page.locator("#edit-modal.open").count() == 1
        page.keyboard.press("Escape")

        # 6. Test Escalate Modal Open & Close
        page.click("#btn-escalate")
        assert page.locator("#escalate-modal.open").count() == 1
        page.keyboard.press("Escape")

        # 7. Test Approve & Release Primary CTA -> KPIs & State Mutation
        page.click("#btn-approve")
        kpi_text = page.inner_text(".kpi-grid")
        assert "$275,950" in kpi_text
        assert "wire released" in kpi_text.lower()
        assert_clean_layout(page, "approved")

        # 8. Test Wrap Up -> Next Client (Patel 529) & Queue Switch to Lindqvist + Laurent
        page.click("#btn-next-client")
        assert "Marcus & Priya Patel" in page.inner_text(".client-hero")
        assert_clean_layout(page, "patel")

        page.click('.queue-card[data-client="lindqvist"]')
        assert "Dr. Henrik Lindqvist" in page.inner_text(".client-hero")
        assert_clean_layout(page, "lindqvist")
        page.screenshot(path=str(out_dir / "check_03_lindqvist.png"))

        page.click('.queue-card[data-client="laurent"]')
        assert "Camille Laurent" in page.inner_text(".client-hero")
        assert_clean_layout(page, "laurent")

        # 9. Test Ctrl+K Command Palette
        page.click("#search-trigger")
        assert page.locator("#cmd-modal.open").count() == 1
        page.fill("#cmd-input", "Policy")
        assert "Policy Playbooks" in page.inner_text("#cmd-list")
        page.screenshot(path=str(out_dir / "check_04_cmd_palette.png"))
        page.keyboard.press("Escape")

        # 10. Test Inline Text Editing Mode, Two-Way State Sync, Persistence & Reset
        page.click('.queue-card[data-client="vance"]')
        page.click("#btn-edit-mode")
        assert "edit-text-mode" in (page.get_attribute("body", "class") or "")
        assert_clean_layout(page, "edit-mode-on")

        # Edit client name inline and verify sidebar queue + live call pill sync!
        name_el = page.locator('[data-edit-path="client.name"]')
        name_el.click()
        page.keyboard.press("Control+A")
        page.keyboard.type("Eleanor Vance-Sterling")
        page.keyboard.press("Enter")
        assert "Eleanor Vance-Sterling" in page.inner_text(".client-hero")
        assert "Eleanor Vance-Sterling" in page.inner_text('.queue-card[data-client="vance"]')
        assert "Eleanor Vance-Sterling" in page.inner_text("#live-pill-host")

        # Edit a KPI value inline and verify it persists & causes zero layout overflow
        kpi_val = page.locator('[data-edit-path="client.kpisApproved.0.val"], [data-edit-path="client.kpisPending.0.val"]').first
        kpi_val.click()
        page.keyboard.press("Control+A")
        page.keyboard.type("$3,150,000")
        page.keyboard.press("Enter")
        assert "$3,150,000" in page.inner_text(".kpi-grid")
        assert_clean_layout(page, "edit-mode-after-edits")
        page.screenshot(path=str(out_dir / "check_05_edit_mode.png"))

        # Verify Reset restores default factory copy
        page.click("#btn-reset-edits")
        assert "Elena Vance" in page.inner_text(".client-hero")

        # 11. Test Drag-and-Drop Widget Reordering (Chart dragged above KPI Strip!)
        page.locator('[data-widget-id="w-chart"]').hover()
        page.wait_for_timeout(160)
        chart_handle = page.locator('[data-drag-widget="w-chart"]').bounding_box()
        hero_slot = page.locator('[data-widget-id="w-hero"]').bounding_box()
        assert chart_handle and hero_slot
        page.mouse.move(chart_handle["x"] + chart_handle["width"] / 2, chart_handle["y"] + chart_handle["height"] / 2)
        page.mouse.down()
        page.mouse.move(hero_slot["x"] + hero_slot["width"] / 2, hero_slot["y"] + hero_slot["height"] - 4, steps=12)
        page.mouse.up()
        center_ids = page.evaluate("() => Array.from(document.querySelectorAll('#center-canvas > .widget-slot')).map(e => e.dataset.widgetId)")
        assert center_ids.index("w-chart") < center_ids.index("w-kpis"), f"Expected w-chart before w-kpis, got {center_ids}"
        assert_clean_layout(page, "dnd-reordered")

        # 12. Test Widget Palette Drag-and-Drop + 50/50 Half-Width Split + Inline Edit + Reload Persistence + Reset
        page.click("#btn-toggle-palette")
        assert "open" in (page.get_attribute("#widget-palette", "class") or "")
        page.wait_for_timeout(260)
        page.screenshot(path=str(out_dir / "check_06_widget_palette.png"))

        # Drag Policy Alert from Palette to top of Center Canvas
        alert_pal = page.locator('.palette-item[data-palette-type="custom-policy-alert"]').bounding_box()
        assert alert_pal
        page.mouse.move(alert_pal["x"] + alert_pal["width"] / 2, alert_pal["y"] + alert_pal["height"] / 2)
        page.mouse.down()
        page.mouse.move(hero_slot["x"] + hero_slot["width"] / 2, hero_slot["y"] + 8, steps=14)
        page.mouse.up()
        assert page.locator('[data-widget-type="custom-policy-alert"]').count() == 1

        # 1-click add Portfolio Donut & Advisor Notes (both default to 50/50 half-width side-by-side!)
        page.click('.palette-item[data-palette-type="custom-donut"]')
        page.click('.palette-item[data-palette-type="custom-notes"]')
        assert page.locator('[data-widget-type="custom-donut"].span-half').count() == 1
        assert page.locator('[data-widget-type="custom-notes"].span-half').count() == 1

        # Inline edit text inside the newly dropped Policy Alert widget!
        alert_title = page.locator('[data-widget-type="custom-policy-alert"] .card-title').first
        alert_title.click()
        page.keyboard.press("Control+A")
        page.keyboard.type("Lisbon SWIFT Priority Clearance Active")
        page.keyboard.press("Enter")
        assert "Lisbon SWIFT Priority Clearance Active" in page.inner_text('[data-widget-type="custom-policy-alert"]')
        assert_clean_layout(page, "dnd-palette-widgets")

        # Close palette, screenshot top custom layout (with hover pill audit) + bottom 50/50 side-by-side widgets!
        page.click(".palette-close")
        page.evaluate("() => { document.getElementById('center-canvas').scrollTop = 0; }")
        page.locator('[data-widget-type="custom-policy-alert"]').hover()
        page.wait_for_timeout(260)
        page.screenshot(path=str(out_dir / "check_07_dnd_custom_layout.png"))

        page.evaluate("() => { const el = document.getElementById('center-canvas'); el.scrollTop = el.scrollHeight; }")
        page.locator('[data-widget-type="custom-donut"]').hover()
        page.wait_for_timeout(180)
        page.screenshot(path=str(out_dir / "check_08_half_widgets.png"))

        # Reload page & verify dropped widgets + custom text persisted in localStorage!
        page.reload(wait_until="networkidle")
        page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        assert "Lisbon SWIFT Priority Clearance Active" in page.inner_text('[data-widget-type="custom-policy-alert"]')
        assert page.locator('[data-widget-type="custom-donut"].span-half').count() == 1
        assert_clean_layout(page, "dnd-reloaded")

        # Clean reset back to factory defaults & exit Customize Mode
        page.click("#btn-edit-mode")
        page.click("#btn-reset-edits")
        assert page.locator('[data-widget-type="custom-policy-alert"]').count() == 0
        page.click("#btn-done-edit")
        assert "edit-text-mode" not in (page.get_attribute("body", "class") or "")
        assert_clean_layout(page, "edit-mode-off")

        browser.close()

    if console_errors:
        print("FAIL: Console errors encountered:")
        for e in console_errors:
            print("  -", e)
        sys.exit(1)

    print("PROTOTYPE_TESTS_PASSED: 12 interactive journeys verified, 0 layout overflows, 0 console errors!")
    print("CHECK_SCREENSHOTS: renders/proto_checks/check_01_tx_drawer.png .. check_08_half_widgets.png")


if __name__ == "__main__":
    run_tests()
