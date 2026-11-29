# Visual Agent Loop

**A visual render-inspect-correct workflow for generating realistic, pixel-crisp application UI mockups, Figma-style multi-state flow boards, clickable HTML prototypes, one-command 4K 3D Studio + PowerPoint (`.pptx`) executive kits, and headless Blender 5.3 Cycles GPU path-traced scenes—without garbled diffusion text.**

Instead of asking an image model to paint fake buttons and hope the text is legible, a coding agent builds real single-file HTML/CSS/SVG (or headless Three.js WebGL2 / Blender 5.3 Cycles scenes), renders high-DPI outputs locally, **visually inspects each render**, catches real alignment/contrast/lighting/geometry defects, and refines the work turn by turn.

---

## 1. Enterprise UI Pilot — *Alder & Cove Private Client Desk*

> **Goal:** A crisp, warm, anti-dystopian light-mode workspace for a financial services rep augmented by a transparent, human-in-the-loop AI Co-Pilot—built in **6 visual turns** and exported at `2880×1800` Retina resolution.

![Alder & Cove Private Client Desk — Turn 6 Final](renders/turn_06.png)

### How the Visual Loop Refined the UI (Turns 1 → 6)

| Turn 1 · Shell & Warm Tokens | Turn 3 · Co-Pilot & Fixes | Turn 6 · Executive Polish |
| :---: | :---: | :---: |
| ![Turn 1](renders/turn_01.png) | ![Turn 3](renders/turn_03.png) | ![Turn 6](renders/turn_06.png) |
| Established 3-zone grid, warm alabaster/spruce tokens & typography | Fixed Turn 2 KPI baseline & ledger clipping; added Agentic Co-Pilot | Added live voice waveform, bespoke emblem, Lisbon context & offline check |

- **Why this beats diffusion mockups:** Every dollar figure, masked account (`•••• 4821`), SVG chart, and policy citation is real DOM text—so changing one KPI, swapping a brand palette, or fixing a 4px alignment issue is a surgical edit rather than a full re-roll.
- **Works offline behind corporate proxies:** Verified with `--offline` ([turn_06_offline.png](renders/turn_06_offline.png))—gracefully falls back to Windows system fonts with zero broken icons or layout overflow.
- **Full breakdown:** Read [UI_TURN_LOG.md](UI_TURN_LOG.md) for every turn's visual critique and fixes.

---

## 2. Multi-State Storyboard Canvas & Clickable Prototype

Because the mockup is already real HTML/CSS, exporting consistent multi-state flows—and promoting the design into a **clickable executive demo**—takes minutes instead of a rebuild.

![Figma-Style 4-State Storyboard Canvas](renders/storyboard_canvas.png)

- **Interactive Figma-Style Board ([`canvas.html`](canvas.html)):** Open directly in Microsoft Edge to pan, zoom, inspect all 4 states (`Live Call & Wire Hold` → `Wire Released` / `Compliance Escalation` → `Next Queue Client`), and click any frame to jump straight into that live state.
- **Full Clickable Prototype & Live Widget Builder ([`ui.html`](ui.html)):** Double-click in Edge (no server or build step needed) to test all 4 Priority Queue clients, `Approve & Release` / `Undo`, editable Proposal & Escalation modals, `3M / 12M / ALL` SVG chart views, clickable ledger audit drawers, live Co-Pilot prompt chips & chat, `Mute`/`Hold` call controls, and `Ctrl+K` quick search.
- **Customize Mode — Inline Copy Editing & Drag-and-Drop Widget Builder (`Ctrl+E` or top-bar `Customize`):** Click any text across clients or workspace chrome to edit live (with automatic queue/header sync), drag widgets to reorder within or across Center Canvas and Co-Pilot, drag KPI metric tiles, open **`+ Add Widget`** to drag-or-click in **8 Alder & Cove widgets** (*KPI Strip, Policy Alert, SVG Portfolio Donut, Audit Timeline, AI Verification Checklist, HITL Approval Card, Advisor Call Notes, Quick Action Bar*), toggle **Full ↔ 50/50 half-width** side-by-side columns, duplicate/delete cards, auto-persist to `localStorage`, `Reset`, or download a standalone **`Export HTML`** artifact baking every text and layout change cleanly into a shareable file.
- **Repeatable promotion steps:** See [PROTOTYPE_PLAYBOOK.md](PROTOTYPE_PLAYBOOK.md).

---

## 3. Reusable Builder Template & One-Command UI → 3D Studio + Native PowerPoint Pipeline

