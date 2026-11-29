"""
photo-to-blender/desk3_generate_art.py — Photorealistic 2K Textures for Desk-3 via Headless Edge HTML5 Canvas

Zero extra pip dependencies (reuses repo .venv Playwright + Microsoft Edge).
Generates into photo-to-blender/textures_desk3/:
  1. tex_desk3_wallpaper.png    (1920x1080) — Sweeping folded macOS Big Sur / Monterey layered S-curve silk ribbons
                                              (electric indigo, cobalt, cyan, coral-orange, magenta, violet) + menu bar & Dock
  2. tex_desk3_abstract_art.png (760x1020)  — Minimalist charcoal & taupe Bauhaus pebble print inside white gallery mat
  3. tex_desk3_cityview.png     (1280x1920) — Photorealistic overcast Brooklyn/Nordic brownstones, fine brick & sash windows,
                                              micro-dappled multi-tone spring tree canopies & soft sunlit street
"""

from pathlib import Path
from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).resolve().parent / "textures_desk3"
OUT_DIR.mkdir(parents=True, exist_ok=True)


WALLPAPER_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#101552;">
<canvas id="c" width="1920" height="1080"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
const W = 1920, H = 1080;

// 1. Deep vibrant midnight-cobalt -> royal-violet base
const bg = ctx.createLinearGradient(0, 0, W, H);
bg.addColorStop(0.0, '#122278');
bg.addColorStop(0.35, '#2b32b8');
bg.addColorStop(0.70, '#5a1ea8');
bg.addColorStop(1.0, '#16115a');
ctx.fillStyle = bg;
ctx.fillRect(0, 0, W, H);

