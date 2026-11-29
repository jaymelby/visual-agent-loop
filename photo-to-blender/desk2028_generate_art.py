"""
photo-to-blender/desk2028_generate_art.py — High-DPI Procedural Textures for Early-2028 Cycles Workstation

Zero extra pip dependencies (reuses repo .venv Playwright + Microsoft Edge).
Generates into photo-to-blender/textures_desk2028/:
  1. tex_2028_skyline.png (2560x1280) — Warm golden-morning 42nd-floor Midtown Manhattan architectural panorama
  2. tex_2028_phone.png   (512x1024)  — Crisp Retina Alder Wealth Pass lockscreen UI (Mon, Feb 14 · 2028)
  3. tex_2028_puck.png    (512x512)   — Smoked-sapphire laser-etched concentric Touch-ID biometric face
  4. tex_2028_crema.png   (512x512)   — Golden-mahogany tiger-striped artisan espresso crema
"""

from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).resolve().parent / "textures_desk2028"
OUT_DIR.mkdir(parents=True, exist_ok=True)


SKYLINE_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#dce4ec;">
<canvas id="c" width="2560" height="1280"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
const W = 2560, H = 1280;

let seed = 20280214;
function rand() {
  seed = (seed * 16807) % 2147483647;
  return (seed - 1) / 2147483646;
}

// 1. Crisp Morning Sunlit Manhattan Sky Gradient (warm golden sun on left -> cool crisp cerulean upper-right!)
const sky = ctx.createLinearGradient(0, 0, W, H * 0.85);
sky.addColorStop(0.0, '#fff2d8');
sky.addColorStop(0.28, '#f5e8d6');
sky.addColorStop(0.58, '#d4e2ee');
sky.addColorStop(1.0, '#b9cde0');
ctx.fillStyle = sky;
ctx.fillRect(0, 0, W, H);

// Soft warm morning sun bloom on upper-left sky!
const sun = ctx.createRadialGradient(W * 0.14, H * 0.22, 30, W * 0.14, H * 0.22, 920);
sun.addColorStop(0.0, 'rgba(255, 246, 218, 0.92)');
sun.addColorStop(0.35, 'rgba(255, 224, 172, 0.45)');
sun.addColorStop(1.0, 'rgba(255, 220, 170, 0.0)');
ctx.fillStyle = sun;
ctx.fillRect(0, 0, W, H);

// 2. Distant Hazy Midtown Manhattan Towers (Background Layer — soft aerial perspective!)
function drawSkyscraperLayer(count, minY, maxY, minW, maxW, sunCol, shadeCol, glassCol, alphaWin, isClose) {
  for (let i = 0; i < count; i++) {
    const bw = minW + rand() * (maxW - minW);
    const bx = (i / count) * (W + 180) - 90 + (rand() - 0.5) * 90;
    const by = minY + rand() * (maxY - minY);
    const bh = H - by + 40;
    const split = bw * (0.28 + rand() * 0.25);

    // Sunlit left face catching golden morning light!
    const gSun = ctx.createLinearGradient(bx, by, bx, H);
    gSun.addColorStop(0, sunCol);
    gSun.addColorStop(1, shadeCol);
    ctx.fillStyle = gSun;
    ctx.fillRect(bx, by, split, bh);

    // Shaded cool glass/limestone right face
    ctx.fillStyle = shadeCol;
    ctx.fillRect(bx + split, by, bw - split, bh);

    // Optional Art Deco stepped crown or spire
    if (rand() > 0.55) {
      const cw = bw * 0.58, ch = 35 + rand() * 75;
      ctx.fillStyle = sunCol;
      ctx.fillRect(bx + (bw - cw) * 0.5, by - ch, cw * 0.45, ch);
      ctx.fillStyle = shadeCol;
      ctx.fillRect(bx + (bw - cw) * 0.5 + cw * 0.45, by - ch, cw * 0.55, ch);
      if (rand() > 0.45) {
        ctx.fillStyle = shadeCol;
        ctx.fillRect(bx + bw * 0.5 - 2.5, by - ch - 95, 5, 95);
      }
    }

    // Architectural curtain-wall mullions & subtle sunlit glass specular bands!
    const wyStep = isClose ? 22 : 16;
    const wxStep = isClose ? 16 : 12;
    for (let wy = by + 16; wy < H - 10; wy += wyStep) {
      // Floor spandrel strip
      ctx.fillStyle = `rgba(42, 54, 68, ${alphaWin * 0.45})`;
      ctx.fillRect(bx + 4, wy, bw - 8, isClose ? 4 : 2.5);
      for (let wx = bx + 6; wx < bx + bw - 10; wx += wxStep) {
        const lit = rand() > 0.72;
        if (lit) {
          ctx.fillStyle = wx < bx + split
            ? `rgba(255, 240, 205, ${alphaWin * 1.1})`
            : `rgba(215, 232, 248, ${alphaWin * 0.85})`;
        } else {
          ctx.fillStyle = glassCol;
        }
        ctx.fillRect(wx, wy + 5, wxStep - 4, wyStep - 8);
      }
    }

    // Crisp sunlit golden edge highlight on left building corner
    ctx.fillStyle = isClose ? 'rgba(255, 236, 198, 0.55)' : 'rgba(255, 238, 204, 0.30)';
    ctx.fillRect(bx, by, isClose ? 4 : 2, bh);
  }
}

