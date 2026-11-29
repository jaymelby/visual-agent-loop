"""
publish_kit.py — End-to-End Customized UI -> 4K 3D Studio Desk + Storyboard + Executive Deck (.pptx & Native .svg)

Takes ANY prototype HTML file (ui.html, an exported customized HTML snapshot from Customize Mode,
or templates/builder_starter.html / custom domain apps) and automatically builds a boardroom-ready
Executive Publishing Kit with zero extra Python packages (uses stdlib + existing Playwright/Edge):

  1. Multi-state Retina captures (1440x900 @ 2x) -> states/state_{default,approved,escalate,next-client}.png
  2. True 16:9 4K monitor textures (1600x900 @ 2.4x = 3840x2160) -> screens/monitor_{left,right}_4k.png
  3. Photorealistic 4K 3D Dual-Monitor Studio Desk (WebGL2) -> desk_hero_4k.png (+ optional monitor crops)
  4. Interactive Figma-Style 4-State Storyboard -> storyboard.html + storyboard_canvas.png
  5. 3 Editorial 16:9 (1920x1080) Executive Slides -> slides/slide_0{1..3}.{html,png,svg}
     (native PowerPoint-editable vector SVGs with embedded crisp renders, zero <foreignObject>)
  6. Native Microsoft PowerPoint Deck -> executive_deck.pptx
     (pure OpenXML PresentationML with native editable text boxes, cards, and embedded high-DPI visuals)
"""

import argparse
import base64
import functools
import html
import http.server
import json
import re
import struct
import sys
import threading
import urllib.parse
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

from render_turn import DOM_TO_SVG_JS, LAYOUT_AUDIT_JS

REPO_ROOT = Path(__file__).resolve().parent
DESK_DIR = REPO_ROOT / "desk-2028"


# =============================================================================
# HELPER: PNG DIMENSIONS & COLOR UTILITIES
# =============================================================================
def png_dimensions(png_path: Path) -> tuple[int, int]:
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG: {png_path}")
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def clean_hex(col: str, fallback: str = "1B4D3E") -> str:
    if not col:
        return fallback
    c = col.strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{6}", c):
        return c.upper()
    if re.fullmatch(r"[0-9a-fA-F]{3}", c):
        return "".join(ch * 2 for ch in c).upper()
    return fallback


def darken_hex(hex_str: str, factor: float = 0.72) -> str:
    h = clean_hex(hex_str)
    r = max(0, min(255, int(int(h[0:2], 16) * factor)))
    g = max(0, min(255, int(int(h[2:4], 16) * factor)))
    b = max(0, min(255, int(int(h[4:6], 16) * factor)))
    return f"{r:02X}{g:02X}{b:02X}"


def xml_esc(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


# =============================================================================
# LOCAL THREADED SERVER FOR 3D DESK + CUSTOM 4K SCREEN MOUNTING
# =============================================================================
class DualRootHandler(http.server.SimpleHTTPRequestHandler):
    """Serves desk-2028/ normally and mounts /_custom/* from the kit screens dir."""

    custom_dir: Path = Path(".")

    def log_message(self, format, *args):
        pass

    def translate_path(self, path):
        parsed = urllib.parse.urlparse(path).path
        if parsed.startswith("/_custom/"):
            rel = urllib.parse.unquote(parsed[len("/_custom/"):]).lstrip("/")
            return str((self.custom_dir / rel).resolve())
        return super().translate_path(path)


class ThreadedServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64


def start_desk_server(desk_dir: Path, custom_screens_dir: Path):
    class BoundHandler(DualRootHandler):
        custom_dir = custom_screens_dir

    handler = functools.partial(BoundHandler, directory=str(desk_dir))
    httpd = ThreadedServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


# =============================================================================
# STAGE 1: DOM METADATA EXTRACTION + MULTI-STATE & 4K MONITOR CAPTURE
# =============================================================================
SCRAPE_META_JS = """
() => {
  if (typeof window.__PUBLISH_META__ === 'function') {
    try { return window.__PUBLISH_META__(); } catch (_) {}
  }
  const txt = (sel, fb = '') => {
    const el = document.querySelector(sel);
    return el ? el.textContent.trim().replace(/\\s+/g, ' ') : fb;
  };
  const rootStyle = getComputedStyle(document.documentElement);
  const brandHex = (rootStyle.getPropertyValue('--brand-spruce') || rootStyle.getPropertyValue('--brand-primary') || '#1B4D3E').trim();
  const accentHex = (rootStyle.getPropertyValue('--accent-ai') || '#58469A').trim();
  const amberHex = (rootStyle.getPropertyValue('--accent-amber') || '#B4631A').trim();

  const kpis = [];
  document.querySelectorAll('.kpi-card').forEach((card, idx) => {
    if (idx >= 3) return;
    const lblEl =
      card.querySelector('[data-edit-path$=".top"]') ||
      card.querySelector('[data-edit-path$=".label"]') ||
      card.querySelector('.kpi-top > span:first-child') ||
      card.querySelector('.kpi-head > span:first-child') ||
      card.querySelector('.kpi-top') ||
      card.querySelector('.kpi-head');
    const lbl = (lblEl ? lblEl.textContent : `Metric ${idx + 1}`).replace(/⋮⋮/g, '').trim().replace(/\\s+/g, ' ');
    const val = card.querySelector('.kpi-val')?.textContent?.trim() || '—';
    const footEl = card.querySelector('.kpi-foot, .kpi-sub');
    let sub = '';
    if (footEl) {
      const parts = Array.from(footEl.children).map(c => c.textContent.trim()).filter(Boolean);
      sub = (parts.length ? parts.join(' · ') : footEl.textContent.trim()).replace(/\\s+/g, ' ');
    }
    kpis.push({ label: lbl.slice(0, 28), val, sub: sub.slice(0, 36) });
  });

  const widgetCount = document.querySelectorAll('.widget-slot').length || document.querySelectorAll('.card').length;
  const customWidgetCount = document.querySelectorAll('[data-widget-type^="custom-"]').length;

  return {
    brandName: txt('.brand-name', 'Enterprise Desk'),
    brandSub: txt('.brand-sub', 'Agentic Operations Workspace'),
    copilotName: txt('[data-edit-path="chrome.copilotTitle"], .copilot-title, .copilot-name', 'AI Co-Pilot'),
    operatorName: txt('.user-name', 'Lead Specialist'),
    activeTitle: txt('.client-name, .record-name, h1', 'Active Client Case'),
    activeSubtitle: txt('.client-sub, .record-sub', 'Live Priority Consultation'),
    proposalTitle: txt('.action-title', 'Human-in-the-Loop Action Approval'),
    kpis: kpis.length ? kpis : [
      { label: 'Active Portfolio', val: '$2.48M', sub: '+6.4% YTD' },
      { label: 'Liquidity Pool', val: '$318.5k', sub: 'Reserve intact' },
      { label: 'Decision SLA', val: '1.4s', sub: '4/4 checks passed' }
    ],
    widgetCount,
    customWidgetCount,
    themeKey: 'spruce',
    themeName: 'Editorial Executive',
    brandHex,
    accentHex,
    amberHex
  };
}
"""


def build_url(html_path: Path, query_params: dict[str, str]) -> str:
    base = html_path.as_uri()
    filtered = {k: v for k, v in query_params.items() if v}
    if not filtered:
        return base
    return f"{base}?{urllib.parse.urlencode(filtered)}"


def wait_page_ready(page, extra_ms: int = 260):
    try:
        page.evaluate("() => Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 3000))])")
    except Exception:
        pass
    try:
        has_hook = page.evaluate("() => '__SCENE_READY__' in window")
        if has_hook:
            page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
        else:
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    except Exception:
        pass
    if extra_ms > 0:
        page.wait_for_timeout(extra_ms)


def capture_ui_states_and_screens(
    browser,
    left_html: Path,
    right_html: Path,
    out_dir: Path,
    left_state: str,
    right_state: str,
    theme: str | None,
    right_theme: str | None,
) -> dict:
    states_dir = out_dir / "states"
    screens_dir = out_dir / "screens"
    states_dir.mkdir(parents=True, exist_ok=True)
    screens_dir.mkdir(parents=True, exist_ok=True)

    # 1. Capture 4 standard states at 1440x900 @ 2x (2880x1800) + extract live metadata
    ctx_std = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2.0)
    page = ctx_std.new_page()
    meta = None

    for st in ("default", "approved", "escalate", "next-client"):
        qp = {"state": st}
        if theme:
            qp["theme"] = theme
        page.goto(build_url(left_html, qp), wait_until="networkidle")
        wait_page_ready(page)
        if st == "default":
            meta = page.evaluate(SCRAPE_META_JS)
        out_png = states_dir / f"state_{st}.png"
        page.screenshot(path=str(out_png))
        print(f"  [STATE] {out_png.relative_to(REPO_ROOT).as_posix()} (2880x1800)")
    ctx_std.close()

    # 2. Capture true 16:9 4K monitor textures (1600x900 @ 2.4x = 3840x2160px)
    ctx_4k = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=2.4)
    p4k = ctx_4k.new_page()

    qp_left = {"state": left_state}
    if theme:
        qp_left["theme"] = theme
    p4k.goto(build_url(left_html, qp_left), wait_until="networkidle")
    wait_page_ready(p4k)
    left_png = screens_dir / "monitor_left_4k.png"
    p4k.screenshot(path=str(left_png))
    print(f"  [4K-LEFT] {left_png.relative_to(REPO_ROOT).as_posix()} (3840x2160)")

    qp_right = {"state": right_state}
    eff_right_theme = right_theme or theme
    if eff_right_theme:
        qp_right["theme"] = eff_right_theme
    p4k.goto(build_url(right_html, qp_right), wait_until="networkidle")
    wait_page_ready(p4k)
    right_png = screens_dir / "monitor_right_4k.png"
    p4k.screenshot(path=str(right_png))
    print(f"  [4K-RIGHT] {right_png.relative_to(REPO_ROOT).as_posix()} (3840x2160)")
    ctx_4k.close()

    return meta or {}


