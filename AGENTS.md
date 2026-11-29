# AGENTS.md — Coding Agent Setup & Operating Manual

This repository implements a **Visual Render-Inspect-Correct Loop** for generating high-DPI application UI mockups, Figma-style multi-state storyboards, clickable single-file HTML prototypes, and 3D WebGL stress tests using headless **Microsoft Edge** and **Playwright**.

When cloned onto a new Windows laptop (including restricted corporate work laptops), follow this file verbatim to set up the environment, run renders, and execute new UI or prototype projects.

---

## 1. Environment Setup (Windows / Corporate Laptop Safe)

### Critical Platform Rules
1. **Windows Application Control (WDAC / AppLocker):** Never invoke `.venv\Scripts\pip.exe` directly—unsigned pip launcher shims are frequently blocked by corporate App Control policies. **Always invoke `.\.venv\Scripts\python.exe -m pip ...`** (the signed Python executable).
2. **Use Pre-Installed Microsoft Edge:** Both `render_turn.py` and `scene-stress-test/render_scene.py` launch `channel="msedge"` (system Microsoft Edge with D3D11 hardware WebGL2). **Do NOT run `playwright install chromium`** unless Edge is unavailable—this avoids downloading ~300 MB binaries over restricted corporate networks.
3. **Never install packages globally:** Always use the repo-local `.venv`.

### One-Command Setup (PowerShell)
```powershell
.\setup.ps1
```

### Manual Equivalent
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Verify Setup
```powershell
.\.venv\Scripts\python.exe test_prototype.py
```
Expected result: `PROTOTYPE_TESTS_PASSED: 12 interactive journeys verified, 0 layout overflows, 0 console errors!`

---

## 2. Corporate Network & Asset Policy (Plan A + Plan B)
- **Allowed CDNs (Plan A):** Standard JS/CSS/font CDNs (`fonts.googleapis.com`, `cdn.jsdelivr.net`, `unpkg.com`, GitHub).
- **Blocked / Forbidden:** Never depend on AI model hubs (e.g., Hugging Face) or file-sharing hosts.
- **Mandatory Offline Plan B:** Every UI HTML file MUST render cleanly with zero broken images or layout overflows when all HTTP/HTTPS requests are blocked:
  - Keep icons, charts, avatars, and layouts pure CSS + inline SVG.
  - Pair CDN webfonts with matched Windows/macOS system fallback stacks (`'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif`, `Georgia, serif`, `'Cascadia Code', Consolas, monospace`).
  - Verify Plan B before finishing any UI build using `--offline`:
    ```powershell
    .\.venv\Scripts\python.exe render_turn.py 1 ui.html --offline --out-name offline_check.png
    ```

---

## 3. Repository Map & Script Reference

