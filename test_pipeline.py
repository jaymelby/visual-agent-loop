"""
test_pipeline.py — Automated Verification Suite for:
  1. templates/builder_starter.html (Reusable Enterprise AI Builder Starter:
     queue switch, HITL approval, 4-theme switcher, drag-and-drop & 50/50 split,
     inline editing, 30-step Undo/Redo, reload persistence, Reset, and offline audit)
  2. publish_kit.py outputs (4K 3D Studio Desk dimensions, 4 Retina states,
     valid XML native PowerPoint .svg slides with zero <foreignObject>, and
     OOXML-valid native executive_deck.pptx integrity across zip/XML/rels/media)
"""

import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def read_png_size(p: Path) -> tuple[int, int]:
    data = p.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {p}"
    return struct.unpack(">II", data[16:24])


def assert_clean_layout(page, label: str):
    metrics = page.evaluate(
        """() => {
          const vw = window.innerWidth, vh = window.innerHeight;
          const sw = document.documentElement.scrollWidth;
          const sh = document.documentElement.scrollHeight;
          const brokenImgs = Array.from(document.querySelectorAll('img')).filter(i => !i.complete || i.naturalWidth === 0).length;
          return { vw, vh, sw, sh, brokenImgs };
        }"""
    )
    assert metrics["sw"] <= metrics["vw"] + 1, f"[{label}] Horizontal overflow: {metrics}"
    assert metrics["sh"] <= metrics["vh"] + 2, f"[{label}] Vertical overflow: {metrics}"
    assert metrics["brokenImgs"] == 0, f"[{label}] Broken images: {metrics}"


def verify_builder_starter():
    starter = (ROOT / "templates" / "builder_starter.html").resolve()
    assert starter.exists(), "templates/builder_starter.html missing!"
    console_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2.0)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(f"[uncaught] {e}"))

        page.goto(starter.as_uri(), wait_until="networkidle")
        page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        page.evaluate("() => localStorage.clear()")
        page.reload(wait_until="networkidle")
        page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        assert_clean_layout(page, "starter-default")

        # 1. Verify __PUBLISH_META__ hook returns structured metadata
        meta = page.evaluate("() => window.__PUBLISH_META__()")
        assert meta["brandName"] == "Meridian Ops"
        assert len(meta["kpis"]) == 3

        # 2. Priority Queue record switch & HITL Approval + Undo
        page.click('[data-record="apex"]')
        assert "Apex MedTech" in page.inner_text(".record-hero")
        page.click('[data-record="northstar"]')
        page.click('[data-decision="approved"]')
        assert "claim released" in page.inner_text(".kpi-grid").lower()
        page.click('[data-decision="pending"]')
        assert "claim hold" in page.inner_text(".kpi-grid").lower()
        assert_clean_layout(page, "starter-hitl")

        # 3. Enter Customize Mode + 1-Click Brand Theme Studio (Midnight Dark)
        page.click("#btn-edit-mode")
        assert "edit-text-mode" in (page.get_attribute("body", "class") or "")
        page.click("#btn-toggle-theme")
        page.click('[data-theme-key="midnight"]')
        bg_var = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--bg-canvas').trim()")
        assert bg_var.lower() == "#101619", f"Expected midnight bg #101619, got {bg_var}"
        page.click("#btn-theme-close")
        assert_clean_layout(page, "starter-midnight")

        # 4. Widget Palette 50/50 split widgets + Inline Text Edit + Undo/Redo!
        page.click("#btn-toggle-palette")
        page.wait_for_timeout(200)
        page.click('.palette-item[data-palette-type="custom-donut"]')
        page.click('.palette-item[data-palette-type="custom-notes"]')
        assert page.locator('[data-widget-type="custom-donut"].span-half').count() == 1
        assert page.locator('[data-widget-type="custom-notes"].span-half').count() == 1
        page.click("#btn-palette-close")
        page.wait_for_timeout(200)

        brand_el = page.locator('[data-edit-path="brand.name"]')
        brand_el.click()
        page.keyboard.press("Control+A")
        page.keyboard.type("Meridian Global AI")
        page.keyboard.press("Enter")
        assert "Meridian Global AI" in page.inner_text(".brand-name")

        # Test Undo & Redo buttons
        page.click("#btn-undo")
        assert "Meridian Ops" in page.inner_text(".brand-name")
        page.click("#btn-redo")
        assert "Meridian Global AI" in page.inner_text(".brand-name")
        assert_clean_layout(page, "starter-undo-redo")

        # 5. Reload persistence & clean Reset
        page.reload(wait_until="networkidle")
        page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        assert "Meridian Global AI" in page.inner_text(".brand-name")
        assert page.locator('[data-widget-type="custom-donut"].span-half').count() == 1

        page.click("#btn-edit-mode")
        page.click("#btn-reset")
        assert "Meridian Ops" in page.inner_text(".brand-name")
        assert page.locator('[data-widget-type="custom-donut"]').count() == 0
        page.click("#btn-done-edit")
        assert_clean_layout(page, "starter-reset")

        # 6. Offline Plan B audit
        off_ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2.0)
        off_page = off_ctx.new_page()
        off_page.route("**/*", lambda r: r.abort() if r.request.url.startswith(("http://", "https://")) else r.continue_())
        off_page.goto(starter.as_uri(), wait_until="domcontentloaded")
        off_page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        assert_clean_layout(off_page, "starter-offline")
        off_ctx.close()
        browser.close()

    assert not console_errors, f"Builder starter console errors: {console_errors}"
    print("  [PASS] templates/builder_starter.html (6 journeys: meta, HITL, themes, 50/50 widgets, Undo/Redo, persistence, offline)")


