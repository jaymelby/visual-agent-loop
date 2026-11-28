# Visual Agent Loop — Reusable UI & Prototype Studio

A portable, work-laptop-friendly toolkit for generating **pixel-crisp application UI mockups, Figma-style multi-state flow boards, and clickable single-file HTML prototypes** using headless Microsoft Edge + Playwright.

Built to replace flaky diffusion UI images with real typography, exact tabular data, surgical edits, and zero-build shareable prototypes.

---

## Quick Setup on a Windows Work Laptop (60 seconds)
Uses pre-installed **Microsoft Edge** and `python -m pip` (safe under Windows Application Control / WDAC policies that block unsigned `pip.exe` shims):

```powershell
.\setup.ps1
```

Manual equivalent:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Repository Contents

| File / Folder | Purpose |
| :--- | :--- |
| `AGENT_SPEC.md` | Reusable 6-turn UI render-inspect-correct specification (swap the *Current Pilot Objective* block for any new app) |
| `PROTOTYPE_PLAYBOOK.md` | Repeatable 5-step process to promote a polished static UI into a full clickable HTML prototype |
| `UI_TURN_LOG.md` | Turn-by-turn visual critique & polish log for the 6-turn UI pilot, storyboard canvas, and clickable prototype |
| `render_turn.py` | Headless Edge Retina (`2×` DPR) screenshot & audit harness (`--width`, `--height`, `--dpr`, `--state`, `--crop`, `--offline`) |
| `ui.html` | Full clickable single-file prototype (*Alder & Cove Private Client Desk*) — double-click in Edge to demo |
| `ui_static_baseline.html` | Frozen Turn 6 static visual baseline archived before interactive promotion |
| `canvas.html` | Figma-style pan/zoom multi-state flow board linking all 4 rendered states (`renders/storyboard_canvas.png`) |
| `test_prototype.py` | Automated Playwright click-path & layout-overflow regression suite (9 user journeys) |
| `scene-stress-test/` | Standalone 3D WebGL stress-test folder (`render_scene.py`, `SCENE_SPEC.md`, `TURN_LOG.md`, `scene.html`, and 16 turn renders) |

---

## Common Commands

```powershell
# 1. Render a UI iteration (1440x900 @ 2x DPR -> 2880x1800px PNG + font/layout/console audit)
.\.venv\Scripts\python.exe render_turn.py 1 ui.html

# 2. Capture zoomed-in crop of a specific panel
.\.venv\Scripts\python.exe render_turn.py 1 ui.html --crop "#copilot:copilot"

# 3. Verify Offline Plan B fallback (blocks all external CDNs)
.\.venv\Scripts\python.exe render_turn.py 1 ui.html --offline --out-name offline_check.png

# 4. Render all 4 states + regenerate Figma-style storyboard PNG
foreach ($s in @("default","approved","escalate","next-client")) {
  .\.venv\Scripts\python.exe render_turn.py 1 ui.html --state $s --out-dir renders/states
}
.\.venv\Scripts\python.exe render_turn.py 1 canvas.html --width 1600 --height 1060 --dpr 2 --out-name storyboard_canvas.png

# 5. Run automated click-path verification on the interactive prototype
.\.venv\Scripts\python.exe test_prototype.py

# 6. Run the separate 3D WebGL scene stress test
.\.venv\Scripts\python.exe scene-stress-test\render_scene.py 1 scene.html
```

---

## Corporate Network / CDN Notes
- **Online (Plan A):** Loads Google Fonts (`Plus Jakarta Sans`, `Instrument Serif`, `JetBrains Mono`) for editorial polish.
- **Offline / Restricted Proxy (Plan B):** All icons, charts, layouts, and interactions are pure CSS + inline SVG + vanilla JS, with matched Windows system font fallbacks (`Segoe UI Variable`, `Georgia`, `Cascadia Code`). Zero reliance on AI model hubs, file-sharing hosts, or build servers.