| File / Folder | Role |
| :--- | :--- |
| `render_turn.py` | Headless Edge UI screenshot, DOM audit & native PowerPoint `.svg` exporter (including embedded `<img>` support) |
| `publish_kit.py` | One-command `Customized UI -> 4K 3D Dual-Monitor Studio Desk + Storyboard + 3 Slides (PNG+SVG) + Native .pptx` publisher (zero extra pip dependencies) |
| `test_prototype.py` | Automated Playwright click-path, inline-edit, drag-and-drop & layout-overflow suite (12 journeys) |
| `test_pipeline.py` | Automated Playwright + OOXML verification suite for `templates/builder_starter.html` and `publish_kit.py` outputs (`.pptx`, `.svg`, 4K renders) |
| `setup.ps1` | Windows Application Control-safe `.venv` + Playwright bootstrapper |
| `requirements.txt` | Pinned Python dependencies (`playwright`, `greenlet`) |
| `AGENT_SPEC.md` | 6-turn visual UI design loop specification & aesthetic guidelines |
| `PROTOTYPE_PLAYBOOK.md` | 5-step process to promote a polished static UI into a clickable HTML prototype |
| `BUILDER_TEMPLATE_GUIDE.md` | Authoring guide for cloning `templates/builder_starter.html` and running `publish_kit.py` |
| `ui.html` | Current single-file interactive prototype + Customize Mode (inline editing, drag-and-drop widget builder, 8-widget palette, 50/50 grid, `Export HTML`; supports `?state=default\|approved\|escalate\|next-client`, `?edit=1`, `?palette=1`) |
| `ui_static_baseline.html` | Frozen Turn 6 static visual baseline |
| `canvas.html` | Figma-style interactive pan/zoom storyboard linking `renders/states/*.png` |
| `templates/builder_starter.html` | Reusable single-config (`WORKSPACE_CONFIG`) Enterprise AI Builder Starter with 4 instant themes (`spruce\|navy\|slate\|midnight`), 30-step Undo/Redo, 8 widgets, 50/50 split, `Export JSON/HTML`, and `window.__PUBLISH_META__()` |
| `templates/architecture_diagram.html` | Reusable `1600×900` Executive Architecture & Agentic HITL Governance diagram template |
| `templates/executive_slide.html` | Reusable `1920×1080` (16:9 PowerPoint-native 4K) Executive Impact & Roadmap slide template |
| `UI_TURN_LOG.md` | Turn-by-turn UI visual critique history |
| `desk-2028/` | Two-stage 4K HTML-on-3D-WebGL showcase (`render_desk.py`, `screen_left.html`, `screen_right.html`, `desk_scene.html`, `TURN_LOG.md`) |
| `scene-stress-test/` | Isolated 3D WebGL Venice canal stress test (`render_scene.py`, `SCENE_SPEC.md`, `TURN_LOG.md`, `scene.html`, `scene_assets.html`, `download_venice_assets.py`, `comparison.html`) |
| `photo-to-blender/` | Headless Blender 5.3 Cycles Photo Reconstructions & WebGL-to-Cycles Upgrades (`render_blender.py`, `download_assets.py`, `desk1_scene.py`, `desk3_scene.py`, `venice_blender_scene.py`, `desk2028_scene.py`, `desk2028_generate_art.py`, `TURN_LOG.md`) |

---

## 4. Command Cheat Sheet

### UI Rendering & Visual Inspection (`render_turn.py`)
```powershell
# Standard UI turn render (1440x900 @ 2x DPR -> 2880x1800px PNG + font/layout/console diagnostics)
.\.venv\Scripts\python.exe render_turn.py <N> ui.html

# Zoomed crop of a specific panel/element for fine typography inspection
.\.venv\Scripts\python.exe render_turn.py <N> ui.html --crop "#copilot:copilot"

# Custom viewport / DPR / full-page capture
.\.venv\Scripts\python.exe render_turn.py <N> ui.html --width 1280 --height 800 --dpr 2 --full-page

# Render a specific named UI state (?state=<name>)
.\.venv\Scripts\python.exe render_turn.py 1 ui.html --state approved --out-dir renders/states

# Offline corporate-firewall fallback test (aborts all http/https requests)
.\.venv\Scripts\python.exe render_turn.py <N> ui.html --offline --out-name turn_06_offline.png
```

### Multi-State Export & Figma-Style Storyboard (`canvas.html`)
```powershell
foreach ($s in @("default","approved","escalate","next-client")) {
  .\.venv\Scripts\python.exe render_turn.py 1 ui.html --state $s --out-dir renders/states
}
.\.venv\Scripts\python.exe render_turn.py 1 canvas.html --width 1600 --height 1060 --dpr 2 --out-name storyboard_canvas.png
```

