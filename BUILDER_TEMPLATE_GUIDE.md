# Reusable Builder Template & UI-to-PowerPoint / 3D Publishing Guide

This guide explains how to spin up **any new enterprise AI prototype** in minutes using [`templates/builder_starter.html`](templates/builder_starter.html) and publish any customized prototype straight into a **4K 3D Dual-Monitor Studio Render, 4-State Storyboard, Native Editable PowerPoint Deck (`.pptx`), and Native Vector Slides (`.svg`)** using [`publish_kit.py`](publish_kit.py).

---

## 1. Spin Up a New Domain App in 3 Steps (`templates/builder_starter.html`)

[`templates/builder_starter.html`](templates/builder_starter.html) is a single-file, zero-build, corporate-offline-safe workspace engine with **inline copy editing, pointer drag-and-drop widgets, 50/50 split columns, 8 drop-in enterprise widgets, 4 instant brand themes, 30-step Undo/Redo, `Export JSON`, and `Export HTML`** already wired up.

### Step 1 — Copy the Starter
```powershell
Copy-Item templates\builder_starter.html my_domain_app.html
```

### Step 2 — Edit `WORKSPACE_CONFIG` (Single Config Object)
Open `my_domain_app.html` and customize the top `WORKSPACE_CONFIG` object inside `<script>`:
- **`theme`:** Choose default palette (`"spruce"`, `"navy"`, `"slate"`, or `"midnight"`).
- **`brand`:** Set `name`, `subtitle`, `operatorName`, `operatorRole`, `copilotName`, and `copilotSub`.
- **`records`:** Replace the 3 sample enterprise cases (`northstar`, `apex`, `solis`) with your industry entities (e.g., Healthcare Claims, Commercial Underwriting, Supply Chain Orders, Risk Reviews), KPIs, trend curve points, ledger rows, verification checks, and HITL proposed actions.
- **`defaultLayout`:** Arrange which built-in modules start in `center` vs. `copilot`.

### Step 3 — Co-Design Live with Stakeholders in Microsoft Edge
Double-click `my_domain_app.html` directly in Edge (no server or build step needed):
1. Click **`Customize`** (or press `Ctrl+E`).
2. Click any text anywhere on screen to rewrite copy inline.
3. Click **`+ Add Widget`** to drag-or-click in any of the **8 built-in widgets** (*KPI Metric Strip, Policy & Risk Alert, Allocation Donut, Audit Timeline, AI Verification Card, HITL Decision Card, Specialist Scratchpad, Quick Action Pill Bar*).
4. Hover any widget to **Drag**, toggle **50% / 100%** split width, **Duplicate**, or **Remove** (`Ctrl+Z` / `Ctrl+Y` supports 30-step Undo/Redo).
5. Click **`Theme`** to live-preview **Warm Spruce**, **Exec Navy**, **Modern Slate**, or **Midnight Dark**.
6. Click **`Export HTML`** to save a standalone, customized HTML snapshot (`<brand>-custom.html`) — or **`JSON`** to export `workspace-blueprint.json` for engineering handoff.

---

## 2. Publish Any Prototype -> 4K 3D Desk + Native PowerPoint (`publish_kit.py`)

Feed **any** prototype (`ui.html`, an exported `<brand>-custom.html`, `templates/builder_starter.html`, or your new `my_domain_app.html`) into `publish_kit.py`:

```powershell
# Default Alder & Cove executive kit (Left = Live Hold, Right = Approved Proof)
.\.venv\Scripts\python.exe publish_kit.py ui.html --out-dir renders/executive_kit

# Custom domain starter in Midnight Dark theme (Left = Case 1, Right = Case 2)
.\.venv\Scripts\python.exe publish_kit.py templates/builder_starter.html --theme midnight --right-state next-client --out-dir renders/meridian_kit

# Stakeholder-exported customized HTML snapshot with custom headline & monitor crops
.\.venv\Scripts\python.exe publish_kit.py my-exported-custom.html --title "Q1 Executive Desk Vision" --out-dir renders/q1_kit --crops

# Pair TWO completely different HTML apps on Left & Right 32" 4K studio monitors
.\.venv\Scripts\python.exe publish_kit.py ui.html --right-html templates/builder_starter.html --right-theme midnight --out-dir renders/dual_kit

# Fast slide-only build (skips 3D WebGL2 render)
.\.venv\Scripts\python.exe publish_kit.py ui.html --skip-3d --out-dir renders/fast_deck
```

### What `publish_kit.py` Generates Automatically (Zero Extra `pip` Packages)

| Output Inside `--out-dir` | Specification & Purpose |
| :--- | :--- |
| `states/state_{default,approved,escalate,next-client}.png` | 4 Retina UI snapshots (`2880×1800`) extracted directly from the prototype's live states |
| `screens/monitor_{left,right}_4k.png` | Exact `16:9` 4K display textures (`1600×900 @ 2.4×` = `3840×2160`) framed with zero stretching |
| `desk_hero_4k.png` | Photorealistic `3840×2160` WebGL2 studio desk mounting your live UI onto both 32" monitors (auto-uses CC0 Poly Haven assets when present, falls back cleanly to 100% procedural mode on fresh corporate laptops) |
| `storyboard.html` & `storyboard_canvas.png` | Tailored 4-state Figma-style flow board (`3200×2120`) |
| `slides/slide_0{1..3}.{html,png,svg}` | 3 boardroom-grade `16:9` 4K slides (`3840×2160` PNG + standalone native vector `.svg` with zero `<foreignObject>` — drag into PowerPoint → **Convert to Shape**) |
| `executive_deck.pptx` | Real, valid native Microsoft PowerPoint deck (`16:9` widescreen, 4 slides with native editable text boxes, cards, and crisp aspect-locked renders — zero external Python libraries required) |

---

## 3. Metadata Hook (`window.__PUBLISH_META__()`)

Any app built from `templates/builder_starter.html` automatically exposes `window.__PUBLISH_META__()` so `publish_kit.py` populates the slide deck's headlines, brand colors, live KPI values, active case name, and proposed HITL action automatically. For custom HTML files without that hook (like `ui.html`), `publish_kit.py` falls back automatically to live DOM scraping.

---

## 4. Automated Verification

Verify both the reusable builder template and full publishing pipeline end-to-end:
```powershell
.\.venv\Scripts\python.exe test_prototype.py
.\.venv\Scripts\python.exe test_pipeline.py
```
