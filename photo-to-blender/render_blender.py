"""
photo-to-blender/render_blender.py — Reusable Headless Blender Cycles Runner & Photo-vs-Render Diff Board

Executes any Blender Python scene builder via tools/blender/blender.exe (Cycles ONEAPI GPU + AgX + OIDN),
verifies clean execution, and automatically renders a crisp side-by-side comparison board comparing
the original reference photo against the Blender Cycles reconstruction using headless Microsoft Edge.
"""

import argparse
import html
import struct
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
DEFAULT_BLENDER = REPO_ROOT / "tools" / "blender" / "blender.exe"


def _png_size(p: Path) -> tuple[int, int]:
    d = p.read_bytes()
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", d[16:24])
    return (1200, 800)


def build_comparison_board(
    ref_photo: Path,
    render_png: Path,
    out_compare: Path,
    title: str,
    subtitle: str,
    render_meta: str,
    left_badge: str = "Original Reference Photo",
    right_badge: str = "Blender 5.3 Cycles Reconstruction",
):
    """Generates an aspect-matched side-by-side comparison board via headless Edge."""
    rw, rh = _png_size(render_png)
    aspect = rw / max(rh, 1)
    board_w = 2400
    # Compute exact panel image height so panels fill edge-to-edge with zero wasted letterbox bars!
    panel_img_w = (board_w - 68 - 24 - 56) / 2.0  # ~1126px
    panel_img_h = int(round(panel_img_w / max(aspect, 0.5)))
    board_h = max(780, min(1400, panel_img_h + 188))

    board_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: {board_w}px; height: {board_h}px; overflow: hidden;
      background: #141716; color: #F4F2EC;
      font-family: 'Segoe UI Variable', 'Segoe UI', Arial, sans-serif;
      -webkit-font-smoothing: antialiased;
    }}
    .wrap {{
      width: {board_w}px; height: {board_h}px; padding: 28px 34px 26px;
      display: flex; flex-direction: column; gap: 18px;
    }}
    .head {{
      display: flex; align-items: baseline; justify-content: space-between;
      border-bottom: 1px solid rgba(255,255,255,0.12); padding-bottom: 14px;
    }}
    .title {{ font-size: 26px; font-weight: 700; letter-spacing: -0.02em; }}
    .sub {{ font-size: 14px; color: #A6B0AC; margin-left: 14px; font-weight: 500; }}
    .meta {{ font-family: Consolas, monospace; font-size: 13px; color: #D9B675; }}
    .grid {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 24px; min-height: 0; }}
    .panel {{
      display: flex; flex-direction: column; gap: 10px; min-height: 0;
      background: #1C201E; border: 1px solid rgba(255,255,255,0.10);
      border-radius: 16px; padding: 14px;
    }}
    .bar {{ display: flex; align-items: center; justify-content: space-between; padding: 0 4px; }}
    .pill {{
      font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
      padding: 4px 12px; border-radius: 999px;
      background: rgba(255,255,255,0.10); color: #EAE8E1;
    }}
    .pill.blender {{ background: #1B4D3E; color: #E8F5EE; border: 1px solid #2E7D63; }}
    .cap {{ font-family: Consolas, monospace; font-size: 12px; color: #95A09B; }}
    .img-box {{
      flex: 1; min-height: 0; border-radius: 10px; overflow: hidden;
      background: #0D0F0E; display: grid; place-items: center;
    }}
    .img-box img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="head">
      <div><span class="title">{html.escape(title)}</span><span class="sub">{html.escape(subtitle)}</span></div>
      <div class="meta">{html.escape(render_meta)}</div>
    </div>
    <div class="grid">
      <div class="panel">
        <div class="bar"><span class="pill">{html.escape(left_badge)}</span><span class="cap">{html.escape(ref_photo.name)}</span></div>
        <div class="img-box"><img src="{ref_photo.resolve().as_uri()}" alt="Reference"/></div>
      </div>
      <div class="panel">
        <div class="bar"><span class="pill blender">{html.escape(right_badge)}</span><span class="cap">{html.escape(render_png.name)}</span></div>
        <div class="img-box"><img src="{render_png.resolve().as_uri()}" alt="Blender Render"/></div>
      </div>
    </div>
  </div>
</body>
</html>"""

    tmp_html = out_compare.with_suffix(".html")
    tmp_html.write_text(board_html, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": board_w, "height": board_h}, device_scale_factor=1.0)
        page = ctx.new_page()
        page.goto(tmp_html.as_uri(), wait_until="networkidle")
        page.wait_for_timeout(200)
        page.screenshot(path=str(out_compare))
        browser.close()
    tmp_html.unlink(missing_ok=True)
    print(f"COMPARE_BOARD_SAVED: {out_compare.relative_to(REPO_ROOT).as_posix()} ({board_w}x{board_h})")


def main():
    parser = argparse.ArgumentParser(description="Headless Blender Cycles Render + Photo Comparison Harness")
    parser.add_argument("turn", type=int, help="Turn number (e.g., 1..8)")
    parser.add_argument("--scene", default=str(BASE_DIR / "desk1_scene.py"), help="Blender Python scene script")
    parser.add_argument("--ref", default=str(REPO_ROOT / "assets" / "corporate-desk-1.jpg"), help="Reference photo")
    parser.add_argument("--width", type=int, default=1200, help="Render width (default 1200 for 3:2)")
    parser.add_argument("--height", type=int, default=800, help="Render height (default 800 for 3:2)")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples (default 64; 192-256 for final)")
    parser.add_argument("--device", choices=["GPU", "CPU"], default="GPU", help="Cycles compute device")
    parser.add_argument("--out-name", default=None, help="Optional custom PNG filename inside renders/")
    parser.add_argument("--compare-name", default=None, help="Optional custom comparison board filename")
    parser.add_argument("--save-blend", action="store_true", help="Also save the reconstructed .blend scene file")
    parser.add_argument("--left-badge", default="Original Reference Photo", help="Left comparison badge label")
    parser.add_argument("--right-badge", default="Blender 5.3 Cycles Reconstruction", help="Right comparison badge label")
    parser.add_argument("--title", default=None, help="Optional comparison board title")
    parser.add_argument("--blender", default=str(DEFAULT_BLENDER), help="Path to blender.exe")
    args = parser.parse_args()

    blender_exe = Path(args.blender).resolve()
    if not blender_exe.exists():
        print(f"ERROR: Blender executable not found at {blender_exe}")
        sys.exit(1)

    renders_dir = BASE_DIR / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    out_png = renders_dir / (args.out_name or f"turn_{args.turn:02d}.png")
    out_compare = renders_dir / (args.compare_name or f"compare_turn_{args.turn:02d}.png")
    blend_arg = str(out_png.with_suffix(".blend")) if args.save_blend else ""

    cmd = [
        str(blender_exe),
        "--background",
        "--python-exit-code", "1",
        "--python", str(Path(args.scene).resolve()),
        "--",
        "--out", str(out_png),
        "--width", str(args.width),
        "--height", str(args.height),
        "--samples", str(args.samples),
        "--device", args.device,
    ]
    if blend_arg:
        cmd.extend(["--save-blend", blend_arg])

    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.perf_counter() - t0

    if proc.returncode != 0:
        print("BLENDER_FAILED:")
        print(proc.stdout[-2500:])
        print(proc.stderr[-2500:])
        sys.exit(proc.returncode)

    for line in proc.stdout.splitlines():
        if any(k in line for k in ("SCENE_INFO:", "SAVED_BLEND:", "Saved:")):
            print(" ", line.strip())

    if not out_png.exists():
        print(f"ERROR: Expected render output missing: {out_png}")
        sys.exit(1)

    print(f"BLENDER_RENDER_SUCCESS: {out_png.relative_to(REPO_ROOT).as_posix()} ({args.width}x{args.height} @ {args.samples} spp, {args.device} in {dt:.1f}s)")

    ref_photo = Path(args.ref).resolve()
    if ref_photo.exists():
        build_comparison_board(
            ref_photo=ref_photo,
            render_png=out_png,
            out_compare=out_compare,
            title=args.title or f"Photo-to-Blender Reconstruction — Turn {args.turn:02d}",
            subtitle="Apples-to-Apples Visual Render-Inspect-Correct Loop (Blender 5.3 Cycles + Poly Haven CC0)",
            render_meta=f"{args.width}x{args.height} · {args.samples} spp · Cycles {args.device} + AgX + OIDN · {dt:.1f}s",
            left_badge=args.left_badge,
            right_badge=args.right_badge,
        )


if __name__ == "__main__":
    main()