Turn **any** customized prototype (`ui.html`, an exported `*-custom.html`, or a brand-new industry app cloned from [`templates/builder_starter.html`](templates/builder_starter.html)) directly into a **4K 3D Dual-Monitor Studio Render, 4-State Storyboard, 3 Boardroom 16:9 Slides (4K PNG + Native Vector `.svg`), and a Real Editable Microsoft PowerPoint `.pptx` Deck** with **one zero-dependency command**:

```powershell
.\.venv\Scripts\python.exe publish_kit.py ui.html --out-dir renders/executive_kit
```

### Live Customized UI → 4K 3D Studio Desk + Native `.pptx` Executive Deck

![Slide 1 — 4K 3D Dual-Monitor Executive Vision](renders/pipeline_showcase/slide_01_vision_3d.png)

| Slide 2 · Uncropped Workspace & HITL Anatomy | Slide 3 · 4-State Verified Decision Flow |
| :---: | :---: |
| ![Slide 2 — Workspace Anatomy](renders/pipeline_showcase/slide_02_workspace_ui.png) | ![Slide 3 — Multi-State Journey](renders/pipeline_showcase/slide_03_journey_states.png) |
| Live DOM metrics + uncropped `16:10` Retina UI frame + governance summary | All 4 states (`default` → `approved` / `escalate` → `next-client`) + Steering Committee bar |

### Reusable Enterprise AI Builder Starter (`templates/builder_starter.html`)
Clone one file and edit a single `WORKSPACE_CONFIG` object to spin up any enterprise domain app with **inline editing, drag-and-drop widgets, 50/50 split columns, 30-step Undo/Redo (`Ctrl+Z`/`Ctrl+Y`), `Export JSON`, `Export HTML`, and 4 instant 1-click Brand Themes**—ready to feed straight into `publish_kit.py`:

| Warm Spruce (Editorial Light) | Exec Navy (Institutional) | Midnight Dark (Command Studio) |
| :---: | :---: | :---: |
| ![Warm Spruce](renders/pipeline_showcase/starter_spruce.png) | ![Exec Navy](renders/pipeline_showcase/starter_navy.png) | ![Midnight Dark](renders/pipeline_showcase/starter_midnight.png) |

![Meridian Ops Midnight Dark Rendered Live on 4K 3D Studio Desk Slide](renders/pipeline_showcase/meridian_dark_slide_01.png)

- **Full authoring & publishing playbook:** Read [BUILDER_TEMPLATE_GUIDE.md](BUILDER_TEMPLATE_GUIDE.md) · Automated verification via [`test_pipeline.py`](test_pipeline.py).

---

## 4. Corporate Deck Templates — Architecture & 16:9 Executive Slides

The same visual loop and brand tokens extend seamlessly beyond app mockups into **executive architecture diagrams** and **PowerPoint-native 4K (`3840×2160`) slides**—exportable as both Retina PNGs and **pure native vector SVGs (`--svg`)** that drop straight into PowerPoint and convert to editable native shapes (zero `<foreignObject>`).

### Executive Reference Architecture & HITL Governance ([HTML](templates/architecture_diagram.html) · [Native SVG](renders/templates/architecture_diagram.svg))
![Alder & Cove Reference Architecture](renders/templates/architecture_diagram.png)

### 16:9 Steering Committee Impact Slide ([HTML](templates/executive_slide.html) · [Native SVG](renders/templates/executive_slide.svg))
![Alder & Cove 16:9 Executive Impact Slide](renders/templates/executive_slide.png)

---

## 5. Flagship Showcase — Early-2028 Dual-Monitor HNW Support Desk (16 Turns)

Combining both worlds—**real 4K HTML/CSS/SVG applications** mapped at `16×` anisotropic clarity onto **dual 32" widescreen monitors inside a photorealistic Three.js WebGL2 studio desk**—[`desk-2028/`](desk-2028/) visualizes how a dedicated High-Net-Worth (HNW) financial services advisor will operate in **early 2028**.

![Early-2028 Dual-Monitor HNW Private Wealth Desk — 4K Final](desk-2028/renders/desk_2028_final.png)

### Zoomed Detail Inspection (100% Real Typography Inside 3D Perspective)