### Corporate Architecture Diagram & 16:9 Executive Slide Templates (PNG + Native PowerPoint SVG)
```powershell
# Architecture & Agentic Governance Diagram (1600x900 @ 2x PNG + native PowerPoint-ready .svg)
.\.venv\Scripts\python.exe render_turn.py 1 templates/architecture_diagram.html --width 1600 --height 900 --dpr 2 --svg --out-dir renders/templates --out-name architecture_diagram.png

# 16:9 PowerPoint-Native Executive Slide (1920x1080 @ 2x 4K PNG + native .svg)
.\.venv\Scripts\python.exe render_turn.py 1 templates/executive_slide.html --width 1920 --height 1080 --dpr 2 --svg --out-dir renders/templates --out-name executive_slide.png
```
*(Tip: Adding `--svg` to any `render_turn.py` call emits a standalone native vector `.svg` measured in Windows system-font metrics with zero `<foreignObject>`, so dragging it into PowerPoint and choosing **Convert to Shape** turns every card, arrow, and text label into an editable slide object.)*

### Interactive Prototype & Publishing Pipeline Verification (`test_prototype.py`, `test_pipeline.py`)
```powershell
.\.venv\Scripts\python.exe test_prototype.py
.\.venv\Scripts\python.exe test_pipeline.py
```
Outputs verification screenshots to `renders/proto_checks/` (git-ignored) and fails fast on any layout overflow, OOXML `.pptx` error, or console error.

### One-Command Customized UI -> 4K 3D Studio Desk + Native PowerPoint Kit (`publish_kit.py`)
```powershell
# Publish ui.html (or any Export HTML snapshot) -> 4 states + 4K 3D desk + storyboard + 3 slides (PNG+SVG) + executive_deck.pptx
.\.venv\Scripts\python.exe publish_kit.py ui.html --out-dir renders/executive_kit --crops

# Publish the reusable builder starter in Midnight Dark theme with secondary case on right 4K monitor
.\.venv\Scripts\python.exe publish_kit.py templates/builder_starter.html --theme midnight --right-state next-client --out-dir renders/meridian_kit
```

### Early-2028 Dual-Monitor Desk Two-Stage Renderer (`desk-2028/render_desk.py`)
```powershell
# Re-render both 4K screens + 4K 3D dual-monitor desk scene + zoomed audit crops (100% procedural)
.\.venv\Scripts\python.exe desk-2028\render_desk.py all --turn 16 --crops

# Download CC0 Poly Haven HDRI / PBR scans / glTF props and render external-asset upgrade
.\.venv\Scripts\python.exe desk-2028\download_assets.py
.\.venv\Scripts\python.exe desk-2028\render_desk.py desk --scene-file desk_scene_assets.html --turn 22 --out-name desk_assets_final.png --crops
```

### 3D WebGL Stress Test (`scene-stress-test/render_scene.py`)
```powershell
# 100% procedural Venice Turn 16 baseline
.\.venv\Scripts\python.exe scene-stress-test\render_scene.py <N> scene.html

# Download 11 CC0 Poly Haven assets (night HDRI + 4x 2K PBR scans + 6x glTF models) and render WebGL2 ceiling showcase
.\.venv\Scripts\python.exe scene-stress-test\download_venice_assets.py
.\.venv\Scripts\python.exe scene-stress-test\render_scene.py 24 scene_assets.html --width 1280 --height 720 --dpr 2 --out-name scene_assets_final.png --crops
```

