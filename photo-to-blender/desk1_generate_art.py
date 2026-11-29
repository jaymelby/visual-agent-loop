"""
photo-to-blender/desk1_generate_art.py — Generates high-resolution 2D artwork textures
for corporate-desk-1.jpg reconstruction (Studio Display wallpaper, iPad App Library,
4 Bauhaus/Ukiyo-e wall posters, 9 exact readable book spines, and yellow smiley mug wrap).
"""

from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "textures_desk1"


def render_html_texture(page, html_str: str, width: int, height: int, out_path: Path):
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(html_str, wait_until="load")
    page.wait_for_timeout(60)
    page.screenshot(path=str(out_path))
    print(f"  [TEX] {out_path.name} ({width}x{height})")


def wallpaper_html() -> str:
    return """<!DOCTYPE html><html><body style="margin:0;width:1920px;height:1080px;overflow:hidden;background:#0F1CA6;">
    <svg width="1920" height="1080" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <filter id="b1" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="145"/></filter>
        <filter id="b2" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="100"/></filter>
        <linearGradient id="base" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#227CE8"/>
          <stop offset="42%" stop-color="#1423CC"/>
          <stop offset="82%" stop-color="#11157A"/>
          <stop offset="100%" stop-color="#080B26"/>
        </linearGradient>
      </defs>
      <rect width="1920" height="1080" fill="url(#base)"/>
      <!-- Crisp luminous cerulean-cyan upper left glow -->
      <ellipse cx="180" cy="220" rx="520" ry="430" fill="#52C4FF" filter="url(#b1)" opacity="0.94"/>
      <!-- Bright warm sunlit butter-yellow lower-left sweep -->
      <ellipse cx="180" cy="980" rx="680" ry="420" fill="#FFE94E" filter="url(#b1)" opacity="1.0"/>
      <ellipse cx="460" cy="1060" rx="500" ry="260" fill="#FCE588" filter="url(#b1)" opacity="0.96"/>
      <!-- Deep saturated electric ultramarine center -->
      <ellipse cx="960" cy="490" rx="610" ry="490" fill="#1C34F5" filter="url(#b1)" opacity="0.96"/>
      <!-- Dark nocturnal navy top-right corner -->
      <ellipse cx="1760" cy="110" rx="580" ry="430" fill="#060A2A" filter="url(#b1)" opacity="0.97"/>
      <!-- Vibrant magenta-violet bridge lower-right -->
      <ellipse cx="1500" cy="830" rx="410" ry="330" fill="#E33EB2" filter="url(#b1)" opacity="0.92"/>
      <!-- Fiery saturated vermilion coral-orange tight on right edge -->
      <ellipse cx="1920" cy="720" rx="410" ry="380" fill="#F62A08" filter="url(#b2)" opacity="1.0"/>
      <!-- Luminous pale rose-white highlight on very bottom-right edge -->
      <ellipse cx="1780" cy="1090" rx="380" ry="185" fill="#FDE1DC" filter="url(#b1)" opacity="0.95"/>
    </svg></body></html>"""