| Left Monitor · Ambient Voice & Sovereign HITL | Right Monitor · Tax-Liquidity & Specialist Swarm | Tactile 2028 Desk Hardware |
| :---: | :---: | :---: |
| ![Left Monitor Crop](desk-2028/renders/desk_turn_16_crop_left_mon.png) | ![Right Monitor Crop](desk-2028/renders/desk_turn_16_crop_right_mon.png) | ![Desk Props Crop](desk-2028/renders/desk_turn_16_crop_desk_props.png) |
| `0.40s` passive voiceprint + passkey trust, streaming intent pills, 4 sub-second agents, `+$364.2k` live call alpha & Touch ID execution | Real-time `38ms` tax-alpha simulator (`+$350k` tax drag avoided), `$64.82M` 4-EIN map, locked `1.0842` FX & silent 3/3 specialist co-sign | Oil-rubbed black walnut, saddle-stitched leather mat, matte PBT keyboard + brass AI dial, biometric Touch-ID puck & synced Wealth Pass phone |

### 3D Lookdev Progression (Turns 6 → 9 → 16)

| Turn 6 · Initial 3D Composite | Turn 9 · Floor-to-Ceiling Glass & Custom IBL | Turn 16 · Deep Walnut & 65mm Editorial Grade |
| :---: | :---: | :---: |
| ![Desk Turn 6](desk-2028/renders/desk_turn_06.png) | ![Desk Turn 9](desk-2028/renders/desk_turn_09.png) | ![Desk Turn 16 Final](desk-2028/renders/desk_2028_final.png) |
| Caught lamp-on-screen overlap, unblurred UI desk decal & flat oak slats | Replaced `RoomEnvironment` white boxes, added skyline panorama & stitched leather | Fixed grazing rim-light Fresnel washout to reveal dark walnut, warm tungsten glow & olive sprigs |

### Procedural Code vs. External CC0 3D Assets + 6-Pass WebGL2 Editorial Ceiling

Swapping procedural textures and primitive props for **9 CC0 Poly Haven assets** (`photo_studio_loft_hall` 360° HDRI, 4× 2K scanned walnut/oak/calfskin/Belgian-linen PBR maps, and photogrammetry glTF plants, stoneware & luxury pen) and pushing through **6 WebGL2 cinema passes** (real `RectAreaLight` monitor bounce, desk-scale FX-masked `GTAOPass`, optical lamp/LED bloom, 65mm depth-aware background bokeh over a sunlit 42nd-floor skyline, an un-occluded `uiRawRT` composite preserving 100.0% exact-sRGB 4K monitor typography, plus a 32-flute knurled brass AI dial, braided USB-C cable, knurled mouse wheel, and hardcover paged leather folio) takes the desk straight into agency-grade editorial studio photography:

![Procedural vs. External CC0 3D Assets Comparison](desk-2028/renders/procedural_vs_assets_comparison.png)

- **Upgraded 4K render:** [desk_assets_final.png](desk-2028/renders/desk_assets_final.png) ([`desk_scene_assets.html`](desk-2028/desk_scene_assets.html) · [`download_assets.py`](desk-2028/download_assets.py))
- **Standalone 4K screens:** [Left Monitor (`screen_left.png`)](desk-2028/renders/screen_left.png) · [Right Monitor (`screen_right.png`)](desk-2028/renders/screen_right.png)
- **Full 16-turn build & lookdev breakdown:** Read [desk-2028/TURN_LOG.md](desk-2028/TURN_LOG.md).

---

## 6. Stress Test — Photorealistic 3D WebGL Scene (16 Turns)

To push the visual render-inspect-correct loop far beyond 2D UIs, [`scene-stress-test/`](scene-stress-test/) applies the exact same loop to a single-file Three.js WebGL2 scene: *"A narrow canal in Venice on a rainy night with warm streetlights glowing."*

| Turn 1 · Raw Baseline | Turn 5 · Planar Reflections | Turn 11 · HDR Bug Caught! | Turn 16 · Final Polish |
| :---: | :---: | :---: | :---: |
| ![Venice Turn 1](scene-stress-test/renders/scene_turn_01.png) | ![Venice Turn 5](scene-stress-test/renders/scene_turn_05.png) | ![Venice Turn 11](scene-stress-test/renders/scene_turn_11.png) | ![Venice Turn 16](scene-stress-test/renders/scene_turn_16.png) |
| Blown-out silver water & flat bridge | True HDR mirror canal reflections | Visual check caught neon-green HDR S-curve inversion | Raindrop strikes, clean stern reflections & film grain |

![Venice Rainy Night Canal — Turn 16 Final](scene-stress-test/renders/scene_turn_16.png)

### Procedural Code vs. External CC0 Assets + 7-Pass WebGL2 Ceiling Polish

