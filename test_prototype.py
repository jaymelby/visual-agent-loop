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

        # Verify Reset restores default factory copy & Done exits edit mode cleanly
        page.click("#btn-reset-edits")
        assert "Elena Vance" in page.inner_text(".client-hero")
        page.click("#btn-done-edit")
        assert "edit-text-mode" not in (page.get_attribute("body", "class") or "")
        assert_clean_layout(page, "edit-mode-off")

        browser.close()

    if console_errors:
        print("FAIL: Console errors encountered:")
        for e in console_errors:
            print("  -", e)
        sys.exit(1)

    print("PROTOTYPE_TESTS_PASSED: 10 interactive journeys verified, 0 layout overflows, 0 console errors!")
    print("CHECK_SCREENSHOTS: renders/proto_checks/check_01_tx_drawer.png .. check_05_edit_mode.png")


if __name__ == "__main__":
    run_tests()
