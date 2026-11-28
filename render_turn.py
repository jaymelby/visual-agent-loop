import argparse
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


LAYOUT_AUDIT_JS = """
() => {
  const issues = [];
  const vw = window.innerWidth;
  const vh = window.innerHeight;

  if (document.documentElement.scrollWidth > vw + 1) {
    issues.push(`Horizontal page overflow: scrollWidth=${document.documentElement.scrollWidth}px > viewport=${vw}px`);
  }
  if (document.documentElement.scrollHeight > vh + 2) {
    issues.push(`Vertical page overflow: scrollHeight=${document.documentElement.scrollHeight}px > viewport=${vh}px`);
  }

  // Check broken images
  document.querySelectorAll('img').forEach((img) => {
    if (!img.complete || img.naturalWidth === 0) {
      issues.push(`Broken <img>: ${img.src || img.alt || '(unnamed)'}`);
    }
  });

  // Check clipped text inside non-scrolling, non-ellipsis elements
  let clippedCount = 0;
  document.querySelectorAll('*').forEach((el) => {
    if (clippedCount >= 6) return;
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden') return;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;

    const overflowX = style.overflowX;
    const overflowY = style.overflowY;
    const isEllipsis = style.textOverflow === 'ellipsis';
    const hasDirectText = Array.from(el.childNodes).some(
      (n) => n.nodeType === Node.TEXT_NODE && n.textContent.trim().length > 0
    );

    if (hasDirectText && !isEllipsis && overflowX === 'hidden' && el.scrollWidth > el.clientWidth + 3) {
      const snippet = el.textContent.trim().slice(0, 40);
      issues.push(`Clipped X text in <${el.tagName.toLowerCase()}> ("${snippet}"): ${el.scrollWidth}px > ${el.clientWidth}px`);
      clippedCount++;
    }
    if (hasDirectText && overflowY === 'hidden' && el.scrollHeight > el.clientHeight + 4) {
      const snippet = el.textContent.trim().slice(0, 40);
      issues.push(`Clipped Y text in <${el.tagName.toLowerCase()}> ("${snippet}"): ${el.scrollHeight}px > ${el.clientHeight}px`);
      clippedCount++;
    }
  });

  // Font loading status
  const loadedFonts = [];
  const failedFonts = [];
  if (document.fonts) {
    document.fonts.forEach((f) => {
      if (f.status === 'loaded') {
        if (!loadedFonts.includes(f.family)) loadedFonts.push(f.family);
      } else if (f.status === 'error') {
        if (!failedFonts.includes(f.family)) failedFonts.push(f.family);
      }
    });
  }

  return {
    viewport: { vw, vh },
    docSize: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight },
    issues,
    loadedFonts,
    failedFonts,
  };
}
"""