Applying **11 CC0 Poly Haven assets** (`vignaioli_night` 360° Italian night HDRI, 4× 2K scanned Venetian plaster/brick/stone/cobblestone PBR sets, and 6× photogrammetry glTF European lanterns, terracotta urns, oak wine barrels & wet bistro cafés) followed by **4 additional WebGL2 lookdev passes** (soft PCF shadows, FX-masked `GTAOPass` crevice AO, world-space cobblestone mirror rain puddles, ajar louvered Venetian shutters, carved walnut water-gate doors, a beveled hammered stainless steel *Ferro da Prua*, a 3-bay Romanesque arched campanile belfry with bronze bell, and a moonlit stormy cloud break) pushes single-file Three.js WebGL2 to its visual ceiling:

![Venice Procedural vs. External CC0 3D Assets Comparison](scene-stress-test/renders/venice_procedural_vs_assets.png)

- **Upgraded 2560×1440 render:** [scene_assets_final.png](scene-stress-test/renders/scene_assets_final.png) ([`scene_assets.html`](scene-stress-test/scene_assets.html) · [`download_venice_assets.py`](scene-stress-test/download_venice_assets.py))
- **Every major leap came from inspecting the PNG**—catching blown-out water shaders (Turn 1), a Bézier bridge-arch cutout bug (Turn 3), unclamped HDR S-curve color inversion (Turn 11), grazing stern reflection glare (Turn 14), HDRI overexposure & cobblestone glare strips (Asset Passes 1–3), and `GTAOPass` depth-stamping transparent halo/splash sprites as black boxes (Asset Pass 4).
- **Full visual gallery & lookdev notes:** Read [scene-stress-test/TURN_LOG.md](scene-stress-test/TURN_LOG.md).

---

## 7. Photo-to-Blender 5.3 Cycles Reconstructions & WebGL2→Cycles Upgrades

Extending the exact same Visual Render-Inspect-Correct Loop into **headless Blender 5.3.0 Cycles GPU path tracing (`Intel Arc 140V ONEAPI` + `AgX` + `OpenImageDenoise`)**, [`photo-to-blender/`](photo-to-blender/) introduces a reusable **Photo → Blender Cycles Reconstruction Harness** (`render_blender.py`, `download_assets.py`) that ingests a reference photograph or WebGL2 scene, pairs CC0 Poly Haven 2K PBR scans & photogrammetry glTF models with 2K procedural Canvas textures, and iterates side-by-side until camera geometry, lighting, and materials converge.

### A. Editorial Single-Monitor Desk Reconstruction (`2400×1600 @ 224 spp`, 7 Turns)
Reconstructed from a reference DSLR photograph (`corporate-desk-1.jpg`) with real walnut grain, legible custom book spines, Studio Display wallpaper, translucent frosted iPad App Library, glowing architect lamp mouth, anodized AirPods Max, and grounded rosette succulents ([`desk1_scene.py`](photo-to-blender/desk1_scene.py) · [Final `2400×1600` PNG](photo-to-blender/renders/desk1_blender_final.png)):

![Editorial Single-Monitor Desk — Photo vs. Blender 5.3 Cycles](photo-to-blender/renders/desk1_photo_vs_blender.png)

### B. Sunlit Dual-Monitor Standing Desk Reconstruction (`2048×2048 @ 224 spp`, 8 Turns)
Reconstructed from a square architectural photo (`corporate-desk-3.png`) featuring a **parametric translucent woven-Pellicle Herman Miller Aeron chair**, floor-to-ceiling apartment window with clear glass & micro-dappled brownstone cityscape, pleated sheer linen curtain, braided oatmeal rug, corner bookshelf + leaning Bauhaus print, AgX-calibrated S-curve macOS Big Sur dual displays on a pneumatic V-arm, bead-blasted silver Mac Studio + SSD, 75% mechanical keyboard with orange Esc key, and concrete snake plant ([`desk3_scene.py`](photo-to-blender/desk3_scene.py) · [Final `2048×2048` PNG](photo-to-blender/renders/desk3_blender_final.png)):

![Dual-Monitor Standing Desk — Photo vs. Blender 5.3 Cycles](photo-to-blender/renders/desk3_photo_vs_blender.png)

### C. Venice Rainy-Night Canal — WebGL2 Ceiling vs. Blender 5.3 Cycles Fork (`2560×1440 @ 112 spp`, 5 Turns)
Forking the exact **11 CC0 Poly Haven Venetian assets** from [`scene-stress-test/`](scene-stress-test/) straight into Cycles path tracing unlocks true **3D mirror canal reflections with concentric Voronoi raindrop splash rings**, specular rainwater puddle masking across cobblestones & wet Istrian stone steps, **single-scatter volumetric rain mist** casting golden halos under the stone bridge, sculpted louvered Venetian shutters, arched candlelit palazzo windows, scrolled wrought-iron hexagonal lanterns, and a glossy-black Venetian gondola with a hammered 6-prong steel *Ferro da Prua* ([`venice_blender_scene.py`](photo-to-blender/venice_blender_scene.py) · [Final QHD `2560×1440` PNG](photo-to-blender/renders/venice_blender_final.png)):