// Helper: Draw a true sweeping sculpted folded S-curve silk ribbon band (macOS Big Sur aesthetic!)
function drawRibbonBand(topPts, botPts, gradStart, gradEnd, stops, shadowCol, shadowBlur=36) {
  ctx.save();
  if (shadowCol) {
    ctx.shadowColor = shadowCol;
    ctx.shadowBlur = shadowBlur;
    ctx.shadowOffsetX = 0;
    ctx.shadowOffsetY = 18;
  }
  const g = ctx.createLinearGradient(gradStart[0], gradStart[1], gradEnd[0], gradEnd[1]);
  for (const [s, col] of stops) g.addColorStop(s, col);
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(topPts[0][0], topPts[0][1]);
  for (let i = 1; i < topPts.length; i += 3) {
    ctx.bezierCurveTo(topPts[i][0], topPts[i][1], topPts[i+1][0], topPts[i+1][1], topPts[i+2][0], topPts[i+2][1]);
  }
  ctx.lineTo(botPts[0][0], botPts[0][1]);
  for (let i = 1; i < botPts.length; i += 3) {
    ctx.bezierCurveTo(botPts[i][0], botPts[i][1], botPts[i+1][0], botPts[i+1][1], botPts[i+2][0], botPts[i+2][1]);
  }
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

// Band 1 (Top-Left to Top-Right): Luminous cerulean sky -> cobalt -> deep violet upper fold
drawRibbonBand(
  [[-100, -100], [600, -120], [1300, -100], [2020, -100]],
  [[2020, 290], [1560, 420], [1160, 140], [720, 240], [340, 330], [120, 160], [-100, 220]],
  [0, 0], [1920, 320],
  [[0, '#44ccff'], [0.35, '#2562ff'], [0.72, '#692be8'], [1, '#30148f']],
  'rgba(10,8,55,0.62)'
);

// Band 2 (Upper Sweeping Warm Wave): Fiery coral-orange -> glowing gold -> hot fuchsia!
drawRibbonBand(
  [[-120, 180], [260, 30], [620, 310], [980, 190], [1340, 70], [1680, 280], [2040, 140]],
  [[2040, 560], [1640, 680], [1280, 410], [920, 520], [560, 640], [220, 410], [-120, 540]],
  [120, 80], [1840, 580],
  [[0, '#ff8e36'], [0.22, '#ff4d36'], [0.46, '#ffd170'], [0.68, '#f52282'], [0.90, '#8e1cd4'], [1, '#32148a']],
  'rgba(22,6,56,0.68)'
);

// Band 3 (Mid-Left Electric Indigo-Cyan Crease): Sweeping diagonal trough cutting across center
drawRibbonBand(
  [[-120, 460], [240, 280], [560, 490], [880, 390], [1240, 270], [1620, 480], [2040, 340]],
  [[2040, 740], [1660, 860], [1280, 640], [940, 760], [580, 880], [240, 640], [-120, 780]],
  [0, 340], [1920, 760],
  [[0, '#1f42e8'], [0.24, '#4fd1ff'], [0.50, '#2a3ef5'], [0.76, '#a026f2'], [1, '#241278']],
  'rgba(10,6,52,0.72)'
);

// Band 4 (Centerpiece Bright Coral-Magenta-Peach Ribbon Crest!): Iconic Big Sur mid-lower fold
drawRibbonBand(
  [[-120, 680], [280, 480], [640, 720], [1020, 520], [1380, 340], [1700, 610], [2040, 520]],
  [[2040, 980], [1660, 1080], [1320, 840], [980, 960], [600, 1090], [240, 860], [-120, 980]],
  [180, 440], [1860, 960],
  [[0, '#ff5c38'], [0.24, '#ff2678'], [0.48, '#ffbe6b'], [0.72, '#ff3092'], [0.92, '#7d1ad6'], [1, '#291075']],
  'rgba(18,5,54,0.70)'
);

// Band 5 (Dramatic Diagonal Sweeping Counter-Fold — Creates crisp interlocking ribbon loops!)
drawRibbonBand(
  [[320, -60], [580, 240], [860, 480], [1220, 620], [1560, 760], [1880, 980], [2060, 1140]],
  [[1680, 1180], [1420, 960], [1080, 820], [740, 660], [420, 480], [140, 220], [-40, -60]],
  [280, 60], [1760, 1020],
  [[0, 'rgba(66,184,255,0.78)'], [0.28, 'rgba(255,146,72,0.92)'], [0.56, 'rgba(245,32,126,0.92)'], [0.84, 'rgba(116,24,218,0.88)'], [1, 'rgba(26,18,108,0.85)']],
  'rgba(14,6,48,0.58)', 28
);

// Band 6 (Lower Foreground Electric Cyan -> Cobalt -> Hot Pink Wave!)
drawRibbonBand(
  [[-120, 880], [280, 710], [660, 920], [1040, 760], [1440, 610], [1740, 860], [2040, 780]],
  [[2040, 1180], [1400, 1180], [600, 1180], [-120, 1180]],
  [0, 720], [1920, 1120],
  [[0, '#3abfff'], [0.28, '#264aff'], [0.54, '#e6228e'], [0.78, '#ff7a38'], [1, '#581cd4']],
  'rgba(10,6,48,0.72)'
);

// Crisp luminous edge-rim highlights along the sculpted ribbon ridges!
ctx.save();
ctx.globalCompositeOperation = 'screen';
const hi1 = ctx.createRadialGradient(620, 360, 20, 620, 360, 460);
hi1.addColorStop(0, 'rgba(255, 220, 155, 0.28)');
hi1.addColorStop(0.5, 'rgba(255, 92, 148, 0.10)');
hi1.addColorStop(1, 'rgba(255, 255, 255, 0)');
ctx.fillStyle = hi1;
ctx.fillRect(0, 0, W, H);

const hi2 = ctx.createRadialGradient(1420, 520, 20, 1420, 520, 440);
hi2.addColorStop(0, 'rgba(140, 225, 255, 0.24)');
hi2.addColorStop(0.5, 'rgba(190, 72, 255, 0.10)');
hi2.addColorStop(1, 'rgba(255, 255, 255, 0)');
ctx.fillStyle = hi2;
ctx.fillRect(0, 0, W, H);
ctx.restore();

// 3. Crisp macOS Top Menu Bar
ctx.fillStyle = 'rgba(12, 16, 32, 0.40)';
ctx.fillRect(0, 0, W, 30);
ctx.fillStyle = 'rgba(255, 255, 255, 0.94)';
ctx.font = '600 15px "Segoe UI", system-ui, sans-serif';
ctx.fillText('   Finder   File   Edit   View   Go   Window   Help', 20, 20);
ctx.textAlign = 'right';
ctx.fillText('Wi-Fi   100%   Tue 9:41 AM', W - 22, 20);
ctx.textAlign = 'left';

// 4. Frosted Glass macOS Dock with crisp vibrant rounded app icons
const dockW = 860, dockH = 66, dx = (W - dockW) / 2, dy = H - dockH - 12;
ctx.save();
ctx.fillStyle = 'rgba(245, 248, 255, 0.26)';
ctx.strokeStyle = 'rgba(255, 255, 255, 0.44)';
ctx.lineWidth = 1.5;
ctx.beginPath();
ctx.roundRect(dx, dy, dockW, dockH, 20);
ctx.fill();
ctx.stroke();

const icons = [
  ['#2b95ff','#1165e8'], ['#ffffff','#dbe4f0'], ['#47d16c','#1ea844'], ['#ff644e','#d92e20'],
  ['#ffd138','#f5a200'], ['#a864ff','#6e29e0'], ['#36b6f5','#107cd6'], ['#ff4d84','#c91c57'],
  ['#3ad9b2','#149c7e'], ['#ff9636','#db590b'], ['#5f78ff','#3142cf'], ['#3bd182','#189955'],
  ['#ff5468','#cc1f38'], ['#c9d2e0','#8c97a8'], ['#4aa3ff','#1868db'], ['#78d452','#3b9e1e']
];
const pad = 16, sz = 46;
const step = (dockW - pad * 2 - sz) / (icons.length - 1);
icons.forEach((pair, idx) => {
  const ix = dx + pad + idx * step;
  const iy = dy + 10;
  const ig = ctx.createLinearGradient(ix, iy, ix, iy + sz);
  ig.addColorStop(0, pair[0]);
  ig.addColorStop(1, pair[1]);
  ctx.fillStyle = ig;
  ctx.beginPath();
  ctx.roundRect(ix, iy, sz, sz, 11);
  ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,0.34)';
  ctx.beginPath();
  ctx.roundRect(ix + 11, iy + 11, sz - 22, sz - 22, 6);
  ctx.fill();
});
ctx.restore();
</script></body></html>
"""

ART_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#f4f3ef;">
<canvas id="c" width="760" height="1020"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
const W = 760, H = 1020;

ctx.fillStyle = '#f5f4f0';
ctx.fillRect(0, 0, W, H);
ctx.fillStyle = '#eae6de';
ctx.fillRect(72, 88, W - 144, H - 176);

ctx.fillStyle = '#b4afa6';
ctx.beginPath();
ctx.ellipse(470, 560, 145, 220, 0.14, 0, Math.PI * 2);
ctx.fill();

ctx.fillStyle = '#242628';
ctx.beginPath();
ctx.ellipse(345, 485, 132, 235, -0.06, 0, Math.PI * 2);
ctx.fill();

ctx.fillStyle = 'rgba(245,244,240,0.20)';
ctx.beginPath();
ctx.ellipse(320, 420, 42, 110, -0.08, 0, Math.PI * 2);
ctx.fill();
</script></body></html>
"""

