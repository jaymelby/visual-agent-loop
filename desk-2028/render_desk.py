import argparse
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

LAYOUT_AUDIT_JS = """
() => {
  const issues = [];
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  if (document.documentElement.scrollWidth > vw + 1) {
    issues.push(`Horizontal overflow: ${document.documentElement.scrollWidth}px > ${vw}px`);
  }
  if (document.documentElement.scrollHeight > vh + 2) {
    issues.push(`Vertical overflow: ${document.documentElement.scrollHeight}px > ${vh}px`);
  }
  let clipped = 0;
  document.querySelectorAll('*').forEach((el) => {
    if (clipped >= 8) return;
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden') return;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;
    const hasText = Array.from(el.childNodes).some(
      (n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim().length > 0
    );
    if (hasText && style.textOverflow !== 'ellipsis' && style.overflowX === 'hidden' && el.scrollWidth > el.clientWidth + 3) {
      issues.push(`Clipped X in <${el.tagName.toLowerCase()}> ("${el.textContent.trim().slice(0, 36)}"): ${el.scrollWidth}>${el.clientWidth}`);
      clipped++;
    }
    if (hasText && style.overflowY === 'hidden' && el.scrollHeight > el.clientHeight + 4) {
      issues.push(`Clipped Y in <${el.tagName.toLowerCase()}> ("${el.textContent.trim().slice(0, 36)}"): ${el.scrollHeight}>${el.clientHeight}`);
      clipped++;
    }
  });
  const loadedFonts = [];
  if (document.fonts) {
    document.fonts.forEach((f) => {
      if (f.status === 'loaded' && !loadedFonts.includes(f.family)) loadedFonts.push(f.family);
    });
  }
  return { issues, loadedFonts };
}
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class ThreadedServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64


def start_local_server(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = ThreadedServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def render_screen(page, html_path: Path, out_path: Path, width: int = 1280, height: int = 720, dpr: int = 3):
    page.set_viewport_size({"width": width, "height": height})
    # Recreate context if DPR differs — handled by caller
    errors = []
    page.on("console", lambda m: errors.append(f"[{m.type}] {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(f"[uncaught] {e}"))
    page.goto(html_path.as_uri(), wait_until="networkidle")
    page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
    page.wait_for_timeout(300)
    audit = page.evaluate(LAYOUT_AUDIT_JS)
    page.screenshot(path=str(out_path))
    print(f"SCREEN_RENDER_SUCCESS: {out_path.as_posix()} ({width}x{height} @ {dpr}x -> {width*dpr}x{height*dpr}px)")
    print(f"  FONTS: {', '.join(audit['loadedFonts']) or '(system)'}")
    if audit["issues"]:
        print("  LAYOUT_ISSUES:")
        for issue in audit["issues"]:
            print(f"    - {issue}")
    else:
        print("  LAYOUT: Clean")
    if errors:
        print("  CONSOLE_ISSUES:")
        for err in errors[:8]:
            print(f"    - {err}")
    else:
        print("  CONSOLE: Clean")


def main():
    parser = argparse.ArgumentParser(description="Two-stage 2028 Dual-Monitor Desk Renderer")
    parser.add_argument("mode", choices=["left", "right", "screens", "desk", "all"], help="What to render")
    parser.add_argument("--turn", type=int, default=1, help="Turn number for output filename")
    parser.add_argument("--width", type=int, default=1920, help="Desk viewport CSS width (default 1920)")
    parser.add_argument("--height", type=int, default=1080, help="Desk viewport CSS height (default 1080)")
    parser.add_argument("--dpr", type=int, default=2, help="Desk DPR (default 2 -> 3840x2160)")
    parser.add_argument("--screen-dpr", type=int, default=3, help="Screen DPR (default 3 -> 3840x2160)")
    parser.add_argument("--out-name", default=None, help="Optional custom output filename inside renders/")
    parser.add_argument("--scene-file", default="desk_scene.html", help="3D scene HTML file inside desk-2028/ (default: desk_scene.html)")
    parser.add_argument("--crops", action="store_true", help="Also emit zoomed crops of left monitor, right monitor, and desk props")
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent
    renders_dir = base_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--enable-webgl", "--ignore-gpu-blocklist", "--use-angle=d3d11"],
        )

        # Stage 1: Screens
        if args.mode in ("left", "right", "screens", "all"):
            s_ctx = browser.new_context(
                viewport={"width": 1280, "height": 720},
                device_scale_factor=args.screen_dpr,
            )
            if args.mode in ("left", "screens", "all"):
                p_left = s_ctx.new_page()
                out_left = renders_dir / (
                    args.out_name if (args.mode == "left" and args.out_name) else f"screen_left_t{args.turn:02d}.png"
                )
                render_screen(p_left, base_dir / "screen_left.html", out_left, 1280, 720, args.screen_dpr)
                # Always update canonical screen_left.png for desk scene texture
                canonical = renders_dir / "screen_left.png"
                if out_left != canonical:
                    canonical.write_bytes(out_left.read_bytes())
                p_left.close()

            if args.mode in ("right", "screens", "all"):
                p_right = s_ctx.new_page()
                out_right = renders_dir / (
                    args.out_name if (args.mode == "right" and args.out_name) else f"screen_right_t{args.turn:02d}.png"
                )
                render_screen(p_right, base_dir / "screen_right.html", out_right, 1280, 720, args.screen_dpr)
                canonical = renders_dir / "screen_right.png"
                if out_right != canonical:
                    canonical.write_bytes(out_right.read_bytes())
                p_right.close()

            s_ctx.close()

        # Stage 2: 3D Desk Scene
        if args.mode in ("desk", "all"):
            httpd, port = start_local_server(base_dir)
            try:
                d_ctx = browser.new_context(
                    viewport={"width": args.width, "height": args.height},
                    device_scale_factor=args.dpr,
                )
                page = d_ctx.new_page()
                errors = []
                page.on("console", lambda m: errors.append(f"[{m.type}] {m.text}") if m.type in ("error", "warning") else None)
                page.on("pageerror", lambda e: errors.append(f"[uncaught] {e}"))

                url = f"http://127.0.0.1:{port}/{args.scene_file}?t={args.turn}"
                page.goto(url, wait_until="networkidle")
                try:
                    page.wait_for_function("window.__SCENE_READY__ === true", timeout=30000)
                except Exception:
                    errors.append("[timeout] window.__SCENE_READY__ was not set within 30s")
                page.wait_for_timeout(500)

                out_desk = renders_dir / (args.out_name or f"desk_turn_{args.turn:02d}.png")
                page.screenshot(path=str(out_desk))

                stats = page.evaluate("() => window.__SCENE_STATS__ || null")
                print(f"DESK_RENDER_SUCCESS: {out_desk.as_posix()} ({args.width}x{args.height} @ {args.dpr}x -> {args.width*args.dpr}x{args.height*args.dpr}px)")
                if stats:
                    print(f"  SCENE_STATS: {stats}")

                if args.crops:
                    crop_defs = {
                        "left_mon": {"x": int(args.width * 0.06), "y": int(args.height * 0.14), "width": int(args.width * 0.45), "height": int(args.height * 0.50)},
                        "right_mon": {"x": int(args.width * 0.49), "y": int(args.height * 0.14), "width": int(args.width * 0.45), "height": int(args.height * 0.50)},
                        "desk_props": {"x": int(args.width * 0.14), "y": int(args.height * 0.58), "width": int(args.width * 0.72), "height": int(args.height * 0.40)},
                    }
                    for name, clip in crop_defs.items():
                        c_path = renders_dir / f"desk_turn_{args.turn:02d}_crop_{name}.png"
                        page.screenshot(path=str(c_path), clip=clip)
                        print(f"  CROP_SAVED: {c_path.as_posix()}")

                if errors:
                    print("  CONSOLE_ISSUES:")
                    for err in errors[:10]:
                        print(f"    - {err}")
                else:
                    print("  CONSOLE: Clean")

                d_ctx.close()
            finally:
                httpd.shutdown()

        browser.close()


if __name__ == "__main__":
    main()