def capture_turn(
    html_file: str,
    turn_number: int,
    width: int = 1440,
    height: int = 900,
    dpr: float = 2.0,
    out_dir: str = "renders",
    out_name: str | None = None,
    state: str | None = None,
    offline: bool = False,
    full_page: bool = False,
    wait_ms: int = 300,
    crops: list[str] | None = None,
):
    renders_dir = Path(out_dir)
    renders_dir.mkdir(parents=True, exist_ok=True)

    html_path = Path(html_file).resolve()
    if not html_path.exists():
        print(f"ERROR: {html_file} does not exist yet.")
        sys.exit(1)

    if out_name:
        filename = out_name
    elif state:
        filename = f"state_{state}.png"
    else:
        filename = f"turn_{turn_number:02d}.png"
    out_path = renders_dir / filename
    console_errors: list[str] = []
    blocked_requests: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--enable-webgl", "--ignore-gpu-blocklist", "--use-angle=d3d11"],
        )
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=dpr,
        )
        page = context.new_page()

        if offline:
            def _block_external(route):
                url = route.request.url
                if url.startswith("http://") or url.startswith("https://"):
                    blocked_requests.append(url)
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", _block_external)

        page.on(
            "console",
            lambda msg: console_errors.append(f"[{msg.type}] {msg.text}")
            if msg.type in ("error", "warning")
            else None,
        )
        page.on("pageerror", lambda err: console_errors.append(f"[uncaught] {err}"))

        target_url = html_path.as_uri()
        if state:
            target_url = f"{target_url}?state={state}"

        wait_until = "domcontentloaded" if offline else "networkidle"
        page.goto(target_url, wait_until=wait_until)

        # Wait for webfonts (bounded so offline or slow CDNs never hang)
        try:
            page.evaluate(
                "() => Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 3000))])"
            )
        except Exception:
            pass

        # Wait for explicit readiness signal if the page uses one, or settle after 2 animation frames
        try:
            has_ready_hook = page.evaluate("() => '__SCENE_READY__' in window")
            if has_ready_hook:
                page.wait_for_function("window.__SCENE_READY__ === true", timeout=8000)
            else:
                page.evaluate(
                    "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
                )
        except Exception:
            console_errors.append(
                "[timeout] window.__SCENE_READY__ was not set within 8s; took screenshot anyway."
            )

        if wait_ms > 0:
            page.wait_for_timeout(wait_ms)

        audit = page.evaluate(LAYOUT_AUDIT_JS)
        page.screenshot(path=str(out_path), full_page=full_page)

        crop_outputs = []
        if crops:
            for spec in crops:
                if ":" in spec:
                    selector, label = spec.split(":", 1)
                else:
                    selector, label = spec, spec.strip("#.").replace(" ", "_")
                locator = page.locator(selector).first
                if locator.count() > 0:
                    crop_path = renders_dir / f"turn_{turn_number:02d}_{label}.png"
                    locator.screenshot(path=str(crop_path))
                    crop_outputs.append(crop_path.as_posix())
                else:
                    console_errors.append(f"[crop] Selector not found: {selector}")

        browser.close()

    px_w, px_h = int(width * dpr), int(height * dpr)
    print(f"RENDER_SUCCESS: {out_path.as_posix()} ({width}x{height} @ {dpr:g}x -> {px_w}x{px_h}px)")
    if crop_outputs:
        print(f"CROP_OUTPUTS: {', '.join(crop_outputs)}")
    if offline:
        print(f"OFFLINE_MODE: Blocked {len(blocked_requests)} external request(s)")

    loaded = ", ".join(audit["loadedFonts"]) if audit["loadedFonts"] else "(system fallback)"
    print(f"FONTS_LOADED: {loaded}")
    if audit["failedFonts"]:
        print(f"FONTS_FAILED: {', '.join(audit['failedFonts'])}")

    if audit["issues"]:
        print("LAYOUT_DIAGNOSTICS:")
        for issue in audit["issues"]:
            print(f"  - {issue}")
    else:
        print(
            f"LAYOUT_DIAGNOSTICS: Clean ({audit['docSize']['w']}x{audit['docSize']['h']} fits {width}x{height})"
        )

    if console_errors:
        print("CONSOLE_DIAGNOSTICS:")
        for err in console_errors[:10]:
            print(f"  - {err}")
    else:
        print("CONSOLE_DIAGNOSTICS: Clean (0 errors/warnings)")


def main():
    parser = argparse.ArgumentParser(
        description="Headless Microsoft Edge UI screenshot & layout audit runner."
    )
    parser.add_argument("turn", nargs="?", type=int, default=1, help="Turn number (e.g., 1..6)")
    parser.add_argument("html_file", nargs="?", default="ui.html", help="Target HTML file")
    parser.add_argument("--width", type=int, default=1440, help="Logical viewport width (default: 1440)")
    parser.add_argument("--height", type=int, default=900, help="Logical viewport height (default: 900)")
    parser.add_argument("--dpr", type=float, default=2.0, help="Device pixel ratio (default: 2.0)")
    parser.add_argument("--out-dir", default="renders", help="Output directory (default: renders)")
    parser.add_argument("--out-name", default=None, help="Custom output filename (overrides turn_NN.png)")
    parser.add_argument("--state", default=None, help="Optional UI state query param (?state=<name>)")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Block all HTTP/HTTPS requests to verify offline/corporate fallback rendering",
    )
    parser.add_argument("--full-page", action="store_true", help="Capture full scrollable height")
    parser.add_argument("--wait-ms", type=int, default=300, help="Extra settle delay in ms")
    parser.add_argument(
        "--crop",
        action="append",
        help="Optional element crop in 'selector:label' format (repeatable)",
    )
    args = parser.parse_args()

    capture_turn(
        html_file=args.html_file,
        turn_number=args.turn,
        width=args.width,
        height=args.height,
        dpr=args.dpr,
        out_dir=args.out_dir,
        out_name=args.out_name,
        state=args.state,
        offline=args.offline,
        full_page=args.full_page,
        wait_ms=args.wait_ms,
        crops=args.crop,
    )


if __name__ == "__main__":
    main()
