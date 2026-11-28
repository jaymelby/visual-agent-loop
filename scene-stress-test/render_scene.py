import argparse
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


WEBGL_PROBE_JS = """
() => {
  const canvas = document.querySelector('canvas');
  let webglInfo = 'no canvas found';
  if (canvas) {
    try {
      const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
      if (gl) {
        const dbg = gl.getExtension('WEBGL_debug_renderer_info');
        const renderer = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
        webglInfo = `${gl instanceof WebGL2RenderingContext ? 'WebGL2' : 'WebGL1'} · ${renderer}`;
      }
    } catch (e) {
      webglInfo = 'context active (Three.js owned)';
    }
  }
  return {
    webglInfo,
    sceneStats: window.__SCENE_STATS__ || null,
  };
}
"""


def render_scene(
    html_file: str,
    turn_number: int,
    width: int = 1280,
    height: int = 720,
    out_dir: str = "renders",
    timeout_ms: int = 12000,
    settle_ms: int = 500,
):
    base_dir = Path(__file__).resolve().parent
    renders_dir = (base_dir / out_dir)
    renders_dir.mkdir(parents=True, exist_ok=True)

    html_path = Path(html_file)
    if not html_path.is_absolute():
        html_path = (base_dir / html_file).resolve()
    if not html_path.exists():
        print(f"ERROR: {html_path} does not exist yet.")
        sys.exit(1)

    out_path = renders_dir / f"scene_turn_{turn_number:02d}.png"
    console_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--enable-webgl", "--ignore-gpu-blocklist", "--use-angle=d3d11"],
        )
        page = browser.new_page(viewport={"width": width, "height": height, "device_scale_factor": 1})

        page.on(
            "console",
            lambda msg: console_errors.append(f"[{msg.type}] {msg.text}")
            if msg.type in ("error", "warning")
            else None,
        )
        page.on("pageerror", lambda err: console_errors.append(f"[uncaught] {err}"))

        page.goto(html_path.as_uri(), wait_until="networkidle")

        try:
            page.wait_for_function("window.__SCENE_READY__ === true", timeout=timeout_ms)
        except Exception:
            console_errors.append(
                f"[timeout] window.__SCENE_READY__ was not set within {timeout_ms / 1000:g}s; captured anyway."
            )

        page.wait_for_timeout(settle_ms)
        probe = page.evaluate(WEBGL_PROBE_JS)
        page.screenshot(path=str(out_path))
        browser.close()

    print(f"SCENE_RENDER_SUCCESS: {out_path.as_posix()} ({width}x{height})")
    if probe.get("sceneStats"):
        print(f"SCENE_STATS: {probe['sceneStats']}")
    if console_errors:
        print("CONSOLE_DIAGNOSTICS:")
        for err in console_errors[:10]:
            print(f"  - {err}")
    else:
        print("CONSOLE_DIAGNOSTICS: Clean (0 errors/warnings)")


def main():
    parser = argparse.ArgumentParser(description="Standalone WebGL 3D scene stress-test renderer.")
    parser.add_argument("turn", nargs="?", type=int, default=1, help="Turn number")
    parser.add_argument("html_file", nargs="?", default="scene.html", help="Scene HTML file")
    parser.add_argument("--width", type=int, default=1280, help="Render width (default: 1280)")
    parser.add_argument("--height", type=int, default=720, help="Render height (default: 720)")
    parser.add_argument("--out-dir", default="renders", help="Output folder relative to script")
    args = parser.parse_args()

    render_scene(
        html_file=args.html_file,
        turn_number=args.turn,
        width=args.width,
        height=args.height,
        out_dir=args.out_dir,
    )


if __name__ == "__main__":
    main()