![Venice Rainy-Night Canal — WebGL2 Ceiling vs. Blender 5.3 Cycles Path Tracing](photo-to-blender/renders/venice_webgl2_vs_blender.png)

### D. Early-2028 Dual-Monitor HNW Workstation — WebGL2 Ceiling vs. Blender 5.3 Cycles Upgrade (`4K 3840×2160 @ 160 spp`, 5 Turns)
Upgrading the [`desk-2028/`](desk-2028/) flagship workstation natively in Blender 5.3 Cycles pairs both **live 4K HTML-rendered screens (`screen_left.png`, `screen_right.png`, or any custom `--left-ui` / `--right-ui` prototype render)** and all **9 CC0 Poly Haven studio assets** with a **dual-path `LightPath` display shader** (keeping 9pt UI typography 100% tack-sharp to camera rays while casting real colored GI bounce onto the oil-rubbed black walnut desk), real **3D perimeter saddle-stitching** on the obsidian calfskin mat, a 32-flute knurled brass AI dial, jet-obsidian smoked-sapphire biometric Touch-ID puck with recessed emerald rim aura, warm `2400K` tungsten dome lamp reflections, subsurface-scattered sunlit plant foliage, translucent Belgian linen drapes, and zero-halo `f/2.8` Leica bokeh over the 42nd-floor Manhattan skyline ([`desk2028_scene.py`](photo-to-blender/desk2028_scene.py) · [`desk2028_generate_art.py`](photo-to-blender/desk2028_generate_art.py) · [Final 4K `3840×2160` PNG](photo-to-blender/renders/desk2028_blender_final.png)):

![Early-2028 Dual-Monitor Workstation — WebGL2 Ceiling vs. Blender 5.3 Cycles Path Tracing](photo-to-blender/renders/desk2028_webgl2_vs_blender.png)

![Early-2028 Dual-Monitor Workstation — 4K Blender 5.3 Cycles Final](photo-to-blender/renders/desk2028_blender_final.png)

- **Full turn-by-turn Blender Cycles critique & bug catches:** Read [photo-to-blender/TURN_LOG.md](photo-to-blender/TURN_LOG.md).

---

## Quick Orientation

| Want to… | Start here |
| :--- | :--- |
| **Try the clickable UI demo right now** | Open [`ui.html`](ui.html), [`templates/builder_starter.html`](templates/builder_starter.html), or [`canvas.html`](canvas.html) in Microsoft Edge |
| **Publish any customized UI to 4K 3D Desk + PowerPoint `.pptx`** | Run `.\.venv\Scripts\python.exe publish_kit.py ui.html` (see [`BUILDER_TEMPLATE_GUIDE.md`](BUILDER_TEMPLATE_GUIDE.md)) |
| **Reuse corporate diagram & 16:9 slide templates** | [`templates/architecture_diagram.html`](templates/architecture_diagram.html) · [`templates/executive_slide.html`](templates/executive_slide.html) |
| **Clone & let a coding agent set up / build new UIs** | Point your coding agent at [`AGENTS.md`](AGENTS.md) |
| **Review the UI design loop & promotion workflow** | [`AGENT_SPEC.md`](AGENT_SPEC.md) · [`PROTOTYPE_PLAYBOOK.md`](PROTOTYPE_PLAYBOOK.md) · [`UI_TURN_LOG.md`](UI_TURN_LOG.md) |
| **Explore the Early-2028 dual-monitor HNW desk showcase** | [`desk-2028/TURN_LOG.md`](desk-2028/TURN_LOG.md) · [WebGL2 4K](desk-2028/renders/desk_assets_final.png) · [Blender Cycles 4K](photo-to-blender/renders/desk2028_blender_final.png) |
| **Explore the 16-turn 3D WebGL Venice stress test** | [`scene-stress-test/TURN_LOG.md`](scene-stress-test/TURN_LOG.md) · [`scene-stress-test/SCENE_SPEC.md`](scene-stress-test/SCENE_SPEC.md) |
| **Run headless Blender 5.3 Cycles reconstructions & 4K upgrades** | [`photo-to-blender/render_blender.py`](photo-to-blender/render_blender.py) · [`photo-to-blender/desk2028_scene.py`](photo-to-blender/desk2028_scene.py) · [`photo-to-blender/TURN_LOG.md`](photo-to-blender/TURN_LOG.md) |
