import argparse
import base64
import re
import sys
import urllib.parse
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


DOM_TO_SVG_JS = r"""
() => {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const defs = [];
  const bgLayer = [];
  const mainLayer = [];
  const overlayLayer = [];
  let defCounter = 0;

  defs.push(`
    <filter id="card-shadow" x="-6%" y="-6%" width="112%" height="118%">
      <feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#18241E" flood-opacity="0.06"/>
    </filter>
  `);

  function esc(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function fmt(n) {
    return Number(n).toFixed(2).replace(/\.00$/, '');
  }

  function parseRgba(col) {
    if (!col || col === 'transparent' || col === 'none') return { color: null, alpha: 0 };
    const m = col.match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)/);
    if (!m) return { color: col, alpha: 1 };
    const r = Math.round(Number(m[1]));
    const g = Math.round(Number(m[2]));
    const b = Math.round(Number(m[3]));
    const a = m[4] !== undefined ? Number(m[4]) : 1;
    if (a <= 0.004) return { color: null, alpha: 0 };
    const hex = '#' + [r, g, b].map(x => x.toString(16).padStart(2, '0')).join('');
    return { color: hex, alpha: a };
  }

  function parseLinearGradient(bgImg) {
    if (!bgImg || !bgImg.includes('linear-gradient(')) return null;
    const start = bgImg.indexOf('linear-gradient(');
    if (start < 0) return null;
    let depth = 0, end = -1;
    for (let i = start + 'linear-gradient('.length; i < bgImg.length; i++) {
      if (bgImg[i] === '(') depth++;
      else if (bgImg[i] === ')') {
        if (depth === 0) { end = i; break; }
        depth--;
      }
    }
    if (end < 0) return null;
    const inner = bgImg.slice(start + 'linear-gradient('.length, end);
    // Split top-level commas
    const parts = [];
    let cur = '', d = 0;
    for (const ch of inner) {
      if (ch === '(') d++;
      else if (ch === ')') d--;
      if (ch === ',' && d === 0) { parts.push(cur.trim()); cur = ''; }
      else cur += ch;
    }
    if (cur.trim()) parts.push(cur.trim());
    if (parts.length < 2) return null;

    let angleDeg = 180;
    let stopStart = 0;
    const first = parts[0];
    if (first.endsWith('deg')) {
      angleDeg = parseFloat(first);
      stopStart = 1;
    } else if (first.startsWith('to ')) {
      if (first.includes('right') && first.includes('bottom')) angleDeg = 135;
      else if (first.includes('right')) angleDeg = 90;
      else if (first.includes('left')) angleDeg = 270;
      else if (first.includes('top')) angleDeg = 0;
      stopStart = 1;
    }

    const stops = [];
    const rawStops = parts.slice(stopStart);
    rawStops.forEach((s, idx) => {
      const m = s.match(/^(rgba?\([^)]+\)|#[0-9a-fA-F]{3,8}|[a-zA-Z]+)(?:\s+([\d.]+)%)?$/);
      if (!m) return;
      const p = parseRgba(m[1]);
      if (!p.color) return;
      const off = m[2] !== undefined ? Number(m[2]) : (rawStops.length > 1 ? (idx * 100) / (rawStops.length - 1) : 0);
      stops.push({ color: p.color, alpha: p.alpha, offset: off });
    });
    if (stops.length < 2) return null;

    const rad = ((angleDeg - 90) * Math.PI) / 180;
    const x1 = 50 - Math.cos(rad) * 50;
    const y1 = 50 - Math.sin(rad) * 50;
    const x2 = 50 + Math.cos(rad) * 50;
    const y2 = 50 + Math.sin(rad) * 50;
    const id = `lg_${defCounter++}`;
    defs.push(
      `<linearGradient id="${id}" x1="${fmt(x1)}%" y1="${fmt(y1)}%" x2="${fmt(x2)}%" y2="${fmt(y2)}%">` +
      stops.map(st => `<stop offset="${fmt(st.offset)}%" stop-color="${st.color}"${st.alpha < 0.999 ? ` stop-opacity="${fmt(st.alpha)}"` : ''}/>`).join('') +
      `</linearGradient>`
    );
    return `url(#${id})`;
  }

  function cleanFontFamily(ff) {
    return ff.replace(/"/g, "'");
  }

  function applyTextTransform(str, transform) {
    if (transform === 'uppercase') return str.toUpperCase();
    if (transform === 'lowercase') return str.toLowerCase();
    if (transform === 'capitalize') return str.replace(/\b\w/g, c => c.toUpperCase());
    return str;
  }

  function emitRectBox(rect, style, targetArr, isPseudo = false) {
    const x = rect.left, y = rect.top, w = rect.width, h = rect.height;
    if (w <= 0.2 || h <= 0.2) return;

    const bg = parseRgba(style.backgroundColor);
    const gradUrl = parseLinearGradient(style.backgroundImage);
    const hasDotGrid = !isPseudo && style.backgroundImage && style.backgroundImage.includes('radial-gradient') && style.backgroundSize && style.backgroundSize.includes('24px');

    const btw = parseFloat(style.borderTopWidth) || 0;
    const brw = parseFloat(style.borderRightWidth) || 0;
    const bbw = parseFloat(style.borderBottomWidth) || 0;
    const blw = parseFloat(style.borderLeftWidth) || 0;

    const btc = parseRgba(style.borderTopColor);
    const brc = parseRgba(style.borderRightColor);
    const bbc = parseRgba(style.borderBottomColor);
    const blc = parseRgba(style.borderLeftColor);

    const uniformBorder = (
      btw > 0 && btw === brw && btw === bbw && btw === blw &&
      btc.color && btc.color === brc.color && btc.color === bbc.color && btc.color === blc.color &&
      style.borderTopStyle === style.borderRightStyle &&
      style.borderTopStyle === style.borderBottomStyle &&
      style.borderTopStyle === style.borderLeftStyle
    );

    const rxRaw = parseFloat(style.borderTopLeftRadius) || 0;
    const rx = Math.min(rxRaw, w / 2, h / 2);
    const hasShadow = !isPseudo && style.boxShadow && style.boxShadow !== 'none' && (bg.color || gradUrl);
    const elOpacity = parseFloat(style.opacity);
    const opAttr = elOpacity < 0.995 ? ` opacity="${fmt(elOpacity)}"` : '';

    if (bg.color || gradUrl || uniformBorder) {
      let fillAttr = ' fill="none"';
      if (gradUrl) fillAttr = ` fill="${gradUrl}"`;
      else if (bg.color) fillAttr = ` fill="${bg.color}"${bg.alpha < 0.995 ? ` fill-opacity="${fmt(bg.alpha)}"` : ''}`;

      let strokeAttr = '';
      if (uniformBorder) {
        const dash = style.borderTopStyle === 'dashed' ? ' stroke-dasharray="5 4"' : (style.borderTopStyle === 'dotted' ? ' stroke-dasharray="2 3"' : '');
        strokeAttr = ` stroke="${btc.color}" stroke-width="${fmt(btw)}"${btc.alpha < 0.995 ? ` stroke-opacity="${fmt(btc.alpha)}"` : ''}${dash}`;
      }

      const filterAttr = hasShadow ? ' filter="url(#card-shadow)"' : '';
      const rxAttr = rx > 0.2 ? ` rx="${fmt(rx)}" ry="${fmt(rx)}"` : '';
      targetArr.push(`<rect x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}"${rxAttr}${fillAttr}${strokeAttr}${filterAttr}${opAttr}/>`);
    }

    if (hasDotGrid) {
      defs.push(`
        <pattern id="dot-grid" width="24" height="24" patternUnits="userSpaceOnUse">
          <circle cx="12" cy="12" r="1.1" fill="#DDD7CA"/>
        </pattern>
      `);
      targetArr.push(`<rect x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" fill="url(#dot-grid)"/>`);
    }

    // Individual side borders (e.g., border-bottom headers, border-top accent bars, border-left callout bars)
    if (!uniformBorder) {
      const sides = [
        [btw, btc, style.borderTopStyle, x, y + btw / 2, x + w, y + btw / 2],
        [bbw, bbc, style.borderBottomStyle, x, y + h - bbw / 2, x + w, y + h - bbw / 2],
        [blw, blc, style.borderLeftStyle, x + blw / 2, y, x + blw / 2, y + h],
        [brw, brc, style.borderRightStyle, x + w - brw / 2, y, x + w - brw / 2, y + h],
      ];
      sides.forEach(([sw, sc, st, x1, y1, x2, y2]) => {
        if (sw > 0 && sc.color && st !== 'none') {
          const dash = st === 'dashed' ? ' stroke-dasharray="5 4"' : '';
          targetArr.push(
            `<line x1="${fmt(x1)}" y1="${fmt(y1)}" x2="${fmt(x2)}" y2="${fmt(y2)}" stroke="${sc.color}" stroke-width="${fmt(sw)}"${sc.alpha < 0.995 ? ` stroke-opacity="${fmt(sc.alpha)}"` : ''}${dash}${opAttr}/>`
          );
        }
      });
    }
  }

  function emitTextNode(textNode, parentEl, targetArr) {
    const raw = textNode.nodeValue;
    if (!raw || !raw.trim()) return;
    const style = window.getComputedStyle(parentEl);
    if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) return;

    const color = parseRgba(style.color);
    if (!color.color) return;

    const fontSize = parseFloat(style.fontSize) || 13;
    const fontFamily = cleanFontFamily(style.fontFamily);
    const fontWeight = style.fontWeight || '400';
    const fontStyle = style.fontStyle && style.fontStyle !== 'normal' ? ` font-style="${style.fontStyle}"` : '';
    const letterSpacing = style.letterSpacing && style.letterSpacing !== 'normal' ? ` letter-spacing="${style.letterSpacing}"` : '';
    const transform = style.textTransform || 'none';
    const elOp = parseFloat(style.opacity);
    const opVal = elOp * color.alpha;
    const opAttr = opVal < 0.995 ? ` fill-opacity="${fmt(opVal)}"` : '';

    // Split text node into exact visual wrapped lines using Range
    const lines = [];
    const range = document.createRange();
    let lineStart = 0;
    let currentLineY = null;
    let currentLineRect = null;

    // Tokenize into words, hyphenated word parts, and whitespace so hyphen wraps align cleanly
    const tokenRegex = /\S+?-(?=\S)|\S+|\s+/g;
    let m;
    while ((m = tokenRegex.exec(raw)) !== null) {
      const tokStart = m.index;
      const tokEnd = tokStart + m[0].length;
      if (!m[0].trim()) continue;
      range.setStart(textNode, tokStart);
      range.setEnd(textNode, tokEnd);
      const rects = range.getClientRects();
      if (!rects || rects.length === 0) continue;
      const r = rects[0];
      if (r.width === 0 || r.height === 0) continue;

      if (currentLineY === null) {
        currentLineY = r.top;
        lineStart = tokStart;
        currentLineRect = { left: r.left, top: r.top, right: r.right, bottom: r.bottom, end: tokEnd };
      } else if (Math.abs(r.top - currentLineY) > fontSize * 0.45) {
        lines.push({ text: raw.slice(lineStart, currentLineRect.end), rect: currentLineRect });
        currentLineY = r.top;
        lineStart = tokStart;
        currentLineRect = { left: r.left, top: r.top, right: r.right, bottom: r.bottom, end: tokEnd };
      } else {
        currentLineRect.left = Math.min(currentLineRect.left, r.left);
        currentLineRect.top = Math.min(currentLineRect.top, r.top);
        currentLineRect.right = Math.max(currentLineRect.right, r.right);
        currentLineRect.bottom = Math.max(currentLineRect.bottom, r.bottom);
        currentLineRect.end = tokEnd;
      }
    }
    if (currentLineRect) {
      lines.push({ text: raw.slice(lineStart, currentLineRect.end), rect: currentLineRect });
    }

    lines.forEach((ln) => {
      const txt = applyTextTransform(ln.text.replace(/\s+/g, ' ').trim(), transform);
      if (!txt) return;
      const tx = ln.rect.left;
      const h = ln.rect.bottom - ln.rect.top;
      const ty = ln.rect.top + h * 0.78;
      targetArr.push(
        `<text x="${fmt(tx)}" y="${fmt(ty)}" font-family="${esc(fontFamily)}" font-size="${fmt(fontSize)}" font-weight="${esc(fontWeight)}"${fontStyle}${letterSpacing} fill="${color.color}"${opAttr}>${esc(txt)}</text>`
      );
    });
  }

  function emitInlineSvg(svgEl, targetArr) {
    const rect = svgEl.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;

    const vb = svgEl.getAttribute('viewBox');
    let vbX = 0, vbY = 0, vbW = rect.width, vbH = rect.height;
    if (vb) {
      const p = vb.trim().split(/[\s,]+/).map(Number);
      if (p.length === 4 && p[2] > 0 && p[3] > 0) {
        [vbX, vbY, vbW, vbH] = p;
      }
    }
    const sx = rect.width / vbW;
    const sy = rect.height / vbH;

    // Namespace all internal IDs so multiple embedded SVGs never clash
    const prefix = `emb${defCounter++}_`;
    let inner = svgEl.innerHTML;
    const ids = [];
    inner.replace(/\bid="([^"]+)"/g, (_, id) => { ids.push(id); return _; });
    ids.forEach((id) => {
      const safe = id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      inner = inner.replace(new RegExp(`\\bid="${safe}"`, 'g'), `id="${prefix}${id}"`);
      inner = inner.replace(new RegExp(`url\\(#${safe}\\)`, 'g'), `url(#${prefix}${id})`);
      inner = inner.replace(new RegExp(`href="#${safe}"`, 'g'), `href="#${prefix}${id}"`);
    });

    // Resolve currentColor and preserve presentation attributes from parent <svg> onto <g>
    const curCol = parseRgba(window.getComputedStyle(svgEl).color).color || '#1C2420';
    inner = inner.replace(/currentColor/g, curCol);

    const gAttrs = [];
    ['fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'stroke-opacity', 'fill-opacity'].forEach((attr) => {
      const val = svgEl.getAttribute(attr);
      if (val !== null) {
        gAttrs.push(`${attr}="${esc(val.replace(/currentColor/g, curCol))}"`);
      }
    });

    const tx = rect.left - vbX * sx;
    const ty = rect.top - vbY * sy;
    const transform = (Math.abs(sx - 1) < 0.002 && Math.abs(sy - 1) < 0.002)
      ? `translate(${fmt(tx)}, ${fmt(ty)})`
      : `translate(${fmt(tx)}, ${fmt(ty)}) scale(${fmt(sx)}, ${fmt(sy)})`;

    const extra = gAttrs.length ? ' ' + gAttrs.join(' ') : '';
    targetArr.push(`<g transform="${transform}"${extra}>${inner}</g>`);
  }

  function emitImageEl(imgEl, style, targetArr) {
    if (!imgEl.complete || imgEl.naturalWidth === 0) return;
    const rect = imgEl.getBoundingClientRect();
    if (rect.width <= 0.2 || rect.height <= 0.2) return;
    const srcAttr = imgEl.getAttribute('src') || imgEl.src || '';
    if (!srcAttr) return;

    const x = rect.left, y = rect.top, w = rect.width, h = rect.height;
    const rxRaw = parseFloat(style.borderTopLeftRadius) || 0;
    const rx = Math.min(rxRaw, w / 2, h / 2);
    const objFit = style.objectFit || 'fill';
    const par = objFit === 'cover' ? 'xMidYMid slice' : (objFit === 'contain' ? 'xMidYMid meet' : 'none');

    let clipAttr = '';
    if (rx > 0.2) {
      const cpId = `cp_${defCounter++}`;
      defs.push(`<clipPath id="${cpId}"><rect x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" rx="${fmt(rx)}" ry="${fmt(rx)}"/></clipPath>`);
      clipAttr = ` clip-path="url(#${cpId})"`;
    }

    const hrefVal = srcAttr.startsWith('data:image/')
      ? srcAttr
      : `__EMBED_IMG__${encodeURIComponent(srcAttr)}__`;

    // Emit box shadow/frame first, then clipped raster image
    emitRectBox(rect, style, targetArr, false);
    targetArr.push(
      `<image x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" href="${hrefVal}" preserveAspectRatio="${par}"${clipAttr}/>`
    );
  }

  // Root backdrop
  const bodyBg = parseRgba(window.getComputedStyle(document.body).backgroundColor).color || '#F6F4EE';
  bgLayer.push(`<rect x="0" y="0" width="${vw}" height="${vh}" fill="${bodyBg}"/>`);

  function walk(node, inOverlay) {
    if (node.nodeType === Node.TEXT_NODE) {
      emitTextNode(node, node.parentElement, inOverlay ? overlayLayer : mainLayer);
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    const tag = node.tagName.toLowerCase();
    if (tag === 'script' || tag === 'style' || tag === 'link' || tag === 'meta' || tag === 'title') return;

    const style = window.getComputedStyle(node);
    if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) return;

    const zVal = parseInt(style.zIndex, 10);
    const nextOverlay = inOverlay || (!Number.isNaN(zVal) && zVal >= 4);
    const target = nextOverlay ? overlayLayer : mainLayer;

    if (tag === 'svg') {
      emitInlineSvg(node, target);
      return;
    }

    if (tag === 'img') {
      emitImageEl(node, style, target);
      return;
    }

    const rect = node.getBoundingClientRect();
    if (tag !== 'html' && tag !== 'body') {
      emitRectBox(rect, style, target, false);

      // Handle decorative ::before accent bars (e.g., top slide bar)
      const beforeStyle = window.getComputedStyle(node, '::before');
      if (beforeStyle && beforeStyle.content && beforeStyle.content !== 'none' && beforeStyle.content !== 'normal') {
        const bh = parseFloat(beforeStyle.height) || 0;
        const bw = parseFloat(beforeStyle.width) || rect.width;
        if (bh > 0 && bw > 0) {
          emitRectBox({ left: rect.left, top: rect.top, width: Math.min(bw, rect.width), height: bh }, beforeStyle, target, true);
        }
      }
    }

    for (const child of node.childNodes) {
      walk(child, nextOverlay);
    }
  }

  walk(document.body, false);

  return [
    `<?xml version="1.0" encoding="UTF-8"?>`,
    `<svg xmlns="http://www.w3.org/2000/svg" width="${vw}" height="${vh}" viewBox="0 0 ${vw} ${vh}">`,
    `<defs>${defs.join('\n')}</defs>`,
    `<g id="background">${bgLayer.join('\n')}</g>`,
    `<g id="content">${mainLayer.join('\n')}</g>`,
    `<g id="overlays">${overlayLayer.join('\n')}</g>`,
    `</svg>`
  ].join('\n');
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
    export_svg: bool = False,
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

        svg_path = None
        if export_svg:
            # Switch to Windows/PowerPoint-native system font metrics before serializing SVG
            # so standalone SVGs have zero font-fallback overlap in PowerPoint, Figma, or Edge.
            page.evaluate("""() => {
                document.querySelectorAll('link[href*="fonts.googleapis.com"]').forEach(el => el.remove());
                const st = document.createElement('style');
                st.textContent = `
                  :root {
                    --font-sans: 'Segoe UI', Arial, sans-serif !important;
                    --font-serif: Georgia, serif !important;
                    --font-mono: Consolas, monospace !important;
                  }
                `;
                document.head.appendChild(st);
                if (typeof drawConnectors === 'function') drawConnectors();
            }""")
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            page.evaluate("() => { if (typeof drawConnectors === 'function') drawConnectors(); }")
            svg_markup = page.evaluate(DOM_TO_SVG_JS)

            def _embed_img_match(m):
                raw_ref = urllib.parse.unquote(m.group(1)).split("?", 1)[0]
                if raw_ref.startswith("file://"):
                    img_file = Path(urllib.parse.urlparse(raw_ref).path.lstrip("/"))
                else:
                    img_file = (html_path.parent / raw_ref).resolve()
                if not img_file.exists():
                    return raw_ref
                ext = img_file.suffix.lower()
                mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/svg+xml" if ext == ".svg" else "image/png")
                b64 = base64.b64encode(img_file.read_bytes()).decode("ascii")
                return f"data:{mime};base64,{b64}"

            svg_markup = re.sub(r"__EMBED_IMG__([^\"]+)__", _embed_img_match, svg_markup)
            svg_path = out_path.with_suffix(".svg")
            svg_path.write_text(svg_markup, encoding="utf-8")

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
    if svg_path:
        print(f"SVG_EXPORT_SUCCESS: {svg_path.as_posix()} ({svg_path.stat().st_size:,} bytes, native vector)")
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
    parser.add_argument(
        "--svg",
        action="store_true",
        help="Also export a pure native PowerPoint-compatible vector .svg alongside the PNG",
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
        export_svg=args.svg,
    )


if __name__ == "__main__":
    main()