// Far misty skyline
drawSkyscraperLayer(32, 260, 620, 70, 155, '#cad4de', '#a6b7c8', 'rgba(130, 150, 172, 0.25)', 0.22, false);
// Atmospheric golden-blue mist veil between far & mid layers
const mist1 = ctx.createLinearGradient(0, 420, 0, H);
mist1.addColorStop(0, 'rgba(232, 236, 240, 0.14)');
mist1.addColorStop(1, 'rgba(248, 236, 218, 0.48)');
ctx.fillStyle = mist1;
ctx.fillRect(0, 420, W, H - 420);

// Midground Manhattan glass & limestone towers (42nd-floor eye level!)
drawSkyscraperLayer(22, 140, 520, 110, 225, '#c4b8aa', '#788a9d', 'rgba(72, 92, 114, 0.42)', 0.40, true);

// Subtle foreground sunlit architectural glass reflections & golden morning haze
const mist2 = ctx.createLinearGradient(0, 740, 0, H);
mist2.addColorStop(0, 'rgba(245, 232, 212, 0.0)');
mist2.addColorStop(1, 'rgba(245, 228, 202, 0.35)');
ctx.fillStyle = mist2;
ctx.fillRect(0, 740, W, H - 740);
</script></body></html>
"""

PHONE_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#071712;">
<canvas id="c" width="512" height="1024"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
const W = 512, H = 1024;

const bg = ctx.createLinearGradient(0, 0, 0, H);
bg.addColorStop(0.0, '#103227');
bg.addColorStop(0.55, '#0b231b');
bg.addColorStop(1.0, '#061410');
ctx.fillStyle = bg;
ctx.fillRect(0, 0, W, H);

// Subtle top emerald aurora accent
const gl = ctx.createRadialGradient(256, 180, 20, 256, 180, 320);
gl.addColorStop(0, 'rgba(42, 208, 150, 0.20)');
gl.addColorStop(1, 'rgba(42, 208, 150, 0.0)');
ctx.fillStyle = gl;
ctx.fillRect(0, 0, W, H);

// Dynamic Island capsule
ctx.fillStyle = '#040605';
ctx.beginPath(); ctx.roundRect(172, 34, 168, 44, 22); ctx.fill();

// Header & Clock
ctx.fillStyle = '#E8CB8E';
ctx.font = '700 32px "Segoe UI", system-ui, sans-serif';
ctx.textAlign = 'center';
ctx.fillText('ALDER WEALTH PASS', 256, 182);

ctx.fillStyle = '#FFFFFF';
ctx.font = '700 104px "Cascadia Code", Consolas, monospace';
ctx.fillText('09:42', 256, 314);

ctx.fillStyle = 'rgba(232, 242, 238, 0.80)';
ctx.font = '500 30px "Segoe UI", system-ui, sans-serif';
ctx.fillText('Mon, Feb 14 · 2028', 256, 372);

// Sovereign Enclave Verified Card
ctx.fillStyle = 'rgba(16, 185, 129, 0.16)';
ctx.strokeStyle = 'rgba(52, 211, 153, 0.62)';
ctx.lineWidth = 3.5;
ctx.beginPath(); ctx.roundRect(42, 466, 428, 268, 40); ctx.fill(); ctx.stroke();

ctx.fillStyle = '#86EFAC';
ctx.font = '700 32px "Cascadia Code", Consolas, monospace';
ctx.fillText('✓ ENCLAVE SYNCED', 256, 546);

ctx.fillStyle = '#FFFFFF';
ctx.font = '600 34px "Segoe UI", system-ui, sans-serif';
ctx.fillText('Vance-Sterling Wire', 256, 614);

ctx.fillStyle = '#E8CB8E';
ctx.font = '700 40px "Cascadia Code", Consolas, monospace';
ctx.fillText('€2.40M · READY', 256, 684);

// Subtle voiceprint biometric status footer
ctx.fillStyle = 'rgba(167, 243, 208, 0.72)';
ctx.font = '600 24px "Segoe UI", system-ui, sans-serif';
ctx.fillText('Voiceprint 99.8% · Touch ID Armed', 256, 822);

// Home indicator pill
ctx.fillStyle = 'rgba(255, 255, 255, 0.45)';
ctx.beginPath(); ctx.roundRect(164, 976, 184, 10, 5); ctx.fill();
</script></body></html>
"""