CITY_HTML = r"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#f1f4f6;">
<canvas id="c" width="1280" height="1920"></canvas>
<script>
const c = document.getElementById('c');
const ctx = c.getContext('2d');
const W = 1280, H = 1920;

let seed = 4099;
function rand() {
  seed = (seed * 16807) % 2147483647;
  return (seed - 1) / 2147483646;
}

// 1. Soft bright overcast northern sky with delicate subtle cloud wisps!
const sky = ctx.createLinearGradient(0, 0, 0, H * 0.62);
sky.addColorStop(0.0, '#f7f9fb');
sky.addColorStop(0.55, '#edf1f5');
sky.addColorStop(1.0, '#e1e7ec');
ctx.fillStyle = sky;
ctx.fillRect(0, 0, W, H);

for (let i = 0; i < 24; i++) {
  const cx = rand() * W, cy = 80 + rand() * 820;
  const rx = 160 + rand() * 260, ry = 32 + rand() * 68;
  const cg = ctx.createRadialGradient(cx, cy, 10, cx, cy, rx);
  cg.addColorStop(0, 'rgba(255,255,255,0.45)');
  cg.addColorStop(1, 'rgba(224,230,236,0)');
  ctx.fillStyle = cg;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();
}

// 2. Distant hazy urban residential skyline (pale atmospheric blue-grey silhouettes!)
const distant = [
  [10, 770, 170, 1300, '#cfd5da'], [155, 690, 310, 1300, '#c6cdd3'],
  [295, 790, 440, 1300, '#d2d7dc'], [490, 820, 680, 1300, '#cbd1d6'],
  [740, 750, 920, 1300, '#c5ccd2'], [910, 830, 1140, 1300, '#ced4d9'],
  [1120, 780, 1280, 1300, '#c8cfd5']
];
for (const [x0, y0, x1, y1, col] of distant) {
  ctx.fillStyle = col;
  ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
  // Subtle rooftop mechanical bulkhead
  ctx.fillStyle = '#bec5cc';
  ctx.fillRect(x0 + 28, y0 - 24, 42, 24);
  for (let wy = y0 + 18; wy < y1 - 40; wy += 20) {
    for (let wx = x0 + 10; wx < x1 - 14; wx += 18) {
      ctx.fillStyle = rand() > 0.25 ? '#b3bcc4' : '#dce2e7';
      ctx.fillRect(wx, wy, 10, 12);
    }
  }
}