def ipad_screen_html() -> str:
    folders = [
        ("Suggestions", ["#FFFFFF", "#2563EB", "#EF4444", "#22C55E", "#6366F1", "#F59E0B", "#38BDF8"]),
        ("Productivity & Finance", ["#0284C7", "#111827", "#3B82F6", "#10B981", "#8B5CF6", "#F59E0B", "#0EA5E9"]),
        ("Social", ["#22C55E", "#0F172A", "#38BDF8", "#F43F5E", "#6366F1", "#EC4899", "#06B6D4"]),
        ("Creativity", ["#F43F5E", "#7C3AED", "#F59E0B", "#0EA5E9", "#14B8A6", "#EC4899", "#2563EB"]),
        ("Information & Reading", ["#F59E0B", "#1D4ED8", "#18181B", "#22C55E", "#EF4444", "#6366F1", "#94A3B8"]),
        ("Entertainment", ["#EF4444", "#1DB954", "#4F46E5", "#F43F5E", "#0EA5E9", "#F59E0B", "#A855F7"]),
        ("Travel", ["#38BDF8", "#F97316", "#10B981", "#2563EB", "#EC4899", "#EAB308", "#14B8A6"]),
        ("Utilities", ["#334155", "#0284C7", "#1E293B", "#64748B", "#22C55E", "#F59E0B", "#6366F1"]),
    ]
    tiles = []
    for idx, (label, cols) in enumerate(folders):
        cal = '<div style="font-size:10px;color:#EF4444;font-weight:800;line-height:1;">TUE</div><div style="font-size:26px;color:#111;font-weight:700;line-height:1.05;">16</div>' if idx == 0 else ''
        tiles.append(f"""
        <div style="display:flex;flex-direction:column;align-items:center;gap:8px;">
          <div style="width:146px;height:146px;border-radius:30px;background:rgba(12,18,46,0.34);border:1.5px solid rgba(255,255,255,0.18);padding:14px;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:10px;backdrop-filter:blur(8px);">
            <div style="border-radius:14px;background:{cols[0]};display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:0 4px 10px rgba(0,0,0,0.28);">{cal}</div>
            <div style="border-radius:14px;background:{cols[1]};box-shadow:0 4px 10px rgba(0,0,0,0.28);"></div>
            <div style="border-radius:14px;background:{cols[2]};box-shadow:0 4px 10px rgba(0,0,0,0.28);"></div>
            <div style="display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:4px;padding:2px;">
              <div style="border-radius:5px;background:{cols[3]};"></div>
              <div style="border-radius:5px;background:{cols[4]};"></div>
              <div style="border-radius:5px;background:{cols[5]};"></div>
              <div style="border-radius:5px;background:{cols[6]};"></div>
            </div>
          </div>
          <div style="font-size:13.5px;font-weight:600;color:rgba(255,255,255,0.88);letter-spacing:-0.01em;">{label}</div>
        </div>""")

    return f"""<!DOCTYPE html><html><body style="margin:0;width:1200px;height:900px;overflow:hidden;font-family:'Segoe UI',Arial,sans-serif;position:relative;background:#102290;">
      <div style="position:absolute;inset:0;background:radial-gradient(ellipse 55% 48% at 14% 92%, #F6CC44 0%, transparent 70%), radial-gradient(ellipse 50% 45% at 92% 72%, #E23648 0%, transparent 65%), radial-gradient(ellipse 65% 60% at 45% 32%, #2952EA 0%, #0D1446 82%);"></div>
      <div style="position:relative;z-index:2;height:100%;display:flex;flex-direction:column;padding:22px 110px 36px;">
        <div style="display:flex;justify-content:space-between;font-size:15px;font-weight:600;color:rgba(255,255,255,0.9);">
          <span>9:41 AM &nbsp; Tue Jun 18</span>
          <span>100% ▮</span>
        </div>
        <div style="margin:30px auto 48px;width:430px;height:46px;border-radius:16px;background:rgba(255,255,255,0.16);border:1px solid rgba(255,255,255,0.22);display:flex;align-items:center;justify-content:center;gap:10px;color:rgba(255,255,255,0.86);font-size:18px;font-weight:500;">
          <span>⌕</span><span>App Library</span>
        </div>
        <div style="display:grid;grid-template-columns:repeat(4, 1fr);gap:38px 28px;margin:0 auto;">
          {''.join(tiles)}
        </div>
      </div>
    </body></html>"""