# =============================================================================
# STAGE 2: PHOTOREALISTIC 4K 3D DUAL-MONITOR STUDIO DESK RENDER
# =============================================================================
def render_3d_studio_desk(browser, out_dir: Path, desk_mode: str = "auto", crops: bool = False) -> Path:
    assets_ready = (DESK_DIR / "assets" / "hdri" / "photo_studio_loft_hall_2k.hdr").exists()
    if desk_mode == "assets" or (desk_mode == "auto" and assets_ready):
        scene_file = "desk_scene_assets.html"
    else:
        scene_file = "desk_scene.html"

    screens_dir = out_dir / "screens"
    httpd, port = start_desk_server(DESK_DIR, screens_dir)
    out_desk = out_dir / "desk_hero_4k.png"
    try:
        ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2.0)
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"[uncaught] {e}"))

        url = (
            f"http://127.0.0.1:{port}/{scene_file}"
            f"?left=/_custom/monitor_left_4k.png&right=/_custom/monitor_right_4k.png"
        )
        page.goto(url, wait_until="networkidle")
        page.wait_for_function("window.__SCENE_READY__ === true", timeout=35000)
        page.wait_for_timeout(450)
        page.screenshot(path=str(out_desk))
        print(f"  [3D-DESK] {out_desk.relative_to(REPO_ROOT).as_posix()} (3840x2160 via {scene_file})")

        if crops:
            crop_defs = {
                "crop_left_mon.png": {"x": int(1920 * 0.06), "y": int(1080 * 0.14), "width": int(1920 * 0.45), "height": int(1080 * 0.50)},
                "crop_right_mon.png": {"x": int(1920 * 0.49), "y": int(1080 * 0.14), "width": int(1920 * 0.45), "height": int(1080 * 0.50)},
            }
            for cname, clip in crop_defs.items():
                cp = out_dir / cname
                page.screenshot(path=str(cp), clip=clip)
                print(f"  [3D-CROP] {cp.relative_to(REPO_ROOT).as_posix()}")

        if errors:
            print("  [3D-WARN]", "; ".join(errors[:5]))
        ctx.close()
    finally:
        httpd.shutdown()
    return out_desk