// 3. Detailed Midground Brooklyn/European Brick & Limestone Brownstones!
const bldgs = [
  [0, 1020, 245, 1620, '#9c7863', '#6e5242', '#7e5f4d'],
  [245, 970, 520, 1620, '#b5987e', '#866f5a', '#9c8168'],
  [520, 1015, 810, 1620, '#8f6956', '#634638', '#785645'],
  [810, 955, 1090, 1620, '#c4b6a1', '#948774', '#b0a28d'],
  [1090, 1000, 1280, 1620, '#a3806c', '#755a4b', '#8c6b58']
];
for (const [x0, y0, x1, y1, wall, cornice, brickDark] of bldgs) {
  // Base wall + vertical subtle shading gradient
  const wg = ctx.createLinearGradient(x0, y0, x1, y0);
  wg.addColorStop(0, wall);
  wg.addColorStop(0.88, wall);
  wg.addColorStop(1, brickDark);
  ctx.fillStyle = wg;
  ctx.fillRect(x0, y0, x1 - x0, y1 - y0);

  // Fine brick masonry texture noise!
  for (let by = y0 + 38; by < y1; by += 7) {
    ctx.fillStyle = 'rgba(40,28,22,0.06)';
    ctx.fillRect(x0, by, x1 - x0, 1);
    for (let bx = x0 + ((by % 14) ? 0 : 8); bx < x1; bx += 18) {
      ctx.fillStyle = rand() > 0.5 ? 'rgba(255,245,235,0.05)' : 'rgba(35,20,14,0.07)';
      ctx.fillRect(bx, by, 16, 6);
    }
  }

  // Ornate stepped roof cornice & stone frieze
  ctx.fillStyle = cornice;
  ctx.fillRect(x0, y0, x1 - x0, 22);
  ctx.fillStyle = 'rgba(255,250,242,0.55)';
  ctx.fillRect(x0, y0 + 22, x1 - x0, 5);
  ctx.fillStyle = cornice;
  ctx.fillRect(x0, y0 + 27, x1 - x0, 9);
  for (let mx = x0 + 6; mx < x1 - 8; mx += 14) {
    ctx.fillStyle = 'rgba(30,22,18,0.22)';
    ctx.fillRect(mx, y0 + 27, 6, 9);
  }

  // Multi-story architectural double-hung sash windows with stone lintels, glass reflections & blinds!
  for (let wy = y0 + 58; wy < y1 - 85; wy += 98) {
    for (let wx = x0 + 22; wx < x1 - 48; wx += 60) {
      // Limestone lintel & sill
      ctx.fillStyle = '#ddd6ca';
      ctx.fillRect(wx - 4, wy - 9, 44, 7);
      ctx.fillRect(wx - 5, wy + 59, 46, 7);
      ctx.fillStyle = 'rgba(35,30,26,0.22)';
      ctx.fillRect(wx - 4, wy - 2, 44, 3);
      // Dark interior room recess
      ctx.fillStyle = '#333b42';
      ctx.fillRect(wx, wy, 36, 59);
      // Soft half-drawn cream window blind or sky reflection in upper glass
      if (rand() > 0.45) {
        ctx.fillStyle = 'rgba(232,228,218,0.68)';
        ctx.fillRect(wx + 2, wy + 2, 32, 16 + rand() * 14);
      } else {
        const gl = ctx.createLinearGradient(wx, wy, wx + 36, wy + 59);
        gl.addColorStop(0, 'rgba(175,192,208,0.45)');
        gl.addColorStop(1, 'rgba(72,84,96,0.25)');
        ctx.fillStyle = gl;
        ctx.fillRect(wx + 2, wy + 2, 32, 55);
      }
      // Crisp white painted wooden window sash & muntins
      ctx.strokeStyle = '#ece9e2';
      ctx.lineWidth = 2.2;
      ctx.strokeRect(wx, wy, 36, 59);
      ctx.beginPath();
      ctx.moveTo(wx, wy + 29); ctx.lineTo(wx + 36, wy + 29);
      ctx.moveTo(wx + 18, wy); ctx.lineTo(wx + 18, wy + 59);
      ctx.stroke();
    }
  }
}