PUCK_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#0c110f;">
<canvas id="c" width="512" height="512"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
const S = 512;
const bg = ctx.createRadialGradient(256, 256, 18, 256, 256, 256);
bg.addColorStop(0, '#121b18');
bg.addColorStop(1, '#080c0a');
ctx.fillStyle = bg;
ctx.fillRect(0, 0, S, S);

// Precision laser-etched concentric Touch-ID biometric sensor rings
ctx.strokeStyle = 'rgba(110, 231, 183, 0.34)';
ctx.lineWidth = 4.5;
[44, 72, 102, 132, 162].forEach((r, idx) => {
  ctx.beginPath();
  ctx.arc(256, 256, r, idx * 0.55, Math.PI * 1.62 + idx * 0.55);
  ctx.stroke();
});

ctx.fillStyle = 'rgba(52, 211, 153, 0.85)';
ctx.beginPath();
ctx.arc(256, 256, 9, 0, Math.PI * 2);
ctx.fill();
</script></body></html>
"""

CREMA_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#261006;">
<canvas id="c" width="512" height="512"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
let seed = 881;
function rand() { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }
const g = ctx.createRadialGradient(256, 256, 24, 256, 256, 256);
g.addColorStop(0.0, '#8d5228');
g.addColorStop(0.50, '#623214');
g.addColorStop(0.86, '#3c1b0a');
g.addColorStop(1.0, '#1e0b03');
ctx.fillStyle = g;
ctx.fillRect(0, 0, 512, 512);
for (let s = 0; s < 72; s++) {
  ctx.strokeStyle = s % 2 === 0 ? 'rgba(188, 128, 66, 0.28)' : 'rgba(32, 12, 4, 0.32)';
  ctx.lineWidth = 3 + rand() * 8;
  ctx.beginPath();
  const a0 = rand() * Math.PI * 2;
  ctx.arc(256, 256, 36 + rand() * 190, a0, a0 + 0.5 + rand() * 1.5);
  ctx.stroke();
}
</script></body></html>
"""


def main():
    jobs = [
        ("tex_2028_skyline.png", SKYLINE_HTML, 2560, 1280),
        ("tex_2028_phone.png", PHONE_HTML, 512, 1024),
        ("tex_2028_puck.png", PUCK_HTML, 512, 512),
        ("tex_2028_crema.png", CREMA_HTML, 512, 512),
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        for fname, html, w, h in jobs:
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.set_content(html, wait_until="load")
            page.screenshot(path=str(OUT_DIR / fname))
            page.close()
        browser.close()
    print(f"DESK2028_ART_GENERATED: {OUT_DIR}")


if __name__ == "__main__":
    main()