# =============================================================================
# STAGE 3: TAILORED 4-STATE INTERACTIVE STORYBOARD
# =============================================================================
def generate_storyboard(browser, out_dir: Path, meta: dict) -> Path:
    brand_hex = "#" + clean_hex(meta.get("brandHex", "1B4D3E"))
    accent_hex = "#" + clean_hex(meta.get("accentHex", "58469A"))
    amber_hex = "#" + clean_hex(meta.get("amberHex", "B4631A"))
    brand_name = html.escape(meta.get("brandName", "Workspace"))
    active_title = html.escape(meta.get("activeTitle", "Primary Case"))

    sb_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{brand_name} — 4-State Storyboard</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --brand: {brand_hex};
      --ai: {accent_hex};
      --amber: {amber_hex};
      --font-sans: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
      --font-mono: 'JetBrains Mono', Consolas, monospace;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1600px; height: 1060px; overflow: hidden;
      font-family: var(--font-sans); color: #1C2420;
      background-color: #ECEAE3;
      background-image: radial-gradient(#CFCAC0 1.25px, transparent 1.25px);
      background-size: 22px 22px;
    }}
    .bar {{
      position: absolute; top: 16px; left: 22px; right: 22px; height: 50px;
      background: rgba(255,255,255,0.95); border: 1px solid #DDD7CB; border-radius: 12px;
      box-shadow: 0 4px 18px rgba(20,32,27,0.07);
      display: flex; align-items: center; justify-content: space-between; padding: 0 18px;
    }}
    .bar-l {{ display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 13.5px; }}
    .dot {{ width: 10px; height: 10px; border-radius: 3px; background: var(--brand); }}
    .sub {{ font-weight: 500; color: #535E58; font-size: 12.5px; }}
    .pills {{ display: flex; gap: 8px; }}
    .pill {{ padding: 4px 11px; border-radius: 999px; background: #F6F4EE; border: 1px solid #DDD7CB; font-size: 11px; font-weight: 600; color: #4C5751; }}
    .board {{ position: relative; width: 1600px; height: 1060px; }}
    .arrows {{ position: absolute; inset: 0; width: 1600px; height: 1060px; pointer-events: none; }}
    .frame {{
      position: absolute; width: 690px; display: flex; flex-direction: column; gap: 8px;
    }}
    .meta {{ display: flex; align-items: center; justify-content: space-between; }}
    .meta-l {{ display: flex; align-items: center; gap: 8px; }}
    .num {{ font-family: var(--font-mono); font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 5px; background: var(--brand); color: #FFF; }}
    .num.amber {{ background: var(--amber); }}
    .num.ai {{ background: var(--ai); }}
    .name {{ font-size: 13.5px; font-weight: 700; color: #1C2420; }}
    .dims {{ font-family: var(--font-mono); font-size: 10.5px; color: #7B857F; }}
    .shot {{
      width: 690px; height: 431px; border-radius: 12px; overflow: hidden; background: #FFF;
      border: 1.5px solid #D6D0C4; box-shadow: 0 12px 32px rgba(20,32,27,0.12);
    }}
    .shot img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
  </style>
</head>
<body>
  <div class="board">
    <div class="bar">
      <div class="bar-l">
        <span class="dot"></span>
        <span>{brand_name}</span>
        <span style="color:#9BA39E;">/</span>
        <span class="sub">Customized 4-State Interactive Flow · {active_title}</span>
      </div>
      <div class="pills">
        <span class="pill">4 Rendered States · 2880×1800</span>
        <span class="pill">Published via publish_kit.py</span>
      </div>
    </div>

    <svg class="arrows" viewBox="0 0 1600 1060">
      <defs>
        <marker id="ah-g" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,1 L7,4 L0,7 Z" fill="{brand_hex}"/></marker>
        <marker id="ah-a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,1 L7,4 L0,7 Z" fill="{amber_hex}"/></marker>
        <marker id="ah-v" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,1 L7,4 L0,7 Z" fill="{accent_hex}"/></marker>
      </defs>
      <path d="M 756 322 C 796 322, 804 322, 844 322" fill="none" stroke="{brand_hex}" stroke-width="2.4" marker-end="url(#ah-g)"/>
      <path d="M 405 538 C 405 560, 405 568, 405 588" fill="none" stroke="{amber_hex}" stroke-width="2.2" stroke-dasharray="5 4" marker-end="url(#ah-a)"/>
      <path d="M 1195 538 C 1195 560, 1195 568, 1195 588" fill="none" stroke="{accent_hex}" stroke-width="2.2" marker-end="url(#ah-v)"/>
      <rect x="758" y="294" width="84" height="20" rx="10" fill="#FFFFFF" stroke="{brand_hex}" stroke-width="1.2"/>
      <text x="800" y="308" text-anchor="middle" font-size="10" font-weight="700" fill="{brand_hex}">Approve</text>
      <rect x="358" y="551" width="94" height="20" rx="10" fill="#FFFFFF" stroke="{amber_hex}" stroke-width="1.2"/>
      <text x="405" y="565" text-anchor="middle" font-size="10" font-weight="700" fill="{amber_hex}">Escalate</text>
      <rect x="1142" y="551" width="106" height="20" rx="10" fill="#FFFFFF" stroke="{accent_hex}" stroke-width="1.2"/>
      <text x="1195" y="565" text-anchor="middle" font-size="10" font-weight="700" fill="{accent_hex}">Next Queue</text>
    </svg>

    <div class="frame" style="left:60px; top:84px;">
      <div class="meta"><div class="meta-l"><span class="num">01</span><span class="name">Active Consultation &amp; Live Hold</span></div><span class="dims">?state=default</span></div>
      <div class="shot"><img src="states/state_default.png" alt="Default state"/></div>
    </div>
    <div class="frame" style="left:850px; top:84px;">
      <div class="meta"><div class="meta-l"><span class="num">02</span><span class="name">Approved &amp; Audit Logged</span></div><span class="dims">?state=approved</span></div>
      <div class="shot"><img src="states/state_approved.png" alt="Approved state"/></div>
    </div>
    <div class="frame" style="left:60px; top:592px;">
      <div class="meta"><div class="meta-l"><span class="num amber">03</span><span class="name">Exception Escalation Flow</span></div><span class="dims">?state=escalate</span></div>
      <div class="shot"><img src="states/state_escalate.png" alt="Escalate state"/></div>
    </div>
    <div class="frame" style="left:850px; top:592px;">
      <div class="meta"><div class="meta-l"><span class="num ai">04</span><span class="name">Next Priority Queue Record</span></div><span class="dims">?state=next-client</span></div>
      <div class="shot"><img src="states/state_next-client.png" alt="Next client state"/></div>
    </div>
  </div>
</body>
</html>"""

    sb_file = out_dir / "storyboard.html"
    sb_file.write_text(sb_html, encoding="utf-8")
    out_png = out_dir / "storyboard_canvas.png"

    ctx = browser.new_context(viewport={"width": 1600, "height": 1060}, device_scale_factor=2.0)
    page = ctx.new_page()
    page.goto(sb_file.as_uri(), wait_until="networkidle")
    wait_page_ready(page, 220)
    page.screenshot(path=str(out_png))
    ctx.close()
    print(f"  [STORYBOARD] {out_png.relative_to(REPO_ROOT).as_posix()} (3200x2120)")
    return out_png


# =============================================================================
# STAGE 4: 3 BOARDROOM-GRADE 16:9 EXECUTIVE SLIDES (HTML -> 4K PNG + NATIVE SVG)
# =============================================================================
def _render_slide_html_to_png_and_svg(browser, slide_html_path: Path, png_path: Path, svg_path: Path):
    ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2.0)
    page = ctx.new_page()
    page.goto(slide_html_path.as_uri(), wait_until="networkidle")
    wait_page_ready(page, 260)
    audit = page.evaluate(LAYOUT_AUDIT_JS)
    page.screenshot(path=str(png_path))

    # Native PowerPoint SVG export with Windows system-font metrics + embedded raster images
    page.evaluate("""() => {
      document.querySelectorAll('link[href*="fonts.googleapis.com"]').forEach(el => el.remove());
      const st = document.createElement('style');
      st.textContent = `:root {
        --font-sans: 'Segoe UI', Arial, sans-serif !important;
        --font-serif: Georgia, serif !important;
        --font-mono: Consolas, monospace !important;
      }`;
      document.head.appendChild(st);
    }""")
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    svg_markup = page.evaluate(DOM_TO_SVG_JS)

    def _embed_img(m):
        raw_ref = urllib.parse.unquote(m.group(1)).split("?", 1)[0]
        if raw_ref.startswith("file://"):
            img_file = Path(urllib.parse.urlparse(raw_ref).path.lstrip("/"))
        else:
            img_file = (slide_html_path.parent / raw_ref).resolve()
        if not img_file.exists():
            return raw_ref
        ext = img_file.suffix.lower()
        mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/svg+xml" if ext == ".svg" else "image/png")
        b64 = base64.b64encode(img_file.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{b64}"

    svg_markup = re.sub(r'__EMBED_IMG__([^"]+)__', _embed_img, svg_markup)
    svg_path.write_text(svg_markup, encoding="utf-8")
    ctx.close()

    status = "Clean" if not audit["issues"] else f"{len(audit['issues'])} issues: {audit['issues'][0]}"
    print(f"  [SLIDE] {png_path.relative_to(REPO_ROOT).as_posix()} (3840x2160) + .svg ({svg_path.stat().st_size:,} B) | {status}")
    return audit


def generate_executive_slides(browser, out_dir: Path, meta: dict, title_override: str | None, eyebrow_override: str | None, has_3d: bool, right_state: str = "approved") -> list[dict]:
    slides_dir = out_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    brand = html.escape(meta.get("brandName", "Enterprise Workspace"))
    brand_sub = html.escape(meta.get("brandSub", "Agentic Operations Desk"))
    copilot = html.escape(meta.get("copilotName", "AI Co-Pilot"))
    active_title = html.escape(meta.get("activeTitle", "Primary Priority Case"))
    proposal = html.escape(meta.get("proposalTitle", "Human-in-the-Loop Action Release"))
    theme_name = html.escape(meta.get("themeName", "Editorial Executive"))
    widget_cnt = int(meta.get("widgetCount", 7))
    custom_cnt = int(meta.get("customWidgetCount", 0))
    kpis = meta.get("kpis", [])[:3]
    while len(kpis) < 3:
        kpis.append({"label": "Verification SLA", "val": "1.2s", "sub": "4/4 checks passed"})

    brand_hex = clean_hex(meta.get("brandHex", "1B4D3E"))
    brand_dark = darken_hex(brand_hex, 0.58)
    brand_deeper = darken_hex(brand_hex, 0.42)
    accent_hex = clean_hex(meta.get("accentHex", "58469A"))
    amber_hex = clean_hex(meta.get("amberHex", "B4631A"))

    eyebrow = html.escape(eyebrow_override or f"{meta.get('brandName', 'Enterprise').upper()} · EXECUTIVE PROTOTYPE BRIEF")
    s1_headline = html.escape(title_override or f"{meta.get('brandName', 'Enterprise')} Next-Gen AI Workspace — Live Studio Preview")
    date_label = datetime.now().strftime("%b %Y")

    common_css = f"""
    :root {{
      --bg-slide: #F5F2EB;
      --bg-card: #FFFFFF;
      --bg-tint: #FAF8F3;
      --brand: #{brand_hex};
      --brand-dark: #{brand_dark};
      --brand-deeper: #{brand_deeper};
      --ai: #{accent_hex};
      --amber: #{amber_hex};
      --gold: #D9B675;
      --border: #E4DFD4;
      --text-primary: #18211D;
      --text-secondary: #4C5751;
      --text-muted: #7B857F;
      --font-sans: 'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif;
      --font-serif: 'Instrument Serif', Georgia, serif;
      --font-mono: 'JetBrains Mono', Consolas, monospace;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: var(--bg-slide); color: var(--text-primary); font-family: var(--font-sans); -webkit-font-smoothing: antialiased; }}
    .slide {{ width: 1920px; height: 1080px; padding: 42px 54px 32px; display: flex; flex-direction: column; gap: 22px; background: var(--bg-slide); }}
    .masthead {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 32px; }}
    .eyebrow-row {{ display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }}
    .eyebrow {{ font-size: 13px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--brand); }}
    .meta-pill {{ padding: 4px 12px; border-radius: 999px; background: #FFF; border: 1px solid var(--border); font-size: 12px; font-weight: 600; color: var(--text-secondary); }}
    .headline {{ font-size: 36px; font-weight: 800; letter-spacing: -0.025em; line-height: 1.15; color: var(--text-primary); max-width: 1460px; }}
    .brand-chip {{ display: flex; align-items: center; gap: 12px; padding: 10px 18px 10px 12px; border-radius: 16px; background: #FFF; border: 1px solid var(--border); box-shadow: 0 6px 20px rgba(20,34,28,0.05); flex-shrink: 0; }}
    .brand-mark {{ width: 40px; height: 40px; border-radius: 11px; background: linear-gradient(145deg, var(--brand) 0%, var(--brand-dark) 100%); display: grid; place-items: center; color: #FFF; }}
    .foot {{ display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: var(--text-muted); padding-top: 2px; }}
    .mono {{ font-family: var(--font-mono); font-variant-numeric: tabular-nums; }}
    """

    brand_chip_html = f"""
      <div class="brand-chip">
        <div class="brand-mark">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
            <polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>
          </svg>
        </div>
        <div>
          <div style="font-family:var(--font-serif);font-size:21px;line-height:1.05;color:var(--brand);">{brand}</div>
          <div style="font-size:10.5px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--text-muted);margin-top:2px;">{brand_sub}</div>
        </div>
      </div>
    """

    # ---- SLIDE 1: 3D STUDIO VISION HERO ----
    hero_img_rel = "../desk_hero_4k.png" if has_3d else "../states/state_default.png"
    right_state_labels = {
        "approved": "Executed Governance Proof",
        "next-client": "Secondary Priority Case View",
        "escalate": "Compliance Escalation Flow",
        "default": "Live Secondary Workspace",
    }
    hero_caption_l = "Left 32\" 4K Monitor: Live Triage Workspace" if has_3d else "Customized Workspace Canvas (2880×1800)"
    hero_caption_r = (
        f"Right 32\" 4K Monitor: {right_state_labels.get(right_state, right_state.title())}"
        if has_3d
        else "Zero-Build Single-File HTML"
    )

    slide1_html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><title>Slide 1 — 3D Executive Vision</title>
    <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet"/>
    <style>{common_css}
      .grid-1 {{ flex: 1; display: grid; grid-template-columns: 428px 1fr; gap: 22px; min-height: 0; align-items: stretch; }}
      .hero-pillar {{
        border-radius: 24px;
        background: linear-gradient(160deg, var(--brand) 0%, var(--brand-dark) 62%, var(--brand-deeper) 100%);
        border: 1px solid rgba(255,255,255,0.14);
        box-shadow: 0 14px 36px rgba(17,40,32,0.22);
        padding: 26px 26px 24px; color: #F6F3EC; display: flex; flex-direction: column; gap: 15px;
        position: relative; overflow: hidden;
      }}
      .p-kicker {{ font-size: 11.5px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--gold); }}
      .p-card {{ padding: 18px 20px; border-radius: 16px; background: rgba(255,255,255,0.085); border: 1px solid rgba(255,255,255,0.14); display: flex; flex-direction: column; gap: 6px; position: relative; z-index: 2; }}
      .p-big {{ font-size: 46px; font-weight: 800; letter-spacing: -0.03em; color: #FFF; line-height: 1.04; }}
      .p-mini-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; position: relative; z-index: 2; }}
      .p-mini {{ padding: 14px 15px; border-radius: 14px; background: rgba(255,255,255,0.065); border: 1px solid rgba(255,255,255,0.12); display: flex; flex-direction: column; gap: 4px; }}
      .p-ask {{ margin-top: auto; padding: 18px 20px; border-radius: 16px; background: rgba(217,182,117,0.15); border: 1px solid rgba(217,182,117,0.42); display: flex; flex-direction: column; gap: 6px; position: relative; z-index: 2; }}
      .visual-frame {{
        background: #FFF; border: 1px solid var(--border); border-radius: 24px;
        padding: 16px 18px; box-shadow: 0 10px 30px rgba(20,34,28,0.06);
        display: flex; flex-direction: column; justify-content: space-between; gap: 12px; min-height: 0;
      }}
      .visual-top-bar {{ display: flex; align-items: center; justify-content: space-between; padding: 2px 6px; }}
      .visual-shot {{ width: 100%; aspect-ratio: 16 / 9; border-radius: 16px; overflow: hidden; background: #141917; border: 1px solid #242E2A; }}
      .visual-shot img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
      .visual-bar {{ display: flex; align-items: center; justify-content: space-between; padding: 4px 6px 2px; font-size: 13px; color: var(--text-secondary); }}
      .v-badge {{ padding: 5px 13px; border-radius: 999px; background: #E7F3EC; color: #185A43; font-size: 11.5px; font-weight: 700; }}
    </style></head><body><div class="slide">
      <div class="masthead">
        <div>
          <div class="eyebrow-row"><span class="eyebrow">{eyebrow}</span><span class="meta-pill">3D Studio Preview · {date_label}</span><span class="meta-pill">Theme: {theme_name}</span></div>
          <h1 class="headline">{s1_headline}</h1>
        </div>
        {brand_chip_html}
      </div>
      <div class="grid-1">
        <div class="hero-pillar">
          <svg style="position:absolute;right:-60px;bottom:-60px;width:360px;height:360px;opacity:0.09;pointer-events:none;" viewBox="0 0 360 360" fill="none">
            <circle cx="180" cy="180" r="165" stroke="#FFFFFF" stroke-width="1.4"/>
            <circle cx="180" cy="180" r="122" stroke="#D9B675" stroke-width="1.2"/>
            <circle cx="180" cy="180" r="78" stroke="#FFFFFF" stroke-width="1"/>
          </svg>
          <div style="display:flex;justify-content:space-between;align-items:center;position:relative;z-index:2;"><span class="p-kicker">Live Extracted Snapshot</span><span class="mono" style="font-size:11.5px;color:#B6CEC3;">{widget_cnt} Active Modules</span></div>
          <div class="p-card">
            <div style="font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#B6CEC3;">{html.escape(kpis[0]['label'])}</div>
            <div class="p-big">{html.escape(kpis[0]['val'])}</div>
            <div style="font-size:14px;color:#E8F2EC;font-weight:700;">{active_title}</div>
            <div style="font-size:12px;color:#B6CEC3;">{html.escape(kpis[0]['sub'])}</div>
          </div>
          <div class="p-mini-grid">
            <div class="p-mini">
              <div style="font-size:10px;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;color:#B6CEC3;">{html.escape(kpis[1]['label'])}</div>
              <div style="font-size:25px;font-weight:800;color:#FFF;">{html.escape(kpis[1]['val'])}</div>
              <div style="font-size:11px;color:#B6CEC3;">{html.escape(kpis[1]['sub'])}</div>
            </div>
            <div class="p-mini">
              <div style="font-size:10px;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;color:#B6CEC3;">{html.escape(kpis[2]['label'])}</div>
              <div style="font-size:25px;font-weight:800;color:#F3D9A4;">{html.escape(kpis[2]['val'])}</div>
              <div style="font-size:11px;color:#B6CEC3;">{html.escape(kpis[2]['sub'])}</div>
            </div>
          </div>
          <div class="p-card" style="gap:7px;">
            <div style="font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#D9B675;">Active HITL Proposal</div>
            <div style="font-size:16.5px;font-weight:700;color:#FFF;line-height:1.28;">{proposal}</div>
            <div style="font-size:12.5px;color:#C8DDD3;line-height:1.45;">Verified autonomously by {copilot} with explicit human approval prior to execution.</div>
          </div>
          <div class="p-mini-grid">
            <div class="p-mini">
              <div style="font-size:10px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:#B6CEC3;">Pipeline Fidelity</div>
              <div style="font-size:21px;font-weight:800;color:#FFFFFF;">3840×2160</div>
              <div style="font-size:11px;color:#B6CEC3;">Exact-sRGB WebGL2</div>
            </div>
            <div class="p-mini">
              <div style="font-size:10px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:#B6CEC3;">Deployment</div>
              <div style="font-size:21px;font-weight:800;color:#FFFFFF;">0-Build HTML</div>
              <div style="font-size:11px;color:#B6CEC3;">100% Offline Plan-B</div>
            </div>
          </div>
          <div class="p-ask">
            <div style="font-size:11px;font-weight:700;letter-spacing:0.09em;text-transform:uppercase;color:#F3D9A4;">Executive Pipeline Proof</div>
            <div style="font-size:13.5px;font-weight:600;color:#FFF;line-height:1.42;">Customized live in Edge → mapped onto dual 4K 3D monitors &amp; exported to native PowerPoint with zero manual mockup rebuild.</div>
          </div>
        </div>
        <div class="visual-frame">
          <div class="visual-top-bar">
            <span style="font-size:13px;font-weight:700;color:var(--text-primary);letter-spacing:-0.01em;">Photorealistic 4K Dual-Monitor Studio Render · Live Prototype Textures</span>
            <span class="mono" style="font-size:11.5px;color:var(--text-muted);">16:9 Uncropped Full Frame · 16× Anisotropic Filtering</span>
          </div>
          <div class="visual-shot"><img src="{hero_img_rel}" alt="4K 3D Studio Desk with Live Customized UI"/></div>
          <div class="visual-bar">
            <span><strong>{hero_caption_l}</strong> &nbsp;·&nbsp; {hero_caption_r}</span>
            <span class="v-badge">Exact-sRGB 4K Composite · {custom_cnt} Custom Widgets Added</span>
          </div>
        </div>
      </div>
      <div class="foot"><span>{brand} · Confidential Executive Prototype Brief</span><span class="mono">SLIDE 01 / 03 · 16:9 4K NATIVE VECTOR + PPTX</span></div>
    </div></body></html>"""

    # ---- SLIDE 2: LIVE WORKSPACE UI ANATOMY ----
    slide2_html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><title>Slide 2 — Live Workspace Anatomy</title>
    <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet"/>
    <style>{common_css}
      .grid-2 {{ flex: 1; display: grid; grid-template-columns: 1246px 1fr; gap: 24px; min-height: 0; align-items: stretch; }}
      .browser-card {{
        background: #FFF; border: 1px solid var(--border); border-radius: 22px;
        padding: 14px 16px 16px; box-shadow: 0 10px 30px rgba(20,34,28,0.06);
        display: flex; flex-direction: column; justify-content: space-between; gap: 10px; min-height: 0;
      }}
      .b-chrome {{ display: flex; align-items: center; justify-content: space-between; padding: 2px 6px; }}
      .b-dots {{ display: flex; gap: 7px; }}
      .b-dot {{ width: 11px; height: 11px; border-radius: 50%; background: #DCD6CA; }}
      .b-url {{ padding: 4px 14px; border-radius: 999px; background: var(--bg-tint); border: 1px solid var(--border); font-family: var(--font-mono); font-size: 11.5px; color: var(--text-secondary); }}
      .b-shot {{ width: 100%; aspect-ratio: 16 / 10; border-radius: 14px; overflow: hidden; border: 1px solid var(--border); background: #F6F4EE; }}
      .b-shot img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
      .side-stack {{ display: flex; flex-direction: column; gap: 16px; min-height: 0; }}
      .info-card {{
        flex: 1; background: #FFF; border: 1px solid var(--border); border-radius: 20px;
        padding: 22px 24px; box-shadow: 0 6px 20px rgba(20,34,28,0.045);
        display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
      }}
      .info-card.ai {{ background: linear-gradient(180deg, #FFFFFF 0%, #F7F5FC 100%); border-color: #D9D1EF; }}
      .info-card.dark {{ background: linear-gradient(155deg, var(--brand) 0%, var(--brand-dark) 100%); border-color: var(--brand-dark); color: #F6F3EC; }}
      .ic-kicker {{ font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--brand); }}
      .info-card.ai .ic-kicker {{ color: var(--ai); }}
      .info-card.dark .ic-kicker {{ color: var(--gold); }}
      .ic-title {{ font-size: 21px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.2; }}
      .ic-body {{ font-size: 14px; color: var(--text-secondary); line-height: 1.5; }}
      .info-card.dark .ic-body {{ color: #CDE0D7; }}
      .ic-metrics {{ display: flex; gap: 9px; flex-wrap: wrap; }}
      .ic-pill {{ padding: 5px 11px; border-radius: 999px; background: var(--bg-tint); border: 1px solid var(--border); font-size: 11.5px; font-weight: 700; color: var(--text-primary); }}
      .info-card.dark .ic-pill {{ background: rgba(255,255,255,0.12); border-color: rgba(255,255,255,0.2); color: #FFF; }}
    </style></head><body><div class="slide">
      <div class="masthead">
        <div>
          <div class="eyebrow-row"><span class="eyebrow">{eyebrow}</span><span class="meta-pill">Interactive Prototype Anatomy</span></div>
          <h1 class="headline">Modular Three-Zone Workspace with Transparent Human-in-the-Loop AI</h1>
        </div>
        {brand_chip_html}
      </div>
      <div class="grid-2">
        <div class="browser-card">
          <div class="b-chrome">
            <div class="b-dots"><span class="b-dot" style="background:#E08A7B;"></span><span class="b-dot" style="background:#E6C27A;"></span><span class="b-dot" style="background:#79B596;"></span></div>
            <div class="b-url">{brand.lower().replace(' ', '-')}-workspace.html?state=default</div>
            <div class="mono" style="font-size:11.5px;color:var(--brand);font-weight:700;">1440×900 @ 2× Full Frame</div>
          </div>
          <div class="b-shot"><img src="../states/state_default.png" alt="Live Customized UI"/></div>
        </div>
        <div class="side-stack">
          <div class="info-card">
            <div>
              <div class="ic-kicker">01 · Active Case Canvas</div>
              <div class="ic-title" style="margin-top:6px;">{active_title}</div>
            </div>
            <div class="ic-body">Priority queue, live KPI strip, liquidity trend chart, and audit ledger stay synchronized in real time as specialists switch cases or customize widgets.</div>
            <div class="ic-metrics">
              <span class="ic-pill">{html.escape(kpis[0]['val'])}</span>
              <span class="ic-pill">{html.escape(kpis[1]['val'])}</span>
              <span class="ic-pill">{html.escape(kpis[2]['val'])}</span>
            </div>
          </div>
          <div class="info-card ai">
            <div>
              <div class="ic-kicker">02 · {copilot} Governance</div>
              <div class="ic-title" style="margin-top:6px;">{proposal}</div>
            </div>
            <div class="ic-body">Autonomous policy checks run in ~1s with full audit rationale—while irreversible executions strictly require explicit human approval or escalation.</div>
            <div class="ic-metrics">
              <span class="ic-pill" style="color:var(--ai);border-color:#D9D1EF;">4/4 Checks Verified</span>
              <span class="ic-pill">0 Auto-Executions</span>
            </div>
          </div>
          <div class="info-card dark">
            <div>
              <div class="ic-kicker">03 · Live Co-Design Ready</div>
              <div class="ic-title" style="margin-top:6px;">Inline Editing &amp; Drag-and-Drop Grid</div>
            </div>
            <div class="ic-body">Stakeholders click Customize (Ctrl+E) to rewrite copy, drag widgets across zones, split 50/50 cards, and export standalone offline-safe HTML directly into this deck.</div>
            <div class="ic-metrics">
              <span class="ic-pill">{widget_cnt} Modules Live</span>
              <span class="ic-pill">100% Corporate Offline-Safe</span>
            </div>
          </div>
        </div>
      </div>
      <div class="foot"><span>{brand} · Interactive Prototype Architecture</span><span class="mono">SLIDE 02 / 03 · 16:9 4K NATIVE VECTOR + PPTX</span></div>
    </div></body></html>"""

    # ---- SLIDE 3: 4-STATE JOURNEY & STEERING APPROVAL ----
    slide3_html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/><title>Slide 3 — Multi-State Journey</title>
    <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet"/>
    <style>{common_css}
      .states-wrap {{ flex: 1; position: relative; display: flex; min-height: 0; }}
      .states-grid {{ flex: 1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; min-height: 0; align-items: stretch; }}
      .st-card {{
        background: #FFF; border: 1px solid var(--border); border-radius: 20px;
        padding: 18px 18px 16px; box-shadow: 0 8px 24px rgba(20,34,28,0.05);
        display: flex; flex-direction: column; gap: 13px; min-height: 0; position: relative;
      }}
      .st-head {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
      .st-num {{ font-family: var(--font-mono); font-size: 12px; font-weight: 700; padding: 3px 10px; border-radius: 7px; background: var(--brand); color: #FFF; }}
      .st-num.amber {{ background: var(--amber); }}
      .st-num.ai {{ background: var(--ai); }}
      .st-title {{ font-size: 17.5px; font-weight: 800; color: var(--text-primary); line-height: 1.24; letter-spacing: -0.015em; }}
      .st-img {{ width: 100%; aspect-ratio: 16 / 10; border-radius: 12px; overflow: hidden; border: 1px solid var(--border); background: #F6F4EE; flex-shrink: 0; }}
      .st-img img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
      .st-desc {{ font-size: 14.5px; color: var(--text-secondary); line-height: 1.52; }}
      .st-checks {{ display: flex; flex-direction: column; gap: 9px; padding: 14px 14px; border-radius: 13px; background: var(--bg-tint); border: 1px solid var(--border); margin-top: auto; }}
      .st-chk {{ display: flex; align-items: center; gap: 9px; font-size: 13px; font-weight: 600; color: var(--text-primary); }}
      .st-dot {{ width: 18px; height: 18px; border-radius: 50%; background: #E7F3EC; color: var(--brand); display: grid; place-items: center; font-size: 10.5px; font-weight: 800; flex-shrink: 0; }}
      .st-dot.amber {{ background: #FCF1E3; color: var(--amber); }}
      .st-dot.ai {{ background: #EFEAFB; color: var(--ai); }}
      .st-tag {{ padding: 7px 12px; border-radius: 10px; background: #FFFFFF; border: 1px solid var(--border); font-family: var(--font-mono); font-size: 11.5px; font-weight: 700; color: var(--brand); display: flex; justify-content: space-between; align-items: center; }}
      .flow-arrow {{
        position: absolute; top: 214px; width: 32px; height: 32px; border-radius: 50%;
        background: #FFFFFF; border: 1.5px solid var(--border); box-shadow: 0 4px 12px rgba(20,34,28,0.10);
        display: grid; place-items: center; font-size: 14px; font-weight: 800; color: var(--brand); z-index: 6;
      }}
      .bottom-bar {{
        border-radius: 20px;
        background: linear-gradient(135deg, var(--brand) 0%, var(--brand-dark) 100%);
        padding: 20px 28px; color: #FFF;
        display: flex; align-items: center; justify-content: space-between; gap: 24px;
        box-shadow: 0 12px 30px rgba(17,40,32,0.18);
      }}
      .bb-metrics {{ display: flex; gap: 28px; align-items: center; }}
      .bb-m-val {{ font-size: 28px; font-weight: 800; line-height: 1.05; }}
      .bb-m-lbl {{ font-size: 11.5px; color: #C2D9CE; margin-top: 2px; }}
      .bb-cta {{ padding: 12px 22px; border-radius: 12px; background: rgba(217,182,117,0.2); border: 1px solid rgba(217,182,117,0.5); color: #F7DFAD; font-size: 14px; font-weight: 700; white-space: nowrap; }}
    </style></head><body><div class="slide">
      <div class="masthead">
        <div>
          <div class="eyebrow-row"><span class="eyebrow">{eyebrow}</span><span class="meta-pill">End-to-End Decision Flow</span></div>
          <h1 class="headline">Four Verified Interactive States Ready for Executive Pilot &amp; Rollout</h1>
        </div>
        {brand_chip_html}
      </div>
      <div class="states-wrap">
        <div class="flow-arrow" style="left:431px;">→</div>
        <div class="flow-arrow" style="left:889px;color:var(--amber);">→</div>
        <div class="flow-arrow" style="left:1347px;color:var(--ai);">→</div>
        <div class="states-grid">
          <div class="st-card">
            <div class="st-head"><span class="st-num">STEP 01</span><span class="mono" style="font-size:11px;color:var(--text-muted);">?state=default</span></div>
            <div class="st-title">Live Consultation &amp; Hold Triage</div>
            <div class="st-img"><img src="../states/state_default.png" alt="Default"/></div>
            <div class="st-desc">Specialist opens active priority record with real-time intent extraction, automated verification trace, and transparent action proposal.</div>
            <div class="st-checks">
              <div class="st-chk"><span class="st-dot">✓</span><span>4/4 Policy checks in ~1.4s</span></div>
              <div class="st-chk"><span class="st-dot">✓</span><span>Live KPI &amp; reserve floor intact</span></div>
              <div class="st-chk"><span class="st-dot">✓</span><span>Zero auto-execution guardrail</span></div>
            </div>
            <div class="st-tag"><span>Pending Human Approval</span><span>01</span></div>
          </div>
          <div class="st-card">
            <div class="st-head"><span class="st-num">STEP 02</span><span class="mono" style="font-size:11px;color:var(--text-muted);">?state=approved</span></div>
            <div class="st-title">1-Click Approval &amp; Audit Sync</div>
            <div class="st-img"><img src="../states/state_approved.png" alt="Approved"/></div>
            <div class="st-desc">One-click execution settles the hold, recalculates post-action balances live, dispatches client notice, and writes immutable audit hash.</div>
            <div class="st-checks">
              <div class="st-chk"><span class="st-dot">✓</span><span>Balances &amp; ledger updated live</span></div>
              <div class="st-chk"><span class="st-dot">✓</span><span>Client confirmation dispatched</span></div>
              <div class="st-chk"><span class="st-dot">✓</span><span>Instant Undo safety guardrail</span></div>
            </div>
            <div class="st-tag"><span>Executed · Audit Logged</span><span>02</span></div>
          </div>
          <div class="st-card">
            <div class="st-head"><span class="st-num amber">STEP 03</span><span class="mono" style="font-size:11px;color:var(--text-muted);">?state=escalate</span></div>
            <div class="st-title">Policy Exception Escalation</div>
            <div class="st-img"><img src="../states/state_escalate.png" alt="Escalate"/></div>
            <div class="st-desc">Out-of-band items route smoothly to Senior Risk / Compliance with pre-assembled evidence packet and editable handoff memo.</div>
            <div class="st-checks">
              <div class="st-chk"><span class="st-dot amber">!</span><span>Zero re-keying of evidence</span></div>
              <div class="st-chk"><span class="st-dot amber">!</span><span>Editable specialist handoff note</span></div>
              <div class="st-chk"><span class="st-dot amber">!</span><span>Hold safely retained on SLA</span></div>
            </div>
            <div class="st-tag" style="color:var(--amber);"><span>Escalated · SLA Tracked</span><span>03</span></div>
          </div>
          <div class="st-card">
            <div class="st-head"><span class="st-num ai">STEP 04</span><span class="mono" style="font-size:11px;color:var(--text-muted);">?state=next-client</span></div>
            <div class="st-title">Instant Queue Context Switch</div>
            <div class="st-img"><img src="../states/state_next-client.png" alt="Next Client"/></div>
            <div class="st-desc">Transitioning to the next priority queue case refreshes KPIs, trend curves, ledger history, and {copilot} recommendations cleanly.</div>
            <div class="st-checks">
              <div class="st-chk"><span class="st-dot ai">✦</span><span>Zero latency context load</span></div>
              <div class="st-chk"><span class="st-dot ai">✦</span><span>Domain-specific AI brief ready</span></div>
              <div class="st-chk"><span class="st-dot ai">✦</span><span>Calm shift pacing telemetry</span></div>
            </div>
            <div class="st-tag" style="color:var(--ai);"><span>Calm Queue Throughput</span><span>04</span></div>
          </div>
        </div>
      </div>
      <div class="bottom-bar">
        <div>
          <div style="font-size:11.5px;font-weight:700;letter-spacing:0.09em;text-transform:uppercase;color:#F3D9A4;">Steering Committee Readiness</div>
          <div style="font-size:18px;font-weight:700;margin-top:4px;">Zero-build HTML prototype, automated Playwright validation, 4K 3D preview &amp; native PowerPoint kit generated in one pass.</div>
        </div>
        <div class="bb-metrics">
          <div><div class="bb-m-val">4 States</div><div class="bb-m-lbl">Verified @ 2880px</div></div>
          <div><div class="bb-m-val">100%</div><div class="bb-m-lbl">Offline Plan-B Safe</div></div>
          <div class="bb-cta">Ready for Pilot Sign-Off →</div>
        </div>
      </div>
      <div class="foot"><span>{brand} · Multi-State Interactive Journey &amp; Governance Proof</span><span class="mono">SLIDE 03 / 03 · 16:9 4K NATIVE VECTOR + PPTX</span></div>
    </div></body></html>"""

    slide_specs = [
        ("slide_01_vision_3d", slide1_html),
        ("slide_02_workspace_ui", slide2_html),
        ("slide_03_journey_states", slide3_html),
    ]
    audits = []
    for base_name, markup in slide_specs:
        h_path = slides_dir / f"{base_name}.html"
        p_path = slides_dir / f"{base_name}.png"
        s_path = slides_dir / f"{base_name}.svg"
        h_path.write_text(markup, encoding="utf-8")
        audits.append(_render_slide_html_to_png_and_svg(browser, h_path, p_path, s_path))
    return audits


# =============================================================================
# STAGE 5: PURE-PYTHON NATIVE MICROSOFT POWERPOINT (.pptx) GENERATOR
# Zero third-party dependencies — generates spec-compliant 16:9 OOXML with
# native editable text boxes, native cards, and crisp aspect-locked PNG embeds!
# =============================================================================
EMU_PER_INCH = 914400
SLIDE_W = 12192000  # 13.3333 in (16:9 widescreen)
SLIDE_H = 6858000   # 7.5 in


def _px_to_emu(px: float) -> int:
    # Maps 1920x1080 logical slide coordinates cleanly onto 12192000x6858000 EMU
    return int(round(px * 6350))


def _fit_box(img_w: int, img_h: int, box_x: int, box_y: int, box_w: int, box_h: int) -> tuple[int, int, int, int]:
    """Fits image inside box preserving exact aspect ratio (centered)."""
    scale = min(box_w / img_w, box_h / img_h)
    w = int(round(img_w * scale))
    h = int(round(img_h * scale))
    x = box_x + (box_w - w) // 2
    y = box_y + (box_h - h) // 2
    return x, y, w, h


def _sp_rect(sp_id: int, name: str, x: int, y: int, cx: int, cy: int, fill_hex: str, border_hex: str | None = None, radius_adj: int = 8000) -> str:
    ln = (
        f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{border_hex}"/></a:solidFill></a:ln>'
        if border_hex
        else '<a:ln><a:noFill/></a:ln>'
    )
    geom = (
        f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {radius_adj}"/></a:avLst></a:prstGeom>'
        if radius_adj > 0
        else '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    )
    return f"""
    <p:sp>
      <p:nvSpPr><p:cNvPr id="{sp_id}" name="{xml_esc(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
      <p:spPr>
        <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
        {geom}
        <a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>
        {ln}
      </p:spPr>
      <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
    </p:sp>"""


def _sp_text(
    sp_id: int,
    name: str,
    x: int,
    y: int,
    cx: int,
    cy: int,
    paragraphs: list[tuple[str, int, bool, str, str]],
    valign: str = "t",
    pad_lr: int = 45720,
    pad_tb: int = 22860,
) -> str:
    """paragraphs: list of (text, font_size_pt, bold, color_hex, font_face)"""
    p_xml = []
    for text, pt, bold, col, face in paragraphs:
        b_attr = ' b="1"' if bold else ' b="0"'
        sz = int(pt * 100)
        p_xml.append(
            f'<a:p><a:pPr algn="l"><a:lnSpc><a:spcPct val="115000"/></a:lnSpc></a:pPr>'
            f'<a:r><a:rPr lang="en-US" sz="{sz}"{b_attr} dirty="0">'
            f'<a:solidFill><a:srgbClr val="{col}"/></a:solidFill>'
            f'<a:latin typeface="{xml_esc(face)}"/>'
            f'</a:rPr><a:t>{xml_esc(text)}</a:t></a:r></a:p>'
        )
    return f"""
    <p:sp>
      <p:nvSpPr><p:cNvPr id="{sp_id}" name="{xml_esc(name)}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
      <p:spPr>
        <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        <a:noFill/>
      </p:spPr>
      <p:txBody>
        <a:bodyPr wrap="square" lIns="{pad_lr}" tIns="{pad_tb}" rIns="{pad_lr}" bIns="{pad_tb}" anchor="{valign}"/>
        <a:lstStyle/>
        {''.join(p_xml)}
      </p:txBody>
    </p:sp>"""


def _sp_pic(sp_id: int, name: str, rel_id: str, x: int, y: int, cx: int, cy: int) -> str:
    return f"""
    <p:pic>
      <p:nvPicPr>
        <p:cNvPr id="{sp_id}" name="{xml_esc(name)}"/>
        <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
        <p:nvPr/>
      </p:nvPicPr>
      <p:blipFill>
        <a:blip r:embed="{rel_id}"/>
        <a:stretch><a:fillRect/></a:stretch>
      </p:blipFill>
      <p:spPr>
        <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
      </p:spPr>
    </p:pic>"""


def _wrap_slide_xml(bg_hex: str, shapes_xml: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="{bg_hex}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      {shapes_xml}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>"""


def _slide_rels_xml(img_rels: list[tuple[str, str]]) -> str:
    extra = "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{fname}"/>'
        for rid, fname in img_rels
    )
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  {extra}
</Relationships>"""


def build_native_pptx(out_dir: Path, meta: dict, deck_filename: str = "executive_deck.pptx", title_override: str | None = None, has_3d: bool = True) -> Path:
    pptx_path = out_dir / deck_filename
    brand_name = meta.get("brandName", "Enterprise Workspace")
    brand_sub = meta.get("brandSub", "Agentic Operations Desk")
    copilot_name = meta.get("copilotName", "AI Co-Pilot")
    active_title = meta.get("activeTitle", "Primary Priority Case")
    proposal = meta.get("proposalTitle", "Human-in-the-Loop Action Release")
    kpis = meta.get("kpis", [])[:3]
    while len(kpis) < 3:
        kpis.append({"label": "Verification SLA", "val": "1.2s", "sub": "4/4 checks passed"})

    brand_hex = clean_hex(meta.get("brandHex", "1B4D3E"))
    brand_dark = darken_hex(brand_hex, 0.60)
    accent_hex = clean_hex(meta.get("accentHex", "58469A"))
    amber_hex = clean_hex(meta.get("amberHex", "B4631A"))
    bg_hex = "F5F2EB"
    card_bg = "FFFFFF"
    border_hex = "E4DFD4"
    ink = "18211D"
    muted = "535E58"
    gold = "D9B675"

    # Media files to embed into ppt/media/
    hero_src = out_dir / "desk_hero_4k.png" if has_3d else out_dir / "states" / "state_default.png"
    st_def = out_dir / "states" / "state_default.png"
    st_app = out_dir / "states" / "state_approved.png"
    st_esc = out_dir / "states" / "state_escalate.png"
    st_nxt = out_dir / "states" / "state_next-client.png"
    sb_src = out_dir / "storyboard_canvas.png"

    media_map = [
        ("image1.png", hero_src),
        ("image2.png", st_def),
        ("image3.png", st_app),
        ("image4.png", st_esc),
        ("image5.png", st_nxt),
        ("image6.png", sb_src),
    ]

    # ---- SLIDE 1: Native Editable Hero Pillar + 4K 3D Studio Desk ----
    s1 = []
    s1.append(_sp_text(2, "Eyebrow", _px_to_emu(54), _px_to_emu(36), _px_to_emu(1300), _px_to_emu(32),
                       [(f"{brand_name.upper()}  ·  EXECUTIVE PROTOTYPE SHOWCASE", 11, True, brand_hex, "Segoe UI")]))
    s1.append(_sp_text(3, "Title", _px_to_emu(54), _px_to_emu(68), _px_to_emu(1420), _px_to_emu(68),
                       [(title_override or f"{brand_name} Next-Gen AI Workspace — Live Studio Preview", 26, True, ink, "Segoe UI")]))
    # Brand Pill top right
    s1.append(_sp_rect(4, "BrandCard", _px_to_emu(1540), _px_to_emu(38), _px_to_emu(326), _px_to_emu(84), card_bg, border_hex, 14000))
    s1.append(_sp_text(5, "BrandText", _px_to_emu(1558), _px_to_emu(46), _px_to_emu(292), _px_to_emu(70),
                       [(brand_name, 16, True, brand_hex, "Georgia"), (brand_sub.upper(), 8, True, muted, "Segoe UI")]))
    # Dark Left Pillar
    s1.append(_sp_rect(6, "HeroPillar", _px_to_emu(54), _px_to_emu(154), _px_to_emu(460), _px_to_emu(868), brand_dark, None, 6000))
    s1.append(_sp_text(7, "PillarKicker", _px_to_emu(82), _px_to_emu(182), _px_to_emu(404), _px_to_emu(34),
                       [("LIVE EXTRACTED METRICS", 10, True, gold, "Segoe UI")]))
    s1.append(_sp_rect(8, "MetricCard1", _px_to_emu(82), _px_to_emu(226), _px_to_emu(404), _px_to_emu(178), brand_hex, None, 8000))
    s1.append(_sp_text(9, "MetricTxt1", _px_to_emu(102), _px_to_emu(240), _px_to_emu(364), _px_to_emu(152),
                       [(kpis[0]["label"].upper(), 9, True, "C5DCD1", "Segoe UI"),
                        (kpis[0]["val"], 32, True, "FFFFFF", "Segoe UI"),
                        (active_title, 12, True, "E8F2EC", "Segoe UI"),
                        (kpis[0]["sub"], 10, False, "B6CEC3", "Segoe UI")]))
    s1.append(_sp_rect(10, "MetricCard2", _px_to_emu(82), _px_to_emu(422), _px_to_emu(194), _px_to_emu(138), brand_hex, None, 8000))
    s1.append(_sp_text(11, "MetricTxt2", _px_to_emu(96), _px_to_emu(434), _px_to_emu(168), _px_to_emu(116),
                       [(kpis[1]["label"].upper(), 8, True, "C5DCD1", "Segoe UI"),
                        (kpis[1]["val"], 18, True, "FFFFFF", "Segoe UI"),
                        (kpis[1]["sub"], 9, False, "B6CEC3", "Segoe UI")]))
    s1.append(_sp_rect(12, "MetricCard3", _px_to_emu(292), _px_to_emu(422), _px_to_emu(194), _px_to_emu(138), brand_hex, None, 8000))
    s1.append(_sp_text(13, "MetricTxt3", _px_to_emu(306), _px_to_emu(434), _px_to_emu(168), _px_to_emu(116),
                       [(kpis[2]["label"].upper(), 8, True, "C5DCD1", "Segoe UI"),
                        (kpis[2]["val"], 18, True, "F3D9A4", "Segoe UI"),
                        (kpis[2]["sub"], 9, False, "B6CEC3", "Segoe UI")]))
    s1.append(_sp_rect(14, "ProposalCard", _px_to_emu(82), _px_to_emu(580), _px_to_emu(404), _px_to_emu(204), brand_hex, None, 8000))
    s1.append(_sp_text(15, "ProposalTxt", _px_to_emu(102), _px_to_emu(596), _px_to_emu(364), _px_to_emu(174),
                       [("ACTIVE HITL PROPOSAL", 9, True, gold, "Segoe UI"),
                        (proposal, 14, True, "FFFFFF", "Segoe UI"),
                        (f"Verified autonomously by {copilot_name} with explicit human approval prior to execution.", 10.5, False, "D0E4DA", "Segoe UI")]))
    s1.append(_sp_rect(16, "AskCard", _px_to_emu(82), _px_to_emu(806), _px_to_emu(404), _px_to_emu(188), "2A4E41", gold, 8000))
    s1.append(_sp_text(17, "AskTxt", _px_to_emu(102), _px_to_emu(822), _px_to_emu(364), _px_to_emu(158),
                       [("ONE-COMMAND PUBLISHING PROOF", 9, True, gold, "Segoe UI"),
                        ("Customized live in Edge, rendered onto dual 4K 3D monitors, and exported to native editable PowerPoint.", 11.5, True, "FFFFFF", "Segoe UI")]))
    # Right Framed 4K 3D Visual
    s1.append(_sp_rect(18, "HeroVisualCard", _px_to_emu(538), _px_to_emu(154), _px_to_emu(1328), _px_to_emu(868), card_bg, border_hex, 5000))
    hw, hh = png_dimensions(hero_src)
    px, py, pw, ph = _fit_box(hw, hh, _px_to_emu(556), _px_to_emu(172), _px_to_emu(1292), _px_to_emu(778))
    s1.append(_sp_pic(19, "DeskHero4K", "rId2", px, py, pw, ph))
    s1.append(_sp_text(20, "HeroCaption", _px_to_emu(562), _px_to_emu(962), _px_to_emu(1276), _px_to_emu(44),
                       [("Left 32\" 4K Monitor: Live Triage State  ·  Right 32\" 4K Monitor: Executed Governance Proof  ·  Zero Manual Mockup Rebuild", 10.5, False, muted, "Segoe UI")]))
    slide1_xml = _wrap_slide_xml(bg_hex, "".join(s1))
    slide1_rels = _slide_rels_xml([("rId2", "image1.png")])

    # ---- SLIDE 2: Native Editable Workspace UI Anatomy ----
    s2 = []
    s2.append(_sp_text(2, "Eyebrow", _px_to_emu(54), _px_to_emu(36), _px_to_emu(1300), _px_to_emu(32),
                       [(f"{brand_name.upper()}  ·  INTERACTIVE PROTOTYPE ANATOMY", 11, True, brand_hex, "Segoe UI")]))
    s2.append(_sp_text(3, "Title", _px_to_emu(54), _px_to_emu(68), _px_to_emu(1600), _px_to_emu(68),
                       [("Modular Three-Zone Workspace with Transparent Human-in-the-Loop AI", 26, True, ink, "Segoe UI")]))
    s2.append(_sp_rect(4, "UICard", _px_to_emu(54), _px_to_emu(154), _px_to_emu(1224), _px_to_emu(868), card_bg, border_hex, 5000))
    dw, dh = png_dimensions(st_def)
    ux, uy, uw, uh = _fit_box(dw, dh, _px_to_emu(74), _px_to_emu(176), _px_to_emu(1184), _px_to_emu(824))
    s2.append(_sp_pic(5, "LiveWorkspaceUI", "rId2", ux, uy, uw, uh))

    s2.append(_sp_rect(6, "Card1", _px_to_emu(1304), _px_to_emu(154), _px_to_emu(562), _px_to_emu(274), card_bg, border_hex, 6000))
    s2.append(_sp_text(7, "Card1Txt", _px_to_emu(1330), _px_to_emu(174), _px_to_emu(510), _px_to_emu(236),
                       [("01 · ACTIVE CASE CANVAS", 9.5, True, brand_hex, "Segoe UI"),
                        (active_title, 16, True, ink, "Segoe UI"),
                        (f"KPIs: {kpis[0]['val']}  |  {kpis[1]['val']}  |  {kpis[2]['val']}", 11, True, brand_hex, "Consolas"),
                        ("Priority queue, KPI strip, trend curve, and ledger stay synchronized live across client switches and widget edits.", 11, False, muted, "Segoe UI")]))

    s2.append(_sp_rect(8, "Card2", _px_to_emu(1304), _px_to_emu(450), _px_to_emu(562), _px_to_emu(274), "F7F5FC", "D9D1EF", 6000))
    s2.append(_sp_text(9, "Card2Txt", _px_to_emu(1330), _px_to_emu(470), _px_to_emu(510), _px_to_emu(236),
                       [(f"02 · {copilot_name.upper()} GOVERNANCE", 9.5, True, accent_hex, "Segoe UI"),
                        (proposal, 16, True, ink, "Segoe UI"),
                        ("Autonomous policy verification runs in ~1s with full audit rationale—while irreversible actions require explicit approval.", 11, False, muted, "Segoe UI")]))

    s2.append(_sp_rect(10, "Card3", _px_to_emu(1304), _px_to_emu(746), _px_to_emu(562), _px_to_emu(276), brand_dark, None, 6000))
    s2.append(_sp_text(11, "Card3Txt", _px_to_emu(1330), _px_to_emu(766), _px_to_emu(510), _px_to_emu(236),
                       [("03 · LIVE CO-DESIGN & EXPORT", 9.5, True, gold, "Segoe UI"),
                        ("Inline Editing & Drag-and-Drop Grid", 16, True, "FFFFFF", "Segoe UI"),
                        ("Stakeholders customize copy, rearrange cards, toggle 50/50 split columns, and export standalone offline-safe HTML directly into this deck.", 11, False, "D0E4DA", "Segoe UI")]))
    slide2_xml = _wrap_slide_xml(bg_hex, "".join(s2))
    slide2_rels = _slide_rels_xml([("rId2", "image2.png")])

    # ---- SLIDE 3: Native Editable 4-State Interactive Journey ----
    s3 = []
    s3.append(_sp_text(2, "Eyebrow", _px_to_emu(54), _px_to_emu(36), _px_to_emu(1300), _px_to_emu(32),
                       [(f"{brand_name.upper()}  ·  END-TO-END DECISION FLOW", 11, True, brand_hex, "Segoe UI")]))
    s3.append(_sp_text(3, "Title", _px_to_emu(54), _px_to_emu(68), _px_to_emu(1700), _px_to_emu(68),
                       [("Four Verified Interactive States Ready for Executive Pilot & Rollout", 26, True, ink, "Segoe UI")]))

    steps_info = [
        ("STEP 01", brand_hex, "Live Consultation & Hold", "Active case loaded with real-time intent extraction and 4/4 policy checks.", "rId2", st_def),
        ("STEP 02", brand_hex, "Approved & Audit Synced", "1-click execution settles hold, updates balances, and records audit trail.", "rId3", st_app),
        ("STEP 03", amber_hex, "Exception Escalation", "Out-of-band items route to Compliance / Senior Desk with full context.", "rId4", st_esc),
        ("STEP 04", accent_hex, "Next Queue Switch", "Instant refresh of KPIs, trend chart, ledger, and Co-Pilot brief.", "rId5", st_nxt),
    ]
    sid = 4
    card_w = 438
    gap = 20
    for idx, (tag, col, st_title, st_desc, rid, img_p) in enumerate(steps_info):
        cx0 = 54 + idx * (card_w + gap)
        s3.append(_sp_rect(sid, f"StepCard{idx+1}", _px_to_emu(cx0), _px_to_emu(156), _px_to_emu(card_w), _px_to_emu(684), card_bg, border_hex, 5000)); sid += 1
        s3.append(_sp_rect(sid, f"StepPill{idx+1}", _px_to_emu(cx0 + 18), _px_to_emu(176), _px_to_emu(112), _px_to_emu(34), col, None, 20000)); sid += 1
        s3.append(_sp_text(sid, f"StepPillTxt{idx+1}", _px_to_emu(cx0 + 22), _px_to_emu(179), _px_to_emu(104), _px_to_emu(28),
                           [(tag, 9.5, True, "FFFFFF", "Consolas")])); sid += 1
        s3.append(_sp_text(sid, f"StepTitle{idx+1}", _px_to_emu(cx0 + 18), _px_to_emu(220), _px_to_emu(card_w - 36), _px_to_emu(58),
                           [(st_title, 14, True, ink, "Segoe UI")])); sid += 1
        iw, ih = png_dimensions(img_p)
        ix, iy, fw, fh = _fit_box(iw, ih, _px_to_emu(cx0 + 18), _px_to_emu(282), _px_to_emu(card_w - 36), _px_to_emu(286))
        s3.append(_sp_pic(sid, f"StepImg{idx+1}", rid, ix, iy, fw, fh)); sid += 1
        s3.append(_sp_text(sid, f"StepDesc{idx+1}", _px_to_emu(cx0 + 18), _px_to_emu(584), _px_to_emu(card_w - 36), _px_to_emu(236),
                           [(st_desc, 11.5, False, muted, "Segoe UI")])); sid += 1

    s3.append(_sp_rect(sid, "BottomBar", _px_to_emu(54), _px_to_emu(864), _px_to_emu(1812), _px_to_emu(156), brand_dark, None, 5000)); sid += 1
    s3.append(_sp_text(sid, "BottomTxt", _px_to_emu(84), _px_to_emu(882), _px_to_emu(1300), _px_to_emu(120),
                       [("STEERING COMMITTEE READINESS", 10, True, gold, "Segoe UI"),
                        ("Zero-build HTML prototype, automated Playwright verification, 4K 3D preview & native PowerPoint deck produced in one pass.", 14.5, True, "FFFFFF", "Segoe UI")])); sid += 1
    s3.append(_sp_rect(sid, "ReadyPill", _px_to_emu(1484), _px_to_emu(908), _px_to_emu(346), _px_to_emu(68), "2A4E41", gold, 15000)); sid += 1
    s3.append(_sp_text(sid, "ReadyTxt", _px_to_emu(1504), _px_to_emu(922), _px_to_emu(310), _px_to_emu(44),
                       [("Ready for Pilot Sign-Off →", 13, True, "F7DFAD", "Segoe UI")])); sid += 1
    slide3_xml = _wrap_slide_xml(bg_hex, "".join(s3))
    slide3_rels = _slide_rels_xml([("rId2", "image2.png"), ("rId3", "image3.png"), ("rId4", "image4.png"), ("rId5", "image5.png")])

    # ---- SLIDE 4: Appendix — High-DPI Figma-Style Storyboard ----
    s4 = []
    s4.append(_sp_text(2, "Eyebrow", _px_to_emu(54), _px_to_emu(26), _px_to_emu(1500), _px_to_emu(34),
                       [(f"{brand_name.upper()}  ·  APPENDIX: FULL MULTI-STATE STORYBOARD CANVAS", 11, True, brand_hex, "Segoe UI")]))
    sw, sh = png_dimensions(sb_src)
    sx, sy, sw_e, sh_e = _fit_box(sw, sh, _px_to_emu(54), _px_to_emu(72), _px_to_emu(1812), _px_to_emu(966))
    s4.append(_sp_pic(3, "StoryboardCanvas", "rId2", sx, sy, sw_e, sh_e))
    slide4_xml = _wrap_slide_xml(bg_hex, "".join(s4))
    slide4_rels = _slide_rels_xml([("rId2", "image6.png")])

    # Standard OOXML Package Files
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
  <Override PartName="/ppt/slides/slide2.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
  <Override PartName="/ppt/slides/slide3.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
  <Override PartName="/ppt/slides/slide4.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    core_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
  xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>{xml_esc(brand_name)} — Executive Prototype Deck</dc:title>
  <dc:creator>Visual Agent Loop (publish_kit.py)</dc:creator>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:modified>
</cp:coreProperties>"""

    app_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Visual Agent Loop Publisher</Application>
  <Slides>4</Slides>
  <PresentationFormat>Widescreen</PresentationFormat>
</Properties>"""

    pres_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:sldIdLst>
    <p:sldId id="256" r:id="rId2"/>
    <p:sldId id="257" r:id="rId3"/>
    <p:sldId id="258" r:id="rId4"/>
    <p:sldId id="259" r:id="rId5"/>
  </p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>
  <p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>"""

    pres_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide3.xml"/>
  <Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide4.xml"/>
  <Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
</Relationships>"""

    slide_master = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
  <p:txStyles>
    <p:titleStyle><a:lvl1pPr><a:defRPr sz="3200" b="1"/></a:lvl1pPr></p:titleStyle>
    <p:bodyStyle><a:lvl1pPr><a:defRPr sz="1600"/></a:lvl1pPr></p:bodyStyle>
    <p:otherStyle><a:lvl1pPr><a:defRPr sz="1400"/></a:lvl1pPr></p:otherStyle>
  </p:txStyles>
</p:sldMaster>"""

    slide_master_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

    slide_layout = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

    slide_layout_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

    theme_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Executive Warm">
  <a:themeElements>
    <a:clrScheme name="Executive Warm">
      <a:dk1><a:srgbClr val="18211D"/></a:dk1>
      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="{brand_hex}"/></a:dk2>
      <a:lt2><a:srgbClr val="F5F2EB"/></a:lt2>
      <a:accent1><a:srgbClr val="{brand_hex}"/></a:accent1>
      <a:accent2><a:srgbClr val="{accent_hex}"/></a:accent2>
      <a:accent3><a:srgbClr val="{amber_hex}"/></a:accent3>
      <a:accent4><a:srgbClr val="D9B675"/></a:accent4>
      <a:accent5><a:srgbClr val="3E8E6E"/></a:accent5>
      <a:accent6><a:srgbClr val="535E58"/></a:accent6>
      <a:hlink><a:srgbClr val="{brand_hex}"/></a:hlink>
      <a:folHlink><a:srgbClr val="{accent_hex}"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Executive">
      <a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="Executive">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="28575"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>"""

    with zipfile.ZipFile(pptx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("docProps/core.xml", core_xml)
        zf.writestr("docProps/app.xml", app_xml)
        zf.writestr("ppt/presentation.xml", pres_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels)
        zf.writestr("ppt/theme/theme1.xml", theme_xml)

        zf.writestr("ppt/slides/slide1.xml", slide1_xml)
        zf.writestr("ppt/slides/_rels/slide1.xml.rels", slide1_rels)
        zf.writestr("ppt/slides/slide2.xml", slide2_xml)
        zf.writestr("ppt/slides/_rels/slide2.xml.rels", slide2_rels)
        zf.writestr("ppt/slides/slide3.xml", slide3_xml)
        zf.writestr("ppt/slides/_rels/slide3.xml.rels", slide3_rels)
        zf.writestr("ppt/slides/slide4.xml", slide4_xml)
        zf.writestr("ppt/slides/_rels/slide4.xml.rels", slide4_rels)

        for target_name, src_file in media_map:
            zf.write(src_file, f"ppt/media/{target_name}")

    print(f"  [PPTX] {pptx_path.relative_to(REPO_ROOT).as_posix()} ({pptx_path.stat().st_size:,} bytes, 4 editable 16:9 slides)")
    return pptx_path


# =============================================================================
# CLI ENTRYPOINT
# =============================================================================
def main():
    parser = argparse.ArgumentParser(
        description="Publish any customized UI prototype -> 4K 3D Studio Desk + Storyboard + Native PowerPoint (.pptx & .svg)"
    )
    parser.add_argument("html_file", help="Path to source prototype HTML (e.g., ui.html, exported custom HTML, or templates/builder_starter.html)")
    parser.add_argument("--out-dir", default="renders/executive_kit", help="Output kit directory (default: renders/executive_kit)")
    parser.add_argument("--left-state", default="default", help="Query state for Left 4K monitor (default: default)")
    parser.add_argument("--right-html", default=None, help="Optional second HTML file for Right 4K monitor")
    parser.add_argument("--right-state", default="approved", help="Query state for Right 4K monitor (default: approved)")
    parser.add_argument("--theme", default=None, help="Optional theme query param for Left UI (spruce|navy|slate|midnight)")
    parser.add_argument("--right-theme", default=None, help="Optional theme query param for Right UI")
    parser.add_argument("--title", default=None, help="Optional Slide 1 executive headline override")
    parser.add_argument("--eyebrow", default=None, help="Optional slide masthead eyebrow override")
    parser.add_argument("--deck-name", default="executive_deck.pptx", help="Output .pptx filename (default: executive_deck.pptx)")
    parser.add_argument("--desk-scene", choices=["auto", "assets", "procedural"], default="auto", help="3D desk lookdev mode")
    parser.add_argument("--skip-3d", action="store_true", help="Skip WebGL2 3D studio desk render (faster slide-only build)")
    parser.add_argument("--crops", action="store_true", help="Save zoomed 4K monitor crops alongside desk_hero_4k.png")
    args = parser.parse_args()

    left_html = Path(args.html_file).resolve()
    if not left_html.exists():
        print(f"ERROR: Source HTML not found: {args.html_file}")
        sys.exit(1)
    right_html = Path(args.right_html).resolve() if args.right_html else left_html
    if not right_html.exists():
        print(f"ERROR: Right-monitor HTML not found: {args.right_html}")
        sys.exit(1)

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"PUBLISH_KIT_START: {left_html.name} -> {out_dir.relative_to(REPO_ROOT).as_posix() if out_dir.is_relative_to(REPO_ROOT) else out_dir}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--enable-webgl", "--ignore-gpu-blocklist", "--use-angle=d3d11"],
        )

        # Stage 1: Capture 4 states + 2x 4K 16:9 monitor textures + scrape live DOM metadata
        meta = capture_ui_states_and_screens(
            browser, left_html, right_html, out_dir, args.left_state, args.right_state, args.theme, args.right_theme
        )
        (out_dir / "publish_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

        # Stage 2: Photorealistic 4K 3D Dual-Monitor Studio Desk
        has_3d = not args.skip_3d
        if has_3d:
            render_3d_studio_desk(browser, out_dir, desk_mode=args.desk_scene, crops=args.crops)

        # Stage 3: Tailored 4-State Figma-Style Storyboard
        generate_storyboard(browser, out_dir, meta)

        # Stage 4: 3 Executive 16:9 Slides (4K PNG + Native Editable Vector SVG)
        audits = generate_executive_slides(browser, out_dir, meta, args.title, args.eyebrow, has_3d=has_3d, right_state=args.right_state)

        browser.close()

    # Stage 5: Real Native Microsoft PowerPoint .pptx Deck (Zero External Dependencies)
    build_native_pptx(out_dir, meta, deck_filename=args.deck_name, title_override=args.title, has_3d=has_3d)

    slide_issues = sum(len(a["issues"]) for a in audits)
    print(f"PUBLISH_KIT_SUCCESS: {out_dir.as_posix()} (4 states, 2x 4K screens, {'4K 3D desk, ' if has_3d else ''}storyboard, 3 slides PNG+SVG, native .pptx | slide layout issues: {slide_issues})")


if __name__ == "__main__":
    main()