// 4. Sunlit Concrete Sidewalk, Curb & Paved Street + Realistic Parked Cars (Visible in Lower Window Pane!)
ctx.fillStyle = '#c4c7c9';
ctx.fillRect(0, 1560, W, 90);
ctx.fillStyle = '#9aa0a4';
ctx.fillRect(0, 1645, W, 8);
ctx.fillStyle = '#7e858b';
ctx.fillRect(0, 1653, W, 267);
// Subtle asphalt grain & dashed street markings
for (let i = 0; i < 600; i++) {
  ctx.fillStyle = rand() > 0.5 ? 'rgba(255,255,255,0.06)' : 'rgba(20,24,28,0.08)';
  ctx.fillRect(rand() * W, 1655 + rand() * 260, 4 + rand() * 10, 2);
}
ctx.fillStyle = 'rgba(238,240,242,0.55)';
for (let lx = 60; lx < W; lx += 210) ctx.fillRect(lx, 1775, 95, 7);

// Detailed subtle parked street sedans
const cars = [[135, '#2f353d'], [465, '#cfd4da'], [820, '#4a5462'], [1095, '#68707a']];
for (const [cx, col] of cars) {
  ctx.fillStyle = 'rgba(18,22,26,0.38)';
  ctx.beginPath(); ctx.ellipse(cx + 95, 1676, 98, 12, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = col;
  ctx.beginPath(); ctx.roundRect(cx, 1622, 190, 48, 14); ctx.fill();
  ctx.beginPath(); ctx.roundRect(cx + 34, 1594, 114, 34, 12); ctx.fill();
  ctx.fillStyle = '#9cb0c0';
  ctx.fillRect(cx + 42, 1601, 44, 20);
  ctx.fillRect(cx + 92, 1601, 46, 20);
  ctx.fillStyle = '#181b1f';
  ctx.beginPath(); ctx.arc(cx + 38, 1668, 15, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.arc(cx + 152, 1668, 15, 0, Math.PI * 2); ctx.fill();
}

// 5. PHOTOREALISTIC MICRO-DAPPLED LAYERED SPRING STREET TREES (Thousands of Tiny Organic Leaf Clusters!)
function drawRealisticTree(tcx, tcy, tr) {
  // Organic branching trunk & limbs
  ctx.strokeStyle = '#4b4138';
  ctx.lineWidth = 14;
  ctx.beginPath(); ctx.moveTo(tcx, tcy + tr * 0.15); ctx.lineTo(tcx, tcy + tr * 1.45); ctx.stroke();
  ctx.lineWidth = 6;
  for (let b = 0; b < 5; b++) {
    const ba = -Math.PI * 0.85 + b * 0.36;
    ctx.beginPath();
    ctx.moveTo(tcx, tcy + tr * 0.35);
    ctx.lineTo(tcx + Math.cos(ba) * tr * 0.68, tcy + Math.sin(ba) * tr * 0.62);
    ctx.stroke();
  }
  // 3-pass micro-dappled leaf clusters: deep canopy shadow -> mid olive foliage -> sunlit lime tips!
  const passes = [
    { count: 420, cols: ['#2f4f24', '#385c2b', '#28451e'], rMin: 5, rMax: 13, yOff: 16 },
    { count: 520, cols: ['#4a7435', '#5a873f', '#3f682d', '#689649'], rMin: 4, rMax: 11, yOff: 0 },
    { count: 360, cols: ['#7da855', '#90ba64', '#a5cb76', '#6d9b4b'], rMin: 3, rMax: 8, yOff: -14 }
  ];
  for (const p of passes) {
    for (let i = 0; i < p.count; i++) {
      // Multi-lobe sub-cluster center so canopy has organic scalloped sky gaps (NOT a solid ball!)
      const lobe = i % 7;
      const la = lobe * 0.92 + (tcx * 0.01);
      const lcx = tcx + Math.cos(la) * tr * 0.34;
      const lcy = tcy + p.yOff + Math.sin(la) * tr * 0.26;
      const ang = rand() * Math.PI * 2;
      const dist = (tr * 0.64) * Math.pow(rand(), 0.62);
      const lx = lcx + Math.cos(ang) * dist;
      const ly = lcy + Math.sin(ang) * dist * 0.78;
      const lr = p.rMin + rand() * (p.rMax - p.rMin);
      ctx.fillStyle = p.cols[Math.floor(rand() * p.cols.length)];
      ctx.beginPath();
      ctx.ellipse(lx, ly, lr, lr * (0.62 + rand() * 0.35), rand() * 3.14, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}

const trees = [
  [110, 1280, 195], [340, 1395, 175], [645, 1350, 185], [975, 1225, 235],
  [1180, 1370, 190], [45, 1520, 155], [495, 1500, 145], [875, 1485, 165]
];
for (const [tx, ty, tr] of trees) drawRealisticTree(tx, ty, tr);

// 6. Gentle sunlit outdoor daylight atmospheric veil so exterior sits naturally brighter than indoor drywall!
ctx.fillStyle = 'rgba(248, 251, 254, 0.24)';
ctx.fillRect(0, 0, W, H);
</script></body></html>
"""


def main():
    jobs = [
        ("tex_desk3_wallpaper.png", WALLPAPER_HTML, 1920, 1080),
        ("tex_desk3_abstract_art.png", ART_HTML, 760, 1020),
        ("tex_desk3_cityview.png", CITY_HTML, 1280, 1920),
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        for fname, html, w, h in jobs:
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.set_content(html, wait_until="load")
            page.screenshot(path=str(OUT_DIR / fname))
            page.close()
        browser.close()
    print(f"DESK3_ART_GENERATED: {OUT_DIR}")


if __name__ == "__main__":
    main()