def poster_bauhaus_grid_html() -> str:
    # 5 cols x 6 rows rich dense Bauhaus geometric quarter-circle mosaic matching original photo!
    C = {"R": "#E13920", "B": "#1B4E96", "Y": "#EBB024", "K": "#202326", "W": "#F2EDE1"}
    cells = [
        ("W", "B", "BR"), ("Y", "R", "BL"), ("R", "Y", "BR"), ("W", "B", "BL"), ("B", "W", "BR"),
        ("B", "Y", "TR"), ("W", "K", "TL"), ("K", "W", "BR"), ("Y", "R", "TL"), ("R", "Y", "BL"),
        ("R", "W", "BR"), ("B", "R", "BL"), ("Y", "B", "TR"), ("W", "K", "TL"), ("K", "W", "TR"),
        ("K", "Y", "TR"), ("W", "B", "BR"), ("R", "W", "TL"), ("B", "Y", "BL"), ("Y", "R", "BR"),
        ("W", "R", "TR"), ("K", "W", "BL"), ("B", "Y", "BR"), ("R", "K", "TL"), ("W", "B", "TL"),
        ("Y", "B", "BR"), ("R", "Y", "TL"), ("W", "K", "TR"), ("K", "R", "BL"), ("B", "W", "TR"),
    ]
    cw, ch = 148, 174
    ox, oy = 80, 78
    shapes = []
    for idx, (bg, fg, kind) in enumerate(cells):
        col = idx % 5
        row = idx // 5
        x, y = ox + col * cw, oy + row * ch
        cid = f"c{idx}"
        shapes.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{cw}" height="{ch}"/></clipPath>')
        shapes.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="{C[bg]}"/>')
        r = cw
        if kind == "TL":
            cx, cy = x, y
        elif kind == "TR":
            cx, cy = x + cw, y
        elif kind == "BL":
            cx, cy = x, y + ch
        else:
            cx, cy = x + cw, y + ch
        shapes.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{C[fg]}" clip-path="url(#{cid})"/>')
        if idx in (1, 5, 8, 12, 16, 19, 23, 27):
            inner_col = C["W"] if fg in ("K", "B", "R") else C["K"]
            shapes.append(f'<circle cx="{cx}" cy="{cy}" r="{int(r*0.48)}" fill="{inner_col}" clip-path="url(#{cid})"/>')

    return f"""<!DOCTYPE html><html><body style="margin:0;width:900px;height:1200px;background:#F3F0E8;">
      <svg width="900" height="1200" viewBox="0 0 900 1200" xmlns="http://www.w3.org/2000/svg">
        <rect width="900" height="1200" fill="#F3F0E8"/>
        {''.join(shapes)}
      </svg></body></html>"""


def poster_eye_html() -> str:
    return """<!DOCTYPE html><html><body style="margin:0;width:800px;height:1040px;background:#203D8C;">
      <svg width="800" height="1040" viewBox="0 0 800 1040" xmlns="http://www.w3.org/2000/svg">
        <rect width="800" height="1040" fill="#203D8C"/>
        <circle cx="400" cy="365" r="228" fill="#D94524"/>
        <circle cx="400" cy="675" r="228" fill="#E69B24"/>
        <!-- Overlapping geometric eye lens -->
        <defs>
          <clipPath id="upper"><circle cx="400" cy="365" r="228"/></clipPath>
          <clipPath id="lower"><circle cx="400" cy="675" r="228"/></clipPath>
        </defs>
        <g clip-path="url(#upper)">
          <circle cx="400" cy="675" r="228" fill="#EAE6DC"/>
        </g>
        <circle cx="400" cy="520" r="88" fill="#EAE6DC"/>
        <circle cx="400" cy="520" r="56" fill="#1D2C5E"/>
      </svg></body></html>"""


def poster_arch_html() -> str:
    arches = []
    for i in range(6):
        dx = 38 + i * 24
        y_bot = 680 - i * 18
        arches.append(
            f'<path d="M {400-dx} 90 L {400-dx} {y_bot} A {dx} {dx} 0 0 0 {400+dx} {y_bot} L {400+dx} 90" '
            f'fill="none" stroke="#B6A072" stroke-width="6"/>'
        )
    letters = "".join(
        f'<text x="712" y="{142 + i*38}" text-anchor="middle" font-family="Segoe UI, Arial" font-size="22" font-weight="700" fill="#4E4638">{ch}</text>'
        for i, ch in enumerate("BAUHAUS")
    )
    return f"""<!DOCTYPE html><html><body style="margin:0;width:800px;height:1040px;background:#E6DEC4;">
      <svg width="800" height="1040" viewBox="0 0 800 1040" xmlns="http://www.w3.org/2000/svg">
        <rect width="800" height="1040" fill="#E6DEC4"/>
        <rect x="26" y="26" width="748" height="988" fill="none" stroke="#D2C7A6" stroke-width="4"/>
        {''.join(arches)}
        <circle cx="400" cy="655" r="70" fill="#DA9220"/>
        <circle cx="400" cy="655" r="36" fill="#BA6E14"/>
        <path d="M 185 1014 A 215 215 0 0 1 615 1014 Z" fill="#C4381E"/>
        {letters}
      </svg></body></html>"""


def poster_ukiyoe_html() -> str:
    return """<!DOCTYPE html><html><body style="margin:0;width:760px;height:980px;background:#EAE6DC;">
      <svg width="760" height="980" viewBox="0 0 760 980" xmlns="http://www.w3.org/2000/svg">
        <rect width="760" height="980" fill="#EAE6DC"/>
        <rect x="74" y="84" width="612" height="812" fill="#D5CBB3" stroke="#363129" stroke-width="5"/>
        <!-- Aged sky wash & distant indigo cloud band -->
        <rect x="76" y="86" width="608" height="270" fill="#C4BEA6"/>
        <path d="M 76 310 Q 240 260 410 305 T 684 285 L 684 520 L 76 520 Z" fill="#B5AB90" opacity="0.65"/>
        <!-- Stylized dark green/teal ground hill & river reeds -->
        <path d="M 76 640 Q 250 565 440 650 T 684 615 L 684 894 L 76 894 Z" fill="#32504B"/>
        <path d="M 76 740 Q 300 700 500 760 T 684 730 L 684 894 L 76 894 Z" fill="#233B39"/>
        <!-- Dynamic ochre/rust warhorse & saddle -->
        <path d="M 165 735 C 190 480, 355 375, 535 425 C 615 448, 600 615, 495 720 L 420 790 L 355 725 L 250 810 Z" fill="#A65529" stroke="#1E1A16" stroke-width="8"/>
        <path d="M 290 500 Q 415 440 520 510 L 495 620 L 310 610 Z" fill="#C97C36" stroke="#1E1A16" stroke-width="5"/>
        <!-- Indigo samurai robe + crimson sash + kabuto crest -->
        <path d="M 275 765 C 295 575, 415 495, 525 570 C 575 635, 525 795, 395 845 Z" fill="#1F3448" stroke="#141618" stroke-width="7"/>
        <path d="M 335 615 L 485 695 L 445 755 L 305 680 Z" fill="#B63A24" stroke="#141618" stroke-width="4"/>
        <circle cx="448" cy="485" r="42" fill="#E4C89E" stroke="#1E1A16" stroke-width="6"/>
        <path d="M 398 460 Q 448 412 504 460 Z" fill="#B23524" stroke="#1E1A16" stroke-width="5"/>
        <path d="M 448 424 L 480 375 M 448 424 L 418 378" stroke="#D9A842" stroke-width="6" stroke-linecap="round"/>
        <!-- Traditional top-left red seal & calligraphy cartouches -->
        <rect x="114" y="124" width="60" height="170" fill="#B42E20" stroke="#261B16" stroke-width="4"/>
        <rect x="184" y="124" width="44" height="128" fill="#E8DFCA" stroke="#261B16" stroke-width="3"/>
        <line x1="144" y1="148" x2="144" y2="270" stroke="#EAE1CC" stroke-width="6" stroke-dasharray="14 10"/>
        <line x1="206" y1="142" x2="206" y2="235" stroke="#241D18" stroke-width="5" stroke-dasharray="10 8"/>
      </svg></body></html>"""


def book_spine_html(bg: str, fg: str, left_txt: str, main_txt: str, right_txt: str = "", accent: str = "", main_font: str = "Segoe UI", main_size: int = 44, bold: bool = True) -> str:
    fw = "900" if bold else "700"
    acc = accent or fg
    return f"""<!DOCTYPE html><html><body style="margin:0;width:1200px;height:140px;background:{bg};color:{fg};font-family:'Segoe UI',Arial,sans-serif;display:flex;align-items:center;justify-content:space-between;padding:0 36px;box-sizing:border-box;border-top:4px solid rgba(0,0,0,0.08);border-bottom:4px solid rgba(0,0,0,0.12);">
      <div style="font-size:32px;font-weight:800;letter-spacing:0.04em;opacity:0.92;white-space:nowrap;">{left_txt}</div>
      <div style="font-family:'{main_font}',Arial,sans-serif;font-size:{main_size}px;font-weight:{fw};color:{acc};letter-spacing:0.04em;white-space:nowrap;">{main_txt}</div>
      <div style="font-size:24px;font-weight:700;letter-spacing:0.05em;opacity:0.80;white-space:nowrap;">{right_txt}</div>
    </body></html>"""


def mug_smiley_html() -> str:
    return """<!DOCTYPE html><html><body style="margin:0;width:1600px;height:640px;background:#DEA814;display:grid;place-items:center;">
      <svg width="1600" height="640" viewBox="0 0 1600 640" xmlns="http://www.w3.org/2000/svg">
        <rect width="1600" height="640" fill="#DEA814"/>
        <g transform="translate(800, 326)">
          <circle cx="0" cy="0" r="144" fill="none" stroke="#181611" stroke-width="11"/>
          <ellipse cx="-46" cy="-34" rx="13" ry="25" fill="#181611"/>
          <ellipse cx="46" cy="-34" rx="13" ry="25" fill="#181611"/>
          <path d="M -82 22 C -52 94, 52 94, 82 22" fill="none" stroke="#181611" stroke-width="12" stroke-linecap="round"/>
        </g>
      </svg></body></html>"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1.0)
        page = ctx.new_page()

        render_html_texture(page, wallpaper_html(), 1920, 1080, OUT_DIR / "tex_studio_wallpaper.png")
        render_html_texture(page, ipad_screen_html(), 1200, 900, OUT_DIR / "tex_ipad_screen.png")
        render_html_texture(page, poster_bauhaus_grid_html(), 900, 1200, OUT_DIR / "tex_poster_bauhaus_grid.png")
        render_html_texture(page, poster_eye_html(), 800, 1040, OUT_DIR / "tex_poster_eye.png")
        render_html_texture(page, poster_arch_html(), 800, 1040, OUT_DIR / "tex_poster_arch.png")
        render_html_texture(page, poster_ukiyoe_html(), 760, 980, OUT_DIR / "tex_poster_ukiyoe.png")
        render_html_texture(page, mug_smiley_html(), 1600, 640, OUT_DIR / "tex_mug_smiley.png")

        # 9 Exact Readable Book Spines (rich paper contrast matching DSLR photo under lamp light!)
        render_html_texture(page, book_spine_html("#DCDFD9", "#101614", "BJ FOGG, PhD", "TINY HABITS", "HMH", "#136C5A", "Segoe UI", 72), 1200, 140, OUT_DIR / "tex_book_tiny_habits.png")
        render_html_texture(page, book_spine_html("#DEDAD0", "#11100E", "APRIL RINNE", "FLUX", "BK", "#B42218", "Georgia", 92), 1200, 140, OUT_DIR / "tex_book_flux.png")
        render_html_texture(page, book_spine_html("#828E86", "#111714", "HOME COMPUTERS:", "100 Icons That Defined a Digital Generation", "", "#101613", "Segoe UI", 36, True), 1200, 140, OUT_DIR / "tex_book_home_computers.png")

        render_html_texture(page, book_spine_html("#DFEAE3", "#1A241F", "USER FRIENDLY", "HOW THE HIDDEN RULES OF DESIGN", "CLIFF KUANG", "#19664B", "Segoe UI", 32), 1200, 140, OUT_DIR / "tex_book_user_friendly.png")
        render_html_texture(page, book_spine_html("#DA4223", "#FFF6E8", "AYSE BIRSEL", "DESIGN THE LIFE YOU LOVE", "TEN SPEED", "#FFF6E8", "Georgia", 48), 1200, 140, OUT_DIR / "tex_book_design_life.png")
        render_html_texture(page, book_spine_html("#EAE4D6", "#1F1D1A", "TUFTE", "VISUAL EXPLANATIONS", "GRAPHICS PRESS", "#1C1A17", "Georgia", 46, True), 1200, 140, OUT_DIR / "tex_book_tufte_visual.png")
        render_html_texture(page, book_spine_html("#E4DFD4", "#1F1D1A", "EDWARD TUFTE", "SEEING WITH FRESH EYES", "GRAPHICS", "#1C1A17", "Georgia", 40, True), 1200, 140, OUT_DIR / "tex_book_tufte_fresh.png")

        render_html_texture(page, book_spine_html("#191C20", "#F0F2F5", "ELLEN LUPTON", "DESIGN IS STORYTELLING", "COOPER HEWITT", "#F5F7FA", "Segoe UI", 40), 1200, 140, OUT_DIR / "tex_book_storytelling.png")
        render_html_texture(page, book_spine_html("#131517", "#E6E9EC", "Ableton Reference Manual Version 8", "", "||||", "#EAECEF", "Segoe UI", 36), 1200, 140, OUT_DIR / "tex_book_ableton.png")

        browser.close()
    print("TEXTURES_READY:", OUT_DIR.as_posix())


if __name__ == "__main__":
    main()