### Headless Blender 5.3 Cycles Photo Reconstructions & Venice Fork (`photo-to-blender/`)
*(Requires portable Blender unpacked at `tools\blender\blender.exe` — git-ignored.)*
```powershell
# Download CC0 Poly Haven HDRIs, 2K PBR scans & glTF models for desk reconstructions
.\.venv\Scripts\python.exe photo-to-blender\download_assets.py

# Desk-1 (3:2 Editorial Desk): regenerate 2K art + render 2400x1600 @ 224 spp Cycles Hero + comparison board
.\.venv\Scripts\python.exe photo-to-blender\desk1_generate_art.py
.\.venv\Scripts\python.exe photo-to-blender\render_blender.py 7 --scene photo-to-blender\desk1_scene.py --ref assets\corporate-desk-1.jpg --width 2400 --height 1600 --samples 224 --out-name desk1_blender_final.png --compare-name desk1_photo_vs_blender.png --save-blend

# Desk-3 (1:1 Dual-Monitor Standing Desk): regenerate 2K art + render 2048x2048 @ 224 spp Cycles Hero
.\.venv\Scripts\python.exe photo-to-blender\desk3_generate_art.py
.\.venv\Scripts\python.exe photo-to-blender\render_blender.py 8 --scene photo-to-blender\desk3_scene.py --ref assets\corporate-desk-3.png --width 2048 --height 2048 --samples 224 --out-name desk3_blender_final.png --compare-name desk3_photo_vs_blender.png --save-blend

# Venice Rainy-Night Canal Cycles Fork (reuses scene-stress-test/assets/): render 2560x1440 QHD + WebGL2-vs-Cycles board
.\.venv\Scripts\python.exe photo-to-blender\render_blender.py 5 --scene photo-to-blender\venice_blender_scene.py --ref scene-stress-test\renders\scene_assets_final.png --width 2560 --height 1440 --samples 112 --out-name venice_blender_final.png --compare-name venice_webgl2_vs_blender.png --save-blend --left-badge "THREE.JS WEBGL2 (7-PASS CEILING)" --right-badge "BLENDER 5.3 CYCLES PATH TRACING"

# Early-2028 Dual-Monitor HNW Workstation Cycles Upgrade (reuses desk-2028/assets/ & live 4K screens; supports --left-ui / --right-ui):
.\.venv\Scripts\python.exe photo-to-blender\desk2028_generate_art.py
.\.venv\Scripts\python.exe photo-to-blender\render_blender.py 5 --scene photo-to-blender\desk2028_scene.py --ref desk-2028\renders\desk_assets_final.png --width 3840 --height 2160 --samples 160 --out-name desk2028_blender_final.png --compare-name desk2028_webgl2_vs_blender.png --save-blend --left-badge "THREE.JS WEBGL2 (6-PASS CEILING)" --right-badge "BLENDER 5.3 CYCLES PATH TRACING"
```

---

## 5. Standard Agent Workflows

### Workflow A — Designing a New Application UI (6 Turns)
1. Read `AGENT_SPEC.md` and update the **Current Pilot Objective** section for the user's new app (or copy `ui.html` to a new file such as `app_ui.html`).
2. Execute **6 sequential Render-Inspect-Correct turns**:
   - Edit the HTML/CSS/SVG file.
   - Run `.\.venv\Scripts\python.exe render_turn.py <N> <file>.html`.
   - **Visually inspect** `renders/turn_<NN>.png` using your image-reading tool AND verify `FONTS_LOADED`, `LAYOUT_DIAGNOSTICS`, and `CONSOLE_DIAGNOSTICS`.
   - Log a concise 3-bullet critique (**What I See** / **Flaws to Fix** / **Next Turn Upgrade**).
3. Run `--offline` on Turn 6 to confirm corporate fallback cleanliness.

### Workflow B — Generating a Multi-State Figma-Style Canvas
1. Add a `?state=<name>` query-parameter dispatcher to the HTML file supporting 3–6 coherent application states.
2. Render all states into `renders/states/` using `--state`.
3. Update `canvas.html` artboard labels, captions, and SVG flow arrows, then export `renders/storyboard_canvas.png`.
4. Visually inspect every state PNG and `storyboard_canvas.png` for overlaps or wrapping defects.

### Workflow C — Promoting a Polished UI Image to a Clickable Prototype
Follow `PROTOTYPE_PLAYBOOK.md` step-by-step:
1. Archive the static baseline (`Copy-Item ui.html ui_static_baseline.html -Force`).
2. Extract a clean single `APP_STATE` JS object without modifying `:root` CSS design tokens.
3. Wire zero-build vanilla JS interactions (queue/tab switching, primary CTA mutations + Undo, editable modals, slide-over drawers, `Ctrl+K`, live Co-Pilot chips/input, and `?state=` compatibility).
4. Update and run `test_prototype.py`, then visually inspect `renders/proto_checks/*.png`.

---