def verify_published_kit(kit_dir: Path, expect_brand: str):
    assert kit_dir.exists(), f"Published kit dir missing: {kit_dir}"

    # 1. States (4x 2880x1800)
    for st in ("default", "approved", "escalate", "next-client"):
        sp = kit_dir / "states" / f"state_{st}.png"
        assert sp.exists(), f"Missing state PNG: {sp}"
        assert read_png_size(sp) == (2880, 1800), f"Unexpected state dimensions for {sp}"

    # 2. 4K Dual Monitor Textures & 4K 3D Studio Desk (3840x2160)
    for m in ("monitor_left_4k.png", "monitor_right_4k.png"):
        mp = kit_dir / "screens" / m
        assert read_png_size(mp) == (3840, 2160), f"Unexpected 4K screen size: {mp}"
    desk = kit_dir / "desk_hero_4k.png"
    assert read_png_size(desk) == (3840, 2160), f"Unexpected 3D desk size: {desk}"

    # 3. Storyboard (3200x2120)
    sb = kit_dir / "storyboard_canvas.png"
    assert read_png_size(sb) == (3200, 2120), f"Unexpected storyboard size: {sb}"

    # 4. 3 Executive Slides (3840x2160 PNG + valid XML native .svg with zero <foreignObject>)
    for name in ("slide_01_vision_3d", "slide_02_workspace_ui", "slide_03_journey_states"):
        png_p = kit_dir / "slides" / f"{name}.png"
        svg_p = kit_dir / "slides" / f"{name}.svg"
        assert read_png_size(png_p) == (3840, 2160), f"Unexpected slide PNG size: {png_p}"
        svg_txt = svg_p.read_text(encoding="utf-8")
        assert "<foreignObject" not in svg_txt, f"<foreignObject> leaked into {svg_p}"
        assert "data:image/png;base64," in svg_txt, f"Embedded raster missing in {svg_p}"
        ET.fromstring(svg_txt)  # Must parse cleanly as strict XML!

    # 5. Native PowerPoint .pptx OOXML Integrity Validation
    pptx_p = kit_dir / "executive_deck.pptx"
    assert pptx_p.exists() and pptx_p.stat().st_size > 100_000, f"Invalid PPTX: {pptx_p}"
    with zipfile.ZipFile(pptx_p, "r") as zf:
        assert zf.testzip() is None, f"Corrupt zip archive: {pptx_p}"
        names = set(zf.namelist())
        required = {
            "[Content_Types].xml", "_rels/.rels", "ppt/presentation.xml",
            "ppt/slideMasters/slideMaster1.xml", "ppt/slideLayouts/slideLayout1.xml",
            "ppt/theme/theme1.xml",
            "ppt/slides/slide1.xml", "ppt/slides/slide2.xml",
            "ppt/slides/slide3.xml", "ppt/slides/slide4.xml",
            "ppt/media/image1.png", "ppt/media/image2.png", "ppt/media/image3.png",
            "ppt/media/image4.png", "ppt/media/image5.png", "ppt/media/image6.png",
        }
        missing = required - names
        assert not missing, f"PPTX missing required OOXML parts: {missing}"
        # Parse every XML & .rels part strictly
        for member in names:
            if member.endswith((".xml", ".rels")):
                ET.fromstring(zf.read(member))
        # Confirm live brand text landed in Slide 1 native text box
        s1_txt = zf.read("ppt/slides/slide1.xml").decode("utf-8")
        assert expect_brand in s1_txt, f"Expected brand '{expect_brand}' in PPTX Slide 1"

    print(f"  [PASS] {kit_dir.relative_to(ROOT).as_posix()} (4 states, 2x 4K screens, 4K 3D desk, storyboard, 3 native SVGs, OOXML-verified 4-slide .pptx)")


def main():
    verify_builder_starter()
    verify_published_kit(ROOT / "renders" / "executive_kit", "Alder &amp; Cove")
    verify_published_kit(ROOT / "renders" / "meridian_kit", "Meridian Ops")
    print("PIPELINE_TESTS_PASSED: Reusable starter template + 2 full UI-to-3D-and-PPTX executive kits verified cleanly!")


if __name__ == "__main__":
    main()