## 6. Hard-Won Visual & Technical Guardrails
Keep these lessons from previous runs in mind:
- **Scrollable flex columns:** Any card inside a vertical `overflow-y: auto` flex container (e.g., `.copilot-scroll > *`) **must** set `flex-shrink: 0;` and the scroll container must have `min-height: 0;`, otherwise appending dynamic items squishes sibling cards vertically instead of scrolling.
- **KPI baseline alignment:** Keep KPI card headers `white-space: nowrap;` so multi-word titles never wrap onto 2 lines and misalign numerical baselines.
- **Hidden `<img>` tags:** Never leave `<img src="">` in hidden modals/lightboxes—Playwright's `LAYOUT_DIAGNOSTICS` will flag it as a broken image. Use a 1×1 transparent SVG data URI placeholder until populated.
- **Case-insensitive `inner_text` tests:** CSS `text-transform: uppercase` affects Playwright's `inner_text()`. Compare `.lower()` in assertions.
- **3D HDR Post-Processing & GTAO (Three.js r170+):**
  - Always clamp/rolloff HDR values to `[0..1]` *before* applying cubic S-curves (`x*x*(3 - 2*x)`), or values `> 1.5` invert color channels; suppress harsh directional moonlight during planar water reflection passes to prevent grazing `DoubleSide` hull specular glare.
  - When using `GTAOPass`, always hide transparent `THREE.Sprite` quads, additive light cones, rain lines, splash rings, and sky domes during `gtaoPass.render` (wrap `gtaoPass.render` to toggle visibility), otherwise `GTAOPass`'s depth/normal override material stamps solid black AO boxes over every transparent FX quad.
  - In `MeshPhysicalMaterial.onBeforeCompile` (r170), the unperturbed surface normal inside `#include <normal_fragment_maps>` is `nonPerturbedNormal` (not `geometryNormal`), and clearcoat overrides (`material.clearcoat`, `material.clearcoatRoughness`) belong inside `#include <lights_physical_fragment>`.
  - When compositing live 4K HTML UI screens inside an HDR `EffectComposer` (with `GTAOPass`, `UnrealBloomPass`, and depth bokeh), render the display quads separately into a 4× MSAA `uiRawRT` + binary Z-tested `screenMaskRT`, keep `ShaderPass` RT texture uniforms `null` in the constructor descriptor (assigning them afterward to avoid `UniformsUtils` warnings), and composite exact sRGB UI pixels over the ACES-mapped studio pass—guaranteeing 0% GTAO darkening, 0% bloom bleed, and 0% bokeh blur on monitor typography.
- **Blender 5.3 Cycles (`ONEAPI` + `AgX`) Guardrails:**
  - **AgX Display & Lantern Saturation:** Under `AgX`, emissive luminance `> 1.0` intentionally desaturates toward white/pastel. For vivid P3 monitors, run `ShaderNodeGamma (~1.38–1.48)` + `ShaderNodeHueSaturation (Saturation ~1.25–1.38)` into a pure `ShaderNodeEmission` (`Strength ~0.88–0.94`) mixed with `0.003–0.015` glossy (zero diffuse!). For warm night street lanterns, use `ShaderNodeLayerWeight` (`Facing`) fading from molten amber core to deep orange edges (`Strength ~3.0`) rather than high-luminance emission.
  - **Never trap `POINT` lights inside solid emissive lantern cages:** Always set `glass_obj.visible_shadow = False` on lantern glass cones/flames enclosing a Cycles `POINT` light, and set `light_obj.visible_glossy = False` on large-radius fill lights (`radius > 0.2m`) so mirror water surfaces don't reflect floating white spheres.
  - **Zero coplanar wall overlaps:** Overlapping wall box segments on the same plane produce dark Z-fighting artifacts in Cycles—always terminate spandrels/headers cleanly against corner jambs.
  - **Split camera sky from HDRI IBL when needed:** Use `ShaderNodeLightPath -> Is Camera Ray` into a `ShaderNodeMixShader` so real night HDRIs power physically accurate wet reflections without exposing baked-in HDRI streetlamps in the camera sky.
